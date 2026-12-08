"""RENTERCONSENT harness (07/12/2026). Spec: review-06-12/renter-consent-dac-ta-07-12.md (section 5 «Khanh quyết 07/12»
wins over everything else in that file). Read README.md in this folder first: it lists every contract these tests fix
where the spec leaves a name or a behaviour open.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

World: the CB3 renter world (`rw`: temporary SQLite file, fixed clock Tue 3/11/2026 08:00 Vietnam time, ADMIN =
990001, real HTTP server through the `app` fixture) and the ux_renter_bot Bubble/Renter fakes (user_data kept across
updates like python-telegram-bot). New product modules are reached only through prod(): a missing module is an
AssertionError inside the test, never an ImportError at collection.

The bot is driven like python-telegram-bot would: every update first goes through the consent gate callback
(core.renter_consent_gate.bot_gate). If it raises ApplicationHandlerStop the update ends there; otherwise the group-0
handler runs: on_start / on_text / on_contact / on_media by name, and for a button the CallbackQueryHandler of the
REAL built application (feat_renter.build_application) whose pattern matches the callback_data.
"""
import asyncio
import datetime as dt
import html
import pathlib
import re
import sqlite3
import sys
import types
from contextlib import closing
from html.parser import HTMLParser

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("ux_renter_bot", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b", "cb2a", "kho_public"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cb3_harness import (L, RENTER_TG, SLOTS, T, app, confirm, post_times, prod, rw, stage,  # noqa: E402,F401
                         view, vn_ts)
from cb2a_harness import ADMIN, ROOT  # noqa: E402,F401
from cb2b_harness import buttons  # noqa: E402,F401
from cb_harness import FakeChat, FakeUser  # noqa: E402
from uxr_harness import Bubble, Query, Renter, datas, rows, world  # noqa: E402,F401

# Load the product modules that may hold a clock NOW, at collection (see the CONSENTGATE harness): a module first
# imported inside a test would keep that test's frozen clock. Missing today: ignored here, red inside the tests.
for _name in ("core.renter_consent_gate", "db.renter_consent", "renter.renter_consent_text"):
    try:
        __import__(_name)
    except ImportError:
        pass

FLAG = "RENTER_CONSENT_ENABLED"
LANGS = ("vi", "en", "ru", "zh", "ko")
TG_CODE = {"vi": "vi", "en": "en", "ru": "ru", "zh": "zh-hans", "ko": "ko"}
NEW = 887100          # a renter who never wrote to the bot
TEXT_REF = "RC1@v1"
DRAFT_TABLES = ("renter_drafts", "renter_requests", "renter_contact_share", "renter_consent")

# ---- the approved sentences (spec section 2 + Khanh 07/12: RC1 «số điện thoại» -> «thông tin liên lạc») ----------
RC1 = {
    "vi": "Chào bạn, mình là Ember, trợ lý tìm nhà thuê của TrueNest. Để tìm căn hợp với bạn, mình lưu nhu cầu thuê "
          "bạn gửi, tên Telegram, ngôn ngữ, và thông tin liên lạc nếu bạn nhập. Tin bạn gửi được AI Claude (Anthropic, "
          "Hoa Kỳ) đọc để hiểu nhu cầu. Môi giới nhận nhu cầu của bạn, không kèm thông tin liên lạc; thông tin liên lạc "
          "chỉ được chia cho môi giới khi môi giới xác nhận giờ xem. Bạn xem hoặc xoá hồ sơ bất cứ lúc nào ở «Riêng tư "
          "& hồ sơ». Chi tiết ở Điều khoản sử dụng và Chính sách quyền riêng tư. Bạn bấm «Tôi đồng ý» để bắt đầu.",
    "en": "Hi, I'm Ember, TrueNest's rental assistant. To find homes that fit you, I keep the rental needs you send, "
          "your Telegram name, your language, and your contact details if you enter them. Your messages are read by "
          "the Claude AI (Anthropic, USA) to understand what you need. Agents receive your needs without your contact "
          "details; your contact details go to an agent only when the agent confirms a viewing time. You can see or "
          "delete your profile at any time under «Privacy & profile». Details are in the Terms of use and the Privacy "
          "policy. Tap «I agree» to start.",
}
# ru / zh / ko of RC1: Khanh asked for the same change "tương ứng" but no exact wording was approved; the tests pin
# what must hold (README contract C11) instead of a sentence.
RC1_PHONE_WORD = {"ru": "номер телефона", "zh": "电话号码", "ko": "전화번호"}
RC1_MUST = {"ru": ("Ember", "TrueNest", "Claude", "Anthropic", "«Приватность и профиль»", "«Принимаю»"),
            "zh": ("Ember", "TrueNest", "Claude", "Anthropic", "「隐私与资料」", "「我同意」"),
            "ko": ("Ember", "TrueNest", "Claude", "Anthropic", "「개인정보 및 프로필」", "「동의합니다」")}
RC2 = {"vi": "Tôi đồng ý", "en": "I agree", "ru": "Принимаю", "zh": "我同意", "ko": "동의합니다"}
RC3 = {"vi": "Điều khoản & chính sách", "en": "Terms & privacy", "ru": "Условия и политика", "zh": "条款与隐私政策",
       "ko": "약관 및 개인정보 처리방침"}
RC4 = {"vi": "Bạn bấm «Tôi đồng ý» giúp mình trước, rồi gửi lại tin vừa rồi nhé. Mình chưa lưu tin đó.",
       "en": "Please tap «I agree» first, then send that message again. I haven't kept it.",
       "ru": "Сначала нажмите «Принимаю», затем отправьте сообщение ещё раз. Я его не сохранил.",
       "zh": "请先点击「我同意」，然后重新发送刚才的消息。我没有保存那条消息。",
       "ko": "먼저 「동의합니다」를 누르신 뒤 방금 메시지를 다시 보내 주세요. 그 메시지는 저장하지 않았습니다."}
RC5 = {"vi": "Bạn bấm «Tôi đồng ý» trước giúp mình nhé.", "en": "Please tap «I agree» first.",
       "ru": "Сначала нажмите «Принимаю».", "zh": "请先点击「我同意」。", "ko": "먼저 「동의합니다」를 눌러 주세요."}
RC6 = {"vi": "Cảm ơn bạn đã đồng ý. Bạn đổi ý thì vào «Riêng tư & hồ sơ» xoá hồ sơ bất cứ lúc nào.",
       "en": "Thanks for agreeing. If you change your mind, you can delete your profile under «Privacy & profile» at "
             "any time.",
       "ru": "Спасибо за согласие. Если передумаете, удалите профиль в разделе «Приватность и профиль» в любой момент.",
       "zh": "感谢您的同意。如果改变主意，可随时在「隐私与资料」中删除资料。",
       "ko": "동의해 주셔서 감사합니다. 마음이 바뀌시면 「개인정보 및 프로필」에서 언제든지 프로필을 삭제할 수 있습니다."}
RC8 = {"vi": "TrueNest vừa có Chính sách quyền riêng tư. Để mình tiếp tục gửi căn hợp với yêu cầu của bạn, bạn đọc và "
             "bấm «Tôi đồng ý». Trong lúc chờ, mình tạm dừng gửi căn mới.",
       "en": "TrueNest now has a Privacy policy. To keep sending you homes for your request, please read it and tap "
             "«I agree». Until then, I've paused new homes.",
       "ru": "У TrueNest появилась Политика конфиденциальности. Чтобы я и дальше присылал жильё по вашему запросу, "
             "прочитайте её и нажмите «Принимаю». До этого новые варианты приостановлены.",
       "zh": "TrueNest 已发布隐私政策。为了继续为您的需求推荐房源，请阅读并点击「我同意」。在此之前，我暂停推荐新房源。",
       "ko": "TrueNest에 개인정보 처리방침이 생겼습니다. 요청에 맞는 집을 계속 보내 드리려면 읽어 보시고 「동의합니다」를 "
             "눌러 주세요. 그 전까지 새 매물 전송을 잠시 멈춥니다."}
RC9 = {"vi": "Bạn mở chat với Ember và bấm «Tôi đồng ý» trước giúp mình nhé.",
       "en": "Please open the chat with Ember and tap «I agree» first.",
       "ru": "Откройте чат с Ember и сначала нажмите «Принимаю».", "zh": "请打开与 Ember 的对话，先点击「我同意」。",
       "ko": "Ember 채팅을 열어 먼저 「동의합니다」를 눌러 주세요."}
RC10 = {"vi": "Tôi đồng ý để TrueNest lưu họ tên, số điện thoại và ghi chú này để môi giới hẹn giờ xem căn, theo Chính "
              "sách quyền riêng tư.",
        "en": "I agree that TrueNest keeps this name, phone number and note so the agent can arrange the viewing, as "
              "described in the Privacy policy.",
        "ru": "Я согласен(-на), чтобы TrueNest сохранил это имя, номер телефона и заметку, чтобы риелтор назначил "
              "просмотр, согласно Политике конфиденциальности.",
        "zh": "我同意 TrueNest 按照隐私政策保存此姓名、电话号码和备注，以便经纪人安排看房。",
        "ko": "중개인이 방문 일정을 잡을 수 있도록 TrueNest가 이 이름, 전화번호, 메모를 개인정보 처리방침에 따라 저장하는 데 "
              "동의합니다."}
RC11 = {"vi": "Vui lòng tích ô đồng ý để gửi yêu cầu.", "en": "Please tick the consent box to send the request.",
        "ru": "Отметьте согласие, чтобы отправить запрос.", "zh": "请勾选同意框后再发送请求。",
        "ko": "요청을 보내려면 동의란에 체크해 주세요."}
# Khanh 07/12: RC12 is the policy name as it stands inside RC10; that phrase is the link, no repeated link after it.
RC12 = {"vi": "Chính sách quyền riêng tư", "en": "Privacy policy", "ru": "Политике конфиденциальности",
        "zh": "隐私政策", "ko": "개인정보 처리방침"}
BOT_TABLE = {"RC2": RC2, "RC3": RC3, "RC4": RC4, "RC5": RC5, "RC6": RC6, "RC8": RC8, "RC9": RC9}


# ---- the flag ---------------------------------------------------------------------------------------------------
def _clear_settings_cache():
    from db import settings
    cache = getattr(settings, "_cache", None)
    if isinstance(cache, dict):
        cache.clear()


def _set_flag(rw, value):
    rw.mp.delenv(FLAG, raising=False)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, "
                     "updated_at REAL NOT NULL, updated_by INTEGER NOT NULL)")
        if value:
            conn.execute("INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?, 'true', ?, ?) "
                         "ON CONFLICT(key) DO UPDATE SET value='true'", (FLAG, rw.clock.t, ADMIN))
        else:
            conn.execute("DELETE FROM settings WHERE key=?", (FLAG,))
        conn.commit()
    _clear_settings_cache()


def flag_on(rw):
    _set_flag(rw, True)


def flag_off(rw):
    _set_flag(rw, False)


# ---- the product ------------------------------------------------------------------------------------------------
def gate_module():
    return prod("core.renter_consent_gate")


def gate_fn():
    fn = getattr(gate_module(), "bot_gate", None)
    assert callable(fn), "core.renter_consent_gate.bot_gate is missing"
    return fn


def consent_text(code, lang):
    mod = prod("renter.renter_consent_text")
    fn = getattr(mod, "get", None)
    assert callable(fn), "renter.renter_consent_text.get(code, lang) is missing"
    return fn(code, lang)


_APP = {}


def built_app():
    if "app" not in _APP:
        _APP["app"] = prod("renter.feat_renter").build_application("123456:TEST_TOKEN_for_rconsent")
    return _APP["app"]


def callback_target(data):
    """The callback of the first group>=0 CallbackQueryHandler of the real application whose pattern matches."""
    from telegram.ext import CallbackQueryHandler
    app_ = built_app()
    for group in sorted(g for g in app_.handlers if g >= 0):
        for handler in app_.handlers[group]:
            if isinstance(handler, CallbackQueryHandler):
                pattern = handler.pattern
                if pattern is None or (hasattr(pattern, "match") and pattern.match(data)) or (
                        isinstance(pattern, str) and re.match(pattern, data)):
                    return handler.callback
    return None


class Upd:
    """An Update with the attributes the gates and handlers read."""

    def __init__(self, user, chat, message=None, query=None):
        self.effective_user, self.effective_chat = user, chat
        self.message, self.edited_message, self.callback_query = message, None, query
        self.effective_message = message if message is not None else (query.message if query else None)
        self.update_id = 1
        self.channel_post = self.my_chat_member = self.chat_member = self.inline_query = None


class GatedRenter(Renter):
    """A renter whose every update passes the consent gate first (see module docstring)."""

    def __init__(self, rw, uid=NEW, code="vi", username="ann_rent"):
        super().__init__(rw, uid, TG_CODE.get(code, code), username)
        self.stopped = []          # one bool per update: True = the gate ended it

    def _run(self, fn, update, args=()):
        from telegram.ext import ApplicationHandlerStop
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=self.bot, user_data=self.ud, chat_data={}, bot_data={}, application=None,
                                    args=list(args), job_queue=None)
        start, before = len(self.out), len(self.answers)
        gate = gate_fn()

        async def go():
            try:
                await gate(update, ctx)
            except ApplicationHandlerStop:
                self.stopped.append(True)
                return
            self.stopped.append(False)
            if update.callback_query is not None:
                target = callback_target(update.callback_query.data)
                if target is not None:
                    await target(update, ctx)
                return
            await getattr(prod("renter.feat_renter"), fn)(update, ctx)

        asyncio.run(go())
        self.last_answers = self.answers[before:]
        return self.out[start:]

    def _msg(self, text):
        user = self._user()
        return user, Bubble(self, self.uid, text, user=user)

    def start(self, *args):
        user, msg = self._msg("/start" + ("" if not args else " " + " ".join(args)))
        return self._run("on_start", Upd(user, FakeChat(self.uid), message=msg), args)

    def command(self, name):
        user, msg = self._msg("/" + name)
        fn = {"me": "on_me", "my": "on_my", "cancel": "on_cancel"}[name]
        return self._run(fn, Upd(user, FakeChat(self.uid), message=msg))

    def say(self, words):
        user, msg = self._msg(words)
        return self._run("on_text", Upd(user, FakeChat(self.uid), message=msg))

    def photo(self):
        user, msg = self._msg(None)
        msg.photo = [types.SimpleNamespace(file_id="ph1", file_unique_id="u1", width=10, height=10)]
        return self._run("on_media", Upd(user, FakeChat(self.uid), message=msg))

    def share_contact(self, phone="0900000001"):
        user, msg = self._msg(None)
        msg.contact = types.SimpleNamespace(user_id=self.uid, phone_number=phone, first_name="Ann", last_name=None)
        return self._run("on_contact", Upd(user, FakeChat(self.uid), message=msg))

    def tap(self, bubble, data):
        user = self._user()
        return self._run("on_callback", Upd(user, FakeChat(self.uid), query=Query(self, data, user, bubble)))


# ---- reading -----------------------------------------------------------------------------------------------------
def texts(entries):
    return [e["text"] for e in entries if e.get("text")]


def sent(entries):
    return [e for e in entries if e["kind"] in ("send", "reply")]


def edited(entries):
    return [e for e in entries if e["kind"] == "edit"]


def url_buttons(bubble):
    markup = getattr(bubble, "reply_markup", None)
    return [(b.text, getattr(b, "url", None)) for row in (getattr(markup, "inline_keyboard", None) or [])
            for b in row if getattr(b, "url", None)]


def consent_bubble(entries):
    """The one bot message carrying the rc:ok button."""
    found = [e["bubble"] for e in entries if "rc:ok" in datas(e["bubble"])]
    assert found, f"no message with the rc:ok button; bot said {texts(entries)}"
    return found[-1]


def count_rows(rw, table, uid):
    try:
        return rw.q(f"SELECT COUNT(*) AS n FROM {table} WHERE renter_telegram_id=?", uid)[0]["n"]
    except sqlite3.OperationalError:
        return 0           # the table does not exist: nothing was written


def footprint(rw, uid):
    return {t: count_rows(rw, t, uid) for t in DRAFT_TABLES}


def consent_rows(rw, uid):
    try:
        return rw.q("SELECT * FROM renter_consent WHERE renter_telegram_id=? ORDER BY doc", uid)
    except sqlite3.OperationalError:
        return []


def agree(renter, entries=None):
    """Tap «Tôi đồng ý» on the consent message (from entries, else from a fresh /start)."""
    bubble = consent_bubble(entries if entries is not None else renter.start())
    return renter.tap(bubble, "rc:ok")


# ---- HTML -------------------------------------------------------------------------------------------------------
class Tags(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self._a, self.anchors = [], None, []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "a":
            self._a = [dict(attrs), ""]

    def handle_data(self, data):
        if self._a is not None:
            self._a[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self.anchors.append((self._a[0], self._a[1].strip()))
            self._a = None


def parse(page):
    p = Tags()
    p.feed(page)
    return p


def plain(page):
    return html.unescape(re.sub(r"<[^>]+>", " ", page))
