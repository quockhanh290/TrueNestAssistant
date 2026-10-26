"""GROUPC items T2, T3: the bot starts at most 3 counted messages a day, the noon
and evening digests go only when something is new, and one task is named in at
most 2 automatic messages before it folds into one "còn N việc cũ" line.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), real path feat_reminders.reminder_tick
(bot.py:114, every 5 minutes; here every 30 minutes with the Vietnam clock pinned):
  - senders through ReminderSender.send (feat_reminders.py:33): viewing_pre and
    viewing_feedback (feat_remind_viewings.py:92-115), morning_brief, digest_midday,
    digest_evening (feat_remind_digests.py:255-264); feat_remind_backlog.run sends
    nothing on its own (feat_remind_backlog.py:95);
  - no daily cap anywhere: grep of "cap", "budget", "per day" in feat_reminders.py,
    feat_remind_*.py and db/remindlog.py finds none;
  - _midday (feat_remind_digests.py:150) sends whenever there is a viewing today, an
    open follow-up client or a new listing, new or not ("• N khách cần gọi" for old
    follow-ups); _evening (:180) lists every unfinished feedback, refresh and call
    task every day, so an old task is named every evening for ever.
Owner decisions: 24/10 (memory project-bot-ux-review-decisions-24-10: noon/evening
only when new vs the previous digest, one item at most 2 times then one "còn N
việc cũ" line), 24/10 thresholds (<= 3 automatic messages a day, about 20 a week),
25/10 (viewing reminders are outside the cap; S8 outside the cap).
Counted kinds (spec section 12, owner question Q1 = B, 25/10): morning_brief,
digest_midday, digest_evening. Not counted and always sent: viewing_pre and the
post-viewing question viewing_feedback. Each counted kind goes at most once a day,
so the cap is reached in these tests by logging extra counted rows for the day
(_seed_counted, a counted message sent twice, e.g. after a restart).
"""
import datetime as dt

import pytest

import db
from gc_harness import OWNER, XF, GCHarness, new_messages, next_vn_day, vn

COUNTED = {"morning_brief", "digest_midday", "digest_evening"}


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _silence(h, cid, days):
    import sqlite3
    from contextlib import closing
    import time
    ts = time.time() - days * 86400
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE clients SET last_contact_at = ?, created_at = ? WHERE id = ?",
                     (ts, ts, cid))
        conn.commit()


def _set_urgent(h, cid):
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE clients SET urgency = 'urgent' WHERE id = ?", (cid,))
        conn.commit()


def _sent_on(h, day):
    """[(kind, ref_id)] sent to OWNER whose sent_at falls on the Vietnam day."""
    start = vn(day, 0).timestamp()
    end = start + 86400
    return [(k, r) for k, r, ts in h.sent_log(OWNER) if ts is not None and start <= ts < end]


def _counted(rows):
    return [k for k, _r in rows if k in COUNTED]


def _seed_counted(h, day, n, hour):
    """Log n extra counted messages as sent to OWNER at hour:00 of the Vietnam day
    (kind digest_midday, own ref_id, same day window: a noon digest sent twice)."""
    import sqlite3
    from contextlib import closing
    ts = vn(day, hour).timestamp()
    with closing(sqlite3.connect(h.db_path)) as conn:
        for i in range(n):
            conn.execute(
                "INSERT INTO reminder_log (kind, ref_id, window_key, broker_id, status, "
                "attempts, created_at, sent_at) VALUES (?, ?, ?, ?, 'sent', 1, ?, ?)",
                ("digest_midday", f"seed-{hour}-{i}", day.isoformat(), OWNER, ts, ts))
        conn.commit()


def _fill_to(h, day, target, hour):
    """Seed counted rows so exactly ``target`` counted messages went out today."""
    have = len(_counted(_sent_on(h, day)))
    if have < target:
        _seed_counted(h, day, target - have, hour)


def _busy_day(h, day):
    """T2 setup: a client silent 6 days, a 15:00 viewing booked the day before,
    the listing it shows, nothing new after the morning brief."""
    lid = h.listing(building_name="SIM-TOWER-1")
    old = h.client(name="Khách Cũ Năm")
    _silence(h, old, 6)
    guest = h.client(name="Khách Xem Một")
    h.viewing(guest, lid, at=vn(day, 15), client_name="Khách Xem Một")
    return old, guest, lid


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_busy_day_with_nothing_new_after_morning_stays_within_three(h):
    day = next_vn_day()
    _busy_day(h, day)
    out = h.run_day(day)
    rows = _sent_on(h, day)
    kinds = [k for k, _r in rows]
    assert "viewing_pre" in kinds, f"the viewing reminder must still go: {kinds}"
    assert "digest_midday" not in kinds, \
        f"nothing new since the morning brief, the noon digest must not go: {kinds}"
    assert len(_counted(rows)) <= 3, f"counted automatic messages {_counted(rows)} > 3"
    named = [e for e in new_messages(out) if "Khách Cũ Năm" in (e.get("text") or "")]
    assert len(named) <= 2, f"the old follow-up is named in {len(named)} messages"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_noon_digest_names_only_what_is_new_since_morning(h):
    day = next_vn_day()
    _busy_day(h, day)

    def book_new(hh):
        lid2 = hh.listing(building_name="SIM-TOWER-2")
        newc = hh.client(name="Khách Mới Trưa")
        hh.viewing(newc, lid2, at=vn(day, 16), client_name="Khách Mới Trưa")

    out = h.run_day(day, end=(13, 30), actions={"10:00": book_new})
    noon = [e for e in new_messages(out) if "trưa" in (e.get("text") or "").lower()]
    assert len(noon) == 1, f"one noon digest expected (a viewing was booked at 10:00): {len(noon)}"
    text = noon[0]["text"]
    assert "Khách Mới Trưa" in text, f"the noon digest must name the new viewing: {text!r}"
    assert "Khách Cũ Năm" not in text and "khách cần gọi" not in text, \
        f"the noon digest repeats the old follow-up told in the morning: {text!r}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_cap_holds_the_evening_digest_and_carries_its_new_task_to_next_morning(h):
    """Q1 = B: the morning brief plus counted rows logged before 19:00 make 3
    counted; the evening digest with a task found after the morning brief is held
    and the task reaches tomorrow's brief."""
    day = next_vn_day()
    h.listing(building_name="SIM-TOWER-1")
    h.client(name="Khách Sáng A")

    def late_client(hh):
        c = hh.client(name="Khách Gấp Tối")
        _set_urgent(hh, c)

    h.run_day(day, actions={"18:00": late_client,
                            "19:00": lambda hh: _fill_to(hh, day, 3, 19)})
    rows = _sent_on(h, day)
    assert len(_counted(rows)) <= 3, f"counted automatic messages {_counted(rows)} > 3"
    assert "digest_evening" not in [k for k, _ in rows], "the cap must hold the evening digest"
    nxt = day + dt.timedelta(days=1)
    out = h.run_day(nxt, end=(9, 0))
    morning = [e for e in new_messages(out) if e.get("text")]
    assert morning and any("Khách Gấp Tối" in e["text"] for e in morning), \
        f"the held task must reach the next morning brief: {[e['text'][:200] for e in morning]}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_viewing_feedback_is_sent_past_the_cap_and_uses_no_slot(h):
    """Owner Q1 = B, 25/10 (red on main: no cap, the noon digest makes a 4th
    counted message). Day 1: 3 counted messages went
    out by 09:00, the 15:00 viewing still gets its result question at 17:00. Day 2:
    the morning brief plus one counted row = 2 counted, the result question of the
    15:00 viewing goes, and the evening digest with a task found at 18:00 still
    goes as the third counted message (the question used no slot)."""
    day = next_vn_day()
    lid = h.listing(building_name="SIM-TOWER-1")
    a = h.client(name="Khách Xem Sáng")
    va = h.viewing(a, lid, at=vn(day, 15), client_name="Khách Xem Sáng")
    h.run_day(day, end=(18, 0), actions={"09:00": lambda hh: _fill_to(hh, day, 3, 9)})
    rows = _sent_on(h, day)
    assert len(_counted(rows)) >= 3, f"setup: 3 counted expected by 18:00: {_counted(rows)}"
    fb = [str(r) for k, r in rows if k == "viewing_feedback"]
    assert str(va) in fb, f"the result question must go past the cap: {rows}"
    assert len(_counted(rows)) <= 3, f"counted automatic messages {_counted(rows)} > 3"

    nxt = day + dt.timedelta(days=1)
    b = h.client(name="Khách Xem Hai")
    vb = h.viewing(b, lid, at=vn(nxt, 15), client_name="Khách Xem Hai")

    def late_client(hh):
        c = hh.client(name="Khách Gấp Tối Hai")
        _set_urgent(hh, c)

    h.run_day(nxt, actions={"09:00": lambda hh: _fill_to(hh, nxt, 2, 9),
                            "18:00": late_client})
    rows = _sent_on(h, nxt)
    kinds = [k for k, _ in rows]
    assert str(vb) in [str(r) for k, r in rows if k == "viewing_feedback"], \
        f"the result question must go: {rows}"
    assert "digest_evening" in kinds, \
        f"the result question must not use a counted slot; evening digest held: {kinds}"
    assert len(_counted(rows)) <= 3, f"counted automatic messages {_counted(rows)} > 3"


def test_viewing_reminder_is_never_held_by_the_cap(h):
    """Control (green on main): three counted messages before 19:00, the 20:00
    viewing still gets its reminder (owner 25/10: outside the cap)."""
    day = next_vn_day()
    lid = h.listing(building_name="SIM-TOWER-1")
    for i, hour in enumerate((10, 11)):
        cid = h.client(name=f"Khách Sớm {i}")
        h.viewing(cid, lid, at=vn(day, hour), client_name=f"Khách Sớm {i}")
    late = h.client(name="Khách Tối")
    vid = h.viewing(late, lid, at=vn(day, 20), client_name="Khách Tối")
    h.run_day(day)
    pre = [r for k, r in _sent_on(h, day) if k == "viewing_pre"]
    assert str(vid) in [str(r) for r in pre], f"20:00 viewing reminder missing: {pre}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_week_with_half_the_work_done_stays_within_the_targets(h):
    """T3: seven days, each day one 15:00 viewing and one new client at 09:00; the
    broker answers the result question every other day. Per day <= 3 counted,
    week <= 21 counted, no client named in more than 2 automatic messages in a row,
    and folded tasks are still announced as one "việc cũ" line."""
    import write_core
    lid = h.listing(building_name="SIM-TOWER-1")
    first = next_vn_day()
    old = h.client(name="Khách Im Lặng")
    _silence(h, old, 6)
    all_msgs = []
    for i in range(7):
        day = first + dt.timedelta(days=i)
        cname = f"Khách Tuần {i}"
        state = {}

        def new_client(hh, cname=cname, day=day, state=state):
            cid = hh.client(name=cname)
            state["vid"] = hh.viewing(cid, lid, at=vn(day, 15), client_name=cname)

        def answer(hh, i=i, state=state):
            if i % 2 == 0 and state.get("vid"):
                write_core.close_viewing_with_feedback(OWNER, state["vid"], {lid: "Khách ok"})

        all_msgs += h.run_day(day, actions={"09:00": new_client, "18:00": answer})
        counted = _counted(_sent_on(h, day))
        assert len(counted) <= 3, f"day {i + 1}: counted {counted} > 3"
    week = [k for k, _r, ts in h.sent_log(OWNER) if k in COUNTED]
    assert len(week) <= 21, f"week counted {len(week)} > 21"
    auto = [e.get("text") or "" for e in new_messages(all_msgs)]
    names = ["Khách Im Lặng"] + [f"Khách Tuần {i}" for i in range(7)]
    for name in names:
        run = best = 0
        for text in auto:
            run = run + 1 if name in text else 0
            best = max(best, run)
        assert best <= 2, f"{name} named in {best} automatic messages in a row"
    assert any("việc cũ" in t.lower() for t in auto), \
        "folded tasks must still show as one 'còn N việc cũ' line"
