"""Lazy storage for per-listing public translations."""
import hashlib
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
        conn.commit()


def public_source_text(listing):
    """Return only the translatable public description."""
    parsed = listing.get("parsed") or {}
    value = parsed.get("description")
    return value.strip() if isinstance(value, str) else ""


def _hash(source):
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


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
