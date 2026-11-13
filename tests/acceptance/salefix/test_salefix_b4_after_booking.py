"""B4 — once a viewing is confirmed, the renter screens stop asking for a time for that broker.

Spec: .coord/clientbot/salefix-spec.md B4. Three places:
 1. the "viewing confirmed" bot message: its button no longer says "When are you free?" (renter_text schedule_title)
    but opens the schedule page to look at the viewing (suggested existing key: prep_view_schedule). Still a
    web_app button to /schedule/<request>.
 2. /offers: when every home the renter picked belongs to an already confirmed broker, the bottom button "Book
    viewings for N homes" (renter_text btn_schedule_n) is not shown.
 3. /schedule: GET share_with (the brokers who will receive the renter's times) lists only brokers who still
    have no confirmed viewing.
"""
import re

import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import L, NAMES, T, app, booked, phone, post_times, prod, rw  # noqa: F401
from compare_harness import MAIN


def confirmed_call(app, rw, lang):
    s = booked(app, rw, lang=lang)
    rw.at(0, 12)
    bot = rw.tick()
    calls = [c for c in rw.told_calls(bot) if NAMES[L] in c["text"]]
    assert calls, "the confirmation message was not sent"
    return s, calls[0]


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_confirmation_button_is_not_the_ask_for_times(app, rw, lang):
    s, call = confirmed_call(app, rw, lang)
    rows = call["kw"]["reply_markup"].inline_keyboard
    buttons = [b for row in rows for b in row]
    ask = prod("renter.renter_text").get("schedule_title", lang)
    assert buttons, "the confirmation message has no button"
    assert all(b.text != ask for b in buttons), f"button still says {ask!r}: {[b.text for b in buttons]}"
    urls = [b.web_app.url for b in buttons if getattr(b, "web_app", None)]
    # RENTERUI6 1c: the booked notice opens the booked-viewings page (/v2/booked/), never the page that asks for times
    assert any("/booked/" in u for u in urls), f"no button opens the booked-viewings page: {urls}"
    assert not any("/schedule/" in u for u in urls), f"a button still opens the ask for times: {urls}"


def test_offers_has_no_book_button_when_all_picked_homes_are_confirmed(app, rw, phone):
    s = booked(app, rw, uids=(L,))                 # only Linh's homes are picked, and Linh confirmed
    p = phone()
    p.open(s.rid)
    p.page.wait_for_timeout(500)
    template = prod("renter.renter_text").get("btn_schedule_n", "vi", n="@@")
    pattern = re.escape(template).replace("@@", r"\d+")
    shown = [p.page.locator(MAIN).nth(i).inner_text() for i in p.visible(MAIN)]
    assert not any(re.search(pattern, t) for t in shown), f"offers still offers to book: {shown}"


def test_schedule_share_list_leaves_out_the_confirmed_broker(app, rw):
    s = booked(app, rw)                            # Linh confirmed, Tuan still waiting
    status, body = app.call("GET", "/api/renter/schedule/" + s.rid, uid=RENTER_TG)
    assert status == 200, body
    assert NAMES[T] in body["share_with"], body["share_with"]
    assert NAMES[L] not in body["share_with"], f"the confirmed broker would get the times again: {body['share_with']}"


def test_sending_times_again_does_not_ask_the_confirmed_broker_again(app, rw):
    s = booked(app, rw)
    before = rw.q("SELECT id, status, attempts FROM send_queue WHERE kind='renter_viewing_ask' AND broker_id=?", L)
    status, body = post_times(app, s.rid)
    assert status < 500, (status, body)
    after = rw.q("SELECT id, status, attempts FROM send_queue WHERE kind='renter_viewing_ask' AND broker_id=?", L)
    assert after == before, "the confirmed broker was asked again"
    assert rw.intent(s.rid, L)["status"] == "booked"
