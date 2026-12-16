"""Bản tin thị trường: bảng câu duy nhất, định dạng số, cổng tĩnh của màn v3 (đặc tả mục 1, 8, 9, 12).

Câu CHƯA duyệt (ui/market-bulletin-2026-12-10/cau-duyet-11-12.md): bảng câu mang STATUS và test so «khung câu»
(mọi {…} thay bằng {}) với tệp duyệt, nên sửa chữ ở một nơi mà quên nơi kia là đỏ.
Đỏ tới khi có db/market/copy.py (L1) và các tệp màn (L5).
"""
import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
CAU = ROOT / "ui" / "market-bulletin-2026-12-10" / "cau-duyet-11-12.md"
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")

# mã -> câu đúng như trong tệp duyệt (ngoặc nhọn giữ số mẫu). Mục 9 của đặc tả.
APPROVED_LINES = {
    "mk2.day.title": "📊 Thị trường hôm qua: {2} việc cho căn của bạn",
    "mk2.day.price": "• {3} khách mới tìm {2 phòng ngủ Sơn Trà}. Căn {2PN Võ Nguyên Giáp} {22} tr cao hơn ngân sách của {71}% khách loại này: xem lại giá",
    "mk2.day.repost": "• {3} khách mới tìm {studio Ngũ Hành Sơn}: đăng lại bài {Studio Nguyễn Văn Thoại} hôm nay",
    "mk2.btn.todo": "Xem việc nên làm",
    "mk2.week.title": "📈 Tuần {22–28/11}: {5} việc nên làm",
    "mk2.week.market": "Thị trường: {57}% khách hỏi thời hạn thuê, chỉ khoảng {8}% tin ghi.",
    "mk2.btn.week": "Bản tin thị trường tuần",
    "mk2.todo.lead": "{5} việc nên làm tuần này cho {12} căn của bạn.",
    "mk2.todo.stamp": "Cập nhật 07:00 sáng nay · chỉ bạn thấy",
    "mk2.act.price.title": "Xem lại giá căn {tên} ({22} tr)",
    "mk2.act.price.why": "Chỉ {29}% khách tìm {2 phòng ngủ} ở {Sơn Trà} có ngân sách từ {22} tr. {62}% trong {284} tin cùng loại tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở {22} tr có {27}% khách {2 phòng ngủ} đủ ngân sách, hạ {20} tr là {39}%.",
    "mk2.act.price.btn": "Sửa giá",
    "mk2.act.threshold.title": "{Studio Nguyễn Văn Thoại}: {8} tr thay vì {8,5} tr mở thêm khách",
    "mk2.act.threshold.why": "{8} tr là mốc khách {studio} hay đặt: {49}% khách có ngân sách từ {8} tr, chỉ {41}% từ {8,5} tr. Giá chào trung vị của {594} tin {studio Ngũ Hành Sơn} tuần này là {8} tr.",
    "mk2.act.fields.title": "Ghi {wifi và độ yên tĩnh} cho {5} căn",
    "mk2.act.fields.why": "Tuần này {242} khách viết tiếng nước ngoài: {26}% hỏi wifi, {22}% hỏi yên tĩnh. Chỉ khoảng {5,8}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.",
    "mk2.act.fields.btn": "Bổ sung",
    "mk2.act.send.title": "Gửi {Sông Hàn Residence 1PN} ({10} tr) cho khách của bạn",
    "mk2.act.send.why": "Căn rẻ hơn {62}% tin {1 phòng ngủ Hải Châu} tuần này (trung vị {11,2} tr). Khách tự tìm {1 phòng ngủ ở Hải Châu} ít ({4} bài tuần này), nên gửi cho khách bạn đang có thay vì chờ.",
    "mk2.act.send.btn": "Chọn khách",
    "mk2.act.post.title": "Ghi số tháng cọc ngay trong bài đăng",
    "mk2.act.post.why": "Khách nhắc tới cọc tăng từ {6,0}% lên {10,5}% tuần này, mức tăng vượt ngưỡng ngẫu nhiên.",
    "mk2.act.post.btn": "Bài đăng sẵn",
    "mk2.sure.low": "chỉ {4} bài khách tuần này: ít số",
    "mk2.todo.foot": "Gợi ý suy ra từ số khách hỏi và giá chào trên thị trường; chưa đo được căn làm theo có cho thuê nhanh hơn hay không.",
    "mk2.mk.lead": "Tuần {22–28/11}: {5} điều đáng biết về thị trường cho thuê Đà Nẵng.",
    "mk2.ins.lease.title": "Khách hỏi thời hạn thuê nhiều nhất, tin đăng hầu như không ghi",
    "mk2.ins.lease.why": "{57}% khách nhắc thời hạn thuê, chỉ khoảng {7,9}% tin ghi. Khách viết tiếng nước ngoài: {63}%.",
    "mk2.ins.gap.title": "Căn {2 phòng ngủ}: khách trả thấp hơn giá chào khoảng {4} tr",
    "mk2.ins.area.title": "{Sơn Trà}: nhiều khách, ít tin",
    "mk2.ins.foreign.title": "Khách nước ngoài hỏi những thứ tin đăng ít ghi",
    "mk2.ins.trend.title": "Khách hỏi về {cọc} nhiều hơn",
    "mk2.ins.link": "→ Việc số {N} cho căn của bạn",
    "mk2.mk.foot": "Nguồn: bài khách tìm nhà và tin cho thuê ở Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.",
    "mk2.lk.chart.title": "Giá chào và khách chịu trả",
    "mk2.lk.levels": "Đặt giá này thì bao nhiêu % khách đủ ngân sách",
    "mk2.free.title": "{4} việc còn lại có trong gói Premium",
    "mk2.free.body": "Premium xem đủ việc nên làm cho từng căn, bản tin thị trường tuần và số liệu.",
    "mk2.st.empty.title": "Số hôm qua chưa về",
    "mk2.st.empty.body": "Việc nên làm cập nhật lúc 07:00. Bạn xem bản tuần trong lúc chờ.",
    "mk2.st.empty.btn": "Xem bản tuần",
    "mk2.st.net.title": "Không tải được bản tin",
    "mk2.st.net.body": "Kiểm tra kết nối mạng rồi thử lại.",
    "mk2.st.net.btn": "Thử lại",
    "mk2.st.401.title": "Phiên đã hết hạn",
    "mk2.st.401.body": "Đóng mini app rồi mở lại từ bot để tiếp tục.",
}


def _mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as e:
        pytest.fail(f"thiếu module {name} (đặc tả mục 11): {e}")


def _skeleton(s):
    return re.sub(r"\{[^{}]*\}", "{}", s)


def _read(path):
    if not path.exists():
        pytest.fail(f"thiếu tệp {path.relative_to(ROOT)} (đặc tả mục 11)")
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------- bảng câu (L1)

def test_reference_lines_of_this_test_are_really_in_the_review_file():
    text = CAU.read_text(encoding="utf-8")
    missing = [k for k, v in APPROVED_LINES.items() if v not in text]
    assert not missing, missing


def test_copy_table_has_status_and_source():
    c = _mod("db.market.copy")
    assert c.STATUS in ("cho_duyet", "da_duyet")
    assert (ROOT / c.SOURCE).resolve() == CAU.resolve()


def test_every_reference_key_exists_with_the_same_sentence_skeleton():
    table = _mod("db.market.copy").MARKET_TEXT
    assert APPROVED_LINES
    bad = {k: (table.get(k), v) for k, v in APPROVED_LINES.items()
           if table.get(k) is None or _skeleton(table[k]) != _skeleton(v)}
    assert not bad, bad


def test_new_unapproved_sentences_exist_for_window_and_compute_time():
    table = _mod("db.market.copy").MARKET_TEXT
    for k in ("mk2.sure.budget", "mk2.sure.week", "mk2.day.computed", "mk2.lk.foot"):
        assert table.get(k), k
    assert "11/10" not in table["mk2.sure.budget"]          # cửa sổ 90 ngày (Khanh 11/12), không còn «từ 11/10»
    assert "11/10" not in table["mk2.lk.foot"]


def test_vietnamese_number_format():
    c = _mod("db.market.copy")
    assert (c.fmt_m(8.5), c.fmt_m(20.0), c.fmt_m(11.2)) == ("8,5", "20", "11,2")
    assert (c.fmt_n(15545), c.fmt_n(411), c.fmt_n(1358)) == ("15.545", "411", "1.358")
    assert (c.fmt_pct1(5.8), c.fmt_pct1(6.0)) == ("5,8", "6,0")
    # Khanh 11/12 (doi lan 2): mot so le moi cho.
    assert (c.fmt_pct1(57.0), c.fmt_pct1(10.5), c.fmt_pct1(71.24), c.fmt_pct1(9.96)) == ("57,0", "10,5", "71,2", "10,0")


def test_generated_js_copy_matches_the_single_table():
    c = _mod("db.market.copy")
    assert _read(V3 / "market-copy.js") == c.render_js()


# ---------------------------------------------------------------- màn v3 (L5)

NEW_UI = ("pages-market.js", "market3.css", "market-copy.js")


def test_new_ui_files_have_no_hex_colour():
    for name in NEW_UI:
        hits = HEX.findall(_read(V3 / name))
        assert not hits, (name, hits[:5])


def test_screen_file_does_not_touch_fetch_telegram_or_location():
    src = _read(V3 / "pages-market.js")
    for bad in ("fetch(", "window.Telegram", "location.", "XMLHttpRequest"):
        assert bad not in src, bad
    assert "API.market(" in src and "API.marketLookup(" in src


def test_screen_registers_three_paths_and_four_states():
    src = _read(V3 / "pages-market.js")
    for path in ("'/market'", "'/market/thitruong'", "'/market/solieu'"):
        assert path in src, path
    assert "UI.load(" in src                     # đang tải / lỗi / 401 qua lớp tải chung
    assert "chua_ve" in src                      # trạng thái «Số hôm qua chưa về»
    assert "locked_count" in src                 # gói Miễn phí: khoá phần còn lại
    assert "tn-bottom" not in src and "MainButton" not in src   # màn tra cứu: không nút đáy


def test_api_layer_and_router_know_the_market():
    api2 = _read(ROOT / "webapp" / "static" / "v2" / "api2.js")
    assert "'/api/market'" in api2 and "/api/market/lookup" in api2
    router = _read(ROOT / "webapp" / "static" / "v2" / "router.js")
    m = router[router.index("function fromStartParam"):]
    for k, v in (("market", "/market"), ("market_tt", "/market/thitruong"), ("market_sl", "/market/solieu")):
        assert re.search(r"\b%s: '%s'" % (k, re.escape(v)), m), k


def test_market_files_load_only_when_the_screen_opens():
    # LAZYMARKET 11/12 (Khanh: «không làm chậm app»): 3 tệp bản tin không nằm trong lần mở đầu của mini app.
    html = _read(V3 / "index.html")
    for name in ("pages-market.js", "market-copy.js", "market3.css"):
        assert "/static/v3/" + name not in html, name
    server = _read(ROOT / "webapp" / "server.py")
    for rel in ("v3/market3.css", "v3/market-copy.js", "v3/pages-market.js"):
        assert '"%s"' % rel in server[server.index("V3_LAZY_SCRIPTS"):], rel
    hub = _read(V3 / "pages-hub.js")
    for path in ("/market", "/market/thitruong", "/market/solieu"):
        assert "App.route('%s', 'Bản tin thị trường', marketScreen)" % path in hub, path
    for name in ("market3", "market-copy", "pages-market"):
        assert "lazyAsset('%s'" % name in hub, name
    market = _read(V3 / "pages-market.js")
    assert "window.TrueNestMarketScreen = screen" in market and "App.route(" not in market


def test_dashboard_has_the_market_row_two_taps_from_hub():
    hub = _read(V3 / "pages-hub.js")
    dash = hub[hub.index("App.route('/dashboard'"):]
    assert "'/market'" in dash


def test_page_map_lists_market_route_with_two_taps():
    pm = _read(ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md")
    row = next((line for line in pm.splitlines() if "`/market`" in line), None)
    assert row, "bản đồ trang chưa có hàng /market"
    assert "startapp `market`" in row and "2" in row


def test_every_percent_on_screen_uses_the_approved_rounding():
    # Khanh 11/12 (đổi lần 2, nhắn thẳng): một số lẻ mọi chỗ — 71,2% · 57,0% · 5,8%.
    # MARKETVIZ2 13/12: % trên tab Thị trường/Số liệu do máy chủ định dạng (db/market/blocks.py dùng fmt_pct1);
    # màn không còn tự định dạng %.
    src = _read(V3 / "pages-market.js")
    assert "Math.round(r))" not in src and ".toFixed(1).replace('.', ',') + '%'" not in src
    blocks = _read(ROOT / "db" / "market" / "blocks.py")
    assert 'return fmt_pct1(value, lang) + "%"' in blocks
    for name in ("db/market/bulletin.py", "webapp/api_market.py", "db/market/blocks.py"):
        assert not re.search(r"pct=fmt_m\(", _read(ROOT / name)), name
