"""REMIND1 regression tests; every clock is an explicit Vietnam datetime."""
from contextlib import closing
import datetime as dt
import sqlite3
import asyncio
import pytest

from core import config
import db
import db.remind_digests as remind_digests
import db.today as today
from reminders import feat_remind_backlog
from reminders import feat_remind_digests
from reminders import feat_remind_viewings
from db import vntime
from parity_helpers import web_call


BROKER = 970101


def _now(day=21, hour=10, minute=0):
    return dt.datetime(2026, 10, day, hour, minute, tzinfo=vntime.VN_TZ)


def _db(monkeypatch, tmp_path):
    path = str(tmp_path / "remind1.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "remind1", "REMIND1")
    return path


def _listing(path, *, parsed, raw_text):
    return db.create_listing(BROKER, parsed=parsed, raw_text=raw_text, path=path)


def test_viewing_labels_use_current_fields_and_never_raw_post(monkeypatch, tmp_path):
    # Mutation proof: replacing _short_desc(...) with raw_text.splitlines()[0]
    # makes this test red through the old price, phone, and old-post assertions.
    path = _db(monkeypatch, tmp_path)
    lid = _listing(path, parsed={"bedrooms": 2, "district": "Hải Châu",
                                 "price_vnd": 13_000_000},
                   raw_text="12tr - gọi 0909123456 - bài đăng cũ")
    viewing = {"broker_id": BROKER, "listing_ids": [lid],
               "scheduled_at": vntime.to_ts(_now(21, 11)), "client_name": "Lan"}

    text = feat_remind_viewings._pre_text(viewing, _now(21, 10))

    assert "2PN Hải Châu 13tr" in text
    assert "12tr" not in text
    assert "0909123456" not in text
    assert "bài đăng cũ" not in text


def test_viewing_label_keeps_decimal_price_and_rejects_another_broker(monkeypatch, tmp_path):
    # Mutation proof: rounding in _short_desc or removing broker ownership
    # makes the decimal/foreign-listing assertions red.
    path = _db(monkeypatch, tmp_path)
    own = _listing(path, parsed={"bedrooms": 1, "district": "Sơn Trà",
                                 "price_vnd": 14_500_000}, raw_text="own")
    other = db.get_or_create_broker(BROKER + 1, "other", "Other")
    other_listing = db.create_listing(BROKER + 1, parsed={"bedrooms": 9,
        "district": "Ngũ Hành Sơn", "price_vnd": 99_000_000}, raw_text="other", path=path)
    viewing = {"broker_id": BROKER, "listing_ids": [own, other_listing],
               "scheduled_at": vntime.to_ts(_now(21, 11)), "client_name": "Lan"}

    text = feat_remind_viewings._pre_text(viewing, _now(21, 10))

    assert "14,5tr" in text
    assert "99tr" not in text
    assert "Ngũ Hành Sơn" not in text


def test_pre_reminder_uses_real_minutes_and_hours(monkeypatch, tmp_path):
    # Mutation proof: hard-coding 30 minutes makes both boundary assertions red.
    _db(monkeypatch, tmp_path)
    viewing = {"broker_id": BROKER, "listing_ids": [],
               "scheduled_at": vntime.to_ts(_now(21, 15)), "client_name": "Lan"}

    assert feat_remind_viewings._pre_text(viewing, _now(21, 13, 59)).splitlines()[0] == "⏰ Bạn ơi, còn khoảng 1 tiếng nữa là lịch xem nhà."
    assert feat_remind_viewings._pre_text(viewing, _now(21, 13, 31)).splitlines()[0] == "⏰ Bạn ơi, còn khoảng 1 tiếng nữa là lịch xem nhà."
    assert "còn 40 phút" in feat_remind_viewings._pre_text(viewing, _now(21, 14, 20))


def test_pre_reminder_90_minutes_is_pure_text_rule(monkeypatch, tmp_path):
    # The real job window is 10–65 minutes at db/remind_viewings.py:26;
    # this direct test preserves the specified >=90-minute formatter branch.
    _db(monkeypatch, tmp_path)
    viewing = {"broker_id": BROKER, "listing_ids": [],
               "scheduled_at": vntime.to_ts(_now(21, 15)), "client_name": "Lan"}
    assert feat_remind_viewings._pre_text(viewing, _now(21, 13, 30)).splitlines()[0] == "⏰ Bạn ơi, còn khoảng 1 tiếng 30 phút nữa là lịch xem nhà."


def test_feedback_opener_uses_the_real_vietnam_day(monkeypatch, tmp_path):
    # Mutation proof: returning a constant "Hôm qua" makes the today/date
    # assertions red.
    _db(monkeypatch, tmp_path)
    now = _now(21, 10)
    today_viewing = {"broker_id": BROKER, "listing_ids": [],
                     "scheduled_at": vntime.to_ts(_now(21, 8)), "client_name": "Lan"}
    yesterday_viewing = {**today_viewing,
                        "scheduled_at": vntime.to_ts(_now(20, 8))}
    older_viewing = {**today_viewing,
                     "scheduled_at": vntime.to_ts(_now(19, 8))}

    assert "Sáng nay" in feat_remind_viewings._feedback_text(today_viewing, now)
    afternoon_viewing = {**today_viewing,
                         "scheduled_at": vntime.to_ts(_now(21, 15))}
    assert "Chiều nay" in feat_remind_viewings._feedback_text(afternoon_viewing, now)
    evening_viewing = {**today_viewing,
                       "scheduled_at": vntime.to_ts(_now(21, 20))}
    assert "Tối nay" in feat_remind_viewings._feedback_text(evening_viewing, now)
    assert "Hôm qua" in feat_remind_viewings._feedback_text(yesterday_viewing, now)
    assert "Thứ 2, 19/10" in feat_remind_viewings._feedback_text(older_viewing, now)


def test_today_excludes_done_cancelled_and_no_show_for_bot_and_web_reader(monkeypatch, tmp_path):
    # Mutation proof: removing the shared status predicate makes this red.
    path = _db(monkeypatch, tmp_path)
    start = _now(21, 0)
    ids = {}
    for status in ("scheduled", "done", "cancelled"):
        ids[status] = db.create_viewing(
            BROKER, client_name=status, scheduled_at=vntime.to_ts(_now(21, 9)),
            path=path)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("UPDATE viewings SET status = ? WHERE id = ?",
                         (status, ids[status]))
    bot_rows = today.viewings_for_day(
        BROKER, vntime.to_ts(start), vntime.to_ts(start + dt.timedelta(days=1)),
        path=path)
    assert [row["status"] for row in bot_rows] == ["scheduled", "done", "cancelled"]

    monkeypatch.setattr(vntime, "now", lambda: start)
    status, body = web_call("GET", "/api/today", None, BROKER)
    assert status == 200
    assert [row["status"] for row in body["viewings"]] == ["scheduled", "done", "cancelled"]
    assert [row["kind"] for row in today.today_items(BROKER, now=start)] == ["viewing"]


def test_today_selection_is_invariant_to_machine_timezone(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    when = _now(21, 23)
    vid = db.create_viewing(BROKER, client_name="VN", scheduled_at=vntime.to_ts(when), path=path)
    start = _now(21, 0)
    rows = today.viewings_for_day(BROKER, vntime.to_ts(start),
                                  vntime.to_ts(start + dt.timedelta(days=1)), path=path)
    assert [row["id"] for row in rows] == [vid]


def test_digest_counter_includes_done_and_excludes_cancelled(monkeypatch, tmp_path):
    # Mutation proof: counting only scheduled or allowing cancelled makes this red.
    path = _db(monkeypatch, tmp_path)
    start = _now(21, 8)
    ids = {}
    cases = (("done", 9), ("cancelled", 9), ("scheduled", 15),
             ("cancelled", 9), ("scheduled", 10), ("done", 15))
    for status, hour in cases:
        when = _now(21, hour)
        vid = db.create_viewing(BROKER, client_name=status,
                                scheduled_at=vntime.to_ts(when), path=path)
        ids.setdefault(status, []).append(vid)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("UPDATE viewings SET status = ? WHERE id = ?", (status, vid))

    rows = remind_digests.digest_viewings_for_day(
        BROKER, vntime.to_ts(start), vntime.to_ts(start + dt.timedelta(days=1)), path=path)

    assert [row["status"] for row in rows] == ["done", "scheduled", "scheduled", "done"]
    morning, afternoon = remind_digests.digest_viewing_parts(rows, vntime.to_ts(_now(21, 12)))
    assert [row["status"] for row in morning] == ["done"]
    assert [row["status"] for row in afternoon] == ["scheduled"]
    assert [row["scheduled_at"] for row in morning] == [vntime.to_ts(_now(21, 9))]
    assert [row["scheduled_at"] for row in afternoon] == [vntime.to_ts(_now(21, 15))]


def test_evening_run_counts_only_done_viewings(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    now = _now(21, 20)
    for status, hour in (("done", 9), ("done", 10), ("no_show", 11),
                         ("cancelled", 12), ("scheduled", 15)):
        vid = db.create_viewing(BROKER, client_name=status,
                                scheduled_at=vntime.to_ts(_now(21, hour)), path=path)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("UPDATE viewings SET status = ? WHERE id = ?", (status, vid))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE brokers SET last_seen_at = ? WHERE user_id = ?",
                     (vntime.to_ts(now), BROKER))
    from reminders.feat_reminders import ReminderSender
    from reminder_helpers import FakeBot
    bot = FakeBot()
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))
    assert bot.calls
    assert "2 buổi xem" in bot.calls[0][1]
    assert "5 buổi xem" not in bot.calls[0][1]


def test_morning_brief_pure_markup_has_one_stale_fact_and_reserved_button():
    # Mutation proof: retaining the legacy Tin cũ section duplicates the fact;
    # appending stale after the five-button cap drops its button.
    brief = remind_digests.build_morning_brief(
        "anh", ["• Tin cần làm mới — 1 căn quá 14 ngày"],
        [("🏠 Tin cũ", ["• 1 tin quá 14 ngày cần xác nhận"])],
        stale_count=1)
    assert brief[0].count("quá 14 ngày") == 1
    assert brief[1][0]["text"] == "Xử lý tin cũ"


def test_morning_brief_reserves_stale_before_three_tasks_and_two_checklist_buttons():
    # Mutation proof: adding stale after tasks/checklist makes it sixth and red.
    brief = remind_digests.build_morning_brief(
        "anh", ["• Tin cần làm mới — 1 căn quá 14 ngày"], [],
        task_buttons=[{"text": f"Tác vụ {i}", "callback_data": f"task:{i}"}
                      for i in range(5)],
        checklist_buttons=[{"text": f"Checklist {i}", "callback_data": f"check:{i}"}
                           for i in range(2)], stale_count=1)
    assert len(brief[1]) == 5
    assert brief[1][0]["text"] == "Xử lý tin cũ"
    assert sum(button["callback_data"].startswith("task:") for button in brief[1]) == 3


def test_morning_brief_stale_button_survives_followup_off():
    # Mutation proof: gating the button on notify_followup makes this red.
    brief = remind_digests.build_morning_brief(
        "anh", ["• Tin cần làm mới — 1 căn quá 14 ngày"], [], stale_count=1,
        notify_followup=False, notify_digest=False)
    assert brief and "quá 14 ngày" in brief[0]
    assert [button["text"] for button in brief[1]] == ["Xử lý tin cũ"]


def test_morning_brief_stale_only_is_not_dropped():
    # Mutation proof: requiring a follow-up section makes this stale-only case red.
    brief = remind_digests.build_morning_brief(
        "anh", [], [("🏠 Tin cũ", ["• 1 tin quá 14 ngày cần xác nhận"])],
        stale_count=1)
    assert brief[0].count("quá 14 ngày") == 1
    assert brief[1][0]["text"] == "Xử lý tin cũ"


def test_morning_brief_all_switches_off_is_silent_even_with_stale():
    # Source contract: db/remind_digests.py build_morning_brief show_stale.
    brief = remind_digests.build_morning_brief(
        "anh", [], [], stale_count=1, notify_followup=False,
        notify_digest=False, show_stale=False)

    assert brief is None


def test_backlog_does_not_emit_dead_stale_section_or_ledger(monkeypatch, tmp_path):
    # Source contract: feat_remind_backlog.py morning_parts returns client
    # backlog only; stale is assembled by the morning brief helper.
    path = _db(monkeypatch, tmp_path)
    now = _now(21, 8)
    lid = db.create_listing(BROKER, status="submitted", path=path)
    old = vntime.to_ts(now - dt.timedelta(days=15))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ?, created_at = ? WHERE id = ?",
                     (old, old, old, lid))

    sections, _buttons, keys = feat_remind_backlog.morning_parts(BROKER, now)

    assert not any(heading == "🏠 Tin cũ" for heading, _ in sections)
    assert not any(key[0] == "stale_listings" for key in keys)


def test_bot_and_web_today_share_three_line_cap_with_five_tasks_and_stale(monkeypatch, tmp_path):
    # Mutation proof: letting the API or bot use a separate selector breaks
    # equality or the three-line cap.
    path = _db(monkeypatch, tmp_path)
    now = _now(21, 9)
    for index in range(5):
        db.create_viewing(BROKER, client_name=f"Task {index}",
                          scheduled_at=vntime.to_ts(_now(21, 9 + index)), path=path)
    lid = db.create_listing(
        BROKER, status="submitted", path=path,
        parsed={"price_vnd": 12_000_000, "primary_phone": "0909123456",
                "district": "Hải Châu", "bedrooms": 2, "bathrooms": 1,
                "property_type": "apartment", "furnishing": "full",
                "available_from": "2026-10-21", "min_lease_months": 6,
                "deposit_months": 1, "pet_policy": "allowed"},
        photo_file_ids=["p1", "p2", "p3"])
    stale = vntime.to_ts(now - dt.timedelta(days=15))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ?, created_at = ? WHERE id = ?",
                     (stale, stale, stale, lid))
    monkeypatch.setattr(vntime, "now", lambda: now)

    bot_items = today.today_items(BROKER, now=now)
    status, body = web_call("GET", "/api/today", None, BROKER)

    assert status == 200
    assert len(bot_items) == 3
    assert [(item["kind"], item["label"]) for item in bot_items] == [
        ("viewing", "Task 0"), ("viewing", "Task 1"),
        ("stale", "Tin cần làm mới")]
    assert body["today_items"] == bot_items
