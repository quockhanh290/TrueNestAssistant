"""MATCHCODE acceptance: reading the new client requirements (spec section 2).

Written by the gate (round 0, base 7328549). The coder must not edit this file (R21).
Owner decision 09/11 (A): amenities, views, lease type, foreigner, EV are read
into coded client fields.  One parser for bot and web
(db/client_rules.read_client_requirements, called by the bot paste through
feat_clients.parse_client_freetext :280-298 and by POST /api/clients/parse,
webapp/api_clients_deals.py:51-53).
Assertions check meaning (codes / booleans), never sentences (G10).
"""
import pytest

import db
from db import client_rules
from mc_harness import UID, WANT_KEYS, bot_paste, fresh_db, web_call, web_parse, wants_of  # noqa: F401

PRE = pytest.mark.xfail(strict=True, reason="MATCHCODE pre-code")

VI_FULL = ("Chị Lan 0905123456 cần thuê 2PN Sơn Trà dưới 15tr, cần hồ bơi, view biển, "
           "cho người nước ngoài, có sạc xe điện")
EN_FULL = ("Mr John 0905123457 needs a 2 bedroom apartment in Son Tra, need pool, sea view, "
           "foreigner friendly, EV charging")
FULL_WANTS = {"want_amenities": ["pool"], "want_views": ["sea"], "want_lease_type": None,
              "needs_foreigner_ok": True, "needs_ev": True}


@PRE
@pytest.mark.parametrize("text", [VI_FULL, EN_FULL], ids=["vi", "en"])
def test_shared_reader_reads_all_four_wants(text):
    # codes: data/listing_codes.json amenities.pool, view.sea
    assert wants_of(client_rules.read_client_requirements(text)) == FULL_WANTS


@PRE
@pytest.mark.parametrize("text", [VI_FULL, EN_FULL], ids=["vi", "en"])
def test_bot_paste_and_web_parse_read_the_same_wants(text, fresh_db):
    stored = bot_paste(UID, text)
    parsed = web_parse(UID + 1, text)
    assert wants_of(stored) == FULL_WANTS
    assert wants_of(parsed) == wants_of(stored)


@PRE
def test_many_amenities_are_all_kept():
    req = client_rules.read_client_requirements(
        "Anh Nam cần 2PN Hải Châu 12tr có gym, thang máy, ban công, chỗ đậu xe")
    assert sorted(req.get("want_amenities") or []) == ["balcony", "elevator", "gym", "parking"]
    assert not req.get("want_views")


@PRE
@pytest.mark.parametrize("text, code", [
    ("Chị Mai cần 1PN Sơn Trà 8tr, thuê ngắn hạn", "short_term"),
    ("Need a 1 bedroom in Son Tra, short-term rental", "short_term"),
    ("Chị Mai cần 1PN Sơn Trà 8tr, thuê dài hạn", "long_term"),
], ids=["vi_short", "en_short", "vi_long"])
def test_explicit_lease_type_words(text, code):
    assert client_rules.read_client_requirements(text).get("want_lease_type") == code


# ---- must-stay-empty probes (R17): an empty field beats a false value ----
NEGATIVE = [
    "Chị Hoa 0905000001 cần 2PN Hải Châu dưới 10tr",
    "Chị Hoa cần 2PN Hải Châu dưới 10tr, không cần hồ bơi",
    "Chị Hoa cần 2PN Mỹ An, nhà gần biển",
    "Anh Tú cần 2PN Sơn Trà, khách Việt, không có xe điện",
    "Chị Hoa cần 2PN Sơn Trà, thuê 12 tháng",
    "2 bedroom in Son Tra near the beach, no pool needed",
]


@pytest.mark.parametrize("text", NEGATIVE, ids=["plain", "no_pool", "near_beach_not_view",
                                                "no_ev_vietnamese", "months_only", "en_no_pool"])
def test_negative_probes_stay_empty(text):
    req = client_rules.read_client_requirements(text)
    w = wants_of(req)
    assert "pool" not in w["want_amenities"]
    assert w["want_views"] == []
    assert w["needs_foreigner_ok"] is False
    assert w["needs_ev"] is False
    assert w["want_lease_type"] is None


def test_months_only_keeps_lease_months():
    # lock: db/client_rules.parse_client_extras :675 reads "thuê 12 tháng"
    req = client_rules.read_client_requirements("Chị Hoa cần 2PN Sơn Trà, thuê 12 tháng")
    assert req.get("lease_months") == 12


@PRE
def test_text_edit_adds_wants_and_keeps_old_ones(fresh_db):
    stored = bot_paste(UID, "Chị Lan 0905123456 cần thuê 2PN Sơn Trà dưới 15tr, cần hồ bơi")
    db.update_client(stored["id"], broker_id=UID, want_amenities=["pool"])
    merged = client_rules.merge_requirements(UID, stored["id"], "cần thêm gym, view sông")
    assert sorted(merged.get("want_amenities") or []) == ["gym", "pool"]
    assert merged.get("want_views") == ["river"]
    unchanged = client_rules.merge_requirements(UID, stored["id"], "ngân sách 14tr")
    assert unchanged.get("want_amenities") == ["pool"]


# ---- storage through the mini app routes ----
@PRE
def test_web_create_get_and_update_new_fields(fresh_db):
    payload = {"name": "Lan", "district": "Sơn Trà", "bedrooms": 2, "budget_max": 15_000_000,
               "want_amenities": ["pool", "gym"], "want_views": ["sea"],
               "want_lease_type": "long_term", "needs_foreigner_ok": True, "needs_ev": False}
    status, created = web_call("POST", "/api/clients", payload, UID)
    assert status == 201, created
    cid = created["id"]
    status, body = web_call("GET", f"/api/client/{cid}", None, UID)
    assert status == 200
    assert wants_of(body) == {"want_amenities": ["gym", "pool"], "want_views": ["sea"],
                              "want_lease_type": "long_term", "needs_foreigner_ok": True,
                              "needs_ev": False}
    status, body = web_call("PUT", f"/api/client/{cid}",
                            {"want_views": ["river", "city"], "needs_ev": True}, UID)
    assert status == 200, body
    client = db.get_client(cid, broker_id=UID)
    assert sorted(client["want_views"]) == ["city", "river"]
    assert client["needs_ev"] in (True, 1)
    assert client["want_amenities"] == ["pool", "gym"] or sorted(client["want_amenities"]) == ["gym", "pool"]


@PRE
@pytest.mark.parametrize("field, value", [
    ("want_amenities", ["pool", "spaceship"]), ("want_views", "sea"),
    ("want_lease_type", "forever"),
], ids=["bad_amenity", "views_not_list", "bad_lease_type"])
def test_web_rejects_unknown_codes_with_field_reason(field, value, fresh_db):
    status, created = web_call("POST", "/api/clients",
                               {"name": "Lan", "district": "Sơn Trà", "bedrooms": 2}, UID)
    assert status == 201
    status, body = web_call("PUT", f"/api/client/{created['id']}", {field: value}, UID)
    assert status == 400
    names = {body.get("field")} | {f.get("field") for f in (body.get("fields") or [])
                                   if isinstance(f, dict)}
    assert field in names
    assert body.get("reason") != "unknown_field"
    assert body.get("error_vi")


@PRE
def test_old_client_reads_empty_new_fields(fresh_db):
    # a client saved without the new fields: lists empty, flags false, keys present
    status, created = web_call("POST", "/api/clients",
                               {"name": "Lan", "district": "Sơn Trà", "bedrooms": 2}, UID)
    status, body = web_call("GET", f"/api/client/{created['id']}", None, UID)
    for key in WANT_KEYS:
        assert key in body, key
    assert wants_of(body) == wants_of({})


@PRE
def test_migration_adds_columns_and_is_idempotent(fresh_db):
    import sqlite3
    import config
    db.init_db()            # second run must not fail
    conn = sqlite3.connect(config.DB_PATH)
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(clients)")}
    finally:
        conn.close()
    assert set(WANT_KEYS) <= cols
