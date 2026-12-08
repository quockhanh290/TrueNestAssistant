"""Public /s/<token> booking: a non-string name/phone/note must never cause a 500.

Same convention as the other fields of _handle_booking_raw (note, preferred_date): a non-string value
is treated as empty, so a bad name or phone answers 400 with the Vietnamese message; a bad note is ignored.
"""
import datetime as dt

import pytest

from core import config
import db
from db import vntime
import webapp.server as public_server
from webapp import share as public_share

BROKER = 90901
BAD_VALUES = [12345, 0, 1.5, True, None, [], ["Lan"], {"a": 1}]


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "share_booking_types.db"))
    with public_server.share._rate_lock:
        prior = {k: v.copy() for k, v in public_server.share._rate_hits.items()}
        public_server.share._rate_hits.clear()
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, "share-types", "Share Types")
        yield
    finally:
        with public_server.share._rate_lock:
            public_server.share._rate_hits.clear()
            public_server.share._rate_hits.update(prior)


def _page():
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà"})
    return db.create_share_page(BROKER, [lid]), lid


def _post(token, lid, **over):
    # UX-FIX2 §2: bắt chọn buổi (ngày + buổi hợp lệ mặc định để các test kiểu dữ liệu vẫn kiểm đúng ý chính).
    day = (vntime.today() + dt.timedelta(days=2)).isoformat()
    payload = {"listing_id": lid, "name": "Lan", "phone": "0905123456", "note": "",
               "preferred_date": day, "band": "morning", "contact_channel": "call",
               "consent": True}
    payload.update(over)
    return public_share.handle_booking(token, payload, client_ip=f"types-{id(over)}-{len(repr(over))}")


@pytest.mark.parametrize("bad", BAD_VALUES, ids=repr)
def test_non_string_name_is_400_not_500(bad):
    token, lid = _page()
    body, status = _post(token, lid, name=bad)
    assert status == 400, (status, body)
    assert body.get("error") == "invalid_name"


@pytest.mark.parametrize("bad", BAD_VALUES, ids=repr)
def test_non_string_phone_is_400_not_500(bad):
    token, lid = _page()
    body, status = _post(token, lid, phone=bad)
    assert status == 400, (status, body)
    assert body.get("error") == "invalid_phone"


@pytest.mark.parametrize("bad", BAD_VALUES, ids=repr)
def test_non_string_note_is_ignored_not_500(bad):
    token, lid = _page()
    body, status = _post(token, lid, note=bad)
    assert status == 200, (status, body)
    assert body.get("ok") is True


@pytest.mark.parametrize("bad", BAD_VALUES, ids=repr)
def test_non_string_lang_never_500(bad):
    token, lid = _page()
    body, status = _post(token, lid, lang=bad)
    assert status in (200, 400), (status, body)


@pytest.mark.parametrize("bad", BAD_VALUES, ids=repr)
def test_non_string_band_never_500(bad):
    token, lid = _page()
    body, status = _post(token, lid, band=bad)
    assert status in (200, 400), (status, body)
    if status == 400:
        assert body.get("field") == "band", body
