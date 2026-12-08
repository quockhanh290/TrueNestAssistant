"""H7: the «Khách xem căn» block of Dashboard v3 (spec 4.5, 5.1 approved copy; Khanh 8.1 client rows; 8.2 draft copy).

Rendering runs the real v3 pages in node with a fake /api/today (the driver of tests/test_v3_n1.py). The fake reply
uses the contract shape of db.funnel.broker_funnel; GATE choice: a hot row may also carry "title" (the listing name the
row shows) and the hint keys pct / count (see h7_harness.py).
Static checks: block after data-tiles, own=1 on «Mở» in Link đã gửi, the en table, no hex, no fetch(, one copy table
for the 8.2 draft lines (not pinned: they are not approved yet)."""
import pathlib
import re
import shutil

import pytest

from h7_harness import ROOT

V3 = ROOT / "webapp" / "static" / "v3"
HUB = V3 / "pages-hub.js"
SHARES = V3 / "pages-shares.js"
EN = V3 / "i18n-en.js"

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")

# Approved 5.1 lines (vi pattern, en pattern); placeholders may be named freely, the words may not change.
COPY_51 = [
    (r"Lượt mở link", r"Link opens"),
    (r"Bấm liên hệ", r"Contact taps"),
    (r"Đặt lịch xem", r"Viewing requests"),
    (r"Xem nhiều, chưa ai đặt lịch", r"Viewed a lot, no booking yet"),
    (r"\{\w+\} lượt mở · 0 lịch hẹn · 7 ngày", r"\{\w+\} opens · 0 bookings · 7 days"),
    (r"Giá cao hơn thị trường ~\{\w+\}%", r"Priced ~\{\w+\}% above market"),
    (r"Mới có \{\w+\} ảnh", r"Only \{\w+\} photos"),
    (r"Khách mở nhưng chưa hẹn", r"Opened, not booked yet"),
    (r"Chưa có khách mở link nào trong khoảng này\. Gửi căn cho khách để bắt đầu thấy số\.",
     r"No client opened your links in this period\. Send a listing to start seeing numbers\."),
    (r"Gửi căn cho khách", r"Send a listing"),
    (r"Khách xem căn của [^\"]+", r"How clients see your listings"),
]
# 8.2 draft lines: only "in ONE place" is checked; the words are not pinned (vi stems that will survive a rewording
# are not guessable, so the check reads the draft as it stands and only forbids copies).
DRAFT_82 = [r"đã mở link", r"Mở \{\w+\} lần · bấm liên hệ", r"Tên chỉ hiện với khách"]


def _js_sources():
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(V3.glob("*.js")) if p.name != "i18n-en.js"}


# ---- static -----------------------------------------------------------------------------------------------------
def test_funnel_block_sits_right_after_the_tiles():
    src = HUB.read_text(encoding="utf-8")
    assert "data-funnel" in src, "Dashboard v3 phải có khối data-funnel"
    body = re.search(r"function dashBody[^{]*\{([\s\S]{0,1500}?)\n    \}", src)
    assert body, "không tìm thấy dashBody trong pages-hub.js"
    text = body.group(1)
    tiles = text.find("data-tiles")
    funnel = re.search(r"[Ff]unnel", text)
    assert tiles >= 0, "dashBody phải còn data-tiles"
    assert funnel, "dashBody phải vẽ khối phễu"
    assert funnel.start() > tiles, "khối phễu phải nằm sau 4 ô số (data-tiles)"
    status = text.find("dashStatus(")
    assert status < 0 or funnel.start() < status, "khối phễu nằm ngay dưới 4 ô số, trước vành trạng thái"


def test_open_link_button_marks_the_owner():
    src = SHARES.read_text(encoding="utf-8")
    calls = re.findall(r"openLink\(([^;]*?/s/[^;]*?)\)\s*;", src)
    assert calls, "pages-shares.js phải còn nút Mở link /s/"
    for call in calls:
        assert "own=1" in call, f"nút Mở link phải gắn own=1 (không tính lượt của chính MG): {call}"


def test_english_table_has_the_approved_dashboard_lines():
    en = EN.read_text(encoding="utf-8")
    missing = []
    for vi, eng in COPY_51:
        if not re.search(r'"' + vi + r'"\s*:\s*"' + eng + r'"', en):
            missing.append(vi)
    assert not missing, "i18n-en.js thiếu (hoặc sai) bản dịch đã duyệt: " + ", ".join(missing)


def test_vietnamese_approved_lines_are_in_the_app():
    allsrc = "\n".join(_js_sources().values())
    missing = [vi for vi, _ in COPY_51 if not re.search(vi, allsrc)]
    assert not missing, "thiếu câu đã duyệt mục 5.1 trong mã v3: " + ", ".join(missing)


def test_draft_lines_live_in_one_place():
    srcs = _js_sources()
    for pat in DRAFT_82:
        hits = sum(len(re.findall(pat, s)) for s in srcs.values())
        assert hits <= 1, f"câu nháp 8.2 «{pat}» lặp {hits} chỗ; phải nằm ở một bảng chữ duy nhất"


def test_hub_keeps_the_v3_gate():
    src = HUB.read_text(encoding="utf-8")
    assert "data-funnel" in src
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src), "không mã hex trong pages-hub.js"
    assert not re.search(r"\bfetch\s*\(", src), "trang không gọi fetch( trực tiếp"


# ---- rendered (node) --------------------------------------------------------------------------------------------
def _n1():
    import sys
    tests = str(ROOT / "tests")
    if tests not in sys.path:
        sys.path.insert(0, tests)
    import test_v3_n1 as n1
    return n1


def _cell(v, d, s):
    return {"value": v, "delta": d, "series": s}


TRENDS = {rng: {"listings": _cell(4, 1, [4] * 7), "clients": _cell(2, 1, [2] * 7), "viewings": _cell(1, 0, [0] * 6 + [1]),
                "fee": _cell(0, 0, [0] * 7)} for rng in ("today", "7d", "30d")}


def _block(opens=12, taps=4, bookings=1, hot=True, clients=True):
    return {
        "opens": opens, "contact_taps": taps, "by_channel": {"phone": 3, "zalo": 1, "whatsapp": 0, "telegram": 0},
        "bookings": bookings,
        "hot_listings": ([{"listing_id": "LHOT77", "title": "Azura 2PN", "opens": 9, "hint": {"kind": "photos", "count": 3}}]
                         if hot else []),
        "clients": ([{"client_id": "CLI55", "name": "Chị Mai", "opens": 3, "taps": 1, "last_open_at": 1796000000}]
                    if clients else []),
    }


def _reply(block):
    n1 = _n1()
    today = dict(n1.EMPTY_REPLIES["/api/today"], counts={"listings": 4, "clients": 2, "viewings_upcoming": 1},
                 listed_count=4, open_clients_total=2, status_counts={"submitted": 4}, trends=TRENDS,
                 funnel={r: block for r in ("today", "7d", "30d")},
                 funnel_prev={r: _block(0, 0, 0, False, False) for r in ("today", "7d", "30d")})
    return {"/api/today": today}


def _render(tmp_path, block):
    n1 = _n1()
    res = n1.render(tmp_path, "/dashboard", replies=_reply(block))
    html = res["html"]
    assert "data-tiles" in html, "tiền đề: Dashboard vẽ 4 ô số"
    return html, n1.scan(html).alltext


@needs_node
def test_rendered_block_with_numbers_hot_listing_and_client(tmp_path):
    html, text = _render(tmp_path, _block())
    assert "data-funnel" in html
    assert html.find("data-funnel") > html.find("data-tiles")
    for words in ("Khách xem căn của", "Lượt mở link", "Bấm liên hệ", "Đặt lịch xem", "Xem nhiều, chưa ai đặt lịch",
                  "Mới có 3 ảnh", "Chị Mai"):
        assert words in text, words
    assert "/listings/LHOT77" in html, "dòng căn xem nhiều phải mở chi tiết căn"
    assert "/clients/CLI55" in html, "dòng khách phải mở chi tiết khách"
    assert "Chưa có khách mở link nào" not in text


@needs_node
def test_rendered_empty_block_says_so_and_offers_sending(tmp_path):
    html, text = _render(tmp_path, _block(0, 0, 0, hot=False, clients=False))
    assert "data-funnel" in html
    assert "Chưa có khách mở link nào trong khoảng này. Gửi căn cho khách để bắt đầu thấy số." in text
    assert "Gửi căn cho khách" in text
    assert "Xem nhiều, chưa ai đặt lịch" not in text
