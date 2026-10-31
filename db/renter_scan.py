"""Bridge renter requests, prefilter/rank brokers, and enqueue private leads."""
import json
from contextlib import closing

from .core import connect, _now
from . import match, matching, notify, renter, renter_owner, send_queue
import renter_post


LEAD_KIND = "renter_lead"


def bridge_request(renter_request_id, *, now=None, path=None):
    """Create the virtual-owner match request once and mirror its expiry."""
    now = _now() if now is None else now
    row = renter.get_request(renter_request_id, path=path)
    if not row or row.get("status") not in ("open", "proposed") or row.get("expires_at", 0) <= now:
        return None
    client_id = renter.VIRTUAL_CLIENT_PREFIX + renter_request_id
    with closing(connect(path)) as conn:
        existing = conn.execute(
            "SELECT id FROM match_requests WHERE broker_id=? AND client_id=? ORDER BY created_at LIMIT 1",
            (renter.PLATFORM_BROKER_ID, client_id)).fetchone()
    if existing:
        mr_id = existing["id"]
    else:
        summary = match.request_summary_line({"client_id": client_id}, path=path)
        mr_id = match.create_match_request(renter.PLATFORM_BROKER_ID, client_id, summary,
                                           urgency="normal", path=path)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE match_requests SET expires_at=? WHERE id=?",
                     (row["expires_at"], mr_id))
        conn.commit()
    renter.add_match_request(renter_request_id, mr_id, path=path)
    return mr_id


def _candidate_rows(match_request_id, path=None):
    request = match.get_match_request(match_request_id, path=path)
    if not request:
        return request, {}, []
    criteria = match.request_criteria(request, path=path)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT l.* FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id"
            " WHERE b.user_id > 0 AND l.status='submitted'"
            " AND COALESCE(b.notify_match,1)=1"
            " AND NOT EXISTS (SELECT 1 FROM match_notifications n"
            "   WHERE n.request_id=? AND n.broker_id=b.user_id)"
            " AND NOT EXISTS (SELECT 1 FROM match_responses r"
            "   WHERE r.request_id=? AND r.responder_broker_id=b.user_id)",
            (match_request_id, match_request_id)).fetchall()
    return request, criteria, rows


def prefilter_broker_ids(match_request_id, *, path=None):
    """Cheap database candidate read followed by the matcher's hard-filter superset."""
    _request, criteria, rows = _candidate_rows(match_request_id, path=path)
    kept = set()
    for raw in rows:
        listing = dict(raw)
        try:
            listing["parsed"] = json.loads(listing.get("parsed") or "{}")
        except (TypeError, ValueError):
            listing["parsed"] = {}
        if matching._passes_hard(listing, criteria):
            kept.add(listing["broker_id"])
    return sorted(kept)


def _listing_lines(items):
    from .listing_rules import listing_display_name
    from utils import fmt_price
    lines = []
    for item in items[:3]:
        listing = item["listing"]
        parsed = listing.get("parsed") or {}
        title = listing_display_name(parsed)
        price = fmt_price(parsed.get("price_vnd")) if parsed.get("price_vnd") else "?"
        lines.append(f"• {title} — {price} (Match {int(item['score'])}%)")
    return lines


def _limited_payload(request_id, refusal):
    if refusal["kind"] == "debt":
        text = ("Có một yêu cầu thuê mới phù hợp với một tin đang đăng.\n\n"
                "Chi tiết lead chưa thể gửi vì còn công nợ phí sàn. Vui lòng thanh toán để tiếp tục đề xuất.")
    else:
        text = ("Có một yêu cầu thuê mới phù hợp với một tin đang đăng.\n\n"
                "Tài khoản đang tạm khóa đề xuất do báo sai trạng thái tin. "
                + refusal.get("text_vi", ""))
    return {"request_id": request_id, "text": text, "limited": refusal["kind"]}


def scan_request(match_request_id, *, now=None, path=None):
    """Rank only prefiltered brokers and enqueue every actual match."""
    now = _now() if now is None else now
    request = match.get_match_request(match_request_id, path=path)
    if not request or not match.request_open(request, now):
        return {"prefiltered": 0, "matched": 0, "enqueued": 0}
    criteria = match.request_criteria(request, path=path)
    renter_id = request["client_id"][len(renter.VIRTUAL_CLIENT_PREFIX):]
    rr = renter.get_request(renter_id, path=path)
    base = dict(rr or {})
    base["requirements_summary"] = request.get("requirements_summary") or ""
    post = renter_post.build_broker_post(base)
    broker_ids = prefilter_broker_ids(match_request_id, path=path)
    matched = 0
    enqueued = 0
    for broker_id in broker_ids:
        ranked = matching.responder_candidates(broker_id, criteria, now=now)
        items = ranked.get("items") or []
        if not items or float(items[0].get("score", 0)) < 40:
            continue
        matched += 1
        refusal = match.propose_refusal(broker_id, request, [], now=now, path=path)
        if refusal and refusal.get("kind") in ("debt", "banned"):
            payload = _limited_payload(match_request_id, refusal)
        else:
            text = post + "\n\nTin phù hợp:\n" + "\n".join(_listing_lines(items))
            payload = {"request_id": match_request_id, "text": text}
        if send_queue.enqueue(LEAD_KIND, match_request_id, broker_id, payload,
                              now=now, path=path):
            enqueued += 1
    return {"prefiltered": len(broker_ids), "matched": matched, "enqueued": enqueued}


def lead_still_due(match_request_id, broker_id, *, now=None, path=None):
    """D12: closed/expired always drop; a proposal exempts only the cap."""
    now = _now() if now is None else now
    request = match.get_match_request(match_request_id, path=path)
    if not request or not match.request_open(request, now):
        return False
    response = match.get_match_response(match_request_id, broker_id, path=path)
    try:
        proposed = bool(json.loads((response or {}).get("listing_ids") or "[]"))
    except (TypeError, ValueError):
        proposed = False
    if proposed:
        return True
    with closing(connect(path)) as conn:
        held = conn.execute("SELECT COUNT(*) FROM match_responses WHERE request_id=?",
                            (match_request_id,)).fetchone()[0]
    return held < renter_owner.request_cap(request, path=path)


def _board_work(path=None):
    with closing(connect(path)) as conn:
        pending = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_requests WHERE status IN ('open','proposed')"
            " AND board_message_id IS NULL ORDER BY created_at").fetchall()]
        closing_rows = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_requests WHERE status IN ('closed','expired','chosen')"
            " AND board_message_id IS NOT NULL AND board_closed_at IS NULL ORDER BY created_at").fetchall()]
    for row in pending + closing_rows:
        row["parsed_fields"] = json.loads(row.get("parsed_fields") or "{}")
        row["match_request_ids"] = json.loads(row.get("match_request_ids") or "[]")
        row["match_request_id"] = row["match_request_ids"][0] if row["match_request_ids"] else None
        request = match.get_match_request(row["match_request_id"], path=path) if row["match_request_id"] else None
        shown = dict(row)
        shown["requirements_summary"] = (request or {}).get("requirements_summary") or ""
        row["board_text"] = renter_post.mask_contacts(renter_post.build_broker_post(shown))
    return pending, closing_rows


def mark_board_posted(renter_request_id, message_id, *, path=None):
    with closing(connect(path)) as conn:
        conn.execute("UPDATE renter_requests SET board_message_id=? WHERE id=? AND board_message_id IS NULL",
                     (message_id, renter_request_id))
        conn.commit()


def mark_board_closed(renter_request_id, *, now=None, path=None):
    with closing(connect(path)) as conn:
        conn.execute("UPDATE renter_requests SET board_closed_at=? WHERE id=? AND board_closed_at IS NULL",
                     (_now() if now is None else now, renter_request_id))
        conn.commit()


def dispatch_once(*, now=None, path=None):
    """Bridge new queue rows, then rescan every open virtual request idempotently."""
    now = _now() if now is None else now
    bridged = []
    for row in renter.fetch_unsent_messages(path=path, kinds=("renter_request_created",)):
        try:
            mr_id = bridge_request(row.get("request_id"), now=now, path=path)
            renter.mark_message_sent(row["id"], sent_at=now, path=path)
            if mr_id:
                bridged.append(mr_id)
        except (KeyError, ValueError):
            renter.mark_message_sent(row["id"], sent_at=now, path=path)
            continue
    with closing(connect(path)) as conn:
        ids = [row[0] for row in conn.execute(
            "SELECT id FROM match_requests WHERE broker_id=? AND status='open' ORDER BY created_at",
            (renter.PLATFORM_BROKER_ID,)).fetchall()]
    scanned = []
    for mr_id in ids:
        scan_request(mr_id, now=now, path=path)
        scanned.append(mr_id)
    pending, closing_rows = _board_work(path=path)
    return {"bridged": bridged, "scanned": scanned,
            "board_posts": pending, "board_closures": closing_rows}
