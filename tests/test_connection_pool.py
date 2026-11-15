"""CONCUR2 07/11: the bot reuses SQLite connections (a new one costs ~2.9 ms
because SQLite reads 264 triggers on first use; reused ~0.22 ms)."""
from contextlib import closing
import sqlite3

import pytest

from core import config
import db
from db import core


@pytest.fixture
def pooled(tmp_path, monkeypatch):
    path = str(tmp_path / "p.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    core.enable_connection_pool(True)
    yield path
    core.enable_connection_pool(False)


def _raw(lease):
    return object.__getattribute__(lease, "_conn")


def test_off_by_default_gives_a_plain_connection(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "x.sqlite"))
    conn = core.connect()
    assert isinstance(conn, sqlite3.Connection)
    conn.close()


def test_closed_connection_is_reused(pooled):
    a = core.connect()
    first = _raw(a)
    a.close()
    b = core.connect()
    assert _raw(b) is first
    b.close()


def test_two_open_borrows_get_different_connections(pooled):
    a, b = core.connect(), core.connect()
    assert _raw(a) is not _raw(b)
    a.close(); b.close()


def test_closed_borrow_refuses_use_and_double_close_is_harmless(pooled):
    a = core.connect()
    a.close()
    with pytest.raises(sqlite3.ProgrammingError):
        a.execute("SELECT 1")
    a.close()                                  # no-op
    b = core.connect(); c = core.connect()     # the conn went back only once
    assert _raw(b) is not _raw(c)
    b.close(); c.close()


def test_uncommitted_work_is_dropped_like_close_did(pooled):
    with closing(core.connect()) as conn:
        conn.execute("CREATE TABLE t (x)")
        conn.commit()
        conn.execute("INSERT INTO t VALUES (1)")   # never committed
    with closing(core.connect()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 0
        assert not conn.in_transaction


def test_with_block_commits_and_row_factory_is_reset(pooled):
    with closing(core.connect()) as conn:
        with conn:
            conn.execute("CREATE TABLE t (x)")
            conn.execute("INSERT INTO t VALUES (7)")
        conn.row_factory = None
    with closing(core.connect()) as conn:
        row = conn.execute("SELECT x FROM t").fetchone()
        assert row["x"] == 7


def test_a_dropped_borrow_goes_back_to_the_pool(pooled):
    a = core.connect()
    first = _raw(a)
    del a
    b = core.connect()
    assert _raw(b) is first
    b.close()


def test_listing_round_trip_through_the_pool(pooled):
    lid = db.create_listing(5, raw_text="x", photo_file_ids=["p"],
                            parsed={"bedrooms": 1}, status="draft")
    assert db.get_listing(lid)["id"] == lid


def test_bot_main_turns_the_pool_on(monkeypatch):
    import bot

    class _Builder:
        def __getattr__(self, name):
            if name == "build":
                def _build():
                    raise SystemExit("stop")
                return _build
            return lambda *_a, **_k: self

    monkeypatch.setattr(bot.Application, "builder", staticmethod(lambda: _Builder()))
    monkeypatch.setattr(bot, "_single_instance_lock", lambda: None)
    monkeypatch.setattr(bot.config, "BOT_TOKEN", "1:x", raising=False)
    monkeypatch.setattr(bot.db, "init_db", lambda *a, **k: None)
    with pytest.raises(SystemExit):
        bot.main()
    from intake import parser as listing_parser
    assert core._POOL_ON and listing_parser._PARSE_CACHE_ON
