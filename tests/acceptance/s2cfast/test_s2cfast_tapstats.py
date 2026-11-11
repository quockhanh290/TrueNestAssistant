"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST round 0, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md section 4.

The new per-tap numbers of scripts/dev/concur_load.py come from pure functions
in scripts/dev/concur_taps.py (importable without argparse, bot or db):
  pct(xs, p)                      same nearest-rank rule as concur_load.pct
  pair_taps(tap_times, screen_times) -> [latency or None] per tap (FIFO)
  tap_summary(latencies, limit=2.0) -> {n, lost, p50, p95, max, limit, PASS}
  net_chain(t_done, pauses)       -> t_done - sum(pauses), or None
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MOD = ROOT / "scripts" / "dev" / "concur_taps.py"


@pytest.fixture(scope="module")
def ct():
    if not MOD.exists():
        return None

    spec = importlib.util.spec_from_file_location("concur_taps_s2cfast", MOD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _r(xs):
    return [None if x is None else round(x, 3) for x in xs]


def test_each_tap_pairs_with_the_next_screen_change(ct):
    assert _r(ct.pair_taps([0.0, 1.0, 2.0], [0.3, 1.5, 2.2])) == [0.3, 0.5, 0.2]


def test_screen_changes_before_the_tap_are_not_counted(ct):
    assert _r(ct.pair_taps([1.0], [0.5, 1.4])) == [0.4]


def test_a_tap_with_no_screen_change_is_lost(ct):
    assert _r(ct.pair_taps([0.0, 1.0], [0.3])) == [0.3, None]


def test_first_in_first_out_when_a_screen_comes_after_the_next_tap(ct):
    # the 1st tap's screen arrives after the 2nd tap was sent: per-person order
    # means the 1st screen belongs to the 1st tap, the 2nd to the 2nd.
    assert _r(ct.pair_taps([0.0, 0.4], [1.0, 1.1])) == [1.0, 0.7]


def test_gate_uses_p95_not_max(ct):
    ok = ct.tap_summary([0.5] * 19 + [3.0], limit=2.0)
    assert ok["PASS"] is True and ok["max"] == 3.0 and ok["p95"] == 0.5, ok
    bad = ct.tap_summary([0.5] * 18 + [3.0, 3.0], limit=2.0)
    assert bad["PASS"] is False and bad["p95"] == 3.0, bad


def test_gate_fails_on_a_lost_tap_or_no_data(ct):
    lost = ct.tap_summary([0.2, None, 0.3], limit=2.0)
    assert lost["lost"] == 1 and lost["n"] == 3 and lost["PASS"] is False, lost
    assert ct.tap_summary([], limit=2.0)["PASS"] is False


def test_gate_limit_is_inclusive_and_default_two_seconds(ct):
    s = ct.tap_summary([2.0, 1.0])
    assert s["limit"] == 2.0 and s["PASS"] is True, s
    assert ct.tap_summary([2.001, 2.001])["PASS"] is False


def test_pct_matches_the_load_script_rule(ct):
    xs = [5.0, 1.0, 3.0, 2.0, 4.0]
    assert ct.pct(xs, 50) == 3.0 and ct.pct(xs, 100) == 5.0 and ct.pct([], 95) is None
    assert ct.pct([1.0, 2.0], 95) == 2.0       # round(0.95 * 1) = 1


def test_chain_minus_script_pauses(ct):
    assert round(ct.net_chain(10.7, [0.4, 0.4, 0.4, 0.4]), 3) == 9.1
    assert ct.net_chain(None, [0.4]) is None
    assert round(ct.net_chain(3.0, []), 3) == 3.0
