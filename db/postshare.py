"""FBSHARE 11/12: who gets the post screen's share-with-photos, and the Telegram limits it lives with.

Read only through ``enabled_for``. The switch is the admin text setting POSTSHARE_BROKERS (default empty = off), so
merging this code changes nothing for brokers until the admin names test accounts or writes ``all``.
"""

CAPTION_MAX = 1024      # Bot API: photo caption 0-1024 characters after entity parsing
MESSAGE_MAX = 4096      # Bot API: text message 1-4096 characters
MAX_FILES = 10          # share sheet: the cover first, at most 10 photos (Facebook/Zalo album size)


def _ids(raw):
    out = set()
    for part in str(raw or "").replace(";", ",").split(","):
        part = part.strip()
        if part.isascii() and part.lstrip("-").isdigit():
            out.add(int(part))
    return out


def enabled_for(broker_id, raw=None):
    """True when the share-with-photos path is on for this broker."""
    if raw is None:
        try:
            from db import settings
            raw = settings.get("POSTSHARE_BROKERS")
        except Exception:
            return False
    text = str(raw or "").strip()
    if not text:
        return False
    if text.lower() == "all":
        return True
    try:
        return int(broker_id) in _ids(text)
    except (TypeError, ValueError):
        return False
