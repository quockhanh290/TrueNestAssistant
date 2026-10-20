"""One matching policy shared by the bot and the mini app (round RM).

Owner decisions 18/10/2026:
- one score for every path; order is hard filters -> score ALL candidates ->
  sort -> cut.  Readers fetch the whole inventory; a UI limit is applied only
  after the rank (the old bot cut the 5 newest rows first, bug C5);
- the client's minimum budget is soft with a floor (``MIN_BUDGET_FLOOR``);
- draft / pending_info listings are never in the send list, only counted;
- listings not confirmed for more than ``STALE_AFTER_DAYS`` are hidden unless
  the caller asks for them (``include_stale``);
- the displayed score is capped at 100 but the rank uses the uncapped value,
  so the cap never creates ties at the top (C8).
"""
from __future__ import annotations

import time
import unicodedata

import locations

from . import gate
from . import listing_rules
from .clients import CLOSED_CLIENT_STATUSES, list_clients
from .listings import confirmed_ts, list_broker_listings


# ASSUMPTION (owner decision 18/10/2026), not a measured number: a listing
# priced at >= 80% of the client's minimum budget is still worth suggesting
# (it ranks below a listing inside the budget); below 80% it is hidden.
# Re-measure when real clients exist: how far below the minimum can a listing
# be and the client still goes to view it?
MIN_BUDGET_FLOOR = 0.80
# Not confirmed for MORE than this many days -> hidden by default.
STALE_AFTER_DAYS = 60
# Same tiers as the mini app's freshness badge: (age below, emoji, label, x).
FRESHNESS_TIERS = (
    (7, "🟢", "Mới", 1.0),
    (14, "🟡", "Cần cập nhật", 0.9),
    (30, "🟠", "Cũ", 0.7),
)
OLD_TIER = ("🔴", "Rất cũ", 0.5)       # 30 .. STALE_AFTER_DAYS inclusive
STALE_TIER = ("⛔", "Quá cũ", 0.0)

UNCERTAIN_STATUS = "uncertain"
# This is intentionally one shared, user-facing string.  Both bot paths and
# mini-app responses use it instead of maintaining separate translations.
UNCERTAIN_WARNING_LABEL = "⚠️ Chưa xác nhận còn trống."
SENDABLE_STATUSES = ("submitted", UNCERTAIN_STATUS, "active")
DRAFT_STATUSES = ("draft", "pending_info")


def _number(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _parsed_number(row, key):
    return _number((row.get("parsed") or {}).get(key))


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d").strip()


def client_criteria(client):
    """Return every field consumed by the shared matching policy."""
    client = client or {}
    return {key: client.get(key) for key in (
        "id", "broker_id", "budget_min", "budget_max", "bedrooms",
        "district", "ward", "property_type", "accepted_bedrooms",
        "accepted_areas", "excluded_areas")}


def _bedroom_choices(client):
    choices = client.get("accepted_bedrooms") or []
    out = set()
    for value in choices:
        if isinstance(value, str) and _fold(value) == "studio":
            continue
        number = _number(value)
        if number is not None:
            out.add(number)
    return out


def _accepts_bedroom(listing, client):
    choices = client.get("accepted_bedrooms") or []
    parsed = listing.get("parsed") or {}
    if any(isinstance(value, str) and _fold(value) == "studio"
           for value in choices):
        if _fold(parsed.get("property_type")) == "studio":
            return True
    return _parsed_number(listing, "bedrooms") in _bedroom_choices(client)


def _area_matches_any(listing, areas):
    parsed = listing.get("parsed") or {}
    for area in areas:
        if isinstance(area, str) and not area.strip():
            continue
        if isinstance(area, dict) and not any(area.values()):
            continue
        candidate = area if isinstance(area, dict) else {"district": str(area)}
        if locations.areas_match(parsed, candidate):
            return True
        if not isinstance(area, dict) and locations.areas_match(
                parsed, {"ward": str(area)}):
            return True
    return False


def _excluded_area_matches(listing, area):
    """Excluded current wards are exact; district exclusions stay broad."""
    parsed = listing.get("parsed") or {}
    if isinstance(area, dict):
        if area.get("ward"):
            if not parsed.get("ward"):
                return False
            listing_area = locations.area_levels(parsed.get("district"), parsed.get("ward"))
            excluded_area = locations.area_levels(None, area["ward"])
            return bool(excluded_area["ward"] and listing_area["ward"] == excluded_area["ward"])
        return locations.areas_match(parsed, area)
    if not isinstance(area, str) or not area.strip():
        return False
    name = area.strip()
    if _fold(name) in {_fold(district) for district in locations.OLD_DISTRICTS}:
        return locations.areas_match(parsed, {"district": name})
    excluded_area = locations.area_levels(None, name)
    if excluded_area["ward"] and not excluded_area["district"]:
        if not parsed.get("ward"):
            return False
        listing_area = locations.area_levels(parsed.get("district"), parsed.get("ward"))
        return bool(listing_area["ward"] and listing_area["ward"] == excluded_area["ward"])
    if excluded_area["ward"]:
        if not parsed.get("ward"):
            return False
        listing_area = locations.area_levels(parsed.get("district"), parsed.get("ward"))
        return bool(listing_area["ward"] and listing_area["ward"] == excluded_area["ward"])
    return locations.areas_match(parsed, {"district": name})


def _passes_hard(listing, client):
    """Exact bedrooms / district / property type, price <= max (if given)."""
    parsed = listing.get("parsed") or {}
    maximum = _number(client.get("budget_max"))
    bedrooms = _number(client.get("bedrooms"))
    bedroom_choices = _bedroom_choices(client)
    has_bedroom_choices = bool(bedroom_choices) or any(
        isinstance(value, str) and _fold(value) == "studio"
        for value in (client.get("accepted_bedrooms") or []))
    district = (client.get("district") or "").strip()
    property_type = (client.get("property_type") or "").strip()
    price = _parsed_number(listing, "price_vnd")
    if maximum is not None and (price is None or price > maximum):
        return False
    listing_bedrooms = _parsed_number(listing, "bedrooms")
    if has_bedroom_choices and not _accepts_bedroom(listing, client):
        return False
    if not has_bedroom_choices and bedrooms is not None and listing_bedrooms != bedrooms:
        return False
    accepted_areas = client.get("accepted_areas") or []
    if accepted_areas:
        if not _area_matches_any(listing, accepted_areas):
            return False
    elif not locations.areas_match(parsed, client):
        return False
    if any(_excluded_area_matches(listing, area)
           for area in (client.get("excluded_areas") or [])):
        return False
    if property_type and (parsed.get("property_type") or "").strip() != property_type:
        return False
    return True


def _above_budget_floor(listing, client):
    minimum = _number(client.get("budget_min"))
    if not minimum:
        return True
    price = _parsed_number(listing, "price_vnd")
    return price is not None and price >= minimum * MIN_BUDGET_FLOOR


def is_sendable(listing):
    """Whether a listing can be offered to a client (including legacy rows)."""
    listing = listing or {}
    status_ok = listing.get("status") in SENDABLE_STATUSES
    # ``photo_rules`` asks this function about a status-only mapping.  Keep
    # that primitive non-recursive while all real listing rows use its shared
    # photo count rule.
    if set(listing).issubset({"status"}):
        return status_ok
    from listing_photos import photo_count
    return status_ok and photo_count(listing) > 0


def warning_label(listing):
    """Availability warning shown for a sendable-but-uncertain listing."""
    if (listing or {}).get("status") == UNCERTAIN_STATUS:
        return UNCERTAIN_WARNING_LABEL
    return None


def freshness(listing, now=None):
    """{age_days, emoji, label, multiplier, stale} from the last confirmation."""
    now = time.time() if now is None else now
    ts = confirmed_ts(listing) or now
    age = max(0.0, (now - ts) / 86400)
    for below, emoji, label, mult in FRESHNESS_TIERS:
        if age < below:
            break
    else:
        emoji, label, mult = OLD_TIER if age <= STALE_AFTER_DAYS else STALE_TIER
    return {"age_days": int(age), "emoji": emoji, "label": label,
            "multiplier": mult, "stale": age > STALE_AFTER_DAYS}


def raw_score(listing, client, *, now=None):
    """Uncapped fit score: the rank key.  ``score`` is this capped at 100."""
    value = 0.0
    bedrooms = _number(client.get("bedrooms"))
    bedroom_choices = _bedroom_choices(client)
    has_bedroom_choices = bool(bedroom_choices) or any(
        isinstance(value, str) and _fold(value) == "studio"
        for value in (client.get("accepted_bedrooms") or []))
    if has_bedroom_choices:
        if _accepts_bedroom(listing, client):
            value += 40
    elif bedrooms is None:
        value += 20
    elif _parsed_number(listing, "bedrooms") == bedrooms:
        value += 40

    price = _parsed_number(listing, "price_vnd")
    minimum = _number(client.get("budget_min")) or None
    maximum = _number(client.get("budget_max")) or None
    if price is not None:
        if minimum is None and maximum is None:
            value += 15
        elif minimum is not None and price < minimum:
            value += 15          # soft minimum: under it ranks below in-budget
        elif maximum is None or price <= maximum:
            value += 30

    accepted_areas = client.get("accepted_areas") or []
    district = (client.get("district") or "").strip()
    ward = (client.get("ward") or "").strip()
    if accepted_areas:
        if _area_matches_any(listing, accepted_areas):
            value += 20
    elif not district and not ward:
        value += 10
    elif locations.areas_match(listing.get("parsed") or {}, client):
        value += 20
    if listing_rules.listing_photo_count(listing) >= 3:
        value += 10

    # Completeness is a ranking incentive (complete data ranks higher).
    from utils import completeness_score
    try:
        completeness, _missing = completeness_score(listing)
    except Exception:
        completeness = 50
    if completeness >= 80:
        value *= 1.2
    elif completeness < 50:
        value *= 0.9
    return value * freshness(listing, now)["multiplier"]


def score(listing, client, *, now=None):
    """The shared 0-100 score shown to brokers (C8: never above 100)."""
    return min(100.0, round(raw_score(listing, client, now=now), 1))


def _keyword_hits(listing, keywords):
    if not keywords:
        return 0
    highlights = [_fold(h) for h in (listing.get("parsed") or {}).get("highlights") or []]
    return sum(1 for k in keywords if any(k in h for h in highlights))


def _empty():
    return {"items": [], "total": 0, "hidden_draft_count": 0,
            "hidden_stale_count": 0, "hidden_budget_floor_count": 0,
            "hidden_stale_ids": []}


def _rank(listings, client, limit, include_stale, keywords=(), now=None):
    now = time.time() if now is None else now
    keywords = [k for k in (_fold(k) for k in keywords or ()) if k]
    out = _empty()
    candidates = []
    for listing in listings:
        if listing.get("status") == "deleted" or not _passes_hard(listing, client):
            continue
        if not _above_budget_floor(listing, client):
            out["hidden_budget_floor_count"] += 1
            continue
        if listing.get("status") in DRAFT_STATUSES:
            out["hidden_draft_count"] += 1
            continue
        if not is_sendable(listing):
            continue
        info = freshness(listing, now)
        if info["stale"] and not include_stale:
            out["hidden_stale_count"] += 1
            out["hidden_stale_ids"].append(listing["id"])
            continue
        raw = raw_score(listing, client, now=now)
        candidates.append({"listing": listing, "score": score(listing, client, now=now),
                           "raw_score": raw, "freshness": info,
                           "warning_label": warning_label(listing),
                           "_kw": _keyword_hits(listing, keywords)})
    # Confirmed inventory always precedes uncertain inventory.  Within each
    # status group rank on the uncapped score; ties: typed keywords, freshness,
    # photo count, then id (deterministic).
    candidates.sort(key=lambda item: (
        item["listing"].get("status") == UNCERTAIN_STATUS,
        -item["raw_score"], -item["_kw"], item["freshness"]["age_days"],
        -listing_rules.listing_photo_count(item["listing"]), item["listing"]["id"]))
    for item in candidates:
        item.pop("_kw")
    out["total"] = len(candidates)
    out["items"] = candidates if limit is None else candidates[:max(0, int(limit))]
    return out


def client_matches(broker_id, client, *, include_stale=False, limit=30,
                   keywords=(), now=None):
    """Rank broker's own sendable listings for one of broker's clients.

    Returns {items: [{listing, score, raw_score, freshness}], total,
    hidden_draft_count, hidden_stale_count, hidden_budget_floor_count,
    hidden_stale_ids}.  ``keywords`` (bot: special requests typed after the
    client is created) only break ties; they never change the score.
    """
    if not client or client.get("broker_id") != broker_id:
        return _empty()
    rows = list_broker_listings(broker_id, limit=1_000_000)
    return _rank(rows, client, limit, include_stale, keywords, now)


def listing_clients(broker_id, listing, limit=20, *, now=None):
    """Rank broker's open clients for one usable listing of broker (C9).

    Same rule seen from the listing: a client is listed when this listing
    would be in that client's send list.  A draft / pending_info or stale
    listing is in nobody's list: items stay empty and ``listing_hidden``
    says why ("draft" / "stale"), so the screen can say so.
    """
    out = _empty()
    out["listing_hidden"] = None
    row = gate.usable_listing(broker_id, (listing or {}).get("id"))
    if not row:
        return out
    if row.get("status") in DRAFT_STATUSES:
        out["listing_hidden"] = "draft"
        return out
    if not is_sendable(row):
        out["listing_hidden"] = "status"
        return out
    info = freshness(row, now)
    if info["stale"]:
        out["listing_hidden"] = "stale"
        return out
    items = []
    for client in list_clients(broker_id, limit=1_000_000):
        if client.get("status") in CLOSED_CLIENT_STATUSES:
            continue
        if not _passes_hard(row, client):
            continue
        if not _above_budget_floor(row, client):
            out["hidden_budget_floor_count"] += 1
            continue
        raw = raw_score(row, client, now=now)
        items.append({"client": client, "score": score(row, client, now=now),
                      "raw_score": raw, "freshness": info,
                      "warning_label": warning_label(row)})
    items.sort(key=lambda item: (-item["raw_score"], item["client"]["id"]))
    out["total"] = len(items)
    out["items"] = items if limit is None else items[:max(0, int(limit))]
    return out


def responder_candidates(responder_id, request, *, limit=None, now=None):
    """Rank a responder's own inventory for a cross-broker request (X4, C10).

    ``request`` is a client dict or a propose-request row (budget_min,
    budget_max, bedrooms, district, property_type); ``{"client": {...}}`` is
    accepted too.  Same hard filters, floor, drafts and stale rule as
    ``client_matches``; stale is never shown on the cross-broker path.
    """
    client = request.get("client") if isinstance(request, dict) else None
    if client is None:
        client = request or {}
    rows = list_broker_listings(responder_id, limit=1_000_000)
    return _rank(rows, client, limit, False, (), now)


def receiver_may_get_lead(broker_id):
    """(allowed, remaining) for the proactive "new lead" notice (round RX).

    Posting a request needs Max, so only the RECEIVER side has a rule: Pro
    (auto_match) receives as before, remaining None (no count); a free
    broker receives while xbroker_match trial uses remain, and the notice
    says how many; none left, no notice."""
    from .trial import check_trial
    if gate.requires_tier(broker_id, "auto_match"):
        return True, None
    allowed, remaining = check_trial(broker_id, "xbroker_match")
    if not allowed or remaining == 0:
        return False, 0
    return True, remaining
