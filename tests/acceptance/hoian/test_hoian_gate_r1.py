"""HOIAN acceptance, gate round 1 (24/10/2026), NEW tests for product bugs shown
with a reproduction on the round 1 lane tree (base b420d41). Codex must not edit
this file (R21).

N1: a client text that names a district and a ward ("Sơn Trà hoặc Hòa Xuân")
    keeps the named district: on b420d41 the client matches the Sơn Trà listing,
    on the round 1 lane parse_client_freetext drops the district parse_query read
    (feat_clients.parse_client_freetext, the new "else: req.pop" lines).
N2: the client name Dương before a district is not a street marker: on b420d41
    "Chị Dương Hải Châu" gets Hải Châu, on the lane the folded "duong hai chau"
    is removed as a street (locations.guess_client_area street_markers).
N3: Q5 (Hoàng Sa = the Sơn Trà street) holds for a direct ward value too: the
    lane clears ward "Hoàng Sa" as outside the catalog (client_rules
    .outside_area_place) instead of placing it in Sơn Trà.
N4: "Trần Bạch Đằng" is another street; the Q4 Bạch Đằng reading (locations
    .guess_client_area, non_ward_areas) must not fire inside that name.
Synthetic texts only.
"""
import pytest

import db
import db.matching as matching
from decided_harness import set_pronoun
from hoian_harness import PHONE, UID, bot_paste, fold, fresh_db
from parity_helpers import web_call

WEB = UID + 700
DISTRICTS = ("Sơn Trà", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Ngũ Hành Sơn")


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


def _bot_matches(text, monkeypatch, stock):
    _confirm, reply, errors, rows = bot_paste(UID, text, monkeypatch)
    assert rows, (reply, errors)
    ids = {item["listing"]["id"] for item in matching.client_matches(UID, rows[0])["items"]}
    return {d for d, lid in stock[UID].items() if lid in ids}


def _web_matches(text, stock):
    status, parsed = web_call("POST", "/api/clients/parse", {"text": text}, WEB)
    assert status == 200, parsed
    fields = parsed.get("fields") or {}
    req = fields.get("requirements") or {}
    payload = {"name": "Minh", "phone": fields.get("phone") or ""}
    for key in ("district", "ward"):
        if req.get(key):
            payload[key] = req[key]
    if req.get("bedrooms") not in (None, ""):
        payload["bedrooms"] = req["bedrooms"]
    if req.get("max_price") not in (None, ""):
        payload["budget_max"] = req["max_price"]
    status, created = web_call("POST", "/api/clients", payload, WEB)
    assert status == 201, created
    code, body = web_call("GET", f"/api/client/{created['id']}/matches", None, WEB)
    assert code == 200, body
    ids = {item["id"] for item in body["items"]}
    return {d for d, lid in stock[WEB].items() if lid in ids}


N1_CASES = [("Sơn Trà hoặc Hòa Xuân", "Sơn Trà"), ("Hòa Khánh hoặc Thanh Khê", "Thanh Khê")]


@pytest.mark.parametrize("place, named", N1_CASES, ids=["son_tra_hoa_xuan", "hoa_khanh_thanh_khe"])
def test_hoian_n1_named_district_kept_bot(place, named, stock, monkeypatch):
    got = _bot_matches(f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr", monkeypatch, stock)
    # b420d41: the stored client matches the named district (measured by the gate).
    assert named in got, (place, sorted(got))  # PINNED: red on the round 1 lane


@pytest.mark.parametrize("place, named", N1_CASES, ids=["son_tra_hoa_xuan", "hoa_khanh_thanh_khe"])
def test_hoian_n1_named_district_kept_web(place, named, stock):
    got = _web_matches(f"Anh Minh {PHONE} cần thuê 2PN ở {place} dưới 10tr", stock)
    assert named in got, (place, sorted(got))  # PINNED: red on the round 1 lane


def test_hoian_n2_name_duong_is_not_a_street_bot(stock, monkeypatch):
    got = _bot_matches(f"Chị Dương Hải Châu {PHONE} cần thuê 2PN dưới 10tr", monkeypatch, stock)
    # b420d41 reads Hải Châu; a client saved with no area would match every district.
    assert got == {"Hải Châu"}, sorted(got)  # PINNED: red on the round 1 lane


def test_hoian_n2_name_duong_is_not_a_street_web(stock):
    got = _web_matches(f"Chị Dương Hải Châu {PHONE} cần thuê 2PN dưới 10tr", stock)
    assert got == {"Hải Châu"}, sorted(got)  # PINNED: red on the round 1 lane


def test_hoian_n2_guard_street_word_still_a_street(stock, monkeypatch):
    # R17 guard: the real street word keeps working (green on the lane).
    got = _bot_matches(f"Chị Lan {PHONE} cần thuê 2PN đường Núi Thành, Hải Châu dưới 10tr",
                       monkeypatch, stock)
    assert got == {"Hải Châu"}, sorted(got)


@pytest.mark.parametrize("path", ["bot", "web"])
def test_hoian_n4_tran_bach_dang_is_not_bach_dang(path, stock, monkeypatch):
    # N4: "Trần Bạch Đằng" is another street, not the Bạch Đằng area of Q4. b420d41
    # reads no area (every district); the lane reads Hải Châu only. Corpus: 3 of 3
    # RID leads and 11 of 38 RID posts that newly read Hải Châu come from this name.
    text = f"Chị Lan {PHONE} cần thuê 2PN gần Trần Bạch Đằng dưới 10tr"
    got = _bot_matches(text, monkeypatch, stock) if path == "bot" else _web_matches(text, stock)
    assert got == set(DISTRICTS), sorted(got)  # PINNED: red on the round 1 lane


def test_hoian_n4_guard_bach_dang_street_still_hai_chau(stock, monkeypatch):
    # R17 guard (green on the lane): the Bạch Đằng street itself stays Hải Châu (Q4).
    # Cập nhật 17/11 theo quyết định Khanh 17/11 (AREAFIX 2): "đường X" là đường, không theo
    # luật 5 km của V6.5 981e8846; "gần đường Bạch Đằng" -> Hải Châu. Kỳ vọng giữ nguyên.
    got = _bot_matches(f"Chị Lan {PHONE} cần thuê 2PN gần đường Bạch Đằng dưới 10tr",
                       monkeypatch, stock)
    assert got == {"Hải Châu"}, sorted(got)


def test_hoian_n3_direct_ward_hoang_sa_is_son_tra(stock):
    status, created = web_call("POST", "/api/clients",
                               {"name": "Minh", "ward": "Hoàng Sa", "bedrooms": 2,
                                "budget_max": 10_000_000}, WEB)
    assert status == 201, created
    code, body = web_call("GET", f"/api/client/{created['id']}/matches", None, WEB)
    assert code == 200, body
    ids = {item["id"] for item in body["items"]}
    got = {d for d, lid in stock[WEB].items() if lid in ids}
    # Q5: Hoàng Sa is the Sơn Trà street, so no "not in the catalog" sentence either.
    notes = [v for v in created.values() if isinstance(v, str) and "hoang sa" in fold(v)]
    assert (got, notes) == ({"Sơn Trà"}, []), (sorted(got), notes)  # PINNED: red on the round 1 lane
