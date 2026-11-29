"""LANGFIX2 29/11: the first open of the renter app never draws words in the Telegram language before it learns the
language the bot talks in. The app asks GET /api/renter/lang before any other /api/renter/ call (until a language is
chosen or remembered), so pages stay on their empty loading frame until then."""
import sys
import pathlib

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for sub in ("salefix", "cb3", "clientbot", "compare", "contactlog", "reqedit"):
    p = str(_ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from salefix_harness import L, RENTER_TG, app, booked, has_vi, phone, plain, rw  # noqa: E402,F401

pytestmark = pytest.mark.skipif(pytest.importorskip("playwright.sync_api") is None, reason="needs playwright")

_SNAP = """(() => { const k = '__lf2'; const grab = () => { try {
  const seen = JSON.parse(sessionStorage.getItem(k) || '[]'); const t = (document.body && document.body.innerText) || '';
  if (t.trim() && seen.indexOf(t) < 0) { seen.push(t); sessionStorage.setItem(k, JSON.stringify(seen)); } } catch (e) {} };
  setInterval(grab, 10); })()"""


def test_lang_endpoint(app, rw):
    s = booked(app, rw, uids=(L,), uid=L, lang="en")
    status, body = app.call("GET", "/api/renter/lang", uid=RENTER_TG)
    assert status == 200 and body == {"lang": "en"}, (status, body)
    status, body = app.call("GET", "/api/renter/lang", uid=987654321)
    assert status == 200 and body == {"lang": None}, (status, body)


@pytest.mark.parametrize("route,selector", (("offers", "[data-offers-page]"), ("request", "[data-request-state]")))
def test_first_open_never_draws_telegram_language(app, rw, phone, route, selector):
    s = booked(app, rw, uids=(L,), uid=L, lang="en")
    rw.clock.t = rw.intent(s.rid, L)["slot_at"] + 3600 + 60
    p = phone(lang="vi")                                    # Telegram says Vietnamese, the bot talks English
    p.page.add_init_script(_SNAP)
    p.page.goto(p.base + f"/v2/{route}/{s.rid}", wait_until="domcontentloaded", timeout=45000)
    p.page.wait_for_selector(selector, timeout=20000)
    p.page.wait_for_timeout(3000)
    import json
    snaps = json.loads(p.page.evaluate("sessionStorage.getItem('__lf2') || '[]'"))
    assert snaps, "no frame sampled"
    bad = [t[:200] for t in snaps if has_vi(plain(t))]
    assert not bad, f"Vietnamese words drawn before the bot language was known: {bad[:2]}"
