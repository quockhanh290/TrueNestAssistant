"""API logic for clients, deals, broker profile, notify prefs, premium requests.

Thin wrappers over db/ — no SQL here. UI calls these via webapp/server.py.
All functions return (dict, http_status) tuples.
"""
import os
import time

import db
import utils
from db.validate import choice
from utils import CLIENT_STATUS_LABEL


def parse_text_api(kind, text):
    """R10 parser endpoint. Parsers are pure and this function never writes."""
    if not isinstance(text, str) or len(text) > 5000:
        return {"error": "bad_text"}, 400
    if kind == "listing":
        import parser as listing_parser
        import schema
        parsed = listing_parser.parse_listing(text)
        fields = parsed["fields"]
        score, _ = schema.quality_score(fields, 0)
        return {"fields": fields, "missing": parsed["missing"], "quality_score": score}, 200
    if kind == "client":
        from feat_clients import parse_client_freetext
        parsed = parse_client_freetext(text)
        return {"fields": parsed, "urgency": parsed["urgency"]}, 200
    return {"error": "bad_kind", "field": "kind"}, 400


def premium_status_api(broker_id):
    """R14, deliberately avoiding get_tier's expiry downgrade write."""
    b = db.get_broker(broker_id) or {}
    tier = b.get("tier") or "free"
    expires = b.get("tier_expires_at")
    if tier not in db.TIER_ORDER or (expires and expires < time.time()):
        tier = "free"
    pending = db.get_pending_premium_request(broker_id)
    trials = {}
    for feature, limit in db.TRIAL_LIMITS.items():
        if db.TIER_ORDER.get(tier, 0) >= db.TIER_ORDER[db.TRIAL_TIER[feature]]:
            remaining = -1
        else:
            remaining = max(0, limit - db.get_trial_usage(broker_id, feature))
        trials[feature] = {"remaining": remaining, "limit": limit}
    plans = [{"tier": name, "price_vnd": price, "benefits": []}
             for name, price in db.TIER_PRICE_VND.items()]
    return {"tier": tier, "tier_expires_at": expires,
            "pending": ({k: pending.get(k) for k in ("id", "tier", "created_at")}
                        if pending else None), "trials": trials, "plans": plans}, 200


def templates_api(broker_id, client_id=None, listing_id=None):
    """R15: owned context is optional; an unowned query is ignored."""
    from feat_templates import TPL_BUILTINS, _fill_tpl
    broker = db.get_broker(broker_id) or {}
    client = db.get_client(client_id) if client_id else None
    if not client or client.get("broker_id") != broker_id:
        client = None
    listing = db.get_listing(listing_id) if listing_id else None
    if not listing or listing.get("broker_id") != broker_id:
        listing = None
    items = []
    for _key, (name, content) in TPL_BUILTINS.items():
        items.append({"id": None, "name": name, "content": content,
                      "filled": _fill_tpl(content, broker, client, listing), "builtin": True})
    for template in db.list_templates(broker_id):
        content = template.get("content") or ""
        items.append({"id": template["id"], "name": template.get("name") or "",
                      "content": content, "filled": _fill_tpl(content, broker, client, listing),
                      "builtin": False})
    return {"items": items}, 200


# ---------------------------------------------------------------- referral

def get_referral_api(broker_id):
    """GET /api/referral — invite link + progress + reward status."""
    prog = db.get_referral_progress(broker_id)
    username = (os.getenv("BOT_USERNAME", "") or "").lstrip("@")
    link = f"https://t.me/{username}?start=ref_{broker_id}" if username else ""
    return {
        "link": link,
        "invited": prog["invited"],
        "qualified": prog["qualified"],
        "needed": prog["needed"],
        "reward_months_active": db.active_referral_months(broker_id),
        "max_stack": db.REFERRAL_MAX_STACK,
    }, 200


# ---------------------------------------------------------------- clients

def _client_summary(c):
    """Compact dict for list views."""
    req = []
    br = c.get("bedrooms")
    if br is not None:
        req.append("Studio" if br == 0 else "%dPN" % int(br))
    bmax = c.get("budget_max")
    if bmax:
        t = bmax / 1000000
        req.append("<%s tr" % (int(t) if t == int(t) else round(t, 1)))
    if c.get("district"):
        req.append(c["district"])
    return {
        "id": c["id"],
        "name": c.get("name") or "—",
        "phone": c.get("phone") or "",
        "status": c.get("status"),
        "status_vi": CLIENT_STATUS_LABEL.get(c.get("status"), c.get("status")),
        "urgency": c.get("urgency"),
        "req_summary": " · ".join(req) or (c.get("requirements_raw") or "—"),
        "notes": c.get("notes") or "",
        "updated_at": c.get("updated_at"),
    }


def list_clients_api(broker_id, status=None, q=None):
    """GET /api/clients — broker's clients, urgency-first."""
    if status is not None:
        choice(status, "status", db.CLIENT_STATUSES)
    clients = db.list_clients(broker_id, status=status, limit=10000)
    if q:
        needle = q.lower()
        clients = [c for c in clients if needle in " ".join(
            (c.get("name") or "", c.get("phone") or "")).lower()]
    next_viewings = db.client_next_viewings(broker_id)
    items = []
    for c in clients:
        item = _client_summary(c)
        item["next_viewing"] = next_viewings.get(c["id"])
        items.append(item)
    return {"clients": items, "status_counts": db.client_status_counts(broker_id)}, 200


def get_client_api(broker_id, client_id):
    """GET /api/client/<id> — detail + viewings."""
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    out = _client_summary(c)
    out["requirements_raw"] = c.get("requirements_raw") or ""
    out["budget_min"] = c.get("budget_min")
    out["budget_max"] = c.get("budget_max")
    out["bedrooms"] = c.get("bedrooms")
    out["district"] = c.get("district")
    out["property_type"] = c.get("property_type")
    out["move_in_date"] = c.get("move_in_date") or None
    out["pets"] = c.get("pets") or None
    out["lease_months"] = c.get("lease_months")
    out["sent_listings"] = c.get("sent_listings") or []
    out["viewed_listings"] = c.get("viewed_listings") or []
    def listing_id(value):
        return value.get("id") if isinstance(value, dict) else value

    listing_ids = [listing_id(v) for v in
                   out["sent_listings"] + out["viewed_listings"]]
    titles = db.listing_titles(broker_id, listing_ids)
    def listing_item(value, sent=False):
        lid = listing_id(value)
        if lid not in titles:
            return None
        item = {"id": lid, "title": _listing_title(titles.get(lid, {})),
                "price_vnd": (titles.get(lid, {}).get("parsed") or {}).get("price_vnd"),
                "status": titles.get(lid, {}).get("status")}
        if sent and isinstance(value, dict) and "sent_at" in value:
            item["sent_at"] = value["sent_at"]
        return item
    out["sent_listings"] = [item for item in
                            (listing_item(v, sent=True) for v in out["sent_listings"])
                            if item]
    out["viewed_listings"] = [item for item in
                              (listing_item(v) for v in out["viewed_listings"])
                              if item]
    out["notes_list"] = [line for line in (c.get("notes") or "").splitlines() if line]
    # viewings for this client
    try:
        vws = db.client_viewings(client_id)
        out["viewings"] = [
            {
                "id": v["id"],
                "scheduled_at": v.get("scheduled_at"),
                "status": v.get("status"),
                "listing_ids": v.get("listing_ids") or [],
                "listing_titles": [_listing_title(db.listing_titles(broker_id, v.get("listing_ids") or {}).get(lid, {}))
                                   for lid in v.get("listing_ids") or []],
                "notes": v.get("notes") or "",
            }
            for v in vws[:20]
        ]
    except Exception:
        out["viewings"] = []
    return out, 200


def create_client_api(broker_id, data):
    """POST /api/clients — create a client."""
    data = data or {}
    name = (data.get("name") or "").strip()
    if not name:
        return {"error": "name_required",
                "error_vi": "Vui lòng nhập tên khách"}, 400
    allowed = {"name", "phone", "requirements_raw", "urgency", "budget_min",
               "budget_max", "bedrooms", "district", "property_type",
               "move_in_date", "pets", "lease_months"}
    unknown = set(data) - allowed
    if unknown:
        errors = [db.FieldError(name, "unknown_field") for name in sorted(unknown)]
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    req = {}
    if data.get("budget_max") is not None:
        req["max_price"] = data["budget_max"]
    if data.get("budget_min") is not None:
        req["min_price"] = data["budget_min"]
    br = data.get("bedrooms")
    if br not in (None, ""):
        req["bedrooms"] = br
    if data.get("district"):
        req["district"] = data["district"].strip()
    if data.get("property_type"):
        req["property_type"] = data["property_type"].strip()
    for key in ("move_in_date", "pets", "lease_months"):
        if key in data:
            req[key] = data[key]
    cid = db.create_client(
        broker_id,
        name=name,
        phone=(data.get("phone") or "").strip(),
        requirements_raw=(data.get("requirements_raw") or "").strip(),
        requirements=req,
        urgency=data.get("urgency") or "normal",
        status="new",
    )
    return {"id": cid}, 200


def update_client_api(broker_id, client_id, fields):
    """PUT /api/client/<id> — update allowed fields."""
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    allowed = {"name", "phone", "requirements_raw", "status",
               "urgency", "notes", "budget_min", "budget_max",
               "bedrooms", "district", "property_type", "move_in_date",
               "pets", "lease_months"}
    unknown = set(fields or {}) - allowed
    if unknown:
        errors = [db.FieldError(name, "unknown_field") for name in sorted(unknown)]
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    clean = dict(fields or {})
    if not clean:
        return {"error": "no_fields"}, 400
    if not db.update_client(client_id, broker_id=broker_id, **clean):
        return {"error": "not_found"}, 404
    return {"ok": True}, 200


def add_client_note_api(broker_id, client_id, note):
    """POST /api/client/<id>/notes — append a note."""
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    note = (note or "").strip()
    if not note:
        return {"error": "empty"}, 400
    db.add_note(client_id, note)
    return {"ok": True}, 200


# ---------------------------------------------------------------- viewings

def create_viewing_api(broker_id, data):
    """POST /api/viewings — schedule a viewing."""
    data = data or {}
    # A viewing without a time used to be stored at "now"; the app always
    # sends one, so a missing time is a client bug -> 400 (17/10/2026)
    if data.get("scheduled_at") in (None, ""):
        raise db.FieldError("scheduled_at", "required")
    vid = db.create_viewing(
        broker_id,
        client_id=data.get("client_id"),
        client_name=(data.get("client_name") or "").strip(),
        listing_ids=data.get("listing_ids") or [],
        scheduled_at=data.get("scheduled_at"),
        notes=(data.get("notes") or "").strip(),
    )
    return {"id": vid}, 200


def _listing_title(row):
    p = row.get("parsed") or {}
    rooms = p.get("bedrooms")
    prefix = "Studio" if p.get("property_type") == "studio" else (f"{int(rooms)}PN" if rooms is not None else "")
    return f"{prefix} {p.get('building_name') or p.get('district') or ''}".strip()


def list_viewings_api(broker_id, scope="upcoming"):
    """GET /api/viewings — broker's viewings."""
    if scope not in ("upcoming", "past", "all"):
        return {"error": "bad_scope", "field": "scope"}, 400
    vws = db.list_viewings(broker_id, upcoming_only=(scope == "upcoming"), limit=10000)
    if scope == "past":
        now = time.time()
        vws = [v for v in vws if v.get("status") != "scheduled" or (v.get("scheduled_at") or 0) < now]
    ids = [lid for v in vws for lid in (v.get("listing_ids") or [])]
    listings = db.listing_titles(broker_id, ids)
    return {"viewings": [
        {
            "id": v["id"],
            "client_id": v.get("client_id"),
            "client_name": v.get("client_name") or "",
            "listing_ids": v.get("listing_ids") or [],
            "scheduled_at": v.get("scheduled_at"),
            "status": v.get("status"),
            "notes": v.get("notes") or "",
            "listing_titles": [_listing_title(listings[lid]) for lid in v.get("listing_ids") or [] if lid in listings],
            "address": [((listings[lid].get("parsed") or {}).get("street"))
                        for lid in v.get("listing_ids") or [] if lid in listings],
        }
        for v in vws
    ]}, 200


# ---------------------------------------------------------------- deals / commission

def list_deals_api(broker_id, month=None, months=None):
    """GET /api/deals — deals with monthly summary.

    month: "YYYY-MM" or None for current month.
    """
    import datetime as _dt
    from db import vntime
    if months is not None:
        try:
            months = int(months)
        except (TypeError, ValueError):
            return {"error": "bad_field", "field": "months"}, 400
        if not 1 <= months <= 12:
            return {"error": "bad_field", "field": "months"}, 400
        now = vntime.now()
        end_month = _dt.datetime(now.year, now.month, 1)
        start_year = end_month.year
        start_month = end_month.month - months + 1
        while start_month <= 0:
            start_year -= 1
            start_month += 12
        start_month_dt = _dt.datetime(start_year, start_month, 1)
        next_month = end_month.month + 1
        next_year = end_month.year + (1 if next_month > 12 else 0)
        next_month = 1 if next_month > 12 else next_month
        by_month = db.deal_month_summaries(
            broker_id, vntime.to_ts(start_month_dt),
            vntime.to_ts(_dt.datetime(next_year, next_month, 1)))
        rows = {row["month"]: row for row in by_month}
        result = []
        for offset in range(months - 1, -1, -1):
            m = end_month.month - offset
            y = end_month.year
            while m <= 0:
                y -= 1
                m += 12
            key = f"{y:04d}-{m:02d}"
            result.append(rows.get(key, {"month": key, "paid_count": 0,
                                         "paid_commission_vnd": 0,
                                         "owed_count": 0,
                                         "owed_commission_vnd": 0}))
        return {"by_month": result}, 200

    # month boundaries are Vietnam midnights, not the host's
    if month:
        try:
            y, m = (int(x) for x in month.split("-"))
            start = vntime.to_ts(_dt.datetime(y, m, 1))
            # first day of next month
            nm = m + 1
            ny = y + (1 if nm > 12 else 0)
            nm = nm if nm <= 12 else 1
            end = vntime.to_ts(_dt.datetime(ny, nm, 1))
        except (ValueError, TypeError):
            return {"error": "bad_month"}, 400
    else:
        now = vntime.now()
        start = vntime.to_ts(_dt.datetime(now.year, now.month, 1))
        end = time.time() + 86400

    deals = db.list_deals(broker_id, start_ts=start, end_ts=end, limit=100)
    total = 0
    closed = []
    negotiating = []
    for d in deals:
        amt = d.get("commission_vnd") or 0
        paid = bool(d.get("paid"))
        item = {
            "id": d["id"],
            "client_name": d.get("client_name") or "",
            "listing_id": d.get("listing_id") or "",
            "commission_vnd": amt,
            "paid": paid,
            "fee_paid": paid,
            "platform_fee_vnd": None,
            "notes": d.get("notes") or "",
            "closed_at": d.get("closed_at"),
        }
        listing = db.get_listing(d.get("listing_id")) if d.get("listing_id") else None
        item["listing_title"] = (_listing_title({"parsed": listing.get("parsed") or {}})
                                 if listing and listing.get("broker_id") == broker_id else None)
        if paid:
            closed.append(item)
            total += amt
        else:
            negotiating.append(item)
    return {
        "month_total": total,
        "month": month or vntime.now().strftime("%Y-%m"),
        "closed": closed,
        "negotiating": negotiating,
    }, 200


def create_deal_api(broker_id, data):
    """POST /api/deals — record a deal/commission."""
    data = data or {}
    raw = data.get("commission_amount")
    if raw in (None, "", 0):
        amount = 0          # deal without an amount yet, as before
    elif isinstance(raw, (int, float)) and not isinstance(raw, bool):
        amount = float(raw)
    else:
        # typed text goes through the same reader as the bot's commission
        # step: "15tr5" = 15,5 triệu; an ambiguous amount is refused, never
        # stored as 0 or as a shortened number
        from db import money
        amount = money.parse_money(str(raw))
        if not amount:
            return {"error": "bad_amount",
                    "error_vi": "Số tiền chưa rõ, vd: 15tr, 15tr5, 500k"}, 400
    did = db.create_deal(
        broker_id,
        client_id=data.get("client_id"),
        client_name=(data.get("client_name") or "").strip(),
        listing_id=data.get("listing_id"),
        commission_vnd=amount,
        notes=(data.get("notes") or "").strip(),
    )
    return {"id": did}, 200


# ---------------------------------------------------------------- broker profile

def get_profile_api(broker_id):
    """GET /api/profile — broker info + reputation + stats."""
    b = db.get_broker(broker_id) or {}
    score = utils.broker_profile_score(broker_id)
    stats = {}
    try:
        listings = db.list_broker_listings(
            broker_id, limit=10000, offset=0,
            statuses=tuple(s for s in db.LISTING_STATUSES if s != "deleted"))
        stats["total_listings"] = len(listings)
        stats["active_listings"] = len(
            [l for l in listings if l.get("status") in ("submitted",)])
        stats["rented_listings"] = len(
            [l for l in listings if l.get("status") == "rented"])
    except Exception:
        stats = {"total_listings": 0, "active_listings": 0,
                 "rented_listings": 0}
    # view count from shares
    try:
        shares = db.list_share_pages(broker_id)
        stats["share_views"] = sum(s.get("view_count") or 0 for s in shares)
    except Exception:
        stats["share_views"] = 0
    return {
        "name": b.get("display_name") or b.get("username") or "",
        "phone": b.get("phone") or "",
        "pronoun": b.get("pronoun") or "anh",
        "tier": ("free" if (b.get("tier_expires_at") and b["tier_expires_at"] < time.time())
                 else (b.get("tier") if b.get("tier") in db.TIER_ORDER else "free")),
        "tier_expires_at": b.get("tier_expires_at"),
        "score": score.get("score"),
        "completeness": score.get("completeness"),
        "freshness": score.get("freshness"),
        "complete_listings": score.get("complete_listings"),
        "fresh_listings": score.get("fresh_listings"),
        "false_refresh_reports": score.get("false_refresh_reports") or 0,
        "stats": stats,
    }, 200


def update_profile_api(broker_id, fields):
    """PUT /api/profile — update display name / phone / pronoun."""
    allowed = {"display_name", "phone", "pronoun"}
    clean = {k: v for k, v in (fields or {}).items() if k in allowed}
    if not clean:
        return {"error": "no_fields"}, 400
    db.update_broker(broker_id, **clean)
    return {"ok": True}, 200


# ---------------------------------------------------------------- notify prefs

def get_notify_prefs_api(broker_id):
    """GET /api/notify/prefs."""
    prefs = db.get_notify_prefs(broker_id)
    labels = {
        "notify_match": "🎯 Lead phù hợp",
        "notify_quality": "📉 Điểm tin giảm",
        "notify_trial": "🎁 Sắp hết lượt thử",
        "notify_booking": "📅 Khách đặt lịch",
    }
    return {"prefs": [
        {"key": k, "label": labels.get(k, k), "enabled": bool(v)}
        for k, v in prefs.items()
    ]}, 200


def set_notify_pref_api(broker_id, pref, value):
    """PUT /api/notify/prefs — toggle one preference."""
    if pref not in db.NOTIFY_PREFS:
        return {"error": "unknown_pref"}, 400
    # bool("false") is True: the db layer reads "false"/"0"/"off" as off and
    # refuses anything else (FieldError -> 400)
    from db.validate import to_bool
    enabled = to_bool(value, "enabled")
    db.set_notify_pref(broker_id, pref, enabled)
    return {"ok": True, "pref": pref, "enabled": enabled}, 200


# ---------------------------------------------------------------- premium

def request_premium_api(broker_id, tier):
    """POST /api/premium/request — broker asks for Pro/Max upgrade."""
    if tier not in ("pro", "max"):
        return {"error": "bad_tier"}, 400
    existing = db.get_pending_premium_request(broker_id)
    if existing:
        return {"error": "already_pending",
                "error_vi": "Yêu cầu nâng cấp đang chờ duyệt"}, 409
    rid = db.create_premium_request(broker_id, tier_requested=tier)
    # Notify Khanh via outbox -> bot DM (same as bot flow's direct DM).
    # Without this, webapp upgrade requests sit silently in the DB.
    try:
        broker = db.get_broker(broker_id) or {}
        db.queue_notification(
            "premium_request", None,
            {"broker_id": broker_id,
             "request_id": rid,
             "tier": tier,
             "broker_name": (broker.get("display_name")
                             or broker.get("username")
                             or str(broker_id))})
    except Exception:
        pass
    return {"id": rid, "tier": tier}, 200
