"""PRICEVI2 acceptance (18/11/2026): two leftovers of PRICEVI and AREAFIX, bot = web.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail anything here; make it pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

A. Giá dạng khoảng lấy CẬN DƯỚI (PRICEVI 22db61cb, Khanh 16/11).
   Đường code: đây là GIÁ CĂN, không phải ngân sách khách. Câu trả lời giá của môi giới đi qua
   db.money.parse_price_answer, hàm dùng chung cho bot (sửa giá, hỏi thiếu lúc nhập căn) và
   mini app (PUT /api/listing/<id>); bước cuối của nó gọi intake.parser.parse_price, cũng là
   hàm đọc bài đăng. Căn chỉ lưu một giá (parsed.price_vnd), không có cặp min/max cho căn
   (price_max chỉ có ở nhu cầu khách thuê), nên không kiểm max.
   Hiện trạng main 9b50c08e: "10~12tr" -> 12tr và "khoảng 8-9tr" -> 9tr (được ghim như hiện
   trạng trong tests/acceptance/money2 KEEP và smallfix MAIN_READING; hai chỗ đó phải cập nhật
   theo tệp này khi sửa). "10-12tr", "8-9tr" đã ra 10tr / 8tr.

B. "kiệt / hẻm / ngõ X" (cả không dấu kiet / hem / ngo) là ĐƯỜNG như "đường X" (AREAFIX, giả
   định c, điều phối duyệt): không dùng luật 5 km, khu = quận đi kèm, hoặc quận của đường
   (HOIAN Q4: Bạch Đằng = Hải Châu). Hiện _STREET_MARK (broker_clients/client_request.py) chỉ
   có duong|street|pho. "kiệt Núi Thành, Hải Châu" có thể đã đi được nhờ luật "tên đường theo sau
   là quận" (_street_before_district); ca đỏ thật là chữ đánh dấu + đường không có quận theo sau
   ("gần kiệt Bạch Đằng"), cùng dạng ca gốc "gần đường Bạch Đằng" của AREAFIX.

Đo trên 9b50c08e (18/11): 17 đỏ / 12 xanh. Xanh sẵn ngoài guard: bài đăng "giá 10~12tr/tháng" và
"giá khoảng 8-9tr/tháng" (parser.parse_price đã lấy cận dưới qua nhánh khoảng có nhãn giá; giữ làm
chốt), "kiệt/kiet Núi Thành, Hải Châu" và "hẻm Hoàng Sa, Sơn Trà" (luật tên đường + quận đã bắt).

Mỗi ca B chạy qua bot (hoian_harness.bot_paste) và web (decided_harness.web_paste_decided),
rồi so hàng đã lưu: bot = web. Ca A chạy qua bot (sửa giá, hỏi thiếu) và mini app.
"""
import asyncio
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("TN_TREE") or HERE.parents[2])
ACC = ROOT / "tests" / "acceptance"
for extra in (ROOT, ROOT / "tests", ACC / "smallfix", ACC / "hoian"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))


# ====================================================================== A. giá khoảng
RANGE_LOW = [
    ("10~12tr", 10_000_000),             # lỗi gốc
    ("khoảng 8-9tr", 8_000_000),         # lỗi gốc
    ("10 ~ 12tr", 10_000_000),
    ("khoảng 8 đến 9tr", 8_000_000),
    ("khoang 8-9tr", 8_000_000),
]
RANGE_IDS = ["tilde", "khoang_dash", "tilde_spaced", "khoang_den", "khoang_no_accent"]
GUARD = [
    ("10-12 triệu", 10_000_000),         # đã cận dưới, giữ
    ("5-10tr", 5_000_000),               # PRICEVI gốc
    ("8tr", 8_000_000),                  # giá đơn giữ nguyên
    ("khoảng 8tr", 8_000_000),           # "khoảng" + giá đơn giữ nguyên
]
GUARD_IDS = ["dash_trieu", "five_ten", "single", "khoang_single"]


@pytest.mark.parametrize("typed, vnd", RANGE_LOW, ids=RANGE_IDS)
def test_a_range_answer_is_read_as_its_lower_bound(typed, vnd):
    """Hàm đọc câu trả lời giá dùng chung (bot + mini app) lấy cận dưới của khoảng."""
    import db.money as money
    got = money.parse_price_answer(typed)
    assert got == vnd, (typed, "upper bound or nothing read", got)


@pytest.mark.parametrize("typed, vnd", GUARD, ids=GUARD_IDS)
def test_guard_a_dash_range_and_a_single_price_keep_their_reading(typed, vnd):
    """Guard (xanh trên main 9b50c08e)."""
    import db.money as money
    got = money.parse_price_answer(typed)
    assert got == vnd, (typed, got)


POSTS = [
    ("Cho thuê căn hộ 2PN Hải Châu, giá 10~12tr/tháng", 10_000_000),
    ("Cho thuê căn hộ 2PN Sơn Trà, giá khoảng 8-9tr/tháng", 8_000_000),
]


@pytest.mark.parametrize("text, vnd", POSTS, ids=["post_tilde", "post_khoang"])
def test_a_post_with_a_range_price_reads_the_lower_bound(text, vnd):
    """Bài đăng đi intake.parser.parse_price: cùng luật cận dưới."""
    from intake import parser
    got = parser.parse_price(text)[0]
    assert got == vnd, (text, got)


def test_guard_a_post_with_a_dash_range_keeps_the_lower_bound():
    """Guard (tests/test_pricevi.py)."""
    from intake import parser
    assert parser.parse_price("Cho thuê căn hộ giá 5-10tr/tháng")[0] == 5_000_000


# ---- bot = web cho giá căn (harness của tests/acceptance/money2)
@pytest.fixture
def h(monkeypatch, tmp_path):
    from sf_harness import Harness
    monkeypatch.setenv("LISTING_AI", "0")
    return Harness(monkeypatch, tmp_path)


def _stored(lid):
    import db
    return db.get_listing(lid)["parsed"].get("price_vnd")


def _bot_edit(h, typed):
    from sf_harness import OWNER
    lid = h.listing()
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0")
    return h.texts(h.text(OWNER, typed)), _stored(lid)


def _bot_intake(h, typed):
    from intake import feat_intake
    from sf_harness import OWNER
    lid = h.listing(status="pending_info", drop=("price_vnd",))
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    return h.texts(h.text(OWNER, typed)), _stored(lid)


def _web_price(h, typed):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": typed}})
    return status, body, _stored(lid)


BOTWEB = [("10~12tr", 10_000_000), ("khoảng 8-9tr", 8_000_000)]


@pytest.mark.parametrize("path", [_bot_edit, _bot_intake], ids=["edit", "intake"])
@pytest.mark.parametrize("typed, vnd", BOTWEB, ids=["tilde", "khoang"])
def test_bot_stores_the_lower_bound_of_a_range(h, path, typed, vnd):
    out, stored = path(h, typed)
    assert stored == vnd, (typed, out, stored)


@pytest.mark.parametrize("typed, vnd", BOTWEB, ids=["tilde", "khoang"])
def test_mini_app_stores_the_same_lower_bound_as_the_bot(h, typed, vnd):
    status, body, stored = _web_price(h, typed)
    assert status == 200 and stored == vnd, (typed, status, body, stored)
    assert _bot_edit(h, typed)[1] == stored, ("bot != web", typed)


# ====================================================================== B. kiệt / hẻm / ngõ
from decided_harness import LANDMARK_5KM, set_pronoun, web_paste_decided  # noqa: E402
from hoian_harness import PHONE, UID, bot_paste, fresh_db  # noqa: E402,F401

WEB = UID + 1800
ST, HC = "Sơn Trà", "Hải Châu"
REFUSED = "chưa đúng"     # "Thông tin này chưa đúng, chị nhập lại giúp em nhé."


def _text(place):
    return f"Chị Lan {PHONE} cần thuê 2PN {place} dưới 10tr"


def _row(cid):
    import db
    c = db.get_client(cid)
    return c.get("district"), c.get("ward"), frozenset(c.get("accepted_areas") or [])


def _bot(place, monkeypatch):
    set_pronoun(UID)
    _confirm, reply, errors, rows = bot_paste(UID, _text(place), monkeypatch)
    assert REFUSED not in (reply or ""), ("bot refused the client", place, reply)
    assert rows, ("bot saved no client", place, reply, errors)
    return _row(rows[0]["id"])


def _web(place):
    parsed, status, created = web_paste_decided(WEB, _text(place))
    assert status == 201, ("web did not save the client", place, status, created, parsed)
    return _row(created["id"])


def _both(place, monkeypatch):
    bot, web = _bot(place, monkeypatch), _web(place)
    assert bot == web, ("bot != web", place, bot, web)
    return bot


MARKED_STREETS = [
    ("gần kiệt Bạch Đằng", HC),          # chữ "kiệt" chưa chặn luật 5 km
    ("gần hẻm Bạch Đằng", HC),
    ("gần ngõ Bạch Đằng", HC),
    ("gan kiet Bach Dang", HC),          # không dấu
    ("gan hem Bach Dang", HC),
    ("gan ngo Bach Dang", HC),
    ("kiệt Núi Thành, Hải Châu", HC),    # ví dụ điều phối; có quận theo sau
    ("hẻm Hoàng Sa, Sơn Trà", ST),
    ("kiet Nui Thanh, Hai Chau", HC),
]
MARKED_IDS = ["kiet_bach_dang", "hem_bach_dang", "ngo_bach_dang",
              "kiet_ascii", "hem_ascii", "ngo_ascii",
              "kiet_nui_thanh_hai_chau", "hem_hoang_sa_son_tra", "kiet_ascii_nui_thanh"]


@pytest.mark.parametrize("place, district", MARKED_STREETS, ids=MARKED_IDS)
def test_kiet_hem_ngo_mark_a_street_like_duong(place, district, fresh_db, monkeypatch):
    """"kiệt/hẻm/ngõ X" -> khu = quận đi kèm (hoặc quận của đường), không accepted_areas theo 5 km,
    phường không phải tên đường, khách luôn được lưu (bot không "chưa đúng", web 201), bot = web."""
    got_district, ward, accepted = _both(place, monkeypatch)
    assert accepted == frozenset(), (place, "5 km rule used on a street", sorted(accepted))
    assert got_district == district, (place, got_district, ward, sorted(accepted))
    assert ward in (None, district), (place, ward)


# Đo trên main 9b50c08e qua bot và web (cùng kết quả). "gần Bạch Đằng" (không chữ "đường") ra 4 phường,
# khác 6 phường của LANDMARK_5KM["Bạch Đằng"] (đo cho "gần đường Bạch Đằng" trước AREAFIX), nên ghim số đo.
PLACE_ALONE = [
    ("ở An Thượng", frozenset(LANDMARK_5KM["An Thượng"])),
    ("gần Bạch Đằng", frozenset({"An Hải", "Hòa Cường", "Hải Châu", "Thanh Khê"})),
]


@pytest.mark.parametrize("place, wards", PLACE_ALONE, ids=["an_thuong", "bach_dang_bare"])
def test_guard_a_place_alone_still_uses_the_5km_rule(place, wards, fresh_db, monkeypatch):
    """Guard: địa danh đứng một mình, không chữ đánh dấu đường, không quận theo sau -> luật 5 km
    như hiện trạng (xanh trên main 9b50c08e)."""
    got = _both(place, monkeypatch)
    assert got == (None, None, wards), got


def mutation_guide():
    """Đột biến code sản phẩm -> test phải đỏ (chạy qua pytest, mỗi đột biến một lần, rồi hoàn lại).

    M1 Bỏ "~" khỏi nhận dạng khoảng (parse_price_answer / parser.parse_price) -> đỏ:
       test_a_range_answer_is_read_as_its_lower_bound[tilde, tilde_spaced],
       test_a_post_with_a_range_price_reads_the_lower_bound[post_tilde],
       test_bot_stores_the_lower_bound_of_a_range[tilde-*], test_mini_app_..[tilde].
    M2 Không gỡ "khoảng/khoang" trước khi đọc khoảng -> đỏ:
       test_a_range_answer_..[khoang_dash, khoang_den, khoang_no_accent],
       test_a_post_..[post_khoang], test_bot_..[khoang-*], test_mini_app_..[khoang].
    M3 Lấy cận trên cho mọi khoảng -> đỏ: mọi test A trên, cộng
       test_guard_a_dash_range_and_a_single_price_keep_their_reading[dash_trieu, five_ten],
       test_guard_a_post_with_a_dash_range_keeps_the_lower_bound.
    M4 Gỡ "khoảng" làm hỏng giá đơn (vd coi "khoảng" là dấu khoảng) -> đỏ:
       test_guard_a_dash_range_..[khoang_single].
    M5 Sửa chỉ ở bot (feat_intake / sửa giá) thay vì hàm dùng chung -> đỏ:
       test_mini_app_stores_the_same_lower_bound_as_the_bot[*].
    M6 Chỉ thêm "kiet" vào chữ đánh dấu đường (quên hem/ngo) -> đỏ:
       test_kiet_hem_ngo_mark_a_street_like_duong[hem_bach_dang, ngo_bach_dang, hem_ascii, ngo_ascii].
    M7 Chỉ khớp chữ có dấu (kiệt/hẻm/ngõ) trên chuỗi đã bỏ dấu -> đỏ: test_kiet_hem_ngo_..[*_bach_dang, *_ascii].
    M8 Coi mọi địa danh là đường (tắt luật 5 km) -> đỏ:
       test_guard_a_place_alone_still_uses_the_5km_rule[an_thuong, bach_dang_bare].
    M9 Sửa chỉ ở bot (feat_clients) hoặc chỉ ở web -> đỏ ở assert "bot != web" / "web did not save"
       của test_kiet_hem_ngo_..[*].
    """
    return [line.strip() for line in mutation_guide.__doc__.splitlines() if line.strip().startswith("M")]
