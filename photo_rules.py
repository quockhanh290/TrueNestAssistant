"""Pure, shared rules for listing photos and their publication state."""

from db.matching import is_sendable as _matching_is_sendable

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
    if "photos" in parsed_or_row and not any(
            key in parsed_or_row for key in ("photo_file_ids", "photo_urls")):
        return _present(parsed_or_row.get("photos"))
    return max(_present(parsed_or_row.get("photo_file_ids")),
               _present(parsed_or_row.get("photo_urls")))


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


def sendable(status, count):
    """Whether this listing may be offered or sent to a client."""
    return _matching_is_sendable({"status": status}) and photo_count(count) > 0


def photo_badge(status, count):
    """A derived UI label for an otherwise sendable listing without photos."""
    if _matching_is_sendable({"status": status}) and photo_count(count) == 0:
        return "Nháp · thiếu ảnh"
    return None
