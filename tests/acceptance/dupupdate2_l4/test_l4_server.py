"""DUPUPDATE2-L4 acceptance, server layer (Opus, written before the code, 19/11/2026).

Spec: D:/TrueNest/handoff-2026-11-17/dupupdate2-spec.md section 3 (the web form side) + Khanh 17/11 (Q2/Q3).
Mock: D:/TrueNest/handoff-2026-11-17/dupupdate2-L4-mock/index.html.

Rules under test (entry (b), the "Lưu" button of the web create form):
  1. A form that looks like an existing home answers 409 duplicate_listing whose candidate carries `preview`
     = dupupdate.dup_update_preview of that form against that home (the data the bot shows), plus the
     photo count / date the compare screen draws.
  2. The form re-sent with duplicate_action="update", duplicate_of, accept_fields updates the OLD home with
     exactly the chosen changed fields (a field not chosen keeps its old value, no conflict), always fills
     the empty ones, adds the new photos, and makes NO new home.
  3. accept_fields omitted = every changed field; [] = only fills + photos.
  4. Guards: update needs duplicate_of; another broker's home is 404; accept_fields only with "update".

Data: REAL Nhà Tốt ads of Da Nang (tests/acceptance/dupupdate2/nhatot_ads_extract.json, pair A: same seller,
price 8.6tr -> 9.6tr, three photos re-used); photo dHash/pHash are the real codes of the ads' photos; the web
photos are URLs whose server-side hash rows hold the new ad's real codes (what POST /api/photos stores).
Never import this file outside pytest (db.init_db has side effects).
"""
import datetime as dt
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SEC1 = HERE.parent / "sec1"
for p in (str(SEC1), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import app, sec, world  # noqa: E402,F401
from rawdesc_harness import BROKER, OTHER  # noqa: E402
from db import vntime  # noqa: E402

ADS = json.loads((HERE.parent / "dupupdate2" / "nhatot_ads_extract.json").read_text(encoding="utf-8"))["ads"]
OLD_AD, NEW_AD = "134735742", "134735798"

# A future date relative to the (Vietnam) clock: the server clamps a past available_from to today, so a fixed
# date made the old home (stored as-is) and the form (clamped) differ once the calendar passed it (02/12).
AVAIL = (vntime.today() + dt.timedelta(days=30)).isoformat()

# The web form of the new post: complete (the server requires these), price 9.6tr (was 8.6tr), a deposit the
# old home does not have, a bigger area.
FORM = {"district": "Ngũ Hành Sơn", "property_type": "apartment", "bedrooms": 1.0, "bathrooms": 1.0,
        "furnishing": "full", "available_from": AVAIL, "min_lease_months": 6, "deposit_months": 2,
        "pet_policy": "not_allowed", "primary_phone": "0905123456", "price_vnd": 9_600_000.0,
        "area_m2": 48.0, "street": "Đa Phước 10"}
OLD_PARSED = {"district": "Ngũ Hành Sơn", "property_type": "apartment", "bedrooms": 1.0, "bathrooms": 1.0,
              "furnishing": "full", "available_from": AVAIL, "min_lease_months": 6,
              "pet_policy": "not_allowed", "primary_phone": "0905123456", "price_vnd": 8_600_000.0,
              "area_m2": 45.0, "street": "Đa Phước 10"}


def seed_old(w, uid=BROKER):
    """The old home made in the bot from the real post: Telegram photos with the ad's real photo codes."""
    ad = ADS[OLD_AD]
    fids = [f"AgL4o{uid}_{i}" for i in range(len(ad["dhashes"]))]
    lid = w.db.create_listing(uid, raw_text=ad["description"], photo_file_ids=fids, parsed=dict(OLD_PARSED),
                              status="submitted", path=w.path)
    for fid, dh, ph in zip(fids, ad["dhashes"], ad["phashes"]):
        w.db.add_photo_hash(lid, f"telegram:{fid}", dh, ph, path=w.path)
    return lid


def web_urls(w, uid=BROKER):
    ad = ADS[NEW_AD]
    urls = [f"https://example.com/l4/{uid}/{i}.jpg" for i in range(len(ad["dhashes"]))]
    for url, dh, ph in zip(urls, ad["dhashes"], ad["phashes"]):
        w.db.save_web_photo_hash(url, uid, dh, ph, path=w.path)
    return urls


def post(w, uid, urls, **extra):
    body = {"fields": {**FORM, "photo_add_urls": list(urls)}}
    body.update(extra)
    return w.call("POST", "/api/listings", uid, body)


def photo_total(w, lid):
    from media import listing_photos
    return len(listing_photos.list_entries(w.db.get_listing(lid)))


def live(w, uid=BROKER):
    return [r for r in w.db.list_broker_listings(uid, limit=200, path=w.path) if r["status"] != "deleted"]


def conflict(w):
    old = seed_old(w)
    urls = web_urls(w)
    code, body = post(w, BROKER, urls)
    assert code == 409, (code, body)
    assert body.get("error") == "duplicate_listing", body
    return old, urls, body["candidates"][0]


# ================================================================= 1. the 409 carries the preview
def test_1_conflict_carries_preview_and_card_data(app):
    old, urls, cand = conflict(app)
    assert cand["id"] == old
    pv = cand.get("preview")
    assert pv, "ứng viên trùng phải kèm preview để màn so sánh vẽ"
    change = {c["field"]: (c["old"], c["new"]) for c in pv["change"]}
    assert change == {"price_vnd": (8_600_000.0, 9_600_000.0), "area_m2": (45.0, 48.0)}, pv["change"]
    assert {f["field"] for f in pv["fill"]} == {"deposit_months"}, pv["fill"]
    assert all(c.get("label") for c in pv["change"] + pv["fill"])
    assert pv["listing_id"] == old
    assert pv["photos_new"] + pv["photos_dup"] == len(ADS[NEW_AD]["dhashes"]), pv
    assert pv["photos_dup"] >= 3, "ba ảnh dùng lại phải được đếm là trùng"
    assert cand["photo_count"] == len(ADS[OLD_AD]["dhashes"]) and cand.get("created_at"), cand
    assert [r["id"] for r in live(app)] == [old], "lần 409 không được lưu căn mới"
    assert photo_total(app, old) == len(ADS[OLD_AD]["dhashes"]), "preview không được ghi gì"


def test_1b_preview_equals_the_shared_preview_function(app):
    """Bot = web: the web preview is exactly what dup_update_preview says for the same inputs."""
    from db import listing_dupupdate as dupupdate
    from media.listing_photos import add_entry
    old, urls, cand = conflict(app)
    entries = []
    for url in urls:
        entries = add_entry(entries, web_url=url)
    hashes = {u: (d, p) for u, d, p in
              ((u,) + tuple(app.db.get_web_photo_hash(u, BROKER, path=app.path)) for u in urls)}
    fields = {**FORM}
    direct = dupupdate.dup_update_preview(fields, entries, old, photo_hashes=hashes)
    assert cand["preview"]["change"] == direct["change"]
    assert cand["preview"]["photos_new"] == direct["photos_new"]
    assert cand["preview"]["photos_dup"] == direct["photos_dup"]


# ================================================================= 2. update with accept_fields
def test_2_update_with_subset_keeps_unchosen_old_value_and_makes_no_home(app):
    old, urls, cand = conflict(app)
    code, body = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old,
                      accept_fields=["area_m2"])
    assert code == 200, (code, body)
    assert body["id"] == old
    p = app.db.get_listing(old)["parsed"]
    assert p["area_m2"] == 48.0, "trường được chọn lấy giá trị mới"
    assert p["price_vnd"] == 8_600_000.0, "giá không chọn phải giữ giá cũ"
    assert p["deposit_months"] == 2, "trường trống luôn được điền"
    assert photo_total(app, old) == len(ADS[OLD_AD]["dhashes"]) + cand["preview"]["photos_new"]
    assert [r["id"] for r in live(app)] == [old], "cập nhật không được tạo căn mới"


def test_2b_update_without_accept_takes_every_changed_field(app):
    old, urls, _cand = conflict(app)
    code, body = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old)
    assert code == 200, (code, body)
    p = app.db.get_listing(old)["parsed"]
    assert p["price_vnd"] == 9_600_000.0 and p["area_m2"] == 48.0 and p["deposit_months"] == 2


def test_2c_update_with_empty_accept_fills_and_adds_photos_only(app):
    old, urls, cand = conflict(app)
    code, body = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old, accept_fields=[])
    assert code == 200, (code, body)
    p = app.db.get_listing(old)["parsed"]
    assert p["price_vnd"] == 8_600_000.0 and p["area_m2"] == 45.0, "bỏ chọn hết thì giữ giá trị cũ"
    assert p["deposit_months"] == 2, "ô trống vẫn được điền"
    assert photo_total(app, old) == len(ADS[OLD_AD]["dhashes"]) + cand["preview"]["photos_new"]


def test_2d_web_equals_bot_for_the_same_choice(app):
    """The old home ends the same through the web form and through the bot's review_queue.dup_update."""
    from db import listing_dupupdate as dupupdate
    old, urls, _cand = conflict(app)
    code, _body = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old, accept_fields=["price_vnd"])
    assert code == 200
    web_parsed = dict(app.db.get_listing(old)["parsed"])
    old2 = seed_old(app)                                       # a twin old home, updated the bot way
    res = dupupdate.update_listing_from_duplicate(BROKER, old2, parsed=dict(FORM), source="bot",
                                                  accept_fields={"price_vnd"})
    assert res["ok"]
    bot_parsed = dict(app.db.get_listing(old2)["parsed"])
    for key in ("price_vnd", "area_m2", "deposit_months"):
        assert web_parsed.get(key) == bot_parsed.get(key), (key, web_parsed.get(key), bot_parsed.get(key))


# ================================================================= 3. guards
def test_3_update_needs_duplicate_of(app):
    old, urls, _cand = conflict(app)
    code, body = post(app, BROKER, urls, duplicate_action="update")
    assert code == 400, (code, body)


def test_3b_other_brokers_home_is_404_and_untouched(app):
    old, urls, _cand = conflict(app)
    app.db.get_or_create_broker(OTHER, username="l4_other", display_name="L4 other", path=app.path)
    code, body = post(app, OTHER, web_urls(app, OTHER), duplicate_action="update", duplicate_of=old)
    assert code == 404, (code, body)
    assert app.db.get_listing(old)["parsed"]["price_vnd"] == 8_600_000.0


def test_3c_accept_fields_only_with_update_and_must_be_strings(app):
    old, urls, _cand = conflict(app)
    code, _ = post(app, BROKER, urls, duplicate_action="new", accept_fields=["price_vnd"])
    assert code == 400
    code, _ = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old, accept_fields="price_vnd")
    assert code == 400
    code, _ = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old, accept_fields=[1])
    assert code == 400
    assert app.db.get_listing(old)["parsed"]["price_vnd"] == 8_600_000.0


def test_3d_update_is_not_blocked_by_the_rate_limit(app, monkeypatch):
    """An update adds no home, so the new-home rate limit does not apply to it (cap 300 removed 05/12)."""
    from db import listing_rules
    old, urls, _cand = conflict(app)
    monkeypatch.setattr(listing_rules, "listing_rate_limit_attempt",
                        lambda *_a, **_k: {"kind": "rate_limited", "text_vi": "đủ căn"})
    code, body = post(app, BROKER, urls, duplicate_action="update", duplicate_of=old, accept_fields=[])
    assert code == 200, (code, body)
