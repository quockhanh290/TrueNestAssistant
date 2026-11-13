"""Canonical, pure helpers for the transitional listing ``photos`` column."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import json
import os
from pathlib import Path
import uuid

import photos


def _text(value):
    return value.strip() if isinstance(value, str) else None


def _valid_url(value):
    value = _text(value)
    if not value:
        return None
    # These are stable hash-storage keys, not browser-loadable URLs.  Historic
    # ``photo_urls`` arrays can contain them, so filter them at every reader
    # boundary as well as when new entries are added.
    if value.startswith(photos.TELEGRAM_KEY_PREFIX):
        return None
    if value.startswith(("https://", "http://", "data:image/")):
        return value
    if value.startswith("/media/"):
        return value
    return None


def _values(value):
    if isinstance(value, str):
        value = json.loads(value or "[]")
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("photos must be a JSON array")
    return value


def normalize_entries(value):
    """Return valid canonical entries, preserving their ordering and IDs.

    Bad or incomplete entries are ignored at this boundary.  Database readers
    deliberately use this tolerant function so a malformed historic entry
    cannot make an otherwise readable listing disappear.
    """
    out, seen = [], set()
    for raw in _values(value):
        if not isinstance(raw, dict):
            continue
        entry_id = _text(raw.get("id"))
        file_id = _text(raw.get("telegram_file_id"))
        url = _valid_url(raw.get("web_url"))
        if not entry_id or entry_id in seen or not (file_id or url):
            continue
        entry = {"id": entry_id, "telegram_file_id": file_id, "web_url": url}
        if raw.get("legacy_pairing"):
            entry["legacy_pairing"] = True
        out.append(entry)
        seen.add(entry_id)
    return out


def _legacy_entries(file_ids, urls):
    files = [_text(v) for v in _values(file_ids)]
    # Older columns predate canonical URL validation.  Retain their non-empty
    # values for compatibility, except the hash-only Telegram storage keys.
    urls = [_text(v) for v in _values(urls)]
    urls = [v for v in urls if v and not v.startswith(photos.TELEGRAM_KEY_PREFIX)]
    files = [v for v in files if v]
    urls = [v for v in urls if v]
    misaligned = len(files) != len(urls)
    result = []
    for index in range(max(len(files), len(urls))):
        file_id = files[index] if index < len(files) else None
        url = urls[index] if index < len(urls) else None
        if not (file_id or url):
            continue
        entry = {"id": "legacy_" + str(index), "telegram_file_id": file_id, "web_url": url}
        if misaligned and index < min(len(files), len(urls)):
            entry["legacy_pairing"] = True
        result.append(entry)
    return result


def list_entries(listing):
    """Read canonical entries, or build transitional entries from legacy lists."""
    if isinstance(listing, (list, str)):
        return normalize_entries(listing)
    if not isinstance(listing, dict):
        return []
    try:
        entries = normalize_entries(listing.get("photos"))
    except (TypeError, ValueError, json.JSONDecodeError):
        entries = []
    if entries:
        return entries
    try:
        return _legacy_entries(listing.get("photo_file_ids"), listing.get("photo_urls"))
    except (TypeError, ValueError, json.JSONDecodeError):
        return []


def add_entry(entries, *, telegram_file_id=None, web_url=None):
    result = normalize_entries(entries)
    file_id, url = _text(telegram_file_id), _valid_url(web_url)
    if not (file_id or url):
        raise ValueError("a photo entry needs telegram_file_id or web_url")
    used = {entry["id"] for entry in result}
    entry_id = "p_" + uuid.uuid4().hex
    while entry_id in used:
        entry_id = "p_" + uuid.uuid4().hex
    result.append({"id": entry_id, "telegram_file_id": file_id, "web_url": url})
    return result


def set_web_url(entries, entry_id, url):
    """Set an upload callback URL on exactly one stable entry ID."""
    result, found = normalize_entries(entries), False
    valid = _valid_url(url)
    if not valid:
        raise ValueError("invalid web_url")
    for entry in result:
        if entry["id"] == entry_id:
            entry["web_url"] = valid
            found = True
            break
    if not found:
        raise KeyError(entry_id)
    return result


def delete_entry(entries, entry_id):
    """Delete by stable ID and return ``(entries, hash_keys_to_drop)``."""
    result, dropped = [], set()
    for entry in normalize_entries(entries):
        if entry["id"] != entry_id:
            result.append(entry)
            continue
        if entry.get("telegram_file_id"):
            dropped.add("telegram:" + entry["telegram_file_id"])
        if entry.get("web_url"):
            dropped.add(entry["web_url"])
    return result, dropped


def photo_count(entries_or_listing):
    return sum(1 for entry in list_entries(entries_or_listing)
               if entry.get("telegram_file_id") or entry.get("web_url"))


def telegram_media(entry):
    """Return a Telegram-sendable file ID, HTTPS URL, or safe local file path."""
    if not isinstance(entry, dict):
        return None
    file_id = _text(entry.get("telegram_file_id"))
    if file_id:
        return file_id
    url = _valid_url(entry.get("web_url"))
    if not url:
        return None
    if url.startswith("https://"):
        return url
    if not url.startswith("/media/"):
        return None
    name = url[len("/media/"):]
    if not photos.is_safe_local_photo_name(name):
        return None
    folder = Path(photos.get_photo_dir()).resolve()
    candidate = (folder / name).resolve()
    try:
        candidate.relative_to(folder)
    except ValueError:
        return None
    return str(candidate)


def web_url(entry):
    return _valid_url(entry.get("web_url")) if isinstance(entry, dict) else None


def legacy_columns(entries):
    normalized = normalize_entries(entries)
    return ([entry["telegram_file_id"] for entry in normalized if entry.get("telegram_file_id")],
            [entry["web_url"] for entry in normalized if entry.get("web_url")])
