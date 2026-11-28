"""RENTERMENU 16/11: the renter bot's Menu button and slash-command list.

The Menu button opens the renter hub (/v2/me) for every renter, also a new one with no request yet. Telegram keeps ONE
text for the button (no per-language text), so it is the English word "Menu" (the renter bot's default is English). The
command list is registered per language_code (vi/en/ru/zh/ko) and once without a language as the English default."""
import logging

from telegram import BotCommand, MenuButtonWebApp, WebAppInfo

from core.utils import webapp_url
from core import config

log = logging.getLogger(__name__)

LANGUAGES = ("en", "vi", "ru", "zh", "ko")
BUTTON_TEXT = "Menu"
COMMANDS = {
    "en": (("start", "Find a home"), ("me", "My page")),
    "vi": (("start", "Tìm nhà thuê"), ("me", "Trang chính")),
    "ru": (("start", "Найти жильё"), ("me", "Главная")),
    "zh": (("start", "找房"), ("me", "主页")),
    "ko": (("start", "집 찾기"), ("me", "홈")),
}


def menu_button():
    return MenuButtonWebApp(text=BUTTON_TEXT, web_app=WebAppInfo(url=webapp_url("/me", ui=config.RENTER_WEBAPP_UI)))


async def post_init(application):
    """Set the Menu button and the command lists; one failure never blocks the others or the bot start."""
    bot = application.bot
    try:
        await bot.set_chat_menu_button(menu_button=menu_button())
    except Exception:
        log.exception("Could not set the renter chat menu button")
    for lang in (None,) + LANGUAGES:
        commands = [BotCommand(command, description) for command, description in COMMANDS[lang or "en"]]
        try:
            await bot.set_my_commands(commands, language_code=lang)
        except Exception:
            log.exception("Could not set the renter bot commands (%s)", lang or "default")
