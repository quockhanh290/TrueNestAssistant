"""KHO: the renter's stock page (/v2/kho/<rid>) and "Xin xem" into the CB3 flow (owner decisions 05/11/2026).

Spec: .coord/clientbot/kho-spec.md. Rules, all here so the bot and the web call one place:
- The list uses the SAME matching as the lead flow: for every broker with a live listing,
  db.match.request_matching_listings(..., limit=None) (-> db.matching.responder_candidates), kept at score >= 40, the
  gate of db.match.request_has_matching_listing. No new filter.
- One real home is one row: rule F, db.same_unit.same_unit_groups (two brokers' listings only). The row shows the
  lowest price; a row is "incomplete" only when every listing in it scores under 50 (listing_quality).
- Order: complete rows by price ascending, then incomplete rows by price ascending. No broker field ever leaves here.
- ask(): every broker with a listing in an asked row gets that listing in match_responses (merged, never overwritten;
  marked renter_asked so it does not take a lead-round slot) and in renter_shortlist; no 30 minute window, no cap.
"""
import json
import uuid
from contextlib import closing

from renter import renter_offers
from renter import renter_text
from db import listing_rules, match, renter, unit_pick
from db.core import connect

GATE_SCORE = 40
QUALITY_MIN = 50
MAX_KEYS = 50


def _match_request(row):
    ids = row.get("match_request_ids") or []
    return match.get_match_request(ids[0]) if ids else None


def _candidate_brokers():
    """Brokers with a live listing (the SQL of db/lead_priority.py _has_remaining_broker, without the per-request
    exclusions: a broker who already proposed keeps their homes in the stock)."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT DISTINCT l.broker_id FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id"
            " WHERE l.status='submitted' AND b.user_id>0 ORDER BY l.broker_id").fetchall()
    return [row[0] for row in rows]


def matching_listings(row):
    """[(broker_id, listing dict)] that match the request at the lead-flow gate score, across every broker."""
    request = _match_request(row)
    if not request:
        return []
    out = []
    for broker_id in _candidate_brokers():
        if match._broker_refusal(broker_id):
            continue
        result = match.request_matching_listings(request, responder_broker_id=broker_id, limit=None)
        for item in result.get("items") or ():
            listing = item.get("listing") or {}
            if float(item.get("score", 0)) >= GATE_SCORE and listing.get("id"):
                out.append((broker_id, listing))
    return out


def _price(listing):
    value = (listing.get("parsed") or {}).get("price_vnd")
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def stock_units(row):
    """The rows of the stock: [{"listings": [(broker_id, listing)], "rep": listing, "price_vnd", "incomplete"}],
    already in page order."""
    found = [(broker_id, listing) for broker_id, listing in matching_listings(row) if _price(listing) is not None]
    seen = {listing["id"] for _, listing in found}
    for broker_id, listing in pinned_listings(row):   # KHO K3b: homes the renter opened from the public /kho page
        if listing["id"] not in seen:
            found.append((broker_id, listing))
    units = []
    for item in unit_pick.lowest_price_units(found):
        members, rep = item["copies"], item["rep"][1]
        incomplete = all(listing_rules.listing_quality(listing) < QUALITY_MIN for _, listing in members)
        units.append({"listings": members, "rep": rep, "price_vnd": _price(rep), "incomplete": incomplete})
    units.sort(key=lambda unit: (1 if unit["incomplete"] else 0, unit["price_vnd"], str(unit["rep"]["id"])))
    return units


STOCK_TARGET = "stock:"
PIN_TARGET = "kho:"   # renter_offer_codes(kind='home', target='kho:<listing id>'): a home pinned to a request


def pin_home(request_id, listing_id):
    """Pin one live public home to a request (idempotent: one code row per request and home)."""
    return renter.offer_code(request_id, "home", PIN_TARGET + str(listing_id))


def pinned_listings(row):
    """[(broker_id, listing)] pinned to this request that are still live and public (a gone home just drops out)."""
    from db import get_listing, public_stock
    with closing(connect()) as conn:
        targets = [item[0] for item in conn.execute(
            "SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND target LIKE 'kho:%'"
            " ORDER BY rowid", (row["id"],))]
    out = []
    for target in targets:
        listing = get_listing(target[len(PIN_TARGET):])
        if (listing and listing.get("status") == "submitted" and public_stock.eligible(listing)
                and _price(listing) is not None):
            out.append((listing["broker_id"], listing))
    return out


def _known_codes(row):
    """Every stock code already given on this request, read once (a page of 400 rows made 400 connections)."""
    with closing(connect()) as conn:
        rows = conn.execute("SELECT target, code FROM renter_offer_codes WHERE request_id=? AND kind='home'"
                            " AND target LIKE 'stock:%'", (row["id"],)).fetchall()
    return {item["target"]: item["code"] for item in rows}


def _key(row, unit, known=None):
    target = STOCK_TARGET + str(unit["rep"]["id"])
    if known and target in known:
        return known[target]
    # renter_offer_codes.kind has CHECK(kind IN ('broker','home')) since CB2; a stock row is a home code with a
    # "stock:" target, so the table needs no rebuild and never collides with the offers page codes.
    return renter.offer_code(row["id"], "home", target)


def _summary(row, lang):
    fields = row.get("parsed_fields") or {}
    parts = []
    areas = [item.get("district") or item.get("name") for item in fields.get("areas") or [] if isinstance(item, dict)]
    areas = [str(item) for item in areas if item] or ([str(fields["district"])] if fields.get("district") else [])
    if areas:
        parts.append(", ".join(areas) if lang == "vi" else ", ".join(_plain(item) for item in areas))
    beds = fields.get("accepted_bedrooms") or ([fields["bedrooms"]] if fields.get("bedrooms") is not None else [])
    labels = []
    for value in beds:
        if value in (0, "studio") or fields.get("property_type") == "studio":
            labels.append(renter_text.get("market_studio", lang))
        else:
            labels.append(renter_text.get("market_beds", lang, n=value))
    if labels:
        parts.append(", ".join(dict.fromkeys(labels)))
    budget = fields.get("max_price") or fields.get("budget_max")
    if isinstance(budget, (int, float)) and budget > 0:
        parts.append("≤ " + renter_text.money(budget / 1_000_000, lang, short=True))
    return " · ".join(parts)


def _plain(value):
    from geo.market_cells import _plain as plain
    return " ".join(plain(value).title().split())


def stock_page(row, now, photo_token=None):
    """GET /api/renter/stock/<rid> body for the owner of the request."""
    lang = renter_offers._language(row)
    reason, reason_text, _ = renter_offers._read_only(row, now, lang)
    items = []
    from geo import market_cells
    cells = market_cells.area_cells(row.get("parsed_fields") or {})
    known = _known_codes(row)
    for unit in stock_units(row):
        listing = unit["rep"]
        parsed = renter_offers.schema.normalize_parsed(listing.get("parsed") or {})
        key = _key(row, unit, known)   # written before the photo url: the photo route checks this stock code
        urls = renter_offers._photo_urls(dict(listing, parsed=parsed), row["id"], row.get("renter_telegram_id"),
                                         photo_token, now)
        price_text = renter_text.money(unit["price_vnd"] / 1_000_000, lang, short=True)
        meta = [value for value in (
            renter_text.get("market_studio", lang) if parsed.get("property_type") == "studio" or parsed.get("bedrooms") == 0
            else (renter_text.get("market_beds", lang, n=renter_offers._number(parsed["bedrooms"]))
                  if parsed.get("bedrooms") is not None else None),
            f"{renter_offers._number(parsed['area_m2'])} m²" if parsed.get("area_m2") is not None else None,
            parsed.get("district") if lang == "vi" else (_plain(parsed["district"]) if parsed.get("district") else None),
        ) if value]
        items.append({
            "key": key,
            "title": renter_offers.safe_title(parsed, lang),
            "meta": " · ".join(meta),
            "price_vnd": unit["price_vnd"],
            "price_text": price_text,
            "from_text": renter_text.get("kho_from_price", lang, price=price_text),
            "thumb": (renter_offers.photos.thumb_url(urls[0]) or urls[0]) if urls else None,
            "incomplete": unit["incomplete"],
            "price_position": market_cells.home_position(
                cells, unit["price_vnd"], parsed.get("district"), parsed.get("bedrooms"), lang,
                parsed.get("property_type")),
        })
    return {
        "lang": lang,
        "texts": dict(renter_text.kho_texts(lang), title=renter_text.get("kho_title", lang)),
        "read_only": reason,
        "read_only_text": reason_text or None,
        "request": {"id": row["id"], "summary": _summary(row, lang)},
        "items": items,
    }


def _merge_response(conn, match_request_id, broker_id, listing_ids, now):
    """Add listing_ids to this broker's proposal on the match request; returns True when anything changed."""
    found = conn.execute("SELECT id, listing_ids, listing_added_at, created_at FROM match_responses WHERE request_id=? AND responder_broker_id=?",
                         (match_request_id, broker_id)).fetchone()
    if found is None:
        return None
    try:
        current = json.loads(found["listing_ids"] or "[]")
    except (TypeError, ValueError):
        current = []
    current = current if isinstance(current, list) else []
    merged = current + [listing_id for listing_id in listing_ids if listing_id not in current]
    if merged == current:
        return False
    added = match.stamp_added(current, found["listing_added_at"], merged, found["created_at"], now)
    conn.execute("UPDATE match_responses SET listing_ids=?, updated_at=?, listing_added_at=? WHERE id=?",
                 (json.dumps(merged), now, added, found["id"]))
    return True


def ask(row, keys, now):
    """POST /api/renter/stock/<rid>/ask: (body, status). Idempotent."""
    lang = renter_offers._language(row)
    reason, reason_text, _ = renter_offers._read_only(row, now, lang)
    if reason:
        return {"error": "read_only", "why": reason, "text": reason_text}, 409
    if (not isinstance(keys, list) or not keys or len(keys) > MAX_KEYS
            or any(not isinstance(key, str) or not key for key in keys)):
        return {"error": "bad_field"}, 400
    keys = list(dict.fromkeys(keys))
    request = _match_request(row)
    if not request:
        return {"error": "not_found"}, 404
    known = _known_codes(row)
    units = {_key(row, unit, known): unit for unit in stock_units(row)}
    if any(key not in units for key in keys):
        return {"error": "not_found"}, 404
    per_broker = {}
    for key in keys:
        for broker_id, listing in units[key]["listings"]:
            per_broker.setdefault(broker_id, [])
            if listing["id"] not in per_broker[broker_id]:
                per_broker[broker_id].append(listing["id"])
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    with closing(connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for broker_id, listing_ids in per_broker.items():
            if _merge_response(conn, request["id"], broker_id, listing_ids, stamp) is None:
                # A new proposal row made by the renter's own ask: renter_asked=1 keeps it out of the lead-round
                # slot count (owner 05/11: no 5 broker cap, no 30 minute window).
                conn.execute(
                    "INSERT INTO match_responses (id, request_id, responder_broker_id, listing_id, listing_ids,"
                    " match_scores, messages, created_at, updated_at, renter_asked)"
                    " VALUES (?, ?, ?, ?, ?, '{}', '[]', ?, ?, 1)",
                    ("mresp:" + uuid.uuid4().hex[:12], request["id"], broker_id, listing_ids[0],
                     json.dumps(listing_ids), stamp, stamp))
        booked = {item[0] for item in conn.execute(
            "SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND status='booked'", (row["id"],))}
        conn.executemany(
            "INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
            [(row["id"], broker_id, listing_id, stamp) for broker_id, listing_ids in per_broker.items()
             if broker_id not in booked for listing_id in listing_ids])
        conn.commit()
    return {"ok": True, "count": len(keys), "next": "/offers/" + row["id"]}, 200


def has_stock(row):
    """Whether the stock has at least one home for this request (the two-hour message picks its variant on it)."""
    return bool(matching_listings(row))


def no_offer_message(row, lang):
    """The two-hour "no proposal yet" message: (text, button kind, page path). One message, never a new kind.
    With matching homes: the stock sentence, the area price line when a cell has enough data, the stock button.
    Without: the old message and the edit button (owner 05/11)."""
    if not has_stock(row):
        return renter_text.get("notice_no_offer", lang), "btn_edit_request", "/request/" + row["id"]
    from geo import market_cells
    lines = [renter_text.get("notice_no_offer_stock", lang)]
    line = market_cells.area_price_line(row.get("parsed_fields"), lang, kind="market_line_noffers")
    if line:
        lines.append(line)
    lines.append(renter_text.get("notice_no_offer_stock_ask", lang))
    return "\n".join(lines), "btn_kho", "/kho/" + row["id"]
