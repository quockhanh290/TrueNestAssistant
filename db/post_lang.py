"""Pure language rules for saved listing posts."""

import re
import unicodedata


TRANSLATION_ERROR_VI = "Chưa dịch được, thử lại sau."
_LETTER_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_VI_BASES = frozenset("ăâđêôơưĂÂĐÊÔƠƯ")
_VI_MARKS = frozenset(("\u0300", "\u0301", "\u0302", "\u0303", "\u0306",
                       "\u0309", "\u031b", "\u0323"))
_ARROW = re.compile(r"=>|->|[\u2192\u21d2]")


class TranslationFailed(RuntimeError):
    """A required piece of post text could not be translated safely."""


def fold_place_name(value, *, street=False):
    """Fold a Vietnamese place name without sending it to a translator."""
    text = str(value or "").strip().replace("đ", "d").replace("Đ", "D")
    folded = "".join(char for char in unicodedata.normalize("NFD", text)
                     if not unicodedata.combining(char))
    if street:
        folded = re.sub(r"^\s*Duong\s+", "", folded, flags=re.IGNORECASE)
    return folded


def _has_vietnamese_letter(word):
    if any(char in _VI_BASES for char in word):
        return True
    for char in word:
        decomposed = unicodedata.normalize("NFD", char)
        if (decomposed and "LATIN" in unicodedata.name(decomposed[0], "") and
                any(mark in _VI_MARKS for mark in decomposed[1:])):
            return True
    return False


def vietnamese_word_count(text):
    """Count words carrying a Vietnamese-only letter."""
    return sum(_has_vietnamese_letter(word) for word in _LETTER_WORD.findall(text or ""))


def detect_language(text):
    """Return vi/en/ko/zh/ru, or None when the text has no letters."""
    words = _LETTER_WORD.findall(text or "")
    if not words:
        return None
    joined = "".join(words)
    if any("\uac00" <= char <= "\ud7af" for char in joined):
        return "ko"
    if any("\u4e00" <= char <= "\u9fff" for char in joined):
        return "zh"
    if any("\u0400" <= char <= "\u04ff" for char in joined):
        return "ru"
    marked = vietnamese_word_count(text)
    return "vi" if marked and marked / len(words) >= 0.2 else "en"


def translation_succeeded(result, target_lang):
    """Validate a provider result using the owner-approved leftover threshold."""
    if not isinstance(result, str) or not result.strip():
        return False
    return target_lang == "vi" or vietnamese_word_count(result) <= 2


def shape_ok(source, result):
    """Return whether a provider result preserves the source's text shape."""
    if not isinstance(result, str) or not result.strip():
        return False
    source_lines = sum(bool(line.strip()) for line in str(source or "").splitlines())
    result_lines = sum(bool(line.strip()) for line in result.splitlines())
    if source_lines != result_lines:
        return False
    return not _ARROW.search(result) or bool(_ARROW.search(str(source or "")))


def fold_marked_words(text):
    """Fold only Latin words that carry Vietnamese-specific marks."""
    value = str(text or "")
    return _LETTER_WORD.sub(
        lambda match: (fold_place_name(match.group(0))
                       if _has_vietnamese_letter(match.group(0))
                       else match.group(0)),
        value,
    )


def _without_whitespace(text):
    return "".join(str(text or "").split()).casefold()


def finish_translation(source, result, target_lang):
    """Validate and normalize one provider result, or raise TranslationFailed."""
    if not isinstance(result, str) or not result.strip():
        raise TranslationFailed
    result = result.strip()
    if not shape_ok(source, result):
        raise TranslationFailed
    if target_lang == "vi":
        return result
    if vietnamese_word_count(source):
        same = _without_whitespace(source) == _without_whitespace(result)
        same_folded = (_without_whitespace(fold_marked_words(source)) ==
                       _without_whitespace(fold_marked_words(result)))
        if same or same_folded:
            raise TranslationFailed
    if vietnamese_word_count(result) > 2:
        raise TranslationFailed
    return fold_marked_words(result)


def post_sync_notice(result):
    """Build the one broker-facing notice for an automatic post sync."""
    notes = []
    if result.get("kept"):
        notes.append("Bài đã sửa tay được giữ nguyên. Chọn Tạo lại nếu muốn thay bằng bản mới.")
    if result.get("failed"):
        notes.append(TRANSLATION_ERROR_VI)
    return "\n".join(notes)


def marked_lowercase_words(text):
    """Lowercase words that carry a Vietnamese-only letter (TRANSFIX: untranslated-line check)."""
    return [word for word in _LETTER_WORD.findall(text or "")
            if word.islower() and _has_vietnamese_letter(word)]
