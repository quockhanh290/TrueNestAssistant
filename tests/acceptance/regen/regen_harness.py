"""Shared harness for the REGEN acceptance tests (gate round 0, rule G1).

Spec: _spec_regen.md at the worktree root and
docs/design/regen-descfrompost-2026-10-23.md (owner decisions 20/10, 22/10
and 23/10, preview artifact Wbn8hAUaAec2vMs2YP3Y28 approved 20/10).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.
The one exception is TRANSLATE_SEAM below: if AITRANS1 renames the public
translation function, the coordinator (not Codex) changes that one constant.

Every behaviour is reached through a real path:
  - web: the real webapp/server.py Handler on a temporary 127.0.0.1 port
    (never 8080), DEV_MODE on, ?demo=1&broker_id=<id> as the mini app does;
  - bot: bot.on_callback with fake Telegram objects (the real router);
  - mini app: the real v2 scripts run in node (v2_page_harness.js) against
    the same live server.
Fixtures only create brokers and listing rows (db.create_listing) and, for
"posts saved before REGEN", write the saved_post column exactly as the old
code did (a JSON object {lang: text} and nothing else).

Translation never reaches the network: translate.<TRANSLATE_SEAM> is faked
(default: translation unavailable -> returns None), and the HTTP fetchers of
translate.py plus urllib.request.urlopen raise.
"""
import asyncio
import contextlib
import http.client
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
import unicodedata
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
WEBAPP = ROOT / "webapp"
V2 = WEBAPP / "static" / "v2"
NODE_HARNESS = Path(__file__).resolve().parent / "v2_page_harness.js"
if str(WEBAPP) not in sys.path:
    sys.path.insert(0, str(WEBAPP))

from core import config  # noqa: E402
import db  # noqa: E402
import bot  # noqa: E402
from intake import feat_intake  # noqa: E402
from listings import feat_write  # noqa: E402
from ai import translate  # noqa: E402
from core import utils  # noqa: E402
from listings.listing_codes import label as code_label  # noqa: E402

# The public translation function REGEN must call for free text
# (translate.py:93 today). See the module docstring.
TRANSLATE_SEAM = "translate"

# Owner texts (preview approved 20/10, prompt section C).
OUTDATED_TEXT = "Thông tin căn đã đổi"
REGEN_LABEL = "Tạo lại bài"
# Owner 23/10 (Q4): regenerating over a hand-edited post asks first.
REGEN_CONFIRM_LABEL = "Vẫn tạo lại"
HAND_EDITED_ERROR = "hand_edited"
INBOX_VI = "💬 Inbox để biết thêm"
INBOX_EN = "💬 Message for details"

# Setting labels shown to the broker (preview "Cài đặt › Bài đăng hiện gì").
LEVEL_LABELS = {
    "district": "Chỉ quận",
    "ward": "Quận + phường",
    "street": "Thêm tên đường",
    "full": "Đầy đủ",
}
SWITCH_LABELS = {
    "show_deposit": "Cọc và thuê tối thiểu",
    "show_costs": "Chi phí",
    "show_terms": "Điều kiện thuê",
    "show_phone": "Số điện thoại",
}
SETTING_MARKS = ("✅", "⬜", "⚪")
DEFAULT_SETTINGS = {"location_level": "full", "show_deposit": True,
                    "show_costs": True, "show_terms": True, "show_phone": True}

PHONE = "0905123456"
PHONE_SHOWN = "0905 123 456"

# A full listing: the preview example with an invented phone. unit_number
# must never be printed (prompt line 3), private_note never read.
FULL = {
    "price_vnd": 15_000_000, "primary_phone": PHONE, "district": "Sơn Trà",
    "ward": "An Hải", "street": "Võ Nguyên Giáp", "building_name": "Toà A",
    "unit_number": "A1502", "floor_number": 12, "property_type": "apartment",
    "bedrooms": 2, "bathrooms": 2, "area_m2": 75, "furnishing": "full",
    "view": ["sea", "city"], "balcony_direction": "east",
    "amenities": ["pool", "gym", "elevator"], "highlights": ["gần biển 200m"],
    "description": "Căn góc, thoáng, nội thất mới.",
    "deposit_months": 1, "min_lease_months": 6,
    "management_fee": 500_000, "electricity_price": 3_500,
    "electricity_unit": "per_kwh", "water_price": 100_000,
    "water_unit": "per_person", "available_from": "2026-11-01",
    "lease_type": "long_term", "pet_policy": "small_only",
    "foreigner_ok": "yes", "ev_policy": "allowed",
}
MINIMAL = {"price_vnd": 6_000_000, "primary_phone": PHONE,
           "district": "Hải Châu", "bedrooms": 1, "property_type": "apartment"}


def nfc(text):
    return unicodedata.normalize("NFC", text or "")


def fold(text):
    return nfc(text).casefold()


def lines_of(text):
    return nfc(text).split("\n")


def line_starting(text, prefix):
    hits = [line for line in lines_of(text) if line.startswith(prefix)]
    assert len(hits) == 1, f"expected one line starting {prefix!r}, got {hits!r} in:\n{text}"
    return hits[0]


def no_line_starting(text, prefix):
    hits = [line for line in lines_of(text) if line.startswith(prefix)]
    assert not hits, f"unexpected line(s) starting {prefix!r}: {hits!r}"


def labels(field, codes, lang):
    """Label words from the one code table (listing_codes.json)."""
    return [code_label(field, code, lang) for code in codes]


def fake_translation(text, lang):
    """Deterministic stand-in for any translator."""
    return f"[{lang}] {text}"


async def _instant(*_a, **_k):
    return None


async def _noop(*_a, **_k):
    return None


def _no_network(*_a, **_k):
    raise AssertionError("acceptance tests must not reach the network")


# ---------------------------------------------------------------- telegram fakes
class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.type = "private"
        self.title = None
        self.username = None

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [7000]

    def __init__(self, h, chat, user, text=None):
        FakeMessage._mid[0] += 1
        self.message_id = FakeMessage._mid[0]
        self._h = h
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = None
        self.photo = []
        self.media_group_id = None
        self.forward_from_chat = None
        self.forward_from = None
        self.forward_sender_name = None
        self.forward_origin = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **_k):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id,
                               "text": text, "markup": reply_markup})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def set_reaction(self, *_a, **_k):
        return None

    async def delete(self):
        return None


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message

    async def answer(self, *_a, **_k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **_k):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup})
        return None

    async def edit_message_reply_markup(self, reply_markup=None, **_k):
        self._h.outbox.append({"kind": "markup", "chat_id": self.message.chat.id,
                               "text": "", "markup": reply_markup})
        return None


class FakeUpdate:
    def __init__(self, message=None, callback_query=None):
        self.message = message
        self.callback_query = callback_query

    @property
    def effective_user(self):
        return (self.message or self.callback_query).from_user

    @property
    def effective_chat(self):
        return (self.message or self.callback_query.message).chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id, text, reply_markup=None, **_k):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": text, "markup": reply_markup})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))

    async def edit_message_text(self, text=None, chat_id=None, **kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": chat_id,
                               "text": text, "markup": kwargs.get("reply_markup")})
        return None


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


# ---------------------------------------------------------------- harness
class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.tmp_path = tmp_path
        self.outbox = []
        self.ctxs = {}
        self.db_path = os.path.join(str(tmp_path), "regen_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", self.db_path)
        db.init_db()
        monkeypatch.setattr(asyncio, "sleep", _instant)
        for mod in (utils, feat_write, feat_intake, bot):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        # translation: one fake at the public seam, never the network
        self.translations = []
        self.translator = lambda text, lang: None

        def fake(text, target_lang, source_lang="vi", *_a, **_k):
            self.translations.append((text, target_lang))
            return self.translator(text, target_lang)
        monkeypatch.setattr(translate, TRANSLATE_SEAM, fake)
        import urllib.request
        monkeypatch.setattr(urllib.request, "urlopen", _no_network)
        if hasattr(translate, "clear_cache"):
            translate.clear_cache()
        import server
        self.server_mod = server
        monkeypatch.setattr(server, "DEV_MODE", True)
        self._srv = None
        self._thread = None

    def close(self):
        if self._srv is not None:
            self._srv.shutdown()
            self._srv.server_close()
            self._thread.join(timeout=5)
            self._srv = None

    # -- people and listings -------------------------------------------
    def broker(self, uid, tier=None):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh")
        if hasattr(db, "set_broker_phone"):
            db.set_broker_phone(uid, PHONE)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        if tier:
            db.set_tier(uid, tier, days=30)
        return uid

    def listing(self, uid, base=None, **over):
        parsed = dict(FULL if base is None else base)
        parsed.update(over)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        lid = db.create_listing(uid, parsed=parsed,
                                photo_file_ids=["regen-photo-1"],
                                status="submitted")
        from db import rawdesc
        rawdesc.mark_broker(lid)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
        return lid

    def legacy_post(self, lid, posts):
        """A saved post exactly as the code before REGEN stored it."""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("UPDATE tg_listings SET saved_post = ? WHERE id = ?",
                         (json.dumps(posts, ensure_ascii=False), lid))
            conn.commit()
        finally:
            conn.close()

    def stored_posts(self, lid):
        """{lang: text} as the shared reader returns it."""
        return {lang: db.get_saved_post(lid, lang)
                for lang in db.get_saved_post_langs(lid)}

    def description(self, lid):
        return ((db.get_listing(lid) or {}).get("parsed") or {}).get("description")

    # -- web (real server) ------------------------------------------------
    def _port(self):
        if self._srv is None:
            server = self.server_mod
            self._srv = server.Server(("127.0.0.1", 0), server.Handler)
            self._thread = threading.Thread(target=self._srv.serve_forever,
                                            daemon=True)
            self._thread.start()
        return self._srv.server_address[1]

    def base_url(self):
        return f"http://127.0.0.1:{self._port()}"

    def web(self, method, path, body=None, broker=None):
        port = self._port()
        path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
        headers = {"Content-Type": "application/json"}
        if method == "POST":
            headers["Idempotency-Key"] = uuid.uuid4().hex
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.request(method, path,
                         body=None if body is None else json.dumps(body).encode(),
                         headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            data = json.loads(raw)
        except ValueError:
            data = {"_raw": raw}
        if not isinstance(data, dict):
            data = {"_value": data}
        return resp.status, data

    def web_generate(self, uid, lid, lang="vi"):
        return self.web("POST", f"/api/post/{lid}/generate", {"lang": lang}, uid)

    def web_read(self, uid, lid, lang="vi"):
        return self.web("GET", f"/api/post/{lid}?lang={lang}", None, uid)

    def web_save(self, uid, lid, lang, text):
        return self.web("PUT", f"/api/post/{lid}", {"lang": lang, "text": text}, uid)

    def web_regenerate(self, uid, lid, confirm=False):
        body = {"confirm": True} if confirm else {}
        return self.web("POST", f"/api/post/{lid}/regenerate", body, uid)

    def web_edit(self, uid, lid, fields):
        return self.web("PUT", f"/api/listing/{lid}", {"fields": fields}, uid)

    def web_settings(self, uid):
        return self.web("GET", "/api/post-settings", None, uid)

    def web_set(self, uid, **values):
        return self.web("PUT", "/api/post-settings", values, uid)

    def generated(self, uid, lid, lang="vi"):
        status, body = self.web_generate(uid, lid, lang)
        assert status == 200, (status, body)
        return body.get("text") or ""

    def outdated(self, uid, lid, lang="vi"):
        status, body = self.web_read(uid, lid, lang)
        assert status == 200, (status, body)
        assert "outdated" in body, f"GET /api/post has no outdated flag: {body}"
        return body["outdated"]

    def set_ok(self, uid, **values):
        status, body = self.web_set(uid, **values)
        assert status == 200, (status, body)
        return body

    # -- bot (real router) -------------------------------------------------
    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    async def _drain(self, n=10):
        for _ in range(n):
            await asyncio.sleep(0)

    def tap(self, uid, data, as_user=None):
        """Tap one inline button; return the entries the bot produced."""
        user = as_user if as_user is not None else uid
        cursor = len(self.outbox)

        async def go():
            msg = FakeMessage(self, FakeChat(user), FakeUser(user))
            q = FakeQuery(self, data, FakeUser(user), msg)
            await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(user))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def type_text(self, uid, text):
        cursor = len(self.outbox)

        async def go():
            msg = FakeMessage(self, FakeChat(uid), FakeUser(uid), text=text)
            await bot.on_text(FakeUpdate(message=msg), self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def restart(self):
        """The bot process restarted: in-memory state is gone, DB stays."""
        self.ctxs.clear()
        utils._buffers.clear()

    @staticmethod
    def buttons(entry):
        markup = entry.get("markup")
        rows = getattr(markup, "inline_keyboard", None) or []
        return [(b.text or "", b.callback_data, getattr(b, "web_app", None) or getattr(b, "url", None))
                for row in rows for b in row]

    def last_with_markup(self, entries):
        withm = [e for e in entries if getattr(e.get("markup"), "inline_keyboard", None)]
        assert withm, f"the bot answered without buttons: {[e['text'] for e in entries]}"
        return withm[-1]

    def callback_for(self, entry, label_part):
        hits = [d for t, d, _w in self.buttons(entry)
                if fold(label_part) in fold(t) and d]
        assert hits, (f"no callback button containing {label_part!r}; buttons: "
                      f"{[t for t, _d, _w in self.buttons(entry)]}")
        return hits[0]

    def has_button(self, entry, label_part):
        return any(fold(label_part) in fold(t) and d
                   for t, d, _w in self.buttons(entry))

    def bot_view(self, uid, lid, lang="vi"):
        """Open the bot post view (feat_write.on_write_view) and return it."""
        entries = self.tap(uid, f"writeview:{lid}:{lang}")
        assert entries, "the bot post view sent nothing"
        return entries[-1]

    def bot_generate(self, uid, lid, lang):
        return self.tap(uid, f"writegenlang:{lid}:{lang}")

    def bot_regenerate(self, uid, lid, lang="vi"):
        view = self.bot_view(uid, lid, lang)
        data = self.callback_for(view, REGEN_LABEL)
        return data, self.tap(uid, data)

    def bot_setting_screens(self, uid):
        """postset:open plus every screen one navigation tap away.

        Contract (_spec_regen.md B4): a setting button starts with a marker:
        "✅" (switch on / chosen level), "⬜" (switch off) or "⚪" (level not
        chosen), and carries the value it sets. Any other button whose
        callback starts with "postset:" is navigation. Setting buttons are
        never tapped while exploring. Each screen keeps <= 6 buttons."""
        first = self.tap(uid, "postset:open")
        assert first, "postset:open answered nothing"
        screens = [self.last_with_markup(first)]
        for text, data, _w in self.buttons(screens[0]):
            if (not data or not data.startswith("postset:") or data == "postset:open"
                    or text.startswith(SETTING_MARKS)):
                continue
            nxt = self.tap(uid, data)
            if nxt and getattr(nxt[-1].get("markup"), "inline_keyboard", None):
                screens.append(nxt[-1])
        for screen in screens:
            count = len(self.buttons(screen))
            assert count <= 6, f"a bot message has {count} buttons (owner rule: at most 6)"
        return screens

    def bot_setting_buttons(self, uid):
        """[(text, callback)] of every setting button, in screen order."""
        out = []
        for screen in self.bot_setting_screens(uid):
            out += [(t, d) for t, d, _w in self.buttons(screen)
                    if d and t.startswith(SETTING_MARKS)]
        return out

    def bot_settings_tap(self, uid, label_part):
        """Tap the setting button whose label contains label_part."""
        hits = [d for t, d in self.bot_setting_buttons(uid) if fold(label_part) in fold(t)]
        assert hits, f"setting {label_part!r} not reachable from postset:open in two taps"
        return self.tap(uid, hits[0])

    # -- mini app (real scripts in node) -----------------------------------
    def run_page(self, uid, route, params, steps, confirm=True):
        if not shutil.which("node"):
            import pytest
            pytest.skip("node is not installed")
        cmd = ["node", str(NODE_HARNESS), self.base_url(), str(uid), route,
               json.dumps(params), json.dumps({"steps": steps, "confirm": confirm}),
               str(V2)]
        done = subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", timeout=120, cwd=str(ROOT))
        out = (done.stdout or "").strip().splitlines()
        assert out, f"node harness printed nothing; stderr:\n{done.stderr}"
        try:
            return json.loads(out[-1])
        except ValueError:
            raise AssertionError(f"node harness output is not JSON:\n{done.stdout}\n{done.stderr}")


def post_lines_without_blank(text):
    return [line for line in lines_of(text) if line.strip()]
