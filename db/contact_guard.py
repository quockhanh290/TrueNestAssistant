"""Shared contact detector for renter questions and broker answers."""
import re
import unicodedata

from ai.translate import strip_phone_numbers


_LINK = re.compile(
    r"(?i)(?:https?://|www\.|(?:t|zalo|wa)\.me/|\b[\w.-]+@[\w.-]+\.[a-z]{2,}\b|"
    r"\b[\w-]+\.(?:com|vn|me|net|org|io|link|ly)(?:/|\b))"
)
_HANDLE = re.compile(r"(?i)(?:^|\s)@[\w.]{3,}\b")
_NAMED_HANDLE = re.compile(
    r"(?i)\b(?:tele(?:gram)?|zalo|whatsapp|viber|fb|ig|kakao|wechat|line)\s*[:@-]\s*[\w.]{3,}\b"
)
_DIGITISH = re.compile(r"(?<!\w)[oO0-9][0-9oO .()\-]{7,}[0-9oO](?!\w)")
_VI_NUMBERS = r"(?:khong|không|mot|một|hai|ba|bon|bốn|nam|năm|sau|sáu|bay|bảy|tam|tám|chin|chín)"
_EN_NUMBERS = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)"
_WORD_PHONE = re.compile(rf"(?i)\b(?:{_VI_NUMBERS}|{_EN_NUMBERS})(?:[\s,.-]+(?:{_VI_NUMBERS}|{_EN_NUMBERS})){{5,}}\b")
_ASIAN_PHONE = re.compile(r"[공일이삼사오육칠팔구零〇一二三四五六七八九](?:[\s,.-]*[공일이삼사오육칠팔구零〇一二三四五六七八九]){5,}")


def _looks_like_date_or_price(value):
    compact = re.sub(r"\s+", "", value)
    if re.search(r"\d{1,2}/\d{1,2}(?:/\d{2,4})?(?:\s*\d{1,2}:\d{2})?", value):
        return True
    if re.fullmatch(r"\d{1,3}(?:\.\d{3}){2,}", compact):
        return True
    return False


def find_contact(text):
    """Return a stable reason when *text* contains contact details, else ``None``."""
    if not isinstance(text, str) or not text:
        return None
    value = unicodedata.normalize("NFKC", text)
    if _LINK.search(value):
        return "link"
    if _HANDLE.search(value) or _NAMED_HANDLE.search(value):
        return "handle"
    if _WORD_PHONE.search(value):
        return "phone_words"
    if _ASIAN_PHONE.search(value):
        return "phone_words"
    for match in _DIGITISH.finditer(value):
        sample = match.group(0)
        if _looks_like_date_or_price(sample):
            continue
        digits = re.sub(r"\D", "", sample.replace("o", "0").replace("O", "0"))
        if len(digits) >= 9:
            return "phone"
    # Reuse the established detector, but do not let date/time or price shapes
    # inherit its intentionally broad slash separator.
    if not _looks_like_date_or_price(value) and strip_phone_numbers(value) != value:
        return "phone"
    return None
