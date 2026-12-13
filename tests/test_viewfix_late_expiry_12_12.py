"""VIEWFIX 12/12 (Khanh «Báo cả hai bên»): a /s/ request closed long after its deadline is no longer silent.

Flag off (words not approved yet): logged + one ops line, nobody else messaged.
Flag on: the broker gets the late notice and the reachable renter gets the late notice in their language.
Real path: handle_booking with a signed renter id, db.share.expire_share_bookings, share_guest queue.
"""
import pytest

from test_flowfixc_29_11 import TG, _book_in_bot, _rows, _start_chat, h  # noqa: F401
from fix2_harness import expire, q, set_vn_clock  # noqa: E402


@pytest.fixture
def ops(monkeypatch):
    sent = []
    from tgkit import admin_notify
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **kw: sent.append((text, kw)) or True)
    return sent


def _broker_rows(h):
    return q(h, "SELECT * FROM send_queue WHERE kind='share_booking_expired'")


def test_late_expiry_flag_off_tells_ops_only(h, ops, monkeypatch, caplog):
    import db.share
    monkeypatch.setattr(db.share, "LATE_EXPIRE_NOTICE_APPROVED", False)
    _start_chat()
    b = _book_in_bot(h)
    set_vn_clock(h, 2026, 11, 14, 12, 0)          # ~3 days after the band deadline
    with caplog.at_level("WARNING", logger="db.share"):
        assert expire() == 1
    assert _broker_rows(h) == [] and _rows(h) == []
    assert len(ops) == 1 and ops[0][1].get("via") == "ops"
    assert b["booking_id"] in ops[0][0] and "khách 0 lịch, 1 lịch không báo ai" in ops[0][0]
    assert any("closed late" in r.getMessage() for r in caplog.records)


def test_late_expiry_flag_on_tells_broker_and_renter(h, ops, monkeypatch):
    import json
    import db.share
    from renter import feat_renter_dispatch, feat_share_guest
    monkeypatch.setattr(db.share, "LATE_EXPIRE_NOTICE_APPROVED", True)
    _start_chat(language="en")
    b = _book_in_bot(h)
    set_vn_clock(h, 2026, 11, 14, 12, 0)
    assert expire() == 1
    broker = _broker_rows(h)
    assert len(broker) == 1
    payload = json.loads(broker[0]["payload"])
    assert payload["late"] is True and payload["day"]
    renter = _rows(h)
    assert len(renter) == 1 and json.loads(renter[0]["payload"])["event"] == "expired_late"
    booking = db.share.get_share_booking(b["booking_id"])
    text, _url, _label = feat_share_guest.content(booking, json.loads(renter[0]["payload"]))
    assert text.startswith("Your viewing request for ") and "has expired" in text
    assert "đã tự hủy" in feat_renter_dispatch.late_expired_text(broker[0]["broker_id"], "Khach Thu", payload["day"])
    assert len(ops) == 1 and "khách 1 lịch, 0 lịch không báo ai" in ops[0][0]


def test_ten_days_late_closes_silently_ops_line_only(h, ops):
    """Q4-A 24/11 kept: a visit that crossed the 48-hour line more than LATE_NOTICE_WINDOW ago tells nobody."""
    import db.share
    assert db.share.LATE_NOTICE_WINDOW == 24 * 3600
    _start_chat()
    b = _book_in_bot(h)
    set_vn_clock(h, 2026, 11, 21, 16, 0)          # 10 days after the 11/11 16:00 deadline
    assert expire() == 1
    assert _broker_rows(h) == [] and _rows(h) == []
    assert len(ops) == 1 and b["booking_id"] in ops[0][0] and "khách 0 lịch, 1 lịch không báo ai" in ops[0][0]


def test_flag_is_on_and_broker_text_follows_broker_lang(monkeypatch):
    import db.share
    from core import broker_lang
    from renter import feat_renter_dispatch
    assert db.share.LATE_EXPIRE_NOTICE_APPROVED is True          # Khanh approved the words 12/12
    monkeypatch.setattr(broker_lang, "broker_lang", lambda bid, path=None: "en")
    text = feat_renter_dispatch.late_expired_text(5, "Mai", "11/11")
    assert text == feat_renter_dispatch.LATE_EXPIRED_TEXT["en"].format(label="Mai", day="11/11")


def test_recent_expiry_unchanged_no_ops_line(h, ops):
    _start_chat()
    _book_in_bot(h)
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    assert expire() == 1
    assert len(_broker_rows(h)) == 1 and json_event(_rows(h)) == ["expired"] and ops == []


def json_event(rows):
    import json
    return [json.loads(r["payload"])["event"] for r in rows]
