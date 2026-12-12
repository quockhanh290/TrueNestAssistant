"""AVAIL «UI độ tươi» (11/12/2026): mini app môi giới hiện «xác nhận {n} ngày trước» tô xanh/vàng/đỏ theo mốc P/W/Z của
Quản trị, nhóm «căn sắp hết ưu tiên» trên trang chính, màn xác nhận hàng loạt, ô Quản trị P và W, landing đọc số.

Đặc tả: docs/design/availability-spec-2026-12-10.md mục «CHỐT MẪU độ tươi» + «mốc ẩn 21 ngày», Phụ lục F.3.
Phạm vi và HỢP ĐỒNG GIẢ ĐỊNH: docs/design/availability-fresh-ui-scope-2026-12-11.md (mục cuối). Mẫu: ui/freshness-2026-12-10/.

ACCEPTANCE FILE (Opus viết): người code không sửa, đổi tên, skip hay xfail tệp này; làm cho xanh bằng mã sản phẩm.
Câu chữ (db/fresh_text.py) là bản ĐỀ XUẤT CHƯA DUYỆT trong cau.md; Khanh đổi câu thì chỉ sửa bảng PROPOSED bên dưới.

Mốc mặc định: P = AVAIL_PRIORITY_DAYS = 7, W = AVAIL_WARN_DAYS = 2, Z = AVAIL_HIDE_DAYS = 21 (Y = AVAIL_UNCERTAIN_DAYS = 15).
n = số ngày nguyên (làm tròn xuống) kể từ mốc tươi riêng của căn (db.listings.fresh_ts, như availability.own_state).
xanh 0 ≤ n ≤ P−W−1 · vàng P−W ≤ n ≤ P · đỏ P+1 ≤ n ≤ Z. «Sắp hết ưu tiên» = vàng. Tuổi đặt ở n + 0,5 ngày để tránh mép.
Công tắc AVAIL_FRESH_UI_ENABLED (mặc định TẮT): tắt thì API và trang chính y như hiện tại.
"""
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import pytest

from khoreview_harness import A, ADMIN, B, DAY, ROOT, app, world  # noqa: F401

PROPOSED = {   # cau.md bảng CHỐT vòng 7 (CHƯA DUYỆT), dùng nguyên văn theo luật đêm 11/12
    "fresh.ago": ("xác nhận {n} ngày trước", "confirmed {n}d ago"),
    "fresh.agotoday": ("xác nhận hôm nay", "confirmed today"),
    "fresh.fall": ("{n} căn sắp hết ưu tiên", "{n} listings losing priority soon"),
    "fresh.btitle": ("Căn sắp hết ưu tiên", "Listings losing priority"),
    "fresh.explain": (
        "Căn xác nhận còn trống trong {p} ngày được ưu tiên khi gợi ý cho khách. Quá {p} ngày, căn bị xếp sau căn mới"
        " xác nhận. Quá {z} ngày, căn không còn hiện cho khách. Bấm «Còn trống» để làm mới.",
        "Listings confirmed as available within {p} days get priority when suggested to clients. After {p} days, a"
        " listing ranks behind newly confirmed ones. After {z} days, it's no longer shown to clients."
        " Tap “Available” to refresh."),
    "fresh.lgtxt": ("xanh: ưu tiên · vàng: sắp hết ưu tiên · đỏ: xếp sau · ẩn sau {z} ngày",
                    "green: priority · yellow: priority ending soon · red: ranked lower · hidden after {z} days"),
    "fresh.faq": ("Xem thêm trong Hỏi đáp ›", "More in FAQ ›"),
    "fresh.allavail": ("Còn trống cả {n}", "All {n} still available"),
    "admin.fresh.p": ("Số ngày ưu tiên sau khi xác nhận còn trống", "Priority days after confirming availability"),
    "admin.fresh.w": ("Báo sắp hết ưu tiên trước", "Warn before priority ends"),
}
SWITCH, P_KEY, W_KEY, Y_KEY, Z_KEY = ("AVAIL_FRESH_UI_ENABLED", "AVAIL_PRIORITY_DAYS", "AVAIL_WARN_DAYS",
                                      "AVAIL_UNCERTAIN_DAYS", "AVAIL_HIDE_DAYS")
_ENV_KEYS = (SWITCH, P_KEY, W_KEY, Y_KEY, Z_KEY, "SHARE_FRESH_MAX_DAYS", "TRUENEST_ENV")


def _env(monkeypatch, ui):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.setenv(SWITCH, "1" if ui else "0")


@pytest.fixture
def on(monkeypatch):
    _env(monkeypatch, True)


@pytest.fixture
def off(monkeypatch):
    _env(monkeypatch, False)


# ---- dựng dữ liệu ---------------------------------------------------------------------------------------------------

def _exec(world, sql, args=()):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute(sql, args)
        conn.commit()


def _cols(world):
    return {r["name"] for r in world.rows("PRAGMA table_info(tg_listings)")}


def _aged(world, lid, broker, n, status="submitted"):
    """Căn `lid` của `broker`, xác nhận n + 0,5 ngày trước, không chia sẻ, không tín hiệu yếu."""
    world.add(lid, broker, [])
    ts = time.time() - (n + 0.5) * DAY
    sets = "created_at=?, updated_at=?, confirmed_at=?, last_shared_at=NULL, status=?"
    if "soft_signal_at" in _cols(world):
        sets += ", soft_signal_at=NULL"
    _exec(world, f"UPDATE tg_listings SET {sets} WHERE id=?", (ts, ts, ts, status, lid))
    return lid


def _set(key, value):
    from db import settings
    return settings.set(key, value, ADMIN)


def _items(app, uid=A):
    status, data, raw = app.call("GET", "/api/listings?limit=50", uid=uid)
    assert status == 200, raw[:300]
    return {str(i["id"]): i for i in data["items"]}


def _kinds(app, uid=A):
    status, data, raw = app.call("GET", "/api/today", uid=uid)
    assert status == 200, raw[:300]
    return {k.get("kind"): k for k in (data.get("today_kinds") or [])}


def _fresh(item):
    fresh = item.get("fresh")
    assert isinstance(fresh, dict), f"dòng căn {item['id']} thiếu khối 'fresh': {sorted(item)}"
    return fresh


# ---- 1. Cấu hình Quản trị -------------------------------------------------------------------------------------------

def test_settings_has_switch_p_w_in_avail_menu(on):
    from db import settings
    reg = settings.REGISTRY
    for key in (SWITCH, P_KEY, W_KEY):
        assert key in reg, f"thiếu khoá {key} trong db.settings.REGISTRY"
        assert settings.MENU_OF.get(key) == "avail", f"{key} phải nằm trong nhóm «Căn còn trống» của Quản trị"
    assert reg[SWITCH].default is False, "công tắc UI độ tươi mặc định TẮT"
    assert reg[P_KEY].default == 7 and reg[W_KEY].default == 2
    assert reg[P_KEY].label == PROPOSED["admin.fresh.p"][0]
    assert reg[W_KEY].label == PROPOSED["admin.fresh.w"][0]


def test_admin_refuses_bad_order_w_lt_p_le_y_lt_z(world, on):
    from db import settings
    assert _set(P_KEY, 10)["new"] == 10                       # 2 < 10 ≤ 15 < 21
    assert _set(W_KEY, 3)["new"] == 3
    for key, bad in ((W_KEY, 10), (W_KEY, 11), (P_KEY, 3), (P_KEY, 16), (Y_KEY, 9), (Z_KEY, 15)):
        with pytest.raises(settings.SettingError):
            _set(key, bad)
    assert settings.get(P_KEY) == 10 and settings.get(W_KEY) == 3, "lưu sai thì không lưu (spec: báo lỗi, giữ cũ)"


# ---- 2. Câu chữ vi + en ---------------------------------------------------------------------------------------------

def test_texts_have_vi_and_en_exactly_as_proposed():
    from db import fresh_text
    for code, (vi, en) in PROPOSED.items():
        assert code in fresh_text.TEXTS, f"thiếu câu {code}"
        assert fresh_text.TEXTS[code]["vi"] == vi, code
        assert fresh_text.TEXTS[code]["en"] == en, code
    for code, entry in fresh_text.TEXTS.items():
        assert "độ tươi" not in entry["vi"].lower() and "tụt hạng" not in entry["vi"], code   # Khanh: bỏ hai chữ này


# ---- 3. Dòng 4 của mỗi dòng căn -------------------------------------------------------------------------------------

DEFAULT_CASES = {0: "green", 3: "green", 4: "green", 5: "yellow", 7: "yellow", 8: "red", 21: "red"}


def test_row_level_and_text_follow_default_p_w_z(app, world, on):
    ids = {n: _aged(world, f"r{n}", A, n) for n in DEFAULT_CASES}
    items = _items(app)
    for n, level in DEFAULT_CASES.items():
        fresh = _fresh(items[ids[n]])
        assert fresh["level"] == level, (n, fresh)
        assert fresh["days"] == n, (n, fresh)
        want = "xác nhận hôm nay" if n == 0 else f"xác nhận {n} ngày trước"
        assert fresh["text"] == want, (n, fresh)
        want_en = "confirmed today" if n == 0 else f"confirmed {n}d ago"
        assert fresh["text_en"] == want_en, (n, fresh)


def test_row_level_follows_admin_p_and_w(app, world, on):
    _set(P_KEY, 10)
    _set(W_KEY, 3)                                             # xanh 0–6 · vàng 7–10 · đỏ 11–21
    cases = {6: "green", 7: "yellow", 10: "yellow", 11: "red"}
    ids = {n: _aged(world, f"q{n}", A, n) for n in cases}
    items = _items(app)
    for n, level in cases.items():
        assert _fresh(items[ids[n]])["level"] == level, (n, items[ids[n]].get("fresh"))


def test_ranking_priority_window_follows_admin_p(world, on):
    """Máy xếp hạng đọc P từ Quản trị: căn ≤ P ngày giữ hệ số 1.0, quá P thì thấp hơn; đổi P thì mốc đổi theo."""
    from db import matching
    now = time.time()

    def mult(days):
        return matching.freshness({"confirmed_at": now - (days + 0.5) * DAY}, now)["multiplier"]

    assert (mult(7), mult(8)) == (1.0, 0.9)                   # P mặc định 7
    _set(P_KEY, 10)
    assert (mult(10), mult(11)) == (1.0, 0.9)
    assert mult(8) == 1.0                                     # trước đây (P=7) đã bị xếp sau
    _set(P_KEY, 15)                                           # trần: P ≤ Y=15
    assert mult(15) == 1.0 and mult(16) < 1.0
    assert mult(29) >= mult(31)                               # mốc sau giữ đơn điệu, không đảo thứ tự


def test_ranking_ignores_p_when_availability_off(world, monkeypatch):
    from db import matching
    for key in _ENV_KEYS + ("AVAIL_ENABLED",):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    now = time.time()
    assert matching.freshness({"confirmed_at": now - 6.5 * DAY}, now)["multiplier"] == 1.0
    assert matching.freshness({"confirmed_at": now - 7.5 * DAY}, now)["multiplier"] == 0.9   # bảng gốc <7


def test_rented_listing_has_no_age_line(app, world, on):
    lid = _aged(world, "rent1", A, 6, status="rented")
    live = _aged(world, "live1", A, 6)
    items = _items(app)
    assert _fresh(items[live])["level"] == "yellow"
    if lid in items:
        assert items[lid].get("fresh") is None, "căn đã thuê không có dòng «xác nhận…»"


# ---- 4. Trang chính: nhóm «căn sắp hết ưu tiên» ---------------------------------------------------------------------

def test_hub_counts_only_own_yellow_listings(app, world, on):
    for n in (1, 5, 6, 7, 9, 20):
        _aged(world, f"h{n}", A, n)
    _aged(world, "hb6", B, 6)                                  # vàng nhưng của MG khác
    _aged(world, "hr6", A, 6, status="rented")                 # vàng theo tuổi nhưng đã thuê
    kinds = _kinds(app)
    assert "fresh_soon" in kinds, f"thiếu loại việc fresh_soon: {sorted(kinds)}"
    item = kinds["fresh_soon"]
    assert item["args"]["n"] == 3, item                        # h5, h6, h7
    assert sorted(item["ids"]) == ["h5", "h6", "h7"], item
    assert item["label_tpl"] == PROPOSED["fresh.fall"][0], item
    assert item["target"] == "/listings/fresh", item
    assert "stale" not in kinds, "F-Q4 duyệt: «căn sắp hết ưu tiên» THAY «Tin cần làm mới» khi bật"


def test_hub_has_no_fresh_kind_without_yellow(app, world, on):
    for n in (1, 3, 9, 15):
        _aged(world, f"g{n}", A, n)
    assert "fresh_soon" not in _kinds(app)


# ---- 5. Màn xác nhận ------------------------------------------------------------------------------------------------

def test_fresh_screen_lists_yellow_and_explains_with_admin_numbers(app, world, on):
    for n in (2, 5, 7, 9, 12):
        _aged(world, f"s{n}", A, n)
    _aged(world, "sb6", B, 6)
    status, data, raw = app.call("GET", "/api/listings/fresh", uid=A)
    assert status == 200, raw[:300]
    assert sorted(str(i["id"]) for i in data["items"]) == ["s5", "s7"], data["items"]
    assert all(_fresh(i)["level"] == "yellow" for i in data["items"])
    assert data["n"] == 2
    assert (data["p"], data["w"], data["z"]) == (7, 2, 21)
    vi, en = PROPOSED["fresh.explain"]
    assert data["explain"]["vi"] == vi.format(p=7, z=21)
    assert data["explain"]["en"] == en.format(p=7, z=21)
    assert data["legend"]["vi"] == PROPOSED["fresh.lgtxt"][0].format(z=21)
    assert data["button"]["vi"] == "Còn trống cả 2" and data["button"]["en"] == "All 2 still available"
    _set(P_KEY, 10)
    _set(Z_KEY, 30)
    data = app.call("GET", "/api/listings/fresh", uid=A)[1]
    assert "trong 10 ngày" in data["explain"]["vi"] and "Quá 30 ngày" in data["explain"]["vi"], data["explain"]
    assert "within 10 days" in data["explain"]["en"] and "After 30 days" in data["explain"]["en"]
    assert data["legend"]["vi"].endswith("ẩn sau 30 ngày")
    assert sorted(str(i["id"]) for i in data["items"]) == ["s9"], data["items"]     # P=10, W=2: vàng 8–10


def test_bulk_confirm_refreshes_only_own_due_listings(app, world, on):
    due = _aged(world, "c6", A, 6)
    red = _aged(world, "c9", A, 9)
    green = _aged(world, "c1", A, 1)
    other = _aged(world, "cb6", B, 6)
    before = {lid: world.listing(lid)["confirmed_at"] for lid in (green, other)}
    t0 = time.time()
    status, data, raw = app.call("POST", "/api/listings/confirm-available", uid=A,
                                 body={"ids": [due, red, green, other]})
    assert status == 200, raw[:300]
    assert sorted(data["ok"]) == sorted([due, red]), data          # vàng và đỏ của chính MG được làm mới
    skipped = {str(s["id"]): s["reason"] for s in data["skipped"]}
    assert skipped == {green: "not_due", other: "not_owner"}, data
    for lid in (due, red):
        assert world.listing(lid)["confirmed_at"] >= t0 - 1, lid
        assert _fresh(_items(app)[lid])["level"] == "green"
        assert world.rows("SELECT COUNT(*) AS c FROM listing_refresh_log WHERE listing_id=?", (lid,))[0]["c"] == 1
    for lid, ts in before.items():
        assert world.listing(lid)["confirmed_at"] == ts, f"{lid} không được đổi"


def test_bulk_confirm_caps_at_50_ids(app, world, on):
    status, _, _ = app.call("POST", "/api/listings/confirm-available", uid=A, body={"ids": [f"x{i}" for i in range(51)]})
    assert status == 400


# ---- 6. Công tắc tắt = như hiện tại ---------------------------------------------------------------------------------

def test_switch_off_changes_nothing(app, world, off):
    for n in (1, 6, 16):
        _aged(world, f"o{n}", A, n)
    items = _items(app)
    assert all("fresh" not in item for item in items.values()), "tắt: dòng căn không có khối 'fresh'"
    kinds = _kinds(app)
    assert "fresh_soon" not in kinds
    assert "stale" in kinds, "tắt: dòng «Tin cần làm mới» (căn quá 14 ngày) vẫn như hiện tại"
    status, data, _ = app.call("GET", "/api/listings/fresh", uid=A)
    assert status == 404 or (data.get("enabled") is False and not data.get("items")), data
    status, data, _ = app.call("POST", "/api/listings/confirm-available", uid=A, body={"ids": ["o6"]})
    assert status in (403, 404), "tắt: không có đường xác nhận hàng loạt"


# ---- 7. Landing đọc số qua LANDINGSYNC ------------------------------------------------------------------------------

def test_landing_numbers_follow_admin_p_and_z(world, on):
    from db import landing_public
    out = landing_public.public_numbers()
    assert (out.get("avail_priority_days"), out.get("avail_hide_days")) == (7, 21), sorted(out)
    _set(P_KEY, 9)
    _set(Z_KEY, 28)
    out = landing_public.public_numbers()
    assert (out["avail_priority_days"], out["avail_hide_days"]) == (9, 28)


def test_landing_faq_066_has_no_hardcoded_days():
    """Khi bật lại hd.066 (revert 80ed4bb3): câu không gõ cứng số ngày cũ (14/30) và không còn «chấm xám»."""
    strings = json.loads((ROOT / "landing" / "src" / "strings.json").read_text(encoding="utf-8"))
    for key, entry in strings.items():
        if key.endswith("hd.066") or key.endswith("hd066"):
            vi = entry.get("vi") or ""
            assert not re.search(r"\b(14|30|40) ngày", vi), vi
            assert "xám" not in vi, vi


# ---- 8. Màu chỉ qua token -------------------------------------------------------------------------------------------

def test_no_hex_colour_outside_tokens_css():
    v3 = ROOT / "webapp" / "static" / "v3"
    hits = []
    for path in sorted(list(v3.glob("*.js")) + list(v3.glob("*.css"))):
        if path.name in ("tokens.css",) or path.name.startswith("i18n-"):
            continue
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"#[0-9a-fA-F]{3,6}\b", line):
                hits.append(f"{path.name}:{i}: {line.strip()[:80]}")
    assert not hits, "mã hex ngoài tokens.css:\n" + "\n".join(hits[:20])


# ---- 9. Trình duyệt: dòng 4 có màu, màn xác nhận có nút đáy ----------------------------------------------------------

@pytest.fixture
def browser_app(app, monkeypatch):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    import webapp.server as server
    monkeypatch.setattr(server, "DEV_MODE", True)
    sys_tests = str(ROOT / "tests")
    import sys
    if sys_tests not in sys.path:
        sys.path.insert(0, sys_tests)
    from test_v3fix_post import FAKE_TG
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    try:
        yield app, browser, FAKE_TG
    finally:
        browser.close()
        pw.stop()


def _page(app, browser, fake_tg, route):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js",
              lambda r: r.fulfill(status=200, content_type="application/javascript", body=fake_tg))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("http://127.0.0.1:%d/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0"
              % (app.port, route, A), wait_until="domcontentloaded")
    return ctx, page, errs


def test_browser_row_line_colours_and_confirm_screen(browser_app, world, on):
    app, browser, fake_tg = browser_app
    for n in (3, 6, 10):
        _aged(world, f"w{n}", A, n)
    ctx, page, errs = _page(app, browser, fake_tg, "/listings")
    try:
        page.wait_for_selector('[data-id="w10"]', timeout=15000)     # tiền điều kiện: dòng căn đã vẽ
        sel = {n: f'[data-testid="fresh-w{n}"]' for n in (3, 6, 10)}
        page.wait_for_selector(sel[10], timeout=5000)
        assert page.locator(sel[3]).inner_text().strip().endswith("xác nhận 3 ngày trước")
        colours = {n: page.eval_on_selector(sel[n], "e => getComputedStyle(e).color") for n in sel}
        assert len(set(colours.values())) == 3, colours          # xanh / vàng / đỏ khác nhau
        for n, level in ((3, "green"), (6, "yellow"), (10, "red")):
            assert page.get_attribute(sel[n], "data-level") == level
    finally:
        ctx.close()
    ctx, page, errs2 = _page(app, browser, fake_tg, "/listings/fresh")
    try:
        btn = page.locator('[data-testid="fresh-allavail"]')
        btn.wait_for(timeout=15000)
        assert btn.inner_text().strip() == "Còn trống cả 1"
        assert PROPOSED["fresh.btitle"][0] in page.inner_text("body")
        assert "Quá 21 ngày" in page.inner_text("body")
    finally:
        ctx.close()
    assert not errs and not errs2, errs + errs2


def test_browser_switch_off_has_no_age_line(browser_app, world, off):
    app, browser, fake_tg = browser_app
    _aged(world, "v6", A, 6)
    ctx, page, errs = _page(app, browser, fake_tg, "/listings")
    try:
        page.wait_for_selector('[data-id="v6"]', timeout=15000)      # dòng căn đã vẽ
        assert page.locator('[data-testid^="fresh-"]').count() == 0
    finally:
        ctx.close()
    assert not errs, errs
