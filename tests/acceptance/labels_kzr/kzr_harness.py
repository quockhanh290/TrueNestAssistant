"""Shared harness for the LABELS-KZR acceptance tests (gate round 0, rule G1/G9).

Spec: _spec_labels_kzr.md at the worktree root. Owner decision 23/10: the
ko/zh/ru labels of the code table are translated once, stored fixed in
data/listing_codes.json, and posts keep being built by the fixed template
with no AI step at post time.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code
and data/listing_codes.json.

Every post is produced through a real path:
  - web: POST /api/post/<id>/generate on the real webapp/server.py Handler on
    a temporary 127.0.0.1 port (never 8080), DEV_MODE on, ?demo=1&broker_id;
  - bot: bot.on_callback("writegenlang:<id>:<lang>") with fake Telegram
    objects, then the saved post read back through db.get_saved_post.
Fixtures only create brokers (tier pro, because ko/zh/ru posts need the
fb_multilang feature, db/gate.py:31) and listing rows (db.create_listing).

Nothing reaches the network or an AI: every public and provider function of
translate.py is replaced by a spy that records the call and returns None, and
urllib.request.urlopen raises.
"""
import asyncio
import http.client
import json
import os
import re
import sys
import threading
import unicodedata
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEBAPP = ROOT / "webapp"
CODES_JSON = ROOT / "data" / "listing_codes.json"
GOLDEN = Path(__file__).resolve().parent / "golden_vi_en_main_d6936a2.json"
if str(WEBAPP) not in sys.path:
    sys.path.insert(0, str(WEBAPP))

from core import config  # noqa: E402
import db  # noqa: E402
import bot  # noqa: E402
from intake import feat_intake  # noqa: E402
from listings import feat_write  # noqa: E402
from ai import translate  # noqa: E402
from core import utils  # noqa: E402

KZR = ("ko", "zh", "ru")
# Groups whose labels a post prints (post_template.build_post, the lab()
# calls at post_template.py:110, 159, 164, 165, 168, 198 on main d6936a2).
POST_GROUPS = ("property_type", "furnishing", "view", "balcony_direction",
               "amenities", "lease_type", "pet_policy", "foreigner_ok",
               "ev_policy")
# Groups that carry an en label in data/listing_codes.json on main
# (area_landmark has no labels, availability has vi only).
LABEL_GROUPS = POST_GROUPS + ("property_subtype", "electricity_unit",
                              "water_unit")

# Brand-like words that may stay identical to the en label, with the reason
# (spec section C). Key (lang, group, code) -> the one allowed label.
SAME_AS_EN_ALLOWED = {
    ("ru", "amenities", "wifi"): "Wi-Fi",  # Russian rental ads write Wi-Fi in Latin letters
}

# Spied names of translate.py (translate.py:110, 160, 220, 284, 297, 331, 342,
# 399, 464 on main d6936a2). Any call during post building is a failure.
TRANSLATE_SPIED = ("_anthropic", "_call_provider",
                   "translate", "translate_post", "translate_listing",
                   "schedule_listing_translation", "retranslate_posts")

PHONE = "0905123456"

# Six fixture listings; together they use every code of every post group.
BASE = {
    "price_vnd": 15_000_000, "primary_phone": PHONE, "district": "Sơn Trà",
    "ward": "An Hải", "street": "Võ Nguyên Giáp", "building_name": "Toà A",
    "floor_number": 12, "bathrooms": 2, "area_m2": 75,
    "deposit_months": 1, "min_lease_months": 6,
    "management_fee": 500_000, "electricity_price": 3_500,
    "electricity_unit": "per_kwh", "water_price": 100_000,
    "water_unit": "per_person", "available_from": "2026-11-01",
}
FIXTURES = {
    "apartment_full": dict(BASE, property_type="apartment", bedrooms=2,
                           furnishing="full", view=["sea", "city"],
                           balcony_direction="east",
                           amenities=["pool", "gym", "elevator"],
                           lease_type="long_term", pet_policy="small_only",
                           foreigner_ok="yes", ev_policy="allowed"),
    "villa_every_view_amenity": dict(BASE, property_type="villa", bedrooms=4,
                                     furnishing="basic",
                                     view=["sea", "river", "city", "mountain", "bridge",
                                           "park_garden", "pool", "lake", "street",
                                           "panorama"],
                                     balcony_direction="south",
                                     amenities=["pool", "gym", "parking", "balcony",
                                                "security", "wifi", "kitchen", "ac",
                                                "cleaning", "elevator", "washing_machine",
                                                "laundry_service", "dryer",
                                                "rooftop_terrace", "garden", "bathtub",
                                                "spa_sauna", "bbq"],
                                     lease_type="flexible", pet_policy="ask",
                                     foreigner_ok="no", ev_policy="no_charging"),
    "house_empty": dict(BASE, property_type="house", bedrooms=3,
                        furnishing="empty", view=["river"],
                        balcony_direction="west", amenities=["parking", "garden"],
                        lease_type="short_term", pet_policy="not_allowed",
                        foreigner_ok="yes", ev_policy="not_allowed"),
    "commercial": dict(BASE, property_type="commercial", bedrooms=None,
                       furnishing="basic", view=["street"],
                       balcony_direction="north", amenities=["ac", "wifi"],
                       lease_type="long_term", pet_policy="allowed",
                       foreigner_ok="no", ev_policy="allowed"),
    "room": dict(BASE, property_type="room", bedrooms=1, furnishing="full",
                 view=["park_garden"], amenities=["wifi", "laundry_service"],
                 lease_type="short_term", pet_policy="small_only",
                 foreigner_ok="yes", ev_policy="no_charging"),
    "studio": dict(BASE, property_type="studio", bedrooms=0, furnishing="full",
                   view=["lake", "panorama"], balcony_direction="east",
                   amenities=["kitchen", "bathtub"], lease_type="flexible",
                   pet_policy="ask", foreigner_ok="no", ev_policy="not_allowed"),
}
# Free text is left out on purpose: no description, no highlights, so a post
# needs no translation at all and every word in it comes from the template.


def nfc(text):
    return unicodedata.normalize("NFC", text or "")


_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")


def ascii_words(text):
    """Letter tokens (hyphen joined) made only of ASCII letters."""
    return [w for w in _WORD.findall(nfc(text)) if w.isascii()]


def codes_file():
    """data/listing_codes.json read from disk, not the in-memory table."""
    return json.loads(CODES_JSON.read_text(encoding="utf-8"))


def file_label(group, code, lang):
    entry = codes_file().get(group, {}).get(code, {})
    value = entry.get(lang)
    assert isinstance(value, str) and value.strip(), (
        f"data/listing_codes.json has no {lang} label for {group}.{code}: {entry}")
    return value


def english_words():
    """Lower-case ASCII words of every en label of the post groups."""
    table = codes_file()
    words = set()
    for group in POST_GROUPS:
        for entry in table[group].values():
            words |= {w.lower() for w in ascii_words(entry["en"])}
    return words


def allowed_text(lang):
    return [v for (lg, _g, _c), v in SAME_AS_EN_ALLOWED.items() if lg == lang]


def lines_of(text):
    return nfc(text).split("\n")


def line_starting(text, prefix):
    hits = [line for line in lines_of(text) if line.startswith(prefix)]
    assert len(hits) == 1, f"expected one line starting {prefix!r}, got {hits!r} in:\n{text}"
    return hits[0]


async def _instant(*_a, **_k):
    return None


def _no_network(*_a, **_k):
    raise AssertionError("LABELS-KZR acceptance tests must not reach the network")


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
    _mid = [91000]

    def __init__(self, h, chat, user, text=None):
        FakeMessage._mid[0] += 1
        self.message_id = FakeMessage._mid[0]
        self._h = h
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = None
        self.photo = []

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **_k):
        self._h.outbox.append({"chat_id": self.chat.id, "text": text})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)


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
        self._h.outbox.append({"chat_id": self.message.chat.id, "text": text})

    async def edit_message_reply_markup(self, reply_markup=None, **_k):
        return None


class FakeUpdate:
    def __init__(self, callback_query):
        self.message = None
        self.callback_query = callback_query

    @property
    def effective_user(self):
        return self.callback_query.from_user

    @property
    def effective_chat(self):
        return self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id, text, reply_markup=None, **_k):
        self._h.outbox.append({"chat_id": chat_id, "text": text})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def edit_message_text(self, text=None, chat_id=None, **_k):
        self._h.outbox.append({"chat_id": chat_id, "text": text})


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.db_path = os.path.join(str(tmp_path), "labels_kzr_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", self.db_path)
        db.init_db()
        monkeypatch.setattr(asyncio, "sleep", _instant)

        async def _noop(*_a, **_k):
            return None
        for mod in (utils, feat_write, feat_intake, bot):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        self.translate_calls = []
        for name in TRANSLATE_SPIED:
            if hasattr(translate, name):
                monkeypatch.setattr(translate, name, self._spy(name))
        import urllib.request
        monkeypatch.setattr(urllib.request, "urlopen", _no_network)
        if hasattr(translate, "clear_cache"):
            translate.clear_cache()
        import server
        self.server_mod = server
        monkeypatch.setattr(server, "DEV_MODE", True)
        self._srv = None
        self._thread = None
        self._ctx = {}

    def _spy(self, name):
        def spy(*args, **kwargs):
            self.translate_calls.append((name, args[:2]))
            return None
        return spy

    def close(self):
        if self._srv is not None:
            self._srv.shutdown()
            self._srv.server_close()
            self._thread.join(timeout=5)
            self._srv = None

    def broker(self, uid):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh")
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        db.set_tier(uid, "pro", days=30)
        return uid

    def listing(self, uid, name, **over):
        parsed = dict(FIXTURES[name])
        parsed.update(over)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        return db.create_listing(uid, parsed=parsed,
                                 photo_file_ids=["kzr-photo-1"],
                                 status="submitted")

    def _port(self):
        if self._srv is None:
            server = self.server_mod
            self._srv = server.Server(("127.0.0.1", 0), server.Handler)
            self._thread = threading.Thread(target=self._srv.serve_forever,
                                            daemon=True)
            self._thread.start()
        return self._srv.server_address[1]

    def web_post(self, uid, lid, lang):
        """POST /api/post/<id>/generate (webapp/server.py:317)."""
        port = self._port()
        path = f"/api/post/{lid}/generate?demo=1&broker_id={uid}"
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.request("POST", path, body=json.dumps({"lang": lang}).encode(),
                         headers={"Content-Type": "application/json",
                                  "Idempotency-Key": uuid.uuid4().hex})
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        body = json.loads(raw)
        assert resp.status == 200, (resp.status, body)
        text = body.get("text") or ""
        assert text.strip(), f"empty {lang} post: {body}"
        return text

    def bot_post(self, uid, lid, lang):
        """Bot button writegenlang (bot.py:1029), then the saved post."""
        user = uid

        async def go():
            msg = FakeMessage(self, FakeChat(user), FakeUser(user))
            q = FakeQuery(self, f"writegenlang:{lid}:{lang}", FakeUser(user), msg)
            ctx = self._ctx.setdefault(user, FakeCtx(self))
            await bot.on_callback(FakeUpdate(q), ctx)
            for _ in range(10):
                await asyncio.sleep(0)
        asyncio.run(go())
        text = db.get_saved_post(lid, lang)
        assert text and text.strip(), f"the bot saved no {lang} post for {lid}"
        return text
