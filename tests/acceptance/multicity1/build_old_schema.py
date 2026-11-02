"""Write old_schema_dcc232c.sql: the full schema of a fresh DB built by main.

Run once on main dcc232c, like build_golden.py. test_multicity1.py starts from this
file, so the migration is tested from the real old schema and not from new code.
"""
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
path = os.path.join(tempfile.mkdtemp(prefix="mc1_schema_"), "old.db")
os.environ["BOT_DB_PATH"] = path

from db import core, renter  # noqa: E402

renter.migrate(path)
core.init_db(path)
conn = sqlite3.connect(path)
rows = conn.execute("SELECT type, name, sql FROM sqlite_master WHERE sql IS NOT NULL"
                    " AND name NOT LIKE 'sqlite_%'").fetchall()
conn.close()
order = {"table": 0, "index": 1, "trigger": 2, "view": 3}
rows.sort(key=lambda r: (order[r[0]], r[1]))
text = ";\n".join(r[2] for r in rows) + ";\n"
(HERE / "old_schema_dcc232c.sql").write_text(text, encoding="utf-8")
print(len(rows), "objects", {k: sum(1 for r in rows if r[0] == k) for k in order})
