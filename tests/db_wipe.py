"""Shared test helper: empty every table of a DB that earlier tests (same process) already wrote to.

Append-only tables (pair_events: PAIRLOG 01/12) carry BEFORE DELETE triggers that abort, so a plain
"DELETE FROM <every table>" fails as soon as an earlier test left a row there (ISOLATE 14/12: 18 errors in
test_flowfixd, 10 in test_viewrules on the same xdist worker). The wipe drops those triggers, deletes, and puts
back exactly the SQL it read from sqlite_master -- the product code and its triggers are not touched.
"""
import sqlite3
from contextlib import closing


def wipe_all_tables(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        guards = conn.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger' "
                              "AND sql LIKE '%append-only%'").fetchall()
        for name, _sql in guards:
            conn.execute('DROP TRIGGER IF EXISTS "%s"' % name)
        for (name,) in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            conn.execute('DELETE FROM "%s"' % name)
        for _name, sql in guards:
            conn.execute(sql)
