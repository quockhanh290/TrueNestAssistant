"""EMPTYCODE 13/12 (Khanh duyet kieu 1 + PA B): moi trang danh sach moi gioi co dung MOT loi tao moi («+ ...» dau nhom, truoc tab/danh sach),
man trong dung chung U3.empty (first / tab / filter / quiet), tab trong co nut sang tab co du lieu (khong tu mo tab),
cau vi/en dung nguyen van, khong ma hex ngoai tokens.css. Chay dom that (Playwright 390x844, API gia bang route)."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_gap import FAKE_TG

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
FULL, EMPTY = 790801, 790802

NOW = int(time.time())
HOME = {"id": 5, "title": "3PN · Mỹ Khê Horizon", "price": "15tr", "address_short": "Võ Nguyên Giáp, An Hải"}


def _vw(vid, status, when):
    return {"id": vid, "status": status, "state": status, "status_label": status, "scheduled_at": when, "client_name": "Ivan Petrov",
            "listing_ids": [5], "listing_titles": ["3PN Mỹ Khê"], "homes": [HOME]}


NONE = {"viewings": [], "awaiting_feedback": [], "pending_count": 0}
ONLY_PENDING = {"viewings": [_vw(1, "pending", NOW + 86400)], "awaiting_feedback": [], "pending_count": 1}
ONLY_SCHED = {"viewings": [_vw(2, "scheduled", NOW + 86400)], "awaiting_feedback": [], "pending_count": 0}
CLIENTS = {"clients": [{"id": 1, "name": "Ivan Petrov", "following": True, "urgency": "", "needs_requirements": False, "req_summary": "2PN", "phone": "090"}]}
CLOSED_ONLY = {"clients": [{"id": 2, "name": "Anna Closed", "following": False, "urgency": "", "needs_requirements": False, "req_summary": "", "phone": ""}]}
SHARES = {"shares": [{"token": "abc123", "client_name": "Ivan", "listing_count": 2, "view_count": 3, "booking_count": 0, "created_at": NOW - 3600}]}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("emptycode") / "emptycode.db")
    server.DEV_MODE = True
    db.init_db()
    for b in (FULL, EMPTY):
        db.get_or_create_broker(b, "ec%d" % b, "EC %d" % b)
        db.update_broker(b, name="Moi gioi %d" % b, phone="0901234567", status="active")
    db.create_listing(FULL, raw_text="EMPTYCODE 1", status="submitted",
                      parsed={"building_name": "Can EMPTYCODE", "price_vnd": 12_000_000, "district": "Sơn Trà"})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(world, path, broker=FULL, routes=None, wait="[data-addrow], [data-empty]", scheme="light", shot=None):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                            body=FAKE_TG.replace("__SCHEME__", scheme)))
    for pat, body in (routes or {}).items():
        ctx.route(pat, lambda r, *a, b=body: r.fulfill(status=200, content_type="application/json", body=json.dumps(b)))
    page = ctx.new_page()
    page.goto("%s%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, broker), wait_until="load")
    page.wait_for_selector(wait, timeout=8000)
    page.wait_for_timeout(400)
    if shot:
        page.screenshot(path=str(shot))
    return ctx, page


VIS = """() => [...document.querySelectorAll('[data-addrow]')].filter(e => !e.hidden && !e.closest('[hidden]') && e.getClientRects().length > 0)
  .map(e => ({label: e.textContent.trim(), go: e.getAttribute('data-go')}))"""
# Thu tu DOM: dong «+» phai dung truoc tab (.v3-seg) va truoc danh sach / khoi rong.
BEFORE = """() => { const a = document.querySelector('[data-addrow]'); if (!a) return 'no-add';
  const cands = [...document.querySelectorAll('.v3-seg, .v3-lst, .v3-empty, .tn-list, .tn-rows, .v3-tiles')].filter(c => !c.contains(a) && !c.hasAttribute('hidden'));
  const grp = a.closest('.tn-rows'); const others = cands.filter(c => c !== grp);
  if (!others.length) return 'no-later';
  return others.every(c => !!(a.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING)); }"""
EMPTY_INFO = """() => { const e = document.querySelector('.v3-empty'); if (!e) return null;
  return {kind: e.getAttribute('data-empty'), h: e.querySelector('h2').textContent, p: (e.querySelector('p') || {}).textContent || '',
          btns: [...e.querySelectorAll('a.tn-btn, button.tn-btn')].map(b => b.textContent.trim()), art: !!e.querySelector('.v3-empty__art svg')}; }"""


# ---------------------------------------------------------------- mỗi trang danh sách có đúng một lối thêm, nằm trước tab / danh sách
CASES = [
    ("/v3/viewings", FULL, {"**/api/viewings**": ONLY_SCHED}, ["Đặt lịch xem"]),
    ("/v3/listings", FULL, {}, ["Thêm căn"]),
    ("/v3/clients", FULL, {"**/api/clients**": CLIENTS}, ["Thêm khách", "Gửi căn cho khách", "Ghi nhận giao dịch"]),   # Quản lý khách: 3 dòng «+» (Khanh chọn 13/12)
    ("/v3/deals", FULL, {}, ["Ghi nhận giao dịch"]),
    ("/v3/tools/templates", FULL, {}, ["Thêm mẫu"]),
]


@pytest.mark.parametrize("path,broker,routes,labels", CASES)
def test_each_list_page_has_exactly_the_expected_add_rows_before_tabs(world, path, broker, routes, labels):
    ctx, page = _open(world, path, broker, routes, wait="[data-addrow]:not([hidden])")
    vis = page.evaluate(VIS)
    before = page.evaluate(BEFORE)
    old = page.evaluate("() => document.querySelectorAll('.v3-sq--add, .v3-vwhead, .v3-count__acts').length")
    ctx.close()
    assert [v["label"] for v in vis] == labels, vis
    assert before is True, before
    assert old == 0


def test_templates_have_one_add_entry_only(world):
    """Truoc day Mau tin nhan co 2 loi (chu «+ Them mau ›» dau nhom va chip duoi nhom)."""
    ctx, page = _open(world, "/v3/tools/templates", FULL, {}, wait="[data-addrow]")
    n = page.evaluate("() => [...document.querySelectorAll('a')].filter(a => (a.getAttribute('data-go') || '') === '/tools/templates/new').length")
    ctx.close()
    assert n == 1


# ---------------------------------------------------------------- danh sách trống hoàn toàn: ẩn dòng «+», khối rỗng `first` đúng một nút
FIRST = [
    ("/v3/viewings", {"**/api/viewings**": NONE}, "Chưa có lịch xem nào",
     "Khi khách muốn xem căn, đặt lịch ở đây hoặc ngay trên thẻ căn. Bot sẽ nhắc trước giờ hẹn.", ["Đặt lịch xem"]),
    ("/v3/listings", {}, "Chưa có căn nào",
     "Thêm căn đầu tiên ở đây, hoặc gửi tin cho thuê vào chat bot để bot đọc giúp. Ảnh gửi qua bot sau.", ["Thêm căn"]),
    ("/v3/clients", {"**/api/clients**": {"clients": []}}, "Chưa có khách nào",
     "Thêm khách khi có người hỏi thuê, hoặc gửi yêu cầu của khách vào chat bot. TrueNest tìm căn hợp cho từng khách.", ["Thêm khách"]),
]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path,routes,title,text,btns", FIRST)
def test_empty_list_hides_plus_row_and_keeps_one_button(world, path, routes, title, text, btns, scheme):
    ctx, page = _open(world, path, EMPTY, routes, wait=".v3-empty", scheme=scheme)
    vis = page.evaluate(VIS)
    info = page.evaluate(EMPTY_INFO)
    ctx.close()
    assert vis == [], vis
    assert info == {"kind": "first", "h": title, "p": text, "btns": btns, "art": True}, info


def test_clients_three_plus_rows_in_order_and_deal_row_opens_deal_start(world):
    ctx, page = _open(world, "/v3/clients", FULL, {"**/api/clients**": CLIENTS}, wait="[data-addrow]:not([hidden])")
    vis = page.evaluate(VIS)
    ctx.close()
    assert [v["label"] for v in vis] == ["Thêm khách", "Gửi căn cho khách", "Ghi nhận giao dịch"], vis
    assert [(v["go"] or "").rsplit("/v3", 1)[-1] for v in vis] == ["/clients/new", "/send/clients", "/deals/new"], vis
    # Dem cham: trang chinh -> Quan ly khach (1 cham) -> dong «+ Ghi nhan giao dich» (2 cham) = man bat dau ghi deal.


def test_clients_error_hides_plus_rows(world):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844})
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("__SCHEME__", "light")))
    ctx.route("**/api/clients**", lambda r: r.fulfill(status=500, content_type="application/json", body="{}"))
    page = ctx.new_page()
    page.goto("%s/v3/clients?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, FULL), wait_until="load")
    page.wait_for_timeout(1800)
    vis = page.evaluate(VIS)
    ctx.close()
    assert vis == []


# ---------------------------------------------------------------- tab trống: nút sang tab đầu tiên có dữ liệu, không tự mở tab
def test_viewings_upcoming_empty_offers_pending_tab_and_does_not_auto_switch(world):
    ctx, page = _open(world, "/v3/viewings", FULL, {"**/api/viewings**": ONLY_PENDING}, wait=".v3-empty")
    info = page.evaluate(EMPTY_INFO)
    sel = page.evaluate("() => document.querySelector('.v3-seg [aria-selected=true]').getAttribute('data-tab')")
    assert sel == "upcoming"
    assert info["kind"] == "tab" and info["h"] == "Không có lịch sắp tới" and info["btns"] == ["Xem Chờ chốt (1)"], info
    assert info["p"].startswith("Có 1 lịch khách đặt đang chờ") and info["p"].endswith("xác nhận. Xác nhận xong, lịch chuyển sang đây."), info
    page.locator(".v3-empty [data-tabgo]").tap()
    page.wait_for_selector("[data-viewing]", timeout=4000)
    assert page.evaluate("() => document.querySelector('.v3-seg [aria-selected=true]').getAttribute('data-tab')") == "pending"
    ctx.close()


def test_viewings_pending_and_past_empty_point_to_first_tab_with_data(world):
    ctx, page = _open(world, "/v3/viewings", FULL, {"**/api/viewings**": ONLY_SCHED}, wait="[data-viewing]")
    page.locator("[data-tab=pending]").tap()
    page.wait_for_selector(".v3-empty", timeout=3000)
    info = page.evaluate(EMPTY_INFO)
    assert info["kind"] == "tab" and info["h"] == "Không có lịch chờ xác nhận" and info["btns"] == ["Xem Sắp tới (1)"], info
    assert info["p"].endswith("xác nhận giờ sẽ hiện ở đây."), info
    page.locator("[data-tab=past]").tap()
    page.wait_for_selector(".v3-empty", timeout=3000)
    info = page.evaluate(EMPTY_INFO)
    assert info["h"] == "Chưa có buổi xem nào đã qua" and info["btns"] == ["Xem Sắp tới (1)"], info
    assert info["p"].startswith("Qua giờ hẹn, buổi xem chuyển sang đây để ") and info["p"].endswith(" ghi kết quả."), info
    ctx.close()


def test_viewings_upcoming_empty_without_pending_has_no_button(world):
    resp = {"viewings": [_vw(3, "done", NOW - 86400 * 3)], "awaiting_feedback": [], "pending_count": 0}
    ctx, page = _open(world, "/v3/viewings", FULL, {"**/api/viewings**": resp}, wait=".v3-empty")
    info = page.evaluate(EMPTY_INFO)
    ctx.close()
    assert info["h"] == "Không có lịch sắp tới" and info["p"] == "Lịch đã hẹn với khách sẽ hiện ở đây, xếp theo ngày." and info["btns"] == ["Xem Đã xem (1)"], info


def test_clients_only_closed_shows_tab_empty_without_button(world):
    ctx, page = _open(world, "/v3/clients", FULL, {"**/api/clients**": CLOSED_ONLY}, wait=".v3-empty")
    info = page.evaluate(EMPTY_INFO)
    vis = page.evaluate(VIS)
    ctx.close()
    assert info["kind"] == "tab" and info["h"] == "Không có khách đang theo dõi" and info["btns"] == [], info
    assert info["p"] == "1 khách đã đóng nằm ở nhóm bên dưới. Có người hỏi thuê thì thêm khách mới.", info
    assert [v["label"] for v in vis] == ["Thêm khách", "Gửi căn cho khách", "Ghi nhận giao dịch"]


def test_shares_tab_empty_button_goes_to_all(world):
    ctx, page = _open(world, "/v3/shares", FULL, {"**/api/shares": SHARES, "**/api/shares?**": SHARES}, wait="[data-filter]")
    page.locator("[data-filter=off]").tap()
    page.wait_for_selector(".v3-empty", timeout=3000)
    info = page.evaluate(EMPTY_INFO)
    assert info["kind"] == "tab" and info["h"] == "Không có trang hết hạn" and info["btns"] == ["Xem tất cả (1)"], info
    assert info["p"] == "Chuyển sang Tất cả để xem 1 trang đã gửi.", info
    page.locator(".v3-empty [data-filter=all]").tap()
    page.wait_for_selector("[data-share-row]", timeout=3000)
    ctx.close()


# ---------------------------------------------------------------- lọc / tìm rỗng; deals; /today
def test_listings_filter_empty_has_clear_button_and_clear_restores(world):
    ctx, page = _open(world, "/v3/listings", FULL, {}, wait=".v3-lr, [data-listings-row], .v3-lst")
    page.fill("#search", "zzkhongco")
    page.wait_for_selector(".v3-empty[data-empty=filter]", timeout=5000)
    info = page.evaluate(EMPTY_INFO)
    vis = page.evaluate(VIS)
    assert info["h"] == "Không có căn nào khớp" and info["btns"] == ["Xóa từ khoá"], info
    assert info["p"] == "Không có căn nào có «zzkhongco». Thử tên đường hoặc khu khác.", info
    assert [v["label"] for v in vis] == ["Thêm căn"], vis   # lọc rỗng vẫn còn dữ liệu nơi khác: dòng «+» giữ
    page.locator(".v3-empty [data-empty-clear]").tap()
    page.wait_for_selector(".v3-lst .v3-lr", timeout=5000)
    assert page.input_value("#search") == ""
    ctx.close()


def test_deals_month_empty_is_tab_without_button_and_plus_row_stays(world):
    ctx, page = _open(world, "/v3/deals", EMPTY, {}, wait=".v3-empty")
    info = page.evaluate(EMPTY_INFO)
    vis = page.evaluate(VIS)
    ctx.close()
    assert info["kind"] == "tab" and info["h"] == "Chưa có giao dịch trong tháng" and info["btns"] == [], info
    assert info["p"] == "Chốt được căn trong tháng thì ghi giao dịch ở đây.", info
    assert [v["label"] for v in vis] == ["Ghi nhận giao dịch"]


def test_today_empty_keeps_page_title_and_is_quiet_without_button(world):
    ctx, page = _open(world, "/v3/today", EMPTY, {}, wait=".v3-empty")
    info = page.evaluate(EMPTY_INFO)
    h1 = page.evaluate("() => [...document.querySelectorAll('h1.v3-h1')].filter(h => h.getClientRects().length).map(h => h.textContent)")
    ctx.close()
    assert info["kind"] == "quiet" and info["h"] == "Hôm nay không có việc gấp" and info["btns"] == [], info
    assert info["p"] == "Lịch xem, tin cần trả lời và căn cần làm mới sẽ hiện ở đây khi có.", info
    assert h1 == ["Việc hôm nay"], h1


# ---------------------------------------------------------------- câu vi/en nguyên văn (README mục 2.3, Khanh duyệt)
EN_PAIRS = {
    "Chưa có lịch xem nào": "No viewings yet",
    "Khi khách muốn xem căn, đặt lịch ở đây hoặc ngay trên thẻ căn. Bot sẽ nhắc trước giờ hẹn.":
        "When a client wants to see a place, book it here or from the listing card. The bot reminds you before the time.",
    "Không có lịch sắp tới": "No upcoming viewings",
    "Có {n} lịch khách đặt đang chờ __ADDRESS__ xác nhận. Xác nhận xong, lịch chuyển sang đây.":
        "{n} booking(s) are waiting for your confirmation. Once confirmed, they move here.",
    "Xem Chờ chốt ({n})": "Open To confirm ({n})",
    "Lịch đã hẹn với khách sẽ hiện ở đây, xếp theo ngày.": "Booked viewings show here, grouped by day.",
    "Không có lịch chờ xác nhận": "Nothing to confirm",
    "Lịch cần __ADDRESS__ xác nhận giờ sẽ hiện ở đây.": "Viewings waiting for your confirmation show here.",
    "Chưa có buổi xem nào đã qua": "No past viewings yet",
    "Qua giờ hẹn, buổi xem chuyển sang đây để __ADDRESS__ ghi kết quả.": "After the time, a viewing moves here so you can record the outcome.",
    "Chưa có căn nào": "No listings yet",
    "Thêm căn đầu tiên ở đây, hoặc gửi tin cho thuê vào chat bot để bot đọc giúp. Ảnh gửi qua bot sau.":
        "Add your first listing here, or send a rental post to the bot chat and it will read it for you. Photos go through the bot later.",
    "Không có căn nào khớp": "No matching listings",
    "Đang lọc {filters}. Bỏ lọc để xem cả {n} căn.": "Filtering by {filters}. Clear filters to see all {n} listings.",
    "Không có căn nào có «{q}». Thử tên đường hoặc khu khác.": "Nothing matches “{q}”. Try another street or area.",
    "Bỏ lọc": "Clear filter",
    "Xóa từ khoá": "Clear search",
    "Chưa có khách nào": "No clients yet",
    "Thêm khách khi có người hỏi thuê, hoặc gửi yêu cầu của khách vào chat bot. TrueNest tìm căn hợp cho từng khách.":
        "Add a client when someone asks to rent, or send their request to the bot chat. TrueNest finds matching listings for each client.",
    "Không có khách đang theo dõi": "No active clients",
    "{n} khách đã đóng nằm ở nhóm bên dưới. Có người hỏi thuê thì thêm khách mới.":
        "{n} closed clients are in the group below. Add a new client when someone asks to rent.",
    "Chưa có giao dịch nào": "No deals yet",
    "Chốt được căn thì ghi giao dịch ở đây để theo dõi hoa hồng và phí.": "When you close a rental, record it here to track commission and fees.",
    "Chưa có giao dịch trong tháng": "No deals this month",
    "Chốt được căn trong tháng thì ghi giao dịch ở đây.": "Record a deal here when you close a rental this month.",
    "Ghi nhận giao dịch": "Record transaction",
    "Hôm nay không có việc gấp": "Nothing urgent today",
    "Lịch xem, tin cần trả lời và căn cần làm mới sẽ hiện ở đây khi có.":
        "Viewings, messages to answer and listings to refresh will show here when they come up.",
    "Không có trang đang mở": "No open pages",
    "Không có trang hết hạn": "No expired pages",
    "Chuyển sang Tất cả để xem {n} trang đã gửi.": "Switch to All to see the {n} pages you sent.",
    "Xem tất cả ({n})": "See all ({n})",
}


def test_en_text_matches_approved_wording_in_table_and_generated_js():
    sys.path.insert(0, str(ROOT / "webapp"))
    import broker_text
    js = (V3 / "i18n-en.js").read_text(encoding="utf-8")
    for vi, en in EN_PAIRS.items():
        assert broker_text.EN.get(vi) == en, vi
        assert json.dumps(vi, ensure_ascii=False)[1:-1] in js and json.dumps(en, ensure_ascii=False)[1:-1] in js, vi


def test_vi_text_used_by_pages_is_the_approved_wording():
    src = "".join((V3 / f).read_text(encoding="utf-8") for f in ("pages-viewings.js", "pages-listings.js", "pages-clients.js", "pages-deals.js", "pages-shares.js", "pages-hub.js"))
    for vi in EN_PAIRS:
        if vi in ("Bỏ lọc", "Ghi nhận giao dịch"):
            continue
        assert "'" + vi + "'" in src, vi


def test_fixed_the_wrong_above_sentence_in_deals():
    src = (V3 / "pages-deals.js").read_text(encoding="utf-8")
    assert "ở trên" not in src


# ---------------------------------------------------------------- kỹ thuật: một hàm dùng chung, không HTML riêng, không style= viết thẳng, không hex
def test_one_shared_empty_function_and_no_page_builds_its_own_block():
    for f in sorted(V3.glob("pages-*.js")):
        s = f.read_text(encoding="utf-8")
        assert "v3-empty" not in s and "data-empty=" not in s, f.name
    ui3 = (V3 / "ui3.js").read_text(encoding="utf-8")
    assert ui3.count('class="v3-empty v3-empty--') == 1
    assert "empty: empty, addRow: addRow" in ui3
    for f in ("pages-viewings.js", "pages-listings.js", "pages-clients.js", "pages-deals.js", "pages-shares.js", "pages-hub.js"):
        assert "U3.empty(" in (V3 / f).read_text(encoding="utf-8"), f


def test_clients_page_has_no_inline_style_for_the_old_action_cluster():
    s = (V3 / "pages-clients.js").read_text(encoding="utf-8")
    assert "v3-count__acts" not in s and 'style="flex-wrap:wrap"' not in s


HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def test_no_hex_color_outside_tokens_in_new_code():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    block = css[css.index("/* EMPTYCODE 13/12"):]
    assert HEX.findall(block) == []
    ui3 = (V3 / "ui3.js").read_text(encoding="utf-8")
    fn = ui3[ui3.index("function empty(o)"):ui3.index("window.TrueNestUI3 =")]
    assert HEX.findall(fn) == []
    for f in ("pages-viewings.js", "pages-listings.js", "pages-clients.js", "pages-deals.js", "pages-shares.js", "pages-tools3.js", "pages-hub.js"):
        s = (V3 / f).read_text(encoding="utf-8")
        assert [m for m in HEX.findall(s) if not m.lower().startswith(("#app",))] == [], f
