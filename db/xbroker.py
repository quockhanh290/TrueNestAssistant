"""XBROKER2 round 1: one function posts a cross-broker request (bot = web).

``post_xbroker_request`` is the only writer of a new XBROKER2 request. The bot
button (client:xpost:<id>) and the mini-app route (POST /api/clients/<id>/xbroker)
both call it and return its dict unchanged, so the refusal codes are shared.

Rules (owner decisions 17/11, docs in handoff xbroker2-spec.md):
- no Telegram group: the request is sent as a bot DM to every broker whose
  inventory matches (``lead_recipients``), queued on the outbox so the web and
  the bot take the same road;
- the old ">= 10 submitted listings" gate is gone; urgency, one open request per
  client, and the daily/weekly/cool-down limits stay (db.match.can_broadcast);
- Free: 3 posting trials (feature ``xbroker_post``, separate from the receiver
  trial ``xbroker_match``), charged only when the first proposal arrives;
  a request that expires unanswered costs nothing. Pro: unlimited;
- at most XBROKER_DM_PER_DAY bot DMs per receiving broker per rolling 24 h.
"""
import json
import logging
import sqlite3
from contextlib import closing

from .core import connect, _now

log = logging.getLogger(__name__)

XBROKER_POST_TRIAL = "xbroker_post"
XBROKER_DM_PER_DAY = 5                 # [QĐ] bot DMs per broker per 24 h
XBROKER_MAX_LISTINGS_PER_REQUEST = 15  # [QĐ] enforced by proposal_refusal
XBROKER_MAX_PER_BROKER = 3             # [QĐ] enforced by proposal_refusal
SOURCES = ("bot", "web")

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS xbroker_posts ("
    " request_id TEXT PRIMARY KEY,"
    " broker_id INTEGER NOT NULL,"
    " client_id TEXT,"
    " source TEXT,"
    " created_at REAL NOT NULL,"
    " charged_at REAL)",
    # XBROKER3 (Khanh 30/11): the one 24 h "nobody proposed yet" nudge per request.
    "CREATE TABLE IF NOT EXISTS xbroker_nudges ("
    " request_id TEXT PRIMARY KEY, sent_at REAL NOT NULL)",
    # XBROKER3: first time the poster opened the board holding this responder's listings.
    "CREATE TABLE IF NOT EXISTS xbroker_seen ("
    " request_id TEXT NOT NULL, responder_id INTEGER NOT NULL,"
    " seen_at REAL NOT NULL, PRIMARY KEY (request_id, responder_id))",
)

XBROKER_NUDGE_AFTER_H = 24      # [QĐ Khanh 30/11] one nudge when nobody proposed after 24 h
NO_RECIPIENTS_TEXT_VI = ("Hiện chưa có môi giới nào có căn phù hợp. Yêu cầu vẫn được giữ mở,"
                         " em sẽ báo khi có môi giới đề xuất căn.")
NUDGE_TEXT_VI = ("Đã 24 giờ kể từ khi {pn} đăng nhu cầu tìm nhà cho khách {client} nhưng chưa nhận được"
                 " đề xuất nào. {Pn} muốn xử lý thế nào ạ?")
NUDGE_KEPT_TEXT_VI = "Em vẫn giữ yêu cầu mở với tiêu chí hiện tại và sẽ báo khi có môi giới đề xuất căn."
NUDGE_WIDEN_LABEL = "Mở rộng tiêu chí"
NUDGE_KEEP_LABEL = "Tiếp tục chờ"
NUDGE_CLOSE_LABEL = "Đóng yêu cầu"
SEEN_TEXT_VI = "Đã xem lúc {when}"
NOT_SEEN_TEXT_VI = "Chưa xem"


def _ensure(conn):
    for ddl in _SCHEMA:
        conn.execute(ddl)


def is_xbroker_request(request_id, path=None):
    """True when the request was posted through post_xbroker_request."""
    if not request_id:
        return False
    with closing(connect(path)) as conn:
        try:      # read path: never create the table (GET routes stay side-effect free)
            row = conn.execute(
                "SELECT 1 FROM xbroker_posts WHERE request_id = ?",
                (request_id,)).fetchone()
        except sqlite3.OperationalError:
            return False
        return bool(row)


def posting_refusal(broker_id, path=None):
    """None when this broker may post, else {"reason", "text_vi"}.

    Pro (or any broker the plan rules treat as Premium) is unlimited; Free has
    XBROKER_POST_TRIAL uses, consumed only by a first proposal."""
    from .trial import check_trial
    allowed, _remaining = check_trial(broker_id, XBROKER_POST_TRIAL, path=path)
    if allowed:
        return None
    return {"reason": "trial_exhausted",
            "text_vi": "Đã dùng hết 3 lượt thử đăng tìm liên môi giới."
                       " Nâng gói Premium để đăng tiếp nhé."}


def _dm_count_24h(broker_id, path=None):
    from .core import _migrate_match_notifications
    with closing(connect(path)) as conn:
        _migrate_match_notifications(conn)
        row = conn.execute(
            "SELECT COUNT(*) c FROM match_notifications"
            " WHERE broker_id = ? AND sent_at > ?",
            (broker_id, _now() - 86400)).fetchone()
        return row["c"]


def lead_recipients(request_id, *, daily_cap=None, only_broker=None, path=None):
    """Brokers who should get a "new lead" DM for this request, with the
    top matching listings: [{"broker_id", "items": [(listing, score)],
    "trial_left"}].

    Rule shared by every lead notice (the legacy group broadcast and
    XBROKER2): not the requester, not already engaged, notify_match on, not
    notified before, passes db.matching.receiver_may_get_lead, and has at
    least one listing passing db.matching.responder_candidates. With
    ``daily_cap`` set, a broker who already got that many DMs in the last 24 h
    is skipped (the request stays on the Yêu cầu đang tìm screen). ``only_broker``
    limits the answer to one broker (XT3: the owner of a listing that just went live)."""
    from . import matching
    from .brokers import list_brokers
    from .clients import get_client
    from .match import get_match_request, list_responses
    from .notify import get_notify_prefs, was_notified

    r = get_match_request(request_id, path=path)
    if not r:
        return []
    c = get_client(r["client_id"], path=path)
    if not c:
        return []
    engaged = set()
    try:
        for resp in list_responses(request_id, path=path):
            engaged.add(resp.get("responder_broker_id"))
    except Exception:
        pass
    requester = r.get("broker_id")
    out = []
    for broker in list_brokers(path=path):
        uid = broker.get("user_id")
        if not uid or uid == requester or uid in engaged:
            continue
        if only_broker is not None and uid != only_broker:
            continue
        if not get_notify_prefs(uid, path=path).get("notify_match", True):
            continue
        if was_notified(request_id, uid, path=path):
            continue
        may_receive, trial_left = matching.receiver_may_get_lead(uid, r)
        if not may_receive:
            continue
        if daily_cap is not None and _dm_count_24h(uid, path=path) >= daily_cap:
            continue
        scored = [(item["listing"], item["score"])
                  for item in matching.responder_candidates(uid, c)["items"][:3]]
        if not scored:
            continue
        out.append({"broker_id": uid, "items": scored,
                    "trial_left": trial_left})
    return out


def queue_late_leads(listing_id, path=None):
    """XT3 (Khanh 18/11): a listing just became live (draft / pending_info / rented ->
    submitted). Every still-open cross-broker request it could answer queues one
    ``xbroker_lead`` row aimed at the listing's owner; the bot then sends the usual
    "Có lead mới phù hợp" DM through the same db.lead_recipients rule (once per request and
    broker, 5 DMs a day, never the poster, notify_match, receiver rule). Returns the number
    of rows queued. Never raises: publishing must not fail because of a notice."""
    try:
        from .listings import get_listing
        from .notify import queue_notification
        from .xbroker_confirm import request_state
        listing = get_listing(listing_id, path=path) or {}
        owner = listing.get("broker_id")
        if not owner:
            return 0
        with closing(connect(path)) as conn:
            try:
                reqs = [dict(r) for r in conn.execute(
                    "SELECT r.id, r.broker_id, r.client_id, r.status, r.created_at"
                    " FROM match_requests r JOIN xbroker_posts p ON p.request_id = r.id"
                    " WHERE r.status IN ('open', 'matched') AND r.broker_id != ?",
                    (owner,)).fetchall()]
            except sqlite3.OperationalError:
                return 0
        count = 0
        for req in reqs:
            if request_state(req) != "open":
                continue
            if not lead_recipients(req["id"], daily_cap=XBROKER_DM_PER_DAY,
                                   only_broker=owner, path=path):
                continue
            queue_notification("xbroker_lead", request_id=req["id"], path=path,
                               payload={"source": "late_listing", "broker_id": owner,
                                        "listing_id": listing_id})
            count += 1
        return count
    except Exception:
        log.exception("queue_late_leads failed for %s", listing_id)
        return 0


def post_xbroker_request(broker_id, client_id, source, path=None):
    """Post a cross-broker request for ``client_id`` (bot = web).

    Returns {"ok": bool, "reason": str|None, "request_id", "notified_count",
    "info", "text_vi"}. reason is one of: client_not_found | not_matchable |
    low_urgency | already_open | daily_limit | weekly_limit | cooldown |
    trial_exhausted (the middle ones are shared with db.match.can_broadcast)."""
    from . import matching
    from .clients import get_client
    from .match import can_broadcast, create_match_request, request_summary_line
    from .notify import queue_notification

    if source not in SOURCES:
        source = "bot"

    def refuse(reason, info=None, text_vi=""):
        return {"ok": False, "reason": reason, "request_id": None,
                "notified_count": 0, "info": info or {}, "text_vi": text_vi}

    client = get_client(client_id, broker_id=broker_id, path=path)
    if not client:
        return refuse("client_not_found")
    why = matching.client_matchability_reason(client)
    if why:
        return refuse("not_matchable", text_vi=why)
    ok, reason, info = can_broadcast(broker_id, client, path=path)
    if not ok:
        return refuse(reason, info)
    trial = posting_refusal(broker_id, path=path)
    if trial:
        return refuse(trial["reason"], text_vi=trial["text_vi"])

    summary = request_summary_line({"client_id": client["id"]}, path=path)
    request_id = create_match_request(
        broker_id, client["id"], summary,
        urgency=client.get("urgency") or "normal", path=path)
    with closing(connect(path)) as conn:
        _ensure(conn)
        conn.execute(
            "INSERT OR IGNORE INTO xbroker_posts"
            " (request_id, broker_id, client_id, source, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (request_id, broker_id, client["id"], source, _now()))
        conn.commit()
    # XBROKER3 (30/11): nobody eligible at all (same rule as the DM, ignoring only the per-day
    # DM cap) -> the poster is told the truth; the request stays open for late listings.
    eligible = len(lead_recipients(request_id, path=path))
    notified = len(lead_recipients(request_id, daily_cap=XBROKER_DM_PER_DAY,
                                   path=path))
    queue_notification("xbroker_lead", request_id=request_id,
                       payload={"source": source}, path=path)
    no_recipients = eligible == 0
    return {"ok": True, "reason": None, "request_id": request_id,
            "notified_count": notified, "eligible_count": eligible,
            "no_recipients": no_recipients, "info": {},
            "text_vi": NO_RECIPIENTS_TEXT_VI if no_recipients else ""}


def _hours(h):
    h = int(h)
    return str(h) if h >= 1 else "chưa đầy 1"


def refusal_text_vi(result, pn):
    """Vietnamese sentence for a refused post_xbroker_request result.

    One text for the bot message and the mini-app error body (bot = web)."""
    reason = result.get("reason")
    info = result.get("info") or {}
    cap = pn.capitalize()
    if reason in ("trial_exhausted", "not_matchable") and result.get("text_vi"):
        return result["text_vi"]
    if reason == "client_not_found":
        return "Khách này không còn nữa ạ."
    if reason == "low_urgency":
        return "Chỉ đăng được cho khách có nhu cầu gấp hoặc bình thường thôi ạ."
    if reason == "already_open":
        name = info.get("client_name") or "Khách này"
        return f"{name} đã có yêu cầu đang mở rồi ạ."
    if reason == "daily_limit":
        return (f"{cap} đã đăng {info.get('daily_limit', 3)}"
                " yêu cầu hôm nay rồi. Mai đăng tiếp nhé!")
    if reason == "weekly_limit":
        return (f"{cap} đã đăng {info.get('weekly_limit', 10)}"
                " yêu cầu tuần này rồi. Tuần sau đăng tiếp nhé!")
    if reason == "cooldown":
        return (f"{cap} vừa đăng cách đây {_hours(info.get('hours_since', 0))}"
                f" tiếng. Đợi thêm {_hours(info.get('hours_left', 0))} tiếng nữa nhé.")
    return f"Chưa đăng được lúc này, {pn} thử lại sau nhé."


def entry_state(broker_id, client, match_count, path=None, include_matches=False):
    """What the "Đăng tìm liên môi giới" entry shows on the client's match
    screen: {"open_request_id": id or None} when eligible.  Callers may opt
    in to showing it alongside matching stock; the default preserves legacy
    callers which only offered the entry in an empty state."""
    if not client or (match_count and not include_matches):
        return None
    from . import matching
    if not matching.client_is_matchable(client):
        return None      # VIEWINGTIME 1b: no needs yet -> "Thêm nhu cầu", never an empty cross-broker post
    from .match import open_request_for_client
    open_req = open_request_for_client(broker_id, client["id"], path=path)
    return {"open_request_id": open_req["id"] if open_req else None}


def entry_for_client(broker_id, client_id):
    """Same entry state as the Căn hợp screen, for the client detail screen.

    Delegates to db.send_rules.send_listing_options, the one function that
    decides "no matching stock" and calls entry_state, so the two screens can
    never disagree. None when the client has stock (or the picker is refused)."""
    return entry_and_match_count(broker_id, client_id)[0]


def entry_and_match_count(broker_id, client_id):
    """(xbroker entry or None, matched_count int) from ONE send_listing_options call."""
    from . import send_rules
    res = send_rules.send_listing_options(broker_id, client_id)
    if not res.get("ok"):
        return None, 0
    return res.get("xbroker"), int(res.get("matched_count") or 0)


def request_ids(path=None):
    """Ids of every request posted through post_xbroker_request."""
    with closing(connect(path)) as conn:
        try:
            return {r["request_id"] for r in
                    conn.execute("SELECT request_id FROM xbroker_posts")}
        except sqlite3.OperationalError:     # table not created yet (read path)
            return set()


def proposal_refusal(request_id, broker_id, listing_ids, path=None):
    """The ONE cap rule for proposals on an XBROKER2 request.

    None when ``broker_id`` may store exactly ``listing_ids`` as its proposal
    (a re-send replaces its own earlier list), else {"reason", "text_vi"}:
    confirmed_locked (a listing the poster confirmed is missing from the new list) |
    broker_cap (more than XBROKER_MAX_PER_BROKER listings from this broker) |
    request_full (other brokers' listings + these > XBROKER_MAX_LISTINGS_PER_REQUEST).
    Requests of the old group flow are not touched (None)."""
    from .match import list_responses
    if not is_xbroker_request(request_id, path=path):
        return None
    mine = list(dict.fromkeys(listing_ids or ()))
    from .xbroker_confirm import locked_ids
    kept = [x for x in locked_ids(request_id, broker_id, path=path) if x not in mine]
    if kept:
        return {"reason": "confirmed_locked", "listing_ids": kept,
                "text_vi": "Căn đã được người đăng xác nhận thì không rút được ạ."}
    if len(mine) > XBROKER_MAX_PER_BROKER:
        return {"reason": "broker_cap",
                "text_vi": f"Mỗi môi giới chỉ đề xuất tối đa {XBROKER_MAX_PER_BROKER}"
                           " căn cho một yêu cầu thôi ạ."}
    others = 0
    for resp in list_responses(request_id, path=path):
        if resp.get("responder_broker_id") == broker_id:
            continue
        try:
            others += len(json.loads(resp.get("listing_ids") or "[]"))
        except (TypeError, ValueError):
            pass
    if others + len(mine) > XBROKER_MAX_LISTINGS_PER_REQUEST:
        return {"reason": "request_full",
                "text_vi": "Yêu cầu này đã đủ"
                           f" {XBROKER_MAX_LISTINGS_PER_REQUEST} căn đề xuất rồi ạ."}
    return None


def charge_post_on_first_proposal(request_id, path=None):
    """Consume one posting trial when the request gets its first proposal.

    Idempotent per request (charged_at is set by one conditional UPDATE).
    Pro/unlimited requesters are never charged; a request nobody answers is
    never charged. Returns True when a trial was consumed now."""
    from .match import list_responses
    from .trial import check_trial, consume_trial

    with closing(connect(path)) as conn:
        _ensure(conn)
        row = conn.execute(
            "SELECT broker_id, charged_at FROM xbroker_posts"
            " WHERE request_id = ?", (request_id,)).fetchone()
    if not row or row["charged_at"] is not None:
        return False

    def has_listing(resp):
        try:
            return bool(json.loads(resp.get("listing_ids") or "[]"))
        except (TypeError, ValueError):
            return False

    if not any(has_listing(x) for x in list_responses(request_id, path=path)):
        return False
    with closing(connect(path)) as conn:
        _ensure(conn)
        cur = conn.execute(
            "UPDATE xbroker_posts SET charged_at = ?"
            " WHERE request_id = ? AND charged_at IS NULL",
            (_now(), request_id))
        conn.commit()
        if cur.rowcount != 1:
            return False
    owner = row["broker_id"]
    _allowed, remaining = check_trial(owner, XBROKER_POST_TRIAL, path=path)
    if remaining == -1:
        return False
    ok, _used = consume_trial(owner, XBROKER_POST_TRIAL, path=path)
    return bool(ok)


# ------------------------------------------------------------------ R2B
XBROKER_EXPIRE_DAYS = 7     # [QĐ] same as db.match.BROADCAST_EXPIRE_DAYS


def _proposed_total(request_id, path=None):
    """Listings proposed on the request by all brokers."""
    from .match import list_responses
    total = 0
    for resp in list_responses(request_id, path=path):
        try:
            total += len(json.loads(resp.get("listing_ids") or "[]"))
        except (TypeError, ValueError):
            pass
    return total


def open_requests_for(broker_id, limit=None, path=None):
    """The ONE reader of the "Yêu cầu đang tìm" screen and of the hub count.

    Open requests of other brokers (db.match.list_requests_for: not own, not
    expired after 7 days). Legacy group-flow rows pass through with x2=False.
    An XBROKER2 row is kept only when this broker has a matching listing
    (db.match.request_matching_listings, the same ranked set the propose
    screen shows) or has already answered it; each carries x2=True,
    match_count, my_count, proposed_total, cap, days_left."""
    import time
    from . import match as xmatch
    x2_ids = request_ids(path=path)
    now = time.time()
    out = []
    for r in xmatch.list_requests_for(broker_id, limit=None, path=path):
        if r["id"] not in x2_ids:
            r["x2"] = False
            out.append(r)
            continue
        try:
            found = xmatch.request_matching_listings(
                r, responder_broker_id=broker_id, limit=None, path=path)
            match_count = len(found["items"])
        except Exception:
            match_count = 0
        resp = xmatch.get_propose_response(r["id"], broker_id, path=path)
        my_count = len((resp or {}).get("listing_ids") or [])
        if not match_count and not my_count:
            continue
        left = r["created_at"] + XBROKER_EXPIRE_DAYS * 86400 - now
        seen_at = seen_at_for(r["id"], broker_id, path=path) if my_count else None
        r.update({"x2": True, "match_count": match_count, "my_count": my_count,
                  "seen_at": seen_at,
                  "proposed_total": _proposed_total(r["id"], path=path),
                  "cap": XBROKER_MAX_LISTINGS_PER_REQUEST,
                  "days_left": max(0, int(-(-left // 86400)))})
        out.append(r)
    return out if limit is None else out[:max(0, int(limit))]


# ------------------------------------------------------------ XBROKER3 seen
def mark_board_seen(request_id, owner_id, path=None):
    """The poster opened the board: stamp, once per (request, responder), every responder
    who currently holds at least one listing on it. Returns the responders newly stamped.
    Never tells the responder (no DM) and never exposes the poster's name."""
    from .xbroker_confirm import owner_request, proposed
    if not owner_request(request_id, owner_id, path=path):
        return []
    responders = sorted({rid for rid, _lid, _s in proposed(request_id, path=path)})
    if not responders:
        return []
    fresh = []
    with closing(connect(path)) as conn:
        _ensure(conn)
        for rid in responders:
            cur = conn.execute(
                "INSERT OR IGNORE INTO xbroker_seen (request_id, responder_id, seen_at)"
                " VALUES (?, ?, ?)", (request_id, rid, _now()))
            if cur.rowcount == 1:
                fresh.append(rid)
        conn.commit()
    return fresh


def seen_at_for(request_id, responder_id, path=None):
    """Epoch the poster first opened the board with this responder's listings, else None.
    Read path: never creates the table."""
    with closing(connect(path)) as conn:
        try:
            row = conn.execute(
                "SELECT seen_at FROM xbroker_seen WHERE request_id = ? AND responder_id = ?",
                (request_id, responder_id)).fetchone()
        except sqlite3.OperationalError:
            return None
        return row["seen_at"] if row else None


def seen_label_vi(seen_at, tz=None):
    """"Đã xem lúc HH:MM dd/mm" or "Chưa xem" (VN time)."""
    if not seen_at:
        return NOT_SEEN_TEXT_VI
    import datetime as dt
    try:
        from vntime import VN_TZ
    except Exception:       # pragma: no cover - vntime always importable in the app
        VN_TZ = dt.timezone(dt.timedelta(hours=7))
    when = dt.datetime.fromtimestamp(float(seen_at), tz or VN_TZ)
    return SEEN_TEXT_VI.format(when=when.strftime("%H:%M %d/%m"))


# ---------------------------------------------------------------- XBROKER3 nudge
def nudges_due(now=None, path=None):
    """Requests (open, XBROKER2) older than 24 h, with no listing proposed by anyone and
    no nudge sent yet: [{"request_id", "broker_id", "client_id"}]. Read path."""
    from .match import list_responses
    from .xbroker_confirm import request_state
    now = _now() if now is None else now
    cutoff = now - XBROKER_NUDGE_AFTER_H * 3600
    with closing(connect(path)) as conn:
        try:
            rows = [dict(r) for r in conn.execute(
                "SELECT r.id, r.broker_id, r.client_id, r.status, r.created_at"
                " FROM match_requests r JOIN xbroker_posts p ON p.request_id = r.id"
                " WHERE r.status IN ('open', 'matched') AND r.created_at <= ?"
                " AND NOT EXISTS (SELECT 1 FROM xbroker_nudges n WHERE n.request_id = r.id)",
                (cutoff,)).fetchall()]
        except sqlite3.OperationalError:
            return []
    out = []
    for r in rows:
        if request_state(r) != "open":
            continue
        if _proposed_total(r["id"], path=path):
            continue
        out.append({"request_id": r["id"], "broker_id": r["broker_id"],
                    "client_id": r["client_id"]})
    return out


def queue_due_nudges(now=None, path=None):
    """Claim every due nudge (the row in xbroker_nudges IS the "once" guard, written by one
    INSERT OR IGNORE) and queue one ``xbroker_nudge`` outbox row for the poster. The outbox
    sender holds it through the poster's quiet hours (QUIET_OUTBOX_KINDS). Returns the
    number queued."""
    from .notify import queue_notification
    due = nudges_due(now=now, path=path)
    queued = 0
    for item in due:
        with closing(connect(path)) as conn:
            _ensure(conn)
            cur = conn.execute(
                "INSERT OR IGNORE INTO xbroker_nudges (request_id, sent_at) VALUES (?, ?)",
                (item["request_id"], _now() if now is None else now))
            conn.commit()
            if cur.rowcount != 1:
                continue
        queue_notification("xbroker_nudge", request_id=item["request_id"], path=path,
                           payload={"broker_id": item["broker_id"],
                                    "client_id": item["client_id"]})
        queued += 1
    return queued


MINE_LIMIT = 50


def my_requests(broker_id, limit=MINE_LIMIT, path=None):
    """The requests THIS broker posted through post_xbroker_request, newest first.

    One row per request (open, closed or expired); old group-flow requests have no
    xbroker_posts row and are not listed. Read path: never creates the table."""
    import time
    import sqlite3
    from .xbroker_confirm import request_state
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute(
                "SELECT r.*, c.name AS client_name FROM match_requests r"
                " JOIN xbroker_posts x ON x.request_id = r.id"
                " LEFT JOIN clients c ON c.id = r.client_id"
                " WHERE r.broker_id = ? AND x.broker_id = ?"
                " ORDER BY r.created_at DESC, r.id DESC LIMIT ?",
                (broker_id, broker_id, int(limit))).fetchall()
        except sqlite3.OperationalError:
            return []
    now = time.time()
    out = []
    for row in rows:
        req = dict(row)
        state = request_state(req)
        left = req["created_at"] + XBROKER_EXPIRE_DAYS * 86400 - now
        out.append({"id": req["id"], "client_id": req["client_id"],
                    "client_name": req.get("client_name") or "",
                    "summary": req.get("requirements_summary") or "",
                    "request_state": state,
                    "days_left": max(0, int(-(-left // 86400))) if state == "open" else 0,
                    "proposed_total": _proposed_total(req["id"], path=path),
                    "created_at": req["created_at"]})
    return out


def pending_count(broker_id, path=None):
    """XBROKER2 requests that fit this broker's stock and are not answered:
    the number on the hub's "Yêu cầu đang tìm" line."""
    return sum(1 for r in open_requests_for(broker_id, path=path)
               if r.get("x2") and r.get("match_count") and not r.get("my_count"))


def confirm_available_before_send(broker_id, listing_ids, answers, *,
                                  source="webapp", path=None):
    """The ONE "Căn còn trống?" step before EVERY proposal send (bot = web).

    ``answers`` maps listing id -> "available" | "rented", one answer per
    listing, asked again on every send (a listing sent to two requests is
    confirmed twice). Returns
    {"ok", "reason", "sendable": [ids], "rented": [ids], "pending": [ids],
     "text_vi"}:
    - reason "availability_required" (nothing is written) when any listing
      has no valid answer; ``pending`` lists them;
    - "available" -> db.listing_rules.refresh_listing without the speed
      warning (Khanh 17/11: not in this flow) but with the normal refresh
      log, so a false "còn trống" is still penalised later
      (db.refresh.flag_false_refresh);
    - "rented" -> the listing becomes rented through
      listing_rules.change_listing_status -> db.set_listing_status and is not
      sent; the other listings are."""
    from . import listing_rules
    ids = list(dict.fromkeys(listing_ids or ()))
    answers = answers if isinstance(answers, dict) else {}
    pending = [x for x in ids if answers.get(x) not in ("available", "rented")]
    if pending:
        return {"ok": False, "reason": "availability_required",
                "sendable": [], "rented": [], "pending": pending,
                "text_vi": "Cần xác nhận căn còn trống trước khi gửi ạ."}
    sendable, rented = [], []
    for lid in ids:
        res = listing_rules.refresh_listing(
            broker_id, lid, answers[lid], source=source, check_velocity=False)
        if not res.get("ok"):
            continue                       # not usable any more: not sent
        (rented if answers[lid] == "rented" else sendable).append(lid)
    return {"ok": True, "reason": None, "sendable": sendable,
            "rented": rented, "pending": [], "text_vi": ""}
