"""ACCEPTANCE (gate viết, Codex không sửa; R21). V3REST 25/11: 7 chỗ lệch trên ảnh 390px của 7 route môi giới v3
chưa có mẫu, Khanh chọn "Sửa hết 7 chỗ" (điều phối chuyển lời 25/11). Ảnh gốc: ui/mock-v3-broker-rest-2026-11-25/.

Đo bằng Chromium thật ở 390x844 (sáng), máy chủ HTTP thật + SQLite tạm + dữ liệu bịa (không DB thật, không tên/số thật).
Khách + căn gieo vào DB tạm nên JSON do API thật trả; riêng Cần xem trả dữ liệu giả theo khuôn máy chủ (như tests/test_v3_n2.py).

  F1  /clients               chỉ một tiêu đề "Khách" cỡ lớn; dòng khách đầu tiên bắt đầu ở nửa trên màn (top < 422px)
  F2  /clients/:id           khối "Đăng tìm liên môi giới": nút và câu ghi chú nằm gọn trong thẻ (có lề trong)
  F3  /clients/:id/matches   hàng 1 tên căn = loại nhà + số PN trước, đường sau, phần "loại + PN" không bị cắt;
                             không có nhãn "Hợp 0"; nhóm "Tất cả căn còn trống" không có nhãn Hợp
  F4  /listings/:id/clients  đầu màn (khung đầu, top < 320px) ghi rõ căn đang xem (đường + số PN), chạm mở chi tiết căn
  F5  /send/clients          đầu màn ghi các căn sẽ gửi; mỗi dòng khách có hàng nhu cầu; mọi khách chọn được nằm trọn khung đầu
  F6  /canxem                số đếm của nhóm dính vào tiêu đề nhóm (cách chữ tiêu đề ≤ 12px, cùng dòng)
  F7  /canxem/:kind/:id      nhãn loại không dùng màu "còn trống" (tn-s-open) ở cả sáng và tối

Giữ nguyên: lối tắt ≤ 2 chạm của /clients (Deal, Mẫu tin nhắn, Yêu cầu đang tìm, Thêm khách); bốn trạng thái của 7 màn
vẫn do tests/test_v3_n2.py, tests/test_v3_n3.py kiểm (phải xanh như main).
Chạy: python -m pytest tests/acceptance/v3rest/test_v3rest_fix.py -q -p no:cacheprovider
"""
import json
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

pw_api = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[3]
BROKER = 790426
NOW = int(time.time())

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

# Căn bịa: (khoá, chữ tin, parsed). l1..l4 hợp khách c1 (2PN Sơn Trà 8-12tr căn hộ); l5, l6 không hợp.
LISTINGS = [
    ("l1", "2PN Hồ Xuân Hương 10.5tr", {"price_vnd": 10_500_000, "bedrooms": 2, "bathrooms": 2, "district": "Sơn Trà",
                                         "street": "Hồ Xuân Hương", "property_type": "apartment", "area_m2": 72}),
    ("l2", "2PN Võ Nguyên Giáp 11.8tr", {"price_vnd": 11_800_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà",
                                          "street": "Võ Nguyên Giáp", "property_type": "apartment", "area_m2": 68}),
    ("l3", "2PN Ngô Quyền 9.5tr", {"price_vnd": 9_500_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà",
                                    "street": "Ngô Quyền", "property_type": "apartment", "area_m2": 60}),
    ("l4", "2PN Phạm Văn Đồng 12tr", {"price_vnd": 12_000_000, "bedrooms": 2, "bathrooms": 2, "district": "Sơn Trà",
                                       "street": "Phạm Văn Đồng", "property_type": "apartment", "area_m2": 80}),
    ("l5", "Studio Nguyễn Văn Linh 7tr", {"price_vnd": 7_000_000, "bedrooms": 1, "bathrooms": 1, "district": "Hải Châu",
                                           "street": "Nguyễn Văn Linh", "property_type": "studio", "area_m2": 35}),
    ("l6", "3PN Mỹ Khê hồ bơi 24tr", {"price_vnd": 24_000_000, "bedrooms": 3, "bathrooms": 3, "district": "Sơn Trà",
                                       "street": "Võ Văn Kiệt", "property_type": "villa", "area_m2": 160}),
]
PTYPE_VI = {"apartment": "Căn hộ", "studio": "Studio", "house": "Nhà phố", "villa": "Biệt thự"}  # pages-matches.js:24
CLIENT_SEED = [  # (khoá, tên bịa, số bịa, mức gấp, trạng thái, yêu cầu, ghi chú)
    ("c1", "Nguyễn Thị Lan", "0905111222", "urgent", "new",
     {"min_price": 8_000_000, "max_price": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment",
      "move_in_date": "2026-12-01", "lease_months": 12}, "Khách thích tầng cao."),
    ("c2", "Trần Văn Minh", "", "normal", "new", {"max_price": 8_000_000, "bedrooms": 1, "district": "Hải Châu"}, ""),
    ("c4", "David Kim", "0935777888", "normal", "sent", {"max_price": 25_000_000, "bedrooms": 3, "district": "Sơn Trà"}, ""),
    ("c5", "Phạm Thu Thảo", "0914222333", "normal", "new",
     {"max_price": 15_000_000, "bedrooms": 3, "district": "Ngũ Hành Sơn", "property_type": "house"}, ""),
    ("c3", "Lê Thị Hoa", "0905333444", "normal", "cancelled", {"max_price": 10_000_000, "bedrooms": 2, "district": "Sơn Trà"}, ""),
]
LIVE_CLIENTS = ("c1", "c2", "c4", "c5")

# Cần xem: khuôn máy chủ như tests/test_v3_n2.py (hàng đợi của bot khó gieo).
CX_ITEMS = [
    {"kind": "draft", "id": "d1", "group": "draft", "title": "Nháp 2PN Sơn Trà", "sub": "Thiếu giá thuê", "received_at": NOW - 600,
     "expires_at": None, "photo_count": 0, "thumb": ""},
    {"kind": "dup", "id": "u1", "group": "dup", "title": "Tin trùng 2PN Mỹ Khê", "sub": "Giống căn #L5", "received_at": NOW - 1200,
     "expires_at": NOW + 86400 * 2, "photo_count": 0, "thumb": ""},
    {"kind": "hold", "id": "h1", "group": "hold", "title": "Bài chờ ảnh An Thượng", "sub": "", "received_at": NOW - 300,
     "expires_at": NOW + 7200, "photo_count": 0, "thumb": ""},
    {"kind": "photohold", "id": "p1", "group": "photohold", "title": "4 ảnh chờ chữ", "sub": "", "received_at": NOW - 60,
     "expires_at": NOW + 7200, "photo_count": 0, "thumb": ""},
    {"kind": "stray", "id": "s1", "group": "straypick", "title": "Ảnh lạc Hải Châu", "sub": "", "received_at": NOW - 90,
     "expires_at": NOW + 7200, "photo_count": 0, "thumb": ""},
]
CX_DETAIL = {
    "draft": {"id": "d1", "kind": "draft", "group": "draft", "title": "Nháp 2PN Sơn Trà", "expires_at": None,
              "missing": [{"field": "price_vnd", "label": "Giá thuê"}], "thumbs": [], "raw_text": "Cho thuê căn 2PN Sơn Trà.",
              "form": "/listings/d1/edit"},
    "dup": {"id": "u1", "kind": "dup", "group": "dup", "title": "Tin trùng 2PN Mỹ Khê", "expires_at": NOW + 86400 * 2,
            "new": {"raw_text": "Cho thuê 2PN Mỹ Khê 12tr", "thumbs": [], "photo_count": 0, "date_label": "25/11"},
            "old": {"id": "L5", "kind": "listing"},
            "olds": [{"id": "L5", "kind": "listing", "status_label": "Còn trống", "diff_count": 1, "same_count": 3,
                      "raw_text": "Cho thuê 2PN Mỹ Khê 13tr", "thumbs": [], "photo_count": 0, "date_label": "10/11",
                      "fields": {"price_vnd": 13000000},
                      "rows": [{"key": "price_vnd", "label": "Giá", "new": 12000000, "old": 13000000, "differs": True, "group": "diff"}]}]},
    "hold": {"id": "h1", "kind": "hold", "group": "hold", "title": "Bài chờ ảnh An Thượng", "expires_at": NOW + 7200,
             "raw_text": "Cho thuê căn hộ 2PN An Thượng 12tr", "thumbs": [], "photo_count": 0,
             "fields": {"price_vnd": 12000000}, "labels": {"price_vnd": "Giá thuê"}},
    "photohold": {"id": "p1", "kind": "photohold", "group": "photohold", "title": "4 ảnh chờ chữ", "expires_at": NOW + 7200,
                  "photo_count": 0, "thumbs": []},
    "stray": {"id": "s1", "kind": "stray", "group": "straypick", "title": "Ảnh lạc Hải Châu", "expires_at": NOW + 7200,
              "photo_count": 0, "thumbs": [], "candidates": []},
}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    sys.path.insert(0, str(ROOT))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3rest") / "v3rest.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3restfix", "V3 Rest")
    db.update_broker(BROKER, name="Môi giới Thử", phone="0901234567", zalo="0901234567", status="active")
    ids = {}
    for key, raw, parsed in LISTINGS:
        lid, _ = db.create_listing(BROKER, raw_text=raw, status="submitted", photo_file_ids=["fake-%s-%d" % (key, i) for i in range(3)],
                                   parsed=dict(parsed, primary_phone="0905000111"), lenient=True)
        ids[key] = lid
    for key, name, phone, urg, status, req, notes in CLIENT_SEED:
        cid = db.create_client(BROKER, name=name, phone=phone, requirements=req, urgency=urg, status=status, requirements_raw="")
        if notes:
            db.update_client(cid, notes=notes)
        ids[key] = cid
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = pw_api.sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, ids=ids)
    browser.close()
    pw.stop()
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def open_page(world, path, ready, scheme="light", canned=None):
    """Mở /v3<path> trong Telegram giả ở 390x844; canned = {regex đường API: JSON} trả thay máy chủ (chỉ Cần xem)."""
    path = path.format(**world.ids)
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))

    def api(route):
        p = "/" + route.request.url.split("?", 1)[0].split("127.0.0.1", 1)[-1].split("/", 1)[-1]
        for rx, body in (canned or {}).items():
            if re.search(rx, p):
                route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
                return
        route.continue_()
    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, sep, BROKER),
              wait_until="domcontentloaded")
    page.wait_for_selector(ready, state="visible", timeout=15000)
    page.wait_for_timeout(300)  # phông + bố cục ổn định
    return page, ctx


def visible_rect(page, sel):
    return page.eval_on_selector(sel, "e => { const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height}; }")


# ------------------------------------------------------------------------------------------------ F1
def test_f1_clients_one_big_title_and_list_starts_in_upper_half(world):
    page, ctx = open_page(world, "/clients", 'a.v3-cl[data-go^="/clients/"]')
    try:
        # Tiêu đề trang = thanh đầu [data-page-title] (v2/router.js:72) hoặc h1/h2 đang hiện (không tính nhãn ô số "Khách").
        big = page.evaluate("""() => [...document.querySelectorAll('[data-page-title], h1, h2')].filter(e => {
            const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
            if (!r.width || !r.height || cs.visibility === 'hidden' || r.width < 2 || r.height < 2) return false;
            return e.textContent.trim() === 'Khách'; }).length""")
        assert big == 1, "đang có %d tiêu đề 'Khách' (ảnh 01: thanh đầu + chữ to); Khanh: bỏ một" % big
        first = visible_rect(page, 'a.v3-cl[data-go^="/clients/"]')
        assert first["t"] < 422, "dòng khách đầu tiên ở y=%.0f, chưa lên nửa trên màn 844px" % first["t"]
        # Giữ lối tắt ≤ 2 chạm từ trang chính (CLAUDE.md A.3; pages-clients.js:30-32, :48).
        for to in ("/deals", "/tools/templates", "/xbroker", "/clients/new"):
            assert page.locator('[data-go="%s"]' % to).count() >= 1, "mất lối " + to
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ F2
def test_f2_xbroker_block_sits_inside_its_card(world):
    page, ctx = open_page(world, "/clients/{c1}", "[data-xpost]")
    try:
        card = visible_rect(page, ".tn-xb")
        btn = visible_rect(page, "[data-xpost]")
        assert btn["l"] >= card["l"] + 8 and btn["r"] <= card["r"] - 8, \
            "nút Đăng tìm liên môi giới (%.0f..%.0f) chạm/tràn mép thẻ (%.0f..%.0f)" % (btn["l"], btn["r"], card["l"], card["r"])
        assert btn["t"] >= card["t"] and btn["b"] <= card["b"] - 8, "nút tràn đáy thẻ"
        hint = page.eval_on_selector(".tn-xb", "c => { const h = [...c.querySelectorAll('p')].find(p => /không lộ tên/.test(p.textContent));"
                                               " if (!h) return null; const r = h.getBoundingClientRect(); return {l: r.left, r: r.right}; }")
        assert hint is not None, "mất câu 'Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.' (pages-clients.js:129)"
        assert hint["l"] >= card["l"] + 12 and hint["r"] <= card["r"] - 8, "câu ghi chú sát mép thẻ (ảnh 02)"
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ F3
PREFIX_JS = """(el, prefix) => {
  const txt = el.textContent; if (!txt.startsWith(prefix)) return {ok: false, txt};
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let node, left = prefix.length, range = document.createRange(), started = false;
  while ((node = walker.nextNode())) { const n = node.textContent.length;
    if (!started) { range.setStart(node, 0); started = true; }
    if (left <= n) { range.setEnd(node, left); break; } left -= n; }
  const pr = range.getBoundingClientRect(), er = el.getBoundingClientRect();
  return {ok: true, txt, prefixRight: pr.right, boxRight: er.right, ellipsisFree: pr.right <= er.right + 0.5};
}"""


def test_f3_match_row_title_is_type_and_bedrooms_then_street(world):
    page, ctx = open_page(world, "/clients/{c1}/matches", ".v3-ml[data-id]")
    try:
        lid_key = {str(world.ids[k]): (k, p) for k, _, p in LISTINGS}
        rows = page.locator(".v3-ml[data-id]")
        assert rows.count() >= 5, "thiếu dòng căn (có %d)" % rows.count()
        seen = 0
        for i in range(rows.count()):
            row = rows.nth(i)
            key, p = lid_key[row.get_attribute("data-id")]
            if p["property_type"] == "studio":
                continue
            prefix = "%s %dPN" % (PTYPE_VI[p["property_type"]], p["bedrooms"])
            l1 = row.locator(".v3-ml__l1")
            res = l1.evaluate(PREFIX_JS, prefix)
            assert res["ok"], "căn %s: hàng 1 phải bắt đầu bằng '%s', đang là '%s'" % (key, prefix, res["txt"])
            assert res["ellipsisFree"], "căn %s: phần '%s' bị cắt ở hàng 1" % (key, prefix)
            # V3LEFT L1 (Khanh duyệt 26/11): bố cục như dòng Quản lý căn, địa chỉ ở hàng 3; xem tests/acceptance/v3left.
            l3 = row.locator(".v3-ml__l3").inner_text()
            assert p["street"] in res["txt"][len(prefix):] or p["street"] in l3, \
                "căn %s: thiếu tên đường (hàng 1 sau '%s' hoặc địa chỉ hàng 3): %r / %r" % (key, prefix, res["txt"], l3)
            seen += 1
        assert seen >= 5, "chỉ kiểm được %d dòng" % seen
    finally:
        ctx.close()


def test_f3_no_hop_zero_and_unmatched_group_has_no_score(world):
    page, ctx = open_page(world, "/clients/{c1}/matches", ".v3-ml[data-id]")
    try:
        badges = page.locator(".v3-ml .v3-bd").all_inner_texts()
        assert not [b for b in badges if re.fullmatch(r"\s*Hợp\s+0\s*", b)], "còn nhãn 'Hợp 0': %r" % badges
        # Nhóm "Tất cả căn còn trống" (pages-matches.js:142) = căn không khớp: không có nhãn điểm Hợp nào.
        unmatched = [world.ids["l5"], world.ids["l6"]]
        for lid in unmatched:
            txt = page.locator('.v3-ml[data-id="%s"]' % lid).inner_text()
            assert "Hợp" not in txt, "căn không khớp %s vẫn có nhãn Hợp: %r" % (lid, txt)
        # Căn khớp vẫn giữ điểm Hợp (không bỏ nhầm cả nhãn).
        assert "Hợp" in page.locator('.v3-ml[data-id="%s"]' % world.ids["l1"]).inner_text()
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ F4
def test_f4_listing_clients_head_names_the_listing(world):
    lid = world.ids["l1"]
    page, ctx = open_page(world, "/listings/{l1}/clients", 'a.v3-cl[data-go^="/clients/"]')
    try:
        head = page.evaluate("""(lid) => { const out = [];
            document.querySelectorAll('[data-go="/listings/' + lid + '"]').forEach(a => { const r = a.getBoundingClientRect();
              if (r.height) out.push({t: r.top, b: r.bottom, txt: a.innerText}); }); return out; }""", str(lid))
        hit = [h for h in head if h["t"] < 320 and "Hồ Xuân Hương" in h["txt"] and "2PN" in h["txt"]]
        assert hit, "đầu màn không ghi căn đang xem (cần lối mở /listings/%s có 'Hồ Xuân Hương' + '2PN', top < 320): %r" % (lid, head)
        first = visible_rect(page, 'a.v3-cl[data-go^="/clients/"]')
        assert first["t"] > hit[0]["t"], "dòng căn phải nằm trên danh sách khách"
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ F5
def test_f5_send_clients_shows_listings_needs_and_whole_list_in_first_frame(world):
    path = "/send/clients?ids={l1},{l2}"
    page, ctx = open_page(world, path, "[data-client]")
    try:
        body = page.inner_text("body")
        for k in ("l1", "l2"):
            street = dict((x[0], x[2]) for x in LISTINGS)[k]["street"]
            assert street in body, "màn chọn khách không ghi căn sẽ gửi (%s)" % street
        for k in LIVE_CLIENTS:
            sel = '[data-client="%s"]' % world.ids[k]
            r = visible_rect(page, sel)
            assert r["b"] <= 844, "khách %s nằm ngoài khung đầu (đáy y=%.0f)" % (k, r["b"])
            l2 = page.locator(sel + " .v3-cl__l2")
            assert l2.count() == 1 and l2.inner_text().strip(), "dòng khách %s thiếu hàng nhu cầu" % k
        c1_need = page.locator('[data-client="%s"] .v3-cl__l2' % world.ids["c1"]).inner_text()
        assert "2PN" in c1_need and "Sơn Trà" in c1_need, "hàng nhu cầu của khách c1 không khớp yêu cầu: %r" % c1_need
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ F6
def test_f6_canxem_group_count_hugs_group_title(world):
    page, ctx = open_page(world, "/canxem", "[data-cx-group]", canned={r"/api/canxem$": {"items": CX_ITEMS, "count": 5}})
    try:
        heads = page.evaluate("""() => [...document.querySelectorAll('.tn-sec')].map(s => {
            const t = s.firstElementChild, n = [...s.querySelectorAll('span.tn-sec__n')][0];
            if (!t || !n) return null; const a = t.getBoundingClientRect(), b = n.getBoundingClientRect();
            const range = document.createRange(); range.selectNodeContents(t); const tr = range.getBoundingClientRect();
            return {title: t.textContent, gap: b.left - tr.right, dy: Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2), n: n.textContent}; })
            .filter(Boolean)""")
        assert len(heads) >= 5, "thiếu tiêu đề nhóm có số đếm: %r" % heads
        for h in heads:
            assert 0 <= h["gap"] <= 12, "nhóm '%s': số đếm cách chữ tiêu đề %.0fpx (ảnh 06: lơ lửng)" % (h["title"], h["gap"])
            assert h["dy"] <= 6, "nhóm '%s': số đếm lệch dòng tiêu đề" % h["title"]
        assert page.locator("[data-cx-cancelgroup]").count() == 3, "mất nút Hủy cả nhóm"
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ F7
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("kind", ["draft", "dup", "hold", "photohold", "stray"])
def test_f7_canxem_kind_label_is_not_available_green(world, kind, scheme):
    d = CX_DETAIL[kind]
    page, ctx = open_page(world, "/canxem/%s/%s" % (kind, d["id"]), ".cx-pills", scheme=scheme,
                          canned={r"/api/canxem/%s/%s$" % (kind, d["id"]): d})
    try:
        name = {"draft": "Căn nháp", "dup": "Tin trùng", "hold": "Bài chờ ảnh", "photohold": "Ảnh chờ chữ", "stray": "Ảnh chờ chọn bài"}[kind]
        res = page.evaluate("""(name) => {
            const el = [...document.querySelectorAll('.cx-pills > *')].find(e => e.textContent.trim() === name);
            if (!el) return null;
            const probe = document.createElement('span'); probe.className = 'tn-pill tn-s-open'; probe.textContent = 'x';
            el.parentNode.appendChild(probe);
            const a = getComputedStyle(el), b = getComputedStyle(probe);
            const out = {cls: el.className, bg: a.backgroundColor, fg: a.color, obg: b.backgroundColor, ofg: b.color};
            probe.remove(); return out; }""", name)
        assert res is not None, "không thấy nhãn loại '%s' (pages-canxem.js:284)" % name
        assert "tn-s-open" not in res["cls"], "nhãn loại dùng lớp trạng thái 'còn trống': %s" % res["cls"]
        assert res["fg"] != res["ofg"] and res["bg"] != res["obg"], "nhãn loại cùng màu với 'còn trống': %r" % res
    finally:
        ctx.close()
