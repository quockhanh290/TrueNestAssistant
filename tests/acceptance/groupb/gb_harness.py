"""Shared harness for the GROUPB acceptance tests (gate round 0, 25/10/2026).

Spec: _spec_groupb.md at the repo root (items S8, R4, V5, E4 of
docs/reviews/e2e-gaps-ranked-2026-10-25.md). Built from the DATALOSS harness
(tests/acceptance/dataloss/dl_harness.py, read-only) plus: the bot outbox
poller (feat_match.process_outbox_notifications), a pinned Vietnam clock
(db.vntime.now), the morning brief builder and the reminder tick.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  bot  = bot.on_callback / bot.on_text with fake Telegram objects;
  web  = the real webapp/server.py Handler on 127.0.0.1 port 0 (demo auth,
         DEV_MODE patched on, as tests/acceptance/clientbr_web does);
  page = the real v2 scripts in node through the read-only page runner
         tests/acceptance/groupb/gb_page.js, a copy of dataloss/dl_page_r1.js (PF.confirm is recorded in
         "confirms" and answered with plan["confirm"]).
Every test gets a fresh temporary SQLite file (BOT_DB_PATH, never
broker_bot.db) and a temporary PHOTO_DIR.
"""
import asyncio
import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path

import bot
from core import config
import db
from core import utils

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
NODE_PAGE = ROOT / "tests" / "acceptance" / "groupb" / "gb_page.js"

OWNER = 7701      # the broker under test (Pro, says "anh")
OTHER = 7702      # another broker (Pro, says "chị")

# XF: one strict xfail reason for every red test of the lane.
XF = "GROUPB round 0: red on main dce9b81 until the lane lands"

FULL_PARSED = {
    "price_vnd": 9_500_000, "primary_phone": "0905123456",
    "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1, "area_m2": 40.0,
    "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}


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
    _mid = [39000]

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
        self.reply_to_message = None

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

    async def edit_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.chat.id,
                               "text": text, "markup": reply_markup})


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message
        self.answers = []

    async def answer(self, text=None, show_alert=False, **_k):
        self.answers.append({"text": text, "show_alert": show_alert})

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
        return self.message.chat if self.message else self.callback_query.message.chat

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

    async def send_media_group(self, chat_id, media, **_kw):
        self._h.outbox.append({"kind": "album", "chat_id": chat_id,
                               "text": "", "markup": None, "count": len(media)})
        return []

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))

    async def edit_message_text(self, *_a, **_k):
        return None

    async def set_message_reaction(self, *_a, **_k):
        return None


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []
        self.job_queue = None


async def _noop(*_a, **_k):
    return None


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        self.last_query = None
        path = os.path.join(str(tmp_path), "groupb_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        monkeypatch.setenv("PHOTO_DIR", os.path.join(str(tmp_path), "photos"))
        self.photo_dir = os.path.join(str(tmp_path), "photos")
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from intake import feat_intake
        from listings import feat_listings
        from listings import feat_stale
        from broker_clients import feat_viewings
        for mod in (utils, bot, feat_clients, feat_intake, feat_listings, feat_stale, feat_viewings):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint", "natural_delay"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        utils._buffers.clear()
        webapp = str(ROOT / "webapp")
        if webapp not in sys.path:
            sys.path.insert(0, webapp)
        import server
        self.server_mod = server
        monkeypatch.setattr(server, "DEV_MODE", True)
        self._srv = None
        self._thread = None
        self.broker(OWNER)

    def close(self):
        utils._buffers.clear()
        if self._srv is not None:
            self._srv.shutdown()
            self._srv.server_close()
            self._thread.join(timeout=5)
            self._srv = None

    # -- people and rows ------------------------------------------------
    def broker(self, uid, pronoun="anh", tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun=pronoun, phone="0905123456")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid=OWNER, photos=3, status="submitted", **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        ids = [f"dl-photo-{uuid.uuid4().hex[:8]}" for _ in range(photos)]
        return db.create_listing(uid, status=status, parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=ids, missing_fields=[])

    def client(self, uid=OWNER, name="Khách Thử 01", status="new", **req):
        """A client whose requirements match FULL_PARSED unless overridden."""
        requirements = {"bedrooms": 2, "district": "Sơn Trà",
                        "max_price": 12_000_000}
        requirements.update(req)
        cid = db.create_client(uid, name=name, requirements=requirements,
                               status=status)
        db.touch_contact(cid, broker_id=uid)          # contacted just now
        return cid

    def viewing(self, cid, lid, uid=OWNER, at=None, hours_ago=2,
                client_name="Khách Thử 01"):
        """A scheduled viewing at ``at`` (aware datetime) or hours_ago."""
        ts = int(at.timestamp()) if at is not None else int(time.time()) - hours_ago * 3600
        return db.create_viewing(uid, client_id=cid, client_name=client_name,
                                 listing_id=lid, scheduled_at=ts)

    def pin_clock(self, when):
        """Pin the shared Vietnam clock (db.vntime.now, rule R12)."""
        from db import vntime
        self.mp.setattr(vntime, "now", lambda: when.astimezone(vntime.VN_TZ))

    def set_confirmed(self, lid, days_ago):
        """Move a listing's freshness clock (confirmed_at, then updated_at)."""
        ts = int(time.time()) - int(days_ago * 86400)
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as conn:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
            sets = ", ".join(f"{c} = ?" for c in ("confirmed_at", "updated_at", "created_at")
                             if c in cols)
            n = sets.count("?")
            conn.execute(f"UPDATE tg_listings SET {sets} WHERE id = ?", (ts,) * n + (lid,))
            conn.commit()

    # -- bot outbox poller (feat_match.py:758) ----------------------------
    def flush_outbox(self):
        from broker_clients import feat_match
        cursor = len(self.outbox)

        async def go():
            await feat_match.process_outbox_notifications(self.ctx(0), _release_expired=False)
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def outbox_rows(self, ntype=None):
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            try:
                rows = [dict(r) for r in conn.execute(
                    "SELECT * FROM outbox_notifications ORDER BY created_at").fetchall()]
            except sqlite3.OperationalError:
                return []
        return [r for r in rows if ntype is None or r["ntype"] == ntype]

    # -- morning brief (feat_remind_digests.py, the 07:30 job's builder) ----
    def morning_brief(self, uid, now):
        from reminders import feat_remind_digests
        start_ts, noon_ts, end_ts = feat_remind_digests._bounds(now)
        return feat_remind_digests._morning(uid, now, start_ts, noon_ts, end_ts)

    # -- bot ------------------------------------------------------------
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
        self.last_query = q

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

    def bot_save_listing(self, text, photos=("gb-p1", "gb-p2", "gb-p3"), uid=OWNER):
        """The bot's own listing path: paste flush (feat_intake._process_buffer),
        "➡️ Bỏ qua, tiếp tục" (cfm:hl_done:<id>), "✅ Đúng rồi, lưu tin"
        (cfm:save:<id>), measured on main dce9b81. Returns (listing_id, entries)."""
        from intake import feat_intake
        before = {l["id"] for l in db.list_broker_listings(uid, limit=1000, statuses=None)}
        cursor = len(self.outbox)
        buf = {"chat_id": uid, "texts": [text], "photos": list(photos)}

        async def go():
            await feat_intake._process_buffer(uid, buf, self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        new = [l["id"] for l in db.list_broker_listings(uid, limit=1000, statuses=None)
               if l["id"] not in before]
        assert len(new) == 1, f"setup: the paste made {len(new)} listings"
        lid = new[0]
        self.tap(uid, f"cfm:hl_done:{lid}")
        self.tap(uid, f"cfm:save:{lid}")
        assert db.get_listing(lid)["status"] == "submitted",             f"setup: bot save left the listing {db.get_listing(lid)['status']}"
        return lid, self.outbox[cursor:]

    # -- web ------------------------------------------------------------
    def _port(self):
        if self._srv is None:
            server = self.server_mod
            self._srv = server.Server(("127.0.0.1", 0), server.Handler)
            self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
            self._thread.start()
        return self._srv.server_address[1]

    def base_url(self):
        return f"http://127.0.0.1:{self._port()}"

    def web(self, method, path, body=None, uid=OWNER, raw=None, ctype="application/json"):
        port = self._port()
        path += ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"
        headers = {"Content-Type": ctype}
        if method == "POST":
            headers["Idempotency-Key"] = uuid.uuid4().hex
        payload = raw if raw is not None else (None if body is None else json.dumps(body).encode())
        if payload is not None:
            headers["Content-Length"] = str(len(payload))
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.request(method, path, body=payload, headers=headers)
            resp = conn.getresponse()
            text = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            return resp.status, json.loads(text)
        except ValueError:
            return resp.status, text

    # -- mini app page in node ------------------------------------------
    def run_page(self, route, params, steps, confirm=True, uid=OWNER):
        if not shutil.which("node"):
            import pytest
            pytest.skip("node is not installed")
        cmd = ["node", str(NODE_PAGE), self.base_url(), str(uid), route,
               json.dumps(params), json.dumps({"steps": steps, "confirm": confirm}),
               str(V2)]
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              timeout=120, cwd=str(ROOT))
        out = (done.stdout or "").strip().splitlines()
        assert out, f"node harness printed nothing; stderr:\n{done.stderr}"
        try:
            res = json.loads(out[-1])
        except ValueError:
            raise AssertionError(f"node harness output is not JSON:\n{done.stdout}\n{done.stderr}")
        assert res.get("ok"), res.get("error")
        assert not res.get("loadErrors"), res["loadErrors"]
        return res


# ---------------------------------------------------------------- helpers
def to_user(entries, uid=OWNER):
    return [e for e in entries if e.get("chat_id") == uid and e.get("kind") != "album"]


def buttons(entry):
    markup = (entry or {}).get("markup")
    rows = getattr(markup, "inline_keyboard", None) or []
    return [b for row in rows for b in row]


def find_button(entries, *words):
    """Last button (newest message first) whose label holds one of words."""
    for entry in reversed(to_user(entries)):
        for b in buttons(entry):
            label = (getattr(b, "text", "") or "").lower()
            if any(w.lower() in label for w in words):
                return b
    return None


def photo_total(lid):
    from media import listing_photos
    return listing_photos.photo_count(db.get_listing(lid))


def stored(lid):
    return db.get_listing(lid)["parsed"]


def viewing_row(vid):
    return db.get_viewing(vid)


def labels(entry):
    return [getattr(b, "text", "") or "" for b in buttons(entry)]


def button_with(entry, *words):
    for b in buttons(entry):
        label = (getattr(b, "text", "") or "").lower()
        if any(w.lower() in label for w in words):
            return b
    return None


def followup_ids(uid=OWNER):
    from db import today
    return [c["id"] for c in today.followup_clients_for(uid, limit=None)]


def count_files(folder):
    if not os.path.isdir(folder):
        return 0
    return sum(len(files) for _r, _d, files in os.walk(folder))
