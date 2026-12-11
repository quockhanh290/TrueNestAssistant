"""PUBRATE 11/12/2026 (Khanh giao): sao khách chấm công khai, chỉ khách đã chốt + có deal ghi nhận với MG đó.

Đặc tả: _spec_public_ratings.md. Mẫu + câu chữ duyệt: ui/mock-ratings-2026-12-11/ (cau-chu.md).
Hàng đánh giá và deal được chèn thẳng vào DB (lược đồ là hợp đồng của đặc tả), nên mọi con số biết trước.
"""
import re
import sqlite3
import time
from contextlib import closing

import pytest

from brokerkho_harness import P, Q, app, open_page, world  # noqa: F401

DAY = 86400


# ------------------------------------------------------------------ dựng dữ liệu
def _renter(world):
    from db import renter
    renter.migrate(world.path)


def _br():
    from renter import broker_review
    return broker_review


def review(world, vid, rid, broker, stars, tags=(), public_ok=1, at=None):
    import json
    at = time.time() if at is None else at
    world.exec("INSERT INTO renter_broker_review(viewing_id,request_id,broker_id,stars,tags,source,created_at,updated_at,"
               "public_ok) VALUES (?,?,?,?,?,?,?,?,?)", (vid, rid, broker, stars, json.dumps(list(tags)), "bot", at, at,
                                                        public_ok))


def deal(world, did, broker, rid, source="truenest"):
    now = time.time()
    world.exec("INSERT INTO deals(id, broker_id, client_name, closed_at, created_at, updated_at, source, renter_request_id)"
               " VALUES (?,?,?,?,?,?,?,?)", (did, broker, "Khách", now, now, now, source, rid))


def three_ok(world, broker=P, stars=(5, 5, 4), tags=(("on_time", "helpful"), ("on_time",), ("late",))):
    """Ba khách khác nhau, mỗi khách một deal TrueNest với MG -> đủ ngưỡng 3."""
    for i, (s, t) in enumerate(zip(stars, tags)):
        review(world, "vw%d_%d" % (broker, i), "rq%d_%d" % (broker, i), broker, s, t)
        deal(world, "d%d_%d" % (broker, i), broker, "rq%d_%d" % (broker, i))


def summary(world, broker=P):
    return _br().public_summary(broker, path=world.path)


def _rate_sheet(raw):
    m = re.search(r'<div class="m-sheet mf-sh" id="mf-rate".*?</div></div>', raw, re.S)
    return m.group(0) if m else ""


def _text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


# ------------------------------------------------------------------ 1. luật tính
def test_under_three_counted_reviews_show_nothing(world):
    _renter(world)
    three_ok(world, stars=(5, 4), tags=((), ()))
    assert summary(world) is None, "dưới 3 đánh giá hợp lệ: không công khai gì (Khanh chọn ngưỡng 3)"


def test_three_counted_reviews_give_count_average_spread_and_top_chips(world):
    _renter(world)
    three_ok(world)
    s = summary(world)
    assert s and s["n"] == 3, s
    assert s["avg"] == pytest.approx(4.7) and s["avg_text"]["vi"] == "4,7" and s["avg_text"]["en"] == "4.7", s
    assert s["dist"] == [2, 1, 0, 0, 0], "thứ tự 5→1 sao"
    assert s["good"] == [{"tag": "on_time", "n": 2}, {"tag": "helpful", "n": 1}], s["good"]
    assert s["bad"] == [{"tag": "late", "n": 1}], s["bad"]


def test_only_reviews_of_renters_with_a_truenest_deal_with_that_broker_count(world):
    _renter(world)
    three_ok(world)
    base = summary(world)
    # không deal / deal nguồn riêng của MG / deal TrueNest của MG khác / deal cùng MG nhưng khách khác
    review(world, "x1", "rqx1", P, 1)
    review(world, "x2", "rqx2", P, 1); deal(world, "dx2", P, "rqx2", source="own")
    review(world, "x3", "rqx3", P, 1); deal(world, "dx3", Q, "rqx3")
    review(world, "x4", "rqx4", P, 1); deal(world, "dx4", P, "rq_khac")
    # Bỏ qua (không sao) dù có deal; đánh giá cũ public_ok=0 dù có deal
    review(world, "x5", "rqx5", P, None); deal(world, "dx5", P, "rqx5")
    review(world, "x6", "rqx6", P, 1, public_ok=0); deal(world, "dx6", P, "rqx6")
    after = summary(world)
    assert after["n"] == base["n"] == 3 and after["dist"] == base["dist"], (
        "chỉ đánh giá có sao, public_ok=1, có deal source='truenest' cùng MG + cùng yêu cầu khách mới được tính")


def test_one_renter_many_viewings_with_the_same_broker_counts_once_the_latest(world):
    _renter(world)
    three_ok(world)
    now = time.time()
    review(world, "y1", "rqY", P, 1, at=now - 3 * DAY)
    review(world, "y2", "rqY", P, 5, ("as_described",), at=now - DAY)
    deal(world, "dY", P, "rqY")
    deal(world, "dY2", P, "rqY")    # hai deal cùng khách không nhân đôi
    s = summary(world)
    assert s["n"] == 4 and s["dist"] == [3, 1, 0, 0, 0], "một khách + một MG chỉ tính đánh giá mới nhất (5 sao), một lần"


def test_deleting_the_deal_hides_the_review(world):
    _renter(world)
    three_ok(world)
    assert summary(world)["n"] == 3
    world.exec("DELETE FROM deals WHERE id='d%d_0'" % P)
    assert summary(world) is None, "MG xoá deal -> đánh giá đó thôi tính (tính lúc đọc), còn 2 < 3"


def test_average_rounds_half_up(world):
    _renter(world)
    three_ok(world, stars=(5, 4, 4), tags=((), (), ()))
    review(world, "z", "rqZ", P, 4); deal(world, "dZ", P, "rqZ")
    s = summary(world)
    assert s["n"] == 4 and s["avg_text"]["vi"] == "4,3" and s["avg_text"]["en"] == "4.3", (
        "17/4 = 4,25 làm tròn nửa lên = 4,3 (round() của Python cho 4,2)")


def test_chip_groups_keep_at_most_three_and_tie_by_tag_order(world):
    _renter(world)
    tags = (("no_pressure", "helpful", "as_described", "on_time"), ("no_pressure", "helpful"), ("extra_fees", "late"))
    three_ok(world, stars=(5, 5, 2), tags=tags)
    s = summary(world)
    assert [c["tag"] for c in s["good"]] == ["helpful", "no_pressure", "on_time"], (
        "n giảm dần, bằng nhau theo thứ tự GOOD_TAGS, tối đa 3")
    assert [c["tag"] for c in s["bad"]] == ["late", "extra_fees"]


# ------------------------------------------------------------------ 2. đánh giá cũ không công khai
def test_migration_keeps_old_rows_private_and_sets_public_since_once(world):
    from db import renter
    _renter(world)
    with closing(sqlite3.connect(world.path)) as conn:
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(renter_broker_review)")}
        assert "public_ok" in cols and str(cols["public_ok"][4]) == "0", "cột public_ok mặc định 0"
        first = conn.execute("SELECT value FROM renter_review_meta WHERE key='public_since'").fetchone()
    assert first, "migration phải ghi public_since"
    renter.migrate(world.path)
    with closing(sqlite3.connect(world.path)) as conn:
        again = conn.execute("SELECT value FROM renter_review_meta WHERE key='public_since'").fetchone()
    assert again == first, "chạy migration lần nữa không đổi public_since"


def test_public_ok_is_zero_when_the_renter_got_the_old_private_question(world):
    _renter(world)
    br = _br()
    with closing(sqlite3.connect(world.path)) as conn:
        since = conn.execute("SELECT value FROM renter_review_meta WHERE key='public_since'").fetchone()[0]
        conn.execute("INSERT INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                     ("rqOld", "notice:review_ask", "vwOld", since - 60))
        conn.execute("INSERT INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                     ("rqNew", "notice:review_ask", "vwNew", since + 60))
        conn.commit()
    from db.core import connect
    with closing(connect(world.path)) as conn:
        assert br.public_ok_for(conn, "vwOld", since + 120) == 0, "đã nhận câu cũ «chỉ TrueNest xem» -> không công khai"
        assert br.public_ok_for(conn, "vwNew", since + 120) == 1
        assert br.public_ok_for(conn, "vwWeb", since + 120) == 1, "không có tin hỏi (chấm trên web) sau mốc -> công khai"
        assert br.public_ok_for(conn, "vwWeb", since - 1) == 0, "chấm trước mốc -> không công khai"


def test_record_stars_writes_public_ok_through_public_ok_for():
    import inspect
    src = inspect.getsource(_br().record_stars)
    assert "public_ok_for(" in src and "public_ok" in src, "record_stars phải ghi public_ok bằng public_ok_for"


# ------------------------------------------------------------------ 3. câu hỏi khách (duyệt nguyên văn 11/12)
ASK = {
    "vi": "{broker} hỗ trợ buổi xem lúc {at} thế nào? Nếu [[you]] thuê căn qua môi giới này, số sao [[you]] chấm sẽ được gộp ẩn danh vào điểm công khai của họ.",
    "en": "How was {broker} at your {at} viewing? If you rent through this agent, your stars are added anonymously to their public score.",
    "ru": "Как {broker} провёл(а) просмотр в {at}? Если вы снимете жильё через этого риелтора, ваша оценка анонимно войдёт в его публичный рейтинг.",
    "zh": "{broker}在{at}的看房怎么样？如果您通过这位经纪人租房，您的评分将匿名计入其公开评分。",
    "ko": "{at} 방문에서 {broker} 중개인은 어땠나요? 이 중개인을 통해 임대하시면 별점이 익명으로 공개 평점에 반영됩니다.",
}
THANKS = {"vi": "Cảm ơn [[you]] — TrueNest đã ghi nhận.", "en": "Thanks — noted.", "ru": "Спасибо — записано.",
          "zh": "谢谢——TrueNest 已记录。", "ko": "감사합니다 — 기록되었습니다."}


@pytest.mark.parametrize("lang", sorted(ASK))
def test_renter_question_and_thanks_are_the_approved_words(lang):
    from renter import renter_text
    t = renter_text._TEXT[lang]
    assert t["review_ask"] == ASK[lang], "review_ask %s phải đúng câu Khanh duyệt 11/12" % lang
    assert t["review_thanks"] == THANKS[lang], "review_thanks %s phải đúng câu Khanh duyệt 11/12" % lang


# ------------------------------------------------------------------ 4. trang /m/
def test_page_without_enough_reviews_has_no_rating_button_or_sheet(app):
    _renter(app.world)
    app.world.add("L1", P)
    three_ok(app.world, stars=(5, 4), tags=((), ()))
    raw = app.m(open_page(app, P))[2]
    assert "data-rate-open" not in raw and 'id="mf-rate"' not in raw and "mf-rate" not in raw


def test_page_shows_the_rating_row_after_the_stats_and_the_sheet(app):
    _renter(app.world)
    app.world.add("L1", P)
    three_ok(app.world)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    head = re.search(r"<header\b.*?</header>", raw, re.S).group(0)
    stats_at, rate_at = head.find('class="mf-stats"'), head.find("data-rate-open")
    assert 0 <= stats_at < rate_at, "nút sao nằm ngay sau dòng số liệu trong đầu trang (ảnh 1)"
    btn = re.search(r"<button[^>]*data-rate-open[^>]*>.*?</button>", head, re.S).group(0)
    assert 'aria-controls="mf-rate"' in btn and 'aria-expanded="false"' in btn and 'aria-haspopup="dialog"' in btn
    assert "4,7 · 3 đánh giá" in _text(btn), _text(btn)
    sheet = _rate_sheet(raw)
    assert sheet and "data-rate-sheet" in sheet and " hidden" in sheet.split(">")[0]
    words = _text(sheet)
    assert "Đánh giá của khách đã thuê" in words and "3 đánh giá" in words and "4,7" in words
    assert "Tốt" in words and "Cần cải thiện" in words and "Đúng giờ" in words and "Đến muộn / vội" in words
    assert "Chỉ tính khách" not in words and "Ẩn danh" not in words, "Khanh bỏ câu chú thích cuối 11/12"
    for n, k in ((5, 2), (4, 1), (3, 0), (2, 0), (1, 0)):
        bar = re.search(r'data-dist="%d"[^>]*>.*?</div>' % n, sheet, re.S)
        assert bar and re.search(r"\b%d\b" % k, _text(bar.group(0))), "thanh %d sao phải ghi %d" % (n, k)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", sheet + btn), "0 mã hex"


def test_page_hides_an_empty_chip_group(app):
    _renter(app.world)
    app.world.add("L1", P)
    three_ok(app.world, tags=(("on_time",), (), ()))
    words = _text(_rate_sheet(app.m(open_page(app, P))[2]))
    assert "Tốt" in words and "Cần cải thiện" not in words


def test_english_page_words(app):
    _renter(app.world)
    app.world.add("L1", P)
    three_ok(app.world)
    raw = app.m(open_page(app, P), "lang=en")[2]
    btn = re.search(r"<button[^>]*data-rate-open[^>]*>.*?</button>", raw, re.S).group(0)
    assert "4.7 · 3 reviews" in _text(btn)
    words = _text(_rate_sheet(raw))
    for w in ("Reviews from renters who rented through TrueNest platform", "3 reviews", "Good", "Needs improvement",
              "On time", "Late or rushed"):
        assert w in words, w


def test_m_js_opens_the_rating_sheet_like_the_contact_sheet():
    import pathlib
    js = (pathlib.Path(__file__).resolve().parents[3] / "webapp" / "static" / "m" / "m.js").read_text(encoding="utf-8")
    assert "data-rate-open" in js and "data-rate-sheet" in js, "m.js mở/đóng bảng sao"


# ------------------------------------------------------------------ 5. thẻ môi giới /s/
def test_broker_card_on_the_detail_shows_one_rating_line(app):
    _renter(app.world)
    app.world.add("L1", P)
    three_ok(app.world)
    slug = open_page(app, P)
    status, _, raw, _ = app.call("GET", "/m/%s/L1" % slug)
    assert status == 200
    card = re.search(r"<section class=\"s2-broker\" data-broker-card>.*?</section>", raw, re.S).group(0)
    line = re.search(r'<div class="broker-b__rate" data-rate>.*?</div>', card, re.S)
    assert line and "4,7 · 3 đánh giá" in _text(line.group(0))
    assert card.find("</b>") < card.find("data-rate"), "dòng sao ngay dưới tên"
    assert "<a" not in line.group(0) and "button" not in line.group(0), "dòng sao không bấm được"


def test_broker_card_without_enough_reviews_has_no_rating_line(app):
    _renter(app.world)
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.call("GET", "/m/%s/L1" % slug)[2]
    assert "broker-b__rate" not in raw and "data-rate" not in raw


@pytest.mark.parametrize("lang,avg,n,want", [
    ("vi", "4,8", 5, "4,8 · 5 đánh giá"), ("en", "4.8", 5, "4.8 · 5 reviews"), ("ko", "4.8", 5, "4.8 · 리뷰 5개"),
    ("zh", "4.8", 5, "4.8 · 5 条评价"), ("ru", "4,8", 5, "4,8 · 5 отзывов"), ("ru", "4,8", 3, "4,8 · 3 отзыва"),
    ("ru", "4,8", 21, "4,8 · 21 отзыв"), ("ru", "4,8", 12, "4,8 · 12 отзывов"), ("ru", "4,8", 24, "4,8 · 24 отзыва"),
])
def test_share_rating_line_words_per_language(lang, avg, n, want):
    from webapp import share_text
    assert share_text.rating_line(lang, avg, n) == want
