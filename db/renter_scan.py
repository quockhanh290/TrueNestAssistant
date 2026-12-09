"""Bridge renter requests, prefilter/rank brokers, and enqueue private leads."""
import hashlib
import json
from contextlib import closing

from .core import connect, _now
from . import lead_priority, match, matching, notify, renter, renter_owner, send_queue, share_entry
from renter import renter_post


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
    lead_priority.ensure_round(mr_id, now=now, path=path)
    linked = match.get_match_request(mr_id, path=path)
    current_summary = match.request_summary_line({"client_id": client_id}, path=path)
    if linked and linked.get("requirements_summary") != current_summary:
        match.mark_requirement_changed(
            client_id,
            {"budget_min", "budget_max", "bedrooms", "district", "ward",
             "property_type", "move_in_date", "pets", "accepted_bedrooms",
             "accepted_areas", "excluded_areas"},
            path=path, renter_batch=True, now=now)
    return mr_id


def _candidate_rows(match_request_id, path=None):
    request = match.get_match_request(match_request_id, path=path)
    if not request:
        return request, {}, []
    criteria = match.request_criteria(request, path=path)
    current_round = lead_priority.ensure_round(match_request_id, path=path)["round"]
    notified_filter = (" AND NOT EXISTS (SELECT 1 FROM match_notifications n"
                       "   WHERE n.request_id=? AND n.broker_id=b.user_id)"
                       if current_round == 1 else "")
    args = ([match_request_id] if current_round == 1 else []) + [match_request_id]
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT l.* FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id"
            " WHERE b.user_id > 0 AND l.status='submitted'"
            + notified_filter +
            " AND NOT EXISTS (SELECT 1 FROM match_responses r"
            "   WHERE r.request_id=? AND r.responder_broker_id=b.user_id)",
            args).fetchall()
        rows = [row for row in rows if _broker_leads_enabled(row["broker_id"], conn=conn)]
    return request, criteria, rows


def _broker_leads_enabled(broker_id, *, path=None, conn=None):
    if conn is None:
        with closing(connect(path)) as own_conn:
            return _broker_leads_enabled(broker_id, conn=own_conn)
    from . import group_status      # REMINDGATE2 door 2: a broker outside the test group gets no renter lead
    if broker_id in group_status.renter_excluded(path):
        return False
    row = conn.execute("SELECT COALESCE(notify_match,1) FROM brokers WHERE user_id=?",
                       (broker_id,)).fetchone()
    return bool(row and row[0])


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


def _listing_lines(items, near=False):
    from .listing_rules import listing_display_name
    from core.utils import fmt_price
    lines = []
    for item in items[:3]:
        listing = item["listing"]
        parsed = listing.get("parsed") or {}
        title = listing_display_name(parsed)
        price = fmt_price(parsed.get("price_vnd")) if parsed.get("price_vnd") else "?"
        tail = ""
        dev = item.get("near") if near else None
        if dev and dev.get("axis") == "price":
            from core.utils import fmt_price as _fmt_price
            tail = f" · cao hơn ngân sách khách {_fmt_price(dev['over_vnd'])} (+{dev['pct']}%)"
        elif dev and dev.get("axis") == "area":
            tail = f" · ở {dev['district']}, khách tìm {dev['wanted']}"
        lines.append(f"• {title} — {price} (Match {int(item['score'])}%){tail}")
    return lines


def _limited_payload(request_id, refusal, fingerprint, broker_id=None, path=None):
    if refusal["kind"] == "debt" and broker_id:
        from . import broker_terms     # FEEBLOCK Q7 sentence 1 (Khanh 01/12/2026)
        text = broker_terms.lead_limited_text(broker_id, path=path)
    elif refusal["kind"] == "debt":
        from .brokers import broker_pronoun
        pn = broker_pronoun(None)
        text = (f"Có khách TrueNest mới phù hợp với căn của {pn}, nhưng em chưa gửi được chi tiết vì khoản phí "
                f"đã quá hạn. Thanh toán xong là {pn} nhận khách lại ngay.")
    else:
        text = ("Có một yêu cầu thuê mới phù hợp với một tin đang đăng.\n\n"
                "Tài khoản đang tạm khóa đề xuất do báo sai trạng thái tin. "
                + refusal.get("text_vi", ""))
    return {"request_id": request_id, "text": text, "limited": refusal["kind"],
            "request_fingerprint": fingerprint}


def _lead_refusal(broker_id, request, *, now=None, path=None):
    refusal = match.propose_refusal(broker_id, request, [], now=now, path=path)
    return refusal if refusal and refusal.get("kind") in ("debt", "banned") else None


def _lead_payload(request, renter_request, post, items, refusal=None,
                  broker_id=None, now=None, path=None, priority_state=None,
                  near=False):
    """One policy path for first queueing, rewrites and requeues."""
    from renter import renter_rules
    from .brokers import broker_pronoun
    fingerprint = renter_rules.edit_fingerprint(renter_request)
    if refusal:
        return _limited_payload(request["id"], refusal, fingerprint, broker_id=broker_id, path=path)
    state = priority_state or lead_priority.round_state(request["id"], now, path=path)
    note = (lead_priority.priority_note(broker_id, request, now, path=path, state=state)
            if broker_id else "")
    prefix = ""
    source = (renter_request or {}).get("source_broker_id")
    if (source and broker_id == source and not near and int(state.get("round") or 1) == 1
            and share_entry.source_eligible(source, path)):          # TERMS8 8.12
        # SHAREENTRY 09/12: the renter came in from this broker's /s/ page
        prefix = share_entry.source_note(broker_pronoun(broker_id)) + "\n\n"
    if near:
        pn = broker_pronoun(broker_id)
        prefix = (f"Khách này chưa tìm được căn khớp đủ. Căn của {pn} gần hợp — "
                  "khách đã đồng ý xem căn lệch một chút.\n\n")
    payload = {"request_id": request["id"],
            "text": prefix + post + "\n\nTin phù hợp:\n" + "\n".join(_listing_lines(items, near=near))
                    + (("\n\n" + note) if note else ""),
            "round": state["round"],
            "request_fingerprint": fingerprint}
    if near:
        payload["near"] = True
        payload["near_items"] = [{"listing_id": item["listing"]["id"], **item["near"]}
                                 for item in items if item.get("near")]
    return payload


def _lead_post(renter_request):
    from renter import renter_rules
    shown = dict(renter_request or {})
    shown["requirements_summary"] = renter_rules.edit_summary(shown)
    return renter_post.build_broker_post(shown)


def _enqueue_current_lead(request_id, broker_id, items, refusal, expected_updated_at,
                          *, now, path=None, priority_state=None):
    """Insert text built from the request row read in this transaction."""
    with closing(connect(path)) as conn:
        conn.execute("BEGIN")
        found = conn.execute("SELECT * FROM match_requests WHERE id=?", (request_id,)).fetchone()
        request = dict(found) if found else None
        if not request or not match.request_open(request, now):
            return "closed"
        if request.get("updated_at") != expected_updated_at:
            return "stale"
        if not _broker_leads_enabled(broker_id, conn=conn):
            return "disabled"
        renter_id = request["client_id"][len(renter.VIRTUAL_CLIENT_PREFIX):]
        found = conn.execute("SELECT * FROM renter_requests WHERE id=?", (renter_id,)).fetchone()
        renter_request = dict(found) if found else {}
        if renter_request:
            renter_request["parsed_fields"] = json.loads(renter_request.get("parsed_fields") or "{}")
        post = _lead_post(renter_request)
        payload = _lead_payload(request, renter_request, post, items, refusal,
                                broker_id=broker_id, now=now, path=path,
                                priority_state=priority_state)
        existing = conn.execute(
            "SELECT id,payload FROM send_queue WHERE request_id=? AND broker_id=? AND kind=?",
            (request_id, broker_id, LEAD_KIND)).fetchone()
        old_round = 0
        if existing:
            try:
                old_round = int(json.loads(existing["payload"] or "{}").get("round") or 1)
            except (TypeError, ValueError):
                old_round = 1
        from . import lead_decline
        if existing and old_round < int(payload["round"]) and lead_decline.declined_on(conn, request_id, broker_id):
            cur = None          # OFFERBAL 07/12: he said «Không có căn hợp»; a new round does not send it again
        elif existing and old_round < int(payload["round"]):
            cur = conn.execute(
                "UPDATE send_queue SET payload=?,status='queued',attempts=0,next_try_at=?,"
                " sent_at=NULL,attempted_at=NULL WHERE id=?",
                (json.dumps(payload, ensure_ascii=False), now, existing["id"]))
        elif existing:
            cur = None
        else:
            cur = conn.execute(
                "INSERT INTO send_queue"
                " (kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                " VALUES (?,?,?,?, 'queued',0,?)",
                (LEAD_KIND, request_id, broker_id,
                 json.dumps(payload, ensure_ascii=False), now))
        conn.commit()
        return "queued" if cur is not None and cur.rowcount else "exists"


def scan_request(match_request_id, *, now=None, path=None):
    """Rank only prefiltered brokers and enqueue every actual match."""
    now = _now() if now is None else now
    request = match.get_match_request(match_request_id, path=path)
    if not request or not match.request_open(request, now):
        return {"prefiltered": 0, "matched": 0, "enqueued": 0}
    if (renter_owner.is_virtual_owner(request.get("broker_id"))
            and str(request.get("client_id") or "").startswith(renter.VIRTUAL_CLIENT_PREFIX)):
        renter_id = request["client_id"][len(renter.VIRTUAL_CLIENT_PREFIX):]
        renter_request = renter.get_request(renter_id, path=path)
        if renter_request and renter_request.get("status") == "chosen":
            return {"prefiltered": 0, "matched": 0, "enqueued": 0}
    criteria = match.request_criteria(request, path=path)
    broker_ids = prefilter_broker_ids(match_request_id, path=path)
    matched = 0
    enqueued = 0
    priority_state = lead_priority.round_state(match_request_id, now, path=path)
    queued_now = []
    for broker_id in broker_ids:
        current_request, current_criteria = request, criteria
        for _attempt in range(3):
            ranked = matching.responder_candidates(broker_id, current_criteria, now=now)
            items = ranked.get("items") or []
            if not items or float(items[0].get("score", 0)) < 40:
                break
            refusal = _lead_refusal(broker_id, current_request, now=now, path=path)
            result = _enqueue_current_lead(
                match_request_id, broker_id, items, refusal, current_request.get("updated_at"),
                now=now, path=path, priority_state=priority_state)
            if result != "stale":
                matched += 1
                if result == "queued":
                    enqueued += 1
                    queued_now.append(broker_id)
                break
            current_request = match.get_match_request(match_request_id, path=path)
            if not current_request or not match.request_open(current_request, now):
                break
            current_criteria = match.request_criteria(current_request, path=path)
    _hold_free_leads(match_request_id, queued_now, now, path=path)
    return {"prefiltered": len(broker_ids), "matched": matched, "enqueued": enqueued}


def _hold_free_leads(match_request_id, broker_ids, now, *, path=None):
    """LEADFIRST: push the Free rows queued in this scan behind the Premium ones (send_due reads next_try_at)."""
    delays = lead_priority.free_lead_delays(broker_ids, now, path=path)
    source = share_entry.request_source(match_request_id, path=path)
    if source in delays:          # SHAREENTRY 09/12: the broker whose /s/ page the renter came from is never held back
        delays.pop(source)
    if not delays:
        return 0
    with closing(connect(path)) as conn:
        changed = 0
        for broker_id, due in delays.items():
            changed += conn.execute(
                "UPDATE send_queue SET next_try_at=MAX(COALESCE(next_try_at,0),?)"
                " WHERE request_id=? AND broker_id=? AND kind=? AND status='queued'",
                (due, match_request_id, broker_id, LEAD_KIND)).rowcount
        conn.commit()
    return changed


def refresh_leads(match_request_id, *, now=None, path=None, conn=None,
                   request=None, criteria=None, renter_request=None,
                   plan_only=False, planned=None, priority_state=None):
    """Rewrite/cancel unsent renter leads and revive cap-dropped rows."""
    now = _now() if now is None else now
    if conn is None:
        with closing(connect(path)) as own_conn:
            result = refresh_leads(
                match_request_id, now=now, path=path, conn=own_conn,
                request=request, criteria=criteria, renter_request=renter_request,
                plan_only=plan_only, planned=planned, priority_state=priority_state)
            own_conn.commit()
            return result
    own_connection = False
    work = conn
    try:
        if planned is not None:
            applied = 0
            for update in planned:
                applied += work.execute(
                    "UPDATE send_queue SET status=?, payload=?, next_try_at=? WHERE id=? AND status=?",
                    update).rowcount
            planned_ids = [update[3] for update in planned]
            marks = ",".join("?" for _ in planned_ids)
            sql = ("UPDATE send_queue SET status='failed'"
                   " WHERE request_id=? AND kind=? AND status='queued'")
            args = [match_request_id, LEAD_KIND]
            if planned_ids:
                sql += f" AND id NOT IN ({marks})"
                args.extend(planned_ids)
            work.execute(sql, args)
            if own_connection:
                work.commit()
            return applied
        if request is None:
            found = work.execute("SELECT * FROM match_requests WHERE id=?",
                                 (match_request_id,)).fetchone()
            request = dict(found) if found else None
        if not request or not match.request_open(request, now):
            return [] if plan_only else 0
        expected_updated_at = request.get("updated_at")
        renter_id = request["client_id"][len(renter.VIRTUAL_CLIENT_PREFIX):]
        if renter_request is None:
            found = work.execute("SELECT * FROM renter_requests WHERE id=?", (renter_id,)).fetchone()
            renter_request = dict(found) if found else {}
            if renter_request:
                renter_request["parsed_fields"] = json.loads(renter_request.get("parsed_fields") or "{}")
        if criteria is None:
            criteria = match.request_criteria(request, path=path)
        post = _lead_post(renter_request)
        priority_state = (priority_state
                          or lead_priority.round_state(match_request_id, now, path=path))
        rows = [dict(row) for row in work.execute(
            "SELECT * FROM send_queue WHERE request_id=? AND kind=? AND status IN ('queued','failed')",
            (match_request_id, LEAD_KIND)).fetchall()]
        held = work.execute("SELECT COUNT(*) FROM match_responses WHERE request_id=?",
                            (match_request_id,)).fetchone()[0]
        cap = renter_owner.request_cap(request, path=path)
        room = held < cap
        updates = []
        for row in rows:
            enabled = _broker_leads_enabled(row["broker_id"], conn=work)
            if (row["status"] == "failed"
                    and (not enabled or int(row.get("attempts") or 0) != 0 or not room)):
                continue
            try:
                old_payload = json.loads(row.get("payload") or "{}")
            except (TypeError, ValueError):
                old_payload = {}
            is_near = bool(old_payload.get("near"))
            if is_near:
                from . import near_match
                items = near_match.broker_items(
                    match_request_id, row["broker_id"], now=now, path=path)
            else:
                ranked = matching.responder_candidates(row["broker_id"], criteria, now=now)
                items = ranked.get("items") or []
            matches = bool(items and float(items[0].get("score", 0)) >= 40)
            refusal = _lead_refusal(row["broker_id"], request, now=now, path=path)
            payload = _lead_payload(request, renter_request, post, items, refusal,
                                    broker_id=row["broker_id"], now=now, path=path,
                                    priority_state=priority_state, near=is_near)
            response = work.execute(
                "SELECT listing_ids FROM match_responses WHERE request_id=?"
                " AND responder_broker_id=?",
                (match_request_id, row["broker_id"])).fetchone()
            try:
                proposed = bool(json.loads((response or {})["listing_ids"] or "[]"))
            except (KeyError, TypeError, ValueError):
                proposed = False
            if row["status"] == "queued":
                new_status = ("queued" if enabled and matches and (room or proposed)
                              else "failed")
            else:
                if not matches:
                    continue
                known = work.execute(
                    "SELECT 1 FROM match_notifications WHERE request_id=? AND broker_id=? UNION ALL "
                    "SELECT 1 FROM match_responses WHERE request_id=? AND responder_broker_id=? LIMIT 1",
                    (match_request_id, row["broker_id"], match_request_id, row["broker_id"])).fetchone()
                if known:
                    continue
                new_status = "queued"
            next_try_at = row["next_try_at"] if row["status"] == "queued" else now
            updates.append((new_status, json.dumps(payload, ensure_ascii=False), next_try_at,
                            row["id"], row["status"]))
        if plan_only:
            return updates
        began = False
        if not work.in_transaction:
            work.execute("BEGIN IMMEDIATE")
            began = True
        fresh = work.execute("SELECT updated_at FROM match_requests WHERE id=?",
                             (match_request_id,)).fetchone()
        if not fresh or fresh["updated_at"] != expected_updated_at:
            if began:
                work.rollback()
            return 0
        for update in updates:
            work.execute("UPDATE send_queue SET status=?, payload=?, next_try_at=? WHERE id=? AND status=?",
                         update)
        if own_connection:
            work.commit()
        return len(updates)
    finally:
        if own_connection:
            work.close()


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


def lead_payload_current(match_request_id, payload, *, path=None):
    """Let legacy and broker rows pass; reject stale renter lead content."""
    fingerprint = (payload or {}).get("request_fingerprint")
    if not fingerprint:
        return True
    request = match.get_match_request(match_request_id, path=path)
    if (not request or not renter_owner.is_virtual_owner(request.get("broker_id"))
            or not str(request.get("client_id") or "").startswith(renter.VIRTUAL_CLIENT_PREFIX)):
        return True
    renter_id = request["client_id"][len(renter.VIRTUAL_CLIENT_PREFIX):]
    renter_request = renter.get_request(renter_id, path=path)
    if not renter_request:
        return False
    from renter import renter_rules
    return fingerprint == renter_rules.edit_fingerprint(renter_request)


def _queue_full_notices(match_request_id, *, now=None, path=None):
    """Queue one no-action broker notice for each non-sender in a full round."""
    now = _now() if now is None else now
    request = match.get_match_request(match_request_id, path=path)
    if not request or not match.request_open(request, now):
        return 0
    state = lead_priority.round_state(match_request_id, now, path=path)
    with closing(connect(path)) as conn:
        if lead_priority.held_count(
                match_request_id, conn=conn, include_renter_asked=False) < state["cap"]:
            return 0
        conn.execute(
            "UPDATE lead_rounds SET full_at=COALESCE(full_at,?)"
            " WHERE match_request_id=? AND round=?",
            (now, match_request_id, state["round"]))
        response_ids = {row[0] for row in conn.execute(
            "SELECT responder_broker_id FROM match_responses WHERE request_id=?",
            (match_request_id,)).fetchall()}
        queued = 0
        leads = conn.execute(
            "SELECT broker_id,payload FROM send_queue WHERE request_id=?"
            " AND kind=? AND status='sent'", (match_request_id, LEAD_KIND)).fetchall()
        for lead in leads:
            try:
                lead_round = int(json.loads(lead["payload"] or "{}").get("round") or 1)
            except (TypeError, ValueError):
                lead_round = 1
            if lead_round != state["round"] or lead["broker_id"] in response_ids:
                continue
            payload = {"request_id": match_request_id, "round": state["round"],
                       "limited": "full",
                       "text": "Yêu cầu này đã đủ môi giới trả lời rồi ạ."}
            existing = conn.execute(
                "SELECT id,payload FROM send_queue WHERE request_id=? AND broker_id=?"
                " AND kind='renter_lead_full'", (match_request_id, lead["broker_id"])).fetchone()
            previous_round = 0
            if existing:
                try:
                    previous_round = int(json.loads(existing["payload"] or "{}").get("round") or 0)
                except (TypeError, ValueError):
                    pass
            if existing and previous_round >= state["round"]:
                continue
            if existing:
                conn.execute(
                    "UPDATE send_queue SET payload=?,status='queued',attempts=0,next_try_at=?,"
                    " sent_at=NULL,attempted_at=NULL WHERE id=?",
                    (json.dumps(payload, ensure_ascii=False), now, existing["id"]))
            else:
                conn.execute(
                    "INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                    " VALUES ('renter_lead_full',?,?,?,'queued',0,?)",
                    (match_request_id, lead["broker_id"],
                     json.dumps(payload, ensure_ascii=False), now))
            queued += 1
        conn.commit()
    return queued


def _board_work(path=None):
    with closing(connect(path)) as conn:
        pending = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_requests WHERE status IN ('open','proposed')"
            " AND board_message_id IS NULL ORDER BY created_at").fetchall()]
        closing_rows = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_requests WHERE status IN ('closed','expired','chosen')"
            " AND board_message_id IS NOT NULL AND board_closed_at IS NULL ORDER BY created_at").fetchall()]
        editing_rows = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_requests WHERE status IN ('open','proposed')"
            " AND board_message_id IS NOT NULL ORDER BY created_at").fetchall()]
    for row in pending + closing_rows + editing_rows:
        row["parsed_fields"] = json.loads(row.get("parsed_fields") or "{}")
        row["match_request_ids"] = json.loads(row.get("match_request_ids") or "[]")
        row["match_request_id"] = row["match_request_ids"][0] if row["match_request_ids"] else None
        request = match.get_match_request(row["match_request_id"], path=path) if row["match_request_id"] else None
        shown = dict(row)
        shown["requirements_summary"] = (request or {}).get("requirements_summary") or ""
        row["board_text"] = renter_post.mask_contacts(renter_post.build_broker_post(shown))
        row["board_text_hash_new"] = hashlib.sha256(row["board_text"].encode("utf-8")).hexdigest()
    editing_rows = [row for row in editing_rows if row.get("board_text_hash") != row["board_text_hash_new"]]
    return pending, closing_rows, editing_rows


def mark_board_posted(renter_request_id, message_id, board_text=None, *, path=None):
    with closing(connect(path)) as conn:
        digest = hashlib.sha256(board_text.encode("utf-8")).hexdigest() if board_text is not None else None
        conn.execute("UPDATE renter_requests SET board_message_id=?, board_text_hash=COALESCE(?,board_text_hash)"
                     " WHERE id=? AND board_message_id IS NULL", (message_id, digest, renter_request_id))
        conn.commit()


def mark_board_synced(renter_request_id, board_text, *, path=None):
    digest = hashlib.sha256(board_text.encode("utf-8")).hexdigest()
    with closing(connect(path)) as conn:
        conn.execute("UPDATE renter_requests SET board_text_hash=? WHERE id=?", (digest, renter_request_id))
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
        refresh_leads(mr_id, now=now, path=path)
        scan_request(mr_id, now=now, path=path)
        _queue_full_notices(mr_id, now=now, path=path)
        scanned.append(mr_id)
    pending, closing_rows, editing_rows = _board_work(path=path)
    return {"bridged": bridged, "scanned": scanned,
            "board_posts": pending, "board_closures": closing_rows, "board_edits": editing_rows}
