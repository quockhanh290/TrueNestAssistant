"""LISTINGREPORT PERF (11/12/2026): a page request must not re-create the funnel tables every time.

funnel.migrate() used to run ~20 CREATE ... IF NOT EXISTS on every GET /m/ and /s/ (+10..30 ms p50). It now asks the connection's own
database whether every table exists and only then skips. The check is on the database the connection really opens, not on a path, so a
test (or an operator) that deletes broker_bot.db and makes a new one at the same path still gets its tables.
"""
import os
import sqlite3
from contextlib import closing

import pytest

from db import broker_page as bp
from db import funnel


def _count_full(monkeypatch):
    calls = []
    real = funnel._migrate_full

    def spy(conn):
        calls.append(1)
        return real(conn)
    monkeypatch.setattr(funnel, "_migrate_full", spy)
    return calls


def _opens(path):
    with closing(sqlite3.connect(path)) as c:
        return c.execute("SELECT COALESCE(SUM(opens),0) FROM mpage_opens").fetchone()[0]


def test_real_migration_runs_once_for_many_page_opens(tmp_path, monkeypatch):
    path = str(tmp_path / "a.db")
    calls = _count_full(monkeypatch)
    assert bp.record_page_open(7, "x", "zalo", "v1", now=1000.0, path=path)
    assert bp.record_page_open(7, "x", "zalo", "v2", now=1001.0, path=path)
    assert bp.record_page_open(7, "x", "zalo", "v3", now=1002.0, path=path)
    assert len(calls) == 1
    assert _opens(path) == 3


def test_recreated_database_at_same_path_gets_its_tables_again(tmp_path, monkeypatch):
    path = str(tmp_path / "b.db")
    calls = _count_full(monkeypatch)
    assert bp.record_page_open(7, "x", "zalo", "v1", now=1000.0, path=path)
    os.remove(path)
    for ext in ("-wal", "-shm"):
        if os.path.exists(path + ext):
            os.remove(path + ext)
    assert bp.record_page_open(7, "x", "zalo", "v1", now=1000.0, path=path)       # new file: same visitor, same minute = still counted once
    assert len(calls) == 2
    assert _opens(path) == 1


def test_a_database_missing_one_table_is_completed(tmp_path):
    path = str(tmp_path / "c.db")
    funnel.visitor_key("1.1.1.1", "ua", now=1000.0, path=path)          # makes the whole schema
    with closing(sqlite3.connect(path)) as c:
        c.execute("DROP TABLE mpage_vsalt")
        c.commit()
    assert bp.record_visitor(7, "a1b2c3d4e5f60718293a4b5c6d7e8f90", now=1000.0, path=path)


def _webapp_bp():
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp"))
    import broker_page
    return broker_page


def test_count_is_written_after_the_caller_returns_and_flush_waits_for_it(tmp_path, monkeypatch):
    import threading
    wb = _webapp_bp()
    path = str(tmp_path / "d.db")
    monkeypatch.setattr(wb._config, "DB_PATH", path)
    gate = threading.Event()
    started = threading.Event()
    real = wb._write_page_open

    def slow(*a):
        started.set()
        gate.wait(10)
        return real(*a)
    monkeypatch.setattr(wb, "_write_page_open", slow)
    wb._count_later(wb._write_page_open, 7, "x", "zalo", "1.2.3.4", "ua")      # returns at once although the write is blocked
    assert started.wait(10)
    assert not os.path.exists(path) or _opens_safe(path) == 0
    gate.set()
    wb.flush_counts()
    assert _opens(path) == 1


def _opens_safe(path):
    try:
        return _opens(path)
    except sqlite3.OperationalError:
        return 0


def test_a_failing_background_count_is_logged_and_never_breaks_the_next_one(tmp_path, monkeypatch, caplog):
    wb = _webapp_bp()
    path = str(tmp_path / "e.db")
    monkeypatch.setattr(wb._config, "DB_PATH", path)

    def boom(*a):
        raise RuntimeError("disk gone")
    wb._count_later(boom)
    wb._count_later(wb._write_page_open, 7, "x", "zalo", "1.2.3.4", "ua")
    wb.flush_counts()
    assert _opens(path) == 1
    assert any("background count failed" in r.getMessage() for r in caplog.records)


# LISTINGREPORT PERF2: the "schema complete" list must follow _migrate_full, not a hand-kept copy.
def _names_made_by_migrate_full():
    with closing(sqlite3.connect(":memory:")) as c:
        funnel._migrate_full(c)
        return [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type IN ('table','index') "
                                        "AND name NOT LIKE 'sqlite_%'")]


def _drop(c, name):
    kind = c.execute("SELECT type FROM sqlite_master WHERE name=?", (name,)).fetchone()[0]
    c.execute("DROP %s %s" % (kind.upper(), name))
    c.commit()


def _exists(path, name):
    with closing(sqlite3.connect(path)) as c:
        return c.execute("SELECT 1 FROM sqlite_master WHERE name=?", (name,)).fetchone() is not None


def test_every_name_migrate_full_makes_is_in_the_fast_path_list():
    made = _names_made_by_migrate_full()
    assert len(made) >= 17 and "idx_funnel_opens_listing" in made and "idx_funnel_open_src_listing" in made
    assert set(made) == set(funnel._SCHEMA_NAMES)


@pytest.mark.parametrize("name", _names_made_by_migrate_full())
def test_a_full_database_missing_any_one_name_gets_it_back(tmp_path, name):
    path = str(tmp_path / "d.db")
    funnel.visitor_key("1.1.1.1", "ua", now=1000.0, path=path)          # whole schema
    with closing(sqlite3.connect(path)) as c:
        _drop(c, name)
    assert not _exists(path, name)
    with closing(funnel.connect(path)) as c:
        funnel.migrate(c)
    assert _exists(path, name)


def test_the_check_has_teeth_a_list_without_a_name_would_not_recreate_it(tmp_path, monkeypatch):
    path = str(tmp_path / "e.db")
    funnel.visitor_key("1.1.1.1", "ua", now=1000.0, path=path)
    monkeypatch.setattr(funnel, "_SCHEMA_NAMES", tuple(n for n in funnel._SCHEMA_NAMES if n != "idx_funnel_opens_listing"))
    with closing(sqlite3.connect(path)) as c:
        _drop(c, "idx_funnel_opens_listing")
    with closing(funnel.connect(path)) as c:
        funnel.migrate(c)
    assert not _exists(path, "idx_funnel_opens_listing")        # the bug this guards against
