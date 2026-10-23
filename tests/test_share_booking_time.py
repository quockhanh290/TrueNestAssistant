"""RS8 share booking time, rollback, and client-filter parity checks."""
import asyncio
import datetime as dt

import pytest

import config
import db
import db.client_rules as client_rules
from db import share as share_db
from db import vntime
import feat_clients
import webapp.server as public_server
from parity_helpers import bot_call, snapshot, web_call


BROKER = 90801


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    """Keep this module's public POSTs from leaking rate-limit buckets."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "share_booking_time.db"))
    with public_server.share._rate_lock:
        prior_rate_hits = {
            key: hits.copy() for key, hits in public_server.share._rate_hits.items()
    }
        public_server.share._rate_hits.clear()
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, "share-time", "Share Time")
        yield
    finally:
        with public_server.share._rate_lock:
            public_server.share._rate_hits.clear()
            public_server.share._rate_hits.update(prior_rate_hits)


def vn_time(day, hour, minute=0):
    return dt.datetime.combine(day, dt.time(hour, minute), tzinfo=vntime.VN_TZ)


def test_pending_viewing_uses_picked_vietnam_date_at_ten_and_keeps_notes():
    today = dt.date(2026, 10, 18)
    now = vn_time(today, 9, 15)
    scheduled = share_db.pending_viewing_time("2026-10-21", now=now)
    assert vntime.from_ts(scheduled) == vn_time(dt.date(2026, 10, 21), 10)
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    date = (vntime.today() + dt.timedelta(days=2)).isoformat()
    result = share_db.booking_pending_viewing(
        {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]},
        "sb:kept-note", "Lan", "0905123456", listing_id=lid,
        preferred_date=date)
    assert result["ok"]
    note = db.get_viewing(result["viewing_id"])["notes"]
    # db/share.py:181-199 booking_pending_viewing keeps client_note but drops sb ids.
    assert note == (
        "Đặt từ trang chia sẻ\n"
        "Khách chưa chọn giờ, anh gọi khách để chốt giờ.")
    assert "sb:kept-note" not in note
    assert share_db.PENDING_VIEWING_NO_TIME_NOTE == "Khách chưa chọn giờ, anh gọi khách để chốt giờ."
    # RED under mutation: schedule at now + 3600 instead of the picked 10:00.


def test_pending_viewing_without_date_is_tomorrow_at_ten_vietnam_time():
    today = dt.date(2026, 10, 18)
    scheduled = share_db.pending_viewing_time("", now=vn_time(today, 23, 45))
    assert vntime.from_ts(scheduled) == vn_time(today + dt.timedelta(days=1), 10)
    # RED under mutation: using today's date for an empty preferred_date.


def test_pending_viewing_today_after_ten_uses_next_full_vietnam_hour():
    today = dt.date(2026, 10, 18)
    scheduled = share_db.pending_viewing_time("2026-10-18", now=vn_time(today, 10, 1))
    assert vntime.from_ts(scheduled) == vn_time(today, 11)
    # RED under mutation: always returning 10:00 for today's picked date.


def test_share_booking_outside_viewing_window_is_refused_without_rows():
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    page = {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]}
    result = share_db.create_share_booking_with_pending(
        page, "unused", "Lan", "0905123456", listing_id=lid,
        preferred_date=(vntime.today() + dt.timedelta(days=366)).isoformat())
    assert result["ok"] is False
    assert result["pending"]["kind"] == "bad_time"
    assert result["pending"]["text_vi"] == "Giờ hẹn xa hơn 1 năm. Anh chọn giờ gần hơn giúp em nhé."
    assert db.list_viewings(BROKER, upcoming_only=False) == []
    assert db.list_share_bookings(broker_id=BROKER) == []
    # RED under mutation: skipping viewing_time_refusal creates a pending row.


def test_share_route_cancelled_client_fails_as_one_unit_with_neutral_text():
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    open_page = {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]}
    assert share_db.create_share_booking_with_pending(
        open_page, "seed", "Seed", "0905111111", listing_id=lid)["ok"]
    cid = db.create_client(BROKER, name="Lan", phone="0905123456", status="new")
    client_rules.cancel_client(BROKER, cid)
    token = db.create_share_page(BROKER, [lid], client_id=cid)
    before = snapshot(("share_bookings", "viewings"))
    status, body = web_call("POST", f"/s/{token}/book", {
        "listing_id": lid, "name": "Lan", "phone": "0905123456"}, BROKER)
    assert (status, body) == (400, {
        "error": "booking_failed",
        "error_vi": "Chưa đặt được lịch, anh/chị liên hệ trực tiếp môi giới giúp em nhé."})
    assert snapshot(("share_bookings", "viewings")) == before
    # RED under mutation: inserting share_bookings before pending validation leaves a booking row.


def test_bot_client_filter_equals_web_list_statuses_without_legacy_viewing():
    db.create_client(BROKER, name="Lan")
    before = snapshot(("clients",))
    outbox = asyncio.run(bot_call(feat_clients.cmd_clients, BROKER, text="/clients"))
    markup = next(message["markup"] for message in reversed(outbox) if message.get("markup"))
    status, body = web_call("GET", "/api/clients", None, BROKER)
    web_codes = ["a"] + [item["status"] for item in body["statuses"]]
    assert status == 200
    class Q:
        from_user = type("U", (), {"id": BROKER})()
        def __init__(self, page):
            self.data = f"clients:filter:status:a:a:{page}"
            self.markup = None
        async def answer(self): pass
        async def edit_message_text(self, text, reply_markup=None, **kwargs): self.markup = reply_markup
    # feat_clients.py:42 builds this picker from every writable web status.
    bot_codes = []
    page = 0
    while True:
        q = Q(page)
        asyncio.run(feat_clients.client_filter_picker(
            type("U", (), {"callback_query": q})(), None))
        buttons = [b for row in q.markup.inline_keyboard for b in row]
        callbacks = [b.callback_data for b in buttons if b.callback_data]
        bot_codes.extend(b.callback_data.split(":")[3] for b in buttons
                         if b.callback_data.startswith("clients:list:0:")
                         and "Danh sách" not in b.text)
        next_pages = [cb for cb in callbacks
                      if cb.startswith("clients:filter:status:") and cb.endswith(str(page + 1))]
        if not next_pages:
            break
        page += 1
    assert any(b.callback_data == "clients:more:a:a"
               for row in markup.inline_keyboard for b in row)
    assert web_codes == ["a", *client_rules._WRITABLE_STATUSES]
    assert bot_codes == web_codes
    assert snapshot(("clients",)) == before
    # RED under mutation: restoring ('viewing', 'Đang xem') to CLIENT_STATUS_FILTERS.
