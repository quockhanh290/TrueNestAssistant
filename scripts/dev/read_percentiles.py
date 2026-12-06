"""READMETER 06/12: per-account hourly read counts from a DB (opened read-only). Usage: read_percentiles.py [db_path]

Only hours with at least one read are counted. Percentile = nearest rank (p50 of 1..100 is 50).
"""
import math
import sqlite3
import sys


def pct(sorted_vals, p):
    if not sorted_vals:
        return 0
    return sorted_vals[max(1, math.ceil(p / 100 * len(sorted_vals))) - 1]


def summarize(path):
    conn = sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)
    try:
        rows = conn.execute("SELECT broker_id, n FROM read_counts WHERE n >= 1").fetchall()
    finally:
        conn.close()
    vals = sorted(r[1] for r in rows)
    return {"accounts": len({r[0] for r in rows}), "account_hours": len(vals), "p50": pct(vals, 50),
            "p95": pct(vals, 95), "p99": pct(vals, 99), "max": vals[-1] if vals else 0}


def main(argv):
    path = argv[1] if len(argv) > 1 else "broker_bot.db"
    s = summarize(path)
    print("so tai khoan: %(accounts)d | so gio-tai khoan: %(account_hours)d" % s)
    print("luot doc moi tai khoan moi gio: p50=%(p50)d p95=%(p95)d p99=%(p99)d max=%(max)d" % s)


if __name__ == "__main__":
    main(sys.argv)
