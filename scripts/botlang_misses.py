"""BOTLANG (10/12): the bot lines sent to English brokers that were still Vietnamese, by shape, most frequent first. Read only.

    python scripts/botlang_misses.py [--limit 50] [--csv out.csv] [--db path]

Without --db it reads BOT_DB_PATH, else config.DB_PATH. Shapes hold no numbers, names or links (see tgkit/lang_shape.py)."""
import argparse
import csv
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def read_rows(db_path, limit):
    uri = "file:" + quote(str(db_path).replace("\\", "/"), safe="/:") + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        try:
            return [tuple(r) for r in conn.execute(
                "SELECT count, kind, shape, last_at FROM bot_lang_misses ORDER BY count DESC, last_at DESC LIMIT ?",
                (int(limit),))]
        except sqlite3.OperationalError:
            return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--csv")
    ap.add_argument("--db")
    args = ap.parse_args(argv)
    path = args.db or os.environ.get("BOT_DB_PATH")
    if not path:
        from core import config
        path = config.DB_PATH
    rows = read_rows(path, args.limit)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["count", "kind", "shape", "last_at"])
            w.writerows(rows)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(f"{'count':>6}  {'kind':<7} {'last_at':<19}  shape")
    for c, k, s, t in rows:
        print(f"{c:>6}  {k:<7} {t or '':<19}  {s}")
    print(f"({len(rows)} shapes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
