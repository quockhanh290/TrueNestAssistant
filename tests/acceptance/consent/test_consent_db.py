"""CONSENTGATE group 1: db.consent (spec sections 1 and 2).

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

All red today: db.consent does not exist (the harness turns the ImportError into an assertion).
"""
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import (  # noqa: E402
    ADMIN, DAY, HOUR, L, NEWB, T, accept, consent, count, flag_off, flag_on, mark_rows, need_fn, new_broker,
    old_broker, prod, rule_on, rw, state, versions, vn_ts,
)


def _consent_rows(rw, uid):
    try:
        return rw.q("SELECT * FROM broker_consent WHERE broker_id=? ORDER BY rowid", uid)
    except sqlite3.OperationalError:
        return []


def test_constants_are_the_spec_versions_and_the_fee_version_is_not_raised():
    """Spec 1: TOS/PRIVACY 2026-12-06 (CONSENTCOPY 06/12 raised them from 2026-12-04: checkbox wording changed), mark name consent_rule, 7 days; db.broker_terms.CURRENT_VERSION stays
    2026-12-01 (raising it would stop every broker who agreed to the 01/12 fee terms, even with the flag off)."""
    mod = consent()
    assert (mod.TOS_VERSION, mod.PRIVACY_VERSION) == ("2026-12-10", "2026-12-07")   # TERMS8 09/12: TOS raised with the Điều 8 copy in tos.*.md; privacy unchanged
    assert mod.RULE_MARK == "consent_rule" and mod.GRACE_DAYS == 7
    # FEETEXT 06/12: raised on purpose with the approved fee text (article 6: a changed text is a new version).
    assert prod("db.broker_terms").CURRENT_VERSION == "2026-12-10"   # TERMS8 09/12: Điều 8, every broker agrees again


def test_flag_off_state_is_off_and_no_mark_is_set(rw):
    rw.named_broker(L)
    flag_off(rw)
    mod = consent()
    assert need_fn(mod, "enabled")() is False
    assert need_fn(mod, "rule_since")() is None
    assert state(L) == "off"
    assert mark_rows(rw) == [], "reading with the flag off must not set the rule mark"


def test_flag_on_sets_the_mark_once(rw):
    flag_on(rw)
    mod = consent()
    assert need_fn(mod, "enabled")() is True
    first = mod.rule_since()
    assert abs(first - rw.clock.t) < 5
    rw.clock.advance(3 * DAY)
    assert mod.rule_since() == first
    assert len(mark_rows(rw)) == 1


def test_a_broker_created_after_the_mark_must_agree(rw):
    new_broker(rw)
    assert state(NEWB) == "required"


def test_a_broker_created_at_the_mark_itself_is_new(rw):
    """brokers.created_at < rule_since is old; equal is new."""
    rule_on(rw)
    rw.named_broker(T)
    assert state(T) == "required"


def test_an_old_broker_has_seven_days_of_grace_then_must_agree(rw):
    since = old_broker(rw, L)
    assert state(L) == "grace"
    until = need_fn(consent(), "grace_until")(L)
    assert abs(until - (since + 7 * DAY)) < 2
    rw.clock.t = since + 7 * DAY - 1
    assert state(L) == "grace"
    rw.clock.t = since + 7 * DAY
    assert state(L) == "required"


def test_the_admin_is_always_ok(rw):
    rule_on(rw)
    rw.clock.advance(HOUR)
    rw.named_broker(ADMIN, name="Admin")
    assert state(ADMIN) == "ok"


def test_accepting_both_current_versions_makes_the_state_ok(rw):
    new_broker(rw)
    accept(NEWB)
    assert state(NEWB) == "ok"
    rows = _consent_rows(rw, NEWB)
    tos, privacy = versions()
    assert sorted((r["doc"], r["version"], r["channel"]) for r in rows) == [
        ("privacy", privacy, "miniapp"), ("tos", tos, "miniapp")]
    assert all(abs(float(r["accepted_at"]) - rw.clock.t) < 5 for r in rows)


@pytest.mark.parametrize("which", ["tos", "privacy"])
def test_one_wrong_version_raises_and_writes_nothing(rw, which):
    new_broker(rw)
    kw = {which: "2026-11-01"}
    with pytest.raises(ValueError):
        accept(NEWB, **kw)
    assert _consent_rows(rw, NEWB) == []
    assert count(rw, "broker_terms_acceptance", "broker_id=?", NEWB) == 0
    assert state(NEWB) == "required"


def test_accepting_twice_adds_no_row(rw):
    new_broker(rw)
    accept(NEWB)
    rw.clock.advance(HOUR)
    accept(NEWB)
    assert len(_consent_rows(rw, NEWB)) == 2
    assert count(rw, "broker_terms_acceptance", "broker_id=?", NEWB) == 1


def test_broker_consent_is_append_only(rw):
    new_broker(rw)
    accept(NEWB)
    with closing(sqlite3.connect(rw.path)) as conn:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE broker_consent SET version='x' WHERE broker_id=?", (NEWB,))
            conn.commit()
    with closing(sqlite3.connect(rw.path)) as conn:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("DELETE FROM broker_consent WHERE broker_id=?", (NEWB,))
            conn.commit()
    assert len(_consent_rows(rw, NEWB)) == 2


def test_accept_also_records_the_fee_terms_once(rw):
    """Agreeing to the TOS also agrees to the 7 fee articles inside it: one broker_terms_acceptance row of
    CURRENT_VERSION when there is none; none added when the broker had agreed to the fee terms before."""
    bt = prod("db.broker_terms")
    new_broker(rw)
    accept(NEWB)
    rows = rw.q("SELECT terms_version FROM broker_terms_acceptance WHERE broker_id=?", NEWB)
    assert [r["terms_version"] for r in rows] == [bt.CURRENT_VERSION]
    rw.named_broker(T)
    bt.accept(T, bt.CURRENT_VERSION)
    accept(T)
    assert count(rw, "broker_terms_acceptance", "broker_id=?", T) == 1


def test_a_database_without_the_table_means_not_agreed(rw):
    new_broker(rw)
    assert not rw.q("SELECT 1 FROM sqlite_master WHERE name='broker_consent'") or _consent_rows(rw, NEWB) == []
    assert state(NEWB) == "required"


def test_nudge_tg_once_a_minute(rw):
    due = need_fn(consent(), "nudge_due")
    rw.named_broker(L)
    t = rw.clock.t
    assert due(L, "tg", now=t) is True
    assert due(L, "tg", now=t + 30) is False
    assert due(L, "tg", now=t + 59) is False
    assert due(L, "tg", now=t + 61) is True
    assert due(T, "tg", now=t + 61) is True, "the minute is per broker"


@pytest.mark.parametrize("channel", ["zalo", "whatsapp", "grace"])
def test_nudge_bridge_and_grace_once_a_vietnam_day(rw, channel):
    """Once per calendar day in Vietnam time: 23:30 then 00:30 the next VN day (still the same UTC day) is due again."""
    due = need_fn(consent(), "nudge_due")
    rw.named_broker(L)
    assert due(L, channel, now=vn_ts(0, 8)) is True
    assert due(L, channel, now=vn_ts(0, 23, 30)) is False
    assert due(L, channel, now=vn_ts(1, 0, 30)) is True
    assert due(L, channel, now=vn_ts(1, 22)) is False


def test_nudge_channels_are_counted_apart(rw):
    due = need_fn(consent(), "nudge_due")
    rw.named_broker(L)
    t = vn_ts(0, 9)
    assert due(L, "zalo", now=t) is True
    assert due(L, "whatsapp", now=t) is True
    assert due(L, "grace", now=t) is True
    assert due(L, "tg", now=t) is True
