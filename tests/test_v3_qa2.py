"""UI v3 QA lượt 2 (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-qa2-spec-2026-11-23.md (hợp đồng Q8a-Q8d, Q11a-Q11f, Q18a).
Bản QA nguồn: docs/reviews/v3-qa-2026-11-23.md mục 8 (/deals), 11 (/viewings/new), 18 (/tools).

Khuôn như tests/test_v3_qa1.py (dùng lại fixture world, Telegram giả, JS_LIB): server.py thật (DB tạm, WEBAPP_DEV),
Chromium thật, khung 390x844. API cần dữ liệu cố định trả bằng page.route, trả lời theo phương thức (GET/POST khác nhau).
Ngày giờ tính theo giờ Việt Nam (UTC+7), cùng đồng hồ máy với trình duyệt.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này.
Chạy: python -m pytest tests/test_v3_qa2.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as dt
import json
import re

import pytest

from test_v3_qa1 import BROKER, FAKE_TG, close, ev, world  # noqa: F401  (world = fixture module dùng chung)

VN = dt.timezone(dt.timedelta(hours=7))
WD = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]   # date.weekday(): thứ Hai = 0


def vn_now():
    return dt.datetime.now(VN)


def vn_day(k):
    return (vn_now().date() + dt.timedelta(days=k)).isoformat()


def vn_ts(day_iso, hhmm):
    d = dt.date.fromisoformat(day_iso)
    h, m = map(int, hhmm.split(":"))
    return int(dt.datetime(d.year, d.month, d.day, h, m, tzinfo=VN).timestamp())


SLOTS = ["%02d:%02d" % (h, m) for h in range(8, 21) for m in (0, 30)]   # 08:00 .. 20:30, 26 khung


def open_v3(world, path, mocks=None, wait=".v3-page", scheme="light", settle=500):
    """Mở /v3<path>. mocks: [(regex, {"GET": (status, body), "POST": (status, body)})]; ghi mọi lệnh ghi và mọi URL đã gọi."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))
    posts, urls = [], []

    def handler(by_method):
        def h(route):
            req = route.request
            if req.method != "GET":
                posts.append((req.method, req.url.split("?")[0].split(world.base)[-1], req.post_data))
            ans = by_method.get(req.method)
            if ans is None:
                return route.continue_()
            return route.fulfill(status=ans[0], content_type="application/json", body=json.dumps(ans[1], ensure_ascii=False))
        return h

    for pattern, by_method in (mocks or []):
        ctx.route(re.compile(pattern), handler(by_method))
    page = ctx.new_page()
    page.set_default_timeout(4000)   # chip chưa có thì đỏ nhanh, không chờ 30 s
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.on("request", lambda r: urls.append(r.url))
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0"
              % (world.base, path, "&" if "?" in path else "?", BROKER), wait_until="networkidle")
    if wait:
        page.wait_for_selector(wait, timeout=8000)
    page.wait_for_timeout(settle)
    page._qa = type("QA", (), {})()
    page._qa.ctx, page._qa.errs, page._qa.posts, page._qa.urls = ctx, errs, posts, urls
    return page


# ==================================================================================================== Q8 /deals
NOWS = int(dt.datetime.now(VN).timestamp())


def _deal(i, name, amt, paid=False):
    return {"id": "d%d" % i, "client_name": name, "listing_id": "", "listing_title": "2PN Hoàng Sa", "closed_at": NOWS - i * 86400,
            "commission_vnd": amt, "paid": paid, "fee_paid": paid, "platform_fee_vnd": None, "notes": "",
            "can_edit": not paid, "bill_pending": False}


THREE = [_deal(1, "Khách vãng lai", 3_000_000), _deal(2, "Nguyễn Minh Anh", 7_500_000), _deal(3, "Park Ji-hoon", 4_200_000)]
# Hình y GET /api/deals (webapp/api_clients_deals.list_deals_api): deal chưa trả phí và chưa miễn phí nằm ở "negotiating".
DEALS_HIDDEN = {"month": "2026-11", "month_total": 14_700_000, "fee_paid_vnd": None, "fee_owed_vnd": None,   # gate.fee_is_shown = False
                "closed": [], "negotiating": [dict(d, fee_paid=None) for d in THREE]}
DEALS_ZERO = {"month": "2026-11", "month_total": 14_700_000, "fee_paid_vnd": 0, "fee_owed_vnd": 0,            # ca ảnh qa-06: khách riêng, phí 0
              "closed": [], "negotiating": THREE}
DEALS_OWED = {"month": "2026-11", "month_total": 22_000_000, "fee_paid_vnd": 4_200_000, "fee_owed_vnd": 2_400_000,
              "closed": [_deal(1, "Chị Lan", 14_000_000, paid=True)], "negotiating": [_deal(2, "Anh Minh", 8_000_000)]}

JS_DEALS = r"""
const tiles = [...document.querySelectorAll('.v3-page .v3-tile')].filter(vis).map(t => ({
  label: (t.querySelector('.v3-tile__h') || t).textContent.replace(/\s+/g, ' ').trim(),
  value: (t.querySelector('.v3-tile__n') || {textContent: ''}).textContent.replace(/\s+/g, ' ').trim(),
  hint: (t.querySelector('.v3-tile__s') || {textContent: ''}).textContent.replace(/\s+/g, ' ').trim()}));
const secs = [...document.querySelectorAll('.v3-page .tn-sec')].filter(vis).map(s => ({
  title: (s.querySelector('span') || s).textContent.trim(), n: (s.querySelector('.tn-sec__n') || {textContent: ''}).textContent.trim()}));
return {tiles: tiles, secs: secs, text: document.querySelector('.v3-page').innerText};
"""


def deals_page(world, data):
    page = open_v3(world, "/deals", mocks=[(r"/api/deals(\?|$)", {"GET": (200, data)})], wait=".v3-page [data-list] .v3-tile")
    try:
        return ev(page, JS_DEALS)
    finally:
        close(page)


def _done_counts(tiles):
    return [int(n) for t in tiles for n in re.findall(r"(\d+) đã chốt", t["hint"])]


def test_q8a_fee_hidden_tiles_say_hidden_no_owed_list(world):
    res = deals_page(world, DEALS_HIDDEN)
    fee = [t for t in res["tiles"] if t["label"].startswith("Phí giới thiệu")]
    assert any(t["label"] == "Phí giới thiệu còn nợ" for t in fee), "chế độ ẩn phí vẫn có ô 'Phí giới thiệu còn nợ' ghi 'được miễn': %s" % res["tiles"]
    assert all(t["value"] == "được miễn" for t in fee), "ô phí sàn khi ẩn phải ghi 'được miễn', không '0 đ': %s" % fee
    assert not [s for s in res["secs"] if s["title"] == "Còn nợ phí giới thiệu"], "ẩn phí thì không có danh sách 'Còn nợ phí giới thiệu': %s" % res["secs"]
    assert "Chờ phí" not in res["text"] and "Đã trả phí" not in res["text"], "ẩn phí thì dòng deal không mang nhãn phí"


def test_q8b_zero_fee_no_owed_list_and_hint(world):
    """Ca ảnh qa-06: phí hiện nhưng cả 3 deal phí 0 (khách riêng) -> không ai nợ phí."""
    res = deals_page(world, DEALS_ZERO)
    owed = [t for t in res["tiles"] if t["label"] == "Phí giới thiệu còn nợ"]
    assert owed and not re.search(r"\b[1-9]\d* deal", owed[0]["hint"]), "nợ 0 đ thì dòng phụ không được ghi 'N deal' nợ: %s" % owed
    assert not [s for s in res["secs"] if s["title"] == "Còn nợ phí giới thiệu"], "không deal nào nợ thì không có 'Còn nợ phí giới thiệu': %s" % res["secs"]
    assert "Chờ phí" not in res["text"], "deal phí 0 không mang nhãn 'Chờ phí'"
    assert {"title": "Đã chốt", "n": "3"} in res["secs"], "cả 3 deal nằm dưới 'Đã chốt 3': %s" % res["secs"]


@pytest.mark.parametrize("data", [DEALS_HIDDEN, DEALS_ZERO, DEALS_OWED], ids=["hidden", "zero", "owed"])
def test_q8c_deal_tile_done_count_matches_all_deals(world, data):
    res = deals_page(world, data)
    total = len(data["closed"]) + len(data["negotiating"])
    deal = [t for t in res["tiles"] if t["label"] == "Giao dịch"]  # 27/11: chữ Việt thay "Deal" (Khanh duyệt V3FIX vòng 2)
    assert deal and deal[0]["value"] == str(total), res["tiles"]
    bad = [n for n in _done_counts(deal) if n != total]
    assert not bad, "mọi deal trong /deals đều đã có ngày chốt; '%s' sai (tổng %d)" % (deal[0]["hint"], total)


def test_q8d_owed_list_kept_when_fee_really_owed(world):
    """Chốt giữ: phí hiện và còn nợ > 0 thì vẫn có danh sách 'Còn nợ phí giới thiệu' và nhãn 'Chờ phí'."""
    res = deals_page(world, DEALS_OWED)
    assert {"title": "Còn nợ phí giới thiệu", "n": "1"} in res["secs"], res["secs"]
    assert "Chờ phí" in res["text"]
    owed = [t for t in res["tiles"] if t["label"] == "Phí giới thiệu còn nợ"]
    assert owed and owed[0]["value"] != "được miễn"


# ==================================================================================================== Q11 /viewings/new
JS_PICKER = r"""
const days = [...document.querySelectorAll('[data-row="date"] [data-day]')].filter(vis).map(b => ({day: b.getAttribute('data-day'),
  text: b.textContent.replace(/\s+/g, ' ').trim(), on: b.getAttribute('aria-pressed') === 'true', chip: b.classList.contains('v3-chip'),
  bg: getComputedStyle(b).backgroundColor}));
const slots = [...document.querySelectorAll('[data-row="time"] [data-slot]')].filter(vis).map(b => ({t: b.getAttribute('data-slot'),
  text: b.textContent.replace(/\s+/g, ' ').trim(), dis: b.disabled, on: b.getAttribute('aria-pressed') === 'true',
  busy: b.hasAttribute('data-busy'), cls: b.classList.contains('v3-chip') && b.classList.contains('v3-slot'),
  strike: getComputedStyle(b).textDecorationLine.indexOf('line-through') >= 0}));
const inp = n => { const e = document.querySelector('.v3-form input[name="' + n + '"]'); return e ? {type: e.type, value: e.value} : null; };
const visibleTyped = [...document.querySelectorAll('.v3-form input[type="date"], .v3-form input[type="time"]')].filter(vis).length;
return {days: days, slots: slots, date: inp('date'), time: inp('time'), typed: visibleTyped,
  primary: tok('--b-primary').bg, overflow: document.documentElement.scrollWidth,
  alerts: [...document.querySelectorAll('.v3-form [role="alert"]')].filter(vis).map(a => a.textContent.trim())};
"""
FORM_WAIT = ".v3-page.v3-form [data-body] .tn-fr"


def picker(page):
    return ev(page, JS_PICKER)


def viewings_mock(items, status=200):
    body = {"viewings": items, "awaiting_feedback": []} if status == 200 else {"error": "feature_locked", "error_vi": "Cần gói Pro", "feature": "viewings", "required_tier": "pro"}
    return (r"/api/viewings(\?|$)", {"GET": (status, body), "POST": (200, {"id": "v9"})})


def pick_day(page, day):
    if page.locator('[data-row="date"] [data-day="%s"]' % day).count() != 1:
        pytest.fail("không có chip ngày [data-row=\"date\"] [data-day=\"%s\"] (dải 7 ngày chưa dựng)" % day)
    page.locator('[data-row="date"] [data-day="%s"]' % day).click()
    page.wait_for_timeout(250)


# ==================================================================================================== Q18 /tools
def test_q18_tools_has_cross_broker_group_one_row(world):
    """TOOLSREGROUP 23/11: trang /tools bỏ; lối liên môi giới là dòng "Yêu cầu đang tìm" -> /xbroker ở Quản lý khách (/clients)."""
    page = open_v3(world, "/clients", wait=".v3-page [data-go]")
    try:
        res = ev(page, r"""
          const secs = [...document.querySelectorAll('.v3-page .tn-sec')].filter(vis);
          const sec = secs.find(s => s.textContent.trim() === 'Liên môi giới');
          let grp = sec ? sec.nextElementSibling : null;
          const rows = grp ? [...grp.querySelectorAll('[data-go]')].filter(vis).map(r => ({go: r.getAttribute('data-go'), text: r.textContent.replace(/\s+/g, ' ').trim()})) : null;
          return {sec: !!sec, rows: rows, all: [...document.querySelectorAll('.v3-page [data-go]')].map(r => r.getAttribute('data-go')),
            text: document.querySelector('.v3-page').innerText};""")
        assert res["all"].count("/xbroker") == 1, "đúng một dòng -> /xbroker: %s" % res["all"]
        assert "Yêu cầu đang tìm" in res["text"], res["text"][:300]
        assert "Kho căn chung" not in res["text"] and "Danh mục cho thuê chung" not in res["text"] and not [g for g in res["all"] if g.startswith("/kho")], "không có dòng Kho căn chung"
        for g in ("/tools/templates", "/deals"):
            assert g in res["all"], "giữ dòng cũ %s" % g
    finally:
        close(page)
