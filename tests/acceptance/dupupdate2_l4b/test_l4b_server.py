"""DUPUPDATE2-L4b acceptance, server + bot layer (Opus, written before the code, 19/11/2026).

Owner decisions (Khanh 19/11, L4b):
  1. The "Sẽ tự thêm" group gets ticks too: one per empty field, one for the block of new photos, all ticked
     by default. The server takes `accept_fill` (list of empty fields to fill) and `add_photos` (bool).
     Not sent = the old behaviour (fill every empty field, add the photos), so the bot's "Cập nhật tất cả"
     does not change. One rule (db.listing_dupupdate.update_listing_from_duplicate) for bot and web.
     An empty field not chosen stays empty; add_photos=false adds no photo.
  2. The bot's duplicate question carries a "Chọn trường…" button that opens the mini app on the
     /dupupdate/<token> screen (WebAppInfo, like the other mini app buttons of the bot), and it fits.
  3. The bot's change list prints value labels ("Giá nhà nước"), not codes ("state_price"), from the one
     table in db/listing_rules.py; that table says the same as the web screen's table.

Data: REAL Nhà Tốt posts of Da Nang (tests/acceptance/dupupdate2/nhatot_ads_extract.json). Pair D (same seller):
price 17tr -> 17.5tr, district Sơn Trà -> Hải Châu, area 80 -> 82; the old post lacks the phone and the
electricity / water units (the new post says "giá nhà nước"). Pair A: same seller, price 8.6tr -> 9.6tr,
three photos re-used. Photo dHash / pHash are the ads' real codes. Each test gets its own temporary SQLite
(sec1 world). Never import this file outside pytest.

    L4B_MUTANT=ignore_fill   accept_fill / add_photos are dropped before the shared rule (old behaviour)
    $env:L4B_MUTANT='ignore_fill'; python -m pytest tests/acceptance/dupupdate2_l4b -q
"""
import asyncio
import html
import json
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SEC1 = HERE.parent / "sec1"
ROOT = HERE.parents[2]
for p in (str(SEC1), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import app, sec, world  # noqa: E402,F401
from rawdesc_harness import BROKER  # noqa: E402

ADS = json.loads((HERE.parent / "dupupdate2" / "nhatot_ads_extract.json").read_text(encoding="utf-8"))["ads"]
PAIR_D = ("135104190", "134509783")
PAIR_A = ("134735742", "134735798")
FROM_AD = ("price_vnd", "area_m2", "bedrooms")
SKIP = ("description", "highlights", "amenities", "amenities_auto")


def parsed_of(ad_id):
    from intake import parser as listing_parser
    ad = ADS[ad_id]
    fields = listing_parser.parse_listing(ad["description"])["fields"]
    out = {k: v for k, v in fields.items() if v not in (None, "", [], {}) and k not in SKIP}
    for key in FROM_AD:
        if ad.get(key) is not None:
            out[key] = ad[key]
    return out


def seed(w, ad_id, tag):
    ad = ADS[ad_id]
    fids = [f"AgL4b{tag}{ad_id}_{i}" for i in range(len(ad["dhashes"]))]
    lid = w.db.create_listing(BROKER, raw_text=ad["description"], photo_file_ids=fids,
                              parsed=parsed_of(ad_id), status="submitted", path=w.path)
    for fid, dh, ph in zip(fids, ad["dhashes"], ad["phashes"]):
        w.db.add_photo_hash(lid, f"telegram:{fid}", dh, ph, path=w.path)
    return lid


def question(w, pair, tag="a"):
    from db import listing_dupupdate as dupupdate
    old_id = seed(w, pair[0], "o" + tag)
    new_id = seed(w, pair[1], "n" + tag)
    hold = dupupdate.create_duplicate_hold_once(BROKER, new_id, [old_id])
    assert hold
    return old_id, new_id, hold["token"]


def photo_count(w, lid):
    from media import listing_photos
    return listing_photos.photo_count(listing_photos.list_entries(w.db.get_listing(lid)))


def pv_of(token, old_id):
    from intake import review_queue
    return review_queue.dup_preview(BROKER, token, old_id)


# ================================================================= 1. accept_fill / add_photos
def test_1_web_token_unticked_fill_stays_empty_and_no_photos(app):
    old_id, new_id, token = question(app, PAIR_D)
    pv = pv_of(token, old_id)
    assert {f["field"] for f in pv["fill"]} == {"primary_phone", "electricity_unit", "water_unit"}, pv["fill"]
    assert pv["photos_new"] > 0, pv
    before = photo_count(app, old_id)
    code, body = app.call("POST", f"/api/canxem/dup/{token}/update", BROKER,
                          {"old_id": old_id, "accept_fields": ["price_vnd"],
                           "accept_fill": ["primary_phone"], "add_photos": False})
    assert code == 200, body
    p = app.db.get_listing(old_id)["parsed"]
    assert p["price_vnd"] == 17_500_000.0 and p["district"] == "Sơn Trà"
    assert p.get("primary_phone") == "0333362613", "ô trống được chọn phải được điền"
    assert not p.get("electricity_unit") and not p.get("water_unit"), "ô trống bỏ chọn phải vẫn trống"
    assert photo_count(app, old_id) == before, "bỏ khối ảnh thì không thêm ảnh nào"
    assert app.db.get_listing(new_id)["status"] == "deleted"


def test_1b_nothing_sent_keeps_the_old_behaviour(app):
    old_id, _new, token = question(app, PAIR_D)
    pv = pv_of(token, old_id)
    before = photo_count(app, old_id)
    code, body = app.call("POST", f"/api/canxem/dup/{token}/update", BROKER, {"old_id": old_id})
    assert code == 200, body
    p = app.db.get_listing(old_id)["parsed"]
    for f in pv["fill"]:
        assert p.get(f["field"]) == f["value"], f
    for c in pv["change"]:
        assert p.get(c["field"]) == c["new"], c
    assert photo_count(app, old_id) == before + pv["photos_new"]


def test_1c_bot_update_all_button_unchanged(app):
    """The bot's "Cập nhật tất cả" (review_queue.dup_update with no choice) still fills and adds photos."""
    from intake import review_queue
    old_id, _new, token = question(app, PAIR_D)
    pv = pv_of(token, old_id)
    before = photo_count(app, old_id)
    done = review_queue.dup_update(BROKER, token, old_id, source="bot")
    assert done.get("ok"), done
    p = app.db.get_listing(old_id)["parsed"]
    assert all(p.get(f["field"]) == f["value"] for f in pv["fill"])
    assert photo_count(app, old_id) == before + pv["photos_new"]


def test_1d_bot_equals_web_for_the_same_choice(app):
    from intake import review_queue
    old_b, _n1, tok_b = question(app, PAIR_D, "b")
    done = review_queue.dup_update(BROKER, tok_b, old_b, source="bot", accept_fields={"area_m2"},
                                   accept_fill={"water_unit"}, add_photos=False)
    assert done.get("ok"), done
    old_w, _n2, tok_w = question(app, PAIR_D, "w")
    code, body = app.call("POST", f"/api/canxem/dup/{tok_w}/update", BROKER,
                          {"old_id": old_w, "accept_fields": ["area_m2"], "accept_fill": ["water_unit"],
                           "add_photos": False})
    assert code == 200, body
    a, b = app.db.get_listing(old_b)["parsed"], app.db.get_listing(old_w)["parsed"]
    assert a == b, (a, b)
    assert a.get("water_unit") and not a.get("primary_phone") and not a.get("electricity_unit")
    assert photo_count(app, old_b) == photo_count(app, old_w) == len(ADS[PAIR_D[0]]["dhashes"])


def test_1e_shared_rule_directly(app):
    """The rule lives in update_listing_from_duplicate: accept_fill=set() fills nothing, add_photos=False adds none."""
    import db
    old_id, new_id, _tok = question(app, PAIR_D)
    new = db.get_listing(new_id)
    before = photo_count(app, old_id)
    res = db.update_listing_from_duplicate(BROKER, old_id, parsed=new["parsed"], photos=new["photos"],
                                           source="bot", accept_fields=set(), accept_fill=set(),
                                           add_photos=False)
    assert res["ok"], res
    p = db.get_listing(old_id)["parsed"]
    assert not p.get("primary_phone") and not p.get("electricity_unit") and not p.get("water_unit")
    assert p["price_vnd"] == 17_000_000.0
    assert res["photos_added"] == 0 and photo_count(app, old_id) == before


def test_1f_bad_values_are_refused_and_change_nothing(app):
    old_id, _new, token = question(app, PAIR_D)
    for bad in ({"accept_fill": "primary_phone"}, {"accept_fill": [1]}, {"add_photos": "no"}):
        code, body = app.call("POST", f"/api/canxem/dup/{token}/update", BROKER, {"old_id": old_id, **bad})
        assert code == 400, (bad, code, body)
    assert not app.db.get_listing(old_id)["parsed"].get("primary_phone")


# ---------------------------------------------------------------- the web form door (POST /api/listings)
FORM = {"district": "Ngũ Hành Sơn", "property_type": "apartment", "bedrooms": 1.0, "bathrooms": 1.0,
        "furnishing": "full", "available_from": "2026-12-01", "min_lease_months": 6, "deposit_months": 2,
        "pet_policy": "not_allowed", "primary_phone": "0905123456", "price_vnd": 9_600_000.0,
        "area_m2": 48.0, "street": "Đa Phước 10"}
OLD_FORM = {"district": "Ngũ Hành Sơn", "property_type": "apartment", "bedrooms": 1.0, "bathrooms": 1.0,
            "furnishing": "full", "available_from": "2026-12-01", "min_lease_months": 6,
            "pet_policy": "not_allowed", "primary_phone": "0905123456", "price_vnd": 8_600_000.0,
            "area_m2": 45.0, "street": "Đa Phước 10"}


def _form_conflict(w):
    ad = ADS[PAIR_A[0]]
    fids = [f"AgL4bF{i}" for i in range(len(ad["dhashes"]))]
    old = w.db.create_listing(BROKER, raw_text=ad["description"], photo_file_ids=fids, parsed=dict(OLD_FORM),
                              status="submitted", path=w.path)
    for fid, dh, ph in zip(fids, ad["dhashes"], ad["phashes"]):
        w.db.add_photo_hash(old, f"telegram:{fid}", dh, ph, path=w.path)
    new = ADS[PAIR_A[1]]
    urls = [f"https://example.com/l4b/{i}.jpg" for i in range(len(new["dhashes"]))]
    for url, dh, ph in zip(urls, new["dhashes"], new["phashes"]):
        w.db.save_web_photo_hash(url, BROKER, dh, ph, path=w.path)
    code, body = w.call("POST", "/api/listings", BROKER, {"fields": {**FORM, "photo_add_urls": urls}})
    assert code == 409, (code, body)
    return old, urls, body["candidates"][0]["preview"]


def test_1g_web_form_honours_fill_and_photos_choice(app):
    old, urls, pv = _form_conflict(app)
    assert {f["field"] for f in pv["fill"]} == {"deposit_months"} and pv["photos_new"] > 0, pv
    before = photo_count(app, old)
    code, body = app.call("POST", "/api/listings", BROKER,
                          {"fields": {**FORM, "photo_add_urls": urls}, "duplicate_action": "update",
                           "duplicate_of": old, "accept_fields": ["price_vnd"], "accept_fill": [],
                           "add_photos": False})
    assert code == 200, (code, body)
    p = app.db.get_listing(old)["parsed"]
    assert p["price_vnd"] == 9_600_000.0 and p["area_m2"] == 45.0
    assert not p.get("deposit_months"), "ô cọc bỏ chọn phải vẫn trống"
    assert photo_count(app, old) == before


def test_1h_web_form_choice_params_only_with_update(app):
    _old, urls, _pv = _form_conflict(app)
    code, _ = app.call("POST", "/api/listings", BROKER,
                       {"fields": {**FORM, "photo_add_urls": urls}, "duplicate_action": "new", "add_photos": False})
    assert code == 400
    code, _ = app.call("POST", "/api/listings", BROKER,
                       {"fields": {**FORM, "photo_add_urls": urls}, "duplicate_action": "new", "accept_fill": []})
    assert code == 400
