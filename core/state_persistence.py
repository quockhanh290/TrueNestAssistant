"""Keep the intake's waiting states across bot restarts.

Research 6/11 (.coord/research/inbox-2026-11-06.md): the summary-card queue,
stray-photo questions, duplicate questions and forward pairing lived only in
ctx.user_data, so every restart (58 in four days) dropped them silently.
This persistence stores only the intake keys below, as JSON in the bot DB.
Anything that is not plain JSON is skipped and logged, never pickled.
"""
from __future__ import annotations

import json
import logging
import time
from contextlib import closing
from copy import deepcopy

from telegram.ext import BasePersistence, PersistenceInput

log = logging.getLogger("linh")

from core.confirm_channel import ALL_KEYS as _CONFIRM_KEYS, CARD_KEYS as _CARD_KEYS, split_legacy
from core.confirm_channel import ChannelUserData, scoped_keys

KEPT_KEYS = (
    # CHANNELQ: "confirming" / "confirming_queue" (telegram) + one card/queue per bridge channel
    *_CONFIRM_KEYS,
    "stray_photos",
    "stray_photo",
    "bill_offers",                 # DEBTPHOTO2: the "this is a bill" button must survive a restart
    "photo_back",                  # PHOTOLATEST: the "Trả ảnh về bài cũ" button must survive a restart
    "dup_questions",
    "imgdup_check",
    "paste_duplicate_links",
    # CHANNELQ phần 2: typed steps, one slot per channel (plain key = telegram)
    *scoped_keys("dup_check"),
    *scoped_keys("forward_join"),
    *scoped_keys("awaiting"),
    *scoped_keys("editing"),
    # PENDSKIP (04/12): the questions a broker has not answered yet must survive a restart (spec 1.1-4)
    "onboarding",
    "onboarding2",
    "editing_contact",
    "pending_question",
    "same_post_sibling",
)


def _connect():
    from db.core import connect
    return connect()


def _migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS bot_user_state ("
        "user_id INTEGER PRIMARY KEY, data TEXT NOT NULL, updated_at REAL NOT NULL)")


def kept_part(user_data) -> dict:
    """The JSON-safe intake keys of one user's data."""
    out = {}
    for key in KEPT_KEYS:
        # raw keys: ChannelUserData would map "awaiting" to the current channel's slot
        if not dict.__contains__(user_data or {}, key):
            continue
        value = dict.__getitem__(user_data, key)
        if value is None:
            continue
        try:
            json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            log.warning("state persistence: %s is not JSON, not kept", key)
            continue
        if key == "photo_back" and isinstance(value, dict):
            # PHOTOLATEST: an entry lives 24 h; expired ones are dropped here so the key never grows
            value = {k: v for k, v in value.items()
                     if isinstance(v, dict) and time.time() - (v.get("at") or 0) <= 24 * 3600}
            if not value:
                continue
        out[key] = value
    return out


class IntakeStatePersistence(BasePersistence):
    """user_data only, the intake keys only, in the bot_user_state table."""

    def __init__(self, update_interval: float = 5):
        super().__init__(
            store_data=PersistenceInput(
                bot_data=False, chat_data=False, user_data=True, callback_data=False),
            update_interval=update_interval)
        self._last: dict[int, str] = {}

    async def get_user_data(self):
        data: dict[int, dict] = {}
        with closing(_connect()) as conn:
            _migrate(conn)
            rows = conn.execute("SELECT user_id, data FROM bot_user_state").fetchall()
        for user_id, raw in rows:
            try:
                value = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(value, dict) and value:
                # CHANNELQ: state saved before the per-channel slots kept every channel
                # in the telegram keys; give Zalo / WhatsApp posts back their own slot.
                try:
                    split_legacy(value)
                except Exception:
                    log.warning("state persistence: channel split failed", exc_info=True)
                for card_key in _CARD_KEYS:
                    confirming = value.get(card_key)
                    if not isinstance(confirming, dict):
                        continue
                    # Chỉ đánh dấu thẻ còn mở thật; trạng thái giả/cũ không được
                    # biến thành một lần nhắc gửi lại sau khi khởi động.
                    from db.listings import get_listing
                    listing = get_listing(confirming.get("listing_id"))
                    if (listing and listing.get("broker_id") == int(user_id)
                            and listing.get("status") in ("draft", "pending_info")):
                        confirming["restored"] = True
                        confirming.pop("resent", None)
                data[int(user_id)] = ChannelUserData(value)
                self._last[int(user_id)] = raw
        return data

    async def update_user_data(self, user_id: int, data: dict) -> None:
        kept = kept_part(data)
        raw = json.dumps(kept, ensure_ascii=False, sort_keys=True)
        if self._last.get(user_id) == raw:
            return
        with closing(_connect()) as conn:
            _migrate(conn)
            if kept:
                conn.execute(
                    "INSERT INTO bot_user_state(user_id, data, updated_at) VALUES (?,?,?) "
                    "ON CONFLICT(user_id) DO UPDATE SET data=excluded.data, "
                    "updated_at=excluded.updated_at",
                    (user_id, raw, time.time()))
            else:
                conn.execute("DELETE FROM bot_user_state WHERE user_id=?", (user_id,))
            conn.commit()
        self._last[user_id] = raw

    async def drop_user_data(self, user_id: int) -> None:
        with closing(_connect()) as conn:
            _migrate(conn)
            conn.execute("DELETE FROM bot_user_state WHERE user_id=?", (user_id,))
            conn.commit()
        self._last.pop(user_id, None)

    async def refresh_user_data(self, user_id: int, user_data: dict) -> None:
        return None

    # Not stored: chat data, bot data, callback data, conversations.
    async def get_chat_data(self):
        return {}

    async def get_bot_data(self):
        return {}

    async def get_callback_data(self):
        return None

    async def get_conversations(self, name: str):
        return {}

    async def update_chat_data(self, chat_id: int, data) -> None:
        return None

    async def update_bot_data(self, data) -> None:
        return None

    async def update_callback_data(self, data) -> None:
        return None

    async def update_conversation(self, name, key, new_state) -> None:
        return None

    async def drop_chat_data(self, chat_id: int) -> None:
        return None

    async def refresh_chat_data(self, chat_id: int, chat_data) -> None:
        return None

    async def refresh_bot_data(self, bot_data) -> None:
        return None

    async def flush(self) -> None:
        return None


def snapshot(user_data) -> dict:
    """Deep copy of the kept part (for tests and logging)."""
    return deepcopy(kept_part(user_data))
