"""POL1 - small clean-ups after the RENTERUI3/4/5 gates (owner approved the clean-up direction 10/11/2026).
Spec: _spec_pol1.md. Meaning, not markup (G10): what shows, where, how big, which language.
"""
import pytest

from pol1_harness import (L, M, T, app, one_booking_two_waiting, open_booked, phone, prod, rect, rt, rw,  # noqa: F401
                          stage, two_bookings)
import rui3_harness as r3
import rui5_harness as r5

LANGS = ("en", "vi", "ru", "zh", "ko")


def _texts(app, lang="vi"):
    status, body = app.call("GET", "/api/renter/schedule-texts/" + lang)
    assert status == 200, (status, body)
    return body["texts"]


def _abort(part, method="GET"):
    def hook(route):
        if part in route.request.url and route.request.method == method:
            route.abort()
            return True
        return False
    return hook


# ============================================================ 1. lane 4: booked subtitle, schedule gap, A20 at 700px

def test_p1_waiting_only_booked_screen_does_not_say_times_are_confirmed(app, rw, phone):
    s = stage(app, rw, uids=(L, T, M))            # three brokers asked, nobody confirmed
    t = _texts(app)
    p = phone()
    p.go("/v2/booked/" + s.rid, "[data-booked-page][data-booked-state='ready']")
    assert p.count("[data-booking]") == 0 and p.count("[data-waiting]") == 3, "control: waiting list only"
    sub = p.page.locator("[data-booked-page] .booked-head p").first.inner_text().strip()
    assert sub and sub != t["booked_subtitle"].strip(), ("P1: subtitle claims confirmed times with none confirmed", sub)
    assert sub == t["booked_subtitle_waiting"].strip(), ("P1: waiting-only subtitle", sub)


def test_p1_with_a_booking_the_subtitle_stays_the_confirmed_one(app, rw, phone):
    s = two_bookings(app, rw)
    t = _texts(app)
    p = phone()
    p.go("/v2/booked/" + s.rid, "[data-booked-page][data-booked-state='ready']")
    sub = p.page.locator("[data-booked-page] .booked-head p").first.inner_text().strip()
    assert sub == t["booked_subtitle"].strip(), sub


def test_p1_waiting_subtitle_exists_in_five_languages_and_differs_from_the_confirmed_one():
    seen = set()
    for lang in LANGS:
        w = (rt().get("booked_subtitle_waiting", lang) or "").strip()
        c = (rt().get("booked_subtitle", lang) or "").strip()
        assert w and w != c, ("P1 text", lang)
        seen.add(w)
    assert len(seen) == 5, "P1: five different translations"


def test_p1_schedule_page_leaves_no_big_blank_under_its_last_note(app, rw, phone):
    s = stage(app, rw, uids=(L, T, M))
    p = phone()
    p.schedule(s.rid)
    p.page.wait_for_timeout(600)
    p.page.evaluate("document.scrollingElement.scrollTop = 99999")
    p.page.wait_for_timeout(600)
    gap = p.page.evaluate("""() => { const last = document.querySelector('.schedule-bottom-note');
        const fixed = document.querySelector('[data-share-note]');
        return fixed.getBoundingClientRect().top - last.getBoundingClientRect().bottom; }""")
    assert 0 <= gap <= 48, ("P1: blank gap between the last note and the fixed share note at the end of the page", gap)


@pytest.mark.parametrize("height", [844, 700])
def test_p1_a20_nearest_card_answers_inside_the_real_first_frame(app, rw, phone, height):
    s = two_bookings(app, rw)
    p = phone()
    p.page.set_viewport_size({"width": 390, "height": height})
    open_booked(p, s.rid, "ready")
    frame = p.page.evaluate("window.innerHeight")
    assert frame == height
    first = f'[data-booking="{s.key[T]}"]'
    assert rect(p, first + " [data-booking-time]")["bottom"] <= frame
    assert rect(p, first + " [data-call]")["bottom"] <= frame, ("A20: the Call button below the first frame", height)


# ============================================================ 2. lane 3: compare glance + pick size

def test_p2_cheapest_tile_names_the_broker(app, rw, phone):
    rid, page, p = r3.open_compare(app, rw, phone)
    cheap = [h for h in page["homes"] if h["key"] == page["best"]["price"][0]][0]
    tile = p.page.locator("[data-glance-item='price']").first.inner_text()
    assert cheap["broker_name"] in tile, ("P2: cheapest tile has no broker name", tile)
    assert cheap["title"] in tile and cheap["price_text"] in tile


def test_p2_pick_button_on_the_compare_card_is_at_least_32px(app, rw, phone):
    rid, page, p = r3.open_compare(app, rw, phone)
    sizes = p.page.evaluate("""() => [...document.querySelectorAll('[data-view=compare] [data-select-home]')].map(e => {
        const r = e.getBoundingClientRect(); return [r.width, r.height]; })""")
    assert sizes, "control: pick buttons exist"
    assert all(w >= 32 and h >= 32 for w, h in sizes), ("P2: pick button smaller than 32px", sizes)


def test_p2_the_glance_still_fits_the_first_frame_with_the_broker_line(app, rw, phone):
    rid, page, p = r3.open_compare(app, rw, phone)
    bottom = p.page.locator("[data-glance]").first.evaluate("e => e.getBoundingClientRect().bottom")
    assert bottom <= 300, bottom


# ============================================================ 3. shared Offers page

def _modify_offers(modify):
    def hook(route):
        url = route.request.url
        if "/api/renter/offers/" in url and "/home/" not in url and route.request.method == "GET":
            resp = route.fetch()
            body = resp.json()
            modify(body)
            route.fulfill(response=resp, json=body)
            return True
        return False
    return hook


def test_p3_no_area_to_filter_means_no_area_chip(app, rw, phone):
    rid, _, _ = rw.scene(lang="vi")
    p = phone(lang="vi", hook=_modify_offers(lambda b: b.setdefault("filters", {}).update({"areas": []})))
    p.open(rid)
    p.wait("[data-view='list']")
    assert p.count("[data-filter-open]") == 0, "P3 (CHIPS 16/11): the Area / price boxes are gone"
    assert p.count("[data-offers-fbar] [data-chip='all']") == 1, "control: the All chip stays"


def test_p3_a_filter_row_with_nothing_in_it_is_not_drawn(app, rw, phone):
    rid, _, _ = rw.scene(lang="vi")
    p = phone(lang="vi", hook=_modify_offers(lambda b: b.setdefault("filters", {}).update({"areas": []})))
    p.open(rid)
    p.wait("[data-view='list']")
    rows = p.page.evaluate("""() => [...document.querySelectorAll('[data-offers-page] .offers-toolbar')]
        .map(r => r.querySelectorAll('[data-chip]').length)""")
    assert all(n > 0 for n in rows), ("P3: a filter row with no control inside", rows)


def test_p3_inline_save_error_text_is_centred_on_the_retry_button_without_an_orphan(app, rw, phone):
    rid, _, _ = rw.scene(lang="vi")
    p = phone(lang="vi", hook=_abort("/shortlist", "POST"))
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap("[data-select-home]", index=0)
    # MOCKB 15/11: the bar now holds Compare (secondary) first, so the save button is the main one.
    p.tap(".actionbar[data-chrome] .actionbar__btn--main")
    p.wait("[data-offers-page] .offers-save-error")
    m = p.page.evaluate("""() => { const box = document.querySelector('.offers-save-error');
        const btn = box.querySelector('button'); const w = document.createTreeWalker(box, 4); const lines = [];
        while (w.nextNode()) { if (!w.currentNode.textContent.trim()) continue; const r = document.createRange();
          r.selectNodeContents(w.currentNode); for (const q of r.getClientRects()) lines.push({top: q.top, bottom: q.bottom, width: q.width}); }
        const b = btn.getBoundingClientRect(); const top = Math.min(...lines.map(l => l.top)), bot = Math.max(...lines.map(l => l.bottom));
        const rows = {}; lines.forEach(l => { rows[Math.round(l.top)] = (rows[Math.round(l.top)] || 0) + l.width; });
        return {textMid: (top + bot) / 2, btnMid: (b.top + b.bottom) / 2, widths: Object.values(rows)}; }""")
    assert abs(m["textMid"] - m["btnMid"]) <= 2, ("P3: error text not centred on the retry button", m)
    if len(m["widths"]) > 1:
        assert min(m["widths"]) >= 0.35 * max(m["widths"]), ("P3: one word left alone on the last line", m)


def test_p3_loading_uses_skeleton_blocks_and_no_stray_text(app, rw, phone):
    rid, _, _ = rw.scene(lang="vi")
    p = phone(lang="vi", hook=lambda r: "/api/renter/offers/" in r.request.url and r.request.method == "GET")
    p.page.goto(p.base + "/v2/offers/" + rid.replace(":", "%3A"), wait_until="domcontentloaded")
    p.wait("[data-offers-state='loading']")
    assert p.count("[data-offers-state='loading'] [data-skeleton]") >= 3, "P3: loading is a skeleton, like the other screens"
    stray = p.page.evaluate("""() => { const main = document.querySelector('[data-offers-state=loading]');
        const w = document.createTreeWalker(main, 4); const out = [];
        while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim()) continue; const e = n.parentElement;
          const r = e.getBoundingClientRect(); if (r.width > 4 && r.height > 4) out.push(n.textContent.trim()); }
        return out; }""")
    assert stray == [], ("P3: visible bare text beside the skeleton", stray)
    first = p.page.locator("[data-offers-state='loading'] [data-skeleton]").first.evaluate("e => e.getBoundingClientRect().top")
    assert first <= 40, ("P3: skeleton starts at the page top, no text line above", first)


# ============================================================ 4. lane 5 leftovers

def _tap_main(p):
    """RENTERFIX4: keep/drop on /v2/kept are the drawn bottom buttons."""
    p.page.locator(r5.MAIN).nth(p.visible(r5.MAIN)[0]).click()


def test_p4_kept_page_choice_network_error_unlocks_and_tells(app, rw, phone):
    s = r5.booked(app, rw)
    r5.end_closed(rw, s.rid)
    p = phone(hook=_abort("/api/renter/kept/", "POST"))
    r5.go(p, "/v2/kept/" + s.rid, "[data-kept-page][data-kept-state='ready']")
    p.page.wait_for_function("() => document.querySelector('.actionbar[data-chrome]')")
    _tap_main(p)
    p.page.wait_for_timeout(1000)
    assert len(p.visible(r5.MAIN)) == 1 and len(p.visible(".actionbar[data-chrome] .actionbar__btn--secondary")) == 1
    locked = p.page.evaluate("() => [...document.querySelectorAll('.actionbar[data-chrome] button')].filter(b => b.disabled).length")
    assert locked == 0, ("P4: a choice stays locked after a network error", locked)
    told = p.page.evaluate("""() => [...document.querySelectorAll('#toast, [data-keep-error]')].some(e => {
        const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && (e.innerText || '').trim(); })""")
    assert told, "P4: kept page shows no error after a failed save"


def test_p4_kept_page_second_tap_after_an_error_saves_the_choice(app, rw, phone):
    s = r5.booked(app, rw)
    r5.end_closed(rw, s.rid)
    state = {"fail": True}

    def hook(route):
        if "/api/renter/kept/" in route.request.url and route.request.method == "POST" and state["fail"]:
            state["fail"] = False
            route.abort()
            return True
        return False
    p = phone(hook=hook)
    r5.go(p, "/v2/kept/" + s.rid, "[data-kept-page][data-kept-state='ready']")
    _tap_main(p)
    p.page.wait_for_timeout(800)
    _tap_main(p)
    p.page.wait_for_timeout(800)
    assert len(p.visible(r5.MAIN)) == 0, "P4: second try saves the choice"


@pytest.mark.parametrize("lang", ["vi", "ru", "zh"])
def test_p4_empty_privacy_for_a_renter_without_request_speaks_the_renter_language(app, rw, phone, lang):
    p = phone(lang=lang)
    r5.go(p, "/v2/me/privacy", "[data-privacy-page][data-privacy-state='empty']")
    got = p.page.locator("[data-privacy-page] [data-state-block]").first.inner_text()
    want = prod("renter.renter_text").hub_texts(lang)
    assert want["hub_empty_body"].strip() in got and want["hub_empty_title"].strip() in got, (lang, got)
    assert prod("renter.renter_text").hub_texts("en")["hub_empty_body"].strip() not in got
