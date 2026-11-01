"""COMPARE spec section 11: the real page in Chromium, 390 px, real server, real clicks. Not real Telegram."""
import time

import pytest

from compare_harness import (BROKER_TOKEN, H, L, M, MAIN, NAMES, RENTER_TG, SON_TRA, T, app, broker_key, expire,
                             page_of, phone, prod, rw)

pytest.importorskip("playwright.sync_api")


def _money11():
    return prod("renter_text").money(11, "vi", short=True)


def seen(p, selector):
    return [p.page.locator(selector).nth(i).inner_text() for i in p.visible(selector)]


def test_it_opens_on_the_broker_view_in_the_right_order(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    blocks = seen(p, "[data-broker]")
    assert [next(n for n in NAMES.values() if n in b) for b in blocks] == [NAMES[L], NAMES[T], NAMES[M], NAMES[H]]
    assert p.visible('[data-view="brokers"]') and not p.visible('[data-view="compare"]')
    assert p.page.locator('[data-view-switch="brokers"]').get_attribute("aria-selected") == "true"
    body = p.text()
    assert "5/5" in body and "4/5" in body and _money11() in body


def test_switching_view_keeps_the_selection_and_shows_every_home(app, rw, phone):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    p = phone()
    p.open(rid)
    p.tick(key)
    assert "1" in p.main_button()
    p.to_view("compare")
    assert p.visible('[data-view="compare"]') and not p.visible('[data-view="brokers"]')
    assert p.count("[data-compare-col]") == 5, "every home, no favourites step"
    assert "1" in p.main_button()
    picked = p.page.locator(f'[data-view="compare"] [data-select-broker="{key}"]')
    assert picked.count() == 2, "Linh has two columns"
    assert all(picked.nth(i).get_attribute("aria-pressed") == "true" for i in range(2))
    p.page.locator(f'[data-view="compare"] [data-select-broker="{key}"]').first.click()
    p.page.wait_for_timeout(100)
    assert p.main_button() is None, "unticked in the other view"
    p.to_view("brokers")
    assert p.page.locator(f'[data-view="brokers"] [data-select-broker="{key}"]').get_attribute("aria-pressed") == "false"


def test_the_button_counts_and_is_gone_at_zero(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    a, b = broker_key(page, NAMES[L]), broker_key(page, NAMES[M])
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    assert p.main_button() is None, "no main button with nobody selected"
    p.tick(a)
    assert "1" in p.main_button()
    p.tick(b)
    assert "2" in p.main_button()
    p.tick(a)
    assert "1" in p.main_button() and "2" not in p.main_button()
    p.tick(b)
    assert p.main_button() is None


def test_more_than_any_old_limit_can_be_picked(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    p = phone()
    p.open(rid)
    for b in page["brokers"]:
        p.tick(b["key"])
    assert "4" in p.main_button()


def test_three_taps_tick_button_confirm_and_the_sheet_names_them(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    a, b = broker_key(page, NAMES[L]), broker_key(page, NAMES[M])
    p = phone()
    p.open(rid)
    p.tick(a)
    p.tick(b)
    p.tap(MAIN)
    p.wait("[data-confirm-sheet]")
    sheet = p.text("[data-confirm-sheet]")
    assert NAMES[L] in sheet and NAMES[M] in sheet and NAMES[T] not in sheet
    assert rw.intents(rid) == [], "nothing is written before the last tap"
    p.tap("[data-confirm-send]")
    p.wait("[data-intent-saved]")
    assert sorted(r["broker_id"] for r in rw.intents(rid)) == sorted([L, M])
    assert len(p.posts) == 1, "one POST for the whole list"
    assert sorted(p.posts[0]["broker_keys"]) == sorted([a, b])
    assert set(p.posts[0]) == {"broker_keys"}, "the body carries broker keys only"


def test_cancel_in_the_sheet_writes_nothing_and_keeps_the_selection(app, rw, phone):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    p = phone()
    p.open(rid)
    p.tick(key)
    p.tap(MAIN)
    p.tap("[data-confirm-cancel]")
    p.wait("[data-confirm-sheet]", state="hidden")
    assert rw.intents(rid) == [] and p.posts == []
    assert "1" in p.main_button()


def test_after_saving_the_truth_is_on_screen_and_there_is_no_way_back(app, rw, phone):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    p = phone()
    p.open(rid)
    p.tick(key)
    p.tap(MAIN)
    p.tap("[data-confirm-send]")
    p.wait("[data-intent-saved]")
    assert prod("renter_text").get("offer_intent_saved", "vi") in p.text("[data-intent-saved]")
    p.wait(f'[data-contacted="{key}"]')
    assert p.count(f'[data-select-broker="{key}"]') == 0, "no untick after confirming"
    assert p.main_button() is None
    assert p.count("[data-home-unselect]") == 0


def test_a_chosen_broker_is_marked_on_the_next_open_too(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    key = broker_key(page, NAMES[T])
    assert app.call("POST", "/api/renter/offers/" + rid + "/contact", uid=RENTER_TG, body={"broker_keys": [key]})[0] == 200
    p = phone()
    p.open(rid)
    p.wait(f'[data-contacted="{key}"]')
    p.to_view("compare")
    p.wait(f'[data-view="compare"] [data-contacted="{key}"]')


def test_tapping_a_home_opens_the_short_sheet_and_unselect_works_there(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    key = broker_key(page, NAMES[L])
    home = next(h["key"] for h in page["homes"] if h["price_vnd"] == 11_000_000)
    p = phone()
    p.open(rid)
    p.tick(key)
    p.tap(f'[data-home="{home}"]')
    p.wait("[data-home-sheet]")
    assert _money11() in p.text("[data-home-sheet]") and NAMES[L] in p.text("[data-home-sheet]")
    p.tap("[data-home-unselect]")
    p.wait("[data-home-sheet]", state="hidden")
    assert p.main_button() is None, "unticked: nobody left"


def test_the_sheet_has_no_unselect_when_the_broker_was_not_picked(app, rw, phone):
    rid, _, _ = rw.scene()
    home = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid)
    p.tap(f'[data-home="{home}"]')
    p.wait("[data-home-sheet]")
    assert p.count("[data-home-unselect]") == 0


def test_the_detail_page_opens_with_telegram_back_and_no_contact(app, rw, phone):
    rid, _, _ = rw.scene()
    home = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid)
    p.tap(f'[data-home="{home}"]')
    p.tap("[data-home-detail]")
    p.wait("[data-home-page]")
    assert f"/offers/{rid}/home/{home}" in p.page.url.replace("%3A", ":")
    assert "Monarchy" in p.text("[data-home-page]") and _money11() in p.text("[data-home-page]")
    assert p.count("a[href^='tel:'], a[href*='zalo'], a[href*='t.me']") == 0
    assert p.page.evaluate("() => window.Telegram.WebApp.BackButton.visible") is True
    p.page.evaluate("() => window.Telegram.WebApp.BackButton._h.slice().forEach(f => f())")
    p.wait('[data-view="brokers"]')


def test_a_direct_open_of_the_detail_works(app, rw, phone):
    rid, _, _ = rw.scene()
    home = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid, tail="/home/" + home, wait=False)
    p.wait("[data-home-page]")


def test_start_param_opens_the_screen(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone(start="o_" + rid.split(":")[1])
    p.open_root()
    p.wait("[data-offers-page]")
    p.wait("[data-broker]")


def test_rented_home_is_dim_with_its_label(app, rw, phone):
    rid, _, ids = rw.scene()
    home = page_of(app, rid)["homes"][0]["key"]
    rw.set_status(ids["a"], "rented")
    p = phone()
    p.open(rid)
    p.wait(f'[data-home="{home}"][data-gone]')
    assert prod("renter_text").get("offer_gone_label", "vi") in p.text(f'[data-home="{home}"]')
    assert float(p.page.locator(f'[data-home="{home}"]').evaluate("el => getComputedStyle(el).opacity")) < 1


def test_a_broker_with_nothing_left_has_no_tick(app, rw, phone):
    rid, _, ids = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[T])
    rw.set_status(ids["c"], "rented")
    p = phone()
    p.open(rid)
    p.wait(f'[data-broker="{key}"]')
    assert p.count(f'[data-select-broker="{key}"]') == 0


# ---- layout ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("view,last", [("brokers", "[data-broker]"), ("compare", "[data-compare-end]")])
def test_the_bottom_button_never_covers_the_last_content(app, rw, phone, view, last):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    p = phone()
    p.open(rid)
    p.tick(key)
    p.to_view(view)
    p.scroll_end()
    assert p.bottom_of(last) <= p.top_of_bar() + 0.5


def test_the_bottom_button_is_full_width_and_alone(app, rw, phone):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    p = phone()
    p.open(rid)
    p.tick(key)
    box = p.page.locator(MAIN).bounding_box()
    assert box["width"] >= 390 - 2 * 20, box
    assert p.count(".actionbar[data-chrome] .actionbar__btn") == 1


@pytest.mark.parametrize("view", ["brokers", "compare"])
def test_no_sideways_scroll_of_the_page(app, rw, phone, view):
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.to_view(view)
    p.page.wait_for_timeout(100)
    assert p.page_width() <= 390


def test_the_table_scrolls_inside_its_own_box_with_the_label_column_pinned(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.to_view("compare")
    p.wait("[data-compare-scroll]")
    box = p.page.locator("[data-compare-scroll]")
    assert box.evaluate("el => el.scrollWidth > el.clientWidth"), "five columns do not fit 390 px"
    before = box.evaluate("el => el.querySelector('[data-row-label]').getBoundingClientRect().left")
    box.evaluate("el => { el.scrollLeft = 200; }")
    p.page.wait_for_timeout(100)
    after = box.evaluate("el => el.querySelector('[data-row-label]').getBoundingClientRect().left")
    assert abs(after - before) <= 4, "the label column stays at the left edge of the box"


def test_best_cells_are_marked_only_where_the_server_said(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    p = phone()
    p.open(rid)
    p.to_view("compare")
    p.wait("[data-compare-table]")
    assert p.count("[data-best]") == sum(len(v) for v in page["best"].values())


def test_taps_on_the_first_screen_answer_the_main_question(app, rw, phone):
    """First screen: who proposed and what is the first home's price, without scrolling."""
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    first = p.page.locator("[data-broker]").first.evaluate("el => el.getBoundingClientRect().top")
    assert first < 844 - 150


# ---- the four states and view-only -----------------------------------------------------------------------------

def test_loading_state(app, rw, phone):
    rid, _, _ = rw.scene()

    def slow(route):
        if "/api/renter/offers/" in route.request.url:
            time.sleep(0.8)
        return False
    p = phone(hook=slow)
    p.open(rid, wait=False)
    p.wait('[data-offers-state="loading"]')
    assert prod("renter_text").get("offer_loading", "vi") in p.text()
    p.wait("[data-broker]")


def test_empty_state(app, rw, phone):
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    p = phone()
    p.open(rid, wait=False)
    p.wait('[data-offers-state="empty"]')
    assert prod("renter_text").get("offer_empty", "vi") in p.text()
    assert p.main_button() is None


def test_network_error_state_retries(app, rw, phone):
    rid, _, _ = rw.scene()
    broken = {"on": True}

    def cut(route):
        if broken["on"] and "/api/renter/offers/" in route.request.url:
            route.abort()
            return True
        return False
    p = phone(hook=cut)
    p.open(rid, wait=False)
    p.wait('[data-offers-state="network"]')
    assert prod("renter_text").get("offer_error_network", "vi") in p.text()
    broken["on"] = False
    p.tap("[data-retry]")
    p.wait("[data-broker]")


def test_session_expired_state_has_no_retry(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone(token=BROKER_TOKEN)                  # a ticket the renter route refuses: 401
    p.open(rid, wait=False)
    p.wait('[data-offers-state="session"]')
    assert prod("renter_text").get("offer_session_expired", "vi") in p.text()
    assert p.count("[data-retry]") == 0


def test_someone_elses_request_shows_empty_not_their_data(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone(tg=9100099)
    p.open(rid, wait=False)
    p.wait('[data-offers-state="missing"]')
    assert NAMES[L] not in p.text()


def test_closed_request_is_view_only_on_screen(app, rw, phone):
    rid, _, _ = rw.scene()
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    p = phone()
    p.open(rid)
    p.wait("[data-read-only]")
    assert prod("renter_text").get("offer_locked_closed", "vi") in p.text("[data-read-only]")
    assert p.count("[data-select-broker]") == 0 and p.main_button() is None
    p.wait("[data-broker]")


def test_expired_request_is_view_only_on_screen(app, rw, phone):
    rid, _, _ = rw.scene()
    expire(rw, rid)
    p = phone()
    p.open(rid)
    p.wait("[data-read-only]")
    assert prod("renter_text").get("offer_locked_expired", "vi") in p.text("[data-read-only]")
    assert p.count("[data-select-broker]") == 0


def test_a_russian_request_shows_no_vietnamese_chrome(app, rw, phone):
    rid, _, _ = rw.scene(lang="ru")
    p = phone(lang="ru")
    p.open(rid)
    p.wait("[data-broker]")
    assert prod("renter_text").get("offer_view_compare", "ru") in p.text()
    assert prod("renter_text").get("offer_view_compare", "vi") not in p.text()
