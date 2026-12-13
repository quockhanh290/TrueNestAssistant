"""VIEWFIX 12/12 (Khanh «Vẫn báo khách đặt lịch»): a broker who turned notify_booking off still gets the message that a
renter booked a viewing; the switch only stops the reminder (nudge) about it."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock


def _prefs_off(monkeypatch):
    from reminders import feat_notify
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs", lambda broker: {"notify_booking": False})
    return feat_notify


BOOKING = {"name": "Mai", "phone": "0906", "listing_id": "legacy-no-table",
           "preferred_date": "2026-10-24", "viewing_id": "vw:off1"}


def test_booking_message_sent_when_switch_off(monkeypatch):
    feat_notify = _prefs_off(monkeypatch)
    built = feat_notify.build_booking_message(7, dict(BOOKING))
    assert built is not None
    sent = AsyncMock()
    asyncio.run(feat_notify.notify_new_booking(SimpleNamespace(bot=SimpleNamespace(send_message=sent)), 7,
                                               dict(BOOKING)))
    assert sent.await_count == 1 and sent.await_args.kwargs["chat_id"] == 7


def test_booking_reminder_not_sent_when_switch_off(monkeypatch):
    feat_notify = _prefs_off(monkeypatch)
    assert feat_notify.build_booking_message(7, dict(BOOKING), nudge=True) is None
