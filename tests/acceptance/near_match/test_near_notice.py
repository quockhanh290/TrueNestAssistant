"""NEARMATCH: the 2-hour notice (spec 5.1 second bullet, decision 2).

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
No new message: the existing notice:no_offer (RENTER_NO_OFFER_INVITE_MINUTES, default 120) carries the close-match
sentence and button only when NO exact broker was ever led and close brokers exist.
"""
from near_harness import MIN, NEXT_TO, RENTER_TG, flat_buttons, w  # noqa: F401


def _nm_calls(bot, rid):
    want = "rb:nm:" + rid[3:]
    return [c for c in bot.to(RENTER_TG)
            if any(getattr(b, "callback_data", None) == want for b in flat_buttons(c))]


def _close(w):
    w.home(8211, price=10_500_000)
    w.home(8212, price=9_000_000, district=NEXT_TO)


def test_two_hours_without_exact_brokers_offers_the_close_invite_once(w):
    _close(w)
    rid, _mr, bot = w.ask()
    start = w.clock.t
    w.at(start + 119 * MIN)
    w.renter_tick(bot)
    assert not _nm_calls(bot, rid), "nothing before 120 minutes"
    w.at(start + 121 * MIN)
    w.renter_tick(bot)
    w.at(start + 180 * MIN)
    w.renter_tick(bot)
    assert len(_nm_calls(bot, rid)) == 1, "one notice with the 'Invite close matches' button"


def test_notice_keeps_today_text_when_exact_brokers_were_led(w):
    _close(w)
    w.home(8200, price=9_500_000)              # exact broker, led at once, sends nothing
    rid, mr, bot = w.ask()
    assert 8200 in w.led(mr)
    w.at(w.clock.t + 121 * MIN)
    w.renter_tick(bot)
    assert bot.to(RENTER_TG), "harness: the usual no-offer notice still goes out"
    assert not _nm_calls(bot, rid), "an exact broker was led: no close invite in the notice"


def test_notice_has_no_close_button_when_nothing_is_close(w):
    w.home(8299, price=9_000_000, district="Liên Chiểu")
    rid, _mr, bot = w.ask()
    w.at(w.clock.t + 121 * MIN)
    w.renter_tick(bot)
    assert bot.to(RENTER_TG), "harness: the usual no-offer notice still goes out"
    assert not _nm_calls(bot, rid)
