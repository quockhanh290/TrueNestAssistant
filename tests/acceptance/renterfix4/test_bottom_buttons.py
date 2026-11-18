"""RENTERFIX4 (2): the main action of the renter kept screen and of the broker-rating card is the drawn bottom button
(CLAUDE.md 3), not a button inside the page. Real 390px Chromium, harness of RENTERFIX3."""
import pathlib
import sys

_P = str(pathlib.Path(__file__).resolve().parent.parent / "renterui5")
if _P not in sys.path:
    sys.path.insert(0, _P)

from rui5_harness import HOUR, MAIN, RENTER_TG, answer, app, booked, end_closed, phone, rw  # noqa: E402,F401
from rui5_harness import BAR  # noqa: E402
_B8 = str(pathlib.Path(__file__).resolve().parent.parent / "b8")
if _B8 not in sys.path:
    sys.path.insert(0, _B8)


def _texts(app, lang="en"):
    status, body = app.call("GET", f"/api/renter/texts/hub-{lang}", uid=RENTER_TG)
    status2, kept = app.call("GET", f"/api/renter/schedule-texts/{lang}", uid=RENTER_TG)
    return body, kept


def _shown(p, selector):
    return [i for i in p.visible(selector)]


def test_kept_choice_lives_in_the_bottom_bar(app, rw, phone):
    s = booked(app, rw, lang="en")
    rw.clock.t = s.slot + 2 * HOUR
    answer(app, s, ["liked", "disliked"])
    end_closed(rw, s.rid)
    p = phone(lang="en")
    p.go("/v2/kept/" + s.rid, "[data-kept-page][data-kept-state='ready']")
    p.page.wait_for_timeout(500)
    assert p.page.locator("[data-kept-page] [data-keep-choice]").count() == 0, "choice buttons left inside the page"
    assert len(p.visible(MAIN)) == 1, "exactly one main bottom button"
    assert len(p.visible(".actionbar[data-chrome] .actionbar__btn--secondary")) == 1
    p.page.locator(MAIN).nth(p.visible(MAIN)[0]).click()
    p.page.wait_for_timeout(800)
    status, body = app.call("GET", "/api/renter/kept/" + s.rid, uid=RENTER_TG)
    assert body["choice"] == "keep"
    assert len(p.visible(BAR)) == 0, "no bar once the choice is saved"


def test_review_send_lives_in_the_bottom_bar(app, rw, phone):
    from b8_harness import web_done
    s = web_done(app, rw)
    p = phone(lang="en")
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait("[data-review-step]")
    assert p.page.locator("[data-debrief-page] [data-review-send], [data-debrief-page] [data-review-skip]").count() == 0
    assert len(p.visible(MAIN)) == 1, "the single main bottom button is the rating send"
    assert len(p.visible(".actionbar[data-chrome] .actionbar__btn--secondary")) == 1
    main = p.page.locator(MAIN).nth(p.visible(MAIN)[0])
    assert main.is_disabled() or main.get_attribute("aria-disabled") == "true", "send waits for a star"
    p.page.locator("[data-star='5']").click()
    p.page.wait_for_timeout(200)
    assert not (main.is_disabled() or main.get_attribute("aria-disabled") == "true")
    main.click()
    p.page.wait_for_selector("[data-review-step]", state="detached", timeout=8000)
    status, body = app.call("GET", "/api/renter/debrief/" + s.rid, uid=RENTER_TG)
    assert not body.get("review_due")
