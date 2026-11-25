"""UX bot khách đợt 2, section 6.1 (decision D2) and the double-tap rule of D3.
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 6. Thừa bước" 6.1, 5.2 and "## Quyết định" D2, D3.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

CALLBACK NAME FIXED BY THE GATE: rb:do:<request tail>:<home key> = "Add details" of the home just answered; it opens
the optional card (tags + note) of that home, which still offers "Next home ›" (rb:dn).

World: S9ONE, broker Linh's viewing with TWO homes (the sample has no broker with three homes in one viewing), vi
renter. Tap count for n homes answered with verdicts only: today 2n (n verdicts + n-1 Next + 1 Done); D2 wants n + 1.
The spec's 3-home figure (6 -> 4) is the same rule; here 2 homes: 4 -> 3.
D3: rb:dx and rb:fc:...:y stay type B (edited in place, guarded in the database); a second tap on the same message
sends nothing again.
"""
from uxr2_harness import (  # noqa: F401
    L, RENTER_TG, Session, app, booked_two, datas_of, press_data, prod, queued, rw, summaries, text_of, tx, walk)

LIKED, DISLIKED = "Ưng", "Không ưng"


def _two_homes(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    return s, sess


def _home(entry):
    """(title, key, tail) of the home the screen asks about."""
    dv = [d for d in datas_of(entry) if d.startswith("rb:dv:")]
    assert dv, f"no verdict buttons on screen: {datas_of(entry)}"
    _rb, _dv, tail, key, _code = dv[0].split(":")
    line = next(line for line in text_of(entry).splitlines() if line.startswith("🏠"))
    return line.removeprefix("🏠 ").split(" · ")[0], key, tail


def _verdict(sess, key, code):
    return press_data(sess, f"rb:dv:{sess._tail}:{key}:{code}")


def _start(app, rw):
    s, sess = _two_homes(app, rw)
    title, key, tail = _home(sess.screen)
    sess._tail = tail
    return s, sess, title, key, tail


# ---------------------------------------------------------------- D2: the next home at once

def _next_home_after(app, rw, code, label):
    _s, sess, title, key, tail = _start(app, rw)
    _verdict(sess, key, code)
    screen = sess.screen
    dv = [d for d in datas_of(screen) if d.startswith("rb:dv:")]
    assert dv and all(d.split(":")[3] != key for d in dv), \
        f"after {label!r} on the first of two homes the same message asks about the NEXT home: {text_of(screen)!r} {datas_of(screen)}"
    first = text_of(screen).splitlines()[0]
    assert first.startswith("✓ " + title) and first.endswith(": " + label), \
        f"the message opens with '✓ {title}: {label}': {first!r}"
    assert f"rb:do:{tail}:{key}" in datas_of(screen), \
        f"an 'Add details' button rb:do:{tail}:{key} for the home just answered: {datas_of(screen)}"


def test_liked_on_a_home_that_is_not_the_last_shows_the_next_home_at_once(app, rw):
    _next_home_after(app, rw, "l", LIKED)


def test_disliked_on_a_home_that_is_not_the_last_shows_the_next_home_at_once(app, rw):
    _next_home_after(app, rw, "d", DISLIKED)


def test_add_details_opens_the_optional_card_of_the_home_just_answered_with_next_home(app, rw):
    _s, sess, _title, key, tail = _start(app, rw)
    _verdict(sess, key, "l")
    press_data(sess, f"rb:do:{tail}:{key}")
    tags = [d for d in datas_of(sess.screen) if d.startswith("rb:dt:")]
    assert tags and all(d.split(":")[3] == key for d in tags), f"the tags of the home just answered: {datas_of(sess.screen)}"
    assert any(d.startswith("rb:dn:") for d in datas_of(sess.screen)), \
        f"the details card still offers Next home (rb:dn): {datas_of(sess.screen)}"


def test_guard_last_home_keeps_tags_note_and_done(app, rw):          # GUARD
    _s, sess, _title, _key, _tail = _start(app, rw)
    seen, _taps = walk(sess, "liked")
    assert len(seen) == 2, f"harness: both homes answered: {seen}"
    found = datas_of(sess.screen)
    assert any(d.startswith("rb:dt:") for d in found) and any(d.startswith("rb:dm:") for d in found) \
        and any(d.startswith("rb:dx:") for d in found), f"last home: tags + note + Done: {found}"


def test_guard_may_close_still_asks_progress(app, rw):          # GUARD
    _s, sess, _title, key, _tail = _start(app, rw)
    _verdict(sess, key, "m")
    assert any(d.startswith("rb:fp:") for d in datas_of(sess.screen)), f"m goes to the progress question: {datas_of(sess.screen)}"


def test_guard_could_not_view_still_asks_the_reason(app, rw):          # GUARD
    _s, sess, _title, key, _tail = _start(app, rw)
    _verdict(sess, key, "n")
    assert any(d.startswith("rb:dr:") for d in datas_of(sess.screen)), f"n asks why: {datas_of(sess.screen)}"


def test_verdicts_only_take_n_plus_one_taps(app, rw):
    _s, sess, _title, _key, _tail = _start(app, rw)
    seen, taps = walk(sess, "liked")
    press_data(sess, "rb:dx:")
    taps += 1
    assert len(seen) == 2, f"harness: both homes answered: {seen}"
    assert taps == 3, f"2 homes, verdicts only: 2 verdicts + 1 Done = 3 taps (spec 6.1); measured {taps}"


# ---------------------------------------------------------------- D3: two taps on Done / on Close yes

def test_done_tapped_twice_sends_one_broker_summary_and_one_star_question(app, rw):
    s, sess, _title, _key, _tail = _start(app, rw)
    walk(sess, "liked")
    done = [d for d in datas_of(sess.screen) if d.startswith("rb:dx:")]
    assert done, f"harness: Done on the last home: {datas_of(sess.screen)}"
    sess.tapper.tap(done[0])
    sess.tapper.tap(done[0])                      # the same old button, tapped again
    sess.run()
    sess.at(rw.clock.t + 3600).run()
    assert len(summaries(rw, L)) == 1, f"one broker summary after two Done taps: {len(summaries(rw, L))}"
    stars = queued(rw, s.rid, prod("renter.broker_review").ASK_KIND)
    assert len(stars) == 1, f"one star question after two Done taps: {len(stars)}"


def _to_close_question(app, rw):
    s, sess, _title, key, tail = _start(app, rw)
    _verdict(sess, key, "m")
    fp = [d for d in datas_of(sess.screen) if d.startswith("rb:fp:") and d.split(":")[4] == "d"]
    assert fp, f"harness: progress question with 'deposited': {datas_of(sess.screen)}"
    press_data(sess, fp[0])
    fm = [d for d in datas_of(sess.screen) if d.startswith("rb:fm:")]
    assert fm, f"harness: move-in question: {datas_of(sess.screen)}"
    press_data(sess, fm[0])
    yes = [d for d in datas_of(sess.screen) if d.startswith("rb:fc:") and d.split(":")[4] == "y"]
    assert yes, f"harness: the close question (rb:fc ... y): {datas_of(sess.screen)}"
    return s, sess, yes[0]


def test_close_yes_tapped_twice_closes_once_and_tells_the_broker_once(app, rw, monkeypatch):
    rules = prod("renter.renter_rules")
    calls, real = [], rules.close_request_for

    def counted(*a, **k):
        calls.append(a)
        return real(*a, **k)
    monkeypatch.setattr(rules, "close_request_for", counted)
    s, sess, yes = _to_close_question(app, rw)
    sess.tapper.tap(yes)
    assert len(calls) == 1, "setup: Yes closes the request once"
    status = rw.q("SELECT status FROM renter_requests WHERE id=?", s.rid)[0]["status"]
    assert status == "closed", f"setup: the request is closed: {status}"
    before = rw.q("SELECT COUNT(*) AS n FROM send_queue")[0]["n"]
    sess.tapper.tap(yes)
    after = rw.q("SELECT COUNT(*) AS n FROM send_queue")[0]["n"]
    assert len(calls) == 1, f"a second Yes on the same message must not close again (seen / already_closed): {len(calls)}"
    assert after == before, f"a second Yes must not queue another broker message: {before} -> {after}"
