"""DUPROOT 13/12: one-off fill of a numbered street that was saved without its number.

A home whose post says "An Thượng 4" but whose stored street is "An Thượng" made the duplicate rule
re-read the whole post on every check (db.listings._old_parsed). This puts the street the post
writes back into parsed["street"], under exactly the rule _old_parsed applies at compare time, so
every duplicate answer stays the same:

- stored street is set, holds no digit, and the street read from the post is the stored one plus
  more words ("An Thượng" -> "Đường An Thượng 4");
- the street read from the post is a catalog street (a catalog name never carries a house number,
  so no private house number reaches a public field, XT2).

A home with NO stored street is left alone: there _old_parsed still reads the post, and the post
reading there is often not a street at all ("Bath House", "Frontage").

Default is a dry run (writes nothing). --apply first writes a verified SQLite backup next to the
database (backups/duproot-<time>.db), then updates parsed["street"] only. Running it again finds 0.

    python scripts/duproot_backfill_street.py --db PATH            # dry run
    python scripts/duproot_backfill_street.py --db PATH --apply
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import argparse
import json
import os
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path


def plan(db_path):
    """(homes looked at, [(id, stored street, new street)], skipped non-catalog count)."""
    from db import listings as L
    from geo import location_fields
    from intake import parser

    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, parsed, raw_text FROM tg_listings WHERE status != 'deleted' ORDER BY id").fetchall()
    changes, skipped = [], 0
    for row in rows:
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except ValueError:
            continue
        if not isinstance(parsed, dict):
            continue
        stored = L._street_key(parsed.get("street"))
        if not row["raw_text"] or not stored or any(ch.isdigit() for ch in stored):
            continue
        try:
            from_text = parser.street_from_text(row["raw_text"])
        except Exception:
            continue
        key = L._street_key(from_text)
        if not key or not key.startswith(stored + " "):
            continue
        canonical = location_fields.street_match(from_text)
        if not canonical or L._street_key(canonical) != key:
            skipped += 1
            continue
        changes.append((row["id"], parsed.get("street"), from_text))
    return len(rows), changes, skipped


def backup(db_path):
    folder = os.path.join(os.path.dirname(os.path.abspath(db_path)), "backups")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, time.strftime("duproot-%Y%m%d-%H%M%S.db"))
    src_uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(src_uri, uri=True)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        n_src = src.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0]
        n_dst = dst.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0]
        ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
    if n_src != n_dst or ok != "ok":
        raise RuntimeError(f"backup check failed: {n_src} vs {n_dst} rows, integrity {ok}")
    return target


def apply(db_path, changes):
    from db import listing_history
    with closing(sqlite3.connect(db_path)) as conn:
        with listing_history.change_source("system"):   # the change history names a system fix
            listing_history.stamp(conn)
        done = 0
        for listing_id, old, new in changes:
            row = conn.execute("SELECT parsed FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
            parsed = json.loads(row[0] or "{}")
            if parsed.get("street") != old:      # changed since the plan: leave it
                continue
            parsed["street"] = new
            conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                         (json.dumps(parsed, ensure_ascii=False), listing_id))
            done += 1
        listing_history.clear(conn)
        conn.commit()
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=None, help="database path (default: BOT_DB_PATH / config)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="only print (default)")
    mode.add_argument("--apply", action="store_true", help="back up, then write")
    args = ap.parse_args(argv)
    if args.db is None:
        from core import config
        args.db = config.DB_PATH
    if not os.path.exists(args.db):
        print(f"no database at {args.db}")
        return 2
    looked, changes, skipped = plan(args.db)
    print(f"homes looked at: {looked}")
    print(f"homes to change: {len(changes)}")
    print(f"skipped (street read from the post is not a catalog street): {skipped}")
    for listing_id, old, new in changes[:10]:
        print(f"  {listing_id}: {old!r} -> {new!r}")
    if not args.apply:
        print("dry run: nothing written")
        return 0
    if not changes:
        print("nothing to write")
        return 0
    target = backup(args.db)
    print(f"backup: {target}")
    print(f"written: {apply(args.db, changes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
