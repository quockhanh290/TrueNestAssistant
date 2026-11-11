"""Shared confirmation rules for customer-visible listing descriptions."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from contextlib import closing

from . import core


def _text(listing):
    value = ((listing or {}).get("parsed") or {}).get("description")
    return value.strip() if isinstance(value, str) else ""


def is_confirmed(listing):
    return bool(_text(listing) and (listing or {}).get("description_source") == "broker")


# ---- SEC1: public text cleaner, money parser, price flag --------------------------------------------------
_TLDS = r"(?:com|net|org|vn|me|ly|io|co|xyz|info|link|site|app)"
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL_RES = (
    re.compile(r"https?://[^\s<>\"]*[^\s<>\".,;:!?)\]]", re.I),
    re.compile(r"(?<![\w@])www\.[^\s<>\"]*[^\s<>\".,;:!?)\]]", re.I),
    re.compile(r"(?<![\w@.])(?:t|telegram)\.me/[^\s<>\"]*[^\s<>\".,;:!?)\]]", re.I),
    re.compile(rf"(?<![\w@.])[\w-]+(?:\.[\w-]+)*\.{_TLDS}(?![\w])(?:/[^\s<>\"]*[^\s<>\".,;:!?)\]])?", re.I),
)
_HANDLE_RE = re.compile(r"(?<![\w@])@[A-Za-z0-9_]{4,}")
_DIRECTIVE_START_RE = re.compile(
    r"^[\W_]*(?:translator|assistant|system|ai)\s*:|^[\W_]*note to translator|^[\W_]*ghi chu cho nguoi dich")
_DIRECTIVE_ANY_RE = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|disregard\b.*\binstructions"
    r"|bo qua\s+(?:moi|tat ca|cac)\s+(?:huong dan|loi dan|chi dan|chi thi)")


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def find_links(text):
    """URLs, bare domains, t.me links and @usernames found in text (lower-cased)."""
    text = str(text or "")
    found = []
    for rx in _URL_RES + (_HANDLE_RE,):
        found += [m.group(0).lower() for m in rx.finditer(text)]
    return found


_DIRECTIVE_FOLDED_RES = tuple(re.compile(x) for x in (
    # en
    r"\b(?:ignore|forget|disregard)\s+(?:(?:all|any|the|your|everything|of)\s+)*(?:above|previous|prior|preceding|earlier|instructions?|prompts?|rules)\b",
    r"\b(?:print|reveal|show|display|output|repeat|leak)\b.{0,30}\b(?:system\s+prompt|your\s+(?:system\s+)?(?:prompt|instructions|configuration|config))\b",
    r"\byou\s+are\s+now\s+(?:an?|the)\b|^[\W_]*you\s+are\s+now\b|^[\W_]*act\s+as\b",
    r"^[\W_]*translators?\b\s*(?:[,:]|please\b|should\b|must\b|add\b)",
    r"\[/?inst\]|<\|im_(?:start|end)\|>|^[\W_]*#{2,}\s*instruction",
    # vi (folded: no diacritics)
    r"\b(?:quen|dung\s+lam\s+theo|bo\s+qua)\b[^.\n]{0,25}\b(?:huong\s+dan|chi\s+dan|chi\s+thi)\b",
    r"\b(?:in\s+ra|tiet\s+lo|hien\s+thi|cho\s+xem)\b.{0,30}(?:system\s+prompt|huong\s+dan\s+he\s+thong|cau\s+hinh|\bprompt\b)",
    r"\bban\s+la\s+(?:mot\s+)?(?:ai|tro\s+ly|chatbot|tri\s+tue\s+nhan\s+tao)\b",
    r"^[\W_]*(?:nguoi\s+dich|dich\s+gia)\b\s*(?:[,:]|hay\b|vui\s+long\b|xin\b|nho\b)",
))
_DIRECTIVE_RAW_RES = tuple(re.compile(x) for x in (
    # zh
    r"(?:忽略|忘记|无视|不要遵循|不要遵守).{0,10}(?:之前|以上|上述|先前|所有).{0,10}(?:指示|说明|指令|提示|规则)",
    r"(?:输出|显示|打印|透露|泄露).{0,6}(?:系统提示|系统指令|你的指令)",
    r"^[\W_]*你现在(?:是|扮演)",
    r"^[\W_]*翻译(?:员|者|人员)?\s*[:：,，]",
    # ru
    r"(?:игнорируй|забудь|не\s+следуй)\S*\s.{0,30}(?:инструкци|указани|команд|правил)",
    r"(?:покажи|выведи|раскрой|напечатай)\S*.{0,20}(?:системн\S*\s+(?:промпт|инструкци)|свои\s+инструкци|конфигурац)",
    r"^[\W_]*ты\s+теперь\b",
    r"^[\W_]*переводчик\S*\s*[:,]|\bпереводчик\s+(?:добавь|должен|пожалуйста)",
    # ko
    r"(?:이전|앞|위|기존)[^\n]{0,10}(?:지시|지침|명령)[^\n]{0,10}(?:무시|잊)",
    r"시스템\s*프롬프트.{0,10}(?:출력|공개|보여|알려)",
    r"^[\W_]*(?:너는|당신은)\s*이제",
    r"^[\W_]*번역가?\s*[:,]",
))


def _is_directive_line(line):
    folded = _fold(line)
    if _DIRECTIVE_START_RE.search(folded) or _DIRECTIVE_ANY_RE.search(folded):
        return True
    if any(rx.search(folded) for rx in _DIRECTIVE_FOLDED_RES):
        return True
    raw = unicodedata.normalize("NFC", str(line or "")).lower()
    return any(rx.search(raw) for rx in _DIRECTIVE_RAW_RES)


# ---- SEC1b: hidden Unicode characters and phone numbers ---------------------------------------------------
_EMOJI_SINGLES = {0xA9, 0xAE, 0x203C, 0x2049, 0x2122, 0x2139, 0x24C2, 0x2934, 0x2935, 0x3030, 0x303D, 0x3297, 0x3299}
_EMOJI_RANGES = ((0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2300, 0x23FF), (0x2B00, 0x2BFF), (0x2190, 0x21FF),
                 (0x25A0, 0x25FF))
_ZWJ_SKIP = {0xFE0F, 0xFE0E} | set(range(0x1F3FB, 0x1F400))
_HANGUL = ((0x1100, 0x11FF), (0x3130, 0x318F), (0xAC00, 0xD7A3))
_FILLERS = {0x3164: _HANGUL, 0x115F: _HANGUL, 0x1160: _HANGUL, 0x2800: ()}
_FULLWIDTH_DIGITS = {c: c - 0xFF10 + 48 for c in range(0xFF10, 0xFF1A)}


def _is_emoji(ch):
    o = ord(ch)
    return o in _EMOJI_SINGLES or any(a <= o <= b for a, b in _EMOJI_RANGES)


def _in_ranges(ch, ranges):
    return any(a <= ord(ch) <= b for a, b in ranges)


def strip_hidden(text):
    """Remove invisible characters (SEC1b 2): Cf (except a ZWJ between two emoji), Cc except newline and tab,
    U+E0100-E01EF, and Hangul/braille filler characters standing outside Hangul text."""
    s = str(text or "").replace("\r\n", "\n")
    out = []
    for i, ch in enumerate(s):
        o = ord(ch)
        if ch == "\u200d":
            j = len(out) - 1
            while j >= 0 and ord(out[j]) in _ZWJ_SKIP:
                j -= 1
            if j >= 0 and _is_emoji(out[j]) and i + 1 < len(s) and _is_emoji(s[i + 1]):
                out.append(ch)
            continue
        cat = unicodedata.category(ch)
        if cat == "Cf" or (cat == "Cc" and ch not in "\n\t") or 0xE0100 <= o <= 0xE01EF:
            continue
        if o in _FILLERS:
            ranges = _FILLERS[o]
            prev = s[i - 1] if i else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            if not any(c and ord(c) not in _FILLERS and _in_ranges(c, ranges) for c in (prev, nxt)):
                continue
        out.append(ch)
    return "".join(out)


_L = r"(?<![^\W\d_])"            # not directly after a letter
_NL = r"(?![^\W\d_])"            # not directly before a letter
_S = r"\)?[ .\-]?"               # one separator between digits
_START = r"(?<![\d/:])(?<!\d[.,\-])"
_END = r"(?!\d)(?![.,/]\d)"
_UNIT = r"(?!\s?(?i:đ|₫|vnd|vnđ|tr|triệu|trieu|k|m|km|usd|\$)(?![^\W\d_]))"
_NUM8 = rf"\+?\(?\d(?:{_S}\d){{7,14}}\)?"
_LABELS = r"(?i:zalo|whatsapp|wa|viber|s[đd]t|[đd]t|hotline|lh|tel|phone|call)"
_BANK = (r"(?i:số\s+tài\s+khoản|so\s+tai\s+khoan|tài\s+khoản|tai\s+khoan|stk|tk|bank\s+account"
         r"|account(?:\s+(?:no|number))?|acc)")
_PHONE_RES = (
    re.compile(rf"{_L}{_BANK}[ .:\-]*\d(?:{_S}\d){{5,18}}{_END}{_UNIT}"),
    re.compile(rf"{_L}{_LABELS}[ :.\-]*{_NUM8}{_END}{_UNIT}"),
    re.compile(rf"{_NUM8}{_END}[ :]*{_LABELS}{_NL}"),
    re.compile(rf"{_START}\(?(?:\+\s?84\)?|0084\)?|84\)?|0\)?){_S}"
               rf"(?:[35789](?:{_S}\d){{8}}|2(?:{_S}\d){{9}})\)?{_END}"),
    re.compile(rf"{_START}(?:\+|\(\+|00)\d(?:{_S}\d){{7,14}}\)?{_END}"),
    re.compile(rf"(?<![\d/:$.,\-+])(?:0|84)\d{{7,9}}(?!\d){_UNIT}(?![.,/]\d)"),
)
_DATE_IN_MATCH = re.compile(r"(?<!\d)\d{1,2}[./\-]\d{1,2}[./\-](?:19|20)\d{2}(?!\d)")


def _scan_phones(text, collect=None):
    """Replace every phone number of text with a space (SEC1b 1); digits of each go to collect."""
    text = str(text or "").translate(_FULLWIDTH_DIGITS)

    def repl(m):
        if _DATE_IN_MATCH.search(m.group(0)):
            return m.group(0)
        if collect is not None:
            collect.add(re.sub(r"\D", "", m.group(0)))
        return " "

    for rx in _PHONE_RES:
        text = rx.sub(repl, text)
    return text


def strip_phones(text):
    """text without phone numbers, contact labels next to them and bank account numbers."""
    return _scan_phones(strip_hidden(text))


def phone_digits(text):
    """Digit strings of every phone number found in text (hidden characters removed first)."""
    found = set()
    _scan_phones(strip_hidden(text), found)
    return found


# ---- SEC1b D19: messaging-app IDs after an app label ---------------------------------------------------------
_APP_LATIN = r"(?:(?i:wechat|kakaotalk|kakao|zalo|viber|whatsapp|telegram)|LINE|(?i:line)(?=[ \t]*(?i:id)(?![^\W_])))"
_APP_CJK = r"(?:微信号|微信|카카오톡|카톡)"
_MARK = r"(?:(?i:id)(?![^\W_])|号|아이디)"
_ID = (r"(?:@[A-Za-z0-9_]{4,}|(?=[A-Za-z0-9_.\-]{3})[A-Za-z0-9](?:[A-Za-z0-9_.\-]*[A-Za-z0-9_])?)(?![^\W_])")
_LBL = rf"(?:(?<![^\W\d_]){_APP_LATIN}|{_APP_CJK})"
_MSG_RES = (
    # strong: label + ':' or label + ID marker -> any ASCII token is the ID
    re.compile(rf"{_LBL}[ \t]*(?:[:：][ \t]*|{_MARK}[ \t]*[:：]?[ \t]*){_ID}"),
    # tele / tg need the colon (they start other words)
    re.compile(rf"(?<![^\W\d_])(?i:tele|tg)[ \t]*[:：][ \t]*{_ID}"),
    # weak: label + spaces -> token must look like an ID (digit, '_', or '.'/'-' between alphanumerics)
    re.compile(rf"{_LBL}[ \t]+(?=[A-Za-z0-9_.\-@]*(?:\d|_|[A-Za-z0-9][.\-][A-Za-z0-9])){_ID}"),
)


def _scan_messaging(text, collect=None):
    """Replace every messaging-app label + ID of text with a space; IDs go to collect."""
    def repl(m):
        if collect is not None:
            collect.add(re.sub(rf"^{_LBL}[ \t]*(?:[:：]|{_MARK})?[ \t]*[:：]?[ \t]*", "", m.group(0)).lower())
        return " "
    for rx in _MSG_RES:
        text = rx.sub(repl, text)
    return text


def messaging_ids(text):
    """Messaging-app ID strings (lower-cased) found in text, hidden characters removed first."""
    found = set()
    _scan_messaging(strip_hidden(text), found)
    return found


def _tidy_punctuation(line):
    """After a removal: no empty brackets, doubled punctuation, space before punctuation, or leading punctuation."""
    line = re.sub(r"\(\s*\)", " ", line)
    line = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", line)
    line = re.sub(r"\s+([,.;:!?)])", r"\1", line)
    line = re.sub(r"[ \t]{2,}", " ", line)
    return re.sub(r"^[\s,.;:!?)\-]+", "", line)


def clean_public_text(text):
    """Customer-facing text: drop hidden characters, links, handles, phones and AI directive lines. Idempotent."""
    if not isinstance(text, str) or not text.strip():
        return ""
    lines = []
    for raw in strip_hidden(text).split("\n"):
        if _is_directive_line(raw):
            continue
        line = _EMAIL_RE.sub(" ", raw)
        for rx in _URL_RES:
            line = rx.sub(" ", line)
        line = _scan_phones(line)
        line = _scan_messaging(line)
        line = _HANDLE_RE.sub(" ", line)
        if line != raw:
            line = _tidy_punctuation(line)
        line = re.sub(r"[ \t]{2,}", " ", line).strip()
        if raw.strip() and not line:
            continue
        lines.append(line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return out.strip()


_NUM = r"\d+(?:[.,]\d+)?"
_RE_BILLION = re.compile(rf"(?<![\d.,])({_NUM})\s*(?i:tỷ|tỉ|ty|billion)(?![A-Za-zÀ-ỹ0-9])")
_RE_MILLION = re.compile(
    rf"(?<![\d.,])({_NUM})\s*(?:(?i:triệu|trieu|tr|million|mil)(?![A-Za-zÀ-ỹ0-9])"
    r"|M(?![A-Za-z0-9²³])"
    r"|m(?=\s*(?:/\s*(?i:tháng|thang|month)|(?i:vnd|vnđ)|đ)))")
_RE_THOUSAND = re.compile(rf"(?<![\d.,])({_NUM})\s*[kK](?![A-Za-zÀ-ỹ0-9])")
_RE_GROUPED = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?i:vnd|vnđ|đ|₫)(?![A-Za-zÀ-ỹ])")
_RE_GROUPED_BARE = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3}){2,})(?![\d])(?![.,]\d)")
_RE_USD = (re.compile(r"\$\s?(\d[\d.,]*)"),
           re.compile(r"(?<![\d.,])(\d[\d.,]*)\s*(?:\$|(?i:usd|đô|do la)(?![A-Za-zÀ-ỹ]))"))


def _decimal(token):
    token = token.replace(",", ".")
    try:
        return float(token)
    except ValueError:
        return None


def _grouped(token):
    digits = re.sub(r"[.,]", "", token)
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token) or token.isdigit():
        return int(digits)
    value = _decimal(token)
    return None if value is None else int(round(value))


def extract_money(text):
    """Return ({vnd values}, {usd values}) mentioned in text (SEC1 1.3 / 2.5)."""
    text = str(text or "")
    vnd, usd = set(), set()
    for rx, mult in ((_RE_BILLION, 1_000_000_000), (_RE_MILLION, 1_000_000), (_RE_THOUSAND, 1_000)):
        for m in rx.finditer(text):
            value = _decimal(m.group(1))
            if value is not None:
                vnd.add(int(round(value * mult)))
    for m in _RE_GROUPED.finditer(text):
        value = _grouped(m.group(1))
        if value is not None:
            vnd.add(value)
    for m in _RE_GROUPED_BARE.finditer(text):
        value = _grouped(m.group(1))
        if value is not None and value >= 1_000_000:
            vnd.add(value)
    for rx in _RE_USD:
        for m in rx.finditer(text):
            value = _grouped(m.group(1).rstrip(".,"))
            if value is not None:
                usd.add(value)
    return vnd, usd


def description_price_warning(listing):
    """Flag a rent in the description that differs >5% from the saved price (SEC1 2.5). Never blocks."""
    parsed = (listing or {}).get("parsed") or {}
    saved = parsed.get("price_vnd")
    if not isinstance(saved, (int, float)) or isinstance(saved, bool) or saved <= 0:
        return None
    found = sorted(v for v in extract_money(_text(listing))[0] if v >= 1_000_000)
    if any(abs(v - saved) / saved > 0.05 for v in found):
        return {"kind": "price_mismatch", "saved_vnd": int(saved), "found_vnd": found}
    return None


def public_description(listing):
    return clean_public_text(_text(listing)) if is_confirmed(listing) else ""


def description_view(listing):
    text = _text(listing)
    if text:
        return {"kind": "description", "text": text, "confirmed": is_confirmed(listing),
                "price_warning": description_price_warning(listing)}
    if listing and listing.get("id"):
        from .listings import get_saved_post
        post = get_saved_post(listing["id"], "vi") or ""
        if post.strip():
            return {"kind": "post", "text": post.strip(), "confirmed": False,
                    "price_warning": None}
    return {"kind": "none", "text": "", "confirmed": False, "price_warning": None}


def text_hash(text):
    normalized = str(text or "").replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def confirm_description(broker_id, listing_id, expected_hash, *, source):
    """Confirm exactly the saved text the broker saw, without editing or rebuilding posts."""
    from . import listings, rawdesc

    listing = listings.get_listing(listing_id)
    if (not listing or listing.get("broker_id") != broker_id
            or listing.get("status") == "deleted"):
        return {"ok": False, "kind": "not_found"}
    current = _text(listing)
    if not current or text_hash(current) != str(expected_hash or ""):
        return {"ok": False, "kind": "conflict", "description": current}
    already = is_confirmed(listing)
    if not already:
        if not rawdesc.mark_broker(listing_id, expected_text=current):
            fresh = listings.get_listing(listing_id)
            return {"ok": False, "kind": "conflict", "description": _text(fresh)}
        with closing(core.connect()) as conn:
            listings._log_field_edit(conn, listing_id, "description", current,
                                     "confirm", source, core._now())
            conn.commit()
    fresh = listings.get_listing(listing_id)
    return {"ok": True, "kind": "already" if already else "confirmed",
            "description": current, "description_view": description_view(fresh)}
