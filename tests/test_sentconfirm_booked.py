"""SENTCONFIRM (chủ dự án duyệt 02/12): câu xác nhận sau [Đã gửi cho khách] khi có link /s/, và lời nhắc 2 ngày
"chưa biết khách chọn căn nào" bỏ qua khách đã tự đặt lịch xem qua link."""
from contextlib import closing
import json
import sqlite3

from core import config
import db
from broker_clients.feat_sendclient import sent_confirm_text
from db import remind_backlog
from reminder_helpers import create_broker

NOW = 1_800_000_000.0
DAY = 86400.0


def test_with_link_the_broker_is_told_the_client_books_herself():
    assert sent_confirm_text(1, "Emma Wilson", "chị", "anh", True) == (
        "Em đã ghi gửi 1 căn cho <b>Emma Wilson</b> ✓. Chị ấy mở link đặt lịch xem là em báo anh ngay. "
        "Nếu chị ấy trả lời qua Zalo hay WhatsApp, anh bấm [Khách đã chọn căn] để ghi lại.")


def test_without_link_the_old_sentence_stays():
    assert sent_confirm_text(2, "chị Lan", "chị", "anh", False) == (
        "Em đã ghi gửi 2 căn cho <b>chị Lan</b> ✓. Khi chị ấy trả lời, anh bấm [Khách đã chọn căn]. "
        "Em sẽ nhắc lại sau 2 ngày.")


def _seed(tmp_path, monkeypatch):
    path = tmp_path / "sc.db"
    monkeypatch.setattr(config, "DB_PATH", str(path))
    db.init_db(); create_broker(str(path), 501)
    sent = json.dumps([{"id": "L1", "sent_at": NOW - 5 * DAY}])
    with closing(sqlite3.connect(path)) as conn, conn:
        for cid in ("cli:booked", "cli:silent", "cli:cancelled", "cli:old_viewing"):
            conn.execute("INSERT INTO clients (id, broker_id, name, status, urgency, viewed_listings, sent_listings, "
                         "client_choice, created_at, updated_at, last_contact_at) VALUES (?, 501, ?, 'new', 'normal', "
                         "'[]', ?, '', ?, ?, ?)", (cid, cid, sent, NOW - 9 * DAY, NOW - 9 * DAY, NOW - 9 * DAY))
        for vid, cid, status, created in (("vw:1", "cli:booked", "scheduled", NOW - 4 * DAY),
                                          ("vw:2", "cli:cancelled", "cancelled", NOW - 4 * DAY),
                                          ("vw:3", "cli:old_viewing", "done", NOW - 8 * DAY)):
            conn.execute("INSERT INTO viewings (id, broker_id, client_id, client_name, listing_id, scheduled_at, status, "
                         "created_at, updated_at) VALUES (?, 501, ?, '', 'L1', ?, ?, ?, ?)",
                         (vid, cid, created + DAY, status, created, created))


def test_reminder_skips_only_clients_who_booked_after_the_last_send(tmp_path, monkeypatch):
    _seed(tmp_path, monkeypatch)
    ids = sorted(r["id"] for r in remind_backlog.clients_awaiting_choice(501, NOW - 2 * DAY))
    assert ids == ["cli:cancelled", "cli:old_viewing", "cli:silent"], ids
