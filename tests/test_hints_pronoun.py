"""Pronoun rendering and delivery for contextual hints and tips."""

import asyncio
import re
from unittest.mock import patch

import bot
import db
from broker_clients import feat_clients
from intake import feat_intake
from core import hints
from core.utils import get_pronoun


LOWER_SENTENCE_START = re.compile(
    r"(?:^|[\n.!?]\s*|[\u2300-\U0001FAFF]\s)(?:anh|chị)\b"
)
ANH_WORD = re.compile(r"\banh\b", re.IGNORECASE)


def setup_function():
    db.init_db()


def _all_hint_and_tip_texts(pronoun):
    texts = [
        hints.get_hint_text(key, pronoun=pronoun)
        for key in hints.HINTS
    ]
    texts.extend([
        hints.tip_after_listing(1, pronoun=pronoun),
        hints.tip_after_listing(5, pronoun=pronoun),
        hints.tip_after_client(1, pronoun=pronoun),
    ])
    return texts


def test_every_hint_and_tip_renders_each_pronoun_without_lowercase_starts():
    for pronoun in ("anh", "chị"):
        texts = _all_hint_and_tip_texts(pronoun)
        assert all(text is not None for text in texts)
        assert all(not LOWER_SENTENCE_START.search(text) for text in texts)
        if pronoun == "chị":
            assert all(not ANH_WORD.search(text) for text in texts)


def test_get_hint_text_renders_chi_when_mutated_to_ignore_pronoun():
    text = hints.get_hint_text("clients", pronoun="chị")

    assert "Chị thêm khách" in text
    assert not ANH_WORD.search(text)


class _User:
    def __init__(self, user_id):
        self.id = user_id


class _HintQuery:
    def __init__(self, user_id):
        self.from_user = _User(user_id)
        self.texts = []

    async def edit_message_text(self, text, **_kwargs):
        self.texts.append(text)

    async def answer(self, *_a, **_k):   # NUTBOT 08/12: hints answer the tap first
        return True


class _HintUpdate:
    def __init__(self, user_id):
        self.callback_query = _HintQuery(user_id)


class _Context:
    def __init__(self, bot_instance=None):
        self.user_data = {}
        self.bot = bot_instance


class _Message:
    def __init__(self, chat_id):
        self.chat_id = chat_id
        self.texts = []

    async def reply_text(self, text, **_kwargs):
        self.texts.append(text)


class _SendingBot:
    def __init__(self):
        self.texts = []

    async def send_message(self, chat_id=None, text=None, **_kwargs):
        self.texts.append(text)


def test_bot_hint_call_site_passes_chi_for_chi_broker():
    uid = 98001
    db.get_or_create_broker(uid, "hint-chi")
    db.update_broker(uid, pronoun="chị")
    update = _HintUpdate(uid)

    shown = asyncio.run(bot._maybe_show_hint(
        update, _Context(), "menu:clients", lambda: None))

    assert shown is True
    assert "Chị thêm khách" in update.callback_query.texts[0]


def test_client_tip_call_site_passes_chi_for_chi_broker():
    uid = 98002
    db.get_or_create_broker(uid, "client-chi")
    db.update_broker(uid, pronoun="chị")
    received = []

    def tip_after_client(count, *, pronoun="anh"):
        received.append((count, pronoun))
        return "tip chị"

    with patch.object(hints, "tip_after_client", tip_after_client):
        asyncio.run(feat_clients._finish_add_client(
            _Message(uid), _Context(_SendingBot()), uid,
            {"name": "Lan", "phone": "0901234567",
             "requirements_raw": "Cần căn hộ", "requirements": {}},
            "normal", get_pronoun(uid)))

    assert received == [(1, "chị")]


def test_listing_tip_call_site_passes_chi_for_chi_broker():
    uid = 98003
    db.get_or_create_broker(uid, "listing-chi")
    db.update_broker(uid, pronoun="chị")
    received = []

    def tip_after_listing(count, *, pronoun="anh"):
        received.append((count, pronoun))
        return "tip chị"

    async def no_write_post(*_args, **_kwargs):
        return False

    async def no_promote(*_args, **_kwargs):
        return None

    update = type("Update", (), {"message": _Message(uid)})()
    context = _Context(_SendingBot())
    listing = {"parsed": {}, "content_hash": None, "photo_file_ids": ["p1"]}
    with patch.object(feat_intake.db, "get_listing", return_value=listing), \
         patch.object(feat_intake.write_core, "submit_listing",
                      return_value={"submitted": True}), \
         patch("listings.feat_write._maybe_write_post_finish", no_write_post), \
         patch.object(feat_intake, "listing_line", return_value="Căn A"), \
         patch.object(feat_intake.db, "count_broker_listings", return_value=1), \
         patch.object(feat_intake, "_promote_next_confirming", no_promote), \
         patch.object(hints, "tip_after_listing", tip_after_listing):
        asyncio.run(feat_intake._try_final_submit(
            update, context, uid, "listing-1", uid, get_pronoun(uid), False))

    assert received == [(1, "chị")]
