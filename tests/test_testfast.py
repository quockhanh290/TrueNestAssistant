from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

import conftest
import db
import db.core as core


def _schema(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        objects = conn.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_master "
            "WHERE type IN ('table', 'index', 'trigger') "
            "AND name NOT LIKE 'sqlite_%' ORDER BY type, name"
        ).fetchall()
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        tables = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )]
        rows = {}
        for table in tables:
            columns = [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')]
            rows[table] = conn.execute(
                f'SELECT * FROM "{table}" ORDER BY rowid'
            ).fetchall()
            rows[f"{table}.__columns__"] = columns
    return objects, version, rows


def test_template_schema_and_seed_rows_match_real_init_db(tmp_path, monkeypatch):
    monkeypatch.delenv("TESTFAST_OFF", raising=False)
    real_path = tmp_path / "real.db"
    copied = []
    real_copyfile = conftest.shutil.copyfile

    def copyfile(source, target):
        copied.append((Path(source), Path(target)))
        return real_copyfile(source, target)

    copied_path = tmp_path / "copied.db"
    monkeypatch.setattr(conftest.shutil, "copyfile", copyfile)
    assert conftest._testfast_init_db(str(copied_path)) is None
    conftest._TESTFAST_ORIGINAL_INIT_DB(str(real_path))

    assert copied == [(Path(conftest._TESTFAST_TEMPLATE), copied_path)]  # tests/conftest.py:82 must copy a fresh path.
    template = _schema(copied_path)
    real = _schema(real_path)
    assert template[0] == real[0]  # db/core.py:312-343 executes SCHEMA and all migrations.
    assert template[1] == real[1]  # db/core.py:312-343 does not set user_version indirectly.
    assert template[2] == real[2]  # db/core.py:312-343 has no path-specific seed rows.


def test_existing_nonempty_file_calls_real_init_db(tmp_path, monkeypatch):
    target = tmp_path / "existing.db"
    target.write_bytes(b"already non-empty")
    calls = []

    def spy(path=None):
        calls.append(path)
        return "real-result"

    monkeypatch.setattr(conftest, "_TESTFAST_ORIGINAL_INIT_DB", spy)
    assert conftest._testfast_init_db(str(target)) == "real-result"
    assert calls == [str(target)]


def test_testfast_off_bypasses_copy(tmp_path, monkeypatch):
    target = tmp_path / "off.db"
    calls = []

    def spy(path=None):
        calls.append(path)
        return "real-result"

    monkeypatch.setattr(conftest, "_TESTFAST_ORIGINAL_INIT_DB", spy)
    monkeypatch.setenv("TESTFAST_OFF", "1")
    assert conftest._testfast_init_db(str(target)) == "real-result"
    assert calls == [str(target)]
    assert not target.exists()


@pytest.mark.real_init_db
def test_real_init_db_marker_bypasses_copy(tmp_path, monkeypatch):
    target = tmp_path / "marked.db"
    calls = []

    def spy(path=None):
        calls.append(path)
        return "real-result"

    monkeypatch.setattr(conftest, "_TESTFAST_ORIGINAL_INIT_DB", spy)
    assert conftest._testfast_init_db(str(target)) == "real-result"
    assert calls == [str(target)]
    assert not target.exists()


def test_fresh_path_copies_template(tmp_path, monkeypatch):
    monkeypatch.delenv("TESTFAST_OFF", raising=False)
    target = tmp_path / "fresh.db"
    assert conftest._testfast_init_db(str(target)) is None
    assert Path(target).read_bytes() == Path(conftest._TESTFAST_TEMPLATE).read_bytes()


def test_public_init_db_aliases_are_wrapped(tmp_path, monkeypatch):
    monkeypatch.delenv("TESTFAST_OFF", raising=False)
    calls = []
    real_copyfile = conftest.shutil.copyfile

    def copyfile(source, target):
        calls.append((Path(source), Path(target)))
        return real_copyfile(source, target)

    monkeypatch.setattr(conftest.shutil, "copyfile", copyfile)
    public_path = tmp_path / "public.db"
    core_path = tmp_path / "core.db"
    assert db.init_db(str(public_path)) is None
    assert core.init_db(str(core_path)) is None
    assert calls == [
        (Path(conftest._TESTFAST_TEMPLATE), public_path),
        (Path(conftest._TESTFAST_TEMPLATE), core_path),
    ]  # tests/conftest.py:145-146 installs both public aliases.
    assert ("db", "init_db") in conftest._TESTFAST_ALIASES
    assert ("db.core", "init_db") in conftest._TESTFAST_ALIASES


@pytest.mark.parametrize("use_none", [False, True])
def test_real_broker_db_guard_never_copies_missing_or_empty_target(
        tmp_path, monkeypatch, use_none):
    fake_real = tmp_path / "repo-copy" / "broker_bot.db"
    fake_real.parent.mkdir()
    monkeypatch.setattr(conftest, "_REAL_DB", fake_real)
    monkeypatch.setattr(__import__("core.config", fromlist=["x"]), "DB_PATH", str(fake_real))
    if not use_none:
        target = fake_real
        call = lambda: db.init_db(str(target))
    else:
        target = fake_real
        call = lambda: db.init_db()
    with pytest.raises(RuntimeError, match="DATABASE TEST GUARD"):
        call()
    assert not target.exists()  # tests/conftest.py:78-80 must refuse before copy.


@pytest.mark.real_init_db
class TestRealMarkerRunsBeforeSetUp(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp(prefix="testfast-marker-")) / "marked.db"
        self.copy_calls = []
        self.copy_patch = patch.object(
            conftest.shutil, "copyfile",
            side_effect=lambda source, target: self.copy_calls.append(
                (Path(source), Path(target)))
        )
        self.copy_patch.start()
        db.init_db(str(self.path))

    def tearDown(self):
        self.copy_patch.stop()

    def test_marker_bypasses_copy_before_unittest_setup(self):
        assert self.path.is_file()  # db/core.py:309-345 creates the real DB.
        assert self.copy_calls == []
