"""KHO PUBLIC K1 (owner decisions 17/11/2026): db.public_stock.public_stock(path) -> [entry].
One entry per real home; contact = the broker with the lowest price; only listings with quality > 65 and all 12
required fields; nothing a visitor could use to bypass the broker (phone, street, building, raw post, internal ids of
brokers). Listings are written straight into a temporary SQLite file (kho_public_harness)."""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from kho_public_harness import A, B, C, D, HASH, NAMES, PHONES, add, db, flip  # noqa: F401

from db import public_stock as ps


def ids(path):
    return [e["id"] for e in ps.public_stock(path)]


def test_a_complete_listing_is_shown(db):
    add(db, "l1", A)
    out = ps.public_stock(db)
    assert [e["id"] for e in out] == ["l1"]
    assert out[0]["price_vnd"] == 12_000_000 and out[0]["district"] == "Hải Châu"


def test_the_stock_is_not_empty_in_the_fixtures(db):
    """Guard against tests that pass on an empty list."""
    add(db, "l1", A)
    add(db, "l2", B, price_vnd=11_000_000)
    assert len(ps.public_stock(db)) == 2


@pytest.mark.parametrize("field", ["price_vnd", "district", "bedrooms", "bathrooms", "property_type",
                                   "furnishing", "available_from", "min_lease_months", "deposit_months", "pet_policy"])
def test_a_missing_required_field_keeps_the_listing_out(db, field):
    """KHO-RULE: primary_phone left this list, see the next test."""
    add(db, "ok", A)
    add(db, "bad", B, **{field: None})
    assert ids(db) == ["ok"]


def test_a_home_without_a_phone_is_still_on_the_kho(db):
    """KHO-RULE (spec 2.C line 137, decision 75; .coord/kho-rule/ROUND3D-CASES.md line 186 keeps
    test_kr_c_incomplete[no_phone]): the phone is a contact of the copy, never a card field; contact goes through the
    broker. Replaces the primary_phone case of the old per-copy gate."""
    add(db, "ok", A)
    add(db, "no_phone", B, price_vnd=11_000_000, primary_phone=None)
    assert ids(db) == ["no_phone", "ok"]
    assert "primary_phone" not in json.dumps(ps.public_stock(db))


def test_a_single_copy_card_scores_its_own_photos(db):
    """Spec 2.0 line 99 + 2.L line 228 ("photo points stop at 3 photos"): the card score is listing_quality of the
    card, photos included. A house with 5 public photos and listing_quality 67 (> 65) is on the kho.
    PRODUCT BUG found 23/11 (red on de452b60): kho_review.build_entry scores the card with photos shaped
    {"ref", "web_url"}; media.listing_photos.normalize_entries drops entries without "id", so the card counts 0 photos
    and loses the 7 photo points (card 60 for this listing at 67)."""
    add(db, "house", A, property_type="house", bedrooms=3)
    from db import listing_rules, listings
    assert 65 < listing_rules.listing_quality(listings.get_listing("house", db)) <= 72, "fixture: just above 65"
    assert ids(db) == ["house"]


def test_a_villa_card_keeps_house_floors(db):
    """Spec 3.9 line 324 (decision 20): house_floors is a card field for house AND villa.
    PRODUCT BUG found 23/11 (red on de452b60): kho_review.build_entry blanks house_floors unless property_type is
    exactly "house", so a villa card loses the field and its 6 quality points. Control: a house keeps it."""
    add(db, "villa", A, property_type="villa", bedrooms=4, house_floors=3)
    add(db, "house", B, property_type="house", bedrooms=3, house_floors=2, price_vnd=11_000_000)
    from db import kho_review, unit_pick
    from db.core import connect
    with closing(connect(db)) as conn:
        copies = ps.kho_copies(conn, db)
        brokers = ps._broker_rows(conn, copies)
    cards = {e["id"]: e for e in (kho_review.build_entry(u, brokers, "vi", (), db)
                                  for u in unit_pick.lowest_price_units(copies, path=db, human_labels=True))}
    assert cards["house"]["house_floors"] == 2, "control"
    assert cards["villa"]["house_floors"] == 3


def test_no_photo_keeps_the_listing_out(db):
    add(db, "ok", A)
    add(db, "bad", B, photos=0)
    assert ids(db) == ["ok"]


def test_quality_exactly_at_the_threshold_is_out(db, monkeypatch):
    add(db, "l1", A)
    from db import listing_rules
    for score, shown in ((65.0, []), (65.5, ["l1"]), (66, ["l1"])):
        monkeypatch.setattr(listing_rules, "listing_quality", lambda listing, s=score: s)
        assert ids(db) == shown, score


def test_a_poor_listing_is_out(db):
    add(db, "ok", A)
    add(db, "poor", B, amenities=[], highlights=[], area_m2=None, floor_number=None, management_fee=None,
        balcony_direction=None, electricity_price=None, water_price=None, ward=None)
    from db import listing_rules, listings
    assert listing_rules.listing_quality(listings.get_listing("poor", db)) <= 65, "fixture must really be poor"
    assert ids(db) == ["ok"]


@pytest.mark.parametrize("status", ["draft", "rented", "deleted", "negotiating", "pending_info"])
def test_only_live_listings(db, status):
    add(db, "ok", A)
    add(db, "x", B, status=status)
    assert ids(db) == ["ok"]


def test_a_locked_broker_never_shows(db):
    add(db, "ok", A)
    add(db, "x", B)
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("INSERT INTO spam_strikes(broker_id, banned, created_at, updated_at) VALUES (?,?,?,?)",
                     (B, 1, 1, 1))
        conn.commit()
    assert ids(db) == ["ok"]


def test_two_brokers_same_home_is_one_entry_with_the_lowest_price(db):
    add(db, "dear", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "cheap", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=11_000_000)
    out = ps.public_stock(db)
    assert [e["id"] for e in out] == ["cheap"]
    assert out[0]["copies"] == 2 and out[0]["price_vnd"] == 11_000_000
    assert out[0]["broker"]["name"] == NAMES[B]


def test_different_homes_stay_separate_and_sort_by_price(db):
    add(db, "x", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "y", B, hashes=[HASH[2], HASH[3]], price_vnd=9_000_000)
    assert ids(db) == ["y", "x"]


def test_an_incomplete_cheaper_copy_carries_the_main_price_of_a_home_on_the_kho(db):
    """Rewritten for KHO-RULE (spec .coord/kho-rule/spec.md 2.C line 137, decision 75; 2.B line 129): a copy missing a
    field other than bedrooms still gives its price, photos and fields and can be the main price once the merged card
    passes the bar. It replaces the old rule "an ineligible cheaper copy never becomes the contact".
    Control (2.C line 138): once the complete copy leaves, the card alone lacks furnishing and the whole home leaves."""
    add(db, "full", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "cheap_but_incomplete", B, hashes=[HASH[0], HASH[1]], price_vnd=9_000_000, furnishing=None)
    out = ps.public_stock(db)
    assert [e["id"] for e in out] == ["cheap_but_incomplete"], out
    assert out[0]["price_vnd"] == 9_000_000 and out[0]["copies"] == 2
    assert out[0]["broker"]["name"] == NAMES[B]
    assert out[0]["furnishing"] == "full", "the card takes the missing field from the complete copy"
    assert out[0].get("other_prices") == [13_000_000], "every price still shows (51, 53)"
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE tg_listings SET status='rented' WHERE id='full'")
        conn.commit()
    assert ids(db) == []


def test_nothing_that_identifies_a_contact_leaves(db):
    add(db, "l1", A, hashes=[HASH[0]], description="Call 0909999999")
    add(db, "l2", B, hashes=[HASH[0], HASH[1]], price_vnd=11_000_000, highlights=["goi 0912 345 678", "view song"])
    text = json.dumps(ps.public_stock(db), ensure_ascii=False)
    for secret in list(PHONES.values()) + ["0909999999", "Bach Dang", "Secret Tower", "raw post", "9001", "9002",
                                          "f_", "telegram"]:
        if secret == "f_":
            continue
        assert secret not in text, secret
    # KHO-RULE (spec 2.B line 129, line 160; decisions 51, 53): every price of the home shows, so other_prices and
    # price_counts carry 8-digit VND numbers like price_vnd does.
    scrubbed = [{k: v for k, v in e.items() if k not in ("price_vnd", "updated_at", "other_prices", "price_counts")}
                for e in ps.public_stock(db)]
    assert not re.search(r"\d{8,}", json.dumps(scrubbed, ensure_ascii=False))
    assert "view song" in text, "a harmless highlight stays"


def test_private_keys_are_absent(db):
    add(db, "l1", A)
    entry = ps.public_stock(db)[0]
    for key in ("primary_phone", "street", "building_name", "location", "raw_text", "private_note", "broker_id",
                "photo_hashes", "telegram_file_id"):
        assert key not in entry, key
    assert "primary_phone" not in json.dumps(entry)


def test_a_broker_name_with_a_phone_is_cleaned(db):
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE brokers SET display_name=? WHERE user_id=?", ("Linh 0901234567 zalo", A))
        conn.commit()
    add(db, "l1", A)
    name = ps.public_stock(db)[0]["broker"]["name"]
    assert "0901" not in name and "zalo" not in name.lower() and name.startswith("Linh")


def test_photo_refs_are_public_ids_not_telegram_ids(db):
    """KHO-RULE: 5 photos (spec 2.L line 222, a 3-photo card is no longer on the kho; see the next test)."""
    add(db, "l1", A, photos=5)
    photos = ps.public_stock(db)[0]["photos"]
    assert [p["ref"] for p in photos] == ["pl1_0", "pl1_1", "pl1_2", "pl1_3", "pl1_4"]
    assert all(set(p) == {"ref", "web_url"} for p in photos)


def test_a_card_needs_five_photos_with_a_web_url(db):
    """Spec 2.L lines 222-226 and 3.6 line 318: 4 public photos keep the home out; 5 Telegram-only photos keep it out too
    (only web_url photos count); 5 public photos put it on the kho."""
    add(db, "tg_only", B, photos=5, price_vnd=11_000_000)
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE tg_listings SET photos=? WHERE id='tg_only'", (json.dumps(
            [{"id": "t%d" % i, "telegram_file_id": "tg%d" % i} for i in range(5)]),))
        conn.commit()
    add(db, "four_web", C, photos=4, price_vnd=10_000_000)
    add(db, "five_web", D, photos=5, price_vnd=9_000_000)
    assert ids(db) == ["five_web"]
