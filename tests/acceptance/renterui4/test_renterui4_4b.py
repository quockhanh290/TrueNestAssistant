"""RENTERUI4 step 4b (Opus round 0, 08/11/2026). R21: do not edit. Spec: _spec_renterui4.md section 7.

Owner 08/11: the booked screen opens in one tap from the hub's Today row, and the S8 messages' "View schedule" button
opens it. Both live in files other lanes are editing now:
- renter_hub.py (Today "viewing" row path) - RENTERUI2 (lane 2) is editing it;
- feat_renter_outbox.py (S8 evening/30-minute buttons and the "booked" notice button) - branch s9b is editing it.
These tests are written now and SKIPPED with that reason. Step 4b = remove the skip mark (coordinator, after lane 2
and s9b are on main), make them pass, and rewrite by meaning the four older lines listed in spec section 7
(c2/test_c2_hub_api.py:128, memulti/test_memulti_api.py:94, s8/test_s8.py:48 and :135 pin "/schedule/").
"""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s9", "c2"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from rui4_harness import L, RENTER_TG, booked  # noqa: E402
from rui4_harness import app, rw  # noqa: E402,F401  (fixtures)
from s9_harness import web_urls  # noqa: E402

SKIP_HUB = pytest.mark.skip(reason="RENTERUI4 4b: renter_hub.py is being edited by RENTERUI2 (lane 2); "
                                   "enable after lane 2 is on main")
SKIP_OUTBOX = pytest.mark.skip(reason="RENTERUI4 4b: feat_renter_outbox.py is being edited on branch s9b; "
                                      "enable after s9b is on main")


@SKIP_HUB
def test_4b_today_viewing_row_opens_the_booked_screen(app, rw):
    s = booked(app, rw)
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG)
    assert status == 200
    today = [row for row in body.get("today") or [] if row.get("kind") == "viewing"]
    assert today and today[0]["path"] == "/booked/" + s.rid, "1 tap from the hub"
    rows = {row.get("kind"): row for row in body.get("rows") or []}
    if "schedule" in rows:
        assert rows["schedule"]["path"] == "/schedule/" + s.rid, "the Book viewings row stays on picking hours"


@SKIP_OUTBOX
def test_4b_s8_evening_button_opens_the_booked_screen(app, rw):
    s = booked(app, rw, uids=(L,))
    rw.at(0, 20)
    calls = [c for c in rw.told_calls(rw.tick()) if "EVN" in c["text"]]
    assert len(calls) == 1
    urls = web_urls(calls[0])
    assert any("/v2/booked/" + s.rid in u for u in urls) and not any("/v2/schedule/" in u for u in urls)


@SKIP_OUTBOX
def test_4b_s8_thirty_minute_button_opens_the_booked_screen(app, rw):
    s = booked(app, rw, uids=(L,))
    rw.at(1, 8, 30)
    calls = [c for c in rw.told_calls(rw.tick()) if c["text"].count("✅") >= 1]
    assert len(calls) == 1
    assert any("/v2/booked/" + s.rid in u for u in web_urls(calls[0]))


@SKIP_OUTBOX
def test_4b_the_booked_notice_button_opens_the_booked_screen(app, rw):
    s = booked(app, rw, uids=(L,))
    bot = rw.tick()
    calls = [c for c in rw.told_calls(bot) if "0911000111" in c["text"]]
    assert calls, "the 'booked' notice carries the broker's number"
    assert any("/v2/booked/" + s.rid in u for u in web_urls(calls[0]))
