"""TERMSYNC (Khanh 08/12/2026): the four money numbers of the Terms (Premium price, referral fee rate, fee window,
payment grace) live in the admin settings and the Terms page reads them; a change takes effect 7 days after it is saved.

  schedule()   the admin save of one of the four numbers. It does NOT touch the settings row. It writes ONE pending
               fee-terms version (db.broker_terms fee_terms_versions: the four new values, the effective moment = save +
               7 days, the old -> new pairs) and queues one notice per broker who agreed to an earlier version.
               A second save while a version is pending supersedes it (one pending at a time, the effective moment is
               counted again from the new save); the values of the earlier pending carry over.
  apply_due()  once the effective moment has passed, the new values are written into the settings table (audit row,
               source "termsync") so every reader of db.settings (landing, bot, fee calculation, plan price) sees them.
               current_version() flips on the clock alone (broker_terms.current_version_row), never on this write.

Nothing here is deleted: a superseded row keeps its place with superseded_at set. broker_consent stays append only.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing

from . import core as _core
from .core import connect

DELAY_DAYS = 7
KEYS = ("PREMIUM_PRICE_VND", "TRUENEST_FEE_RATE", "TRUENEST_FEE_FLOOR_VND", "TRUENEST_FEE_CAP_VND",
        "TRUENEST_FEE_WINDOW_DAYS", "DEBT_GRACE_DAYS", "TRUENEST_FEE_ON_RENT", "TRUENEST_FEE_SHORT_LEASE_MONTHS",
        "TRUENEST_FEE_ROUND_VND", "TRUENEST_FEE_MAX_SHARE")

_COLUMNS = (("premium_price", "INTEGER"), ("grace_days", "INTEGER"), ("effective_at", "REAL"),
            ("superseded_at", "REAL"), ("applied_at", "REAL"), ("values_json", "TEXT"), ("changes_json", "TEXT"))


def now():
    return float(_core._now())


def migrate(conn):
    """Add the TERMSYNC columns to an existing fee_terms_versions table (db.core.init_db). No-op without the table."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(fee_terms_versions)").fetchall()}
    if not cols:
        return
    for name, ddl in _COLUMNS:
        if name not in cols:
            conn.execute(f"ALTER TABLE fee_terms_versions ADD COLUMN {name} {ddl}")
    conn.commit()


def _ensure_table(conn):
    from . import broker_terms
    conn.execute(broker_terms._FEE_VERSIONS_SCHEMA.strip().rstrip(";"))
    migrate(conn)


# --- the words (vi: the broker message; en: the public pages) ---------------------------------------------------------

def _vnd(value, lang="vi"):
    return f"{int(value):,}".replace(",", "," if lang == "en" else ".") + " ₫"


def _pct(value, lang="vi"):
    text = f"{float(value) * 100:g}"
    return (text if lang == "en" else text.replace(".", ",")) + "%"


def _on_rent(on_rent):
    if on_rent is not None:
        return bool(on_rent)
    from . import deal_source
    return deal_source.fee_basis() == "rent"


def change_text(key, old, new, lang="vi", on_rent=None):
    """One «mục» of the notice: «gói Premium 299.000 ₫ → 149.000 ₫/tháng». The four labels are Khanh's to approve.
    FEERENT 5: `on_rent` (default = the live switch) picks «một tháng tiền nhà» over «hoa hồng» for the rate label."""
    if key == "TRUENEST_FEE_ON_RENT":
        to_rent = bool(new)
        if lang == "en":
            return "fee basis: commission → one month's rent" if to_rent else "fee basis: one month's rent → commission"
        return ("cách tính phí giới thiệu: theo hoa hồng → theo một tháng tiền nhà" if to_rent
                else "cách tính phí giới thiệu: theo một tháng tiền nhà → theo hoa hồng")
    if key == "TRUENEST_FEE_SHORT_LEASE_MONTHS":
        if lang == "en":
            return f"half fee for leases under {int(old)} → {int(new)} months"
        return f"hợp đồng ngắn được nửa phí: dưới {int(old)} → dưới {int(new)} tháng"
    if key == "TRUENEST_FEE_ROUND_VND":
        if lang == "en":
            return f"fee rounded to {_vnd(old, 'en')} → {_vnd(new, 'en')}"
        return f"làm tròn phí tới {_vnd(old)} → {_vnd(new)}"
    if key == "TRUENEST_FEE_MAX_SHARE":
        if lang == "en":
            return f"minimum fee at most {_pct(old, 'en')} → {_pct(new, 'en')} of rent"
        return f"phí tối thiểu không quá {_pct(old)} → {_pct(new)} tiền nhà"
    if lang == "en":
        if key == "PREMIUM_PRICE_VND":
            return f"Premium plan {_vnd(old, 'en')} → {_vnd(new, 'en')}/month"
        if key == "TRUENEST_FEE_RATE":
            return (f"referral fee {_pct(old, 'en')} → {_pct(new, 'en')} of "
                    + ("one month's rent per 12 months of lease" if _on_rent(on_rent) else "commission"))
        if key == "TRUENEST_FEE_FLOOR_VND":
            return f"minimum fee {_vnd(old, 'en')} → {_vnd(new, 'en')}"
        if key == "TRUENEST_FEE_CAP_VND":
            return f"maximum fee {_vnd(old, 'en')} → {_vnd(new, 'en')}"
        if key == "TRUENEST_FEE_WINDOW_DAYS":
            return f"fee period {int(old)} → {int(new)} days"
        return f"fee payment deadline {int(old)} → {int(new)} days"
    if key == "PREMIUM_PRICE_VND":
        return f"gói Premium {_vnd(old)} → {_vnd(new)}/tháng"
    if key == "TRUENEST_FEE_RATE":
        return (f"phí giới thiệu khách {_pct(old)} → {_pct(new)} "
                f"{'một tháng tiền nhà cho mỗi 12 tháng thuê' if _on_rent(on_rent) else 'hoa hồng'}")
    if key == "TRUENEST_FEE_FLOOR_VND":
        return f"phí tối thiểu {_vnd(old)} → {_vnd(new)}"
    if key == "TRUENEST_FEE_CAP_VND":
        return f"phí tối đa {_vnd(old)} → {_vnd(new)}"
    if key == "TRUENEST_FEE_WINDOW_DAYS":
        return f"thời gian tính phí {int(old)} → {int(new)} ngày"
    return f"hạn thanh toán phí {int(old)} → {int(new)} ngày"


def changes_text(changes, lang="vi", on_rent=None):
    """The «{thay đổi}» of the notice: the changed items joined with «; » (fixed order of KEYS). The rate label follows
    the target version's switch: `on_rent`, else the switch change inside `changes`, else the live switch."""
    if on_rent is None and "TRUENEST_FEE_ON_RENT" in (changes or {}):
        on_rent = bool(changes["TRUENEST_FEE_ON_RENT"][1])
    return "; ".join(change_text(k, changes[k][0], changes[k][1], lang, on_rent=on_rent)
                     for k in KEYS if k in (changes or {}))


# --- reading ---------------------------------------------------------------------------------------------------------

def _row(conn, sql, args=()):
    try:
        row = conn.execute(sql, args).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None


def pending(path=None, at=None):
    """The one version waiting for its effective moment (dict with values/changes decoded), or None."""
    at = now() if at is None else float(at)
    with closing(connect(path)) as conn:
        row = _row(conn, "SELECT * FROM fee_terms_versions WHERE superseded_at IS NULL AND effective_at IS NOT NULL "
                         "AND effective_at > ? ORDER BY rowid DESC LIMIT 1", (at,))
    return _decode(row)


def _decode(row):
    if not row:
        return None
    for src, dst in (("values_json", "values"), ("changes_json", "changes")):
        try:
            row[dst] = json.loads(row.get(src) or "{}")
        except (TypeError, ValueError):
            row[dst] = {}
    return row


def preview_effective_at(at=None):
    """When a number saved now would take effect."""
    return (now() if at is None else float(at)) + DELAY_DAYS * 86400


def admin_state(path=None, at=None):
    """For the admin page: the delay, when a save made now takes effect, and the pending version (or None)."""
    from . import vntime
    at = now() if at is None else float(at)
    p = pending(path, at)
    out = {"money_keys": list(KEYS), "delay_days": DELAY_DAYS, "next_effective_at": preview_effective_at(at),
           "next_effective_text": vntime.fmt(preview_effective_at(at), "%d/%m"), "pending": None}
    if p:
        out["pending"] = {"version": p["version"], "effective_at": p["effective_at"],
                          "effective_text": vntime.fmt(p["effective_at"], "%d/%m"),
                          "values": p["values"], "changes": p["changes"], "changes_text": changes_text(p["changes"])}
    return out


# --- writing ---------------------------------------------------------------------------------------------------------

def _effective_values(conn, path):
    from . import settings
    rows = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM settings").fetchall()}
    return {k: settings._resolve(k, settings._spec(k), rows, settings._path(path))[0] for k in KEYS}


def schedule(changes, actor, source="webapp", path=None, at=None):
    """Save one or more of the four numbers as a pending version. `changes` = {key: value} (a value, or None = the
    default). Raises settings.SettingError like settings.set. Returns {"changed", "version", "effective_at", ...}."""
    from . import settings, consent, broker_terms
    for key in changes:
        if key not in KEYS:
            raise settings.SettingError("unknown_key", key)
        settings._check_admin(actor, key)
    clean = {}
    for key, value in changes.items():
        spec = settings._spec(key)
        clean[key] = spec.default if value is None else settings._coerce(spec, key, value)
    at = now() if at is None else float(at)
    p = settings._path(path)
    with closing(connect(p)) as conn:
        settings._ensure_tables(conn)
        _ensure_table(conn)
        try:
            conn.execute("BEGIN IMMEDIATE")
            eff = _effective_values(conn, p)
            pend = _decode(_row(conn, "SELECT * FROM fee_terms_versions WHERE superseded_at IS NULL AND "
                                      "effective_at IS NOT NULL AND effective_at > ? ORDER BY rowid DESC LIMIT 1", (at,)))
            base = dict(pend["values"]) if pend and pend["values"] else dict(eff)
            for k in KEYS:
                base.setdefault(k, eff[k])
            target = {**base, **clean}
            if target == base:
                conn.rollback()
                return {"changed": False, "version": pend["version"] if pend else None, "pending": bool(pend),
                        "old": eff, "values": target}
            if pend:
                conn.execute("UPDATE fee_terms_versions SET superseded_at=? WHERE version=?", (at, pend["version"]))
            for k in clean:
                if clean[k] != base[k]:
                    settings.log_change(conn, k, base[k], clean[k], "db", actor, "termsync-pending", at)
            if target == eff:                       # the admin put every number back: nothing waits any more
                conn.commit()
                return {"changed": True, "cancelled": True, "version": None, "pending": False, "old": eff,
                        "values": target}
            changes_map = {k: [eff[k], target[k]] for k in KEYS if target[k] != eff[k]}
            audit_id = conn.execute("SELECT MAX(id) FROM settings_audit").fetchone()[0]
            version = broker_terms.record_fee_version(conn, target["TRUENEST_FEE_RATE"],
                                                      target["TRUENEST_FEE_WINDOW_DAYS"], at, actor, audit_id)
            effective_at = at + DELAY_DAYS * 86400
            conn.execute("UPDATE fee_terms_versions SET premium_price=?, grace_days=?, effective_at=?, values_json=?, "
                         "changes_json=? WHERE version=?",
                         (int(target["PREMIUM_PRICE_VND"]), int(target["DEBT_GRACE_DAYS"]), effective_at,
                          json.dumps(target), json.dumps(changes_map), version))
            consent.queue_fee_notices(conn, version, at)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    settings._invalidate(p)
    return {"changed": True, "version": version, "effective_at": effective_at, "changes": changes_map,
            "pending": True, "cancelled": False, "old": eff, "values": target}


def apply_due(path=None, at=None):
    """Write a version whose effective moment has passed into the settings table. Idempotent; returns the version
    applied, or None. Cheap when nothing is due (one indexed read)."""
    from . import settings
    at = now() if at is None else float(at)
    p = settings._path(path)
    try:
        with closing(connect(p)) as probe:
            due = _row(probe, "SELECT version FROM fee_terms_versions WHERE superseded_at IS NULL AND applied_at IS NULL "
                              "AND effective_at IS NOT NULL AND effective_at <= ? LIMIT 1", (at,))
    except sqlite3.Error:
        return None
    if not due:
        return None
    try:
        with closing(connect(p)) as conn:
            settings._ensure_tables(conn)
            conn.execute("BEGIN IMMEDIATE")
            row = _decode(_row(conn, "SELECT * FROM fee_terms_versions WHERE superseded_at IS NULL AND applied_at IS NULL "
                                     "AND effective_at IS NOT NULL AND effective_at <= ? ORDER BY rowid DESC LIMIT 1", (at,)))
            if not row:
                conn.rollback()
                return None
            rows = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM settings").fetchall()}
            for key in KEYS:
                if key not in row["values"]:
                    continue
                new = row["values"][key]
                old, old_source = settings._resolve(key, settings._spec(key), rows, p)
                if old == new:
                    continue
                conn.execute("INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?) "
                             "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at, "
                             "updated_by=excluded.updated_by", (key, settings._jdump(new), at, row["actor_id"]))
                settings.log_change(conn, key, old, new, old_source, row["actor_id"], "termsync", at)
            conn.execute("UPDATE fee_terms_versions SET applied_at=? WHERE version=?", (at, row["version"]))
            conn.commit()
    except sqlite3.Error:                       # busy / locked: the next read tries again
        return None
    settings._invalidate(p)
    return row["version"]
