"""COMPARE acceptance harness (31/10/2026). Spec: .coord/clientbot/spec-compare.md

ACCEPTANCE FILE: written by the gate. Codex must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the REQEDIT world (temporary SQLite file, ONE fake clock, fake bot, real threaded HTTP server, two bot
tokens). New here:
- the approved scene of sample D: four brokers, five homes, a renter who stated price, rooms, area, move-in and pets;
- homes with every private field filled in, so the privacy scan is real;
- Phone: the real mini app in headless Chromium, 390 px, with initData signed by the sale bot.

New product functions are reached only through need()/prod(): missing = AssertionError in that test.
Time: rw.clock for everything the domain does. api_renter takes real time, so the HTTP tests for an expired request
write expires_at relative to real time.
"""
import json
import os
import pathlib
import sqlite3
import sys
import time
from contextlib import closing
from urllib.parse import quote

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_ACC = _HERE.parent
sys.path.insert(0, str(_ACC / "reqedit"))

from reqedit_harness import (  # noqa: E402,F401
    B1, B2, B3, B4, B5, B6, BROKER_TOKEN, DAY, HOUR, LANGS, ORIGINAL, OTHER_TG, RENTER_NAME, RENTER_PHONE, RENTER_TG,
    ROOT, SALE_TOKEN, THIRD_TG, Http, RWorld, bot_fields, need, prod, run, sign_init_data, vn_date,
)

ROUTE = "/api/renter/offers/"
L, T, M, H = 77000101, 77000102, 77000103, 77000104       # Linh, Tuan, Mai, Hung: long ids so a scan cannot miss
NAMES = {L: "Linh Trần", T: "Tuấn Võ", M: "Mai Phạm", H: "Hùng Lê"}
ACCENTS = {"blue", "orange", "purple", "red", "green", "teal"}
SON_TRA = [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}]


class CWorld(RWorld):
    def named_broker(self, uid, name=None, **columns):
        self.db.get_or_create_broker(uid, f"user{uid}", name or NAMES.get(uid, f"Broker {uid}"))
        if columns:
            sets = ", ".join(f"{k}=?" for k in columns)
            with closing(sqlite3.connect(self.path)) as conn:
                conn.execute(f"UPDATE brokers SET {sets} WHERE user_id=?", (*columns.values(), uid))
                conn.commit()
        return uid

    def home(self, uid, price=12_000_000, bedrooms=2, district="Sơn Trà", raw="x" * 80, **parsed):
        """One live listing of this broker; parsed carries the rest."""
        self.named_broker(uid)
        data = {"price_vnd": price, "bedrooms": bedrooms, "district": district, "property_type": "apartment"}
        data.update(parsed)
        return self.db.create_listing(uid, status="submitted", parsed=data, raw_text=raw,
                                      photo_file_ids=["1", "2", "3"])

    def offer(self, uid, mr, ids):
        """The broker presses Send: one row in match_responses, the real path."""
        from webapp import api
        # LEADPRIO L2/L4 (owner 2/11): inside the 30-minute window only listings scoring >= 50 may be sent, so a
        # listing below 50 gets the cheapest missing quality fields first (nothing a compare page shows).
        for lid in ids:
            self.lift_to_50(lid)
        body, code = api.submit_propose(uid, mr, list(ids))
        assert code == 200, (uid, body)
        self.clock.advance(60)
        return body

    def lift_to_50(self, listing_id):
        from db import listing_rules
        extras = (("min_lease_months", 6), ("electricity_price", 3500), ("water_price", 100000),
                  ("description", "Căn hộ sáng sủa, gần biển, đi bộ ra chợ và trường học."), ("deposit_months", 1),
                  ("bathrooms", 1), ("area_m2", 60))
        for key, value in extras:
            if listing_rules.listing_quality(self.db.get_listing(listing_id)) >= 50:
                return
            if self.db.get_listing(listing_id)["parsed"].get(key) is None:
                self.set_parsed(listing_id, **{key: value})

    def set_status(self, listing_id, status):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE tg_listings SET status=? WHERE id=?", (status, listing_id))
            conn.commit()

    def set_parsed(self, listing_id, **changes):
        """Change a listing behind the API: the only way to build a row the forms now refuse."""
        with closing(sqlite3.connect(self.path)) as conn:
            parsed = json.loads(conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (listing_id,)).fetchone()[0])
            for key, value in changes.items():
                if value is None:
                    parsed.pop(key, None)
                else:
                    parsed[key] = value
            conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps(parsed), listing_id))
            conn.commit()

    def intents(self, rid):
        return self.q("SELECT * FROM renter_contact_intents WHERE request_id=? ORDER BY broker_id", rid)

    def shortlist(self, rid):
        return self.q("SELECT * FROM renter_shortlist WHERE request_id=? ORDER BY broker_id, listing_id", rid)

    def scene(self, tg=RENTER_TG, lang="vi"):
        """Sample D. Fit: a 5, c 5, b 4, d 4, e 4. Brokers: Linh, Tuan, Mai, Hung. Offers are sent in the REVERSE of
        the expected order, so any code that keeps insertion order is caught."""
        ok_date = vn_date(self, 3)
        move_in = vn_date(self, 10)
        ids = {
            "a": self.home(L, 11_000_000, building_name="Monarchy", area_m2=68, pet_policy="allowed",
                           available_from=ok_date, deposit_months=2, furnishing="full", bathrooms=2),
            "d": self.home(L, 12_000_000, building_name="Sơn Thủy", area_m2=70, pet_policy="ask",
                           available_from=ok_date, deposit_months=2, furnishing="basic", bathrooms=1),
            "c": self.home(T, 12_500_000, building_name="Sơn Thủy", area_m2=74, pet_policy="allowed",
                           available_from=ok_date, deposit_months=2, furnishing="full", bathrooms=2),
            "b": self.home(M, 10_500_000, building_name="Monarchy", area_m2=68, pet_policy="ask",
                           available_from=ok_date, deposit_months=1, furnishing="full", bathrooms=2),
            "e": self.home(H, 12_000_000, building_name="Pearl", area_m2=65, pet_policy="ask",
                           available_from=ok_date, deposit_months=1, furnishing="full", bathrooms=1),
        }
        rid = self.request({"areas": SON_TRA, "district": "Sơn Trà", "move_in": move_in, "pets": "allowed"},
                           tg=tg, lang=lang)
        mr = self.mr_of(rid)
        self.offer(H, mr, [ids["e"]])
        self.offer(M, mr, [ids["b"]])
        self.offer(T, mr, [ids["c"]])
        self.offer(L, mr, [ids["d"], ids["a"]])
        return rid, mr, ids

    def one_home_request(self, uid=L, tg=RENTER_TG, lang="vi", **home):
        lid = self.home(uid, **home)
        rid = self.request({"areas": SON_TRA, "district": "Sơn Trà"}, tg=tg, lang=lang)
        mr = self.mr_of(rid)
        self.offer(uid, mr, [lid])
        return rid, mr, lid


@pytest.fixture
def rw(monkeypatch, tmp_path):
    return CWorld(monkeypatch, str(tmp_path / "compare.db"))


@pytest.fixture
def app(rw, monkeypatch):
    server = prod("webapp.server")
    # api_renter does "from db.core import _now". When this fixture is what first imports it, db.core._now is the fake
    # clock of that test's world, and api_renter keeps that one frozen clock for the whole run. Keep the promise in the
    # docstring above: over HTTP, api_renter takes real time.
    monkeypatch.setattr(prod("api_renter"), "_now", time.time)
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", SALE_TOKEN, raising=False)
    monkeypatch.setattr(server, "DEV_MODE", False)
    h = Http(server)
    h.world = rw
    yield h
    h.close()


def say(kind, lang, **slots):
    """A text of this screen. Missing = AssertionError, not the KeyError of renter_text.get."""
    need("renter.renter_text", "OFFER_KINDS")
    return prod("renter.renter_text").get(kind, lang, **slots)


def page_of(app, rid, uid=RENTER_TG):
    """GET the screen. A missing route is a plain assertion failure here."""
    status, body = app.call("GET", ROUTE + rid, uid=uid)
    assert status == 200, (status, body)
    for key in ("request", "summary", "brokers", "homes", "best", "texts"):
        assert key in body, f"{key} missing from the offers answer"
    return body


def home_of(page, key):
    found = [h for h in page["homes"] if h["key"] == key]
    assert len(found) == 1, key
    return found[0]


def order(page):
    return [h["key"] for h in page["homes"]]


def key_for(page, price):
    """The opaque key of the home with this price (scene prices are unique except 12tr, see key_for_broker)."""
    found = [h["key"] for h in page["homes"] if h["price_vnd"] == price]
    assert len(found) == 1, (price, found)
    return found[0]


def broker_key(page, name):
    found = [b["key"] for b in page["brokers"] if b["name"] == name]
    assert len(found) == 1, (name, found)
    return found[0]


def keys_of(page, *names):
    return [broker_key(page, n) for n in names]


def walk_keys(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk_keys(v)


def home_keys_of(page, *names):
    """Every home key of the named brokers (CB3: the renter ticks homes, not brokers)."""
    return [k for n in names for b in page["brokers"] if b["name"] == n for k in b["home_keys"]]


def post_shortlist(app, rid, keys, uid=RENTER_TG):
    return app.call("POST", ROUTE + rid + "/shortlist", uid=uid, body={"keys": keys})


def expire(rw, rid):
    """The request ran out by the clock; nothing has flipped its status yet (the lazy case)."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET expires_at=? WHERE id=?", (time.time() - 60, rid))
        conn.commit()


# ---- the phone -------------------------------------------------------------------------------------------------

TG_STUB = """
(() => {
  const btn = () => ({ _h: [], visible: false, onClick(f) { this._h.push(f); }, offClick(f) { this._h = this._h.filter(x => x !== f); },
    show() { this.visible = true; }, hide() { this.visible = false; }, setText() {}, setParams() {}, enable() {}, disable() {},
    showProgress() {}, hideProgress() {} });
  window.Telegram = { WebApp: {
    initData: %(init)s, initDataUnsafe: { user: { id: 1, language_code: %(lang)s }, start_param: %(start)s },
    version: '8.0', platform: 'ios', colorScheme: 'light',
    isVersionAtLeast: () => true, ready() {}, expand() {}, requestFullscreen() {}, exitFullscreen() {},
    onEvent() {}, offEvent() {}, setHeaderColor() {}, setBackgroundColor() {}, setBottomBarColor() {},
    enableClosingConfirmation() {}, disableClosingConfirmation() {}, enableVerticalSwipes() {}, disableVerticalSwipes() {},
    showConfirm(m, cb) { cb(true); }, showAlert(m, cb) { if (cb) cb(); }, showPopup(p, cb) { if (cb) cb('ok'); },
    openTelegramLink() {}, openLink() {}, close() {}, shareMessage() {},
    HapticFeedback: { impactOccurred() {}, notificationOccurred() {}, selectionChanged() {} },
    BackButton: btn(), MainButton: btn(), SecondaryButton: btn(), SettingsButton: btn(),
    safeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 }, contentSafeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 },
    viewportHeight: 844, viewportStableHeight: 844 } };
})();
"""

MAIN = ".actionbar[data-chrome] .actionbar__btn--main"


_SHARED = {"pw": None, "browser": None}
_STATIC_CACHE = {}      # "static/v2/x.js?v=hash" -> (status, headers, body); emptied with the shared browser


def _shared_browser():
    """One headless Chromium for every Phone of a test module (a Phone is a fresh context + page, which is as isolated
    as a fresh browser: own cookies, storage, cache, routes).  Starting Playwright + Chromium per Phone cost ~1-2 s
    each; tests/conftest.py closes this browser when a module ends so plain `with sync_playwright()` tests elsewhere
    never meet a live shared instance."""
    b = _SHARED["browser"]
    if b is not None and not _driver_gone(b) and b.is_connected():
        return b
    shutdown_shared_browser()
    from playwright.sync_api import sync_playwright
    _SHARED["pw"] = sync_playwright().start()
    _SHARED["browser"] = _SHARED["pw"].chromium.launch(headless=True)
    return _SHARED["browser"]


def _driver_gone(obj):
    """True once Playwright's event loop has ended (its driver process exited, or the loop died on an error).
    The sync API does not raise then: every later call queues a task on the stopped loop and switches forever to the
    finished dispatcher greenlet, so one Phone.close() hung a -n 4 worker until the gate killed it (measured 27/11:
    test_s3_states loading test failed, its teardown sat in page.unroute_all; reproduced by killing the driver).
    The dispatcher greenlet itself is usually not dead yet at that point (it is parked inside the loop callback that
    woke the failing call, and only dies on the next switch), so look at the transport, which knows the pipe ended."""
    fiber = getattr(obj, "_dispatcher_fiber", None)
    if fiber is not None and fiber.dead:
        return True
    transport = getattr(getattr(getattr(obj, "_impl_obj", None), "_connection", None), "_transport", None)
    for name in ("on_error_future", "_stopped_future"):
        fut = getattr(transport, name, None)
        if fut is not None and fut.done():
            return True
    return False


def shutdown_shared_browser():
    b, pw = _SHARED["browser"], _SHARED["pw"]
    _SHARED["browser"] = _SHARED["pw"] = None
    _STATIC_CACHE.clear()
    if b is not None and _driver_gone(b):
        b = None                       # browser.close() would spin; pw.stop() only tidies the dead loop
    for fn in (b and b.close, pw and pw.stop):
        if fn:
            try:
                fn()
            except Exception:  # noqa: BLE001 - already gone
                pass


class Phone:
    """Every helper that waits turns a timeout into an AssertionError (rule G1)."""

    def __init__(self, app, tg=RENTER_TG, token=SALE_TOKEN, lang="vi", start=None, hook=None):
        self.base = f"http://127.0.0.1:{app.port}"
        self.posts = []
        self.hook = hook
        self.browser = _shared_browser()
        self.context = self.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        self.pw = self.context
        self.page = self.context.new_page()
        self.page.set_default_timeout(4000)
        stub = TG_STUB % {"init": json.dumps(sign_init_data(token, tg)), "lang": json.dumps(lang),
                          "start": json.dumps(start)}
        self.page.add_init_script(stub)
        self.page.route("**/*", self._route)
        self.page.on("request", self._on_request)

    def _route(self, route):
        try:
            return self._route_inner(route)
        except Exception:  # noqa: BLE001 - the test ended while this request was in flight (route.fetch/body: 'Response has been disposed').
            if self.pw is None:        # close() ran: late handler errors surface in the NEXT test's new_context(); drop them
                return None
            raise

    def _route_inner(self, route):
        if not route.request.url.startswith(self.base):
            return route.abort()
        if self.hook and self.hook(route):
            return None
        if route.request.method == "GET" and "/static/" in route.request.url:
            return self._static(route)
        return route.continue_()

    def _static(self, route):
        """A page load is ~36 static files, ~0.4 s each through the test server on Windows.  The files cannot change
        inside one test module and their urls carry a content hash (?v=), so fetch each once and serve it from memory
        (hooks above still win, so tests that swap a file keep working)."""
        key = route.request.url.split("127.0.0.1:", 1)[1].split("/", 1)[1]
        hit = _STATIC_CACHE.get(key)
        if hit is None:
            resp = route.fetch()
            hit = (resp.status, {k: v for k, v in resp.headers.items()
                                 if k.lower() not in ("content-length", "content-encoding", "transfer-encoding")},
                   resp.body())
            if hit[0] == 200:
                _STATIC_CACHE[key] = hit
        return route.fulfill(status=hit[0], headers=hit[1], body=hit[2])

    def _on_request(self, req):
        if req.method == "POST" and "/shortlist" in req.url:
            self.posts.append(json.loads(req.post_data or "{}"))

    def close(self):
        if self.pw:
            ctx, self.pw = self.pw, None
            if _driver_gone(ctx):
                return                 # nothing left to close; any call here would spin forever
            try:
                self.page.unroute_all(behavior="ignoreErrors")   # let in-flight handlers finish before the context goes
            except Exception:  # noqa: BLE001
                pass
            try:
                ctx.close()
            except Exception:  # noqa: BLE001 - the shared browser may already be closed at module end
                pass

    def open(self, rid, tail="", wait=True):
        self.page.goto(self.base + "/v2/offers/" + quote(rid, safe=":") + tail, wait_until="domcontentloaded", timeout=45000)
        if wait:
            self.wait("[data-offers-page]")

    def open_root(self):
        self.page.goto(self.base + "/v2/", wait_until="domcontentloaded")

    def wait(self, selector, state="visible", timeout=4000):
        try:
            self.page.wait_for_selector(selector, state=state, timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - a missing element is an assertion, never an error
            raise AssertionError(f"{selector} did not become {state}: {str(exc)[:160]}") from None

    def count(self, selector):
        return self.page.locator(selector).count()

    def visible(self, selector):
        loc = self.page.locator(selector)
        return [i for i in range(loc.count()) if loc.nth(i).is_visible()]

    def tap(self, selector, index=None):
        self.wait(selector)
        loc = self.page.locator(selector)
        shown = self.visible(selector)
        assert shown, f"{selector} is not visible"
        loc.nth(shown[0] if index is None else shown[index]).click()
        self.page.wait_for_timeout(120)

    def text(self, selector=None):
        return self.page.locator(selector or "body").first.inner_text()

    def tick(self, key):
        self.tap(f'[data-select-home="{key}"]')

    def to_view(self, name):
        self.tap(f'[data-view-switch="{name}"]')

    def main_button(self):
        """The one bottom button: its text, or None when it is not shown."""
        shown = self.visible(MAIN)
        assert len(shown) <= 1, "more than one main button"
        return self.page.locator(MAIN).nth(shown[0]).inner_text() if shown else None

    def scroll_end(self):
        self.page.evaluate("""() => {
          const go = el => { el.scrollTop = 1e7; };
          go(document.scrollingElement);
          document.querySelectorAll('.view, .view *').forEach(el => {
            const s = getComputedStyle(el).overflowY;
            if ((s === 'auto' || s === 'scroll') && !el.hasAttribute('data-compare-scroll')) go(el);
          });
        }""")
        self.page.wait_for_timeout(100)

    def bottom_of(self, selector):
        loc = self.page.locator(selector)
        shown = self.visible(selector)
        assert shown, f"{selector} is not visible"
        return loc.nth(shown[-1]).evaluate("el => el.getBoundingClientRect().bottom")

    def top_of_bar(self):
        return self.page.locator(".actionbar[data-chrome]").first.evaluate("el => el.getBoundingClientRect().top")

    def page_width(self):
        return self.page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")


@pytest.fixture
def phone(app):
    made = []

    def make(**kw):
        p = Phone(app, **kw)
        made.append(p)
        return p
    yield make
    for p in made:
        p.close()
