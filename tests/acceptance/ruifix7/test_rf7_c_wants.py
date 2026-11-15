"""RUIFIX7 C - the renter side of MATCHCODE (spec section C; .coord/matchcode/spec.md section 5).

C1  the renter's coded wants reach the hidden client row that the shared matcher reads (db/renter.py);
C2  the public page /s/ tells a pet owner "Small pets only" and shows the "Khớp: ..." / "Matches: ..." line;
C3  renter_offers.fit_criteria scores the same soft wants with matching.soft_fit (one rule, bot = web).
Worlds: matchcode harness (fresh temp DB, real create_listing / create_client / matching).
"""
import datetime as dt
import json

import pytest

import rf7_harness  # noqa: F401
from rf7_harness import LANGS, written_in
from mc_harness import UID, client, fold, fresh_db, listing  # noqa: F401

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()
EN = ("Need 2 bedrooms in Son Tra under 15m, with a swimming pool, sea view, long term, "
      "foreigner, I have an electric scooter")
VI = "Cần 2PN Sơn Trà dưới 15tr, có hồ bơi, view biển, thuê dài hạn, người nước ngoài, có xe điện"


def _request(text, lang="en", tg=70011):
    from renter import renter_rules
    from db import renter
    parsed = renter_rules.read_request(text, NOW)["parsed"]
    return renter.create_request(tg, "Lan", parsed, text, language=lang, now=NOW), parsed


def _criteria(rid):
    from db import match, renter
    return match.request_criteria({"client_id": renter.VIRTUAL_CLIENT_PREFIX + rid})


# ---- C1 ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text,lang", [(EN, "en"), (VI, "vi")], ids=["en", "vi"])
def test_c1_wants_reach_the_matcher_input(fresh_db, text, lang):
    rid, _ = _request(text, lang)
    c = _criteria(rid)
    assert "pool" in (c.get("want_amenities") or []), c
    assert "sea" in (c.get("want_views") or []), c
    assert c.get("want_lease_type") == "long_term", c
    assert c.get("needs_foreigner_ok") and c.get("needs_ev"), c


def test_c1_stay_length_reaches_the_matcher_input(fresh_db):
    rid, _ = _request("Need 2 bedrooms in Son Tra under 15m, stay 12 months")
    assert _criteria(rid).get("lease_months") == 12


def test_c1_negated_want_is_not_a_want(fresh_db):
    rid, _ = _request("Cần 2PN Sơn Trà dưới 15tr, không cần hồ bơi", "vi")
    assert "pool" not in (_criteria(rid).get("want_amenities") or [])


def test_c1_editing_the_request_rewrites_the_wants(fresh_db):
    from renter import renter_rules
    from db import renter
    rid, _ = _request(EN)
    text = "Need 2 bedrooms in Son Tra under 15m"
    renter.update_request_fields(rid, renter_rules.read_request(text, NOW)["parsed"])
    c = _criteria(rid)
    assert not (c.get("want_amenities") or []) and not c.get("needs_ev"), c


def test_c1_pool_home_ranks_first_for_a_renter_who_wants_a_pool(fresh_db):
    import db.matching as matching
    plain = listing(photos=5)                       # wins the photo tie-break on main
    pool = listing(photos=3, amenities=["pool"])
    rid, _ = _request("Need 2 bedrooms in Son Tra under 15m, with a swimming pool")
    items = matching.responder_candidates(UID, _criteria(rid), now=NOW)["items"]
    ids = [i["listing"]["id"] for i in items]
    assert ids.index(pool) < ids.index(plain), ids


# ---- C2 /s/ ----------------------------------------------------------------------------------------------------------

def _page(lid, cid, lang):
    from db import share as share_db
    from webapp import share
    token = share_db.create_share_page(UID, [lid], title="RF7", client_id=cid, lang=lang)
    html, status = share.render_share_page(token, lang)
    assert status == 200, status
    return html


def _pet_notes(html):
    import re
    return [re.sub(r"<[^>]+>", "", n).strip()
            for n in re.findall(r"<[^>]*data-pet-note[^>]*>(.*?)</(?:span|div|p|small|strong)>", html, re.S)]


# Measured 10/11 on 29a0a54: the detail already lists the listing fact "Small pets only" for EVERY visitor (pet policy
# row).  C2 adds the client-specific note (MATCHCODE 4.2) for a pet owner, marked data-pet-note.
def test_c2_small_pets_note_for_a_pet_owner_in_english(fresh_db):
    lid = listing(photos=3, pet_policy="small_only")
    notes = _pet_notes(_page(lid, client(pets="1 dog"), "en"))
    assert notes and all("Small pets only" in n for n in notes), notes


def test_c2_small_pets_note_in_vietnamese(fresh_db):
    lid = listing(photos=3, pet_policy="small_only")
    notes = _pet_notes(_page(lid, client(pets="1 mèo"), "vi"))
    assert notes and all("thu cung nho" in fold(n) for n in notes), notes


@pytest.mark.parametrize("lang", ("ru", "zh", "ko"))
def test_c2_small_pets_note_is_translated(fresh_db, lang):
    lid = listing(photos=3, pet_policy="small_only")
    notes = _pet_notes(_page(lid, client(pets="1 cat"), lang))
    assert notes and all(written_in(lang, n) and "Small pets only" not in n for n in notes), (lang, notes)


def test_c2_no_pet_note_without_pets_or_without_client(fresh_db):
    lid = listing(photos=3, pet_policy="small_only")
    assert _pet_notes(_page(lid, client(), "en")) == []
    assert _pet_notes(_page(lid, None, "en")) == []
    assert _pet_notes(_page(listing(photos=3, pet_policy="allowed"), client(pets="1 dog"), "en")) == []


def test_c2_matches_line_on_the_page(fresh_db):
    lid = listing(photos=3, amenities=["pool"], view=["sea"])
    cid = client(want_amenities=["pool"], want_views=["sea"])
    en = _page(lid, cid, "en")
    assert "Matches:" in en and "pool" in en.lower(), "fit_note_text(..., 'en') on the detail"
    vi = _page(lid, cid, "vi")
    assert "Khớp:" in vi and "hồ bơi" in vi.lower()


def test_c2_no_matches_line_when_nothing_matches(fresh_db):
    lid = listing(photos=3, amenities=["gym"])
    assert "Matches:" not in _page(lid, client(want_amenities=["pool"]), "en")


# ---- C3 renter_offers.fit_criteria ---------------------------------------------------------------------------------

def _home(**parsed):
    base = {"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment"}
    base.update(parsed)
    return {"parsed": base, "status": "submitted"}


def _fields(text):
    from renter import renter_rules
    return renter_rules.read_request(text, NOW)["parsed"]


def test_c3_pool_home_scores_higher_for_a_pool_want(fresh_db):
    from renter import renter_offers
    from db import vntime
    f = _fields("Need 2 bedrooms in Son Tra under 15m, with a swimming pool")
    today = vntime.today()
    with_pool = renter_offers.fit_score(_home(amenities=["pool"]), f, today)
    without = renter_offers.fit_score(_home(amenities=["gym"]), f, today)
    assert with_pool > without, (with_pool, without)


@pytest.mark.parametrize("home,key", [
    (dict(amenities=["pool"]), "amenity"), (dict(amenities=["gym"]), "amenity"),
    (dict(view=["sea"]), "view"), (dict(foreigner_ok="no"), "foreigner_ok"), (dict(foreigner_ok="yes"), "foreigner_ok"),
    (dict(ev_policy="not_allowed"), "ev"), (dict(lease_type="short_term"), "lease"),
    (dict(available_from="2027-03-01"), "move_in"),
])
def test_c3_renter_fit_equals_the_shared_soft_fit(fresh_db, home, key):
    """One rule: for every soft criterion the renter row fit equals matching.soft_fit for the same request."""
    import db.matching as matching
    from renter import renter_offers
    from db import vntime
    rid, parsed = _request(EN + ", move in 2026-12-01")
    h = _home(**home)
    parts, _ = matching.soft_fit(h, _criteria(rid))
    rows = {r["key"]: r["fit"] for r in renter_offers.fit_criteria(h, parsed, vntime.today())}
    assert key in parts and key in rows, (key, parts, rows)
    assert rows[key] == parts[key][1], (key, rows[key], parts[key])


@pytest.mark.parametrize("lang", LANGS)
def test_c3_new_gap_labels_exist_in_five_languages(lang):
    from renter import renter_text
    seen = {}
    for key in ("amenity", "view", "foreigner_ok", "ev", "lease"):
        label = renter_text.get("offer_crit_" + key, lang)
        assert label and label != "offer_crit_" + key and written_in(lang, label), (lang, key, label)
        seen[key] = label
    assert len(set(seen.values())) == 5, seen
