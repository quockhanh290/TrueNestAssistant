"""COMMREC backfill: fill fee_shadow_vnd on trial-mode TrueNest deals recorded before the column was written.

Dry run is the default (prints how many rows would be written). ``--apply`` writes. Safe to run twice: only rows
whose fee_shadow_vnd is empty are touched. FEEONLYRENT 12/12: each gets the fee on one month of rent that
db.deal_source.shadow_fee_vnd gives (the rent frozen on the deal, else the listing price, else the declared rent; the
deal's lease months); the commission is never the basis. A row with no known rent stays empty.
``--db`` names the database file (default: the configured one).
Run it by hand against a copy first; never on staging or prod without Khanh's go-ahead.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import argparse
from contextlib import closing

from db.core import connect
from db.deal_source import rent_base, shadow_fee_vnd

_WHERE = "fee_reason = 'pilot' AND source = 'truenest' AND COALESCE(fee_shadow_vnd, 0) = 0"


def backfill(path=None, apply=False):
    """Returns (rows_to_write, total_vnd). Writes only when apply is true."""
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT id, fee_base_vnd, listing_id, rent_price_vnd, client_id, lease_months"
                            f" FROM deals WHERE {_WHERE}").fetchall()
        todo = []
        for deal_id, frozen, listing_id, rent_price, client_id, lease in rows:
            base = int(frozen or 0) or rent_base(listing_id, rent_price, client_id, path)[0]
            todo.append((deal_id, shadow_fee_vnd(base, lease if isinstance(lease, int) else None, path)))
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
