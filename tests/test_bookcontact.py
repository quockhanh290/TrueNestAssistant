"""BOOKCONTACT (02/12): khách tự đặt lịch xem qua link /s/ là đã liên lạc -> dòng sáng
"đã hơn 3 ngày chưa được liên lạc" bỏ qua khách có lịch xem chưa huỷ tạo sau lần liên lạc cuối."""
from contextlib import closing
import sqlite3

from core import config
import db
from db import remind_backlog
from reminder_helpers import create_broker

NOW = 1_800_000_000.0
DAY = 86400.0


def _seed(tmp_path, monkeypatch):
    path = tmp_path / "bc.db"
    monkeypatch.setattr(config, "DB_PATH", str(path))
    db.init_db(); create_broker(str(path), 601)
    with closing(sqlite3.connect(path)) as conn, conn:
        for cid in ("cli:booked", "cli:cancelled", "cli:silent", "cli:old_viewing"):
            conn.execute("INSERT INTO clients (id, broker_id, name, status, urgency, viewed_listings, sent_listings, "
                         "client_choice, created_at, updated_at, last_contact_at) VALUES (?, 601, ?, 'new', 'normal', "
                         "'[]', '[]', '', ?, ?, ?)", (cid, cid, NOW - 9 * DAY, NOW - 9 * DAY, NOW - 6 * DAY))
        for vid, cid, status, created in (("vw:1", "cli:booked", "scheduled", NOW - 4 * DAY),
                                          ("vw:2", "cli:cancelled", "cancelled", NOW - 4 * DAY),
                                          ("vw:3", "cli:old_viewing", "done", NOW - 8 * DAY)):
            conn.execute("INSERT INTO viewings (id, broker_id, client_id, client_name, listing_id, scheduled_at, status, "
                         "created_at, updated_at) VALUES (?, 601, ?, '', 'L1', ?, ?, ?, ?)",
                         (vid, cid, created + DAY, status, created, created))


def test_stale_line_skips_only_clients_who_booked_after_last_contact(tmp_path, monkeypatch):
    _seed(tmp_path, monkeypatch)
    from db import today
    stale = today.followup_clients_for(601, limit=None, now=NOW)
    assert sorted(c["id"] for c in stale) == ["cli:booked", "cli:cancelled", "cli:old_viewing", "cli:silent"]
    kept = remind_backlog.drop_clients_booked_since_contact(601, stale)
    assert sorted(c["id"] for c in kept) == ["cli:cancelled", "cli:old_viewing", "cli:silent"]
