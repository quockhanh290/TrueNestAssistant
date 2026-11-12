"""SQLITEBLOCK acceptance (round 0, Opus). Spec: .coord/sqliteblock/spec.md.

Behaviour under test: in the bot process (enable_connection_pool(wal=True)),
a commit made on the asyncio loop thread never runs a WAL checkpoint; a
periodic bot job checkpoints off the loop thread (asyncio.to_thread); the
-wal file stays bounded. Everything that switches the pool on runs in a child
process (sb_driver.py) with a fresh DB in tmp_path and cwd=tmp_path.

Red on main 495656c = what SQLITEBLOCK must make true.
Guards (green on main) must stay green.
Gate (opt-in, SQLB_GATE=1): timing under a disk hog, measure_ckpt.py.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
DRIVER = HERE / "sb_driver.py"
MEASURE = ROOT / ".coord" / "sqliteblock" / "measure_ckpt.py"
MiB = 1 << 20
WAL_CAP = 64 * MiB          # spec 2.3: journal_size_limit
CYCLE_CAP = 16 * MiB        # spec 2.4: one ~1,500-page cycle is ~6 MB; reuse keeps it there


def run_driver(tmp_path, mode):
    db = tmp_path / f"sqlb_{mode}.db"
    assert db.name.lower() != "broker_bot.db"
    env = dict(os.environ)
    env.pop("PYTEST_CURRENT_TEST", None)
    env["BOT_DB_PATH"] = str(db)
    proc = subprocess.run([sys.executable, str(DRIVER), str(db), mode],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300, env=env, cwd=str(tmp_path))
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("SBJSON ")]
    assert lines, f"driver failed rc={proc.returncode}\n{proc.stderr[-3000:]}"
    return json.loads(lines[-1][len("SBJSON "):])


@pytest.fixture(scope="module")
def tmp_mod(tmp_path_factory):
    return tmp_path_factory.mktemp("sqliteblock")


@pytest.fixture(scope="module")
def inline_run(tmp_mod):
    return run_driver(tmp_mod, "inline")


@pytest.fixture(scope="module")
def job_run(tmp_mod):
    return run_driver(tmp_mod, "job")


# ---------- 1. commits on the loop thread never checkpoint ----------
def test_inline_control_wal_really_passed_1000_pages(inline_run):
    """Control: the load is big enough that SQLite's default auto-checkpoint
    (1,000 pages) would fire at least twice."""
    assert inline_run["loop_commits"] >= 25, inline_run
    # either the WAL grew past 2,000 pages (no inline checkpoint), or it was
    # checkpointed inline (main DB changed) - one of the two must show the load
    assert inline_run["wal_bytes_end"] > 2000 * 4096 or inline_run["main_db_changed"], inline_run


def test_commit_on_loop_thread_never_writes_main_db(inline_run):
    """Spec 2.1: with the bot's pool settings, ~2,500 pages committed on the
    loop thread leave the main DB file byte-identical (only a checkpoint
    writes it). Main today: auto-checkpoint runs inside those commits."""
    assert inline_run["main_db_changed"] is False, inline_run


# ---------- 2. the bot has a periodic checkpoint job, off the loop ----------
def test_bot_registers_periodic_wal_checkpoint(job_run):
    """Spec 2.2: bot.register_jobs adds a repeating job named/called *checkpoint*,
    interval <= 60 s."""
    assert job_run["job_found"] is True, job_run
    assert job_run["interval_s"] is not None and 0 < job_run["interval_s"] <= 60, job_run


def test_checkpoint_job_runs_off_the_loop_thread(job_run):
    """Spec 2.2: awaiting the job issues PRAGMA wal_checkpoint, and every one of
    those statements runs on a thread other than the loop's."""
    assert job_run["ckpt_off_loop_thread"] >= 1, job_run
    assert job_run["ckpt_on_loop_thread"] == 0, job_run


def test_checkpoint_job_uses_only_passive_mode(job_run):
    """Spec 2.2: below the 64 MiB cap the job uses PASSIVE only. FULL/RESTART/
    TRUNCATE take the writer lock and make loop writers wait in the busy handler
    (the stall this round removes); spec 2.3 allows TRUNCATE only above the cap.
    This run's WAL is ~6 MB."""
    stmts = job_run.get("ckpt_stmts") or []
    assert stmts, job_run
    bad = [s for s in stmts if any(m in s.upper() for m in ("FULL", "RESTART", "TRUNCATE"))]
    assert not bad, bad


def test_checkpoint_job_drains_wal_into_main_db(job_run):
    """Spec 2.2: after the job the main DB holds the pages (file changed) and the
    next write restarts the WAL from the top (new salt)."""
    assert job_run["main_db_changed_by_job"] is True, job_run
    assert job_run["wal_restarted_after_job"] is True, job_run


# ---------- 3. guards: the -wal file stays bounded (green on main) ----------
def test_guard_wal_reused_across_cycles(tmp_mod):
    """Spec 2.4 guard: 5 cycles of ~1,500 pages with the job between cycles keep
    the -wal file under 16 MiB (it is reused, not appended to forever).
    Main: auto-checkpoint keeps it ~4-6 MB. A fix that only turns auto-checkpoint
    off without a working job grows it to ~30 MB and fails here."""
    out = run_driver(tmp_mod, "cycles")
    assert out["wal_bytes_max"] <= CYCLE_CAP, out


def test_guard_wal_file_shrinks_after_burst(tmp_mod):
    """Spec 2.3 guard: after a ~80 MB burst, the job and two small writes, the
    -wal file is at most 64 MiB (cap: TRUNCATE fallback / journal_size_limit).
    Measured 12/11: PASSIVE alone never restarted the WAL under steady writes
    (63 MB in 40 s at 62 calls/s, 607 MB at 580 calls/s)."""
    out = run_driver(tmp_mod, "burst")
    assert out["wal_bytes_end"] <= WAL_CAP, out


# ---------- 4. timing gate (opt-in, slow, machine-dependent) ----------
@pytest.mark.skipif(os.environ.get("SQLB_GATE") != "1",
                    reason="timing gate: set SQLB_GATE=1 (runs ~60 s with a disk hog)")
def test_gate_loop_calls_stay_fast_under_disk_hog(tmp_path):
    """Spec 4: 20 writers on the loop (~60 calls/s, the concur_load rate) for 40 s
    while 2 processes write+fsync 16 MB chunks on the same drive (tmp = C:), with
    the product's own checkpoint (db.core.checkpoint_wal every 5 s via
    asyncio.to_thread).
    Main measured 12/11 (spec 1, run C_lo_base2): 15 loop-thread calls > 100 ms,
    14 of them checkpoints. Pass: <= 5 calls > 100 ms (noise floor without any
    checkpoint was 1-4), none > 1,000 ms, -wal <= 80 MiB (64 MiB cap + one 5 s
    period of growth)."""
    res = tmp_path / "gate.json"
    proc = subprocess.run([sys.executable, str(MEASURE), "--dir", str(tmp_path / "m"),
                           "--seconds", "40", "--writers", "20", "--stress", "2",
                           "--pause", "0.2,0.45", "--product-job", "5", "--out", str(res)],
                          capture_output=True, text=True, timeout=400, cwd=str(tmp_path))
    assert res.exists(), proc.stderr[-3000:]
    d = json.loads(res.read_text(encoding="utf-8"))
    slow = d["call_ms_non_ckpt"]["over100"] + d["ckpt_calls"]["over100"]
    worst = max(d["call_ms_non_ckpt"]["max"] or 0, d["ckpt_calls"]["max"] or 0)
    assert d["product_job_runs"] >= 5, d
    assert slow <= 5 and worst <= 1000, d
    assert d["wal_bytes_max"] <= 80 * MiB, d
