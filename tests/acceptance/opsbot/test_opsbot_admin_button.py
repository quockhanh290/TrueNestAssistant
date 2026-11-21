"""OPSBOT spec 3.1: the ops bot opens the Quản trị mini app with a web_app button.

RED on main (reason): ops_bot.py has no cmd_admin, no Config.admin_urls, no /admin in help or build_app.
"""
import asyncio
import re

import pytest

from opsbot_harness import OPS_SRC, load_ops_bot, ops_update

ADMIN = 4242
PROD = "https://tn.example.vn/v2/admin"
STAGING = "https://staging.tn.example.vn/v2/admin"


@pytest.fixture
def ob():
    return load_ops_bot()


def _cmd(ob):
    if not hasattr(ob, "cmd_admin"):
        pytest.fail("ops_bot.cmd_admin chưa có (OPSBOT spec 3.1)")
    return ob.cmd_admin


def _buttons(markup):
    return [(b.text, b.web_app.url if b.web_app else None) for row in markup.inline_keyboard for b in row]


def test_admin_command_shows_one_web_app_button_per_configured_url(ob):
    ob.CFG = ob.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPS_ADMIN_URL": PROD, "OPS_ADMIN_URL_STAGING": STAGING})
    u = ops_update(ADMIN)
    asyncio.run(_cmd(ob)(u, None))
    text, markup = u.message.replies[-1]
    assert text == "Mở trang Quản trị:"
    assert _buttons(markup) == [("Quản trị", PROD), ("Quản trị bản thử", STAGING)]


def test_admin_command_without_url_explains_what_is_missing(ob):
    ob.CFG = ob.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN)})
    u = ops_update(ADMIN)
    asyncio.run(_cmd(ob)(u, None))
    text, markup = u.message.replies[-1]
    assert text == "Chưa cấu hình địa chỉ trang Quản trị (OPS_ADMIN_URL)."
    assert markup is None


def test_non_https_urls_are_dropped(ob):
    cfg = ob.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPS_ADMIN_URL": "http://tn.example.vn/v2/admin"})
    assert tuple(getattr(cfg, "admin_urls", ("missing",))) == ()


def test_strangers_get_nothing(ob):
    ob.CFG = ob.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPS_ADMIN_URL": PROD})
    u = ops_update(999)
    asyncio.run(_cmd(ob)(u, None))
    assert u.message.replies == []


def test_admin_is_registered_and_listed_in_help(ob):
    src = OPS_SRC.read_text(encoding="utf-8")
    assert re.search(r'\(\s*"admin"\s*,\s*cmd_admin\s*\)', src), "build_app chưa đăng ký /admin"
    ob.CFG = ob.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN)})
    u = ops_update(ADMIN)
    asyncio.run(ob.cmd_help(u, None))
    assert "/admin" in u.message.replies[-1][0]


def test_ops_bot_still_does_not_import_the_truenest_app():
    src = OPS_SRC.read_text(encoding="utf-8")
    for mod in ("core", "db", "tgkit", "webapp", "account"):
        assert not re.search(rf"^\s*(?:from|import)\s+{mod}\b", src, re.M), mod
