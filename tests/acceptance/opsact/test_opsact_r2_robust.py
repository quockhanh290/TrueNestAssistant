"""OPSACT turn 2, defects found by reading the first implementation while 910 tests were green.

ACCEPTANCE FILE: written by the gate. Spec 2.2-6, 2.4-5, 2.4-7/10, 2.4-12, 2.5.
A killed process (ops bot timeout 60 s, systemd timeout, deploy restart) is simulated by a BaseException.
"""

import pytest

from opsact_r2_harness import (ACTIONS, ADMIN, BROKER, BUTTONS, DAY, SIGNALS, BeforeSQL, deal_row, flat, need,
                               on_entry)
from test_opsact_r2_opsbot import ob, tap  # noqa: F401

RECOVER = 301


class Died(BaseException):
    pass


def die():
    raise Died()


CORE = {"confirm": "confirm_bill", "reject": "reject_bill", "approve": "approve_premium"}


def core_fn(signal, code):
    name = "reject_premium" if (signal, code) == ("premium_wait", "reject") else CORE[code]
    return getattr(need("account.admin_billing"), name)


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_a_process_killed_before_the_write_does_not_bury_the_alert(w, monkeypatch, signal, code):
    _, aid, _, _ = w.ready(signal)
    assert w.act(aid, code)["kind"] == "confirm"
    with pytest.raises(Died):
        if code == "remind":
            with monkeypatch.context() as m:
                BeforeSQL(m, "insert into outbox_notifications", die)
                w.act(aid, "remind.ok")
        else:
            with on_entry(core_fn(signal, code), die):
                w.act(aid, code + ".ok")
    assert w.notices() == []
    w.after(RECOVER)
    w.scan()
    assert w.alert(aid)["status"] == "open"
    assert w.do(aid, code)["kind"] == "done"
    assert len(w.notices()) == 1


def test_killed_after_the_money_moved_ends_closed_and_never_repeats(w):
    from db import notify
    deal, aid, _, _ = w.ready("bill_wait")
    w.act(aid, "confirm")
    with pytest.raises(Died), on_entry(notify.queue_notification, die):
        w.act(aid, "confirm.ok")
    assert deal_row(w.path, deal)["paid"] == 1
    w.after(RECOVER)
    w.scan()
    assert w.alert(aid)["status"] in ("stale", "done")
    assert not w.act(aid, "confirm.ok")["ok"]
    assert w.notices() == []


def test_a_scan_during_a_press_does_not_steal_it(w):
    _, aid, _, _ = w.ready("bill_wait")
    w.act(aid, "confirm")
    with on_entry(core_fn("bill_wait", "confirm"), lambda: w.scan()) as fired:
        assert w.act(aid, "confirm.ok")["kind"] == "done"
    assert fired and w.alert(aid)["status"] == "done"
    assert len(w.notices()) == 1


@pytest.mark.parametrize("signal", SIGNALS)
def test_a_scan_killed_while_sending_sends_later(w, signal):
    w.seed(signal)
    w.sink.hook = die
    with pytest.raises(Died):
        w.scan()
    w.sink.hook = None
    w.after(60)
    assert w.scan()["sent"] == 0, "may still be in flight"
    w.after(RECOVER)
    assert w.scan()["sent"] == 1
    assert w.scan()["sent"] == 0


@pytest.mark.parametrize("signal,code", ACTIONS)
@pytest.mark.parametrize("second", [False, True], ids=["first-tap", "second-tap"])
def test_a_read_error_at_press_is_failed_not_stale(w, monkeypatch, signal, code, second):
    _, aid, _, first = w.ready(signal)
    if second:
        assert w.act(aid, code)["kind"] == "confirm"
    before = w.business()
    with monkeypatch.context() as m:
        def broken(*a, **kw):
            raise RuntimeError("database is locked")
        m.setattr(need("account.ops_signals_money"), signal, broken)
        res = w.act(aid, code + ".ok" if second else code)
    assert (res["ok"], res["kind"]) == (False, "failed")
    assert flat(res["buttons"]) == flat(first)
    assert w.alert(aid)["status"] == "open"
    assert w.business() == before


@pytest.mark.parametrize("signal,code", [a for a in ACTIONS if a[1] != "remind"])
def test_the_question_names_what_will_be_done(w, signal, code):
    _, aid, text, _ = w.ready(signal)
    label = next(lab for lab, c in BUTTONS[signal] if c == code)
    res = w.act(aid, code)
    assert res["text"] == f"{text}\n\nXác nhận «{label}»? Không hoàn tác được."


@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
def test_the_question_says_the_sentence_goes_to_the_broker(w, signal):
    _, aid, text, _ = w.ready(signal)
    res = w.act(aid, "remind")
    assert res["text"] == f"{text}\n\nSẽ gửi tới môi giới:\n{w.alert(aid)['confirm_text']}"


def test_an_alert_waiting_to_be_sent_carries_todays_numbers(w):
    w.deal(BROKER, age=8 * DAY)
    w.sink.fail = True
    w.scan()
    w.sink.fail = False
    w.after(DAY)
    assert w.scan()["sent"] == 1
    assert "khoản cũ nhất 9 ngày" in w.sink.delivered[-1][0]


def test_confirm_without_time_keeps_its_old_answer_when_the_deal_goes(w, monkeypatch):
    from account import admin_billing
    deal = w.bill()
    BeforeSQL(monkeypatch, "update deals", lambda: w.sql("DELETE FROM deals WHERE id=?", (deal,)))
    assert admin_billing.confirm_bill(deal, path=w.path)["kind"] == "already_paid"


def test_a_tap_is_written_to_the_ops_bot_audit(ob, monkeypatch):  # noqa: F811
    seen = []
    monkeypatch.setattr(ob, "audit", lambda update, text: seen.append((update.effective_user.id, text)))
    tap(ob, "act:staging:7:confirm.ok")
    assert seen == [(ADMIN, "act staging 7 confirm.ok")]


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_an_alert_closed_while_the_question_is_built_is_not_asked(w, monkeypatch, signal, code):
    _, aid, _, _ = w.ready(signal)
    reader = need("account.ops_signals_money")
    real, closed = getattr(reader, signal), []

    def read_then_someone_dismisses(*a, **kw):
        out = real(*a, **kw)
        if not closed:
            closed.append(1)
            closed.append(w.act(aid, "dismiss")["kind"])
        return out

    monkeypatch.setattr(reader, signal, read_then_someone_dismisses)
    res = w.act(aid, code)
    assert closed[-1] == "dismissed"
    assert (res["ok"], res["kind"]) == (False, "already")
    assert flat(res["buttons"]) == []


def test_a_second_scan_between_reading_and_claiming_sends_nothing_twice(w, monkeypatch):
    """The gap the barrier test cannot reach: both scans must not hold the same row to send."""
    import threading

    w.seed("bill_wait")
    second = threading.Thread(target=w.scan)

    def cut_in():
        second.start()
        second.join(1.5)  # a locking implementation keeps it waiting; then we go on and it finds nothing to send

    class AtClaim(BeforeSQL):
        def see(self, sql):
            low = " ".join(str(sql).lower().split())
            if not self.fired and low.startswith("update ops_alerts set") and "tried_at=?" in low:
                self.fired = 1
                self.change()

    hook = AtClaim(monkeypatch, "update ops_alerts", cut_in)
    w.scan()
    second.join(20)
    assert hook.fired == 1
    assert not second.is_alive()
    assert len(w.sink.delivered) == 1


@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
def test_the_renter_bot_virtual_owner_is_never_an_alert(w, signal):
    """db/renter.py REAL_BROKER_SQL: brokers with user_id <= 0 are not people to remind."""
    w.seed(signal, w.broker(-902, display_name="Virtual"))
    assert w.scan()["created"] == 0
    assert w.sink.delivered == []
