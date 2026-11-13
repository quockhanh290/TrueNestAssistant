"""Assertions and local HTTP bridge used only by the smoke scenarios."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import asyncio
from contextlib import contextmanager
from functools import wraps
import json
import threading
import uuid
from http.client import HTTPConnection

import db


def check(condition, step, reason):
    if not condition:
        raise AssertionError(f"{step}: {reason}")

def message_texts(sim, start=0):
    return [m.get("text", "") for m in sim.bot.outbox[start:]]

def button_labels(sim, start=0):
    labels = []
    for item in sim.bot.outbox[start:]:
        for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
            labels.extend(button.text for button in row)
    return labels

def expect_reply(sim, phrase, step, start=0):
    check(any(phrase.casefold() in text.casefold() for text in message_texts(sim, start)),
          step, f"thiếu mảnh trả lời {phrase!r}; actual={message_texts(sim, start)!r}")

def expect_button(sim, label, step, start=0):
    check(label in button_labels(sim, start), step,
          f"thiếu nút {label!r}; actual={button_labels(sim, start)!r}")

def expect_row(row, values, step):
    check(row is not None, step, "không có database row")
    for field, expected in values.items():
        check(row.get(field) == expected, f"{step}.{field}",
              f"expected={expected!r}, actual={row.get(field)!r}")


def periodic_messages(messages):
    """Return only the morning/midday/evening periodic digest messages."""
    return [message for message in messages
            if message.get("kind") in {"morning", "midday", "evening"}]


def counters(sim):
    from scripts.e2e.seed_data import snapshot
    return {"taps": len(sim.bot.taps), "messages": len(sim.bot.outbox),
            "db": snapshot(sim.db_path)}


def result(code, checks, sim, before):
    start = before if isinstance(before, dict) else {}
    messages = sim.bot.outbox[start.get("messages", 0):]
    from scripts.e2e.seed_data import snapshot
    after = snapshot(sim.db_path)
    prior = start.get("db", {})
    return {"code": code, "steps": checks, "data": "không mất dữ liệu" if after == prior else "dữ liệu thay đổi theo bước",
            "taps": len(sim.bot.taps) - start.get("taps", 0),
            "messages": len(messages), "max_buttons": sim.bot.max_buttons(messages), "errors": 0}


def run_server():
    import webapp.server as server
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, thread, f"http://127.0.0.1:{srv.server_address[1]}"


def stop_server(srv, thread):
    srv.shutdown(); srv.server_close(); thread.join(timeout=5)


def api_json(base, method, path, body, uid, token="123456:SIMULATION-ONLY"):
    from scripts.e2e.api_client import signed_init_data
    import time
    data = None if body is None else json.dumps(body).encode()
    req = __import__("urllib.request", fromlist=["Request"]).Request(
        base + path, data=data, method=method,
        headers={"Content-Type": "application/json", "X-Telegram-Init-Data": signed_init_data(uid, token, time.time()),
                 "Idempotency-Key": f"e2e-{uid}-{uuid.uuid4().hex}"})
    try:
        with __import__("urllib.request", fromlist=["urlopen"]).urlopen(req, timeout=5) as response:
            return response.status, json.loads(response.read().decode())
    except Exception as exc:
        if hasattr(exc, "read"):
            try:
                return getattr(exc, "code", 0), json.loads(exc.read().decode())
            except Exception:
                pass
        return getattr(exc, "code", 0), str(exc)


def pub(base, method, path, body=None, ip="198.51.100.10"):
    """Call a public /s/ route without Telegram initData."""
    data = None if body is None else json.dumps(body).encode()
    req = __import__("urllib.request", fromlist=["Request"]).Request(
        base + path, data=data, method=method,
        headers={"Content-Type": "application/json", "CF-Connecting-IP": ip})
    try:
        with __import__("urllib.request", fromlist=["urlopen"]).urlopen(req, timeout=5) as response:
            return response.status, dict(response.headers), response.read().decode()
    except Exception as exc:
        text = ""
        if hasattr(exc, "read"):
            try: text = exc.read().decode()
            except Exception: pass
        return getattr(exc, "code", 0), dict(getattr(exc, "headers", {}) or {}), text


def call(coro):
    return asyncio.run(coro)


def send_listing(sim, uid, text, photos=("e2e-photo-1",), *, flush=True):
    """Drive the same text -> photo -> debounce sequence as Telegram."""
    sim.bot.text(uid, text)
    for photo in photos:
        sim.bot.photo(uid, photo)
    if flush:
        sim.bot.flush_buffers(uid)
        if "✅ Đủ rồi, xử lý đi" in button_labels(sim):
            sim.bot.tap_label(uid, "✅ Đủ rồi, xử lý đi")


def send_forward_album(sim, uid, files, caption, origin):
    """Send one forwarded Telegram album through the real photo handler."""
    media_group_id = f"e2e-forward-{uuid.uuid4().hex}"
    for index, file_id in enumerate(files):
        sim.bot.photo(uid, file_id,
                      caption=caption if index == 0 else None,
                      media_group_id=media_group_id,
                      forward_origin=origin,
                      photo_sizes=4)
        sim.bot.advance(0.3)
    return media_group_id


def reset_product_state():
    """Clear process-local product state between isolated scenarios."""
    import bot
    from intake import feat_intake
    from core import utils
    from scripts.e2e.fake_telegram import cancel_background_tasks
    cancel_background_tasks()
    for module, names in ((utils, ("_buffers", "_media_groups", "_addphoto_pending")),
                          (feat_intake, ("_buffers", "_media_groups", "_addphoto_pending")),
                          (bot, ("_last_seen_writes",))):
        for name in names:
            value = getattr(module, name, None)
            if hasattr(value, "clear"):
                value.clear()


@contextmanager
def local_post_translator():
    """Provide deterministic post translation for scenarios that need EN."""
    from unittest.mock import patch

    def fake_translate(text, target_lang, source_lang="vi", force=False):
        return "Near the beach, quiet" if target_lang == "en" else text

    with patch("ai.translate.translate", side_effect=fake_translate):
        yield


def with_local_post_translator(func):
    """Scope the deterministic translator to one complete scenario."""
    @wraps(func)
    def wrapped(*args, **kwargs):
        with local_post_translator():
            return func(*args, **kwargs)
    return wrapped


def truenest_debt_deal(uid, client_id, name, commission_vnd, closed_at):
    """DEAL30 (owner 07/11): only a deal whose renter came from TrueNest owes the 30% fee, so the debt scenarios
    give the client card a released TrueNest contact (the state renter_schedule.confirm leaves) and switch the fee on."""
    import os
    import sqlite3
    import time
    from contextlib import closing
    from core import config
    import db.renter as renter_db
    os.environ["TRUENEST_FEE_ENABLED"] = "true"
    path = os.environ.get("BOT_DB_PATH") or config.DB_PATH
    renter_db.migrate(path)
    now = time.time()
    rid = "rr:" + uuid.uuid4().hex[:12]
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status,"
                     " created_at, expires_at, contact_channel) VALUES (?,?,?,?,?,?,?,?,?)",
                     (rid, 88000000 + uuid.uuid4().int % 100000, name, "0977000111", "en", "chosen",
                      now - 3600, now + 7 * 86400, "phone"))
        conn.execute("INSERT INTO renter_contact_intents (request_id, broker_id, status, created_at,"
                     " client_id, contact_released_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                     (rid, uid, "booked", now - 1800, client_id, now - 600, now - 600))
        conn.commit()
    return db.create_deal(uid, client_id=client_id, client_name=name, commission_vnd=commission_vnd,
                          closed_at=closed_at)
