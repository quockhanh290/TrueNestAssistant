"""OPSACT turn 3 end to end: what each button really changes for the people behind it, and that the turn 2 money
signals still run next to the new module.

RED on main (reason): account/ops_signals_ai.py and db/ai_budget_overrides.py do not exist.
"""
import pytest

from opsact_r3_harness import (ADMIN, BROKER, BROKER2, BROKER3, DAY, HAIKU, MIDNIGHT, NEXT_DAY, TOK_A, TOK_B,  # noqa: F401
                               coded, need3, outbox_rows, paragraphs, r3, vn)


def ov():
    return need3("db.ai_budget_overrides")


# ---------------------------------------------------------------- S01 / S03: lock AI for one person

def test_s01_locks_the_person_named_on_the_button_and_nobody_else(r3):
    _, aid, _, _ = r3.ready("ai_spend")
    r3.established(BROKER3)
    # a later call by someone else does not change who the button locks
    r3.calls(BROKER3, 5, usd=0.01)
    res = r3.press(aid, "ai_lock")
    assert res["kind"] == "done"
    assert r3.bud.reserve("listing_ai", actor=(BROKER2, "broker")) is None
    assert r3.bud.reserve("listing_ai", actor=(BROKER3, "broker")) is not None
    assert r3.delivered == [] and r3.notices() == []
    assert outbox_rows(r3.path) == []


def test_s03_lock_ends_at_midnight_and_undo_gives_ai_back_once(r3):
    _, aid, _, _ = r3.ready("ai_new_broker")
    r3.press(aid, "ai_lock")
    assert ov().ai_locked(BROKER, now=r3.t, path=r3.path)
    assert r3.press(aid, "ai_unlock")["kind"] == "undone"
    assert not ov().ai_locked(BROKER, now=r3.t, path=r3.path)
    assert r3.press(aid, "ai_unlock")["kind"] == "already"
    r3.press(aid, "ai_lock")                       # done stays done: no second lock from this alert
    assert not ov().ai_locked(BROKER, now=r3.t, path=r3.path)


def test_s03_lock_is_gone_the_next_vietnam_day(r3):
    _, aid, _, _ = r3.ready("ai_new_broker")
    r3.press(aid, "ai_lock")
    r3.at(MIDNIGHT)
    assert r3.bud.reserve("listing_ai", actor=(BROKER, "broker")) is not None


# ---------------------------------------------------------------- S01 / S02: raise today's cap once

def test_cap_up_from_s01_then_s02_has_no_second_raise(r3):
    _, aid, _, _ = r3.ready("ai_spend")
    assert r3.do(aid, "cap_up")["kind"] == "done"
    assert r3.bud.daily_budget_usd() == pytest.approx(7.5)
    r3.spend(7.5 - 3.15)                           # reach the raised cap exactly
    r3.after(300)
    r3.scan()
    rows = r3.alerts("ai_cap")
    assert len(rows) == 1
    text, buttons = r3.sink.delivered[-1]
    assert paragraphs(text)[0].startswith("⛔ AI chạm trần 7.50 USD lúc ")
    assert coded(buttons, rows[0]["id"]) == [("Bỏ qua", "dismiss")]


def test_cap_up_pressed_on_an_old_message_after_a_raise_is_already(r3):
    need3("account.ops_signals_ai")
    r3.seed("ai_spend")                           # 3.15
    r3.spend(5.0 - 3.15)                           # 5.00 = the budget: S01 and S02 both hold
    r3.scan()
    spend_id = r3.alerts("ai_spend")[0]["id"]
    cap_id = r3.alerts("ai_cap")[0]["id"]
    assert r3.do(cap_id, "cap_up")["kind"] == "done"
    # 5.00 is still over 60 % of 7.50 (crossed at 00:30), so S01 still holds; its cap_up must not raise twice
    assert r3.press(spend_id, "cap_up")["kind"] == "confirm"
    res = r3.press(spend_id, "cap_up.ok")
    assert (res["ok"], res["kind"]) == (False, "already")
    assert "cap_up" not in [c for _, c in coded(res["buttons"], spend_id)]
    assert r3.bud.daily_budget_usd() == pytest.approx(7.5)
    assert r3.alert(spend_id)["status"] == "open"
    assert len([a for a in r3.audit() if a["action"] == "cap_up" and a["ok"] == 1]) == 1


def test_the_s01_percentage_uses_the_raised_cap(r3):
    ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    r3.established(BROKER2)
    r3.calls(BROKER2, 3, usd=1.05)                 # 3.15 of 7.50 = 42 %
    r3.scan()
    assert r3.alerts("ai_spend") == []
    r3.calls(BROKER2, 2, usd=0.7)                  # 4.55 of 7.50 = 61 %
    r3.scan()
    assert len(r3.alerts("ai_spend")) == 1
    assert paragraphs(r3.sink.delivered[-1][0])[0] == "🤖 AI đã dùng 4.55/7.50 USD lúc 00:30."


# ---------------------------------------------------------------- S04: translation off for the heaviest link

def test_s04_turns_off_the_heaviest_link_only_and_undo_turns_it_back(r3):
    _, aid, _, _ = r3.ready("ai_share")
    assert r3.press(aid, "share_off")["kind"] == "done"
    assert ov().share_disabled(TOK_A, now=r3.t, path=r3.path)
    assert not ov().share_disabled(TOK_B, now=r3.t, path=r3.path)
    assert r3.press(aid, "share_on")["kind"] == "undone"
    assert not ov().share_disabled(TOK_A, now=r3.t, path=r3.path)


# ---------------------------------------------------------------- S05: account lock and unlock

def test_s05_lock_bans_the_account_with_the_existing_message(r3):
    from db import spam
    _, aid, _, _ = r3.ready("spam_lock")
    assert r3.do(aid, "lock")["kind"] == "done"
    blocked, message = spam.is_muted_or_banned(BROKER, path=r3.path)
    assert blocked and message.startswith("🚫 Tài khoản của")
    r3.after(2 * 3600)                             # the old 1 h mute has ended, the ban stays
    assert spam.is_muted_or_banned(BROKER, path=r3.path)[0] is True
    r3.scan()
    assert len(r3.alerts("spam_lock")) == 1, "the admin's own lock is not a new automatic lock"
    assert r3.press(aid, "unlock")["kind"] == "undone"
    assert spam.is_muted_or_banned(BROKER, path=r3.path) == (False, "")


def test_s05_unlock_lifts_the_mute_and_clears_the_strikes(r3):
    from db import spam
    _, aid, _, _ = r3.ready("spam_lock")
    assert r3.do(aid, "unlock")["kind"] == "done"
    assert spam.is_muted_or_banned(BROKER, path=r3.path) == (False, "")
    assert spam.get_spam_status(BROKER, path=r3.path)["strikes"] == 0
    assert r3.notices() == []


# ---------------------------------------------------------------- turn 2 money signals beside the new module

def test_money_and_ai_alerts_come_out_of_the_same_scan(r3):
    need3("account.ops_signals_ai")
    r3.w.seed("bill_wait")
    r3.seed("ai_cap")
    r3.scan()
    signals = sorted({row["signal"] for row in r3.alerts()})
    assert signals == ["ai_cap", "ai_spend", "bill_wait"]


def test_one_failing_ai_reader_does_not_stop_the_money_signals(r3, monkeypatch):
    mod = need3("account.ops_signals_ai")
    r3.w.seed("bill_wait")
    r3.seed("ai_cap")

    def boom(now, path=None):
        raise RuntimeError("reader down")
    boom.__name__ = "ai_cap"
    monkeypatch.setattr(mod, "READERS", tuple(boom if fn.__name__ == "ai_cap" else fn for fn in mod.READERS))
    r3.scan()
    signals = sorted({row["signal"] for row in r3.alerts()})
    assert "bill_wait" in signals and "ai_spend" in signals and "ai_cap" not in signals
