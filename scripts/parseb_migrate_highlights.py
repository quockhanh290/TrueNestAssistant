"""PARSEB: bo nhan diem noi bat trung tien ich o tin da luu (mac dinh chi xem truoc).

Chay:  python scripts/parseb_migrate_highlights.py            # dry-run: chi in so
       python scripts/parseb_migrate_highlights.py --apply    # ghi that
Giu nguyen status va moi moc thoi gian; ban dich da luu van dung duoc. Chay lai khong doi them.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="ghi vao DB (mac dinh: dry-run)")
    args = parser.parse_args(argv)
    import db
    from db import listing_rules
    db.init_db()
    result = listing_rules.dedupe_stored_highlights(dry_run=not args.apply)
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[{mode}] checked={result['checked']} changed={result['changed']} removed={result['removed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
