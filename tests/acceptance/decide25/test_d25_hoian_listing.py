"""DECIDE25: a Hội An listing gets the shared area notice, not "Phường/xã chưa hợp lệ" (owner 25/10, E2E L11).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: the HOIAN shared notice (23/10, renter side) also covers
listings. Measured on main dce9b81 (rule R8): parser.parse_listing on the E2E
L11 post gives ward "Hội An", district None; db.validate.catalog_location
(db/validate.py:176-226) rejects "Hội An" with not_in_catalog, db.create_listing
(lenient) drops the ward and feat_intake._process_buffer (feat_intake.py:557-561)
prints "Phường/xã chưa hợp lệ. ... kiểm tra và nhập lại giúp em nhé."
(db/listing_rules.py:270). The renter sentence is built by
db.client_rules.area_outside_text (db/client_rules.py:353-372):
"{Pn}, Hội An chưa có trong danh mục khu vực; ...". The listing sentence's
second half waits for owner question Q3 of _spec_xbfix.md, so the tests below
assert only the shared first half and the absence of the field error.
Bot = web: the mini app paste (POST /api/listings/parse ->
webapp/api_clients_deals.parse_text_api("listing", ...)) gives the same notice.
"""
import pytest

import db
from d25_harness import OWNER, XF, Harness, all_text, to_user

POST = "Cho thuê căn SIM-HOIAN, Hội An, 2 phòng ngủ, 12 triệu/tháng, liên hệ 0901234567"
SHARED = "Hội An chưa có trong danh mục khu vực"
FIELD_ERROR = "Phường/xã chưa hợp lệ"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OWNER, "anh", "pro")
    yield harness
    harness.close()


def test_hoian_paste_gets_the_shared_area_notice_not_a_ward_error(h):
    out = h.paste_listing(OWNER, POST)
    text = all_text(to_user(out, OWNER))
    assert FIELD_ERROR not in text, f"L11: field error shown for Hội An: {text[:200]!r}"
    assert SHARED in text, f"L11: no shared area notice naming Hội An: {text[:300]!r}"
    assert "Anh, Hội An" in text, "the notice addresses the broker with the chosen word ({Pn})"


def test_mini_app_listing_paste_gives_the_same_notice(h):
    from webapp import api_clients_deals as api2
    try:
        body = api2.parse_text_api("listing", POST, broker_id=OWNER)
    except TypeError:
        body = api2.parse_text_api("listing", POST)
    if isinstance(body, tuple):
        body = body[0]
    assert SHARED in str(body.get("notice_vi") or ""), f"bot = web: parse gives no notice: {body}"


# ---------------------------------------------------------------- controls (green on main, must stay green)

def test_hoian_paste_still_saves_the_listing(h):
    with_rows = h.rows("SELECT COUNT(*) AS n FROM tg_listings WHERE broker_id = ?", (OWNER,))[0]["n"]
    h.paste_listing(OWNER, POST)
    after = h.rows("SELECT COUNT(*) AS n FROM tg_listings WHERE broker_id = ?", (OWNER,))[0]["n"]
    assert after == with_rows + 1


def test_da_nang_paste_gets_no_area_notice(h):
    out = h.paste_listing(OWNER, POST.replace("Hội An", "Hải Châu").replace("SIM-HOIAN", "SIM-HC"))
    text = all_text(to_user(out, OWNER))
    assert "chưa có trong danh mục khu vực" not in text and FIELD_ERROR not in text, text[:200]
