"""Lazy storage for per-listing public translations."""
import hashlib
import json
from contextlib import closing

from .core import connect

LANGUAGES = ("vi", "en", "ko", "zh", "ru")
FALLBACK_LABEL = "(Bản dịch tự động hiện không khả dụng.)"
FALLBACK_LABELS = {
    "vi": FALLBACK_LABEL,
    "en": "(Automatic translation is not available.)",
    "ko": "(자동 번역을 사용할 수 없습니다.)",
    "zh": "（暂时无法提供自动翻译。）",
    "ru": "(Автоматический перевод недоступен.)",
}


def _ensure(path=None):
    with closing(connect(path)) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS listing_translations (
            listing_id TEXT NOT NULL, lang TEXT NOT NULL, source_hash TEXT NOT NULL,
            text TEXT NOT NULL, hand_edited INTEGER NOT NULL DEFAULT 0,
            provider TEXT NOT NULL DEFAULT 'unknown', failed_at REAL,
            updated_at REAL NOT NULL, PRIMARY KEY (listing_id, lang))""")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(listing_translations)")}
        if "provider" not in columns:
            conn.execute("ALTER TABLE listing_translations ADD COLUMN provider TEXT NOT NULL DEFAULT 'unknown'")
        if "failed_at" not in columns:
            conn.execute("ALTER TABLE listing_translations ADD COLUMN failed_at REAL")
        if "content_source_hash" not in columns:
            conn.execute("ALTER TABLE listing_translations ADD COLUMN content_source_hash TEXT")
        if "highlights_json" not in columns:
            conn.execute("ALTER TABLE listing_translations ADD COLUMN highlights_json TEXT")
        if "custom_amenities_json" not in columns:
            conn.execute("ALTER TABLE listing_translations ADD COLUMN custom_amenities_json TEXT")
        conn.commit()


def public_source_text(listing):
    """Return only the translatable public description."""
    from .descsrc import public_description
    return public_description(listing)


def _hash(source):
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def _clean_strings(values):
    if not isinstance(values, list):
        return []
    return [value.strip() for value in values
            if isinstance(value, str) and value.strip()]


def public_source_content(listing):
    """Return all broker-authored public text translated in one AI call."""
    from listings.listing_codes import CODE_TABLE
    parsed = (listing or {}).get("parsed") or {}
    known_amenities = CODE_TABLE.get("amenities", {})
    from .descsrc import clean_public_text
    amenities = _clean_strings(parsed.get("amenities"))
    custom = _clean_strings([clean_public_text(value) for value in amenities
                             if value.lower() not in known_amenities])
    return {
        "description": public_source_text(listing),
        "highlights": _clean_strings([clean_public_text(value) for value
                                      in _clean_strings(parsed.get("highlights"))]),
        "custom_amenities": custom,
    }


def _content_hash(content):
    packed = json.dumps(content, ensure_ascii=False, sort_keys=True,
                        separators=(",", ":"))
    return _hash(packed)


def get_translation(listing_id, lang, path=None):
    if lang not in LANGUAGES:
        return None
    _ensure(path)
    from db.listings import get_listing
    listing = get_listing(listing_id, path=path)
    if not listing:
        return None
    source_hash = _hash(public_source_text(listing))
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM listing_translations WHERE listing_id=? AND lang=?",
                           (listing_id, lang)).fetchone()
    if not row:
        return None
    result = dict(row)
    result["stale"] = result["source_hash"] != source_hash
    result["hand_edited"] = bool(result["hand_edited"])
    return result


def get_content_translation(listing_id, lang, path=None):
    """Return a row plus staleness for description, highlights and custom amenities."""
    row = get_translation(listing_id, lang, path=path)
    if not row:
        return None
    return _with_content_state(row, listing_id, path)


def _with_content_state(row, listing_id, path=None):
    """Add content_stale and the parsed highlights/custom_amenities lists to a stored row."""
    from db.listings import get_listing
    listing = get_listing(listing_id, path=path)
    content = public_source_content(listing)
    has_extras = bool(content["highlights"] or content["custom_amenities"])
    row["content_stale"] = (
        row.get("content_source_hash") != _content_hash(content)
        if row.get("content_source_hash") or has_extras else row["stale"])
    for key in ("highlights", "custom_amenities"):
        raw = row.get(key + "_json")
        try:
            row[key] = _clean_strings(json.loads(raw)) if raw else []
        except (TypeError, ValueError):
            row[key] = []
    return row


def get_translation_readonly(listing_id, lang, path=None):
    """Read a current stored translation without creating or changing tables."""
    if lang not in LANGUAGES:
        return None
    from db.listings import get_listing
    listing = get_listing(listing_id, path=path)
    if not listing:
        return None
    source_hash = _hash(public_source_text(listing))
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT * FROM listing_translations WHERE listing_id=? AND lang=?",
                (listing_id, lang)).fetchone()
    except Exception:
        return None
    if not row:
        return None
    result = dict(row)
    result["stale"] = result["source_hash"] != source_hash
    result["hand_edited"] = bool(result["hand_edited"])
    return result


def stored_highlight_map(listing_id, lang, path=None):
    """Read-only {source highlight: stored AI translation} for one message language, or {}.

    Same usability rule as /s/ (translate.listing_for_public_render): the row is current and not from a
    free provider. No table is created and nothing is translated; any read problem gives {}.
    """
    try:
        row = get_translation_readonly(listing_id, lang, path=path)
        if not row:
            return {}
        row = _with_content_state(row, listing_id, path)
        if row["content_stale"] or row.get("provider") in ("mymemory", "lingva"):
            return {}
        from db.listings import get_listing
        source = public_source_content(get_listing(listing_id, path=path))["highlights"]
        if len(source) != len(row["highlights"]):
            return {}
        return dict(zip(source, row["highlights"]))
    except Exception:
        return {}


def save_translation(listing_id, lang, source, text, path=None, hand_edited=False,
                     provider="unknown", failed_at=None):
    if lang not in LANGUAGES or not text or not text.strip():
        return False
    _ensure(path)
    from .core import _now
    with closing(connect(path)) as conn:
        conn.execute("""INSERT INTO listing_translations
            (listing_id,lang,source_hash,text,hand_edited,provider,failed_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(listing_id,lang) DO UPDATE SET
            source_hash=excluded.source_hash,text=excluded.text,
            hand_edited=excluded.hand_edited,provider=excluded.provider,
            failed_at=excluded.failed_at,updated_at=excluded.updated_at""",
            (listing_id, lang, _hash(source), text.strip(), int(hand_edited),
             provider, failed_at, _now()))
        conn.commit()
    return True


def save_content_translation(listing_id, lang, source_content, translated_content,
                             path=None, provider="ai"):
    """Atomically store one successful combined public-content translation."""
    description = (translated_content.get("description") or "").strip()
    source_description = (source_content.get("description") or "").strip()
    if lang not in LANGUAGES or not any(source_content.values()):
        return False
    highlights = _clean_strings(translated_content.get("highlights"))
    amenities = _clean_strings(translated_content.get("custom_amenities"))
    _ensure(path)
    from .core import _now
    with closing(connect(path)) as conn:
        conn.execute("""INSERT INTO listing_translations
            (listing_id,lang,source_hash,text,hand_edited,provider,failed_at,updated_at,
             content_source_hash,highlights_json,custom_amenities_json)
            VALUES (?,?,?,?,0,?,NULL,?,?,?,?) ON CONFLICT(listing_id,lang) DO UPDATE SET
            source_hash=excluded.source_hash,text=excluded.text,hand_edited=0,
            provider=excluded.provider,failed_at=NULL,updated_at=excluded.updated_at,
            content_source_hash=excluded.content_source_hash,
            highlights_json=excluded.highlights_json,
            custom_amenities_json=excluded.custom_amenities_json""",
            (listing_id, lang, _hash(source_description), description, provider, _now(),
             _content_hash(source_content),
             json.dumps(highlights, ensure_ascii=False),
             json.dumps(amenities, ensure_ascii=False)))
        conn.commit()
    return True


def rehash_after_highlight_drop(listing_id, old_content, path=None):
    """After highlights were removed from a listing, keep its current stored translations usable.

    ``old_content`` is public_source_content() taken BEFORE the change. For each row that was current
    and not hand edited: drop the translated items that match removed source items, store the new content
    hash. Other rows are left alone (they stay stale and are retranslated once). Returns rows updated.
    """
    from db.listings import get_listing
    new_content = public_source_content(get_listing(listing_id, path=path))
    old_items, new_items = list(old_content.get("highlights") or []), list(new_content.get("highlights") or [])
    if old_items == new_items:
        return 0
    old_hash = _content_hash(old_content)
    done = 0
    _ensure(path)
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT lang, content_source_hash, highlights_json, hand_edited "
                            "FROM listing_translations WHERE listing_id=?", (listing_id,)).fetchall()
        for row in rows:
            if row["hand_edited"] or row["content_source_hash"] != old_hash:
                continue
            try:
                stored = _clean_strings(json.loads(row["highlights_json"] or "[]"))
            except (TypeError, ValueError):
                continue
            if len(stored) != len(old_items):
                continue
            by_source = dict(zip(old_items, stored))
            if not all(item in by_source for item in new_items):
                continue
            conn.execute("UPDATE listing_translations SET highlights_json=?, content_source_hash=? "
                         "WHERE listing_id=? AND lang=?",
                         (json.dumps([by_source[i] for i in new_items], ensure_ascii=False),
                          _content_hash(new_content), listing_id, row["lang"]))
            done += 1
        conn.commit()
    return done


def hand_edit_translation(listing_id, lang, text, path=None):
    from db.listings import get_listing
    listing = get_listing(listing_id, path=path)
    if not listing:
        return False
    source = public_source_text(listing)
    return save_translation(listing_id, lang, source, text, path=path,
                            hand_edited=True, provider="hand")


def mark_translation_failed(listing_id, lang, path=None, failed_at=None):
    """Record a failed refresh without changing stored text/source/provider."""
    if lang not in LANGUAGES:
        return False
    _ensure(path)
    with closing(connect(path)) as conn:
        cursor = conn.execute(
            "UPDATE listing_translations SET failed_at=? WHERE listing_id=? AND lang=?",
            (failed_at, listing_id, lang))
        conn.commit()
    return cursor.rowcount == 1
