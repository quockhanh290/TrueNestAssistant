"""Broker consent state and append-only evidence (CONSENTGATE)."""
from __future__ import annotations

import sqlite3
import json
from contextlib import closing
from datetime import datetime, timezone, timedelta

from core import config
from .core import _now, connect

TOS_VERSION = "2026-12-15"          # TERMS1212 12/12: Khanh duyệt nguyên văn mục 1, 2, 4, 6, 7, 8, 11, 12
PRIVACY_VERSION = "2026-12-15"
RULE_MARK = "consent_rule"
GRACE_DAYS = 7

_SCHEMA = """
CREATE TABLE IF NOT EXISTS broker_consent (
 broker_id INTEGER NOT NULL, doc TEXT NOT NULL CHECK(doc IN ('tos','privacy')),
 version TEXT NOT NULL, accepted_at REAL NOT NULL, channel TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS broker_consent_no_update BEFORE UPDATE ON broker_consent
BEGIN SELECT RAISE(ABORT, 'broker_consent is append only'); END;
CREATE TRIGGER IF NOT EXISTS broker_consent_no_delete BEFORE DELETE ON broker_consent
BEGIN SELECT RAISE(ABORT, 'broker_consent is append only'); END;
"""


# FEEVERSION 06/12: the fee terms a broker saw when he tapped (rate, window, fee-terms version); NULL on older rows.
_FEE_COLUMNS = (("fee_version", "TEXT"), ("fee_rate", "REAL"), ("fee_window_days", "INTEGER"),
                ("text_id", "INTEGER"))          # CONSENTTEXT 06/12: consent_texts.id of the text he was shown

# CONSENTTEXT 06/12 (Khanh: lần nào Điều khoản hoặc Chính sách đổi mà môi giới đồng ý thì đều phải lưu lại):
# the full text of every (doc, version, fee_version, lang) a broker agreed to, append only. fee_version is '' for
# privacy (no fee numbers in it). A second render of the same key with another hash is an ops alert, never a rewrite.
_TEXT_SCHEMA = """
CREATE TABLE IF NOT EXISTS consent_texts (
 id INTEGER PRIMARY KEY AUTOINCREMENT, doc TEXT NOT NULL CHECK(doc IN ('tos','privacy')), version TEXT NOT NULL,
 fee_version TEXT NOT NULL, lang TEXT NOT NULL, sha256 TEXT NOT NULL, body TEXT NOT NULL, created_at REAL NOT NULL,
 UNIQUE(doc, version, fee_version, lang));
CREATE TRIGGER IF NOT EXISTS consent_texts_no_update BEFORE UPDATE ON consent_texts
BEGIN SELECT RAISE(ABORT, 'consent_texts is append only'); END;
CREATE TRIGGER IF NOT EXISTS consent_texts_no_delete BEFORE DELETE ON consent_texts
BEGIN SELECT RAISE(ABORT, 'consent_texts is append only'); END;
"""
_PAGE = __import__("pathlib").Path(__file__).resolve().parents[1] / "webapp" / "static" / "v3" / "pages-terms.js"


def _page_copy():
    """The COPY sentences of the consent screen, read from the page that renders them (vi source)."""
    import re
    src = _PAGE.read_text(encoding="utf-8")
    block = re.search(r"var COPY = \{(.*?)\n  \};", src, re.S).group(1)
    return {k: v.replace("\\'", "'") for k, v in re.findall(r"(\w+): '((?:[^'\\]|\\.)*)'", block)}


def _render_text(doc, lang, path=None, nums=None):
    """What the broker sees for one box: the summary, the checkbox sentence (rate filled in, en through the same
    table the mini app uses) and the legal document as /terms/<doc> renders it. Canonical JSON."""
    from account import legal_docs
    from webapp import broker_text
    from .broker_terms import numbers
    copy = _page_copy()
    def tr(vi):
        return broker_text.EN.get(vi, vi) if lang == "en" else vi
    if doc == "tos":
        # CONSENTFIX 12/12: the same sentence pages-terms.js shows — tosRent while the fee is on one month's rent
        n = nums or numbers(path)
        box = tr(copy["tosRent" if n.get("on_rent") else "tos"]).replace("{rate}", n["rate_text"])
    else:
        box = tr(copy[doc])
    body = {"summary": tr(copy["sum"]), "checkbox": box, "document": legal_docs.doc(doc, lang, path=path, nums=nums)}
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _ops_alert(key, text):
    try:
        from tgkit import admin_notify
        admin_notify.incident(key, text)
    except Exception:          # the alert never blocks a broker's consent
        import logging
        logging.getLogger(__name__).exception("consent text alert failed")


def store_texts(lang, now=None, path=None, fee_version=None, nums=None):
    """{doc: consent_texts.id} for the current versions in `lang`; writes a text the first time it is used.
    A render that differs from the stored text of the same key is appended under fee_version '<fee>#<sha256>'
    (ops alert once), so the id is always the text the broker is shown."""
    import hashlib
    from .broker_terms import current_version
    lang = "en" if lang == "en" else "vi"
    fee_version = fee_version or current_version(path)
    stamp = float(_now() if now is None else now)
    out = {}
    with closing(connect(path)) as conn:
        conn.executescript(_TEXT_SCHEMA)
        from .broker_terms import pilot_on
        tos_key = fee_version + (".pilot" if pilot_on(nums, path) else "")   # PILOTFREE: own stored text, no hash clash
        for doc, version, fee in (("tos", TOS_VERSION, tos_key), ("privacy", PRIVACY_VERSION, "")):
            body = (_render_text(doc, lang, path, nums) if (nums is not None and doc == "tos")
                    else _render_text(doc, lang, path))
            digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
            conn.execute("INSERT OR IGNORE INTO consent_texts (doc,version,fee_version,lang,sha256,body,created_at) "
                         "VALUES (?,?,?,?,?,?,?)", (doc, version, fee, lang, digest, body, stamp))
            row = conn.execute("SELECT id, sha256 FROM consent_texts WHERE doc=? AND version=? AND fee_version=? "
                               "AND lang=?", (doc, version, fee, lang)).fetchone()
            if row["sha256"] == digest:
                out[doc] = row["id"]
                continue
            # CONSENTFIX 12/12 (Khanh duyet): the wording changed under the same version. The stored row stays as it
            # is (append only); this wording gets its own row keyed by its hash, so text_id always points at the
            # text on screen. Brokers who agreed earlier keep their rows and are not asked again (same version).
            rev = f"{fee}#{digest}"
            added = conn.execute("INSERT OR IGNORE INTO consent_texts (doc,version,fee_version,lang,sha256,body,"
                                 "created_at) VALUES (?,?,?,?,?,?,?)",
                                 (doc, version, rev, lang, digest, body, stamp)).rowcount == 1
            out[doc] = conn.execute("SELECT id FROM consent_texts WHERE doc=? AND version=? AND fee_version=? "
                                    "AND lang=?", (doc, version, rev, lang)).fetchone()["id"]
            if added:
                _ops_alert(f"consent_text_{doc}_{lang}_{digest[:12]}",
                           f"⚠️ Văn bản đồng ý «{doc}» bản {version} {fee} ({lang}) đã đổi nội dung mà chưa nâng phiên "
                           f"bản. Bản cũ giữ nguyên; bản mới lưu thành dòng riêng (id {out[doc]}) và các lần đồng ý "
                           f"từ giờ trỏ vào đó. Môi giới đã đồng ý không bị hỏi lại.")
        conn.commit()
    return out


def migrate(conn):
    """Add the FEEVERSION columns to an existing broker_consent table (db.core.init_db / db.migrate). No-op when
    the table does not exist yet (accept() creates it with _SCHEMA, then calls this)."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(broker_consent)").fetchall()}
    if not cols:
        return
    for name, ddl in _FEE_COLUMNS:
        if name not in cols:
            conn.execute(f"ALTER TABLE broker_consent ADD COLUMN {name} {ddl}")
    conn.commit()


def enabled(path=None):
    from . import settings
    return bool(settings.get("CONSENT_GATE_ENABLED", path=path))


def rule_since(now=None, path=None):
    from .ops_act import MARK_DAY, signal_mark
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day=?", (RULE_MARK, MARK_DAY)).fetchone()
        except sqlite3.OperationalError:
            row = None
    if row:
        return int(row[0])
    if not enabled(path):
        return None
    since = signal_mark(RULE_MARK, now=_now() if now is None else now, path=path)
    _schedule_grace_notices(since, path)
    return since


def _schedule_grace_notices(since, path=None):
    """Exactly two durable reminders for every pre-rule broker, claimed once across processes."""
    from . import notify, outbox_block
    marker = RULE_MARK + ":notices"
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(name,day))")
        claimed = conn.execute("INSERT OR IGNORE INTO ops_counters(name,day,n) VALUES (?,'scheduled',1)",
                               (marker,)).rowcount == 1
        conn.commit()
        if not claimed:
            return
        brokers = [int(r[0]) for r in conn.execute("SELECT user_id FROM brokers WHERE user_id > 0 AND created_at<?", (since,))]
    deadline = since + GRACE_DAYS * 86400
    for broker_id in brokers:
        if outbox_block.is_blocked(broker_id, path):
            continue
        payload = {"broker_id": broker_id, "deadline": deadline}
        notify.queue_notification("consent_grace", payload=payload, path=path)
        notify.queue_notification("consent_grace", payload=payload, path=path,
                                  not_before=since + 5 * 86400)


def _accepted(broker_id, doc, version, path=None):
    with closing(connect(path)) as conn:
        try:
            return bool(conn.execute("SELECT 1 FROM broker_consent WHERE broker_id=? AND doc=? AND version=? LIMIT 1",
                                     (broker_id, doc, version)).fetchone())
        except sqlite3.OperationalError:
            return False


def accepted_at(broker_id, path=None):
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT MAX(accepted_at) FROM broker_consent WHERE broker_id=? AND "
                               "((doc='tos' AND version=?) OR (doc='privacy' AND version=?))",
                               (broker_id, TOS_VERSION, PRIVACY_VERSION)).fetchone()
        except sqlite3.OperationalError:
            return None
    return row[0] if row and row[0] is not None else None


def accept(broker_id, tos_version, privacy_version, now=None, path=None, lang="vi", fee_version=None):
    if tos_version != TOS_VERSION or privacy_version != PRIVACY_VERSION:
        raise ValueError("stale consent version")
    from .broker_terms import LEGACY_FEE_VERSION, _SCHEMA as BROKER_TERMS_SCHEMA, current_version
    from .brokers import get_broker
    from . import settings
    if not get_broker(broker_id, path=path):
        raise ValueError("unknown broker")
    stamp = float(_now() if now is None else now)
    fee_rate = float(settings.get("TRUENEST_FEE_RATE", path=path))
    fee_days = int(settings.get("TRUENEST_FEE_WINDOW_DAYS", path=path))
    nums = None
    if fee_version and fee_version != current_version(path):
        # TERMSYNC early agreement: only the version waiting for its effective day, with ITS numbers
        from . import broker_terms, terms_sync
        pend = terms_sync.pending(path)
        if not pend or pend["version"] != fee_version:
            raise ValueError("stale consent version")
        nums = broker_terms.numbers_for_values(pend["values"], path)
        fee_rate, fee_days = float(pend["values"]["TRUENEST_FEE_RATE"]), int(pend["values"]["TRUENEST_FEE_WINDOW_DAYS"])
    else:
        fee_version = current_version(path)
    text_ids = store_texts(lang, now=stamp, path=path, fee_version=fee_version, nums=nums)
    with closing(connect(path)) as conn:
        conn.executescript(_SCHEMA)
        conn.executescript(BROKER_TERMS_SCHEMA)
        migrate(conn)
        # One tos row per (TOS version, fee-terms version): agreeing again after a fee change adds a row that keeps
        # the new rate and window. Rows from before FEEVERSION have fee_version NULL = the base fee version.
        conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel,fee_version,fee_rate,"
                     "fee_window_days,text_id) SELECT ?,?,?,?,'miniapp',?,?,?,? WHERE NOT EXISTS "
                     "(SELECT 1 FROM broker_consent WHERE broker_id=? AND doc='tos' AND version=? "
                     "AND COALESCE(fee_version, ?)=?)",
                     (broker_id, "tos", TOS_VERSION, stamp, fee_version, fee_rate, fee_days, text_ids["tos"],
                      broker_id, TOS_VERSION, LEGACY_FEE_VERSION, fee_version))
        conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel,text_id) "
                     "SELECT ?,?,?,?,'miniapp',? WHERE NOT EXISTS "
                     "(SELECT 1 FROM broker_consent WHERE broker_id=? AND doc='privacy' AND version=?)",
                     (broker_id, "privacy", PRIVACY_VERSION, stamp, text_ids["privacy"], broker_id, PRIVACY_VERSION))
        conn.execute("INSERT INTO broker_terms_acceptance(broker_id,terms_version,accepted_at) SELECT ?,?,? "
                     "WHERE NOT EXISTS (SELECT 1 FROM broker_terms_acceptance WHERE broker_id=? AND terms_version=?)",
                     (broker_id, fee_version, stamp, broker_id, fee_version))
        conn.commit()


def grace_until(broker_id, path=None):
    since = rule_since(path=path)
    if since is None:
        return None
    from .brokers import get_broker
    broker = get_broker(broker_id, path=path)
    if not broker:
        return None
    out = since + GRACE_DAYS * 86400 if float(broker["created_at"]) < since else None
    # RECONSENT 06/12: a broker who agreed to an older TOS/privacy version keeps 7 days from the moment the new
    # version was found (detect_version_change), the notice the terms promise.
    mark = _version_mark(path)
    if mark is not None and _agreed_older(broker_id, path):
        out = max(out or 0, mark + GRACE_DAYS * 86400)
    return out


# --- RECONSENT 06/12 (Khanh: «Khi nào có thay đổi trong điều khoản và chính sách thì bot tự gởi tin nhắn yêu cầu
# môi giới đồng ý lại») -------------------------------------------------------------------------------------------

VERSION_MARK = "consent_versions"      # ops_counters(name, day=<tos>|<privacy>, n=epoch first seen)


def _version_pair():
    return f"{TOS_VERSION}|{PRIVACY_VERSION}"


def _version_mark(path=None):
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day=?",
                               (VERSION_MARK, _version_pair())).fetchone()
        except sqlite3.OperationalError:
            return None
    return int(row[0]) if row else None


def _agreed_older(broker_id, path=None):
    """Agreed to some TOS or privacy version, but not to both current ones."""
    if _accepted(broker_id, "tos", TOS_VERSION, path) and _accepted(broker_id, "privacy", PRIVACY_VERSION, path):
        return False
    with closing(connect(path)) as conn:
        try:
            return bool(conn.execute("SELECT 1 FROM broker_consent WHERE broker_id=? AND "
                                     "((doc='tos' AND version<>?) OR (doc='privacy' AND version<>?)) LIMIT 1",
                                     (broker_id, TOS_VERSION, PRIVACY_VERSION)).fetchone())
        except sqlite3.OperationalError:
            return False


def detect_version_change(now=None, path=None):
    """Once per (TOS_VERSION, PRIVACY_VERSION) pair, while the gate is on: queue one T-GRACE-DM (consent_grace row,
    deadline = first seen + GRACE_DAYS) for every broker who agreed to an older version. Called by db.migrate and
    at bot start; the claim row makes a restart send nothing twice. Gate off: nothing is claimed, so the notices go
    out the first time this runs with the gate on. Returns the number of rows queued."""
    stamp = int(_now() if now is None else now)
    _queue_fee_version_notices(stamp, path)        # FEETEXT: a base fee version raised in code, gate on or off
    if not enabled(path):
        return 0
    from . import notify, outbox_block
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(name,day))")
        claimed = conn.execute("INSERT OR IGNORE INTO ops_counters(name,day,n) VALUES (?,?,?)",
                               (VERSION_MARK, _version_pair(), stamp)).rowcount == 1
        conn.commit()
        if not claimed:
            return 0
        try:
            brokers = [int(r[0]) for r in conn.execute("SELECT DISTINCT broker_id FROM broker_consent ORDER BY broker_id")]
        except sqlite3.OperationalError:
            brokers = []
    deadline = stamp + GRACE_DAYS * 86400
    n = 0
    for broker_id in brokers:
        if not _agreed_older(broker_id, path) or outbox_block.is_blocked(broker_id, path):
            continue
        notify.queue_notification("consent_grace", payload={"broker_id": broker_id, "deadline": deadline,
                                                            "reason": "reconsent"}, path=path)
        n += 1
    return n


def _queue_fee_version_notices(at, path=None):
    """The fee-terms version in force (a code raise of broker_terms.CURRENT_VERSION included) gets its notices once:
    queue_fee_notices keys every row by version + broker, so a restart adds nothing."""
    from .broker_terms import current_version
    with closing(connect(path)) as conn:
        try:
            queue_fee_notices(conn, current_version(path), at)
            conn.commit()
        except sqlite3.OperationalError:
            conn.rollback()


def queue_fee_notices(conn, version, at):
    """On the caller's settings transaction (FEEVERSION): one consent_fee row per broker who agreed to an older
    fee-terms version. The row id holds the version, so the same version never queues twice."""
    try:
        brokers = [int(r[0]) for r in conn.execute(
            "SELECT DISTINCT broker_id FROM broker_terms_acceptance WHERE terms_version<>? ORDER BY broker_id",
            (version,))]
    except sqlite3.OperationalError:
        return 0
    for broker_id in brokers:
        conn.execute("INSERT OR IGNORE INTO outbox_notifications (id, ntype, request_id, payload, created_at) "
                     "VALUES (?,?,?,?,?)", (f"consent-fee:{version}:{broker_id}", "consent_fee", str(broker_id),
                                            json.dumps({"broker_id": broker_id, "fee_version": version}), at))
    return len(brokers)


def fee_notice_due(payload, path=None):
    """Send a queued consent_fee row only while its version is the one in force or the one waiting (TERMSYNC: the
    notice goes out when the admin saves, 7 days before the effective moment) and not agreed yet. A superseded
    pending version is no longer either, so its notices are dropped."""
    from . import broker_terms, outbox_block, terms_sync
    broker_id, version = (payload or {}).get("broker_id"), (payload or {}).get("fee_version")
    if not broker_id or outbox_block.is_blocked(broker_id, path):
        return False
    pend = terms_sync.pending(path)
    if version != broker_terms.current_version(path) and not (pend and pend["version"] == version):
        return False
    return not broker_terms.has_accepted(broker_id, version, path=path)


def fee_notice_text(version, lang="vi", broker_id=None, path=None):
    """TERMSYNC: T-RECONSENT-FEE for one fee-terms version, in the broker's own address (brokers.broker_pronoun:
    «bạn» when none chosen). {dd/mm} = the version's effective day, {changes} = its old -> new items."""
    from account.consent_text import TEXTS
    from . import broker_terms, terms_sync, vntime
    from .brokers import broker_pronoun
    info = broker_terms.version_info(version, path=path)
    changes = terms_sync.changes_text(info["changes"], on_rent=info["numbers"].get("on_rent"))
    if not changes:                       # a version made by a direct settings.set: no old values kept, list the new ones
        n = info["numbers"]
        basis = "một tháng tiền nhà cho mỗi 12 tháng thuê" if n.get("on_rent") else "hoa hồng"
        changes = f"phí giới thiệu khách {n['rate_text']} {basis}; thời gian tính phí {n['window_days']} ngày"
    text = TEXTS["T-RECONSENT-FEE"]["vi"]
    word = broker_pronoun(broker_id, path=path)
    text = text.replace("<<Pn>>", word[:1].upper() + word[1:]).replace("<<pn>>", word)
    return text.replace("{dd/mm}", vntime.fmt(info["effective_at"], "%d/%m")).replace("{changes}", changes)


def state(broker_id, now=None, path=None):
    if not enabled(path):
        return "off"
    if config.is_admin(broker_id):
        return "ok"
    if _accepted(broker_id, "tos", TOS_VERSION, path) and _accepted(broker_id, "privacy", PRIVACY_VERSION, path):
        return "ok"
    since = rule_since(now=now, path=path)
    until = grace_until(broker_id, path=path)
    stamp = float(_now() if now is None else now)
    return "grace" if until is not None and stamp < until else "required"


def nudge_due(broker_id, channel, now=None, path=None):
    if channel not in {"tg", "zalo", "whatsapp", "grace"}:
        raise ValueError("unknown consent nudge channel")
    stamp = float(_now() if now is None else now)
    name = f"consent_nudge:{int(broker_id)}:{channel}"
    bucket = int(datetime.fromtimestamp(stamp, timezone(timedelta(hours=7))).strftime("%Y%m%d"))
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(name,day))")
        if channel == "tg":
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day='last'", (name,)).fetchone()
            if row and stamp - float(row[0]) < 60:
                conn.rollback()
                return False
            conn.execute("INSERT INTO ops_counters(name,day,n) VALUES (?,'last',?) "
                         "ON CONFLICT(name,day) DO UPDATE SET n=excluded.n", (name, int(stamp)))
            conn.commit()
            return True
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day='last'", (name,)).fetchone()
        if row and int(row[0]) == bucket:
            conn.rollback()
            return False
        conn.execute("INSERT INTO ops_counters(name,day,n) VALUES (?,'last',?) "
                     "ON CONFLICT(name,day) DO UPDATE SET n=excluded.n", (name, bucket))
        conn.commit()
        return True


def hold_kind(broker_id, now=None, path=None):
    """Telegram hold reply for a broker who has not agreed: 'full' (T-HOLD) for the first one of the Vietnam day,
    'short' (T-HOLD-SHORT) afterwards, None inside the 60 s throttle (shared with nudge_due 'tg')."""
    if not nudge_due(broker_id, "tg", now=now, path=path):
        return None
    stamp = float(_now() if now is None else now)
    name = f"consent_holdday:{int(broker_id)}"
    bucket = int(datetime.fromtimestamp(stamp, timezone(timedelta(hours=7))).strftime("%Y%m%d"))
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day='last'", (name,)).fetchone()
        if row and int(row[0]) == bucket:
            conn.rollback()
            return "short"
        conn.execute("INSERT INTO ops_counters(name,day,n) VALUES (?,'last',?) "
                     "ON CONFLICT(name,day) DO UPDATE SET n=excluded.n", (name, bucket))
        conn.commit()
        return "full"


def pending_notifications(limit=20, path=None):
    """Unsent consent rows for bot.py's narrow dispatcher; unknown kinds stay untouched."""
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute("SELECT id,ntype,payload FROM outbox_notifications WHERE sent_at IS NULL "
                                "AND ntype IN ('consent_ok','consent_grace','consent_fee') AND (not_before IS NULL OR not_before<=?) "
                                "ORDER BY created_at LIMIT ?", (_now(), limit)).fetchall()
        except sqlite3.OperationalError:
            return []
    out = []
    for row in rows:
        try:
            payload = json.loads(row["payload"] or "{}")
        except (TypeError, ValueError):
            payload = {}
        out.append({"id": row["id"], "ntype": row["ntype"], "payload": payload})
    return out
