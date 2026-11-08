"""SWIPEFIX acceptance tests: the left-edge swipe back (router.js installEdgeSwipe) measured frame by frame.

Spec: .coord/swipefix/spec.md.  ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail.
Run:  LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/swipefix -q -p no:cacheprovider

Path for every test: /v2/listings (24 rows with photos) -> scroll 900 px -> tap row 6 -> detail ->
finger from x=8 moving right, one touchmove per frame -> lift.  Spec section numbers in each message.

Measured on main dc25b5d (Chromium 390x844, touch):
  red   test_no_horizontal_overflow_while_swiping      overflow 19..390 px every swipe frame (spec 2.4)
  red   test_dim_fades_out_without_a_step              dim 0.107 -> 0 in one frame at dx=70 (spec 2.1)
  red   test_unrelated_write_does_not_recreate_images  24/24 <img> recreated, 24 image requests (spec 2.3)
  green test_previous_page_never_moves                 row top constant, scroll 900 restored (guard, spec 2.2)
  green test_every_frame_painted_and_one_motion        guard (spec 2.1, 2.4)
  green test_plain_back_keeps_images                   guard (spec 2.3)
  green test_real_change_still_reaches_the_list        guard: the fix must not just switch reloads off
  green test_short_swipe_springs_back_cleanly          guard for the cancel path
"""
import pytest

from swp_harness import BROKER, LIST_SCROLL, launch, open_list_then_detail, site, swipe_back  # noqa: F401

pw = pytest.importorskip("playwright.sync_api")


def _swipe_frames(r):
    """Frames from the first frame the swiped page moved until the end of the recording."""
    frames = r["frames"]
    first = next(i for i, f in enumerate(frames) if f["curLeft"] not in (None, 0))
    return frames[first:]


def _back(site, dx=150, steps=8, before_swipe=None):
    with pw.sync_playwright() as p:
        b, page, images = launch(p)
        try:
            before = open_list_then_detail(page, site)
            if before_swipe:
                before_swipe(page)
            n = len(images)
            r = swipe_back(page, dx=dx, steps=steps)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(200)
            r["img_requests"] = len(images) - n
            r["added"], r["removed"] = page.evaluate("() => [window.__swp.added, window.__swp.removed]")
            r["before"] = before
            r["row_html"] = page.evaluate(
                "go => (document.querySelector('section.view[data-path=\"/listings\"] [data-go=\"' + go + '\"]') || {}).outerHTML || ''",
                before["go"])
            return r
        finally:
            b.close()


def test_no_horizontal_overflow_while_swiping(site):
    r = _back(site)
    assert r["path"] == "/v2/listings", "setup: the swipe must go back to the list"
    worst = max(f["hOverflow"] for f in _swipe_frames(r))
    assert worst <= 1, (
        f"SWIPEFIX spec 2.4: the document became {worst} px wider than the screen while the page slid. "
        "A horizontally scrollable document lets iOS pan/rubber-band the whole web view under the same "
        "finger (a second slide on top of ours). The sliding page must not create scrollable overflow "
        "(e.g. overflow-x: clip on the page host, or slide a fixed layer).")


def test_dim_fades_out_without_a_step(site):
    r = _back(site, dx=70, steps=6)       # just over the 60 px threshold: the darkest leftover dim
    assert r["path"] == "/v2/listings"
    frames = r["frames"][r["liftAt"]:]
    steps = [abs(b["dim"] - a["dim"]) for a, b in zip(frames, frames[1:])]
    worst = max(steps) if steps else 0
    assert worst <= 0.03, (
        f"SWIPEFIX spec 2.1: the shade over the previous page jumped by {worst:.3f} opacity in one frame "
        "(it stays at the drag value during the slide, then vanishes when the page is swapped = a flash). "
        "The shade must fade with the slide and be 0 when the slide ends.")


def test_unrelated_write_does_not_recreate_images(site):
    def unrelated_write(page):
        # A successful POST that changes nothing the list shows (the "Nâng cấp" request).
        res = page.evaluate("async () => { const v = TrueNestAPI.writeVersion();"
                            " await TrueNestAPI.requestPremium('premium'); return [v, TrueNestAPI.writeVersion()]; }")
        assert res[1] == res[0] + 1, f"setup: the POST must count as a write, got {res}"
    r = _back(site, before_swipe=unrelated_write)
    assert r["path"] == "/v2/listings"
    assert r["added"] == 0 and r["removed"] == 0, (
        f"SWIPEFIX spec 2.3: going back after a write that does not change the list recreated "
        f"{r['added']} <img> (removed {r['removed']}); every photo flashes like a reload. "
        "A quiet reload whose data is unchanged must leave the DOM untouched.")
    assert r["img_requests"] == 0, f"SWIPEFIX spec 2.3: {r['img_requests']} photos were requested again"


def test_previous_page_never_moves(site):
    r = _back(site)
    assert r["path"] == "/v2/listings"
    tops = [f["rowTop"] for f in _swipe_frames(r) if f["rowTop"] is not None]
    expected = r["before"]["top"]
    off = [t for t in tops if abs(t - expected) > 2]
    assert tops and not off, (f"SWIPEFIX spec 2.2: the list row left at top={expected} was painted at {off[:5]} "
                              "during/after the swipe; the previous page must not move.")
    assert abs(r["y"] - LIST_SCROLL) <= 2, f"SWIPEFIX spec 2.2: list scroll restored to {r['y']}, not {LIST_SCROLL}"


def test_every_frame_painted_and_one_motion(site):
    r = _back(site)
    frames = _swipe_frames(r)
    bad = [i for i, f in enumerate(frames) if not f["covered"]]
    assert not bad, f"SWIPEFIX spec 2.1: frames {bad[:5]} had a screen point no page covered (flash)"
    many = [(i, f["transforms"], f["anims"]) for i, f in enumerate(frames) if f["transforms"] > 1 or f["anims"] > 1]
    assert not many, f"SWIPEFIX spec 2.4: more than one page moving at once in frames {many[:5]}"
    opaque = [i for i, f in enumerate(frames)
              if f["curLeft"] is not None and f["curLeft"] < 389 and f["curBg"] in (None, "rgba(0, 0, 0, 0)")]
    assert not opaque, f"SWIPEFIX spec 2.1: the sliding page lost its background while on screen in frames {opaque[:5]}"


def test_plain_back_keeps_images(site):
    r = _back(site)
    assert r["path"] == "/v2/listings"
    assert r["added"] == 0 and r["removed"] == 0 and r["img_requests"] == 0, (
        f"SWIPEFIX spec 2.3: plain back recreated {r['added']} <img>, requested {r['img_requests']}")


def test_real_change_still_reaches_the_list(site):
    holder = {}

    def change_status(page):
        go = page.evaluate("() => window.__swp.rowGo")
        lid = go.split("/listings/", 1)[1]
        holder["html"] = page.evaluate(
            "go => document.querySelector('section.view[data-path=\"/listings\"] [data-go=\"' + go + '\"]').outerHTML", go)
        page.evaluate("id => TrueNestAPI.setListingStatus(id, 'rented')", lid)
    r = _back(site, before_swipe=change_status)
    assert r["path"] == "/v2/listings"
    assert r["row_html"] and r["row_html"] != holder["html"], (
        "SWIPEFIX spec 2.3: after the listing was marked rented, going back must still show the new "
        "state (skip the redraw only when the data is unchanged; never switch reloads off).")


def test_short_swipe_springs_back_cleanly(site):
    with pw.sync_playwright() as p:
        b, page, _ = launch(p)
        try:
            open_list_then_detail(page, site)
            path = page.evaluate("location.pathname")
            r = swipe_back(page, dx=40, steps=5)
            assert r["path"] == path, "a 40 px swipe must not go back"
            state = page.evaluate("""() => {
              const l = document.querySelector('section.view[data-path="/listings"]');
              const c = [...document.querySelectorAll('section.view')].find(v => !v.hidden && v !== l);
              return { listHidden: l.hidden, listStyle: l.getAttribute('style') || '',
                       curTransform: getComputedStyle(c).transform, over: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""")
            assert state["listHidden"] and "fixed" not in state["listStyle"], f"previous page not restored: {state}"
            assert state["curTransform"] == "none" and state["over"] <= 1, f"current page not back in place: {state}"
        finally:
            b.close()
