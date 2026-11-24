"""RENTERUI4 - renter "Book viewings" (Dat lich) and "Booked viewings" (Lich da dat) on mock B (Opus round 0, 08/11/2026).

Rule R21: Codex must not edit, rename, skip or xfail anything in this file. Spec: _spec_renterui4.md.
Mock: UI/mock-renter-2026-11-08/d/s9-schedule-B.html and d/s10-booked-B.html (approved 08/11, direction B).

Owner decisions 08/11/2026 encoded here (spec section 1):
  D1 "Booked viewings" is its own screen (/v2/booked/<rid>, startapp bk_<12 hex>); "Book viewings" only picks free hours.
  D2 the booked screen has no bottom bar; each booking card has Call (full number) + "Can't make it" (showConfirm first).
  D3 no map and no meeting point in this lot.
  D4 read-only "waiting for the broker to fix a time" list (one row per broker, N free hours sent) on the booked screen,
     shown instead of the empty state when nothing is fixed yet; "Book viewings" keeps phone + channel (CB3), gains the
     list of homes to view (photo, price, broker) at the top, a 7 days x 3 parts board that is always open, one number
     only = the chosen hours on the send button; locked state and the "cannot be asked again" error stay; the two S8
     lists open on the booking card (questions folded to 3 + "see all 7"); nearest viewing first; four states.

Meaning, not markup (G10): rows in the database, the API answers, and the real pages in Chromium at 390x844. Data
attributes are the DOM contract of spec section 5; class names are free.
"""
import re

import pytest

from rui4_harness import (BAR_BTN, BOOKED_API, BOOKED_PAGE, BOOKED_STATE, BROKER_TOKEN, CARDS_JS, CONFIRM_SPY, DARK,
                          DAY_AFTER, FIRST_FRAME, L, M, MAIN, NAMES, OTHER_TG, PHONES, RENTER_TG, ROOT, SCHED_READY, SHADOWS_JS,
                          T, TEL_SPY, TOMORROW, V2, back_visible, booked, booked_ok, decline, digits, free_for,
                          get_booked, home_keys, one_booking_two_waiting, open_booked, page_of, pick_homes, prod, rect,
                          rt, shown_texts, stage, two_bookings, vn_ts)
from rui4_harness import app, phone, rw  # noqa: F401  (fixtures)



def offers_home(page, key):
    found = [h for h in page["homes"] if h["key"] == key]
    assert len(found) == 1, key
    return found[0]


def renter_cancel(app, rid, key):
    return app.call("POST", "/api/renter/schedule/" + rid + "/cancel", uid=RENTER_TG, body={"key": key})


def wait_ready(p, rid):
    open_booked(p, rid, "ready")


def hang(url_part):
    def hook(route):
        return url_part in route.request.url and route.request.method == "GET"
    return hook


# ================================================================ B1 the booked answer (domain + API)

def test_b1_bookings_are_nearest_first_with_the_full_number_and_that_brokers_homes(app, rw):
    s = two_bookings(app, rw)
    body = booked_ok(app, s.rid)
    items = body.get("bookings")
    assert isinstance(items, list) and [b.get("key") for b in items] == [s.key[T], s.key[L]], \
        "Tuan (tomorrow 09:00) comes before Linh (tomorrow 14:00)"
    for item, uid, slot in ((items[0], T, vn_ts(1, 9)), (items[1], L, vn_ts(1, 14))):
        assert item.get("broker_name") == NAMES[uid] and item.get("broker_phone") == PHONES[uid]
        assert item.get("slot_at") == slot
        keys = home_keys(s.page, uid)
        homes = item.get("homes") or []
        assert [h.get("key") for h in homes] == keys, "every shortlisted home of that broker, offers keys"
        for home in homes:
            want = offers_home(s.page, home["key"])
            assert home.get("title") == want["title"] and home.get("price_text") == want["price_text"]
            assert bool(home.get("thumb")) == bool(want["thumb"]), "a photo when offers has one"


def test_b1_waiting_rows_count_the_hours_each_broker_can_still_pick(app, rw):
    s = one_booking_two_waiting(app, rw)
    body = booked_ok(app, s.rid)
    rows = {r.get("key"): r for r in body.get("waiting") or []}
    assert set(rows) == {s.key[T], s.key[M]}, "one row per broker still asked; Linh is booked, not waiting"
    for uid in (T, M):
        row = rows[s.key[uid]]
        n = free_for(app, s.rid, uid)
        assert n == 3, "Linh holds 09:00, so 09:00 is taken for the others; 10:00, 14:00 and day-2 09:00 stay"
        assert row.get("broker_name") == NAMES[uid]
        assert row.get("sent_count") == n, "N = the broker screen's own 'free' count (one rule)"
        assert row.get("homes_count") == len(home_keys(s.page, uid))
    flat = str(body.get("waiting"))
    assert PHONES[T] not in flat and PHONES[M] not in flat, "no number before the time is fixed"


def test_b1_a_declined_or_cancelled_broker_leaves_both_lists(app, rw):
    s = one_booking_two_waiting(app, rw)
    assert decline(app, s.rid, M)[0] == 200
    assert renter_cancel(app, s.rid, s.key[L])[0] == 200
    body = booked_ok(app, s.rid)
    assert [r.get("key") for r in body.get("waiting") or []] == [s.key[T]]
    assert body.get("bookings") == []


def test_b1_a_viewing_whose_hour_has_passed_is_not_listed(app, rw):
    s = booked(app, rw, uids=(L,), slot=vn_ts(1, 9))
    assert [b.get("slot_at") for b in booked_ok(app, s.rid).get("bookings") or []] == [vn_ts(1, 9)]
    rw.at(1, 9, 1)
    assert booked_ok(app, s.rid).get("bookings") == [], "same rule as GET schedule bookings: slot_at >= now"


def test_b1_only_the_renter_who_owns_the_request_reads_it(app, rw):
    s = booked(app, rw)
    assert get_booked(app, s.rid)[0] == 200
    status, body = get_booked(app, s.rid, uid=OTHER_TG)
    assert status == 404 and PHONES[L] not in str(body)
    status, body = get_booked(app, s.rid, uid=L, token=BROKER_TOKEN)
    assert status != 200 and PHONES[L] not in str(body)


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_b1_the_pack_is_the_s8_function_in_the_request_language(app, rw, lang):
    s = booked(app, rw, lang=lang)
    body = booked_ok(app, s.rid)
    want = prod("renter.renter_prep").build_texts(lang, "schedule:tips")
    tips = body.get("viewing_tips") or {}
    assert tips.get("questions") == want["questions"] and len(want["questions"]) == 7
    assert tips.get("checks") == want["checks"] and len(want["checks"]) == 4
    assert tips.get("questions_head") == want["questions_head"]
    assert body.get("lang") == lang


# ================================================================ B2 the booked screen

def test_b2_own_route_with_back_and_no_bottom_bar(app, rw, phone):
    s = two_bookings(app, rw)
    p = phone()
    wait_ready(p, s.rid)
    assert back_visible(p), "a sub-screen shows Telegram's BackButton"
    p.page.wait_for_timeout(300)
    assert p.visible(BAR_BTN) == [], "D2: no bottom button on the booked screen"
    assert p.count(BOOKED_PAGE + "[data-renter]") == 1, "renter frame marker on the screen root"
    assert "/v2/booked/" in p.page.url


def test_b2_startapp_code_opens_the_booked_screen(app, rw, phone):
    s = booked(app, rw)
    assert s.rid.startswith("rr:")
    p = phone(start="bk_" + s.rid[3:])
    p.open_root()
    p.wait(BOOKED_STATE.format("ready"))
    assert p.count("[data-booking]") == 1


def test_b2_cards_nearest_first_with_time_broker_full_number_and_homes(app, rw, phone):
    s = two_bookings(app, rw)
    p = phone()
    wait_ready(p, s.rid)
    loc = p.page.locator("[data-booking]")
    assert [loc.nth(i).get_attribute("data-booking") for i in range(loc.count())] == [s.key[T], s.key[L]]
    for i, uid, hour in ((0, T, "09:00"), (1, L, "14:00")):
        card = loc.nth(i).inner_text()
        assert hour in card and ("04/11" in card or "4/11" in card), card
        assert NAMES[uid] in card and PHONES[uid] in card, "D2: the number is shown in full"
        for key in home_keys(s.page, uid):
            home = offers_home(s.page, key)
            assert home["title"] in card and home["price_text"] in card
        assert loc.nth(i).locator(f'[data-call="{PHONES[uid]}"]').count() == 1
        assert loc.nth(i).locator(f'[data-cancel-booking="{s.key[uid]}"]').count() == 1
    text = p.text(BOOKED_PAGE)
    for gone in ("Approximate area", "Khu vực gần đúng", "sảnh", "lobby"):
        assert gone not in text, "D3: no map and no meeting point"
    assert p.count("img[src*='maps.googleapis'], [data-map], .mapcard") == 0


@pytest.mark.parametrize("height", [844, 700])   # POL1: A20 survived at 844; a 700 px phone shows the block above the card
def test_b2_the_nearest_card_answers_when_who_and_call_in_the_first_frame(app, rw, phone, height):
    s = two_bookings(app, rw)
    p = phone()
    p.page.set_viewport_size({"width": 390, "height": height})
    FIRST_FRAME = height
    wait_ready(p, s.rid)
    first = f'[data-booking="{s.key[T]}"]'
    assert p.count(first + " [data-booking-time]") == 1
    assert rect(p, first + " [data-booking-time]")["bottom"] <= FIRST_FRAME
    assert rect(p, first + f' [data-call="{PHONES[T]}"]')["bottom"] <= FIRST_FRAME
    phone_at = p.page.evaluate("""(n) => { const w = document.createTreeWalker(document.querySelector('[data-booking]'), 4);
        while (w.nextNode()) { if (w.currentNode.textContent.includes(n)) { const r = document.createRange();
          r.selectNodeContents(w.currentNode); return r.getBoundingClientRect().bottom; } } return 1e9; }""", PHONES[T])
    assert phone_at <= FIRST_FRAME


def test_b2_call_dials_the_full_number_through_the_platform(app, rw, phone):
    s = two_bookings(app, rw)
    p = phone()
    wait_ready(p, s.rid)
    p.page.evaluate(TEL_SPY)
    p.tap(f'[data-booking="{s.key[T]}"] [data-call]')
    assert p.page.evaluate("window.__tel") == [PHONES[T]]


def test_b2_cant_go_asks_first_then_cancels_only_that_booking(app, rw, phone):
    s = two_bookings(app, rw)
    p = phone()
    p.page.add_init_script(CONFIRM_SPY % "true")
    wait_ready(p, s.rid)
    p.tap(f'[data-cancel-booking="{s.key[T]}"]')
    p.wait(f'[data-booking="{s.key[T]}"]', state="detached")
    assert p.page.evaluate("window.__confirms") == [rt().get("schedule_cancel_confirm", "vi")]
    assert rw.intent(s.rid, T)["status"] == "cancelled" and rw.intent(s.rid, L)["status"] == "booked"
    assert p.count(f'[data-booking="{s.key[L]}"]') == 1
    assert len(rw.asks(T, kind="renter_viewing_cancelled")) == 1


def test_b2_saying_no_keeps_the_booking(app, rw, phone):
    s = two_bookings(app, rw)
    p = phone()
    p.page.add_init_script(CONFIRM_SPY % "false")
    wait_ready(p, s.rid)
    p.tap(f'[data-cancel-booking="{s.key[T]}"]')
    p.page.wait_for_timeout(300)
    assert p.page.evaluate("window.__confirms"), "showConfirm was asked"
    assert rw.intent(s.rid, T)["status"] == "booked" and p.count(f'[data-booking="{s.key[T]}"]') == 1
    assert rw.asks(T, kind="renter_viewing_cancelled") == []


def test_b2_a_failed_cancel_is_told_and_the_card_stays(app, rw, phone):
    s = two_bookings(app, rw)

    def fail(route):
        if route.request.method == "POST" and route.request.url.split("?")[0].endswith("/cancel"):
            route.fulfill(status=409, content_type="application/json", body='{"error": "cancel_failed"}')
            return True
        return False
    p = phone(hook=fail)
    p.page.add_init_script(CONFIRM_SPY % "true")
    wait_ready(p, s.rid)
    p.tap(f'[data-cancel-booking="{s.key[T]}"]')
    p.wait('[data-booked-error][role="alert"]')
    assert rt().get("schedule_error_send", "vi") in p.text("[data-booked-error]")
    assert p.count(f'[data-booking="{s.key[T]}"]') == 1 and rw.intent(s.rid, T)["status"] == "booked"


def test_b2_waiting_list_one_read_only_row_per_broker_with_hours_sent(app, rw, phone):
    s = one_booking_two_waiting(app, rw)
    n = free_for(app, s.rid, T)
    p = phone()
    wait_ready(p, s.rid)
    rows = p.page.locator("[data-waiting]")
    assert sorted(rows.nth(i).get_attribute("data-waiting") for i in range(rows.count())) == sorted([s.key[T], s.key[M]])
    for uid in (T, M):
        row = p.page.locator(f'[data-waiting="{s.key[uid]}"]')
        text = row.inner_text()
        assert NAMES[uid] in text and n in digits(text), text
        assert len(home_keys(s.page, uid)) in digits(text), "how many homes this broker will show"
        assert PHONES[uid] not in text
        assert row.locator("button, a, [data-go], [data-call]").count() == 0, "D4: read-only"
    assert p.count("[data-booking]") == 1


def test_b2_nothing_fixed_yet_shows_the_waiting_list_not_the_empty_state(app, rw, phone):
    s = stage(app, rw, uids=(L, T))
    p = phone()
    wait_ready(p, s.rid)
    assert p.count("[data-waiting]") == 2 and p.count("[data-booking]") == 0
    assert p.count(BOOKED_STATE.format("empty")) == 0


def test_b2_the_s8_lists_are_open_on_the_nearest_card_questions_folded_to_three(app, rw, phone):
    s = two_bookings(app, rw)
    tips = prod("renter.renter_prep").build_texts("vi", "schedule:tips")
    p = phone()
    wait_ready(p, s.rid)
    assert p.count("[data-pack]") == 1, "one pack, not repeated on every card"
    assert p.count(f'[data-booking="{s.key[T]}"] [data-pack]') == 1, "on the nearest card"
    pack = f'[data-booking="{s.key[T]}"] [data-pack]'
    assert tips["questions_head"].rstrip(":") in p.text(pack)
    shown = shown_texts(p, pack + " [data-pack-question]")
    assert len(shown) == 3 and all(q in t for q, t in zip(tips["questions"][:3], shown)), shown
    checks = shown_texts(p, pack + " [data-pack-check]")
    assert len(checks) == 4 and all(c in t for c, t in zip(tips["checks"], checks)), "the 30-minute list is open too"
    p.tap(pack + " [data-pack-more]")
    shown = shown_texts(p, pack + " [data-pack-question]")
    assert len(shown) == 7 and all(q in t for q, t in zip(tips["questions"], shown))


def test_b2_loading_is_a_skeleton_without_a_bar(app, rw, phone):
    s = booked(app, rw)
    p = phone(hook=hang(BOOKED_API))
    open_booked(p, s.rid, "loading")
    assert p.count(BOOKED_STATE.format("loading") + " .skels .skel") >= 1
    assert p.visible(BAR_BTN) == []


def test_b2_empty_leads_to_picking_free_hours(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    p = phone()
    open_booked(p, rid, "empty")
    state = BOOKED_STATE.format("empty")
    assert p.count(state + " svg") >= 1 and p.count(state + " h2") >= 1
    assert p.count("[data-retry]") == 0 and p.visible(BAR_BTN) == []
    p.tap(state + " [data-go-schedule]")
    p.wait(SCHED_READY)
    assert "/schedule/" in p.page.url


def test_b2_network_error_retries(app, rw, phone):
    s = booked(app, rw)
    down = {"on": True}

    def hook(route):
        if BOOKED_API in route.request.url and down["on"]:
            route.abort()
            return True
        return False
    p = phone(hook=hook)
    open_booked(p, s.rid, "error")
    down["on"] = False
    p.tap("[data-retry]")
    p.wait(BOOKED_STATE.format("ready"))
    assert p.count("[data-booking]") == 1


def test_b2_session_state_says_open_again_without_retry(app, rw, phone):
    s = booked(app, rw)
    p = phone(token=BROKER_TOKEN)
    open_booked(p, s.rid, "session")
    state = BOOKED_STATE.format("session")
    assert p.count(state + " svg") >= 1 and "mở lại" in p.text(state)
    assert p.count(state + " [data-retry]") == 0 and p.count("[data-booking]") == 0
    assert PHONES[L] not in p.text()


def test_b2_closed_request_is_locked_with_no_cards(app, rw, phone):
    s = booked(app, rw)
    rw.rules.close_request_for(9100001, s.rid, rw.clock.t)
    p = phone()
    open_booked(p, s.rid, "locked")
    assert rt().get("schedule_locked", "vi") in p.text(BOOKED_STATE.format("locked"))
    assert p.count("[data-booking]") == 0 and p.count("[data-cancel-booking]") == 0


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_b2_flat_no_shadow_no_card_inside_a_card(app, rw, phone, scheme):
    s = two_bookings(app, rw)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    wait_ready(p, s.rid)
    assert p.page.evaluate(SHADOWS_JS, BOOKED_PAGE) == []
    cards = p.page.evaluate(CARDS_JS, BOOKED_PAGE)
    assert "error" not in cards and cards["nested"] == [], cards
    assert p.page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)") <= 390


# ================================================================ S the Book viewings screen

def schedule_ready(app, rw, phone, uids=(L, T)):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, *uids)
    p = phone()
    p.schedule(rid, SCHED_READY)
    return rid, p


def test_s1_book_viewings_only_picks_hours_no_booking_cards_and_links_to_booked(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    p.schedule(s.rid, SCHED_READY)
    for gone in ("[data-booking]", "[data-cancel-booking]", "[data-pack]", "[data-viewing-tips]", "[data-call]"):
        assert p.count(gone) == 0, gone
    assert PHONES[L] not in p.text("[data-schedule-page]"), "the fixed viewing lives on the booked screen"
    p.tap("[data-booked-link]")
    p.wait(BOOKED_STATE.format("ready"))
    assert "/booked/" in p.page.url and p.count("[data-booking]") == 1


def test_s2_the_homes_to_view_head_the_screen_with_photo_price_and_broker(app, rw, phone):
    rid, p = schedule_ready(app, rw, phone)
    page = page_of(app, rid)
    keys = home_keys(page, L) + home_keys(page, T)
    p.wait("[data-schedule-home]")
    rows = p.page.locator("[data-schedule-home]")
    assert sorted(rows.nth(i).get_attribute("data-schedule-home") for i in range(rows.count())) == sorted(keys)
    for key in keys:
        home = offers_home(page, key)
        row = p.page.locator(f'[data-schedule-home="{key}"]')
        text = row.inner_text()
        broker = NAMES[L] if key in home_keys(page, L) else NAMES[T]
        assert home["price_text"] in text and home["title"] in text and broker in text, text
        assert row.locator("img").count() == (1 if home["thumb"] else 0)
        if not home["thumb"]:
            assert row.locator("[data-photo-empty]").count() == 1
    # MOCKB 15/11: mau B (duyet 8/11, Khanh tam chap nhan 15/11, se review UI lai) dat can xuong DUOI luoi de cau hoi chinh o khung dau
    assert rect(p, "[data-schedule-home]")["top"] > rect(p, "[data-schedule-day-open]")["top"], "MOCKB: homes sit below the board"


def _calendar_day(p, selector):
    # Khanh 24/11: lịch tự vẽ; chỉ đổi cách chọn ngày, không đổi ý nghĩa ca kiểm.
    day = re.search(r'data-day="([^"]+)', selector).group(1)
    p.tap('[data-schedule-day-open]')
    p.tap(f'.dpk [data-dpk-day="{day}"]')
    return day


def test_s3_the_seven_by_three_board_is_always_open(app, rw, phone):
    _, p = schedule_ready(app, rw, phone)
    assert len(p.visible("[data-schedule-day-open]")) == 1 and len(p.visible("[data-band]")) == 3
    assert p.visible("[data-slot]"), "the hours of one day show without any tap"
    _calendar_day(p, TOMORROW)
    slot = f'[data-slot="{int(vn_ts(1, 14))}"]'
    assert p.visible(slot)
    _calendar_day(p, TOMORROW)
    assert p.visible(slot), "a second tap does not fold the board away"


def test_s4_one_number_the_chosen_hours_on_the_send_button(app, rw, phone):
    _, p = schedule_ready(app, rw, phone)
    for day, name in ((TOMORROW, "morning"), (TOMORROW, "afternoon"), (DAY_AFTER, "morning")):
        key = _calendar_day(p, day)
        p.tap(f'[data-detail-day="{key}"] [data-band="{name}"]')
    label = p.main_button()
    assert label is not None and 10 in digits(label), f"3 + 4 + 3 hours chosen: {label!r}"
    lone = p.page.evaluate("""() => [...document.querySelectorAll('[data-schedule-page] *')].filter(el =>
        !el.closest('.actionbar') && el.children.length === 0 && el.textContent.trim() === '10'
        && el.getBoundingClientRect().height > 0).length""")
    # MOCKB 15/11: mau B (duyet 8/11, Khanh tam chap nhan 15/11, se review UI lai) co dai N lon, so van bang so tren nut
    assert lone == 1, "MOCKB: one big number band, equal to the button count"
    big = p.page.evaluate("""() => [...document.querySelectorAll('[data-schedule-page] *')].filter(el =>
        el.children.length === 0 && /^\\d+$/.test(el.textContent.trim()) && parseFloat(getComputedStyle(el).fontSize) >= 24
        && el.getBoundingClientRect().height > 0).map(el => el.textContent.trim())""")
    assert big == ["10"], big
    key = _calendar_day(p, DAY_AFTER)
    p.tap(f'[data-detail-day="{key}"] [data-band="morning"]')
    assert 7 in digits(p.main_button()), "the number follows the selection"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_s5_flat_board_no_shadow_no_nested_card_at_most_four_cards(app, rw, phone, scheme):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    p.schedule(rid, SCHED_READY)
    assert p.count("[data-schedule-page][data-renter]") == 1, "renter frame marker on the screen root"
    assert p.page.evaluate(SHADOWS_JS, "[data-schedule-page]") == []
    cards = p.page.evaluate(CARDS_JS, "[data-schedule-page]")
    assert "error" not in cards and cards["nested"] == [] and cards["count"] <= 5, cards   # MOCKB 15/11: 5 the (dai N, luoi, can, lien he, ghi chu)
    assert p.page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)") <= 390


# ================================================================ static rules (CLAUDE.md A1, B8, B16; page map)

def read(name):
    path = V2 / name
    assert path.exists(), f"{name} does not exist yet"
    return path.read_text("utf-8")


def test_static_booked_page_file_follows_the_layers_and_tokens():
    source = read("pages-booked.js")
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", source) == []
    for word in ("fetch(", "window.Telegram", "location.search", "location.href", "localStorage", "CloudStorage"):
        assert word not in source, word
    assert "/booked/:id" in source
    assert "pages-booked.js" in read("index.html")
    assert "renterBooked" in read("api2.js") and "/api/renter/booked/" in read("api2.js")


def test_static_router_maps_bk_and_marks_booked_as_a_renter_page():
    source = read("router.js")
    assert re.search(r"bk_\(\[0-9a-f\]\{12\}\)", source), "startapp bk_<12 hex>"
    assert "'/booked/'" in source.split("RENTER_PAGES", 1)[1].split(";", 1)[0]


def test_static_page_map_lists_the_booked_screen():
    text = (ROOT / "docs" / "design" / "navigation-2026-10-17.md").read_text("utf-8")
    assert "/booked/" in text and "bk_" in text


# ================================================================ computed-style guards: [data-renter] button reset must not flatten the screen buttons

_STYLE_JS = """(sel) => { const el = document.querySelector(sel); if (!el) return null; const c = getComputedStyle(el);
    return {borderTopWidth: parseFloat(c.borderTopWidth), borderTopStyle: c.borderTopStyle, color: c.color,
            backgroundColor: c.backgroundColor, opacity: parseFloat(c.opacity), textDecorationLine: c.textDecorationLine}; }"""
_VAR_COLOR_JS = """(name) => { const p = document.createElement('span'); p.style.color = 'var(' + name + ')';
    document.body.appendChild(p); const v = getComputedStyle(p).color; p.remove(); return v; }"""


def style_of(p, sel):
    got = p.page.evaluate(_STYLE_JS, sel)
    assert got is not None, f"{sel} not found"
    return got


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_b2_cancel_is_a_real_button_not_plain_text(app, rw, phone, scheme):
    s = two_bookings(app, rw)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    wait_ready(p, s.rid)
    st = style_of(p, "[data-cancel-booking]")
    assert st["borderTopWidth"] >= 1, st


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_b2_see_all_link_uses_the_accent_text_colour(app, rw, phone, scheme):
    s = two_bookings(app, rw)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    wait_ready(p, s.rid)
    st = style_of(p, "[data-pack-more]")
    assert st["color"] == p.page.evaluate(_VAR_COLOR_JS, "--c-accent-text"), st


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_s3_free_unselected_hour_has_a_border(app, rw, phone, scheme):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    p.schedule(rid, SCHED_READY)
    st = style_of(p, '[data-slot]:not(:disabled)[aria-pressed="false"]')
    assert st["borderTopWidth"] >= 1, st


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_s3_taken_hour_looks_dimmed_or_struck_through(app, rw, phone, scheme):
    s = booked(app, rw)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    p.schedule(s.rid, SCHED_READY)
    st = style_of(p, "[data-slot]:disabled")
    assert st["opacity"] < 1 or "line-through" in st["textDecorationLine"], st


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_s3_contact_channel_buttons_have_a_border(app, rw, phone, scheme):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    if scheme == "dark":
        p.page.add_init_script(DARK)
    p.schedule(rid, SCHED_READY)
    st = style_of(p, "[data-channel]:not(.is-on)")
    assert st["borderTopWidth"] >= 1, st
