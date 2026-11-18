"""HOIAN acceptance, owner decisions 23/10/2026: matching can place the client.

Written by the gate (round 0b, base f01dfb2). Codex must not edit this file (R21).
The client is created through the real bot paste and the real web paste box,
then matched by the shared rule the bot calls (db.matching.client_matches,
feat_clients.py:1595) and by GET /api/client/{id}/matches (webapp/server.py:351).
Three sendable 2PN listings at 8tr, one per old district.
Q4/Q5: a placed area gets only the listings of its district.
Q1/Q2: a client saved without area gets every district.
"""
import pytest

import db
import db.matching as matching
from decided_harness import bot_paste_decided, decided_text, set_pronoun, web_paste_decided
from hoian_harness import UID, fresh_db
from parity_helpers import web_call

WEB = UID + 500
DISTRICTS = ("Sơn Trà", "Hải Châu", "Ngũ Hành Sơn")


@pytest.fixture
def stock(fresh_db):
    out = {}
    for uid in (UID, WEB):
        set_pronoun(uid)
        db.set_tier(uid, "pro")
        out[uid] = {d: db.create_listing(uid, status="submitted", photo_file_ids=["p1"],
                                         parsed={"price_vnd": 8_000_000, "bedrooms": 2,
                                                 "district": d})
                    for d in DISTRICTS}
    return out


# Cập nhật 17/11 theo V6.5 981e8846: "ở Bạch Đằng" đứng riêng -> các phường trong 5 km (Hải Châu, Hòa Cường, An Hải,
# Thanh Khê, An Khê, Sơn Trà), nên khớp căn Hải Châu và Sơn Trà; An Thượng (Ngũ Hành Sơn, Hòa Xuân)
# vẫn chỉ khớp căn Ngũ Hành Sơn. Web an_thuong đỏ trước đây vì harness không gửi accepted_areas.
CASES = [("An Thượng", ("Ngũ Hành Sơn",)), ("Bạch Đằng", ("Hải Châu", "Sơn Trà")),
         ("Phước Mỹ", ("Sơn Trà",)), ("Phước Ninh", ("Hải Châu",)),
         ("Hoàng Sa", ("Sơn Trà",)), ("Hội An", DISTRICTS),
         ("Hội An hoặc Đà Nẵng", DISTRICTS)]
IDS = ["an_thuong", "bach_dang", "phuoc_my", "phuoc_ninh", "hoang_sa", "hoi_an", "hoi_an_or_da_nang"]


@pytest.mark.parametrize("place, wanted", CASES, ids=IDS)
def test_hoian_bot_client_gets_the_listings_of_its_district(place, wanted, stock, monkeypatch):
    _confirm, reply, _errors, rows = bot_paste_decided(UID, decided_text(place), monkeypatch)
    expected = {stock[UID][d] for d in wanted}
    got = set()
    if rows:
        got = {item["listing"]["id"] for item in matching.client_matches(UID, rows[0])["items"]}
    # Today: An Thượng / Bạch Đằng / Phước Mỹ / Phước Ninh match all three
    # districts (no district stored); Hoàng Sa / Hội An are not saved at all.
    assert got == expected, (place, rows, reply)  # PINNED: red on f01dfb2


@pytest.mark.parametrize("place, wanted", CASES, ids=IDS)
def test_hoian_web_client_gets_the_listings_of_its_district(place, wanted, stock):
    _parsed, status, created = web_paste_decided(WEB, decided_text(place))
    expected = {stock[WEB][d] for d in wanted}
    got = set()
    if status == 201:
        code, body = web_call("GET", f"/api/client/{created['id']}/matches", None, WEB)
        assert code == 200, body
        got = {item["id"] for item in body["items"]}
    assert got == expected, (place, status, created)  # PINNED: red on f01dfb2


def test_hoian_guard_inner_city_client_matching_unchanged(stock, monkeypatch):
    # R17 guard, green on f01dfb2.
    _c, _r, _e, rows = bot_paste_decided(UID, decided_text("Sơn Trà"), monkeypatch)
    got = {item["listing"]["id"] for item in matching.client_matches(UID, rows[0])["items"]}
    assert got == {stock[UID]["Sơn Trà"]}
