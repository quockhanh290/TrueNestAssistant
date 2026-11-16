"""LOCCREATE acceptance tests (Opus, round 0, 08/11/2026). Spec: .coord/loccreate/spec.md.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here; make the
tests pass in product code. If a test looks wrong, stop and report file:line and the reason.

Each test says which spec rule it pins and why it is red on a7eb968 ("RED:") or why it is a green
guard that must stay green ("GUARD:"). Every test runs on a fresh temporary SQLite file (never
broker_bot.db). Never import this file outside pytest (tests/conftest.py isolates the DB first).
"""
from contextlib import closing
import asyncio
import datetime as dt
import json
import os
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from core import config
import db

DATA = Path(__file__).resolve().parent / "data" / "loccreate_rid50.json"
BOT_BROKER = 7901
WEB_BROKER = 7902
PHOTO_URL = "/media/" + "a" * 32 + ".jpg"

BASE = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "bedrooms": 2, "bathrooms": 1, "property_type": "house",
    "furnishing": "full", "available_from": dt.date.today().isoformat(),
    "min_lease_months": 6, "deposit_months": 1, "pet_policy": "allowed",
}


@pytest.fixture
def fresh(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "loccreate.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (BOT_BROKER, WEB_BROKER):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh", phone="0905123456")
        db.set_tier(uid, "max")
    return path


def _create(lenient, **loc):
    parsed = dict(BASE)
    parsed.update(loc)
    out = db.create_listing(BOT_BROKER, status="submitted", parsed=parsed,
                            raw_text="Cho thuê nhà nguyên căn " + "x" * 40,
                            photo_file_ids=["p1", "p2", "p3"], lenient=lenient)
    listing_id = out[0] if lenient else out
    return listing_id, db.get_listing(listing_id)["parsed"]


def _events(listing_id):
    import sqlite3
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        return [r[0] + " -> " + r[1] for r in conn.execute(
            "SELECT COALESCE(old_status,''), COALESCE(new_status,'') FROM tg_events"
            " WHERE listing_id = ?", (listing_id,))]


# ------------------------------------------------ rule 1: one gate in db.create_listing
@pytest.mark.parametrize("lenient", [False, True])
@pytest.mark.parametrize("typed, want", [
    ("Hải Phòng", "Đường Hải Phòng"),          # catalog name carries the "Đường" prefix
    ("hai phong", "Đường Hải Phòng"),          # no accents
    ("12 le duan", "12 Lê Duẩn"),              # house-number prefix kept as typed
    ("K12 Lê Duẩn", "K12 Lê Duẩn"),            # kiệt prefix kept, catalog name already exact
    ("le van quy", "Đường Lê Văn Quý"),
])
def test_create_stores_catalog_street(fresh, lenient, typed, want):
    """Rule 1. RED (except the already-exact K12 row): create_listing stores the street as given."""
    _lid, parsed = _create(lenient, district="Sơn Trà", street=typed)
    assert parsed.get("street") == want


def test_create_keeps_unknown_street_as_typed(fresh):
    """Rule 1. RED: stored with its stray spaces. After the fix a name outside the catalog is stored
    trimmed (canonical_street), never dropped or invented."""
    _lid, parsed = _create(False, district="Sơn Trà", street="  Kiệt   Hoa Sứ Lạ  ")
    assert parsed.get("street") == "Kiệt Hoa Sứ Lạ"


@pytest.mark.parametrize("lenient", [False, True])
@pytest.mark.parametrize("typed, want", [
    ("golden bay", "Danang Golden Bay"),
    ("Monarchy", "The Monarchy"),
    ("hagl lakeview", "Hoang Anh Gia Lai Lakeview"),
])
def test_create_stores_catalog_building(fresh, lenient, typed, want):
    """Rule 1 (an AI / parser building alias). RED: stored as given."""
    _lid, parsed = _create(lenient, district="Sơn Trà", building_name=typed)
    assert parsed.get("building_name") == want


def test_create_keeps_unknown_building(fresh):
    """Rule 1. GUARD."""
    _lid, parsed = _create(False, district="Sơn Trà", building_name="Toà Xyz Không Có")
    assert parsed.get("building_name") == "Toà Xyz Không Có"


@pytest.mark.parametrize("lenient", [False, True])
@pytest.mark.parametrize("typed, want", [
    ("Hẻm ô tô", "car_alley"),
    ("hem xe may", "moto_alley"),
    ("Mặt tiền", "frontage"),
    ("CAR_ALLEY", "car_alley"),
])
def test_create_stores_alley_code(fresh, lenient, typed, want):
    """Rule 1. RED (except CAR_ALLEY, which may already be lowered by listing_value — any outcome
    other than the code is red): create_listing stores the Vietnamese label."""
    _lid, parsed = _create(lenient, district="Sơn Trà", alley_info=typed)
    assert parsed.get("alley_info") == want


@pytest.mark.parametrize("old_value", ["Hẻm", "Hẻm 3m"])
def test_create_keeps_old_alley_text(fresh, old_value):
    """Rule 1 / LOCFORM 2.6. GUARD: free text that is not a code or label is kept verbatim."""
    _lid, parsed = _create(False, district="Sơn Trà", alley_info=old_value)
    assert parsed.get("alley_info") == old_value


# ------------------------------------------------ rule 1: y/i and 2/9 move into location_fields
@pytest.mark.parametrize("typed, want", [
    ("Lí Tự Trọng", "Lý Tự Trọng"),
    ("li thai to", "Lý Thái Tổ"),
    ("2/9", "2 Tháng 9"),
    ("02/09", "2 Tháng 9"),
    ("Đường 2/9", "2 Tháng 9"),
    ("street 2/9", "2 Tháng 9"),
])
def test_location_fields_has_listing_ai_rules(fresh, typed, want):
    """Rule 1. RED: location_fields.canonical_street has neither the y/i match nor the 2/9 alias
    (both live only in listing_ai._canonical_street on a7eb968)."""
    from geo import location_fields
    assert location_fields.canonical_street(typed) == want
    assert location_fields.street_match(typed) == want


def test_street_match_is_none_outside_catalog(fresh):
    """Rule 1 (spec 2.1). RED: street_match does not exist yet. It must say "no match" with None
    (listing_ai uses it as its catalog test), unlike canonical_street, which falls back to the text."""
    from geo import location_fields
    assert location_fields.street_match("Đường Hoàn Toàn Không Có 999x") is None
    assert location_fields.street_match("") is None
    assert location_fields.street_match("12 le duan") == "12 Lê Duẩn"


def test_create_applies_yi_and_29_rules(fresh):
    """Rule 1 end to end. RED: create_listing does not canonicalise at all."""
    _lid, a = _create(False, district="Hải Châu", street="Lí Tự Trọng")
    _lid, b = _create(True, district="Hải Châu", street="đường 02/09")
    assert (a.get("street"), b.get("street")) == ("Lý Tự Trọng", "2 Tháng 9")


def test_listing_ai_has_no_private_street_rule(fresh):
    """Rule 1. RED: listing_ai still defines its own _canonical_street."""
    from ai import listing_ai
    assert not hasattr(listing_ai, "_canonical_street")


def test_listing_ai_street_goes_through_location_fields(fresh, monkeypatch):
    """Rule 1. RED: listing_ai never calls location_fields, so a changed shared rule does not
    reach the AI reading."""
    from ai import listing_ai
    from geo import location_fields
    listing_ai._CACHE.clear()
    monkeypatch.setattr(listing_ai, "_call_model", lambda _t: {"street": "Lí Tự Trọng"})
    monkeypatch.setattr(location_fields, "street_match",
                        lambda text: "Đường Thử Chung" if text and "tự trọng" in text.lower() else None)
    text = "Cho thuê căn hộ 2PN đường Lí Tự Trọng, Hải Châu, giá 10 triệu/tháng"
    assert listing_ai.read_listing(text)["fields"].get("street") == "Đường Thử Chung"


@pytest.mark.parametrize("text, ai_street, want", [
    ("Cho thuê căn hộ 2PN đường Lí Tự Trọng, Hải Châu, giá 10 triệu/tháng", "Lí Tự Trọng", "Lý Tự Trọng"),
    ("Cho thuê nhà mặt tiền đường 2/9, Hải Châu, giá 20 triệu/tháng", "2/9", "2 Tháng 9"),
    ("Cho thuê căn hộ 1 phòng ngủ đường An Thượng 4, giá 9tr/tháng", "An Thượng", "Đường An Thượng 4"),
])
def test_listing_ai_keeps_its_cases(fresh, monkeypatch, text, ai_street, want):
    """Rule 1. GUARD: moving the rules must not lose an AI case (y/i, 2/9, numbered street)."""
    from ai import listing_ai
    listing_ai._CACHE.clear()
    monkeypatch.setattr(listing_ai, "_call_model", lambda _t: {"street": ai_street})
    assert listing_ai.read_listing(text)["fields"].get("street") == want


def test_edit_path_unchanged(fresh):
    """Rule 1 (normalize_edit keeps its behaviour). GUARD for the existing cases."""
    from geo import location_fields
    assert location_fields.normalize_edit("street", "hai phong") == "Đường Hải Phòng"
    assert location_fields.normalize_edit("alley_info", "Hẻm 3m") == "Hẻm 3m"
    assert location_fields.normalize_edit("building_name", "golden bay") == "Danang Golden Bay"
    assert location_fields.normalize_edit("price_vnd", 5) == 5


# ------------------------------------------------ rule 2: ward outside the district at create
@pytest.mark.parametrize("lenient", [False, True])
@pytest.mark.parametrize("district, ward, dropped", [
    ("Sơn Trà", "Hải Châu", "Hải Châu"),       # new unit of another district
    ("Hải Châu", "Phước Mỹ", "Phước Mỹ"),      # old ward -> An Hải (Sơn Trà) once normalised
    ("Hải Châu", "Phuoc My", "Phuoc My"),      # same, no accents
])
def test_create_drops_ward_outside_district(fresh, lenient, district, ward, dropped):
    """Rule 2. RED: create_listing stores the mismatching ward (and ward_written) unchanged.
    The district stays, the listing is created, the ward and ward_written are gone, and one
    edit-log row names the ward field."""
    lid, parsed = _create(lenient, district=district, ward=ward)
    assert parsed.get("district") == district
    assert not parsed.get("ward")
    assert not parsed.get("ward_written")
    logged = [e for e in _events(lid) if "ward" in e]
    assert len(logged) == 1, _events(lid)


@pytest.mark.parametrize("district, ward, want", [
    ("Sơn Trà", "An Hải", "An Hải"),
    ("Sơn Trà", "Phước Mỹ", "An Hải"),         # old ward of the same district -> new unit, kept
    ("Hải Châu", "Hòa Cường", "Hòa Cường"),
    (None, "Hòa Xuân", "Hòa Xuân"),            # no district: nothing to check against
])
def test_create_keeps_fitting_ward(fresh, district, ward, want):
    """Rule 2. GUARD: a ward that fits (or cannot be checked) is kept, with no ward log row."""
    loc = {"ward": ward}
    if district:
        loc["district"] = district
    lid, parsed = _create(False, **loc)
    assert parsed.get("ward") == want
    assert not [e for e in _events(lid) if "ward" in e]


def test_ward_outside_catalog_as_today(fresh):
    """Rule 4. GUARD: 'Hội An' (no catalog unit) behaves exactly as on a7eb968 (measured 08/11):
    the strict call refuses it as ward/not_in_catalog; the lenient bot call creates the listing
    without the ward. Rule 2 must not add a ward log row (there is no catalog unit to compare)."""
    with pytest.raises(db.FieldError) as caught:
        _create(False, district="Hải Châu", ward="Hội An")
    assert (caught.value.field, caught.value.reason) == ("ward", "not_in_catalog")
    lid, parsed = _create(True, district="Hải Châu", ward="Hội An")
    assert parsed.get("district") == "Hải Châu"
    assert parsed.get("ward") is None
    assert not [e for e in _events(lid) if "ward" in e]


# ------------------------------------------------ rule 3: the parser reads the alley
ALLEY_POSITIVE = [
    ("Cho thuê nhà nguyên căn mặt tiền đường Lê Duẩn, 3PN, giá 25tr", "frontage"),
    ("Nhà mặt đường Hùng Vương kinh doanh tốt, 2 tầng, giá 18 triệu", "frontage"),
    ("Cho thuê nhà kiệt ô tô Nguyễn Chí Thanh, 3PN, giá 12tr", "car_alley"),
    ("Nhà 2 tầng hẻm xe hơi đường Tiểu La, giá 10 triệu/tháng", "car_alley"),
    ("Nhà 3PN đường Phan Tứ, oto vào tận nơi, giá 15tr", "car_alley"),
    ("Cho thuê nhà kiệt xe máy Lê Đình Lý, 2PN, giá 6tr", "moto_alley"),
    ("House for rent, car alley off Tieu La street, 3 bedrooms, 20 million", "car_alley"),
    ("House for rent, frontage house on Ho Xuan Huong street, 4 bedrooms, 30 million/month", "frontage"),
    ("House for rent in a motorbike alley near Han market, 2 bedrooms, 7 million", "moto_alley"),
    ("Villa mặt tiền đường Võ Nguyên Giáp, 4PN, hồ bơi, giá 50tr", "frontage"),
    ("Cho thuê biệt thự kiệt ô tô Hồ Xuân Hương, 4PN, giá 35tr", "car_alley"),
]
# Owner 08/11: alley_info only for house / villa (the types for which pages-forms.js:280 shows the
# field). Clear alley words on other or unknown types are not written. Types measured on a7eb968.
ALLEY_WRONG_TYPE = [
    ("Cho thuê căn hộ mặt tiền đường Võ Nguyên Giáp, 2PN, giá 15tr", "apartment"),
    ("Căn hộ 1PN view mặt tiền biển Mỹ Khê, giá 12 triệu", "apartment"),
    ("Chung cư Monarchy mặt tiền Trần Hưng Đạo, 2PN, giá 14tr", "apartment"),
    ("Studio mặt tiền đường Lê Duẩn, full nội thất, giá 6tr", "studio"),
    ("Cho thuê phòng trọ kiệt ô tô Nguyễn Văn Linh, giá 3tr", "room"),
    ("Frontage house on Ho Xuan Huong street, 4 bedrooms, 30 million/month", None),
    ("Small house in a motorbike alley near Han market, 2 bedrooms, 7 million", None),
]
ALLEY_NEGATIVE = [
    "Cho thuê nhà gần mặt tiền Lê Duẩn, 2PN, giá 8tr",            # near, not on
    "Nhà cách mặt đường 50m, yên tĩnh, 2PN, giá 7tr",              # distance from the road
    "Cho thuê nhà K12 Lê Duẩn, 2PN, giá 7tr",                      # address code, not a width class
    "Cho thuê nhà kiệt Nguyễn Chí Thanh, Hải Châu, giá 9tr",       # bare kiệt
    "Nhà nguyên căn mặt tiền 5m, dài 20m, 3PN, giá 15tr",          # facade width, not frontage
    "Nhà ngang mặt tiền rộng 4.5m, 2 tầng, giá 9tr",               # facade width again
    "Căn hộ 2PN có chỗ đậu ô tô, hồ bơi, giá 12tr",                # parking amenity
    "Villa with car parking and pool, 4 bedrooms, 40 million",     # parking amenity (English)
    "Thu mua xe máy cũ giá cao, liên hệ 0905123456",               # motorbikes, no alley
    "Nhà mặt tiền đường Lê Duẩn, kiệt sau xe máy vào được, giá 20tr",  # two codes: conflict
    "Nhà trong kiệt, ô tô không vào được, 2PN, giá 6tr",           # negated car access
    "5m frontage townhouse, 3 bedrooms, 18 million",               # facade width (English)
]


@pytest.mark.parametrize("text, want", ALLEY_POSITIVE)
def test_parser_reads_clear_alley(fresh, text, want):
    """Rule 3. RED: parse_listing never sets alley_info on a7eb968. Every text reads as house/villa."""
    from intake import parser
    fields = parser.parse_listing(text)["fields"]
    assert fields.get("property_type") in ("house", "villa")
    assert fields.get("alley_info") == want


@pytest.mark.parametrize("text, ptype", ALLEY_WRONG_TYPE)
def test_parser_no_alley_outside_house_villa(fresh, text, ptype):
    """Rule 3 + owner 08/11 (house/villa only). GUARD now (parser never sets alley_info); after the
    fix it pins that clear alley words on an apartment / studio / room / unknown type stay empty.
    The first assert pins the parser's type reading so the case keeps testing the type rule."""
    from intake import parser
    fields = parser.parse_listing(text)["fields"]
    assert fields.get("property_type") == ptype
    assert fields.get("alley_info") is None


@pytest.mark.parametrize("text", ALLEY_NEGATIVE)
def test_parser_leaves_unclear_alley_empty(fresh, text):
    """Rule 3. GUARD (green now because the parser never sets it): traps must stay empty."""
    from intake import parser
    assert parser.parse_listing(text)["fields"].get("alley_info") is None


def test_parser_alley_does_not_disturb_price(fresh):
    """Rule 3. GUARD: reading 'mặt tiền 5m' as a facade width must not turn 5m into a price."""
    from intake import parser
    fields = parser.parse_listing("Nhà nguyên căn mặt tiền 5m, 3PN, giá 15tr/tháng")["fields"]
    assert fields.get("price_vnd") == 15_000_000


# ------------------------------------------------ bot = web for the same location data
PARITY_CASES = [
    {"district": "Sơn Trà", "ward": "An Hải", "street": "le van quy",
     "building_name": "monarchy", "alley_info": "Hẻm ô tô"},
    {"district": "Hải Châu", "ward": "Hòa Cường", "street": "Lí Tự Trọng",
     "building_name": "golden bay", "alley_info": "mat tien"},
]
PARITY_WANT = [
    {"district": "Sơn Trà", "ward": "An Hải", "street": "Đường Lê Văn Quý",
     "building_name": "The Monarchy", "alley_info": "car_alley"},
    {"district": "Hải Châu", "ward": "Hòa Cường", "street": "Lý Tự Trọng",
     "building_name": "Danang Golden Bay", "alley_info": "frontage"},
]
LOC_KEYS = ("district", "ward", "street", "building_name", "alley_info")


class _Bot:
    def __init__(self):
        self.messages = []

    async def send_message(self, chat_id, text, **kwargs):
        self.messages.append(text)
        return type("M", (), {"message_id": len(self.messages), "chat_id": chat_id})()

    async def send_chat_action(self, *args, **kwargs):
        return None

    async def edit_message_text(self, *args, **kwargs):
        return None

    async def delete_message(self, *args, **kwargs):
        return None


class _Ctx:
    def __init__(self):
        self.bot = _Bot()
        self.user_data = {}
        self.job_queue = None


def _bot_create(loc):
    """Paste path: feat_intake._process_buffer with the reader's output fixed to `loc`."""
    from intake import feat_intake
    fields = dict(BASE)
    fields.update(loc)
    result = {"fields": fields, "confidence": {k: "high" for k in fields}, "missing": []}
    buf = {"chat_id": BOT_BROKER, "texts": ["Cho thuê nhà nguyên căn " + "x" * 60],
           "photos": ["photo-1", "photo-2", "photo-3"]}
    with patch.object(feat_intake.listing_parser, "parse_listing", return_value=result), \
         patch.object(feat_intake.listing_ai, "read_listing", return_value=result), \
         patch.object(feat_intake.random, "uniform", return_value=0), \
         patch.object(feat_intake, "maybe_send_hint_to_chat", new_callable=AsyncMock):
        asyncio.run(feat_intake._process_buffer(BOT_BROKER, buf, _Ctx()))
    rows = db.list_broker_listings(BOT_BROKER, limit=5)
    assert len(rows) == 1, "the paste path did not create exactly one listing"
    return db.get_listing(rows[0]["id"])["parsed"]


def _web_create(loc):
    from parity_helpers import web_call
    fields = dict(BASE)
    fields.update(loc)
    fields["photo_add_urls"] = [PHOTO_URL]
    status, body = web_call("POST", "/api/listings", {"fields": fields}, WEB_BROKER)
    assert status == 201, (status, body)
    return db.get_listing(body["id"])["parsed"]


@pytest.mark.parametrize("case", range(len(PARITY_CASES)))
def test_bot_equals_web_on_create(fresh, case):
    """Rules 1 + bot=web. RED: the web form already canonicalises street/building/alley
    (normalize_edit in api.create_listing) but the paste path stores them as read; the y/i street
    of case 1 is red on both paths."""
    loc = PARITY_CASES[case]
    bot = _bot_create(loc)
    web = _web_create(loc)
    bot_loc = {k: bot.get(k) for k in LOC_KEYS}
    web_loc = {k: web.get(k) for k in LOC_KEYS}
    assert bot_loc == web_loc
    assert bot_loc == PARITY_WANT[case]


def test_bot_and_web_on_ward_outside_district(fresh):
    """Rule 2 + owner 08/11: the two paths differ on purpose. Bot / lenient paste drops the ward and
    keeps the district (RED: the ward is stored); the web form keeps its 400 ward_not_in_district so
    the broker can fix the field at once, and saves nothing (GUARD part, green now)."""
    from parity_helpers import web_call
    loc = {"district": "Sơn Trà", "ward": "Hải Châu", "street": "Hải Phòng"}
    fields = dict(BASE)
    fields.update(loc)
    fields["photo_add_urls"] = [PHOTO_URL]
    status, body = web_call("POST", "/api/listings", {"fields": fields}, WEB_BROKER)
    assert status == 400, (status, body)
    assert (body.get("field"), body.get("reason")) == ("ward", "ward_not_in_district"), body
    assert db.count_broker_listings(WEB_BROKER) == 0
    parsed = _bot_create(loc)
    assert parsed.get("district") == "Sơn Trà"
    assert not parsed.get("ward")
    assert parsed.get("street") == "Đường Hải Phòng"


# ------------------------------------------------ regression on real RID posts
RID = json.loads(DATA.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", RID, ids=[c["id"] for c in RID])
def test_rid_street_building_unchanged(fresh, case):
    """GUARD: parser street/building on real RID50 posts equal the values measured on a7eb968."""
    from intake import parser
    fields = parser.parse_listing(case["text"], photo_count=case["photo_count"])["fields"]
    assert (fields.get("street"), fields.get("building_name")) == (case["street"], case["building_name"])


@pytest.mark.parametrize("case", RID, ids=[c["id"] for c in RID])
def test_rid_alley(fresh, case):
    """Rule 3 on real posts. RED only for RID-3d1ac9176c ('car alley off Tieu La street');
    the others (bare 'kiệt <street>', 'car parking', 'xe máy cũ') are guards that stay empty."""
    from intake import parser
    fields = parser.parse_listing(case["text"], photo_count=case["photo_count"])["fields"]
    assert fields.get("alley_info") == case["alley_info"]
