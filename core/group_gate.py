"""GROUPGATE (Khanh 05/12): only members of one Telegram group may use the broker bot and the broker mini app.

One rule for every broker door (bot updates, bridge posts, mini app API, background DMs):

- switch GROUPGATE_ENABLED off -> everyone passes (the behaviour before this gate);
- the admin (ADMIN_TELEGRAM_ID) and the owner test accounts (UNLIMITED_TELEGRAM_IDS) always pass;
- switch on but no group id -> every other broker is blocked, ops is told once per process;
- otherwise Bot API getChatMember(group, user): creator / administrator / member, or restricted with
  is_member, passes; left / kicked / user not found does not.
- A pass is kept POSITIVE_TTL (10 min) per user, a refusal NEGATIVE_TTL (1 min, so a broker who just joined
  is not kept out for 10 minutes). clear_cache() drops both.
- Telegram unreachable or answering an error: a user confirmed a member within GRACE_SECONDS (24 h) passes,
  everyone else is blocked; both are logged.

Data is never touched: a broker who leaves keeps his listings, clients and deals and gets them back on rejoining.
The renter side (renter bot, /s/, /m/) never calls this module.
"""
import json
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from account import groupgate_text as gt

log = logging.getLogger("groupgate")

POSITIVE_TTL = 600
NEGATIVE_TTL = 60
GRACE_SECONDS = 24 * 3600
NOTICE_GAP = 600
HTTP_TIMEOUT = 5
OK_STATUSES = frozenset({"creator", "administrator", "member"})

_clock = time.time
_lock = threading.Lock()
_cache = {}        # uid -> (allowed: bool, checked_at)
_last_ok = {}      # uid -> last time Telegram confirmed membership
_chat_seen = [None]  # the group id the two dicts above were filled for; a different id wipes them
_notice_at = {}    # uid -> last refusal notice (bot / bridge), one per NOTICE_GAP
_ops_warned = [False]


class NotMember(Exception):
    """Telegram says the user is not in the group (user not found / participant invalid)."""


def clear_cache(uid=None):
    """Forget cached membership answers (one user, or everyone). The 24 h grace memory stays."""
    with _lock:
        if uid is None:
            _cache.clear()
        else:
            _cache.pop(uid, None)


def reset_state():
    """Tests: forget everything this module remembers."""
    with _lock:
        _cache.clear()
        _last_ok.clear()
        _chat_seen[0] = None
        _notice_at.clear()
        _drop_logged.clear()
        _excluded_memo.clear()
        _ops_warned[0] = False


# --- settings -----------------------------------------------------------------------------------------------------

def enabled():
    from db import settings as db_settings
    return bool(db_settings.get("GROUPGATE_ENABLED"))


def group_id():
    """The group chat id as an int, or None when missing / not a negative number."""
    from db import settings as db_settings
    raw = str(db_settings.get("GROUPGATE_CHAT_ID") or "").strip()
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value < 0 else None


def invite_link():
    from db import settings as db_settings
    link = str(db_settings.get("GROUPGATE_INVITE_LINK") or "").strip()
    return link if link.startswith(("https://t.me/", "http://t.me/", "https://telegram.me/")) else ""


def exempt(uid):
    from core import config
    from db import gate
    return config.is_admin(uid) or gate.is_unlimited(uid)


def member_ok(status, is_member=None):
    status = str(status or "").lower()
    if status in OK_STATUSES:
        return True
    return status == "restricted" and bool(is_member)


# --- the decision -------------------------------------------------------------------------------------------------

def _pre(uid):
    """(decided, allowed, chat). decided=False means Telegram must be asked about `chat`."""
    if not enabled() or not isinstance(uid, int) or uid <= 0 or exempt(uid):
        return True, True, None
    chat = group_id()
    if chat is None:
        _warn_ops_no_group()
        return True, False, None
    now = _clock()
    with _lock:
        if _chat_seen[0] is not None and _chat_seen[0] != chat:
            # GROUPGATE_CHAT_ID changed in Quan tri: answers (and the 24 h grace memory) belong to the old group
            _cache.clear()
            _last_ok.clear()
        _chat_seen[0] = chat
        hit = _cache.get(uid)
    if hit is not None:
        allowed, at = hit
        if now - at < (POSITIVE_TTL if allowed else NEGATIVE_TTL):
            return True, allowed, chat
    return False, False, chat


def _post(uid, outcome, error=None):
    """outcome True / False from Telegram, None = Telegram error (grace rule)."""
    now = _clock()
    with _lock:
        if outcome is None:
            last = _last_ok.get(uid)
            ok = last is not None and now - last < GRACE_SECONDS
            log.warning("groupgate: getChatMember failed for %s (%s): %s", uid, error,
                        "let through, member within 24 h" if ok else "blocked")
            return ok
        _cache[uid] = (outcome, now)
        if outcome:
            _last_ok[uid] = now
    try:                                   # ADMINBROKERS: Quan tri > Moi gioi shows «Ngoài nhóm» from this answer
        from db import group_status
        group_status.record(uid, outcome)
        with _lock:
            _excluded_memo.clear()         # door 2 reads this table
    except Exception:
        log.warning("groupgate: could not record the answer for %s", uid, exc_info=True)
    if not outcome:
        log.info("groupgate: %s is not in the test group", mask_id(uid))
    return outcome


def _fetch_http(chat, uid, token=None):
    """Sync getChatMember for the webapp process: (status, is_member); NotMember; other errors raise.
    token: the broker bot by default; RENTERGATE passes the renter bot token (core/renter_gate.py)."""
    from core import config
    token = token or config.BOT_TOKEN
    if not token:
        raise RuntimeError("no bot token")
    url = ("https://api.telegram.org/bot%s/getChatMember?%s"
           % (token, urllib.parse.urlencode({"chat_id": chat, "user_id": uid})))
    try:
        with urllib.request.urlopen(url, timeout=HTTP_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
        except Exception:
            raise RuntimeError("HTTP %s" % e.code) from None
    if body.get("ok"):
        res = body.get("result") or {}
        return res.get("status"), res.get("is_member")
    desc = str(body.get("description") or "")
    if body.get("error_code") == 400 and _not_member_text(desc):
        raise NotMember(desc)
    raise RuntimeError(desc or "telegram error")


def _not_member_text(desc):
    d = desc.lower()
    return any(s in d for s in ("user not found", "participant_id_invalid", "member not found",
                                "user_not_participant"))


def allowed(uid, fetch=None):
    """Sync check (webapp, scripts). fetch(chat, uid) -> (status, is_member); tests pass a fake."""
    decided, ok, chat = _pre(uid)
    if decided:
        return ok
    try:
        status, is_member = (fetch or _fetch_http)(chat, uid)
        outcome = member_ok(status, is_member)
    except NotMember:
        outcome = False
    except Exception as e:  # noqa: BLE001 - network / Telegram error -> grace rule
        return _post(uid, None, e)
    return _post(uid, outcome)


async def allowed_async(uid, bot):
    """Async check for the bot process: bot.get_chat_member, same rule as allowed()."""
    decided, ok, chat = _pre(uid)
    if decided:
        return ok
    try:
        member = await bot.get_chat_member(chat, uid)
        outcome = member_ok(getattr(member, "status", None), getattr(member, "is_member", None))
    except Exception as e:  # noqa: BLE001
        if e.__class__.__name__ == "BadRequest" and _not_member_text(str(e)):
            outcome = False
        else:
            return _post(uid, None, e)
    return _post(uid, outcome)


# --- door 1: every new message the broker bot sends (REMINDGATE2, Khanh 06/12) -------------------------------------
# tgkit.tg_rate_limit.IntakeRateLimiter (broker bot only) asks outbound_allowed() before a new message goes into a
# private chat. A refused message is not sent and the caller gets a stand-in result (message_id 0), never an error, so
# nothing is retried or marked «blocked the bot». Calls that must reach a broker outside the group carry
# rate_limit_args=PASS: fee / debt messages and the gate's own refusal (no text is ever inspected).
PASS = {"groupgate": "pass"}
DROP_LOG_GAP = 600
_drop_logged = {}  # uid -> last INFO line


def mask_id(uid):
    """Log form of a Telegram id: only the last 3 digits."""
    return "***" + str(uid or "")[-3:]


def is_pass(rate_limit_args):
    return isinstance(rate_limit_args, dict) and rate_limit_args.get("groupgate") == "pass"


async def outbound_allowed(uid, bot, endpoint="sendMessage"):
    """True when the broker bot may put a new message into private chat `uid` (same rule and cache as the bot door).
    Exempt accounts / switch off answer at once without a Telegram call; getChatMember itself is not a message, so
    the limiter lets it through and nothing nests."""
    try:
        uid = int(uid)
    except (TypeError, ValueError):
        return True
    if await allowed_async(uid, bot):
        return True
    now = _clock()
    with _lock:
        last = _drop_logged.get(uid)
        due = last is None or now - last >= DROP_LOG_GAP
        if due:
            _drop_logged[uid] = now
    if due:
        log.info("groupgate: %s to broker %s not sent (outside the test group)", endpoint, mask_id(uid))
    return False


# --- door 2: selection time (REMINDGATE2) -------------------------------------------------------------------------
# Renter matching (leads, «find more», near leads, viewing invitations, homes shown to a renter) and the
# broker-to-broker recipients in feat_match leave out brokers outside the group when they are CHOSEN. That code is
# sync and runs in three processes, so it never calls Telegram: it reads broker_group_status (written by _post on
# every real answer). UNKNOWN_EXCLUDED: a broker with no «in the group» answer yet counts as outside; the broker
# bot's refresh job asks Telegram about him within REFRESH_CAP calls per run. Switch off -> empty set.
EXCLUDED_TTL = 15
REFRESH_AGE = 3600
REFRESH_CAP = 20
UNKNOWN_EXCLUDED = True
_excluded_memo = {}  # path -> (checked_at, frozenset)


def excluded_ids(path=None):
    """Broker ids not to be chosen for a renter or as a broker-to-broker recipient. No Telegram call."""
    if not enabled():
        return frozenset()
    now = _clock()
    with _lock:
        hit = _excluded_memo.get(path)
    if hit is not None and now - hit[0] < EXCLUDED_TTL:
        return hit[1]
    from db import group_status
    try:
        ids = group_status.not_confirmed_ids(all_brokers=group_id() is None,
                                             unknown_out=UNKNOWN_EXCLUDED, path=path)
    except Exception:  # noqa: BLE001 - unreadable table: keep the last answer, else nobody is left out here
        log.warning("groupgate: excluded set unreadable", exc_info=True)
        return hit[1] if hit is not None else frozenset()
    result = frozenset(i for i in ids if not exempt(i))
    with _lock:
        _excluded_memo[path] = (now, result)
    return result


async def refresh_statuses(bot, cap=REFRESH_CAP, path=None):
    """Broker bot job: ask Telegram about brokers with no answer yet or an answer older than REFRESH_AGE,
    at most `cap` getChatMember calls per run. Returns the number of calls."""
    if not enabled() or group_id() is None:
        return 0
    from db import group_status
    calls = 0
    for uid in group_status.refresh_due(_clock() - REFRESH_AGE, limit=cap * 3, path=path):
        if calls >= cap:
            break
        if exempt(uid):
            continue
        clear_cache(uid)              # a real answer, so the row's time moves on
        await allowed_async(uid, bot)
        calls += 1
    return calls


# --- notices ------------------------------------------------------------------------------------------------------

def notice_due(uid):
    """At most one refusal notice per NOTICE_GAP per user (never silent, never spam)."""
    now = _clock()
    with _lock:
        last = _notice_at.get(uid)
        if last is not None and now - last < NOTICE_GAP:
            return False
        _notice_at[uid] = now
    return True


def bot_refusal_text(uid=None, lang="vi"):
    """One short line (Khanh 05/12 lượt 2); the invite link is never in the text, only on join_markup().
    BOTLANG 09/12: with a uid the sentence goes through core.broker_lang.bt (the broker's own language, approved
    English from the same groupgate_text table); without one, the given lang."""
    key = "BOT_REFUSE" if invite_link() else "BOT_REFUSE_NO_LINK"
    if uid is not None:
        from core.broker_lang import bt
        return bt(uid, gt.TEXTS[key]["vi"])
    return gt.text(key, lang)


def join_markup(lang="vi"):
    """Inline button «Tham gia nhóm thử nghiệm» opening the invite link; None when no link is set."""
    link = invite_link()
    if not link:
        return None
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    return InlineKeyboardMarkup([[InlineKeyboardButton(gt.text("JOIN_BUTTON", lang), url=link)]])


def public_config():
    """GROUPGATE part of /api/public/config (landing): on/off and the invite link only, never the group id."""
    return {"groupgate": bool(enabled()), "invite_link": invite_link() if enabled() else ""}


def app_refusal(lang="vi"):
    """The mini app 403 body: one error code, the text and the optional invite link."""
    link = invite_link()
    return {"error": "group_required",
            "error_vi": gt.text("APP_REFUSE" if link else "APP_REFUSE_NO_LINK", "vi"),
            "error_en": gt.text("APP_REFUSE" if link else "APP_REFUSE_NO_LINK", "en"),
            "title_vi": gt.text("APP_TITLE", "vi"), "title_en": gt.text("APP_TITLE", "en"),
            "button_vi": gt.text("JOIN_BUTTON", "vi"), "button_en": gt.text("JOIN_BUTTON", "en"),
            "invite_link": link}


def _warn_ops_no_group():
    with _lock:
        if _ops_warned[0]:
            return
        _ops_warned[0] = True
    log.error("groupgate: switch on but GROUPGATE_CHAT_ID is empty or invalid -> every broker is blocked")

    def _send():
        try:
            from tgkit.admin_notify import send_ops_sync
            send_ops_sync(gt.text("OPS_NO_GROUP", "vi"), [])
        except Exception:  # noqa: BLE001 - the log line above is the fallback
            log.warning("groupgate: ops notice failed", exc_info=True)

    threading.Thread(target=_send, name="groupgate-ops", daemon=True).start()


# --- bot door -----------------------------------------------------------------------------------------------------

def _lang(user):
    """BOTLANG (Khanh 09/12 bỏ TERMSLANG): the language the broker chose in the mini app (brokers.ui_lang, default vi;
    someone who never opened the app has no row -> vi). Telegram's language_code is still not used. Every text sent
    with it goes to ONE person: the callback alert, the personal inline button, the refusal in his private chat (a
    post in a group is answered privately, never in the group). JOIN_WELCOME has no approved English: it stays vi."""
    from core.broker_lang import broker_lang
    return broker_lang(getattr(user, "id", None))


def pass_kwargs(bot):
    """REMINDGATE2-FIX (staging 06/12): {"rate_limit_args": PASS} only for a bot whose send_message takes it. PTB 22.8:
    ExtBot.send_message (the app's bot, with the rate limiter) does; telegram.Bot.send_message and the Message.reply_*
    shortcuts do not and raise TypeError. A bot without the keyword has no rate limiter, hence no send door to pass."""
    import inspect
    try:
        params = inspect.signature(bot.send_message).parameters
    except (TypeError, ValueError, AttributeError):
        return {}
    if "rate_limit_args" in params or any(p.kind is p.VAR_KEYWORD for p in params.values()):
        return {"rate_limit_args": PASS}
    return {}


async def send_refusal(bot, uid, lang=None):
    """Private refusal for bridge posts and background paths; rate-limited, never raises.
    BOTLANG 09/12: no lang given -> the broker's own language (a private message to him)."""
    if not notice_due(uid):
        return False
    if lang is None:
        from types import SimpleNamespace
        lang = _lang(SimpleNamespace(id=uid))
    try:
        await bot.send_message(chat_id=uid, text=bot_refusal_text(uid, lang),
                               reply_markup=join_markup(lang), **pass_kwargs(bot))
        return True
    except Exception:  # noqa: BLE001 - a broker who never started the bot cannot be messaged
        log.info("groupgate: refusal to %s not delivered", mask_id(uid), exc_info=True)
        return False


async def bot_gate(update, context):
    """TypeHandler for the broker bot (group -7, before every other handler)."""
    from telegram.ext import ApplicationHandlerStop
    from broker_clients import feat_guest_wire
    guest = feat_guest_wire.read_update(update)
    if guest is not None:   # guest mode @bot in someone else's chat: no public answer, the refusal goes private
        if not await allowed_async(guest.caller_id, context.bot):
            await send_refusal(context.bot, guest.caller_id)
            raise ApplicationHandlerStop
        return
    gated = (update.message or update.edited_message or update.callback_query
             or update.inline_query or update.chosen_inline_result)
    user = update.effective_user
    if gated is None or user is None:
        return
    if await allowed_async(user.id, context.bot):
        return
    from core.support_exempt import is_support_exempt
    if is_support_exempt(update, context):
        return          # HOTRO 07/12 (Q2): người ngoài nhóm thử vẫn mở phiếu hỗ trợ (trần 2/ngày ở db.support)
    lang = _lang(user)
    query = update.callback_query
    if query is not None:
        try:
            await query.answer(gt.text("CALLBACK_REFUSE", lang), show_alert=True)
        except Exception:  # noqa: BLE001 - bridge callbacks are not real Telegram queries
            pass
        raise ApplicationHandlerStop
    inline = update.inline_query
    if inline is not None:
        try:
            from telegram import InlineQueryResultsButton
            await inline.answer([], cache_time=0, is_personal=True,
                                button=InlineQueryResultsButton(text=gt.text("INLINE_BUTTON", lang),
                                                                start_parameter="groupgate"))
        except Exception:  # noqa: BLE001
            log.debug("groupgate inline answer failed", exc_info=True)
        raise ApplicationHandlerStop
    if update.chosen_inline_result is not None:
        raise ApplicationHandlerStop
    message = update.message or update.edited_message
    if notice_due(user.id):
        try:
            # REMINDGATE2-FIX: Message.reply_text takes no rate_limit_args (PTB 22.8 TypeError on staging 06/12), so the
            # refusal goes through the bot in both cases: the private chat (same chat as before), or privately for a
            # post in a broker group (never answered in the group).
            private = getattr(message.chat, "type", "private") == "private"
            await context.bot.send_message(chat_id=message.chat.id if private else user.id,
                                           text=bot_refusal_text(user.id, lang), reply_markup=join_markup(lang),
                                           **pass_kwargs(context.bot))
        except Exception:  # noqa: BLE001
            log.info("groupgate: refusal to %s not delivered", mask_id(user.id), exc_info=True)
    raise ApplicationHandlerStop


def join_welcome(uid, bot=None):
    """GROUPJOIN (Khanh duyệt 08/12): (text, markup) of the private greeting. The address comes from the broker's own
    pronoun choice («bạn» when none). The button opens t.me/<bot>?start=moi: Telegram sends «/start moi» in the chat,
    which is exactly what /start does, consent gate included. No bot username known: the sentence goes without button."""
    from core import config
    from db.brokers import broker_pronoun
    pn = broker_pronoun(uid)
    text = gt.TEXTS["JOIN_WELCOME"]["vi"].replace("{Pn}", pn.capitalize()).replace("{pn}", pn)
    username = (getattr(config, "BOT_USERNAME", "") or getattr(bot, "username", "") or "").strip().lstrip("@").strip()
    if not username:
        return text, None
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    button = InlineKeyboardButton(gt.TEXTS["JOIN_START_BUTTON"]["vi"], url=f"https://t.me/{username}?start=moi")
    return text, InlineKeyboardMarkup([[button]])


async def on_member_update(update, context):
    """GROUPJOIN (Khanh 08/12): a chat_member update of THE test group in which someone goes from outside to inside.
    Forget the cached «blocked» answer, record «in the group», and send ONE private greeting. Admins / test accounts,
    other groups, leaving, and bots are ignored; a send error (the broker never opened the bot) is only logged."""
    change = getattr(update, "chat_member", None)
    chat = group_id()
    if change is None or chat is None or getattr(getattr(change, "chat", None), "id", None) != chat:
        return
    old, new = getattr(change, "old_chat_member", None), getattr(change, "new_chat_member", None)
    user = getattr(new, "user", None)
    uid = getattr(user, "id", None)
    if old is None or new is None or not isinstance(uid, int) or uid <= 0 or getattr(user, "is_bot", False):
        return
    if member_ok(getattr(old, "status", None), getattr(old, "is_member", None)):
        return
    if not member_ok(getattr(new, "status", None), getattr(new, "is_member", None)):
        return
    if exempt(uid):
        return
    clear_cache(uid)
    try:
        from db import group_status
        group_status.record(uid, True)
    except Exception:  # noqa: BLE001 - the greeting matters more than the admin-page status
        log.warning("groupgate: status of %s not recorded", mask_id(uid), exc_info=True)
    try:
        text, markup = join_welcome(uid, context.bot)
        await context.bot.send_message(chat_id=uid, text=text, reply_markup=markup, **pass_kwargs(context.bot))
    except Exception:  # noqa: BLE001 - a broker who never opened the bot cannot be messaged (Forbidden)
        log.info("groupgate: welcome to %s not delivered", mask_id(uid), exc_info=True)


def install(app):
    """Group -7: before guest mode (-6), the group guard / secretary (-5), channel scope (-4), consent gate (-3).
    A TypeHandler in -6 would shadow the guest handler (one handler per group), hence its own group."""
    from telegram import Update
    from telegram.ext import ChatMemberHandler, TypeHandler
    app.add_handler(TypeHandler(Update, bot_gate), group=GATE_GROUP)
    # GROUPJOIN 08/12: someone joining the test group. It must run before the consent gate (-3), which stops every
    # update whose sender has not agreed yet (a joiner has not). Group -6 holds only guest mode, which matches guest
    # updates alone, and a ChatMemberHandler matches chat_member alone, so neither shadows the other.
    app.add_handler(ChatMemberHandler(on_member_update, ChatMemberHandler.CHAT_MEMBER), group=MEMBER_GROUP)


GATE_GROUP = -7
MEMBER_GROUP = -6
