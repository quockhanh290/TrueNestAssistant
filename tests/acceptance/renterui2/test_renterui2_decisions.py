"""RENTERUI2 acceptance for the answered questions Q1-Q5 (Opus round 0b, 08/11/2026). Rule R21: Codex must not edit.

Spec: _spec_renterui2.md section 1 items 8-12. Owner/coordinator answers 08/11/2026:
Q1 detail = exactly one bottom button "Choose this home": back to Offers with the home ticked, nothing saved until the
   renter sends the shortlist as today, no server change; a ticked home shows the chosen state.
Q2 home_page sends broker_name (name only, never a phone or Zalo; CB3 still releases numbers).
Q3 hub greeting from the first_name of the SIGNED initData (server), never initDataUnsafe; no name, no greeting.
Q4 hub offers card (photo, price range, count) from the live offers of the request, only when there are some.
Q5 every renter.css rule sits under [data-renter]; no renter.css selector matches the broker hub.
Q6/Q7 keep main: covered by test_renterui2.py::test_p2_hub_rows... and the old compare sheet tests.
Meaning, not sentences (G10): API fields, data attributes, text keys read from the API, computed money from the
existing helper renter_text.money (R15).
"""
import hashlib
import hmac
import json
import re
import time
from urllib.parse import urlencode

import pytest

from rui2_harness import BAR_BTN, MAIN, ME, ME_STATE, RENTER_TG, BROKER_TOKEN, go, me_ok, page_of, prod, rect, text_of
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)
from compare_harness import L, SALE_TOKEN, SON_TRA
from c2_harness import end_closed

pytestmark = pytest.mark.xfail(strict=True, reason="RENTERUI2")
LANGS = ("en", "vi", "ru", "zh", "ko")


def _init(user, token=SALE_TOKEN):
    """initData signed the way Telegram signs it, with the user object we choose."""
    data = {"auth_date": str(int(time.time())), "query_id": "AAH_rui2",
            "user": json.dumps(user, separators=(",", ":"), ensure_ascii=False)}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


def _as_user(p, user, unsafe_first_name):
    """Swap the fake Telegram's initData (signed) and initDataUnsafe (unsigned) before the app scripts run."""
    p.page.add_init_script("window.Telegram.WebApp.initData = %s;"
                           "window.Telegram.WebApp.initDataUnsafe.user.first_name = %s;"
                           % (json.dumps(_init(user)), json.dumps(unsafe_first_name)))


def _home_api(app, rid, key):
    status, body = app.call("GET", f"/api/renter/offers/{rid}/home/{key}", uid=RENTER_TG)
    assert status == 200, (status, str(body)[:200])
    return body


def _open_detail_from_list(p, key):
    """Main path (Q7 keeps it): card tap -> sheet -> its detail button."""
    p.tap(f"[data-home='{key}']")
    p.wait("[data-home-sheet] [data-home-detail]")
    p.tap("[data-home-sheet] [data-home-detail]")
    p.wait("[data-home-page]")


def _live(page):
    return [h for h in page["homes"] if not h.get("gone") and not h.get("skipped")]


# ---------------------------------------------------------------- Q1 detail bottom button

def test_q1_choose_this_home_text_exists_in_five_languages():
    rt = prod("renter_text")

    def get(lang):
        try:
            return rt.get("offer_pick_home", lang)
        except KeyError:
            return None
    values = {lang: get(lang) for lang in LANGS}
    assert all(v and v != "offer_pick_home" for v in values.values()), values
    assert len(set(values.values())) == 5, ("each language has its own words", values)


def test_q1_detail_has_exactly_one_bottom_button_choose_this_home(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    texts = _home_api(app, rid, key)["texts"]
    assert texts.get("offer_pick_home"), "Q1: the detail API carries the button text"
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    assert len(p.visible(BAR_BTN)) == 1, "Q1: exactly one bottom button on the detail"
    assert p.visible(MAIN), "Q1: it is the main button"
    assert texts["offer_pick_home"] in p.text(MAIN)
    assert p.page.get_attribute(MAIN, "aria-pressed") == "false"


def test_q1_choose_returns_to_offers_with_the_home_ticked_and_saves_nothing_yet(app, rw, phone):
    rid, _, _ = rw.scene()
    homes = page_of(app, rid)["homes"]
    first, second = homes[0]["key"], homes[1]["key"]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap(f"[data-select-home='{first}']")                                   # an earlier pick in the list
    p.wait(f"[data-select-home='{first}'][aria-pressed='true']")
    _open_detail_from_list(p, second)
    p.tap(MAIN)
    p.wait("[data-offers-page][data-offers-state='ready'] [data-view='list']")
    assert "/home/" not in p.page.url, "Q1: back on the Offers list"
    for key in (first, second):
        assert p.count(f"[data-select-home='{key}'][aria-pressed='true']") == 1, ("Q1: ticked after return", key)
    assert "2" in p.text(MAIN), "the list's Book N counts both picks"
    assert p.posts == [] and rw.shortlist(rid) == [], "Q1: nothing is saved before the renter sends"
    p.tap(MAIN)                                                                # send as today (main behaviour)
    p.page.wait_for_function("() => !location.pathname.includes('/offers/')", timeout=4000)
    assert p.posts and set(p.posts[-1].get("keys") or []) == {first, second}, p.posts
    assert len(rw.shortlist(rid)) == 2, "saved through the existing shortlist call"


def test_q1_a_ticked_home_shows_the_chosen_state_and_tapping_keeps_the_tick(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    texts = _home_api(app, rid, key)["texts"]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap(f"[data-select-home='{key}']")
    p.wait(f"[data-select-home='{key}'][aria-pressed='true']")
    _open_detail_from_list(p, key)
    assert len(p.visible(BAR_BTN)) == 1
    assert p.page.get_attribute(MAIN, "aria-pressed") == "true", "Q1: chosen state on the button"
    assert texts["offer_shortlisted"] in p.text(MAIN)
    assert texts.get("offer_pick_home", "\0") not in p.text(MAIN)
    p.tap(MAIN)
    p.wait("[data-offers-page] [data-view='list']")
    assert p.count(f"[data-select-home='{key}'][aria-pressed='true']") == 1, "Q1: the button never unticks"
    assert p.posts == []


# ---------------------------------------------------------------- Q2 broker name on the detail

def test_q2_detail_api_sends_the_broker_name_and_no_number(app, rw):
    rw.named_broker(L, display_name="Linh 0905 777 888", phone="0911222333", zalo="0944555666")
    rid, _, _ = rw.one_home_request(L, price=11_000_000)
    page = page_of(app, rid)
    body = _home_api(app, rid, page["homes"][0]["key"])
    name = body["home"].get("broker_name")
    assert name and name == page["brokers"][0]["name"], ("Q2: the same public name as the list", name)
    assert name.startswith("Linh")
    digits = re.sub(r"\D", "", json.dumps(body, ensure_ascii=False))
    for number in ("0905777888", "0911222333", "0944555666", "911222333", "944555666"):
        assert number not in digits, ("Q2: no phone or Zalo before CB3", number)


def test_q2_detail_contact_card_shows_the_broker_name_and_no_link(app, rw, phone):
    rw.named_broker(L, phone="0911222333", zalo="0944555666")
    rid, _, _ = rw.one_home_request(L, price=11_000_000)
    key = page_of(app, rid)["homes"][0]["key"]
    name = _home_api(app, rid, key)["home"].get("broker_name")
    assert name, "control: the API sends a name"
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page] [data-contact]")
    card = text_of(p, "[data-home-page] [data-contact]")
    assert name in card, ("Q2: name on the contact card", card)
    assert not re.search(r"\d{7}", re.sub(r"\D", "", card)), card
    assert p.count("a[href^='tel:'], a[href*='zalo'], a[href*='t.me']") == 0


# ---------------------------------------------------------------- Q3 greeting from the signed first name

def test_q3_hub_api_name_comes_only_from_the_signed_init_data(app, rw):
    rw.scene()
    status, body = app.call("GET", ME, init=_init({"id": RENTER_TG, "first_name": "Ngọc"}))
    assert status == 200, (status, str(body)[:200])
    assert body.get("renter_name") == "Ngọc", ("Q3: first_name of the verified initData", body.get("renter_name"))
    status, body = app.call("GET", ME, init=_init({"id": RENTER_TG}))
    assert status == 200 and "renter_name" in body and body["renter_name"] is None, "Q3: no name -> null, no fake"
    status, body = app.call("GET", ME, init=_init({"id": RENTER_TG, "first_name": "Ngọc 0905 777 888"}))
    name = body.get("renter_name") or ""
    assert status == 200 and name.startswith("Ngọc"), ("control: the name part stays", name)
    assert "0905777888" not in re.sub(r"\D", "", name), ("Q3: a phone typed in the name never shows", name)
    status, body = app.call("GET", ME, init=_init({"id": RENTER_TG, "first_name": "A" * 60}))
    name = body.get("renter_name") or ""
    assert status == 200 and name.startswith("AAAA") and len(name) <= 40, ("Q3: at most 40 characters", len(name))
    bad = _init({"id": RENTER_TG, "first_name": "Ngọc"}).replace("Ng", "Xg", 1)
    assert app.call("GET", ME, init=bad)[0] == 401, "control: a changed name breaks the signature"


def test_q3_hub_greets_by_the_server_name_and_ignores_init_data_unsafe(app, rw, phone):
    rw.scene()
    p = phone()
    _as_user(p, {"id": RENTER_TG, "first_name": "Ngọc"}, "Mallory")
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-greeting]") == 1
    assert "Ngọc" in p.text("[data-greeting]")
    assert p.text("[data-greeting] [data-avatar]").strip() == "N", "initial avatar"
    assert "Mallory" not in text_of(p, "body"), "Q3: initDataUnsafe is never shown"


def test_q3_no_name_means_no_greeting(app, rw, phone):
    rw.scene()
    status, body = app.call("GET", ME, init=_init({"id": RENTER_TG}))
    assert status == 200 and "renter_name" in body and body["renter_name"] is None, "Q3: the API says 'no name'"
    p = phone()
    _as_user(p, {"id": RENTER_TG}, "Mallory")
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-me-row]") >= 3, "control: the hub is drawn"
    assert p.count("[data-greeting]") == 0, "Q3: no name, no greeting"
    assert "Mallory" not in text_of(p, "body")


# ---------------------------------------------------------------- Q4 hub offers card

def test_q4_hub_api_offers_card_is_built_from_the_live_offers(app, rw):
    rid, _, _ = rw.scene()
    me = me_ok(app)
    card = me.get("offers_card")
    live = _live(page_of(app, rid))
    assert card, "Q4: the request has offers, so the card is sent"
    offers_row = [r for r in me["rows"] if r["kind"] == "offers"][0]
    assert card["path"] == "/offers/" + rid
    assert card["count"] == len(live) == offers_row["count"]
    prices = [h["price_vnd"] for h in live if h.get("price_vnd")]
    assert (card["price_min_vnd"], card["price_max_vnd"]) == (min(prices), max(prices))
    money = prod("renter_text").money
    for value in (min(prices), max(prices)):
        assert money(value / 1_000_000, me["lang"], short=True) in card["price_text"], ("R15 helper", card)
    assert card["thumb"] and card["thumb"] == live[0]["thumb"], "Q4: the photo of the first home in offers order"
    cheapest = min(live, key=lambda h: h["price_vnd"])
    status, _ = app.call("POST", f"/api/renter/offers/{rid}/skip", uid=RENTER_TG, body={"key": cheapest["key"]})
    assert status == 200
    after = me_ok(app).get("offers_card") or {}
    rest = [h["price_vnd"] for h in live if h["key"] != cheapest["key"] and h.get("price_vnd")]
    assert after["count"] == len(live) - 1 and after["price_min_vnd"] == min(rest), "Q4: follows Skip, no cache"


def test_q4_no_offers_means_no_card(app, rw, phone):
    rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    me = me_ok(app)
    assert me["request"], "control: a request exists"
    assert "offers_card" in me and me["offers_card"] is None, "Q4: card only with open offers"
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-offers-card]") == 0


def test_q4_hub_draws_the_offers_card_and_opens_offers_in_one_tap(app, rw, phone):
    rid, _, _ = rw.scene()
    card = me_ok(app).get("offers_card")
    assert card, "Q4: the API sends the card"
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    sel = "[data-offers-card]"
    assert p.count(sel) == 1
    src = p.page.get_attribute(sel + " img", "src") or ""
    assert src.endswith(card["thumb"]), (src, card["thumb"])
    assert card["price_text"] in p.text(sel + " [data-offers-range]"), "price range in its own element"
    assert p.text(sel + " [data-offers-count]").strip().startswith(str(card["count"])), "count in its own element"
    today, first_row = rect(p, "[data-today]"), rect(p, "[data-me-row]")
    box = rect(p, sel)
    assert today["bottom"] <= box["top"] and box["bottom"] <= first_row["top"], "Q4: under Today, above the rows"
    assert p.page.get_attribute(sel, "data-go") == card["path"]
    p.tap(sel)
    p.wait("[data-offers-page]")
    assert "/offers/" + rid in p.page.url.replace("%3A", ":")


def test_q4_one_price_and_all_skipped(app, rw):
    rid, _, _ = rw.one_home_request(L, price=11_000_000)
    me = me_ok(app)
    card = me.get("offers_card")
    assert card and card["price_min_vnd"] == card["price_max_vnd"] == 11_000_000, card
    money = prod("renter_text").money(11, me["lang"], short=True)
    assert card["price_text"] == money, ("Q4: one value when min = max", card["price_text"], money)
    key = page_of(app, rid)["homes"][0]["key"]
    assert app.call("POST", f"/api/renter/offers/{rid}/skip", uid=RENTER_TG, body={"key": key})[0] == 200
    me = me_ok(app)
    assert "offers_card" in me and me["offers_card"] is None, "Q4: every home skipped -> no card"


def test_q1_a_home_saved_on_the_server_opens_in_the_chosen_state(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    status, _ = app.call("POST", f"/api/renter/offers/{rid}/shortlist", uid=RENTER_TG, body={"keys": [key]})
    assert status == 200 and [h for h in page_of(app, rid)["homes"] if h["key"] == key][0]["in_shortlist"]
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    assert len(p.visible(BAR_BTN)) == 1
    assert p.page.get_attribute(MAIN, "aria-pressed") == "true", "Q1: in_shortlist from the server = chosen"


def test_q1_read_only_request_has_no_bottom_button(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    end_closed(rw, rid)
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page] [data-price]")
    assert p.visible(BAR_BTN) == [], "Q1: locked offers -> no Choose button"


def test_q1_detail_opened_by_url_then_choose_ticks_it_in_the_list(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][1]["key"]
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    assert p.page.get_attribute(MAIN, "aria-pressed") == "false"
    p.tap(MAIN)
    p.wait("[data-offers-page][data-offers-state='ready'] [data-view='list']")
    assert p.count(f"[data-select-home='{key}'][aria-pressed='true']") == 1, "Q1: ticked after a direct open"
    assert p.posts == [] and rw.shortlist(rid) == []


# ---------------------------------------------------------------- Q5 renter.css scope

RULES_JS = """() => {
  const sheet = [...document.styleSheets].find(s => (s.href || '').endsWith('/renter.css'));
  if (!sheet) return null;
  const out = [];
  const walk = rules => { for (const r of rules) { if (r.selectorText) out.push(r.selectorText); if (r.cssRules) walk(r.cssRules); } };
  walk(sheet.cssRules);
  return out;
}"""
def _split_top(selector_text):
    """Split a selector list on commas at bracket depth 0 (':is(a, b)' stays one part)."""
    parts, depth, cur = [], 0, ""
    for ch in selector_text:
        depth += ch in "([" and 1 or (ch in ")]" and -1 or 0)
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return parts + [cur]


SCOPED = re.compile(r"^(?:html|body|:root)?\s*\[data-renter[\]=]")


def test_q5_every_renter_css_rule_is_scoped_and_matches_nothing_on_the_broker_hub(app, rw, phone):
    rw.named_broker(L)
    p = phone(tg=L, token=BROKER_TOKEN)
    p.open_root()
    p.wait("[data-nav]")
    selectors = p.page.evaluate(RULES_JS)
    assert selectors is not None, "renter.css is loaded on the mini app (test_p1_index...)"
    assert selectors, "renter.css has rules"
    for text in selectors:
        for part in _split_top(text):
            assert SCOPED.match(part.strip()), ("Q5: rule outside [data-renter]", part)
    hits = p.page.evaluate("""sels => sels.filter(s => { const bare = s.replace(/::?(before|after|placeholder|selection)\\b/g, '');
        try { return document.querySelectorAll(bare).length > 0; } catch (e) { return false; } })""", selectors)
    assert hits == [], ("Q5: renter.css touches the broker hub", hits)
    assert p.count("[data-renter]") == 0


@pytest.mark.parametrize("path,ready", [("/v2/me", ME_STATE.format("ready")), ("offers", "[data-offers-page]"),
                                        ("home", "[data-home-page]")])
def test_q5_renter_screens_sit_inside_the_marker(app, rw, phone, path, ready):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    if path == "offers":
        p.open(rid)
    elif path == "home":
        p.open(rid, tail="/home/" + key, wait=False)
    else:
        go(p, path, ready)
    p.wait(ready)
    inside = p.page.evaluate("s => !!document.querySelector(s).closest('[data-renter]')", ready)
    assert inside, ("Q5: the renter screen root is under [data-renter]", path)
