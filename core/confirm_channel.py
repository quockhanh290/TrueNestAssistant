"""CHANNELQ (Khanh 27/11): one summary-card slot and one queue per intake channel.

Before: ``user_data["confirming"]`` / ``["confirming_queue"]`` were one slot per broker,
so a card of one channel held the posts of every channel, and /huy typed on Telegram
dropped a Zalo post from the queue (staging trial 27/11, 3PN 18tr).

Now each channel (telegram / zalo / whatsapp) has its own card + queue:
- telegram keeps the legacy keys ``confirming`` / ``confirming_queue`` (so old state,
  tests and every Telegram-only path read exactly what they read before);
- zalo / whatsapp use ``confirming:<ch>`` / ``confirming_queue:<ch>``.

Which slot an access means comes from the channel of the work being done, held in a
context variable: set for every update (``resolve_update``), and scoped explicitly where a
post is turned into a card (its own ``forward_source``) or a job acts for a listing.
Default = telegram.
"""
from __future__ import annotations

import re
from contextlib import contextmanager
from contextvars import ContextVar

CHANNELS = ("telegram", "zalo", "whatsapp")
BRIDGE_CHANNELS = ("zalo", "whatsapp")
_SOURCE_LABELS = {"zalo": "Zalo", "whatsapp": "WhatsApp"}

_current: ContextVar[str] = ContextVar("confirm_channel", default="telegram")
_LISTING_ID = re.compile(r"tg:[0-9a-f]{12}")
# update_id -> channel for the bridge's typed answers (they carry no forward origin).
_update_channels: dict[int, str] = {}
_UPDATE_CHANNELS_MAX = 2000


def norm(channel) -> str:
    value = str(channel or "").strip().lower()
    return value if value in CHANNELS else "telegram"


def of_source(forward_source) -> str:
    """forward_source 'Zalo' / 'WhatsApp' -> that channel; anything else -> telegram
    (same mapping as review_queue.channel_of_source)."""
    return {"zalo": "zalo", "whatsapp": "whatsapp"}.get(
        str(forward_source or "").strip().lower(), "telegram")


def source_label(channel) -> str:
    """'zalo' -> 'Zalo' (the forward_source a card of that channel carries); telegram -> ''."""
    return _SOURCE_LABELS.get(norm(channel), "")


def current() -> str:
    return _current.get()


def set_current(channel) -> str:
    ch = norm(channel)
    _current.set(ch)
    return ch


@contextmanager
def scope(channel):
    token = _current.set(norm(channel))
    try:
        yield
    finally:
        _current.reset(token)


def card_key(channel=None) -> str:
    ch = norm(channel) if channel is not None else current()
    return "confirming" if ch == "telegram" else f"confirming:{ch}"


def queue_key(channel=None) -> str:
    ch = norm(channel) if channel is not None else current()
    return "confirming_queue" if ch == "telegram" else f"confirming_queue:{ch}"


CK = card_key
QK = queue_key
CARD_KEYS = tuple(card_key(ch) for ch in CHANNELS)
QUEUE_KEYS = tuple(queue_key(ch) for ch in CHANNELS)
ALL_KEYS = CARD_KEYS + QUEUE_KEYS


def channel_holding(user_data, listing_id):
    """The channel whose card (first) or queue holds ``listing_id``; None if none does."""
    if not listing_id or not isinstance(user_data, dict):
        return None
    for ch in CHANNELS:
        card = user_data.get(card_key(ch))
        if isinstance(card, dict) and card.get("listing_id") == listing_id:
            return ch
    for ch in CHANNELS:
        for item in user_data.get(queue_key(ch)) or []:
            if isinstance(item, dict) and item.get("listing_id") == listing_id:
                return ch
    return None


def drop_listing(user_data, listing_id) -> list:
    """Remove ``listing_id`` from every channel's card and queue (the draft is gone or
    decided). Returns the channels whose CARD was dropped."""
    dropped = []
    if not listing_id or not isinstance(user_data, dict):
        return dropped
    for ch in CHANNELS:
        card = user_data.get(card_key(ch))
        if isinstance(card, dict) and card.get("listing_id") == listing_id:
            user_data.pop(card_key(ch), None)
            dropped.append(ch)
        queue = user_data.get(queue_key(ch))
        if queue:
            kept = [i for i in queue if not (isinstance(i, dict) and i.get("listing_id") == listing_id)]
            if kept:
                user_data[queue_key(ch)] = kept
            else:
                user_data.pop(queue_key(ch), None)
    return dropped


def _listing_channel(listing_id):
    try:
        from db.listings import get_listing
        row = get_listing(listing_id)
    except Exception:
        return None
    if not row:
        return None
    value = str(row.get("source_channel") or "").strip().lower()
    return value if value in CHANNELS else None


def channel_of_listing(user_data, listing_id, default=None):
    """Slot holding the listing, else its stored source_channel, else ``default``."""
    return (channel_holding(user_data, listing_id) or _listing_channel(listing_id)
            or default)


def item_channel(item) -> str:
    """Channel of one legacy card/queue item: the listing's source_channel when stored,
    else its forward_source."""
    if not isinstance(item, dict):
        return "telegram"
    return _listing_channel(item.get("listing_id")) or of_source(item.get("forward_source"))


def split_legacy(user_data) -> int:
    """State written before CHANNELQ kept every channel in the telegram keys. Move each
    Zalo / WhatsApp item to its own channel (card stays a card when that slot is free,
    else it heads that channel's queue). Returns how many items moved."""
    if not isinstance(user_data, dict):
        return 0
    moved = 0
    card = user_data.get("confirming")
    if isinstance(card, dict):
        ch = item_channel(card)
        if ch != "telegram":
            user_data.pop("confirming", None)
            if not isinstance(user_data.get(card_key(ch)), dict):
                user_data[card_key(ch)] = card
            else:
                user_data.setdefault(queue_key(ch), []).insert(0, card)
            moved += 1
    queue = user_data.get("confirming_queue")
    if isinstance(queue, list) and queue:
        keep = []
        for item in queue:
            ch = item_channel(item)
            if ch == "telegram":
                keep.append(item)
                continue
            if not isinstance(user_data.get(card_key(ch)), dict):
                # that channel had nothing on screen: its first post becomes its card
                # (resent once like any restored card) instead of waiting behind nothing
                user_data[card_key(ch)] = item
            else:
                user_data.setdefault(queue_key(ch), []).append(item)
            moved += 1
        if keep:
            user_data["confirming_queue"] = keep
        else:
            user_data.pop("confirming_queue", None)
    tg_queue = user_data.get("confirming_queue")
    if moved and not isinstance(user_data.get("confirming"), dict) and tg_queue:
        # the legacy card went to its own channel: Telegram's next post takes the screen
        user_data["confirming"] = tg_queue.pop(0)
        if not tg_queue:
            user_data.pop("confirming_queue", None)
    return moved


def note_update(update_id, channel) -> None:
    """The bridge tags each update it puts in the queue with its channel."""
    if update_id is None:
        return
    if len(_update_channels) >= _UPDATE_CHANNELS_MAX:
        for key in list(_update_channels)[: _UPDATE_CHANNELS_MAX // 2]:
            _update_channels.pop(key, None)
    _update_channels[int(update_id)] = norm(channel)


def _is_command(text) -> bool:
    return str(text or "").lstrip().startswith("/")


def resolve_update(update, user_data=None) -> str:
    """Channel an update acts in.

    - a button: the channel of the listing it names (the card's own channel), else the
      card the message is, else the bridge channel it was tapped in ("bridge:<ch>:..."),
      else telegram;
    - a message the bridge put in the queue: its channel (forward label / tag);
    - a Telegram reply (not a command) to a summary card: that card's channel;
    - anything else: telegram.
    """
    try:
        q = getattr(update, "callback_query", None)
        if q is not None:
            uid = getattr(getattr(q, "from_user", None), "id", None)
            ids = _LISTING_ID.findall(getattr(q, "data", "") or "")
            for lid in ids:                       # a card / queued post it names
                ch = channel_holding(user_data, lid)
                if ch:
                    return ch
            qid = str(getattr(q, "id", "") or "")
            if qid.startswith("bridge:"):         # tapped on Zalo / WhatsApp
                return norm(qid.split(":")[1])
            for lid in ids:                       # the listing's own channel
                ch = _listing_channel(lid)
                if ch:
                    return ch
            ch = _card_message_channel(user_data, uid, getattr(q, "message", None))
            if ch:
                return ch
            return "telegram"
        tagged = _update_channels.get(getattr(update, "update_id", None))
        if tagged:
            return tagged
        msg = getattr(update, "message", None) or getattr(update, "effective_message", None)
        if msg is None:
            return "telegram"
        from core.utils import get_forward_source
        fs = of_source(get_forward_source(msg))
        if fs != "telegram":
            return fs
        reply = getattr(msg, "reply_to_message", None)
        if reply is not None and not _is_command(getattr(msg, "text", None)):
            uid = getattr(getattr(msg, "from_user", None), "id", None)
            ch = _card_message_channel(user_data, uid, reply, chat=getattr(msg, "chat", None))
            if ch:
                return ch
    except Exception:
        import logging
        logging.getLogger("linh").debug("confirm channel resolve failed", exc_info=True)
    return "telegram"


def _card_message_channel(user_data, uid, msg, chat=None):
    if msg is None or uid is None:
        return None
    chat = chat or getattr(msg, "chat", None)
    chat_id = getattr(chat, "id", None)
    try:
        from db.summary_links import get_summary_card_link
        link = get_summary_card_link(uid, chat_id, getattr(msg, "message_id", None))
    except Exception:
        link = None
    if not link:
        return None
    return channel_of_listing(user_data, link.get("listing_id"))


async def scope_update(update, ctx) -> None:
    """Group -4 TypeHandler: every update runs in its own channel's slot."""
    set_current(resolve_update(update, getattr(ctx, "user_data", None)))
