"""RUIFIX8 item 2 (kills M22 of renterui6) - after a 409 reload the debrief screen asks about the server's next home,
never again about the home that was on screen when the answer went stale.  Meaning only (G10)."""
import rf8_harness  # noqa: F401
from rui6_harness import RENTER_TG, L, at_ask, booked_two  # noqa: F401
from rui6_harness import app, phone, rw  # noqa: F401
from s9one_harness import homes, page_ok

READY = '[data-debrief-state="ready"]'


def test_2_stale_followup_on_a_finished_home_reloads_onto_the_next_home(app, rw, phone):
    from renter import renter_followup
    s = booked_two(app, rw)
    at_ask(s, L)
    first, second = homes(page_ok(app, s.rid))[:2]
    p = phone()
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait(READY)
    assert first["title"] in p.page.inner_text("[data-debrief-hero]"), "harness: the first home is asked first"
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    # meanwhile the renter answers T1 of the same home in the bot with "still thinking": that home's steps end
    lid = rw.q("SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND code=?",
               s.rid, first["key"])[0]["target"]
    renter_followup.record(RENTER_TG, s.rid, first["key"], "progress", "thinking",
                           renter_followup.seen_count(s.rid, lid), "t1")
    p.tap('[data-followup="t1"] [data-answer="deposited"]')      # stale now: the server answers 409, the page reloads
    p.page.wait_for_timeout(800)
    p.wait(READY)
    p.wait("[data-debrief-hero]")
    hero = p.page.inner_text("[data-debrief-hero]")
    assert second["title"] in hero and first["title"] not in hero, ("M22: the old home is asked again", hero)
