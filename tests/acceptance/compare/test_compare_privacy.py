"""COMPARE spec section 5: nothing of the broker's contact, address or own words reaches the renter's JSON.

The scan reads the whole JSON text and every key at every depth, on a home with EVERY private field filled in."""
import json
import re
import sqlite3
from contextlib import closing

from compare_harness import (L, RENTER_PHONE, RENTER_TG, ROUTE, SON_TRA, app, need, page_of, post_shortlist, prod, rw,
                             walk_keys)

SECRETS = {
    "broker phone": "0905111222", "broker zalo": "0905222333", "broker facebook": "fb.com/linhtran.secret",
    "broker username": "linh_secret_handle", "listing phone": "0905333444", "street": "123 Lê Duẩn Bí Mật",
    "alley": "kiệt 45 bí mật", "unit": "A1502", "description": "MOTA_GOC_cua_moi_gioi",
    "highlight": "NOIBAT_goc", "raw": "RAWTEXT_cua_moi_gioi", "view note": "GHICHU_view", "landmark": "KHUQUEN_bimat",
}
BANNED_KEYS = {
    "phone", "primary_phone", "zalo", "facebook", "username", "responder_username", "telegram_id", "user_id",
    "broker_id", "responder_broker_id", "renter_telegram_id", "listing_id", "listing_ids", "street", "alley_info",
    "unit_number", "description", "raw_text", "highlights", "parsed", "p", "photo_file_ids", "match_scores",
    "view_note", "area_landmark", "original_text", "name_raw",
}


def _secret_home(rw):
    rw.named_broker(L, phone=SECRETS["broker phone"], zalo=SECRETS["broker zalo"], facebook=SECRETS["broker facebook"],
                    username=SECRETS["broker username"])
    lid = rw.home(L, 11_000_000, raw=SECRETS["raw"] + " " + "x" * 80, area_m2=68, building_name="Monarchy")
    rw.set_parsed(lid, primary_phone=SECRETS["listing phone"], street=SECRETS["street"], alley_info=SECRETS["alley"],
                  unit_number=SECRETS["unit"], floor_number=15, description=SECRETS["description"] + " " + "y" * 40,
                  highlights=[SECRETS["highlight"]], view_note=SECRETS["view note"],
                  area_landmark=SECRETS["landmark"], amenities=["pool", "liên hệ 0905333444"])
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [lid])
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE match_responses SET responder_username=? WHERE request_id=?",
                     (SECRETS["broker username"], mr))
        conn.commit()
    return rid, mr, lid


def _scan(answer, rid, mr, lid):
    raw = json.dumps(answer, ensure_ascii=False)
    for name, value in SECRETS.items():
        assert value not in raw, f"{name} leaked"
    assert RENTER_PHONE not in raw
    assert lid not in raw, "real listing id"
    assert mr not in raw, "match request id"
    assert not re.search(rf"\b{L}\b", raw), "broker telegram id"
    assert not re.search(rf"\b{RENTER_TG}\b", raw), "renter telegram id"
    without_photo_tokens = re.sub(
        r'(?<=/api/renter/tgphoto/)[^"\\]+', "", raw,
    )
    assert not re.search(r"(?<!\d)0\d{8,10}(?!\d)", without_photo_tokens), "something shaped like a phone number"
    found = set(walk_keys(answer)) & BANNED_KEYS
    assert not found, f"forbidden keys {found}"


def test_list_answer_is_clean(app, rw):
    rid, mr, lid = _secret_home(rw)
    page = page_of(app, rid)
    assert page["homes"], "control: the home is there"
    _scan(page, rid, mr, lid)


def test_detail_answer_is_clean(app, rw):
    rid, mr, lid = _secret_home(rw)
    page = page_of(app, rid)
    status, body = app.call("GET", ROUTE + rid + "/home/" + page["homes"][0]["key"], uid=RENTER_TG)
    assert status == 200, body
    assert body["home"]["title"] == prod("geo.buildings").find_building("Monarchy")["name"] and body["home"]["area_label"], "control: the safe facts are there"
    _scan(body, rid, mr, lid)


def test_shortlist_answer_is_clean(app, rw):
    rid, mr, lid = _secret_home(rw)
    page = page_of(app, rid)
    status, body = post_shortlist(app, rid, page["brokers"][0]["home_keys"])
    assert status == 200, body
    _scan(body, rid, mr, lid)


def test_the_list_and_the_detail_agree_only_on_what_is_public(app, rw):
    rid, mr, lid = _secret_home(rw)
    page = page_of(app, rid)
    assert page["brokers"][0]["name"], "the name is shown on purpose"
    assert page["homes"][0]["title"] == prod("geo.buildings").find_building("Monarchy")["name"]


def test_a_free_text_amenity_is_dropped_not_printed(app, rw):
    """listing_codes.label returns the raw value for an unknown code. The filter must keep known codes only."""
    rid, mr, lid = _secret_home(rw)
    page = page_of(app, rid)
    _, body = app.call("GET", ROUTE + rid + "/home/" + page["homes"][0]["key"], uid=RENTER_TG)
    assert len(body["home"]["amenities"]) == 1 and body["home"]["amenities"][0] == \
        prod("listings.listing_codes").label("amenities", "pool", "vi")


def test_a_contact_typed_into_the_broker_name_is_masked(app, rw):
    rw.named_broker(L, display_name="Linh 0905 777 888")
    rid, mr, lid = rw.one_home_request(L, price=11_000_000)
    page = page_of(app, rid)
    digits = re.sub(r"\D", "", page["brokers"][0]["name"])
    assert "0905777888" not in digits
    assert page["brokers"][0]["initial"] == "L"


def test_a_broker_with_no_name_gets_a_neutral_label_never_an_id(app, rw):
    rid, mr, lid = rw.one_home_request(L, price=11_000_000)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE brokers SET display_name=NULL, name=NULL WHERE user_id=?", (L,))
        conn.commit()
    page = page_of(app, rid)
    assert page["brokers"][0]["name"] == page["texts"]["offer_broker_fallback"]
    assert page["brokers"][0]["name"].strip() and page["brokers"][0]["initial"].strip()


def test_the_share_page_is_not_reused_for_this_screen():
    need("renter.renter_offers", "offers_page")
    src = open(prod("renter.renter_offers").__file__, encoding="utf-8").read()
    assert "_contact_bar" not in src and "render_share_page" not in src
    assert "reveal" not in src.lower()
