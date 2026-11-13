"""CB2b G1 and G2: the scan of 500 brokers must leave the event loop free (closing round only).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these tests; change product code only.
Spec 10: G1 time on the event loop under 2 s in total (baseline 6.5 s blocked), wall time reported;
G2 longest stall under 0.5 s while a fake command handler keeps being answered.
G1 adds up every callback the loop runs (measure_busy), so short slices count. G1 alone is a weak gate:
ranking 500 brokers on the loop measured 1.83 s here, under its 2 s. The assert that ranking ran off the
loop thread and G2 are what catch a scan left on the loop.
Run only this file, one process, nothing else running: timing tests. No Telegram, no network.
CB2B_PERF_N shrinks the seed for a harness check; the thresholds apply at 500 only.
"""
import asyncio
import os
import pathlib
import sys
import threading
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cb2b_harness import (  # noqa: E402,F401
    RENTER_TG, World, make_ctx, measure_busy, measure_loop, need, seed_bulk,
)

N = int(os.environ.get("CB2B_PERF_N", "500"))
FIELDS = {"budget_max": 15_000_000, "accepted_bedrooms": [2], "areas": ["Hải Châu"]}
_result = {}


@pytest.fixture(scope="module")
def pw(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    world = World(mp, str(tmp_path_factory.mktemp("cb2bperf") / "perf.db"))
    started = time.perf_counter()
    world.uids = seed_bulk(world, N)
    print(f"\nseed n={N} listings={N * 20} setup={time.perf_counter() - started:.1f}s")
    yield world
    mp.undo()


def _scan_busy(pw, mp):
    """G1: one real tick with no heartbeat, so only the tick's own callbacks are timed."""
    from db import matching
    if "busy" not in _result:
        tick = need("renter.feat_renter_dispatch", "dispatch_tick")
        rid = pw.queue_renter(FIELDS, tg=RENTER_TG + 900)
        ctx = make_ctx(pw.bot())
        real, threads, loop_thread = matching.responder_candidates, [], []

        def spy(*a, **k):
            threads.append(threading.get_ident())
            return real(*a, **k)
        mp.setattr(matching, "responder_candidates", spy)

        async def work():
            loop_thread.append(threading.get_ident())
            await tick(ctx)
        _result.update(measure_busy(work))
        mp.setattr(matching, "responder_candidates", real)
        _result["ranked_on_loop"] = sum(1 for t in threads if t in loop_thread)
        _result["ranked"] = len(threads)
        _result["queued"] = len(pw.queued_brokers(pw.mr_of(rid)))
        print(f"\nG1 n={N}: {_result}")
    return _result


def _scan_stall(pw):
    """G2: a second request scanned with the heartbeat running."""
    if "stall" not in _result:
        tick = need("renter.feat_renter_dispatch", "dispatch_tick")
        rid = pw.queue_renter(FIELDS, tg=RENTER_TG + 901)
        ctx = make_ctx(pw.bot())
        _result.update(measure_loop(lambda: tick(ctx)))
        print(f"\nG2 n={N}: {_result}")
    return _result


def test_pin_seed_follows_the_bench_recipe(pw):
    rows = pw.q("SELECT COUNT(*) c, COUNT(DISTINCT broker_id) b FROM tg_listings")[0]
    assert (rows["c"], rows["b"]) == (N * 20, N)
    assert rows["c"] and len(pw.uids) == N


def test_pin_probe_sees_a_loop_blocked_by_the_old_ranking_loop(pw):
    """Baseline and proof the probe can fail: the ranking run ON the loop is one long stall."""
    from db import matching
    client = {"accepted_bedrooms": [2], "accepted_areas": ["Hải Châu"], "budget_max": 15_000_000,
              "district": "Hải Châu", "bedrooms": 2}

    async def on_the_loop():
        await asyncio.sleep(0.05)              # let the heartbeat run a few times first
        hits = sum(1 for uid in pw.uids if matching.responder_candidates(uid, client)["items"])
        assert 0 < hits < N
        await asyncio.sleep(0.05)
    res = measure_loop(on_the_loop)
    busy = measure_busy(on_the_loop)
    print(f"\nbaseline ranking on the loop n={N}: {res} {busy}")
    assert res["stall"] > 0.5 * (res["wall"] - 0.1), res
    assert busy["busy"] > 0.5 * (busy["wall"] - 0.1), busy


def test_pin_probe_stays_quiet_when_the_work_is_in_a_thread(pw):
    """The same work in a worker thread: proves a threaded scan can pass the gate on this machine."""
    from db import matching
    client = {"accepted_bedrooms": [2], "accepted_areas": ["Hải Châu"], "budget_max": 15_000_000,
              "district": "Hải Châu", "bedrooms": 2}

    def ranks():
        return sum(1 for uid in pw.uids if matching.responder_candidates(uid, client)["items"])

    async def in_a_thread():
        await asyncio.to_thread(ranks)
    res = measure_loop(in_a_thread)
    busy = measure_busy(in_a_thread)
    print(f"\nbaseline ranking in a thread n={N}: {res} {busy}")
    assert res["answered"] > 0
    assert busy["busy"] < 0.5 * busy["wall"], busy


def test_g1_the_scan_spends_under_two_seconds_on_the_event_loop(pw, monkeypatch):
    res = _scan_busy(pw, monkeypatch)
    assert res["queued"] > 0, res
    assert res["busy"] < 2.0, res


def test_g1_the_ranking_runs_off_the_event_loop_thread(pw, monkeypatch):
    res = _scan_busy(pw, monkeypatch)
    assert res["ranked"] > 0, "ranking must go through matching.responder_candidates"
    assert res["ranked_on_loop"] == 0, res


def test_g2_a_command_is_answered_with_no_stall_of_half_a_second(pw):
    res = _scan_stall(pw)
    assert res["stall"] < 0.5, res
    assert res["answered"] > 0, res
