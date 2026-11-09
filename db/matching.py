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
from functools import cmp_to_key

import locations
from cities import DEFAULT_CITY

from . import gate
from . import listing_rules
from .clients import bedroom_or_more, get_client, list_clients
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
        "accepted_areas", "excluded_areas", "budget_approx", "pets",
        "status", "city")}


def same_city(listing, client):
    """Missing city values are legacy Da Nang values on both sides."""
    return ((listing or {}).get("city") or DEFAULT_CITY) == ((client or {}).get("city") or DEFAULT_CITY)


DONE_CLIENT_STATUSES = frozenset(("deposited", "contracted", "rented", "cancelled"))
DONE_CLIENT_REASON = "Khách đã đóng, mở lại để ghép"
NO_CRITERIA_CLIENT_REASON = "Khách chưa có tiêu chí: hãy bổ sung khu, ngân sách hoặc số phòng."
PET_NOT_ALLOWED_NOTE = "Chủ nhà không nhận thú cưng — hỏi chủ nhà thương lượng"
PET_NO_VALUES = frozenset((
    "no", "khong", "khong co", "ko", "khong nuoi", "khong nuoi thu cung",
    "none", "0"))
PET_RANK_THRESHOLD = 5.0


def client_is_matchable(client):
    """One status and minimum-criteria predicate shared by every direction."""
    client = client or {}
    if client.get("status") in DONE_CLIENT_STATUSES:
        return False
    return bool(client.get("district") or client.get("ward")
                or client.get("budget_min") is not None
                or client.get("budget_max") is not None
                or client.get("bedrooms") is not None
                or client.get("accepted_bedrooms"))


def client_matchability_reason(client):
    client = client or {}
    if client.get("status") in DONE_CLIENT_STATUSES:
        return DONE_CLIENT_REASON
    if not client_is_matchable(client):
        return NO_CRITERIA_CLIENT_REASON
    return None


def _is_studio_client(client):
    choices = client.get("accepted_bedrooms") or []
    has_studio = _has_studio_choice(choices)
    if has_studio:
        return True
    return (_number(client.get("bedrooms")) == 0
            or _fold(client.get("property_type")) == "studio")


def _has_studio_choice(choices):
    return any((isinstance(value, str) and _fold(value) == "studio")
               or _number(value) == 0 for value in choices)


def _is_studio_listing(listing):
    parsed = listing.get("parsed") or {}
    property_type = _fold(parsed.get("property_type"))
    bedrooms = _parsed_number(listing, "bedrooms")
    return (property_type == "studio" and bedrooms in (None, 0, 1)) \
        or (property_type == "apartment" and bedrooms == 0)


def _studio_listing_matches(listing, client):
    """Studio branch, retaining a client's stated type when present."""
    parsed = listing.get("parsed") or {}
    property_type = _fold(parsed.get("property_type"))
    bedrooms = _parsed_number(listing, "bedrooms")
    if bedrooms not in (None, 0, 1):
        return False
    client_type = _fold(client.get("property_type"))
    if client_type == "studio":
        return _is_studio_listing(listing)
    if property_type == "studio":
        return True
    if client_type:
        return property_type == client_type and bedrooms == 0
    return property_type == "apartment" and bedrooms == 0


def _bedroom_choices(client):
    choices = client.get("accepted_bedrooms") or []
    out = set()
    for value in choices:
        if isinstance(value, str) and _fold(value) == "studio":
            continue
        number = bedroom_or_more(value) if bedroom_or_more(value) is not None else _number(value)
        if number is not None:
            out.add(number)
    return out


def _bedroom_accepts(listing_bedrooms, choices):
    if listing_bedrooms is None:
        return False
    for value in choices or ():
        if value == 0 or (isinstance(value, str) and _fold(value) == "studio"):
            continue
        if bedroom_or_more(value) is not None:
            if listing_bedrooms >= bedroom_or_more(value):
                return True
        elif _number(value) == listing_bedrooms:
            return True
    return False


def _accepts_bedroom(listing, client):
    choices = client.get("accepted_bedrooms") or []
    has_studio = _has_studio_choice(choices)
    if has_studio and _studio_listing_matches(listing, client):
        return True
    numeric_choices = {value for value in _bedroom_choices(client) if value != 0}
    if _is_studio_client(client) and numeric_choices and _fold(client.get("property_type")) == "studio":
        listing_type = _fold((listing.get("parsed") or {}).get("property_type"))
        return (_is_studio_listing(listing)
                or (_bedroom_accepts(_parsed_number(listing, "bedrooms"), choices)
                    and (listing_type == "apartment" or numeric_choices == {1})))
    if _is_studio_client(client) and not numeric_choices:
        if _number(client.get("bedrooms")) not in (None, 0):
            return (_is_studio_listing(listing)
                    or _bedroom_accepts(_parsed_number(listing, "bedrooms"), choices)
                    or _parsed_number(listing, "bedrooms") == _number(client.get("bedrooms")))
        return _studio_listing_matches(listing, client)
    client_type = _fold(client.get("property_type"))
    if numeric_choices and client_type and client_type != "studio":
        return (_bedroom_accepts(_parsed_number(listing, "bedrooms"), choices)
                and _fold((listing.get("parsed") or {}).get("property_type"))
                == client_type)
    return _bedroom_accepts(_parsed_number(listing, "bedrooms"), choices)


PET_NOT_ALLOWED_REASON = "pet_not_allowed"


def _pet_note(listing, client):
    """Return a negotiation reason only for a pet-owning client and a ban."""
    pets = (client or {}).get("pets")
    normalized = _fold(pets)
    if not normalized or normalized in PET_NO_VALUES:
        return None
    parsed = listing.get("parsed") or {}
    policy = _fold(parsed.get("pet_policy"))
    if policy == "not_allowed" or parsed.get("pet_friendly") is False:
        return PET_NOT_ALLOWED_REASON
    return None


def _pet_banned(listing, client):
    return bool(_pet_note(listing, client))


def _compare_rank_items(left, right):
    """Keep main ordering except for the owner's narrow pet tie-break rule."""
    left_uncertain = left["listing"].get("status") == UNCERTAIN_STATUS
    right_uncertain = right["listing"].get("status") == UNCERTAIN_STATUS
    if left_uncertain != right_uncertain:
        return 1 if left_uncertain else -1
    if left.get("_pet_banned") != right.get("_pet_banned"):
        score_gap = abs(left["score"] - right["score"])
        if score_gap < PET_RANK_THRESHOLD:
            return 1 if left["_pet_banned"] else -1
        if left["score"] != right["score"]:
            return -1 if left["score"] > right["score"] else 1
    left_key = (-left["raw_score"], -left["_kw"],
                left["freshness"]["age_days"],
                -left["photo_count"], left["id"])
    right_key = (-right["raw_score"], -right["_kw"],
                 right["freshness"]["age_days"],
                 -right["photo_count"], right["id"])
    return (left_key > right_key) - (left_key < right_key)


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
    from . import renter

    if not same_city(listing, client):
        return False
    parsed = listing.get("parsed") or {}
    renter_request = client.get("broker_id") == renter.PLATFORM_BROKER_ID
    if renter_request and _pet_banned(listing, client):
        return False
    maximum = _number(client.get("budget_max"))
    bedrooms = _number(client.get("bedrooms"))
    bedroom_choices = _bedroom_choices(client)
    has_bedroom_choices = _is_studio_client(client) or bool(client.get("accepted_bedrooms"))
    district = (client.get("district") or "").strip()
    property_type = (client.get("property_type") or "").strip()
    studio_client = _is_studio_client(client)
    price = _parsed_number(listing, "price_vnd")
    allowed_maximum = maximum
    if maximum is not None and client.get("budget_approx"):
        allowed_maximum = maximum * 1.10
    if allowed_maximum is not None and (price is None or price > allowed_maximum):
        return False
    listing_bedrooms = _parsed_number(listing, "bedrooms")
    renter_studio_zero = (renter_request and _has_studio_choice(client.get("accepted_bedrooms") or [])
                          and listing_bedrooms == 0 and not property_type)
    if has_bedroom_choices and not renter_studio_zero and not _accepts_bedroom(listing, client):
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
    if (property_type and not studio_client
            and (parsed.get("property_type") or "").strip() != property_type):
        return False
    return True


def _above_budget_floor(listing, client):
    minimum = _number(client.get("budget_min"))
    if not minimum:
        return True
    price = _parsed_number(listing, "price_vnd")
    return price is not None and price >= minimum * MIN_BUDGET_FLOOR


def pet_note_text(listing, client):
    return PET_NOT_ALLOWED_NOTE if _pet_note(listing, client) else None


def over_budget_note(listing, client):
    if not client.get("budget_approx"):
        return None
    price = _parsed_number(listing, "price_vnd")
    maximum = _number(client.get("budget_max"))
    if price is None or maximum is None or price <= maximum:
        return None
    amount = price - maximum
    if amount >= 1_000_000:
        shown = f"{amount / 1_000_000:g}tr"
    elif amount % 1000 == 0:
        shown = f"{int(amount / 1000):,}".replace(",", ".") + "k"
    else:
        shown = f"{amount:g}đ"
    return f"Vượt ngân sách khoảng {shown}"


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
    has_price = bool((listing.get("parsed") or {}).get("price_vnd"))
    return status_ok and has_price and photo_count(listing) > 0


def warning_label(listing, lang="vi"):
    """Availability warning shown for a sendable-but-uncertain listing."""
    if (listing or {}).get("status") == UNCERTAIN_STATUS:
        if lang == "vi":
            return UNCERTAIN_WARNING_LABEL
        from listing_codes import public_text
        return public_text("uncertain_warning", lang)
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
    has_bedroom_choices = _is_studio_client(client) or bool(client.get("accepted_bedrooms"))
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


def _empty(reason=None):
    out = {"items": [], "total": 0, "hidden_draft_count": 0,
            "hidden_stale_count": 0, "hidden_budget_floor_count": 0,
            "hidden_stale_ids": []}
    if reason:
        out["reason"] = reason
    return out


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
        item = {"listing": listing, "score": score(listing, client, now=now),
                           "raw_score": raw, "freshness": info,
                           "warning_label": warning_label(listing),
                           "_kw": _keyword_hits(listing, keywords),
                           "_pet_banned": _pet_banned(listing, client),
                           "photo_count": listing_rules.listing_photo_count(listing),
                           "id": listing["id"]}
        pet_note = _pet_note(listing, client)
        if pet_note:
            item["pet_note"] = PET_NOT_ALLOWED_REASON
            item["pet_note_text"] = PET_NOT_ALLOWED_NOTE
        over_note = over_budget_note(listing, client)
        if over_note:
            item["over_budget_note"] = over_note
        candidates.append(item)
    # Confirmed inventory always precedes uncertain inventory.  Within each
    # status group rank on the uncapped score; ties: typed keywords, freshness,
    # photo count, then id (deterministic).
    candidates.sort(key=cmp_to_key(_compare_rank_items))
    for item in candidates:
        item.pop("_kw")
        item.pop("_pet_banned")
        item.pop("photo_count")
        item.pop("id")
    out["total"] = len(candidates)
    out["items"] = candidates if limit is None else candidates[:max(0, int(limit))]
    return out


def client_matches(broker_id, client, *, include_stale=False, limit=30,
                   keywords=(), now=None, listings=None):
    """Rank broker's own sendable listings for one of broker's clients.

    Returns {items: [{listing, score, raw_score, freshness}], total,
    hidden_draft_count, hidden_stale_count, hidden_budget_floor_count,
    hidden_stale_ids}.  ``keywords`` (bot: special requests typed after the
    client is created) only break ties; they never change the score.
    """
    if not client or client.get("broker_id") != broker_id:
        return _empty()
    if not client_is_matchable(client):
        reason = client_matchability_reason(client)
        return _empty(reason)
    rows = (list_broker_listings(broker_id, limit=1_000_000)
            if listings is None else listings)
    return _rank(rows, client, limit, include_stale, keywords, now)


def header_matches(broker_id, client, *, listings=None):
    """The ranked result behind the "N căn hợp" header (stale ones included).

    Shared by send_rules.send_listing_options and client_match_count so the
    hub badge and the matches header can never use two formulas.
    """
    return client_matches(broker_id, client, include_stale=True, limit=None,
                          listings=listings)


def client_match_count(broker_id, client, *, listings=None):
    """Number printed as "N căn hợp"; equals send_listing_options matched_count."""
    # Today rows are raw table rows; the header ranks the decoded client.
    full = get_client(client["id"], broker_id=broker_id) if client else None
    return len(header_matches(broker_id, full, listings=listings)["items"])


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
        # Apply the same done-status predicate as client_matches().
        if not client_is_matchable(client):
            continue
        if not _passes_hard(row, client):
            continue
        if not _above_budget_floor(row, client):
            out["hidden_budget_floor_count"] += 1
            continue
        raw = raw_score(row, client, now=now)
        item = {"client": client, "score": score(row, client, now=now),
                      "raw_score": raw, "freshness": info,
                      "warning_label": warning_label(row),
                      "_pet_banned": _pet_banned(row, client),
                      "_kw": 0, "photo_count": listing_rules.listing_photo_count(row),
                      "id": client["id"], "listing": row}
        pet_note = _pet_note(row, client)
        if pet_note:
            item["pet_note"] = PET_NOT_ALLOWED_REASON
            item["pet_note_text"] = PET_NOT_ALLOWED_NOTE
        over_note = over_budget_note(row, client)
        if over_note:
            item["over_budget_note"] = over_note
        items.append(item)
    items.sort(key=cmp_to_key(_compare_rank_items))
    for item in items:
        item.pop("_pet_banned")
        item.pop("_kw")
        item.pop("photo_count")
        item.pop("id")
        item.pop("listing")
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
    if not client_is_matchable(client):
        return _empty(client_matchability_reason(client))
    rows = list_broker_listings(responder_id, limit=1_000_000)
    return _rank(rows, client, limit, False, (), now)


def receiver_may_get_lead(broker_id, request=None):
    """(allowed, remaining) for the proactive "new lead" notice (round RX).

    Posting a request needs Max, so only the RECEIVER side has a rule: Pro
    (auto_match) receives as before, remaining None (no count); a free
    broker receives while xbroker_match trial uses remain, and the notice
    says how many; none left, no notice."""
    from . import renter_owner
    if request and renter_owner.is_virtual_owner(request.get("broker_id")):
        return True, None
    from .trial import check_trial
    if gate.tier_allows(broker_id, "premium"):
        return True, None
    allowed, remaining = check_trial(broker_id, "xbroker_match")
    if not allowed or remaining == 0:
        return False, 0
    return True, remaining


def requester_may_send_leads(requester_id):
    """Whether this request owner may start proactive lead distribution."""
    from . import renter_owner
    if renter_owner.is_virtual_owner(requester_id):
        return True
    return gate.requires_tier(requester_id, "broadcast")
