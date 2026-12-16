"""GROUPINTAKE (Khanh 29/11): a broker adds the bot to his own Telegram group; listing posts in that group go into
the stock of the person who SENT each message, and the bot says nothing in the group.

How (no parallel intake flow):
- core.group_guard still stops every group message in handler group -5.  Before it stops one, it hands the
  message to ``relay``.  A listing post from a registered broker is wrapped as a private-chat update of that
  broker (``PrivateView`` / ``PrivateUpdate``) and fed to the normal private handlers (bot.on_text,
  feat_intake.on_photo): album collection, drafts, missing-field questions and the summary card are the private
  flow, and every answer goes to the sender's private chat with the bot.
- The view's message id is synthetic (>= GROUP_MID_BASE): the group message does not exist in the private chat.
  ``GroupMidRequest`` (wrapped around the Bot API request) drops a quote of such an id and swallows a reaction on
  it, so nothing quotes or reacts to a wrong private message and nothing is ever sent to the group.
- Noise filter before any AI: a text needs the rule verdict "listing" and must not be off topic (rules only);
  a photo needs such a caption, or belongs to an album / follows a post (10 minutes) already let through.
  FIX5: a photo without text before any post is held silently 5 minutes; the sender's post text releases it.
- Anonymous admins (sender_chat / GroupAnonymousBot), bots, channel posts, edits: skipped, one log line without
  content.  An unregistered person is skipped too (one log line without content), but if the message looks like a
  listing post ``_notify_dropped`` sends him one private line (``NOTICE_TEXT["not_registered"]``), at most once
  per day (persisted in db.group_notice); it only arrives if he has opened the bot before.
  A 403 (the sender blocked the bot) is logged, never raised.
- ``on_my_chat_member``: the bot added to a group by someone who is not a registered broker leaves silently; a
  registered broker gets one private line (``JOINED_TEXT``).
"""
import asyncio
import contextvars
import json
import logging
import re
import time
from urllib.parse import urlparse

from telegram.error import Forbidden
from telegram.request import BaseRequest

log = logging.getLogger(__name__)

GROUP_MID_BASE = 2 ** 52          # bridge fake ids are ~1.8e12, real Telegram ids < 2**31
ANON_ADMIN_ID = 1087968824        # @GroupAnonymousBot
FOLLOW_WINDOW = 600               # LATEPHOTO: photos up to 10 minutes after a post join it

_relayed = contextvars.ContextVar("group_intake_chat", default=None)
_albums = {}                      # (group chat id, uid, media_group_id) -> time let through
_recent_post = {}                 # (group chat id, uid) -> time of the last post let through
# FIX5 (Khanh 29/11, "cho 5' thôi"): a photo without text that no post let through yet is held here, silently; the
# post text of the SAME sender in the SAME group within HOLD_WINDOW relays the photos first, then the text, so the
# private flow sees "photo, then its text" as one post.  Unclaimed photos are dropped as before (memory only).
HOLD_WINDOW = 300
_held_photos = {}                 # (group chat id, uid) -> [{"update": update, "at": time}]


# GROUPPACK (Khanh 29/11 "làm cả gói").  State is in the DB (the bot restarts on every deploy):
#   group_post_seen      (broker, post hash, group, time, title, confirmed): the post went through in that group
#   group_listing_origin (listing id -> group title): the card of THAT listing says "Từ nhóm ..."
# 1. The label belongs to the listing, not to the person: every card is built from the listing (feat_intake
#    ._confirm_summary), so a later private card, a supplement or an edit button never mixes labels up.
# 2. The same post (same sender, same text) in a SECOND group within 24 h is skipped silently.  Only a post that
#    really went into the intake is remembered (confirmed after the private flow took it; a flood stop, a 403 or an
#    error leaves nothing) and a cancelled draft / kept post forgets it.  Photos without text are never matched by
#    their file id: they follow the decision taken for the post before them (_dup_skip).
DUP_WINDOW = 86400
_dup_skip = {}                    # (group chat id, uid) -> time of the last post skipped as a repeat
FAILED = "failed"                 # _feed: the post did not reach the broker's private flow


def post_hash(text):
    """The existing exact-duplicate hash (core.utils.content_hash_for_listing) of the normalized text."""
    from core.utils import content_hash_for_listing
    text = " ".join((text or "").split())
    return content_hash_for_listing([text], []) if text else None


def _is_follow_photo(msg):
    return bool(msg.photo) and not (msg.caption or "").strip()


def _conn():
    from db.core import connect
    return connect()


def _repeat_in_other_group(uid, key, chat_id, now):
    """True when this sender's same post went through (confirmed) in ANOTHER group < 24 h ago.  Read only."""
    from contextlib import closing
    try:
        with closing(_conn()) as conn:
            rows = conn.execute("SELECT group_id FROM group_post_seen WHERE broker_id = ? AND hash = ? "
                                "AND confirmed = 1 AND seen_at >= ?", (uid, key, now - DUP_WINDOW)).fetchall()
        return any(r[0] != chat_id for r in rows)
    except Exception:
        log.exception("group intake: repeat check failed uid=%s", uid)
        return False


def _note_post(uid, key, chat_id, title, now):
    """Write the post (not confirmed yet) so its card can find the group; rows older than 24 h are deleted."""
    from contextlib import closing
    try:
        with closing(_conn()) as conn:
            conn.execute("DELETE FROM group_post_seen WHERE seen_at < ?", (now - DUP_WINDOW,))
            conn.execute("INSERT OR IGNORE INTO group_post_seen (broker_id, hash, group_id, seen_at, title, confirmed)"
                         " VALUES (?, ?, ?, ?, ?, 0)", (uid, key, chat_id, now, title or ""))
            conn.execute("UPDATE group_post_seen SET title = ? WHERE broker_id = ? AND hash = ? AND group_id = ?",
                         (title or "", uid, key, chat_id))
            conn.commit()
    except Exception:
        log.exception("group intake: note post failed uid=%s", uid)


def _confirm_post(uid, key, chat_id):
    from contextlib import closing
    try:
        with closing(_conn()) as conn:
            conn.execute("UPDATE group_post_seen SET confirmed = 1, seen_at = ? "
                         "WHERE broker_id = ? AND hash = ? AND group_id = ?", (time.time(), uid, key, chat_id))
            conn.commit()
    except Exception:
        log.exception("group intake: confirm post failed uid=%s", uid)


def _drop_unconfirmed(uid, key, chat_id):
    from contextlib import closing
    try:
        with closing(_conn()) as conn:
            conn.execute("DELETE FROM group_post_seen WHERE broker_id = ? AND hash = ? AND group_id = ? "
                         "AND confirmed = 0", (uid, key, chat_id))
            conn.commit()
    except Exception:
        log.exception("group intake: drop post failed uid=%s", uid)


def forget_post(uid, raw_text):
    """The broker cancelled the draft / kept post: the same post may come in again from any group."""
    from contextlib import closing
    key = post_hash(raw_text)
    if key is None:
        return
    try:
        with closing(_conn()) as conn:
            conn.execute("DELETE FROM group_post_seen WHERE broker_id = ? AND hash = ?", (uid, key))
            conn.commit()
    except Exception:
        log.exception("group intake: forget post failed uid=%s", uid)


def forget_listing(listing):
    """A discarded draft listing: forget its post and its group label."""
    from contextlib import closing
    if not listing:
        return
    forget_post(listing.get("broker_id"), listing.get("raw_text"))
    try:
        with closing(_conn()) as conn:
            conn.execute("DELETE FROM group_listing_origin WHERE listing_id = ?", (str(listing.get("id")),))
            conn.commit()
    except Exception:
        log.exception("group intake: forget listing origin failed")


def listing_origin_line(listing):
    """``Từ nhóm “<tên>”`` for the card of a listing that came from a group, else ''.  The group is bound to the
    listing the first time a card is built (while its raw text still equals the group post), then kept by id."""
    from contextlib import closing
    import html
    if not listing or listing.get("id") is None:
        return ""
    lid = str(listing["id"])
    title = None
    try:
        with closing(_conn()) as conn:
            row = conn.execute("SELECT title FROM group_listing_origin WHERE listing_id = ?", (lid,)).fetchone()
            if row is not None:
                title = row[0]
            else:
                key = post_hash(listing.get("raw_text"))
                found = (conn.execute("SELECT title, group_id FROM group_post_seen WHERE broker_id = ? AND hash = ? "
                                      "ORDER BY seen_at DESC LIMIT 1", (listing.get("broker_id"), key)).fetchone()
                         if key else None)
                if found is not None:
                    title = found[0]
                    conn.execute("INSERT OR IGNORE INTO group_listing_origin (listing_id, title, group_id, "
                                 "created_at) VALUES (?, ?, ?, ?)", (lid, title or "", found[1], time.time()))
                    conn.commit()
    except Exception:
        log.exception("group intake: origin lookup failed")
        return ""
    return f"Từ nhóm “{html.escape(title)}”" if title else ""


def _is_repeat_in_other_group(msg, uid, now):
    chat_id = msg.chat.id
    follow = _is_follow_photo(msg)
    marked = _dup_skip.get((chat_id, uid))
    if follow:
        # a photo without text follows the decision taken for the post before it (never matched by file id)
        if marked is not None and now - marked <= FOLLOW_WINDOW:
            _dup_skip[(chat_id, uid)] = now
            return True
        return False
    key = post_hash(msg.text or msg.caption)
    if key is None:
        return False
    if _repeat_in_other_group(uid, key, chat_id, now):
        _dup_skip[(chat_id, uid)] = now
        return True
    _dup_skip.pop((chat_id, uid), None)          # a new post ends the skip of its predecessor's photos
    return False


def is_relayed():
    """True while handling (or in a task started by) a message relayed from a group."""
    return _relayed.get() is not None


# FIX5b (TEST7 29/11): a group photo held until the sender's post text came is fed to the private intake just before
# that text.  The private photo path must then hold it quietly for the text (one post), whatever the broker's screen
# shows (summary card, kept posts, an old question), instead of asking or attaching it elsewhere.
_held_release = contextvars.ContextVar("group_intake_held_release", default=False)


def releasing_held_photo():
    """True while a held group photo is being fed because the sender's post text followed it."""
    return _held_release.get()


def synthetic_mid(chat_id, message_id):
    return GROUP_MID_BASE + (abs(int(chat_id)) % (2 ** 20)) * (2 ** 31) + int(message_id or 0)


def is_group_mid(mid):
    try:
        return int(mid) >= GROUP_MID_BASE
    except (TypeError, ValueError):
        return False


def _no_quote(kwargs):
    for key in ("reply_to_message_id", "reply_parameters", "do_quote", "quote",
                "allow_sending_without_reply", "message_thread_id"):
        kwargs.pop(key, None)
    return kwargs


class _PrivateChat:
    type = "private"

    def __init__(self, bot, user):
        self._bot = bot
        self.id = user.id
        self.username = getattr(user, "username", None)
        self.first_name = getattr(user, "first_name", None)
        self.title = None

    async def send_action(self, action, **kwargs):
        # tg_rate_limit: "typing" goes through the one soft-signal path (core/utils.send_soft_signal,
        # dropped when the limiter is short); no other chat action is sent for a relayed group post.
        if action == "typing":
            from core.utils import ChatRef, send_soft_signal
            await send_soft_signal("typing", ChatRef(self._bot, self.id))

    async def send_message(self, text, **kwargs):
        return await self._bot.send_message(self.id, text, **_no_quote(kwargs))


class PrivateView:
    """The group message as the private intake sees it: chat = the sender's private chat."""

    _BLOCKED = ("reply_", "edit_", "delete", "pin", "unpin", "forward", "copy", "set_", "stop_")

    def __init__(self, message, bot):
        self._message = message
        self._bot = bot
        self.chat = _PrivateChat(bot, message.from_user)
        self.chat_id = self.chat.id
        self.message_id = synthetic_mid(message.chat.id, message.message_id)
        self.group_chat_id = message.chat.id
        self.reply_to_message = None
        self.sender_chat = None

    def __getattr__(self, name):
        # FIX4 (29/11): only METHODS with these prefixes are silenced (reply_*, forward, copy, edit_text...).
        # Data fields that share a prefix (forward_origin, forward_from_chat, forward_date, edit_date,
        # reply_markup...) are the group message's own values.  Before, they too became a (truthy) function,
        # so every group post looked forwarded: the forward branch of the intake ran and the card said
        # "(chuyển tiếp từ kênh/chat)".  A field the message lacks raises AttributeError like the real one.
        value = getattr(self._message, name)
        if name.startswith(self._BLOCKED) and callable(value):
            async def _silent(*args, **kwargs):
                log.info("group intake: %s on a group message not sent", name)
                return None
            return _silent
        return value

    async def reply_text(self, text, **kwargs):
        return await self._bot.send_message(self.chat_id, text, **_no_quote(kwargs))

    async def reply_html(self, text, **kwargs):
        kwargs.setdefault("parse_mode", "HTML")
        return await self.reply_text(text, **kwargs)

    async def reply_photo(self, photo, **kwargs):
        return await self._bot.send_photo(self.chat_id, photo, **_no_quote(kwargs))

    async def reply_media_group(self, media, **kwargs):
        return await self._bot.send_media_group(self.chat_id, media, **_no_quote(kwargs))

    async def set_reaction(self, *args, **kwargs):
        return True      # no heart in the group, none on a wrong private message

    async def delete(self, *args, **kwargs):
        return False


class PrivateUpdate:
    def __init__(self, update, view):
        self.update_id = getattr(update, "update_id", None)
        self.message = view
        self.effective_message = view
        self.effective_chat = view.chat
        self.effective_user = view.from_user
        self.effective_sender = view.from_user
        self.callback_query = None
        self.edited_message = None
        self.channel_post = None


def _registered(uid):
    import db
    try:
        return db.get_broker(uid) is not None
    except Exception:
        log.exception("group intake: broker lookup failed uid=%s", uid)
        return False


def _is_post_text(text):
    """Rules only, no AI: the intake's verdict "listing" and not off topic."""
    from intake import parser as listing_parser
    from moderation import broker_offtopic
    text = (text or "").strip()
    if not text:
        return False
    try:
        if listing_parser.intake_verdict(text)[0] != "listing":
            return False
        return not broker_offtopic.is_offtopic(text)
    except Exception:
        log.exception("group intake: post filter failed")
        return False


# SILENCE B1 (Khanh 01/12): a post the group intake drops is told to its sender in a PRIVATE message, never in the group.
# Threshold "looks like a post": any photo, or a text with a price (number + tr/triệu/tỷ/k/usd/đ, or parser._rental_price_evidence).
# Plain chat without a price stays silent, and so does a photo without caption.  At most one notice per kind per
# broker per VN day (table group_notice_sent).
# (the once-a-day memory is the table group_notice_sent, see db/group_notice.py)

NOTICE_TEXT = {
    "not_registered": "Em thấy {pn} đăng bài trong nhóm nhưng em chưa có tài khoản của {pn} nên chưa đọc được ạ. "
                      "{Pn} nhắn /start cho em ở đây để em đọc bài trong nhóm nhé.",
    "not_a_post": "Em chưa lấy tin {pn} đăng trong nhóm vì em thấy chưa giống bài cho thuê nhà "
                  "(thiếu giá hoặc thông tin căn). Nếu là bài thuê, {pn} gửi riêng cho em ở đây nhé.",
    "photo_before_text": "Em đang giữ ảnh {pn} gửi trong nhóm, chờ chữ của bài. "
                         "{Pn} gửi chữ bài đăng trong nhóm trong 5 phút thì em ghép ảnh vào bài đó nhé.",
    "same_post_other_group": "Em bỏ tin vừa đăng trong nhóm vì {pn} đã đăng đúng bài này ở nhóm khác rồi ạ, "
                             "em không nhận trùng.",
}


_PRICE_WORD = re.compile(r"\d[\d.,]*\s*(?:tr|trieu|ty|ti|usd|vnd|k|\$|d|dong)(?![a-z])")


def _looks_like_post(msg):
    if getattr(msg, "photo", None):
        # a photo without any text is silent (a meme, a lone photo); it only counts when text may follow (held)
        return bool((getattr(msg, "caption", None) or "").strip())
    text = getattr(msg, "text", None) or ""
    if not text.strip():
        return False
    try:
        from intake import parser as listing_parser
        folded = listing_parser._strip_accents(listing_parser._norm(listing_parser._ascii_digits(text)))
        return bool(_PRICE_WORD.search(folded) or listing_parser._rental_price_evidence(folded))
    except Exception:
        log.debug("group intake: price check failed", exc_info=True)
        return False


async def _notify_dropped(ctx, msg, uid, kind, force=False):
    """One private line saying why a post-looking group message was not taken; once per kind per day."""
    if not force and not _looks_like_post(msg):
        return False
    try:
        from db import vntime
        from core.utils import get_pronoun
        today = vntime.now().strftime("%Y-%m-%d")
        from db import group_notice
        if not group_notice.claim(uid, kind, today):     # persisted: a restart does not repeat the notice
            return False
        pn = get_pronoun(uid)
        await ctx.bot.send_message(uid, NOTICE_TEXT[kind].format(pn=pn, Pn=pn.capitalize()))
        return True
    except Exception:
        log.info("group intake notice failed kind=%s uid=%s", kind, uid, exc_info=True)   # e.g. the user never opened the bot
        return False


def _prune(now):
    if len(_albums) > 5000:
        for key in [k for k, t in _albums.items() if now - t > FOLLOW_WINDOW]:
            _albums.pop(key, None)
    if len(_recent_post) > 5000:
        for key in [k for k, t in _recent_post.items() if now - t > FOLLOW_WINDOW]:
            _recent_post.pop(key, None)
    for key in [k for k, items in _held_photos.items() if not items or now - items[-1]["at"] > HOLD_WINDOW]:
        _held_photos.pop(key, None)


def _hold_photo(chat_id, uid, update, now):
    _prune(now)
    items = _held_photos.setdefault((chat_id, uid), [])
    if len(items) < 30:
        items.append({"update": update, "at": now})


def _take_held(chat_id, uid, now, media_group_id=None):
    """Held photos of this sender in this group still inside the window (only one album when given)."""
    items = _held_photos.pop((chat_id, uid), [])
    fresh = [it for it in items if now - it["at"] <= HOLD_WINDOW]
    if media_group_id is None:
        return [it["update"] for it in fresh]
    keep = [it for it in fresh if getattr(it["update"].message, "media_group_id", None) != media_group_id]
    if keep:
        _held_photos[(chat_id, uid)] = keep
    return [it["update"] for it in fresh
            if getattr(it["update"].message, "media_group_id", None) == media_group_id]


def _accept(msg, uid, now):
    chat_id = msg.chat.id
    text = msg.text or msg.caption or ""
    group = getattr(msg, "media_group_id", None)
    if msg.photo:
        if text.strip() and _is_post_text(text):
            ok = True
        elif group and (chat_id, uid, group) in _albums:
            ok = True
        else:
            seen = _recent_post.get((chat_id, uid))
            ok = bool(not text.strip() and seen is not None and now - seen <= FOLLOW_WINDOW)
        if ok and group:
            _albums[(chat_id, uid, group)] = now
    elif msg.text:
        ok = _is_post_text(text)
    else:
        ok = False
    if ok:
        _recent_post[(chat_id, uid)] = now
        _prune(now)
    return ok


def _is_gate_group(chat_id):
    """GROUPGATE (Khanh 05/12): the Telegram group that grants access is excluded from group intake,
    whether or not the switch is on (its id comes from the admin setting GROUPGATE_CHAT_ID)."""
    try:
        from core import group_gate
        gid = group_gate.group_id()
    except Exception:  # noqa: BLE001 - settings unreadable: treat as no gate group
        return False
    return gid is not None and chat_id == gid


def is_own_inline_message(msg, ctx):
    """MGFIX 14/12: a message sent through THIS bot's inline mode (via_bot) is a card the bot itself made (a share
    of a listing), never a listing post to read. Unknown own id: any via_bot message counts."""
    via = getattr(msg, "via_bot", None)
    if via is None:
        return False
    own = getattr(getattr(ctx, "bot", None), "id", None)
    return own is None or getattr(via, "id", None) == own


async def relay(update, ctx, *, on_text, on_photo, flood=None):
    """Group message -> the sender's private intake.  True when the message went into the intake."""
    msg = getattr(update, "message", None)
    if msg is None:
        return False                      # edit, channel post, ...
    chat = msg.chat
    if getattr(chat, "type", None) not in ("group", "supergroup"):
        return False
    if _is_gate_group(chat.id):
        return False                      # GROUPGATE: the test-group itself is never read as listings
    moved_to = getattr(msg, "migrate_to_chat_id", None)
    moved_from = getattr(msg, "migrate_from_chat_id", None)
    if moved_to or moved_from:
        _migrate_group(chat.id if moved_to else moved_from, moved_to or chat.id)
        return False                      # service message: the group became a supergroup
    if getattr(msg, "reply_to_message", None) is not None:
        return False                      # a reply belongs to feat_match.on_group_reply
    if is_own_inline_message(msg, ctx):
        log.info("group intake skip reason=own_inline_share chat_id=%s", chat.id)
        return False                      # MGFIX 14/12: the share card made by @this_bot is not a new listing
    user = msg.from_user
    if (getattr(msg, "sender_chat", None) is not None or user is None
            or getattr(user, "is_bot", False) or user.id == ANON_ADMIN_ID):
        log.info("group intake skip reason=anonymous_or_bot chat_id=%s", chat.id)
        return False
    if not (msg.text or msg.photo):
        return False
    uid = user.id
    if not _registered(uid):
        log.info("group intake skip reason=not_registered chat_id=%s uid=%s", chat.id, uid)
        await _notify_dropped(ctx, msg, uid, "not_registered")
        return False
    now = time.time()
    if not _accept(msg, uid, now):
        if msg.photo and not (msg.caption or "").strip():
            _hold_photo(chat.id, uid, update, now)
            log.info("group intake hold reason=photo_before_text chat_id=%s uid=%s", chat.id, uid)
            if len(_held_photos.get((chat.id, uid), [])) >= 2:
                # two or more captionless photos in a row = a post being gathered (a lone photo stays silent)
                await _notify_dropped(ctx, msg, uid, "photo_before_text", force=True)
            return False                  # not in the intake (yet): only a following post text releases it
        log.info("group intake skip reason=not_a_post chat_id=%s uid=%s", chat.id, uid)
        await _notify_dropped(ctx, msg, uid, "not_a_post")
        return False
    group = getattr(msg, "media_group_id", None)
    if _is_repeat_in_other_group(msg, uid, now):
        # GROUPPACK 2: held photos of this post are dropped with it; nothing is asked, nothing is said.
        if not msg.photo:
            _take_held(chat.id, uid, now)
        elif group:
            _take_held(chat.id, uid, now, group)
        log.info("group intake skip reason=same_post_other_group chat_id=%s uid=%s", chat.id, uid)
        await _notify_dropped(ctx, msg, uid, "same_post_other_group")
        return False
    key = None if _is_follow_photo(msg) else post_hash(msg.text or msg.caption)
    if key:
        _note_post(uid, key, chat.id, getattr(chat, "title", None), now)
    held = (_take_held(chat.id, uid, now) if not msg.photo
            else _take_held(chat.id, uid, now, group) if group else [])
    try:
        for earlier in held:
            if group:
                _albums[(chat.id, uid, group)] = now
            log.info("group intake release reason=text_followed chat_id=%s uid=%s", chat.id, uid)
            token = _held_release.set(not msg.photo)   # a text released it: the photo goes WITH that text
            try:
                await _feed(earlier, ctx, chat, uid, on_text=on_text, on_photo=on_photo, flood=flood)
            finally:
                _held_release.reset(token)
        result = await _feed(update, ctx, chat, uid, on_text=on_text, on_photo=on_photo, flood=flood)
    except Exception:
        if key:
            _drop_unconfirmed(uid, key, chat.id)
        raise
    if key:
        if result == FAILED:
            _drop_unconfirmed(uid, key, chat.id)        # nothing reached the broker: the post may come again
        else:
            _confirm_post(uid, key, chat.id)
    return True


async def _feed(update, ctx, chat, uid, *, on_text, on_photo, flood):
    msg = update.message
    view = PrivateView(msg, ctx.bot)
    pu = PrivateUpdate(update, view)
    from ai import ai_budget
    from core import confirm_channel
    token = _relayed.set(chat.id)
    try:
        with ai_budget.acting_as(uid, "broker"):
            if flood is not None and await flood(pu):
                log.info("group intake skip reason=flood chat_id=%s uid=%s", chat.id, uid)
                return FAILED
            await confirm_channel.scope_update(pu, ctx)
            log.info("group intake relay chat_id=%s uid=%s kind=%s", chat.id, uid,
                     "photo" if msg.photo else "text")
            if msg.photo:
                await on_photo(pu, ctx)
            else:
                await on_text(pu, ctx)
    except Forbidden:
        log.info("group intake: uid=%s has not started or blocked the bot (403)", uid)
        return FAILED
    finally:
        _relayed.reset(token)
    return True


def joined_text(uid, title):
    from db.brokers import broker_pronoun
    pn = broker_pronoun(uid)
    name = f" “{title}”" if title else ""
    return (f"Em đã vào nhóm{name} rồi ạ. Bài căn đăng hoặc chuyển tiếp vào nhóm, em nhập vào danh mục của chính "
            f"người gửi và nhắn riêng thẻ tóm tắt cho người đó; trong nhóm em không nói gì.\n"
            f"Lưu ý: em chỉ nhập tin của người đã Start bot.")


SUPERGROUP_ADVICE_DELAY = 5.0      # seconds; the join event of an upgraded supergroup may beat the migrate message


async def _still_second_group(uid, chat):
    """A supergroup's join may arrive just before the migrate message of its old group: wait briefly, then check
    that the broker still has two or more groups (the migrate merges the old row away)."""
    if getattr(chat, "type", None) == "supergroup" and SUPERGROUP_ADVICE_DELAY:
        await asyncio.sleep(SUPERGROUP_ADVICE_DELAY)
    from contextlib import closing
    try:
        with closing(_conn()) as conn:
            return conn.execute("SELECT COUNT(*) FROM group_memberships WHERE broker_id = ?", (uid,)).fetchone()[0] >= 2
    except Exception:
        return True


async def on_my_chat_member(update, ctx):
    """The bot added to a group: a registered broker gets one private line; anyone else -> leave silently."""
    change = getattr(update, "my_chat_member", None)
    if change is None:
        return
    chat = change.chat
    if getattr(chat, "type", None) not in ("group", "supergroup"):
        return
    if _is_gate_group(chat.id):
        # GROUPGATE: the access group is not a broker group: no «Em đã vào nhóm» line, not remembered, never left.
        _forget_group(chat.id)
        log.info("group intake: chat_id=%s is the GROUPGATE test group, ignored", chat.id)
        return
    old = getattr(change.old_chat_member, "status", None)
    new = getattr(change.new_chat_member, "status", None)
    joined = new in ("member", "administrator", "restricted") and old in ("left", "kicked", None)
    if not joined:
        log.info("group intake: bot status %s -> %s chat_id=%s", old, new, chat.id)
        if new in ("left", "kicked"):
            _forget_group(chat.id)
        return
    adder = change.from_user
    uid = getattr(adder, "id", None)
    if uid is None or getattr(adder, "is_bot", False) or not _registered(uid):
        log.info("group intake: added by non-broker uid=%s, leaving chat_id=%s", uid, chat.id)
        try:
            await ctx.bot.leave_chat(chat.id)
        except Exception:
            log.warning("group intake: leave_chat failed chat_id=%s", chat.id, exc_info=True)
        return
    log.info("group intake: added by broker uid=%s chat_id=%s", uid, chat.id)
    try:
        await ctx.bot.send_message(uid, joined_text(uid, getattr(chat, "title", None)))
    except Forbidden:
        log.info("group intake: uid=%s has not started or blocked the bot (403)", uid)
    except Exception:
        log.warning("group intake: joined notice failed uid=%s", uid, exc_info=True)
    try:
        if _remember_group(uid, chat.id, getattr(chat, "title", None)) and await _still_second_group(uid, chat):
            await ctx.bot.send_message(uid, one_group_advice_text(uid))
            _mark_advice_sent(uid)                      # only after the send worked: a 403 may be retried later
            log.info("group intake: one-group advice sent uid=%s", uid)
    except Forbidden:
        log.info("group intake: uid=%s has not started or blocked the bot (403)", uid)
    except Exception:
        log.warning("group intake: advice failed uid=%s", uid, exc_info=True)


def _forget_group(chat_id):
    from contextlib import closing
    from db.core import connect
    try:
        with closing(connect()) as conn:
            conn.execute("DELETE FROM group_memberships WHERE chat_id = ?", (chat_id,))
            conn.commit()
    except Exception:
        log.warning("group intake: forget group failed chat_id=%s", chat_id, exc_info=True)


def _remember_group(uid, chat_id, title):
    """Record the group; True when this broker now has 2+ groups and has not had the advice yet."""
    from contextlib import closing
    from db.core import connect
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("INSERT OR REPLACE INTO group_memberships (chat_id, broker_id, title, added_at) "
                     "VALUES (?, ?, ?, ?)", (chat_id, uid, title, now))
        n = conn.execute("SELECT COUNT(*) FROM group_memberships WHERE broker_id = ?", (uid,)).fetchone()[0]
        done = conn.execute("SELECT 1 FROM group_advice_sent WHERE broker_id = ?", (uid,)).fetchone()
        conn.commit()
    return n >= 2 and not done


def _mark_advice_sent(uid):
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as conn:
        conn.execute("INSERT OR IGNORE INTO group_advice_sent (broker_id, sent_at) VALUES (?, ?)", (uid, time.time()))
        conn.commit()


def _migrate_group(old_id, new_id):
    """A group became a supergroup (new chat id): same group, not a second one; no advice."""
    from contextlib import closing
    try:
        with closing(_conn()) as conn:
            if conn.execute("SELECT 1 FROM group_memberships WHERE chat_id = ?", (new_id,)).fetchone():
                conn.execute("DELETE FROM group_memberships WHERE chat_id = ?", (old_id,))
            else:
                conn.execute("UPDATE group_memberships SET chat_id = ? WHERE chat_id = ?", (new_id, old_id))
            conn.execute("UPDATE OR IGNORE group_post_seen SET group_id = ? WHERE group_id = ?", (new_id, old_id))
            conn.execute("DELETE FROM group_post_seen WHERE group_id = ?", (old_id,))
            conn.execute("UPDATE group_listing_origin SET group_id = ? WHERE group_id = ?", (new_id, old_id))
            conn.commit()
        log.info("group intake: group migrated %s -> %s", old_id, new_id)
    except Exception:
        log.exception("group intake: migrate failed %s -> %s", old_id, new_id)


def one_group_advice_text(uid):
    from core.utils import get_pronoun
    pn = get_pronoun(uid)
    return (f"Dạ, {pn} vừa thêm em vào nhóm thứ hai rồi ạ. Thật ra chỉ cần thêm em vào một nhóm, hoặc đăng "
            f"bài ở một nhóm là đủ: bài {pn} đăng ở nhóm nào em cũng nhập vào danh mục của {pn}. Cùng một bài mà "
            f"{pn} đăng thêm ở nhóm khác trong 24 giờ thì em bỏ qua, không hỏi lại.\n"
            f"You have added me to a second group. One group is enough: I take your listing posts from any "
            f"group into your stock, and the same post you also publish in another group within 24 hours is "
            f"skipped without asking again.")


def _param_value(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


class GroupMidRequest(BaseRequest):
    """Bot API transport guard: never quote or react to a synthetic group message id."""

    def __init__(self, delegate):
        self.delegate = delegate

    @property
    def read_timeout(self):
        return self.delegate.read_timeout

    async def initialize(self):
        await self.delegate.initialize()

    async def shutdown(self):
        await self.delegate.shutdown()

    async def do_request(self, url, method, request_data=None, **kwargs):
        if request_data is not None:
            try:
                endpoint = urlparse(url).path.rsplit("/", 1)[-1]
                params = request_data.parameters
                if endpoint == "setMessageReaction" and is_group_mid(params.get("message_id")):
                    return 200, b'{"ok":true,"result":true}'
                drop = set()
                if is_group_mid(params.get("reply_to_message_id")):
                    drop.add("reply_to_message_id")
                reply = _param_value(params.get("reply_parameters"))
                if isinstance(reply, dict) and is_group_mid(reply.get("message_id")):
                    drop.add("reply_parameters")
                if drop:
                    request_data._parameters = [
                        p for p in request_data._parameters if p.name not in drop]
            except Exception:
                log.debug("group mid guard failed", exc_info=True)
        return await self.delegate.do_request(url, method, request_data=request_data, **kwargs)


def wrap_builder_request(builder) -> None:
    current = getattr(builder, "_request", None)
    if current is not None and not isinstance(current, GroupMidRequest):
        builder._request = GroupMidRequest(current)
