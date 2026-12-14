"""ISOLATE 14/12: the shared 'empty every table' helper must cope with append-only tables and keep their guards."""
import sqlite3
from contextlib import closing

import pytest

from db import pair_events
from db_wipe import wipe_all_tables


def test_wipe_empties_append_only_table_and_restores_its_guards(tmp_path):
    path = str(tmp_path / "w.db")
    with closing(sqlite3.connect(path)) as c, c:
        c.executescript(pair_events.DDL)
        c.execute("CREATE TABLE other (x)")
        c.execute("INSERT INTO other VALUES (1)")
        c.execute("INSERT INTO pair_events (request_id, broker_id, kind, actor, created_at) VALUES ('r', 1, 'k', 'system', 1.0)")
    with closing(sqlite3.connect(path)) as c, pytest.raises(sqlite3.IntegrityError, match="append-only"), c:
        c.execute("DELETE FROM pair_events")          # the guard is real before the wipe
    wipe_all_tables(path)
    with closing(sqlite3.connect(path)) as c:
        assert c.execute("SELECT count(*) FROM pair_events").fetchone()[0] == 0
        assert c.execute("SELECT count(*) FROM other").fetchone()[0] == 0
        c.execute("INSERT INTO pair_events (request_id, broker_id, kind, actor, created_at) VALUES ('r', 1, 'k', 'system', 1.0)")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            c.execute("DELETE FROM pair_events")      # guards are back
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            c.execute("UPDATE pair_events SET kind='z'")
