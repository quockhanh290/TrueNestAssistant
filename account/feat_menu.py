"""The compact bot landing menu, aligned with the v2 hub."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import logging

from telegram import (BotCommand, InlineKeyboardButton, InlineKeyboardMarkup,
                      MenuButtonWebApp, WebAppInfo)

import config
from db import today
from utils import webapp_url


log = logging.getLogger("linh")


# The one list behind the Telegram command menu and the "Lệnh:" line of /help. /start is not listed
# (it still works); admin, test and flow commands stay out.
MENU_COMMANDS = [
    ("menu", "Mở menu chính"),
    ("clients", "Khách của tôi"),
    ("viewings", "Lịch xem nhà"),
    ("premium", "Gói và nâng cấp"),
    ("thongbao", "Cài đặt thông báo"),
    ("help", "Hướng dẫn"),
]


def help_command_line():
    """The "Lệnh: /menu · /clients ..." line of /help, built from MENU_COMMANDS."""
    return "Lệnh: " + " · ".join("/" + command for command, _ in MENU_COMMANDS)


def _app_button(label, path):
    return InlineKeyboardButton(label, web_app=WebAppInfo(url=webapp_url(path)))


def main_menu_keyboard(broker_id=None):
    """The five navigation labels and order come from the v2 hub."""
    rows = [
        [_app_button("Dashboard", "/dashboard")],
        [InlineKeyboardButton("Quản lý căn", callback_data="menu:listings"),
         InlineKeyboardButton("Quản lý khách", callback_data="menu:clients:menu")],
        [_app_button("Hồ sơ", "/profile"), _app_button("Cài đặt", "/settings")],
    ]
    if broker_id:
        for item in today.today_items(broker_id):
            if item.get("kind") == "missing_info":
                listing_id = item.get("listing_id")
                field = item.get("field")
                if listing_id and field:
                    callback = (f"addphoto:{listing_id}:0:s:a" if field == "photos"
                                else f"editfield:{listing_id}:{field}:0:s:a")
                    rows.insert(1, [InlineKeyboardButton(
                        item["label"], callback_data=callback)])
                break
    return InlineKeyboardMarkup(rows)


def listings_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Nhập căn", callback_data="menu:new"),
         InlineKeyboardButton("Danh sách căn", callback_data="menu:list:0:s:a")],
        [_app_button("Mở Quản lý căn", "/listings")],
    ])


def clients_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Thêm khách", callback_data="clients:new"),
         InlineKeyboardButton("Danh sách khách", callback_data="menu:clients")],
        [InlineKeyboardButton("Khách cần căn", callback_data="openclients:0")],
        [_app_button("Mở Quản lý khách", "/clients")],
    ])


def built_keyboards():
    """All keyboards this module can build; kept explicit for the UI gate."""
    return (main_menu_keyboard(), listings_menu_keyboard(), clients_menu_keyboard())


def today_lines(broker_id):
    """Render the shared hub items without making any selection decision."""
    items = today.today_items(broker_id)
    return [f"• {item['label']}" + (f" — {item['sub']}" if item["sub"] else "")
            for item in items] or ["• Hôm nay chưa có việc cần xử lý."]


def menu_text(broker_id):
    return "Hôm nay\n" + "\n".join(today_lines(broker_id))


async def show_listings_menu(update, ctx):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("Quản lý căn", reply_markup=listings_menu_keyboard())


async def show_clients_menu(update, ctx):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("Quản lý khách", reply_markup=clients_menu_keyboard())


async def post_init(application):
    """Register the compact command list and the persistent Mini App entry."""
    commands = [BotCommand(command, description) for command, description in MENU_COMMANDS]
    try:
        await application.bot.set_my_commands(commands)
    except Exception:
        log.exception("Could not set bot commands")
    try:
        await application.bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="Menu", web_app=WebAppInfo(url=webapp_url())))
    except Exception:
        log.exception("Could not set chat menu button")
