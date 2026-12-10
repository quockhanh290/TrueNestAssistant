"""One safe channel for messages addressed to the TrueNest administrator."""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import re
import socket
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from core import config
from tgkit import ops_topics

log = logging.getLogger(__name__)
_SCOPE = ContextVar("ops_topic_scope", default=None)


@contextmanager
def topic_scope(topic):
    """OPSTHREAD: every send inside the block that names no topic goes to `topic` (a topic key or a kind in
    ops_topics.KIND_TOPIC). Lets a caller route without changing the signature of the send function it calls."""
    token = _SCOPE.set(topic)
    try:
        yield
    finally:
        _SCOPE.reset(token)


def _topic(explicit, default):
    return explicit or _SCOPE.get() or default


# ------------------------------------------------------------------ OPSLOG 06/12: every ops message lands in ops_events
_EVENT = ContextVar("ops_event_scope", default=None)
_KIND_SOURCE = {"bill": "money", "premium": "money", "kho_review": "kho", "bridge": "bridge", "ai_budget": "ai",
                "ai_cost": "ai"}
DETAIL_LABEL = "Xem chi tiết"


@contextmanager
def event_scope(**meta):
    """OPSLOG: what the sends inside the block are about (level, source, kind, ref, broker_id). Keys left out are
    guessed from the text (level) and the topic scope (kind, source)."""
    token = _EVENT.set(meta)
    try:
        yield
    finally:
        _EVENT.reset(token)


def _level_of(text):
    t = str(text or "").lstrip()
    if t.startswith(("🚨", "💥")):
        return "crit"
    if t.startswith(("❌", "🔴", "⛔")):
        return "error"
    if t.startswith("⚠"):
        return "warn"
    return "info"


def detail_url(event_id):
    """«Xem chi tiết» page of one ops log event, or "" when the app has no https address."""
    from core import config as _config
    base = str(getattr(_config, "WEBAPP_URL", "") or "")
    if not base.startswith("https://") or not event_id:
        return ""
    return "%s/v3/admin/ops/%s" % (base.rstrip("/"), event_id)


def detail_row(event_id):
    url = detail_url(event_id)
    return [{"text": DETAIL_LABEL, "web_app": {"url": url}}] if url else []


def _has_detail(markup) -> bool:
    return "/v3/admin/ops/" in json.dumps(_markup_value(markup) or {}, ensure_ascii=False, default=str)


def _with_detail(markup, event_id):
    """The detail button as its own first row of an inline keyboard (markup None or inline). Anything else: as is."""
    row = detail_row(event_id)
    if not row or _has_detail(markup):
        return markup
    value = _markup_value(markup)
    if value is None:
        return {"inline_keyboard": [row]}
    if isinstance(value, dict) and isinstance(value.get("inline_keyboard"), list):
        return {**value, "inline_keyboard": [row] + list(value["inline_keyboard"])}
    return markup


def _event_db():
    """The database file to record into, or None. Never a new file: the CLI (`python -m tgkit.admin_notify`) loads its
    --env-file after core.config read BOT_DB_PATH, so a relative default could otherwise create an empty DB in cwd."""
    for candidate in (getattr(config, "DB_PATH", ""), os.environ.get("BOT_DB_PATH", "").strip()):
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def _event_begin(text, topic):
    """One ops_events row (delivered still NULL) for a message about to be sent; its id, or None. Never raises."""
    try:
        from account import ops_record  # lazy: tgkit must not import the db layer (CLI / disk-guard run without it)
        path = _event_db()
        if path is None:
            return None
        meta = dict(_EVENT.get() or {})
        scope = _SCOPE.get()
        kind = meta.get("kind") or (scope if scope in ops_topics.KIND_TOPIC else "") or ""
        source = meta.get("source") or _KIND_SOURCE.get(kind, "system")
        return ops_record.begin(meta.get("level") or _level_of(text), source, kind, text,
                                broker_id=meta.get("broker_id"), ref=meta.get("ref") or "",
                                topic=ops_topics.KEYS_OR_KIND.get(topic, topic), path=path)
    except Exception as exc:  # noqa: BLE001 - recording never stops a message
        log.warning("admin_notify: ops event not recorded (%s)", type(exc).__name__)
        return None


def _event_end(event_id, ok, error=""):
    if not event_id:
        return
    try:
        from account import ops_record
        ops_record.end(event_id, ok, error, path=_event_db())
    except Exception as exc:  # noqa: BLE001
        log.warning("admin_notify: ops event not closed (%s)", type(exc).__name__)


def _detail_ref():
    """The event a message's button opens: the alert (ref alert:<id>) or the message's own row."""
    ref = str((_EVENT.get() or {}).get("ref") or "")
    return "a" + ref[6:] if ref.startswith("alert:") and ref[6:].isdigit() else None
_KEY = re.compile(r"^[a-z0-9][a-z0-9:._@-]{0,80}$")


def admin_id() -> int:
    value = getattr(config, "ADMIN_TELEGRAM_ID", 0)
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    try:
        value = int(os.environ.get("ADMIN_TELEGRAM_ID", "0"))
        return value if value > 0 else 0
    except (TypeError, ValueError):
        return 0


def _post(token, method, payload) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}", data=data,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_photo(token, payload: dict, photo: bytes) -> dict:
    """The only place that uploads a photo (multipart sendPhoto, stdlib only)."""
    boundary = "----tn" + os.urandom(12).hex()
    crlf = b"\r\n"
    body = []
    for key, value in payload.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        body.append(f'--{boundary}'.encode() + crlf
                    + f'Content-Disposition: form-data; name="{key}"'.encode() + crlf + crlf
                    + str(value).encode("utf-8") + crlf)
    body.append(f'--{boundary}'.encode() + crlf
                + b'Content-Disposition: form-data; name="photo"; filename="bill.jpg"' + crlf
                + b"Content-Type: application/octet-stream" + crlf + crlf)
    body.append(bytes(photo))
    body.append(crlf + f"--{boundary}--".encode() + crlf)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto", data=b"".join(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _label(text: str) -> str:
    env = os.environ.get("TRUENEST_ENV", "").strip()
    if env == "staging":
        return "[Bản thử] " + text
    if env and env != "prod":
        return f"[{env}] " + text
    return text


def _markup_value(markup):
    if markup is None:
        return None
    return markup.to_dict() if hasattr(markup, "to_dict") else markup


def _has_callback(value) -> bool:
    value = _markup_value(value)
    if isinstance(value, dict):
        return "callback_data" in value or any(_has_callback(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(_has_callback(v) for v in value)
    return False


def _payload(text, parse_mode=None, reply_markup=None, topic=None):
    out = {"chat_id": admin_id(), "text": _label(text)}
    if parse_mode is not None:
        out["parse_mode"] = parse_mode
    if reply_markup is not None:
        out["reply_markup"] = _markup_value(reply_markup)
    thread = ops_topics.thread_id(topic) if topic else None     # None until the topics are on: payload as before
    if thread:
        out["message_thread_id"] = thread
    return out


def _is_ops_token(token) -> bool:
    return bool(token) and token == os.environ.get("OPS_BOT_TOKEN", "").strip()


def _send_message(token, payload):
    """sendMessage. A thread id goes only to the ops bot (the broker bot chat has no topics). When Telegram says the
    thread is gone, the topic is made again and the message is sent once more (one retry, no loop)."""
    if "message_thread_id" in payload and not _is_ops_token(token):
        payload = {k: v for k, v in payload.items() if k != "message_thread_id"}
    failure = result = None
    try:
        result = _post(token, "sendMessage", payload)
        if not result.get("ok"):
            failure = result
    except Exception as exc:
        failure = exc
    if failure is None:
        return result
    if payload.get("message_thread_id") and ops_topics.is_thread_missing(failure):
        new = ops_topics.recreate(ops_topics.topic_of_thread(payload["message_thread_id"]), token)
        retry = {k: v for k, v in payload.items() if k != "message_thread_id"}
        if new:
            retry["message_thread_id"] = new
        return _post(token, "sendMessage", retry)
    if result is not None:
        return result
    raise failure


async def send_photo(photo, caption, *, parse_mode=None, buttons=None, topic=None) -> bool:
    """Photo to the admin through the ops bot ONLY (no fallback here: the caller falls back)."""
    ops_token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    if not ops_token or not admin_id():
        return False
    payload = {"chat_id": admin_id(), "caption": _label(caption)}
    thread = ops_topics.thread_id(_topic(topic, ops_topics.CAN_XU_LY))
    if thread:
        payload["message_thread_id"] = thread
    if parse_mode is not None:
        payload["parse_mode"] = parse_mode
    if buttons:
        payload["reply_markup"] = {"inline_keyboard": [
            [{"text": text, "callback_data": data} for text, data in row] for row in buttons]}
    event_id = await asyncio.to_thread(_event_begin, caption, _topic(topic, ops_topics.CAN_XU_LY))
    payload_markup = _with_detail(payload.get("reply_markup"), _detail_ref() or (event_id and "e%d" % event_id))
    if payload_markup is not None:
        payload["reply_markup"] = payload_markup
    ok = await _send_photo_payload(ops_token, payload, photo)
    await asyncio.to_thread(_event_end, event_id, ok, "" if ok else "TelegramError")
    return ok


async def _send_photo_payload(ops_token, payload, photo) -> bool:
    try:
        result = await asyncio.to_thread(_post_photo, ops_token, payload, bytes(photo))
        failure = None if result.get("ok") else result
    except Exception as exc:
        failure = exc
        result = None
    if failure is not None and payload.get("message_thread_id") and ops_topics.is_thread_missing(failure):
        new = ops_topics.recreate(ops_topics.topic_of_thread(payload["message_thread_id"]), ops_token)
        payload.pop("message_thread_id", None)
        if new:
            payload["message_thread_id"] = new
        try:
            result = await asyncio.to_thread(_post_photo, ops_token, payload, bytes(photo))
        except Exception as exc:
            log.warning("admin_notify: ops photo failed (%s)", type(exc).__name__)
            return False
    elif failure is not None and result is None:
        log.warning("admin_notify: ops photo failed (%s)", type(failure).__name__)
        return False
    return bool(result.get("ok"))


def _broker_token():
    return (os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("BOT_TOKEN")
            or getattr(config, "BOT_TOKEN", "") or "").strip()


def _try_post(token, payload):
    if not token:
        return False, "MissingToken"
    try:
        result = _send_message(token, payload)
        return bool(result.get("ok")), "TelegramError" if not result.get("ok") else ""
    except Exception as exc:
        return False, type(exc).__name__


def send_sync(text, *, parse_mode=None, via="ops", reply_markup=None, topic=None, bot_token=None) -> bool:
    """topic: where the message goes in the ops chat (default: Hệ thống). A message with a callback button still goes
    through the broker bot (its callbacks are answered there), which has no topics, so no thread id is sent."""
    if not admin_id():
        log.warning("admin_notify: ADMIN_TELEGRAM_ID missing")
        return False
    if _has_callback(reply_markup):
        via = "broker"
    # a message that goes through the broker bot (callback buttons) has no ops topic: recorded with topic NULL
    event_id = _event_begin(text, _topic(topic, ops_topics.HE_THONG) if via == "ops" else None)
    reply_markup = _with_detail(reply_markup, _detail_ref() or (event_id and "e%d" % event_id))
    payload = _payload(text, parse_mode, reply_markup, _topic(topic, ops_topics.HE_THONG))
    ops_token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    if via == "ops" and ops_token:
        ok, error = _try_post(ops_token, payload)
        if ok:
            _event_end(event_id, True)
            return True
        fallback, _ = _try_post(bot_token or _broker_token(), payload)
        if fallback:
            log.warning("admin_notify: ops failed (%s), fell back to broker bot", error)
        _event_end(event_id, fallback, error)
        return fallback
    ok, error = _try_post(bot_token or _broker_token(), payload)
    _event_end(event_id, ok, error)
    return ok


def send_ops_sync(text, buttons, topic=None) -> bool:
    """Send an OPSACT message through the ops bot only, with no fallback. Default topic: Cần xử lý."""
    token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    if not token or not admin_id():
        return False
    markup = {"inline_keyboard": [
        [({"text": label, **data} if isinstance(data, dict) else {"text": label, "callback_data": data})
         for label, data in row]
        for row in (buttons or [])
    ]}
    event_id = _event_begin(text, _topic(topic, ops_topics.CAN_XU_LY))
    markup = _with_detail(markup, _detail_ref() or (event_id and "e%d" % event_id))
    payload = _payload(text, reply_markup=markup, topic=_topic(topic, ops_topics.CAN_XU_LY))
    try:
        result = _send_message(token, payload)
        ok = bool(result.get("ok"))
        _event_end(event_id, ok, "" if ok else "TelegramError")
        return ok
    except Exception as exc:
        log.warning("admin_notify: ops action send failed (%s)", type(exc).__name__)
        _event_end(event_id, False, type(exc).__name__)
        return False


async def send(text, *, parse_mode=None, reply_markup=None, bot=None, via="ops", topic=None) -> bool:
    if not admin_id():
        log.warning("admin_notify: ADMIN_TELEGRAM_ID missing")
        return False
    if _has_callback(reply_markup):
        via = "broker"
    event_id = await asyncio.to_thread(_event_begin, text, _topic(topic, ops_topics.HE_THONG) if via == "ops" else None)
    ok = await _send_async(text, parse_mode, reply_markup, bot, via, topic, event_id)
    await asyncio.to_thread(_event_end, event_id, ok, "" if ok else "TelegramError")
    return ok


async def _send_async(text, parse_mode, reply_markup, bot, via, topic, event_id) -> bool:
    # the raw Bot API payload gets the detail button; the python-telegram-bot fallback keeps the caller's markup
    payload = _payload(text, parse_mode, _with_detail(reply_markup, _detail_ref() or (event_id and "e%d" % event_id)),
                       _topic(topic, ops_topics.HE_THONG))
    ops_token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    error = "MissingToken"
    if via == "ops" and ops_token:
        try:
            result = await asyncio.to_thread(_send_message, ops_token, payload)
            if result.get("ok"):
                return True
            error = "TelegramError"
        except Exception as exc:
            error = type(exc).__name__
    if bot is not None:
        kw = {}
        if parse_mode is not None:
            kw["parse_mode"] = parse_mode
        if reply_markup is not None:
            kw["reply_markup"] = reply_markup
        try:
            await bot.send_message(admin_id(), _label(text), **kw)
            ok = True
        except Exception:
            ok = False
    else:
        ok, _ = await asyncio.to_thread(_try_post, _broker_token(), payload)
    if via == "ops" and ops_token and ok:
        log.warning("admin_notify: ops failed (%s), fell back to broker bot", error)
    return ok


def _alert_dir() -> Path:
    explicit = os.environ.get("OPS_ALERT_DIR", "").strip()
    if explicit:
        return Path(explicit)
    db_path = os.environ.get("BOT_DB_PATH", "").strip()
    return (Path(db_path).resolve().parent if db_path else Path.cwd()) / "alerts"


def _marker(key):
    return _alert_dir() / key


def incident(key, text) -> bool:
    if not _KEY.fullmatch(key or ""):
        return False
    path = _marker(key)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
    except FileExistsError:
        return True
    except OSError:
        return False
    with event_scope(kind="incident", ref="incident:" + key,
                     level=_level_of(text) if _level_of(text) != "info" else "warn"):
        sent = send_sync(text)
    if sent:
        return True
    try:
        path.unlink()
    except OSError:
        pass
    return False


def resolve(key, text) -> bool:
    if not _KEY.fullmatch(key or ""):
        return False
    path = _marker(key)
    if not path.exists():
        return True
    with event_scope(kind="resolve", ref="incident:" + key, level="info"):
        sent = send_sync(text)
    if not sent:
        return False
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    return True


def _load_env(path):
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _unit_text(unit, recovered, env):
    if unit == "truenest-backup.service":
        return (f"✅ Sao lưu lên R2 đã chạy lại được ({env})." if recovered else
                f"⚠️ Sao lưu lên R2 thất bại ({env}). Hôm nay chưa có bản sao ngoài VPS. Xem /status trong bot ops.")
    if unit == "truenest-restore-test.service":
        return (f"✅ Thử khôi phục bản sao lưu đã đạt lại ({env})." if recovered else
                f"⚠️ Thử khôi phục bản sao lưu thất bại ({env}): bản trên R2 có thể không dùng được, cần kiểm tay.")
    return (f"✅ Dịch vụ {unit} đã chạy lại được." if recovered else
            f"⚠️ Dịch vụ {unit} chạy lỗi. Xem /logs trong bot ops.")


HTTP_AGENT = "TrueNest-health/1"


def _http_status(url, timeout=5, agent=None) -> int:
    """HTTP status code of a GET. 4xx/5xx return their code; a timeout raises TimeoutError, anything else OSError.
    Sends its own User-Agent: Cloudflare answers 403 to the default "Python-urllib" (measured 10/12 on staging)."""
    request = urllib.request.Request(url, headers={"User-Agent": agent or HTTP_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status)
    except urllib.error.HTTPError as exc:
        return int(exc.code)
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            raise TimeoutError(str(exc.reason)) from exc
        raise OSError(str(exc.reason)) from exc


_LOCAL_HEALTH = ("http://127.0.0.1:", "http://localhost:")


def _web_health_urls(registry, env):
    """Health URLs of this env's web services; only local addresses are ever returned."""
    try:
        import tomllib
        with open(registry, "rb") as f:
            data = tomllib.load(f)
    except (OSError, ValueError, ImportError):
        return []
    return [s["health"] for s in data.get("service", [])
            if s.get("kind") == "web" and s.get("env") == env
            and isinstance(s.get("health"), str) and s["health"].startswith(_LOCAL_HEALTH)]


def _check_web(registry, env):
    """Two failed checks in a row (about 4 minutes) make a web-down incident; one pass resolves it."""
    urls = _web_health_urls(registry, env)
    if not urls:
        return
    reason = ""
    for url in urls:
        try:
            code = _http_status(url, 5)
            if code != 200:
                reason = f"mã HTTP {code}"
        except TimeoutError:
            reason = "hết giờ chờ 5 giây"
        except OSError:
            reason = "không kết nối được"
        if reason:
            break
    key = f"web-down:{env}"
    counter = _alert_dir() / f"web-fail-{env}.count"
    if not reason:
        try:
            counter.unlink()
        except FileNotFoundError:
            pass
        resolve(key, f"✅ Web/mini app đã phản hồi lại ({env}).")
        return
    try:
        fails = int(counter.read_text(encoding="utf-8")) + 1
    except (OSError, ValueError):
        fails = 1
    try:
        counter.parent.mkdir(parents=True, exist_ok=True)
        counter.write_text(str(fails), encoding="utf-8")
    except OSError:
        pass
    if fails >= 2:
        incident(key, f"🚨 Web/mini app không phản hồi ({env}) 2 lần kiểm liền (khoảng 4 phút): {reason}."
                      " Xem /status trong bot ops.")


def _check(args):
    from tgkit import bot_health
    env = args.env or os.environ.get("TRUENEST_ENV") or "prod"
    if getattr(args, "registry", None):
        _check_web(args.registry, env)
    states = [bot_health.status(kind, directory=args.health_dir) for kind in ("broker", "renter")]
    key = f"bots-down:{env}"
    if all(s["known"] and s["delayed"] for s in states):
        incident(key, f"🚨 Cả bot môi giới và bot khách đều im hơn 5 phút ({env}). Không bot nào tự báo được; xem /status trong bot ops.")
    elif any(s["known"] and not s["delayed"] for s in states):
        resolve(key, f"✅ Ít nhất một bot đã chạy lại ({env}); bot nào còn im sẽ được báo riêng.")
    if not args.backup_ok:
        return True
    ok_path = Path(args.backup_ok)
    stale_key = f"backup-stale:{env}"
    since = _alert_dir() / f"backup-watch-{env}.since"
    enabled = bool(args.backup_enabled_if) and all(Path(p).exists() for p in args.backup_enabled_if)
    hours = args.backup_max_hours
    if ok_path.exists():
        try:
            since.unlink()
        except FileNotFoundError:
            pass
        if time.time() - ok_path.stat().st_mtime > hours * 3600:
            incident(stale_key, f"⚠️ Chưa có bản sao lưu R2 mới trong {hours:g} giờ qua ({env}): lịch sao lưu có thể không chạy.")
        else:
            resolve(stale_key, f"✅ Sao lưu R2 đã có bản mới ({env}).")
    elif not enabled:
        try:
            since.unlink()
        except FileNotFoundError:
            pass
    else:
        since.parent.mkdir(parents=True, exist_ok=True)
        if not since.exists():
            since.write_text(str(time.time()), encoding="utf-8")
        else:
            try:
                age = time.time() - float(since.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                age = 0
            if age > hours * 3600:
                incident(stale_key, f"⚠️ Đã bật sao lưu hơn {hours:g} giờ mà chưa có bản sao lưu R2 nào ({env}).")
    return True


def _parser():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", action="append", default=[])
    sub = parser.add_subparsers(dest="command", required=True)
    send_p = sub.add_parser("send"); send_p.add_argument("--text", required=True); send_p.add_argument("--html", action="store_true")
    for name in ("incident", "resolve"):
        p = sub.add_parser(name); p.add_argument("key"); p.add_argument("--text", required=True)
    for name in ("unit-failed", "unit-ok"):
        p = sub.add_parser(name); p.add_argument("unit")
    check = sub.add_parser("check")
    check.add_argument("--env", default="")
    check.add_argument("--health-dir")
    check.add_argument("--backup-ok")
    check.add_argument("--backup-max-hours", type=float, default=30)
    check.add_argument("--backup-enabled-if", action="append", default=[])
    check.add_argument("--registry")
    return parser


def main(argv=None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit:
        return 2
    for path in args.env_file:
        _load_env(path)
    env = getattr(args, "env", "") or os.environ.get("TRUENEST_ENV") or "prod"
    if args.command == "send":
        ok = send_sync(args.text, parse_mode="HTML" if args.html else None)
    elif args.command == "incident":
        ok = incident(args.key, args.text)
    elif args.command == "resolve":
        ok = resolve(args.key, args.text)
    elif args.command in ("unit-failed", "unit-ok"):
        recovered = args.command == "unit-ok"
        fn = resolve if recovered else incident
        ok = fn(f"unit:{args.unit}", _unit_text(args.unit, recovered, env))
    else:
        ok = _check(args)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
