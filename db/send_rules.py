"""One send-to-client policy shared by Telegram and the mini app."""
from . import gate, clients, client_rules, matching, share, vntime, settings, xbroker, listings as listings_db
from .send_message import public_base_url as _public_base_url, normalize_lang, REMINDER_LINE, build_client_message
from .send_message import TEMPLATE_KEYS
from core import config
from media import photo_rules
import re
import json

SEND_MAX_LISTINGS = 5


def max_listings(path=None):
    """Listings allowed in one send: the admin dashboard value (bot and web share this one function)."""
    return settings.get("SEND_MAX_LISTINGS", path)

DEAD_PAGE_NOTICE = "Liên kết cũ đã hết hạn, em đã tạo liên kết mới."
INVALID_REVIEW_LINK = "Liên kết chia sẻ không thuộc phiên gửi hiện tại hoặc đã hết hạn."
_SHARE_LINK_RE = re.compile(r"(?:(https?://[^\s/]+))?/s/([A-Za-z0-9_-]+)(?![A-Za-z0-9_-])")


def _own_share_tokens(text):
    """Tokens of share links on our own site; a /s/ path on another host is not one."""
    from urllib.parse import urlsplit
    own = urlsplit(public_base_url() or "").netloc.lower()
    out = []
    for origin, token in _SHARE_LINK_RE.findall(str(text or "")):
        if origin and own and urlsplit(origin).netloc.lower() != own:
            continue
        out.append(token)
    return out


def picker_listing_ids(broker_id, client_id, path=None, *, listings=None,
                       client_record=None):
    """Return the canonical order for every broker listing picker."""
    source_rows = (listings_db.list_broker_listings(
        broker_id, limit=1_000_000, path=path)
        if listings is None else list(listings))
    rows = [row for row in source_rows if row.get("status") != "deleted"]
    newest_ids = [row["id"] for row in rows]
    if not client_id:
        return newest_ids
    client = (clients.get_client(client_id, broker_id=broker_id, path=path)
              if client_record is None else client_record)
    if not client:
        return newest_ids

    latest = {str(listing_id): 0.0
              for listing_id in client.get("viewed_listings", [])}
    for entry in client.get("sent_listings", []):
        if isinstance(entry, dict) and entry.get("id"):
            key = str(entry["id"])
            latest[key] = max(latest.get(key, 0.0),
                              float(entry.get("sent_at") or 0))
    try:
        pages = share.list_share_pages(broker_id, path=path)
    except __import__("sqlite3").OperationalError:
        pages = []
    for page in pages:
        if str(page.get("client_id") or "") != str(client_id):
            continue
        stamp = float(page.get("created_at") or 0)
        for listing_id in page.get("listing_ids") or []:
            key = str(listing_id)
            latest[key] = max(latest.get(key, 0.0), stamp)

    from contextlib import closing
    from .core import connect
    try:
        with closing(connect(path)) as conn:
            viewing_rows = conn.execute(
                "SELECT listing_id, listing_ids, scheduled_at FROM viewings"
                " WHERE broker_id = ? AND client_id = ? AND status != 'cancelled'",
                (broker_id, client_id),
            ).fetchall()
    except __import__("sqlite3").OperationalError:
        viewing_rows = []
    for viewing in viewing_rows:
        try:
            ids = json.loads(viewing["listing_ids"] or "[]")
        except (TypeError, ValueError):
            ids = []
        if viewing["listing_id"] and viewing["listing_id"] not in ids:
            ids.insert(0, viewing["listing_id"])
        for listing_id in ids:
            key = str(listing_id)
            latest[key] = max(latest.get(key, 0.0),
                              float(viewing["scheduled_at"] or 0))

    allowed = set(newest_ids)
    contacted = [listing_id for listing_id in newest_ids if listing_id in latest]
    newest_position = {listing_id: pos for pos, listing_id in enumerate(newest_ids)}
    contacted.sort(key=lambda listing_id: (
        -latest[listing_id], newest_position[listing_id]))
    try:
        ranked = matching.client_matches(broker_id, client, include_stale=True,
                                         limit=None)
    except __import__("sqlite3").OperationalError:
        ranked = {}
    match_ids = [item["listing"]["id"] for item in ranked.get("items", [])
                 if item["listing"]["id"] in allowed]
    used = set(contacted)
    ordered = contacted + [listing_id for listing_id in match_ids
                            if listing_id not in used]
    used.update(ordered)
    ordered.extend(listing_id for listing_id in newest_ids if listing_id not in used)
    return ordered


def send_language(client):
    """Return the stored client language, or None when unknown."""
    value = (client or {}).get("language")
    return value if value in ("vi", "en", "ko", "zh", "ru") else None


def default_send_language(client):
    """Language of a send when none is chosen: the stored one, else Vietnamese.

    One function for the bot (Done button) and the mini app (review screen).
    """
    return send_language(client) or "vi"


def _effective_send_language(client, requested):
    return requested if requested is not None else default_send_language(client)


def edited_share_link_refusal(text, broker_id, client_id, listing_ids,
                              session_token, *, path=None):
    """Reject literal share links that are not this review's live page."""
    tokens = _own_share_tokens(text)
    if not tokens:
        return None
    if not session_token or any(token != session_token for token in tokens):
        return {"kind": "bad_share_link", "text_vi": INVALID_REVIEW_LINK}
    if not share.session_token_usable(session_token, broker_id, client_id,
                                      listing_ids, path=path):
        return {"kind": "bad_share_link", "text_vi": INVALID_REVIEW_LINK}
    return None


def sent_label_vi(sent_at):
    """Return the Vietnam-calendar label for a previously sent listing."""
    if not sent_at:
        return ""
    return f"\u0111\u00e3 g\u1eedi ng\u00e0y {vntime.fmt(sent_at, '%d/%m')}"


def _send_listing_item(listing, *, matched=False, score=None, candidate=None,
                       sent_at=None, include_amenities=False, include_identity=False):
    from . import listing_rules
    parsed = listing.get("parsed") or {}
    shared = listing_rules.listing_summary_fields(listing)
    photos = shared["photos"]
    item = {
        "id": listing["id"],
        "title": __import__("db.listing_rules", fromlist=["listing_display_name"]).listing_display_name(parsed),
        "price_vnd": parsed.get("price_vnd") or listing.get("price_vnd"),
        "district": parsed.get("district") or listing.get("district"),
        "bedrooms": parsed.get("bedrooms"),
        "photo": photos[0].get("web_url") if photos else None,
        "matched": bool(matched),
        "score": score,
        "match_score": score,
        "pet_note": (candidate or {}).get("pet_note_text"),
        "fit_note": (candidate or {}).get("fit_note_text"),
        "over_budget_note": (candidate or {}).get("over_budget_note"),
        "floor_note": (candidate or {}).get("floor_note_text"),
        "softreq_line": (candidate or {}).get("softreq_line"),    # SOFTREQ: stored answers for this client's wishes
        "warning_label": (candidate or {}).get("warning_label"),
        "sent_at": sent_at,
        "sent_label_vi": sent_label_vi(sent_at),
    }
    item.update(shared)
    if include_identity:
        item["property_type"] = parsed.get("property_type")
        item["street"] = parsed.get("street")
    if include_amenities:
        from listings.listing_labels import fields as listing_labels
        item["amenity_codes"] = list(parsed.get("amenities") or [])
        item["amenities"] = listing_labels(parsed, listing.get("status"))["amenities"]
    return item


def send_item_specs_vi(item):
    """Compact Vietnamese specs for one shared send-inventory item."""
    parts = []
    for key, suffix in (("bedrooms", "PN"), ("bathrooms", "WC"),
                        ("area_m2", "m²")):
        value = item.get(key)
        if value in (None, ""):
            continue
        try:
            value = f"{float(value):g}"
        except (TypeError, ValueError):
            value = str(value)
        parts.append(value + suffix)
    return " · ".join(parts)


# Need fields the picker header shows next to the client name; a client with only
# a district and a budget must not read as a client without needs.
_CLIENT_NEED_FIELDS = ("budget_min", "budget_max", "bedrooms", "district", "ward", "property_type")


def _send_client_summary(client):
    out = {"id": client["id"], "name": client.get("name") or ""}
    for key in _CLIENT_NEED_FIELDS:
        out[key] = client.get(key)
    return out


ALL_STALE_TITLE = ("Các căn hợp đều quá 60 ngày chưa xác nhận — bật Hiện cả căn cũ để xem")


def send_listing_options(broker_id, client_id=None, *, include_stale=False,
                         include_identity=False):
    """Return the complete, owned, sendable inventory in shared bot/web order."""
    if refusal := gate.feature_refusal(broker_id, "send2client"):
        return {"ok": False, "refusal": refusal}
    client = None
    if client_id is not None:
        client = gate.owned_client(broker_id, client_id)
        if not client:
            return {"ok": False, "refusal": {"kind": "not_found",
                    "text_vi": "Khách hoặc tin không còn nữa."}}
        if refusal := client_rules.client_closed_refusal(client):
            return {"ok": False, "refusal": {k: v for k, v in refusal.items() if k != "ok"}}
    all_rows = listings_db.list_broker_listings(broker_id, limit=1_000_000)
    by_id = {row["id"]: row for row in all_rows
             if row.get("status") != "deleted"}
    rows = [by_id[lid] for lid in picker_listing_ids(broker_id, client_id)
            if lid in by_id and matching.is_sendable(by_id[lid])]
    # "Old" = matching.freshness()["stale"], more than matching.STALE_AFTER_DAYS
    # since the last confirmation.  One definition for the flag, the count and
    # the filter below.
    fresh_by_id = {row["id"]: matching.freshness(row) for row in rows}
    stale_count = sum(1 for f in fresh_by_id.values() if f["stale"])
    if not include_stale:
        # Old listings stay out of the picker until the broker asks for them.
        rows = [row for row in rows if not fresh_by_id[row["id"]]["stale"]]
    match_result = matching.header_matches(broker_id, client, include_stale=bool(include_stale)) if client else {}
    ranked = match_result.get("items", [])
    if not include_stale:
        shown = {row["id"] for row in rows}   # matches, count and suggestions follow the shown rows
        ranked = [item for item in ranked if item["listing"]["id"] in shown]
    ranked_ids = [item["listing"]["id"] for item in ranked]
    ordered = rows
    candidates = {item["listing"]["id"]: item for item in ranked}
    sent_by_id = {
        str(item.get("id")): item.get("sent_at")
        for item in (client or {}).get("sent_listings", [])
        if isinstance(item, dict) and item.get("id")
    }
    match_count = len(ranked)
    empty_state = None
    if not rows and stale_count and not include_stale:
        empty_state = "all_stale"   # OLDDEFAULT: every candidate is old, point at the switch
    elif not rows:
        empty_state = "no_sendable"
    elif client is not None and not match_count:
        empty_state = "no_match"
    labels = __import__("db.listing_rules", fromlist=["picker_labels"]).picker_labels(ordered)
    card_titles = __import__("db.listing_rules", fromlist=["picker_card_titles"]).picker_card_titles(ordered)
    items = [_send_listing_item(
        row, matched=row["id"] in candidates,
        score=(candidates.get(row["id"]) or {}).get("score"),
        candidate=candidates.get(row["id"]),
        sent_at=sent_by_id.get(str(row["id"])),
        include_amenities=True,
        include_identity=include_identity) for row in ordered]
    for item in items:
        item["title"] = labels[item["id"]]
        item.update(card_titles[item["id"]])
        item["stale"] = bool(fresh_by_id[item["id"]]["stale"])
        item["age_days"] = fresh_by_id[item["id"]]["age_days"]
    return {"ok": True, "max_listings": max_listings(),
            "include_stale": bool(include_stale), "stale_count": stale_count,
            "stale_ids": [str(k) for k, f in fresh_by_id.items() if f["stale"]],
            "total": match_count, "matched_count": match_count,
            "empty_state": empty_state,
            "xbroker": xbroker.entry_state(
                broker_id, client, match_count, include_matches=True),
            "empty_title": ("Chưa có căn nào còn trống để gửi" if empty_state == "no_sendable"
                             else ALL_STALE_TITLE if empty_state == "all_stale"
                             else "Chưa có căn khớp" if empty_state == "no_match" else None),
            "items": items,
            "suggested_ids": [str(x) for x in ranked_ids[:3]] if client else [],
            "client": _send_client_summary(client) if client else None,
            **({"reason": match_result["reason"]} if match_result.get("reason") else {})}


def legacy_sendable_inventory(broker_id):
    """Sendable own listings with warning labels, for a picker whose plan
    check refused or whose tables are missing (the bot stays usable)."""
    rows = [dict(row) for row in matching.list_broker_listings(broker_id, limit=1_000_000)
            if matching.is_sendable(row)]
    for row in rows:
        row["warning_label"] = matching.warning_label(row)
    return rows


def send_client_options(broker_id, *, include_needs=False, listing_ids=None):
    """Return own clients, with cancelled clients retained but unselectable."""
    if refusal := gate.feature_refusal(broker_id, "send2client"):
        return {"ok": False, "refusal": refusal}
    rows = clients.list_clients(broker_id, limit=10000)
    rows.sort(key=lambda c: (c.get("status") == "cancelled",
                             -(c.get("last_contact_at") or c.get("updated_at") or 0)))
    out = []
    for client in rows:
        closed = client_rules.client_closed_refusal(client)
        item = {"id": client["id"], "name": client.get("name") or "",
                    "status": client.get("status"), "selectable": not bool(closed),
                    "reason_vi": (closed or {}).get("text_vi") if closed else None,
                    "last_contact_at": client.get("last_contact_at")}
        if include_needs:
            item["req_summary"] = client_rules.client_req_summary(client)
        out.append(item)
    result = {"ok": True, "clients": out}
    if listing_ids is not None:
        requested = listing_ids.split(",") if isinstance(listing_ids, str) else listing_ids
        rows, seen = [], set()
        for raw_id in requested or []:
            if isinstance(raw_id, bool) or not isinstance(raw_id, (str, int)):
                continue
            listing_id = str(raw_id).strip()
            if not listing_id or listing_id in seen:
                continue
            seen.add(listing_id)
            try:
                row = listings_db.get_listing(listing_id)
            except (TypeError, ValueError, __import__("sqlite3").Error):
                continue
            if not row or str(row.get("broker_id")) != str(broker_id):
                continue
            if row.get("status") == "deleted" or not matching.is_sendable(row):
                continue
            rows.append(row)
        labels = __import__("db.listing_rules", fromlist=["picker_labels"]).picker_labels(rows)
        result["listings"] = [{
            "id": row["id"],
            "title": labels[row["id"]],
            "street": (row.get("parsed") or {}).get("street"),
            "bedrooms": (row.get("parsed") or {}).get("bedrooms"),
            "property_type": (row.get("parsed") or {}).get("property_type"),
        } for row in rows]
    return result


def public_base_url():
    return _public_base_url(config)


def share_links(base, token, count):
    from .send_message import share_links as _share_links
    return _share_links(base, token, count)


def prepare_send(broker_id, listing_ids, client_id=None, *, lang=None, existing_token=None,
                 pronoun="chi", path=None, template="greet", text=None):
    ids = list(dict.fromkeys(listing_ids or []))
    reusing_page = bool(existing_token) and share.session_token_usable(
        existing_token, broker_id, client_id, ids, path=path)
    refusal = send_refusal(broker_id, ids, client_id)
    if refusal:
        return {"ok": False, "refusal": refusal,
                "dropped_listing_ids": dropped_listing_ids(broker_id, ids, client_id)}
    if template not in TEMPLATE_KEYS:
        return {"ok": False, "refusal": {"kind": "bad_text", "text_vi": "Mẫu tin nhắn không hợp lệ."}}
    if text is not None:
        import re
        if not str(text).strip() or len(str(text)) > 1000 or any(x not in ("link", "compare_link") for x in re.findall(r"\{([^{}]+)\}", str(text))):
            return {"ok": False, "refusal": {"kind": "bad_text", "text_vi": "Nội dung tin nhắn không hợp lệ hoặc quá dài."}}
        if refusal := edited_share_link_refusal(text, broker_id, client_id, ids,
                                                existing_token, path=path):
            return {"ok": False, "refusal": refusal}
    client = clients.get_client(client_id, broker_id=broker_id) if client_id else None
    if client_id and not client:
        return {"ok": False, "refusal": {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}}
    lang = normalize_lang(_effective_send_language(client, lang))
    # S2CFAST 11/11: the client's language is saved when the send is recorded
    # (record_sent_to_client), not when a message is only composed or previewed.
    base = public_base_url()
    token = None
    notice = None
    existing_was_dead = bool(existing_token) and not reusing_page
    if reusing_page:
        token = existing_token
        share.set_share_page_lang(token, lang, path=path)
    if not token and base:
        title = f"Căn cho {client.get('name')}" if client and client.get("name") else "Gợi ý nhà cho thuê"
        token = share.create_share_page(broker_id, ids, title=title, client_id=client_id, lang=lang, path=path,
                                        origin="client")
    if lang != "vi":
        from ai import translate
        translate.schedule_listings_translation(ids, lang, path=path)
    if existing_was_dead:
        notice = DEAD_PAGE_NOTICE
    message = build_client_message(client, [gate.usable_listing(broker_id, lid, path=path) for lid in ids], pronoun, lang, base_url=base, token=token, template=template, text=text)
    return {"ok": True, "token": token, "base_url": base, "lang": lang, "message": message,
            "notice": notice, "client_name": (client or {}).get("name") or None,
            "reminder": None if base else REMINDER_LINE, "title": (f"Căn cho {client.get('name')}" if client and client.get("name") else "Gợi ý nhà cho thuê"), "listing_ids": ids}


def _preview_listing_row(row, photo_token=None, viewer_id=None):
    """Preview row: id/title plus photo, price and age for the v3 review screen (no contact data)."""
    from db.listing_rules import listing_display_name, listing_summary_fields
    parsed = row.get("parsed") or {}
    photos = listing_summary_fields(row, photo_token=photo_token or "no-token-dev",
                                    viewer_id=viewer_id)["photos"]   # empty token: URL never verifies, but the field stays a string
    return {"id": row.get("id"), "title": listing_display_name(parsed),
            "photo": (photos[0].get("thumbnail") or photos[0].get("web_url")) if photos else None,
            "price": int(parsed.get("price_vnd") or row.get("price_vnd") or 0),
            "age_days": max(0, int(matching.freshness(row)["age_days"] or 0))}


def preview_send(broker_id, listing_ids, client_id=None, *, lang=None, template="greet", path=None, photo_token=None):
    """Build the exact review message without creating a page or recording a send."""
    refusal = send_refusal(broker_id, listing_ids, client_id, allow_no_photo=True)
    if refusal:
        if refusal.get("kind") == "no_price":
            return {"ok": False, **refusal, "refusal": refusal}
        return {"ok": False, "refusal": refusal}
    client = clients.get_client(client_id, broker_id=broker_id, path=path) if client_id else None
    if client_id and not client:
        return {"ok": False, "refusal": {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}}
    lang = normalize_lang(_effective_send_language(client, lang))
    rows = [gate.usable_listing(broker_id, lid, path=path) for lid in dict.fromkeys(listing_ids or [])]
    from .send_message import fill_template, TEMPLATES
    from core import utils
    text = fill_template(template or "greet", lang, client, rows,
                         utils.get_pronoun(broker_id), {})
    text_limit = 1000 - __import__(
        "db.send_message", fromlist=["link_room"]
    ).link_room(template or "greet", lang, len(rows), public_base_url())
    return {"ok": True, "text": text, "lang": lang, "template": template or "greet",
            "templates": [{"key": key, "label": {"greet": "Mẫu chào", "short": "Mẫu ngắn", "viewing": "Mẫu nhắc xem nhà"}[key]}
                          for key in TEMPLATE_KEYS], "listings": [
                              _preview_listing_row(row, photo_token, broker_id) for row in rows], "max_chars": 1000,
            "text_limit": text_limit,
            "client": ({"name": client.get("name") or "", "summary": client_rules.client_req_summary(client) or "Chưa ghi nhu cầu"}
                       if client else None),
            "reminder": None if public_base_url() else REMINDER_LINE,
            "softreq": _softreq_blocks(client, rows)}


def _softreq_blocks(client, rows):
    """SOFTREQ: {listing_id: block} of this client's wishes, fixed labels + stored answers only."""
    from . import softreq
    keys = softreq.client_keys(client) if client else []
    if not keys:
        return {}
    return {row["id"]: softreq.listing_block(row["id"], keys) for row in rows if row}


def queue_missing_address_notice(broker_id, *, path=None):
    from . import queue_notification
    day = vntime.today().isoformat()
    from .core import connect
    from contextlib import closing
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT 1 FROM outbox_notifications WHERE ntype='sendlink_missing_address' AND json_extract(payload, '$.day')=? LIMIT 1", (day,)).fetchone()
    if not row:
        queue_notification("sendlink_missing_address", payload={"broker_id": broker_id, "day": day}, path=path)

# One monotonic order for broker-facing client progress.  Sending a listing
# may advance a client to ``sent``, but must never move an existing later
# status backwards.
CLIENT_STATUS_ORDER = client_rules.CLIENT_PIPELINE

def send_refusal(broker_id, listing_ids, client_id=None, allow_no_photo=False):
    refusal = gate.feature_refusal(broker_id, "send2client")
    if refusal:
        return refusal
    if client_id:
        client = gate.owned_client(broker_id, client_id)
        if not client:
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
        if refusal := client_rules.client_closed_refusal(client):
            return {k: v for k, v in refusal.items() if k != "ok"}
    ids = list(dict.fromkeys(listing_ids or []))
    if len(ids) > max_listings():
        return {"kind": "too_many", "text_vi": f"Mỗi lần chỉ gửi tối đa {max_listings()} căn nhé."}
    if not ids:
        return {"kind": "no_valid_listings", "text_vi": "Chưa có tin hợp lệ để gửi."}
    for lid in ids:
        listing = gate.usable_listing(broker_id, lid)
        if not listing:
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
        if allow_no_photo and listing.get("status") in matching.SENDABLE_STATUSES and (listing.get("parsed") or {}).get("price_vnd"):
            continue   # review preview may show a photo-less row; the real send still refuses it
        if not matching.is_sendable(listing):
            if not (listing.get("parsed") or {}).get("price_vnd"):
                return {"kind": "no_price",
                        "text_vi": "Căn này chưa có giá, thêm giá rồi gửi nhé."}
            if photo_rules.photo_badge(listing.get("status"),
                                       photo_rules.photo_count(listing)):
                return {"kind": "no_photo",
                        "text_vi": photo_rules.REASON_MESSAGES["no_photo"],
                        }
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
    return None


def dropped_listing_ids(broker_id, listing_ids, client_id=None):
    """Return listing ids rejected by the listing-level send policy."""
    ids = list(dict.fromkeys(listing_ids or []))
    if client_id and not gate.owned_client(broker_id, client_id):
        return []
    if len(ids) > max_listings():
        return []
    if client_id:
        client = gate.owned_client(broker_id, client_id)
        if client and client_rules.client_closed_refusal(client):
            return []
    direct = []
    for lid in ids:
        listing = gate.usable_listing(broker_id, lid)
        if (not listing or not matching.is_sendable(listing) or
                photo_rules.photo_count(listing) <= 0):
            direct.append(lid)
    if direct:
        return direct
    refusal = send_refusal(broker_id, ids, client_id)
    if not refusal or refusal.get("kind") not in {"not_found", "no_photo"}:
        return []
    dropped = []
    for lid in ids:
        listing = gate.usable_listing(broker_id, lid)
        if (not listing or not matching.is_sendable(listing)
                or photo_rules.photo_count(listing) <= 0):
            dropped.append(lid)
    return dropped

def record_sent_to_client(broker_id, client_id, listing_ids, *, source, lang=None):
    if lang:
        clients.update_client(client_id, broker_id=broker_id, language=normalize_lang(lang))
    clients.record_sent_listings(client_id, listing_ids, broker_id=broker_id)
    for listing_id in listing_ids:
        clients.link_listing(client_id, listing_id, broker_id=broker_id)
    client = clients.get_client(client_id, broker_id=broker_id)
    current = (client or {}).get("status")
    if current == "viewing" or (current in CLIENT_STATUS_ORDER and
                                 client_rules.client_status_rank(current) >=
                                 client_rules.client_status_rank("sent")):
        next_status = current
    else:
        next_status = "sent"
    if next_status != current:
        clients.update_client(client_id, broker_id=broker_id, status=next_status)
    clients.touch_contact(client_id, broker_id=broker_id)


def raise_client_status(broker_id, client_id, target, *, path=None):
    """Advance an owned client only when ``target`` is further along."""
    client = clients.get_client(client_id, broker_id=broker_id, path=path)
    if not client:
        return {"ok": False, "changed": False, "kind": "not_found"}
    if client.get("status") == "cancelled":
        return {"ok": True, "changed": False, "status": "cancelled",
                "kind": "client_cancelled"}
    current = client.get("status")
    if client_rules.client_status_rank(target) <= client_rules.client_status_rank(current):
        return {"ok": True, "changed": False, "status": current}
    clients.update_client(client_id, broker_id=broker_id, status=target, path=path)
    return {"ok": True, "changed": True, "status": target}

def share_list(broker_id, client_id=None):
    import time
    import db
    rows = []
    for page in db.share_pages_for_client(broker_id, client_id=client_id):
        if client_id and page.get("client_id") != client_id:
            continue
        cancelled = bool(page.get("cancelled_at"))
        expired = bool(page.get("expires_at") and page["expires_at"] <= time.time())
        rows.append({"token": page["token"], "url": page["token"],
                     "active": not cancelled and not expired, "cancelled": cancelled,
                     "expired": expired, "views": page.get("view_count") or 0,
                     "bookings": len(db.list_share_bookings(token=page["token"])), "page": page})
    return rows

def cancel_share(broker_id, token):
    return share.cancel_share_page(token, broker_id)
