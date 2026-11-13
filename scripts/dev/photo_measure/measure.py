"""Do burst measurements through the production Telegram/R2 photo path.

This file is intentionally self-contained.  It instruments ``photos.py`` at
runtime, but every photo still goes through ``photos.upload_photo`` and the
module's existing eight-thread executor.
"""

from __future__ import annotations
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401

import argparse
import asyncio
import contextvars
import hashlib
import json
import logging
import os
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Awaitable, Callable, Iterable


BROKER_ID = 9119079238
PRODUCTION_DB = Path(r"D:\TrueNest\TrueNestAssistant\broker_bot.db")
RUN_PREFIX = "measure-0711"
ROOT = Path(__file__).resolve().parents[3]
PRODUCTION_DIR = PRODUCTION_DB.parent


class MeasureError(RuntimeError):
    """Safe-to-print measurement error (never contains credential values)."""


def _read_secret_file(path: Path, label: str) -> str:
    try:
        value = path.read_text(encoding="utf-8-sig").strip()
    except OSError as exc:
        raise MeasureError(f"Không đọc được {label}: {path}") from exc
    if not value:
        raise MeasureError(f"{label} rỗng: {path}")
    return value


def configure_like_bot(production_dir: Path = PRODUCTION_DIR) -> None:
    """Load the files that start-all.ps1 exports before importing config.

    config.py itself reads environment variables; it does not load a dotenv
    file.  Existing environment values win, exactly as they do for a process
    launched from an already configured shell.
    """
    if not os.environ.get("TELEGRAM_BOT_TOKEN", "").strip():
        os.environ["TELEGRAM_BOT_TOKEN"] = _read_secret_file(
            production_dir / "token.txt", "Telegram token"
        )
    if not os.environ.get("R2_ACCOUNT_ID", "").strip():
        account = _read_secret_file(production_dir / "r2_account.txt", "R2 account ID")
        if not all(ch in "0123456789abcdefABCDEF" for ch in account):
            raise MeasureError("R2 account ID không đúng dạng hex")
        os.environ["R2_ACCOUNT_ID"] = account
    # start-all.ps1 enables this for the real bot.
    os.environ["R2_PHOTOS_ENABLED"] = "1"


def load_file_ids(
    db_path: Path = PRODUCTION_DB, broker_id: int | None = BROKER_ID
) -> list[str]:
    """Read tg_listings.photo_file_ids through a SQLite read-only URI."""
    uri_path = urllib.parse.quote(db_path.resolve().as_posix(), safe="/:")
    connection = sqlite3.connect(f"file:{uri_path}?mode=ro", uri=True)
    try:
        if broker_id is None:
            rows = connection.execute(
                "SELECT photo_file_ids FROM tg_listings ORDER BY created_at, id"
            )
        else:
            rows = connection.execute(
                "SELECT photo_file_ids FROM tg_listings WHERE broker_id=? ORDER BY created_at, id",
                (broker_id,),
            )
        result: list[str] = []
        for (raw,) in rows:
            try:
                values = json.loads(raw or "[]")
            except (TypeError, json.JSONDecodeError):
                continue
            if isinstance(values, list):
                result.extend(value for value in values if isinstance(value, str) and value)
        return list(dict.fromkeys(result))
    finally:
        connection.close()


def select_file_ids(distinct_ids: list[str], count: int) -> list[str]:
    if not distinct_ids:
        raise MeasureError(f"Broker {BROKER_ID} không có file_id trong tg_listings.photo_file_ids")
    return [distinct_ids[index % len(distinct_ids)] for index in range(count)]


def percentile(values: Iterable[float], percent: float) -> float | None:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * percent
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    value = ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    return round(value, 4)


def _stage_stats(rows: list[dict[str, Any]], field: str) -> dict[str, float | None]:
    values = [float(row[field]) for row in rows if row.get(field) is not None]
    return {"p50": percentile(values, 0.50), "p95": percentile(values, 0.95)}


def summarize(rows: list[dict[str, Any]], elapsed: float) -> dict[str, Any]:
    failures = Counter(row["failure_kind"] for row in rows if row.get("failure_kind"))
    ok_count = sum(bool(row.get("ok")) for row in rows)
    return {
        "requested": len(rows),
        "ok": ok_count,
        "failed": len(rows) - ok_count,
        "failure_kinds": dict(sorted(failures.items())),
        "elapsed_seconds": round(elapsed, 4),
        "throughput_photos_per_second": round(len(rows) / elapsed, 4) if elapsed else None,
        "total_seconds": _stage_stats(rows, "total_seconds"),
        "getfile_seconds": _stage_stats(rows, "getfile_seconds"),
        "download_seconds": _stage_stats(rows, "download_seconds"),
        "r2_upload_seconds": _stage_stats(rows, "r2_upload_seconds"),
    }


def _is_timeout(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return True
    return isinstance(exc, urllib.error.URLError) and isinstance(
        getattr(exc, "reason", None), (TimeoutError, socket.timeout)
    )


class Instrumentation:
    """Temporary timing wrappers around the real functions in photos.py."""

    def __init__(self, photos_module: Any):
        self.photos = photos_module
        self.current: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
            "photo_measure_record", default=None
        )
        self.local = threading.local()
        self.originals: dict[str, Any] = {}

    def _record(self) -> dict[str, Any] | None:
        return getattr(self.local, "record", None)

    def install(self) -> None:
        photos = self.photos
        self.originals = {
            "pool": photos._PHOTO_POOL,
            "getfile": photos._get_file_path,
            "download": photos._download_file,
            "r2_put": photos._r2_put,
            "urlopen": photos.urllib.request.urlopen,
        }
        owner = self

        class ExecutorProxy:
            def submit(self, function, /, *args, **kwargs):
                record = owner.current.get()

                def invoked():
                    previous = getattr(owner.local, "record", None)
                    owner.local.record = record
                    try:
                        return function(*args, **kwargs)
                    finally:
                        owner.local.record = previous

                return owner.originals["pool"].submit(invoked)

        def timed_getfile(*args, **kwargs):
            record = owner._record()
            started = time.perf_counter()
            try:
                value = owner.originals["getfile"](*args, **kwargs)
                if record is not None:
                    record["getfile_ok"] = bool(value)
                return value
            finally:
                if record is not None:
                    record["getfile_seconds"] += time.perf_counter() - started

        def timed_download(*args, **kwargs):
            record = owner._record()
            started = time.perf_counter()
            try:
                value = owner.originals["download"](*args, **kwargs)
                if record is not None:
                    record["download_ok"] = bool(value)
                return value
            finally:
                if record is not None:
                    record["download_seconds"] += time.perf_counter() - started

        def timed_r2_put(key, filepath, *args, **kwargs):
            record = owner._record()
            started = time.perf_counter()
            try:
                value = owner.originals["r2_put"](key, filepath, *args, **kwargs)
                if record is not None:
                    is_thumb = str(key).endswith(".thumb.jpg")
                    record["r2_puts"].append(
                        {"kind": "thumb" if is_thumb else "original", "ok": bool(value)}
                    )
                    if value:
                        record["r2_keys_written"] += 1
                return value
            finally:
                if record is not None:
                    record["r2_upload_seconds"] += time.perf_counter() - started

        def counted_urlopen(url, *args, **kwargs):
            record = owner._record()
            raw_url = url.full_url if isinstance(url, urllib.request.Request) else str(url)
            is_getfile = "/getFile?" in raw_url
            if record is not None and is_getfile:
                record["attempts_used"] += 1
            try:
                return owner.originals["urlopen"](url, *args, **kwargs)
            except Exception as exc:
                if record is not None and is_getfile and _is_timeout(exc):
                    record["getfile_timeouts"] += 1
                raise

        photos._PHOTO_POOL = ExecutorProxy()
        photos._get_file_path = timed_getfile
        photos._download_file = timed_download
        photos._r2_put = timed_r2_put
        photos.urllib.request.urlopen = counted_urlopen

    def restore(self) -> None:
        if not self.originals:
            return
        photos = self.photos
        photos._PHOTO_POOL = self.originals["pool"]
        photos._get_file_path = self.originals["getfile"]
        photos._download_file = self.originals["download"]
        photos._r2_put = self.originals["r2_put"]
        photos.urllib.request.urlopen = self.originals["urlopen"]

    async def measure_one(
        self, index: int, file_id: str, bot_token: str
    ) -> dict[str, Any]:
        record: dict[str, Any] = {
            "index": index,
            # A stable reference is enough to correlate repeated IDs without exposing the ID.
            "file_id_ref": hashlib.sha256(file_id.encode()).hexdigest()[:12],
            "ok": False,
            "failure_kind": None,
            "attempts_used": 0,
            "getfile_timeouts": 0,
            "getfile_ok": False,
            "download_ok": False,
            "getfile_seconds": 0.0,
            "download_seconds": 0.0,
            "r2_upload_seconds": 0.0,
            "r2_puts": [],
            "r2_keys_written": 0,
        }
        started = time.perf_counter()
        token = self.current.set(record)
        try:
            try:
                url, _dhash, _phash = await self.photos.upload_photo(file_id, bot_token)
                record["returned_public_url"] = bool(
                    isinstance(url, str) and url.startswith(("https://", "http://"))
                )
            except Exception as exc:
                record["internal_error_type"] = type(exc).__name__
            originals = [item for item in record["r2_puts"] if item["kind"] == "original"]
            r2_ok = any(item["ok"] for item in originals)
            if not record["getfile_ok"]:
                record["failure_kind"] = (
                    "getfile_timeout" if record["getfile_timeouts"] else "download_error"
                )
            elif not record["download_ok"]:
                record["failure_kind"] = "download_error"
            elif not r2_ok:
                record["failure_kind"] = "r2_error"
            else:
                record["ok"] = True
        finally:
            self.current.reset(token)
            record["total_seconds"] = time.perf_counter() - started
            for field in (
                "getfile_seconds",
                "download_seconds",
                "r2_upload_seconds",
                "total_seconds",
            ):
                record[field] = round(float(record[field]), 4)
        return record


async def measure_batch(
    photos_module: Any, file_ids: list[str], bot_token: str, sequential: bool
) -> list[dict[str, Any]]:
    instrumentation = Instrumentation(photos_module)
    instrumentation.install()
    try:
        if sequential:
            rows = []
            for index, file_id in enumerate(file_ids, 1):
                rows.append(await instrumentation.measure_one(index, file_id, bot_token))
            return rows
        return list(
            await asyncio.gather(
                *(
                    instrumentation.measure_one(index, file_id, bot_token)
                    for index, file_id in enumerate(file_ids, 1)
                )
            )
        )
    finally:
        instrumentation.restore()


class R2Client:
    """Minimal Cloudflare REST client using credentials from photos.py."""

    def __init__(self, photos_module: Any):
        self.photos = photos_module
        self.account = photos_module._r2_account_id()
        self.token = photos_module._r2_token()
        self.bucket = photos_module._r2_bucket()
        if not self.account or not self.token or not self.bucket:
            raise MeasureError("Thiếu cấu hình R2 account, token hoặc bucket")

    def _base(self) -> str:
        return (
            "https://api.cloudflare.com/client/v4/accounts/"
            + urllib.parse.quote(self.account, safe="")
            + "/r2/buckets/"
            + urllib.parse.quote(self.bucket, safe="")
            + "/objects"
        )

    def _request_json(self, request: urllib.request.Request, timeout: int = 30) -> dict[str, Any]:
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise MeasureError(f"Cloudflare API trả HTTP {exc.code}") from exc
        except Exception as exc:
            raise MeasureError(f"Cloudflare API lỗi {type(exc).__name__}") from exc
        if not isinstance(payload, dict) or not payload.get("success"):
            raise MeasureError("Cloudflare API trả kết quả không thành công")
        return payload

    def list_prefix(self, prefix: str) -> list[str]:
        keys: list[str] = []
        cursor: str | None = None
        while True:
            query = {"prefix": prefix, "per_page": "1000"}
            if cursor:
                query["cursor"] = cursor
            request = urllib.request.Request(
                self._base() + "?" + urllib.parse.urlencode(query),
                headers={"Authorization": f"Bearer {self.token}"},
            )
            payload = self._request_json(request)
            keys.extend(
                item["key"]
                for item in payload.get("result", [])
                if isinstance(item, dict)
                and isinstance(item.get("key"), str)
                and item["key"].startswith(prefix)
            )
            info = payload.get("result_info") or {}
            if not info.get("is_truncated"):
                return keys
            cursor = info.get("cursor")
            if not cursor:
                raise MeasureError("Cloudflare phân trang nhưng không trả cursor")

    def delete(self, key: str) -> None:
        request = urllib.request.Request(
            self._base() + "/" + urllib.parse.quote(key, safe="/"),
            method="DELETE",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30):
                return
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return
            raise MeasureError(f"Xóa R2 trả HTTP {exc.code}") from exc
        except Exception as exc:
            raise MeasureError(f"Xóa R2 lỗi {type(exc).__name__}") from exc

    def cleanup_prefix(self, prefix: str) -> dict[str, Any]:
        before = self.list_prefix(prefix)
        errors: list[str] = []
        for key in before:
            try:
                self.delete(key)
            except MeasureError as exc:
                errors.append(str(exc))
        remaining = self.list_prefix(prefix)
        return {
            "found_before_delete": len(before),
            "deleted": len(before) - len(remaining),
            "remaining_count": len(remaining),
            "errors": errors,
        }


async def execute_with_cleanup(
    prefix: str,
    r2_client: Any,
    batch: Callable[[], Awaitable[list[dict[str, Any]]]],
    cleanup_out: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Always clean the run prefix, including when the batch raises."""
    cleanup: dict[str, Any] = cleanup_out if cleanup_out is not None else {}
    try:
        rows = await batch()
        return rows, cleanup
    finally:
        try:
            cleanup.update(r2_client.cleanup_prefix(prefix))
        except Exception as exc:
            cleanup.update(
                {
                    "found_before_delete": None,
                    "deleted": None,
                    "remaining_count": None,
                    "errors": [
                        str(exc)
                        if isinstance(exc, MeasureError)
                        else f"Cleanup lỗi {type(exc).__name__}"
                    ],
                }
            )


def _safe_config_summary(photos_module: Any, photo_store_module: Any) -> dict[str, Any]:
    return {
        "telegram_token_configured": bool(os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()),
        "r2_account_configured": bool(photos_module._r2_account_id()),
        "r2_token_configured": bool(photos_module._r2_token()),
        "r2_bucket_configured": bool(photos_module._r2_bucket()),
        "photo_workers": int(photos_module.PHOTO_WORKERS),
        "store_parallel_per_listing": int(photo_store_module.STORE_PARALLEL),
        "getfile_timeout_seconds": int(photos_module.GETFILE_TIMEOUT),
        "getfile_attempts": int(photos_module.GETFILE_ATTEMPTS),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--n", type=int, choices=(24, 60), help="số ảnh chạy song song")
    mode.add_argument("--seq", type=int, choices=(15,), help="baseline tuần tự")
    parser.add_argument("--dry-run", action="store_true", help="chỉ kiểm tra local/config")
    parser.add_argument(
        "--all-brokers",
        action="store_true",
        help="lấy file_id của mọi broker; mặc định chỉ dùng broker thử nghiệm",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    result: dict[str, Any] = {}
    exit_code = 0
    cleanup: dict[str, Any] = {}
    try:
        configure_like_bot()
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        import config  # imported only after production-style environment loading
        import photo_store
        import photos

        # Product warnings can contain Telegram file paths.  Keep stdout as one safe JSON document.
        logging.getLogger("photos").setLevel(logging.CRITICAL)
        # None là chế độ chủ động lấy mọi broker; mặc định vẫn chỉ dùng broker thử nghiệm.
        source_broker_id = None if args.all_brokers else BROKER_ID
        distinct_ids = load_file_ids(PRODUCTION_DB, broker_id=source_broker_id)
        count = args.n or args.seq
        selected = select_file_ids(distinct_ids, count)
        mode = "parallel" if args.n else "sequential"
        config_summary = _safe_config_summary(photos, photo_store)
        if not all(
            config_summary[key]
            for key in (
                "telegram_token_configured",
                "r2_account_configured",
                "r2_token_configured",
                "r2_bucket_configured",
            )
        ):
            raise MeasureError("Cấu hình Telegram/R2 chưa đầy đủ")
        result = {
            "dry_run": bool(args.dry_run),
            "mode": mode,
            "requested": count,
            "source": {
                "mode": "all_brokers" if args.all_brokers else "broker",
                "db": str(PRODUCTION_DB),
                "table": "tg_listings",
                "column": "photo_file_ids",
                "broker_id": source_broker_id,
                "distinct_file_ids": len(distinct_ids),
                "available_distinct_file_ids": len(distinct_ids),
                "selected_distinct_file_ids": len(set(selected)),
            },
            "product_path": config_summary,
        }
        if args.dry_run:
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
            return 0

        run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + uuid.uuid4().hex[:8]
        prefix = f"{RUN_PREFIX}/{run_id}/"
        result["run_id"] = run_id
        result["r2_prefix"] = prefix
        client = R2Client(photos)
        old_prefix, old_enabled = photos.R2_PREFIX, photos.R2_ENABLED
        old_photo_dir = os.environ.get("PHOTO_DIR")
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="truenest-photo-measure-") as photo_dir:
            photos.R2_PREFIX = prefix
            photos.R2_ENABLED = True
            os.environ["PHOTO_DIR"] = photo_dir
            with photos._fetch_lock:
                photos._fetch_cache.clear()
            try:
                async def batch():
                    return await measure_batch(
                        photos, selected, config.BOT_TOKEN, sequential=bool(args.seq)
                    )

                rows, cleanup = asyncio.run(
                    execute_with_cleanup(prefix, client, batch, cleanup_out=cleanup)
                )
                result["photos"] = rows
                result["totals"] = summarize(rows, time.perf_counter() - started)
            finally:
                photos.R2_PREFIX, photos.R2_ENABLED = old_prefix, old_enabled
                if old_photo_dir is None:
                    os.environ.pop("PHOTO_DIR", None)
                else:
                    os.environ["PHOTO_DIR"] = old_photo_dir
                with photos._fetch_lock:
                    photos._fetch_cache.clear()
        result["cleanup"] = cleanup
        if cleanup.get("remaining_count") != 0 or cleanup.get("errors"):
            exit_code = 2
    except Exception as exc:
        exit_code = 2
        result.setdefault("dry_run", bool(getattr(args, "dry_run", False)))
        result["fatal_error"] = (
            str(exc) if isinstance(exc, MeasureError) else f"Lỗi nội bộ: {type(exc).__name__}"
        )
        if cleanup:
            result["cleanup"] = cleanup
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
