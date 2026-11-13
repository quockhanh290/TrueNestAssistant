"""Shared harness for the READERFIX acceptance tests (gate round 0, rules G1/G9).

Spec: _spec_readerfix.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  bot listing paste = feat_intake._process_buffer, the function the 5 second
                      paste window hands the collected texts and photos to
                      (feat_intake.py:443, parse at :469, draft write :508);
  bot client paste  = bot.on_callback / bot.on_text: clients:new ->
                      clients:addmode:paste -> text -> clients:pasteok
                      (feat_clients.py:437-848, parse_query at :306);
  bot client edit   = client:editfield:<id>:requirements -> text
                      (db/client_rules.py:142-155 merge_requirements);
  web               = tests/parity_helpers.web_call, a real HTTP server on
                      port 0 with the demo broker: POST /api/listings/parse
                      (webapp/server.py:286) and POST /api/clients/parse
                      (webapp/server.py:349), both through
                      webapp/api_clients_deals.py:23 parse_text_api.
Every test gets a fresh temporary SQLite file (never broker_bot.db).
All post texts are written for these tests; none is copied from a real post.
"""
import asyncio
import os

import bot
from core import config
import db
from parity_helpers import web_call

OWNER = 7401
OTHER = 7402


class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.title = None
        self.username = None
        self.type = "private"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [29000]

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

    async def reply_text(self, text, reply_markup=None, **_kwargs):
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

    async def edit_message_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup})

    async def edit_message_reply_markup(self, reply_markup=None, **_kwargs):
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
        if self.message:
            return self.message.chat
        return self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id=None, text=None, reply_markup=None, **_kw):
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


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


async def _noop(*_a, **_k):
    return None


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "readerfix_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from intake import feat_intake
        from listings import feat_listings
        from core import utils
        for mod in (utils, bot, feat_clients, feat_intake, feat_listings):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint", "natural_delay"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        # feat_intake.py:487 waits 1-1.5 s before the summary; the wait is
        # not the behaviour under test.
        monkeypatch.setattr(feat_intake.asyncio, "sleep", _fast_sleep)
        for uid in (OWNER, OTHER):
            self.broker(uid)

    def broker(self, uid, tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh", phone="0905123456")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    async def _drain(self):
        for _ in range(12):
            await _REAL_SLEEP(0)

    def tap(self, uid, data):
        cursor = len(self.outbox)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)

        async def go():
            await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def text(self, uid, text):
        cursor = len(self.outbox)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid), text=text)

        async def go():
            await bot.on_text(FakeUpdate(message=msg), self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    # ---------------------------------------------------------- listings

    def paste_listing(self, uid, text):
        """Bot listing paste: the buffer the paste window hands over, with one
        photo (a listing needs a photo, owner 19/10). Returns the parsed
        fields of the draft row that feat_intake.py:508 writes."""
        from intake import feat_intake
        ctx = self.ctx(uid)
        ctx.user_data.pop("confirming", None)
        ctx.user_data.pop("confirming_queue", None)
        asyncio.run(feat_intake._process_buffer(
            uid, {"texts": [text], "photos": ["rf-photo-1"], "chat_id": uid}, ctx))
        # feat_intake.py:519 / :542 keeps the new draft id under "confirming"
        lid = (ctx.user_data.get("confirming") or {}).get("listing_id")
        assert lid is not None, ("paste wrote no draft", self.outbox[-3:])
        row = db.get_listing(lid)
        self.last_listing_id = lid
        return row.get("parsed") or {}

    def confirm_listing(self, uid):
        """Tap Đúng rồi on the summary of the draft paste_listing just wrote
        (cfm:save:<id>, feat_intake.py:908 -> _finalize_after_confirm :836,
        which asks every missing required field, :857-861). Returns the set
        of fields the bot now asks for: the question on screen plus the ones
        queued after it (feat_intake.py:1518 _ask_missing keeps them in
        ctx.user_data["awaiting"]), or, when it sends the broker to the mini
        app form instead, the draft's missing_fields."""
        lid = self.last_listing_id
        self.tap(uid, f"cfm:save:{lid}")
        # popped so the next paste in the same test starts clean
        aw = self.ctx(uid).user_data.pop("awaiting", None) or {}
        if aw.get("listing_id") == lid and aw.get("field") != "web_required_fields":
            return set(aw.get("prompt_fields") or []) | set(aw.get("remaining") or []) \
                | {aw.get("field")}
        return set((db.get_listing(lid) or {}).get("missing_fields") or [])

    def web_client_row(self, cid, uid=OWNER):
        """Mini app client page: GET /api/client/<id> (webapp/server.py:355)."""
        status, body = web_call("GET", f"/api/client/{cid}", None, uid)
        assert status == 200, body
        return body

    def web_listing(self, text, uid=OWNER):
        status, body = web_call("POST", "/api/listings/parse", {"text": text}, uid)
        assert status == 200, body
        return body.get("fields") or {}

    def web_listing_missing(self, text, uid=OWNER):
        """The required fields POST /api/listings/parse reports missing
        (webapp/api_clients_deals.py:30-31, parser.parse_listing "missing")."""
        status, body = web_call("POST", "/api/listings/parse", {"text": text}, uid)
        assert status == 200, body
        return set(body.get("missing") or [])

    # ----------------------------------------------------------- clients

    def paste_client(self, uid, text):
        """Bot paste flow: Paste mode -> text -> Đúng rồi (feat_clients.py:437-848).
        Returns the saved client row, or None if nothing was saved."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)}
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pasteok")
        new = [c for c in db.list_clients(uid, limit=1000) if c["id"] not in before]
        return db.get_client(new[0]["id"]) if new else None

    def web_client(self, text, uid=OWNER):
        status, body = web_call("POST", "/api/clients/parse",
                                {"kind": "client", "text": text}, uid)
        assert status == 200, body
        return (body.get("fields") or {}).get("requirements") or {}

    def edit_client_requirements(self, uid, cid, text):
        self.tap(uid, f"client:editfield:{cid}:requirements")
        self.text(uid, text)
        return db.get_client(cid)


_REAL_SLEEP = asyncio.sleep


async def _fast_sleep(*_a, **_k):
    await _REAL_SLEEP(0)


def is_studio_choice(req):
    """True when a parse_query-style requirements dict (web) or a client row
    (bot) asks for a studio: bedrooms 0, studio in accepted_bedrooms, or
    property_type studio. Field names: parser.py:786 (bedrooms 0.0),
    parser.py:834 (property_type); accepted_bedrooms is the key MATCHFIX B2
    adds (tests/acceptance/matchfix_b2_paste, owner 20/10 item 7)."""
    req = req or {}
    if isinstance(req.get("requirements"), dict):
        req = dict(req, **req["requirements"])
    accepted = {str(x).lower().replace(".0", "") for x in (req.get("accepted_bedrooms") or [])}
    beds = req.get("bedrooms")
    return (beds is not None and float(beds) == 0.0) or "studio" in accepted \
        or "0" in accepted or req.get("property_type") == "studio"


def bedroom_choices(req):
    """Set of bedroom counts asked for, studio as 'studio'."""
    req = req or {}
    if isinstance(req.get("requirements"), dict):
        req = dict(req, **req["requirements"])
    out = {str(x).lower().replace(".0", "") for x in (req.get("accepted_bedrooms") or [])}
    out = {"studio" if x == "0" else x for x in out}
    beds = req.get("bedrooms")
    if beds is not None:
        out.add("studio" if float(beds) == 0.0 else str(int(float(beds))))
    if req.get("property_type") == "studio":
        out.add("studio")
    return out
