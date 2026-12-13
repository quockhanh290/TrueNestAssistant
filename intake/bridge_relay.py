"""One Bot API interception point that mirrors broker bot text to bridges."""
from __future__ import annotations

import json
import logging
import os
import re
import time
import unicodedata
from contextlib import contextmanager
from contextvars import ContextVar
from html.parser import HTMLParser
from urllib.parse import urlparse

from telegram.request import BaseRequest
from telegram.request._requestparameter import RequestParameter

from bridge_numbers import format_choice, format_number, strip_number_prefix
from db import bridge as bridge_db

log = logging.getLogger(__name__)
_suppressed = ContextVar("bridge_relay_suppressed", default=False)
_relay_kind = ContextVar("bridge_relay_kind", default=None)
_TEXT_ENDPOINTS = {"sendMessage": "text", "editMessageText": "text",
                   "editMessageCaption": "caption", "sendPhoto": "caption"}
# BRIDGEQA2 M5 (Khanh 23/11): once the missing-field chain is done the bot offers
# "Dùng … làm mặc định?" (ldef:set / ldef:no). Since C1 (Khanh 27/11) that offer goes back to
# Zalo/WhatsApp, so its two answers must too, else WA/Zalo gets a question with no number to
# type (Q2 25/11: "bấm" -> "gõ số"). /macdinh's own buttons (ldef:pick/clear/menu) stay off.
# EDITREPLY (Khanh 29/11): the answers to a typed edit after "muốn sửa gì?" (listings/edit_pick.py:
# Lưu / Sửa lại, and Đây là khách mới / Huỷ when nothing was read) reach Zalo/WA as numbers too.
ADDITIVE_PREFIXES = ("paste:unphoto:",)   # DUPQNUM: choices that stay open beside a later message of the same post
BRIDGE_OPTION_PREFIXES = ("cfm:save:", "editval:", "ldef:set:", "ldef:no:", "ldef:stop:",
                          # BRIDGECLIENT2 (3) (Khanh 29/11): "cập nhật hàng" after the match results;
                          # bridge_save.answer_to_bot answers "Cập nhật ngay" with a mini-app link.
                          "enrich:start", "enrich:later",
                          "edpk:save:", "edpk:redo:", "edpk:client:", "edpk:cancel:",
                          # WAFIX5 r54:54b2: "Ghi deal" under a saved viewing feedback (DEALBTN 02/12) and its
                          # home picker for a viewing of several homes; the commission step after it is typed.
                          "deal:vw:", "deal:ml:",
                          # DUPQNUM (Khanh 03/12): the duplicate question (post / saved home / same-photo
                          # suggestion) is answered by typing a number, as every other choice (K3 of
                          # BRIDGEFIX 25/11 kept it text-only). "Xem tin cu" / "Chon truong" are mini-app
                          # buttons (web_app) and stay out of the numbered list.
                          "dup:save", "dup:update", "dup:keepold:", "dup:drop:", "dup:sibling:",
                          "imgdup:keep", "imgdup:update")
# Thử WA staging 27/11 09:55: "đang có 5 bài chờ ảnh… bỏ bài cũ nhất?" reached WhatsApp without
# "Gõ số để chọn" — no way to answer. Only the kept-post choices a bridge user needs to get out
# (5-post cap, "Hủy bài này" and its confirm; feat_intake.kept_paste_callback) are added; other
# paste: buttons (pick, fix, notthis, pg, merge, conflict) stay off the bridge (F1, 25/11).
# FIX3 (28/11): "Bài … đang chờ ảnh, chưa thành căn. Anh bỏ bài này nhé?" (Bỏ bài này / Giữ lại).
BRIDGE_KEPT_PREFIXES = ("paste:capyes:", "paste:capno:", "paste:cancel:", "paste:cancelyes:",
                        "paste:cancelno:", "paste:rentdrop:", "paste:rentkeep:",
                        # WAFIX5 R14.3: "Bỏ ảnh vừa thêm" under photos just put on a home (PHOTOFIX7 B).
                        "paste:unphoto:")
# BRIDGECLIENT (Khanh 28/11): a renter post on Zalo / WhatsApp got "muốn thêm khách từ nội dung
# này không?" with nothing to type (clients:frompost was filtered). The client paste flow runs on the
# bridge like a listing post: "Thêm khách", the card's "Lưu khách", the district pick of a place the
# bot did not know, the extra-requirement step after saving and "Vẫn tạo mới" of the duplicate ask.
# "Có chỗ chưa đúng" (a picker of 8 fields, each with its own buttons), "Hủy" (typed /huy works),
# the client rows of the duplicate ask and paste:fix ("Đây là nội dung sửa tin", F1) stay off.
BRIDGE_CLIENT_PREFIXES = ("clients:frompost:", "clients:pasteok", "clients:pastearea:",
                          "clients:extrareq:skip:", "clients:extrareq:more:",
                          "clients:extrareq:new:", "clientadd:urg:dup:new")
_BRIDGE_LABELS = {"clients:pasteok": "Lưu khách", "enrich:start": "Cập nhật ngay",
                  "enrich:later": "Để sau"}
# BRIDGECLIENT2 (2) (Khanh 29/11): the saved-client message says "Sửa sau" on its go-on choice;
# the edit link itself is a line (relay_links). The old "Chỗ nào chưa đúng thì lưu trước rồi sửa
# trong TrueNest…" note on the card is gone. (4): the "Em chưa ghép câu này…" ask is numbered.
_BRIDGE_PREFIX_LABELS = (("clients:extrareq:skip:", "Sửa sau, tìm luôn"),
                         ("client:match:", "Sửa sau, tìm tin phù hợp"),
                         ("paste:fix:", "Đúng, là nội dung sửa"),
                         ("paste:nofix:", "Không phải"))
# "Em đã lưu khách" (feat_clients._finish_add_client) goes on with client:match:<cid> only; its
# paged / old-listing variants (client:match:<cid>:p:.., :old) stay off.
_BRIDGE_CLIENT_MATCH = re.compile(r"^client:match:cli:[0-9a-f]{12}$")
# paste:fix stays off the renter-post ask (F1); it is on only beside its own "Không phải".
_PAIRED_FIX = ("paste:fix:", "paste:nofix:")
_CID = r"(cli:[0-9a-f]{12})"
_LINK_EDIT_URL = re.compile(r"/clients/" + _CID + r"/edit$")
_LINK_MATCH_URL = re.compile(r"/clients/" + _CID + r"/matches$")
_LINK_EDIT_DATA = re.compile(r"^(?:clients:extrareq:skip:|client:match:)" + _CID + r"$")
_LINK_MATCH_DATA = re.compile(r"^client:(?:send|xpost):" + _CID + r"(?::|$)")
_LINK_LISTING_EDIT_URL = re.compile(r"/listings/tg:([0-9a-f]{12})/edit$")
LINK_LISTING_EDIT_TEXT = "✏️ Sửa căn: {url}"   # BRIDGETEXT B / 6a (Khanh 03/12), startapp le_<12hex>
LINK_EDIT_TEXT = "✏️ Sửa thông tin khách ngay: {url}"
LINK_MATCH_TEXT = "🏠 Căn phù hợp với khách: {url}"
# DEBTGATE: the C1 "Đã thanh toán" web-app button becomes a mini-app link to /v3/pay (startapp "pay") on Zalo/WA.
LINK_PAY_TEXT = "Đã thanh toán: {url}"
BRIDGE_JOIN_SURE_S = 600
BRIDGE_JOIN_SUGGEST_S = 600


def dup_review_text(broker_id=None):
    """K3 duplicate-review notice, addressed from the broker profile."""
    from db.brokers import broker_pronoun
    return ("Tin này giống một căn đã có, em đã đưa vào mục Cần xem trong "
            f"TrueNest để {broker_pronoun(broker_id)} chọn giữ hay cập nhật.")


from db.brokers import TEMPLATE_ADDRESS

DUP_REVIEW_TEXT = ("Tin này giống một căn đã có, em đã đưa vào mục Cần xem trong "
                   f"TrueNest để {TEMPLATE_ADDRESS} chọn giữ hay cập nhật.")


class _PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


class _StyledText(HTMLParser):
    _TAGS = {"b": "b", "strong": "b", "i": "i", "em": "i",
             "u": "u", "s": "s", "strike": "s", "del": "s"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.styles, self.stack = [], [], []

    def handle_starttag(self, tag, attrs):
        style = self._TAGS.get(tag.lower())
        if style:
            self.stack.append((tag.lower(), style, sum(len(x.encode("utf-16-le")) // 2 for x in self.parts)))

    def handle_endtag(self, tag):
        tag = tag.lower()
        for i in range(len(self.stack) - 1, -1, -1):
            opened, style, start = self.stack[i]
            if opened == tag or self._TAGS.get(opened) == self._TAGS.get(tag):
                self.stack.pop(i)
                end = sum(len(x.encode("utf-16-le")) // 2 for x in self.parts)
                if end > start:
                    self.styles.append([start, end - start, style])
                break

    def handle_data(self, data):
        self.parts.append(unicodedata.normalize("NFC", data))


def plain_text(value) -> str:
    parser = _PlainText()
    parser.feed(str(value or ""))
    parser.close()
    return "".join(parser.parts)


def _dict(value):
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def relay_content(data: dict, offset: int = 0) -> tuple[str, list]:
    text = str(data.get("text") or data.get("caption") or "")
    options = []
    markup = _dict(data.get("reply_markup"))
    rows = markup.get("inline_keyboard", []) or []
    datas = [str(_dict(raw).get("callback_data") or "") for row in rows for raw in row or []]
    fix_pair = any(d.startswith("paste:nofix:") for d in datas)
    for row in rows:
        for raw in row or []:
            button = _dict(raw)
            label = plain_text(button.get("text"))
            callback = str(button.get("callback_data") or "")
            pending_prefixes = ("pask:skip:", "pask:skipall:", "pask:open:")
            if (callback.startswith(BRIDGE_OPTION_PREFIXES + BRIDGE_KEPT_PREFIXES
                                    + BRIDGE_CLIENT_PREFIXES)
                    or callback.startswith(pending_prefixes)
                    or _BRIDGE_CLIENT_MATCH.match(callback)
                    or (fix_pair and callback.startswith(_PAIRED_FIX))):
                if callback.startswith(("pask:skip:", "pask:skipall:")):
                    from intake import pending_ask
                    lang = "en" if label in (pending_ask.COPY["C4"]["en"],
                                              pending_ask.COPY["C5"]["en"]) else "vi"
                    label = pending_ask.COPY["C6"][lang].split(". ", 1)[1]
                else:
                    label = (_BRIDGE_LABELS.get(callback)
                             or next((v for k, v in _BRIDGE_PREFIX_LABELS if callback.startswith(k)), None)
                             or strip_number_prefix(label))
                options.append({"n": offset + len(options) + 1, "label": label, "data": callback})
    return text, options


def additive_offset(broker_id, channel, tg_message_id, options) -> int:
    """DUPQNUM (R14.3): a message that goes with a still-open "Bỏ ảnh vừa thêm" of the same post
    (the card that follows "Đã ghép N ảnh") numbers its choices after it, so a typed number names one choice."""
    try:
        from db import bridge as bridge_db
        keys = bridge_db._post_keys(options)
        if not keys:
            return 0
        mine = all(str(o.get("data") or "").startswith(ADDITIVE_PREFIXES) for o in options)
        now = time.time()
        top = 0
        for row in bridge_db.open_relays(broker_id, channel):
            if tg_message_id is not None and row.get("tg_message_id") == tg_message_id:
                continue
            if bridge_db._is_additive(row, now) == mine:
                continue    # only the two kinds of one post number after each other
            if keys & bridge_db._post_keys(row["options"]):
                top = max(top, max(int(o.get("n") or 0) for o in row["options"]))
        return top
    except Exception:
        log.debug("additive offset failed", exc_info=True)
        return 0


def relay_links(data: dict) -> list:
    """BRIDGECLIENT2 (2)(5): mini-app links a bridge message carries instead of web-app buttons.

    A saved client -> its edit screen (startapp ce_<hex>); match results of one client -> "Căn hợp
    với khách" (cm_<hex>). Added after build_bridge_text's filter (which drops every "http" line)."""
    from bridge_save import mini_app_link
    edit, match, listing_edit = [], [], []
    pay = False
    for row in _dict(data.get("reply_markup")).get("inline_keyboard", []) or []:
        for raw in row or []:
            button = _dict(raw)
            url = str(_dict(button.get("web_app")).get("url") or "").split("?", 1)[0]
            callback = str(button.get("callback_data") or "")
            pay = pay or url.rstrip("/").endswith("/v3/pay")
            lhit = _LINK_LISTING_EDIT_URL.search(url) if url else None
            if lhit and lhit.group(1) not in listing_edit:
                listing_edit.append(lhit.group(1))
            for pattern, value, bucket in ((_LINK_EDIT_URL, url, edit), (_LINK_MATCH_URL, url, match),
                                           (_LINK_EDIT_DATA, callback, edit),
                                           (_LINK_MATCH_DATA, callback, match)):
                hit = pattern.search(value) if value else None
                if hit and hit.group(1) not in bucket:
                    bucket.append(hit.group(1))
    out = []
    for ids, code, template in ((edit, "ce_", LINK_EDIT_TEXT), (match, "cm_", LINK_MATCH_TEXT)):
        if len(ids) == 1:
            url = mini_app_link(code + ids[0][len("cli:"):])
            if url:
                out.append(template.format(url=url))
    if len(listing_edit) == 1:
        url = mini_app_link("le_" + listing_edit[0])
        if url:
            out.append(LINK_LISTING_EDIT_TEXT.format(url=url))
    if pay:
        url = mini_app_link("pay")
        if url:
            out.append(LINK_PAY_TEXT.format(url=url))
    return out


def bridge_amenity_notice(text, links, pn):
    """BRIDGETEXT B: when the card carries the "Sửa căn" link line, its amenity sentence points to that link
    instead of the Telegram "Sửa › Tiện ích" menu (same sentence, other ending)."""
    from db import listing_rules
    if not any(str(x).startswith("✏️ Sửa căn:") for x in links or []):
        return text
    return str(text or "").replace(listing_rules.AMEN_NOTICE_TAIL,
                                   listing_rules.AMEN_NOTICE_TAIL_BRIDGE.format(pn=pn))


def _u16(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


_FORBIDDEN_LINES = ("chuyển tiếp từ", "telegram", "http", "trang chính", "mini app", "web app")


def trim_app_clauses(text) -> str:
    """C1 (Khanh 27/11): a line that only ends with a pointer to the Telegram app ("…, hoặc bấm
    ☰ Trang chính bên dưới…") keeps its first part instead of being dropped whole; no new words."""
    out = []
    for line in str(text or "").splitlines():
        low = line.casefold()
        hits = [low.find(w) for w in _FORBIDDEN_LINES if w in low]
        if hits:
            head = line[:min(hits)]
            cut = max(head.rfind(", "), head.rfind(". "))
            if cut > 0 and head[:cut].strip():
                line = head[:cut].rstrip(" ,") + "."
        out.append(line)
    return "\n".join(out)


def _num(option, fallback):
    """DUPQNUM: a choice keeps the number it was given (numbers continue across open messages)."""
    n = option.get("n")
    return n if isinstance(n, int) and n > 0 else fallback


# PENDSKIP lượt 4 (Khanh duyệt 04/12): the number block's head in English when the question is English
# (a re-ask whose «Để sau» line is the English C6). Every other bridge message stays Vietnamese.
NUMBER_HEADS = {"vi": "Gõ số để chọn:", "en": "Type a number to choose:"}


def options_lang(options) -> str:
    from intake import pending_ask
    en_label = pending_ask.COPY["C6"]["en"].split(". ", 1)[1]
    return "en" if any(o.get("label") == en_label for o in options or []) else "vi"


def build_bridge_text(html_text, options, links=None, lang="vi") -> tuple[str, list]:
    """Render the one canonical bridge string and zca UTF-16 style ranges.

    ``links`` (relay_links) are lines added after the forbidden-word filter, before the choices."""
    parser = _StyledText()
    parser.feed(str(html_text or ""))
    parser.close()
    text = unicodedata.normalize("NFC", "".join(parser.parts))
    forbidden_lines = _FORBIDDEN_LINES
    text = "\n".join(line for line in text.splitlines()
                     if not any(word in line.casefold() for word in forbidden_lines))
    # BRIDGEBLANK 27/11: a dropped line (e.g. "↗️ chuyển tiếp từ") sat between two blank lines;
    # keep at most one blank line in a row.
    text = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", text)
    text = text.replace("👆", "").replace("👇", "")
    # FBLINK2 12/12: "bấm sao chép chữ" (intake/fb_link.py TEXT_VI) is a tap inside Facebook, not a bot button:
    # the approved sentence reaches Zalo/WA word for word.
    text = re.sub(r"\bbấm\b(?!\s+sao chép chữ)", "gõ số", text, flags=re.IGNORECASE)
    text = unicodedata.normalize("NFC", text.strip())
    if links:
        text = text + ("\n\n" if text else "") + "\n".join(links)
    styles = []

    def add(start, length, style):
        if length > 0 and [start, length, style] not in styles:
            styles.append([start, length, style])

    # Rebuild HTML ranges against NFC text by locating their visible fragment.
    for _, _, style in parser.styles:
        pass
    plain_parser = _PlainText()
    plain_parser.feed(str(html_text or ""))
    plain_parser.close()
    raw_plain = unicodedata.normalize("NFC", "".join(plain_parser.parts))
    for start, length, style in parser.styles:
        raw_bytes = raw_plain.encode("utf-16-le")
        try:
            frag = raw_bytes[start * 2:(start + length) * 2].decode("utf-16-le")
        except UnicodeDecodeError:
            continue
        pos = text.find(unicodedata.normalize("NFC", frag))
        if pos >= 0:
            add(_u16(text[:pos]), _u16(unicodedata.normalize("NFC", frag)), style)

    lines = text.splitlines()
    if lines and lines[0]:
        add(0, _u16(lines[0]), "b")
    cursor = 0
    for line in lines:
        line_start = text.find(line, cursor)
        cursor = line_start + len(line) + 1
        start16 = _u16(text[:line_start])
        if line.startswith("💰 Giá"):
            add(start16, _u16(line), "b")
        elif ": " in line and "https://" not in line:
            value = line.split(": ", 1)[1]
            add(start16 + _u16(line[:len(line) - len(value)]), _u16(value), "b")
        low = line.casefold()
        if "còn thiếu" in low:
            at = low.index("còn thiếu")
            add(start16 + _u16(line[:at]), _u16(line[at:]), "c_db342e")
        if line.startswith("Đã lưu ✅"):
            add(start16, _u16(line), "c_15a85f")

    opts = list(options or [])
    if opts:
        labels = [strip_number_prefix(o.get("label")) for o in opts]
        head = NUMBER_HEADS["en" if lang == "en" else "vi"]
        block = head + "\n" + "\n".join(
            format_choice(_num(o, i), label) for i, (o, label) in enumerate(zip(opts, labels), 1))
        text = text + ("\n" if text else "") + block
        hdr = text.rfind(head)
        hdr16 = _u16(text[:hdr])
        add(hdr16, _u16(head), "f_13")
        add(hdr16, _u16(head), "i")
        pos = hdr + len(head) + 1
        for i, o in enumerate(opts, 1):
            marker = format_number(_num(o, i))
            add(_u16(text[:pos]), _u16(marker), "b")
            pos = text.find("\n", pos)
            if pos < 0:
                break
            pos += 1
    return unicodedata.normalize("NFC", text), sorted(styles, key=lambda x: (x[0], x[1], x[2]))


def wa_format(text, styles) -> str:
    """Apply only bold/italic bridge styles, working in UTF-16 offsets."""
    marks = []
    for start, length, style in styles or []:
        token = "*" if style == "b" else "_" if style == "i" else None
        if token:
            marks.extend(((start, 1, token), (start + length, 0, token)))
    data = text.encode("utf-16-le")
    for offset, order, token in sorted(marks, key=lambda x: (x[0], x[1]), reverse=True):
        at = offset * 2
        data = data[:at] + token.encode("utf-16-le") + data[at:]
    return data.decode("utf-16-le")


@contextmanager
def relay_as(kind):
    token = _relay_kind.set(kind)
    try:
        yield
    finally:
        _relay_kind.reset(token)


@contextmanager
def suppress_relay():
    token = _suppressed.set(True)
    try:
        yield
    finally:
        _suppressed.reset(token)


def _result_message_id(payload: bytes, fallback=None):
    try:
        result = json.loads(payload).get("result") or {}
        if isinstance(result, dict):
            return result.get("message_id") or fallback
    except (TypeError, ValueError, UnicodeDecodeError):
        pass
    return fallback


class RelayRequest(BaseRequest):
    """Delegate transport; after one successful send, persist its visible text."""
    def __init__(self, delegate):
        self.delegate = delegate

    @property
    def read_timeout(self):
        return self.delegate.read_timeout

    async def initialize(self):
        await self.delegate.initialize()

    async def shutdown(self):
        await self.delegate.shutdown()

    @staticmethod
    def _make_silent(url, request_data):
        """S1: while the broker's bridge session is open, every send* to that chat is silent."""
        try:
            endpoint = urlparse(url).path.rsplit("/", 1)[-1]
            if not endpoint.startswith("send") or request_data is None:
                return
            data = request_data.parameters
            if data.get("disable_notification") in (True, "true", "True"):
                return
            broker_id = int(data.get("chat_id"))
            if bridge_db.active_channel(broker_id) is None:
                return
            request_data._parameters = [
                p for p in request_data._parameters if p.name != "disable_notification"]
            request_data._parameters.append(RequestParameter.from_input("disable_notification", True))
        except Exception:
            log.debug("bridge silent copy failed", exc_info=True)

    async def do_request(self, url, method, request_data=None, **kwargs):
        endpoint = urlparse(url).path.rsplit("/", 1)[-1]
        data = request_data.parameters if request_data else {}
        if (endpoint == "answerCallbackQuery" and isinstance(data, dict)
                and str(data.get("callback_query_id") or "").startswith("bridge:")):
            return 200, b'{"ok":true,"result":true}'
        self._make_silent(url, request_data)
        result = await self.delegate.do_request(
            url, method, request_data=request_data, **kwargs)
        try:
            endpoint = urlparse(url).path.rsplit("/", 1)[-1]
            data = request_data.parameters if request_data else {}
            kind = _relay_kind.get()
            if endpoint == "editMessageReplyMarkup" and _relay_kind.get() is None:
                broker_id = int(data.get("chat_id"))
                channel = (bridge_db.channel_for_message(broker_id, data.get("message_id"))
                           or bridge_db.active_channel(broker_id))
                previous = bridge_db.latest_version(
                    broker_id, channel, data.get("message_id")) if channel else None
                if previous:
                    _, options = relay_content(data)
                    previous_options = json.loads(previous.get("options_json") or "[]")
                    if options == previous_options:
                        return result
                    latest_source = bridge_db.latest_source(broker_id, channel)
                    quote_ref = previous.get("quote_ref")
                    if (latest_source and float(latest_source["created_at"])
                            > float(previous["created_at"])):
                        quote_ref = latest_source.get("src_ref")
                    bridge_db.add_relay(
                        broker_id, channel, previous["text"], options,
                        previous.get("tg_message_id"), quote_ref=quote_ref,
                        styles_json=previous.get("styles_json"), sent_at=time.time())
                return result
            if (_suppressed.get() or endpoint not in _TEXT_ENDPOINTS
                    or not isinstance(data, dict)):
                return result
            echo = None
            if kind is None:
                # Khanh 27/11 (C1, thay khung 25/11 "Zalo chỉ có thẻ, câu hỏi trường thiếu và
                # Lưu"): every message the bot sends while doing Zalo / WhatsApp work (an
                # off-topic note, "Em đã giữ bài…", ...) goes back to that channel. The channel
                # is the work's own (job / incoming post), never "the latest open session".
                from core import confirm_channel
                echo = confirm_channel.relay_channel_hint()
                if echo not in ("zalo", "whatsapp"):
                    return result
                if endpoint != "sendMessage" and endpoint != "sendPhoto" and                         bridge_db.channel_for_message(int(data.get("chat_id")),
                                                      data.get("message_id")) != echo:
                    return result   # an edit: only of a message already sent to that channel
            broker_id = int(data.get("chat_id"))
            reply = data.get("reply_to_message_id")
            if reply is None:
                reply = _dict(data.get("reply_parameters")).get("message_id")
            # BRIDGEFIX3: each message goes back to the channel of the post it answers
            channel = (bridge_db.channel_for_message(broker_id, reply)
                       or bridge_db.channel_for_message(broker_id, data.get("message_id")))
            if channel is None:
                # CHANNELQ (Khanh 27/11, 3 luồng): a message of one channel's work goes only to
                # that channel's open session; Telegram's own work (its cards, now shown at once
                # beside a Zalo card) is not mirrored into Zalo / WhatsApp. A bare job keeps the
                # old fallback (the open session).
                from core import confirm_channel
                hint = confirm_channel.relay_channel_hint()
                if hint is None:
                    channel = bridge_db.active_channel(broker_id)
                elif hint != "telegram" and bridge_db.active_channel(broker_id, channel=hint):
                    channel = hint
            if echo is not None:
                channel = echo
            if channel is None:
                return result
            raw_text, options = relay_content(data)
            if options:
                shift = additive_offset(broker_id, channel, data.get("message_id"), options)
                if kind == "reask":
                    shift = max(shift, bridge_db.reask_number_offset(
                        broker_id, channel, data.get("message_id")))
                if shift:
                    raw_text, options = relay_content(data, shift)
            if kind == "saved":
                first = plain_text(raw_text).splitlines()[0].strip()
                title = re.sub(r"^Đã lưu ✅\s*\((.*)\)$", r"\1", first)
                raw_text = f"Đã lưu ✅ {title}" if title and title != first else first
                options = []
            if echo is not None:
                raw_text = trim_app_clauses(raw_text)
            links = relay_links(data) if kind != "saved" else []
            if links:
                from db.brokers import broker_pronoun
                raw_text = bridge_amenity_notice(raw_text, links, broker_pronoun(broker_id))
            text, styles = build_bridge_text(raw_text, options, links=links, lang=options_lang(options))
            if not text:
                return result
            status, payload = result
            if int(status) < 200 or int(status) >= 300:
                return result
            mid = _result_message_id(payload, data.get("message_id"))
            replied_relay = bridge_db.latest_version(broker_id, channel, reply)
            latest_source = bridge_db.latest_source(broker_id, channel)
            direct = bridge_db.source_for_message(broker_id, channel, reply)
            previous = bridge_db.latest_version(broker_id, channel, mid)
            if direct:
                quote_ref = direct.get("src_ref")
            elif kind == "reask":
                quote_ref = replied_relay.get("quote_ref") if replied_relay else None
            elif kind == "card_tg" or (kind == "card" and reply is not None and replied_relay is None):
                quote_ref = None  # thẻ quote bài gốc không đến từ cầu: không lùi về tin gõ gần nhất
            elif kind == "ask_field" and replied_relay:
                quote_ref = replied_relay.get("quote_ref")
            elif (previous and (not latest_source
                                or float(latest_source["created_at"]) <= float(previous["created_at"]))):
                quote_ref = previous.get("quote_ref")
            else:
                quote_ref = (latest_source or {}).get("src_ref")
            styles_json = (json.dumps(styles, ensure_ascii=False)
                           if os.environ.get("BRIDGE_ZALO_STYLES") == "1" else None)
            bridge_db.add_relay(broker_id, channel, text, options, mid,
                                quote_ref=quote_ref, styles_json=styles_json,
                                require_session=echo is None, keep_numbers=True)
        except Exception:
            log.debug("bridge relay capture failed", exc_info=True)
        return result


def wrap_builder_request(builder) -> None:
    """Install the relay around the already selected broker Bot API request."""
    current = getattr(builder, "_request", None)
    if current is not None and not isinstance(current, RelayRequest):
        builder._request = RelayRequest(current)
