from contextlib import closing
import sqlite3

from core import config
import db


def test_old_clients_table_gets_budget_approx_default(monkeypatch, tmp_path):
    path = str(tmp_path / "old-clients.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE clients (id TEXT PRIMARY KEY, broker_id INTEGER, name TEXT, phone TEXT, status TEXT, budget_min REAL, budget_max REAL, bedrooms REAL, district TEXT, ward TEXT, property_type TEXT, requirements_raw TEXT, notes TEXT, created_at REAL, updated_at REAL)")
        conn.execute("INSERT INTO clients (id, broker_id, name, status) VALUES ('cli:old', 1, 'Old', 'new')")
        conn.commit()
    db.init_db()
    # db/core.py:_migrate_clients adds budget_approx and db/clients.py preserves it on writes.
    with closing(sqlite3.connect(path)) as conn, conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(clients)")}
    assert "budget_approx" in columns
    assert db.get_client("cli:old")["budget_approx"] is False
    db.update_client("cli:old", budget_max=5_000_000, budget_approx=True)
    assert db.get_client("cli:old")["budget_approx"] is True
