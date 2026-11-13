"""Pure, shared rules for listing photos and their publication state."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401

import hashlib

from db.matching import is_sendable as _matching_is_sendable
from listing_photos import photo_count as _entry_photo_count

MAX_PHOTOS = 20

# Vietnamese text belongs beside the stable codes so bot and web can render
# the same policy without duplicating wording.
REASON_MESSAGES = {
    "no_photo": "Cần có ít nhất 1 ảnh để lưu tin.",
    "too_many": "Mỗi tin tối đa 20 ảnh.",
}

def _present(values):
    return sum(1 for value in values or []
               if value is not None and str(value).strip())


def photo_count(parsed_or_row):
    """Count usable photos, avoiding double-counting file IDs and URLs."""
    if isinstance(parsed_or_row, (int, float)):
        return max(0, int(parsed_or_row))
    if not isinstance(parsed_or_row, dict):
        return _present(parsed_or_row)
    return _entry_photo_count(parsed_or_row)


def can_save(photos):
    """Return ``(ok, reason_code)`` for a listing save attempt."""
    count = photo_count(photos)
    if count == 0:
        return False, "no_photo"
    if count > MAX_PHOTOS:
        return False, "too_many"
    return True, None


def can_add(current_count, adding):
    """Return how many of ``adding`` fit and a refusal code if any do not."""
    try:
        current = max(0, int(current_count))
        requested = max(0, int(adding))
    except (TypeError, ValueError):
        return 0, "too_many"
    accepted = min(max(0, MAX_PHOTOS - current), requested)
    return accepted, None if accepted == requested else "too_many"


def after_delete(status, remaining_count):
    """Return ``(new_status, hidden_from_sending)`` after photo deletion."""
    remaining = max(0, int(remaining_count or 0))
    return status, not sendable(status, remaining)


def delete_choice_token(entry_ids, picked_indexes):
    mask = 0
    for index in picked_indexes:
        if 1 <= int(index) <= len(entry_ids):
            mask |= 1 << (int(index) - 1)
    return format(mask, "x"), hashlib.sha1("|".join(entry_ids).encode()).hexdigest()[:8]


def resolve_delete_choice(entry_ids, mask_hex, sig):
    expected = hashlib.sha1("|".join(entry_ids).encode()).hexdigest()[:8]
    if sig != expected:
        return None
    try:
        mask = int(mask_hex, 16)
    except (TypeError, ValueError):
        return None
    return [entry_id for i, entry_id in enumerate(entry_ids) if mask & (1 << i)]


def delete_question_text(pronoun, numbers, remaining_after):
    text = (f"{pronoun.capitalize()} xoá {len(numbers)} ảnh (số {', '.join(map(str, numbers))}) "
            f"của căn này nhé? Xoá rồi không lấy lại được, còn {remaining_after} ảnh.")
    if remaining_after == 0:
        text += ("\nĐây là ảnh cuối: căn vẫn giữ trạng thái hiện tại nhưng sẽ tạm ẩn khỏi gửi khách "
                 f"tới khi {pronoun} thêm ảnh mới.")
    return text


def delete_result_text(pronoun, deleted, remaining):
    text = f"Em đã xóa {deleted} ảnh rồi nhé ✓ (còn {remaining} ảnh)"
    if remaining == 0:
        text += ("\nCăn này tạm ẩn khỏi gửi khách (Nháp · thiếu ảnh). "
                 f"{pronoun.capitalize()} bấm ➕ Thêm ảnh khi có ảnh mới nhé.")
    return text


def sendable(status, count):
    """Whether this listing may be offered or sent to a client."""
    return _matching_is_sendable({"status": status}) and photo_count(count) > 0


def photo_badge(status, count):
    """A derived UI label for an otherwise sendable listing without photos."""
    if _matching_is_sendable({"status": status}) and photo_count(count) == 0:
        return "Nháp · thiếu ảnh"
    return None
