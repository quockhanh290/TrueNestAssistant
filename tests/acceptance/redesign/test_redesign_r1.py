"""REDESIGN R1 acceptance, round 0 (Claude Opus, 05/11; rule R21: Codex must not edit this file).
Spec: .coord/redesign/spec-r1.md. Base main dcbcf3a. Mock: UI/mock-redesign-2026-11-05 (owner approved 05/11, P1-P5).
Real path: headless Chromium 390x844 against the real server (harness of tests/acceptance/multi), temp DB.
Meaning, not whole sentences (G10): selectors, routes, query ids, counts, button order.
Every test here is red on main dcbcf3a by AssertionError (measured, see spec section 9).
"""
import os
import pathlib
import re
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="redesign_r1_"), "t.db"))
import pytest  # noqa: E402


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from mt_harness import Harness, Mini, VIEW, OWNER_PHONE  # noqa: E402

pytest.importorskip("playwright.sync_api")

DAY = 86400
# spec-r1.md section 2: class names of the new row (mock build.py lrow/crow, prefixed tn-)
ROW = ".tn-cr"
OLD_ROW_ACTIONS = '[data-act="call"], [data-act="share"], [data-act="book"], .tn-ibtn, .tn-acts'


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(b, **kw):
        m = Mini(h, b, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def api_detail(uid, lid):
    import api
    body, code = api.get_listing(uid, lid)
    assert code == 200, body
    return body


def query_of(m):
    return {k: v[0] for k, v in parse_qs(urlparse(m.page.url).query).items()}


def bar_buttons(m):
    """Bottom bar buttons in DOM order (left to right): [(kind, text)]."""
    return m.page.eval_on_selector_all(
        VIEW + " .actionbar__btn",
        "els => els.map(e => [e.className.indexOf('actionbar__btn--main') >= 0 ? 'main' : 'secondary', e.innerText.trim()])")


def rows_on(m, n, what):
    m.wait(ROW + "[data-id]", what)
    got = m.count(ROW + "[data-id]")
    assert got >= n, f"{what}: {got} rows, want >= {n}"


# ============================================================ Quản lý căn (mock list.html)
def test_list_rows_have_no_call_send_book_buttons(h, mini):
    """P1: the row has no action buttons; Gọi / Hẹn xem live in the detail page."""
    me = h.broker(9301)
    h.listings(me, 3, tag="RD")
    m = mini(me)
    m.open("/listings")
    rows_on(m, 3, "list: chat-style rows")
    assert m.count(OLD_ROW_ACTIONS) == 0, "list: old card action buttons still drawn"
    inner = m.page.eval_on_selector_all(VIEW + " " + ROW + "[data-id]",
                                        "els => els.map(e => e.querySelectorAll('button,[role=button]').length)")
    assert inner and all(n == 0 for n in inner), f"list: buttons inside rows outside select mode: {inner}"


def test_list_row_right_column_has_price_and_status(h, mini):
    """Row 1 right = price, row 2 right = status, both on the right half of the row (mock README table)."""
    me = h.broker(9302)
    ids = h.listings(me, 3, tag="RP")
    h.set_status(ids[2], "rented")
    m = mini(me)
    m.open("/listings")
    rows_on(m, 3, "list")
    for lid in ids:
        r = f'{ROW}[data-id="{lid}"]'
        m.wait(r + " .tn-ln1 .tn-pr", f"list {lid}: price cell")
        m.wait(r + " .tn-ln3 .tn-st", f"list {lid}: status cell")   # B4 (owner 07/11): status moved to line 3
        box = m.page.locator(VIEW + " " + r).first.bounding_box()
        for cell in (".tn-ln1 .tn-pr", ".tn-ln3 .tn-st"):
            b = m.page.locator(VIEW + " " + r + " " + cell).first.bounding_box()
            assert b and b["x"] > box["x"] + box["width"] / 2, f"list {lid}: {cell} not in the right column"
    prices = [m.page.locator(f'{VIEW} {ROW}[data-id="{lid}"] .tn-pr').first.inner_text() for lid in ids]
    assert all(re.search(r"\d", p) for p in prices), prices          # h.listings: 9tr, 9,5tr, 10tr
    # status meaning by class (spec section 2: tn-st--rented), not by its wording
    assert m.count(f'{ROW}[data-id="{ids[2]}"] .tn-st--rented') == 1
    assert m.count(f'{ROW}[data-id="{ids[0]}"] .tn-st--rented') == 0
    assert m.count(f'{ROW}.tn-cr--rented[data-id="{ids[2]}"]') == 1, "rented row is dimmed (tn-cr--rented)"


def test_list_row_shell_thumb_three_lines_and_missing_count(h, mini):
    """Row shell: thumb (photo or empty box), four text lines since B4 (owner 07/11), Thiếu N = missing_required (MISSFIX 08/11)
    count, shown short as icon + N with Thiếu N kept in aria-label/title."""
    import api
    me = h.broker(9307)
    with_photo = h.listing(me, "RSH1")
    no_photo = h.listing(me, "RSH2", photos=False)
    body = api.get_listings(me)
    body = body[0] if isinstance(body, tuple) else body
    missing = {it["id"]: len(it.get("missing_required") or []) for it in body["items"]}   # MISSFIX 08/11: required fields
    amenity_count = {it["id"]: len(it.get("amenities") or it.get("amenity_codes") or []) for it in body["items"]}
    m = mini(me)
    m.open("/listings")
    rows_on(m, 2, "list")
    for lid in (with_photo, no_photo):
        r = f'{ROW}[data-id="{lid}"]'
        assert m.count(r + " .tn-th") == 1, f"list {lid}: one thumb (img or empty box)"
        assert m.count(r + " .tn-ln3") == 1, f"list {lid}: third line"
        # UIFIX5 10/11 (CLAUDE.md "ba hàng chữ"): the 4th line (amenities) exists only for a listing that has amenities
        assert m.count(r + " .tn-ln4") == (1 if amenity_count.get(lid) else 0), f"list {lid}: fourth line only with amenities"
        if missing[lid]:
            el = m.page.locator(f"{VIEW} {r} .tn-lack").first
            lack = (el.get_attribute("aria-label") or "") + " " + (el.get_attribute("title") or "")
            assert re.search(r"Thiếu\s*%d\b" % missing[lid], lack), (missing[lid], lack)
            assert re.search(r"\b%d\b" % missing[lid], el.inner_text()), (missing[lid], el.inner_text())
        else:
            assert m.count(r + " .tn-lack") == 0
    assert m.count(f'{ROW}[data-id="{no_photo}"] .tn-th--none') == 1, "no photo -> empty thumb box"
    assert any(missing.values()), missing   # harness listings lack bathrooms etc.: the 'Thiếu N' branch runs


def test_list_row_tap_opens_detail_in_one_tap(h, mini):
    me = h.broker(9303)
    lid = h.listing(me, "RTAP")
    m = mini(me)
    m.open("/listings")
    rows_on(m, 1, "list")
    m.tap(f'{ROW}[data-id="{lid}"] .tn-ln1', "list: tap row title")
    assert m.path() == f"/v2/listings/{lid}", m.path()
    assert m.taps == 1


def test_list_segment_replaces_the_two_shortcut_buttons(h, mini):
    """Decision 6: Căn hộ | Trang chia sẻ | Bài đăng as one segmented control."""
    me = h.broker(9304)
    h.listing(me, "RSEG")
    m = mini(me)
    m.open("/listings")
    m.wait(".tn-seg", "list: segmented control")
    assert m.count(".tn-seg > *") == 3
    sel = m.page.eval_on_selector_all(VIEW + ' .tn-seg > [aria-selected="true"]', "els => els.map(e => e.innerText.trim())")
    assert len(sel) == 1 and "Căn hộ" in sel[0], sel                 # this screen is the selected item
    assert m.count('.tn-seg [data-go="/shares"]') == 1 and m.count('.tn-seg [data-go="/tools/marketing"]') == 1
    assert m.count(".tn-listing-shortcuts") == 0


@pytest.mark.skipif(os.environ.get("R2B_ROUND") == "1", reason="R2b-2 rule (chip counts); skipped in the R2b-1 lane")
def test_list_shows_no_number_without_an_api_field(h, mini):
    """Updated for R2b (spec-r2b2.md 1): the chips may show numbers now, but only numbers from the API field
    status_group_counts (never a sample or browser-counted number); the segmented control shows none."""
    me = h.broker(9305)
    h.listings(me, 2, tag="RNUM")
    code, data = h.web("GET", "/api/listings", None, me)
    assert code == 200, data
    groups = data.get("status_group_counts") or {}
    assert groups.get("active") == 2, f"API has no status_group_counts for the chips: {sorted(data)}"
    m = mini(me)
    m.open("/listings")
    rows_on(m, 2, "list")
    assert m.count(".tn-chips .tn-chip") > 0, "list: filter chips are drawn (otherwise the check below is empty)"
    chips = m.page.locator(VIEW + " .tn-chips").first.inner_text()
    shown = re.findall(r"\d+", chips)
    assert "2" in shown, f"list: the 'Còn trống' chip does not show its count: {chips!r}"
    assert set(shown) <= {str(v) for v in groups.values()}, f"list: chip shows a number not from the API: {chips!r}"
    seg = m.page.locator(VIEW + " .tn-seg").first.inner_text()
    assert not re.search(r"\d", seg), seg


def test_list_select_mode_still_goes_to_choose_client(h, mini):
    """Kept behaviour: Chọn để gửi -> pick -> Tiếp -> /send/clients with the picked ids."""
    me = h.broker(9306)
    a, b, _ = h.listings(me, 3, tag="RSEL")
    m = mini(me)
    m.open("/listings")
    rows_on(m, 3, "list")
    m.tap_text("Chọn để gửi", "list: select button")
    for lid in (a, b):
        m.tap(f'.tn-sel[data-pick="{lid}"]', f"list: pick {lid}")
    # pressed() is DOM order; a and b share a created_at, so their row order is not fixed.
    assert sorted(m.pressed()) == sorted([a, b])
    m.press_main("list: next")
    assert m.path() == "/v2/send/clients", m.path()
    assert query_of(m).get("ids", "").split(",") == [a, b]


# ============================================================ Trang chính (mock home.html)
def _two_quiet_clients(h, me):
    c1 = h.client(me, name="Lan")
    c2 = h.client(me, name="Minh")
    h.move_clock(5 * DAY)             # db/today.followup_clients_for: quiet > 3 days -> followups
    return c1, c2


def test_hub_client_row_opens_matches_of_that_client(h, mini):
    me = h.broker(9311)
    h.listing(me, "HUB")
    _c1, c2 = _two_quiet_clients(h, me)
    m = mini(me)
    m.open("/")
    sel = f'a{ROW}[data-go="/clients/{c2}/matches"]'
    m.wait(sel, "hub: client row leads to that client's matches")
    m.tap(sel, "hub: tap client row")
    assert m.path() == f"/v2/clients/{c2}/matches", m.path()
    assert m.taps == 1
    m.wait_text("Minh", "matches: the tapped client's name")


def test_hub_client_row_has_days_no_send_button_no_fake_badge(h, mini):
    """Right column = days since contact; attention colour (tn-late) follows the server flag needs_callback;
    the 'N căn hợp' badge only where the server match_count > 0, with that number; no send button in the row.
    updated for R2a 1b (owner 05/11): the R1 display threshold '>= 4 days' is replaced by needs_callback."""
    me = h.broker(9312)
    h.listing(me, "HUBD")
    import db
    c1, _ = _two_quiet_clients(h, me)
    fresh_id = h.client(me, name="Hoa")                    # created after the clock moved: 0 days, not a call-back
    m = mini(me)
    m.open("/")
    sel = f'{ROW}[data-go="/clients/{c1}/matches"]'
    m.wait(sel, "hub: client row")
    txt = m.page.locator(VIEW + " " + sel).first.inner_text()
    assert re.search(r"\b5\s*ngày", txt), txt                      # api.get_today days_since_update = 5
    assert m.count(sel + " .tn-late") == 1, "hub: call-back client (silent > 3 days) uses the attention colour"
    fresh = f'{ROW}[data-go="/clients/{fresh_id}/matches"]'
    m.wait(fresh, "hub: open client contacted today is listed (open_clients)")
    assert re.search(r"\b0\s*ngày", m.page.locator(VIEW + " " + fresh).first.inner_text())
    assert m.count(fresh + " .tn-late") == 0, "hub: not a call-back -> no attention colour"
    # every drawn row: tn-late == needs_callback, badge number == match_count (none at 0), no button
    server = {str(c["id"]): c for c in _today(me)["open_clients"]}
    rows = m.page.eval_on_selector_all(
        VIEW + f' a{ROW}[data-go$="/matches"]',
        "els => els.map(e => [e.getAttribute('data-go'), !!e.querySelector('.tn-late'),"
        " Array.from(e.querySelectorAll('.tn-bd')).map(b => b.innerText.trim()), e.querySelectorAll('button').length])")
    assert rows, "hub: no client rows"
    for go, late, badges, buttons in rows:
        c = server[go.split("/")[2]]
        assert late == bool(c["needs_callback"]), (go, late, c["needs_callback"])
        want = [] if not c["match_count"] else [str(c["match_count"])]
        assert [re.sub(r"\D.*", "", b) for b in badges] == want, (go, badges, c["match_count"])
        assert buttons == 0, "hub: no Gửi căn button on the client row (P5)"
    # an urgent client is a call-back from day 0: the flag, not the day count, colours it
    db.update_client(fresh_id, broker_id=me, urgency="urgent")
    m.open("/")
    m.wait(fresh, "hub: urgent client listed")
    assert m.count(fresh + " .tn-late") == 1, "hub: urgent (needs_callback) at 0 days uses the attention colour"


def _today(me):
    import api
    r = api.get_today(me)
    return r[0] if isinstance(r, tuple) else r


def test_hub_client_group_caps_at_three_links_differ_and_page_fits_one_screen(h, mini):
    """Khách cần căn shows at most 3 rows and links to /clients. HUBMAP 07/11 filters those same clients
    out of Hôm nay, so its /dashboard link is absent when no non-client Today item is hidden. The whole hub fits."""
    me = h.broker(9313)
    h.listing(me, "HUBC")
    for name in ("Lan", "Minh", "Hoa", "Tuan", "Nga"):
        h.client(me, name=name)
    h.move_clock(5 * DAY)
    assert len(_today(me)["followups"]) == 5        # the server has more than 3: the cap is the page's
    m = mini(me)
    m.open("/")
    m.wait(f'a{ROW}[data-go$="/matches"]', "hub: client rows")
    assert m.count(f'a{ROW}[data-go$="/matches"]') == 3
    order = m.page.eval_on_selector_all(
        VIEW + ' .tn-sec [data-go="/dashboard"], ' + VIEW + ' .tn-sec [data-go="/clients"], ' + VIEW + f' a{ROW}[data-go$="/matches"]',
        "els => els.map(e => e.getAttribute('data-go'))")
    assert order.count("/dashboard") == 0 and order.count("/clients") == 1, order
    # The client header link remains immediately before the capped client rows.
    assert order.index("/clients") < next(i for i, g in enumerate(order) if g.endswith("/matches")), order
    fit = m.page.evaluate("""s => { const last = document.querySelector(s);
        return [document.scrollingElement.scrollHeight, window.innerHeight, last ? last.getBoundingClientRect().bottom : 1e9]; }""",
        VIEW + ' [data-go="/settings"]')
    assert fit[0] <= fit[1] and fit[2] <= fit[1], f"hub scrolls or Cài đặt below the fold: {fit}"


def test_hub_without_followups_has_no_client_group_no_greeting_and_nav_values(h, mini):
    """No open client -> no Khách cần căn group; a client who is open but not a call-back is listed.
    Greeting card removed; the tier sits on Hồ sơ and the counts on the two Quản lý rows (spec section 4).
    updated for R2a 1b (owner 05/11): the group follows open_clients, not followups."""
    me = h.broker(9314)
    h.listings(me, 2, tag="HUBN")
    lan = h.client(me, name="Lan")                   # contacted now, not urgent: not a followup, still open
    d = _today(me)
    assert d["followups"] == [], d["followups"]
    assert [str(c["id"]) for c in d["open_clients"]] == [str(lan)], d["open_clients"]
    m = mini(me)
    m.open("/")
    m.wait('[data-go="/profile"]', "hub: nav rows")
    assert m.count(".tn-greet") == 0, "hub: greeting card removed"
    m.wait(f'a{ROW}[data-go="/clients/{lan}/matches"]', "hub: open client listed without followups")
    assert m.count(f'a{ROW}[data-go$="/matches"]') == 1 and "Khách cần căn" in m.text()
    # no open client at all -> the group is hidden
    import db
    db.update_client(lan, broker_id=me, status="cancelled")
    assert _today(me)["open_clients"] == []
    m.open("/")
    m.wait('[data-go="/profile"]', "hub: nav rows after the client closed")
    assert m.count(f'a{ROW}[data-go$="/matches"]') == 0 and "Khách cần căn" not in m.text()
    d = _today(me)

    def val(path):
        loc = m.page.locator(f'{VIEW} [data-go="{path}"] .tn-row__val')
        return loc.first.inner_text().strip() if loc.count() else None
    assert val("/profile") == "Premium", val("/profile")              # pages-hub.js TIER.premium
    assert val("/listings") and re.search(r"\b%d\b" % d["counts"]["listings"], val("/listings")), (val("/listings"), d["counts"])
    # 21/11: the count is clients still being followed; the only client is cancelled -> 0, the row shows no number
    assert d["counts"]["clients"] == 0 and val("/clients") is None, (val("/clients"), d["counts"])
    assert val("/settings") is None


# ============================================================ Căn hợp với khách (mock matches*.html)
def _matches_setup(h, me, n=3):
    ids = h.listings(me, n, tag="MAT")
    cid = h.client(me, name="Lan")
    return ids, cid


def test_matches_has_no_bottom_bar_until_a_pick(h, mini):
    """P2: the bar appears only when at least one listing is picked."""
    me = h.broker(9321)
    ids, cid = _matches_setup(h, me)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait(f'{ROW} .tn-sel[data-pick="{ids[0]}"]', "matches: round pick box on the row")
    assert m.main_button() is None and m.count(".actionbar") == 0, bar_buttons(m)


def test_matches_two_picks_bar_says_send_two_to_client_and_opens_review(h, mini):
    me = h.broker(9322)
    ids, cid = _matches_setup(h, me)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait(f'.tn-sel[data-pick="{ids[0]}"]', "matches: pick box")
    m.page.evaluate("() => { window.__tg.haptics = []; }")       # only haptics from the picks below count
    for lid in ids[:2]:
        m.tap(f'.tn-sel[data-pick="{lid}"]', f"matches: pick {lid}")
    assert sorted(m.pressed()) == sorted(ids[:2])
    assert m.tg()["haptics"].count("select") >= 2, ("matches: selectionChanged on each pick (CLAUDE.md B10)", m.tg()["haptics"])
    mb = m.main_button()
    assert mb and re.search(r"Gửi\s*2\s*căn\b.*\bLan\b", mb["text"]), mb
    m.press_main("matches: send", expect=r"Gửi\s*2")
    assert m.path() == "/v2/send/review", m.path()
    q = query_of(m)
    assert sorted(q.get("ids", "").split(",")) == sorted(ids[:2]) and q.get("client") == cid, q


def test_matches_unpick_back_to_zero_hides_the_bar(h, mini):
    me = h.broker(9323)
    ids, cid = _matches_setup(h, me)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.tap(f'.tn-sel[data-pick="{ids[0]}"]', "pick")
    assert m.main_button() is not None
    m.tap(f'.tn-sel[data-pick="{ids[0]}"]', "unpick")
    assert m.main_button() is None, bar_buttons(m)


def test_matches_row_tap_opens_detail_without_picking(h, mini):
    me = h.broker(9324)
    ids, cid = _matches_setup(h, me)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait(f'{ROW} .tn-sel[data-pick="{ids[1]}"]', "matches: row")
    m.tap(f'{ROW}[data-id="{ids[1]}"] .tn-ln1', "matches: tap row body")
    assert m.path() == f"/v2/listings/{ids[1]}", m.path()


def test_matches_row_has_price_right_and_no_old_card(h, mini):
    me = h.broker(9325)
    ids, cid = _matches_setup(h, me)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait(f'{ROW}[data-id="{ids[0]}"] .tn-ln1 .tn-pr', "matches: price cell")
    assert m.count(".tn-pk") == 0 and m.count(".tn-id__stats") == 0 and m.count("[data-all]") == 0


# ============================================================ Chi tiết căn (mock detail*.html)
def open_detail(m, lid):
    m.open(f"/listings/{lid}")
    m.wait(".tn-facts", "detail: four key facts block (mock .facts)")


def test_detail_has_exactly_two_bottom_buttons_hen_xem_then_gui(h, mini):
    """P3: secondary 'Hẹn xem' (left) + main 'Gửi cho khách' (right)."""
    me = h.broker(9331)
    lid = h.listing(me, "DET")
    m = mini(me)
    open_detail(m, lid)
    got = bar_buttons(m)
    assert len(got) == 2, got
    assert got[0][0] == "secondary" and re.search(r"Hẹn xem", got[0][1]), got
    assert got[1][0] == "main" and re.search(r"Gửi cho khách", got[1][1]), got


def test_detail_hen_xem_opens_booking_form_with_this_listing(h, mini):
    me = h.broker(9332)
    lid = h.listing(me, "DETB")
    m = mini(me)
    open_detail(m, lid)
    m.tap(".actionbar__btn--secondary", "detail: Hẹn xem")
    assert m.path() == "/v2/viewings/new", m.path()      # pages-listings.js bookSheet -> /viewings/new


def test_detail_gui_cho_khach_goes_to_choose_client(h, mini):
    me = h.broker(9333)
    lid = h.listing(me, "DETS")
    m = mini(me)
    open_detail(m, lid)
    m.press_main("detail: send", expect="Gửi cho khách")
    assert m.path() == "/v2/send/clients" and query_of(m).get("ids") == lid, (m.path(), query_of(m))


def test_detail_call_button_calls_the_listing_phone(h, mini):
    me = h.broker(9334)
    lid = h.listing(me, "DETC")
    m = mini(me)
    open_detail(m, lid)
    btn = f'.tn-call[data-call="{OWNER_PHONE}"]'          # api.listing_detail phone = parsed primary_phone
    m.wait(btn, "detail: call button with the phone")
    m.page.evaluate("() => { window.__tel = []; window.__tg.haptics = []; TrueNestPlatform.openTel = p => { window.__tel.push(String(p)); return true; }; }")
    m.tap(btn, "detail: call")
    assert m.page.evaluate("() => window.__tel") == [OWNER_PHONE]
    assert any(x.startswith("impact") for x in m.tg()["haptics"]), m.tg()["haptics"]


def test_detail_has_no_landlord_row_or_market_line_without_fields(h, mini):
    """Updated for R2b (spec-r2b1.md 1.5): with no landlord_phone the 'Chủ nhà' row is drawn empty ('Chưa có',
    one tap to edit, no call button); the only call button is the post number's. No market line without data."""
    me = h.broker(9335)
    lid = h.listing(me, "DETN")
    m = mini(me)
    open_detail(m, lid)
    m.wait('[data-edit-field="landlord_phone"]', "detail: empty landlord row opens the edit form")
    assert m.count(".tn-call") == 1, m.count(".tn-call")
    assert m.count(f'.tn-call[data-call="{OWNER_PHONE}"]') == 1
    landlord = m.page.locator(VIEW + ' [data-edit-field="landlord_phone"]').first.inner_text()
    assert "Chủ nhà" in landlord and "Chưa có" in landlord, landlord
    assert m.count(".tn-mk") == 0                                   # market line element
    m.wait(".tn-dh .tn-dp", "detail: price block")
    assert "%" not in m.page.locator(VIEW + " .tn-dh").first.inner_text(), "no market percentage without its field"


def test_detail_has_four_facts_and_price_header(h, mini):
    me = h.broker(9339)
    lid = h.listing(me, "DETF4")
    m = mini(me)
    open_detail(m, lid)
    assert m.count(".tn-facts .tn-fact") == 4, m.count(".tn-facts .tn-fact")
    m.wait(".tn-dh .tn-dp", "detail: price inside the header block")
    assert re.search(r"\d", m.page.locator(VIEW + " .tn-dh .tn-dp").first.inner_text())


def test_detail_missing_count_opens_the_form_at_the_first_missing_field(h, mini):
    """Replaces the old banner 'Bổ sung' link (matchfix_b2 gate r3): 'Thiếu N mục' on Sửa thông tin carries
    data-edit-field of the first missing_required field and opens the form there."""
    me = h.broker(9340)
    lid = h.listing(me, "DETE")
    miss = api_detail(me, lid).get("missing_required") or []
    assert miss, "harness listing has missing fields (bathrooms, ...)"
    first = miss[0]["field"]
    m = mini(me)
    open_detail(m, lid)
    lack = f'[data-go="/listings/{lid}/edit"] .tn-lack[data-edit-field="{first}"]'
    m.wait(lack, "detail: Thiếu N mục on the Sửa thông tin row")
    m.tap(lack, "detail: tap Thiếu N mục")
    assert m.path() == f"/v2/listings/{lid}/edit", m.path()
    assert query_of(m).get("field") == first, query_of(m)


def test_detail_old_tiles_and_banner_are_gone_missing_count_on_edit_row(h, mini):
    me = h.broker(9336)
    lid = h.listing(me, "DETM")
    n_missing = len(api_detail(me, lid).get("missing_required") or [])
    m = mini(me)
    open_detail(m, lid)
    assert m.count("[data-tile], .tn-detail-actions, .tn-thumbstrip, .tn-banner--warn") == 0
    edit = f'[data-go="/listings/{lid}/edit"]'
    m.wait(edit, "detail: Sửa thông tin row")
    txt = m.page.locator(VIEW + " " + edit).first.inner_text()
    if n_missing:
        assert re.search(r"Thiếu\s*%d\b" % n_missing, txt), (n_missing, txt)
    else:
        assert "Thiếu" not in txt, txt


def test_detail_premium_match_row_shows_the_real_count(h, mini):
    import api
    me = h.broker(9337)
    lid = h.listing(me, "DETP")
    h.client(me, name="Lan")
    body, code = api.get_listing_clients(me, lid)
    assert code == 200 and body["count"] >= 1, body             # a real number, not 0 by default
    m = mini(me)
    open_detail(m, lid)
    row = f'[data-go="/listings/{lid}/clients"]'
    m.wait(row, "detail: Khách hợp row")
    m.page.wait_for_function("s => /\\d+\\s*khách/.test((document.querySelector(s) || {}).innerText || '')",
                             arg=VIEW + " " + row, timeout=4000)
    assert re.search(r"\b%d\s*khách" % body["count"], m.page.locator(VIEW + " " + row).first.inner_text())


def test_detail_free_sees_the_match_row_like_premium(h, mini):
    """Owner 05/11 (Q3), plan rules 30/10: Free reads matching clients on bot and web (gate auto_match = free).
    The detail page must not lock it: same row, same real count, no lock, no upgrade link."""
    import api
    me = h.broker(9338, tier="free")
    lid = h.listing(me, "DETF")
    h.client(me, name="Lan")
    body, code = api.get_listing_clients(me, lid)
    assert code == 200, body                                   # server: Free allowed (db/gate.py FEATURE_TIER)
    seen = []
    m = mini(me)
    m.page.on("request", lambda r: seen.append(urlparse(r.url).path))
    open_detail(m, lid)
    row = f'[data-go="/listings/{lid}/clients"]'
    m.wait(row, "detail free: Khách hợp row like Premium")
    m.page.wait_for_function("s => /\\d+\\s*khách/.test((document.querySelector(s) || {}).innerText || '')",
                             arg=VIEW + " " + row, timeout=4000)
    txt = m.page.locator(VIEW + " " + row).first.inner_text()
    assert re.search(r"\b%d\s*khách" % body["count"], txt), txt
    assert "Premium" not in txt and m.count("[data-match-locked]") == 0
    assert m.count('[data-go="/profile/upgrade"]') == 0
    assert [p for p in seen if p.endswith(f"/listing/{lid}/clients")], seen
    assert [k for k, _ in bar_buttons(m)] == ["secondary", "main"], bar_buttons(m)


# ============================================================ bốn trạng thái (CLAUDE.md B13)
def test_list_loading_skeleton_uses_row_shape(h, mini):
    """Loading state of the list draws row-shaped skeletons (role=status), not the old 153px cards."""
    me = h.broker(9341)
    h.listing(me, "SK")
    hold = {"on": True, "seen": 0}

    def slow(route):
        if hold["on"] and urlparse(route.request.url).path == "/api/listings":
            hold["seen"] += 1
            return True     # never answered: the page stays in its loading state
        return False
    m = mini(me, route_hook=slow)
    url = m.base + f"/v2/listings?demo=1&broker_id={me}"
    m.page.goto(url, wait_until="domcontentloaded")
    # R2b-2 item 5 (flaky fix 05/11): index.html loads 17 scripts in sequence before the app starts, so a fixed
    # 400 ms wait sometimes looked before the first render. Wait for the skeleton itself (attached is enough:
    # the rows are what is checked, not paint), then assert its shape. The list request is held forever, so
    # whatever is on screen is the loading state, never the loaded list.
    m.wait('[role="status"] .tn-cr--sk', "list loading skeleton", timeout=10000, visible=False)
    deadline = time.monotonic() + 3.0         # the route hook runs on the playwright side: poll, do not race it
    while not hold["seen"] and time.monotonic() < deadline:
        m.page.wait_for_timeout(50)
    assert hold["seen"] >= 1, "the held /api/listings request was never made: not the loading state"
    assert m.count('[role="status"] .tn-cr--sk') >= 3, m.page.locator(VIEW).inner_html()[:400]
    assert m.count(".tn-cr:not(.tn-cr--sk)") == 0, "a loaded row appeared while the list request was held"


def test_matches_401_has_no_bar_and_no_retry(h, mini):
    me = h.broker(9342)
    ids, cid = _matches_setup(h, me, n=1)

    def deny(route):
        if urlparse(route.request.url).path == "/api/send/listings":
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return True
        return False
    m = mini(me)
    # healthy first: pick boxes exist, so their absence below is the 401 state, not an old screen
    m.open(f"/clients/{cid}/matches")
    m.wait(f'.tn-sel[data-pick="{ids[0]}"]', "matches healthy: pick box")
    m.route_hook = deny            # one browser per test (a second sync_playwright fails in-process)
    m.open(f"/clients/{cid}/matches")
    m.wait('[role="alert"]', "matches 401 state")              # ui2.js errorState 401: alert, lock, no retry
    assert m.count("[data-retry]") == 0 and m.main_button() is None
    assert m.count(".tn-sel") == 0
