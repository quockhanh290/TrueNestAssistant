"""Close-match policy and invite state shared by renter bot and web."""
from __future__ import annotations

import json
import math
import sqlite3
from contextlib import closing

from geo import locations
from geo.cities import DEFAULT_CITY, district_adjacency

from .core import _now, connect
from . import listing_rules, match, matching, renter
from .listings import get_listing


MAX_USES = 2
MAX_PER_USE = 5


def _number(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _ceiling(criteria):
    maximum = _number((criteria or {}).get("budget_max"))
    if maximum is not None and (criteria or {}).get("budget_approx"):
        maximum *= 1 + matching.APPROX_BUDGET_TOLERANCE
    return maximum


def _wanted_districts(criteria):
    wanted = []
    areas = (criteria or {}).get("accepted_areas") or []
    if not areas and ((criteria or {}).get("district") or (criteria or {}).get("ward")):
        areas = [{"district": criteria.get("district"), "ward": criteria.get("ward")}]
    for area in areas:
        data = area if isinstance(area, dict) else {"district": area}
        levels = locations.area_levels(data.get("district"), data.get("ward"),
                                       city=(criteria or {}).get("city") or DEFAULT_CITY)
        district = levels.get("district")
        if district and district not in wanted:
            wanted.append(district)
    return wanted


def deviation(listing, criteria):
    """Return the one allowed close-match deviation, otherwise ``None``."""
    listing, criteria = listing or {}, criteria or {}
    if matching._passes_hard(listing, criteria):
        return None
    parsed = listing.get("parsed") or {}
    price = _number(parsed.get("price_vnd"))
    ceiling = _ceiling(criteria)

    # Price is the only relaxed hard gate in this branch.
    price_relaxed = dict(criteria, budget_max=None, budget_approx=False)
    if (ceiling and price is not None and ceiling < price <= ceiling * 1.20
            and matching._passes_hard(listing, price_relaxed)):
        over = price - ceiling
        return {"axis": "price", "over_vnd": int(round(over)),
                "pct": int(math.ceil(over / ceiling * 100))}

    # Area is the only relaxed hard gate in this branch. Exclusions remain in
    # the criteria and are therefore still enforced by _passes_hard.
    wanted = _wanted_districts(criteria)
    if not wanted:
        return None
    area_relaxed = dict(criteria, accepted_areas=[], district="", ward="")
    if not matching._passes_hard(listing, area_relaxed):
        return None
    levels = locations.area_levels(parsed.get("district"), parsed.get("ward"),
                                   city=criteria.get("city") or DEFAULT_CITY)
    actual = levels.get("district")
    adjacent = district_adjacency(criteria.get("city") or DEFAULT_CITY)
    for district in wanted:
        if actual in adjacent.get(district, ()):
            return {"axis": "area", "district": actual, "wanted": district}
    return None


def _decoded_listings(path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT l.* FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id "
            "WHERE b.user_id>0 AND COALESCE(b.notify_match,1)=1").fetchall()
    out = []
    for raw in rows:
        row = dict(raw)
        try:
            row["parsed"] = json.loads(row.get("parsed") or "{}")
        except (TypeError, ValueError):
            row["parsed"] = {}
        out.append(row)
    return out


def _near_items(listings, criteria, now):
    items = []
    for listing in listings:
        dev = deviation(listing, criteria)
        if not dev or not matching.is_sendable(listing):
            continue
        fresh = matching.freshness(listing, now)
        if fresh["stale"]:
            continue
        score = matching.score(listing, criteria, now=now)
        if score < 40:
            continue
        items.append({"listing": listing, "near": dev, "score": score,
                      "raw_score": matching.raw_score(listing, criteria, now=now),
                      "freshness": fresh, "warning_label": matching.warning_label(listing)})
    items.sort(key=lambda item: (-item["score"],
                                 -listing_rules.listing_quality(item["listing"]),
                                 str(item["listing"].get("id") or "")))
    return items


def broker_items(match_request_id, broker_id, *, now=None, path=None):
    """Close homes for one broker, including an already-invited broker."""
    now = _now() if now is None else float(now)
    request = match.get_match_request(match_request_id, path=path)
    if not request:
        return []
    criteria = match.request_criteria(request, path=path)
    return _near_items([row for row in _decoded_listings(path) if row["broker_id"] == broker_id],
                       criteria, now)


def broker_was_invited(match_request_id, broker_id, *, path=None):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT payload FROM send_queue WHERE request_id=? AND broker_id=? "
                "AND kind='renter_lead'", (match_request_id, broker_id)).fetchone()
        return bool(row and json.loads(row["payload"] or "{}").get("near"))
    except sqlite3.OperationalError as exc:
        # Broker-only databases intentionally do not run renter migrations.
        # Preserve that boundary: absence of the renter queue means this
        # broker cannot have received a close-match invite.  Other database
        # errors are real failures and must remain visible.
        if "no such table: send_queue" not in str(exc):
            raise
        return False
    except (ValueError, TypeError):
        return False


def candidates(match_request_id, *, now=None, path=None):
    """Eligible close brokers ordered by tier, fit and listing quality."""
    now = _now() if now is None else float(now)
    request = match.get_match_request(match_request_id, path=path)
    if not request or not match.request_open(request, now):
        return []
    criteria = match.request_criteria(request, path=path)
    listings = _decoded_listings(path)
    brokers = sorted({row["broker_id"] for row in listings})
    out = []
    with closing(connect(path)) as conn:
        for broker_id in brokers:
            known = conn.execute(
                "SELECT 1 FROM send_queue WHERE request_id=? AND broker_id=? AND kind='renter_lead' "
                "UNION ALL SELECT 1 FROM match_responses WHERE request_id=? "
                "AND responder_broker_id=? LIMIT 1",
                (match_request_id, broker_id, match_request_id, broker_id)).fetchone()
            if known or match._broker_refusal(broker_id, path=path):
                continue
            own = [row for row in listings if row["broker_id"] == broker_id]
            exact = [row for row in own if matching.is_sendable(row)
                     and not matching.freshness(row, now)["stale"]
                     and matching._passes_hard(row, criteria)
                     and matching.score(row, criteria, now=now) >= 40]
            if exact:
                continue
            items = _near_items(own, criteria, now)
            if not items:
                continue
            tier = min(2 if item["near"]["axis"] == "area" else
                       (1 if item["near"]["pct"] <= 10 else 3) for item in items)
            out.append({"broker_id": broker_id, "tier": tier, "items": items})
    out.sort(key=lambda row: (row["tier"], -row["items"][0]["score"],
                              -listing_rules.listing_quality(row["items"][0]["listing"]),
                              row["broker_id"]))
    return out


def _context(tg_id, renter_request_id, now, path=None):
    row = renter.get_request(renter_request_id, path=path)
    if not row or row.get("renter_telegram_id") != tg_id:
        return None, None, {"ok": False, "reason": "not_found"}
    if row.get("status") not in ("open", "proposed") or row.get("expires_at", 0) <= now:
        return row, None, {"ok": False, "reason": "closed"}
    ids = row.get("match_request_ids") or []
    request = match.get_match_request(ids[0], path=path) if ids else None
    if not request or not match.request_open(request, now):
        return row, request, {"ok": False, "reason": "closed"}
    return row, request, None


def _exact_left(request, now, path=None):
    criteria = match.request_criteria(request, path=path)
    listings = _decoded_listings(path)
    with closing(connect(path)) as conn:
        for broker_id in sorted({row["broker_id"] for row in listings}):
            known = conn.execute(
                "SELECT 1 FROM send_queue WHERE request_id=? AND broker_id=? AND kind='renter_lead' "
                "UNION ALL SELECT 1 FROM match_responses WHERE request_id=? AND responder_broker_id=? LIMIT 1",
                (request["id"], broker_id, request["id"], broker_id)).fetchone()
            if known or match._broker_refusal(broker_id, path=path):
                continue
            for listing in (row for row in listings if row["broker_id"] == broker_id):
                if (matching.is_sendable(listing) and not matching.freshness(listing, now)["stale"]
                        and matching._passes_hard(listing, criteria)
                        and matching.score(listing, criteria, now=now) >= 40):
                    return True
    return False


def can_invite(tg_id, renter_request_id, now=None, *, path=None):
    """Read-only close-invite eligibility shared by every surface."""
    now = _now() if now is None else float(now)
    _row, request, error = _context(tg_id, renter_request_id, now, path)
    if error:
        return error
    from . import lead_priority
    if lead_priority.can_request_more(tg_id, renter_request_id, now, path=path).get("ok"):
        return {"ok": False, "reason": "find_more"}
    if _exact_left(request, now, path):
        return {"ok": False, "reason": "exact_left"}
    with closing(connect(path)) as conn:
        uses = conn.execute("SELECT COUNT(*) FROM near_invites WHERE match_request_id=?",
                            (request["id"],)).fetchone()[0]
    if uses >= MAX_USES:
        return {"ok": False, "reason": "limit"}
    found = candidates(request["id"], now=now, path=path)
    if not found:
        return {"ok": False, "reason": "no_near"}
    return {"ok": True, "count": len(found), "uses": int(uses),
            "match_request_id": request["id"]}


def notice_invite(tg_id, renter_request_id, now=None, *, path=None):
    """Close-invite state for the existing no-offer notice only."""
    now = _now() if now is None else float(now)
    _row, request, error = _context(tg_id, renter_request_id, now, path)
    if error:
        return error
    with closing(connect(path)) as conn:
        led = conn.execute(
            "SELECT 1 FROM send_queue WHERE request_id=? AND kind='renter_lead' LIMIT 1",
            (request["id"],)).fetchone()
    if led:
        return {"ok": False, "reason": "exact_led"}
    return can_invite(tg_id, renter_request_id, now, path=path)


def invite(tg_id, renter_request_id, now, *, path=None):
    """Atomically consume one use, open five slots and queue close leads."""
    now = float(now)
    renter.migrate(path)
    eligible = can_invite(tg_id, renter_request_id, now, path=path)
    if not eligible.get("ok"):
        return eligible
    match_request_id = eligible["match_request_id"]
    chosen = candidates(match_request_id, now=now, path=path)[:MAX_PER_USE]
    if not chosen:
        return {"ok": False, "reason": "no_near"}
    from . import lead_priority, renter_scan
    request = match.get_match_request(match_request_id, path=path)
    renter_request = renter.get_request(renter_request_id, path=path)
    post = renter_scan._lead_post(renter_request)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        uses = conn.execute("SELECT COUNT(*) FROM near_invites WHERE match_request_id=?",
                            (match_request_id,)).fetchone()[0]
        if uses >= MAX_USES:
            conn.rollback()
            return {"ok": False, "reason": "limit"}
        current = conn.execute(
            "SELECT round FROM lead_rounds WHERE match_request_id=? ORDER BY round DESC LIMIT 1",
            (match_request_id,)).fetchone()
        next_round = int(current[0] if current else 1) + 1
        conn.execute("INSERT INTO lead_rounds(match_request_id,round,opened_at) VALUES (?,?,?)",
                     (match_request_id, next_round, now))
        broker_ids = [row["broker_id"] for row in chosen]
        conn.execute("INSERT INTO near_invites(match_request_id,use_no,invited_at,broker_ids) VALUES (?,?,?,?)",
                     (match_request_id, uses + 1, now, json.dumps(broker_ids)))
        state = {"round": next_round, "cap": lead_priority.brokers_per_round(path) * next_round,
                 "phase": "priority", "window_ends_at": None, "has_window": None}
        for row in chosen:
            payload = renter_scan._lead_payload(
                request, renter_request, post, row["items"], broker_id=row["broker_id"],
                now=now, path=path, priority_state=state, near=True)
            conn.execute(
                "INSERT OR IGNORE INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at) "
                "VALUES ('renter_lead',?,?,?,'queued',0,?)",
                (match_request_id, row["broker_id"], json.dumps(payload, ensure_ascii=False), now))
        conn.commit()
    return {"ok": True, "invited": len(chosen), "round": next_round}
