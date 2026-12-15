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

import json
import re
import time
import functools
import unicodedata
from functools import cmp_to_key

from geo import locations
from geo import near as near_geo
from geo.cities import DEFAULT_CITY

from . import gate
from . import listing_rules
from . import request_fields
from .clients import bedroom_or_more, get_client, list_clients
from .listings import confirmed_ts, fresh_ts, list_broker_listings


# ASSUMPTION (owner decision 18/10/2026), not a measured number: a listing
# priced at >= 80% of the client's minimum budget is still worth suggesting
# (it ranks below a listing inside the budget); below 80% it is hidden.
# Re-measure when real clients exist: how far below the minimum can a listing
# be and the client still goes to view it?
MIN_BUDGET_FLOOR = 0.80
# Owner decision 17/11/2026: an approximate budget ("khoang 15tr", or one plain amount) means
# about that amount, +-20%.  The stored budget_max stays the amount the broker wrote.
APPROX_BUDGET_TOLERANCE = 0.20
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
    return _fold_cached(str(text or ""))


@functools.lru_cache(maxsize=16384)       # PERF5 13/12: pure function of the string; the ranker folds the same few thousand words per client
def _fold_cached(text):
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d").strip()


def client_criteria(client):
    """Return every field consumed by the shared matching policy."""
    client = client or {}
    return {key: client.get(key) for key in (
        "id", "broker_id", "budget_min", "budget_max", "bedrooms",
        "district", "ward", "property_type", "accepted_bedrooms",
        "accepted_areas", "excluded_areas", "budget_approx", "pets",
        "status", "city", "move_in_date", "lease_months", "want_amenities",
        "want_views", "want_lease_type", "needs_foreigner_ok", "needs_ev",
        "requirements_raw", "near") + request_fields.REQUEST_KEYS}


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
PET_SMALL_ONLY_REASON = "pet_small_only"
PET_SMALL_ONLY_NOTE = "Chủ nhà chỉ nhận thú cưng nhỏ"
PET_SMALL_ONLY_NOTE_EN = "Small pets only"

# MATCHCODE (owner 09/11): coded wants and move-in / lease length rank softly.
# The cap stays below the smallest hard-score step (10: photos >= 3), and the
# points join raw_score BEFORE the completeness and freshness multipliers, so a
# soft want never reverses a price / area / bedroom / photo difference.
SOFT_FIT_MAX = 9
SOFT_WEIGHTS = {"move_in": 3, "lease": 2, "foreigner_ok": 2, "amenity": 2,
                "view": 1, "ev": 1}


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


def wanted_property_types(client):
    """EMBERSTEPS 15/12: the home types a client accepts. A renter request that named several keeps the list in its
    fields JSON (requirements_raw, like the pin); otherwise the single ``property_type`` column. [] = any type."""
    raw = (client or {}).get("requirements_raw")
    if isinstance(raw, str) and raw.lstrip().startswith("{") and "property_types" in raw:
        try:
            listed = (json.loads(raw) or {}).get("property_types")
        except ValueError:
            listed = None
        values = [str(v).strip() for v in listed if isinstance(v, str) and v.strip()] if isinstance(listed, list) else []
        if values:
            return values
    single = ((client or {}).get("property_type") or "").strip()
    return [single] if single else []


def _type_accepted(client_type, listing_type):
    """MATCHFIX1 (Khanh 29/11): a villa is a house; a client who wants a villa still gets villas only."""
    return listing_type == client_type or (client_type == "house" and listing_type == "villa")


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
                and _type_accepted(
                    client_type, _fold((listing.get("parsed") or {}).get("property_type"))))
    return _bedroom_accepts(_parsed_number(listing, "bedrooms"), choices)


PET_NOT_ALLOWED_REASON = "pet_not_allowed"


def _pet_note(listing, client):
    """Return a pet reason for a pet-owning client: a ban or small-only."""
    pets = (client or {}).get("pets")
    normalized = _fold(pets)
    if not normalized or normalized in PET_NO_VALUES:
        return None
    parsed = listing.get("parsed") or {}
    policy = _fold(parsed.get("pet_policy"))
    if policy == "not_allowed" or parsed.get("pet_friendly") is False:
        return PET_NOT_ALLOWED_REASON
    if policy == "small_only":
        return PET_SMALL_ONLY_REASON
    return None


def _pet_banned(listing, client):
    """Only a real ban (not small-only) lowers rank / drops renter requests."""
    return _pet_note(listing, client) == PET_NOT_ALLOWED_REASON


def _pet_note_fields(item, listing, client, lang="vi"):
    reason = _pet_note(listing, client)
    if reason == PET_NOT_ALLOWED_REASON:
        item["pet_note"] = PET_NOT_ALLOWED_REASON
        item["pet_note_text"] = PET_NOT_ALLOWED_NOTE
    elif reason == PET_SMALL_ONLY_REASON:
        item["pet_note"] = PET_SMALL_ONLY_REASON
        item["pet_note_text"] = (PET_SMALL_ONLY_NOTE_EN if lang == "en"
                                 else PET_SMALL_ONLY_NOTE)


def _compare_rank_items(left, right):
    """Keep main ordering except for the owner's narrow pet tie-break rule."""
    left_uncertain = (left["listing"].get("status") == UNCERTAIN_STATUS
                      or bool(left.get("_avail_unc")))
    right_uncertain = (right["listing"].get("status") == UNCERTAIN_STATUS
                       or bool(right.get("_avail_unc")))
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


client_near = near_geo.client_near


def _near_state(listing, client):
    """RENTMAP 08/12: "in" / "approx" / "out" for a client with a pin and a listing with coordinates, else None."""
    near = client_near(client)
    if not near:
        return None
    return near_geo.listing_fit(listing.get("parsed") or {}, near)["state"]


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


def _building_words(name):
    words = re.findall(r"[a-z0-9]+", _fold(name or ""))
    if words and words[0] == "the":
        words = words[1:]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


def building_name_matches(listing_building, excluded_name):
    """True when the listing's building is the named one: the name's words appear in order in the listing's
    building name, plural-insensitive ('Sam Towers' = 'SAM Tower', 'Hiyori' = 'Hiyori Aqua Tower')."""
    have, want = _building_words(listing_building), _building_words(excluded_name)
    if not have or not want:
        return False
    return any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1))


def _excluded_area_matches(listing, area):
    """Excluded current wards are exact; district exclusions stay broad."""
    parsed = listing.get("parsed") or {}
    if isinstance(area, dict) and (area.get("building") or area.get("level") == "building"):
        # CLIENTREAD (Khanh 28/11): an excluded building removes listings in that building only, never its ward.
        return building_name_matches(parsed.get("building_name"),
                                     area.get("building") or area.get("alias") or area.get("name"))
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
        allowed_maximum = maximum * (1 + APPROX_BUDGET_TOLERANCE)
    if allowed_maximum is not None and (price is None or price > allowed_maximum):
        return False
    if (maximum is not None and client.get("budget_approx") and _number(client.get("budget_min")) is None
            and price is not None and price < maximum * (1 - APPROX_BUDGET_TOLERANCE)):
        return False
    listing_bedrooms = _parsed_number(listing, "bedrooms")
    renter_studio_zero = (renter_request and _has_studio_choice(client.get("accepted_bedrooms") or [])
                          and listing_bedrooms == 0 and not property_type)
    if has_bedroom_choices and not renter_studio_zero and not _accepts_bedroom(listing, client):
        return False
    if not has_bedroom_choices and bedrooms is not None and listing_bedrooms != bedrooms:
        return False
    accepted_areas = client.get("accepted_areas") or []
    near_state = _near_state(listing, client)    # RENTMAP 08/12: a pin + radius judges homes that have coordinates
    if near_state == "out":
        return False
    if near_state is None:                       # no pin, or a home without coordinates: the district rule as before
        if accepted_areas:
            if not _area_matches_any(listing, accepted_areas):
                return False
        elif not locations.areas_match(parsed, client):
            return False
    if any(_excluded_area_matches(listing, area)
           for area in (client.get("excluded_areas") or [])):
        return False
    wanted_types = wanted_property_types(client)
    if (wanted_types and not studio_client
            and not any(_type_accepted(kind, (parsed.get("property_type") or "").strip()) for kind in wanted_types)):
        return False
    # REQFIELDS (Khanh 29/11): a listing that states the opposite of a want read from the request is dropped.
    if request_fields.hard_violation(listing, client):
        return False
    return True


def _above_budget_floor(listing, client):
    minimum = _number(client.get("budget_min"))
    if not minimum:
        return True
    price = _parsed_number(listing, "price_vnd")
    return price is not None and price >= minimum * MIN_BUDGET_FLOOR


def pet_note_text(listing, client):
    item = {}
    _pet_note_fields(item, listing, client)
    return item.get("pet_note_text")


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
    from media.listing_photos import photo_count
    has_price = bool((listing.get("parsed") or {}).get("price_vnd"))
    return status_ok and has_price and photo_count(listing) > 0


def warning_label(listing, lang="vi"):
    """Availability warning shown for a sendable-but-uncertain listing."""
    if (listing or {}).get("status") == UNCERTAIN_STATUS:
        if lang == "vi":
            return UNCERTAIN_WARNING_LABEL
        from listings.listing_codes import public_text
        return public_text("uncertain_warning", lang)
    return None


def _stale_days():
    """Ngưỡng ẩn mặc định: AVAIL_HIDE_DAYS khi availability bật, ngược lại STALE_AFTER_DAYS."""
    try:
        from . import availability, settings
        if availability.enabled():
            return int(settings.get("AVAIL_HIDE_DAYS"))
    except Exception:
        pass
    return STALE_AFTER_DAYS


def _own_uncertain(listing, now):
    """Căn «chưa chắc» theo tuổi riêng (availability.own_state); tắt -> False."""
    try:
        from . import availability
        return availability.own_state(listing, now) == "uncertain"
    except Exception:
        return False


def _tiers():
    """FRESHNESS_TIERS với mốc «Mới» = P (AVAIL_PRIORITY_DAYS, Quản trị) khi availability bật; tắt -> bảng gốc.
    Các mốc sau giữ đơn điệu: không bao giờ nhỏ hơn mốc trước + 1."""
    try:
        from . import availability, settings
        if not availability.enabled():
            return FRESHNESS_TIERS
        p = int(settings.get("AVAIL_PRIORITY_DAYS"))
    except Exception:
        return FRESHNESS_TIERS
    out, prev = [], 0
    for i, (below, emoji, label, mult) in enumerate(FRESHNESS_TIERS):
        edge = p + 1 if i == 0 else max(below, prev + 1)   # n nguyên ≤ P còn ưu tiên (khớp màu vàng ≤ P)
        out.append((edge, emoji, label, mult))
        prev = edge
    return tuple(out)


def freshness(listing, now=None):
    """{age_days, emoji, label, multiplier, stale} from the last confirmation."""
    now = time.time() if now is None else now
    ts = fresh_ts(listing) or now   # SHAREFRESH: send signal, capped
    age = max(0.0, (now - ts) / 86400)
    stale_days = _stale_days()
    for below, emoji, label, mult in _tiers():
        if age < below:
            break
    else:
        emoji, label, mult = OLD_TIER if age <= stale_days else STALE_TIER
    return {"age_days": int(age), "emoji": emoji, "label": label,
            "multiplier": mult, "stale": age > stale_days}


def _iso_day(value):
    from datetime import date
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _wanted_codes(client, key):
    value = client.get(key)
    return [c for c in value if isinstance(c, str)] if isinstance(value, (list, tuple)) else []


def _fit_move_in(listing, client, today=None):
    wanted = _iso_day(client.get("move_in_date"))
    if wanted is None:
        return None
    from listings import listing_codes
    from . import vntime
    today = (_iso_day(today) if today else None) or vntime.today()
    wanted = max(wanted, today)
    state = listing_codes.availability(
        listing.get("parsed") or {}, listing.get("status"), today=today)
    if state["state"] == "now":
        return 1.0
    if state["state"] == "dated":
        available = _iso_day((listing.get("parsed") or {}).get("available_from"))
        if available is not None:
            return 1.0 if available <= wanted else 0.0
    return 0.5


def _fit_lease(listing, client):
    parsed = listing.get("parsed") or {}
    months = _number(client.get("lease_months"))
    wanted_type = client.get("want_lease_type") or None
    if months is None and not wanted_type:
        return None
    minimum = _number(parsed.get("min_lease_months"))
    lease_type = parsed.get("lease_type") or None
    if months is not None:
        if minimum is not None:
            return 1.0 if minimum <= months else 0.0
        if lease_type is None:
            return 0.5
        if months >= 3:
            return {"long_term": 1.0, "flexible": 1.0, "short_term": 0.5}.get(lease_type, 0.5)
        return {"short_term": 1.0, "flexible": 1.0, "long_term": 0.0}.get(lease_type, 0.5)
    if lease_type is None and minimum is not None:
        lease_type = "short_term" if minimum <= 2 else "long_term"
    if lease_type is None:
        return 0.5
    if lease_type == wanted_type or lease_type == "flexible" or wanted_type == "flexible":
        return 1.0
    return 0.0 if wanted_type == "short_term" else 0.5


def _fit_listed(listing, client, want_key, parsed_key):
    wanted = _wanted_codes(client, want_key)
    if not wanted:
        return None
    have = (listing.get("parsed") or {}).get(parsed_key)
    have = set(have) if isinstance(have, (list, tuple)) else set()
    return [(code, 1.0 if code in have else 0.0) for code in wanted]


def soft_fit(listing, client, today=None):
    """MATCHCODE soft criteria: ({key: (weight, fit)}, soft points).

    Points = SOFT_FIT_MAX x sum(w*fit) / sum(w) over the criteria the client
    set; a client with none gets 0, so its score and order equal main.
    Per-code entries (``amenity:pool``) have weight 0: they only report."""
    parsed = listing.get("parsed") or {}
    parts = {}
    fit = _fit_move_in(listing, client, today)
    if fit is not None:
        parts["move_in"] = (SOFT_WEIGHTS["move_in"], fit)
    fit = _fit_lease(listing, client)
    if fit is not None:
        parts["lease"] = (SOFT_WEIGHTS["lease"], fit)
    if client.get("needs_foreigner_ok"):
        value = _fold(parsed.get("foreigner_ok"))
        parts["foreigner_ok"] = (SOFT_WEIGHTS["foreigner_ok"],
                                 1.0 if value == "yes" else 0.0 if value == "no" else 0.5)
    for kind, want_key, parsed_key in (("amenity", "want_amenities", "amenities"),
                                       ("view", "want_views", "view")):
        listed = _fit_listed(listing, client, want_key, parsed_key)
        if listed:
            parts[kind] = (SOFT_WEIGHTS[kind], sum(f for _c, f in listed) / len(listed))
            for code, f in listed:
                parts[f"{kind}:{code}"] = (0, f)
    if client.get("needs_ev"):
        value = _fold(parsed.get("ev_policy"))
        parts["ev"] = (SOFT_WEIGHTS["ev"],
                       1.0 if value == "allowed" else 0.0 if value == "not_allowed" else 0.5)
    parts.update(request_fields.soft_parts(listing, client))     # REQFIELDS: clear match 1.0, unknown 0.5
    total = sum(w for w, _f in parts.values())
    if not total:
        return parts, 0.0
    return parts, SOFT_FIT_MAX * sum(w * f for w, f in parts.values()) / total


def fit_matched(listing, client):
    """Keys of the soft criteria this listing meets fully, e.g. amenity:pool."""
    parts, _points = soft_fit(listing, client)
    return [key for key, (_w, f) in parts.items()
            if f == 1.0 and key not in ("amenity", "view")]


_FIT_NOTE_LABELS = {
    "vi": {"prefix": "Khớp: ", "foreigner_ok": "nhận khách nước ngoài",
           "ev": "cho xe điện", "lease": "hợp thời hạn thuê", "view": "view {}"},
    "en": {"prefix": "Matches: ", "foreigner_ok": "foreigners welcome",
           "ev": "EV allowed", "lease": "fits lease length", "view": "{} view"},
}


def fit_note_text(matched, lang="vi", words=None):
    """One shared "Khớp: ..." line for bot and mini app (None when empty).

    ``words`` lets a surface that has more languages (the public /s/ page) supply its own translated
    fixed words; the assembly stays here, so there is one rule."""
    from listings import listing_codes
    if words is None:
        lang = lang if lang in _FIT_NOTE_LABELS else "en"
        words = _FIT_NOTE_LABELS[lang]

    def lower(text):
        text = str(text)
        return text[:1].lower() + text[1:]
    matched = list(matched or ())
    parts = [lower(listing_codes.label("amenities", k.split(":", 1)[1], lang))
             for k in matched if k.startswith("amenity:")]
    parts += [words["view"].format(lower(listing_codes.label("view", k.split(":", 1)[1], lang)))
              for k in matched if k.startswith("view:")]
    parts += [words[k] for k in ("foreigner_ok", "ev", "lease") if k in matched]
    return words["prefix"] + ", ".join(parts) if parts else None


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
    near_state = _near_state(listing, client)
    if near_state in ("in", "approx"):
        value += 20 if near_state == "in" else 15
    elif near_state is None and client_near(client):
        # a home with no coordinates stays in, ranked after the ones the pin can measure
        value += 10 if (not accepted_areas and not district and not ward) or (
            accepted_areas and _area_matches_any(listing, accepted_areas)) or (
            not accepted_areas and locations.areas_match(listing.get("parsed") or {}, client)) else 0
    elif accepted_areas:
        if _area_matches_any(listing, accepted_areas):
            value += 20
    elif not district and not ward:
        value += 10
    elif locations.areas_match(listing.get("parsed") or {}, client):
        value += 20
    if listing_rules.listing_photo_count(listing) >= 3:
        value += 10
    value += soft_fit(listing, client)[1]

    # Completeness is a ranking incentive (complete data ranks higher).
    from core.utils import completeness_score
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
    parsed = listing.get("parsed") or {}
    highlights = [_fold(h) for h in parsed.get("highlights") or []]
    amenities = parsed.get("amenities") or []
    return sum(1 for k in keywords if any(k in h for h in highlights)
               or (amenities and listing_rules.amenity_keyword_hit(k, amenities)))   # PARSEB: codes count too


def _empty(reason=None):
    out = {"items": [], "total": 0, "hidden_draft_count": 0,
            "hidden_stale_count": 0, "hidden_budget_floor_count": 0,
            "hidden_stale_ids": []}
    if reason:
        out["reason"] = reason
    return out


def _fit_fields(item, listing, client):
    matched = fit_matched(listing, client)
    item["fit_matched"] = matched
    note = fit_note_text([k for k in matched if k != "move_in"], "vi")
    if note:
        item["fit_note_text"] = note
    from . import softreq
    softreq.annotate(item, listing, client)    # SOFTREQ: answers rank softly, never exclude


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
                           "_avail_unc": _own_uncertain(listing, now),
                           "photo_count": listing_rules.listing_photo_count(listing),
                           "id": listing["id"]}
        _pet_note_fields(item, listing, client)
        _fit_fields(item, listing, client)
        over_note = over_budget_note(listing, client)
        if over_note:
            item["over_budget_note"] = over_note
        floor_note = request_fields.floor_note_text(listing, client)
        if floor_note:
            item["floor_note_text"] = floor_note
        candidates.append(item)
    # Confirmed inventory always precedes uncertain inventory.  Within each
    # status group rank on the uncapped score; ties: typed keywords, freshness,
    # photo count, then id (deterministic).
    candidates.sort(key=cmp_to_key(_compare_rank_items))
    for item in candidates:
        item.pop("_kw")
        item.pop("_pet_banned")
        item.pop("_avail_unc", None)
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


def requirement_from_listing(listing):
    """Internal criteria of `similar_listings` (VIEWINGTIME 1b): the booked home's own district / ward / type /
    bedrooms and price x0.8..x1.2 (rounded to 500k). Never returned to a screen, never fills a form (Khanh 03/12)."""
    parsed = (listing or {}).get("parsed") or {}
    out = {"city": (listing or {}).get("city")}
    for key in ("district", "ward", "property_type", "bedrooms"):
        if parsed.get(key) not in (None, ""):
            out[key] = parsed[key]
    price = parsed.get("price_vnd")
    try:
        price = float(price)
    except (TypeError, ValueError):
        price = None
    if price and price > 0:
        step = 500_000
        out["budget_min"] = int(round(price * 0.8 / step)) * step
        out["budget_max"] = int(round(price * 1.2 / step)) * step
    return out


def similar_listings(broker_id, listing_id, *, limit=5, exclude_ids=()):
    """Homes like `listing_id` from the broker's OWN stock only (VIEWINGTIME 1b, Khanh 03/12).

    Uses `client_matches` (sendable, fresh, scored) with a client built from the seed home; never a new matcher.
    Drops the seed and `exclude_ids`. Same shape as client_matches items; [] when the seed is gone."""
    seed = gate.usable_listing(broker_id, listing_id)
    if not seed:
        return []
    need = requirement_from_listing(seed)
    if not client_is_matchable(need):
        return []
    skip = {str(seed["id"])} | {str(x) for x in exclude_ids or ()}
    pseudo = {**need, "broker_id": broker_id, "status": "new"}
    items = client_matches(broker_id, pseudo, include_stale=False, limit=None)["items"]
    return [i for i in items if str(i["listing"]["id"]) not in skip][:max(0, int(limit))]


def header_matches(broker_id, client, *, listings=None, include_stale=False):
    """The ranked result behind the "N căn hợp" header.

    OLDDEFAULT 10/11: stale listings are NOT counted by default, so the number
    equals the default (old-hidden) list; include_stale=True is the switch-on view.

    Shared by send_rules.send_listing_options and client_match_count so the
    hub badge and the matches header can never use two formulas.
    """
    return client_matches(broker_id, client, include_stale=include_stale, limit=None,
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
        _pet_note_fields(item, row, client)
        _fit_fields(item, row, client)
        over_note = over_budget_note(row, client)
        if over_note:
            item["over_budget_note"] = over_note
        floor_note = request_fields.floor_note_text(row, client)
        if floor_note:
            item["floor_note_text"] = floor_note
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
    if remaining == -1:      # TIERSPLIT 06/12: receiving is unlimited on Free too, so no "còn N lượt" line
        return True, None
    return True, remaining


def requester_may_send_leads(requester_id):
    """Whether this request owner may start proactive lead distribution."""
    from . import renter_owner
    if renter_owner.is_virtual_owner(requester_id):
        return True
    return gate.requires_tier(requester_id, "broadcast")
