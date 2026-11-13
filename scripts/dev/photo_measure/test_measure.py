"""Offline tests for the photo measurement harness."""

from __future__ import annotations
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401

import asyncio
import io
import json
import os
import sqlite3
import sys
import types
import urllib.parse

import pytest

from scripts.dev.photo_measure import measure


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class FakeR2Client:
    def __init__(self, keys=()):
        self.keys = list(keys)
        self.deleted: list[str] = []

    def cleanup_prefix(self, prefix):
        found = [key for key in self.keys if key.startswith(prefix)]
        self.deleted.extend(found)
        self.keys = [key for key in self.keys if key not in found]
        remaining = [key for key in self.keys if key.startswith(prefix)]
        return {
            "found_before_delete": len(found),
            "deleted": len(found),
            "remaining_count": len(remaining),
            "errors": [],
        }


def test_config_loads_like_start_all_without_remote_calls(monkeypatch, tmp_path):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("R2_ACCOUNT_ID", raising=False)
    (tmp_path / "token.txt").write_text("fake-telegram-token\n", encoding="utf-8")
    (tmp_path / "r2_account.txt").write_text("abcdef123456\n", encoding="utf-8")
    touched = []
    monkeypatch.setattr(measure.urllib.request, "urlopen", lambda *_a, **_k: touched.append(True))

    measure.configure_like_bot(tmp_path)

    assert os.environ["TELEGRAM_BOT_TOKEN"] == "fake-telegram-token"
    assert os.environ["R2_ACCOUNT_ID"] == "abcdef123456"
    assert os.environ["R2_PHOTOS_ENABLED"] == "1"
    assert touched == []


def test_load_file_ids_is_read_only_and_uses_named_table_column(tmp_path):
    db_path = tmp_path / "source.db"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE tg_listings (id TEXT, broker_id INTEGER, photo_file_ids TEXT, created_at REAL)"
    )
    connection.execute(
        "INSERT INTO tg_listings VALUES (?, ?, ?, ?)",
        ("L1", measure.BROKER_ID, json.dumps(["f1", "f2", "f1"]), 1.0),
    )
    connection.commit()
    connection.close()
    before = db_path.read_bytes()

    assert measure.load_file_ids(db_path) == ["f1", "f2"]
    assert db_path.read_bytes() == before


def test_all_brokers_flag_reports_distinct_ids_from_every_row(
    monkeypatch, tmp_path, capsys
):
    db_path = tmp_path / "source.db"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE tg_listings (id TEXT, broker_id INTEGER, photo_file_ids TEXT, created_at REAL)"
    )
    connection.executemany(
        "INSERT INTO tg_listings VALUES (?, ?, ?, ?)",
        [
            ("L1", measure.BROKER_ID, json.dumps(["trial-1", "shared"]), 1.0),
            ("L2", 42, json.dumps(["other-1", "shared"]), 2.0),
        ],
    )
    connection.commit()
    connection.close()

    photos = types.SimpleNamespace(
        _r2_account_id=lambda: "fake-account",
        _r2_token=lambda: "fake-token",
        _r2_bucket=lambda: "fake-bucket",
        PHOTO_WORKERS=8,
        GETFILE_TIMEOUT=10,
        GETFILE_ATTEMPTS=3,
    )
    monkeypatch.setitem(sys.modules, "config", types.SimpleNamespace(BOT_TOKEN="fake-token"))
    monkeypatch.setitem(sys.modules, "photo_store", types.SimpleNamespace(STORE_PARALLEL=4))
    monkeypatch.setitem(sys.modules, "photos", photos)
    monkeypatch.setattr(measure, "PRODUCTION_DB", db_path)
    monkeypatch.setattr(measure, "configure_like_bot", lambda: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "fake-token")
    touched = []
    monkeypatch.setattr(
        measure.urllib.request, "urlopen", lambda *_a, **_k: touched.append(True)
    )

    exit_code = measure.main(["--n", "24", "--all-brokers", "--dry-run"])
    output = json.loads(capsys.readouterr().out)

    assert exit_code == 0, output
    # Đặc tả yêu cầu khối source báo chế độ và số file_id phân biệt.
    assert output["source"]["mode"] == "all_brokers"
    assert output["source"]["broker_id"] is None
    assert output["source"]["distinct_file_ids"] == 3
    assert output["source"]["selected_distinct_file_ids"] == 3
    assert touched == []


def test_selection_reuses_ids_and_reports_real_percentiles():
    assert measure.select_file_ids(["a", "b", "c"], 7) == ["a", "b", "c", "a", "b", "c", "a"]
    rows = [
        {"ok": True, "failure_kind": None, "total_seconds": 1, "getfile_seconds": 0.1,
         "download_seconds": 0.2, "r2_upload_seconds": 0.3},
        {"ok": False, "failure_kind": "r2_error", "total_seconds": 3, "getfile_seconds": 0.2,
         "download_seconds": 0.4, "r2_upload_seconds": 0.6},
    ]
    summary = measure.summarize(rows, elapsed=4)
    assert summary["failed"] == 1
    assert summary["failure_kinds"] == {"r2_error": 1}
    assert summary["total_seconds"] == {"p50": 2.0, "p95": 2.9}


def test_product_path_counts_required_failure_kinds(monkeypatch, tmp_path):
    import photos

    original_photo_dir = os.environ.get("PHOTO_DIR")
    os.environ["PHOTO_DIR"] = str(tmp_path)
    monkeypatch.setattr(photos, "_PIL_OK", False)
    monkeypatch.setattr(photos, "R2_ENABLED", True)
    monkeypatch.setattr(photos, "R2_PREFIX", "measure-0711/test/")
    main_put_count = {"value": 0}

    def fake_urlopen(url, timeout=0):
        raw = url.full_url if hasattr(url, "full_url") else str(url)
        if "/getFile?" in raw:
            file_id = urllib.parse.parse_qs(urllib.parse.urlsplit(raw).query)["file_id"][0]
            if file_id == "timeout":
                raise TimeoutError("offline fake")
            return Response(json.dumps({"ok": True, "result": {"file_path": f"photos/{file_id}.jpg"}}).encode())
        if "/file/bot" in raw:
            if raw.endswith("download.jpg"):
                raise OSError("offline fake")
            return Response(b"offline-image-bytes")
        raise AssertionError("unexpected remote call")

    def fake_r2_put(key, _path, timeout=30):
        if key.endswith(".thumb.jpg"):
            return True
        main_put_count["value"] += 1
        return main_put_count["value"] != 2

    monkeypatch.setattr(photos.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(photos, "_r2_put", fake_r2_put)
    with photos._fetch_lock:
        photos._fetch_cache.clear()
    try:
        rows = asyncio.run(
            measure.measure_batch(
                photos, ["ok", "r2fail", "download", "timeout"], "fake-token", sequential=True
            )
        )
    finally:
        with photos._fetch_lock:
            photos._fetch_cache.clear()
        if original_photo_dir is None:
            os.environ.pop("PHOTO_DIR", None)
        else:
            os.environ["PHOTO_DIR"] = original_photo_dir

    assert [row["failure_kind"] for row in rows] == [None, "r2_error", "download_error", "getfile_timeout"]
    assert rows[-1]["attempts_used"] == photos.GETFILE_ATTEMPTS
    assert sum(row["ok"] for row in rows) == 1


def test_cleanup_runs_when_batch_raises():
    prefix = "measure-0711/run/"
    client = FakeR2Client([prefix + "a.jpg", prefix + "a.jpg.thumb.jpg", "other/keep"])
    cleanup = {}

    async def broken_batch():
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        asyncio.run(measure.execute_with_cleanup(prefix, client, broken_batch, cleanup))
    assert client.deleted == [prefix + "a.jpg", prefix + "a.jpg.thumb.jpg"]
    assert client.keys == ["other/keep"]
    assert cleanup["remaining_count"] == 0


def test_dry_run_helpers_do_not_touch_remote(monkeypatch):
    touched = []
    monkeypatch.setattr(measure.urllib.request, "urlopen", lambda *_a, **_k: touched.append(True))
    assert measure.select_file_ids(["one"], 24) == ["one"] * 24
    assert touched == []
