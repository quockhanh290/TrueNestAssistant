"""Round MENU contract: the bot landing menu follows the v2 hub."""
from contextlib import closing
import asyncio
import os
import re
import sqlite3
import time

import pytest

from core import config
import db
import db.today as today
from db import vntime
from telegram import MenuButtonWebApp
import bot
from account import feat_menu


BROKER = 720001


def _hub_names():
    source = open("webapp/static/v2/pages-hub.js", encoding="utf-8").read()
    block = source.split("function navRows", 1)[1].split("function dashboardToday", 1)[0]
    return re.findall(r"label: '([^']+)'", block)


def _fixture_db(monkeypatch, tmp_path):
    path = str(tmp_path / "menu.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "menu", "Menu Broker")
    return path


def _reference_now():
    return vntime.to_ts(vntime.now())


def _set_stale(path, listing_id, now_ts):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ? WHERE id = ?",
                     (now_ts - 15 * 86400, now_ts - 15 * 86400, listing_id))


def test_today_items_are_empty_when_no_work(monkeypatch, tmp_path):
    _fixture_db(monkeypatch, tmp_path)
    assert today.today_items(BROKER, now=_reference_now()) == []


def test_today_items_limit_viewings_to_three(monkeypatch, tmp_path):
    _fixture_db(monkeypatch, tmp_path)
    now = vntime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    for hour in (10, 11, 12, 13):
        db.create_viewing(BROKER, client_name=f"Khách {hour}",
                          scheduled_at=vntime.to_ts(now.replace(hour=hour)))

    items = today.today_items(BROKER, now=now)

    # db/today.py:205-210 orders viewings by scheduled_at and takes the first three.
    assert [item["label"] for item in items] == [
        "Khách 10", "Khách 11", "Khách 12"]
    assert all(item["kind"] == "viewing" for item in items)


def test_today_items_add_stale_then_first_followup_and_menu_renders_them(monkeypatch, tmp_path):
    path = _fixture_db(monkeypatch, tmp_path)
    now = vntime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    now_ts = vntime.to_ts(now)
    db.create_viewing(BROKER, client_name="Lan xem căn", scheduled_at=vntime.to_ts(now.replace(hour=10)))
    client_id = db.create_client(BROKER, name="Lan", urgency="urgent",
                                 requirements={"bedrooms": 2, "max_price": "12tr"})
    listing_id = db.create_listing(
        BROKER, status="submitted",
        parsed={"price_vnd": 12_000_000, "primary_phone": "0905123456",
                "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
                "property_type": "apartment", "furnishing": "full",
                "available_from": "2026-11-01", "min_lease_months": 6,
                "deposit_months": 1, "pet_policy": "allowed"},
        photo_file_ids=["p1", "p2", "p3"])
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE clients SET last_contact_at = ? WHERE id = ?",
                     (now_ts - 4 * 86400, client_id))
    _set_stale(path, listing_id, now_ts)

    items = today.today_items(BROKER, now=now)
    lines = feat_menu.today_lines(BROKER)

    assert [(item["kind"], item["label"], item["sub"]) for item in items] == [
        ("viewing", "Lan xem căn", "10:00"),
        ("stale", "Tin cần làm mới", "1 căn quá 14 ngày"),
        ("followup", "Lan", "2PN · <12 tr"),
    ]
    assert lines == [f"• {item['label']} — {item['sub']}" for item in today.today_items(BROKER)]


def test_today_items_skip_cancelled_viewings(monkeypatch, tmp_path):
    path = _fixture_db(monkeypatch, tmp_path)
    now = vntime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    cancelled = db.create_viewing(BROKER, client_name="Đã hủy",
                                  scheduled_at=vntime.to_ts(now.replace(hour=10)))
    db.create_viewing(BROKER, client_name="Vẫn xem",
                      scheduled_at=vntime.to_ts(now.replace(hour=11)))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE viewings SET status = 'cancelled' WHERE id = ?", (cancelled,))

    items = today.today_items(BROKER, now=now)

    assert [item["label"] for item in items] == ["Vẫn xem"]


def test_main_button_names_are_the_v2_home_rows():
    assert [button.text for row in feat_menu.main_menu_keyboard().inline_keyboard
            for button in row] == _hub_names()


def test_each_menu_keyboard_stays_within_round_menu_limits():
    # No exceptions: every keyboard built by this module is capped at 6/3.
    for markup in feat_menu.built_keyboards():
        assert sum(len(row) for row in markup.inline_keyboard) <= 6
        assert all(len(row) <= 3 for row in markup.inline_keyboard)


@pytest.mark.parametrize("ui", ["v2", "v3"])
def test_direct_mini_app_buttons_use_the_v2_routes(monkeypatch, ui):
    # Khanh 27/11: mini app MG chuyen v3 qua cong tac WEBAPP_UI (docs/design/v3-cutover-plan-2026-11-26.md).
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    monkeypatch.setattr(config, "WEBAPP_UI", ui)
    buttons = {button.text: button for row in feat_menu.main_menu_keyboard().inline_keyboard
               for button in row}
    assert buttons["Dashboard"].web_app.url == f"https://mini.example/{ui}/dashboard"
    assert buttons["Hồ sơ"].web_app.url == f"https://mini.example/{ui}/profile"
    assert buttons["Cài đặt"].web_app.url == f"https://mini.example/{ui}/settings"


@pytest.mark.parametrize("ui", ["v2", "v3"])
def test_post_init_sets_short_commands_and_menu_button_despite_an_error(caplog, monkeypatch, ui):
    # Khanh 27/11: nut menu theo cong tac WEBAPP_UI (docs/design/v3-cutover-plan-2026-11-26.md).
    monkeypatch.setattr(config, "WEBAPP_UI", ui)
    class FakeBot:
        def __init__(self):
            self.commands = None
            self.menu_button = None

        async def set_my_commands(self, commands, scope=None, language_code=None, *,
                                  read_timeout=None, write_timeout=None,
                                  connect_timeout=None, pool_timeout=None,
                                  api_kwargs=None):
            self.commands = commands
            raise RuntimeError("commands unavailable")

        async def set_chat_menu_button(self, chat_id=None, menu_button=None, *,
                                       read_timeout=None, write_timeout=None,
                                       connect_timeout=None, pool_timeout=None,
                                       api_kwargs=None):
            self.chat_id = chat_id
            self.menu_button = menu_button

    class FakeApp:
        bot = FakeBot()

    asyncio.run(feat_menu.post_init(FakeApp()))

    assert [command.command for command in FakeApp.bot.commands] == [
        command for command, _ in feat_menu.MENU_COMMANDS]
    assert FakeApp.bot.chat_id is None
    assert isinstance(FakeApp.bot.menu_button, MenuButtonWebApp)
    assert FakeApp.bot.menu_button.web_app.url.endswith(f"/{ui}/")
    assert "Could not set bot commands" in caplog.text


def test_every_menu_callback_reaches_its_intended_real_dispatcher(monkeypatch):
    reached = []

    async def mark(name):
        reached.append(name)

    async def skip_release(*args, **kwargs):
        return None

    async def no_hint(_update, _ctx, _data, run):
        await run()

    monkeypatch.setattr(bot, "_release_steps", skip_release)
    monkeypatch.setattr(bot, "_maybe_show_hint", no_hint)
    monkeypatch.setattr(bot.feat_menu, "show_listings_menu", lambda *a: mark("listings_menu"))
    monkeypatch.setattr(bot.feat_menu, "show_clients_menu", lambda *a: mark("clients_menu"))
    monkeypatch.setattr(bot.feat_intake, "on_new_listing_prompt", lambda *a: mark("new_listing"))
    monkeypatch.setattr(bot.feat_listings, "show_my_listings", lambda *a: mark("listing_list"))
    monkeypatch.setattr(bot.feat_clients, "client_add_start", lambda *a: mark("new_client"))
    monkeypatch.setattr(bot.feat_clients, "show_clients", lambda *a: mark("client_list"))
    monkeypatch.setattr(bot.feat_clients, "show_open_clients", lambda *a: mark("open_clients"))

    class Query:
        def __init__(self, data):
            self.data = data
            self.from_user = type("User", (), {"id": BROKER})()

        async def answer(self):
            return None

    class Update:
        def __init__(self, data):
            self.callback_query = Query(data)
            self.effective_chat = type("Chat", (), {"id": BROKER})()

    ctx = type("Ctx", (), {"user_data": {}})()
    expected = {
        "menu:listings": "listings_menu", "menu:clients:menu": "clients_menu",
        "menu:new": "new_listing", "menu:list:0:s:a": "listing_list",
        "clients:new": "new_client", "menu:clients": "client_list",
        # Hub row "Khách cần căn" (owner approved 05/11, REDESIGN R2b-2).
        "openclients:0": "open_clients",
    }
    callbacks = [button.callback_data for markup in feat_menu.built_keyboards()
                 for row in markup.inline_keyboard for button in row
                 if button.callback_data]
    assert set(callbacks) == set(expected)

    for callback in callbacks:
        asyncio.run(bot.on_callback(Update(callback), ctx))

    assert reached == [expected[callback] for callback in callbacks]
