"""RAWDESC in the mini app, through the real webapp.server routes (code-spec 4.4-4.6).

server.py and api2.js stay unchanged: the existing routes are reused
  GET  /api/listing/<id>                      -> adds can_rewrite_description (bool)
  GET  /api/post/<id>/description-preview     -> the AI rewrite from the source, NOT saved (form fills the box)
  POST /api/post/<id>/use-as-description      -> 400 "removed" (button "Dùng làm mô tả căn" is gone)
  GET  /api/post/<id>?lang=vi                 -> can_use_as_description always false"""
import hashlib
import hmac
import http.client
import json
import threading
import time
from urllib.parse import urlencode

import pytest

from rawdesc_harness import BROKER, GOOD, OTHER, RAW_EN, RAW_SHORT, http_error, need, world  # noqa: F401

BOT_TOKEN = "222222:RAWDESC_TEST_TOKEN"


def _init(uid):
    data = {"auth_date": str(int(time.time())), "query_id": "AAH_rawdesc",
            "user": json.dumps({"id": uid, "first_name": "T"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


@pytest.fixture
def app(world, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]

    def call(method, path, uid=BROKER, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            headers = {"Content-Type": "application/json", "X-Telegram-Init-Data": _init(uid)}
            if method in ("POST", "PUT"):
                headers["Idempotency-Key"] = f"rawdesc-{time.monotonic_ns()}"
            conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            return res.status, (json.loads(raw) if raw else {})
        finally:
            conn.close()
    world.call = call
    yield world
    srv.shutdown()
    srv.server_close()


def test_listing_payload_says_when_rewrite_is_available(app):
    need("db.rawdesc")
    full, short = app.listing(), app.listing(raw=RAW_SHORT)
    s1, d1 = app.call("GET", f"/api/listing/{full}")
    s2, d2 = app.call("GET", f"/api/listing/{short}")
    assert s1 == 200 and d1.get("can_rewrite_description") is True, d1.get("can_rewrite_description")
    assert s2 == 200 and d2.get("can_rewrite_description") is False
    assert app.ai.calls == [], "opening a listing must never spend an AI call"


def test_preview_returns_rewrite_without_saving(app):
    need("db.rawdesc")
    lid = app.listing(description="Mô tả cũ.")
    status, data = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    assert status == 200, data
    assert GOOD[0] in data.get("description", ""), data
    assert app.desc(lid) == "Mô tả cũ."


def test_preview_other_broker_404_no_ai(app):
    need("db.rawdesc")
    lid = app.listing()
    status, _ = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi", uid=OTHER)
    assert status == 404 and app.ai.calls == []


@pytest.mark.parametrize("case", ["ai_down", "short", "flag_off"])
def test_preview_failure_is_400_with_vietnamese_reason(app, monkeypatch, case):
    """R14: never 500.  Not 502 either: the app reloads itself on 502 (SALEFIX 04/11)."""
    need("db.rawdesc")
    if case == "ai_down":
        app.ai.reply = http_error(500)
    if case == "flag_off":
        monkeypatch.setenv("DESC_AI", "0")
    lid = app.listing(raw=RAW_SHORT if case == "short" else RAW_EN)
    status, data = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    assert status == 400, (status, data)
    assert data.get("error_vi") and any(ch in data["error_vi"] for ch in "ăâêôơưđ"), data


def test_use_as_description_route_is_removed(app):
    lid = app.listing(description="Mô tả cũ.")
    status, data = app.call("POST", f"/api/post/{lid}/use-as-description", body={"lang": "vi"})
    assert status == 400 and data.get("error") == "removed", (status, data)
    assert app.desc(lid) == "Mô tả cũ."


def test_post_screen_never_offers_use_as_description(app):
    from db import listing_rules
    lid = app.listing(description="")
    assert listing_rules.generate_post_for(BROKER, lid, "vi")["ok"]
    app.db.save_post(lid, app.db.get_saved_post(lid, "vi") + "\n\nBan công rộng, nắng sớm dịu.", "vi")
    status, data = app.call("GET", f"/api/post/{lid}?lang=vi")
    assert status == 200 and data.get("can_use_as_description") is False, data


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: bot saves only a previewed draft; descsrc test_bot_and_web_drafts_are_the_same_text")
def test_bot_and_web_give_the_same_text(app):
    """Bot = web (feedback-bot-web-parity): one shared function writes the candidate."""
    import asyncio
    from types import SimpleNamespace
    from listings import feat_write
    from rawdesc_harness import Query
    need("db.rawdesc")
    lid = app.listing(description="")
    _, web = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    q = Query(BROKER, f"postdescok:{lid}")
    asyncio.run(feat_write.on_post_use_as_description_confirm(SimpleNamespace(callback_query=q), SimpleNamespace(user_data={})))
    assert web.get("description") and web["description"] == app.desc(lid), (web, app.desc(lid))
