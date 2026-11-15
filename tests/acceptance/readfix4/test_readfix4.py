"""READFIX4 acceptance tests (Opus, round 0, 12/11/2026; gate rules G1, G10-G12: meaning, not sentences).

Spec: .coord/readfix4/spec.md. Owner decision 12/11: fix all four now.
  1. "Dt 45...m2" (a real Nhà Tốt post) makes parse_area raise ValueError; the bot drops the post
     and sends the generic error apology. After the fix: area 45, no exception, the post is kept.
  2. "lầu 12" and unaccented "tang 12" give no floor_number. After the fix: floor 12, while a
     house's floor count ("nhà 3 tầng", "1 trệt 2 lầu"), "tầng trệt", "tăng 2 triệu" and
     "thuê lâu 2 năm" stay empty. Round 0b (Khanh 12/11): "N tầng/lầu" (building count) never
     becomes the floor either ("nhà 2 tầng 3 phòng ngủ" read 3 on main); floors right on main never move.
  3. 二房东 / 二房東 (sublandlord) as 2 bedrooms: already fixed on main by SEC5 (8aba418,
     listing_ai.py:533). Guards only; all green on main.
  4. RENTFIX: the how-to word list treats every "cách" as a question, so a rented notice saying
     "cách đây 2 hôm" or "cách cầu Rồng" is not read (db/rented_notice.py:21, used at :49).

Every post text below is a real post from the Nhà Tốt audit set (C:/tmp/geo/audit/posts.json,
8.076 posts) or the RID gold sets (tests/acceptance/secfix/data/parsegold_posts.json,
.coord/fwdfix/sim/corpus.json), cut to the lines that matter, unless the comment says otherwise.

Tests named test_guard_* are green on main 4fd471b and must stay green. Every other test is red on
main for the reason in its docstring.

    LISTING_AI=0 python -m pytest tests/acceptance/readfix4 -q -n 4
"""
import os
import sys
from pathlib import Path

import pytest

os.environ["LISTING_AI"] = "0"
_HERE = Path(__file__).resolve().parent
for sub in ("rentedmsg", "intake2"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import test_rentedmsg as rm  # noqa: E402  (FWDFIX/INTAKE2 harness: repo paths + temp DB first)
from test_intake2 import IntakeCase  # noqa: E402

listing_parser = __import__("intake.parser", fromlist=["x"])
db = rm.db

@pytest.fixture(scope="module", autouse=True)
def _memo_generic_osm():
    """The corpus tests parse ~1.950 posts; each parse scans the whole building catalog and calls
    geo.buildings._is_generic_osm(name) ~870 times, ~75% of the 160 s. That function only reads its argument
    and module constants, so the same name always gives the same answer: cache it for this module.
    The parser, the catalog and every verdict are unchanged."""
    import functools
    from geo import buildings
    mp = pytest.MonkeyPatch()
    mp.setattr(buildings, "_is_generic_osm", functools.lru_cache(maxsize=None)(buildings._is_generic_osm))
    yield
    mp.undo()


# ======================================================================================
# 1. "Dt 45...m2" — Nhà Tốt post, word for word (the only one of 8.076 that raises)
# ======================================================================================
DT45 = ("🏡 Căn hộ Quận Sơn Trà\nĐịa chỉ: 4xx Ngô Quyền\n- Loại:\n🏡 Căn hộ Quận Sơn Trà\n"
        "Địa chỉ:  Đường trần hưng Đạo...\n- Loại: studio..\nDt 45...m2 ...\n💵Giá:  10  triệu (trống sẵn)\n"
        "- Tiện ích: thang máy, giặt phơi riêng\n- Gần: cầu Sông Hàn, vincom, greenwich, biển\nLh ***")


def test_area_with_trailing_dots_reads_45():
    """Red on main: parser.py:506-508 sq_m -> _parse_number('45...') raises ValueError."""
    area, _conf = listing_parser.parse_area(DT45)
    assert area == 45, area


@pytest.mark.parametrize("line,want", [
    ("Dt 45...m2", 45),
    ("DT 45.. m2, 1PN, giá 7tr", 45),
    ("Diện tích 60... m2", 60),
    ("dt 45,..m2", 45),
])
def test_area_dots_shapes_never_raise(line, want):
    """Red on main: each raises ValueError (trailing dots / comma+dots after the digits).
    Constructed variants of the DT45 line; an empty area would also beat a crash, but 45 is in the text."""
    area, _conf = listing_parser.parse_area(line)
    assert area == want, (line, area)


def test_parse_listing_on_dt45_keeps_area_price_and_type():
    """Red on main: parse_listing raises, so the post has no fields at all."""
    f = listing_parser.parse_listing(DT45)["fields"]
    assert f.get("area_m2") == 45, f
    assert f.get("price_vnd") == 10_000_000, f


@pytest.mark.parametrize("line,want", [
    ("Diện tích: 70 m² (ngang: 5 m)", 70),       # Nhà Tốt, first post of the audit set
    ("Dt 45m2", 45),
    ("dt 45,5 m2", 45.5),
    ("Diện tích 1.200 m2 đất", 1200),
])
def test_guard_area_shapes_that_read_today(line, want):
    """Green on main: ordinary area lines keep their value."""
    area, _conf = listing_parser.parse_area(line)
    assert area == want, (line, area)


class TestDt45ThroughTheBot(IntakeCase):
    async def test_broker_pastes_dt45_and_the_post_is_kept(self):
        """Red on main: bot.on_text raises ValueError inside parse_area (via listing_ai.read_listing ->
        parser.parse_listing, no try). In production PTB hands it to bot.on_error (bot.py:1928), which
        sends ERROR_REPLY; nothing is saved: no listing, no kept text, no summary. The post is lost."""
        uid = self.broker()
        await self.hand_text(uid, DT45)
        await self.drain(12)
        self.assertTrue(self.produced(uid), f"the post was dropped: {self.shape(uid)}")
        row = (self.rows(uid) or self.kept(uid) or [None])[0]
        conf = self.ud(uid).get("confirming") or {}
        parsed = (row or {}).get("parsed") or conf.get("parsed") or conf.get("fields") or {}
        if isinstance(parsed, str):
            import json
            parsed = json.loads(parsed)
        if parsed:
            self.assertEqual(parsed.get("area_m2"), 45, parsed)


# ======================================================================================
# 2. Floor: "lầu N" and unaccented "tang N" (and "lau N")
# ======================================================================================
def floor(text):
    return listing_parser.parse_listing(text)["fields"].get("floor_number")


# Must read the floor. Red on main: parser.py:1013 parse_floor_unit only knows accented "tầng\s*(\d+)".
FLOOR_NEW = {
    # Nhà Tốt, real lines (the 4 of 8.076 posts where "lầu N" is the home's floor)
    "nt_vi_tri_lau_1": ("Cho thuê căn hộ Kinh Dương Vương, Đà Nẵng, có gác, nội thất\n"
                        "📍 Địa chỉ: 530 Kinh Dương Vương, P. Hòa Minh, Q. Liên Chiểu, TP. Đà Nẵng\n"
                        "💵 Giá thuê: 6.500.000 VNĐ / tháng\n🏢 Vị trí: Lầu 1  \n Nội thất: Có gác, tủ quần áo", 1),
    "nt_dien_tich_lau_1": ("CĂN HỘ GÁC LỬNG SIÊU RỘNG kiệt 4 Duy Tân\n✨ Thông tin chi tiết:\n"
                           "✔️ Diện tích: 45m² – Lầu 1 ( Có gác lửng)\n✔️ 2 giường – Ở thoải mái 3–4 người", 1),
    "nt_studio_lau_1": ("STUDIO BAN CÔNG FULL NỘI THẤT - GẦN BIỂN MỸ KHÊ\n"
                        "Vị trí:  Mỹ Đa Tây 11, P. Khuê Mỹ, Q. Ngũ Hành Sơn \n"
                        "Thiết kế: Phòng Studio lầu 1, diện tích 30m2, giờ giấc tự do, không chung chủ.", 1),
    "nt_dia_chi_lau_3": ("🔥 CHO THUÊ CĂN HỘ PHỐ TÂY AN THƯỢNG – 1 PHÚT RA BIỂN MỸ KHÊ\n"
                         "📍 Địa chỉ: 72 An Thượng 24 (Lầu 3)\n✨ Đặc điểm:\ncó ban công + cửa sổ siêu thoáng, có thang máy.", 3),
    # The owner's sentences (TAILFIX spec, Ngoài phạm vi 3; tests/acceptance/tailfix/test_tailfix.py:219-225)
    "owner_lau_12": ("Monarchy lầu 12 của em cho thuê rồi", 12),
    "owner_tang_no_accent": ("Can Monarchy tang 12 cua minh cho thue roi nhe", 12),
    "tang_no_accent_cuoi": ("Cho thuê căn hộ tang 12 cuoi hanh lang", 12),
    "lau_2_view_bien": ("Cho thuê căn hộ lầu 2 view biển, 1PN, 7tr/tháng", 2),
}

# Must stay empty: a floor COUNT of a house, the ground floor, and the look-alike words tăng / lâu
# written without accents. Green on main (no word is read today); a bare lầu/tang/lau rule turns them red.
FLOOR_EMPTY = {
    # Nhà Tốt, real lines
    "nt_3_lau_2_phong_ngu": ("Nhà nguyên căn hẻm bagac \nNgang 3m sâu 7m \n3 lầu 2 phòng ngủ\n3 tolet", None),
    "nt_lau_1_2_house_rooms": ("CHO THUÊ NHÀ PHỐ MẶT TIỀN TRƯỜNG SƠN GIÁ RẺ\n"
                               "-Trệt: khách + bếp - bếp ăn + wc chung + ban công sau.\n"
                               "-Lầu 1+2: Phòng ngủ trước và sau + wc chung + cửa sổ mặt tiền trước-sau.\n-Sân thượng: ", None),
    # constructed, one per look-alike
    "tret_2_lau_3pn": ("Cho thuê nhà 1 trệt 2 lầu 3 phòng ngủ Hải Châu", None),
    "tret_2_lau_view": ("Nhà 1 trệt 2 lầu view biển, 3PN, 20tr", None),
    "no_accent_tret_lau": ("cho thue nha 1 tret 2 lau 3 phong ngu", None),
    "tang_tret": ("Cho thuê tầng trệt làm văn phòng, 2 mặt tiền", None),
    "nha_3_tang": ("Cho thuê nhà 3 tầng mặt tiền Hải Châu", None),
    "tang_price_rise": ("cho thue can ho, tu thang sau tang 2 trieu", None),
    "tang_percent": ("gia thue tang 10% moi nam", None),
    "lau_years": ("can o lau 2 nam tro len, giam gia", None),
    "lau_months": ("uu tien khach thue lau 6 thang", None),
}

# Floors read today stay exactly as they are.
FLOOR_KEEP = {
    "tang_12": ("Cho thuê căn hộ 2PN tầng 12 Monarchy giá 15tr", 12),
    "tang_5_view": ("Căn hộ 1PN, Tầng 5, view sông, 8tr/tháng", 5),
    "tang_12_cua": ("Căn Monarchy tầng 12 của mình cho thuê rồi nhé", 12),
}


@pytest.mark.parametrize("key", sorted(FLOOR_NEW))
def test_floor_word_lau_and_unaccented_tang_read(key):
    """Red on main: only accented 'tầng N' is read (parser.py:1013)."""
    text, want = FLOOR_NEW[key]
    assert floor(text) == want, (key, floor(text))


@pytest.mark.parametrize("key", sorted(FLOOR_EMPTY))
def test_guard_floor_lookalikes_stay_empty(key):
    """Green on main. Guards the new rule: count before the word, trệt, tăng/lâu without accents."""
    text, want = FLOOR_EMPTY[key]
    assert floor(text) == want, (key, floor(text))


@pytest.mark.parametrize("key", sorted(FLOOR_KEEP))
def test_guard_tang_floor_unchanged(key):
    text, want = FLOOR_KEEP[key]
    assert floor(text) == want, (key, floor(text))


# Spec 2.5 (Khanh 12/11): "N tầng/lầu" is the building's floor COUNT and never the home's floor.
# Count = a bare 1-2 digit number (or N,5) right before the word: "nhà 2 tầng", "khách sạn 5 tầng",
# "1 trệt 2 lầu", "- 3 tầng 3 PN". The reader then goes on to the next floor word.
# Red on main: parser.py:1013 takes the first "tầng\s*(\d+)", i.e. the number AFTER "2 tầng" (rooms, area...).
FLOOR_COUNT = {   # Nhà Tốt, real lines
    "nt_nha_2_tang_3pn": ("CHO THUÊ NHÀ 2 TẦNG 3 PHÒNG NGỦ ĐƯỜNG PHAN TRỌNG TUỆ,HẢI CHÂU\n1. Giá thuê: 15 Triệu đồng/Tháng", None),
    "nt_khach_san": ("Cho thuê khách sạn 5 tầng 17 phòng kiệt Lê Duy Đình, Thanh Khê", None),
    "nt_toa_can_ho": ("Cho thuê tòa căn hộ 5 tầng 18 phòng kiệt Hải Châu", None),
    "nt_biet_thu": ("- Cho thuê biệt thự 3 tầng 6 phòng ngủ khu Euro Village", None),
    "nt_nha_3_5_tang": ("Cho thuê nhà 3,5 tầng 4 phòng ngủ đường Phan Bôi", None),
    "nt_line_start": ("Ngã 4 Thanh Khê - Mẹ Nhu - 3 tầng 3 PN 3WC", None),
    "nt_nha_x_tang": ("Cho thuê nhà 95m x 4 tầng 6pn mt đường", None),
}
# Green on main and must stay: the number before "tầng" is a unit code / area, or the count is followed
# later by the home's real floor.
FLOOR_NOT_COUNT = {   # Nhà Tốt, real lines
    "nt_can_so_302": ("Cho thuê căn hộ Trần Quốc Hoàn\n- căn số 302 tầng 3\n- trục đường thông", 3),
    "nt_p201": ("✨ Trống P201 tầng 2, full nội thất, có thang máy", 2),
    "nt_50m2_tang_8": ("Cho thuê căn hộ cao cấp 50m2 tầng 8,12 tại The Ponte", 8),
    "nt_80m2_tang_1": ("Diện tích: 80m2\nTầng 1 trống suốt, có bếp", 1),
    "nt_tang_3_and_4": ("📅 Có sẵn tại tầng 3 & 4\n💰 Giá thuê: 13.500.000", 3),
    "toa_7_tang_then_floor": ("Tòa căn hộ 7 tầng, trống P302 tầng 3, 6tr/tháng", 3),
}


@pytest.mark.parametrize("key", sorted(FLOOR_COUNT))
def test_floor_count_of_building_is_not_the_floor(key):
    """Red on main: the number after "N tầng" (rooms) is read as the floor."""
    text, want = FLOOR_COUNT[key]
    assert floor(text) == want, (key, floor(text))


@pytest.mark.parametrize("key", sorted(FLOOR_NOT_COUNT))
def test_guard_unit_code_or_area_before_tang_is_not_a_count(key):
    text, want = FLOOR_NOT_COUNT[key]
    assert floor(text) == want, (key, floor(text))


# Corpus: every real post with a floor word (1.257), built by .coord/readfix4/build_floor_data.py on main 4fd471b.
# floor_main = what main reads; floor_expected = spec 2 + 2.5 (.coord/readfix4/ref_floor.py). Spec 2.6 has the table.
_DATA = Path(__file__).resolve().parent / "data" / "floor_posts.json"
_CHUNKS = 8


def _posts():
    import json
    return json.loads(_DATA.read_text(encoding="utf-8"))["posts"]


_FLOOR_READ = {}


def _floor_full(text):
    """One real parse per post text for the whole module: the spec test and the guard test both read the
    same corpus (the guard rows are a subset), so the second one reuses the first one's reading.
    The parse itself is still the uncached production path; only the repeat of an identical call is skipped."""
    if text not in _FLOOR_READ:
        _FLOOR_READ[text] = listing_parser._parse_listing_uncached(text)["fields"].get("floor_number")
    return _FLOOR_READ[text]


@pytest.mark.parametrize("chunk", range(_CHUNKS))
def test_corpus_floor_matches_spec(chunk):
    """Red on main: 561 posts differ (557 floor counts + 4 "lầu N")."""
    bad = []
    for i, row in enumerate(_posts()):
        if i % _CHUNKS == chunk:
            got = _floor_full(row["text"])
            if got != row["floor_expected"]:
                bad.append((row["floor_expected"], got, row["text"][:80]))
    assert not bad, (len(bad), bad[:5])


@pytest.mark.parametrize("chunk", range(_CHUNKS))
def test_guard_corpus_correct_floors_never_move(chunk):
    """Green on main: the 696 posts whose main floor already equals the spec keep it."""
    bad = []
    for i, row in enumerate(_posts()):
        if i % _CHUNKS == chunk and row["floor_main"] == row["floor_expected"]:
            got = _floor_full(row["text"])
            if got != row["floor_main"]:
                bad.append((row["floor_main"], got, row["text"][:80]))
    assert not bad, (len(bad), bad[:5])


# ======================================================================================
# 3. 二房东 / 二房東 — sublandlord, not 2 bedrooms (fixed by SEC5 8aba418; guards only)
# ======================================================================================
def _beds(text):
    from ai import listing_ai
    return listing_ai._bedrooms_in(listing_ai.evidence_text(text))


@pytest.mark.parametrize("post", [
    "我是二房东，美溪附近公寓出租，月租800万越南盾",
    "二房東直租，山茶区公寓，每月700万",
    "二房东转租：一房一厅，月租800万越南盾",
])
def test_guard_sublandlord_is_not_two_rooms(post):
    """Green on main since SEC5 1.3 (listing_ai.py:533 lookahead (?![东東]))."""
    assert 2 not in _beds(post), (post, _beds(post))


@pytest.mark.parametrize("post", [
    "二房一厅 出租 每月900万",
    "两房一厅出租，月租1200万",
    "出租两房公寓，美溪，月租1500万",
])
def test_guard_two_rooms_alone_still_two(post):
    """Green on main: 二房 / 两房 without 东 is still 2 bedrooms."""
    assert 2 in _beds(post), (post, _beds(post))


def test_guard_sublandlord_post_keeps_its_one_room():
    assert _beds("二房东转租：一房一厅，月租800万越南盾") == {1}


# ======================================================================================
# 4. RENTFIX: "cách" (distance / time ago) is not a how-to question
# ======================================================================================
# Notices as brokers type them (constructed from the owner's sentence in RENTEDMSG plus the two
# real uses of "cách" in posts: "cách biển/cầu ..." and "cách đây N ngày"). No price, area or rooms.
CACH_NOTICES = {
    "cach_day": "Căn Monarchy tầng 12 cho thuê rồi nhé, cách đây 2 hôm",
    "cach_day_no_accent": "Monarchy tang 12 da cho thue roi, cach day 2 hom",
    "cach_place": "Căn Monarchy tầng 12 cách cầu Rồng đã có khách thuê rồi",
    "cach_day_first": "Cách đây 3 ngày căn Monarchy tầng 12 đã chốt khách rồi",
}
# How-to questions without "?" that RENTFIX meant to stop; they must stay non-notices.
HOWTO = {
    "cach_danh_dau": "Cách đánh dấu căn Monarchy tầng 12 đã cho thuê",
    "lam_cach_nao": "Làm cách nào báo căn Monarchy tầng 12 đã cho thuê",
    "cach_de": "cach de bao can Monarchy tang 12 da cho thue",
    "cach_bao": "Chỉ em cách báo căn Monarchy tầng 12 cho thuê rồi",
}


@pytest.mark.parametrize("key", sorted(CACH_NOTICES))
def test_cach_notice_is_read(key):
    """Red on main: _HOWTO (db/rented_notice.py:21) has a bare `cach`; read_notice returns None
    at :49 for every text with the word."""
    from db import rented_notice
    n = rented_notice.read_notice(CACH_NOTICES[key])
    assert n is not None, key
    assert n.get("floor") == 12, n


@pytest.mark.parametrize("key", sorted(HOWTO))
def test_guard_howto_with_cach_stays_a_question(key):
    """Green on main: a how-to question about marking rented is not a notice (RENTFIX 9f9fa0b)."""
    from db import rented_notice
    assert rented_notice.read_notice(HOWTO[key]) is None, key


class TestCachThroughTheBot(rm.RentedCase):
    async def test_cach_notice_offers_the_home(self):
        """Red on main: the notice is not read (cách = how-to), so no button carries the home id."""
        for key, text in CACH_NOTICES.items():
            with self.subTest(key):
                uid = self.broker()
                lid = self.home(uid)
                before = self.snapshot(uid)
                mark = await self.notice(uid, text)
                self.assert_no_new_post(uid, before)
                self.assertEqual(self.ids_offered([lid], mark), {lid}, key)
                self.assertEqual(await self.tap_home(uid, lid, mark), 1)

    async def test_guard_howto_question_offers_no_home(self):
        """Green on main: how-to questions never offer or mark a home."""
        for key, text in HOWTO.items():
            with self.subTest(key):
                uid = self.broker()
                lid = self.home(uid)
                mark = len(self.outbox)
                await self.hand_text(uid, text)
                await self.drain(12)
                self.assertEqual(self.ids_offered([lid], mark), set(), key)
                self.assertEqual(db.get_listing(lid)["status"], "submitted", key)
