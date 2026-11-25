"""UX bot khách đợt 2, section 5.3 (decision D1 = A, Khanh 25/11): one debrief question per renter per day.
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 5. Gộp tin" 5.3 and "## Quyết định" D1.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

World: CB3/S9 world, one vi renter, three viewings on Wed 04/11/2026 (Vietnam time) with three brokers:
09:00 Linh (2 homes), 11:00 Tuấn (1 home), 15:00 Mai (1 home). The renter outbox (renter_tick ->
renter_notify.outbox_batch, which runs plan first) runs at 10:05, 12:05 and 16:05. "A question" = a renter message
carrying verdict buttons (rb:dv).

MEASURED on 1f3cb521 (24/11, by this file's probe run): 3 questions that day, one per viewing
(10:05 Linh, 12:05 Tuấn, 16:05 Mai). D1 wants: 10:05 one question; 12:05, renter silent, the old question sent again
exactly once (no new question for 11:00); 16:05 nothing; at most 1 question + 1 re-send per renter per day.
"""
from uxr2_harness import (  # noqa: F401
    L, M, NAMES, RENTER_TG, T, add_notice, app, callbacks, confirm, datas_of, prod, rw, stage, text_of, vn_ts, walk)
from s9one_harness import Session  # noqa: E402

SLOTS_DAY = (vn_ts(1, 9), vn_ts(1, 11), vn_ts(1, 15), vn_ts(2, 9))
CHECKS = (vn_ts(1, 10, 5), vn_ts(1, 12, 5), vn_ts(1, 16, 5))


def _day(app, rw):
    s = stage(app, rw, uids=(L, T, M), slots=SLOTS_DAY)
    for uid, slot in zip((L, T, M), SLOTS_DAY):
        status, body = confirm(app, s.rid, uid, slot)
        assert status == 200, (status, body)
    s.rw = rw
    return s


def _questions(rw, at):
    rw.clock.t = at
    return [c for c in rw.told_calls(rw.tick()) if any(d.startswith("rb:dv:") for d in callbacks(c))]


def _count_day(app, rw):
    _day(app, rw)
    return [_questions(rw, at) for at in CHECKS]


def _measure(per_check):
    return ", ".join(f"{label} {len(found)}" for label, found in zip(("10:05", "12:05", "16:05"), per_check))


def test_at_10_05_one_question(app, rw):
    per_check = _count_day(app, rw)
    assert len(per_check[0]) == 1, f"10:05: exactly one question; measured {_measure(per_check)}"


def test_at_12_05_the_old_question_is_sent_again_once_and_no_new_one_for_11_00(app, rw):
    per_check = _count_day(app, rw)
    assert len(per_check[1]) == 1, f"12:05 (renter silent): exactly one re-send; measured {_measure(per_check)}"
    again = text_of(per_check[1][0])
    assert NAMES[L] in again and NAMES[T] not in again, \
        f"12:05 re-sends the 09:00 question (Linh), it is not a new question for 11:00 (Tuấn): {again!r}"


def test_at_16_05_nothing_more(app, rw):
    per_check = _count_day(app, rw)
    assert per_check[2] == [], f"16:05: no question at all; measured {_measure(per_check)}"


def test_at_most_one_question_and_one_resend_per_renter_per_day(app, rw):
    per_check = _count_day(app, rw)
    total = sum(len(found) for found in per_check)
    assert total <= 2, f"D1: one question + at most one re-send per day; measured {total} ({_measure(per_check)})"


def _titles(rid, at, broker_name):
    page = prod("renter.renter_debrief").page(RENTER_TG, rid, at)
    return [h["title"] for v in (page or {}).get("viewings", []) if v["broker_name"] == broker_name for h in v["homes"]]


def test_next_home_walks_the_homes_of_every_viewing_past_its_hour_but_not_later_ones(app, rw):
    s = _day(app, rw)
    first = _questions(rw, CHECKS[0])
    assert first, "setup: 10:05 sends a question"
    _questions(rw, CHECKS[1])                 # 12:05: the 11:00 viewing is now past its hour + 1 h
    sess = Session(app, rw, s, broker=L)
    sess.screen = first[0]                    # the renter answers on the 10:05 message
    seen, _taps = walk(sess, "liked")
    linh, tuan = _titles(s.rid, CHECKS[1], NAMES[L]), _titles(s.rid, CHECKS[1], NAMES[T])
    mai = _titles(s.rid, vn_ts(1, 16, 5), NAMES[M])
    assert linh and tuan and mai, f"harness: every viewing lists its homes ({linh}, {tuan}, {mai})"
    assert len(seen) == len(linh) + len(tuan), \
        f"at 12:05 'Next home' must go through Linh's {len(linh)} + Tuấn's {len(tuan)} homes; walked {seen}"
    assert all(any(t in line for line in seen[:len(linh)]) for t in linh), f"first the 09:00 homes {linh}: {seen}"
    assert all(any(t in line for line in seen[len(linh):]) for t in tuan), f"then the 11:00 homes {tuan}: {seen}"
    # Gate fix 25/11: Mai's home may share a title with Tuấn's ("Căn hộ 2PN Sơn Trà"); the count above already
    # proves the walk stops before the 15:00 viewing, so only titles unique to Mai are checked by name.
    only_mai = [t for t in mai if t not in linh and t not in tuan]
    assert not any(t in line for t in only_mai for line in seen), f"never the 15:00 home (not past +1 h): {seen}"


def test_mutation_one_question_per_viewing_makes_the_count_red(app, rw, monkeypatch):
    """Put the old rule back (one notice:debrief_ask per viewing, due at its hour + 1 h) and the count must catch it."""
    notify = prod("renter.renter_notify")
    real_plan = notify.plan

    def old_plan(now, path=None):
        made = real_plan(now, path=path)
        for intent in rw.q("SELECT * FROM renter_contact_intents WHERE status='booked' AND viewing_id IS NOT NULL"):
            payload = {"viewing_id": intent["viewing_id"], "broker_id": intent["broker_id"],
                       "slot_at": intent["slot_at"]}
            add_notice(intent["request_id"], "notice:debrief_ask", "mutation:" + intent["viewing_id"], payload, now,
                       next_try_at=float(intent["slot_at"]) + 3600)
        return made
    monkeypatch.setattr(notify, "plan", old_plan)
    per_check = _count_day(app, rw)
    total = sum(len(found) for found in per_check)
    assert total > 2 or per_check[2], \
        f"mutation not caught: one question per viewing must break the D1 count; measured {_measure(per_check)}"
