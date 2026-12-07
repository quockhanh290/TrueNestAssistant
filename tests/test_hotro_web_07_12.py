"""HOTRO 07/12, đặc tả review-06-12/hotro-dac-ta.md mục 8 (ý 12, 13, 17 phần API) + Idempotency-Key, qua webapp.server thật
(chữ ký initData thật, harness ADMINBROKERS/PILOTBUG). Mỗi test một bản sao cơ sở dữ liệu."""
import pathlib
import re
import sqlite3
import sys
import time
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "pilotbug"))
from pb_harness import http_call, template_db, pworld, web_server, papp, OpsSpy  # noqa: E402,F401

from db import support  # noqa: E402

BANNED = 7781


@pytest.fixture
def app(papp, monkeypatch):
    from adminbrokers_harness import OTHER
    papp.world.broker(BANNED, "Người Bị Khoá", seen=time.time() - 60)
    with closing(sqlite3.connect(papp.world.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, banned, created_at, updated_at) "
                     "VALUES (?,3,1,0,0)", (BANNED,))
        conn.commit()
    monkeypatch.setattr(support, "is_outside_group", lambda _bid: False)
    papp.ops = OpsSpy(monkeypatch)
    papp.other = OTHER
    return papp


def init_for(uid):
    from adminbrokers_harness import BROKER_TOKEN, sign_init_data
    return sign_init_data(BROKER_TOKEN, uid)


def call(app, method, path, uid, body=None):
    return http_call(app.port, method, path, init_for(uid), body)[:2]


def test_banned_broker_opens_a_ticket_but_not_a_listing(app):
    st, data = call(app, "POST", "/api/support", BANNED, {"category": "goi", "text": "Em không vi phạm, xin mở lại"})
    assert st == 201 and data["category"] == "khoa", data
    st, mine = call(app, "GET", "/api/support", BANNED)
    assert st == 200 and [t["id"] for t in mine["items"]] == [data["id"]]
    st, err = call(app, "POST", "/api/listings", BANNED, {"text": "Căn 2PN Hải Châu 8 triệu"})
    assert st == 403 and err["error"] == "account_blocked"
    assert err["error_vi"] == "Tài khoản đang bị khoá hoặc tạm khoá, chưa thao tác này được. Gõ /hotro trong chat bot để được hỗ trợ."
    st, _ = call(app, "GET", "/api/listings", BANNED)
    assert st == 403                                            # chỉ /api/support* được miễn
    st, two = call(app, "POST", "/api/support", BANNED, {"category": "khoa", "text": "Yêu cầu thứ hai khi còn mở"})
    assert st == 429 and two["error"] == "open_limit"


def test_other_brokers_ticket_is_404_and_admin_route_refuses_brokers(app):
    t = support.create_ticket(app.other, "khac", "Câu hỏi của môi giới khác")
    st, _ = call(app, "GET", f"/api/support/{t['id']}", BANNED)
    assert st == 404
    st, _ = call(app, "POST", f"/api/support/{t['id']}/messages", BANNED, {"text": "Chen vào yêu cầu người khác"})
    assert st == 404
    st, _ = call(app, "GET", "/api/admin/support", app.other)
    assert st == 403


def test_bot_ticket_shows_in_the_app_and_app_ticket_says_from_app(app):
    from adminbrokers_harness import ADMIN
    bot_t = support.create_ticket(app.other, "lich", "Bot nhắc sai giờ xem", source="bot")
    st, web_t = call(app, "POST", "/api/support", app.other, {"category": "app", "text": "Màn Dashboard ghi 0 căn",
                                                            "screen": "/dashboard"})
    assert st == 201
    st, mine = call(app, "GET", "/api/support", app.other)
    got = {t["id"]: t["source"] for t in mine["items"]}
    assert got == {bot_t["id"]: "bot", web_t["id"]: "webapp"}
    o1 = app.ops.wait(lambda m: m["text"].startswith(f"🆘 Yêu cầu #{web_t['id']} · Mini app hiển thị sai"))
    assert o1 and "\nTừ: app, màn /dashboard\n" in o1[0]["text"] and o1[0]["topic"] == "ho_tro"
    st, adm = call(app, "GET", "/api/admin/support?status=all", ADMIN)
    assert st == 200 and adm["counts"]["all"] == 2
    st, rep = call(app, "POST", f"/api/admin/support/{web_t['id']}", ADMIN, {"reply": "Em sửa rồi ạ"})
    assert st == 200 and rep["status"] == "replied"
    st, one = call(app, "GET", f"/api/support/{web_t['id']}", app.other)
    assert [e["text"] for e in one["thread"]] == ["Màn Dashboard ghi 0 căn", "Em sửa rồi ạ"]


def test_writes_need_idempotency_key(app):
    import http.client
    import json
    conn = http.client.HTTPConnection("127.0.0.1", app.port, timeout=30)
    try:
        conn.request("POST", "/api/support", body=json.dumps({"category": "khac", "text": "Thiếu khoá chống gửi lặp"}),
                     headers={"Content-Type": "application/json", "X-Telegram-Init-Data": init_for(app.other)})
        res = conn.getresponse()
        res.read()
    finally:
        conn.close()
    assert res.status in (400, 428)
    assert not support.list_mine(app.other)


def test_client_sends_idempotency_key_on_every_support_write():
    src = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    for name in ("createSupport", "addSupportMessage", "updateAdminSupport"):
        line = re.search(name + r": function[^\n]+", src).group(0)
        assert "'Idempotency-Key'" in line, line


def test_support_page_has_no_hex_and_no_direct_fetch():
    src = (ROOT / "webapp" / "static" / "v3" / "pages-support.js").read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src)
    assert "fetch(" not in src and "window.Telegram" not in src and "location.search" not in src
    for route in ("'/support'", "'/support/new'", "'/support/:id'", "'/admin/support'", "'/admin/support/:id'"):
        assert "App.route(" + route in src, route
