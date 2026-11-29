"""LANGFIX 29/11 (Khanh): a renter who has not picked a language sees the mini app in the language they talk to the bot
in (the request language), not the Telegram one. A pick made in the app still wins. No request: follow Telegram.

Own database per test (cb3 harness, BOT_DB_PATH under tmp_path). Pages open straight from a bot button, i.e. never via /me."""
import sys
import pathlib

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for sub in ("salefix", "cb3", "clientbot", "compare", "contactlog", "reqedit"):
    p = str(_ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from salefix_harness import L, RENTER_TG, app, booked, lang_ok, phone, plain, rw, words  # noqa: E402,F401

pytestmark = pytest.mark.skipif(pytest.importorskip("playwright.sync_api") is None, reason="needs playwright")

PAGES = (("offers", "[data-offers-page]"), ("debrief", "[data-debrief-page]"), ("request", "[data-request-page]"))


def _watch(p):
    seen = []
    p.page.on("request", lambda r: seen.append((r.url, r.headers.get("x-app-lang"))) if "/api/renter/" in r.url else None)
    return seen


def _due(rw, s):
    rw.clock.t = rw.intent(s.rid, L)["slot_at"] + 3600 + 60


@pytest.mark.parametrize("route,selector", PAGES[:2])
def test_unchosen_renter_gets_the_request_language(app, rw, phone, route, selector):
    s = booked(app, rw, uids=(L,), uid=L, lang="en")
    _due(rw, s)
    p = phone(lang="vi")                                    # Telegram says Vietnamese, the bot talks English
    seen = _watch(p)
    p.go(f"/v2/{route}/{s.rid}", selector)
    text = plain(words(p, selector))
    assert lang_ok(text, "en"), f"/{route}: Vietnamese words for an English request: {text[:300]!r}"
    scoped = [h for u, h in seen if f"/api/renter/{route}/" in u]
    assert scoped and all(h is None for h in scoped), f"no pick yet: the request screen must not force a language: {scoped}"


def test_request_screen_language(app, rw, phone):
    s = booked(app, rw, uids=(L,), uid=L, lang="en")
    p = phone(lang="vi")
    seen = _watch(p)
    p.page.goto(p.base + "/v2/request/" + s.rid, wait_until="domcontentloaded", timeout=45000)
    p.page.wait_for_timeout(2500)
    scoped = [h for u, h in seen if "/api/renter/request/" in u]
    assert scoped and all(h is None for h in scoped), scoped


def test_chosen_vietnamese_wins_over_an_english_request(app, rw, phone):
    s = booked(app, rw, uids=(L,), uid=L, lang="en")
    _due(rw, s)
    p = phone(lang="en")
    p.page.add_init_script("try { localStorage.setItem('renter_lang', 'vi'); } catch (e) {}")
    seen = _watch(p)
    p.go(f"/v2/offers/{s.rid}", "[data-offers-page]")
    scoped = [h for u, h in seen if "/api/renter/offers/" in u]
    assert scoped and all(h == "vi" for h in scoped), scoped


def test_no_request_follows_telegram(app, rw, phone):
    p = phone(lang="ko")
    seen = _watch(p)
    p.page.goto(p.base + "/v2/me/profile", wait_until="domcontentloaded", timeout=45000)
    p.page.wait_for_timeout(2500)
    unscoped = [h for u, h in seen if "/api/renter/profile" in u]
    assert unscoped and all(h == "ko" for h in unscoped), unscoped
