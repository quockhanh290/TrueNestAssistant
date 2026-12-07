"""PILOTBUG lượt C: static checks of the v3 mini app files (no browser; the 390px Playwright shots are a later round).

Spec: docs/design/pilotbug-spec-2026-12-06.md «Giao diện v3»; wording: ui/mock-pilotbug-2026-12-06/cau-chu.md mục 1, 2.2, 2.5
(verbatim; parts with {…} are checked only on their fixed words). Repo CLAUDE.md gates: no hex colour outside tokens.css, no
fetch( / window.Telegram / location.search in UI files (all calls through webapp/static/v2/api2.js).
Measured on 8d2ec966: every v3 .js/.css except tokens.css has 0 hex colours and 0 of those three tokens, so the gate is
checked on the whole v3 folder."""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
STATIC = ROOT / "webapp" / "static"
V3 = STATIC / "v3"
INDEX = V3 / "index.html"
API2 = STATIC / "v2" / "api2.js"
PAGE_MAP = ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md"

ROUTES = ["/trial", "/report", "/report/new", "/report/mine", "/report/mine/:id", "/admin/bugs", "/admin/bugs/:id"]
HEX = re.compile(r"(?<![\w&])#[0-9a-fA-F]{3,8}\b")
FORBIDDEN = ("fetch(", "window.Telegram", "location.search")

# Fixed words of the mini app copy (cau-chu 1, 2.2, 2.5). Category names/subs and status names come from
# GET /api/bugs/meta (one source for bot and web), so they are not required in the JS.
COPY = [
    # 1. Việc cần thử
    "Việc cần thử", "Dùng thử", "máy tự tích, cập nhật", "Còn lại", "việc chưa thử", "Cảm ơn bạn!",
    "Bạn không cần đánh dấu: làm xong là máy tự tích. Đã làm mà chưa được tích?",
    "Đợt dùng thử đã kết thúc", "Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.", "Về trang chính",
    "Không tải được việc cần thử",
    # 2.2 Báo lỗi (môi giới)
    "Gửi lỗi gặp phải cho TrueNest", "Gõ /baoloi trong chat bot, hoặc báo ở đây",
    "Chọn loại lỗi. Bước sau ghi chuyện xảy ra và thêm ảnh chụp nếu có.", "Lỗi bạn đã báo", "Loại lỗi",
    "Chuyện gì xảy ra?", "Ví dụ: gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu",
    "Ghi bạn đang làm gì và chỗ nào sai.", "Ảnh chụp màn hình (không bắt buộc, tối đa 3)", "Thêm ảnh",
    "Gửi kèm tự động", "Mã môi giới", "Màn đang mở", "Tin bot gần nhất", "Thao tác gần nhất",
    "thao tác trong 30 phút qua", "Phiên bản", "Gửi báo lỗi", "Gửi lại",
    "Chưa gửi được báo lỗi vì mất kết nối. Nội dung vẫn giữ nguyên, bạn bấm Gửi lại.", "Đã gửi báo lỗi #",
    "TrueNest sẽ xem và nhắn lại qua bot khi sửa xong.", "Xem lỗi đã báo", "Lỗi đã báo", "Bạn chưa báo lỗi nào",
    "Gặp lỗi thì gõ /baoloi trong chat bot, hoặc bấm Báo lỗi ở Trợ giúp.", "từ chat bot", "từ mini app",
    "TrueNest trả lời", "Vẫn còn lỗi? Báo lại", "Không tải được lỗi đã báo",
    # 2.5 Quản trị
    "Báo lỗi môi giới", "Tất cả", "Không có báo lỗi mới",
    "Môi giới gửi báo lỗi bằng /baoloi hoặc từ mini app; bot ops nhắn bạn ngay khi có.",
    "Môi giới báo lỗi", "Môi giới này chưa báo lỗi nào.", "Phản hồi", "Chưa trả lời", "Chưa hỏi câu nào.",
    "Xem môi giới", "Máy tự kèm", "Ghi chú gửi môi giới (không bắt buộc)",
    "Lưu «Đã sửa» hoặc «Không phải lỗi» thì bot nhắn môi giới, kèm ghi chú nếu có.", "Lưu trạng thái",
]


def _read(p):
    return p.read_text(encoding="utf-8")


def _unescape(text):
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), text)


def v3_js():
    return {p.name: _read(p) for p in sorted(V3.glob("*.js"))}


def all_js():
    out = {("v3/" + k): v for k, v in v3_js().items()}
    out.update({"v2/" + p.name: _read(p) for p in sorted((STATIC / "v2").glob("*.js"))})
    return out


def route_files(route):
    pat = re.compile(r"App\.route\(\s*['\"]%s['\"]" % re.escape(route))
    return [name for name, text in v3_js().items() if pat.search(text)]


def loaded_scripts():
    return re.findall(r'src="/static/(v[23]/[\w.-]+\.js)"', _read(INDEX))


@pytest.mark.parametrize("route", ROUTES)
def test_route_is_registered(route):
    assert route_files(route), f"chưa có App.route('{route}', …) trong webapp/static/v3"


def test_route_files_are_loaded_by_index():
    loaded = set(loaded_scripts())
    for route in ROUTES:
        files = route_files(route)
        assert files, f"chưa có App.route('{route}', …)"
        for name in files:
            assert "v3/" + name in loaded, f"{name} chưa được nạp trong v3/index.html"


@pytest.mark.parametrize("code,route", [("viecthu", "/trial"), ("baoloi", "/report")])
def test_startapp_codes_open_the_screens(code, route):
    pat = re.compile(r"['\"]?\b%s\b['\"]?\s*:\s*['\"]%s['\"]" % (code, re.escape(route)))
    hits = [n for n, t in all_js().items() if pat.search(t)]
    assert hits, f"startapp «{code}» chưa trỏ tới {route} (bảng fromStartParam)"


def test_no_hex_colour_in_v3_outside_tokens():
    bad = {}
    for p in sorted(V3.glob("*")):
        if p.suffix in (".js", ".css") and p.name != "tokens.css":
            found = HEX.findall(_read(p))
            if found:
                bad[p.name] = found[:5]
    assert not bad, bad


def test_v3_ui_files_do_not_call_fetch_or_read_telegram_or_location():
    bad = {n: [t for t in FORBIDDEN if t in text] for n, text in v3_js().items()}
    bad = {n: v for n, v in bad.items() if v}
    assert not bad, bad


def test_api_calls_go_through_api2():
    text = _read(API2)
    for path in ("/api/pilot/me", "/api/bugs", "/api/bugs/meta", "/api/bugs/mine", "/api/admin/bugs"):
        assert path in text, f"api2.js chưa có {path}"


@pytest.mark.skip(reason="HOTRO 07/12: màn Báo lỗi (/report*, /admin/bugs*) gộp vào Phiếu hỗ trợ (pages-support.js), câu chữ theo hotro-dac-ta.md mục 5; kiểm ở tests/test_hotro_web_07_12.py + ảnh ui/hotro-code-2026-12-07")
@pytest.mark.parametrize("phrase", COPY)
def test_mini_app_copy_is_verbatim(phrase):
    text = _unescape("\n".join(v3_js().values()))
    assert phrase in text, f"thiếu câu «{phrase}» trong webapp/static/v3/*.js"


def test_trial_and_admin_pilot_share_one_row_builder():
    """Spec: dựng dòng việc + ô số liệu + khung xương tách thành MỘT tệp dùng chung (ví dụ pilot-rows3.js)."""
    trial = route_files("/trial")
    admin = route_files("/admin/pilot/:id")
    assert trial and admin, (trial, admin)
    users = set(trial) | set(admin)
    js = v3_js()
    order = loaded_scripts()
    shared = []
    for name, text in js.items():
        if name in users:
            continue
        exported = set(re.findall(r"\bwindow\.(\w+)\s*=", text)) | set(re.findall(r"\broot\.(\w+)\s*=", text))
        exported -= {"TrueNestApp", "TrueNestAPI", "TrueNestUI", "TrueNestUI3"}
        for g in exported:
            if all(re.search(r"\b%s\b" % re.escape(g), js[u]) for u in users):
                shared.append((name, g))
    assert shared, "chưa có tệp dùng chung mà cả /trial và /admin/pilot/:id cùng gọi"
    name, _ = shared[0]
    pos = {s: i for i, s in enumerate(order)}
    assert all(pos.get("v3/" + name, 10 ** 6) < pos.get("v3/" + u, -1) for u in users), \
        f"{name} phải được nạp trước {users}"


@pytest.mark.skip(reason="HOTRO 07/12: màn Báo lỗi (/report*, /admin/bugs*) gộp vào Phiếu hỗ trợ (pages-support.js), câu chữ theo hotro-dac-ta.md mục 5; kiểm ở tests/test_hotro_web_07_12.py + ảnh ui/hotro-code-2026-12-07")
def test_page_map_lists_the_new_routes():
    text = _read(PAGE_MAP)
    for route in ("/trial", "/report", "/report/mine", "/admin/bugs"):
        assert route in text, f"bản đồ trang chưa có {route}"
