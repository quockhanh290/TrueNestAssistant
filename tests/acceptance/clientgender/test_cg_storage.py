"""CLIENTGENDER: the gender column, its migration and the web API fields.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: optional gender for a tenant; old rows = not known;
migration done the way db/migrate.py does it today.
Measured on main dce9b81 (rule R8):
  - db/core.py:95-122 CREATE TABLE clients has no gender column;
    db/core.py:426 _migrate_clients adds missing columns with
    "ALTER TABLE clients ADD COLUMN"; db/migrate.py:64 main() calls
    core.init_db(path), which runs the _migrate_* functions.
  - webapp/api_clients_deals.py:244-246 (POST) and :338-341 (PUT) refuse any
    key outside the allowed set with "unknown_field"; there is no "gender".
  - webapp/api_clients_deals.py:152 get_client_api builds the detail JSON.
Spec: _spec_clientgender.md sections 2 and 5.
"""
import sqlite3

import pytest

import db
from cg_harness import XF, OWNER, Harness, client_columns, gender_of, make_client, set_gender

OLD_CLIENTS = """
CREATE TABLE clients (
    id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, name TEXT, phone TEXT,
    budget_min REAL, budget_max REAL, bedrooms REAL, district TEXT,
    property_type TEXT, requirements_raw TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new', notes TEXT NOT NULL DEFAULT '',
    viewed_listings TEXT NOT NULL DEFAULT '[]',
    created_at REAL NOT NULL, updated_at REAL NOT NULL)
"""


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _old_db(tmp_path):
    path = str(tmp_path / "old_clients.db")
    conn = sqlite3.connect(path)
    conn.execute(OLD_CLIENTS)
    conn.execute("INSERT INTO clients (id, broker_id, name, created_at, updated_at)"
                 " VALUES ('cli:old1', 1, 'Chị Hoa', 1, 1)")
    conn.commit()
    conn.close()
    return path


# ------------------------------------------------------------- migration
def test_migration_adds_gender_and_old_clients_are_unknown(tmp_path, monkeypatch):
    from db import migrate
    path = _old_db(tmp_path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    migrate.main(path)
    conn = sqlite3.connect(path)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
    assert "gender" in cols, f"db.migrate did not add clients.gender: {sorted(cols)}"
    row = conn.execute("SELECT gender FROM clients WHERE id='cli:old1'").fetchone()
    conn.close()
    assert row[0] is None, f"an old client must read as not known (NULL), got {row[0]!r}"


def test_control_migration_keeps_old_clients(tmp_path, monkeypatch):
    from db import migrate
    path = _old_db(tmp_path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    migrate.main(path)
    conn = sqlite3.connect(path)
    row = conn.execute("SELECT name FROM clients WHERE id='cli:old1'").fetchone()
    conn.close()
    assert row == ("Chị Hoa",)


def test_fresh_database_has_gender_column(h):
    assert "gender" in client_columns()


# ------------------------------------------------------------- web API
def test_web_detail_returns_gender_null_then_female(h):
    cid = make_client(name="Chị Lan")
    s, body = h.web("GET", f"/api/client/{cid}")
    assert s == 200, body
    assert "gender" in body and body["gender"] is None, f"unknown gender must be null: {body.get('gender', '<missing>')!r}"
    set_gender(cid, "female")
    s, body = h.web("GET", f"/api/client/{cid}")
    assert body.get("gender") == "female", body.get("gender", "<missing>")


@pytest.mark.parametrize("value", ["male", "female"])
def test_web_put_sets_gender(h, value):
    cid = make_client(name="Khách Thử")
    s, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"gender": value}})
    assert s == 200, body
    assert gender_of(cid) == value


@pytest.mark.parametrize("empty", [None, ""])
def test_web_put_clears_gender_to_unknown(h, empty):
    cid = make_client(name="Chị Lan", gender="female")
    s, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"gender": empty}})
    assert s == 200, body
    assert gender_of(cid) is None


def test_web_put_refuses_unknown_gender_value_with_vietnamese_reason(h):
    cid = make_client(name="Chị Lan", gender="female")
    s, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"gender": "x"}})
    assert s == 400, (s, body)
    # rule R14: a field error names the field and gives a Vietnamese reason
    assert body.get("field") == "gender", body
    # db/validate.py:171 choice() raises FieldError(field, "not_allowed");
    # main answers "unknown_field" because gender is not an allowed key at all.
    assert body.get("reason") == "not_allowed", body
    assert body.get("error_vi"), body
    assert gender_of(cid) == "female", "a refused value must not be written"


def test_web_post_creates_client_with_gender(h):
    s, body = h.web("POST", "/api/clients", {"name": "Anh Tuấn", "gender": "male",
                                              "duplicate_action": "new"})
    assert s in (200, 201), body
    cid = body.get("id") or (body.get("client") or {}).get("id")
    assert cid, body
    assert gender_of(cid) == "male"


def test_control_web_post_without_gender_still_creates(h):
    s, body = h.web("POST", "/api/clients", {"name": "Khách Không Giới", "duplicate_action": "new"})
    assert s in (200, 201), body


def test_other_broker_cannot_set_gender(h):
    other = h.broker(7602)
    cid = make_client(uid=other, name="Chị Mai")
    s, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"gender": "male"}}, uid=OWNER)
    assert s == 404, (s, body)
    assert gender_of(cid) is None
