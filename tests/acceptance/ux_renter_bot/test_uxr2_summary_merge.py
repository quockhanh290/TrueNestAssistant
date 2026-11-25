"""UX bot khách đợt 2, section 5.1: Done (rb:dx) puts the summary into the thanks message.
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 5. Gộp tin" 5.1.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

World: S9ONE (one viewing of broker Linh with ONE home, vi renter), real renter outbox tick (renter_tick ->
renter_notify.outbox_batch) and the real broker send round. "New messages to the renter after Done" = every
send_message the renter outbox makes at the Done instant and over the next hour.

Measured on 1f3cb521 (24/11): after Done the renter gets 2 new messages (the summary notice:debrief_done and the star
question); the spec wants 1 (the star question only, B8 Q6), the summary being inside the edited thanks message.
"""
import pytest

from uxr2_harness import (  # noqa: F401
    L, NAMES, Session, add_notice, app, booked_one, booked_two, callbacks, datas_of, prod, rw, summaries, text_of,
    tx, web_urls_of)

DONE_LABEL = "Xong"


def _liked_then_done(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    title = next(line for line in text_of(sess.screen).splitlines() if line.startswith("🏠"))
    sess.press("Ưng")
    sess.run()          # flush what was already waiting (the booking notice of the broker send round), not Done's
    sess.tick()
    t_done = rw.clock.t
    sess.press(DONE_LABEL)
    return sess, title, t_done


def _sends_after_done(sess, t_done):
    """Every new renter message the outbox sends at the Done instant and during the next hour."""
    calls = []
    for extra in (0, 30, 150, 3600):
        sess.at(t_done + extra)
        calls += sess.tick()
        sess.deliver()
    return calls


def _home_name(title_line):
    return title_line.removeprefix("🏠 ").split(" · ")[0]


# ---------------------------------------------------------------- (a) the thanks message carries the summary

def test_done_on_the_last_home_turns_the_message_into_thanks_plus_summary(app, rw):
    sess, title, _t = _liked_then_done(app, rw)
    body = text_of(sess.screen)
    head = tx("debrief_thanks") + "\n" + tx("debrief_done")
    assert body.startswith(head), f"after Done the message must read thanks, new line, debrief_done: {body!r}"
    assert _home_name(title) in body, f"the summary lines name the home {_home_name(title)!r}: {body!r}"


def test_done_message_keyboard_is_only_the_see_more_homes_web_button(app, rw):
    sess, _title, _t = _liked_then_done(app, rw)
    labels = [b.text for row in (getattr(sess.screen.get("markup"), "inline_keyboard", None) or []) for b in row]
    assert labels == [tx("debrief_more")], f"the only button is {tx('debrief_more')!r}: {labels}"
    assert web_urls_of(sess.screen), "debrief_more is a web button (offers screen)"
    assert not datas_of(sess.screen), f"no callback button stays on the thanks message: {datas_of(sess.screen)}"


# ---------------------------------------------------------------- (b) no separate summary, star question stays

def test_after_done_the_outbox_sends_no_separate_summary(app, rw):
    sess, _title, t_done = _liked_then_done(app, rw)
    calls = _sends_after_done(sess, t_done)
    summaries_sent = [c["text"] for c in calls if c["text"].startswith(tx("debrief_done"))]
    assert summaries_sent == [], f"Done already showed the summary; no notice:debrief_done message: {summaries_sent}"


def test_after_done_exactly_one_new_message_and_it_is_the_star_question(app, rw):
    sess, _title, t_done = _liked_then_done(app, rw)
    calls = _sends_after_done(sess, t_done)
    assert len(calls) == 1, (f"one Done = one new message (the star question); measured {len(calls)}: "
                             f"{[c['text'][:40] for c in calls]}")
    assert any(d.startswith("rb:rv:") for d in callbacks(calls[0])), \
        f"the one new message is the star question (rb:rv): {calls[0]['text']!r}"


def test_guard_after_done_the_broker_still_gets_one_summary(app, rw):          # GUARD
    sess, _title, t_done = _liked_then_done(app, rw)
    _sends_after_done(sess, t_done)
    assert len(summaries(rw, L)) == 1, "the broker summary (send_queue renter_debrief_summary) is still queued once"


# ---------------------------------------------------------------- (c) paths without Done keep the separate summary

def test_guard_auto_close_without_done_still_sends_the_separate_summary(app, rw):          # GUARD
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")
    calls = []
    for extra in (125, 300, 3600):
        sess.at(t0 + extra)
        calls += sess.tick()
    sent = [c for c in calls if c["text"].startswith(tx("debrief_done"))]
    assert len(sent) == 1, f"auto close (2 minutes, no Done) still sends one separate summary: {[c['text'][:40] for c in calls]}"


def test_guard_done_on_one_of_two_viewings_is_thanks_only(app, rw):          # GUARD (5.1: other viewing open)
    s9 = __import__("s9_harness")
    from cb3_harness import T, confirm
    s = s9.booked_at(app, rw, uids=(L, T), uid=L)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    rw.clock.t = rw.intent(s.rid, T)["slot_at"] + 3600
    sess = Session(app, rw, s, broker=L)
    asks = [c for c in sess.tick() if any(d.startswith("rb:dv:") for d in callbacks(c)) and NAMES[L] in c["text"]]
    assert asks, "harness: Linh's viewing asks"
    sess.screen = asks[0]
    for _ in range(4):
        found = sess.buttons()
        if "Ưng" in found:
            sess.press("Ưng")
        elif "Căn tiếp ›" in found:
            sess.press("Căn tiếp ›")
        else:
            break
    sess.press(DONE_LABEL)
    assert text_of(sess.screen) == tx("debrief_thanks"), \
        f"Done while another viewing is still open stays the plain thanks: {text_of(sess.screen)!r}"


# ---------------------------------------------------------------- (d) mutation: no merge -> the count goes red

def test_mutation_old_separate_summary_makes_the_count_red(app, rw, monkeypatch):
    """Put the old behaviour back (Done also queues a separate notice:debrief_done) and the count must catch it."""
    feat = prod("renter.feat_renter")
    real_finish = feat.renter_debrief.finish

    def old_finish(tg_id, request_id, home_key, now=None, path=None):
        result = real_finish(tg_id, request_id, home_key, now=now, path=path)
        add_notice(request_id, "notice:debrief_done", "mutation:" + request_id, {"tap": True}, now)
        return result
    monkeypatch.setattr(feat.renter_debrief, "finish", old_finish)
    sess, _title, t_done = _liked_then_done(app, rw)
    calls = _sends_after_done(sess, t_done)
    assert len(calls) != 1, ("mutation not caught: with a separate summary queued again after Done, the count test "
                             f"must see more than one new message; saw {len(calls)}")
