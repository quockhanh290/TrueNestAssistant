"""Append-only consent records for renter accounts."""
import sqlite3
from contextlib import closing

from .core import connect, _now

SCHEMA = """
CREATE TABLE IF NOT EXISTS renter_consent (
    renter_telegram_id INTEGER NOT NULL,
    doc TEXT NOT NULL CHECK(doc IN ('privacy','tos','sponsored')),
    version TEXT NOT NULL,
    value INTEGER NOT NULL DEFAULT 1,
    accepted_at REAL NOT NULL,
    channel TEXT NOT NULL CHECK(channel IN ('renter_bot','renter_app')),
    lang TEXT NOT NULL,
    text_ref TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_renter_consent_once
ON renter_consent(renter_telegram_id, doc, version, value, channel, text_ref);
CREATE TRIGGER IF NOT EXISTS renter_consent_no_update
BEFORE UPDATE ON renter_consent BEGIN
    SELECT RAISE(ABORT, 'renter_consent is append-only');
END;
"""


def migrate(path=None, conn=None):
    if conn is not None:
        conn.executescript(SCHEMA)
        return
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
        db.commit()


def enabled(path=None):
    from . import settings
    return bool(settings.get("RENTER_CONSENT_ENABLED", path=path))


def has_current(renter_telegram_id, path=None):
    from . import consent
    with closing(connect(path)) as db:
        try:
            rows = db.execute(
                "SELECT doc,version FROM renter_consent WHERE renter_telegram_id=? AND value=1",
                (int(renter_telegram_id),),
            ).fetchall()
        except sqlite3.OperationalError:
            return False
    got = {(row["doc"], row["version"]) for row in rows}
    return (("privacy", consent.PRIVACY_VERSION) in got
            and ("tos", consent.TOS_VERSION) in got)


def accept(renter_telegram_id, lang, now=None, path=None):
    from . import consent
    stamp = float(_now() if now is None else now)
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
        for doc, version in (("privacy", consent.PRIVACY_VERSION), ("tos", consent.TOS_VERSION)):
            db.execute(
                "INSERT OR IGNORE INTO renter_consent "
                "(renter_telegram_id,doc,version,value,accepted_at,channel,lang,text_ref) "
                "VALUES (?,?,?,1,?,'renter_bot',?,'RC1@v1')",
                (int(renter_telegram_id), doc, version, stamp, lang),
            )
        db.commit()


def delete(renter_telegram_id, path=None):
    with closing(connect(path)) as db:
        try:
            cur = db.execute("DELETE FROM renter_consent WHERE renter_telegram_id=?", (int(renter_telegram_id),))
        except sqlite3.OperationalError:
            return 0
        db.commit()
        return cur.rowcount


def claim_rc8_candidates(now=None, path=None):
    """Claim each old renter once; callers send RC8 and hold other notices."""
    if not enabled(path):
        return []
    from . import consent
    stamp = float(_now() if now is None else now)
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
        db.execute("CREATE TABLE IF NOT EXISTS renter_consent_notice "
                   "(renter_telegram_id INTEGER PRIMARY KEY, sent_at REAL NOT NULL)")
        try:
            rows = db.execute(
                "SELECT r.renter_telegram_id, COALESCE(MAX(r.language),'vi') AS language "
                "FROM renter_requests r WHERE r.renter_telegram_id>0 "
                "AND r.status IN ('open','proposed','chosen') "
                "AND NOT EXISTS (SELECT 1 FROM renter_consent c WHERE c.renter_telegram_id=r.renter_telegram_id "
                "AND c.doc='privacy' AND c.version=? AND c.value=1) "
                "AND NOT EXISTS (SELECT 1 FROM renter_consent c WHERE c.renter_telegram_id=r.renter_telegram_id "
                "AND c.doc='tos' AND c.version=? AND c.value=1) "
                "GROUP BY r.renter_telegram_id ORDER BY r.renter_telegram_id",
                (consent.PRIVACY_VERSION, consent.TOS_VERSION),
            ).fetchall()
        except sqlite3.OperationalError:
            return []
        claimed = []
        for row in rows:
            changed = db.execute("INSERT OR IGNORE INTO renter_consent_notice(renter_telegram_id,sent_at) VALUES (?,?)",
                                 (row["renter_telegram_id"], stamp)).rowcount
            if changed:
                claimed.append({"renter_telegram_id": row["renter_telegram_id"], "language": row["language"]})
        db.commit()
    return claimed
