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
from db import match, pair_events, renter, unit_pick
from db.core import connect

GATE_SCORE = 40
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


def kho_cards(path=None):
    """([(entry, [(broker_id, listing)])], index): the cards of /kho (db.public_stock, ONE gate: rule K) with the
    live copies that make each one. A banned broker's copy is not a member. The members never leave the server."""
    from db import public_stock
    entries, index = public_stock.stock_index(path)
    by_id = {entry["id"]: entry for entry in entries}
    with closing(connect(path)) as conn:
        copies = public_stock.kho_copies(conn, path)
    banned = unit_pick.banned_brokers([broker_id for broker_id, _ in copies], path)
    from db import group_status        # REMINDGATE2 door 2: a broker outside the test group is not a member either
    banned = set(banned) | group_status.renter_excluded(path)
    groups = {}
    for broker_id, listing in copies:
        card = index.get(listing["id"])
        if card in by_id and broker_id not in banned:
            groups.setdefault(card, []).append((broker_id, listing))
    return [(by_id[card], members) for card, members in groups.items()], index


def _gate(members, entry, criteria):
    """Whether the card is in this request's stock: the lead-flow gate (score >= 40), with the card's MAIN price in
    place of each copy's own (decision 54, rule 7)."""
    from db import matching
    listings = []
    for broker_id, listing in members:
        if match._broker_refusal(broker_id):
            continue
        parsed = dict(listing.get("parsed") or {}, price_vnd=entry["price_vnd"])
        listings.append(dict(listing, parsed=parsed))
    if not listings:
        return False
    result = matching._rank(listings, criteria, None, False, (), None)
    return any(float(item.get("score", 0)) >= GATE_SCORE for item in result.get("items") or ())


def stock_units(row, pins=True):
    """The cards of the stock for this request, in page order (price, then id):
    [{"entry", "members": [(broker_id, listing)], "rep": listing, "price_vnd"}]."""
    request = _match_request(row)
    from db import matching
    criteria = match.request_criteria(request) if request else None   # no match request: only the pinned homes show
    cards, index = kho_cards()
    pinned = set()
    if pins:
        for _broker, listing in pinned_listings(row, index):
            pinned.add(index.get(listing["id"]))
    units = []
    matchable = bool(criteria) and matching.client_is_matchable(criteria)
    for entry, members in cards:
        if not ((matchable and _gate(members, entry, criteria)) or entry["id"] in pinned):
            continue
        members = [pair for pair in members if not match._broker_refusal(pair[0])]
        if not members:
            continue
        rep = next((listing for _, listing in members if listing["id"] == entry["id"]), members[0][1])
        units.append({"entry": entry, "members": members, "rep": rep, "price_vnd": entry["price_vnd"]})
    units.sort(key=lambda unit: (unit["price_vnd"], str(unit["entry"]["id"])))
    return units


STOCK_TARGET = "stock:"
PIN_TARGET = "kho:"   # renter_offer_codes(kind='home', target='kho:<listing id>'): a home pinned to a request


def pin_home(request_id, listing_id):
    """Pin one live public home to a request (idempotent: one code row per request and home)."""
    code = renter.offer_code(request_id, "home", PIN_TARGET + str(listing_id))
    try:   # the pin is the home, not one copy: every live copy of the card is pinned, so it follows a rented one
        cards, index = kho_cards()
        for entry, members in cards:
            if entry["id"] == index.get(listing_id):
                for _broker, listing in members:
                    renter.offer_code(request_id, "home", PIN_TARGET + str(listing["id"]))
    except Exception:
        pass
    return code


def pinned_listings(row, index=None):
    """[(broker_id, listing)] pinned to this request that are still on the kho (a gone home just drops out)."""
    from db import get_listing
    with closing(connect()) as conn:
        targets = [item[0] for item in conn.execute(
            "SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND target LIKE 'kho:%'"
            " ORDER BY rowid", (row["id"],))]
    out = []
    for target in targets:
        listing = get_listing(target[len(PIN_TARGET):])
        if listing and listing.get("status") == "submitted" and (index is None or listing["id"] in index):
            out.append((listing["broker_id"], listing))
    return out


def _known_codes(row):
    """Every stock code already given on this request, read once (a page of 400 rows made 400 connections)."""
    with closing(connect()) as conn:
        rows = conn.execute("SELECT target, code FROM renter_offer_codes WHERE request_id=? AND kind='home'"
                            " AND target LIKE 'stock:%'", (row["id"],)).fetchall()
    return {item["target"]: item["code"] for item in rows}


def _key(row, unit, known=None):
    target = STOCK_TARGET + str(unit["entry"]["id"])
    if known and target in known:
        return known[target]
    # renter_offer_codes.kind has CHECK(kind IN ('broker','home')) since CB2; a stock row is a home code with a
    # "stock:" target, so the table needs no rebuild and never collides with the offers page codes.
    return renter.offer_code(row["id"], "home", target)


def _summary_parts(row, lang):
    """The request fields as display words, each "" when the renter has not given it (shared by _summary and need_line)."""
    fields = row.get("parsed_fields") or {}
    areas = [item.get("district") or item.get("name") for item in fields.get("areas") or [] if isinstance(item, dict)]
    areas = [str(item) for item in areas if item] or ([str(fields["district"])] if fields.get("district") else [])
    area = (", ".join(areas) if lang == "vi" else ", ".join(_plain(item) for item in areas)) if areas else ""
    beds = fields.get("accepted_bedrooms") or ([fields["bedrooms"]] if fields.get("bedrooms") is not None else [])
    labels = []
    for value in beds:
        if value in (0, "studio") or fields.get("property_type") == "studio":
            labels.append(renter_text.get("market_studio", lang))
        else:
            labels.append(renter_text.get("market_beds", lang, n=value))
    budget = fields.get("max_price") or fields.get("budget_max")
    budget = budget if isinstance(budget, (int, float)) and budget > 0 else None
    move_in = ""
    try:
        import datetime as dt
        if fields.get("move_in"):
            move_in = renter_text.day_text(dt.date.fromisoformat(str(fields["move_in"])[:10]), lang)
    except ValueError:
        move_in = ""
    return {"area": area, "beds": ", ".join(dict.fromkeys(labels)), "budget_vnd": budget, "move_in": move_in}


def _summary(row, lang):
    parts = _summary_parts(row, lang)
    out = [part for part in (parts["area"], parts["beds"]) if part]
    if parts["budget_vnd"]:
        out.append("≤ " + renter_text.money(parts["budget_vnd"] / 1_000_000, lang, short=True))
    return " · ".join(out)


def need_line(row, lang, move_in=True):
    """RENTERMSG2 (Khanh 02/12): "2PN · Sơn Trà · tối đa 15 triệu · vào ở 13/11" for the bot's saved and offers messages.

    Same field words as the mini app summary (_summary_parts); a field the renter has not given is left out."""
    parts = _summary_parts(row, lang)
    out = [part for part in (parts["beds"], parts["area"]) if part]
    if parts["budget_vnd"]:
        out.append(renter_text.get("need_max", lang, price=renter_text.money(parts["budget_vnd"] / 1_000_000, lang)))
    if move_in and parts["move_in"]:
        out.append(renter_text.get("need_move_in", lang, date=parts["move_in"]))
    return " · ".join(out)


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
    for unit in visible_units(row):      # KHOINVITE: empty page until the bot has suggested the stock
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
            f"{renter_offers._number(parsed['area_m2'] if parsed.get('area_m2') is not None else unit['entry'].get('area_m2'))} m²"
            if (parsed.get("area_m2") is not None or unit["entry"].get("area_m2") is not None) else None,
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
            "id": unit["entry"]["id"],
            "other_prices": unit["entry"].get("other_prices", []),
            "suspect_prices": unit["entry"].get("suspect_prices", []),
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


def _unit_by_key(row, keys, units, index):
    """{key: unit}: the keys of the cards of now, and an old key (the card's old representative) that follows its home."""
    known = _known_codes(row)
    by_key = {_key(row, unit, known): unit for unit in units}
    by_entry = {unit["entry"]["id"]: unit for unit in units}
    for key in keys:
        if key in by_key:
            continue
        target = next((t for t, code in known.items() if code == key), None)
        old = target[len(STOCK_TARGET):] if target else None
        unit = by_entry.get(index.get(old)) if old else None
        if unit is not None:
            by_key[key] = unit
    return by_key


def _changed(unit, key, old, lang):
    home = renter_offers.safe_title(renter_offers.schema.normalize_parsed(unit["rep"].get("parsed") or {}), lang)
    question = renter_text.price_changed_text(lang, home, old, unit["price_vnd"])
    return {"key": key, "question": question, "yes": renter_text.price_changed_button("yes", lang),
            "no": renter_text.price_changed_button("no", lang), "price_vnd": unit["price_vnd"],
            "old_price_vnd": old}


def ask(row, keys, now, seen_prices=None, from_bot=False):
    """POST /api/renter/stock/<rid>/ask: (body, status). Idempotent. seen_prices {key: price}: a card whose main price
    is no longer the one the renter saw is not sent; it comes back in price_changed (decisions 26, 40).
    RENTERFIX 12/12: from_bot=True is «Vẫn xem» pressed in the bot; a price that changed again is asked by editing that
    bot message (feat_renter), so no second bot message is queued."""
    lang = renter_offers._language(row)
    reason, reason_text, _ = renter_offers._read_only(row, now, lang)
    if reason:
        return {"error": "read_only", "why": reason, "text": reason_text}, 409
    if (not isinstance(keys, list) or not keys or len(keys) > MAX_KEYS
            or any(not isinstance(key, str) or not key for key in keys)):
        return {"error": "bad_field"}, 400
    if seen_prices is not None and not isinstance(seen_prices, dict):
        return {"error": "bad_field"}, 400
    keys = list(dict.fromkeys(keys))
    request = _match_request(row)
    if not request:
        return {"error": "not_found"}, 404
    units_list = stock_units(row)
    _cards, index = kho_cards()
    units = _unit_by_key(row, keys, units_list, index)
    if any(key not in units for key in keys):
        return {"error": "not_found"}, 404
    changed, sent = [], []
    for key in keys:
        seen = (seen_prices or {}).get(key)
        if seen_prices is not None and key in seen_prices:
            try:
                seen = int(seen)
            except (TypeError, ValueError):
                return {"error": "bad_field"}, 400
            if seen != units[key]["price_vnd"]:
                changed.append(_changed(units[key], key, seen, lang))
                continue
        sent.append(key)
    per_broker = {}
    for key in sent:
        for broker_id, listing in units[key]["members"]:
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
        before = pair_events.shortlist_snapshot(conn, row["id"])
        conn.executemany(
            "INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
            [(row["id"], broker_id, listing_id, stamp) for broker_id, listing_ids in per_broker.items()
             if broker_id not in booked for listing_id in listing_ids])
        pair_events.on_shortlist_changed(conn, row["id"], before, stamp, "stock")
        for key in sent:                                     # the price of the card he pressed, written once (22, 64)
            unit = units[key]
            lowest = {}
            for broker_id, listing in unit["members"]:
                lowest[broker_id] = min(lowest.get(broker_id, _price(listing)), _price(listing))
            conn.executemany(
                "INSERT OR IGNORE INTO renter_ask_prices(request_id,broker_id,listing_id,quoted_price_vnd,"
                " own_price_vnd,asked_at,card,price_vnd) VALUES (?,?,?,?,?,?,?,?)",
                [(row["id"], broker_id, listing["id"], unit["price_vnd"], lowest[broker_id], stamp,
                  unit["entry"]["id"], _price(listing)) for broker_id, listing in unit["members"]])
        for key, seen in (seen_prices or {}).items():     # RENTERFIX 12/12: this ask answers that question
            if key in keys:
                _settle_changed(conn, row["id"], key, seen, "yes", stamp)
        conn.commit()
    body = {"ok": True, "count": len(sent), "next": "/offers/" + row["id"]}
    if changed:
        body["price_changed"] = changed
        if not from_bot:
            _tell_changed(row, changed, units, lang)
    return body, 200


PRICE_CHANGED_KIND = "notice:price_changed"


def _settle_changed(conn, request_id, key, price_vnd, answer, now):
    """RENTERFIX 12/12: the price question (key, new price) was answered in the app or the bot. The other place stops
    asking: a bot question not yet sent is dropped (failed_at, like renter_listing_watch), a sent one is marked answered
    so its buttons answer «no longer active» (changed_answered)."""
    try:
        price_vnd = int(price_vnd)
    except (TypeError, ValueError):
        return
    for item in conn.execute("SELECT id,payload,sent_at,failed_at FROM renter_message_queue WHERE request_id=? AND kind=?",
                             (request_id, PRICE_CHANGED_KIND)).fetchall():
        try:
            payload = json.loads(item["payload"] or "{}")
            same = payload.get("key") == key and int(payload.get("price_vnd")) == price_vnd
        except (TypeError, ValueError):
            continue
        if not same or payload.get("answered"):
            continue
        payload["answered"] = answer
        text = json.dumps(payload, ensure_ascii=False)
        if item["sent_at"] is None and item["failed_at"] is None:
            conn.execute("UPDATE renter_message_queue SET payload=?, failed_at=? WHERE id=?", (text, now, item["id"]))
        else:
            conn.execute("UPDATE renter_message_queue SET payload=? WHERE id=?", (text, item["id"]))


def changed_answered(request_id, key, price_vnd):
    """The answer already given to the price question (key, new price), or None."""
    try:
        price_vnd = int(price_vnd)
    except (TypeError, ValueError):
        return None
    with closing(connect()) as conn:
        rows = conn.execute("SELECT payload FROM renter_message_queue WHERE request_id=? AND kind=?",
                            (request_id, PRICE_CHANGED_KIND)).fetchall()
    for item in rows:
        try:
            payload = json.loads(item["payload"] or "{}")
            if payload.get("key") == key and int(payload.get("price_vnd")) == price_vnd and payload.get("answered"):
                return payload["answered"]
        except (TypeError, ValueError):
            continue
    return None


def skip_changed(row, key, price_vnd, now):
    """«Bỏ căn này» on the price question (app or bot): (body, status). Nothing is sent to the broker."""
    if not isinstance(key, str) or not key or isinstance(price_vnd, bool) or not isinstance(price_vnd, int):
        return {"error": "bad_field"}, 400
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    with closing(connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        _settle_changed(conn, row["id"], key, price_vnd, "no", stamp)
        conn.commit()
    return {"ok": True}, 200


def _tell_changed(row, changed, units, lang):
    """The same question in the bot, with two buttons (decision 40)."""
    for item in changed:
        renter.queue_message(row["renter_telegram_id"], "notice:price_changed",
                             {"key": item["key"], "price_vnd": item["price_vnd"], "question": item["question"]},
                             request_id=row["id"])


def has_stock(row):
    """Whether the stock has at least one home for this request (the two-hour message picks its variant on it)."""
    return bool(stock_units(row, pins=False))


def stock_enabled(path=None):
    """RENTER_STOCK_ENABLED (Quản trị): off hides everything the renter side shows of the stock; the broker side and the
    stock itself are untouched. The settings cache is 2 seconds."""
    from db import settings
    return bool(settings.get("RENTER_STOCK_ENABLED", path))


def stock_invited(request_id, path=None):
    """KHOINVITE (Khanh 09/12): has the bot suggested the stock for this request? The mini app shows the stock from that
    moment, never before. Read off the notice log + queue, so there is no second place to keep in step:
    - no 'notice:no_offer' log row: not yet (hidden);
    - queue row sent: yes (the bot message and the stock open together);
    - queue row failed for good WITH a delivery reason (blocked bot, Telegram error; see renter_notify.mark_failed): yes,
      the stock opens anyway;
    - queue row still waiting (quiet hours, retry): no;
    - a row from before this change (payload without "stage", the old 120 minute message), or one whose queue row is
      gone: yes.
    Switch off (RENTER_STOCK_ENABLED): never invited, whatever the log says."""
    if not stock_enabled(path):
        return False
    with closing(connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind='notice:no_offer'",
                            (request_id,)).fetchone():
            return False
        queued = conn.execute("SELECT sent_at,failed_at,payload FROM renter_message_queue"
                              " WHERE request_id=? AND kind='notice:no_offer' ORDER BY created_at DESC LIMIT 1",
                              (request_id,)).fetchone()
    if queued is None or queued["sent_at"] is not None:
        return True
    if queued["failed_at"] is None:
        return False
    try:
        payload = json.loads(queued["payload"] or "{}")
    except ValueError:
        payload = {}
    return bool(payload.get("fail_reason")) or "stage" not in payload


def visible_units(row):
    """The stock the renter may see in the app: nothing until the bot has suggested it (stock_invited)."""
    return stock_units(row) if stock_invited(row["id"]) else []


def no_offer_message(row, lang, stage=1):
    """The stock suggestion the bot sends once per request: (text, button kind, page path).
    stage 1 = fewer than the minimum offers 30 minutes after the request; stage 2 = enough offers but no viewing
    confirmed after 24 hours (both are Quản trị settings, see renter_notify._plan_stock_invite).
    Stage 1 also carries the area price line when a cell has enough data. If the stock emptied between planning and
    sending, the old "edit your request" message goes instead (nothing to open)."""
    if not has_stock(row):
        return renter_text.get("notice_no_offer", lang), "btn_edit_request", "/request/" + row["id"]
    from geo import market_cells
    lines = [renter_text.get("notice_kho_invite_2" if stage == 2 else "notice_kho_invite_1", lang)]
    if stage != 2:
        line = market_cells.area_price_line(row.get("parsed_fields"), lang, kind="market_line_noffers")
        if line:
            lines.append(line)
    return "\n".join(lines), "btn_kho", "/kho/" + row["id"]
