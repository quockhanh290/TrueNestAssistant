"""Khanh 04/12: the one-off grace reminders go only to real brokers (user_id > 0), never to fake or test accounts."""
import json
import sqlite3
from contextlib import closing

from db import consent
from db.core import init_db


def test_grace_notices_skip_non_positive_broker_ids(tmp_path):
    db = str(tmp_path / "t.db")
    init_db(db)
    with closing(sqlite3.connect(db)) as conn:
        for uid in (-5, 0, 7001):
            conn.execute("INSERT INTO brokers (user_id, created_at, updated_at) VALUES (?, 100, 100)", (uid,))
        conn.commit()
    consent._schedule_grace_notices(1000.0, db)
    with closing(sqlite3.connect(db)) as conn:
        rows = conn.execute("SELECT payload FROM outbox_notifications WHERE ntype='consent_grace'").fetchall()
    ids = sorted(json.loads(r[0])["broker_id"] for r in rows)
    assert ids == [7001, 7001]
