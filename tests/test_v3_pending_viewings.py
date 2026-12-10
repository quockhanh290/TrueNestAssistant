"""PENDVIEW acceptance (spec docs/design/v3-pending-viewings-spec-2026-11-23.md, Khanh chose A on 23/11).

Written BEFORE the code, on main b00ef1a6: every test here is red because a renter-app viewing request
(renter_contact_intents.status='pending') is listed nowhere in the broker app, the share-page request has no
source label, Today has no "N yêu cầu chờ chốt" row, the hub has no Lịch xem row, and the bot buttons
"Chốt giờ" / "Xem chi tiết" do not open /viewings?tab=pending.

Three layers: API through the real HTTP routes (parity_helpers.web_call), the v3 UI through the repo's Node DOM
driver (the same one tests/test_v3_n5.py and tests/test_v3_n1.py use), and the two bot messages.
"""
import asyncio
import json
import re
import sqlite3
import time
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import db
import parity_helpers
import test_v3_n1 as n1
import test_v3_n5 as n5
from core import config
from db import renter, vntime
from db.core import connect

needs_node = n1.needs_node
A, B = 77401, 77402
DAY = 86400
TARGET_RE = re.compile(r"^https://x\.example/v3/viewings\?tab=pending$")


# ----------------------------------------------------------------------------- API fixtures
@pytest.fixture
def two_brokers():
    import os
    if os.path.exists(config.DB_PATH):
        import tempfile
        tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
        if not os.path.normcase(os.path.realpath(config.DB_PATH)).startswith(tmp_root + os.sep):
            raise RuntimeError("refusing to reset a DB outside the temp dir: %s" % config.DB_PATH)
        os.remove(config.DB_PATH)
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), "Broker %d" % broker)
        db.update_broker(broker, tier="pro")


def _renter_request(broker, name="Khách An", status="pending", slots=(2, 3), renter_id=771401):
    """A renter-app request: one intent row for `broker` (+ the slots the renter offered)."""
    now = time.time()
    rid = renter.create_request(renter_id, name, {}, "", now=now - 60, expires_at=now + 30 * DAY)
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at) VALUES (?,?,?,?)",
                     (rid, broker, status, now - 30))
        for d in slots:
            conn.execute("INSERT INTO renter_availability(request_id,slot_at) VALUES (?,?)",
                         (rid, int(now // 3600 * 3600) + d * DAY))
        conn.commit()
    return rid


def _share_pending(broker, name="Chị Lan", days=2):
    """A share-page booking: db.create_viewing(status='pending') is what handle_booking writes."""
    cid = db.create_client(broker, name=name)
    return db.create_viewing(broker, client_id=cid, client_name=name,
                             scheduled_at=int(time.time() // 3600 * 3600) + days * DAY, status="pending")


def _viewings(broker, scope="all"):
    status, body = parity_helpers.web_call("GET", "/api/viewings?scope=" + scope, None, broker)
    assert status == 200, body
    return body


def _by_id(body):
    return {v["id"]: v for v in body["viewings"]}


# ----------------------------------------------------------------------------- 1. API: /api/viewings
def test_api_lists_pending_renter_request_with_source_and_pick_target(two_brokers):
    rid = _renter_request(A)
    row = _by_id(_viewings(A)).get(rid)
    assert row, "yêu cầu của khách thuê (renter_contact_intents pending) phải có trong /api/viewings"
    assert row["status"] == "pending" and row["source"] == "renter"
    assert "Khách thuê" in row["source_label"]
    assert row["client_name"] == "Khách An"
    assert row["target"] == "/pick/" + rid, "màn chốt giờ hiện có giữ nguyên, dòng chỉ trỏ tới nó"
    assert row["scheduled_at"], "scheduled_at = khung giờ sớm nhất khách đề xuất"


def test_api_share_pending_viewing_has_share_source_and_viewing_target(two_brokers):
    vid = _share_pending(A)
    row = _by_id(_viewings(A)).get(vid)
    assert row and row["status"] == "pending"
    assert row["source"] == "share" and "Trang giới thiệu căn" in row["source_label"]
    assert row["target"] == "/viewings/" + vid


def test_api_scheduled_viewing_is_broker_source_without_label(two_brokers):
    cid = db.create_client(A, name="Anh Minh")
    vid = db.create_viewing(A, client_id=cid, client_name="Anh Minh",
                            scheduled_at=int(time.time() // 3600 * 3600) + 2 * DAY)
    row = _by_id(_viewings(A)).get(vid)
    assert row and row["source"] == "broker" and row["source_label"] == ""


def test_api_pending_count_counts_both_sources_only_for_the_caller(two_brokers):
    _renter_request(A, name="Khách An")
    _share_pending(A)
    _renter_request(B, name="Khách Bình", renter_id=771402)          # another broker's request
    _renter_request(A, name="Đã chốt", status="booked", renter_id=771403)
    _renter_request(A, name="Đã từ chối", status="declined", renter_id=771404)
    body = _viewings(A)
    assert body["pending_count"] == 2, body.get("pending_count")
    pend = [v for v in body["viewings"] if v["status"] == "pending"]
    assert sorted(v["source"] for v in pend) == ["renter", "share"]
    assert all(v["client_name"] != "Khách Bình" for v in body["viewings"])
    assert _viewings(B)["pending_count"] == 1


def test_api_pending_renter_request_is_upcoming_not_past(two_brokers):
    rid = _renter_request(A)
    assert rid in _by_id(_viewings(A, "upcoming"))
    assert rid not in _by_id(_viewings(A, "past"))


# ----------------------------------------------------------------------------- 2. API: /api/today
def _today(broker):
    status, body = parity_helpers.web_call("GET", "/api/today", None, broker)
    assert status == 200, body
    return body


def test_today_has_pending_row_first_with_count_and_tab_target(two_brokers):
    _renter_request(A)
    _share_pending(A)                       # 2 days ahead: not in today's slots, so only this row can report it
    body = _today(A)
    first = body["today_items"][0]
    assert first["kind"] == "pending_viewings", body["today_items"]
    assert first["count"] == 2 and first["label"].startswith("2 ")
    assert "chờ chốt" in first["label"]
    assert first["target"] == "/viewings?tab=pending"
    assert body["counts"]["viewings_pending"] == 2


def test_today_has_no_pending_row_when_nothing_waits(two_brokers):
    _renter_request(A, status="booked")
    body = _today(A)
    assert all(i["kind"] != "pending_viewings" for i in body["today_items"])
    assert body["counts"]["viewings_pending"] == 0, "khoá luôn có mặt, kể cả khi 0"


def test_today_pending_row_never_pushed_out_by_lower_priority_rows(two_brokers):
    """Giữ một chỗ như canxem: có thêm dòng tin cũ/theo dõi thì tổng vẫn ≤ 3 và dòng chờ chốt vẫn ở đó."""
    _renter_request(A)
    for i in range(4):
        db.create_listing(A, status="submitted", parsed={"bedrooms": 2, "district": "Sơn Trà", "street": "Đường %d" % i})
    items = _today(A)["today_items"]
    assert len(items) <= 3
    assert [i["kind"] for i in items].count("pending_viewings") == 1 and items[0]["kind"] == "pending_viewings"


# ----------------------------------------------------------------------------- 3. v3 UI: /viewings
NOWS = n5.NOW
RENTER_ROW = {"id": "rr:abc123", "client_id": None, "client_name": "Khách An", "listing_ids": [], "listing_titles": [],
              "scheduled_at": NOWS + 2 * DAY, "status": "pending", "status_vi": "Chờ xác nhận", "notes": "",
              "source": "renter", "source_label": "Khách thuê", "target": "/pick/rr:abc123", "request_id": "rr:abc123"}
SHARE_ROW = dict(n5.V_PEND, source="share", source_label="Trang giới thiệu căn", target="/viewings/v1")
SCHED_ROW = dict(n5.V_SCHED, source="broker", source_label="", target="/viewings/v2")
PEND_REPLIES = {"/api/viewings": {"viewings": [RENTER_ROW, SHARE_ROW, SCHED_ROW], "awaiting_feedback": [],
                                  "pending_count": 2}}
PEND_TAB = [{"click": '@[data-tab="pending"]'}]


def _go_targets(html):
    return {a for a in n5.attr_vals(html, "data-go")}


@needs_node
def test_ui_pending_tab_merges_both_sources_with_labels_and_right_targets(tmp_path):
    r = n5.v3(tmp_path, "/viewings", replies=PEND_REPLIES, steps=PEND_TAB)
    assert all(a["hit"] for a in r["afters"]), "thiếu tab data-tab=pending"
    html = n5.last(r)["html"]
    ids = set(n5.attr_vals(html, "data-viewing"))
    assert {"rr:abc123", "v1"} <= ids and "v2" not in ids, ids
    text = n5.text_of(html) if hasattr(n5, "text_of") else html
    assert "Khách thuê" in text and "Trang giới thiệu căn" in text, "mỗi dòng chờ chốt phải có nhãn nguồn"
    go = _go_targets(html)
    assert "/pick/rr:abc123" in go, "dòng khách thuê phải đi tới /pick/<id>, không phải /viewings/rr:..."
    assert "/viewings/v1" in go
    assert not any(g.startswith("/viewings/rr") for g in go)


@needs_node
def test_ui_query_tab_pending_opens_the_pending_tab_directly(tmp_path):
    r = n5.v3(tmp_path, "/viewings?tab=pending", replies=PEND_REPLIES)
    ids = set(n5.attr_vals(r["html"], "data-viewing"))
    assert "rr:abc123" in ids and "v2" not in ids, "?tab=pending phải mở thẳng tab Chờ chốt: %s" % sorted(ids)
    sel = re.search(r'data-tab="pending"[^>]*aria-selected="(\w+)"', r["html"])
    assert sel and sel.group(1) == "true"


@needs_node
def test_ui_unknown_tab_value_falls_back_to_upcoming(tmp_path):
    """GUARD (xanh sẵn trên main, phải giữ xanh): thêm đọc ?tab= không được làm giá trị lạ mở tab sai."""
    r = n5.v3(tmp_path, "/viewings?tab=zzz", replies=PEND_REPLIES)
    ids = set(n5.attr_vals(r["html"], "data-viewing"))
    assert "v2" in ids and "rr:abc123" not in ids, sorted(ids)


# ----------------------------------------------------------------------------- 4. v3 UI: hub
def _hub(tmp_path, pending, items=()):
    today = dict(n1.EMPTY_REPLIES["/api/today"], today_items=list(items), counts={"viewings_pending": pending})
    return n1.scan(n1.render(tmp_path, "/", mode="data", replies={"/api/today": today})["html"])


@needs_node
def test_hub_has_lich_xem_nav_row_with_pending_count(tmp_path):
    s = _hub(tmp_path, 3)
    rows = [t for g, t in s.goes if g == "/viewings" and "Lịch xem" in t]
    assert len(rows) == 1, "trang chính phải có đúng một dòng điều hướng Lịch xem → /viewings: %s" % s.goes
    assert "3" in rows[0] and "chờ chốt" in rows[0], rows[0]


@needs_node
def test_hub_lich_xem_row_has_no_pending_text_when_none(tmp_path):
    s = _hub(tmp_path, 0)
    rows = [t for g, t in s.goes if g == "/viewings" and "Lịch xem" in t]
    assert len(rows) == 1 and "chờ chốt" not in rows[0], rows


@needs_node
def test_hub_today_pending_row_opens_the_pending_tab(tmp_path):
    """GUARD (xanh sẵn trên main, phải giữ xanh): hub vẽ dòng Hôm nay theo `target` do máy chủ gửi, kể cả có `?tab=`."""
    item = {"kind": "pending_viewings", "label": "3 yêu cầu chờ chốt", "sub": "Khách đã gửi giờ xem, chờ bạn xác nhận",
            "target": "/viewings?tab=pending", "count": 3}
    s = _hub(tmp_path, 3, items=[item])
    rows = [t for g, t in s.goes if g == "/viewings?tab=pending"]
    assert len(rows) == 1 and ("Chờ chốt" in rows[0] and rows[0].startswith("3"))   # HUBSLIM 10/12: o dem so thay dong chu, s.goes


# ----------------------------------------------------------------------------- 5. bot buttons
def _web_app_urls(markup):
    return [(b.text, b.web_app.url) for row in markup.inline_keyboard for b in row if getattr(b, "web_app", None)]


@pytest.fixture
def v3_urls(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", "https://x.example")


def test_bot_chot_gio_button_opens_viewings_pending_tab(monkeypatch, v3_urls):
    from db import send_queue
    from renter import feat_renter_dispatch as dispatch
    from renter import renter_schedule
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))

    async def fake_due(sender):
        await sender(7, {"request_id": "rr:abc123", "listing_count": 1})
        return 1

    monkeypatch.setattr(send_queue, "send_due", fake_due)
    monkeypatch.setattr(renter_schedule, "broker_lines", lambda conn, request_id, broker_id: [])
    monkeypatch.setattr("db.core.connect", lambda *a, **k: sqlite3.connect(":memory:"))
    asyncio.run(dispatch.send_tick(ctx))
    urls = _web_app_urls(sent.await_args.kwargs["reply_markup"])
    assert urls, "tin gửi môi giới phải có nút mở app"
    main = [u for text, u in urls if "step=homes" not in u]
    assert main and all(TARGET_RE.match(u) for u in main), \
        "nút Chốt giờ phải mở /viewings?tab=pending (v3), đang là: %s" % main


def test_bot_share_booking_detail_button_opens_viewings_pending_tab(monkeypatch, v3_urls):
    from reminders import feat_notify
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs", lambda broker: {"notify_booking": True})
    asyncio.run(feat_notify.notify_new_booking(ctx, 7, {
        "name": "Mai", "phone": "0906", "listing_id": "legacy-no-table",
        "preferred_date": "2026-10-24", "viewing_id": "vw:empty"}))
    markup = sent.await_args.kwargs["reply_markup"]
    callbacks = [b.callback_data for row in markup.inline_keyboard for b in row if getattr(b, "callback_data", None)]
    assert {"vw:cf:vw:empty", "vw:rs:vw:empty", "vw:dc:vw:empty"} <= set(callbacks), "ba nút xử lý giữ nguyên"
    urls = _web_app_urls(markup)
    # APPLINK2 (Khanh 29/11) replaces spec 23/11 mục 4 for this button: v3 opens this very viewing
    # (/viewings/:id); the pending tab stays the target without a viewing id and in v2 (tests/test_applink2.py).
    assert [u for _t, u in urls if u == "https://x.example/v3/viewings/vw:empty"], \
        "nút Xem chi tiết phải mở /viewings/vw:empty, đang là: %s" % urls
