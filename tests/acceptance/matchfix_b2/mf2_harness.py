"""Shared harness for the MATCHFIX B part 2 acceptance tests (gate round 0, rule G1).

Spec: _spec_matchfix_b2.md at the worktree root (copy of
docs/design/matchfix-b2-r2web-2026-10-23.md), owner decisions 20/10
(memory project-match-fix-decisions-20-10) and 21/10 (H decisions: a budget
written as "den/toi da/tam 5tr" must be read as the maximum).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  bot  = bot.on_callback / bot.on_text with fake Telegram objects,
  web  = tests/parity_helpers.web_call (a real HTTP server on port 0, demo
         broker), and
  page = the real mini app files ui2.js + pages-more.js run in node with the
         payload the real server just returned.
Every test gets a fresh temporary SQLite file (never broker_bot.db).
"""
import asyncio
import json
import os
import subprocess
import unicodedata
from pathlib import Path

import bot
from core import config
import db
import db.matching as matching
from parity_helpers import web_call

ROOT = Path(__file__).resolve().parents[3]
UI_JS = ROOT / "webapp" / "static" / "v2" / "ui2.js"
PAGES_MORE_JS = ROOT / "webapp" / "static" / "v2" / "pages-more.js"

OWNER = 7201       # the broker who owns clients and listings
OTHER = 7202       # a second broker (cross-broker side)

# The 12 required listing fields, owner decision 20/10 (REQSPECS list,
# D:/TrueNest/TrueNestCodex41/db/listing_rules.py:38-42). "photos" is left out
# of the per-field tests: a listing without photos is already unsendable on
# base (db/matching.py is_sendable), so it cannot show a red test.
REQUIRED_FIELDS_DECIDED = (
    "price_vnd", "primary_phone", "district", "bedrooms", "bathrooms",
    "property_type", "furnishing", "available_from", "min_lease_months",
    "deposit_months", "pet_policy",
)

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
    "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}

# Old bot sentence for an empty match list (feat_clients.py:1469-1499).
OLD_LOOSEN_HINT = "nới nhu cầu"
# Old web empty-state sentence (pages-more.js:141).
OLD_WEB_LOOSEN_HINT = "Thử nới ngân sách"


def fold(text):
    """Lower case, no Vietnamese marks, d for đ: for wording-tolerant checks."""
    text = unicodedata.normalize("NFD", str(text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d")


# ---------------------------------------------------------------- fakes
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
    _mid = [9000]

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


# ---------------------------------------------------------------- harness
class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "mf2_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from core import utils
        for mod in (utils, bot, feat_clients):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        for uid in (OWNER, OTHER):
            self.broker(uid)

    # -- people and data ----------------------------------------------
    def broker(self, uid, tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid=OWNER, drop=(), **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        for key in drop:
            parsed.pop(key, None)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        return db.create_listing(uid, status="submitted", parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"])

    def client(self, uid=OWNER, name="Lan", phone="", **requirements):
        return db.create_client(uid, name=name, phone=phone,
                                requirements=requirements)

    # -- bot ----------------------------------------------------------
    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    async def _drain(self):
        for _ in range(12):
            await asyncio.sleep(0)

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

    @staticmethod
    def texts(entries, chat_id=None):
        return "\n".join(e.get("text") or "" for e in entries
                         if chat_id is None or e.get("chat_id") == chat_id)

    @staticmethod
    def buttons(entries):
        out = []
        for e in entries:
            markup = e.get("markup")
            for row in getattr(markup, "inline_keyboard", None) or []:
                for b in row:
                    out.append((b.text, b.callback_data or ""))
        return out

    def paste_client(self, uid, text):
        """Bot paste flow: Paste mode -> text -> Đúng rồi (feat_clients.py:437-848).
        Returns the saved client row, or None if nothing was saved."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)} \
            if hasattr(db, "list_clients") else set()
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pasteok")
        rows = db.list_clients(uid, limit=1000)
        new = [c for c in rows if c["id"] not in before]
        return db.get_client(new[0]["id"]) if new else None

    # -- web ----------------------------------------------------------
    @staticmethod
    def web(method, path, body=None, uid=OWNER):
        return web_call(method, path, body, uid)


def item_text(item):
    """Every string inside one web item, joined (wording-tolerant search)."""
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
    walk(item)
    return "\n".join(out)


NODE_DRIVER = r'''
const fs=require('fs'),vm=require('vm'),routes={};
const args=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
function el(){return {innerHTML:'',textContent:'',hidden:false,addEventListener:()=>{},querySelectorAll:()=>[],querySelector:()=>null,setAttribute:()=>{},scrollIntoView:()=>{}};}
const body=el(); const host={innerHTML:'',querySelector:()=>body,querySelectorAll:()=>[],addEventListener:()=>{}};
const P=(x)=>Promise.resolve(x);
const api={newKey:()=>'k'};
Object.keys(args.api).forEach(k=>{api[k]=()=>P(args.api[k]);});
const noop=()=>{};
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:noop},
  TrueNestPlatform:{haptic:{tap:noop,select:noop,success:noop,error:noop},openTelegramShare:()=>false},
  TrueNestAPI:api,navigator:{},setTimeout:noop,clearTimeout:noop};
let out={};
try{
  vm.runInThisContext(fs.readFileSync(args.ui,'utf8'));
  vm.runInThisContext(fs.readFileSync(args.page,'utf8'));
  const U=window.TrueNestUI;
  U.load=(e,loader,render,o)=>{loader().then(d=>{e.innerHTML=render(d);if(o&&o.onData)o.onData(d);}).catch(err=>{out.error=String(err&&err.stack||err);});return {reload:noop};};
  routes[args.route]({params:args.params,el:host,setTitle:noop});
}catch(err){out.error=String(err&&err.stack||err);}
setTimeout(()=>{out.html=body.innerHTML;console.log(JSON.stringify(out));},50);
'''


def render_page(tmp_path, route, params, api_payloads, page=PAGES_MORE_JS):
    """Run the real mini app route in node with the given API answers.
    Returns {"html": ..., "error": ...}."""
    spec = {"ui": str(UI_JS), "page": str(page), "route": route,
            "params": params, "api": api_payloads}
    arg = Path(tmp_path) / "node_args.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    out = subprocess.run(["node", "-e", NODE_DRIVER, str(arg)],
                         capture_output=True, text=True, encoding="utf-8",
                         timeout=60)
    try:
        return json.loads(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"html": "", "error": (out.stderr or out.stdout)[-2000:]}


def shared_reason(uid, client_id):
    """Reason from the one shared matcher (db/matching.py client_matches)."""
    c = db.get_client(client_id)
    return matching.client_matches(uid, c).get("reason")
