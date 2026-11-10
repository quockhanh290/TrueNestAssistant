"""CONCFIX acceptance (round 0, Opus). Spec: .coord/concfix/spec.md.

Every bot-path test runs the real app (bot.main(), PerUserUpdateProcessor,
real handlers, real SQLite) in a child process: cf_driver.py.  Only the
Telegram network is fake.  "Slow DB" = every SQL statement of one person
sleeps (sync, on whatever thread runs it), set in the sqlite3 connection
factory under all db/*.py functions.

strict xfail = what CONCFIX must make true (PRAGMA, pool leak).
strict xfail "future-a" = only true if DB work leaves the event loop thread
(direction (a), NOT chosen this round, see spec section 3); kept as the
measuring stick and so nobody claims it by accident.
Controls (green now) must stay green; each has a mutation that turns it red.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
DRIVER = HERE / "cf_driver.py"
A, B = 41001, 41002


def run_driver(tmp_path, name, spec):
    db = tmp_path / f"{name}.db"
    assert db.name.lower() != "broker_bot.db"
    env = dict(os.environ)
    env.pop("PYTEST_CURRENT_TEST", None)
    proc = subprocess.run([sys.executable, str(DRIVER), str(db), json.dumps(spec)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120, env=env)
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("CFJSON ")]
    assert lines, f"driver failed rc={proc.returncode}\n{proc.stderr[-3000:]}"
    out = json.loads(lines[-1][len("CFJSON "):])
    out["updates"] = {int(k): v for k, v in out["updates"].items()}
    return out


@pytest.fixture(scope="module")
def tmp_mod(tmp_path_factory):
    return tmp_path_factory.mktemp("concfix")


# ---------- slow DB for person A (one run, two checks) ----------
@pytest.fixture(scope="module")
def slow_run(tmp_mod):
    return run_driver(tmp_mod, "slow", {
        "updates": [[A, "text", "/start"], [B, "cb", "menu:listings"]],
        "slow_uid": A, "slow_ms": 100})


def test_slow_run_is_really_slow(slow_run):
    """Control: the fake slowness bites (A's /start alone takes > 1 s)."""
    a = slow_run["updates"][1]
    assert a["end"] - a["start"] > 1.0, a


@pytest.mark.xfail(strict=True, reason="future-a: DB work still runs on the loop thread")
def test_loop_heartbeat_not_stalled_by_slow_db(slow_run):
    """A 5 ms heartbeat task must never miss by more than 50 ms."""
    assert slow_run["max_gap_ms"] <= 50, slow_run["max_gap_ms"]


@pytest.mark.xfail(strict=True, reason="future-a: B waits while A's DB calls block the loop")
def test_other_person_not_held_by_slow_db(slow_run):
    """B (fast DB, one menu tap = 2 fake API calls of 30 ms) done within 0.5 s of arriving."""
    b = slow_run["updates"][2]
    assert b["end"] - b["in"] <= 0.5, b


# ---------- one person's updates stay in order (control) ----------
ORDER_SPEC = {"updates": [[A, "text", "/start"], [A, "cb", "menu:listings"],
                          [A, "cb", "menu:listings"], [A, "text", "/start"],
                          [B, "cb", "menu:listings"]]}


def order_violations(out, uid):
    mine = sorted((i, r) for i, r in out["updates"].items() if r["uid"] == uid)
    bad = 0
    for (i1, r1), (i2, r2) in zip(mine, mine[1:]):
        if not (r1["end"] <= r2["start"]):
            bad += 1
    return bad


@pytest.fixture(scope="module")
def order_run(tmp_mod):
    return run_driver(tmp_mod, "order", ORDER_SPEC)


def test_one_person_in_order(order_run):
    assert all("end" in r for r in order_run["updates"].values())
    assert order_violations(order_run, A) == 0, order_run["updates"]


def test_one_person_in_order_mutation_goes_red(tmp_mod):
    """Mutation: per-person lock removed -> the ordering check must catch it."""
    out = run_driver(tmp_mod, "order_mut", dict(ORDER_SPEC, mut="nolock"))
    assert order_violations(out, A) > 0, "ordering check is blind"


# ---------- PRAGMA (direction b) ----------
@pytest.mark.xfail(strict=True, reason="CONCFIX: bot DB not in WAL yet")
def test_bot_db_runs_wal(order_run):
    assert order_run["journal_mode"] == "wal", order_run["journal_mode"]


@pytest.mark.xfail(strict=True, reason="CONCFIX: pooled bot connection still synchronous=FULL")
def test_bot_pooled_connection_synchronous_normal(order_run):
    assert order_run["synchronous"] == 1, order_run["synchronous"]


def test_no_locked_errors_and_nothing_lost(order_run):
    """Control: every update finished, no 'database is locked'."""
    assert all("end" in r for r in order_run["updates"].values())
    assert not [e for e in order_run["errors"] if "locked" in e.lower()], order_run["errors"]


# ---------- pool leak: transaction mode must not leak between borrowers ----------
def _pool_leak_check(tmp_path, reset_fn=None):
    from db import core, match
    path = str(tmp_path / "pool.db")
    core.init_db(path)
    core.enable_connection_pool(True)
    try:
        with match._immediate(path) as conn:
            conn.execute("SELECT 1")
        lease = core.connect(path)
        try:
            if reset_fn:
                reset_fn(lease)
            return lease.isolation_level
        finally:
            lease.close()
    finally:
        core.enable_connection_pool(False)


@pytest.mark.xfail(strict=True, reason="CONCFIX: _release does not reset isolation_level")
def test_pooled_connection_keeps_default_transaction_mode(tmp_path):
    """db/match._immediate sets isolation_level=None; the next borrower of the
    pooled connection must get the default ('') back, else its
    'execute A; execute B; commit' silently becomes autocommit per statement."""
    assert _pool_leak_check(tmp_path) == ""


def test_pool_leak_check_sees_a_reset(tmp_path):
    """Control for the check itself: with a manual reset it reads ''."""
    assert _pool_leak_check(tmp_path, lambda c: setattr(c, "isolation_level", "")) == ""


def test_nothing_lost_mutation_goes_red(tmp_mod):
    """Mutation: B's update swallowed by the processor -> 'every update finished' fails."""
    out = run_driver(tmp_mod, "drop_mut", dict(ORDER_SPEC, mut="drop"))
    assert not all("end" in r for r in out["updates"].values()), "nothing-lost check is blind"


def test_slow_db_fake_mutation_goes_red(tmp_mod):
    """Mutation: slow_ms=0 -> the 'really slow' control must fail (> 1 s not reached)."""
    out = run_driver(tmp_mod, "noslow", {"updates": [[A, "text", "/start"]],
                                         "slow_uid": A, "slow_ms": 0})
    a = out["updates"][1]
    assert not (a["end"] - a["start"] > 1.0), a
