from contextlib import closing
import pytest
import asyncio
import sqlite3

import db
from reminders.feat_reminders import ReminderSender
from reminder_helpers import FakeBot, create_broker, make_now


def test_a_broker_with_no_row_gets_new_prefs_on(tmp_path):
    path = str(tmp_path / "prefs.db")
    db.init_db(path)
    prefs = db.get_notify_prefs(999999, path=path)
    for key in ("notify_viewing", "notify_digest", "notify_followup"):
        assert prefs[key] is True


def test_pages_more_contains_new_preference_descriptions():
    text = open("webapp/static/v2/pages-more.js", encoding="utf-8").read()
    keys = ["notify_viewing", "notify_digest", "notify_followup"]
    assert keys
    assert all(key in text for key in keys)


@pytest.mark.parametrize("pref", ["notify_viewing", "notify_digest", "notify_followup"])
def test_a_disabled_reminder_preference_sends_nothing_and_is_recorded(tmp_path, monkeypatch, pref):
    path = str(tmp_path / (pref + ".db"))
    db.init_db(path)
    create_broker(path, 100)
    db.set_notify_pref(100, pref, False, path=path)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    bot = FakeBot()
    result = asyncio.run(ReminderSender(bot).send("x", 100, [(pref, "w")], "hello",
                                                   pref=pref, now=make_now(2026, 10, 18, 10, 0)))
    assert result == "skipped_pref"
    assert not bot.calls
    with closing(sqlite3.connect(path)) as conn, conn:
        assert conn.execute("SELECT status FROM reminder_log").fetchone()[0] == "skipped_pref"


def test_web_preferences_labels_match_bot_labels(tmp_path, monkeypatch):
    """GET /api/notify/prefs lấy nhãn từ nguồn chung của bot, đủ bảy khoá của bot (notify_news chỉ có ở web, N1-fix)."""
    path = str(tmp_path / "prefs-api.db")
    db.init_db(path)
    create_broker(path, 100)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    from webapp.api_clients_deals import get_notify_prefs_api

    payload, status = get_notify_prefs_api(100)
    assert status == 200
    got = {item["key"]: item["label"].lstrip("🎯📉🎁📅📰🔔 ")
           for item in payload["prefs"] if item["key"] != "notify_news"}
    expected_keys = {"notify_match", "notify_quality", "notify_trial", "notify_booking",
                     "notify_viewing", "notify_digest", "notify_followup",
                     # PILOTBUG 06/12: tuỳ chọn thật của môi giới (nút «Tắt thông báo này» của tin nhắc 1/3/7 tắt nó,
                     # bật lại ở /thongbao của bot hoặc Cài đặt → Thông báo), nhãn chung «Nhắc việc dùng thử».
                     "notify_pilot"}
    assert set(got) == expected_keys == set(db.NOTIFY_PREFS)
    assert got == db.NOTIFY_PREF_LABELS
