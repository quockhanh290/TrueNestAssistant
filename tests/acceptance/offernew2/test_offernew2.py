"""OFFERNEW2 round 0 (Opus, 12/11/2026). Spec: .coord/_spec_offernew2.md (this tree).

ACCEPTANCE FILES (rule R21): written before any code. Sonnet must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Owner decisions (popup 12/11/2026):
- Q2: the renter bot message "Bạn có {n} đề xuất căn mới" (renter_text.py:893, notice:proposals) says n = the number of
  homes that are really NEW, with the same meaning of "new" as the web hub, not the total on show
  (today: renter_notify.py:195 count = _visible_count = every home on show).
- Q3: the bot counts with the SAME function as the web (renter_offers.offer_stats, renter_offers.py:492): a home the
  renter skipped and a home of a banned broker are not counted. One shared rule, bot = web.
Default of this round (spec section 3, question Q4 for the owner): for the bot, "new" = a home on show (the web rule)
that joined its proposal after the renter's last look at Offers (the web cut-off) AND after the last proposals message
was sent to her (so a message never announces the same home twice).
n = 0 sends nothing. Plural forms keep the existing text rule (renter_text.notice_proposals_text).

Worlds: the ME-MULTI harness (CB3 clock + fake renter bot + 2C hub). Sample D: brokers Hung, Mai, Tuan send one home
each, Linh sends two (d, a); five live homes. The broker adds a home the real way (webapp/api.submit_propose).
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "memulti")
if _P not in sys.path:
    sys.path.insert(0, _P)

from memulti_harness import *  # noqa: E402,F401,F403
from memulti_harness import H, L, T, app, me_ok, me_pick, page_of, prod, row, rw, two  # noqa: E402,F401
from cb3_harness import HOUR, N1, buttons, ints  # noqa: E402

LANGS = ("en", "vi", "ru", "zh", "ko")


from cb3_harness import offer_homes as ints  # noqa: E402  RENTERMSG2 (02/12): n = the bold homes part of the notice


# ---- helpers -------------------------------------------------------------------------------------------------------

def _first_offer(rw, *mrs):
    at = max(rw.q("SELECT MIN(created_at) m FROM match_responses WHERE request_id=?", mr)[0]["m"] for mr in mrs)
    assert at, "harness: no offer"
    return at


def _sent(rw, mr, uid):
    rows = rw.q("SELECT listing_ids FROM match_responses WHERE request_id=? AND responder_broker_id=?", mr, uid)
    assert rows, f"harness: broker {uid} has no proposal on {mr}"
    return json.loads(rows[0]["listing_ids"])


def _add(rw, mr, uid, *new_ids):
    """The broker sends his proposal again with extra homes (same response row)."""
    rw.offer(uid, mr, _sent(rw, mr, uid) + list(new_ids))


def _calls_for(rw, bot, rid):
    """Proposals messages to the renter whose web button opens this request's Offers page."""
    out = []
    for call in rw.told_calls(bot):
        urls = [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]
        if any("/offers/" in u and rid in u for u in urls):
            out.append(call["text"])
    return out


def _web_new(app, rid):
    # renter_hub.py:215-216: the Offers row of GET /api/renter/me carries "count" and "new" from offer_stats
    return row(me_pick(app, rid), "offers")["new"]


def _skip_behind_the_api(rw, rid, listing_id, broker_id):
    """The renter skipped this home. Stored as renter_offers.skip_home stores it (renter_offers.py:650,
    table renter_offer_skips, db/renter.py:208). Written directly because the real route needs the home key, which
    only GET offers gives, and that GET also marks Offers as seen (webapp/api_renter.py:67)."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR IGNORE INTO renter_offer_skips(request_id,listing_id,broker_id,created_at)"
                     " VALUES (?,?,?,?)", (rid, str(listing_id), int(broker_id), rw.clock.t))
        conn.commit()


def _ban(rw, uid):
    """The broker is banned the way db.spam stores it (renter.offer_broker reads spam_strikes.banned, db/renter.py:618)."""
    now = rw.clock.t
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, last_strike_at, muted_until, banned,"
                     " created_at, updated_at) VALUES (?,?,?,?,?,?,?)", (uid, 3, now, 0, 1, now, now))
        conn.commit()


def _first_notice(rw, mr):
    rw.clock.t = _first_offer(rw, mr) + 900           # spec-cb3: first message 15 minutes after the first offer
    bot = rw.tick()
    return bot


# ---- Q3: the bot counts with the web rule (skipped homes, banned broker) ------------------------------------------

def test_a_skipped_home_is_not_in_the_bot_count(app, rw):
    rid, mr, ids = rw.scene()
    _skip_behind_the_api(rw, rid, ids["e"], H)
    bot = _first_notice(rw, mr)
    texts = _calls_for(rw, bot, rid)
    assert len(texts) == 1, rw.told(bot)
    web = _web_new(app, rid)
    assert web == 4, ("harness: the web hub must not count the skipped home", web)
    # renter_text.py:893 "Bạn có {n} đề xuất căn mới." -> the only number in the text is n
    assert ints(texts[0]) == [4], ("the bot counted a home the renter skipped", texts[0])


def test_a_banned_brokers_home_is_not_in_the_bot_count(app, rw):
    rid, mr, ids = rw.scene()
    _ban(rw, H)
    bot = _first_notice(rw, mr)
    texts = _calls_for(rw, bot, rid)
    assert len(texts) == 1, rw.told(bot)
    assert _web_new(app, rid) == 4, "harness: the web hub must not count a banned broker's home"
    assert ints(texts[0]) == [4], ("the bot counted a banned broker's home", texts[0])


def test_bot_equals_web_after_a_look_with_an_added_home_and_a_new_broker(app, rw):
    rid, mr, ids = rw.scene()
    page_of(app, rid)                                   # the renter opens Offers before any message: all seen
    rw.clock.advance(60)
    _add(rw, mr, L, rw.home(L, 11_800_000))             # Linh adds a third home to his proposal
    rw.offer(N1, mr, [rw.home(N1, 11_900_000)])         # a fifth broker sends his first proposal
    bot = _first_notice(rw, mr)
    texts = _calls_for(rw, bot, rid)
    web = _web_new(app, rid)
    assert web == 2, ("harness: web new after the look", web)
    assert len(texts) == 1 and ints(texts[0]) == [web], ("bot n must equal the web 'new' count", texts, web)


# ---- Q2: n = homes new since the last message, not the total ------------------------------------------------------

def test_after_a_look_the_next_message_counts_the_one_new_home_even_when_the_total_did_not_grow(app, rw):
    rid, mr, ids = rw.scene()
    bot = _first_notice(rw, mr)
    assert [ints(t) for t in _calls_for(rw, bot, rid)] == [[5]], rw.told(bot)
    sent = rw.clock.t
    rw.clock.t = sent + 600
    page_of(app, rid)                                   # she looks at the five homes
    rw.clock.advance(60)
    rw.set_status(ids["e"], "rented")                   # one goes away ...
    rw.offer(N1, mr, [rw.home(N1, 11_900_000)])         # ... and a new broker's home arrives: total stays 5
    rw.clock.t = sent + 3 * HOUR
    rw.tick(bot)
    texts = _calls_for(rw, bot, rid)
    assert _web_new(app, rid) == 1, "harness: web new after the look"
    assert len(texts) == 2, ("a new home arrived but no message: the total did not grow so the bot stayed silent",
                             texts)
    assert ints(texts[1]) == [1] == [_web_new(app, rid)], texts


def test_without_a_look_the_next_message_counts_only_homes_after_the_last_message(app, rw):
    """Spec section 3, rule B3 (default, owner question Q4): she never opened Offers, so the web hub still says 2 new;
    the bot already told her about the first home and now says 1."""
    rid, mr, _ = rw.one_home_request(L)
    bot = _first_notice(rw, mr)
    assert [ints(t) for t in _calls_for(rw, bot, rid)] == [[1]], rw.told(bot)
    sent = rw.clock.t
    rw.clock.t = sent + 600
    rw.offer(T, mr, [rw.home(T, 12_500_000)])
    rw.clock.t = sent + 3 * HOUR
    rw.tick(bot)
    texts = _calls_for(rw, bot, rid)
    assert len(texts) == 2 and ints(texts[1]) == [1], ("the second message repeats the home already announced", texts)
    assert _web_new(app, rid) == 2, "the web hub keeps its own cut-off (last look at Offers), unchanged by the bot"


def test_a_look_after_the_message_and_nothing_newer_sends_nothing(app, rw):
    rid, mr, _ = rw.one_home_request(L)
    bot = _first_notice(rw, mr)
    sent = rw.clock.t
    rw.clock.t = sent + 600
    rw.offer(T, mr, [rw.home(T, 12_500_000)])
    rw.clock.advance(60)
    page_of(app, rid)                                   # she saw the new home on the web already
    rw.clock.t = sent + 3 * HOUR
    rw.tick(bot)
    assert _web_new(app, rid) == 0, "harness: all seen on the web"
    texts = _calls_for(rw, bot, rid)
    assert len(texts) == 1, ("n = 0 must not send", texts)
    assert [r["ref"] for r in rw.log(rid, "notice:proposals")] == ["1"]


def test_a_look_between_planning_and_sending_cancels_the_message(app, rw):
    rid, mr, _ = rw.scene()
    rw.clock.t = _first_offer(rw, mr) + 900
    rw.plan()                                           # queued (renter_notify.plan) ...
    assert len(rw.notices(rid, "notice:proposals")) == 1, "harness: the message is queued"
    page_of(app, rid)                                   # ... she opens Offers before it goes out
    bot = rw.tick()                                     # send-time recount (renter_notify._still_due) gives 0
    assert _calls_for(rw, bot, rid) == [], ("a message with nothing new was sent", rw.told(bot))


def test_guard_a_resend_of_the_same_home_does_not_message_again(app, rw):
    rid, mr, lid = rw.one_home_request(L)
    bot = _first_notice(rw, mr)
    sent = rw.clock.t
    rw.clock.t = sent + 600
    rw.offer(L, mr, [lid])                              # Linh presses Send again with the same home
    rw.clock.t = sent + 3 * HOUR
    rw.tick(bot)
    rw.clock.advance(hours=6)
    rw.tick(bot)
    assert len(_calls_for(rw, bot, rid)) == 1


def test_guard_the_next_message_of_one_request_does_not_count_a_home_of_the_other(app, rw):
    a, b = two(rw)                                      # A: sample D (Son Tra); B: Hai Chau, nothing offered yet
    mr_a, mr_b = rw.mr_of(a), rw.mr_of(b)
    rw.offer(L, mr_b, [rw.home(L, 11_000_000, district="Hải Châu")])
    rw.clock.t = _first_offer(rw, mr_a, mr_b) + 900
    bot = rw.tick()
    assert [ints(t) for t in _calls_for(rw, bot, a)] == [[5]], rw.told(bot)
    assert [ints(t) for t in _calls_for(rw, bot, b)] == [[1]], rw.told(bot)
    sent = rw.clock.t
    rw.clock.t = sent + 600
    _add(rw, mr_b, L, rw.home(L, 11_500_000, district="Hải Châu"))   # Linh adds a home on B only
    rw.clock.t = sent + 3 * HOUR
    rw.tick(bot)
    assert len(_calls_for(rw, bot, a)) == 1, "request A got a message for a home added on request B"
    texts_b = _calls_for(rw, bot, b)
    assert len(texts_b) == 2 and ints(texts_b[1]) == [1], ("B's second message must count only the added home",
                                                           texts_b)


@pytest.mark.parametrize("lang", LANGS)
def test_the_second_message_uses_the_plural_rule_for_the_new_count(rw, lang):
    rid, mr, _ = rw.one_home_request(L, lang=lang)
    bot = _first_notice(rw, mr)
    sent = rw.clock.t
    rw.clock.t = sent + 600
    rw.offer(T, mr, [rw.home(T, 12_500_000)])
    rw.clock.t = sent + 3 * HOUR
    rw.tick(bot)
    texts = _calls_for(rw, bot, rid)
    assert len(texts) == 2, texts
    # RENTERMSG2 (02/12): renter_text.notice_offers_text, the count words keep the plural rule (Russian 1 / 2-4 / 5+)
    rt = prod("renter.renter_text")
    want = "<b>" + rt._count_words(rt._OFFERS_HOMES, 1, lang) + "</b>"
    assert want in texts[1], (lang, texts[1], want)
    agent = "<b>" + rt._count_words(rt._OFFERS_AGENTS, 1, lang) + "</b>"
    assert agent in texts[1], (lang, texts[1], agent)
