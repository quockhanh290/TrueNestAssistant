"""OPSACT turn 2, spec 2.4 items 5, 7, 9: remind sends only the sentence the admin saw, in one transaction.

RED on main (reason): account/ops_act.py does not exist.
"""
import pytest

from opsact_r2_harness import BROKER, DAY, HOUR, BeforeSQL, coded, flat

# C18 of docs/design/debtgate-spec-2026-12-01.md (approved 01/12/2026, commit a3b63106). "quá N ngày" counts the days
# past the 7-day grace, so `days` below (days since the deal closed) shows as days - 7.
PAY = "Nhắc phí chưa thanh toán.\n" \
      "{P} còn {count} khoản quá hạn, tổng {amount} (cũ nhất quá {over} ngày). " \
      "Từ lúc này tin mới sẽ được giữ ở nháp cho tới khi thanh toán."
RENEW = "{P} ơi, gói Premium của {p} hết hạn ngày 24/11/2026 ạ.\n{P} gia hạn trước ngày đó để không bị gián đoạn nhé."


def pay(amount="1.234.567 ₫", days=8, p="anh", count=1):
    return PAY.format(P=p.capitalize(), amount=amount, over=days - 7, count=count)


def renew(p="anh"):
    return RENEW.format(P=p.capitalize(), p=p)


def _one_dong_more(w):
    w.deal(BROKER, age=8 * DAY, fee=1)       # a second overdue fee (C18 counts only fees past the 7-day mark)


def _older_debt(w):
    w.sql("UPDATE deals SET closed_at=closed_at-? WHERE broker_id=?", (DAY, BROKER))


def _pronoun(w):
    w.pronoun(BROKER, "chị")


CHANGED = [
    ("fee_overdue", _one_dong_more, pay(), pay(amount="1.234.568 ₫", count=2)),
    ("fee_overdue", _older_debt, pay(), pay(days=9)),
    ("fee_overdue", _pronoun, pay(), pay(p="chị")),
    ("premium_due", _pronoun, renew(), renew(p="chị")),
]


@pytest.mark.parametrize("signal,change,old,new", CHANGED, ids=["1-dong", "1-day", "pronoun-fee", "pronoun-renew"])
def test_a_changed_sentence_is_asked_again_before_it_is_sent(w, signal, change, old, new):
    _, aid, _, _ = w.ready(signal)
    assert old in w.press(aid, "remind")["text"]
    assert w.alert(aid)["confirm_text"] == old
    w.after(50)
    change(w)
    again = w.press(aid, "remind.ok")
    assert again["kind"] == "confirm", again
    assert new in again["text"] and old not in again["text"]
    assert coded(again["buttons"], aid) == [("Xác nhận", "remind.ok"), ("Hủy", "back")]
    row = w.alert(aid)
    assert (row["status"], row["confirm_code"], row["confirm_text"]) == ("open", "remind", new)
    assert row["confirm_until"] == w.t + 60
    assert w.notices() == []
    w.after(60)                         # 110 s after the first question, 60 s after the second
    assert w.press(aid, "remind.ok")["kind"] == "done"
    assert [n["text"] for n in w.notices()] == [new]


@pytest.mark.parametrize("signal,change,old,new", CHANGED, ids=["1-dong", "1-day", "pronoun-fee", "pronoun-renew"])
def test_the_second_question_also_dies_after_60_seconds(w, signal, change, old, new):
    _, aid, _, _ = w.ready(signal)
    w.press(aid, "remind")
    change(w)
    assert w.press(aid, "remind.ok")["kind"] == "confirm"
    w.after(61)
    assert w.press(aid, "remind.ok")["kind"] == "expired"
    assert w.notices() == []


def test_a_day_that_turns_during_the_question_is_asked_again(w):
    w.deal(BROKER, age=9 * DAY - 5)
    row, _, _ = w.raised("fee_overdue")
    assert pay(days=8) in w.press(row["id"], "remind")["text"]
    w.after(10)
    again = w.press(row["id"], "remind.ok")
    assert again["kind"] == "confirm" and pay(days=9) in again["text"]
    assert w.notices() == []


def test_it_asks_as_many_times_as_the_sentence_changes(w):
    _, aid, _, _ = w.ready("fee_overdue")
    w.press(aid, "remind")
    for amount, count in (("1.234.568 ₫", 2), ("1.234.569 ₫", 3)):
        _one_dong_more(w)
        res = w.press(aid, "remind.ok")
        assert res["kind"] == "confirm" and pay(amount=amount, count=count) in res["text"]
        assert w.notices() == []
    assert w.press(aid, "remind.ok")["kind"] == "done"
    assert [n["text"] for n in w.notices()] == [pay(amount="1.234.569 ₫", count=3)]


@pytest.mark.parametrize("signal,sentence", [("fee_overdue", pay()), ("premium_due", renew())])
def test_an_unchanged_sentence_is_sent_at_the_second_tap(w, signal, sentence):
    _, aid, _, _ = w.ready(signal)
    w.press(aid, "remind")
    w.sql("UPDATE brokers SET display_name='Tên khác' WHERE user_id=?", (BROKER,))      # not part of the sentence
    w.after(59)
    assert w.press(aid, "remind.ok")["kind"] == "done"
    assert [n["text"] for n in w.notices()] == [sentence]


# ---------------------------------------------------------------- done + log + outbox: one transaction

FAULTS = {
    "outbox": "BEFORE INSERT ON outbox_notifications",
    "log": "BEFORE INSERT ON ops_action_log WHEN NEW.ok=1",
    "done": "BEFORE UPDATE ON ops_alerts WHEN NEW.status='done'",
}


def state(w, aid):
    return w.alert(aid)["status"] == "done", len(w.notices()), sum(1 for r in w.log() if r["ok"])


def asked(w, signal):
    import db
    _, aid, _, _ = w.ready(signal)
    assert w.act(aid, "remind")["kind"] == "confirm"
    db.pop_unsent_notifications(path=w.path)            # makes sure the outbox table exists
    return aid, state(w, aid)


@pytest.mark.parametrize("broken", list(FAULTS))
@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
def test_if_one_write_fails_none_of_the_three_is_kept(w, signal, broken):
    aid, before = asked(w, signal)
    w.sql(f"CREATE TRIGGER remind_fault {FAULTS[broken]} BEGIN SELECT RAISE(ABORT, 'remind fault'); END")
    res = w.act(aid, "remind.ok")                       # spec 2.4-10: an answer, so the bot can edit the message
    assert (res["ok"], res["kind"]) == (False, "failed")
    assert [c for _, c in flat(res["buttons"])] and all(not c.endswith(("remind.ok", "back"))
                                                       for _, c in flat(res["buttons"])), "the first buttons"
    assert state(w, aid) == before
    assert w.alert(aid)["status"] == "open"
    w.sql("DROP TRIGGER remind_fault")
    assert w.act(aid, "remind.ok")["kind"] == "done", "a rollback leaves the question answerable"
    assert len(w.notices()) == 1


@pytest.mark.parametrize("head", ["insert into outbox_notifications", "insert into ops_action_log"])
@pytest.mark.parametrize("signal", ["premium_due", "fee_overdue"])
def test_nothing_is_visible_to_others_before_all_three_are_written(w, monkeypatch, signal, head):
    aid, before = asked(w, signal)
    seen = []
    hook = BeforeSQL(monkeypatch, head, lambda: seen.append(state(w, aid)))
    assert w.act(aid, "remind.ok")["kind"] == "done"
    assert hook.fired and seen == [before]
    assert state(w, aid) == (True, 1, before[2] + 1)
