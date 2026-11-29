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
- Anonymous admins (sender_chat / GroupAnonymousBot), bots, channel posts, edits, unregistered people: skipped,
  one log line without content.  A 403 (the sender blocked the bot) is logged, never raised.
- ``on_my_chat_member``: the bot added to a group by someone who is not a registered broker leaves silently; a
  registered broker gets one private line (``JOINED_TEXT``).
"""
import contextvars
import json
import logging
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


# GROUPPACK 1 (Khanh 29/11): the summary card of a post that came from a group says "Từ nhóm ...".  The card may be
# sent later from a timer (album flush) outside the relay's task context, so the group name is remembered per sender
# for ORIGIN_WINDOW; a private message of the same person clears it (note_private_input) so a private post is never
# labelled.  Memory only, like the album / hold state above.
ORIGIN_WINDOW = 1200
_origin = {}                      # uid -> (group title, time of the last post relayed)


def note_private_input(uid):
    """A message the broker typed in the private chat: his next card is not from a group."""
    if not is_relayed():
        _origin.pop(uid, None)


def origin_line(uid):
    """``Từ nhóm “<tên>”`` for the card of a post that came from a group, else ''."""
    got = _origin.get(uid)
    if not got or not got[0] or time.time() - got[1] > ORIGIN_WINDOW:
        return ""
    return f"Từ nhóm “{got[0]}”"


# GROUPPACK 2: the same post (same sender, same text / same photo) in a SECOND group within 24 h is skipped silently.
DUP_WINDOW = 86400
_dup_skip = {}                    # (group chat id, uid) -> time of the last post skipped as a repeat


def _post_key(msg):
    """The existing exact-duplicate hash (core.utils.content_hash_for_listing): normalized text, else the photo id."""
    from core.utils import content_hash_for_listing
    text = " ".join((msg.text or msg.caption or "").split())
    if text:
        return content_hash_for_listing([text], [])
    if msg.photo:
        last = msg.photo[-1]
        pid = getattr(last, "file_unique_id", None) or getattr(last, "file_id", None)
        if pid:
            return content_hash_for_listing([], [str(pid)])
    return None


def _seen_in_other_group(uid, key, chat_id, now):
    """Persistent (survives a restart): True when this sender's same post went through in ANOTHER group < 24 h ago.
    Otherwise remember it here.  Rows older than 24 h are deleted on every write."""
    from contextlib import closing
    from db.core import connect
    try:
        with closing(connect()) as conn:
            conn.execute("DELETE FROM group_post_seen WHERE seen_at < ?", (now - DUP_WINDOW,))
            rows = conn.execute("SELECT group_id FROM group_post_seen WHERE broker_id = ? AND hash = ?",
                                (uid, key)).fetchall()
            if any(r[0] != chat_id for r in rows):
                conn.commit()
                return True
            if not rows:
                conn.execute("INSERT OR IGNORE INTO group_post_seen (broker_id, hash, group_id, seen_at) "
                             "VALUES (?, ?, ?, ?)", (uid, key, chat_id, now))
            conn.commit()
    except Exception:
        log.exception("group intake: repeat check failed uid=%s", uid)
    return False


def _is_repeat_in_other_group(msg, uid, now):
    chat_id = msg.chat.id
    follow = bool(msg.photo) and not (msg.caption or "").strip()
    marked = _dup_skip.get((chat_id, uid))
    if follow and marked is not None and now - marked <= FOLLOW_WINDOW:
        _dup_skip[(chat_id, uid)] = now          # photos of a post skipped as a repeat follow it
        return True
    key = _post_key(msg)
    if key is None:
        return False
    if _seen_in_other_group(uid, key, chat_id, now):
        _dup_skip[(chat_id, uid)] = now
        return True
    if not follow:
        _dup_skip.pop((chat_id, uid), None)      # a new post ends the skip of its predecessor's photos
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


async def relay(update, ctx, *, on_text, on_photo, flood=None):
    """Group message -> the sender's private intake.  True when the message went into the intake."""
    msg = getattr(update, "message", None)
    if msg is None:
        return False                      # edit, channel post, ...
    chat = msg.chat
    if getattr(chat, "type", None) not in ("group", "supergroup"):
        return False
    if getattr(msg, "reply_to_message", None) is not None:
        return False                      # a reply belongs to feat_match.on_group_reply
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
        return False
    now = time.time()
    if not _accept(msg, uid, now):
        if msg.photo and not (msg.caption or "").strip():
            _hold_photo(chat.id, uid, update, now)
            log.info("group intake hold reason=photo_before_text chat_id=%s uid=%s", chat.id, uid)
            return False                  # not in the intake (yet): only a following post text releases it
        log.info("group intake skip reason=not_a_post chat_id=%s uid=%s", chat.id, uid)
        return False
    group = getattr(msg, "media_group_id", None)
    if _is_repeat_in_other_group(msg, uid, now):
        # GROUPPACK 2: held photos of this post are dropped with it; nothing is asked, nothing is said.
        if not msg.photo:
            _take_held(chat.id, uid, now)
        elif group:
            _take_held(chat.id, uid, now, group)
        log.info("group intake skip reason=same_post_other_group chat_id=%s uid=%s", chat.id, uid)
        return False
    held = (_take_held(chat.id, uid, now) if not msg.photo
            else _take_held(chat.id, uid, now, group) if group else [])
    for earlier in held:
        if group:
            _albums[(chat.id, uid, group)] = now
        log.info("group intake release reason=text_followed chat_id=%s uid=%s", chat.id, uid)
        token = _held_release.set(not msg.photo)   # a text released it: the photo goes WITH that text
        try:
            await _feed(earlier, ctx, chat, uid, on_text=on_text, on_photo=on_photo, flood=flood)
        finally:
            _held_release.reset(token)
    return await _feed(update, ctx, chat, uid, on_text=on_text, on_photo=on_photo, flood=flood)


async def _feed(update, ctx, chat, uid, *, on_text, on_photo, flood):
    msg = update.message
    view = PrivateView(msg, ctx.bot)
    pu = PrivateUpdate(update, view)
    from ai import ai_budget
    from core import confirm_channel
    token = _relayed.set(chat.id)
    _origin[uid] = (getattr(chat, "title", None), time.time())
    try:
        with ai_budget.acting_as(uid, "broker"):
            if flood is not None and await flood(pu):
                log.info("group intake skip reason=flood chat_id=%s uid=%s", chat.id, uid)
                return True
            await confirm_channel.scope_update(pu, ctx)
            log.info("group intake relay chat_id=%s uid=%s kind=%s", chat.id, uid,
                     "photo" if msg.photo else "text")
            if msg.photo:
                await on_photo(pu, ctx)
            else:
                await on_text(pu, ctx)
    except Forbidden:
        log.info("group intake: uid=%s has not started or blocked the bot (403)", uid)
    finally:
        _relayed.reset(token)
    return True


def joined_text(uid, title):
    from db.brokers import broker_pronoun
    pn = broker_pronoun(uid)
    name = f" “{title}”" if title else ""
    return (f"Em đã vào nhóm{name} rồi ạ. Bài căn đăng hoặc chuyển tiếp vào nhóm, em nhập vào kho của chính "
            f"người gửi và nhắn riêng thẻ tóm tắt cho người đó; trong nhóm em không nói gì.\n"
            f"Lưu ý: em chỉ nhập tin của người đã Start bot.")


async def on_my_chat_member(update, ctx):
    """The bot added to a group: a registered broker gets one private line; anyone else -> leave silently."""
    change = getattr(update, "my_chat_member", None)
    if change is None:
        return
    chat = change.chat
    if getattr(chat, "type", None) not in ("group", "supergroup"):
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
        if _remember_group(uid, chat.id, getattr(chat, "title", None)):
            await ctx.bot.send_message(uid, one_group_advice_text(uid))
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
    """Record the group; True when this broker now has 2+ groups and has not had the advice yet (marks it sent)."""
    from contextlib import closing
    from db.core import connect
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("INSERT OR REPLACE INTO group_memberships (chat_id, broker_id, title, added_at) "
                     "VALUES (?, ?, ?, ?)", (chat_id, uid, title, now))
        n = conn.execute("SELECT COUNT(*) FROM group_memberships WHERE broker_id = ?", (uid,)).fetchone()[0]
        if n < 2:
            conn.commit()
            return False
        done = conn.execute("SELECT 1 FROM group_advice_sent WHERE broker_id = ?", (uid,)).fetchone()
        if done:
            conn.commit()
            return False
        conn.execute("INSERT INTO group_advice_sent (broker_id, sent_at) VALUES (?, ?)", (uid, now))
        conn.commit()
        return True


def one_group_advice_text(uid):
    from core.utils import get_pronoun
    pn = get_pronoun(uid)
    return (f"Dạ, {pn} vừa thêm em vào nhóm thứ hai rồi ạ. Thật ra chỉ cần thêm em vào một nhóm, hoặc đăng "
            f"bài ở một nhóm là đủ: bài {pn} đăng ở nhóm nào em cũng nhập vào kho của {pn}. Cùng một bài mà "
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
