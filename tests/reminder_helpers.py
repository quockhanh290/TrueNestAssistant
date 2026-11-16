"""Stable helpers for reminder rounds. Windows has no process tzset support."""
from contextlib import contextmanager
import os

from db import vntime
import db


class FakeBot:
    def __init__(self, failures=None):
        self.failures = failures or {}
        self.calls = []

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, **kw):
        self.calls.append((chat_id, text, reply_markup, parse_mode, kw))
        failure = self.failures.get(chat_id)
        if failure:
            raise failure


def make_now(year, month, day, hour, minute):
    import datetime as dt
    return dt.datetime(year, month, day, hour, minute, tzinfo=vntime.VN_TZ)


def create_broker(path, user_id=1001):
    return db.get_or_create_broker(user_id, path=path)


def create_client(path, broker_id, now):
    client_id = db.create_client(broker_id, name="Test client", path=path)
    _set_updated_at(path, "clients", client_id, vntime.to_ts(now))
    return client_id


def create_listing(path, broker_id, now):
    listing_id = db.create_listing(broker_id, raw_text="Test listing", path=path)
    _set_updated_at(path, "tg_listings", listing_id, vntime.to_ts(now))
    return listing_id


def create_viewing(path, broker_id, now, client_id=None):
    viewing_id = db.create_viewing(broker_id, client_id=client_id,
                                   scheduled_at=vntime.to_ts(now), path=path)
    fixed_at = vntime.to_ts(make_now(2026, 10, 31, 12, 0))
    _set_updated_at(path, "viewings", viewing_id, fixed_at,
                    created_at=fixed_at)
    return viewing_id


def _set_updated_at(path, table, row_id, timestamp, created_at=None):
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(path)) as conn, conn:
        if created_at is None:
            conn.execute("UPDATE " + table + " SET updated_at = ? WHERE id = ?",
                         (timestamp, row_id))
        else:
            conn.execute("UPDATE " + table +
                         " SET created_at = ?, updated_at = ? WHERE id = ?",
                         (created_at, timestamp, row_id))


@contextmanager
def host_timezone_edmonton():
    old = os.environ.get("TZ")
    if hasattr(__import__("time"), "tzset"):
        os.environ["TZ"] = "America/Edmonton"
        __import__("time").tzset()
    try:
        yield
    finally:
        if hasattr(__import__("time"), "tzset"):
            if old is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old
            __import__("time").tzset()
