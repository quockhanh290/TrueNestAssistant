"""2C mini app screens in headless Chromium at 390 px (real webapp server, initData signed by the renter bot).

DOM CONTRACT (spec section 2 and 5; fixed so UI and tests agree):
- /v2/me: [data-me-page] with data-me-state = loading | ready | empty | error | expired.
  Today rows [data-today-row][data-kind="<kind>"] (at most 3); hub rows [data-me-row="offers|schedule|request|kho|privacy"]
  (tap opens the page); empty state has [data-open-bot]; error state has [data-retry].
- /v2/me/privacy: [data-privacy-page]; rows [data-privacy-row="contacts|history|..."] (RENTERUI5: kept is a group after close); note [data-privacy-note].
- /v2/history/<rid>: [data-history-page].
- /v2/offers/<rid>: default view [data-view="list"] (flat), each card [data-home="<key>"] with [data-home-broker];
  Shortlist [data-select-home="<key>"] and Skip [data-skip-home="<key>"] on the card; Undo [data-undo];
  filter opener [data-filter-open]; the compare view stays ([data-view-switch="compare"]).
- startapp "me" opens /v2/me; "mp" opens /v2/me/privacy.
"""
import pytest

from c2_harness import *  # noqa: F401,F403
from c2_harness import MAIN, app, booked, page_of, phone, rw, skip  # noqa: F401
from c2_harness import home_by_key, ui_files  # noqa: F401
from c2_harness import offers as get_offers  # noqa: F401

ME_STATE = "[data-me-page][data-me-state='{}']"
BACK_VISIBLE = "() => window.Telegram.WebApp.BackButton.visible === true"


def _open(p, path, selector=None):
    p.page.goto(p.base + path, wait_until="domcontentloaded")
    if selector:
        p.wait(selector)


def _press_back(p):
    p.page.evaluate("() => window.Telegram.WebApp.BackButton._h.slice().forEach(f => f())")


def _back_visible(p):
    return p.page.evaluate("() => window.Telegram.WebApp.BackButton.visible")


# ---- the four states of /v2/me ----------------------------------------------------------------------------------

def test_me_ready_fits_390_with_today_and_rows(app, rw, phone):
    booked(app, rw)
    p = phone()
    _open(p, "/v2/me", ME_STATE.format("ready"))
    n = p.count("[data-today-row]")
    assert 1 <= n <= 3, n
    assert p.count("[data-today-row][data-kind='viewing']") == 1
    for kind in ("offers", "schedule", "request", "privacy"):
        assert p.visible(f"[data-me-row='{kind}']"), kind
    assert p.page.evaluate("() => document.documentElement.scrollWidth") <= 390
    assert _back_visible(p) is False, "the hub hides Back"
    assert not p.visible(MAIN), "the hub has no bottom button"


def test_me_loading_state(app, rw, phone):
    rw.scene()
    p = phone(hook=lambda route: "/api/renter/me" in route.request.url)    # held: never answered
    _open(p, "/v2/me", ME_STATE.format("loading"))


def test_me_network_error_state_has_retry(app, rw, phone):
    rw.scene()

    def hook(route):
        if "/api/renter/me" in route.request.url:
            route.abort()
            return True
        return False
    p = phone(hook=hook)
    _open(p, "/v2/me", ME_STATE.format("error"))
    assert p.visible("[data-retry]")


def test_me_expired_session_state(app, rw, phone):
    rw.scene()
    p = phone(token="000000:not-the-renter-bot")
    _open(p, "/v2/me", ME_STATE.format("expired"))


def test_me_empty_state_points_to_the_bot(app, rw, phone):
    p = phone()
    _open(p, "/v2/me", ME_STATE.format("empty"))
    assert p.visible("[data-open-bot]")


@pytest.mark.parametrize("start,selector", [("me", "[data-me-page]"), ("mp", "[data-privacy-page]")])
def test_startapp_codes_open_the_hub_pages(app, rw, phone, start, selector):
    rw.scene()
    p = phone(start=start)
    p.open_root()
    p.wait(selector)


# ---- Back from pages the bot opens ------------------------------------------------------------------------------

@pytest.mark.parametrize("page", ["offers", "schedule", "contacts", "debrief", "kho", "kept", "request"])
def test_back_from_a_page_opened_by_the_bot_goes_to_me(app, rw, phone, page):
    s = booked(app, rw)
    p = phone()
    _open(p, f"/v2/{page}/{s.rid}")
    try:
        p.page.wait_for_function(BACK_VISIBLE, timeout=4000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"/{page}: Telegram BackButton not shown ({exc.__class__.__name__})")
    _press_back(p)
    p.wait("[data-me-page]")
    assert "/v2/me" in p.page.url
    assert _back_visible(p) is False


# ---- Privacy & profile -------------------------------------------------------------------------------------------

def test_privacy_opens_from_me_in_one_tap_with_contacts_and_history(app, rw, phone):
    # RENTERUI5 round 0 (09/11): was test_kept_opens_from_me_in_two_taps. The 'kept' row became a group inside privacy
    # shown only after the request ends (D2/C5); the kept list stays reachable from its Today row and /kept/<rid>.
    s = booked(app, rw)
    p = phone()
    _open(p, "/v2/me", ME_STATE.format("ready"))
    p.tap("[data-me-row='privacy']")                        # tap 1
    p.wait("[data-privacy-page]")
    note = p.text("[data-privacy-note]")
    assert "không thu hồi" not in note, note
    assert p.visible("[data-privacy-row='contacts']") and p.visible("[data-privacy-row='history']")
    p.tap("[data-privacy-row='history']")                   # tap 2
    p.wait("[data-history-page]")
    assert "/history/" + s.rid in p.page.url.replace("%3A", ":")


@pytest.mark.parametrize("path,selector", [("/v2/me", "[data-me-page]"), ("/v2/kho/", "[data-kho-page]")])
def test_hub_and_kho_never_ask_for_a_broker_profile(app, rw, phone, path, selector):
    s = booked(app, rw)
    asked = []

    def hook(route):
        if "/api/profile" in route.request.url:
            asked.append(route.request.url)
        return False
    p = phone(hook=hook)
    _open(p, path + (s.rid if path.endswith("/") else ""))
    p.page.wait_for_timeout(1500)
    assert asked == [], f"{path}: asked {asked}"


# ---- Offers --------------------------------------------------------------------------------------------------------

def test_offers_open_as_a_flat_list_with_broker_names(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    assert p.count("[data-view='list'] [data-home]") == len(page["homes"]) == 5
    first = page["homes"][0]
    assert p.text(f"[data-view='list'] [data-home='{first['key']}'] [data-home-broker]").strip() == first["broker_name"]
    assert p.count("[data-view-switch='compare']") == 1, "compare mode stays (31/10)"
    assert p.count("[data-view='list'] [data-skip-home]") == 5


def test_skip_then_undo_in_the_list(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][-1]["key"]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap(f"[data-skip-home='{key}']")
    p.wait(f"[data-view='list'] [data-home='{key}']", state="hidden")
    p.wait("[data-undo]")
    assert home_by_key(page_of(app, rid), key)["skipped"] is True, "saved on the server"
    p.tap("[data-undo]")
    p.wait(f"[data-view='list'] [data-home='{key}']")
    assert home_by_key(page_of(app, rid), key)["skipped"] is False


def test_bottom_button_only_after_a_shortlist(app, rw, phone):
    """Guard: the 'Book viewings for N homes' bottom button is hidden until a home is shortlisted."""
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid)
    assert not p.visible(MAIN)
    p.tick(key)
    p.wait(MAIN)
    assert "1" in p.text(MAIN)


# ---- review G12 additions ------------------------------------------------------------------------------------------

def test_history_page_opens_in_one_of_its_states(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    _open(p, "/v2/history/" + s.rid, "[data-history-page]")
    state = p.page.get_attribute("[data-history-page]", "data-history-state")
    assert state in ("loading", "ready", "empty"), state


def test_closed_contacts_row_cannot_be_tapped(app, rw, phone):
    rw.scene()                                              # no hours sent: nobody holds the number
    p = phone()
    _open(p, "/v2/me/privacy", "[data-privacy-page]")
    contacts = "[data-privacy-row='contacts']"
    assert p.page.get_attribute(contacts, "data-disabled") is not None, "the closed row says so in the DOM"
    p.page.click(contacts)
    p.page.wait_for_timeout(500)
    assert "/me/privacy" in p.page.url, "a closed row opens nothing"
    assert p.visible("[data-privacy-page]")


def test_filter_sheet_narrows_and_clears_the_list(app, rw, phone):
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["e"], district="Ngũ Hành Sơn")
    areas = {a["label"]: a["key"] for a in get_offers(app, rid)[1].get("filters", {}).get("areas", [])}
    assert "Ngũ Hành Sơn" in areas, f"GET offers has no filter areas: {areas}"
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap("[data-filter-open]")
    p.wait("[data-filter-sheet]")
    p.tap(f"[data-filter-area='{areas['Ngũ Hành Sơn']}']")
    p.page.wait_for_function("() => /\b1\b/.test((document.querySelector('[data-filter-apply]') || {}).textContent || '')")
    p.tap("[data-filter-apply]")
    p.page.wait_for_function("() => document.querySelectorAll(\"[data-view='list'] [data-home]\").length === 1")
    p.tap("[data-filter-open]")
    p.tap("[data-filter-clear]")
    p.tap("[data-filter-apply]")
    p.page.wait_for_function("() => document.querySelectorAll(\"[data-view='list'] [data-home]\").length === 5")


def test_back_from_a_page_opened_from_me_returns_to_me(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _open(p, "/v2/me", ME_STATE.format("ready"))
    p.tap("[data-me-row='offers']")
    p.wait("[data-offers-page]")
    assert _back_visible(p) is True
    _press_back(p)
    p.wait(ME_STATE.format("ready"))
    assert "/v2/me" in p.page.url and _back_visible(p) is False
