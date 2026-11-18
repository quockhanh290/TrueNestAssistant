"""RENTERUI5 acceptance - the three screens on a 390 px phone (Opus round 0, 09/11/2026). Rule R21: Codex must not edit.

Spec: _spec_renterui5.md section 4 (DOM contract). Mock: UI/mock-renter-2026-11-08/ group e, s12 contacts, s13 privacy,
s14 profile, in the B frame of lane 2. Meaning only (G10): which rows, where they go, what is sent, which colour token.
"""
import json

import pytest

from rui5_harness import (BAR, CONTACT, GUTTER, MAIN, ROOT, V2, HEX, RENTER_TG, age_request, answer, bar_count, booked,
                          confirm_answer, end_closed, framed, go, me_ok, profile_ok, put_web_photo, q, rect, token,
                          contacts_ok)
from rui5_harness import app, phone, rw  # noqa: F401  (fixtures)

PROFILE_STATE = "[data-profile-page][data-profile-state='{}']"
PRIVACY_STATE = "[data-privacy-page][data-privacy-state='{}']"
CONTACTS_READY = "[data-contacts-page][data-contacts-state='ready']"
LANE_FILES = ("pages-contacts.js", "pages-kept.js", "pages-profile.js")


def _attrs(p, selector, name):
    return p.page.eval_on_selector_all(selector, "(els, n) => els.map(e => e.getAttribute(n))", name)


def _url(p):
    return p.page.url.replace("%3A", ":")


def _posts(p, part):
    return [u for u in p.sent if part in u]


def _phone(phone, **kw):
    p = phone(**kw)
    p.sent = []
    p.page.on("request", lambda req: p.sent.append(req.url) if req.method == "POST" else None)
    return p


def _one_card(p, rows):
    """All rows sit in ONE parent card; mark it and return its selector."""
    same = p.page.eval_on_selector_all(rows, """els => {
        const parents = new Set(els.map(e => e.parentElement)); if (parents.size !== 1) return false;
        els[0].parentElement.setAttribute('data-test-card', '1'); return true; }""")
    assert same, f"{rows}: the rows are not in one card"
    return "[data-test-card='1']"


# ---------------------------------------------------------------- contacts (s12), D4, C1-C3

def test_d4_contacts_b_frame_with_thumbs_liked_hint_and_the_booked_link(app, rw, phone):
    s = booked(app, rw)
    url = put_web_photo(rw, s.ids["a"])
    answer(app, s, ["liked", "disliked"])
    p = _phone(phone)
    go(p, "/v2/contacts/" + s.rid, CONTACTS_READY)
    assert p.count("[data-contacts-page][data-renter]") == 1
    framed(p, _one_card(p, "[data-contact-row]"))
    rows = p.page.locator("[data-contact-row]")
    assert rows.count() == len(contacts_ok(app, s.rid)["items"])
    srcs = p.page.eval_on_selector_all("[data-contact-thumb] img", "els => els.map(e => e.getAttribute('src'))")
    assert any(url in (x or "") for x in srcs), ("C2: the stored photo of home a", srcs)
    assert p.count("[data-contact-thumb] [data-photo-empty]") >= 1, "C8: home d has no stored photo"
    assert not any("/tgphoto/" in (x or "") for x in srcs)
    liked = p.visible("[data-contact-liked]")
    assert len(liked) == 1 and "1" in p.text("[data-contact-liked]"), "C2: only the row with N > 0"
    assert p.count("[data-contact-row] [data-avatar]") == rows.count()
    assert p.count("[data-contact-row] [data-contact-chip]") == rows.count()
    assert p.count("[data-contact-row] [data-contact-channel]") == rows.count(), "C3: channel label kept"
    assert p.visible("[data-contacts-hint]")
    link = "a[data-contacts-booked]"
    assert p.visible(link) and p.page.get_attribute(link, "data-go") == "/booked/" + s.rid, "D4"
    assert bar_count(p) == 0, "D4: no bottom bar"
    assert p.count(CONTACTS_READY + " button") == 0, "contactlog: no button in ready"
    assert CONTACT.replace(" ", "") in p.text("[data-contacts-phone]").replace(" ", ""), "C3: full own number"


def test_d3_contacts_of_a_closed_request_read_only(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone)
    go(p, "/v2/contacts/" + s.rid, CONTACTS_READY)
    assert p.visible("[data-contacts-ended]")
    assert set(_attrs(p, "[data-contact-row]", "data-contact-held")) == {"no"}, "S5: closing took every number back"
    assert len(p.visible("[data-contact-removed]")) == p.count("[data-contact-row]"), "C1: 'no longer has your number'"
    assert p.count("a[data-contacts-booked]") == 0, "D4: the link only while the request is not ended"
    assert contacts_ok(app, s.rid)["contact"] is None, "control: _finish cleared the phone"
    assert p.count("[data-contacts-phone]") == 0, "C3: no number card without a number (today: '—')"
    assert bar_count(p) == 0 and p.count(CONTACTS_READY + " button") == 0


def test_d3_privacy_opens_the_contacts_of_a_closed_request(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone)
    go(p, "/v2/me/privacy", PRIVACY_STATE.format("ready"))
    row = "[data-privacy-row='contacts']"
    assert p.page.get_attribute(row, "data-disabled") is None, "D3: still readable"
    p.tap(row)
    p.wait(CONTACTS_READY)
    assert "/contacts/" + s.rid in _url(p)


# ---------------------------------------------------------------- privacy (s13), D2, C5, C9

def test_c5_privacy_while_open_rows_in_order_and_no_kept_group(app, rw, phone):
    s = booked(app, rw)
    p = _phone(phone)
    go(p, "/v2/me/privacy", PRIVACY_STATE.format("ready"))
    assert p.count("[data-privacy-page][data-renter]") == 1
    assert p.count("[data-privacy-kept]") == 0, "C5: hidden while the request is open"
    kinds = _attrs(p, "[data-privacy-private] [data-privacy-row]", "data-privacy-row")
    assert kinds == ["contacts", "history", "profile", "language", "never"], kinds   # LANG 16/11
    assert p.page.get_attribute("[data-privacy-row='history']", "data-go") == "/history/" + s.rid
    assert p.page.get_attribute("[data-privacy-row='profile']", "data-go") == "/me/profile"
    never = "[data-privacy-row='never']"
    assert p.page.get_attribute(never, "data-go") is None, "C5: info row"
    assert p.page.locator(never).inner_text().count("›") == 0, "C5: no chevron"
    framed(p, "[data-privacy-private]")
    assert p.text("[data-privacy-note]").strip() == me_ok(app)["privacy"]["note"].strip()
    assert bar_count(p) == 0


def test_d2_privacy_after_close_shows_kept_homes_and_asks_in_the_content(app, rw, phone):
    s = booked(app, rw)
    url = put_web_photo(rw, s.ids["a"])
    end_closed(rw, s.rid)
    p = _phone(phone)
    go(p, "/v2/me/privacy", PRIVACY_STATE.format("ready"))
    p.wait("[data-privacy-kept]")
    homes = me_ok(app)["privacy"]["kept"]["homes"]
    assert p.count("[data-privacy-kept] [data-kept-home]") == len(homes) >= 1
    assert p.count("[data-privacy-kept] [data-kept-home] img, [data-privacy-kept] [data-kept-home] [data-photo-empty]") \
        == len(homes)
    srcs = p.page.eval_on_selector_all("[data-privacy-kept] img", "els => els.map(e => e.getAttribute('src'))")
    assert any(url in (x or "") for x in srcs)
    assert p.count("[data-privacy-kept] [data-kept-home] [data-price]") == len(homes)
    assert sorted(_attrs(p, "[data-keep-choice]", "data-keep-choice")) == ["drop", "keep"], "D2: two content buttons"
    assert bar_count(p) == 0, "D2: never a bottom bar"
    p.tap("[data-keep-choice='keep']")
    p.page.wait_for_timeout(400)
    assert len(_posts(p, "/api/renter/kept/" + s.rid)) == 1
    assert p.count("[data-keep-choice]") == 0 and p.count("[data-privacy-kept] [data-kept-home]") == len(homes)


def test_d2_kept_page_question_is_the_bottom_bar(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone)
    go(p, "/v2/kept/" + s.rid, "[data-kept-page][data-kept-state='ready']")
    assert p.count("[data-kept-page][data-renter]") == 1, "C4: restyled to B"
    framed(p, _one_card(p, "[data-kept-home]"))
    # RENTERFIX4: keep / drop are the drawn bottom buttons (CLAUDE.md 3), none left in the page
    assert p.count("[data-keep-choice]") == 0 and bar_count(p) == 1


def test_c6_profile_two_taps_from_the_hub_when_only_an_old_request_is_left(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    age_request(rw, s.rid, 40)
    p = _phone(phone)
    go(p, "/v2/me", "[data-me-page]")
    p.tap("[data-me-row='privacy']")                                   # tap 1
    p.wait(PRIVACY_STATE.format("ready"))
    kinds = _attrs(p, "[data-privacy-row]", "data-privacy-row")
    assert kinds == ["profile", "language", "never"], ("privacy null + profile_path", kinds)
    p.tap("[data-privacy-row='profile']")                              # tap 2
    p.wait(PROFILE_STATE.format("ready"))
    assert "/me/profile" in _url(p)


# ---------------------------------------------------------------- profile (s14), D1, C6

def test_c6_profile_ready_need_cells_rows_and_one_destructive_button(app, rw, phone):
    s = booked(app, rw)
    body = profile_ok(app)["profile"]
    p = _phone(phone)
    go(p, "/v2/me/profile", PROFILE_STATE.format("ready"))
    main = "[data-profile-page] [data-q='main']"
    assert p.count("[data-profile-page][data-renter]") == 1
    framed(p, main)
    assert p.count(main + " [data-avatar]") == 1
    assert p.text("[data-profile-name]").strip() == body["name"]
    chips = p.count("[data-profile-chips] [data-chip]")
    assert chips == 1 + len(body["need"]["areas"]) + (1 if body["need"]["pets"] else 0), chips
    cells = _attrs(p, "[data-profile-cells] [data-profile-cell]", "data-profile-cell")
    assert sorted(cells) == sorted(["bedrooms", "budget", "areas", "move_in", "kept", "language"]), cells
    rows = {k: _attrs(p, f"[data-profile-row='{k}']", "data-go") for k in ("requests", "viewings", "contacts",
                                                                            "retention")}
    assert rows["requests"] == [body["requests"]["path"]] and rows["viewings"] == [body["viewings"]["path"]]
    assert rows["contacts"] == [x["path"] for x in body["logs"]] and rows["retention"] == [None]
    assert p.visible("[data-profile-delete-note]")
    assert len(p.visible(MAIN)) == 1 and bar_count(p) == 1, "the ONE bottom button"
    bad = token(p, "--c-bad")
    assert bad and p.page.locator(MAIN).first.evaluate("e => getComputedStyle(e).backgroundColor") == bad, \
        "D1: destructive colour of the palette"
    top = rect(p, BAR, p.visible(BAR)[0])["top"]
    assert rect(p, "[data-profile-cells]")["bottom"] <= top, "the main answer in the first frame"


def test_d1_cancel_in_the_confirm_sends_nothing(app, rw, phone):
    s = booked(app, rw)
    p = _phone(phone)
    confirm_answer(p, False)
    go(p, "/v2/me/profile", PROFILE_STATE.format("ready"))
    p.tap(MAIN)
    p.page.wait_for_timeout(400)
    assert p.page.evaluate("() => window.__confirms.length") == 1, "D1: showConfirm before the call"
    assert _posts(p, "/api/renter/profile/delete") == []
    assert profile_ok(app)["profile"]["need"]["request_id"] == s.rid
    assert p.visible(PROFILE_STATE.format("ready"))


def test_d1_ok_deletes_and_repaints_empty(app, rw, phone):
    s = booked(app, rw)
    p = _phone(phone)
    confirm_answer(p, True)
    go(p, "/v2/me/profile", PROFILE_STATE.format("ready"))
    p.tap(MAIN)
    p.wait(PROFILE_STATE.format("empty"))
    assert p.page.evaluate("() => window.__confirms.length") == 1
    assert len(_posts(p, "/api/renter/profile/delete")) == 1
    assert profile_ok(app)["profile"] is None
    assert bar_count(p) == 0
    assert q(rw, "SELECT id FROM renter_requests WHERE renter_telegram_id=?", RENTER_TG) == []


def test_startapp_mpf_opens_the_profile(app, rw, phone):
    rw.scene()
    p = _phone(phone, start="mpf")
    p.open_root()
    p.wait("[data-profile-page]")
    assert "/me/profile" in _url(p)


@pytest.mark.parametrize("state", ["loading", "empty", "error", "expired"])
def test_c7_profile_four_states(app, rw, phone, state):
    hooks = {"loading": lambda r: "/api/renter/profile" in r.request.url,
             "error": lambda r: ("/api/renter/profile" in r.request.url and (r.abort() or True))}
    kw = {}
    if state != "empty":
        rw.scene()
    if state in hooks:
        kw["hook"] = hooks[state]
    if state == "expired":
        kw["token"] = "000000:not-the-renter-bot"
    p = _phone(phone, **kw)
    go(p, "/v2/me/profile", PROFILE_STATE.format(state))
    page = PROFILE_STATE.format(state)
    assert bar_count(p) == 0, "no bottom button outside ready"
    if state == "loading":
        assert p.count(page + " [data-skeleton]") >= 1
        return
    block = page + " [data-state-block]"
    assert p.count(block) == 1 and p.count(block + " svg") >= 1 and p.text(block + " h2").strip()
    want = {"empty": None, "error": "[data-retry]", "expired": "[data-open-bot]"}[state]
    if want:
        assert p.visible(block + " " + want), want


# ---------------------------------------------------------------- static

def test_static_profile_page_layers_router_and_page_map():
    prof = V2 / "pages-profile.js"
    assert prof.exists(), "new screen file"
    for name in LANE_FILES:
        text = (V2 / name).read_text(encoding="utf-8")
        assert not HEX.findall(text), (name, HEX.findall(text)[:3])
        for word in ("fetch(", "window.Telegram", "location."):
            assert word not in text, (name, word)
    assert "pages-profile.js" in (V2 / "index.html").read_text(encoding="utf-8")
    router = (V2 / "router.js").read_text(encoding="utf-8")
    assert "mpf" in router and "/me/profile" in router
    nav = ROOT / "docs" / "design" / "navigation-2026-10-17.md"
    assert "/me/profile" in nav.read_text(encoding="utf-8"), "page map updated"
    api2 = (V2 / "api2.js").read_text(encoding="utf-8")
    assert "/api/renter/profile" in api2 and "/api/renter/profile/delete" in api2
