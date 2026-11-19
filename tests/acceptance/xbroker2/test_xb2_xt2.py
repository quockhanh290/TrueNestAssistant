"""XT2 (Khanh 18/11): the house number written in a post is kept in ``street`` and still hidden.

Real case on staging: "Cho thuê căn hộ 1PN số 45 Hà Bổng, Sơn Trà, căn 1205, ..." was stored with
street "Đường Hà Bổng" (the number 45 lost). Both readers (rule parser, AI) return street NAMES only;
db.create_listing puts the number back from the raw text (geo.location_fields.with_house_number).
The raw posts below are real ones from the broker database (RID), not invented."""
import json
import pathlib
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
    ("Đường Hà Bổng", STAGING, "Số 45 Đường Hà Bổng"),
    ("Ngô Thì Nhậm", MIA, "Số 61 Ngô Thì Nhậm"),
    ("Đường Nguyễn Đăng Tuyến", TUYEN, "Số 99 Đường Nguyễn Đăng Tuyến"),
    ("Trần Cao Vân", KIET, "Kiệt 368 Trần Cao Vân"),
])
def test_number_in_front_of_the_street_is_kept(street, raw, want):
    assert lf.with_house_number(street, raw) == want


@pytest.mark.parametrize("street,raw", [
    ("Đường Yên Bái", YENBAI),        # "4 TẦNG KIỆT YÊN BÁI": 4 is the floor count, no house number
    ("Nguyễn Hoàng", HOANG),          # "Kiệt 3m đường Nguyễn Hoàng": 3m is a width
    ("Đường Cù Chính Lan", CULE),     # "lề 2m Cù Chính Lan": 2m is a width
])
def test_width_floor_count_or_nothing_is_never_a_house_number(street, raw):
    assert lf.with_house_number(street, raw) == street


@pytest.mark.parametrize("raw", [
    "Cho thuê căn 1205 Hà Bổng, Sơn Trà, giá 9tr",              # unit
    "Cho thuê phòng 12 Hà Bổng, Sơn Trà, giá 9tr",              # room
    "Cho thuê tầng 12 Hà Bổng, Sơn Trà",                        # floor
    "LH 0905 123 456 Hà Bổng, Sơn Trà",                         # phone
    "Cho thuê căn hộ 55m2 Hà Bổng, Sơn Trà, giá 9tr",           # area
    "Cho thuê căn hộ Hà Bổng, Sơn Trà, 1PN, 9 triệu",           # nothing
])
def test_unit_floor_phone_area_are_never_taken_as_house_number(raw):
    assert lf.with_house_number("Đường Hà Bổng", raw) == "Đường Hà Bổng"


def test_slash_and_letter_numbers_and_a_street_already_numbered():
    assert lf.with_house_number("Đường Hà Bổng", "Cho thuê nhà 45/3 Hà Bổng, Sơn Trà") == "Số 45/3 Đường Hà Bổng"
    assert lf.with_house_number("Đường Hà Bổng", "Cho thuê nhà số 12a Hà Bổng") == "Số 12A Đường Hà Bổng"
    assert lf.with_house_number("Số 12 Võ Nguyên Giáp", "Số 99 Võ Nguyên Giáp") == "Số 12 Võ Nguyên Giáp"
    assert lf.with_house_number("2 Tháng 9", "Cho thuê nhà 2 Tháng 9, Hải Châu") == "2 Tháng 9"
    assert lf.with_house_number(None, STAGING) is None
    assert lf.with_house_number("Đường Hà Bổng", "") == "Đường Hà Bổng"


# ------------------------------------------------------------ (2) both readers lose it, create_listing restores it
def test_rule_parser_returns_the_name_only_then_create_listing_keeps_the_number(h):
    fields = parser.parse_listing(STAGING)["fields"]
    assert fields["street"] == "Đường Hà Bổng"                    # measured: the parser path loses the number
    lid = create(STAGING, fields)
    assert stored(lid)["street"] == "Số 45 Đường Hà Bổng"
    assert stored(lid)["unit_number"] == "1205"                    # unit stays the unit


def test_ai_path_returns_the_name_only_then_create_listing_keeps_the_number(h, monkeypatch):
    monkeypatch.setattr(listing_ai, "_model_answer", lambda text: {
        "street": "Hà Bổng", "district": "Sơn Trà", "price_vnd": 9000000, "bedrooms": 1})
    fields = listing_ai.read_listing(STAGING)["fields"]
    assert "45" not in str(fields.get("street"))                   # measured: the AI path loses the number
    lid = create(STAGING, fields)
    assert stored(lid)["street"] == "Số 45 Đường Hà Bổng"


def test_ai_path_on_real_posts(h, monkeypatch):
    for raw, ai_street, want in ((MIA, "Ngô Thì Nhậm", "Số 61 Ngô Thì Nhậm"),
                                  (KIET, "Trần Cao Vân", "Kiệt 368 Trần Cao Vân"),
                                  (YENBAI, "Yên Bái", None)):
        monkeypatch.setattr(listing_ai, "_model_answer", lambda text, s=ai_street: {"street": s})
        fields = listing_ai.read_listing(raw)["fields"]
        lid = create(raw, fields)
        street = stored(lid).get("street")
        if want:
            assert street == want, (raw[:30], street)
        else:
            assert street and not any(ch.isdigit() for ch in street), street


def test_web_create_without_raw_text_is_unchanged(h):
    lid = create("", {"street": "Đường Hà Bổng"})
    assert stored(lid)["street"] == "Đường Hà Bổng"


# ------------------------------------------------------------ (3) still hidden from other brokers (XB2NOADDR)
@pytest.mark.parametrize("street,want", [
    ("Số 45 Đường Hà Bổng", "Đường Hà Bổng"),
    ("Số 45/3 Đường Hà Bổng", "Đường Hà Bổng"),
    ("Số 61 Ngô Thì Nhậm", "Ngô Thì Nhậm"),
    ("Kiệt 368 Trần Cao Vân", "Trần Cao Vân"),
    ("Hẻm 5 Nguyễn Văn Linh", "Nguyễn Văn Linh"),
    ("Ngõ 12 Lê Duẩn", "Lê Duẩn"),
    ("30 Tháng 4", "30 Tháng 4"),
])
def test_mask_street_hides_house_and_alley_numbers(street, want):
    assert xc.mask_street(street) == want


def test_numbered_listing_created_from_a_real_post_leaks_nothing_to_the_poster(h):
    from broker_clients import feat_match
    other = h.listing(uid=MG, status="submitted", street="Võ Nguyên Giáp")   # unrelated filler
    lid = create(KIET, parser.parse_listing(KIET)["fields"])
    assert stored(lid)["street"] == "Kiệt 368 Trần Cao Vân"
    db.set_listing_status(lid, "submitted")
    listing = db.get_listing(lid)
    brief = feat_match._listing_brief(listing)
    assert "368" not in brief and "Trần Cao Vân" in brief
    assert "368" not in xc.public_title(listing)
    assert other
