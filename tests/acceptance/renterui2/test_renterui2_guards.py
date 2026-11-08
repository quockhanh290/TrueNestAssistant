"""RENTERUI2 guards (Opus round 0, 08/11/2026). Rule R21: Codex must not edit this file.

NOT xfail: these hold on main today and must stay green after RENTERUI2 (R25 keep main, P3/P6 scope, P5 no mock
data). Each one is proven able to fail by a mutation in MUTATIONS.md (G1, R5), not by a red run today.
"""
import pytest

from rui2_harness import (MOCK_ONLY, FIT, booked, changed_since_base, page_of, serve_main, text_of)
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)


def _compare_html(p, rid):
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap("[data-view-switch='compare']")
    p.wait("[data-view='compare']")
    return p.page.locator("[data-view='compare']").first.evaluate("el => el.outerHTML")


def test_r25_compare_view_is_byte_identical_to_main(app, rw, phone):
    """Spec 2.3: the compare view belongs to lane 3; RENTERUI2 must render it exactly as main does."""
    rid, _, _ = rw.scene()
    hook = serve_main("pages-offers.js")
    p = phone(hook=hook)
    old = _compare_html(p, rid)
    hook.state["on"] = False                               # same browser, today's pages-offers.js
    new = _compare_html(p, rid)
    assert "data-compare-table" in old, "control: main drew the compare table"
    assert new == old, "the compare view changed (pages-offers.js compareView/row/cell/picture/fitLabel)"


@pytest.mark.parametrize("path,selector", [("/v2/me/privacy", "[data-privacy-page] [data-privacy-row]"),
                                           ("/v2/history/{rid}", "[data-history-page]")])
def test_r25_privacy_and_history_pages_are_identical_to_main(app, rw, phone, path, selector):
    """P6 + lane 5: /me/privacy and /history keep main's markup (they share helpers with the hub in pages-me.js)."""
    s = booked(app, rw)
    url = path.format(rid=s.rid)

    def grab(p):
        p.page.goto(p.base + url, wait_until="domcontentloaded")
        p.wait(selector)
        p.page.wait_for_load_state("networkidle")       # every API answer painted, no fixed sleep
        return p.page.locator(selector.split(" ")[0]).first.evaluate("el => el.outerHTML")
    hook = serve_main("pages-me.js")
    p = phone(hook=hook)
    old = grab(p)
    hook.state["on"] = False
    new = grab(p)
    assert new == old, f"{url} changed"


def test_p6_and_other_lanes_files_untouched():
    """P6 (/kho, /request, /history later) and files other lanes own (brief: app2.css, pages-schedule.js, api.py)."""
    owned_elsewhere = ["webapp/static/v2/app2.css", "webapp/static/v2/pages-schedule.js", "webapp/api.py",
                       "webapp/static/v2/pages-kho.js", "webapp/static/v2/pages-request.js",
                       "webapp/static/v2/kho.css", "webapp/static/v2/pages-kept.js", "webapp/static/v2/pages-contacts.js",
                       "webapp/static/v2/router.js", "webapp/static/v2/api2.js"]
    assert changed_since_base(owned_elsewhere) == []


def test_p5_no_mock_only_data_on_the_three_screens(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    fits = [h["fit_text"] for h in page["homes"]]
    p = phone()
    for path, selector in (("/v2/me", "[data-me-page][data-me-state='ready']"),
                           ("/v2/offers/" + rid, "[data-offers-page]"),
                           ("/v2/offers/" + rid + "/home/" + page["homes"][0]["key"], "[data-home-page]")):
        p.page.goto(p.base + path, wait_until="domcontentloaded")
        p.wait(selector)
        body = text_of(p, selector)
        for word in MOCK_ONLY:
            assert word not in body, (path, word)
        for hit in FIT.findall(body):
            assert any(hit.replace(" ", "") in f.replace(" ", "") for f in fits), (path, hit)


def _lane_js(name):
    from rui2_harness import V2
    return (V2 / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["pages-me.js", "pages-offers.js"])
def test_claude_md_layers_screen_files_never_call_fetch_telegram_or_location(name):
    """CLAUDE.md B8 / A5: only the platform wrapper reads window.Telegram and location; only api2.js calls fetch."""
    import re
    text = _lane_js(name)
    for pattern, what in ((r"\bfetch\s*\(", "fetch("), (r"\bwindow\.Telegram\b", "window.Telegram"),
                          (r"(?<![\w.])location\s*\.", "location.")):
        assert not re.search(pattern, text), (name, what)


def test_q1_offers_page_keeps_web_storage_for_the_text_cache_only():
    """Spec item 8: carried picks live in memory only. Main uses sessionStorage only for TEXT_STORE (the text
    cache); no other key, no localStorage, no Telegram CloudStorage / DeviceStorage."""
    import re
    text = _lane_js("pages-offers.js")
    for word in ("localStorage", "CloudStorage", "DeviceStorage", "indexedDB"):
        assert word not in text, ("pages-offers.js must not store picks", word)
    calls = re.findall(r"sessionStorage\s*\.\s*(\w+)\s*\(\s*([^,)]*)", text)
    assert calls, "control: main's text cache is still read through sessionStorage"
    assert {arg.strip() for _, arg in calls} == {"TEXT_STORE"}, ("only the text cache key", calls)
    assert len(re.findall(r"sessionStorage", text)) == len(calls), "no other sessionStorage use (aliases, [] access)"


def test_renter_text_only_gains_lines_on_this_branch():
    """Spec section 2: renter_text.py is also edited by the s9b branch; lane 2 only ADDS keys, never edits a line."""
    import subprocess
    from rui2_harness import MAIN_REF, ROOT
    base = subprocess.run(["git", "merge-base", "HEAD", "main"], cwd=str(ROOT), capture_output=True, text=True)
    ref = base.stdout.strip() or MAIN_REF
    out = subprocess.run(["git", "diff", "-U0", ref, "--", "renter_text.py"], cwd=str(ROOT), capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    removed = [line for line in out.stdout.splitlines() if line.startswith("-") and not line.startswith("---")]
    assert removed == [], ("renter_text.py: lines removed or changed", removed[:5])
