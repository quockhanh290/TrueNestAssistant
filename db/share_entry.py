"""SHAREENTRY (Khanh 09/12/2026): the way from a public /s/<token> page into the renter bot.

The /s/ page carries a «Continue on Telegram» card whose first button opens the renter bot with ``/start s_<token>``.
The payload is only the share token: it never holds a broker id or a listing id, and a bad or expired token is
treated exactly like a bare /start (no pass, no source).

What a valid ``s_<token>`` does (core.renter_gate calls grant()):
1. the token must be a live /s/ page (not cancelled, not past its 30 days) of a broker who is not shut out by the
   test-group gate (share.page_closed_by_group_gate);
2. it gives the renter the RENTERGATE «broker link» pass (renter_gate_pass, source 's');
3. per broker and per rolling 24 h only SHARE_START_DAILY_CAP NEW renters (a renter not yet seen with this broker) are
   written down as «came from broker A». TERMS8 (Điều 8.5, Khanh 09/12): the renter beyond the cap STILL gets the
   pass (enters the bot and can create a request); only the source is not written, so A is not notified first;
4. the renter is remembered as «came from the /s/ page of broker A» (renter_share_entries). A request that renter
   creates within SOURCE_TTL_DAYS carries source_broker_id = A (db.renter.create_request). The latest broker wins.

What the source does (db.renter_scan, db.send_queue): in the FIRST lead round only, A is sent the lead before every
other broker, Premium included, and is not held behind Premium. It is not exclusive (everyone else is still invited,
later rounds and the fee are unchanged), and A still has to have a home that fits (a lead goes only to brokers with a
matching listing).

TERMS8 (Điều 8.12): the right to be notified first only holds while the source broker can receive TrueNest clients
(no overdue fee, current terms version accepted). request_source() and the lead text read it live; a broker who lost
it is treated as no source, so the request goes through the normal rounds like any other.
"""
import re
import time
from contextlib import closing

from .core import connect

PREFIX = "s_"
_ARG = re.compile(r"^s_([A-Za-z0-9_-]{6,40})$")
SOURCE_TTL_DAYS = 3            # a request made later than this after the last /s/ entry has no source (assumption)
CAP_WINDOW_SECONDS = 24 * 3600

# CHO DUYET NGUYEN VAN (Khanh 09/12): the line a source broker reads at the top of the lead. One place to change it.
# {pn} = the broker's own address word from his pronoun setting (anh / chị / bạn).
SOURCE_NOTE = {
    "vi": ("Đây là yêu cầu của khách TrueNest. {pn} được báo trước vì khách đến từ link {pn} gửi: khách đã xem các căn "
           "{pn} gửi nhưng muốn thêm lựa chọn nên tạo yêu cầu mới. Yêu cầu này đến {pn} đầu tiên trong toàn hệ thống "
           "để {pn} gửi thêm căn."),
    "en": ("This is a TrueNest renter request. You are told first because the renter came from the link you sent: they "
           "have seen the homes you sent but want more options, so they made a new request. It reaches you first in "
           "the whole system so you can send more homes."),
}


def source_note(pronoun, lang="vi"):
    template = SOURCE_NOTE.get(lang) or SOURCE_NOTE["vi"]
    return template.format(pn=pronoun)


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS renter_share_entries ("
                 " renter_telegram_id INTEGER NOT NULL, broker_id INTEGER NOT NULL, token TEXT NOT NULL,"
                 " first_at REAL NOT NULL, last_at REAL NOT NULL, PRIMARY KEY (renter_telegram_id, broker_id))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_share_entries_broker ON renter_share_entries(broker_id, first_at)")


def token_of(start_arg):
    """The share token inside a /start argument 's_<token>', else None."""
    match = _ARG.match(str(start_arg or "").strip())
    return match.group(1) if match else None


def live_page(start_arg, path=None):
    """The live share page the argument names, or None (unknown, cancelled, expired, or its broker is shut out)."""
    token = token_of(start_arg)
    if not token:
        return None
    from . import share
    page = share.get_share_page(token, path=path, bump_view=False)
    if not page or share.page_closed_by_group_gate(page, path):
        return None
    return page


def daily_cap(path=None):
    from . import settings
    try:
        return max(0, int(settings.get("SHARE_START_DAILY_CAP", path)))
    except (TypeError, ValueError):
        return 20


def grant(renter_id, start_arg, now=None, path=None):
    """True when this renter may come in through the /s/ page named by `start_arg`. The source is written only while the
    broker is under his daily cap (Điều 8.5): over it the pass is still given, with no source."""
    page = live_page(start_arg, path)
    if page is None:
        return False
    now = time.time() if now is None else float(now)
    broker_id = page["broker_id"]
    with closing(connect(path)) as conn:
        _ensure(conn)
        conn.execute("BEGIN IMMEDIATE")
        known = conn.execute("SELECT 1 FROM renter_share_entries WHERE renter_telegram_id=? AND broker_id=?",
                             (renter_id, broker_id)).fetchone()
        if not known:
            today = conn.execute("SELECT COUNT(*) FROM renter_share_entries WHERE broker_id=? AND first_at>=?",
                                 (broker_id, now - CAP_WINDOW_SECONDS)).fetchone()[0]
            if today >= daily_cap(path):
                conn.rollback()
                return True        # TERMS8 8.5: still in the bot, but this broker is not the source (no entry row)
            conn.execute("INSERT INTO renter_share_entries(renter_telegram_id, broker_id, token, first_at, last_at)"
                         " VALUES (?,?,?,?,?)", (renter_id, broker_id, page["token"], now, now))
        else:
            conn.execute("UPDATE renter_share_entries SET token=?, last_at=? WHERE renter_telegram_id=? AND broker_id=?",
                         (page["token"], now, renter_id, broker_id))
        conn.commit()
    return True


def source_for(renter_id, now=None, path=None, conn=None):
    """The broker whose /s/ page this renter last came in from within SOURCE_TTL_DAYS, else None.
    `conn`: read inside the caller's own transaction (create_request holds the write lock)."""
    now = time.time() if now is None else float(now)
    sql = ("SELECT broker_id FROM renter_share_entries WHERE renter_telegram_id=? AND last_at>=?"
           " ORDER BY last_at DESC LIMIT 1")
    args = (renter_id, now - SOURCE_TTL_DAYS * 86400)
    try:
        if conn is not None:
            row = conn.execute(sql, args).fetchone()
        else:
            with closing(connect(path)) as own:
                row = own.execute(sql, args).fetchone()
    except Exception:       # table not made yet: nobody came in through /s/
        return None
    return row[0] if row else None


def source_eligible(broker_id, path=None):
    """TERMS8 Điều 8.12: may this broker be notified first? Only while he can receive TrueNest clients (no overdue fee)
    and has accepted the current terms version. Read live, so paying or agreeing again gives the right back."""
    try:
        from . import broker_terms
        return bool(broker_terms.can_receive_truenest_clients(broker_id, path=path)[0])
    except Exception:
        return False


def request_source(match_request_id, path=None):
    """source_broker_id of the renter request behind a virtual-owner match request, else None (also None when that
    broker is no longer eligible to be notified first, Điều 8.12)."""
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT r.source_broker_id FROM match_requests m JOIN renter_requests r"
                " ON m.client_id = 'renter-client:' || r.id WHERE m.id=?", (match_request_id,)).fetchone()
    except Exception:
        return None
    if not row or not row[0]:
        return None
    return row[0] if source_eligible(row[0], path) else None
