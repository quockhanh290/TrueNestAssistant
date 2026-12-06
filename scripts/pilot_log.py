"""PILOTLOG (06/12): one broker's timeline during the trial, read only.

    python scripts/pilot_log.py --broker <telegram id> --since <hours back | "YYYY-MM-DD HH:MM" Vietnam time> [--db path]

Merges, oldest first, in Vietnam time (UTC+7, whatever the host clock says):
  MG    what the broker sent (intake_events: message, photo, button...; kept 7 days)
  BOT   what Daisy sent or edited in his chat (bot_reply_log; kept 30 days)
  LOI   errors recorded for him (pilot_errors: bot, webapp, ai, outbox; kept 30 days)
The database is opened with mode=ro: this script never writes. Without --db it reads BOT_DB_PATH, else config.DB_PATH.
"""
import argparse
import datetime as dt
import os
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db import pilot_log  # noqa: E402

VN = dt.timezone(dt.timedelta(hours=7))
WHO = {"in": "MG ", "reply": "BOT", "error": "LOI"}


def open_ro(db_path):
    uri = "file:" + quote(str(db_path).replace("\\", "/"), safe="/:") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def parse_since(value, now=None):
    """Hours back (a number) or a Vietnam date-time 'YYYY-MM-DD HH:MM' -> epoch seconds. ValueError otherwise."""
    now = time.time() if now is None else now
    text = str(value).strip()
    try:
        return now - float(text) * 3600
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(text, fmt).replace(tzinfo=VN).timestamp()
        except ValueError:
            continue
    raise ValueError("--since: số giờ (ví dụ 24) hoặc 'YYYY-MM-DD HH:MM' giờ Việt Nam")


def vn(ts):
    return dt.datetime.fromtimestamp(float(ts), VN).strftime("%d/%m %H:%M:%S")


def lines(conn, broker_id, since, width=160):
    out = []
    for item in pilot_log.timeline(conn, broker_id, since):
        text = " ".join(str(item["text"] or "").split())
        row = "%s  %s  %s" % (vn(item["at"]), WHO[item["who"]], item["what"])
        if text:
            row += "  | " + text
        out.append(row[:width])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--broker", type=int, required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--db")
    ap.add_argument("--width", type=int, default=160)
    args = ap.parse_args(argv)
    try:
        since = parse_since(args.since)
    except ValueError as exc:
        ap.error(str(exc))
    path = args.db or os.environ.get("BOT_DB_PATH")
    if not path:
        from core import config
        path = config.DB_PATH
    with closing(open_ro(path)) as conn:
        rows = lines(conn, args.broker, since, args.width)
    print("Môi giới %d từ %s (giờ Việt Nam): %d dòng" % (args.broker, vn(since), len(rows)))
    for row in rows:
        print(row)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
