"""MULTI acceptance tests, mini app layer (gate round 0, G1).

Real path: the real single page app in headless Chromium at 390 x 844 against
the real webapp/server.py, a stub Telegram.WebApp, no network, temp DB.
Spec items U1..U17 of _spec_multi.md. Tap counts are counted by the driver:
every tap() / tap_text() / press_main() / back() is one user tap.
ACCEPTANCE FILE (R21): Codex must not edit this file.
"""
from urllib.parse import quote

import pytest

from db import client_rules
from db import share as share_db

from mt_harness import (CAP, EMPTY_PICKER_TITLE, EXPIRED_TITLE, GONE_TEXT, LOADING_LABEL,
                        TIER_TEXT_FREE, Harness, Mini, wait_until)

pytest.importorskip("playwright.sync_api")

NETWORK_TEXT = "Không kết nối được máy chủ"   # webapp/static/v2/ui2.js:149 ERROR_TEXT.network (prefix)


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker, **kw):
        m = Mini(h, broker, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _setup(h, uid=7301, n=3, tier="pro"):
    me = h.broker(uid, tier=tier)
    ids = h.listings(me, n)
    cid = h.client(me)
    return me, ids, cid


def to_review(m, ids, cid):
    """Board -> Chọn để gửi -> tick ids -> Tiếp -> client -> review screen."""
    m.open("/listings")
    m.board_select(ids)
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.choose_client(cid)
    m.wait("[data-review]", "review screen rows (mock C)")


# ---------------------------------------------------------------- U1-U6 select mode on the board
def test_card_share_enters_select_mode(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.tap(f'.tn-lc[data-id="{ids[1]}"] [data-act="share"]', "card share button")
    m.wait(f'[data-pick="{ids[1]}"]', "select mode after the card share button")
    assert m.pressed() == [str(ids[1])], f"only that card must be ticked: {m.pressed()}"
    assert f"Đã chọn 1/{CAP}" in m.text(), f"count line 'Đã chọn 1/{CAP}' missing: {m.text()[:300]!r}"
    mb = m.main_button()
    assert mb and mb["text"].startswith("Tiếp") and "1" in mb["text"] and not mb["disabled"], \
        f"bottom button must read Tiếp (1): {mb!r}"
    assert m.share_texts() == [] and m.shares == [], "entering select mode must not share anything"


def test_select_button_starts_empty(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.tap_text("Chọn để gửi", "board select-mode button")
    m.wait(f'[data-pick="{ids[0]}"]', "pickable cards")
    assert m.pressed() == [], f"nothing ticked at entry: {m.pressed()}"
    assert f"Đã chọn 0/{CAP}" in m.text(), "count line at 0 missing"
    mb = m.main_button()
    assert mb and mb["text"].startswith("Tiếp") and mb["disabled"], f"Tiếp must be disabled at 0: {mb!r}"
    m.tap(f'[data-pick="{ids[0]}"]', "tick")
    m.tap(f'[data-pick="{ids[0]}"]', "untick")
    assert m.pressed() == [], "tapping a ticked card unticks it"


def test_pick_past_cap_refused(h, mini):
    me, ids, _ = _setup(h, n=CAP + 1)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:CAP])
    assert len(m.pressed()) == CAP, f"{CAP} ticked expected: {m.pressed()}"
    m.tap(f'[data-pick="{ids[CAP]}"]', "the extra card")
    assert len(m.pressed()) == CAP and str(ids[CAP]) not in m.pressed(), \
        f"the pick past the cap must be refused: {m.pressed()}"
    assert m.toast(), "a short notice must explain the cap"
    assert "notify:error" in m.tg()["haptics"], f"error haptic expected: {m.tg()['haptics']}"
    assert f"Đã chọn {CAP}/{CAP}" in m.text(), "count must read the cap"


def test_cap_from_server(h, mini, monkeypatch):
    from db import send_rules
    monkeypatch.setattr(send_rules, "SEND_MAX_LISTINGS", 3)
    me, ids, _ = _setup(h, n=4)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:3])
    assert "Đã chọn 3/3" in m.text(), f"count must follow the server cap 3: {m.text()[:300]!r}"
    m.tap(f'[data-pick="{ids[3]}"]', "4th card")
    assert len(m.pressed()) == 3, f"4th pick must be refused with cap 3: {m.pressed()}"


def test_unsendable_cannot_be_picked(h, mini):
    me, ids, _ = _setup(h, n=2)
    rented = h.listing(me, "RENTED")
    h.set_status(rented, "rented")
    draft = h.listing(me, "DRAFT", status="draft")
    nophoto = h.listing(me, "NOPHOTO", photos=False)
    m = mini(me)
    m.open("/listings")
    m.tap_text("Chọn để gửi", "board select-mode button")
    m.wait(f'[data-pick="{ids[0]}"]', "pickable cards")
    for bad in (rented, draft, nophoto):
        sel = f'[data-pick="{bad}"]'
        if m.count(sel):
            assert m.page.locator(m_view(sel)).first.get_attribute("aria-disabled") == "true", \
                f"unsendable card {bad} must be marked aria-disabled"
            m.page.locator(m_view(sel)).first.click(force=True)
            m.settle()
        assert str(bad) not in m.pressed(), f"unsendable listing {bad} was picked"
    m.tap(f'[data-pick="{ids[0]}"]', "a sendable card")
    assert m.pressed() == [str(ids[0])], "sendable cards stay pickable"


def m_view(sel):
    return ".view:not([hidden]) " + sel


def test_back_leaves_select_mode(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:2])
    m.back()
    assert m.path().endswith("/listings"), f"BackButton must stay on the board: {m.path()}"
    assert m.count("[data-pick]") == 0, "select mode must end on BackButton"
    mb = m.main_button()
    assert mb is None, f"no bottom button on the board outside select mode: {mb!r}"


# ---------------------------------------------------------------- U7-U8 the two paths, tap counts
def test_path_listing_first_five_taps(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    m.open("/")
    m.tap('[data-go="/listings"]', "hub row Quản lý căn")
    m.tap(f'.tn-lc[data-id="{ids[0]}"] [data-act="share"]', "card share")
    m.press_main("Tiếp", expect=r"^Tiếp")
    m.choose_client(cid)
    m.press_main("review: Gửi cho khách", expect=r"Gửi cho khách")
    assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram's share box"
    assert m.taps == 5, f"path A must be 5 taps (approved 19/10), took {m.taps}"
    st = m.share_texts()
    assert len(st) == 1, f"one share box expected, got {st}"
    msg = (m.shares[-1] if m.shares else {}).get("message")
    assert msg and st[0]["text"] == msg, \
        f"the share text must be the server's composed message:\n{st[0]['text']!r}\nvs\n{msg!r}"
    assert len(h.pages(me)) == 1, f"one page expected, got {len(h.pages(me))}"
    assert h.sent_ids(cid) == [ids[0]], f"send recorded for the client: {h.sent_ids(cid)}"


def test_path_client_first_six_taps(h, mini):
    me = h.broker(7311)
    far = h.listing(me, "FAR", district="Hải Châu", bedrooms=3.0)
    near = h.listings(me, 4, "NEAR")
    cid = h.client(me)
    m = mini(me)
    m.open("/")
    m.tap('[data-go="/clients"]', "hub row Quản lý khách")
    m.tap('[data-go="/clients/' + quote(str(cid), safe="") + '"]', "client row")
    m.press_main("client profile: Gửi căn", expect=r"^Gửi căn")
    m.tap("[data-best]", "Chọn 3 căn hợp nhất")
    picked = m.pressed()
    assert len(picked) == 3 and set(picked) <= {str(x) for x in near}, \
        f"Chọn 3 must tick 3 matching listings: {picked} (non-matching {far})"
    m.press_main("picker: Xem lại")
    m.wait("[data-review]", "review screen")
    m.press_main("review: Gửi cho khách", expect=r"Gửi cho khách")
    assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
    assert m.taps == 6, f"path B must be 6 taps (approved 19/10), took {m.taps}"
    assert sorted(h.sent_ids(cid)) == sorted(picked), f"recorded {h.sent_ids(cid)} vs picked {picked}"


# ---------------------------------------------------------------- U9-U10 choose client, review
def test_cancelled_client_not_choosable(h, mini):
    me, ids, cid = _setup(h)
    gone = h.client(me, "Huy", status="cancelled")
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:1])
    m.press_main("Tiếp", expect=r"^Tiếp")
    m.wait(f'[data-client="{cid}"]', "choose-client rows")
    sel = f'[data-client="{gone}"]'
    m.wait(sel, "the cancelled client row")
    loc = m.page.locator(m_view(sel)).first
    assert loc.get_attribute("aria-disabled") == "true", "cancelled client row must be aria-disabled"
    assert client_rules.CLIENT_CANCELLED_REFUSAL_TEXT in m.text() or \
        client_rules.CLIENT_CANCELLED_REFUSAL_TEXT in (m.toast() or ""), "the bot's reason must be visible"
    loc.click(force=True)
    m.settle()
    assert m.count("[data-review]") == 0, "a cancelled client must not open the review step"


def test_review_remove_and_lock(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    to_review(m, [ids[2], ids[0]], cid)
    rows = m.page.eval_on_selector_all(m_view("[data-review]"), "els => els.map(e => e.getAttribute('data-review'))")
    assert rows == [str(ids[2]), str(ids[0])], f"review rows must keep tick order: {rows}"
    m.tap(f'[data-remove="{ids[2]}"]', "remove a listing")
    rows = m.page.eval_on_selector_all(m_view("[data-review]"), "els => els.map(e => e.getAttribute('data-review'))")
    assert rows == [str(ids[0])], f"one row left expected: {rows}"
    last = m.page.locator(m_view(f'[data-remove="{ids[0]}"]'))
    assert last.count() == 0 or last.first.is_disabled() or \
        last.first.get_attribute("aria-disabled") == "true", "the last listing must not be removable"
    m.press_main("Gửi cho khách", expect=r"Gửi cho khách")
    assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
    assert h.sent_ids(cid) == [ids[0]], f"only the kept listing is sent: {h.sent_ids(cid)}"


# ---------------------------------------------------------------- U11-U13 refusals and pages
def test_deleted_after_tick(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    to_review(m, ids[:2], cid)
    h.set_status(ids[0], "deleted")
    m.press_main("Gửi cho khách", expect=r"Gửi cho khách")
    m.wait_text(GONE_TEXT, "refusal sentence")
    assert m.share_texts() == [], "a refused send hands nothing to Telegram"
    rows = m.page.eval_on_selector_all(m_view("[data-review]"), "els => els.map(e => e.getAttribute('data-review'))")
    assert rows == [str(ids[1])], f"the deleted listing must be dropped from the review: {rows}"
    m.press_main("Gửi cho khách again", expect=r"Gửi cho khách")
    assert wait_until(lambda: m.share_texts()), "sending the rest must work"
    assert h.sent_ids(cid) == [ids[1]], f"only the live listing recorded: {h.sent_ids(cid)}"
    assert len(h.pages(me)) == 1, "one page for the successful send"


def test_copy_then_language_one_page(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    to_review(m, ids[:2], cid)
    m.tap_text("Sao chép nội dung", "Sao chép nội dung", exact=True)
    assert wait_until(lambda: m.tg()["copied"]), "Copy must put the message on the clipboard"
    m.lang("en")
    m.press_main("Gửi cho khách", expect=r"Gửi cho khách")
    assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
    pages = h.pages(me)
    assert len(pages) == 1, f"copy + language change + send must keep one page, got {len(pages)}"
    assert (h.page_any(pages[0]["token"]) or {}).get("lang") == "en", "page language must be the last one (en)"
    assert h.tokens(m.tg()["copied"][0]) == h.tokens(m.share_texts()[-1]["text"]), \
        "copied text and shared text must link the same page"


def test_dead_page_notice_visible(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    to_review(m, ids[:2], cid)
    m.tap_text("Sao chép nội dung", "Sao chép nội dung", exact=True)
    assert wait_until(lambda: h.pages(me)), "Copy must have made the page"
    old = h.pages(me)[0]["token"]
    assert share_db.cancel_share_page(old, me), "setup: cancel the page"
    m.press_main("Gửi cho khách", expect=r"Gửi cho khách")
    # Gate r3: wait for the second reply too; sync Playwright only records it
    # while a Playwright call runs (share_texts() pumps the events).
    assert wait_until(lambda: m.share_texts() and len(m.shares) >= 2), "nothing handed to Telegram"
    notice = (m.shares[-1] if m.shares else {}).get("notice") or ""
    assert notice, f"server notice expected in the reply: {m.shares[-1:]!r}"
    assert notice in m.all_text() or notice in (m.toast() or ""), f"notice {notice!r} not shown"
    toks = h.tokens(m.share_texts()[-1]["text"])
    assert toks and old not in toks and h.live(toks[0]), f"the shared link must be the new live page: {toks}"


def test_free_broker(h, mini):
    me, ids, cid = _setup(h, uid=7321, tier="free")
    m = mini(me)
    m.open("/listings")
    m.tap_text("Chọn để gửi", "board select-mode button")
    if TIER_TEXT_FREE not in m.all_text():
        # refusal later in the flow is also allowed (open question 10); drive on
        if m.count(f'[data-pick="{ids[0]}"]'):
            m.tap(f'[data-pick="{ids[0]}"]', "tick")
            m.press_main("Tiếp")
            if m.count(f'[data-client="{cid}"]'):
                m.choose_client(cid)
                if m.main_button():
                    m.press_main("Gửi cho khách")
    m.wait_text(TIER_TEXT_FREE, "the bot's plan sentence for a Free broker")
    assert m.share_texts() == [] and m.tg()["copied"] == [], "nothing may be handed out"
    assert h.share_page_count() == 0 and h.sent_ids(cid) == [], "nothing may be created or recorded"


# ---------------------------------------------------------------- U15-U17 states and double tap
def _hold(paths):
    """A route hook that holds requests to the given API paths until released."""
    held = []

    def hook(route):
        from urllib.parse import urlparse
        if urlparse(route.request.url).path in paths:
            held.append(route)
            return True
        return False
    return hook, held


def _fail(paths, how):
    def hook(route):
        from urllib.parse import urlparse
        if urlparse(route.request.url).path not in paths:
            return False
        if how == "network":
            route.abort()
        else:
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
        return True
    return hook


def _open_picker(m, cid):
    m.open("/clients/" + quote(str(cid), safe=""))
    m.press_main("client profile: Gửi căn", expect=r"^Gửi căn")


def _open_choose(m, ids):
    m.open("/listings")
    m.board_select(ids[:1])
    m.press_main("Tiếp", expect=r"^Tiếp")


SCREENS = {
    "picker": ("/api/send/listings", lambda m, ids, cid: _open_picker(m, cid)),
    "choose-client": ("/api/send/clients", lambda m, ids, cid: _open_choose(m, ids)),
}


@pytest.mark.parametrize("screen", list(SCREENS))
def test_loading_state(h, mini, screen):
    me, ids, cid = _setup(h)
    api, go = SCREENS[screen]
    hook, held = _hold({api})
    m = mini(me, route_hook=hook)
    m.page.set_default_timeout(2500)
    try:
        go(m, ids, cid)
    except AssertionError:
        pass
    assert held, f"{screen}: the screen must load from {api}"
    m.wait(f'[role="status"][aria-label="{LOADING_LABEL}"]', f"{screen}: loading state")
    for r in held:
        r.continue_()


@pytest.mark.parametrize("how", ["network", "401"])
@pytest.mark.parametrize("screen", list(SCREENS))
def test_error_states(h, mini, screen, how):
    me, ids, cid = _setup(h)
    api, go = SCREENS[screen]
    m = mini(me, route_hook=_fail({api}, how))
    go(m, ids, cid)
    if how == "network":
        m.wait("[data-retry]", f"{screen}: retry button on a network error")
    else:
        m.wait_text(EXPIRED_TITLE, f"{screen}: 401 state")
        assert m.count("[data-retry]") == 0, "401 state has no retry"


def test_picker_empty_state(h, mini):
    me = h.broker(7331)
    cid = h.client(me)
    rented = h.listing(me, "RENTED")
    h.set_status(rented, "rented")
    m = mini(me)
    _open_picker(m, cid)
    m.wait_text(EMPTY_PICKER_TITLE, "picker: empty state (mock D4)")


@pytest.mark.parametrize("how", ["network", "401"])
def test_send_errors(h, mini, how):
    me, ids, cid = _setup(h)
    state = {"fail": False}

    def hook(route):
        from urllib.parse import urlparse
        if state["fail"] and route.request.method == "POST" and urlparse(route.request.url).path == "/api/share":
            if how == "network":
                route.abort()
            else:
                route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return True
        return False
    m = mini(me, route_hook=hook)
    to_review(m, ids[:2], cid)
    state["fail"] = True
    m.press_main("Gửi cho khách", expect=r"Gửi cho khách")
    m.wait_text(NETWORK_TEXT if how == "network" else EXPIRED_TITLE, f"send {how} sentence")
    assert m.share_texts() == [], "nothing handed out on a failed send"
    assert m.count("[data-review]") == 2, "the review must stay so the broker can retry"


def test_double_tap_send(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    to_review(m, ids[:2], cid)
    btn = m.page.locator(m_view(".actionbar__btn--main")).first
    assert "Gửi cho khách" in btn.inner_text(), f"main button: {btn.inner_text()!r}"
    btn.dblclick()
    m.settle(400)
    assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
    assert len(m.share_texts()) == 1, f"one share box expected: {m.share_texts()}"
    assert len(h.pages(me)) == 1, f"one page expected: {len(h.pages(me))}"


# ---------------------------------------------------------------- U18-U19 owner decisions 23/10
def test_send_without_client_three_taps(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.taps = 0
    m.tap(f'.tn-lc[data-id="{ids[0]}"] [data-act="share"]', "card share")
    m.press_main("Tiếp", expect=r"^Tiếp")
    m.tap("[data-client-none]", "row Gửi không chọn khách")
    assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
    assert m.taps == 3, f"sending one listing with no client must take 3 taps from the board, took {m.taps}"
    body = m.share_bodies[-1] if m.share_bodies else {}
    assert not body.get("client_id"), f"no client may be sent: {body!r}"
    assert body.get("lang", "vi") == "vi" and body.get("template", "greet") == "greet" \
        and "text" not in body, f"owner 23/10: default template, Vietnamese, no edit: {body!r}"
    assert m.count("[data-review]") == 0, "owner 23/10: no review step on the no-client send"
    msg = (m.shares[-1] if m.shares else {}).get("message")
    assert msg and m.share_texts()[-1]["text"] == msg, "the share text must be the server message"
    assert "Lan" not in msg, "a no-client message must not name a client"
    assert len(h.pages(me)) == 1 and h.sent_ids(cid) == [], "one page, no client record"


def test_detail_button_opens_choose_client(h, mini):
    me, ids, cid = _setup(h)
    m = mini(me)
    m.open(f"/listings/{ids[1]}")
    m.press_main("detail: Gửi cho khách", expect=r"Gửi cho khách")
    m.wait(f'[data-client="{cid}"]', "choose-client step from the detail page")
    assert m.share_texts() == [] and m.shares == [], "the detail button must not share at once"
    m.choose_client(cid)
    m.wait("[data-review]", "review step")
    rows = m.page.eval_on_selector_all(m_view("[data-review]"), "els => els.map(e => e.getAttribute('data-review'))")
    assert rows == [str(ids[1])], f"review must hold that listing only: {rows}"
