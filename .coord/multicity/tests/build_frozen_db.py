"""Build frozen_db_2026-11-01.sql: the shape of the real DB, with personal text removed.

Run once by the gate; never by a code lane. Reads the real DB read-only, works on an
in-memory copy, writes one SQL file. Row counts, ids of status, numbers and times stay.
Every other text value becomes a fixed placeholder, every Telegram id becomes 1001...
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

REAL = sys.argv[1] if len(sys.argv) > 1 else "D:/TrueNest/TrueNestAssistant/broker_bot.db"
OUT = Path(__file__).with_name("frozen_db_2026-11-01.sql")
KEEP = ("tg_listings", "clients", "brokers", "renter_requests", "renter_drafts",
        "share_pages", "match_requests")
KEEP_TEXT = re.compile(r"^(id|status|.*_status|tier|plan|urgency|language|type|kind)$")
PARSED_KEEP = ("district", "ward", "bedrooms", "price_vnd", "property_type")

src = sqlite3.connect(f"file:{REAL}?mode=ro", uri=True)
mem = sqlite3.connect(":memory:")
src.backup(mem)
src.close()
mem.row_factory = sqlite3.Row
mem.execute("PRAGMA foreign_keys=OFF")
for name, in mem.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
    pass
triggers = mem.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger'").fetchall()
for row in triggers:
    mem.execute(f'DROP TRIGGER "{row["name"]}"')
tables = [r[0] for r in mem.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
for table in tables:
    if table not in KEEP:
        mem.execute(f'DELETE FROM "{table}"')

ids = {row[0]: 1001 + n for n, row in enumerate(
    mem.execute("SELECT user_id FROM brokers ORDER BY user_id").fetchall())}
for table in KEEP:
    cols = {r[1] for r in mem.execute(f"PRAGMA table_info({table})")}
    key = "user_id" if table == "brokers" else "broker_id"
    if key in cols:
        for old, new in ids.items():
            mem.execute(f"UPDATE {table} SET {key}=? WHERE {key}=?", (new, old))
    if "renter_telegram_id" in cols:
        mem.execute(f"UPDATE {table} SET renter_telegram_id=5")

for table in KEEP:
    cols = [r[1] for r in mem.execute(f"PRAGMA table_info({table})")]
    rowids = [r[0] for r in mem.execute(f"SELECT rowid FROM {table}")]
    for rowid in rowids:
        row = dict(mem.execute(f"SELECT * FROM {table} WHERE rowid=?", (rowid,)).fetchone())
        changes = {}
        for col in cols:
            value = row[col]
            if not isinstance(value, str) or KEEP_TEXT.match(col) or col.endswith("_id"):
                continue
            if col == "parsed":
                data = json.loads(value or "{}")
                changes[col] = json.dumps({k: data[k] for k in PARSED_KEEP if k in data},
                                          ensure_ascii=False)
            elif value[:1] == "[":
                changes[col] = "[]"
            elif value[:1] == "{":
                changes[col] = "{}"
            elif value:
                changes[col] = "x"
        if changes:
            sets = ", ".join(f"{k}=?" for k in changes)
            mem.execute(f"UPDATE {table} SET {sets} WHERE rowid=?", (*changes.values(), rowid))
for row in triggers:
    if row["sql"]:
        mem.execute(row["sql"])
mem.commit()
mem.row_factory = None
lines = [line for line in mem.iterdump()
         if not line.startswith(("BEGIN TRANSACTION", "COMMIT"))]
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
counts = {t: mem.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in KEEP}
print(OUT.name, OUT.stat().st_size, counts)
