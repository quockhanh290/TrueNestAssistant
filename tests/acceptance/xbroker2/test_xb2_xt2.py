"""XT2 (Khanh 18/11 popup): the house number written in a post is kept in its OWN key and shown
only to the owning broker.

Real case on staging: "Cho thuê căn hộ 1PN số 45 Hà Bổng, Sơn Trà, căn 1205, ..." was stored with
street "Đường Hà Bổng" (the number 45 lost). Both readers (rule parser, AI) return street NAMES only;
db.create_listing now reads the number from the raw text (geo.location_fields.house_number_for) into
parsed["house_number"] ("Số 45", "Kiệt 368"). ``street`` stays the name, so every place that reads
street (dedup, map, rented notice, client text, post, share page) is exactly as before XT2, and the
number is printed nowhere but the owner's detail and edit form.
The raw posts below are real ones from the broker database (RID), not invented."""
import json
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import xbroker_confirm as xc  # noqa: E402
from geo import location_fields as lf  # noqa: E402
from intake import parser  # noqa: E402
from ai import listing_ai  # noqa: E402

MG = 7831

# --- Khanh's staging post of 18/11 (the case that lost "45")
STAGING = ("Cho thuê căn hộ 1PN số 45 Hà Bổng, Sơn Trà, căn 1205, 55m2, full nội thất, giá 9tr, "
           "LH 0905123456")
# --- real RID posts (broker_bot.db): number in front of the street; unit/room/width/floor around it
MIA = ("2 phòng ngủ 2 phòng tắm Căn hộ/Chung cư cao cấp\n₫15,000,000\n\n🏡 CHO THUÊ 2PN – MIA CENTER POINT "
       "| TẦNG 12\n\n📍 61 Ngô Thì Nhậm – gần chợ, trường học, siêu thị & công viên\n💰 15 triệu/tháng\n"
       "📲 Em Giang: 093.192.4593")
TUYEN = ("1 phòng ngủ 1 phòng tắm\n₫8,000,000\n\n🔥 **ROOM FOR RENT – 99 NGUYỄN ĐĂNG TUYẾN** 🔥\n\n"
         "📍 **99 Nguyễn Đăng Tuyến, Da Nang**\n🏠 **Room 201**\n💰 **Rent: 8,000,000 VND/month**")
KIET = ("⭐️NCC-Cho thuê nhà 3 tầng Kiệt 368 Trần Cao Vân - Gần Lê Độ -P.Thanh Khê \n\n📐DT: 55m2 - "
        "DTSD: 150m2\n🏡3PN - 3WC\n💵Giá: 20 triệu/ tháng \n☎️LH: 0961777745")
# --- real RID posts where NO house number exists next to the street
YENBAI = ("CHO THUÊ NHÀ 4 TẦNG KIỆT YÊN BÁI - HẢI CHÂU \n\n- DT 53m2 - 4 PHÒNG NGỦ - WC KHÉP KÍN \n"
          "- GIÁ: 40 TRIỆU\nLIÊN HỆ: 0777.459.579.")
HOANG = ("🏠 CHO THUÊ NHÀ NGUYÊN CĂN 2 TẦNG – NGUYỄN HOÀNG, 3PN, NHÀ MỚI ĐẸP\n💰 Giá thuê chỉ 13 triệu/tháng\n"
         "📍 Kiệt 3m đường Nguyễn Hoàng, Đà Nẵng\n📐 52m² đất | 100m² sử dụng\n📞 LIÊN HỆ: 0974216956")
CULE = ("Cho Thuê Nhà • Đường 5m5 lề 2m Cù Chính Lan, Thanh Khê • Diện tích 54m x nhà 4 tầng, 4 phòng ngủ, "
        "5 toilet, sân phơi 💵19 trieu/tháng")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")
    harness.broker(MG)
    yield harness
    harness.close()


def stored(listing_id):
    return db.get_listing(listing_id)["parsed"]


def create(raw, parsed):
    made = db.create_listing(MG, raw_text=raw, parsed=parsed, status="draft", lenient=True)
    return made[0] if isinstance(made, tuple) else made     # lenient returns (id, dropped fields)


# ------------------------------------------------------------ (1) the helper on real posts
@pytest.mark.parametrize("street,raw,want", [
    ("Đường Hà Bổng", STAGING, "Số 45"),
    ("Ngô Thì Nhậm", MIA, "Số 61"),
    ("Đường Nguyễn Đăng Tuyến", TUYEN, "Số 99"),
    ("Trần Cao Vân", KIET, "Kiệt 368"),
])
def test_number_in_front_of_the_street_is_read(street, raw, want):
    assert lf.house_number_for(street, raw) == want


@pytest.mark.parametrize("street,raw", [
    ("Đường Yên Bái", YENBAI),        # "4 TẦNG KIỆT YÊN BÁI": 4 is the floor count, no house number
    ("Nguyễn Hoàng", HOANG),          # "Kiệt 3m đường Nguyễn Hoàng": 3m is a width
    ("Đường Cù Chính Lan", CULE),     # "lề 2m Cù Chính Lan": 2m is a width
])
def test_width_floor_count_or_nothing_is_never_a_house_number(street, raw):
    assert lf.house_number_for(street, raw) is None


@pytest.mark.parametrize("raw", [
    "Cho thuê căn 1205 Hà Bổng, Sơn Trà, giá 9tr",              # unit
    "Cho thuê phòng 12 Hà Bổng, Sơn Trà, giá 9tr",              # room
    "Cho thuê tầng 12 Hà Bổng, Sơn Trà",                        # floor
    "LH 0905 123 456 Hà Bổng, Sơn Trà",                         # phone
    "Cho thuê căn hộ 55m2 Hà Bổng, Sơn Trà, giá 9tr",           # area
    "Cho thuê căn hộ Hà Bổng, Sơn Trà, 1PN, 9 triệu",           # nothing
])
def test_unit_floor_phone_area_are_never_taken_as_house_number(raw):
    assert lf.house_number_for("Đường Hà Bổng", raw) is None


def test_slash_and_letter_numbers_and_empty_inputs():
    assert lf.house_number_for("Đường Hà Bổng", "Cho thuê nhà 45/3 Hà Bổng, Sơn Trà") == "Số 45/3"
    assert lf.house_number_for("Đường Hà Bổng", "Cho thuê nhà số 12a Hà Bổng") == "Số 12A"
    assert lf.house_number_for("2 Tháng 9", "Cho thuê nhà 2 Tháng 9, Hải Châu") is None
    assert lf.house_number_for(None, STAGING) is None
    assert lf.house_number_for("Đường Hà Bổng", "") is None


# ------------------------------------------------------------ (2) both readers lose it, create_listing keeps it apart
def test_rule_parser_returns_the_name_only_then_create_listing_keeps_the_number_apart(h):
    fields = parser.parse_listing(STAGING)["fields"]
    assert fields["street"] == "Đường Hà Bổng"                    # measured: the parser path loses the number
    p = stored(create(STAGING, fields))
    assert p["street"] == "Đường Hà Bổng" and p["house_number"] == "Số 45"
    assert p["unit_number"] == "1205"                              # unit stays the unit


def test_ai_path_returns_the_name_only_then_create_listing_keeps_the_number_apart(h, monkeypatch):
    monkeypatch.setattr(listing_ai, "_model_answer", lambda text: {
        "street": "Hà Bổng", "district": "Sơn Trà", "price_vnd": 9000000, "bedrooms": 1})
    fields = listing_ai.read_listing(STAGING)["fields"]
    assert "45" not in str(fields.get("street"))                   # measured: the AI path loses the number
    p = stored(create(STAGING, fields))
    assert p["street"] == "Đường Hà Bổng" and p["house_number"] == "Số 45"


def test_ai_path_on_real_posts(h, monkeypatch):
    for raw, ai_street, want in ((MIA, "Ngô Thì Nhậm", "Số 61"),
                                  (KIET, "Trần Cao Vân", "Kiệt 368"),
                                  (YENBAI, "Yên Bái", None)):
        monkeypatch.setattr(listing_ai, "_model_answer", lambda text, s=ai_street: {"street": s})
        fields = listing_ai.read_listing(raw)["fields"]
        p = stored(create(raw, fields))
        assert p.get("house_number") == want, (raw[:30], p.get("house_number"))
        assert not any(ch.isdigit() for ch in str(p.get("street")))


def test_web_create_without_raw_text_has_no_house_number(h):
    p = stored(create("", {"street": "Đường Hà Bổng"}))
    assert p["street"] == "Đường Hà Bổng" and "house_number" not in p


def test_house_number_is_editable_and_validated(h):
    from db import listing_rules
    assert "house_number" in listing_rules.EDITABLE_LISTING_FIELDS
    lid = create(STAGING, parser.parse_listing(STAGING)["fields"])
    res = h.web("PUT", f"/api/listing/{lid}", {"fields": {"house_number": "Số 47"}}, uid=MG)
    assert res[0] == 200, res
    assert stored(lid)["house_number"] == "Số 47"
    bad = h.web("PUT", f"/api/listing/{lid}", {"fields": {"house_number": "x" * 40}}, uid=MG)
    assert bad[0] == 400


def test_owner_detail_shows_it_next_to_the_address_and_another_broker_gets_404(h):
    h.broker(MG + 1)
    lid = create(STAGING, parser.parse_listing(STAGING)["fields"])
    status, d = h.web("GET", f"/api/listing/{lid}", uid=MG)
    assert status == 200 and d["house_number"] == "Số 45" and d["address"] == "Đường Hà Bổng"
    assert h.web("GET", f"/api/listing/{lid}", uid=MG + 1)[0] == 404


def test_schema_street_label_is_the_name_only():
    """XT5 (90e5a44c, Khanh 19/11) renamed the street label to "Số nhà + tên đường" because the
    street field now carries the house number in the reader's wording; the label is therefore
    allowed to say so. What must still hold: house_number stays a separate allowed field and is
    NOT part of the street value (the readers test below pins what they print)."""
    from core import schema
    assert schema.MASTER_SCHEMA["street"][3] == "Số nhà + tên đường"
    assert "house_number" in schema.ALLOWED_PARSED_FIELDS


# ------------------------------------------------------------ (3) the readers print exactly what they printed before XT2
CASES = [("Đường Hà Bổng", "Số 45", "Sơn Trà"), ("Trần Cao Vân", "Kiệt 368", "Thanh Khê")]


def _parsed(street, district, house):
    p = {"street": street, "district": district, "bedrooms": 1, "price_vnd": 9000000,
         "property_type": "apartment", "furnishing": "full", "area_m2": 55.0,
         "description": "Căn đẹp gần biển", "amenities": ["pool"], "primary_phone": "0905123456"}
    if house:
        p["house_number"] = house
    return p


def _same_and_free(fn, street, district, house):
    """fn(parsed) with the house number == fn(parsed without it), and the number never printed."""
    with_it, without = fn(_parsed(street, district, house)), fn(_parsed(street, district, None))
    assert with_it == without
    blob = json.dumps(with_it, ensure_ascii=False, default=str)
    assert house not in blob and house.upper() not in blob.upper().replace("0905123456", "")
    return with_it


@pytest.mark.parametrize("street,house,district", CASES)
def test_dedup_street_comparison_is_unchanged(street, house, district):
    from db import listings as L
    a, b = _parsed(street, district, house), _parsed(street, district, None)
    assert L._streets_differ(a["street"], b["street"]) is False
    assert L._old_parsed({"parsed": a, "raw_text": ""})["street"] == street
    assert L._street_key(a["street"]) == L._street_key(b["street"])


@pytest.mark.parametrize("street,house,district", CASES)
def test_map_target_is_unchanged_and_keeps_its_pin(street, house, district):
    from geo import map_geo
    got = _same_and_free(map_geo.resolve_map_target, street, district, house)
    assert got and got["level"] == "street"                          # measured: the 300 m street pin survives


@pytest.mark.parametrize("street,house,district", CASES)
def test_rented_notice_still_names_the_street(street, house, district):
    from db import rented_notice as RN
    from db import listings as L
    folded = "cho thue xong " + L._street_key(street) + " roi"
    assert RN._text_names_street(_parsed(street, district, house), folded) is True


@pytest.mark.parametrize("street,house,district", CASES)
@pytest.mark.parametrize("lang", ["vi", "en", "ko", "zh", "ru"])
def test_client_message_brief_never_prints_it(street, house, district, lang):
    from db import send_message as SM
    out = _same_and_free(lambda p: SM._listing_brief({"parsed": p}, lang), street, district, house)
    assert out


@pytest.mark.parametrize("street,house,district", CASES)
@pytest.mark.parametrize("level", ["district", "ward", "street", "full"])
@pytest.mark.parametrize("lang", ["vi", "en", "ko", "zh", "ru"])
def test_post_template_never_prints_it_at_any_level_or_language(street, house, district, level, lang):
    from listings import post_template as PT
    out = _same_and_free(lambda p: PT.build_post(p, lang, {"location_level": level}), street, district, house)
    assert out


@pytest.mark.parametrize("street,house,district", CASES)
@pytest.mark.parametrize("lang", ["vi", "en", "ko", "zh", "ru", "all"])
def test_legacy_post_writer_zalo_zh_ru_never_prints_it(street, house, district, lang):
    from listings import feat_write
    out = _same_and_free(lambda p: feat_write.generate_post(
        {"id": "x", "parsed": p, "status": "submitted"}, lang, use_translation=False), street, district, house)
    assert out


@pytest.mark.parametrize("street,house,district", CASES)
@pytest.mark.parametrize("lang", ["vi", "en"])
def test_share_page_facts_never_print_it(h, street, house, district, lang):
    from webapp import share
    lst = lambda p: {"id": "x", "parsed": p, "status": "submitted", "photos": []}
    # "p" is the page's internal parsed copy (street / unit_number live there too); no renderer reads it
    out = _same_and_free(lambda p: {k: v for k, v in share._facts(lst(p), 1, lang).items() if k != "p"},
                         street, district, house)
    assert out


def test_public_title_and_public_stock_never_print_it(h):
    for street, house, district in CASES:
        lid = h.listing(uid=MG, street=street, district=district, house_number=house)
        assert db.get_listing(lid)["parsed"]["house_number"] == house
        title = xc.public_title(db.get_listing(lid))
        assert house not in title and house.split()[-1] not in title
    stock = json.dumps(db.public_stock.public_stock_json(h.db_path), ensure_ascii=False)
    assert "Số 45" not in stock and "Kiệt 368" not in stock


def test_xbroker_board_and_notices_never_carry_it(h):
    lid = h.listing(uid=MG, street="Đường Hà Bổng", district="Sơn Trà", house_number="Số 45")
    cid = h.client(OWNER)
    res = db.post_xbroker_request(OWNER, cid, "web")
    assert res["ok"], res
    rid = res["request_id"]
    st, _ = h.web("POST", f"/api/propose/{rid}", {"listing_ids": [lid], "availability": {lid: "available"}}, uid=MG)
    assert st == 200
    st, board = h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)
    assert st == 200 and board["items"]
    st, confirmed = h.web("POST", f"/api/xbroker/{rid}/confirm", {"listing_ids": [lid]}, uid=OWNER)
    st, board2 = h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)
    for blob in (board, confirmed, board2, h.flush_outbox()):
        text = json.dumps(blob, ensure_ascii=False, default=str)
        assert "Số 45" not in text and "house_number" not in text


def test_house_number_is_read_by_one_api_builder_only():
    """Source scan: outside the owner's detail builder nothing in the API layer reads the key."""
    root = HERE.parents[2]
    hits = []
    for rel in ("webapp", "db", "broker_clients", "listings", "geo", "intake", "ai", "core"):
        for path in (root / rel).rglob("*.py"):
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"house_number", line):
                    hits.append(f"{path.relative_to(root).as_posix()}:{n}")
    allowed = ("webapp/api.py", "db/listings.py", "db/listing_rules.py", "db/validate.py", "db/xbroker_confirm.py",
               "geo/location_fields.py", "core/schema.py")
    stray = [x for x in hits if not x.startswith(allowed)]
    assert hits and not stray, stray
    api_hits = [x for x in hits if x.startswith("webapp/api.py")]
    assert len(api_hits) == 1, api_hits                           # the single owner-detail builder (listing_detail)


# ------------------------------------------------------------ (4) mask_street (kept from the first XT2)
@pytest.mark.parametrize("street,want", [
    ("Số 45 Đường Hà Bổng", "Đường Hà Bổng"),
    ("Kiệt 368 Trần Cao Vân", "Trần Cao Vân"),
    ("Hẻm 5 Nguyễn Văn Linh", "Nguyễn Văn Linh"),
    ("30 Tháng 4", "30 Tháng 4"),
])
def test_mask_street_hides_house_and_alley_numbers(street, want):
    assert xc.mask_street(street) == want
