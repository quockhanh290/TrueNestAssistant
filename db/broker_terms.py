"""FEEBLOCK (Khanh 01/12/2026): who may receive NEW TrueNest clients, and the terms a broker agrees to.

One gate function for both rules (spec docs/design/feeblock-spec-2026-12-01.md section 3):
  fee_overdue   : db.deals.overdue_fees(broker)["count"] > 0, the SAME count DEBTGATE uses (no second rule);
                  the grace is db.deals.DEBT_GRACE_DAYS. Premium does not help.
  terms_missing : the broker has not agreed to CURRENT_VERSION of the terms. It stops only the broker's own
                  action (send homes, hold a slot, confirm an invitation), it never hides homes from a renter.

broker_terms_acceptance is append only (triggers refuse UPDATE and DELETE). It is created lazily by accept();
reading a database that has no such table means "not agreed". Any change of the terms text needs a new
CURRENT_VERSION: every broker then agrees again.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing, contextmanager

from .core import _now, connect

# FEETEXT 06/12: raised from "2026-12-01" because the article text changed (Khanh's approved table, article 6:
# every change is a new version). Generated fee versions are "<CURRENT_VERSION>.fN"; rows of an older base no
# longer count, so raising the base starts a fresh series.
CURRENT_VERSION = "2026-12-10"
LEGACY_FEE_VERSION = "2026-12-01"     # base in force before FEEVERSION: broker_consent rows with fee_version NULL
RULE_MARK = "terms_rule"      # ops_counters mark: the moment the terms rule was switched on (see rule_since)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS broker_terms_acceptance (
    broker_id INTEGER NOT NULL,
    terms_version TEXT NOT NULL,
    accepted_at REAL NOT NULL
);
CREATE TRIGGER IF NOT EXISTS broker_terms_acceptance_no_update BEFORE UPDATE ON broker_terms_acceptance
BEGIN SELECT RAISE(ABORT, 'broker_terms_acceptance is append only'); END;
CREATE TRIGGER IF NOT EXISTS broker_terms_acceptance_no_delete BEFORE DELETE ON broker_terms_acceptance
BEGIN SELECT RAISE(ABORT, 'broker_terms_acceptance is append only'); END;
"""

# FEEVERSION (Khanh 06/12, article 6 «Mỗi lần thay đổi là một phiên bản mới»): every real change of
# TRUENEST_FEE_RATE / TRUENEST_FEE_WINDOW_DAYS appends one row here, in the settings transaction, pointing at the
# settings_audit row of that change. The effective fee-terms version is the newest row, else CURRENT_VERSION.
_FEE_VERSIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS fee_terms_versions (
    version TEXT PRIMARY KEY,
    rate REAL NOT NULL,
    window_days INTEGER NOT NULL,
    created_at REAL NOT NULL,
    actor_id INTEGER NOT NULL,
    audit_id INTEGER,
    premium_price INTEGER,
    grace_days INTEGER,
    effective_at REAL,
    superseded_at REAL,
    applied_at REAL,
    values_json TEXT,
    changes_json TEXT
);
"""
FEE_KEYS = ("TRUENEST_FEE_RATE", "TRUENEST_FEE_WINDOW_DAYS")


def record_fee_version(conn, rate, window_days, at, actor, audit_id):
    """Append the next fee-terms version on the caller's (settings) transaction; the caller commits."""
    conn.execute(_FEE_VERSIONS_SCHEMA.strip().rstrip(";"))     # one statement: executescript would commit
    n = conn.execute("SELECT COUNT(*) FROM fee_terms_versions WHERE version LIKE ?",
                     (CURRENT_VERSION + ".f%",)).fetchone()[0] + 1
    version = f"{CURRENT_VERSION}.f{n}"
    conn.execute("INSERT INTO fee_terms_versions (version, rate, window_days, created_at, actor_id, audit_id) "
                 "VALUES (?,?,?,?,?,?)", (version, float(rate), int(window_days), float(at), actor, audit_id))
    return version


def current_version_row(path=None, at=None):
    """The fee_terms_versions row IN FORCE at `at` (default now) as a dict, or None while the numbers never changed.
    TERMSYNC 08/12: a row waits for its effective_at (7 days after the admin saved it) and a superseded row never
    counts; rows without effective_at (made by a direct settings.set) are in force at once."""
    from . import terms_sync
    at = terms_sync.now() if at is None else float(at)
    terms_sync.apply_due(path, at)
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT * FROM fee_terms_versions WHERE version LIKE ? AND superseded_at IS NULL "
                               "AND (effective_at IS NULL OR effective_at <= ?) ORDER BY rowid DESC LIMIT 1",
                               (CURRENT_VERSION + ".f%", at)).fetchone()
        except sqlite3.OperationalError:       # a database from before TERMSYNC (columns not added yet)
            try:
                row = conn.execute("SELECT * FROM fee_terms_versions WHERE version LIKE ? ORDER BY rowid DESC LIMIT 1",
                                   (CURRENT_VERSION + ".f%",)).fetchone()
            except sqlite3.OperationalError:
                return None
    return dict(row) if row else None


def version_effective_at(row):
    """When a version took effect: effective_at, else created_at; the base version (no row) = its own date."""
    if row is None:
        from datetime import datetime, timezone, timedelta
        y, m, d = (int(x) for x in CURRENT_VERSION.split("-")[:3])
        return datetime(y, m, d, tzinfo=timezone(timedelta(hours=7))).timestamp()
    eff = row.get("effective_at") if hasattr(row, "get") else None
    return float(eff if eff is not None else row["created_at"])


def current_version(path=None, at=None):
    row = current_version_row(path, at)
    return row["version"] if row else CURRENT_VERSION


_REFUSAL_TERMS_TEMPLATE = "Để nhận khách TrueNest, <<pn>> xem và đồng ý điều khoản (1 phút)."


def _pronoun(broker_id, path=None):
    from . import brokers
    return brokers.broker_pronoun(broker_id, path=path)


def refusal_text_terms(broker_id=None, path=None):
    """The terms-missing refusal sentence, in the broker's own address (Khanh 05/12)."""
    return _address(_REFUSAL_TERMS_TEMPLATE, _pronoun(broker_id, path) if broker_id is not None else None)

FEETOGGLE_TEXT = {
    "status_off_vi": "Hiện tại TrueNest chưa thu phí giới thiệu khách.",
    "status_off_en": "TrueNest does not charge the referral fee at the moment.",
    "status_on_vi": "Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ {date}.",
    "status_on_en": "TrueNest currently charges the referral fee on deals recorded from {date}.",
    "notice_on_vi": ("Từ hôm nay ({date}), TrueNest bắt đầu thu phí giới thiệu khách: {rate} cho giao dịch với "
                     "khách do TrueNest giới thiệu trong vòng {window} ngày. Phí chỉ tính cho giao dịch {pn} ghi từ bây giờ."),
    "notice_on_en": ("From today ({date}), TrueNest charges the referral fee: {rate} of commission on deals with "
                     "clients TrueNest introduced within {window} days. The fee only applies to deals you record from now on."),
    "notice_on_rent_en": ("From today ({date}), TrueNest charges the referral fee: {rate} of one month's rent per 12 months of lease "
                          "on deals with clients TrueNest introduced within {window} days. The fee only applies to deals "
                          "you record from now on."),
    "notice_button_vi": "Xem điều khoản phí",
    "notice_button_en": "View fee terms",
    "fee_help_vi": ("Bật: giao dịch ghi từ lúc bật với khách TrueNest giới thiệu bị tính phí, và mọi môi giới đã đồng ý "
                    "điều khoản nhận tin báo qua bot. Tắt: giao dịch mới không tính phí; nợ cũ giữ nguyên nhưng không "
                    "nhắc, không chặn; thẻ gói ẩn câu phí."),
    "pilot_help_vi": ("Bật: mọi môi giới dùng như Premium, giao dịch không tính phí, chỉ ghi «phí lẽ ra phải trả» cho "
                      "admin xem. Đang bật thì không thu phí dù công tắc Thu phí đang bật."),
}


def accept(broker_id, version, path=None):
    """Append ONE acceptance row. Raises ValueError for an unknown broker or an empty version (nothing is written)."""
    version = (version or "").strip() if isinstance(version, str) else ""
    if not version:
        raise ValueError("terms version is empty")
    from .brokers import get_broker
    if not get_broker(broker_id, path=path):
        raise ValueError("unknown broker")
    with closing(connect(path)) as conn:
        conn.executescript(_SCHEMA)
        conn.execute("INSERT INTO broker_terms_acceptance (broker_id, terms_version, accepted_at) VALUES (?,?,?)",
                     (broker_id, version, float(_now())))
        conn.commit()


def has_accepted(broker_id, version=None, path=None):
    version = current_version(path) if version is None else version
    with closing(connect(path)) as conn:
        try:
            return bool(conn.execute(
                "SELECT 1 FROM broker_terms_acceptance WHERE broker_id=? AND terms_version=? LIMIT 1",
                (broker_id, version)).fetchone())
        except sqlite3.OperationalError:
            return False


def last_accepted(broker_id, path=None):
    """{"terms_version", "accepted_at"} of the newest acceptance row, or None."""
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT terms_version, accepted_at FROM broker_terms_acceptance WHERE broker_id=?"
                               " ORDER BY rowid DESC LIMIT 1", (broker_id,)).fetchone()
        except sqlite3.OperationalError:
            return None
    return dict(row) if row else None


def fee_overdue(broker_id, now=None, path=None):
    """The overdue-fee summary of DEBTGATE (db.deals.overdue_fees); the only place FEEBLOCK reads debt."""
    from .deal_source import fee_enforced
    from .gate import pilot_mode_status
    # FEEPAUSE 2 (Khanh 06/12/2026): trial mode on = no TrueNest client is held back for a fee, old debts included and
    # also with the fee switch on. The debt stays on the books (DEBTGATE publish gate untouched); off = held again.
    if not fee_enforced(path) or pilot_mode_status(path).get("enabled"):
        return {"count": 0, "total_vnd": 0, "oldest_overdue_days": 0, "deal_ids": []}
    from .deals import overdue_fees
    return overdue_fees(broker_id, now=now, path=path)


def fee_block_since(broker_id, now=None, path=None):
    """The moment the broker's current overdue debt began: the earliest 7-day mark (closed_at + grace + 1 whole days,
    the first second overdue_fees counts it) among the fees overdue now. None when not stopped by a fee."""
    debt = fee_overdue(broker_id, now=now, path=path)
    if not debt["count"]:
        return None
    from .deals import debt_grace_days, unpaid_deals
    ids = set(debt["deal_ids"])
    marks = [float(d["closed_at"]) + (debt_grace_days(path) + 1) * 86400
             for d in unpaid_deals(broker_id, path=path, missing_table_ok=True)
             if d["id"] in ids and d.get("closed_at") is not None]
    return min(marks) if marks else None


def can_receive_truenest_clients(broker_id, now=None, path=None):
    """(True, None) | (False, "fee_overdue") | (False, "terms_missing"). Debt first: the broker fixes it by paying.
    Premium is not read here on purpose: a paid plan does not include TrueNest clients."""
    from .deals import debt_gate_enabled
    if debt_gate_enabled(path) and fee_overdue(broker_id, now=now, path=path)["count"] > 0:
        return False, "fee_overdue"
    if not has_accepted(broker_id, path=path):
        return False, "terms_missing"
    return True, None


def is_fee_blocked(broker_id, now=None, path=None):
    """True when the broker is stopped by an overdue fee (renters must not be sent to him)."""
    return can_receive_truenest_clients(broker_id, now=now, path=path)[1] == "fee_overdue"


def is_fee_blocked_for_request(broker_id, request_id, now=None, path=None):
    """FEEPAUSE 2 (Khanh 06/12/2026): is_fee_blocked for one renter request. A renter who ticked one of the broker's
    homes BEFORE the broker went overdue keeps him (an existing client); only renters new to him are held back."""
    if not is_fee_blocked(broker_id, now=now, path=path):
        return False
    since = fee_block_since(broker_id, now=now, path=path)
    if since is None or not request_id:
        return True
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT 1 FROM renter_shortlist WHERE request_id=? AND broker_id=? AND created_at < ?"
                               " LIMIT 1", (request_id, broker_id, since)).fetchone()
        except sqlite3.OperationalError:
            row = None
    return row is None


def rule_since(now=None, path=None):
    """The epoch second the terms rule was first checked (stored once in ops_counters, like DEALGAP's mark).
    An invitation or lead made before it was sent before the rule existed, so it needs no agreement."""
    from .ops_act import MARK_DAY, signal_mark
    with closing(connect(path)) as conn:          # read first: a caller inside a write transaction must not write
        try:
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day=?", (RULE_MARK, MARK_DAY)).fetchone()
        except sqlite3.OperationalError:
            row = None
    if row:
        return int(row[0])
    return signal_mark(RULE_MARK, now=now, path=path)


def terms_block(broker_id, created_at, now=None, path=None):
    """True when the broker must agree before acting on a TrueNest invitation/lead made at `created_at`.
    False when he agreed already, or when it was made before the rule existed."""
    if has_accepted(broker_id, path=path):
        return False
    # FEEVERSION: an invitation/lead made before the fee terms changed, to a broker who had agreed to an earlier
    # version, is a client already in flight (article 6: «Khách đang dở luồng không bị ảnh hưởng»).
    row = current_version_row(path)
    if row and created_at is not None and float(created_at) < version_effective_at(row)             and last_accepted(broker_id, path=path):
        return False
    since = rule_since(now=now, path=path)
    return created_at is None or float(created_at) >= since


# --- the terms text (one copy for the mini app page, read from settings, never typed in) -------------------------

def numbers(path=None):
    from . import settings
    from .deals import debt_grace_days
    rate = float(settings.get("TRUENEST_FEE_RATE", path=path))
    pct = rate * 100
    pct_text = f"{pct:g}".replace(".", ",") + "%"
    price = int(settings.get("PREMIUM_PRICE_VND", path=path))
    out = {"rate_text": pct_text, "window_days": int(settings.get("TRUENEST_FEE_WINDOW_DAYS", path=path)),
           "grace_days": debt_grace_days(path), "premium_price_vnd": price,
           "premium_text": f"{price:,}".replace(",", ".") + " ₫",
           "source_daily_cap": _source_cap(path), "pilot": bool(settings.get("PILOT_MODE", path=path))}
    out.update(_rent_numbers(
        settings.get("TRUENEST_FEE_ON_RENT", path=path), settings.get("TRUENEST_FEE_FLOOR_VND", path=path),
        settings.get("TRUENEST_FEE_CAP_VND", path=path), settings.get("TRUENEST_FEE_MAX_SHARE", path=path),
        settings.get("TRUENEST_FEE_SHORT_LEASE_MONTHS", path=path)))
    return out


# PILOTFREE (Khanh duyệt nguyên văn 11/12, phương án A): chỉ hiện khi PILOT_MODE bật; chèn lúc vẽ trang nên tệp
# Điều khoản, mã băm VERSIONS.json và TOS_VERSION không đổi, môi giới không phải đồng ý lại.
# The approved wording lives in docs/legal/current/pilot_free.json (one copy; the public Terms one says «anh/chị»).
def _pilot_free_texts():
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parent.parent / "docs" / "legal" / "current" / "pilot_free.json"
    return json.loads(p.read_text(encoding="utf-8"))


_PF = _pilot_free_texts()
PILOT_FREE_VI, PILOT_FREE_DOC_VI, PILOT_FREE_EN = _PF["app_vi"], _PF["doc_vi"], _PF["en"]


def pilot_on(n=None, path=None):
    if n is not None and "pilot" in n:
        return bool(n["pilot"])
    from . import settings
    return bool(settings.get("PILOT_MODE", path=path))


def _vnd_text(value):
    return f"{int(value):,}".replace(",", ".") + " ₫"


def _en_vnd(text):
    """TERMS1212 mục 4 (Khanh 12/12): English terms write money like the Premium price, «1,000,000 ₫» (thousands
    comma), never the Vietnamese «1.000.000 ₫» an English reader takes for 1.000."""
    return text.replace(".", ",")


def _rent_numbers(on_rent, floor, cap, max_share, short_months):
    """FEERENT 5: the numbers the «một tháng tiền nhà» sentences need (admin page values, one copy)."""
    return {"on_rent": bool(on_rent), "floor_text": _vnd_text(floor), "cap_text": _vnd_text(cap),
            "max_share_text": f"{float(max_share) * 100:g}".replace(".", ",") + "%", "short_months": int(short_months)}


def _source_cap(path=None):
    """TERMS8: the daily cap of «notified first» requests (Điều 8.5) = SHARE_START_DAILY_CAP, live like the other limits."""
    from . import settings
    return int(settings.get("SHARE_START_DAILY_CAP", path=path))


def numbers_for_values(values, path=None):
    """TERMSYNC early agreement: the numbers of a waiting version (its four values) in the shape numbers() returns."""
    price = int(values["PREMIUM_PRICE_VND"])
    return {"rate_text": f"{float(values['TRUENEST_FEE_RATE']) * 100:g}".replace(".", ",") + "%",
            "window_days": int(values["TRUENEST_FEE_WINDOW_DAYS"]), "grace_days": int(values["DEBT_GRACE_DAYS"]),
            "premium_price_vnd": price, "premium_text": f"{price:,}".replace(",", ".") + " ₫",
            "source_daily_cap": _source_cap(path), **_rent_from_values(values, path)}


def _rent_from_values(values, path=None):
    """A waiting version carries its own switch and numbers (values_json); a missing key falls back to the live one."""
    from . import settings
    def pick(key):
        return values[key] if values.get(key) is not None else settings.get(key, path=path)
    return _rent_numbers(pick("TRUENEST_FEE_ON_RENT"), pick("TRUENEST_FEE_FLOOR_VND"), pick("TRUENEST_FEE_CAP_VND"),
                         pick("TRUENEST_FEE_MAX_SHARE"), pick("TRUENEST_FEE_SHORT_LEASE_MONTHS"))


def numbers_for_version(version, path=None):
    """FEENOTICE 07/12: the numbers of one fee-terms VERSION, read from its fee_terms_versions row (written on the
    settings transaction), never through the per-process settings cache (which can still hold the old rate for
    CACHE_SECONDS after another process changed it). No row (the code's base version): settings read after dropping
    the cache entry."""
    from . import settings
    from .deals import debt_grace_days
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT rate, window_days, values_json FROM fee_terms_versions WHERE version=?",
                               (version,)).fetchone()
        except sqlite3.OperationalError:
            row = None
    if row is None:
        settings._invalidate(path)
        return numbers(path)
    pct_text = f"{float(row[0]) * 100:g}".replace(".", ",") + "%"
    try:
        values = json.loads(row[2]) if row[2] else {}
    except (TypeError, ValueError):
        values = {}
    return {"rate_text": pct_text, "window_days": int(row[1]), "grace_days": debt_grace_days(path),
            "source_daily_cap": _source_cap(path), **_rent_from_values(values, path)}


def version_info(version, path=None):
    """TERMSYNC: {"effective_at", "changes", "numbers"} of one fee-terms version for the broker notice. A version made
    by a direct settings.set has no old -> new pairs: `changes` is then {} and the notice lists the new numbers."""
    from . import terms_sync
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT * FROM fee_terms_versions WHERE version=?", (version,)).fetchone()
        except sqlite3.OperationalError:
            row = None
    row = terms_sync._decode(dict(row)) if row else None
    return {"effective_at": version_effective_at(row), "changes": (row or {}).get("changes") or {},
            "numbers": numbers_for_version(version, path=path)}


def plan_note_vi(path=None):
    """The sentence every plan card carries (Khanh 01/12): Premium does not waive the referral fee."""
    from .deal_source import fee_charging_now
    n = numbers(path)
    note = "Gói Premium không miễn phí giới thiệu khách; phí tại điều này áp dụng cho cả gói Premium."
    if fee_charging_now(path):
        basis = "một tháng tiền nhà cho mỗi 12 tháng thuê" if n["on_rent"] else "hoa hồng"
        note += f" Phí khách TrueNest ({n['rate_text']} {basis}) áp dụng cho mọi gói."
    return note


def fee_on_text(broker_id, at, path=None):
    """Approved C3 Telegram notice for one off-to-on transition."""
    from .brokers import broker_pronoun
    from .vntime import fmt
    n = numbers(path)
    return FEETOGGLE_TEXT["notice_on_vi"].format(
        date=fmt(at), rate=n["rate_text"] + (" một tháng tiền nhà cho mỗi 12 tháng thuê" if n["on_rent"] else " hoa hồng"),
        window=n["window_days"],
        pn=broker_pronoun(broker_id, path=path))


def _address(text, pronoun=None):
    """Swap the <<pn>> / <<Pn>> markers for the broker's chosen word (Khanh 05/12: the terms follow the pronoun column);
    no pronoun = the shared template address, which keeps the public legal documents byte for byte as approved."""
    from .brokers import TEMPLATE_ADDRESS   # the one place that holds the template address
    word = pronoun or TEMPLATE_ADDRESS
    return text.replace("<<Pn>>", word[:1].upper() + word[1:]).replace("<<pn>>", word)


def articles(path=None, lang="vi", pronoun=None, nums=None):
    """The eight articles, word for word (Khanh 01/12; the address is the broker's own word when `pronoun` is given, else the template "anh/chị"): [{"n", "title", "clauses": [{"n": "1.1", "text"}]}]."""
    n = nums or numbers(path)
    rate, win, grace = n["rate_text"], n["window_days"], n["grace_days"]
    cap = n["source_daily_cap"] if n.get("source_daily_cap") is not None else _source_cap(path)
    raw = [
        ("Định nghĩa", [
            "«Khách TrueNest» là khách giao dịch với <<pn>> thông qua hệ thống TrueNest, tức khách do TrueNest giới "
            "thiệu. Khách <<pn>> tự đưa vào hệ thống không phải khách TrueNest. "
            "Khách tạo yêu cầu trong bot của TrueNest, kể cả qua trang giới thiệu căn của <<pn>>, trở thành khách "
            "của TrueNest; phí chỉ phát sinh theo điều 8.7.",
            "«Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách cho <<pn>>. "
            "Xem thêm điều 8.7.",
            "«Giao dịch» là hợp đồng thuê mà <<pn>> chốt với khách TrueNest, cho bất kỳ căn nào."]),
        ("Phí và cách tính", [
            f"Mỗi giao dịch với khách TrueNest chốt trong vòng {win} ngày kể từ Ngày giới thiệu: <<pn>> trả TrueNest " +
            ((f"phí bằng {rate} một tháng tiền nhà niêm yết của căn trên TrueNest, nhân số tháng thuê chia 12. Hợp "
             "đồng không ghi số tháng tính 12 tháng; ví dụ hợp đồng 6 tháng trả nửa mức đó, hợp đồng 24 tháng trả gấp "
             "đôi. Gia hạn hợp đồng với khách đó tính phí như một giao dịch mới, theo số tháng gia hạn, kể cả khi gia hạn "
             f"sau {win} ngày kể từ Ngày giới thiệu. Nếu căn không có giá niêm yết trên TrueNest, tiền nhà tính "
             "phí là số tiền nhà <<pn>> khai khi ghi giao dịch. Phí được làm tròn xuống tới bội số "
             "100.000 ₫.") if n.get("on_rent") else
             f"phí bằng {rate} hoa hồng <<pn>> nhận được."),
            f"Giao dịch chốt sau {win} ngày thì không tính phí" + (", trừ gia hạn nói ở điều 2.1." if n.get("on_rent") else "."),
            "Khách <<pn>> tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho <<pn>> không bị tính phí.",
            "Phí áp dụng cho mọi gói, gồm Miễn phí và Premium. Gói Premium không miễn phí giới thiệu khách; phí tại điều này áp dụng cho cả gói Premium."]
         + ([PILOT_FREE_VI] if pilot_on(n, path) else [])),
        ("Ghi giao dịch trung thực", [
            "<<Pn>> ghi giao dịch trong app ngay khi chốt, đúng khách, đúng căn, đúng các con số dùng tính phí.",
            "Không ghi, hoặc ghi sai để giảm phí, là vi phạm điều khoản này."]),
        ("Thời hạn và cách thanh toán", [
            f"<<Pn>> trả phí trong {grace} ngày kể từ ngày chốt giao dịch.",
            "<<Pn>> chuyển khoản tới tài khoản TrueNest ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán».",
            "Khoản phí được tính là đã trả khi TrueNest xác nhận bill."]),
        ("Khi quá hạn", [
            f"Quá {grace} ngày chưa trả: <<pn>> tạm ngừng nhận khách TrueNest mới.",
            "Khách đã được gửi lời mời xem hoặc đã chốt lịch với <<pn>> vẫn giữ nguyên.",
            "Trả xong và được xác nhận bill: <<pn>> nhận khách TrueNest lại ngay."]),
        ("Thay đổi điều khoản", [
            "TrueNest có thể thay đổi điều khoản này. Mỗi lần thay đổi là một phiên bản mới.",
            "<<Pn>> cần đồng ý phiên bản mới thì mới tiếp tục nhận khách TrueNest mới. "
            "Khách đang dở luồng không bị ảnh hưởng."]),
        ("Hiệu lực", [
            "Điều khoản có hiệu lực từ lúc <<pn>> bấm «Tôi đồng ý», và áp dụng cho khách TrueNest giới thiệu từ "
            "thời điểm đó.",
            "<<Pn>> xem lại điều khoản bất cứ lúc nào trong Cài đặt."]),
        ("Yêu cầu của khách tạo từ trang giới thiệu căn", [
            "Trang giới thiệu căn <<pn>> gửi có thể kèm hàng «Xem danh mục cho thuê của môi giới này» và nút "
            "«Tạo yêu cầu thuê nhà». Nút này mở bot khách của TrueNest.",
            "Khi khách bấm tạo yêu cầu thuê nhà trong bot, kể cả khi vào bot từ trang giới thiệu căn của <<pn>>, "
            "khách đó trở thành khách của TrueNest, không phải khách của cá nhân <<pn>>.",
            "Nếu khách vào bot qua trang giới thiệu căn của <<pn>> còn hạn, TrueNest ghi <<pn>> là «môi giới nguồn» "
            "của yêu cầu ngay lúc khách tạo yêu cầu, và báo yêu cầu cho <<pn>> đầu tiên trong hệ thống, trước cả "
            "môi giới Premium.",
            "Báo trước chỉ là thứ tự báo, không phải độc quyền và không làm khách thành khách của <<pn>>. Các vòng "
            "sau TrueNest vẫn gửi yêu cầu cho môi giới khác có căn hợp, như với mọi khách.",
            f"Mỗi môi giới được báo trước tối đa {cap} yêu cầu mới mỗi ngày. Quá số này, khách vẫn tạo được yêu cầu "
            "nhưng <<pn>> không được báo trước.",
            "Phí giới thiệu khách (điều 2) tính trên giao dịch của môi giới chốt giao dịch đó, kể cả khi người chốt "
            "là môi giới nguồn. Nếu môi giới khác chốt khách có nguồn là <<pn>>, <<pn>> không nhận khoản nào và không "
            "phải trả khoản nào cho giao dịch đó. Ngược lại, môi giới khác cũng không nhận gì từ giao dịch <<pn>> chốt.",
            f"Phí chỉ tính khi TrueNest đã chuyển liên hệ của khách cho <<pn>> và <<pn>> chốt giao dịch với chính "
            f"khách đó trong {win} ngày kể từ lần đầu TrueNest chuyển liên hệ của khách này cho <<pn>>. Được báo "
            "trước là môi giới nguồn không phải là chuyển liên hệ và không làm phát sinh phí. TrueNest không xét "
            "khách đó đã quen với <<pn>> từ trước hay chưa.",
            "TrueNest không chia, không chuyển và không giữ hộ hoa hồng giữa các môi giới. Nếu các môi giới tự thoả "
            "thuận chia hoa hồng, đó là việc riêng của họ và không liên quan TrueNest.",
            "Khách tự chọn môi giới để xin xem căn và để giao dịch. Khách xin xem căn của môi giới nào thì yêu cầu "
            "xem đó tới môi giới ấy, không phụ thuộc môi giới nguồn.",
            "Khách đặt lịch xem ngay trên trang giới thiệu căn của <<pn>> thì chỉ <<pn>> nhận lịch đó, theo quy tắc số điện thoại ở mục «Người thuê nhà» của điều khoản sử dụng.",
            "TrueNest không phân xử tranh chấp hoa hồng hay khách giữa các môi giới, ngoài các quy tắc trong điều "
            "này. Dữ liệu nguồn và lịch sử gửi khách TrueNest ghi lại là bản ghi của hệ thống, không phải bằng "
            "chứng về thoả thuận giữa các môi giới.",
            "Quyền được báo trước chỉ áp dụng khi <<pn>> đang được nhận khách TrueNest theo điều 5 (không quá hạn "
            "phí) và đã đồng ý phiên bản điều khoản hiện hành."]),
    ]
    if lang == "en":
        raw = [
            ("Definitions", [
                'A "TrueNest client" is a client who deals with you through the TrueNest system, that is, a client '
                'TrueNest introduces. Clients you add to the system yourself are not TrueNest '
                'clients. A client who creates a request in the TrueNest bot, including through your listing page, '
                'becomes a TrueNest client; the fee arises only under article 8.7.',
                "The \"introduction date\" is the first date TrueNest passes the client's contact to you. "
                "See also article 8.7.",
                'A "transaction" is a rental agreement you close with a TrueNest client for any listing.']),
            ("Fee and calculation", [
                f"For each transaction closed with a TrueNest client within {win} days of the introduction date, " +
                (f"you pay TrueNest a referral fee equal to {rate} of one month's rent as listed on TrueNest, multiplied "
                 "by the lease months and divided by 12. A lease with no months recorded counts as 12 months; for "
                 "example, a 6-month lease pays half that amount and a 24-month lease pays twice. A renewal of the "
                 f"lease with that client is charged like a new transaction, on the renewal months, even when it happens "
                 f"more than {win} days after the introduction date. If a listing has no price listed on TrueNest, the rent used to calculate the fee is the rent you "
                 "enter when you record the transaction. The fee is rounded down to a multiple "
                 "of 100,000 ₫." if n.get("on_rent") else
                 f"you pay TrueNest a fee equal to {rate} of the commission you receive."),
                f"A transaction closed after {win} days is not charged" + (", except a renewal under article 2.1." if n.get("on_rent") else "."),
                "Clients you add to the system yourself, whose contact TrueNest has not passed to you, carry no fee.",
                "The fee applies to every plan, including Free and Premium. Premium does not waive the referral fee; the fee in this article applies to Premium too."]
             + ([PILOT_FREE_EN] if pilot_on(n, path) else [])),
            ("Accurate transaction records", [
                "Record a transaction in the app as soon as it closes, with the correct client, listing and figures used to calculate the fee.",
                "Failing to record it, or recording it incorrectly to reduce the fee, breaches these terms."]),
            ("Payment deadline and method", [
                f"Pay the fee within {grace} days after the transaction closes.",
                "Transfer the fee to the TrueNest account shown in the app, then upload the receipt under "
                '"Fees to pay".', "The fee is paid when TrueNest confirms the receipt."]),
            ("Overdue fees", [
                f"If the fee remains unpaid after {grace} days, you temporarily stop receiving new TrueNest clients.",
                "Clients already invited to a viewing or with a confirmed viewing are unaffected.",
                "Once you have paid and TrueNest confirms the receipt, you receive TrueNest clients again right away."]),
            ("Changes to these terms", [
                "TrueNest may change these terms. Each change creates a new version.",
                "You must accept the new version to keep receiving new TrueNest clients. Clients already in progress are not affected."]),
            ("Effect", [
                'These terms take effect when you tap "I agree" and apply to clients TrueNest introduces from that time on.',
                "You can review these terms at any time in Settings."]),
            ("Requests created from a listing page", [
                'The listing page you send may include a row "See this agent\'s rentals" and a button "Create a rental '
                'request". The button opens the TrueNest client bot.',
                "When a client creates a rental request in the bot, including when they enter from your listing page, "
                "that client becomes a TrueNest client, not your own client.",
                'If the client enters the bot through your listing page while its link is valid, TrueNest records you as '
                'the "source agent" of the request at the moment the client creates it, and notifies you of the '
                "request first in the system, ahead of Premium agents.",
                "Being notified first is only an order of notice. It is not exclusive and does not make the client "
                "yours. In later rounds TrueNest still sends the request to other agents who have a matching listing, as "
                "with every client.",
                f"Each agent is notified first for at most {cap} new requests a day. Beyond that, the client can "
                "still create a request but you are not notified first.",
                "The referral fee (article 2) is charged on the transaction of the agent who closes it, including when that agent is "
                "the source agent. If another agent closes a transaction with a client whose source is you, you receive nothing and owe "
                "nothing for that transaction. Likewise, no other agent receives anything from a transaction you close.",
                f"The fee applies only when TrueNest has passed the client's contact to you and you close a transaction with "
                f"that same client within {win} days of the first time TrueNest passed that client's contact to you. "
                "Being notified first as source agent is not a contact transfer and creates no fee. TrueNest does not "
                "check whether you already knew the client before.",
                "TrueNest does not split, pass on or hold commission between agents. If agents agree to share "
                "commission, that is their own arrangement and does not involve TrueNest.",
                "The client chooses which agent to ask for viewings and to deal with. A viewing request for an agent's "
                "listing goes to that agent, whatever the source agent is.",
                "A client who books a viewing directly on your listing page books only with you, under the phone number rules in section “Renters” of the Terms of Use.",
                "TrueNest does not arbitrate commission or client disputes between agents, beyond the rules in this "
                "article. The source and sending history TrueNest records are the system's record, not proof of any "
                "agreement between agents.",
                "The right to be notified first applies only while you can receive TrueNest clients under article 5 "
                "(no overdue fee) and have accepted the current terms version."]),
        ]
    return [{"n": i, "title": title, "clauses": [{"n": f"{i}.{j}", "text": _address(text, pronoun)} for j, text in enumerate(clauses, 1)]}
            for i, (title, clauses) in enumerate(raw, 1)]


def terms_payload(broker_id, path=None):
    """GET /api/terms: the page data. No rule here beyond the numbers: the page only draws it."""
    from .deal_source import fee_charging_now, fee_started_at
    last = last_accepted(broker_id, path=path)
    from . import terms_sync
    at = terms_sync.now()
    row = current_version_row(path, at)
    pend = terms_sync.pending(path, at)
    return {"version": current_version(path, at), "accepted": has_accepted(broker_id, path=path),
            "last_version": (last or {}).get("terms_version"), "accepted_at": (last or {}).get("accepted_at"),
            "numbers": numbers(path), "articles": articles(path, pronoun=_pronoun(broker_id, path)),
            "effective_at": version_effective_at(row),     # TERMSYNC: «Áp dụng từ ngày dd/mm/yyyy»
            "pending": ({"version": pend["version"], "effective_at": pend["effective_at"],
                         "changes_vi": terms_sync.changes_text(pend["changes"], on_rent=bool(pend["values"].get("TRUENEST_FEE_ON_RENT"))),
                         "changes_en": terms_sync.changes_text(pend["changes"], "en", on_rent=bool(pend["values"].get("TRUENEST_FEE_ON_RENT"))),
                         "accepted": has_accepted(broker_id, pend["version"], path=path),
                         "numbers": numbers_for_values(pend["values"], path)} if pend else None),
            "fee_status": {"charging": fee_charging_now(path), "since": fee_started_at(path)},
            "fee_overdue": fee_overdue(broker_id, path=path)["count"] > 0}


# --- FEEBLOCK Q7 sentences 1 and 2 (the debt ones; the third is REFUSAL_TEXT_TERMS) ---

def _vnd(amount):
    return f"{int(amount):,}".replace(",", ".") + " ₫"


def lead_limited_text(broker_id, path=None):
    """Q7 sentence 1: the shortened lead of a broker stopped by an overdue fee (its button opens /v3/pay)."""
    from .brokers import broker_pronoun
    pn = broker_pronoun(broker_id, path=path)
    debt = fee_overdue(broker_id, path=path)
    return (f"Có khách TrueNest mới phù hợp với căn của {pn}, nhưng em chưa gửi được chi tiết: khoản phí "
            f"{_vnd(debt['total_vnd'])} đã quá hạn {debt['oldest_overdue_days']} ngày. "
            f"Thanh toán xong là {pn} nhận khách lại ngay.")


def first_block_text(broker_id, path=None):
    """Q7 sentence 2: said once per debt period when the broker is first stopped. FEEPAUSE (Khanh 06/12/2026) approved
    the wording word for word with "bạn"; the address follows the broker's chosen pronoun like every bot sentence
    ("bạn" when none is chosen, so the default reads exactly as approved)."""
    from .brokers import broker_pronoun
    pn = broker_pronoun(broker_id, path=path)
    return (f"{pn[:1].upper() + pn[1:]} đang có khoản phí giới thiệu khách chưa thanh toán. "
            f"TrueNest tạm ngừng chuyển khách mới cho {pn} tới khi thanh toán xong. "
            f"Tin đăng và khách hiện có vẫn dùng bình thường.")


FIRST_BLOCK_RETRY_SECONDS = 3600   # a failed sentence-2 send is retried at most once an hour
FIRST_BLOCK_SCAN_SECONDS = 60      # the scan itself runs at most once a minute (send_tick keeps the timer)


@contextmanager
def _state_conn(path):
    """Yields one connection with the state table ready; always closed, also when the body raises."""
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS feeblock_debt_state (broker_id INTEGER PRIMARY KEY, "
                     "active INTEGER NOT NULL, notified_at REAL, attempt_at REAL)")
        if "attempt_at" not in {r[1] for r in conn.execute("PRAGMA table_info(feeblock_debt_state)")}:
            conn.execute("ALTER TABLE feeblock_debt_state ADD COLUMN attempt_at REAL")
        yield conn


def first_block_due(path=None, now=None):
    """Brokers who must hear Q7 sentence 2 now. A debt period starts when a broker goes from 0 overdue fees to 1 or
    more and ends when he is back to 0; paying the oldest fee while another is still overdue does NOT start a new one.
    Scans every broker with an old unpaid deal (and every broker inside a period), so it needs no lead to trigger it.
    A broker whose last send failed is due again only after FIRST_BLOCK_RETRY_SECONDS. One state connection per pass.
    Not for use inside a write transaction."""
    from .deals import debt_gate_enabled, debt_grace_days
    now = _now() if now is None else now
    due = []
    if not debt_gate_enabled(path):
        return due
    with _state_conn(path) as conn:
        try:
            owing = {r[0] for r in conn.execute(
                "SELECT DISTINCT broker_id FROM deals WHERE paid = 0 AND commission_vnd > 0 "
                "AND closed_at IS NOT NULL AND closed_at <= ?", (now - (debt_grace_days(path) + 1) * 86400,))}
        except sqlite3.OperationalError:
            owing = set()
        inside = {r[0] for r in conn.execute("SELECT broker_id FROM feeblock_debt_state WHERE active = 1")}
        from . import outbox_block
        for broker_id in sorted(owing | inside):
            if outbox_block.is_not_started(broker_id, path):
                continue
            count = fee_overdue(broker_id, now=now, path=path)["count"]
            row = conn.execute("SELECT active, notified_at, attempt_at FROM feeblock_debt_state WHERE broker_id=?",
                               (broker_id,)).fetchone()
            if not count:
                if row and row[0]:
                    conn.execute("UPDATE feeblock_debt_state SET active=0 WHERE broker_id=?", (broker_id,))
            elif not row:
                conn.execute("INSERT INTO feeblock_debt_state (broker_id, active, notified_at, attempt_at) "
                             "VALUES (?, 1, NULL, NULL)", (broker_id,))
                due.append(broker_id)
            elif not row[0]:
                conn.execute("UPDATE feeblock_debt_state SET active=1, notified_at=NULL, attempt_at=NULL "
                             "WHERE broker_id=?", (broker_id,))
                due.append(broker_id)
            elif row[1] is None and (row[2] is None or now - row[2] >= FIRST_BLOCK_RETRY_SECONDS):
                due.append(broker_id)
        conn.commit()
    return due


def mark_first_block_sent(broker_id, now=None, path=None):
    with _state_conn(path) as conn:
        now = _now() if now is None else now
        conn.execute("UPDATE feeblock_debt_state SET notified_at=?, attempt_at=? WHERE broker_id=?",
                     (now, now, broker_id))
        conn.commit()


def mark_first_block_failed(broker_id, forbidden, now=None, path=None, error=None):
    """Record a failed sentence-2 send. Forbidden (the broker blocked the bot, nobody can reach him): the notice counts
    as handled for this debt period. Any other error is transient: retried after FIRST_BLOCK_RETRY_SECONDS."""
    now = _now() if now is None else now
    from . import outbox_block
    not_started = error is not None and outbox_block.is_not_started_error(error)
    if not_started:
        outbox_block.mark_not_started(broker_id, str(error), path)
    with _state_conn(path) as conn:
        if forbidden and not not_started:
            conn.execute("UPDATE feeblock_debt_state SET notified_at=?, attempt_at=? WHERE broker_id=?",
                         (now, now, broker_id))
        else:
            conn.execute("UPDATE feeblock_debt_state SET attempt_at=? WHERE broker_id=?", (now, broker_id))
        conn.commit()
