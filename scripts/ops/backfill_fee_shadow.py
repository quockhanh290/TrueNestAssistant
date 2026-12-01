"""COMMREC backfill: fill fee_shadow_vnd on trial-mode TrueNest deals recorded before the column was written.

Dry run is the default (prints how many rows would be written). ``--apply`` writes. Safe to run twice: only rows
whose fee_shadow_vnd is empty are touched, and each gets TRUENEST_FEE_RATE x commission, the same figure
db.deal_source.shadow_fee_vnd gives a new deal. ``--db`` names the database file (default: the configured one).
Run it by hand against a copy first; never on staging or prod without Khanh's go-ahead.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import argparse
from contextlib import closing

from db.core import connect
from db.deal_source import shadow_fee_vnd

_WHERE = ("fee_reason = 'pilot' AND source = 'truenest' AND COALESCE(fee_shadow_vnd, 0) = 0"
          " AND COALESCE(commission_vnd, 0) > 0")


def backfill(path=None, apply=False):
    """Returns (rows_to_write, total_vnd). Writes only when apply is true."""
    with closing(connect(path)) as conn:
        rows = conn.execute(f"SELECT id, commission_vnd FROM deals WHERE {_WHERE}").fetchall()
        todo = [(row[0], shadow_fee_vnd(row[1], path)) for row in rows]
        todo = [(deal_id, fee) for deal_id, fee in todo if fee > 0]
        if apply and todo:
            conn.executemany("UPDATE deals SET fee_shadow_vnd = ? WHERE id = ? AND COALESCE(fee_shadow_vnd, 0) = 0",
                             [(fee, deal_id) for deal_id, fee in todo])
            conn.commit()
    return len(todo), sum(fee for _, fee in todo)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=None)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    count, total = backfill(args.db, args.apply)
    print(f"rows={count} total_vnd={total} apply={args.apply}")
    if count and not args.apply:
        print("dry run: nothing written; pass --apply to write")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
