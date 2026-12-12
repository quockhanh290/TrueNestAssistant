"""RENTERFIX 12/12 (lỗi 4): a booking from /s/ whose push to the broker cannot be queued must not vanish in silence:
the renter still gets the booking, the failure is logged and ops is told."""
import logging
import pathlib
import re
import sys

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import BAND, DAY, PHONE, _in_thread, listing, share_page, world  # noqa: E402
import db  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


def test_a_failed_broker_push_is_logged_and_sent_to_ops(h, monkeypatch, caplog):
    from tgkit import admin_notify
    from webapp import share

    def boom(*_a, **_k):
        raise RuntimeError("database is locked")

    told = []
    monkeypatch.setattr(db, "queue_notification", boom)
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **k: told.append((text, k)) or True)
    from core import utils as core_utils
    monkeypatch.setattr(core_utils.config, "WEBAPP_URL", "https://app.example.test")
    monkeypatch.setattr(core_utils.config, "WEBAPP_UI", "v3")
    lid = listing("RENTERFIX4 Toa A")
    token = share_page([lid])
    body = {"listing_id": lid, "name": "Khach Thu", "phone": PHONE, "note": "", "contact_channel": "zalo",
            "preferred_date": DAY, "band": BAND, "lang": "en", "consent": True}
    with caplog.at_level(logging.WARNING):
        payload, status = _in_thread(lambda: share.handle_booking(token, body, "10.77.0.1", telegram_user_id=None))
    assert status == 200 and payload.get("ok"), (status, payload)
    assert [r for r in caplog.records if r.levelno >= logging.ERROR and "booking" in r.getMessage()], caplog.text
    assert len(told) == 1, told
    text, kwargs = told[0]
    assert kwargs.get("via") == "ops", told
    # OPSBOOK 12/12 (Khanh duyet ban A): home, hour, broker name; no phone, no technical error
    assert text.startswith("⚠️ Khách đã đặt lịch xem ") and "RENTERFIX4 Toa A" in text, text
    assert re.search(r" lúc \d{2}:\d{2} ", text), text
    assert text.endswith(" chưa nhận được tin báo. Nhắn môi giới giúp."), text
    broker = db.get_broker(db.get_share_page(token)["broker_id"])
    assert "môi giới %s chưa" % db.brokers.broker_display_name(broker) in text, text
    assert PHONE not in text and "database is locked" not in text and "RuntimeError" not in text, text
    button = kwargs["reply_markup"]["inline_keyboard"][0][0]
    assert button["text"] == "📱 Mở buổi xem trong app", button
    assert button["web_app"]["url"] == "https://app.example.test/v3/viewings/%s" % payload["viewing_id"], button
