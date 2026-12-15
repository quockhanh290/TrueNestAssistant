"""CB1 acceptance harness (round 0, 30/10/2026). Spec: .coord/clientbot/spec-cb1.md.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail
anything in this folder; make the tests pass by changing product code only.

Real paths only (R7): the handlers of feat_renter run with fake Telegram objects against a real
temporary SQLite file (config.DB_PATH is pointed at it, never broker_bot.db). Time comes from
one shared fake clock that replaces db.vntime.now (R12).
"""
import asyncio
import datetime as dt
import importlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import threading
import types
import urllib.request
from contextlib import closing
from zoneinfo import ZoneInfo

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in [_HERE, *_HERE.parents] if (p / "bot.py").exists() and (p / "core/schema.py").exists())
if not os.environ.get("BOT_DB_PATH"):
    os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="cb1_"), "t.db")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

XF = "CB1 round 0: red on main 63fea7d until the lane lands"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
T0 = dt.datetime(2026, 11, 3, 10, 0, tzinfo=VN)

U1, U2, U3 = 880001, 880002, 880003

FULL_EN = "Looking for a 2 bedroom apartment in Son Tra under 15 million VND per month"
FULL_VI = "Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"
AREA_ONLY_VI = "Tìm nhà ở Sơn Trà"

# 5 sentences per language, written by the gate for the reader measurement (spec section 2.1).
SAMPLES = {
    "vi": ["Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu, dọn vào đầu tháng 11",
           "Mình tìm studio quận Hải Châu khoảng 7tr, vào ở ngày 15/11",
           "Tìm căn hộ 1PN gần biển Mỹ Khê ngân sách 10-12tr một tháng",
           "Cần nhà 3 phòng ngủ ở Ngũ Hành Sơn, tối đa 20 triệu, có nuôi mèo",
           "Muốn thuê phòng trọ ở Thanh Khê dưới 4 triệu"],
    "en": ["Looking for a 2 bedroom apartment in Son Tra under 15 million VND per month, moving in November 1",
           "I need a studio in Hai Chau around 7tr, move in on 15/11",
           "1BR near My Khe beach, budget 10-12 million a month",
           "Need a 3 bedroom house in Ngu Hanh Son, max 20 million, I have a cat",
           "Looking for a room in Thanh Khe below 4 million"],
    "ru": ["Ищу квартиру с 2 спальнями в Шон Тра до 15 миллионов донгов в месяц, заезд 1 ноября",
           "Нужна студия в районе Хайчау около 7 млн, въезд 15 ноября",
           "Ищу 1 спальню рядом с пляжем Милый Кхе, бюджет 10-12 млн",
           "Нужен дом с 3 спальнями в Нгу Хань Шон до 20 млн, у меня кошка",
           "Ищу комнату в Тханьке до 4 млн"],
    "zh": ["我想在山茶区租一套两居室公寓，预算每月1500万越南盾以内，11月1日入住",
           "找海洲区的单间公寓，大约700万，11月15日入住",
           "想租一居室，靠近美溪海滩，预算1000万到1200万",
           "需要五行山区三居室房子，最多2000万，我有一只猫",
           "找清溪区的房间，400万以内"],
    "ko": ["선짜 지역에서 침실 2개 아파트를 찾고 있어요, 월 1500만 동 이하, 11월 1일 입주",
           "하이쩌우 구 스튜디오 700만 동 정도, 11월 15일 입주",
           "미케 해변 근처 침실 1개, 예산 1000만~1200만 동",
           "응우한선 지역 침실 3개 집, 최대 2000만 동, 고양이 있어요",
           "탄케 지역 방 찾아요, 400만 동 이하"],
}
TG_CODE = {"vi": "vi", "en": "en", "ru": "ru", "zh": "zh-hans", "ko": "ko"}
HELLO = {"en": "Hello", "ru": "Привет", "zh": "你好", "ko": "안녕하세요"}

PLACES = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ"]
_VI_LETTERS = set("ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ")


def prod(name):
    """Import a product module; a missing one is an AssertionError, never an ImportError (G1)."""
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"product module {name} is not importable yet: {exc}")


# ---- language / script helpers (meaning checks, G10) --------------------------------------
def strip_places(text):
    for p in PLACES:
        text = text.replace(p, " ")
    return text


def has_vi(text):
    return any(ch.lower() in _VI_LETTERS for ch in strip_places(text or ""))


def has_hangul(text):
    return bool(re.search(r"[가-힯ᄀ-ᇿ]", text or ""))


def has_han(text):
    return bool(re.search(r"[一-鿿]", text or ""))


def has_cyr(text):
    return bool(re.search(r"[Ѐ-ӿ]", text or ""))


def lang_ok(text, lang):
    """True when text is plausibly in lang: right script present, no Vietnamese letters leaking."""
    text = text or ""
    if lang == "vi":
        return has_vi(text)
    if has_vi(text):
        return False
    if lang == "ko":
        return has_hangul(text)
    if lang == "zh":
        return has_han(text) and not has_hangul(text)
    if lang == "ru":
        return has_cyr(text)
    if lang == "en":
        return not (has_hangul(text) or has_han(text) or has_cyr(text)) and bool(re.search(r"[A-Za-z]{2}", text))
    raise AssertionError(lang)


def markup_buttons(markup):
    if markup is None:
        return []
    rows = getattr(markup, "inline_keyboard", None) or getattr(markup, "keyboard", None) or []
    return [b for row in rows for b in row]


def buttons(entry):
    """[(label, callback_data)] of an outgoing entry."""
    return [(getattr(b, "text", str(b)), getattr(b, "callback_data", None)) for b in markup_buttons(entry["markup"])]


def all_buttons(entries):
    return [b for e in entries for b in buttons(e)]


def data_with(entries, prefix):
    for label, data in all_buttons(entries):
        if data and data.startswith(prefix):
            return data
    return None


def datas(entries, prefix):
    return [d for _l, d in all_buttons(entries) if d and d.startswith(prefix)]


def labels_ok(entries, lang):
    """Every button label that carries letters (not just digits or a place name) is in lang."""
    for entry in entries:
        for b in markup_buttons(entry["markup"]):
            if (getattr(b, "callback_data", "") or "").startswith("rb:lang:"):
                continue                      # language names are written in their own language
            label = strip_places(getattr(b, "text", ""))
            letters = re.sub(r"[\d\s\W_]", "", label)
            if letters and lang != "vi" and has_vi(label):
                return False
            if letters and lang in ("ru", "zh", "ko"):
                if not (has_cyr(label) if lang == "ru" else has_han(label) if lang == "zh" else has_hangul(label)):
                    return False
    return True


# ---- fakes ------------------------------------------------------------------------------
class Clock:
    def __init__(self, when):
        self.now = when

    def advance(self, **kw):
        self.now = self.now + dt.timedelta(**kw)

    def ts(self):
        return self.now.timestamp()


class FakeUser:
    def __init__(self, uid, code):
        self.id = uid
        self.first_name = "Ann"
        self.full_name = "Ann Test"
        self.username = None
        self.language_code = code
        self.is_bot = False


class FakeChat:
    def __init__(self, cid, kind="private"):
        self.id = cid
        self.type = kind

    async def send_action(self, *_a, **_k):
        return None


_MESSAGE_IDS = __import__("itertools").count(1)


class FakeMessage:
    def __init__(self, env, chat, user, text=None, photo=None, sticker=None, message_id=None):
        self.env, self.chat, self.from_user = env, chat, user
        self.text, self.photo, self.sticker = text, photo or [], sticker
        self.caption = None
        # Telegram gives every message its own id; the bot dedups updates by
        # (chat, message_id), so a fixed id made later messages look like repeats.
        self.message_id = next(_MESSAGE_IDS) if message_id is None else message_id
        self.media_group_id = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **_k):
        self.env.out.append({"kind": "reply", "uid": self.chat.id, "text": text, "markup": reply_markup})
        return FakeMessage(self.env, self.chat, self.from_user, text=text)

    async def edit_text(self, text, reply_markup=None, **_k):
        self.env.out.append({"kind": "edit", "uid": self.chat.id, "text": text, "markup": reply_markup})

    async def delete(self):
        return None


class FakeQuery:
    def __init__(self, env, data, user, message):
        self.env, self.data, self.from_user, self.message, self.id = env, data, user, message, "q"

    async def answer(self, text=None, show_alert=False, **_k):
        self.env.answers.append({"text": text, "alert": show_alert})

    async def edit_message_text(self, text, reply_markup=None, **_k):
        self.env.out.append({"kind": "edit", "uid": self.message.chat.id, "text": text, "markup": reply_markup})

    async def edit_message_reply_markup(self, reply_markup=None, **_k):
        return None


class FakeBot:
    def __init__(self, env):
        self.env = env

    async def send_message(self, chat_id, text, reply_markup=None, **_k):
        self.env.out.append({"kind": "send", "uid": chat_id, "text": text, "markup": reply_markup})

    def __getattr__(self, name):
        async def _noop(*_a, **_k):
            return None
        return _noop


class FakeUpdate:
    def __init__(self, user, chat, message=None, query=None):
        self.effective_user, self.effective_chat = user, chat
        self.message = message
        self.callback_query = query
        self.effective_message = message if message is not None else (query.message if query else None)
        self.update_id = 1


class Env:
    def __init__(self, mp, path):
        from core import config
        from db import core, renter, vntime
        self.mp, self.path = mp, path
        mp.setattr(config, "DB_PATH", path)
        core.init_db(path)
        renter.migrate(path)
        self.clock = Clock(T0)
        mp.setattr(vntime, "now", lambda: self.clock.now)
        self.out, self.answers = [], []
        mp.delenv("ANTHROPIC_API_KEY", raising=False)
        # TESTCLEAN: feat_renter._JUNK_SEEN is a module-level dict (renter id -> junk times, 6 h window) added by
        # RENTERFIX1 K5 (75255b55). With the frozen test clock it leaked across tests and the 2nd junk text of the
        # same renter got the fixed off-topic sentence with no draft saved. Every Env starts with an empty one.
        try:
            mp.setattr(importlib.import_module("renter.feat_renter"), "_JUNK_SEEN", {})
        except ImportError:
            pass

        def _no_network(*_a, **_k):
            raise AssertionError("a test reached the real network")
        mp.setattr(urllib.request, "urlopen", _no_network)

    def ai(self, *replies):
        """Switch the AI reader on with a fake HTTP layer (urlopen); never the real network."""
        self.mp.setenv("ANTHROPIC_API_KEY", "k-test")
        fake = FakeAI(list(replies))
        self.mp.setattr(urllib.request, "urlopen", fake)
        return fake

    # ---- db ----
    def q(self, sql, *args):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def count(self, table):
        try:
            return self.q(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
        except sqlite3.OperationalError:
            return 0

    def draft(self, uid):
        rows = self.q("SELECT * FROM renter_drafts WHERE renter_telegram_id=?", uid)
        if not rows:
            return None
        d = rows[0]
        d["parsed"] = json.loads(d["parsed_fields"] or "{}")
        return d

    def reqs(self, uid):
        return self.q("SELECT * FROM renter_requests WHERE renter_telegram_id=? ORDER BY created_at, id", uid)

    def queue(self):
        return self.q("SELECT * FROM renter_message_queue ORDER BY created_at, id")

    # ---- telegram ----
    def _run(self, fn_name, update):
        feat = prod("renter.feat_renter")
        ctx = types.SimpleNamespace(bot=FakeBot(self), user_data={}, chat_data={}, application=None, args=[])
        start = len(self.out)
        asyncio.run(getattr(feat, fn_name)(update, ctx))
        return self.out[start:]

    # RENTERCOPY 07/12 (Khanh): a typed request without a date is now asked the move-in date. The older scenarios
    # here are about other things, so say() answers "not sure" for them; tests of the date step set this False.
    auto_move_in = True

    def say(self, uid, text, code="vi", chat="private", fn="on_text"):
        user, ch = FakeUser(uid, code), FakeChat(uid, chat)
        out = self._run(fn, FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text=text)))
        if self.auto_ptype and fn == "on_text":
            out = self.past_ptype(uid, out, code)
        if self.auto_move_in and fn == "on_text":
            out = self.past_move_in(uid, out, code)
        if self.auto_free and fn == "on_text":
            out = self.past_free(uid, out, code)
        if self.auto_sponsored and fn == "on_text":
            out = self.past_sponsored(uid, out, code)
        return out

    def cmd(self, uid, name, code="vi"):
        user, ch = FakeUser(uid, code), FakeChat(uid)
        return self._run({"start": "on_start", "my": "on_my", "cancel": "on_cancel"}[name],
                         FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text="/" + name)))

    def media(self, uid, what, code="vi"):
        user, ch = FakeUser(uid, code), FakeChat(uid)
        msg = FakeMessage(self, ch, user, text=None, photo=[object()] if what == "photo" else None,
                          sticker=object() if what == "sticker" else None)
        return self._run("on_media", FakeUpdate(user, ch, message=msg))

    def tap(self, uid, data, code="vi", message_id=None):
        """Returns new outgoing entries; the answers of this tap are in self.last_answers.
        message_id: tap a button on that same message again (BTNLOCK locks by message); default a new message."""
        user, ch = FakeUser(uid, code), FakeChat(uid)
        msg = FakeMessage(self, ch, user, text="old", message_id=message_id)
        before = len(self.answers)
        out = self._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(self, data, user, msg)))
        self.last_answers = self.answers[before:]
        answers = self.last_answers
        if self.auto_ptype and not str(data).startswith("rb:pt:"):
            out = self.past_ptype(uid, out, code)         # EMBERSTEPS 15/12: see auto_ptype
        if self.auto_move_in and not str(data).startswith(("rb:mi:", "rb:fr:", "rb:pt:")):
            out = self.past_move_in(uid, out, code)       # RENTERCOPY 07/12: see auto_move_in
        if self.auto_free and not str(data).startswith("rb:fr:"):
            out = self.past_free(uid, out, code)          # RBOTFREE 14/12: see auto_free
        if self.auto_sponsored and not str(data).startswith("rb:sq:"):
            out = self.past_sponsored(uid, out, code)     # EMBERSTEPS 15/12: see auto_sponsored
        self.last_answers = answers
        return out

    # RBOTFREE 14/12 (Khanh): the draft flow ends with "anything else?"; the older scenarios are about other things,
    # so say()/tap() press "No, skip" for them; tests of the free step set this False.
    auto_free = True

    # EMBERSTEPS 15/12 (Khanh): "which home types" after the budget and "extra sponsored homes?" after the free question;
    # the older scenarios are about other things, so say()/tap() answer "any type" / "no" for them; tests of those
    # steps set these False.
    auto_ptype = True
    auto_sponsored = True

    def past_ptype(self, uid, out, code="vi"):
        any_type = [d for _l, d in all_buttons(out) if d and d.startswith("rb:pt:") and d.endswith(":any")]
        if any_type and not data_with(out, "rb:ok:"):
            return list(out) + list(self.tap(uid, any_type[0], code))
        return out

    def past_sponsored(self, uid, out, code="vi"):
        no = [d for _l, d in all_buttons(out) if d and d.startswith("rb:sq:") and d.endswith(":no")]
        if no and not data_with(out, "rb:ok:"):
            return list(out) + list(self.tap(uid, no[0], code))
        return out

    def past_free(self, uid, out, code="vi"):
        skip = [d for _l, d in all_buttons(out) if d and d.startswith("rb:fr:") and d.endswith(":skip")]
        if skip and not data_with(out, "rb:ok:"):
            return list(out) + list(self.tap(uid, skip[0], code))
        return out

    def past_move_in(self, uid, out, code="vi"):
        """RENTERCOPY 07/12 (Khanh): a typed request without a date is asked the move-in date; answer "not sure"."""
        unsure = [d for _l, d in all_buttons(out) if d and d.startswith("rb:mi:") and d.endswith(":unsure")]
        if unsure and not data_with(out, "rb:ok:"):
            return list(out) + list(self.tap(uid, unsure[0], code))    # keep the replies before the date question
        return out

    # ---- shared scenarios ----
    def post(self, uid, text=FULL_VI, code="vi"):
        out = self.say(uid, text, code)
        ok = data_with(out, "rb:ok:")
        assert ok, "a fully readable text must reach the confirm step with an ok button"
        self.tap(uid, ok, code)
        rows = self.reqs(uid)
        assert rows and rows[-1]["status"] == "open"
        return rows[-1]["id"]


class _Resp:
    def __init__(self, payload):
        self._b = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


class FakeAI:
    """Fake of urllib.request.urlopen for the Anthropic messages endpoint.
    A reply is a dict (the JSON the model returns), a str (raw model text) or an Exception to raise.
    The last reply repeats."""

    def __init__(self, replies):
        self.replies, self.calls, self.threads = replies, [], []

    def __call__(self, req, timeout=None, **_k):
        self.calls.append({"body": json.loads(req.data.decode("utf-8")),
                           "headers": {k.lower(): v for k, v in req.header_items()}, "timeout": timeout})
        self.threads.append(threading.get_ident())
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, BaseException):
            raise reply
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return _Resp({"content": [{"type": "text", "text": text}], "usage": {"input_tokens": 10, "output_tokens": 5}})

    def sent_text(self, i=0):
        return self.calls[i]["body"]["messages"][0]["content"]


@pytest.fixture
def env(monkeypatch, tmp_path):
    return Env(monkeypatch, str(tmp_path / "cb1.db"))
