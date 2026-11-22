"""Retest 22/11 (E): at 390x844 the phone-number note (a fixed band) covered the title of the second home card.
Rule: the note is part of the page flow, so at the first frame and at the end of the page no home card box and no
other page block intersects the note box, in the light and the dark scheme."""
import sys
import pathlib

import pytest

for _sub in ("renterui4", "cb3", "compare", "renterui6"):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / _sub))

from test_schedule_mockb import ready  # noqa: E402
from rui4_harness import app, phone, rect, rw  # noqa: E402,F401

BLOCKS = ("[data-schedule-page] .schedule-home", "[data-schedule-page] .schedule-contact",
          "[data-schedule-page] .schedule-bottom-note", "[data-schedule-page] .schedule-homes-card")


def _boxes(p):
    return p.page.evaluate("""(sels) => {
      const r = el => { const b = el.getBoundingClientRect(); return {top: b.top, bottom: b.bottom, left: b.left, right: b.right}; };
      const note = document.querySelector('[data-share-note]');
      return {note: r(note), pos: getComputedStyle(note).position,
              others: sels.flatMap(s => Array.from(document.querySelectorAll(s)).map(r))};
    }""", list(BLOCKS))


def _hits(b):
    n = b["note"]
    return [o for o in b["others"] if o["top"] < n["bottom"] - 0.5 and o["bottom"] > n["top"] + 0.5
            and o["left"] < n["right"] and o["right"] > n["left"]]


@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_share_note_does_not_cover_any_block_at_first_frame_or_end(app, rw, phone, scheme):
    _rid, p = ready(app, rw, phone)
    p.page.emulate_media(color_scheme=scheme)
    p.page.evaluate("s => document.documentElement.setAttribute('data-theme', s)", scheme)
    p.page.wait_for_timeout(200)
    first = _boxes(p)
    assert first["pos"] != "fixed", "the note must flow with the page"
    assert not _hits(first), ("first frame: the note covers a block", first["note"], _hits(first))
    p.scroll_end()
    p.page.wait_for_timeout(300)
    end = _boxes(p)
    assert not _hits(end), ("end of page: the note covers a block", end["note"], _hits(end))
    send = p.page.locator(".actionbar[data-chrome] .actionbar__btn--main").first.bounding_box()
    assert end["note"]["bottom"] <= send["y"] + 1, "the note ends above the send button"
    p.page.screenshot(path=str(pathlib.Path(__file__).with_name("note_flow_" + scheme + ".png")))
