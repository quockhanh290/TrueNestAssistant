"""DEMANDHOOK A-5: trial gates A1-A7 per broker, read-only.

Usage: python scripts/ops/demandhook_gates.py --db <path to the staging database>
Opens the database with ``mode=ro`` only.  Prints internal broker ids and numbers, never names or phones.

Gate meaning (docs/research/broker-onboarding-2026-11-29.md, 4A):
  A1  broker row exists (the broker pressed Start); also prints the saved area code
  A2  hours from the broker's created_at to its 5th listing in stock (not draft, not deleted)
  A3  share of the broker's text/photo intake events that came through a group (synthetic message id)
  A4  share of confirm-card saves (cfm:save) that had at most 1 question answer (cfm:area*/edit/add_hl)
      since the broker's previous save
  A5  calendar days (Vietnam time) of the 7 days before ``now`` with at least one new listing (not draft)
  A6  None: asked in words, not in the database
  A7  True when the broker turned the morning digest off (brokers.notify_digest = 0)
"""
import argparse
import datetime as dt
import sqlite3
import sys
from contextlib import closing
from urllib.parse import quote

VN = dt.timezone(dt.timedelta(hours=7))
GROUP_MID_BASE = 2 ** 52          # core.group_intake.GROUP_MID_BASE (real Telegram ids are < 2**31)
QUESTION_PREFIXES = ("cfm:area", "cfm:edit:", "cfm:add_hl", "cfm:hl_done")
SAVE_PREFIX = "cfm:save:"


def _open_ro(db_path):
    uri = "file:" + quote(str(db_path).replace("\\", "/"), safe="/:") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _epoch(now):
    if now is None:
        return dt.datetime.now(VN).timestamp()
    if now.tzinfo is None:
        now = now.replace(tzinfo=VN)
    return now.timestamp()


def _has(conn, table, column=None):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)]
    return bool(cols) if column is None else column in cols


def _stock_times(conn, uid):
    return [r[0] for r in conn.execute(
        "SELECT created_at FROM tg_listings WHERE broker_id = ? AND status NOT IN ('draft', 'deleted')"
        " ORDER BY created_at", (uid,))]


def _group_share(conn, uid):
    if not _has(conn, "intake_events"):
        return None
    total = group = 0
    for (mid,) in conn.execute(
            "SELECT message_id FROM intake_events WHERE broker_id = ? AND kind IN ('text', 'photo')", (uid,)):
        total += 1
        group += int(mid is not None and mid >= GROUP_MID_BASE)
    return group / total if total else None


def _quiet_save_share(conn, uid):
    if not _has(conn, "intake_events"):
        return None
    saves = quiet = asked = 0
    for (data,) in conn.execute(
            "SELECT callback_data FROM intake_events WHERE broker_id = ? AND kind = 'callback'"
            " ORDER BY received_at, id", (uid,)):
        data = data or ""
        if data.startswith(SAVE_PREFIX):
            saves += 1
            quiet += int(asked <= 1)
            asked = 0
        elif data.startswith(QUESTION_PREFIXES):
            asked += 1
    return quiet / saves if saves else None


def compute_gates(db_path, now=None):
    """{broker_id: {"A1": ..., ..., "A7": ...}} for every broker row."""
    now_ts = _epoch(now)
    window_start = now_ts - 7 * 86400
    out = {}
    with closing(_open_ro(db_path)) as conn:
        digest_col = _has(conn, "brokers", "notify_digest")
        area_col = _has(conn, "brokers", "area_code")
        rows = conn.execute(
            "SELECT user_id, created_at, %s, %s FROM brokers ORDER BY user_id"
            % ("notify_digest" if digest_col else "1", "area_code" if area_col else "NULL")).fetchall()
        for uid, created_at, digest, area in rows:
            times = _stock_times(conn, uid)
            fifth = (times[4] - created_at) / 3600.0 if len(times) >= 5 and created_at is not None else None
            days = {dt.datetime.fromtimestamp(t, VN).date() for t in times if window_start <= t < now_ts}
            out[uid] = {"A1": True, "A1_area": area or None, "A2": fifth,
                        "A3": _group_share(conn, uid), "A4": _quiet_save_share(conn, uid),
                        "A5": len(days), "A6": None, "A7": digest == 0}
    return out


def _fmt(value):
    if isinstance(value, float):
        return "%.2f" % value
    return "-" if value is None else str(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--db", required=True, help="path to the trial database (opened read-only)")
    args = parser.parse_args(argv)
    gates = compute_gates(args.db)
    print("broker_id  " + "  ".join("A%d" % i for i in range(1, 8)))
    for uid, g in gates.items():
        print("%s  " % uid + "  ".join("A%d=%s" % (i, _fmt(g["A%d" % i])) for i in range(1, 8))
              + ("  area=%s" % g["A1_area"] if g["A1_area"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
