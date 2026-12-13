"""Domain rules for the renter proposal comparison screen."""
import datetime as dt
import base64
import hashlib
import hmac
import json
import math
import re

from geo import buildings
from listings import listing_codes
from media import listing_photos
from media import photos
from renter import renter_rules
from renter import renter_text
from db.core import connect
from contextlib import closing
from core import schema
from db import match, matching, post_lang, renter, vntime
from db.listings import get_listing
from db import pair_events


LIVE_STATUSES = frozenset(("submitted", "uncertain", "active"))
COLORS = ("blue", "orange", "purple", "red", "green", "teal")
FIT_ORDER = ("price", "bedrooms", "area", "property_type", "move_in", "pets",
             "amenity", "view", "foreigner_ok", "ev", "lease")
RENTER_PHOTO_TTL = 3600
# OFFERBAL 07/12 (Khanh decision 1): the renter sees ten homes at a time; the server still returns every home.
OFFER_PAGE_SIZE = 10


def _fields(source):
    return (source or {}).get("parsed_fields", source or {}) or {}


def fit_criteria(listing, fields, today):
    """Return the published renter-only criteria and their degree of fit."""
    parsed = schema.normalize_parsed((listing or {}).get("parsed") or {})
    wanted = _fields(fields)
    view = renter_rules.edit_view(wanted)
    rows = []

    low, high = view.get("min_price"), view.get("max_price")
    if low is not None or high is not None:
        price = parsed.get("price_vnd")
        if price is None:
            value = 0.5
        elif low is not None and price < low:
            value = 0.5
        elif high is not None and price > high:
            value = 0.5 if int(price) * 10 <= int(high) * 11 else 0
        else:
            value = 1
        rows.append({"key": "price", "weight": 3, "fit": value})

    choices = view.get("accepted_bedrooms") or (
        [] if wanted.get("bedrooms") is None else [wanted.get("bedrooms")])
    if choices:
        if parsed.get("bedrooms") is None and parsed.get("property_type") != "studio":
            value = 0.5
        else:
            client = renter_rules._criteria_from_fields("", wanted)
            client["property_type"] = None
            value = 1 if matching._accepts_bedroom(
                {"parsed": parsed, "status": (listing or {}).get("status")}, client) else 0
        rows.append({"key": "bedrooms", "weight": 3, "fit": value})

    selected = wanted.get("areas") or ([] if not wanted.get("district") else [wanted.get("district")])
    excluded = wanted.get("excluded_areas") or []
    if selected or excluded or matching.client_near(wanted):
        area_listing = {"parsed": parsed, "status": (listing or {}).get("status")}
        near_state = matching._near_state(area_listing, wanted)   # RENTMAP 08/12: a pin + radius measures homes with coordinates
        if near_state in ("in", "approx"):
            value = 1 if near_state == "in" else 0.5
        elif near_state == "out":
            value = 0
        elif not parsed.get("district") and not parsed.get("ward"):
            value = 0.5
        elif any(matching._excluded_area_matches(area_listing, area) for area in excluded):
            value = 0
        elif selected:
            value = 1 if matching._area_matches_any(area_listing, selected) else 0
        else:
            value = 1
        rows.append({"key": "area", "weight": 2, "fit": value})

    wanted_type = view.get("property_type")
    if wanted_type:
        actual = parsed.get("property_type")
        value = 0.5 if not actual else (1 if actual == wanted_type else 0)
        rows.append({"key": "property_type", "weight": 1, "fit": value})

    # RUIFIX7 C3: the soft wants (move-in day, stay, amenities, views, foreigners, EV) are scored by the one
    # rule the broker side uses (matching.soft_fit); each criterion weighs 1 in the renter's x/5.
    soft_client = {"move_in_date": view.get("move_in"), "lease_months": wanted.get("lease_months"),
                   "want_amenities": wanted.get("want_amenities"), "want_views": wanted.get("want_views"),
                   "want_lease_type": wanted.get("want_lease_type"),
                   "needs_foreigner_ok": wanted.get("needs_foreigner_ok"), "needs_ev": wanted.get("needs_ev")}
    parts, _points = matching.soft_fit({"parsed": parsed, "status": (listing or {}).get("status")}, soft_client, today)
    soft_rows = [{"key": key, "weight": 1, "fit": parts[key][1]}
                 for key in ("move_in", "amenity", "view", "foreigner_ok", "ev", "lease") if key in parts]
    rows += [row for row in soft_rows if row["key"] == "move_in"]

    if wanted.get("pets") == "allowed":
        policy = parsed.get("pet_policy")
        value = 1 if policy == "allowed" else 0 if policy == "not_allowed" else 0.5
        rows.append({"key": "pets", "weight": 1, "fit": value})
    return rows + [row for row in soft_rows if row["key"] != "move_in"]


def mismatch_flags(listing, fields, today):
    """RENTNOTIFY4: does the home break a hard want? over_budget = price above the renter's top price; bedrooms_miss =
    the bedrooms criterion of fit_criteria scores 0. One rule for the bot notice, the proposal order and the label."""
    parsed = schema.normalize_parsed((listing or {}).get("parsed") or {})
    high = renter_rules.edit_view(_fields(fields)).get("max_price")
    price = parsed.get("price_vnd")
    over = high is not None and price is not None and int(price) > int(high)
    rows = fit_criteria(listing, fields, today)
    miss = any(row["key"] == "bedrooms" and row["fit"] == 0 for row in rows)
    return {"over_budget": bool(over), "bedrooms_miss": bool(miss),
            "budget_vnd": int(high) if over else None}


def _fit_result(listing, fields, today, lang=None):
    """Compute the score and its gaps from one fit_criteria result."""
    rows = fit_criteria(listing, fields, today)
    if not rows:
        return None, []
    total = sum(row["weight"] for row in rows)
    earned_twice = sum(row["weight"] * int(row["fit"] * 2) for row in rows)
    result = (5 * earned_twice + total) // (2 * total)
    score = min(result, 4) if any(row["fit"] < 1 for row in rows) else result
    if lang is None or score == 5:
        return score, []
    order = {key: index for index, key in enumerate(FIT_ORDER)}
    unmet = sorted((row for row in rows if row["fit"] < 1),
                   key=lambda row: (row["fit"], -row["weight"], order[row["key"]]))[:2]
    gaps = []
    for row in unmet:
        state = "miss" if row["fit"] == 0 else "ask"
        label = renter_text.get("offer_crit_" + row["key"], lang)
        state_text = renter_text.get("offer_state_" + state, lang)
        gaps.append({"key": row["key"], "state": state, "text": label + ": " + state_text})
    return score, gaps


def fit_score(listing, fields, today):
    """Return a half-up x/5 fit score without post-quality bonuses."""
    return _fit_result(listing, fields, today)[0]


def cheaper_by_vnd(listing):
    """Extension point for the later photo-hash comparison round."""
    return None


def broker_color(key):
    digest = hashlib.sha256(str(key).encode("utf-8")).digest()
    return COLORS[digest[0] % len(COLORS)]


def _json_list(value):
    if isinstance(value, list):
        return value
    try:
        data = json.loads(value or "[]")
    except (TypeError, ValueError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _opaque_code(request_id, kind, target):
    return renter.offer_code(request_id, kind, target)


def _language(row):
    return renter_rules.display_language(row.get("language"), "en")


def _today(now):
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    return vntime.from_ts(stamp).date().isoformat()


def _known_label(field, value, lang):
    code = str(value or "").strip().lower()
    return listing_codes.label(field, code, lang) if code in listing_codes.codes(field) else ""


def _amenity_labels(parsed, lang):
    """The one label list of a home's amenities (detail page and card chips share it)."""
    labels = [_known_label("amenities", code, lang) for code in (parsed or {}).get("amenities") or []]
    return [label for label in labels if label]


def _number(value):
    if value is None or value == "":
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    return str(int(number)) if number.is_integer() else format(number, "g")


def _availability_text(listing, lang, today):
    parsed = listing["parsed"]
    state = listing_codes.availability(parsed, listing.get("status"), today)
    if state.get("state") == "now":
        return renter_text.get("offer_avail_now", lang)
    if state.get("state") == "dated":
        try:
            date = renter_text.day_text(dt.date.fromisoformat(str(parsed.get("available_from"))[:10]), lang)
        except (TypeError, ValueError):
            return renter_text.get("offer_avail_unknown", lang)
        return renter_text.get("offer_avail_from", lang, date=date)
    return renter_text.get("offer_avail_unknown", lang)


def safe_title(parsed, lang):
    """Return the language-aware public listing title used on renter screens."""
    # VIEWFIX 12/12: the PARSER5 lookup (find_home_building) skips generic one-word OSM names, so «Sea Breeze
    # Tower» is no longer cut to the OSM entry «Tower»; a name outside the catalogue still gives type + area.
    found = buildings.find_home_building(parsed.get("building_name"))
    if found:
        return found["name"]
    property_type = parsed.get("property_type")
    kind = "edit_property_" + property_type if property_type in schema.PROPERTY_TYPES else "edit_property_apartment"
    label = renter_text.get(kind, lang)
    bedrooms = parsed.get("bedrooms")
    room = "" if property_type == "studio" or bedrooms == 0 else (
        renter_text.get("offer_title_bedrooms", lang, beds=int(bedrooms))
        if isinstance(bedrooms, (int, float)) else "—")
    area = parsed.get("ward") or parsed.get("district") or "—"
    if lang != "vi":
        area = post_lang.fold_place_name(area)
    return " ".join(value for value in (label, room, area) if value)


_safe_title = safe_title  # Compatibility for older callers outside this module.


def public_broker_name(value, lang):
    """Remove contact handles and links from a broker-controlled display name."""
    networks = frozenset(("zalo", "facebook", "fb", "telegram", "tele", "ig", "instagram"))
    blocked = re.compile(r"(?:[./@]|https?://|www\.)", re.I)
    kept = []
    drop_next = False
    for word in str(value or "").split():
        marker = word.casefold().strip(".,;:!?()[]{}")
        if drop_next:
            drop_next = False
            continue
        if marker in networks:
            drop_next = True
            continue
        if any(character.isdigit() for character in word) or ":" in word or "：" in word:
            continue
        if blocked.search(word) or any(network in marker for network in networks):
            continue
        kept.append(word)
    clean = " ".join(kept)
    clean = renter_rules.redact_phones(clean).strip()
    return clean or renter_text.get("offer_broker_fallback", lang)


def _numeric(value):
    if value is None or isinstance(value, bool) or isinstance(value, str):
        return None
    try:
        return value if math.isfinite(float(value)) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _utility_text(value, unit):
    value = _numeric(value)
    return f"{_number(value)} {unit}" if value is not None else "—"


def _photo_key(token):
    return hmac.new(b"TrueNest renter photo", token.encode(), hashlib.sha256).digest()


def _photo_token(payload, token):
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    body = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    signature = hmac.new(_photo_key(token), body.encode(), hashlib.sha256).hexdigest()
    return body + "." + signature


def verify_photo_token(value, token, now):
    """Validate a renter-photo token without reading the database or Telegram."""
    if not token or not isinstance(value, str):
        return None, "invalid"
    try:
        body, signature = value.rsplit(".", 1)
        expected = hmac.new(_photo_key(token), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            return None, "invalid"
        raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        payload = json.loads(raw.decode())
        if not isinstance(payload, dict) or int(payload["x"]) <= int(now):
            return None, "expired"
        if not all(isinstance(payload.get(key), str) and payload[key]
                   for key in ("r", "l", "e")):
            return None, "invalid"
        payload["u"] = int(payload["u"])
        return payload, None
    except (KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None, "invalid"


def _temporary_photo_url(request_id, listing_id, entry_id, renter_id, token, now):
    if not token:
        return None
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    value = _photo_token({"r": request_id, "l": listing_id, "e": entry_id,
                          "u": int(renter_id), "x": int(stamp) + RENTER_PHOTO_TTL}, token)
    return "/api/renter/tgphoto/" + value


def _photo_urls(listing, request_id=None, renter_id=None, token=None, now=None):
    urls = []
    for entry in listing_photos.list_entries(listing):
        url = listing_photos.web_url(entry)
        if not url and entry.get("telegram_file_id") and request_id and renter_id is not None:
            url = _temporary_photo_url(request_id, listing["id"], entry["id"],
                                       renter_id, token, now)
        if url:
            urls.append(url)
    return urls


def renter_photo_file(payload, now):
    """Return an offered Telegram file id, after re-checking renter access."""
    row = renter_rules.owned_request(payload["u"], payload["r"])
    if not row:
        return None, "not_found"
    reason, _text, _days = _read_only(row, now, _language(row))
    if reason:
        return None, reason
    brokers, _lang = _broker_rows(row, now)
    for broker in brokers:
        if broker["banned"]:
            continue
        for source in broker["homes"]:
            listing = source["listing"]
            if listing["id"] != payload["l"]:
                continue
            for entry in listing_photos.list_entries(listing):
                if entry["id"] == payload["e"] and entry.get("telegram_file_id"):
                    return entry["telegram_file_id"], None
    # KHO 05/11: a live listing this renter was shown on the stock page of this request (its stock code exists).
    with closing(connect()) as conn:
        shown = conn.execute("SELECT 1 FROM renter_offer_codes WHERE request_id=? AND kind='home' AND target=?",
                             (row["id"], "stock:" + str(payload["l"]))).fetchone()
    listing = get_listing(payload["l"]) if shown else None
    if listing and listing.get("status") in LIVE_STATUSES:
        for entry in listing_photos.list_entries(listing):
            if entry["id"] == payload["e"] and entry.get("telegram_file_id"):
                return entry["telegram_file_id"], None
    return None, "not_found"


def chip_tags(parsed):
    """CHIPS (16/11): the language-safe tags the quick filter chips of the offers page match on (sea view, pets ok)."""
    raw = parsed.get("view")
    views = {str(item).strip().lower() for item in (raw if isinstance(raw, list) else [raw]) if item}
    amenities = {str(item).strip().lower() for item in parsed.get("amenities") or []}
    tags = []
    if "sea" in views or "seaview" in amenities:
        tags.append("sea")
    if str(parsed.get("pet_policy") or "").strip().lower() == "allowed":
        tags.append("pets")
    return tags


def price_chip(homes, lang):
    """CHIPS: the "under X" chip. X is the median price of the live homes rounded down to a whole million, and the chip
    keeps the homes priced strictly below it (about the cheaper half); no chip when that would keep none or all."""
    prices = sorted(home["price_vnd"] for home in homes if not home["gone"] and not home.get("skipped") and home["price_vnd"] is not None)
    if len(prices) < 2:
        return None
    middle = len(prices) // 2
    median = prices[middle] if len(prices) % 2 else (prices[middle - 1] + prices[middle]) / 2
    limit = int(median // 1_000_000) * 1_000_000
    kept = sum(1 for price in prices if price < limit)
    if not 0 < kept < len(prices):
        return None
    return {"max_vnd": limit, "text": renter_text.money(limit / 1_000_000, lang, short=True)}


def _public_home(listing, request_fields, request_id, broker_key, lang, today, gone,
                 renter_id=None, photo_token=None, now=None):
    parsed = schema.normalize_parsed(listing.get("parsed") or {})
    listing = dict(listing, parsed=parsed)
    key = _opaque_code(request_id, "home", listing["id"])
    price = parsed.get("price_vnd")
    fit, fit_gaps = (None, []) if gone else _fit_result(listing, request_fields, today, lang)
    flags = ({"over_budget": False, "bedrooms_miss": False} if gone
             else mismatch_flags(listing, request_fields, today))          # RENTNOTIFY4: same rule as the bot notice
    flag_texts = ([renter_text.listing_change_more(lang, "over_budget")] if flags["over_budget"] else []) + (
        [renter_text.listing_change_more(lang, "bedrooms_miss_flag")] if flags["bedrooms_miss"] else [])
    if flag_texts:                       # the flag says it; the two matching gaps would say it twice
        dropped = {"price"} if flags["over_budget"] else set()
        dropped |= {"bedrooms"} if flags["bedrooms_miss"] else set()
        fit_gaps = [gap for gap in fit_gaps if gap["key"] not in dropped]
    deposit = parsed.get("deposit_months")
    area = parsed.get("area_m2")
    baths = parsed.get("bathrooms")
    bedrooms = parsed.get("bedrooms")
    property_type = parsed.get("property_type")
    if property_type == "studio" or bedrooms == 0:
        rooms = renter_text.get("offer_studio", lang)
    elif baths is None:
        rooms = renter_text.get("offer_title_bedrooms", lang, beds=_number(bedrooms))
    else:
        rooms = renter_text.rooms_text(_number(bedrooms), _number(baths), lang)
    gap = None if gone else cheaper_by_vnd(listing)
    gap_text = renter_text.money(gap / 1_000_000, lang, short=True) if gap is not None else None
    urls = _photo_urls(listing, request_id, renter_id, photo_token, now)
    return {
        "key": key,
        "broker_key": broker_key,
        "title": safe_title(parsed, lang),
        "thumb": (photos.thumb_url(urls[0]) or urls[0]) if urls else None,
        "price_vnd": price,
        "price_text": renter_text.money(price / 1_000_000 if price is not None else None, lang, short=True),
        "fit": fit,
        "fit_text": renter_text.get("offer_fit", lang, x=fit) if fit is not None else "—",
        "fit_gaps": fit_gaps,
        "fit_reason_text": " · ".join(flag_texts + [gap["text"] for gap in fit_gaps]) or None,
        "over_budget": flags["over_budget"],
        "bedrooms_miss": flags["bedrooms_miss"],
        "deposit_text": renter_text.get("offer_deposit_months", lang, n=_number(deposit)) if deposit is not None else "—",
        "area_m2": area,
        "area_text": f"{_number(area)} m²" if area is not None else "—",
        "rooms_text": rooms,
        "area_label": " · ".join(renter_rules.place_label(value, lang) for value in (parsed.get("ward"), parsed.get("district")) if value) or "—",
        "furnishing_text": _known_label("furnishing", parsed.get("furnishing"), lang) or "—",
        "pet_text": _known_label("pet_policy", parsed.get("pet_policy"), lang) or "—",
        "amenity_chips": _amenity_labels(parsed, lang)[:3],
        "tags": [] if gone else chip_tags(parsed),
        "available_text": _availability_text(listing, lang, today),
        "gone": gone,
        "status_text": renter_text.get("offer_gone_label", lang) if gone else "",
        "cheaper_by_vnd": gap,
        "cheaper_text": renter_text.get("offer_cheaper", lang, gap=gap_text) if gap is not None else None,
        "cheaper_short": renter_text.get("offer_cheaper_short", lang, gap=gap_text) if gap is not None else None,
    }


def _broker_rows(row, now, photo_token=None):
    request_id = row["id"]
    fields = row.get("parsed_fields") or {}
    lang, today = _language(row), _today(now)
    proposals = match.offers_for_requests(row.get("match_request_ids") or [])
    grouped = {}
    for proposal_index, proposal in enumerate(proposals):
        broker_id = proposal.get("responder_broker_id")
        broker = renter.offer_broker(broker_id)
        if not broker:
            continue
        item = grouped.setdefault(broker_id, {
            "id": broker_id, "name": broker["display_name"] or broker["name"] or "",
            "banned": bool(broker["banned"]), "created_at": proposal.get("created_at") or 0,
            "homes": [], "targets": set(),
        })
        item["banned"] = item["banned"] or bool(broker["banned"])
        struck = set(_json_list(proposal.get("struck_listing_ids")))
        try:
            added_at = json.loads(proposal.get("listing_added_at") or "{}")
        except (TypeError, ValueError):
            added_at = {}
        added_at = added_at if isinstance(added_at, dict) else {}
        for listing_index, listing_id in enumerate(_json_list(proposal.get("listing_ids"))):
            if listing_id in struck or listing_id in item["targets"]:
                continue
            listing = get_listing(listing_id)
            if not listing:
                continue
            parsed = schema.normalize_parsed(listing.get("parsed") or {})
            live = listing.get("status") in LIVE_STATUSES
            if live and parsed.get("price_vnd") is None:
                continue
            item["targets"].add(listing_id)
            item["homes"].append({"listing": dict(listing, parsed=parsed),
                                  "proposal_index": proposal_index, "listing_index": listing_index,
                                  "proposal_created_at": proposal.get("created_at") or 0,
                                  "joined_at": added_at.get(listing_id) or proposal.get("created_at") or 0,
                                  "gone": not live})
    result = []
    with closing(connect()) as conn:
        intent_rows = conn.execute(
            "SELECT broker_id,status,slot_at FROM renter_contact_intents WHERE request_id=?",
            (request_id,)).fetchall()
    intents = {item["broker_id"]: dict(item) for item in intent_rows}
    contacted = {broker_id for broker_id, item in intents.items() if item["status"] != "declined"}
    from db import broker_terms, group_status
    excluded = group_status.renter_excluded()
    for data in grouped.values():
        # FEEBLOCK (Khanh 01/12): a broker stopped by an overdue fee leaves the page, unless the renter is already
        # in his flow (an invitation pending or booked) or, FEEPAUSE 2 (06/12), ticked his homes before the debt. terms_missing never hides homes from the renter.
        # REMINDGATE2 door 2: a broker outside the test group leaves the page the same way.
        held = intents.get(data["id"])
        if not (held and held["status"] in ("pending", "booked")) and (
                data["id"] in excluded or broker_terms.is_fee_blocked_for_request(data["id"], request_id, now=now)):
            continue
        broker_key = _opaque_code(request_id, "broker", data["id"])
        homes = []
        for source in data["homes"]:
            public = _public_home(source["listing"], fields, request_id, broker_key, lang,
                                  today, source["gone"], row.get("renter_telegram_id"),
                                  photo_token, now)
            homes.append(dict(source, public=public))
        if not homes:
            continue
        live = [home for home in homes if not home["gone"]]
        name = public_broker_name(data["name"], lang)
        result.append({**data, "key": broker_key, "name": name, "homes": homes, "live": live,
                       "contacted": data["id"] in contacted,
                       "intent": intents.get(data["id"])})
    _mark_units(request_id, result, fields)
    return result, lang


def _kho_units(copies, pinned, prefer_main=True, cells=None):
    """Rule I: the grouping of /kho (the admin's labels, a middle home the renter was not offered still bridges two
    that were: the kho card holds all three); the shown copy keeps the OFFERDEDUP order (live, pinned, lowest).

    prefer_main=False (OFFERBAL 07/12, the offers page): the kho card's main copy (decision 54/68) no longer overrides
    the shown copy; it is the lowest live price that is not suspect (unit_pick.offer_order), or the renter's pick.
    Every unit also carries "others": the other agents' live copies (unit_pick.other_copies)."""
    from geo import market
    with market.cells_scope():      # OFFERSPEED: one read of the market for the kho and every price check
        return _kho_units_in_scope(copies, pinned, prefer_main, cells)


def _area_median(cells):
    """The S6 area price of a home (geo.market_cells, the number the renter sees beside each price), or None."""
    from geo import market_cells

    def median_of(listing):
        parsed = listing.get("parsed") or {}
        cell = market_cells.cell_for_home(cells, parsed.get("district"), parsed.get("bedrooms"),
                                          parsed.get("property_type"))
        return cell["median"] if cell else None
    return median_of


def _kho_units_in_scope(copies, pinned, prefer_main, cells=None):
    from db import public_stock, unit_pick
    by_id = {}
    for broker_id, listing in copies:
        by_id.setdefault(listing["id"], (broker_id, listing))
    if not by_id:
        return []
    banned = unit_pick.banned_brokers([broker_id for broker_id, _ in by_id.values()])
    from db import group_status        # REMINDGATE2 door 2: outside the test group = not shown, like banned
    banned = set(banned) | group_status.renter_excluded()
    groups = [set(group) for group in unit_pick.same_unit_groups(list(by_id))]
    try:
        index = public_stock.stock_index()[1]
    except Exception:
        index = {}
    merged = []
    for group in groups:
        cards = {index[i] for i in group if i in index}
        for other in [m for m in merged if m["cards"] & cards] if cards else []:
            merged.remove(other)
            group |= other["ids"]
            cards |= other["cards"]
        merged.append({"ids": group, "cards": cards})
    units = []
    for item in merged:
        members = [by_id[i] for i in item["ids"] if i in by_id and by_id[i][0] not in banned]
        if not members:
            continue
        if not prefer_main:
            suspect = ()
            if len(members) > 1:     # Q3: suspect against the TrueNest market (54/68) or the area price (S6)
                suspect = set(unit_pick.price_info(members)["suspect_prices"])
                suspect |= set(unit_pick.suspect_against(members, _area_median(cells or [])))
            rep = unit_pick.offer_order(members, pinned, suspect)[0]
            units.append({"copies": members, "rep": rep, "others": unit_pick.other_copies(rep, members)})
            continue
        rep = unit_pick.copy_order(members, pinned)[0]
        ticked = [m[1]["id"] in pinned for m in members]
        if all(ticked) or not any(ticked):   # a card asked whole, or never pinned: its main copy (decision 54)
            main = [m for m in members if m[1]["id"] in item["cards"]]
            rep = main[0] if main else rep
        units.append({"copies": members, "rep": rep})
    return units


def _mark_units(request_id, brokers, fields=None):
    """OFFERDEDUP: one real home proposed by several brokers is one unit (db.unit_pick.lowest_price_units, the rule of
    the stock page). Every home gets hidden_copy (not the shown copy), rep (the (broker, home) shown for its unit, or
    None when only locked brokers hold it), unit_skipped (any copy of the unit was skipped, D3), unit_pairs (every
    (listing id, broker id) of the unit) and unit_joined_at (the earliest copy to reach the page, D2)."""
    from db import unit_pick
    with closing(connect()) as conn:
        pinned = {item[0] for item in conn.execute(
            "SELECT listing_id FROM renter_shortlist WHERE request_id=?", (request_id,))}
    skips = _skip_rows(request_id)
    where = {}
    for broker in brokers:
        for home in broker["homes"]:
            where[home["listing"]["id"]] = (broker, home)
    from geo import market_cells
    cells = market_cells.area_cells(fields or {}) if len(where) > 1 else []     # same read as _add_price_positions
    units = _kho_units([(broker["id"], home["listing"]) for broker, home in where.values()], pinned,
                       prefer_main=False, cells=cells)
    for _broker, home in where.values():
        home.update(hidden_copy=True, rep=None, unit_skipped=False, unit_pairs=set(), unit_others=[],
                    unit_joined_at=float(home.get("joined_at") or home.get("proposal_created_at") or 0))
        home["public"]["copies"] = []
    for unit in units:
        members = [where[listing["id"]] for _, listing in unit["copies"]]
        rep_broker, rep_home = where[unit["rep"][1]["id"]]
        pairs = {(str(home["listing"]["id"]), int(broker["id"])) for broker, home in members}
        skipped = bool(pairs & skips)
        joined = min(float(home.get("joined_at") or home.get("proposal_created_at") or 0) for _, home in members)
        for _broker, home in members:
            home.update(hidden_copy=home is not rep_home, rep=(rep_broker, rep_home), unit_skipped=skipped,
                        unit_pairs=pairs, unit_joined_at=joined)
        # OFFERBAL 2.2.2: the shown copy lists the other agents' live copies (key, agent, price), lowest first.
        rep_home["unit_others"] = [where[listing["id"]] for _, listing in unit.get("others") or ()]
        rep_home["public"]["copies"] = [_public_copy(broker, home) for broker, home in rep_home["unit_others"]]


def _public_copy(broker, home):
    public = home["public"]
    return {"key": public["key"], "broker_key": broker["key"], "broker_name": broker["name"],
            "price_vnd": public["price_vnd"], "price_text": public["price_text"]}


def _add_price_positions(row, brokers, lang):
    """S6 (KHO 05/11): every home gets its position against the typical price of its area cell."""
    from geo import market_cells
    cells = market_cells.area_cells(row.get("parsed_fields") or {})
    for broker in brokers:
        for home in broker["homes"]:
            parsed = home["listing"]["parsed"]
            home["public"]["price_position"] = market_cells.home_position(
                cells, home["public"]["price_vnd"], parsed.get("district"), parsed.get("bedrooms"), lang,
                parsed.get("property_type"))


def _home_order(home):
    public = home["public"]
    return (1 if home["gone"] else 0,
            1 if public.get("near") else 0,
            1 if public.get("over_budget") or public.get("bedrooms_miss") else 0,   # RENTNOTIFY4: below, not removed
            1 if public["fit"] is None else 0,
            -(public["fit"] or 0),
            public["price_vnd"] if public["price_vnd"] is not None else float("inf"),
            home["proposal_index"], home["listing_index"])


def _area_key(value):
    """Use the market-cell district key so filters and market comparisons agree."""
    from geo import market_cells
    key = market_cells._district_key(value)
    return key.replace(" ", "") if key else None


def filter_homes(homes, area=None, price_max=None):
    """Apply the authoritative Offers filters; the maximum price is inclusive."""
    return [home for home in homes
            if (not area or home.get("area_key") == area)
            and (price_max is None or (home.get("price_vnd") is not None
                                       and home["price_vnd"] <= price_max))]


def _skip_rows(request_id):
    with closing(connect()) as conn:
        return {(str(row["listing_id"]), int(row["broker_id"])) for row in conn.execute(
            "SELECT listing_id,broker_id FROM renter_offer_skips WHERE request_id=?", (request_id,))}


def offer_stats(row, now, after=None):
    """Live, unskipped and new counts used by the renter hub without marking the page seen.

    ``after`` (OFFERNEW2, bot only): homes joined before it are not new; the default keeps the web result."""
    brokers, _lang = _broker_rows(row, now)
    return _stats_of(row, brokers, after)


def hub_offers(row, now, photo_token=None):
    """HUBPERF 15/11: what the renter hub needs from the offers, from ONE _broker_rows build.

    Returns (offer_stats(row, now), live homes of offers_page(row, now, photo_token) in page order, each the public
    home dict without the page-only fields). Same rules as those two: visible = broker not banned, shown copy only
    (hidden_copy), live = not gone and not skipped (unit_skipped); _home_order is unique per home, so the order does not
    depend on the broker sort of offers_page."""
    brokers, _lang = _broker_rows(row, now, photo_token)
    stats = _stats_of(row, brokers)
    homes = sorted([home for broker in brokers if not broker["banned"]
                    for home in broker["homes"] if not home["hidden_copy"]], key=_home_order)
    return stats, [home["public"] for home in homes if not home["gone"] and not home["unit_skipped"]]


def _stats_of(row, brokers, after=None):
    with closing(connect()) as conn:
        seen = conn.execute("SELECT seen_at FROM renter_page_seen WHERE request_id=? AND page='offers'",
                            (row["id"],)).fetchone()
    seen_at = float(seen[0]) if seen else None
    live = [(home, broker["id"]) for broker in brokers if not broker["banned"]
            for home in broker["homes"] if not home["gone"] and not home["hidden_copy"]
            and not home["unit_skipped"]]
    new = [broker_id for home, broker_id in live
           if (seen_at is None or home["unit_joined_at"] >= seen_at)
           and (after is None or home["unit_joined_at"] >= after)]
    # RENTERMSG2 (02/12): the agents behind exactly the homes counted in "new", from the same list, so they never drift.
    return {"count": len(live), "new": len(new), "new_brokers": len(set(new))}


def _read_only(row, now, lang):
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    reason = ("closed" if row.get("status") == "closed"
              else "expired" if row.get("status") == "expired" or row.get("expires_at", stamp + 1) <= stamp
              else None)
    text = renter_text.get("offer_locked_" + reason, lang) if reason else ""
    days = max(0, int(max(0, row.get("expires_at", stamp) - stamp + 86399) // 86400))
    return reason, text, days


def _page_texts(lang, with_cheaper):
    omitted = {"offer_locked_closed", "offer_locked_expired"}
    if not with_cheaper:
        omitted.update(("offer_row_negotiate", "offer_cheaper", "offer_cheaper_short"))
    offer_controls = tuple(kind for kind in renter_text.HUB_KINDS if kind.startswith("offer_"))
    kinds = renter_text.OFFER_KINDS + offer_controls + ("btn_schedule_n", "offer_viewing_pending",
                                                        "offer_viewing_booked", "offer_viewing_declined", "offer_viewing_past")
    return {kind: renter_text.get(kind, lang, n="{n}", x="{x}", gap="{gap}", date="{date}", at="{at}",
                                  beds="{beds}", baths="{baths}", name="{name}", price="{price}", total="{total}", more="{more}")
            for kind in kinds if kind not in omitted}


def _best(homes, field, reverse=False):
    values = [(home["key"], home.get(field)) for home in homes if home.get(field) is not None]
    if len(values) < 2 or len({value for _, value in values}) < 2:
        return []
    best = (max if reverse else min)(value for _, value in values)
    return [key for key, value in values if value == best]


def _sponsored_homes(row, now, photo_token=None):
    """SPONSOR2: the renter's sponsored homes (held or spent), public dicts in hold order. Empty when the switch is
    off or the renter has not ticked the box. Never part of _broker_rows: they do not count toward the natural list."""
    from db import sponsor_offers
    holds = sponsor_offers.visible_holds(row)
    if not holds:
        return []
    fields = row.get("parsed_fields") or {}
    lang, today = _language(row), _today(now)
    out = []
    for hold in holds:
        listing = get_listing(hold["listing_id"])
        broker = renter.offer_broker(hold["broker_id"])
        if not listing or not broker or broker["banned"] or listing.get("status") not in LIVE_STATUSES:
            continue
        parsed = schema.normalize_parsed(listing.get("parsed") or {})
        if parsed.get("price_vnd") is None:
            continue
        listing = dict(listing, parsed=parsed)
        broker_key = _opaque_code(row["id"], "broker", hold["broker_id"])
        public = _public_home(listing, fields, row["id"], broker_key, lang, today, False,
                              row.get("renter_telegram_id"), photo_token, now)
        name = public_broker_name(broker["display_name"] or broker["name"] or "", lang)
        public.update({
            "sponsored": True, "broker_name": name, "area_key": _area_key(parsed.get("district")),
            "skipped": False, "selectable": True, "schedule_allowed": True, "in_shortlist": False,
            "viewing_state": None, "viewing_at": None, "near": None,
            "sponsored_label": renter_text.get("sponsored_label", lang)})
        out.append({"hold": hold, "listing": listing, "broker_id": hold["broker_id"], "public": public})
    return out


def _sponsored_brokers(row, now, photo_token=None):
    """The sponsored homes shaped like broker blocks, for the detail screen only (never for the list or the counts)."""
    return [{"id": item["broker_id"], "name": item["public"]["broker_name"], "banned": False,
             "homes": [{"public": item["public"], "listing": item["listing"], "gone": False, "hidden_copy": False,
                        "hold": item["hold"]}]}
            for item in _sponsored_homes(row, now, photo_token)]


def sponsored_block(row, now, photo_token=None):
    homes = _sponsored_homes(row, now, photo_token)
    if not homes:
        return None
    lang = _language(row)
    return {"title": renter_text.get("sponsored_title", lang), "label": renter_text.get("sponsored_label", lang),
            "homes": [home["public"] for home in homes]}


def offers_page(row, now, photo_token=None, area=None, price_max=None):
    brokers, lang = _broker_rows(row, now, photo_token)
    from db import near_match
    match_ids = row.get("match_request_ids") or []
    request = match.get_match_request(match_ids[0]) if match_ids else None
    criteria = match.request_criteria(request) if request else None
    for broker in brokers:
        for home in broker["homes"]:
            dev = near_match.deviation(home["listing"], criteria) if criteria else None
            label = None
            if dev and dev["axis"] == "price":
                amount = renter_text.money(dev["over_vnd"] / 1_000_000, lang, short=True)
                label = renter_text.get("near_label_price", lang, amount=amount, pct=dev["pct"])
            elif dev and dev["axis"] == "area":
                label = renter_text.get("near_label_area", lang,
                                        district=dev["district"], wanted=dev["wanted"])
            home["public"]["near"] = ({"axis": dev["axis"], "label": label}
                                        if dev else None)
    _add_price_positions(row, brokers, lang)
    with closing(connect()) as conn:
        shortlisted = {item[0] for item in conn.execute(
            "SELECT listing_id FROM renter_shortlist WHERE request_id=?", (row["id"],))}
    reason, reason_text, days = _read_only(row, now, lang)
    for broker in brokers:
        # OFFERDEDUP: only the shown copy of each real home is listed; a broker left with none keeps a block only
        # when the renter already has a viewing or a contact intent with them (that state is not lost).
        broker["homes"] = [home for home in broker["homes"] if not home["hidden_copy"]]
        broker["live"] = [home for home in broker["homes"] if not home["gone"]]
    brokers = [broker for broker in brokers if broker["homes"] or broker.get("intent")]
    for broker in brokers:
        broker["homes"].sort(key=_home_order)
    brokers.sort(key=lambda broker: (
        1 if not broker["live"] else 0,
        -max((home["public"]["fit"] for home in broker["live"] if home["public"]["fit"] is not None), default=-1),
        min((home["public"]["price_vnd"] for home in broker["live"] if home["public"]["price_vnd"] is not None), default=float("inf")),
        broker["created_at"],
    ))
    visible = [broker for broker in brokers if not broker["banned"]]
    all_homes = sorted([home for broker in visible for home in broker["homes"]], key=_home_order)
    homes = [home["public"] for home in all_homes]
    public_brokers = []
    for broker in visible:
        live = broker["live"]
        best_fit = max((home["public"]["fit"] for home in live if home["public"]["fit"] is not None), default=None)
        from_price = min((home["public"]["price_vnd"] for home in live if home["public"]["price_vnd"] is not None), default=None)
        contacted = broker["contacted"]
        selectable = bool(live) and reason is None
        price_text = renter_text.money(from_price / 1_000_000, lang, short=True) if from_price is not None else "—"
        public_brokers.append({
            "key": broker["key"], "name": broker["name"], "initial": broker["name"][:1].upper(),
            "color": broker_color(broker["key"]), "home_keys": [home["public"]["key"] for home in broker["homes"]],
            "count": len(live), "from_price_vnd": from_price,
            "meta_text": renter_text.offer_block_meta(len(live), lang, price_text) +
            ((" · " + renter_text.get("offer_fit", lang, x=best_fit)) if best_fit is not None else ""),
            "best_fit": best_fit, "selectable": selectable, "contacted": contacted,
        })
        intent = broker.get("intent") or {}
        state = intent.get("status")
        for home in broker["homes"]:
            parsed = home["listing"]["parsed"]
            home["public"]["broker_name"] = broker["name"]
            home["public"]["area_key"] = _area_key(parsed.get("district"))
            home["public"]["skipped"] = home["unit_skipped"]
            home["public"]["selectable"] = not home["public"]["gone"] and reason is None
            home["public"]["schedule_allowed"] = state != "booked"
            home["public"]["in_shortlist"] = home["listing"]["id"] in shortlisted and not home["public"]["gone"]
            home["public"]["viewing_state"] = (state if home["public"]["in_shortlist"]
                                                and state in ("pending", "booked", "declined") else None)
            home["public"]["viewing_at"] = intent.get("slot_at") if state == "booked" else None
            # RWFIX 11: a booked time that has already passed is no longer "booked for {at}"
            slot_at = intent.get("slot_at")
            if (home["public"]["viewing_state"] == "booked" and slot_at is not None
                    and (now.timestamp() if hasattr(now, "timestamp") else float(now)) >= float(slot_at)):
                home["public"]["viewing_state"] = "past"
                home["public"]["viewing_at"] = None
    live_homes = [home for home in homes if not home["gone"]]
    area_counts = {}
    for home in live_homes:
        key = home.get("area_key")
        if key:
            area_counts.setdefault(key, {"key": key, "label": home["area_label"].split(" · ")[-1], "count": 0})
            area_counts[key]["count"] += 1
    if area and area not in area_counts:
        raise ValueError("bad_area")
    shown_homes = filter_homes(homes, area, price_max)
    shown_count = sum(1 for home in shown_homes if not home["gone"] and not home["skipped"])
    with_cheaper = any(home["cheaper_by_vnd"] is not None for home in homes)
    from db import lead_more, lead_priority
    request_more_result = lead_priority.can_request_more(
        row["renter_telegram_id"], row["id"], now)
    can_request_more = request_more_result.get("ok", False)
    can_invite_near = near_match.can_invite(
        row["renter_telegram_id"], row["id"], now,
        request_more_result=request_more_result).get("ok", False)
    return {
        "lang": lang,
        "request": {"id": row["id"], "language": lang, "status": row.get("status"),
                    "read_only": reason is not None, "reason": reason, "reason_text": reason_text,
                    "days_left": days, "can_request_more": bool(can_request_more),
                    "can_invite_near": bool(can_invite_near), **lead_more.page_flags(row["id"])},
        "page_size": OFFER_PAGE_SIZE,
        "summary": {"brokers": len(public_brokers), "homes": len(live_homes),
                    "skipped": sum(1 for home in live_homes if home["skipped"]), "shown": shown_count,
                    "contacted": sum(1 for broker in public_brokers if broker["contacted"])},
        "brokers": public_brokers,
        "homes": shown_homes,
        "filters": {"areas": list(area_counts.values()), "price_max": price_max, "price_chip": price_chip(homes, lang)},
        "best": {"price": _best([home for home in shown_homes if not home["gone"] and not home["skipped"]], "price_vnd"),
                 "fit": _best([home for home in shown_homes if not home["gone"] and not home["skipped"]], "fit", True),
                 "area": _best([home for home in shown_homes if not home["gone"] and not home["skipped"]], "area_m2", True)},
        "texts": _page_texts(lang, with_cheaper),
        "sponsored": sponsored_block(row, now, photo_token),
    }


def _skip_target(row, key, now):
    """(broker_id, listing_id, pairs) of the shown copy of the home the key names; pairs = every copy of its unit."""
    if not isinstance(key, str) or not key:
        return None
    brokers, _lang = _broker_rows(row, now)
    for broker in brokers:
        if broker["banned"]:
            continue
        for home in broker["homes"]:
            if home["public"]["key"] == key and not home["gone"] and not home["hidden_copy"]:
                return broker["id"], str(home["listing"]["id"]), home["unit_pairs"]
    return None


def skip_home(row, key, now):
    """Hide one offered home and untick it atomically; booked homes cannot be hidden."""
    reason, _text, _days = _read_only(row, now, _language(row))
    if reason:
        return {"error": "read_only"}, 409
    target = _skip_target(row, key, now)
    if not target:
        return {"error": "not_found"}, 404
    broker_id, listing_id, _pairs = target
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    with closing(connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        booked = conn.execute(
            "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND broker_id=? AND status='booked'",
            (row["id"], broker_id)).fetchone()
        if booked:
            return {"error": "home_booked"}, 409
        conn.execute("INSERT OR IGNORE INTO renter_offer_skips(request_id,listing_id,broker_id,created_at) "
                     "VALUES (?,?,?,?)", (row["id"], listing_id, broker_id, stamp))
        before = pair_events.shortlist_snapshot(conn, row["id"])
        conn.execute("DELETE FROM renter_shortlist WHERE request_id=? AND listing_id=? AND broker_id=?",
                     (row["id"], listing_id, broker_id))
        pair_events.on_shortlist_changed(conn, row["id"], before, stamp)
        conn.commit()
    return {"ok": True, "skipped": True}, 200


def unskip_home(row, key, now):
    """Show one previously hidden home again without restoring its shortlist tick."""
    reason, _text, _days = _read_only(row, now, _language(row))
    if reason:
        return {"error": "read_only"}, 409
    target = _skip_target(row, key, now)
    if not target:
        return {"error": "not_found"}, 404
    _broker_id, _listing_id, pairs = target
    with closing(connect()) as conn:
        conn.executemany("DELETE FROM renter_offer_skips WHERE request_id=? AND listing_id=? AND broker_id=?",
                         [(row["id"], listing_id, broker_id) for listing_id, broker_id in pairs])
        conn.commit()
    return {"ok": True, "skipped": False}, 200


def home_page(row, key, now, photo_token=None):
    brokers, lang = _broker_rows(row, now, photo_token)
    _add_price_positions(row, brokers, lang)
    brokers = brokers + _sponsored_brokers(row, now, photo_token)       # SPONSOR2: opened by its owner = spent once
    reason, _reason_text, _days = _read_only(row, now, lang)
    with closing(connect()) as conn:
        shortlisted = {item[0] for item in conn.execute(
            "SELECT listing_id FROM renter_shortlist WHERE request_id=?", (row["id"],))}
    for broker in brokers:
        if broker["banned"]:
            continue
        for source in broker["homes"]:
            home = source["public"]
            if home["key"] != key:
                continue
            if source["hidden_copy"]:
                # D6: an old key of a hidden copy opens the shown copy of the same home.
                if not source["rep"] or source["rep"][0]["banned"]:
                    return None
                broker, source = source["rep"]
                home = source["public"]
            listing, parsed = source["listing"], source["listing"]["parsed"]
            detail = dict(home)
            detail.update({
                "photos": _photo_urls(listing, row["id"], row.get("renter_telegram_id"),
                                        photo_token, now),
                "amenities": _amenity_labels(parsed, lang),
                "floor_text": _number(parsed.get("floor_number")),
                "direction_text": _known_label("balcony_direction", parsed.get("balcony_direction"), lang) or "—",
                "baths_text": _number(parsed.get("bathrooms")),
                "fee_text": renter_text.money(_numeric(parsed.get("management_fee")) / 1_000_000, lang, short=True)
                if _numeric(parsed.get("management_fee")) is not None else "—",
                "electric_text": _utility_text(parsed.get("electricity_price"), "VND/kWh"),
                "water_text": _utility_text(parsed.get("water_price"), "VND/m³"),
                "contact_note": renter_text.get("offer_contact_hidden", lang),
                "broker_name": broker["name"],
                "selectable": not home["gone"] and reason is None,
                "in_shortlist": listing["id"] in shortlisted and not home["gone"],
            })
            from renter import renter_askq
            detail["askq"] = renter_askq.block(row, key, detail, now)
            texts = _page_texts(lang, home["cheaper_by_vnd"] is not None)
            if detail["askq"]:
                texts.update(detail["askq"].get("texts") or {})
            if source.get("hold"):
                from db import sponsor_offers
                sponsor_offers.open_home(source["hold"])
                texts["sponsored_label"] = renter_text.get("sponsored_label", lang)
                return {"home": detail, "texts": texts, "sponsored": True}
            return {"home": detail, "texts": texts}
    return None


def save_shortlist(row, keys, now):
    lang = _language(row)
    reason, reason_text, _ = _read_only(row, now, lang)
    if reason:
        return {"error": "read_only", "why": reason, "text": reason_text}, 409
    if (not isinstance(keys, list) or len(keys) > 50
            or any(not isinstance(key, str) or not key for key in keys)):
        return {"error": "bad_field"}, 400
    keys = list(dict.fromkeys(keys))
    brokers, _ = _broker_rows(row, now)
    homes = {home["public"]["key"]: (broker, home)
             for broker in brokers for home in broker["homes"] if not home["hidden_copy"]}
    # OFFERBAL 2.2.5: choosing an agent = ticking his copy, so the key of another agent's live copy of a shown home
    # (its "copies") is accepted too; ticked, that copy becomes the shown copy (unit_pick.offer_order).
    for broker, home in list(homes.values()):
        for other in home.get("unit_others") or ():
            homes.setdefault(other[1]["public"]["key"], other)
    for sponsor in _sponsored_brokers(row, now):          # SPONSOR2: a sponsored home can be ticked like any other
        for home in sponsor["homes"]:
            homes.setdefault(home["public"]["key"], (sponsor, home))
    if any(key not in homes or homes[key][0]["banned"] for key in keys):
        return {"error": "not_found"}, 404
    if any(homes[key][1]["gone"] for key in keys):
        return {"error": "home_unavailable"}, 409
    units = [frozenset(homes[key][1].get("unit_pairs") or ()) or key for key in keys]
    if len(set(units)) < len(units):           # one home, one agent: two copies of one home in one save
        return {"error": "one_agent_per_home"}, 400
    chosen = [(homes[key][0]["id"], homes[key][1]["listing"]["id"]) for key in keys]
    counts = {}
    for broker_id, _ in chosen:
        counts[broker_id] = counts.get(broker_id, 0) + 1
    if any(count > 5 for count in counts.values()):
        return {"error": "too_many_homes"}, 400
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    with closing(connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        keep = conn.execute(
            "SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND status='booked'",
            (row["id"],)).fetchall()
        booked = {item["broker_id"] for item in keep}
        # KHO-RULE 14: a ticked card is asked of every broker of it; the screen shows one copy, so the others
        # (their ask rows, same card) stay with it. Unticking the card drops them all.
        cards = {item[0] for item in conn.execute(
            "SELECT card FROM renter_ask_prices WHERE request_id=? AND listing_id IN (%s)"
            % ",".join("?" * len(chosen)), [row["id"]] + [lid for _, lid in chosen])} if chosen else set()
        also = []
        if cards:
            also = [(item[0], item[1]) for item in conn.execute(
                "SELECT s.broker_id,s.listing_id FROM renter_shortlist s JOIN renter_ask_prices a"
                " ON a.request_id=s.request_id AND a.broker_id=s.broker_id AND a.listing_id=s.listing_id"
                " WHERE s.request_id=? AND a.card IN (%s)" % ",".join("?" * len(cards)),
                [row["id"]] + sorted(cards))]
        before = pair_events.shortlist_snapshot(conn, row["id"])
        conn.execute("DELETE FROM renter_shortlist WHERE request_id=? AND broker_id NOT IN "
                     "(SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND status='booked')",
                     (row["id"], row["id"]))
        chosen = chosen + [pair for pair in also if pair not in chosen]
        counts = dict(counts)
        for broker_id, _ in also:
            counts[broker_id] = counts.get(broker_id, 0) + 1
        conn.executemany(
            "INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
            [(row["id"], broker_id, listing_id, stamp) for broker_id, listing_id in chosen
            if broker_id not in booked])
        pair_events.on_shortlist_changed(conn, row["id"], before, stamp, "offers")
        chosen_brokers = set(counts)
        pending = conn.execute("SELECT broker_id FROM renter_contact_intents"
                               " WHERE request_id=? AND status='pending'", (row["id"],)).fetchall()
        for item in pending:
            if item["broker_id"] not in chosen_brokers:
                cur = conn.execute("UPDATE renter_contact_intents SET status='cancelled',cancelled_by='renter',updated_at=?"
                                   " WHERE request_id=? AND broker_id=? AND status='pending'",
                                   (stamp, row["id"], item["broker_id"]))
                if cur.rowcount:        # FLOWFIX-A F2: the broker is told the renter changed his mind
                    from db import renter_ended
                    renter_ended.queue_invite_ended(conn, row["id"], item["broker_id"], "withdrawn",
                                                    row["name"] if "name" in row.keys() else "", stamp)
        conn.commit()
    return {"ok": True, "count": len(chosen)}, 200


def save_contact(row, keys, now):
    """Legacy name retained for callers; CB3 stores per-home keys."""
    return save_shortlist(row, keys, now)
