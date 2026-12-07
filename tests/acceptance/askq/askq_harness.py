"""ASKQ acceptance harness (07/12/2026): «Hỏi thêm về căn» on the Ember mini app home detail screen.

Spec: review-06-12/askq-dac-ta-07-12.md (bản 2). Copy and the 390px mock approved by the owner 07/12, with these
decisions over the spec: (a) once the viewing is booked the block is gone, C14/C14b are not used; (b) an AI-translated
answer carries the label vi «Đã dịch tự động» / en «Auto-translated» (ko/zh/ru not approved yet, not locked);
(c) C05 only flashes after sending (not locked as a lasting state); (d) quick questions are one horizontal row (not
locked here); (e) broker nudge 2 h, ops 6 h, expiry 48 h; caps 3 waiting + 10 per day per renter request; answers go
to the renter at night too; the broker sees a needs summary only, no renter name/number before booking.

ACCEPTANCE FILE: written before any code (round 0, Opus). The coder must not edit, rename, skip or xfail anything in
this folder; change product code only. If a test looks wrong, stop and report file:line and the reason.

Worlds come from the CB3 harness (temporary SQLite file, ONE fake clock Tue 3/11/2026 08:00 VN that time.time, _now and
vntime read, fake bots, a real threaded webapp.server, renter initData signed with the Ember token). New here:
- DaisyBot: the broker bot double. Every message it sends (send_message, or reply_text on a message it received) gets
  a fresh message_id, so a broker's reply can point at it like Telegram's reply_to_message does.
- broker text goes through bot.on_text (the spec puts the ASKQ hook at the head of on_text, bot.py:1192);
  button taps go through the CallbackQueryHandler that bot.main() registers for that callback data (read from a fake
  Application, the way tests/acceptance/menufix does), so a dedicated pattern handler and on_callback both work.
- the AI double replaces ai.translate._anthropic (the provider behind ai.translate.translate, spec section 4: reuse
  that function, no new AI caller). Every call is recorded; a reply of None is "AI failed".
- ops messages are what tgkit.admin_notify really sends (its _post) plus anything a bot sends to the admin chat.

CONTRACT the tests read (names fixed by the spec, or chosen here where the spec gives none; see README.md):
- GET  /api/renter/offers/<rid>/home/<key> -> body["home"]["askq"] = {"on": bool, "items": [...], "pending": int,
  "quick": [6 dicts {"preset": "Q1".."Q6", "answer": str|None}, ...]}. Status words a renter reads for one question
  (C06, C12, C13, C16, C18, C21, the «Auto-translated» label) are inside that question's item; screen copy may be in
  body["texts"] or in askq.
- POST /api/renter/offers/<rid>/home/<key>/ask body {"preset": "Q1".."Q6"|null, "text": str|null}
  -> 200 {"ok": true, "item": {...}}; errors {"error": code} with the spec codes and statuses.
- GET  /api/renter/offers/<rid>/home/<key>/ask -> 200 (the poll of section 1.6).
- table renter_questions with the columns of spec section 2; db.contact_guard.find_contact(text) -> reason | None.
"""
import asyncio
import importlib
import itertools
import json
import pathlib
import re
import sqlite3
import sys
import types
from contextlib import closing
from urllib.parse import unquote

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_ACC = _HERE.parent
for sub in ("cb3", "kho", "contactlog", "clientbot", "compare", "reqedit", "cb2b", "cb2a"):
    p = str(_ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import (  # noqa: E402,F401
    BROKER_TOKEN, CONTACT, H, L, M, NAMES, OTHER_TG, PHONES, RENTER_NAME, RENTER_PHONE, RENTER_SECRETS, RENTER_TG,
    SALE_TOKEN, SLOTS, T, app, booked, confirm, leaks, need, page_of, pick_homes, post_times, prod, run, rw,
    stage, vn_ts,
)
from cb2a_harness import ADMIN, DAY, HOUR  # noqa: E402,F401
from compare_harness import expire  # noqa: E402,F401

HOME = "/api/renter/offers/{rid}/home/{key}"

# ---- approved copy (spec section 5, owner 07/12) ----------------------------------------------------------------
C = {
    "C01": {"vi": "Hỏi thêm về căn", "en": "Ask about this home"},
    "C02": {"vi": "Chọn câu hỏi hoặc tự gõ. Câu nào tin đăng đã có, bạn thấy câu trả lời ngay.",
            "en": "Pick a question or type your own. If the listing already has the answer, you'll see it right away."},
    "C03": {"vi": "Gõ câu hỏi của bạn (tối đa 300 ký tự)", "en": "Type your question (up to 300 characters)"},
    "C04": {"vi": "Gửi câu hỏi", "en": "Send question"},
    "C05": {"vi": "Đã gửi. Môi giới trả lời thì câu trả lời hiện ở đây và gửi cho bạn qua tin nhắn này.",
            "en": "Sent. The agent's answer will appear here and in this chat."},
    "C06": {"vi": "Môi giới đang ngoài giờ nhận tin, sẽ nhận câu hỏi lúc {t}.",
            "en": "The agent is off for now and will get your question at {t}."},
    "C07": {"vi": "Câu hỏi có số điện thoại, tài khoản hoặc đường link nên chưa gửi được. Bạn bỏ phần đó rồi gửi lại nhé.",
            "en": "Your question contains a phone number, account or link, so it wasn't sent. Please remove it and try again."},
    "C08": {"vi": "Bạn đang có 3 câu chờ trả lời. Chờ môi giới trả lời rồi hỏi tiếp nhé.",
            "en": "You have 3 questions waiting. Please wait for an answer before asking more."},
    "C09": {"vi": "Hôm nay bạn đã hỏi đủ 10 câu. Mai bạn hỏi tiếp được.",
            "en": "You've asked 10 questions today. You can ask more tomorrow."},
    "C10": {"vi": "Theo tin đăng:", "en": "From the listing:"},
    "C11": {"vi": "Vẫn hỏi môi giới", "en": "Ask the agent anyway"},
    "C12": {"vi": "Môi giới chưa trả lời. Bạn có thể chọn căn này và đặt giờ xem để hỏi trực tiếp.",
            "en": "No answer yet. You can pick this home and book a viewing to ask in person."},
    "C13": {"vi": "Hiện chưa liên lạc được với môi giới này. TrueNest đã được báo và sẽ xử lý.",
            "en": "We can't reach this agent right now. TrueNest has been notified."},
    "C14": {"vi": "Lịch xem đã chốt, thông tin liên hệ của môi giới đã mở.",
            "en": "Your viewing is booked and the agent's contact details are now open."},
    "C15": {"vi": "Số điện thoại và Zalo của môi giới sẽ mở khi bạn chốt giờ xem.",
            "en": "The agent's phone and Zalo open once your viewing is booked."},
    "C16": {"vi": "Chưa dịch được, đây là nguyên văn của môi giới.",
            "en": "We couldn't translate this yet; here is the agent's original reply."},
    "C17": {"vi": "Xem nguyên văn", "en": "Show original"},
    "C18": {"vi": "Đang chờ trả lời", "en": "Waiting for answer"},
    "C19": {"vi": "Môi giới trả lời:", "en": "Agent's answer:"},
    "C20": {"vi": "Chưa gửi được, bạn thử lại sau ít phút nhé.", "en": "Couldn't send. Please try again in a few minutes."},
    "C21": {"vi": "Câu hỏi đã quá 48 giờ chưa có trả lời.", "en": "No answer after 48 hours."},
    "AUTO": {"vi": "Đã dịch tự động", "en": "Auto-translated"},          # decision (b) 07/12
}
Q = {
    "Q1": {"vi": "Cọc mấy tháng?", "en": "How many months' deposit?"},
    "Q2": {"vi": "Thuê tối thiểu bao lâu?", "en": "What's the minimum lease?"},
    "Q3": {"vi": "Điện, nước tính thế nào?", "en": "How are electricity and water charged?"},
    "Q4": {"vi": "Giá đã gồm phí quản lý chưa?", "en": "Does the price include the management fee?"},
    "Q5": {"vi": "Nuôi thú cưng được không?", "en": "Are pets allowed?"},
    "Q6": {"vi": "Khi nào vào ở được?", "en": "When can I move in?"},
}
E01_HEAD = {"vi": "Môi giới đã trả lời câu hỏi của bạn về căn ", "en": "The agent answered your question about "}
E02 = {"vi": "Xem căn", "en": "View home"}
# Broker copy (vi only). The «Anh/chị» of the approved lines may be replaced by the broker's own pronoun
# (brokers.broker_pronoun, «bạn» when unset, decision 05/12), so the tests read the parts around it.
M01_HEAD = "❓ Khách TrueNest hỏi về căn "
M01_NEEDS = "Khách cần: "
M01_TAIL = ("trả lời để TrueNest chuyển cho khách. Không ghi số điện thoại, Zalo hay link: thông tin liên hệ mở cho "
            "khách khi chốt giờ xem.")
M01_BTN_REPLY = "✍️ Trả lời"
M01_BTN_INVITE = "📅 Mời khách chọn giờ xem"
M02_PART = ("gõ câu trả lời cho câu hỏi «", "» rồi gửi.")
M03 = "✅ Đã chuyển câu trả lời cho khách."
M04_PARTS = ("Câu trả lời có số điện thoại, tài khoản hoặc đường link nên chưa gửi cho khách.",
             "bỏ phần đó rồi gửi lại nhé.")
M05_PARTS = ("⏰ Khách vẫn đang chờ ", "trả lời câu hỏi về căn ")
M06 = "Câu hỏi này đã được trả lời rồi."
M07_VI = "Câu này môi giới sẽ trả lời trực tiếp khi bạn xem nhà. Bạn chọn căn này và đặt giờ xem nhé."
M08 = "(chưa dịch được, đây là nguyên văn của khách)"
M09_PARTS = ("Khách vừa chốt giờ xem với ", "; câu trả lời vẫn được chuyển.")
O01_PARTS = ("Câu hỏi khách chưa được trả lời sau 6 giờ: MG ", "Việc nên làm: nhắn MG.")
O02_PARTS = ("Không gửi được câu hỏi khách cho MG ", ": MG đã chặn Daisy. Việc nên làm: liên hệ MG ngoài bot.")

# ---- spec section 3: the edge table --------------------------------------------------------------------------
BLOCKED = [
    "0905 123 456", "0905.123.456", "(090) 512-3456", "+84 905 123 456", "84905123456",
    "０９０５１２３４５６",
    "không chín không năm, một hai ba - bốn năm sáu", "khong chin khong nam, mot hai ba - bon nam sau",
    "zero nine oh five one two three four five six",
    "o905 123 456",
    "공구공오 일이삼 사오육", "零九零五一二三四五六",
    "zalo0905123456", "sđt:0905123456", "09 05 12 34 56",
    "@nguyenvana", "tele: nguyenvana", "t.me/abc", "zalo.me/0905123456", "fb.com/abc", "abc@gmail.com",
]
NOT_BLOCKED = [
    "Có Zalo không?", "nhắn qua telegram được không",
    "Giá 12.000.000 gồm phí quản lý?", "8tr5", "cọc 2 tháng = 24.000.000",
    "Xem lúc 07/12/2026 09:30 được không?", "Vào ở 15/01, xem 10h30 thứ 7",
    "căn 2PN 75m2 tầng 12, mã căn 120345",
    "cho em xin số",                       # asks for contact: not blocked, the page shows C15
]
ANSWER_BLOCKED = [
    "gọi em 0905 123 456", "zalo.me/0905123456", "không chín không năm một hai ba bốn năm sáu",
    "o905 123 456", "공구공오 일이삼 사오육", "零九零五一二三四五六", "t.me/abc", "nhắn zalo0905123456 nhé",
]


def dump(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


# ---- the AI double --------------------------------------------------------------------------------------------
class FakeTranslator:
    """Stands in for ai.translate._anthropic. replies: {source text: translation or None}; anything else = None."""

    def __init__(self):
        self.calls = []
        self.replies = {}

    def __call__(self, text, target_lang, source_lang="vi", *args, **kwargs):
        self.calls.append({"text": text, "target": target_lang, "source": source_lang})
        for src, out in self.replies.items():
            if src.strip() == str(text).strip():
                return out
        return None


@pytest.fixture
def ai(rw, monkeypatch):
    tr = importlib.import_module("ai.translate")
    fake = FakeTranslator()
    monkeypatch.setattr(tr, "_anthropic", fake)
    monkeypatch.setattr(tr, "_sleep", lambda *_a, **_k: None)
    monkeypatch.setattr(tr, "_translation_enabled", lambda *a, **k: True)
    if isinstance(getattr(tr, "_cache", None), dict):
        monkeypatch.setattr(tr, "_cache", {})
    return fake


# ---- ops capture ----------------------------------------------------------------------------------------------
@pytest.fixture
def ops(rw, monkeypatch):
    """Texts tgkit.admin_notify really posts (any token), in order."""
    sent = []
    notify = importlib.import_module("tgkit.admin_notify")

    def fake_post(token, method, payload):
        sent.append(str((payload or {}).get("text") or (payload or {}).get("caption") or ""))
        return {"ok": True, "result": {"message_id": len(sent)}}

    monkeypatch.setattr(notify, "_post", fake_post)
    monkeypatch.delenv("OPS_BOT_TOKEN", raising=False)
    return sent


def ops_texts(ops, *bots):
    out = list(ops)
    for bot in bots:
        out += [c["text"] for c in bot.calls if c["chat_id"] == ADMIN]
    return out


def count_ops(ops, bots, parts):
    return len([t for t in ops_texts(ops, *bots) if all(p in t for p in parts)])


# ---- the broker bot (Daisy) double ----------------------------------------------------------------------------
_IDS = itertools.count(700001)


class DaisyBot:
    """Records every call; send_message gets a fresh message_id (kept in the call as "message_id")."""

    def __init__(self):
        self.calls = []
        self.fail_for = {}
        self.clock = None

    async def send_message(self, chat_id=None, text=None, **kw):
        mid = next(_IDS)
        self.calls.append({"method": "send_message", "chat_id": chat_id, "text": text or "", "kw": kw,
                           "message_id": mid})
        exc = self.fail_for.get(chat_id)
        if exc is not None:
            raise exc
        return types.SimpleNamespace(message_id=mid, chat_id=chat_id, chat=types.SimpleNamespace(id=chat_id))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        async def _rec(*a, **kw):
            mid = next(_IDS)
            self.calls.append({"method": name, "chat_id": kw.get("chat_id", a[0] if a else None),
                               "text": kw.get("text") or kw.get("caption") or "", "kw": kw, "message_id": mid})
            return types.SimpleNamespace(message_id=mid)
        return _rec

    def sent_to(self, chat_id):
        return [c for c in self.calls if c["chat_id"] == chat_id and c["method"] == "send_message"]

    def texts_to(self, chat_id):
        return [c["text"] for c in self.sent_to(chat_id)]


class _User:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = NAMES.get(uid, f"User {uid}")
        self.first_name = self.full_name.split()[0]
        self.last_name = None
        self.is_bot = False
        self.language_code = "vi"


class _Chat:
    def __init__(self, cid):
        self.id = cid
        self.type = "private"
        self.title = None
        self.username = None

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    def __init__(self, bot, uid, text=None, reply_to=None, message_id=None):
        self._bot = bot
        self.message_id = message_id or next(_IDS)
        self.chat = _Chat(uid)
        self.from_user = _User(uid)
        self.text = text
        self.caption = None
        self.photo = []
        self.entities = []
        self.caption_entities = []
        self.reply_to_message = (types.SimpleNamespace(message_id=reply_to, chat=_Chat(uid), text="",
                                                        from_user=types.SimpleNamespace(id=0, is_bot=True))
                                 if reply_to else None)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **kw):
        return await self._bot.send_message(chat_id=self.chat.id, text=text, reply_markup=reply_markup, **kw)

    async def reply_html(self, text, reply_markup=None, **kw):
        return await self.reply_text(text, reply_markup=reply_markup, **kw)

    async def set_reaction(self, *_a, **_k):
        return None

    async def delete(self, *_a, **_k):
        return True

    async def edit_text(self, text, reply_markup=None, **kw):
        self._bot.calls.append({"method": "edit_message_text", "chat_id": self.chat.id, "text": text,
                                "kw": dict(kw, reply_markup=reply_markup), "message_id": self.message_id})
        return self

    async def edit_reply_markup(self, *a, **k):
        return self


class FakeQuery:
    def __init__(self, bot, uid, data, message_id):
        self.id = "q%d" % next(_IDS)
        self.data = data
        self.from_user = _User(uid)
        self.message = FakeMessage(bot, uid, text="", message_id=message_id)
        self._bot = bot

    async def answer(self, *a, **k):
        self._bot.calls.append({"method": "answer_callback_query", "chat_id": None,
                                "text": (a[0] if a else k.get("text")) or "", "kw": k, "message_id": None})

    async def edit_message_text(self, text, reply_markup=None, **kw):
        self._bot.calls.append({"method": "edit_message_text", "chat_id": self.message.chat.id, "text": text,
                                "kw": dict(kw, reply_markup=reply_markup), "message_id": self.message.message_id})

    async def edit_message_reply_markup(self, *a, **k):
        return None


class FakeUpdate:
    _ids = itertools.count(990000)

    def __init__(self, message=None, callback_query=None):
        self.update_id = next(FakeUpdate._ids)
        self.message = message
        self.callback_query = callback_query
        self.edited_message = None
        self.channel_post = None
        self.inline_query = None

    @property
    def effective_user(self):
        return (self.message or self.callback_query).from_user

    @property
    def effective_chat(self):
        return self.message.chat if self.message else self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


def daisy_ctx(bot):
    return types.SimpleNamespace(bot=bot, user_data={}, chat_data={}, bot_data={}, args=[], application=None,
                                 job_queue=None)


async def _drain():
    for _ in range(12):
        await asyncio.sleep(0)


def broker_says(bot, uid, text, reply_to=None, ctx=None):
    """The broker types text in Daisy (optionally as a Telegram reply to message id reply_to). Returns new calls."""
    import bot as botmod
    cursor = len(bot.calls)
    ctx = ctx or daisy_ctx(bot)

    async def go():
        await botmod.on_text(FakeUpdate(message=FakeMessage(bot, uid, text=text, reply_to=reply_to)), ctx)
        await _drain()
    asyncio.run(go())
    return bot.calls[cursor:]


_HANDLERS = []


def _callback_handlers(monkeypatch):
    """Group-0 CallbackQueryHandlers in the order bot.main() registers them (fake Application, no network)."""
    if _HANDLERS:
        return _HANDLERS
    import bot as botmod
    from core import config
    from telegram.ext import CallbackQueryHandler
    found = []

    class _JobQueue:
        def __getattr__(self, _name):
            return lambda *a, **k: None

    class _App:
        job_queue = _JobQueue()
        bot = None

        def add_handler(self, handler, group=0, *a, **k):
            if isinstance(handler, CallbackQueryHandler) and group == 0:
                found.append(handler)

        def __getattr__(self, _name):
            return lambda *a, **k: None

    class _Builder:
        def __getattr__(self, _name):
            return lambda *a, **k: self

        def build(self):
            return _App()

    class _Application:
        @staticmethod
        def builder():
            return _Builder()

    import db.core as dbcore
    monkeypatch.setattr(botmod, "Application", _Application)
    monkeypatch.setattr(botmod, "_single_instance_lock", lambda: None)
    monkeypatch.setattr(dbcore, "enable_connection_pool", lambda *a, **k: None)
    monkeypatch.setattr(botmod.listing_parser, "enable_parse_cache", lambda *a, **k: None)
    monkeypatch.setattr(config, "BOT_TOKEN", BROKER_TOKEN)
    botmod.main()
    assert found, "bot.main() registered no callback handler"
    _HANDLERS.extend(found)
    return _HANDLERS


def broker_taps(bot, uid, data, message_id, monkeypatch, ctx=None):
    """The broker presses an inline button of the message message_id. Returns new calls."""
    handlers = _callback_handlers(monkeypatch)
    pick = None
    for h in handlers:
        pattern = getattr(h, "pattern", None)
        if pattern is None:
            pick = pick or h
            continue
        if hasattr(pattern, "match") and pattern.match(data):
            pick = h
            break
        if callable(pattern) and not hasattr(pattern, "match") and pattern(data):
            pick = h
            break
    assert pick is not None, f"no callback handler for {data!r}"
    cursor = len(bot.calls)
    ctx = ctx or daisy_ctx(bot)

    async def go():
        await pick.callback(FakeUpdate(callback_query=FakeQuery(bot, uid, data, message_id)), ctx)
        await _drain()
    asyncio.run(go())
    return bot.calls[cursor:]


def flat_buttons(call):
    markup = (call.get("kw") or {}).get("reply_markup")
    rows = getattr(markup, "inline_keyboard", None) or []
    return [b for row in rows for b in row]


def is_force_reply(call):
    markup = (call.get("kw") or {}).get("reply_markup")
    return markup is not None and bool(getattr(markup, "force_reply", False))


# ---- the world ------------------------------------------------------------------------------------------------
def daisy(rw):
    bot = DaisyBot()
    bot.clock = rw.clock
    return bot


def pump(rw, bot):
    """Daisy's 30-second job (dispatch_tick, where askq_dispatch lives) then her send lane until empty."""
    rw.dispatch(bot)
    rw.deliver(bot)
    return bot


def ember(rw, bot):
    """Ember's notice sender (renter_notify.outbox_batch through feat_renter_outbox.renter_tick)."""
    return rw.tick(bot)


def one_home(app, rw, lang="vi", tg=RENTER_TG, uid=L, **home):
    """One renter request with one home proposed by broker uid; returns (rid, key, listing_id)."""
    for broker, number in PHONES.items():
        rw.named_broker(broker, phone=number)
    rid, _mr, lid = rw.one_home_request(uid=uid, tg=tg, lang=lang, **home)
    page = page_of(app, rid, uid=tg)
    keys = [h["key"] for h in page["homes"] if not h.get("gone")]
    assert len(keys) == 1, keys
    return rid, keys[0], lid


def get_home(app, rid, key, uid=RENTER_TG):
    return app.call("GET", HOME.format(rid=rid, key=key), uid=uid)


def home_ok(app, rid, key, uid=RENTER_TG):
    status, body = get_home(app, rid, key, uid)
    assert status == 200, (status, str(body)[:300])
    assert isinstance(body.get("home"), dict), str(body)[:300]
    return body


def askq_of(body):
    """body["home"]["askq"] (spec 1.1: the field is added to the detail dict)."""
    home = body.get("home") or {}
    assert "askq" in home, "the home detail has no askq field (spec 1.1)"
    return home["askq"]


def ask(app, rid, key, text=None, preset=None, uid=RENTER_TG, token=SALE_TOKEN):
    return app.call("POST", HOME.format(rid=rid, key=key) + "/ask", uid=uid, token=token,
                    body={"preset": preset, "text": text})


def ask_ok(app, rid, key, text=None, preset=None, uid=RENTER_TG):
    status, body = ask(app, rid, key, text=text, preset=preset, uid=uid)
    assert status == 200, (status, str(body)[:300])
    return body


def questions(rw, rid=None):
    rw.table("renter_questions")
    rows = rw.q("SELECT * FROM renter_questions ORDER BY created_at, id")
    return [r for r in rows if rid is None or r["request_id"] == rid]


def set_questions(rw, **columns):
    """Write behind the API (test setup only, e.g. mark earlier questions answered to reach the daily cap)."""
    rw.table("renter_questions")
    sets = ", ".join(f"{k}=?" for k in columns)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(f"UPDATE renter_questions SET {sets}", tuple(columns.values()))
        conn.commit()


def m01_calls(bot, uid=L):
    return [c for c in bot.sent_to(uid) if M01_HEAD in c["text"]]


def only_m01(bot, uid=L):
    found = m01_calls(bot, uid)
    assert len(found) == 1, [c["text"][:80] for c in bot.sent_to(uid)]
    return found[0]


def button(call, label):
    found = [b for b in flat_buttons(call) if b.text == label]
    assert len(found) == 1, [b.text for b in flat_buttons(call)]
    return found[0]


def asked_and_delivered(app, rw, bot, text="Có chỗ để xe máy không?", lang="vi", **home):
    """A renter asks one typed question, Daisy delivers M01 to broker L. Returns (rid, key, lid, m01 call)."""
    rid, key, lid = one_home(app, rw, lang=lang, **home)
    ask_ok(app, rid, key, text=text)
    pump(rw, bot)
    return rid, key, lid, only_m01(bot)


def reply_via_button(bot, m01, text, monkeypatch, uid=L, ctx=None):
    """«✍️ Trả lời» -> M02 (ForceReply) -> the broker replies to M02. Returns (calls after tap, calls after reply)."""
    data = button(m01, M01_BTN_REPLY).callback_data
    tapped = broker_taps(bot, uid, data, m01["message_id"], monkeypatch, ctx=ctx)
    prompts = [c for c in tapped if c["chat_id"] == uid and is_force_reply(c)]
    assert len(prompts) == 1, [(c["method"], c["text"][:60]) for c in tapped]
    replied = broker_says(bot, uid, text, reply_to=prompts[0]["message_id"], ctx=ctx)
    return tapped, replied


def item_for(body, needle):
    items = askq_of(body).get("items") or []
    found = [i for i in items if needle in dump(i)]
    assert len(found) == 1, (needle, dump(items)[:400])
    return found[0]


def web_app_urls(call):
    return [unquote(b.web_app.url) for b in flat_buttons(call) if getattr(b, "web_app", None)]


def has_digits_run(text, n=7):
    return re.search(r"\d(?:[\s.\-]?\d){%d,}" % (n - 1), text) is not None
