"""Broadcast matching, responses, propose flow."""
from contextlib import closing, contextmanager
from .core import connect, _now
from core import config
from . import settings
from .listings import count_broker_listings
from .brokers import bump_match_stats, get_broker
import json
import threading
import uuid
import time


def request_criteria(request, path=None):
    """Return the complete matching input for one cross-broker request.

    This is deliberately a data-layer reader.  It keeps the request-facing
    callers from rebuilding a partial client dictionary and includes the two
    policy fields that the matcher consumes but the old helper omitted.
    """
    from .clients import get_client
    from .matching import client_criteria

    request = request or {}
    snapshot = request.get("requirements_snapshot")
    if snapshot:
        try:
            saved = json.loads(snapshot) if isinstance(snapshot, str) else snapshot
            if isinstance(saved, dict) and saved:
                return saved
        except (ValueError, TypeError):
            pass
    client = get_client(request.get("client_id"), path=path) if request.get("client_id") else None
    criteria = client_criteria(client or {})
    # Renter virtual clients keep the original parsed fields in requirements_raw.
    # Older rows did not mirror budget_approx into the dedicated client column.
    if str(request.get("client_id") or "").startswith("renter-client:"):
        try:
            raw_fields = json.loads((client or {}).get("requirements_raw") or "{}")
        except (TypeError, ValueError):
            raw_fields = {}
        if isinstance(raw_fields, dict) and "budget_approx" in raw_fields:
            criteria["budget_approx"] = bool(raw_fields["budget_approx"])
    criteria["pets"] = (client or {}).get("pets")
    criteria["status"] = (client or {}).get("status")
    return criteria


def request_matching_listings(request, *, responder_broker_id=None,
                              limit=30, path=None, include_invited_near=False):
    """Return the receiving broker's shared ranked listing result."""
    from . import matching

    criteria = request_criteria(request, path=path)
    if not matching.client_is_matchable(criteria):
        return matching._empty()
    responder = (responder_broker_id or request.get("responder_broker_id")
                 or request.get("receiver_broker_id"))
    if not responder:
        raise ValueError("responder_broker_id is required for cross-broker matching")
    result = matching.responder_candidates(responder, criteria, limit=None)
    if include_invited_near:
        from . import near_match
        if near_match.broker_was_invited(request.get("id"), responder, path=path):
            exact_ids = {item["listing"]["id"] for item in result.get("items") or []}
            result["items"] += [item for item in near_match.broker_items(
                request.get("id"), responder, path=path) if item["listing"]["id"] not in exact_ids]
            result["total"] = len(result["items"])
    if limit is not None:
        result["items"] = result["items"][:max(0, int(limit))]
    return result


def request_has_matching_listing(request, *, responder_broker_id=None,
                                 minimum_score=40, path=None):
    """Whether a request has at least one ranked listing at the gate score."""
    result = request_matching_listings(
        request, responder_broker_id=responder_broker_id, limit=None, path=path)
    return any(float(item.get("score", 0)) >= minimum_score
               for item in result.get("items", []))


def request_summary_line(request, path=None):
    """Build a compact, privacy-safe summary from request criteria."""
    c = request_criteria(request, path=path)
    bedrooms = c.get("accepted_bedrooms") or ([] if c.get("bedrooms") is None else [c.get("bedrooms")])
    bedroom_text = ""
    if bedrooms:
        from .client_rules import bedroom_choices_label
        bedroom_text = bedroom_choices_label(bedrooms)
    areas = c.get("accepted_areas") or []
    area_text = ", ".join(str(x) for x in areas)
    if area_text and c.get("ward"):
        from .client_rules import client_area_label
        ward_text = client_area_label({"ward": c["ward"]})
        if ward_text:
            area_text += " · " + ward_text
    if not area_text:
        from .client_rules import client_area_label
        area_text = client_area_label(c)
    parts = [x for x in (bedroom_text, area_text) if x]
    if c.get("excluded_areas"):
        labels = []
        for area in c["excluded_areas"]:
            if isinstance(area, dict):
                # CLIENTREAD: a building exclusion shows its name.
                label = (area.get("building") or (area.get("name") if area.get("level") == "building" else None)
                         or area.get("ward") or area.get("district"))
            else:
                label = area
            if label:
                labels.append(str(label))
        if labels:
            parts.append("trừ " + ", ".join(labels))
    if c.get("budget_min") is not None and c.get("budget_max") is not None:
        parts.append(f"{int(c['budget_min']) // 1_000_000}tr-"
                     f"{int(c['budget_max']) // 1_000_000}tr")
    elif c.get("budget_max") is not None:
        parts.append(f"dưới {int(c['budget_max']) // 1_000_000}tr")
    if c.get("property_type"):
        from .send_message import property_type_label
        parts.append(property_type_label(c["property_type"]))
    return " · ".join(parts)



def public_request_criteria(request, path=None):
    """Return only non-identifying requirement fields for a propose page."""
    criteria = request_criteria(request, path=path)
    allowed = {
        "budget_min", "budget_max", "bedrooms", "district", "ward",
        "property_type", "accepted_bedrooms", "accepted_areas",
        "excluded_areas", "budget_approx", "pets", "status",
    }
    return {key: value for key, value in criteria.items() if key in allowed}


def get_match_response(request_id, responder_broker_id, path=None):
    """One broker's response row for a request (or None)."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, responder_broker_id),
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def set_match_consent(request_id, responder_broker_id, requester_consent=None,
                      responder_consent=None, path=None, requester_only_if_unset=False):
    """Set one side's consent flag. Returns (row_dict, just_unlocked).

    just_unlocked is True only on the transition to both-consented."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, responder_broker_id),
        ).fetchone()
        if not row:
            conn.close()
            return None, False
        was = bool(row["requester_consent"]) and bool(row["responder_consent"])
        sets, vals = [], []
        if requester_consent is not None:
            sets.append("requester_consent = ?")
            vals.append(1 if requester_consent else 0)
        if responder_consent is not None:
            sets.append("responder_consent = ?")
            vals.append(1 if responder_consent else 0)
        if sets:
            vals.extend([_now(), request_id, responder_broker_id])
            where = " WHERE request_id = ? AND responder_broker_id = ?"
            if requester_only_if_unset and requester_consent is True:
                where += " AND requester_consent = 0"
            changed = conn.execute(
                f"UPDATE match_responses SET {', '.join(sets)}, updated_at = ?"
                + where,
                vals,
            ).rowcount == 1
            if changed:
                conn.commit()
            row = conn.execute(
                "SELECT * FROM match_responses"
                " WHERE request_id = ? AND responder_broker_id = ?",
                (request_id, responder_broker_id),
            ).fetchone()
        conn.close()
        d = dict(row)
        just = (not was) and bool(d["requester_consent"]) \
            and bool(d["responder_consent"])
        if requester_only_if_unset:
            d["_requester_changed"] = changed
        return d, just


def decline_connect(request_id, responder_broker_id, path=None):
    """Reset consent and count a decline for the shared Connect rule."""
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM match_responses WHERE request_id = ? AND responder_broker_id = ?",
                           (request_id, responder_broker_id)).fetchone()
        if not row:
            return None
        conn.execute("UPDATE match_responses SET requester_consent = 0, responder_consent = 0, decline_count = decline_count + 1, updated_at = ? WHERE request_id = ? AND responder_broker_id = ?",
                     (_now(), request_id, responder_broker_id))
        conn.commit()
        return dict(conn.execute("SELECT * FROM match_responses WHERE request_id = ? AND responder_broker_id = ?",
                                 (request_id, responder_broker_id)).fetchone())


def match_overview_stats(path=None):
    """Aggregate match demand stats for the admin dashboard.

    Returns {"week": {...}, "month": {...}} with requests/responses/unlocks.
    Unlocks count mutual-consent pairs (updated_at used as unlock proxy)."""
    from .renter import PLATFORM_BROKER_ID
    now = _now()
    out = {}
    with closing(connect(path)) as conn:
        for days, key in ((7, "week"), (30, "month")):
            cutoff = now - days * 86400
            req = conn.execute(
                "SELECT COUNT(*) c FROM match_requests WHERE created_at >= ? AND broker_id > 0",
                (cutoff,),
            ).fetchone()["c"]
            renter_req = conn.execute(
                "SELECT COUNT(*) c FROM match_requests WHERE created_at >= ? AND broker_id = ?",
                (cutoff, PLATFORM_BROKER_ID),
            ).fetchone()["c"]
            resp = conn.execute(
                "SELECT COUNT(*) c FROM match_responses WHERE created_at >= ?",
                (cutoff,),
            ).fetchone()["c"]
            unl = conn.execute(
                "SELECT COUNT(*) c FROM match_responses"
                " WHERE requester_consent = 1 AND responder_consent = 1"
                " AND updated_at >= ?",
                (cutoff,),
            ).fetchone()["c"]
            out[key] = {"requests": req, "renter_requests": renter_req,
                        "responses": resp, "unlocks": unl}
        conn.close()
        return out


def top_match_requesters(limit=5, path=None):
    """Brokers ranked by match_requests_sent."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT user_id, username, display_name, name, match_requests_sent"
            " FROM brokers WHERE match_requests_sent > 0 AND user_id > 0"
            " ORDER BY match_requests_sent DESC LIMIT ?",
            (limit,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def top_match_responders(limit=5, path=None):
    """Brokers ranked by number of match responses sent."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT responder_broker_id AS user_id, COUNT(*) AS n"
            " FROM match_responses GROUP BY responder_broker_id"
            " ORDER BY n DESC LIMIT ?",
            (limit,),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            b = get_broker(r["user_id"], path=path) or {}
            out.append({
                "user_id": r["user_id"],
                "responses": r["n"],
                "username": b.get("username"),
                "display_name": b.get("display_name") or b.get("name"),
            })
        return out


MATCH_REQUEST_STATUSES = ("open", "matched", "closed")


def may_connect(request_id, owner_id, responder_id, path=None):
    """Authorize Connect for the request owner and a proposer only."""
    request = get_match_request(request_id, path=path)
    if not request or request.get("status") not in OPEN_REQUEST_STATUSES:
        return "closed"
    if int(request.get("broker_id")) != int(owner_id):
        return "not_owner"
    response = get_match_response(request_id, responder_id, path=path)
    if not response or not _row_listing_ids(response) or int(response.get("decline_count") or 0) >= 2:
        return "not_proposer"
    return "ok"


def _close_notice_rows(request_id, reason, path=None):
    request = get_match_request(request_id, path=path)
    if not request:
        return []
    from . import renter_owner
    renter_request_id = renter_owner._renter_id(request)
    if renter_request_id:
        from . import renter
        current = renter.get_request(renter_request_id, path=path)
        if current and current.get("status") == "chosen":
            return []
    with closing(connect(path)) as conn:
        already = conn.execute(
            "SELECT close_notified_at FROM match_requests WHERE id = ?",
            (request_id,)).fetchone()[0]
        if already:
            return []
        now = _now()
        conn.execute(
            "UPDATE match_requests SET close_notified_at = ?, closed_at = COALESCE(closed_at, ?), updated_at = ? WHERE id = ?",
            (now, now, now, request_id))
        conn.commit()
        rows = [dict(row) for row in conn.execute(
            "SELECT responder_broker_id, messages, listing_ids FROM match_responses WHERE request_id = ?",
            (request_id,)).fetchall()]
    delivery = renter_owner.owner_delivery(request, path=path)
    if delivery["route"] != "broker":
        request_id_renter = renter_owner._renter_id(request)
        from . import renter
        renter_row = renter.get_request(request_id_renter, path=path) if request_id_renter else None
        with closing(connect(path)) as conn:
            seen = {r[0] for r in conn.execute(
                "SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND client_id IS NOT NULL",
                (request_id_renter,)).fetchall()}
        rows = [r for r in rows if _row_listing_ids(r) and r["responder_broker_id"] not in seen]
    suffix = " hết hạn" if reason == "expired" else ""
    text = f"Yêu cầu này đã đóng{suffix} ({request.get('requirements_summary') or ''})."
    notices = [{"kind": "closed", "broker_id": r["responder_broker_id"],
             "request_id": request_id, "summary": request.get("requirements_summary") or "",
             "text_vi": text, "reason": reason} for r in rows]
    if reason == "expired" and delivery["route"] == "broker":
        notices.append({"kind": "closed", "broker_id": delivery["chat_id"],
                        "request_id": request_id, "summary": request.get("requirements_summary") or "",
                        "text_vi": text, "reason": reason})
    relay_text = "Yêu cầu này đã đóng, em thôi chuyển tin nữa."
    for r in rows:
        try:
            messages = json.loads(r["messages"] or "[]")
        except (ValueError, TypeError):
            messages = []
        if messages and delivery["route"] == "broker":
            notices.extend((
                {"kind": "relay_closed", "broker_id": delivery["chat_id"], "request_id": request_id, "text_vi": relay_text},
                {"kind": "relay_closed", "broker_id": r["responder_broker_id"], "request_id": request_id, "text_vi": relay_text},
            ))
    return notices


def close_request(request_id, reason="closed_by_owner", path=None):
    """Close once and return the private notices required by every close path."""
    request = get_match_request(request_id, path=path)
    if not request or request.get("status") == "closed":
        return []
    update_match_request(request_id, path=path, status="closed",
                         closed_reason=reason or "closed_by_owner")
    return _close_notice_rows(request_id, reason, path=path)


def close_requests_for_client(client_id, reason="client_cancelled", path=None):
    """Close every active (open/matched) request of ``client_id`` (incl. XBROKER2).

    Goes through close_match_request(notify=False): the responders' "closed"
    notice is left for pending_close_notices (close_notified_at stays NULL).
    Returns the closed request ids."""
    with closing(connect(path)) as conn:
        ids = [r[0] for r in conn.execute(
            "SELECT id FROM match_requests WHERE client_id = ?"
            " AND status IN ('open', 'matched')", (client_id,)).fetchall()]
    for request_id in ids:
        close_match_request(request_id, reason=reason, path=path, notify=False)
    return ids


def mark_requirement_changed(client_id, changed_fields, path=None, *, renter_batch=False,
                             now=None, conn=None):
    """Mark open requests when matching criteria (not identity/notes) changes."""
    relevant = set(changed_fields) & {
        "budget_min", "budget_max", "bedrooms", "district", "ward",
        "property_type", "urgency", "move_in_date", "pets", "lease_months",
        "accepted_bedrooms", "accepted_areas", "excluded_areas", "budget_approx",
    }
    if not relevant:
        return []
    out = []
    if conn is None:
        with closing(connect(path)) as own_conn:
            result = mark_requirement_changed(
                client_id, changed_fields, path=path, renter_batch=renter_batch,
                now=now, conn=own_conn)
            own_conn.commit()
            return result
    own_connection = False
    work = conn
    try:
        rows = work.execute(
            "SELECT * FROM match_requests WHERE client_id = ? AND status IN ('open','matched')",
            (client_id,)).fetchall()
        now = _now() if now is None else now
        for row in rows:
            d = dict(row)
            criteria_changed = bool(relevant - {"urgency"})
            # SIMFIX 5 (Khanh 28/11): a renter edit counts every time, also inside the 5-minute sync window;
            # broker-side client edits keep one count per window.
            counts = criteria_changed and (renter_batch or not d.get("pending_sync"))
            count = int(d.get("change_count") or 0) + (1 if counts else 0)
            urgency = 1 if "urgency" in relevant else int(d.get("pending_urgency") or 0)
            # An old broadcast is already outside the five-minute batching
            # window when its owner edits it; the first edit must be visible
            # on the next bot tick (X4), while new broadcasts keep batching.
            first_edit_due = (not renter_batch and not d.get("pending_sync")
                              and d.get("created_at") is not None
                              and now - d["created_at"] > 299)
            change_at = now - 300 if first_edit_due else now
            work.execute(
                "UPDATE match_requests SET pending_sync = 1, last_change_at = ?, change_count = ?, pending_urgency = ?, updated_at = ? WHERE id = ?",
                (change_at, count, urgency, now, d["id"]))
            out.append(d["id"])
        if own_connection:
            work.commit()
    finally:
        if own_connection:
            work.close()
    return out


def sync_requirement_change(request_id, now=None, path=None):
    """Consume a due five-minute sync and return notices for the bot."""
    now = _now() if now is None else now
    request = get_match_request(request_id, path=path)
    if not request or not request.get("pending_sync"):
        return []
    if (request.get("last_change_at") or now) > now - 299:
        return []
    count = int(request.get("change_count") or 0)
    urgency_changed = bool(request.get("pending_urgency"))
    from . import renter_owner
    renter_request = renter_owner.is_virtual_owner(request.get("broker_id"))
    from . import xbroker as xbroker_mod
    is_x2 = (not renter_request
             and xbroker_mod.is_xbroker_request(request_id, path=path))
    delivery = renter_owner.owner_delivery(request, path=path)
    if count > 3:
        with closing(connect(path)) as conn:
            if renter_request:
                cur = conn.execute(
                    "UPDATE match_requests SET pending_sync = 0, updated_at = ?"
                    " WHERE id = ? AND updated_at = ?",
                    (now, request_id, request.get("updated_at")))
                if not cur.rowcount:
                    conn.commit()
                    return []
            else:
                conn.execute("UPDATE match_requests SET pending_sync = 0, updated_at = ? WHERE id = ?", (now, request_id))
            conn.commit()
        return ([{"kind": "change_limit", "broker_id": delivery["chat_id"], "request_id": request_id,
                 "text_vi": "Yêu cầu đã đổi quá 3 lần; đóng yêu cầu và mở yêu cầu mới nhé.",
                  "summary": request.get("requirements_summary") or ""}]
                if delivery["route"] == "broker" else [])
    live_request = dict(request)
    live_request.pop("requirements_snapshot", None)
    live_summary = request_summary_line(live_request, path=path)
    with closing(connect(path)) as conn:
        snapshot = json.dumps(request_criteria(live_request, path=path), ensure_ascii=False)
        if renter_request:
            cur = conn.execute(
                "UPDATE match_requests SET pending_sync = 0, requirements_summary = ?,"
                " requirements_snapshot = ?, pending_urgency = 0, updated_at = ?"
                " WHERE id = ? AND updated_at = ?",
                (live_summary, snapshot, now, request_id, request.get("updated_at")))
            if not cur.rowcount:
                conn.commit()
                return []
        else:
            conn.execute("UPDATE match_requests SET pending_sync = 0, requirements_summary = ?, requirements_snapshot = ?, pending_urgency = 0, updated_at = ? WHERE id = ?",
                         (live_summary, snapshot, now, request_id))
        conn.commit()
        rows = conn.execute("SELECT * FROM match_responses WHERE request_id = ?", (request_id,)).fetchall()
    request["requirements_summary"] = live_summary
    text = f"Khách vừa đổi nhu cầu; cập nhật nhu cầu lần {count}/3: {live_summary}"
    notices = ([{"kind": "sync_owner", "broker_id": delivery["chat_id"], "request_id": request_id,
              "text_vi": text, "summary": live_summary,
              "urgency": request.get("urgency") or "normal",
               "urgency_changed": urgency_changed, "group_message_id": request.get("group_message_id"),
              "client_id": request.get("client_id")}]
               if delivery["route"] == "broker" else [])
    for r in rows:
        candidates = request_matching_listings(live_request, responder_broker_id=r["responder_broker_id"], limit=None, path=path)
        items = candidates.get("items", [])
        matching_ids = {item.get("listing", {}).get("id") for item in items}
        proposed_ids = _row_listing_ids(dict(r))
        prior_struck = _row_listing_ids({"listing_ids": r["struck_listing_ids"]})
        stopped_ids = [listing_id for listing_id in proposed_ids
                       if listing_id not in matching_ids and listing_id not in prior_struck]
        if items:
            def _brief(item):
                p = item.get("listing", {}).get("parsed", {})
                from .listing_rules import listing_display_name
                price = p.get("price_vnd")
                price_text = f"{int(price) // 1_000_000}tr" if price else ""
                return "🏠 " + " ".join(
                    x for x in (listing_display_name(p), price_text) if x)
            detail = "\n".join(_brief(i) for i in items)
            if is_x2:
                holder_text = f"Khách vừa đổi nhu cầu; em cập nhật căn phù hợp.\n{detail}"
            else:
                holder_text = f"Khách vừa đổi nhu cầu; em cập nhật căn phù hợp, đặt lại đủ 60 phút nhé.\n{detail}"
            if renter_request:
                holder_text = f"Khách thuê vừa đổi nhu cầu: {live_summary}"
            if not is_x2:
                with closing(connect(path)) as conn:
                    conn.execute("UPDATE match_responses SET created_at = ?, updated_at = ? WHERE request_id = ? AND responder_broker_id = ? AND listing_ids = '[]'",
                                 (now, now, request_id, r["responder_broker_id"]))
                    conn.commit()
        else:
            holder_text = "Khách vừa đổi nhu cầu; hiện không còn căn phù hợp với nhu cầu mới."
            if renter_request:
                holder_text += f" Nhu cầu mới: {live_summary}"
        should_strike = bool(stopped_ids and (renter_request or not items))
        if renter_request and stopped_ids:
            holder_text += " Một căn đã đề xuất không còn phù hợp với nhu cầu mới."
        if should_strike:
            struck = list(dict.fromkeys(prior_struck + stopped_ids))
            with closing(connect(path)) as conn:
                conn.execute("UPDATE match_responses SET struck_listing_ids = ? WHERE request_id = ? AND responder_broker_id = ?",
                             (json.dumps(struck), request_id, r["responder_broker_id"]))
                conn.commit()
        notices.append({"kind": "sync_holder", "broker_id": r["responder_broker_id"], "request_id": request_id,
                        "text_vi": holder_text, "summary": live_summary})
    return notices


def create_match_request(broker_id, client_id, requirements_summary,
                         urgency="normal", path=None):
    if urgency not in ("urgent", "normal", "low"):
        urgency = "normal"
    mr_id = "mr:" + uuid.uuid4().hex[:12]
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT INTO match_requests (id, broker_id, client_id,"
            " requirements_summary, urgency, status, group_message_id,"
            " created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, 'open', NULL, ?, ?)",
            (mr_id, broker_id, client_id, requirements_summary, urgency,
             now, now),
        )
        conn.commit()
        conn.close()
        from . import renter_owner
        if not renter_owner.is_virtual_owner(broker_id):
            bump_match_stats(broker_id, path=path, requests_sent=1)
        return mr_id


def delete_match_request(mr_id, path=None):
    """Remove a just-created request and refund its sent-request counter."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT broker_id FROM match_requests WHERE id = ?", (mr_id,)
        ).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM match_requests WHERE id = ?", (mr_id,))
        conn.commit()
    from . import renter_owner
    if not renter_owner.is_virtual_owner(row["broker_id"]):
        bump_match_stats(row["broker_id"], path=path, requests_sent=-1)
    return True


def get_match_request(mr_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_requests WHERE id = ?", (mr_id,)
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def get_match_request_by_group_message(group_message_id, path=None):
    """Find an OPEN request by its Telegram group message id."""
    expire_old_requests(path=path)
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_requests"
            " WHERE group_message_id = ? AND status = 'open'",
            (group_message_id,),
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def list_broker_requests(broker_id, status=None, limit=50, path=None):
    expire_old_requests(path=path)
    conds = ["broker_id = ?"]
    vals = [broker_id]
    if status:
        conds.append("status = ?")
        vals.append(status)
    vals.append(limit)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM match_requests WHERE " + " AND ".join(conds) +
            " ORDER BY updated_at DESC LIMIT ?",
            vals,
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def list_open_requests(broker_id=None, path=None):
    """All open requests; optionally scoped to one broker."""
    expire_old_requests(path=path)
    if broker_id is None:
        sql = ("SELECT * FROM match_requests WHERE status = 'open'"
               " ORDER BY updated_at DESC")
        vals = []
    else:
        sql = ("SELECT * FROM match_requests WHERE broker_id = ?"
               " AND status = 'open' ORDER BY updated_at DESC")
        vals = [broker_id]
    with closing(connect(path)) as conn:
        rows = conn.execute(sql, vals).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def update_match_request(mr_id, path=None, **fields):
    allowed = {"status", "group_message_id", "requirements_summary",
               "closed_reason"}
    sets = ", ".join(f"{k} = ?" for k in fields if k in allowed)
    if not sets:
        return
    vals = [fields[k] for k in fields if k in allowed]
    vals.extend([_now(), mr_id])
    with closing(connect(path)) as conn:
        conn.execute(
            f"UPDATE match_requests SET {sets}, updated_at = ? WHERE id = ?",
            vals,
        )
        conn.commit()
        conn.close()


def close_match_request(mr_id, reason="closed_by_owner", path=None, notify=True):
    """Close a request: status AND closed_reason (X7: the web list used to
    read only closed_reason, so a bot-closed request stayed listed)."""
    if notify:
        return close_request(mr_id, reason=reason, path=path)
    update_match_request(mr_id, path=path, status="closed",
                         closed_reason=reason or "closed_by_owner")
    return []


def pending_close_notices(path=None):
    """Atomically claim notifications for requests closed outside the bot UI."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id, closed_reason FROM match_requests WHERE status = 'closed' AND close_notified_at IS NULL"
            ).fetchall()
    return [n for row in rows for n in _close_notice_rows(row["id"], row["closed_reason"] or "closed", path=path)]


def request_by_group_message(group_message_id, path=None):
    """The request behind a group message, whatever its status (the bot
    answers a reply to a closed request with the shared refusal)."""
    expire_old_requests(path=path)
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_requests WHERE group_message_id = ?"
            " ORDER BY created_at DESC LIMIT 1",
            (group_message_id,),
        ).fetchone()
        return dict(row) if row else None


BROADCAST_EXPIRE_DAYS = 7  # broadcasts auto-close after this long


MAX_RESPONDERS = 3         # max brokers that can respond to one broadcast


_READ_ONLY = threading.local()


@contextmanager
def no_sweep():
    """RANUT 08/12 buoc 4: a web GET only reads. Inside this block expire_old_requests() does nothing.

    Measured: the sweep takes SQLite's write lock (UPDATE renter_requests ... even when no row changes), so a GET
    /api/today waited the whole time the bot held a write (bot writes 400 ms -> GET sweep 437 ms, a plain read 11 ms);
    /api/today ran it twice per call. The bot's outbox_housekeeping job runs the same sweep every 30 s, and
    request_open() already treats a request older than BROADCAST_EXPIRE_DAYS as closed for readers."""
    _READ_ONLY.depth = getattr(_READ_ONLY, "depth", 0) + 1
    try:
        yield
    finally:
        _READ_ONLY.depth -= 1


def expire_old_requests(days=BROADCAST_EXPIRE_DAYS, path=None):
    """Auto-close stale open/matched requests. Returns count closed (0 inside no_sweep())."""
    if getattr(_READ_ONLY, "depth", 0):
        return 0
    cutoff = _now() - days * 86400
    now = _now()
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id FROM match_requests WHERE status IN ('open', 'matched') AND created_at < ?",
            (cutoff,)).fetchall()
    for row in rows:
        close_match_request(row["id"], reason="expired", path=path, notify=False)
    from . import renter_owner
    renter_owner.sync_closed(now=now, path=path)
    return len(rows)


def broadcast_stats(broker_id, path=None):
    """Broadcast counts for rate limits. Every successful broadcast creates
    a match_requests row, so stats derive from it (no separate table)."""
    now = _now()
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT"
            " SUM(CASE WHEN created_at > ? THEN 1 ELSE 0 END) AS d24,"
            " SUM(CASE WHEN created_at > ? THEN 1 ELSE 0 END) AS d7,"
            " MA" "X(created_at) AS last_at"
            " FROM match_requests WHERE broker_id = ?",
            (now - 86400, now - 7 * 86400, broker_id),
        ).fetchone()
        conn.close()
        return {
            "last_24h": row["d24"] or 0,
            "last_7d": row["d7"] or 0,
            "last_at": row["last_at"],
        }


def open_request_for_client(broker_id, client_id, path=None):
    """Any active (open/matched) broadcast request for this client?"""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_requests WHERE broker_id = ? AND client_id = ?"
            " AND status IN ('open', 'matched')"
            " ORDER BY updated_at DESC LIMIT 1",
            (broker_id, client_id),
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def can_broadcast(broker_id, client=None, path=None):
    """All anti-spam checks before posting to the group.

    Returns (ok, reason, info). reason is None when ok, otherwise one of:
    low_urgency | already_open |
    daily_limit | weekly_limit | cooldown.
    """
    expire_old_requests(path=path)
    now = _now()

    # XBROKER2 (Khanh 17/11): the old '>= 10 submitted listings' gate is gone.

    # 2. urgency filter: only urgent/normal can broadcast
    urg = (client or {}).get("urgency") or "normal"
    if urg not in ("urgent", "normal"):
        return False, "low_urgency", {"urgency": urg}

    # 3. one active broadcast per client
    cid = (client or {}).get("id")
    if cid and open_request_for_client(broker_id, cid, path=path):
        return False, "already_open", {"client_name": client.get("name")}

    # 4/5/6. rate limits
    stats = broadcast_stats(broker_id, path=path)
    if stats["last_24h"] >= settings.get("BROADCAST_DAILY_LIMIT", path):
        return False, "daily_limit", {
            "daily_limit": settings.get("BROADCAST_DAILY_LIMIT", path)}
    if stats["last_7d"] >= settings.get("BROADCAST_WEEKLY_LIMIT", path):
        return False, "weekly_limit", {
            "weekly_limit": settings.get("BROADCAST_WEEKLY_LIMIT", path)}
    if stats["last_at"]:
        hours_since = (now - stats["last_at"]) / 3600
        if hours_since < settings.get("BROADCAST_COOLDOWN_HOURS", path):
            return False, "cooldown", {
                "hours_since": hours_since,
                "hours_left": settings.get("BROADCAST_COOLDOWN_HOURS", path) - hours_since}
    return True, None, stats


def _with_unlimited_broadcast(legacy_can_broadcast):
    """Add the configured quota exemption without changing the legacy gate."""
    def can_broadcast_unlimited(broker_id, client=None, path=None):
        from .gate import is_unlimited

        if not is_unlimited(broker_id):
            return legacy_can_broadcast(broker_id, client=client, path=path)

        expire_old_requests(path=path)
        urgency = (client or {}).get("urgency") or "normal"
        if urgency not in ("urgent", "normal"):
            return False, "low_urgency", {"urgency": urgency}

        client_id = (client or {}).get("id")
        if client_id and open_request_for_client(
                broker_id, client_id, path=path):
            return False, "already_open", {"client_name": client.get("name")}

        return True, None, broadcast_stats(broker_id, path=path)

    return can_broadcast_unlimited


can_broadcast = _with_unlimited_broadcast(can_broadcast)


def record_broadcast(broker_id, path=None):
    """Hook called right after a broadcast posts successfully. The
    match_requests row created by create_match_request() IS the record —
    broadcast_stats() reads it — so this returns current stats as a
    confirmation hook for the anti-spam flow."""
    return broadcast_stats(broker_id, path=path)


def add_match_response(request_id, responder_broker_id, responder_username=None,
                       listing_id=None, listing_ids=None, match_scores=None,
                       path=None):
    """Record one broker's response. Returns (ok, response_count).
    ok=False when this broker already responded (deduped).
    listing_ids/match_scores are stored as JSON (set after scoring passes)."""
    with closing(connect(path)) as conn:
        exists = conn.execute(
            "SELECT 1 FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, responder_broker_id),
        ).fetchone()
        if exists:
            n = conn.execute(
                "SELECT COUNT(*) c FROM match_responses WHERE request_id = ?",
                (request_id,),
            ).fetchone()["c"]
            conn.close()
            return False, n
        lids = listing_ids or ([listing_id] if listing_id else [])
        now = _now()
        conn.execute(
            "INSERT INTO match_responses (id, request_id, responder_broker_id,"
            " responder_username, listing_id, listing_ids, match_scores,"
            " messages, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, '[]', ?, ?)",
            ("mresp:" + uuid.uuid4().hex[:12], request_id, responder_broker_id,
             responder_username, lids[0] if lids else listing_id,
             json.dumps(lids, ensure_ascii=False),
             json.dumps(match_scores or {}, ensure_ascii=False),
             now, now),
        )
        n = conn.execute(
            "SELECT COUNT(*) c FROM match_responses WHERE request_id = ?",
            (request_id,),
        ).fetchone()["c"]
        conn.commit()
        conn.close()
        # analytics: requester gained a response; responder was active
        req = get_match_request(request_id, path=path)
        from . import renter_owner
        if req and not renter_owner.is_virtual_owner(req["broker_id"]):
            bump_match_stats(req["broker_id"], path=path, responses_received=1)
        bump_match_stats(responder_broker_id, path=path)
        return True, n


def has_responded(request_id, responder_broker_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT 1 FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, responder_broker_id),
        ).fetchone()
        conn.close()
        return bool(row)


def count_responses(request_id, path=None):
    with closing(connect(path)) as conn:
        n = conn.execute(
            "SELECT COUNT(*) c FROM match_responses WHERE request_id = ?",
            (request_id,),
        ).fetchone()["c"]
        conn.close()
        return n


def list_responses(request_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM match_responses WHERE request_id = ?"
            " ORDER BY created_at ASC",
            (request_id,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def offers_for_requests(match_request_ids, path=None):
    """Read every non-empty proposal for the supplied match requests."""
    ids = list(dict.fromkeys(match_request_ids or []))
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM match_responses"
            f" WHERE request_id IN ({marks}) AND listing_ids != '[]'"
            " ORDER BY created_at ASC, id ASC", ids
        ).fetchall()
        return [dict(row) for row in rows]


def mark_responses_seen(request_id, path=None):
    """Broker opened the response list — stop the 'unseen' nag."""
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE match_requests SET responses_seen_at = ?, updated_at = ?"
            " WHERE id = ?",
            (_now(), _now(), request_id),
        )
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def unseen_match_responses(broker_id, min_hours=24, path=None):
    """Broadcast requests with responses the broker hasn't looked at for
    min_hours+ hours. Returns [{request, response_count, latest_at}]."""
    cutoff = _now() - min_hours * 3600
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT mr.*, COUNT(msp.id) AS n_resp, MA" "X(msp.created_at) AS latest_at"
            " FROM match_requests mr"
            " JOIN match_responses msp ON msp.request_id = mr.id"
            " WHERE mr.broker_id = ? AND mr.status IN ('open', 'matched')"
            " GROUP BY mr.id"
            " HAVING n_resp > 0 AND MA" "X(msp.created_at) < ?"
            " AND (mr.responses_seen_at IS NULL"
            " OR mr.responses_seen_at < MA" "X(msp.created_at))",
            (broker_id, cutoff),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


PROPOSE_TIMEOUT_SECONDS = 3600  # 1 hour to submit after reserving


PROPOSE_MAX_LISTINGS = 5


def set_match_request_expiry(request_id, seconds=PROPOSE_TIMEOUT_SECONDS,
                             path=None):
    """Set expires_at for a match request (called when broadcast goes out)."""
    with closing(connect(path)) as conn:
        conn.execute(
            "UPDATE match_requests SET expires_at = ?, updated_at = ?"
            " WHERE id = ?",
            (_now() + seconds, _now(), request_id),
        )
        conn.commit()
        conn.close()


def check_broker_slot(request_id, broker_id, path=None):
    """True if this broker has a reserved slot (a response row exists; the
    stored rows are the only slot record, round RX)."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT 1 FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, broker_id),
        ).fetchone()
        conn.close()
        return bool(row)


def get_propose_request(request_id, path=None):
    """Full request dict with client requirements for the propose view."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT mr.*, c.budget_min, c.budget_max, c.bedrooms, c.district,"
            " c.property_type, c.requirements_raw, c.urgency AS client_urgency"
            " FROM match_requests mr"
            " LEFT JOIN clients c ON c.id = mr.client_id"
            " WHERE mr.id = ?",
            (request_id,),
        ).fetchone()
        conn.close()
        if not row:
            return None
        return dict(row)


def stamp_added(old_ids, old_added, new_ids, created_at, now):
    """OFFERNEW: per-home join time. Homes already there keep their stamp (or the row created_at when the row is
    old and has none); homes new to the row get `now`. Returns the JSON text to store."""
    try:
        stamps = json.loads(old_added) if isinstance(old_added, str) else dict(old_added or {})
    except (TypeError, ValueError):
        stamps = {}
    stamps = stamps if isinstance(stamps, dict) else {}
    known = set(old_ids or [])
    out = {}
    for lid in new_ids or []:
        if lid in stamps:
            out[lid] = stamps[lid]
        elif lid in known:
            out[lid] = created_at
        else:
            out[lid] = now
    return json.dumps(out)


def save_propose_response(request_id, broker_id, listing_ids, match_scores=None,
                          path=None):
    """Save/update a broker's proposed listings. Returns True on success,
    False (nothing written) when an XBROKER2 cap refuses it."""
    from . import xbroker as _xb
    if _xb.proposal_refusal(request_id, broker_id, listing_ids, path=path):
        return False
    with closing(connect(path)) as conn:
        now = _now()
        prior = conn.execute(
            "SELECT listing_ids, listing_added_at, created_at FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?", (request_id, broker_id)).fetchone()
        try:
            old_ids = json.loads(prior["listing_ids"] or "[]") if prior else []
        except (TypeError, ValueError):
            old_ids = []
        added = stamp_added(old_ids, prior["listing_added_at"] if prior else None, listing_ids,
                            prior["created_at"] if prior else now, now)
        cur = conn.execute(
            "UPDATE match_responses SET listing_ids = ?, match_scores = ?,"
            " updated_at = ?, listing_added_at = ?"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (json.dumps(listing_ids), json.dumps(match_scores or {}),
             now, added, request_id, broker_id),
        )
        if cur.rowcount == 0:
            import uuid as _uuid
            conn.execute(
                "INSERT INTO match_responses (id, request_id, responder_broker_id,"
                " listing_ids, match_scores, created_at, updated_at, listing_added_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (f"mresp:{_uuid.uuid4().hex[:12]}", request_id, broker_id,
                 json.dumps(listing_ids), json.dumps(match_scores or {}),
                 now, now, added),
            )
        conn.commit()
        conn.close()
    from . import xbroker as _xbroker
    _xbroker.charge_post_on_first_proposal(request_id, path=path)
    return True


def get_propose_response(request_id, broker_id, path=None):
    """Existing response for this broker (for already_submitted state)."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, broker_id),
        ).fetchone()
        conn.close()
        if not row:
            return None
        d = dict(row)
        try:
            d["listing_ids"] = json.loads(d.get("listing_ids") or "[]")
        except (ValueError, TypeError):
            d["listing_ids"] = []
        return d


def release_empty_slot(request_id, broker_id, path=None):
    """Release a broker's slot when they have no eligible listings.

    Called when hard-filtering leaves 0 eligible listings for a reserved
    broker who hasn't submitted yet. Removes their match_responses row so
    the slot opens up for waitlisted brokers.

    Returns True if a slot was actually released.
    """
    with closing(connect(path)) as conn:
        # Only release if they haven't submitted any listings yet
        row = conn.execute(
            "SELECT listing_ids FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, broker_id),
        ).fetchone()
        if not row:
            conn.close()
            return False
        try:
            lids = json.loads(row["listing_ids"] or "[]")
        except (ValueError, TypeError):
            lids = []
        if lids:
            conn.close()
            return False  # already submitted — don't release
        conn.execute(
            "DELETE FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, broker_id),
        )
        conn.commit()
        conn.close()
        return True


def count_active_reservations(request_id, path=None):
    """Count non-released reservations (response rows) for a request."""
    with closing(connect(path)) as conn:
        n = conn.execute(
            "SELECT COUNT(*) c FROM match_responses WHERE request_id = ?",
            (request_id,),
        ).fetchone()["c"]
        conn.close()
        return n


def list_open_xbroker_requests(exclude_broker_id=None, limit=20, path=None):
    """LEGACY reader, no caller left in the bot or the mini app.

    It keeps the old filter (closed_reason only, own requests and full
    requests included: X7, X8, X9).  Use ``list_requests_for``.
    """
    import time
    with closing(connect(path)) as conn:
        now = time.time()
        q = (
            "SELECT mr.*, c.budget_min, c.budget_max, c.bedrooms, c.district,"
            " c.property_type"
            " FROM match_requests mr"
            " LEFT JOIN clients c ON c.id = mr.client_id"
            " WHERE mr.broker_id > 0"
            " AND (mr.expires_at IS NULL OR mr.expires_at > ?)"
            " AND (mr.closed_reason IS NULL OR mr.closed_reason = '')"
        )
        args = [now]
        if exclude_broker_id:
            q += (" AND mr.id NOT IN (SELECT request_id FROM match_responses"
                  " WHERE responder_broker_id = ?)")
            args.append(exclude_broker_id)
        q += " ORDER BY mr.created_at DESC LIMIT ?"
        args.append(limit)
        rows = conn.execute(q, args).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            d["response_count"] = count_active_reservations(d["id"], path)
            out.append(d)
        return out


def log_relay_message(request_id, responder_broker_id, sender_id, text,
                      path=None):
    """Append one relayed message to the response thread's log."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT messages FROM match_responses"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (request_id, responder_broker_id),
        ).fetchone()
        if not row:
            conn.close()
            return False
        try:
            msgs = json.loads(row["messages"] or "[]")
        except (ValueError, TypeError):
            msgs = []
        msgs.append({"from": sender_id, "text": text, "ts": _now()})
        conn.execute(
            "UPDATE match_responses SET messages = ?, updated_at = ?"
            " WHERE request_id = ? AND responder_broker_id = ?",
            (json.dumps(msgs, ensure_ascii=False), _now(), request_id,
             responder_broker_id),
        )
        conn.commit()
        conn.close()
        return True


# ---------------------------------------------------------------- round RX
# One rule set for cross-broker slots, shared by the bot (group reply) and
# the mini app (propose screen).  Owner decisions 18/10/2026:
# - slots are counted from stored rows only (match_responses), atomically
#   under BEGIN IMMEDIATE; the bot's in-memory pick list is gone (X3, X9);
# - each held slot expires SLOT_HOLD_SECONDS after it was taken (its row's
#   created_at) when no proposal was sent; the bot tick releases it and the
#   holder plus the first waiting broker get "slot mở lại" (X10 answer A);
# - one "open" definition by status (X7); fee debt and the 7-day propose
#   ban refuse on both sides (X11); a listing not confirmed for more than
#   60 days cannot be proposed (X5).

SLOT_HOLD_SECONDS = PROPOSE_TIMEOUT_SECONDS   # 60 minutes per held slot
OPEN_REQUEST_STATUSES = ("open", "matched")
MATCH_INVENTORY_MIN = 40

_REFUSAL_TEMPLATES = {
    "closed": "Yêu cầu này đã đóng rồi ạ.",
    "expired": "Yêu cầu này đã hết hạn rồi ạ.",
    # SMALLFIX2: bấm nút của yêu cầu do môi giới khác đăng (không phải hết hạn).
    "not_owner": "Nút này thuộc yêu cầu của môi giới khác ạ.",
    "debt": ("{Pn} còn công nợ chưa thanh toán 💰\n"
             "{Pn} up bill chuyển khoản vào chat riêng với em"
             " để tiếp tục nhé!"),
    "terms": "Để nhận khách TrueNest, {pn} xem và đồng ý điều khoản (1 phút).",
    "banned": ("{Pn} đang bị hạn chế đề xuất đến {until}"
               " do báo sai trạng thái tin 3 lần."),
    "no_slot": "{Pn} chưa giữ slot cho yêu cầu này.",
    "slot_expired": "Hết giờ rồi ạ, slot đã chuyển cho người tiếp theo.",
    "trial_exhausted": "{Pn} đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé.",
    "no_inventory": ("{Pn} chưa có tin nào phù hợp với yêu cầu này. "
                     "{Pn} gửi tin vào bot trước đã nhé! 📝"),
    "stale": ("Các căn {listing_titles} đã quá 60 ngày chưa xác nhận còn trống."
              " {Pn} xác nhận còn trống trước rồi đề xuất lại nhé."),
}


def _format_refusal(template, broker_id=None, **extra):
    from .brokers import broker_pronoun
    pn = broker_pronoun(broker_id)
    class _Values(dict):
        def __missing__(self, key):
            return "{" + key + "}"
    values = _Values(Pn=pn.capitalize(), pn=pn, **extra)
    return template.format_map(values)


REFUSAL_TEXT_VI = {kind: _format_refusal(template)
                   for kind, template in _REFUSAL_TEMPLATES.items()}


def foreign_request_text(request):
    """Refusal text for a button pressed on a request the presser does not own or
    did not answer: 'not_owner' when the request exists, 'expired' when it is gone."""
    return REFUSAL_TEXT_VI["not_owner" if request else "expired"]


def _refusal(kind, broker_id=None, **extra):
    out = {"kind": kind}
    out.update(extra)
    if kind == "full":
        out["text_vi"] = "Yêu cầu này đã có đủ môi giới trả lời rồi ạ."
        return out
    text = _REFUSAL_TEMPLATES.get(kind)
    if text is not None:
        values = {k: v for k, v in extra.items() if isinstance(v, str)}
        out["text_vi"] = _format_refusal(text, broker_id, **values)
    return out


def request_open(request, now=None):
    """The one definition of an open cross-broker request (X7).

    Open = status open or matched, and younger than BROADCAST_EXPIRE_DAYS
    (so a reader that has not run expire_old_requests agrees)."""
    if not request or request.get("status") not in OPEN_REQUEST_STATUSES:
        return False
    now = _now() if now is None else now
    created = request.get("created_at")
    return created is None or created >= now - BROADCAST_EXPIRE_DAYS * 86400


def _closed_kind(request):
    """'expired' when the request closed by age, otherwise 'closed'."""
    if request and (request.get("closed_reason") == "expired"
                    or request.get("status") in OPEN_REQUEST_STATUSES):
        return "expired"
    return "closed"


def _row_listing_ids(row):
    if isinstance((row or {}).get("listing_ids"), list):
        return row["listing_ids"]
    try:
        ids = json.loads((row or {}).get("listing_ids") or "[]")
    except (ValueError, TypeError):
        ids = []
    return ids if isinstance(ids, list) else []


def _listing_title(listing):
    """Short, stable title used in the shared stale-proposal refusal."""
    parsed = (listing or {}).get("parsed") or {}
    return (parsed.get("title") or parsed.get("building_name")
            or parsed.get("district") or (listing or {}).get("id") or "tin này")


def slot_expires_at(row):
    """Expiry of a held, not yet proposed slot; None once proposed."""
    if not row or _row_listing_ids(row):
        return None
    return (row.get("created_at") or 0) + SLOT_HOLD_SECONDS


def propose_slot_expires_at(row, no_hold=False):
    """UI expiry for an old-style held slot; no-hold requests have none."""
    return None if no_hold else slot_expires_at(row)


def _has_slot_history(request_id, broker_id, path=None):
    with closing(connect(path)) as conn:
        return bool(conn.execute(
            "SELECT 1 FROM match_slot_history WHERE request_id = ? AND broker_id = ?",
            (request_id, broker_id)).fetchone())


def _broker_refusal(broker_id, path=None):
    """Fee debt, then the 7-day propose ban (X11): same order both sides."""
    from .broker_terms import is_fee_blocked
    from .refresh import get_refresh_cooldown
    from . import vntime
    # FEEBLOCK (Khanh 01/12): a fee more than 7 days overdue (the DEBTGATE count), not "any unpaid fee".
    if is_fee_blocked(broker_id, path=path):
        return _refusal("debt", broker_id=broker_id)
    until = get_refresh_cooldown(broker_id, path=path)
    if until:
        return _refusal("banned", broker_id=broker_id, until=vntime.fmt(until, "%d/%m/%Y"),
                        until_ts=until)
    return None


def terms_refusal(broker_id, request, path=None):
    """FEEBLOCK terms_missing: a broker who has not agreed to the terms may not act on a TrueNest renter request
    (hold a slot, send homes) that was made after the terms rule began. It never hides homes from the renter."""
    from . import renter_owner
    from . import broker_terms
    if not request or not renter_owner.is_virtual_owner(request.get("broker_id")):
        return None
    if broker_terms.terms_block(broker_id, request.get("created_at"), path=path):
        return _refusal("terms", broker_id=broker_id)
    return None


def inventory_refusal(request, broker_id, *, now=None, path=None):
    """Return the shared cross-broker inventory refusal, if any.

    A responder needs at least one currently sendable listing scoring
    ``MATCH_INVENTORY_MIN`` for the request's client before it may occupy a
    slot.  This deliberately happens before a response row is written.
    VIEWFIX 12/12: the criteria come from request_criteria, the same reader the proposal screen
    (request_matching_listings) scores with: request snapshot, and for a renter request the «khoảng» budget
    (budget_approx) kept in requirements_raw. The raw client row lost that flag, so a 16,5tr home shown at 95%
    for a «khoảng 16tr» renter was refused here.
    """
    from . import matching

    criteria = request_criteria(request, path=path)
    candidates = matching.responder_candidates(broker_id, criteria, now=now)
    best = candidates["items"][0]["score"] if candidates["items"] else None
    if best is None:
        from . import near_match
        if near_match.broker_was_invited((request or {}).get("id"), broker_id, path=path):
            close = near_match.broker_items((request or {}).get("id"), broker_id,
                                            now=now, path=path)
            best = close[0]["score"] if close else None
    return None if best is not None and best >= MATCH_INVENTORY_MIN else _refusal("no_inventory", broker_id=broker_id)


@contextmanager
def _immediate(path):
    """One BEGIN IMMEDIATE write transaction: COMMIT on a normal exit,
    ROLLBACK on an exception; the connection is always closed."""
    from .core import _migrate_match_waitlist
    with closing(connect(path)) as conn:
        _migrate_match_waitlist(conn)
        conn.commit()
        conn.isolation_level = None          # explicit transaction below
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
        conn.execute("COMMIT")


def _held_count(conn, request_id):
    """Slots taken on a request: stored rows only (held or proposed)."""
    return conn.execute(
        "SELECT COUNT(*) c FROM match_responses WHERE request_id = ?",
        (request_id,)).fetchone()["c"]


# KHO owner decision 05/11: stock-page asks are stored responses but are not
# lead-round slots.  Keep the guarded legacy function above byte-for-byte and
# route its two existing call sites through the shared domain counter.
from . import lead_slots


def hold_slot(request_id, broker_id, username=None, *, now=None, path=None):
    """Take one of MAX_RESPONDERS slots of a request for broker_id.

    Returns {"kind": "held"|"already"|"full"|"closed"|"expired"|"own"|
    "debt"|"banned"|"no_inventory", ...}.  "held" carries expires_at; "already" carries
    submitted (bool); refusals carry text_vi.  "full" puts the broker on
    the request's waitlist (the first one gets the reopen notice)."""
    now = _now() if now is None else now
    req = get_match_request(request_id, path=path)
    if not req:
        return _refusal("closed", broker_id=broker_id)
    if req["broker_id"] == broker_id:
        return {"kind": "own"}
    if not request_open(req, now):
        return _refusal(_closed_kind(req), broker_id=broker_id)
    row = get_match_response(request_id, broker_id, path=path)
    if row:
        return {"kind": "already", "submitted": bool(_row_listing_ids(row))}
    from . import renter_owner
    if not renter_owner.is_virtual_owner(req.get("broker_id")):
        from .trial import check_trial
        trial_ok, _remaining = check_trial(broker_id, "xbroker_match", path=path)
        if not trial_ok:
            return _refusal("trial_exhausted", broker_id=broker_id)
    refusal = _broker_refusal(broker_id, path=path) or terms_refusal(broker_id, req, path=path)
    if refusal:
        return refusal
    refusal = inventory_refusal(req, broker_id, now=now, path=path)
    if refusal:
        return refusal
    from . import xbroker as _xb
    x2 = _xb.is_xbroker_request(request_id, path=path)
    with _immediate(path) as conn:
        # Re-read inside the write lock: two replies at the same time can
        # never both take the last slot.
        req = conn.execute("SELECT * FROM match_requests WHERE id = ?",
                           (request_id,)).fetchone()
        if not req or not request_open(dict(req), now):
            return _refusal(_closed_kind(dict(req) if req else None), broker_id=broker_id)
        if conn.execute(
                "SELECT 1 FROM match_responses WHERE request_id = ?"
                " AND responder_broker_id = ?",
                (request_id, broker_id)).fetchone():
            return {"kind": "already", "submitted": False}
        cap = renter_owner.request_cap(dict(req), path=path, x2=x2)
        if lead_slots.response_count(conn, request_id) >= cap:
            conn.execute(
                "INSERT OR IGNORE INTO match_waitlist"
                " (request_id, broker_id, asked_at) VALUES (?, ?, ?)",
                (request_id, broker_id, now))
            return {"kind": "full"}
        conn.execute(
            "INSERT INTO match_responses (id, request_id, responder_broker_id,"
            " responder_username, listing_ids, match_scores, messages,"
            " created_at, updated_at)"
            " VALUES (?, ?, ?, ?, '[]', '{}', '[]', ?, ?)",
            ("mresp:" + uuid.uuid4().hex[:12], request_id, broker_id,
             username, now, now))
        conn.execute(
            "INSERT OR IGNORE INTO match_slot_history (request_id, broker_id, held_at)"
            " VALUES (?, ?, ?)", (request_id, broker_id, now))
        conn.execute("DELETE FROM match_waitlist WHERE request_id = ?"
                     " AND broker_id = ?", (request_id, broker_id))
    bump_match_stats(broker_id, path=path)
    return {"kind": "held",
            "expires_at": None if x2 else now + SLOT_HOLD_SECONDS}


def take_slot_on_submit(request_id, broker_id, *, now=None, path=None):
    """Atomically take a virtual renter request's slot at submit time."""
    request = get_match_request(request_id, path=path)
    from . import renter_owner
    if not request or not renter_owner.is_virtual_owner(request.get("broker_id")):
        return _refusal("no_slot", broker_id=broker_id)
    result = hold_slot(request_id, broker_id, now=now, path=path)
    if result.get("kind") == "full":
        return _refusal("full", broker_id=broker_id)
    return result


def propose_refusal(broker_id, request, listing_ids, *, now=None, path=None):
    """None when broker may send these listings for request, else
    {"kind", "text_vi"}: closed | expired | debt | banned | no_slot |
    slot_expired | stale (a listing not confirmed for more than 60 days,
    the shared db.matching.freshness rule)."""
    from . import matching
    from .gate import usable_listing
    now = _now() if now is None else now
    if not request_open(request, now):
        return _refusal(_closed_kind(request), broker_id=broker_id)
    refusal = _broker_refusal(broker_id, path=path) or terms_refusal(broker_id, request, path=path)
    if refusal:
        return refusal
    row = get_match_response(request["id"], broker_id, path=path)
    from . import renter_owner
    renter_request = renter_owner.is_virtual_owner(request.get("broker_id"))
    from . import xbroker as xbroker_mod
    is_x2 = (not renter_request) and xbroker_mod.is_xbroker_request(request["id"], path=path)
    if renter_request:
        from . import lead_priority
        priority_refusal = lead_priority.submit_refusal(
            broker_id, request, listing_ids, now, path=path)
        if priority_refusal:
            return priority_refusal
        if not row:
            with closing(connect(path)) as conn:
                if lead_slots.response_count(conn, request["id"]) >= renter_owner.request_cap(request, path=path):
                    return _refusal("full", broker_id=broker_id)
    elif is_x2:
        # XBROKER2: no 60-minute held slot and no responder cap; the only
        # limits are the per-request / per-broker listing caps.
        cap = xbroker_mod.proposal_refusal(request["id"], broker_id, listing_ids, path=path)
        if cap:
            return {"kind": cap["reason"], "text_vi": cap["text_vi"]}
    else:
        if not row:
            if _has_slot_history(request["id"], broker_id, path=path):
                return _refusal("slot_expired", broker_id=broker_id)
            return _refusal("no_slot", broker_id=broker_id)
        expires = slot_expires_at(row)
        if expires is not None and now >= expires:
            return _refusal("slot_expired", broker_id=broker_id)
    stale_titles = []
    for listing_id in listing_ids or ():
        listing = usable_listing(broker_id, listing_id)
        if listing and matching.freshness(listing, now)["stale"]:
            stale_titles.append(_listing_title(listing))
    if stale_titles:
        return _refusal("stale", broker_id=broker_id, listing_titles=", ".join(stale_titles))
    return None


def count_submitted_responses(request_id, path=None):
    """Responses that carry at least one proposed listing."""
    return sum(1 for row in list_responses(request_id, path=path)
               if _row_listing_ids(row))


def consume_first_proposal_trial(request_id, broker_id, *, path=None):
    """Consume the xbroker trial for the first saved proposal only."""
    existing = get_propose_response(request_id, broker_id, path=path)
    if existing and _row_listing_ids(existing):
        return {"kind": "ok", "first": False, "consumed": False}
    request = get_propose_request(request_id, path=path)
    from . import renter
    if request and request.get("broker_id") == renter.PLATFORM_BROKER_ID:
        return {"kind": "ok", "first": True, "consumed": False}
    import db as _db
    allowed, remaining = _db.check_trial(broker_id, "xbroker_match", path=path)
    if not allowed:
        return {"kind": "trial_exhausted", "first": True, "consumed": False,
                "text_vi": _format_refusal("trial_exhausted", broker_id)}
    if remaining == -1:
        return {"kind": "ok", "first": True, "consumed": False}
    ok, _used = _db.consume_trial(broker_id, "xbroker_match", path=path)
    if not ok:
        return {"kind": "trial_exhausted", "first": True, "consumed": False,
                "text_vi": _format_refusal("trial_exhausted", broker_id)}
    return {"kind": "ok", "first": True, "consumed": True}


def refund_first_proposal_trial(broker_id, consumed, *, path=None):
    """Refund a trial reserved before a proposal save failed."""
    if consumed:
        import db as _db
        _db.refund_trial(broker_id, "xbroker_match", path=path)


def list_requests_for(broker_id, limit=20, *, now=None, path=None):
    """Open non-own requests, including this broker's held/submitted rows.

    Rows without this broker's response are shown only while a slot remains;
    a held or answered row stays visible so the broker can return to it.
    The mini-app list and home count use this same reader."""
    now = _now() if now is None else now
    expire_old_requests(path=path)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT mr.*, c.budget_min, c.budget_max, c.bedrooms, c.district,"
            " c.property_type,"
            " (SELECT COUNT(*) FROM match_responses x"
            "  WHERE x.request_id = mr.id) AS response_count,"
            " (SELECT listing_ids FROM match_responses mine"
            "  WHERE mine.request_id = mr.id"
            "    AND mine.responder_broker_id = ?) AS own_listing_ids,"
            " (SELECT created_at FROM match_responses mine"
            "  WHERE mine.request_id = mr.id"
            "    AND mine.responder_broker_id = ?) AS own_slot_created_at"
            " FROM match_requests mr"
            " LEFT JOIN clients c ON c.id = mr.client_id"
            " WHERE mr.broker_id != ? AND mr.broker_id > 0"
            " ORDER BY mr.created_at DESC",
            (broker_id, broker_id, broker_id),
        ).fetchall()
    from . import xbroker as _xb
    x2_ids = _xb.request_ids(path=path)
    out = []
    for row in rows:
        r = dict(row)
        own_ids = _row_listing_ids({"listing_ids": r.pop("own_listing_ids")})
        own_created = r.pop("own_slot_created_at")
        is_x2 = r["id"] in x2_ids
        has_slot = own_created is not None and not is_x2
        answered = bool(own_ids)
        expires_at = None if answered or not has_slot else own_created + SLOT_HOLD_SECONDS
        r.update({
            "has_slot": has_slot,
            "answered": answered,
            "slot_minutes_left": (max(0, int((expires_at - now) // 60))
                                 if expires_at is not None else None),
        })
        if (request_open(r, now)
                and (is_x2 or has_slot or r["response_count"] < MAX_RESPONDERS)):
            out.append(r)
    return out if limit is None else out[:max(0, int(limit))]


def release_expired_slots(*, now=None, path=None):
    """Delete every held slot of an open request taken SLOT_HOLD_SECONDS or
    more ago with no proposal sent.  One transaction; each slot is returned
    once: [{"request_id", "broker_id", "summary"}]."""
    now = _now() if now is None else now
    cutoff = now - SLOT_HOLD_SECONDS
    released = []
    from . import xbroker as _xb
    x2_ids = _xb.request_ids(path=path)
    with _immediate(path) as conn:
        rows = conn.execute(
            "SELECT msp.id AS response_id, msp.request_id,"
            " msp.responder_broker_id, msp.listing_ids,"
            " mr.status, mr.created_at, mr.requirements_summary"
            " FROM match_responses msp"
            " JOIN match_requests mr ON mr.id = msp.request_id"
            " WHERE msp.created_at <= ?",
            (cutoff,),
        ).fetchall()
        for r in rows:
            d = dict(r)
            if _row_listing_ids(d) or not request_open(d, now):
                continue
            if d["request_id"] in x2_ids:      # XBROKER2: no held slot, nothing to release
                continue
            conn.execute("DELETE FROM match_responses WHERE id = ?",
                         (d["response_id"],))
            released.append({"request_id": d["request_id"],
                             "broker_id": d["responder_broker_id"],
                             "summary": d.get("requirements_summary") or ""})
    return released


def next_waiter(request_id, exclude=(), *, now=None, path=None):
    """Claim the first waiting broker not told yet (asking order), mark
    them told, and return their id; None when nobody waits.  A broker who
    holds a slot on the request now is skipped."""
    now = _now() if now is None else now
    skip = {int(x) for x in exclude if x is not None}
    with _immediate(path) as conn:
        rows = conn.execute(
            "SELECT broker_id FROM match_waitlist w"
            " WHERE w.request_id = ? AND w.notified_at IS NULL"
            " AND w.broker_id NOT IN (SELECT responder_broker_id"
            "  FROM match_responses WHERE request_id = ?)"
            " ORDER BY w.asked_at ASC, w.broker_id ASC",
            (request_id, request_id),
        ).fetchall()
        chosen = next((r["broker_id"] for r in rows
                       if r["broker_id"] not in skip), None)
        if chosen is not None:
            conn.execute(
                "UPDATE match_waitlist SET notified_at = ?"
                " WHERE request_id = ? AND broker_id = ?",
                (now, request_id, chosen))
    return chosen
