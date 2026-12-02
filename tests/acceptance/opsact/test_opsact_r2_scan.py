"""OPSACT turn 2, spec 2.1-2.2: one key one row, five a scan, retry, two scans at once, broken signal, stale.

RED on main (reason): account/ops_act.py does not exist.
"""
import sqlite3

import pytest

from opsact_r2_harness import (ADMIN, BROKER, BROKER2, BROKER3, DAY, NOW, OPS_TOKEN, SIGNALS, Race, flat)


@pytest.fixture(autouse=True)
def _money_signals_only(monkeypatch):
    """Lượt 2 đo riêng bốn tín hiệu tiền. Từ lượt 4, S15 báo đúng dòng outbox test cố ý để chưa gửi
    (tin nhắc đã xếp, không có bộ gửi), làm lệch số 'sent'. Chỉ nạp mô-đun tiền cho các test này."""
    from account import ops_act
    monkeypatch.setattr(ops_act, "MODULES", ("account.ops_signals_money",))


def sent_ids(calls):
    """Alert id of each send attempt, read from its buttons."""
    out = []
    for _, buttons in calls:
        ids = {int(data.split(":")[2]) for _, data in flat(buttons)}
        assert len(ids) == 1, buttons
        out.append(ids.pop())
    return out


def counts(res):
    assert set(res) == {"created", "sent", "failed", "stale"}
    return res["created"], res["sent"], res["failed"], res["stale"]


def many_bills(w, n):
    return [w.bill(age=(30 + i) * 3600) for i in range(n)]


def all_four(w):
    """One alert of each signal and no more."""
    w.bill(BROKER)
    w.request(BROKER2)
    w.premium(BROKER)
    w.deal(BROKER2, age=8 * DAY)


# ---------------------------------------------------------------- schema + first use

def test_first_scan_on_an_empty_db_creates_the_two_tables(w):
    assert counts(w.scan()) == (0, 0, 0, 0)
    cols = {r["name"] for r in w.sql("PRAGMA table_info(ops_alerts)")}
    assert {"id", "key", "signal", "target", "data", "created_at", "notified_at", "status", "confirm_code",
            "confirm_until", "decided_at", "actor_id", "action"} <= cols
    cols = {r["name"] for r in w.sql("PRAGMA table_info(ops_action_log)")}
    assert {"id", "alert_id", "signal", "target", "action", "actor_id", "at", "ok", "result"} <= cols


def test_the_db_itself_refuses_a_second_row_with_the_same_key(w):
    w.scan()
    w.sql("INSERT INTO ops_alerts (key, signal, created_at) VALUES ('k:1', 'x', 1)")
    with pytest.raises(sqlite3.IntegrityError):
        w.sql("INSERT INTO ops_alerts (key, signal, created_at) VALUES ('k:1', 'x', 2)")


def test_key_is_required(w):
    w.scan()
    with pytest.raises(sqlite3.IntegrityError):
        w.sql("INSERT INTO ops_alerts (signal, created_at) VALUES ('x', 1)")


def test_a_new_row_is_open_stamped_and_marked_notified(w):
    all_four(w)
    assert counts(w.scan()) == (4, 4, 0, 0)
    rows = w.alerts()
    assert sorted(r["signal"] for r in rows) == sorted(SIGNALS)
    for r in rows:
        assert (r["status"], r["created_at"]) == ("open", NOW)
        assert r["notified_at"] is not None and r["decided_at"] is None and r["actor_id"] is None


def test_scan_changes_no_business_row_and_tells_no_broker(w):
    all_four(w)
    before = w.business()
    w.scan()
    w.scan()
    assert w.business() == before
    assert w.notices() == []
    assert w.wire.calls == [], "scan(send=...) must use only the sender it was given"


# ---------------------------------------------------------------- no repeats

def test_no_repeat_over_many_scans(w):
    w.bill()
    w.request(BROKER2)
    assert counts(w.scan()) == (2, 2, 0, 0)
    for _ in range(5):
        w.after(6 * 3600)
        assert counts(w.scan()) == (0, 0, 0, 0)
    assert len(w.sink.calls) == 2 and len(w.alerts()) == 2


@pytest.mark.parametrize("signal", SIGNALS)
def test_a_dismissed_alert_never_comes_back(w, signal):
    _, aid, _, _ = w.ready(signal)
    assert w.press(aid, "dismiss")["kind"] == "dismissed"
    sent = len(w.sink.calls)
    w.after(3600)
    assert counts(w.scan()) == (0, 0, 0, 0)
    assert len(w.sink.calls) == sent
    assert [r["status"] for r in w.alerts(signal)] == ["dismissed"]


@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
def test_a_done_reminder_never_comes_back(w, signal):
    _, aid, _, _ = w.ready(signal)
    assert w.do(aid, "remind")["kind"] == "done"
    sent = len(w.sink.calls)
    for _ in range(3):
        w.after(3600)
        assert counts(w.scan()) == (0, 0, 0, 0)
    assert len(w.sink.calls) == sent and len(w.notices()) == 1


# ---------------------------------------------------------------- five a scan, oldest first

@pytest.mark.parametrize("n", [5, 6, 12])
def test_at_most_5_messages_a_scan_and_every_alert_goes_out_once(w, n):
    many_bills(w, n)
    created, sent, failed, stale = counts(w.scan())
    assert (created, sent, failed, stale) == (n, 5, 0, 0)
    left = n - 5
    while left:
        assert counts(w.scan()) == (0, min(left, 5), 0, 0)
        left -= min(left, 5)
    assert counts(w.scan()) == (0, 0, 0, 0)
    ids = sent_ids(w.sink.delivered)
    assert len(ids) == n and sorted(ids) == [r["id"] for r in w.alerts()]


def test_a_failing_scan_also_stops_at_5_attempts(w):
    many_bills(w, 7)
    w.sink.fail = True
    assert counts(w.scan()) == (7, 0, 5, 0)
    assert len(w.sink.calls) == 5


def test_never_tried_go_first_then_older_and_failed_go_last(w):
    many_bills(w, 7)
    w.sink.fail = True
    w.scan()
    failed = set(sent_ids(w.sink.calls))
    untried = {r["id"] for r in w.alerts()} - failed
    assert len(untried) == 2
    w.after(300)
    for broker in (BROKER2, BROKER, BROKER2, BROKER):
        w.request(broker)
    w.sink.fail = False
    del w.sink.calls[:]
    assert w.scan()["sent"] == 5
    first = sent_ids(w.sink.calls)
    assert set(first[:2]) == untried, first
    assert not set(first) & failed, first
    del w.sink.calls[:]
    assert w.scan()["sent"] == 5
    second = sent_ids(w.sink.calls)
    assert second[0] not in failed and set(second[1:]) <= failed, second


# ---------------------------------------------------------------- send failures

@pytest.mark.parametrize("how", ["fail", "raises"])
def test_a_failed_send_is_retried_by_the_next_scan(w, how):
    w.bill()
    setattr(w.sink, how, True)
    assert counts(w.scan()) == (1, 0, 1, 0)
    row = w.alerts()[0]
    assert (row["status"], row["notified_at"]) == ("open", None)
    assert counts(w.scan()) == (0, 0, 1, 0)
    setattr(w.sink, how, False)
    assert counts(w.scan()) == (0, 1, 0, 0)
    assert counts(w.scan()) == (0, 0, 0, 0)
    assert sent_ids(w.sink.delivered) == [row["id"]]
    assert w.alerts()[0]["notified_at"] is not None


def test_one_failed_send_does_not_stop_the_others(w):
    many_bills(w, 3)
    calls = []

    def flaky(text, buttons):
        calls.append((text, buttons))
        return len(calls) != 1

    assert counts(w.scan(send=flaky)) == (3, 2, 1, 0)
    assert counts(w.scan()) == (0, 1, 0, 0)
    assert sent_ids(w.sink.delivered) == sent_ids(calls[:1])


def test_default_sender_is_the_ops_bot(w):
    from opsact_r2_harness import need
    w.bill()
    res = need("account.ops_act", "scan")(now=w.t, path=w.path)
    assert res["sent"] == 1
    assert [(tok, m) for tok, m, _ in w.wire.calls] == [(OPS_TOKEN, "sendMessage")]
    payload = w.wire.calls[0][2]
    assert payload["text"].startswith("[Bản thử] 🧾 Bill của Lan Anh")
    assert "parse_mode" not in payload
    data = [b["callback_data"] for row in payload["reply_markup"]["inline_keyboard"] for b in row]
    aid = w.alerts()[0]["id"]
    assert data == [f"act:staging:{aid}:{c}" for c in ("confirm", "reject", "dismiss")]


# ---------------------------------------------------------------- two scans at once

def test_a_scan_that_starts_while_another_is_sending_sends_nothing_twice(w):
    many_bills(w, 3)
    inner = []

    def hook():
        w.sink.hook = None
        inner.append(w.scan())

    w.sink.hook = hook
    w.scan()
    assert len(inner) == 1, "send was never called"
    ids = sent_ids(w.sink.delivered)
    assert sorted(ids) == [r["id"] for r in w.alerts()], ids


@pytest.mark.parametrize("already_stored", [False, True], ids=["new-rows", "waiting-rows"])
def test_two_scans_at_the_same_time_send_each_alert_once(w, monkeypatch, already_stored):
    from opsact_r2_harness import need
    need("account.ops_act", "scan")
    many_bills(w, 3)
    if already_stored:
        w.sink.fail = True
        w.scan()
        w.sink.fail = False
    else:
        w.sql("SELECT 1")
    del w.sink.calls[:]
    race = Race().install(monkeypatch, "ops_alerts")
    a, b = race.run(w.scan, w.scan)
    ids = sent_ids(w.sink.delivered)
    assert sorted(ids) == [r["id"] for r in w.alerts()], ids
    assert a["sent"] + b["sent"] == 3
    assert a["created"] + b["created"] == (0 if already_stored else 3)


# ---------------------------------------------------------------- one broken signal

BROKEN = [("premium_requests", "premium_wait", ["bill_wait", "fee_overdue", "premium_due"]),
          ("deals", "bill_wait", ["premium_due", "premium_wait"])]


@pytest.mark.parametrize("table,broken,healthy", BROKEN)
def test_one_broken_signal_does_not_kill_the_others(w, caplog, table, broken, healthy):
    all_four(w)
    w.sql(f"ALTER TABLE {table} RENAME TO {table}_gone")
    caplog.set_level("WARNING")
    res = w.scan()
    assert sorted(r["signal"] for r in w.alerts()) == healthy
    assert res["sent"] == len(healthy)
    assert caplog.records, "the broken signal must be logged"


@pytest.mark.parametrize("table,broken,healthy", BROKEN)
def test_a_signal_that_could_not_be_read_is_not_declared_stale(w, table, broken, healthy):
    all_four(w)
    w.scan()
    w.sql(f"ALTER TABLE {table} RENAME TO {table}_gone")
    res = w.scan()
    assert res["stale"] == 0
    assert [r["status"] for r in w.alerts()] == ["open"] * 4
    w.sql(f"ALTER TABLE {table}_gone RENAME TO {table}")
    assert counts(w.scan()) == (0, 0, 0, 0)


# ---------------------------------------------------------------- stale

def end_condition(w, signal, made):
    import db
    if signal in ("bill_wait", "fee_overdue"):
        assert db.mark_deal_paid(made, path=w.path)
    elif signal == "premium_wait":
        assert db.decide_premium_request(made, False, path=w.path)["decided_now"]
    else:
        w.premium(BROKER, left=30 * DAY)


@pytest.mark.parametrize("signal", SIGNALS)
def test_an_open_alert_whose_condition_ended_becomes_stale(w, signal):
    made, aid, _, _ = w.ready(signal)
    end_condition(w, signal, made)
    del w.sink.calls[:]
    assert counts(w.scan()) == (0, 0, 0, 1)
    assert w.alert(aid)["status"] == "stale"
    assert w.sink.calls == []
    assert counts(w.scan()) == (0, 0, 0, 0)


@pytest.mark.parametrize("signal", SIGNALS)
def test_an_unsent_alert_whose_condition_ended_is_never_sent(w, signal):
    made = w.seed(signal)
    w.sink.fail = True
    w.scan()
    row = w.alerts(signal)[0]
    end_condition(w, signal, made)
    w.sink.fail = False
    del w.sink.calls[:]
    res = w.scan()
    assert res["stale"] == 1
    assert w.alert(row["id"])["status"] == "stale"
    assert w.sink.calls == []


@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
def test_turning_the_global_trial_on_makes_open_reminders_stale(w, signal):
    _, aid, _, _ = w.ready(signal, BROKER)
    w.pilot(True)
    assert w.scan()["stale"] == 1
    assert w.alert(aid)["status"] == "stale"


def test_a_handled_alert_is_never_turned_stale(w):
    import db
    deal, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "dismiss")
    assert db.mark_deal_paid(deal, path=w.path)
    assert w.scan()["stale"] == 0
    assert w.alert(aid)["status"] == "dismissed"


def test_a_third_broker_without_signals_gets_no_row(w):
    w.broker(BROKER3, "Không việc")
    w.bill(BROKER)
    w.scan()
    assert all(str(BROKER3) not in r["key"] for r in w.alerts())
    assert [r["signal"] for r in w.alerts()] == ["bill_wait"]


# ---------------------------------------------------------------- tried_at: a failing alert cannot block the queue

def test_the_new_columns_exist(w):
    w.scan()
    cols = {r["name"] for r in w.sql("PRAGMA table_info(ops_alerts)")}
    assert {"tried_at", "confirm_text"} <= cols


@pytest.mark.parametrize("same_scan", [True, False], ids=["sixth-was-waiting", "sixth-came-later"])
def test_five_that_always_fail_do_not_block_the_sixth(w, same_scan):
    many_bills(w, 6 if same_scan else 5)
    calls, poison, delivered = [], set(), []

    def send(text, buttons):
        aid = sent_ids([(text, buttons)])[0]
        calls.append(aid)
        if len(poison) < 5:
            poison.add(aid)
        if aid in poison:
            return False
        delivered.append(aid)
        return True

    assert w.scan(send=send)["failed"] == 5
    if not same_scan:
        w.after(300)
        w.request(BROKER2)
    w.after(300)
    del calls[:]
    res = w.scan(send=send)
    assert (res["sent"], res["failed"]) == (1, 4)
    assert calls[0] not in poison and delivered == [calls[0]]


def test_failed_alerts_take_turns(w):
    many_bills(w, 11)
    w.sink.fail = True
    for _ in range(3):
        assert w.scan()["failed"] == 5
        w.after(300)
    ids = sent_ids(w.sink.calls)
    everyone = {r["id"] for r in w.alerts()}
    assert len(set(ids[:10])) == 10
    assert ids[10] not in ids[:10], "the 11th goes before any second try"
    assert set(ids) == everyone
    assert set(ids[11:]) <= set(ids[:5]), "then the least recently tried"


@pytest.mark.parametrize("fail", [False, True])
def test_claiming_writes_tried_at_before_sending(w, fail):
    w.bill()
    during = []
    w.sink.hook = lambda: during.append(w.alerts()[0]["tried_at"])
    w.sink.fail = fail
    w.scan()
    assert during == [NOW]
    assert w.alerts()[0]["tried_at"] == NOW


# ---------------------------------------------------------------- stale may open again (spec 2.2-2)

def bill_arrives(w, deal):
    import db
    assert db.set_deal_bill_sent(deal, sent_at=w.t, path=w.path)


def bill_rejected(w, deal):
    from account import admin_billing
    assert admin_billing.reject_bill(deal, path=w.path)["ok"]


@pytest.mark.parametrize("gap,opens", [(300, False), (86399, False), (86400, True), (2 * DAY, True)])
def test_a_rejected_bill_brings_the_debt_alert_back_after_24_hours(w, gap, opens):
    deal, aid, _, _ = w.ready("fee_overdue")
    w.after(60)
    bill_arrives(w, deal)
    assert counts(w.scan()) == (0, 0, 0, 1)
    w.after(30)
    bill_rejected(w, deal)
    w.at(NOW + gap)
    del w.sink.calls[:]
    assert counts(w.scan()) == ((0, 1, 0, 0) if opens else (0, 0, 0, 0))
    row = w.alert(aid)
    assert row["status"] == ("open" if opens else "stale")
    assert len(w.alerts("fee_overdue")) == 1, "the same row, not a new one"
    if opens:
        assert sent_ids(w.sink.calls) == [aid]
        assert row["notified_at"] == w.t
        assert counts(w.scan()) == (0, 0, 0, 0)
        w.after(2 * DAY)
        assert counts(w.scan()) == (0, 0, 0, 0)
        assert sent_ids(w.sink.calls) == [aid], "sent again exactly once"
    else:
        w.at(NOW + DAY)
        assert counts(w.scan()) == (0, 1, 0, 0), "it was only waiting for the 24 hours"


def test_never_notified_opens_again_at_once(w):
    deal = w.seed("fee_overdue")
    w.sink.fail = True
    w.scan()
    aid = w.alerts("fee_overdue")[0]["id"]
    w.after(60)
    bill_arrives(w, deal)
    assert w.scan()["stale"] == 1
    bill_rejected(w, deal)
    w.sink.fail = False
    del w.sink.calls[:]
    w.after(1)
    assert counts(w.scan()) == (0, 1, 0, 0)
    assert sent_ids(w.sink.calls) == [aid]


@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
@pytest.mark.parametrize("gap,status", [(86399, "stale"), (86400, "open")])
def test_turning_the_trial_off_opens_the_reminder_again(w, signal, gap, status):
    _, aid, _, _ = w.ready(signal)
    w.pilot(True)
    assert w.scan()["stale"] == 1
    w.pilot(False)
    w.at(NOW + gap)
    assert counts(w.scan())[:2] == (0, 1 if status == "open" else 0)
    assert w.alert(aid)["status"] == status


def test_opening_again_clears_the_old_question_and_decision(w):
    deal, aid, _, _ = w.ready("fee_overdue")
    assert w.press(aid, "remind")["kind"] == "confirm"
    bill_arrives(w, deal)
    assert w.press(aid, "remind.ok")["kind"] == "stale"
    bill_rejected(w, deal)
    w.after(DAY)
    w.scan()
    row = w.alert(aid)
    assert row["status"] == "open"
    assert [row[c] for c in ("confirm_code", "confirm_until", "confirm_text", "decided_at")] == [None] * 4
    assert w.press(aid, "remind.ok")["kind"] == "expired"


def test_a_question_asked_before_stale_is_not_alive_after_reopening(w):
    deal = w.seed("fee_overdue")
    w.sink.fail = True
    w.scan()
    aid = w.alerts("fee_overdue")[0]["id"]
    assert w.act(aid, "remind", ADMIN)["kind"] == "confirm"
    bill_arrives(w, deal)
    w.scan()
    bill_rejected(w, deal)
    w.after(5)
    w.scan()
    assert w.alert(aid)["status"] == "open"
    assert w.press(aid, "remind.ok")["kind"] == "expired"
    assert w.notices() == []


@pytest.mark.parametrize("closed", ["done", "dismissed"])
@pytest.mark.parametrize("notified", [True, False], ids=["was-sent", "never-sent"])
def test_done_and_dismissed_never_open_again(w, closed, notified):
    deal = w.seed("fee_overdue")
    w.sink.fail = not notified
    w.scan()
    aid = w.alerts("fee_overdue")[0]["id"]
    w.do(aid, "remind") if closed == "done" else w.press(aid, "dismiss")
    bill_arrives(w, deal)
    w.scan()
    bill_rejected(w, deal)
    w.after(3 * DAY)
    w.sink.fail = False
    del w.sink.calls[:]
    assert counts(w.scan()) == (0, 0, 0, 0)
    assert w.alert(aid)["status"] == closed and w.sink.calls == []


def test_two_scans_opening_the_same_row_send_it_once(w, monkeypatch):
    deal, aid, _, _ = w.ready("fee_overdue")
    bill_arrives(w, deal)
    w.scan()
    bill_rejected(w, deal)
    w.after(DAY)
    del w.sink.calls[:]
    race = Race().install(monkeypatch, "ops_alerts")
    race.run(w.scan, w.scan)
    assert sent_ids(w.sink.calls) == [aid]


# ---------------------------------------------------------------- opening again replaces data (spec 2.2-2)

@pytest.mark.parametrize("notified", [True, False], ids=["was-sent", "never-sent"])
def test_the_debt_sent_again_shows_the_numbers_of_now(w, notified):
    deal = w.deal(BROKER, age=8 * DAY)
    w.sink.fail = not notified
    w.scan()
    row = w.alerts("fee_overdue")[0]
    assert "khoản cũ nhất 8 ngày (1 deal)" in w.sink.calls[-1][0]
    bill_arrives(w, deal)
    w.scan()
    bill_rejected(w, deal)
    w.after(DAY)
    w.deal(BROKER, age=3600, fee=1)
    w.sink.fail = False
    del w.sink.calls[:]
    w.scan()
    assert sent_ids(w.sink.calls) == [row["id"]]
    new = w.sink.calls[0][0]
    assert new.startswith("💰 Lan Anh còn nợ 1.234.568đ phí TrueNest, khoản cũ nhất 9 ngày (2 deal).\n\n")
    assert w.alert(row["id"])["data"] != row["data"]
    asked = w.press(row["id"], "remind")
    # DEBTGATE C18 (a3b63106): the reminder counts only the fees past the 7-day mark, so the 1-hour-old 1 đồng deal is
    # not in it and "quá 2 ngày" is 9 - 7.
    assert "1 khoản quá hạn, tổng 1.234.567 ₫ (cũ nhất quá 2 ngày)" in asked["text"]
    assert w.press(row["id"], "back")["text"] == new
    assert w.do(row["id"], "remind")["text"].startswith(new + "\n")


def test_the_renewal_sent_again_shows_the_days_of_now(w):
    _, aid, old, _ = w.ready("premium_due")
    assert "còn 2 ngày" in old
    w.pilot(True)
    w.scan()
    w.pilot(False)
    w.after(DAY)
    del w.sink.calls[:]
    w.scan()
    assert sent_ids(w.sink.calls) == [aid]
    assert "còn 1 ngày" in w.sink.calls[0][0]


@pytest.mark.parametrize("code", ["confirm", "reject"])
@pytest.mark.parametrize("seen_by", ["tap", "scan"])
def test_a_bill_sent_again_in_the_same_second_gets_a_working_button(w, code, seen_by):
    import db
    deal, aid, _, _ = w.ready("bill_wait")
    sent = w.sql("SELECT bill_sent_at FROM deals WHERE id=?", (deal,))[0]["bill_sent_at"]
    if seen_by == "tap":
        w.press(aid, code)
        assert db.set_deal_bill_sent(deal, sent_at=sent + 0.5, path=w.path)
        assert w.press(aid, code + ".ok")["kind"] == "stale"
    else:
        bill_rejected(w, deal)
        assert w.scan()["stale"] == 1
        assert db.set_deal_bill_sent(deal, sent_at=sent + 0.5, path=w.path)
    w.after(DAY)
    del w.sink.calls[:]
    w.scan()
    assert sent_ids([c for c in w.sink.calls if "Bill của" in c[0]]) == [aid], "same key, same row"
    assert "đã chờ 53 giờ" in next(t for t, _ in w.sink.calls if "Bill của" in t)
    assert len(w.alerts("bill_wait")) == 1
    assert w.do(aid, code)["kind"] == "done", "the button must carry the new time"
    assert len(w.notices()) == 1
