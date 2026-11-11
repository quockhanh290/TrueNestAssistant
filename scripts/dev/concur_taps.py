"""Pure per-tap statistics for scripts/dev/concur_load.py (S2CFAST 11/11).

No bot, db or telegram import and nothing runs at import time, so the
functions are testable on their own (tests/acceptance/s2cfast/test_s2cfast_tapstats.py).
"""


def pct(xs, p):
    """Nearest-rank percentile, rounded to 3 places; None for no data."""
    if not xs:
        return None
    xs = sorted(xs)
    i = min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))
    return round(xs[i], 3)


def pair_taps(tap_times, screen_times):
    """Latency of each tap: first screen change not yet used by an earlier tap
    and not earlier than the tap. A tap with no such screen is None (lost)."""
    screens = sorted(screen_times)
    used = [False] * len(screens)
    out = []
    for t in tap_times:
        latency = None
        for i, s in enumerate(screens):
            if not used[i] and s >= t:
                used[i] = True
                latency = s - t
                break
        out.append(latency)
    return out


def tap_summary(latencies, limit=2.0):
    """n, lost, p50, p95, max over the found latencies; PASS needs data, no loss,
    and p95 <= limit (inclusive)."""
    found = [x for x in latencies if x is not None]
    lost = len(latencies) - len(found)
    p95 = pct(found, 95)
    return {"n": len(latencies), "lost": lost, "p50": pct(found, 50), "p95": p95,
            "max": round(max(found), 3) if found else None, "limit": limit,
            "PASS": bool(found) and lost == 0 and p95 <= limit}


def net_chain(t_done, pauses):
    """Chain time minus the pauses the script itself waited."""
    if t_done is None:
        return None
    return t_done - sum(pauses)
