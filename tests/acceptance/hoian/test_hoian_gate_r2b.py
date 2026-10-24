"""HOIAN acceptance, gate round 2 (24/10/2026), NEW tests for product bugs shown
with a reproduction on the round 2 lane tree (merged on main 0db6ccc). Codex must
not edit this file (R21). Synthetic texts only.

N5: a text that names a district and a ward of another district keeps both, as
    on main: "Hòa Khánh hoặc Thanh Khê" is (Thanh Khê, Hòa Khánh) on main and
    matches Thanh Khê and Liên Chiểu; round 2 client_rules.client_area replaces
    the area with {district: parse_query district, ward: None}, so Hòa Khánh
    (Liên Chiểu) is lost. Corpus: the same 3 RID leads as round 1 item 7 now
    lose the other area they named.
N6: the street word written with a capital letter ("Đường Núi Thành",
    "ĐƯỜNG NÚI THÀNH") is still the street word: round 2 matches the marker
    case-sensitively, so the client is told "Núi Thành chưa có trong danh mục"
    (Must not happen 6).
"""
import pytest

import db
import db.matching as matching
from decided_harness import set_pronoun
from hoian_harness import PHONE, UID, bot_paste, fold, fresh_db
from parity_helpers import web_call

WEB = UID + 1100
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


def _bot(text, monkeypatch, stock):
    confirm, reply, errors, rows = bot_paste(UID, text, monkeypatch)
    assert rows, (reply, errors)
    ids = {i["listing"]["id"] for i in matching.client_matches(UID, rows[0])["items"]}
    return confirm, {d for d, lid in stock[UID].items() if lid in ids}


def _web(text, stock):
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
    ids = {i["id"] for i in body["items"]}
    return parsed, created, {d for d, lid in stock[WEB].items() if lid in ids}


N5_CASES = [("Hòa Khánh hoặc Thanh Khê", {"Thanh Khê", "Liên Chiểu"}),
            ("Sơn Trà hoặc Hòa Xuân", {"Sơn Trà", "Cẩm Lệ"})]


@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("place, named", N5_CASES, ids=["hoa_khanh_thanh_khe", "son_tra_hoa_xuan"])
def test_hoian_n5_named_district_and_ward_both_kept(place, named, path, stock, monkeypatch):
    text = f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr"
    got = _bot(text, monkeypatch, stock)[1] if path == "bot" else _web(text, stock)[2]
    # 0db6ccc (main): both named areas match (measured by the gate).
    assert named <= got, (place, sorted(got))  # PINNED: red on the round 2 lane


N6_TEXTS = ["Đường Núi Thành", "ĐƯỜNG NÚI THÀNH", "Đường Đông Giang"]


@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("street", N6_TEXTS, ids=["title", "upper", "dong_giang"])
def test_hoian_n6_capital_street_word_not_reported(street, path, stock, monkeypatch):
    text = f"Chị Lan {PHONE} cần thuê 2PN {street} dưới 10tr"
    place = fold(street).split(" ", 1)[1]
    if path == "bot":
        confirm, _got = _bot(text, monkeypatch, stock)
        said = [l for l in confirm.splitlines() if place in fold(l) and "khu vuc:" not in fold(l)
                and "danh muc" in fold(l)]
    else:
        parsed, created, _got = _web(text, stock)
        said = [v for b in (parsed, created) for v in b.values()
                if isinstance(v, str) and place in fold(v) and "danh muc" in fold(v)]
    # A street is not a commune: no "not in the area catalog" sentence names it.
    assert said == [], said  # PINNED: red on the round 2 lane


def test_hoian_n6_guard_lowercase_street_word(stock, monkeypatch):
    # R17 guard (green on the round 2 lane).
    confirm, _got = _bot(f"Chị Lan {PHONE} cần thuê 2PN gần đường Núi Thành dưới 10tr", monkeypatch, stock)
    assert not [l for l in confirm.splitlines() if "nui thanh" in fold(l) and "danh muc" in fold(l)], confirm
