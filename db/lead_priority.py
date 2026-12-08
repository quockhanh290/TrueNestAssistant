"""Shared priority-window and responder-round rules for renter leads."""
import datetime as dt
import json
from contextlib import closing
from zoneinfo import ZoneInfo

from .core import connect, _now
from . import listing_rules
from . import settings


PRIORITY_MIN_QUALITY = 50
PRIORITY_WINDOW_SECONDS = 1800
BROKERS_PER_ROUND = 5


def min_quality(path=None):
    return settings.get("LEAD_PRIORITY_MIN_QUALITY", path)


def window_seconds(path=None):
    return settings.get("LEAD_PRIORITY_WINDOW_MINUTES", path) * 60


def brokers_per_round(path=None):
    return settings.get("LEAD_BROKERS_PER_ROUND", path)

def premium_head_start_seconds(path=None):
    """LEADFIRST (Khanh 05/12): seconds a Free broker waits behind Premium for the same new client."""
    return max(0, int(settings.get("LEAD_PRIORITY_DELAY_SECONDS", path) or 0))


def free_lead_delays(broker_ids, now, *, path=None):
    """Return {broker_id: not_before} for the Free brokers that must wait behind Premium.

    Only when several brokers match the same new client at once and at least one of them is Premium.
    A lone match, an all-Free crowd, N = 0 and PILOT_MODE (gate.effective_tier counts everyone as
    Premium) give no delay at all.
    """
    seconds = premium_head_start_seconds(path)
    ids = list(dict.fromkeys(broker_ids))
    if seconds <= 0 or len(ids) < 2:
        return {}
    from . import gate
    premium = {uid for uid in ids if gate.tier_allows(uid, "premium", path=path)}
    if not premium:
        return {}
    return {uid: float(now) + seconds for uid in ids if uid not in premium}


_VN = ZoneInfo("Asia/Ho_Chi_Minh")


def _latest_round(match_request_id, *, conn=None, path=None):
    if conn is None:
        with closing(connect(path)) as own_conn:
            return _latest_round(match_request_id, conn=own_conn)
    row = conn.execute(
        "SELECT * FROM lead_rounds WHERE match_request_id=? ORDER BY round DESC LIMIT 1",
        (match_request_id,)).fetchone()
    return dict(row) if row else None


def ensure_round(match_request_id, *, now=None, path=None, conn=None):
    """Ensure round one exists and return the current persisted round row."""
    from . import renter
    now = _now() if now is None else float(now)
    if conn is None:
        renter.migrate(path)
        with closing(connect(path)) as own_conn:
            existing = _latest_round(match_request_id, conn=own_conn)
            if existing:
                return existing
            row = ensure_round(match_request_id, now=now, conn=own_conn)
            own_conn.commit()
            return row
    existing = _latest_round(match_request_id, conn=conn)
    if existing:
        return existing
    conn.execute(
        "INSERT OR IGNORE INTO lead_rounds(match_request_id,round,opened_at) VALUES (?,1,?)",
        (match_request_id, now))
    return _latest_round(match_request_id, conn=conn)


def round_number(match_request_id, *, path=None):
    """Read the persisted round, defaulting safely for pre-migration rows."""
    try:
        with closing(connect(path)) as conn:
            row = _latest_round(match_request_id, conn=conn)
    except Exception as exc:
        if "no such table" not in str(exc).lower():
            raise
        row = None
    return int((row or {}).get("round") or 1)


def broker_priority(broker_id, request, now=None, *, path=None):
    """Score the broker's live submit candidates through listing_rules."""
    from . import match
    result = match.request_matching_listings(
        request, responder_broker_id=broker_id, limit=None, path=path,
        include_invited_near=True)
    scored = []
    for item in result.get("items") or ():
        listing = item.get("listing") or {}
        score = listing_rules.listing_quality(listing)
        scored.append((score, listing))
    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("id") or "")))
    best_score, best = scored[0] if scored else (0, None)
    qualifying = [listing.get("id") for score, listing in scored
                  if score >= min_quality(path) and listing.get("id")]
    return {
        "best_score": best_score,
        "best_listing_id": best.get("id") if best else None,
        "missing": listing_rules.listing_quality_missing(best) if best else [],
        "qualifying_ids": qualifying,
    }


def _prospective_has_window(request, *, now=None, path=None):
    """Whether a full, enabled lead recipient currently reaches the quality bar."""
    from . import match, matching, renter_scan
    broker_ids = renter_scan.prefilter_broker_ids(request["id"], path=path)
    criteria = match.request_criteria(request, path=path)
    for broker_id in broker_ids:
        if match._broker_refusal(broker_id, path=path):
            continue
        candidates = matching.responder_candidates(
            broker_id, criteria, now=now).get("items") or []
        if not candidates or float(candidates[0].get("score", 0)) < 40:
            continue
        if broker_priority(broker_id, request, now, path=path)["qualifying_ids"]:
            return True
    return False


def round_state(match_request_id, now=None, *, path=None):
    """Return the current round, cap, and persisted window state."""
    now = _now() if now is None else float(now)
    row = ensure_round(match_request_id, now=now, path=path)
    has_window = row.get("has_window")
    if has_window is not None:
        has_window = bool(has_window)
    until = row.get("window_ends_at")
    # Before the first real send the decision is deliberately still unknown,
    # but the board link remains gated as required by L2.
    priority = has_window is None or (has_window and (until is None or now < float(until)))
    number = int(row.get("round") or 1)
    from . import match, renter_owner
    request = match.get_match_request(match_request_id, path=path)
    cap = (renter_owner.UNLIMITED_RESPONDER_CAP
           if renter_owner.unlimited_renter_owner(request, path=path)
           else brokers_per_round(path) * number)
    return {
        "round": number,
        "cap": cap,
        "phase": "priority" if priority else "open",
        "window_ends_at": until,
        "has_window": has_window,
    }


def prospective_round_state(match_request_id, now=None, *, path=None):
    """Calculate the once-only window decision for an imminent first send."""
    from . import match
    from renter import renter_notify
    now = _now() if now is None else float(now)
    state = round_state(match_request_id, now, path=path)
    request = match.get_match_request(match_request_id, path=path)
    has_window = bool(request and _prospective_has_window(request, now=now, path=path))
    until = (renter_notify.quiet_until(now) + window_seconds(path)
             if has_window else None)
    return dict(state, phase="priority" if has_window else "open",
                window_ends_at=until, has_window=has_window)


def mark_first_sent(match_request_id, sent_at, *, path=None, conn=None,
                    has_window=None):
    """Freeze a round's window decision in the lead-send transaction."""
    sent_at = float(sent_at)
    if conn is None:
        with closing(connect(path)) as own_conn:
            changed = mark_first_sent(match_request_id, sent_at, conn=own_conn, path=path,
                                      has_window=has_window)
            own_conn.commit()
            return changed
    row = _latest_round(match_request_id, conn=conn)
    if row and row.get("first_sent_at") is not None:
        return False
    if has_window is None:
        from . import match
        request = match.get_match_request(match_request_id, path=path)
        has_window = bool(request and _prospective_has_window(
            request, now=sent_at, path=path))
    else:
        has_window = bool(has_window)
    from renter import renter_notify
    start = renter_notify.quiet_until(sent_at)
    window_ends = start + window_seconds(path) if has_window else None
    row = _latest_round(match_request_id, conn=conn)
    if not row:
        row = ensure_round(match_request_id, now=sent_at, conn=conn, path=path)
    cur = conn.execute(
        "UPDATE lead_rounds SET first_sent_at=?,has_window=?,window_ends_at=?"
        " WHERE match_request_id=? AND round=? AND first_sent_at IS NULL",
        (sent_at, int(has_window), window_ends, match_request_id, row["round"]))
    return bool(cur.rowcount)


def _priority_text(broker_id, priority, state, now):
    from .brokers import broker_pronoun
    pn = broker_pronoun(broker_id)
    missing = ", ".join(priority["missing"]) or "thông tin chất lượng còn thiếu"
    until = state.get("window_ends_at")
    if until is not None:
        opening = dt.datetime.fromtimestamp(float(until), _VN).strftime("%H:%M")
        timing = f"Lead mở cho {pn} lúc {opening} nếu còn chỗ"
    else:
        timing = f"Lead mở cho {pn} sau 30 phút nếu còn chỗ"
    return (f"Điểm chất lượng tốt nhất của {pn} là {int(priority['best_score'])}; "
            f"cần bổ sung: {missing}; {timing}.")


def priority_note(broker_id, request, now=None, *, path=None, state=None):
    """Return the single low-quality sentence for a full lead, or empty text."""
    from .gate import is_unlimited
    if is_unlimited(broker_id):
        return ""
    now = _now() if now is None else float(now)
    state = state or round_state(request["id"], now, path=path)
    if not state["has_window"]:
        return ""
    priority = broker_priority(broker_id, request, now, path=path)
    if priority["qualifying_ids"]:
        return ""
    if state.get("window_ends_at") is None:
        from renter import renter_notify
        quiet_start = renter_notify.quiet_until(now)
        if quiet_start > now:
            state = dict(state, window_ends_at=quiet_start + window_seconds(path))
    return _priority_text(broker_id, priority, state, now)


def submit_refusal(broker_id, request, listing_ids, now=None, *, path=None):
    """Refuse a submit that violates the current priority window."""
    if not listing_ids:
        return None
    from .gate import is_unlimited
    if is_unlimited(broker_id):
        return None
    now = _now() if now is None else float(now)
    state = round_state(request["id"], now, path=path)
    if state["has_window"] is None:
        # The persisted L5 decision belongs to the first real send. Submit is
        # the sole earlier path that may evaluate the same recipient set.
        state = prospective_round_state(request["id"], now, path=path)
    if state["phase"] != "priority":
        return None
    priority = broker_priority(broker_id, request, now, path=path)
    qualifying = set(priority["qualifying_ids"])
    if not qualifying:
        return {"kind": "priority_window", "status": 403,
                "text_vi": _priority_text(broker_id, priority, state, now)}
    weak = [listing_id for listing_id in listing_ids if listing_id not in qualifying]
    if weak:
        from .listings import get_listing
        from .listing_rules import listing_display_name
        labels = []
        for listing_id in weak:
            listing = get_listing(listing_id, path=path)
            parsed = (listing or {}).get("parsed") or {}
            labels.append(listing_display_name(parsed) or listing_id)
        return {"kind": "priority_listing", "status": 422,
                "text_vi": f"Trong {window_seconds(path) // 60} phút ưu tiên, chỉ gửi tin đạt từ "
                           f"{min_quality(path)} điểm: {', '.join(labels)}."}
    return None


def held_count(match_request_id, *, path=None, conn=None, include_renter_asked=True):
    if conn is None:
        with closing(connect(path)) as own_conn:
            return held_count(
                match_request_id, conn=own_conn,
                include_renter_asked=include_renter_asked)
    from .lead_slots import response_count
    return response_count(
        conn, match_request_id, include_renter_asked=include_renter_asked)


def _has_remaining_broker(request, *, path=None, skip_declined=False):
    """Whether a non-sender can receive and act on another matching lead.

    skip_declined (OFFERBAL 07/12, the automatic run): an agent who pressed «Không có căn hợp» is not left."""
    from . import match
    with closing(connect(path)) as conn:
        declined = set()
        if skip_declined:
            from . import lead_decline
            lead_decline.ensure_table(conn)
            declined = {row[0] for row in conn.execute(
                "SELECT broker_id FROM lead_declines WHERE request_id=?", (request["id"],))}
        broker_ids = [row[0] for row in conn.execute(
            "SELECT DISTINCT l.broker_id FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id"
            " WHERE l.status='submitted' AND b.user_id>0 AND COALESCE(b.notify_match,1)=1"
            " AND NOT EXISTS (SELECT 1 FROM match_responses r WHERE r.request_id=?"
            "   AND r.responder_broker_id=l.broker_id)", (request["id"],)).fetchall()]
    from . import group_status
    excluded = group_status.renter_excluded(path)          # REMINDGATE2 door 2: outside the test group
    for broker_id in broker_ids:
        if broker_id in excluded or broker_id in declined or match._broker_refusal(broker_id, path=path):
            continue
        items = match.request_matching_listings(
            request, responder_broker_id=broker_id, limit=None, path=path).get("items") or []
        if items and float(items[0].get("score", 0)) >= 40:
            return True
    return False


def can_request_more(tg_id, request_id, now=None, *, path=None):
    """Read-only eligibility result shared by the offers page and mutation."""
    from . import renter, match
    now = _now() if now is None else float(now)
    row = renter.get_request(request_id, path=path)
    if not row or row.get("renter_telegram_id") != tg_id:
        return {"ok": False, "reason": "not_found"}
    if row.get("status") not in ("open", "proposed") or row.get("expires_at", 0) <= now:
        return {"ok": False, "reason": "closed"}
    ids = row.get("match_request_ids") or []
    request = match.get_match_request(ids[0], path=path) if ids else None
    if not request or not match.request_open(request, now):
        return {"ok": False, "reason": "closed"}
    state = round_state(request["id"], now, path=path)
    from .gate import is_unlimited
    if (not is_unlimited(tg_id)
            and held_count(request["id"], path=path, include_renter_asked=False) < state["cap"]):
        return {"ok": False, "reason": "not_full"}
    if not _has_remaining_broker(request, path=path):
        return {"ok": False, "reason": "no_broker"}
    return {"ok": True, "match_request_id": request["id"], **state}
