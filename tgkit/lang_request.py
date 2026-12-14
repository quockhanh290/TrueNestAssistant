"""BOTLANG dot 1 (Khanh 09/12): the ONE point where the broker bot's private messages become English.

Same wire layer as tgkit.reply_log_request: every message the broker bot sends or edits passes do_request, so no send
site is touched and the Vietnamese text is built exactly as before. For a private chat (chat_id > 0, not a Business
connection) whose broker chose English (core.broker_lang, brokers.ui_lang) the visible text, caption and button labels
are put through core.bot_text_en.to_en, which changes only text that matches an approved English entry. A shared group
(chat_id < 0), a Business chat (customers) and every other bot stay as they are. A failure here never blocks a send:
the Vietnamese text goes out.
"""
import copy
import logging
from collections import OrderedDict
from urllib.parse import urlparse

from telegram.request import BaseRequest
from telegram.request._requestdata import RequestData
from telegram.request._requestparameter import RequestParameter

log = logging.getLogger(__name__)

_TEXT = {"sendMessage": ("text",), "editMessageText": ("text",), "editMessageReplyMarkup": (),
         "sendPhoto": ("caption",), "sendDocument": ("caption",), "sendVideo": ("caption",),
         "sendAnimation": ("caption",), "sendAudio": ("caption",), "sendVoice": ("caption",),
         "editMessageCaption": ("caption",), "sendMediaGroup": (),
         "answerCallbackQuery": ("text",)}       # TOASTEN 12/12: the toast / alert of a tapped button

# TOASTEN 12/12 (Khanh duyet ca bang): answerCallbackQuery carries only callback_query_id, no chat_id. A TypeHandler
# that runs before every other handler (bot.install_early_handlers) remembers the tapping broker of each callback
# here (any chat, inline messages too: ENALL3 12/12); rewrite() looks the broker up by the id. Bounded (oldest
# dropped), memory only, no DB. Unknown id (restart, evicted) -> the toast stays Vietnamese.
REMEMBER_GROUP = -10            # its own group: PTB runs only the first matching handler of a group, and -5 holds the
#                                 secretary / group-guard handlers (a TypeHandler there would shadow them or be shadowed)
_CQ_MAX = 2000
_cq_users = OrderedDict()


def remember(update):
    """Remember callback_query.id -> from_user.id for every callback with a from_user. Never raises.

    ENALL3 12/12: a toast is shown only to the person who tapped, so a tap in a group or on an inline message (no
    message / chat) is remembered too and the toast follows the tapper's language."""
    try:
        cq = getattr(update, "callback_query", None)
        if cq is None or getattr(cq, "from_user", None) is None:
            return
        _cq_users[str(cq.id)] = int(cq.from_user.id)
        _cq_users.move_to_end(str(cq.id))
        while len(_cq_users) > _CQ_MAX:
            _cq_users.popitem(last=False)
    except Exception:  # noqa: BLE001 - remembering never blocks an update
        log.debug("lang remember failed", exc_info=True)


async def remember_callback(update, context):
    remember(update)


def _callback_user(params):
    uid = _cq_users.get(str(params.get("callback_query_id")))
    return uid if uid and uid > 0 else None


def _chat_id(params):
    try:
        cid = int(params.get("chat_id"))
    except (TypeError, ValueError):
        return None
    return cid if cid > 0 else None


def _labels(markup):
    """Button labels of a reply_markup (dict or JSON string)."""
    try:
        if isinstance(markup, str):
            import json
            markup = json.loads(markup)
        out = []
        for key in ("inline_keyboard", "keyboard"):
            for row in (markup.get(key) or []):
                for btn in row:
                    t = btn.get("text") if isinstance(btn, dict) else btn
                    if isinstance(t, str):
                        out.append(t)
        return out
    except Exception:  # noqa: BLE001
        return []


def rewrite(endpoint, request_data):
    """A NEW RequestData with the English text, or None when nothing changes. The original is left alone: this layer
    sits innermost (below the Zalo/WhatsApp relay), so the relay still reads and forwards the Vietnamese text."""
    if endpoint not in _TEXT or request_data is None:
        return None
    params = request_data.parameters
    if params.get("business_connection_id"):
        return None
    cid = _callback_user(params) if endpoint == "answerCallbackQuery" else _chat_id(params)
    if cid is None:
        return None
    from core import broker_lang
    if broker_lang.broker_lang(cid) != "en":
        return None
    from core.bot_text_en import markup_to_en, to_en
    changed = False
    new = []
    seen = []                                  # (kind, text) as it will go out, for the untranslated-line log
    for p in request_data._parameters:
        value = p.value
        if p.name in _TEXT[endpoint] and isinstance(value, str):
            value2 = to_en(value)
            seen.append(("caption" if p.name == "caption" else "text", value2))
        elif p.name == "reply_markup":
            value2, _ = markup_to_en(copy.deepcopy(value))
            seen += [("button", t) for t in _labels(value2)]
        elif p.name == "media" and isinstance(value, list):
            value2 = [dict(item) if isinstance(item, dict) else item for item in value]
            for item in value2:
                if isinstance(item, dict) and isinstance(item.get("caption"), str):
                    item["caption"] = to_en(item["caption"])
                    seen.append(("caption", item["caption"]))
        else:
            new.append(p)
            continue
        if value2 != value:
            changed = True
            p = RequestParameter(name=p.name, value=value2, input_files=p.input_files)
        new.append(p)
    from tgkit.lang_shape import log_misses
    log_misses(seen)
    return RequestData(new) if changed else None


class LangRequest(BaseRequest):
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
        try:
            if request_data is not None:
                new = rewrite(urlparse(url).path.rsplit("/", 1)[-1], request_data)
                if new is not None:
                    request_data = new
        except Exception:  # noqa: BLE001 - a language failure never blocks a send
            log.debug("lang rewrite failed", exc_info=True)
        return await self.delegate.do_request(url, method, request_data=request_data, **kwargs)


def wrap_builder_request(builder) -> None:
    current = getattr(builder, "_request", None)
    if current is not None and not isinstance(current, LangRequest):
        builder._request = LangRequest(current)
