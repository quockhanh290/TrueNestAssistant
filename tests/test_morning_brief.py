from contextlib import closing
import asyncio
import datetime as dt
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

import pytest

from core import config
import db
from reminders import feat_remind_backlog
from reminders import feat_remind_digests
from reminders import feat_remind_viewings
from reminders import feat_reminders
import db.today as today
from db import vntime
from reminders.feat_reminders import ReminderSender
from reminder_helpers import FakeBot, create_broker, create_client, create_viewing, make_now


def _setup(tmp_path, monkeypatch, broker=501):
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = str(tmp_path / "morning.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    now = make_now(2026, 10, 18, 8, 0)
    create_broker(path, broker)
    client = create_client(path, broker, now - dt.timedelta(days=5))
    with closing(sqlite3.connect(path)) as conn, conn:
        old = vntime.to_ts(now - dt.timedelta(days=5))
        conn.execute("UPDATE clients SET last_contact_at = ?, created_at = ? WHERE id = ?", (old, old, client))
    create_viewing(path, broker, now.replace(hour=10), client)
    listing = db.create_listing(
        broker, status="uncertain",
        parsed={"price_vnd": 12_000_000, "primary_phone": "0905123456",
                "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
                "property_type": "apartment", "furnishing": "full",
                "available_from": "2026-11-01", "min_lease_months": 6,
                "deposit_months": 1, "pet_policy": "allowed"},
        photo_file_ids=["p1", "p2", "p3"])
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?", (vntime.to_ts(now - dt.timedelta(days=15)), listing))
    return now


def _run(bot, now):
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))


def test_everything_on_is_one_message_and_later_ticks_do_not_send(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    bot = FakeBot()
    ctx = type("Ctx", (), {"bot": bot})()
    for minute in range(7 * 60, 11 * 60, 5):
        asyncio.run(feat_reminders.reminder_tick(
            ctx, now.replace(hour=minute // 60, minute=minute % 60)))
    assert len(bot.calls) == 1


def test_morning_window_is_0800_inclusive_and_1100_exclusive(tmp_path, monkeypatch):
    before = _setup(tmp_path / "before", monkeypatch)
    bot = FakeBot()
    _run(bot, before.replace(hour=7, minute=59))
    assert not bot.calls
    inside = _setup(tmp_path / "inside", monkeypatch)
    _run(bot, inside.replace(hour=10, minute=59))
    assert len(bot.calls) == 1
    after = _setup(tmp_path / "after", monkeypatch)
    _run(bot, after.replace(hour=11))
    assert len(bot.calls) == 1


def test_each_switch_removes_only_its_part_and_all_off_is_silent(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    db.set_notify_pref(501, "notify_digest", False)
    bot = FakeBot()
    _run(bot, now)
    assert "Hôm nay:" in bot.calls[0][1]
    assert "Tin cần làm mới" in bot.calls[0][1]
    assert "Việc khách hàng:" in bot.calls[0][1]
    now2 = _setup(tmp_path / "second", monkeypatch)
    db.set_notify_pref(501, "notify_followup", False)
    bot2 = FakeBot()
    _run(bot2, now2)
    assert "Hôm nay:" in bot2.calls[0][1] and "Việc khách hàng:" not in bot2.calls[0][1]
    assert "Tin cần làm mới" in bot2.calls[0][1]
    now3 = _setup(tmp_path / "third", monkeypatch)
    db.set_notify_pref(501, "notify_digest", False)
    db.set_notify_pref(501, "notify_followup", False)
    bot3 = FakeBot()
    _run(bot3, now3)
    assert bot3.calls == []


def test_followup_off_has_no_task_lines_buttons_or_task_ledger(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    db.set_notify_pref(501, "notify_followup", False)
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 1
    assert "Việc khách hàng:" not in bot.calls[0][1]
    callbacks = [b.callback_data for row in bot.calls[0][2].inline_keyboard for b in row if b.callback_data]
    assert not any(value.startswith(("client:", "send2client:", "mresp:")) for value in callbacks)
    assert "stale:more:0" in callbacks
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM reminder_log WHERE kind IN ('client_backlog', 'stale_listings')").fetchone()[0] == 0


def test_deferred_tasks_are_in_the_merged_morning_brief(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    db.add_checklist_item(501, "call", "client:later", "Gọi lại khách để mai")
    bot = FakeBot()
    _run(bot, now)
    assert "Việc để lại từ hôm qua:" in bot.calls[0][1]
    assert "Gọi lại khách để mai" in bot.calls[0][1]


def test_client_button_names_match_line_and_client_is_listed_once(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    db.set_notify_pref(501, "notify_digest", False)
    bot = FakeBot()
    _run(bot, now)
    text, markup = bot.calls[0][1:3]
    assert text.count("Khách mới Test client") == 1
    labels = [button.text for row in markup.inline_keyboard for button in row]
    # BTNFIT: nut danh so "n. Gui", dong tuong ung trong tin bat dau bang cung so "n. ".
    assert "1. Khách mới Test client" in text
    assert "1. Gửi" in labels


def test_viewing_line_has_no_dangling_separator_without_listing_area(monkeypatch):
    monkeypatch.setattr(today, "today_items", lambda *_args, **_kwargs: [{
        "label": "Lan", "sub": "10:00 · —", "target": "/viewings",
    }])
    line = feat_remind_digests._today_lines(501, make_now(2026, 10, 18, 8, 0))[0]
    assert " · —" not in line and not line.endswith(" —")


def test_html_escapes_client_names_in_the_brief(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE clients SET name = ? WHERE broker_id = 501", ("A <& B",))
    db.set_notify_pref(501, "notify_digest", False)
    bot = FakeBot()
    _run(bot, now)
    assert "A &lt;&amp; B" in bot.calls[0][1]
    assert "A <& B" not in bot.calls[0][1]


def test_nothing_to_say_is_silent_and_viewing_reminders_stay_separate(tmp_path, monkeypatch):
    path = str(tmp_path / "empty.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    now = make_now(2026, 10, 18, 8, 0)
    create_broker(path, 502)
    morning = FakeBot()
    _run(morning, now)
    assert morning.calls == []
    db.set_notify_pref(502, "notify_viewing", True)
    viewing_id = create_viewing(path, 502, now.replace(hour=10), client_id=None)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE viewings SET created_at = ? WHERE id = ?",
                     (vntime.to_ts(now.replace(hour=9)), viewing_id))
    viewing = FakeBot()
    # VIEWRULES2 (30/11): the one broker reminder goes 5-30 minutes before the viewing (no 1-hour message any more).
    asyncio.run(feat_remind_viewings.run(ReminderSender(viewing), now.replace(hour=9, minute=35)))
    assert len(viewing.calls) == 1 and viewing.calls[0][0] == 502


@pytest.mark.parametrize("ui", ["v2", "v3"])
def test_today_matches_shared_items_and_buttons_have_six_three_limits(tmp_path, monkeypatch, ui):
    # Khanh 27/11: nut Dashboard theo cong tac WEBAPP_UI (docs/design/v3-cutover-plan-2026-11-26.md).
    monkeypatch.setattr(config, "WEBAPP_UI", ui)
    now = _setup(tmp_path, monkeypatch)
    bot = FakeBot()
    _run(bot, now)
    text, markup = bot.calls[0][1:3]
    expected = [
        "• Test client — 10:00",
        "• Tin cần làm mới — 1 căn quá 14 ngày",
        "• Test client — 5 ngày chưa cập nhật",
    ]
    assert all(line in text for line in expected)
    buttons = [button for row in markup.inline_keyboard for button in row]
    assert len(buttons) <= 6 and all(len(row) <= 3 for row in markup.inline_keyboard)
    dashboard = next(button for button in buttons if button.text == "Dashboard")
    assert dashboard.web_app.url.endswith(f"/{ui}/dashboard")


def _registered_routes(ui):
    """Routes registered by the scripts that webapp/static/<ui>/index.html really loads."""
    index = Path(f"webapp/static/{ui}/index.html").read_text(encoding="utf-8")
    scripts = re.findall(r'src="/static/([^"?#]+\.js)', index)
    route_text = "\n".join(Path("webapp/static", name).read_text(encoding="utf-8") for name in scripts)
    return re.findall(r"App\.route\(\s*['\"]([^'\"]+)", route_text)


@pytest.mark.parametrize("ui", ["v2", "v3"])
def test_all_web_app_buttons_use_registered_mini_app_routes(tmp_path, monkeypatch, ui):
    # Khanh 27/11: bang route lay tu index.html cua tien to dang bat (WEBAPP_UI), khong chi v2
    # (docs/design/v3-cutover-plan-2026-11-26.md).
    monkeypatch.setattr(config, "WEBAPP_UI", ui)
    now = _setup(tmp_path, monkeypatch)
    start, noon, end = feat_remind_digests._bounds(now)
    built = [feat_remind_digests._morning(501, now, start, noon, end),
             feat_remind_digests._midday(501, now.replace(hour=12), start, noon, end),
             feat_remind_digests._evening(501, now.replace(hour=21), start, noon, end)]
    urls = [button.web_app.url for item in built if item
            for row in item[1].inline_keyboard for button in row if button.web_app]
    routes = _registered_routes(ui)
    assert urls and routes
    for url in urls:
        raw = urlparse(url).path
        assert raw.startswith(f"/{ui}/") or raw == f"/{ui}", url
        path = raw.removeprefix(f"/{ui}") or "/"
        assert any(re.fullmatch(route.replace(":id", "[^/]+"), path)
                   for route in routes), (ui, url)


def test_eighty_task_lines_remain_text_with_capped_buttons(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    lines = [f"{i}. task {i} " + ("chi tiết " * 8) for i in range(1, 81)]
    buttons = [feat_remind_backlog.InlineKeyboardButton(f"b{i}", callback_data=f"client:{i}:0:a:a") for i in range(80)]
    monkeypatch.setattr(feat_remind_backlog, "morning_parts", lambda *_: ([("📌 Việc khách hàng", lines)], buttons, []))
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 1
    text, markup = bot.calls[0][1:3]
    assert lines[0] in text and lines[1] in text and "80. task 80" not in text
    assert len(text) < 4096
    assert "… và " in text and "việc khác" in text
    assert "Hôm nay:" in text
    assert len([b for row in markup.inline_keyboard for b in row]) <= 6
    assert all(len(row) <= 3 for row in markup.inline_keyboard)
    assert any(button.text == "Dashboard" and button.web_app for row in markup.inline_keyboard for button in row)


def test_second_tick_same_day_is_silent(tmp_path, monkeypatch):
    now = _setup(tmp_path, monkeypatch)
    bot = FakeBot()
    _run(bot, now)
    _run(bot, now.replace(minute=5))
    assert len(bot.calls) == 1
