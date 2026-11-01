"""COMPARE round 4 acceptance (1/11/2026). Source: .coord/clientbot/compare-gate-verdict-r3.md

ACCEPTANCE FILE: written by the gate. Codex must not edit, rename, skip or xfail anything here.
Checks the meaning, not the exact sentence (G10).

ACCEPTED, NOT TESTED (said in the verdict, section 2): a broker name typed in words ("Linh chin khong nam", spelled
digits) and a bare handle that looks like a name ("Linh linh_tran90") still reach the renter. A deny list is never
closed; closing it needs a check when the broker sets the display name, outside this round.
"""
import re
import unicodedata

import pytest

from compare_harness import (  # noqa: F401
    L, T, M, H, MAIN, NAMES, LANGS, RENTER_TG, SON_TRA, app, broker_key, page_of, phone, prod, rw, vn_date,
)

ROUTE = "/api/renter/offers/"


def _cut_all_renter_api(route):
    if "/api/renter/" in route.request.url:
        route.abort()
        return True
    return False


# ---- 1. a retry that works leaves no old error ------------------------------------------------------------------

def test_a_retry_that_saves_removes_the_error_strip(app, rw, phone):
    rid, _, _ = rw.scene()
    first = broker_key(page_of(app, rid), NAMES[L])
    second = broker_key(page_of(app, rid), NAMES[T])
    seen = {"n": 0}

    def hook(route):
        if route.request.method == "POST" and "/contact" in route.request.url:
            seen["n"] += 1
            if seen["n"] == 1:
                route.abort()
                return True
        return False
    p = phone(hook=hook)
    p.open(rid)
    p.tick(first)
    p.tap(MAIN)
    p.tap("[data-confirm-send]")
    p.page.wait_for_timeout(300)
    assert p.count(".offers-save-error") == 1, "the first save really failed, the strip is the precondition"
    p.tap(".offers-save-error [data-retry]")
    p.tap("[data-confirm-send]")
    p.page.wait_for_timeout(400)
    assert len(rw.intents(rid)) == 1, "exactly one intent row after the retry"
    assert p.count(".offers-save-error") == 0, "saved, so no error strip may remain"
    p.tick(second)
    p.page.wait_for_timeout(200)
    assert p.count(".offers-save-error") == 0, "ticking on must not bring the old error back"


# ---- 2. broker display name -------------------------------------------------------------------------------------

def _name(value, lang="vi"):
    return prod("renter_offers").public_broker_name(value, lang)


def _digits(text):
    return [c for c in text if unicodedata.category(c) == "Nd"]


@pytest.mark.parametrize("typed", [
    "Linh (0905) 123456",
    "Linh ０９０５１２３４５６",     # full-width digits
    "Linh 0905 123 456",
    "Linh +84 905 123 456",
    "0905123456",
])
def test_no_digit_reaches_the_renter_from_a_broker_name(typed):
    out = _name(typed)
    assert not _digits(out), (typed, out)
    assert out.strip(), "never an empty name"


@pytest.mark.parametrize("typed,secret", [
    ("Linh Zalo: linhtran", "linhtran"),
    ("Linh Zalo: x", "x"),
    ("Linh fb:linhtran", "linhtran"),
    ("Linh ig:linh_shop", "linh_shop"),
    ("Linh tele linhbroker", "linhbroker"),
    ("Linh instagram linhbroker", "linhbroker"),
    ("Linh telegram linhbroker", "linhbroker"),
    ("Linh facebook linhbroker", "linhbroker"),
])
def test_no_account_name_reaches_the_renter_from_a_broker_name(typed, secret):
    out = _name(typed)
    assert secret not in out.split(), (typed, out)
    assert ":" not in out, (typed, out)
    assert "Linh" in out.split(), "the real name part stays"


@pytest.mark.parametrize("typed", ["Linh t.me/linh", "https://t.me/x", "fb.com/x", "Linh @linh", "Linh wa.me/84905"])
def test_a_link_in_a_broker_name_is_still_dropped(typed):
    out = _name(typed)
    assert not re.search(r"t\.me|fb\.com|wa\.me|https?|@", out), (typed, out)
    assert out.strip()


@pytest.mark.parametrize("typed", ["Linh", "Anh Tuấn", "Trần Thị Mỹ Hạnh", "Hùng Lê", "Linh Trần"])
def test_an_ordinary_name_is_kept_as_it_is(typed):
    assert _name(typed) == typed


# ---- 3. no network at all while opening -------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_main_screen_with_no_network_has_words_and_a_labelled_button(app, rw, phone, lang):
    rid, _, _ = rw.scene(lang=lang)
    p = phone(hook=_cut_all_renter_api, lang=lang)
    p.open(rid, wait=False)
    p.wait('[data-offers-state="network"]', state="attached")
    p.page.wait_for_timeout(200)
    # the message alone: the retry button's label must not count as the words of the screen
    assert p.text('[data-offers-state="network"] .offers-state p').strip(), "the failed screen has no words"
    buttons = p.visible('[data-offers-state="network"] [data-retry]')
    assert buttons, "a retry button must be shown"
    assert p.page.locator('[data-offers-state="network"] [data-retry]').nth(buttons[0]).inner_text().strip(), \
        "the retry button has no label"


@pytest.mark.parametrize("lang", LANGS)
def test_detail_screen_with_no_network_has_words_and_a_labelled_button(app, rw, phone, lang):
    rid, _, _ = rw.scene(lang=lang)
    p = phone(hook=_cut_all_renter_api, lang=lang)
    p.open(rid, tail="/home/abc", wait=False)
    p.wait('[data-offers-state="network"]', state="attached")
    p.page.wait_for_timeout(200)
    # the message alone: the retry button's label must not count as the words of the screen
    assert p.text('[data-offers-state="network"] .offers-state p').strip(), "the failed screen has no words"
    buttons = p.visible('[data-offers-state="network"] [data-retry]')
    assert buttons, "a retry button must be shown"
    assert p.page.locator('[data-offers-state="network"] [data-retry]').nth(buttons[0]).inner_text().strip(), \
        "the retry button has no label"


# ---- 4. the table keeps its sideways position -------------------------------------------------------------------

def test_ticking_in_a_far_column_keeps_the_table_where_it_is(app, rw, phone):
    ids = [rw.home(L if i < 3 else T, 11_000_000 + i * 100_000, building_name="Monarchy") for i in range(6)]
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"}, tg=RENTER_TG, lang="vi")
    mr = rw.mr_of(rid)
    rw.offer(L, mr, ids[:3])
    rw.offer(T, mr, ids[3:])
    p = phone()
    p.open(rid)
    p.to_view("compare")
    box = "document.querySelector('[data-compare-scroll]')"
    p.page.evaluate(f"()=>{{{box}.scrollLeft=600;}}")
    before = p.page.evaluate(f"()=>{box}.scrollLeft")
    assert before >= 300, "the table must really scroll for this test to mean anything"
    p.page.evaluate("()=>{const c=[...document.querySelectorAll('[data-compare-col] [data-select-broker]')];"
                    "c[c.length-1].click();}")
    p.page.wait_for_timeout(250)
    after = p.page.evaluate(f"()=>{box}.scrollLeft")
    assert abs(after - before) <= 4, (before, after)


# ---- 5. session lost while saving -------------------------------------------------------------------------------

def test_session_lost_on_save_leaves_no_bottom_button(app, rw, phone):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])

    def hook(route):
        if route.request.method == "POST" and "/contact" in route.request.url:
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return True
        return False
    p = phone(hook=hook)
    p.open(rid)
    p.tick(key)
    p.tap(MAIN)
    p.tap("[data-confirm-send]")
    p.page.wait_for_timeout(350)
    assert p.page.get_attribute("[data-offers-state]", "data-offers-state") == "session"
    assert p.main_button() is None, "an expired session may not keep an action button"


# ---- 6. old rows with text in a money field ---------------------------------------------------------------------

@pytest.mark.parametrize("fee", ["2tr", True])
def test_a_stored_text_fee_does_not_crash_the_detail(app, rw, fee):
    rid, _, lid = rw.one_home_request(L, building_name="Monarchy", management_fee=500_000)
    key = page_of(app, rid)["homes"][0]["key"]
    rw.set_parsed(lid, management_fee=fee)
    status, body = app.call("GET", ROUTE + rid + "/home/" + key, uid=RENTER_TG)
    assert status == 200, (status, body)
    assert str(body["home"]["fee_text"]).strip()


# ---- 7. the card follows sample D at 390 px ---------------------------------------------------------------------

def _cards(p, rid_page):
    out = []
    for h in rid_page["homes"]:
        sel = f'[data-view="brokers"] [data-home="{h["key"]}"]'
        shown = p.visible(sel)
        assert shown, f"card of {h['key']} not visible"
        out.append((h, p.page.locator(sel).nth(shown[0])))
    return out


@pytest.mark.parametrize("lang", ["vi", "ru"])
def test_cards_are_one_horizontal_row_per_home_like_sample_d(app, rw, phone, lang):
    rid, _, _ = rw.scene(lang=lang)
    pg = page_of(app, rid)
    p = phone(lang=lang)
    p.open(rid)
    p.wait("[data-broker]")
    cards = _cards(p, pg)
    boxes = {}
    for h, loc in cards:
        box = loc.bounding_box()
        boxes[h["key"]] = box
        assert box["width"] >= 390 - 2 * 24, ("one home per row means a full-width row", box)
        assert box["height"] <= 96, ("a row, not a tall tile", box)
        text = loc.inner_text()
        assert "›" in text or loc.locator('[class*="chev"], [data-chevron]').count(), "the arrow is missing"
        assert "Sơn Trà" in text, "the area is on the card"
        photo = loc.locator('[class*="photo"]').first
        pb = photo.bounding_box()
        assert 44 <= pb["width"] <= 60 and 44 <= pb["height"] <= 60, ("photo about 52 px", pb)
        # nothing inside spills past the card on the right, the card does not scroll sideways
        assert loc.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "the card scrolls sideways"
        spill = loc.evaluate("""el => { const r = el.getBoundingClientRect();
          return [...el.querySelectorAll('*')].filter(c => c.getBoundingClientRect().width > 0
            && c.getBoundingClientRect().right > r.right + 1).length; }""")
        assert spill == 0, "something inside the card runs past its right edge"
    # no two homes of the same broker share a row
    for blk in p.page.locator("[data-broker]").all():
        ys = blk.evaluate("""el => [...el.querySelectorAll('[data-home]')].map(c => Math.round(c.getBoundingClientRect().top))""")
        assert len(set(ys)) == len(ys), ("two cards on one row", ys)
    assert p.page_width() <= 390


@pytest.mark.parametrize("lang", ["vi", "ru"])
def test_the_fit_reason_is_whole_and_inside_its_card(app, rw, phone, lang):
    rid, _, _ = rw.scene(lang=lang)
    pg = page_of(app, rid)
    with_reason = [h for h in pg["homes"] if h.get("fit_reason_text")]
    assert with_reason, "the scene must contain a home with a reason"
    p = phone(lang=lang)
    p.open(rid)
    p.wait("[data-broker]")
    for h, loc in _cards(p, pg):
        if not h.get("fit_reason_text"):
            continue
        text = " ".join(loc.inner_text().split())
        assert " ".join(h["fit_reason_text"].split()) in text, (h["fit_reason_text"], text)
        assert pg and loc.evaluate("el => el.scrollWidth <= el.clientWidth + 1")


# ---- 8. small things --------------------------------------------------------------------------------------------

def test_russian_plural_of_homes_in_a_broker_block(app, rw):
    rid, _, _ = rw.scene(lang="ru")
    brokers = {b["name"]: b["meta_text"] for b in page_of(app, rid)["brokers"]}
    assert brokers[NAMES[L]].startswith("2 объекта"), brokers[NAMES[L]]       # Linh holds two homes
    assert brokers[NAMES[T]].startswith("1 объект") and not brokers[NAMES[T]].startswith("1 объектов"), brokers[NAMES[T]]


def test_electricity_and_water_come_with_a_unit(app, rw):
    rid, _, lid = rw.one_home_request(L, building_name="Monarchy", electricity_price=3500, water_price=20000)
    key = page_of(app, rid)["homes"][0]["key"]
    status, body = app.call("GET", ROUTE + rid + "/home/" + key, uid=RENTER_TG)
    assert status == 200, body
    for field, number in (("electric_text", "3500"), ("water_text", "20000")):
        text = body["home"][field]
        digits = re.sub(r"\D", "", text)
        assert digits == number, (field, text)
        assert re.search(r"\d\s*[^\d\s.,]", text) or re.search(r"[^\d\s.,]\s*\d", text), \
            (field, "a bare number has no unit", text)


def test_a_missing_bathroom_count_prints_no_dash_wc(app, rw):
    rid, _, _ = rw.one_home_request(L, building_name="Monarchy", bedrooms=2)
    pg = page_of(app, rid)
    status, body = app.call("GET", ROUTE + rid + "/home/" + pg["homes"][0]["key"], uid=RENTER_TG)
    assert status == 200, body
    for text in (pg["homes"][0].get("rooms_text", ""), body["home"].get("rooms_text", "")):
        assert text.strip(), "rooms text still says the bedrooms"
        assert "— WC" not in text and "— WC" not in text, text
