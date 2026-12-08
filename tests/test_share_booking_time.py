"""RS8 share booking time, rollback, and client-filter parity checks."""
import asyncio
import datetime as dt

import pytest

from core import config
import db
import db.client_rules as client_rules
from db import share as share_db
from db import vntime
from broker_clients import feat_clients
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
    # UX-FIX2 §2: bắt chọn buổi (giờ = giờ đầu hợp lệ của buổi, không còn 10:00 mặc định).
    today = dt.date(2026, 10, 18)
    now = vn_time(today, 9, 15)
    scheduled = share_db.pending_viewing_time("2026-10-21", now=now, band="morning")
    assert vntime.from_ts(scheduled) == vn_time(dt.date(2026, 10, 21), 9)
    assert share_db.pending_viewing_time("2026-10-21", now=now) is None
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    date = (vntime.today() + dt.timedelta(days=2)).isoformat()
    result = share_db.booking_pending_viewing(
        {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]},
        "sb:kept-note", "Lan", "0905123456", listing_id=lid,
        preferred_date=date, preferred_band="morning")
    assert result["ok"]
    note = db.get_viewing(result["viewing_id"])["notes"]
    # db/share.py:181-199 booking_pending_viewing keeps client_note but drops sb ids.
    assert note == (
        "Đặt từ trang chia sẻ\n"
        "Khách chưa chọn giờ, bạn gọi khách để chốt giờ.")
    assert "sb:kept-note" not in note
    # RED under mutation: schedule at now + 3600 instead of the picked 10:00.


def test_pending_viewing_without_date_is_tomorrow_at_ten_vietnam_time():
    # UX-FIX2 §2: bắt chọn buổi (không ngày/buổi thì không còn 10:00 ngày mai, trả None).
    today = dt.date(2026, 10, 18)
    assert share_db.pending_viewing_time("", now=vn_time(today, 23, 45)) is None
    assert share_db.pending_viewing_time("", now=vn_time(today, 23, 45), band="morning") is None
    # RED under mutation: using today's date for an empty preferred_date.


def test_pending_viewing_today_after_ten_uses_next_full_vietnam_hour():
    # UX-FIX2 §2: bắt chọn buổi (hôm nay sau 10:01 giờ nằm trong buổi, không phải giờ tròn kế tiếp bất kỳ).
    today = dt.date(2026, 10, 18)
    now = vn_time(today, 10, 1)
    assert share_db.pending_viewing_time("2026-10-18", now=now) is None
    scheduled = share_db.pending_viewing_time("2026-10-18", now=now, band="afternoon")
    assert scheduled is not None and vntime.from_ts(scheduled).hour in (13, 14, 15, 16)
    # RED under mutation: always returning 10:00 for today's picked date.


def test_share_booking_outside_viewing_window_is_refused_without_rows():
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    page = {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]}
    result = share_db.create_share_booking_with_pending(
        page, "unused", "Lan", "0905123456", listing_id=lid,
        preferred_date=(vntime.today() + dt.timedelta(days=366)).isoformat(),
        preferred_band="morning")  # UX-FIX2 §2: bắt chọn buổi
    assert result["ok"] is False
    assert result["pending"]["kind"] == "bad_time"
    # Khanh 05/12: the broker-addressed sentence must not travel to the guest's booking result.
    assert "text_vi" not in result["pending"]
    assert db.list_viewings(BROKER, upcoming_only=False) == []
    assert db.list_share_bookings(broker_id=BROKER) == []
    # RED under mutation: skipping viewing_time_refusal creates a pending row.


def test_share_route_cancelled_client_is_accepted_and_keeps_cancelled_status():
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    open_page = {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]}
    assert share_db.create_share_booking_with_pending(
        open_page, "seed", "Seed", "0905111111", listing_id=lid,
        preferred_date=(vntime.today() + dt.timedelta(days=2)).isoformat(),
        preferred_band="morning")["ok"]  # UX-FIX2 §2: bắt chọn buổi
    cid = db.create_client(BROKER, name="Lan", phone="0905123456", status="new")
    client_rules.cancel_client(BROKER, cid)
    token = db.create_share_page(BROKER, [lid], client_id=cid)
    status, body = web_call("POST", f"/s/{token}/book", {
        "listing_id": lid, "name": "Lan", "phone": "0905123456",
        "preferred_date": (vntime.today() + dt.timedelta(days=2)).isoformat(),
        "band": "morning", "contact_channel": "call", "consent": True}, BROKER)  # UX-FIX2 §2: bắt chọn buổi
    # Owner decision: public booking reopens the lead flow without reopening the client.
    assert status == 200 and body.get("viewing_id")
    assert db.get_client(cid)["status"] == "cancelled"
    notices = [n for n in db.pop_unsent_notifications() if n["ntype"] == "booking_created"]
    assert notices and notices[-1]["payload"].get("client_cancelled") is True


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


def test_far_date_refusal_reaches_guest_in_guest_words_and_broker_keeps_broker_word():
    """Khanh 05/12: /s/ guest never gets the broker-addressed sentence; the broker side keeps the broker's word."""
    from listings import write_core
    db.get_or_create_broker(BROKER, "pronbroker", "Pron Broker")
    db.update_broker(BROKER, pronoun="chị") if hasattr(db, "update_broker") else None
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    far = (vntime.today() + dt.timedelta(days=366)).isoformat()
    page = {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]}
    result = share_db.create_share_booking_with_pending(
        page, "unused", "Lan", "0905123456", listing_id=lid, preferred_date=far, preferred_band="morning")
    from webapp import share as share_web
    guest = share_web._share_booking_error(result["pending"], share_db.page_client_pronoun(page))
    assert guest.startswith("Ngày hẹn quá xa rồi ạ."), guest
    assert "Giờ hẹn xa hơn 1 năm" not in guest and "text_vi" not in result["pending"]
    import time
    broker_side = write_core.viewing_time_refusal(time.time() + 400 * 86400, broker_id=BROKER)
    assert broker_side["text_vi"].startswith("Giờ hẹn xa hơn 1 năm."), broker_side
    if (db.get_broker(BROKER) or {}).get("pronoun") == "chị":
        assert "Chị chọn giờ gần hơn" in broker_side["text_vi"]
