"""DEAL30 (owner 07/11): only a deal whose renter came from TrueNest owes the fee. Old tests that need a fee or a debt
make the deal for a client card with a released TrueNest contact (the state renter_schedule.confirm leaves)."""
import sqlite3
import time
import uuid
from contextlib import closing

from core import config
import db
import db.renter as renter_db


def truenest_client(broker_id, path=None, name="Khach TN"):
    path = path or config.DB_PATH
    renter_db.migrate(path)
    now = time.time()
    rid = "rr:" + uuid.uuid4().hex[:12]
    cid = db.create_client(broker_id, name=name, phone="0977000111", status="new", path=path)
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status,"
                     " created_at, expires_at, contact_channel) VALUES (?,?,?,?,?,?,?,?,?)",
                     (rid, 88000000 + uuid.uuid4().int % 100000, name, "0977000111", "en", "chosen",
                      now - 3600, now + 7 * 86400, "phone"))
        conn.execute("INSERT INTO renter_contact_intents (request_id, broker_id, status, created_at,"
                     " client_id, contact_released_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                     (rid, broker_id, "booked", now - 1800, cid, now - 600, now - 600))
        conn.commit()
    return cid
