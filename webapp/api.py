"""API logic for the TrueNest broker webapp.

All data access goes through the parent package's db.py — no duplicated
SQL or schema knowledge here. Functions take plain arguments and return
(JSON-serializable dict, http_status) tuples.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import json
import os
import sys
import threading
import time
import json as _json
import urllib.error as _urlerror
import urllib.request as _urlrequest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402
import db.matching as matching  # noqa: E402
import db.match as xmatch  # noqa: E402
import db.gate as gate  # noqa: E402
import db.today as today  # noqa: E402
import db.money as money  # noqa: E402
from db import vntime  # noqa: E402
from db.core import reuse_connections as _db_reuse_connections  # noqa: E402
from core import utils  # noqa: E402
from core import schema as master_schema  # noqa: E402
from core import config  # noqa: E402
from geo import market  # noqa: E402
import db.listing_rules as listing_rules  # noqa: E402
from geo import location_fields  # noqa: E402
import db.client_rules as client_rules  # noqa: E402
import db.viewings as viewing_rules  # noqa: E402
import db.lead_decline  # noqa: E402  (ADMINBROKERS lượt 3)
from listings import write_core  # noqa: E402
from media import photo_rules  # noqa: E402
from media import photos  # noqa: E402
from media import photo_store  # noqa: E402
from geo import map_geo  # noqa: E402
from geo import map_service  # noqa: E402
from db.brokers import broker_pronoun  # noqa: E402
from db.listings import discard_unsubmitted_draft  # noqa: E402
import db.listing_dupupdate as dupupdate  # noqa: E402
from media.listing_photos import add_entry, delete_entry, list_entries, web_url  # noqa: E402
from listings import listing_codes  # noqa: E402
from listings.listing_codes import CODE_TABLE, availability, pet_policy  # noqa: E402
from listings.listing_labels import fields as listing_labels  # noqa: E402

_listing_update_locks = {}
_listing_update_locks_guard = threading.Lock()


def _listing_update_lock(listing_id):
    """Return the per-listing lock used by the single-process webapp."""
    with _listing_update_locks_guard:
        return _listing_update_locks.setdefault(listing_id, threading.Lock())


# ---------------------------------------------------------------- helpers

def _fmt_price(vnd):
    return money.format_vnd(vnd)


def _bedroom_label(br, ptype):
    if ptype == "studio":
        return "Studio"
    if br is None:
        return "—"
    try:
        n = int(float(br))
    except (TypeError, ValueError):
        return "—"
    return f"{n}PN"


def _title(parsed):
    """Canonical broker-facing listing title."""
    return listing_rules.listing_display_name(parsed)


def listing_chip_flags(row):
    """N2-fix: {soon, attn, age_days} for the list chips (same rules as availability/freshness elsewhere).

    soon = shared availability state is "dated" (free from a future date); attn = needs confirming
    (db.today.listing_needs_refresh is not None)."""
    status = row.get("status")
    p = master_schema.normalize_parsed(row.get("parsed") or {})
    fresh = matching.freshness(row)
    # BWFIX3 (Khanh 28/11): trống / sắp trống chỉ cho căn đã đăng; nháp mang nhãn listing_rules.draft_label.
    soon = (status in listing_rules.AVAILABLE_LISTING_STATUSES
            and listing_codes.availability(p, status)["state"] == "dated")
    # BULKCONFIRM (Khanh 16/12): cờ attn = chip «Cần xác nhận» = ĐÚNG luật db.today.listing_needs_refresh
    # (đang đăng submitted/uncertain, chưa xác nhận > 14 ngày), KỂ CẢ căn Sắp trống (thay luật 23/11 «not soon»).
    attn = today.listing_needs_refresh(row) is not None
    return {"soon": bool(soon), "attn": bool(attn), "age_days": fresh["age_days"]}


def listing_summary(row, *, photo_token=None, viewer_id=None):
    """Compact dict for the list view. Fields follow canonical master schema."""
    p = master_schema.normalize_parsed(row.get("parsed") or {})
    photo_count = listing_rules.listing_photo_count(row)
    score = listing_rules.listing_quality(row)
    refresh_days = today.listing_needs_refresh(row)
    labels = listing_labels(p, row.get("status"))
    shared = listing_rules.listing_summary_fields(
        row, photo_token=photo_token, viewer_id=viewer_id)
    entry_payload = shared["photos"]
    urls = [entry["web_url"] for entry in entry_payload if entry["web_url"]]
    from intake import review_queue  # lazy: avoid cycle
    possible_duplicate = (
        review_queue.possible_duplicate(viewer_id, row)
        if viewer_id is not None and viewer_id == row.get("broker_id") else None)
    return {
        "id": row["id"],
        # DUPEXP 21/11: "có thể trùng căn ..." for a post whose duplicate question ran out of time
        "possible_duplicate": possible_duplicate,
        "title": _title(p),
        "price": money.price_text(p),      # IN-21: '10–12tr' when the post wrote a range
        "price_vnd": p.get("price_vnd"),
        "bedrooms": p.get("bedrooms"),
        "bedroom_label": _bedroom_label(p.get("bedrooms"),
                                        p.get("property_type")),
        "area_m2": shared["area_m2"],
        # PARSEVILLA (Khanh 28/11): both written villa areas; the card shows "Đất X m² · Sàn Y m²" only with both
        "land_area_m2": p.get("land_area_m2"),
        "floor_area_m2": p.get("floor_area_m2"),
        "bathrooms": shared["bathrooms"],
        "district": p.get("district"),
        "ward": shared["ward"],
        "guessed_fields": list(p.get("guessed_fields") or []),
        "street": shared["street"],
        "building_name": shared["building_name"],   # BWFIX3: UI.listingHead (tên tòa, không thì đường)
        "available_from": p.get("available_from"),
        "availability": shared["availability"],
        "min_lease_months": p.get("min_lease_months"),
        "furnishing": p.get("furnishing"),
        "pet_friendly": p.get("pet_friendly"),
        "pet_policy": pet_policy(p.get("pet_policy") or p.get("pet_friendly")),
        "status": shared["status"],
        "photo_count": photo_count,
        "photos": entry_payload,
        # Compatibility during the web client transition.  These are derived
        # from canonical entries only, never read from legacy columns.
        **{"photo_" + "urls": urls,
           "photo_thumb_" + "urls": [entry["thumbnail"] for entry in entry_payload
                                        if entry["web_url"]]},
        "photo_badge": photo_rules.photo_badge(row.get("status"), photo_count),
        "has_post": bool(db._parse_saved_post(row.get("saved_post"))),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        # last time the broker confirmed it is still available (freshness);
        # updated_at moves on any edit (17/10/2026)
        "confirmed_at": db.confirmed_ts(row),
        "needs_refresh": refresh_days is not None,
        "refresh_days": refresh_days,
        "quality_score": score,
        # MISSFIX 08/11: one "Thieu N" rule - the required fields, same call as the detail.
        "draft_label": listing_rules.draft_label(row),   # BWFIX3: "Bổ sung" / "Chưa đăng" / None
        "missing_required": listing_rules.missing_required_fields(
            row, allow_legacy_pet_friendly=True),
        "photos_deep_link": _photos_deep_link(row["id"]),
        "amenities": labels["amenities"],
        "amenity_codes": list(p.get("amenities") or []),
        "view_labels": labels["view"],
        "labels": labels,
        "highlights": p.get("highlights") or [],
        **listing_chip_flags(row),
        **_fresh_part(row),
    }


def _fresh_part(row):
    """UI độ tươi (11/12): {"fresh": {...}|None} when AVAIL_FRESH_UI_ENABLED is on, else {} (response unchanged)."""
    from db import fresh_ui
    if not fresh_ui.enabled():
        return {}
    return {"fresh": fresh_ui.row_block(row)}


def get_fresh_screen(broker_id, photo_token=None):
    """GET /api/listings/fresh: the broker's yellow listings + the texts of the confirm screen."""
    from db import fresh_ui
    if not fresh_ui.enabled():
        return {"error": "not_found"}, 404
    return fresh_ui.screen(broker_id, lambda r: listing_summary(r, photo_token=photo_token, viewer_id=broker_id)), 200


def confirm_available_bulk(broker_id, body):
    """POST /api/listings/confirm-available {"ids": [...]} (<= 50): still available for own yellow/red listings."""
    from db import fresh_ui
    if not fresh_ui.enabled():
        return {"error": "not_found"}, 404
    ids = (body or {}).get("ids")
    if not isinstance(ids, list) or not ids or len(ids) > fresh_ui.MAX_BULK:
        return {"error": "bad_request", "field": "ids", "max": fresh_ui.MAX_BULK}, 400
    return fresh_ui.bulk_confirm(broker_id, ids), 200


def get_listing_codes():
    """Browser config is served from the only on-disk code table."""
    return {"fields": CODE_TABLE}, 200


def location_suggest(kind, query):
    """GET /api/location-suggest — catalog street / building suggestions (at most 5)."""
    if kind not in ("street", "building"):
        raise db.FieldError("kind", "not_allowed")
    return {"items": location_fields.suggest(kind, query)}, 200


def get_client_area_options():
    from geo import locations
    options = locations.client_area_options()
    for ward in options["wards"]:
        ward["label"] = client_rules.client_area_label({"ward": ward["name"]})
    return options, 200


def listing_detail(row, *, photo_token=None, viewer_id=None):
    """Full detail dict for the detail view. Fields follow canonical master schema."""
    p = master_schema.normalize_parsed(row.get("parsed") or {})
    quality_parsed = dict(p)
    quality_parsed.setdefault("status", row.get("status"))
    d = listing_summary(row, photo_token=photo_token, viewer_id=viewer_id)
    visible_private_note = "\n".join(
        line for line in (row.get("private_note") or "").splitlines()
        if "[bot_handoff_pending]" not in line).strip()
    photo_count = listing_rules.listing_photo_count(row)
    score = listing_rules.listing_quality(row)
    missing = listing_rules.listing_quality_missing(row)
    # Detail is for an already-stored row; creation still requires pet_policy.
    missing_required = listing_rules.missing_required_fields(
        row, allow_legacy_pet_friendly=True)
    detail_broker_id = viewer_id if viewer_id is not None else row.get("broker_id")
    own_phone = listing_rules.phone_is_own(detail_broker_id, p)
    from db import descsrc
    d.update({
        "raw_text": row.get("raw_text", ""),
        "description": p.get("description", ""),
        "description_view": descsrc.description_view(row),
        "address": p.get("street"),
        "building_name": p.get("building_name"),
        "furnishing": p.get("furnishing"),
        "pet_friendly": p.get("pet_friendly"),
        "amenities": d["amenities"],
        # PARSEA: labels of the items the machine read from the post (broker detail only, never the renter pages)
        "amenities_auto": [str(listing_codes.label("amenities", c, "vi"))
                           for c in (p.get("amenities_auto") or []) if isinstance(c, str)],
        "highlights": p.get("highlights"),
        "phone": p.get("primary_phone"),
        "landlord_phone": p.get("landlord_phone"),
        "phone_is_own": own_phone,
        "phone_own_label_vi": (f"Số của {broker_pronoun(detail_broker_id)}"
                               if own_phone else None),
        "deposit_months": p.get("deposit_months"),
        "available_from": p.get("available_from"),
        "min_lease_months": p.get("min_lease_months"),
        "electricity_price": p.get("electricity_price"),
        "water_price": p.get("water_price"),
        "ward": p.get("ward"),
        "property_type": p.get("property_type"),
        "property_subtype": p.get("property_subtype"),
        "pet_policy": pet_policy(p.get("pet_policy") or p.get("pet_friendly")),
        "lease_type": p.get("lease_type"),
        "electricity_unit": p.get("electricity_unit"),
        "water_unit": p.get("water_unit"),
        "foreigner_ok": p.get("foreigner_ok"),
        "ev_policy": p.get("ev_policy"),
        "floor_number": p.get("floor_number"),
        "unit_number": p.get("unit_number"),
        "house_number": p.get("house_number"),
        "management_fee": p.get("management_fee"),
        "balcony_direction": p.get("balcony_direction"),
        "view": p.get("view"),
        "view_labels": d["view_labels"],
        "alley_info": p.get("alley_info"),
        "alley_label": listing_codes.label("alley_info", p.get("alley_info")) or None,
        "location_catalog": {"street": location_fields.in_catalog("street", p.get("street")),
                             "building_name": location_fields.in_catalog("building_name", p.get("building_name"))},
        "house_floors": p.get("house_floors"),
        "private_note": visible_private_note,
        "post_langs": db.get_saved_post_langs(row["id"]),
        # MISSFIX: never the stored column; the edit form reads the live required list.
        "missing_fields": [it["field"] for it in missing_required],
        "missing_required": missing_required,
        # GEOSEG: districts of a multi-district street, offered as quick picks while the district is empty.
        "district_options": listing_rules.district_options(p),
        "recommended": listing_rules.listing_recommended(row),
        "quality_score": score,
        "quality_missing": missing,
        "quality_breakdown": master_schema.quality_breakdown(p, photo_count)[1],
        "quality_rows": master_schema.quality_rows(quality_parsed, photo_count),
        "schema_version": "1.0",
        "photos_deep_link": _photos_deep_link(row["id"]),
        "district_options": listing_rules.district_options(p),
    })
    d["map"] = map_service.broker_map_payload(row)
    d["map_hint"] = map_geo.map_hint(p, quality_rows=d["quality_rows"])
    d["market"] = market.listing_market_summary(
        {"id": row.get("id"), "parsed": row.get("parsed") or {}})
    return d


LISTING_SOURCE_CHANNELS = ("telegram", "zalo", "whatsapp", "app")


def listing_source(row):
    """SRCINFO 13/12 (Khanh): where a home came from, for its own broker only (callers check ownership).
    {channel, group, at}: channel 'telegram' | 'zalo' | 'whatsapp' | 'app'; group = Telegram group title
    (group_listing_origin) for a Telegram home, else None; at = created_at (epoch s).
    Never a sender name. A home with no recorded channel (NULL, before 27/11) -> None: the block is hidden."""
    channel = str(row.get("source_channel") or "").strip().lower()
    if channel not in LISTING_SOURCE_CHANNELS:
        return None
    group = None
    if channel == "telegram" and row.get("id") is not None:
        from contextlib import closing
        from db.core import connect
        try:
            with closing(connect()) as conn:
                hit = conn.execute("SELECT title FROM group_listing_origin WHERE listing_id = ?",
                                   (str(row["id"]),)).fetchone()
        except Exception:
            hit = None
        group = (str(hit[0]).strip() or None) if hit and hit[0] else None
    return {"channel": channel, "group": group, "at": row.get("created_at")}


def _photos_deep_link(listing_id):
    """Telegram entry point for adding photos to a pending web listing."""
    username = (getattr(config, "BOT_USERNAME", "") or "").strip().lstrip("@")
    safe = str(listing_id).lower().replace(":", "_")
    if not all(c.isascii() and (c.islower() or c.isdigit() or c == "_")
               for c in safe):
        safe = ""
    return f"https://t.me/{username}?start=photos_{safe}" if username and safe else None


# ---------------------------------------------------------------- endpoints

def get_listings(broker_id, q=None, bedrooms=None, status=None,
                 limit=50, offset=0, min_price=None, max_price=None,
                 min_score=None, district=None, furnishing=None,
                 pet_friendly=None, min_area=None, property_type=None,
                 ids=None, client_id=None, photo_token=None,
                 filter=None, group=False):
    """GET /api/listings — filters map to schema FILTER_GROUPS.

    ids: optional list of listing IDs to return (broker ownership checked).
    Used by batch deep links (?view=batch&ids=...).
    """
    # MISSINGLIST 08/12: filter=missing -> exactly the rows the Today line counts (today.incomplete_listings_for).
    if filter == "missing":
        pairs = today.incomplete_listings_for(broker_id)
        items = []
        for row, missing in pairs[offset:offset + limit]:
            item = listing_summary(row, photo_token=photo_token, viewer_id=broker_id)
            item["missing"] = [{"field": m["field"], "label": m["label"]} for m in missing]
            items.append(item)
        return {"items": items, "total": len(pairs), "limit": limit,
                "offset": offset, "filter": "missing",
                "filter_groups": getattr(master_schema, "FILTER_GROUPS", {})}, 200

    # Batch/deep-link mode: return exactly these IDs (ownership-checked).
    if ids:
        ordered_ids = list(ids)
        if client_id:
            import db.send_rules as send_rules
            wanted = set(ids)
            ordered_ids = [lid for lid in send_rules.picker_listing_ids(
                broker_id, client_id) if lid in wanted]
        items = []
        item_rows = []
        for lid in ordered_ids:
            row = db.get_listing(lid)
            if (row and row.get("broker_id") == broker_id
                    and row.get("status") != "deleted"):
                items.append(listing_summary(
                    row, photo_token=photo_token, viewer_id=broker_id))
                item_rows.append(row)
        if client_id:
            labels = listing_rules.picker_labels(item_rows)
            card_titles = listing_rules.picker_card_titles(item_rows)
            for item in items:
                item["title"] = labels[item["id"]]
                item.update(card_titles[item["id"]])
        return {"items": items, "total": len(items),
                "limit": limit, "offset": 0,
                "filter_groups": getattr(master_schema, "FILTER_GROUPS", {})}, 200

    filters = {}
    if bedrooms:
        if bedrooms == "studio":
            filters["studio"] = True
        elif bedrooms.endswith("+"):
            try:
                filters["min_bedrooms"] = float(bedrooms[:-1])
            except ValueError:
                pass
        else:
            try:
                filters["bedrooms"] = float(bedrooms)
            except ValueError:
                pass
    if status:
        filters["status"] = status
    if property_type:
        filters["property_type"] = property_type
    if district:
        filters["district"] = district
    if pet_friendly is not None:
        filters["pet_friendly"] = pet_friendly

    count_filters = dict(filters)
    count_filters.pop("status", None)
    if filters:
        candidate_total = db.count_search(broker_id, filters)
        rows = db.search_listings(broker_id, filters,
                                  limit=candidate_total, offset=0)
    else:
        # Keep the unfiltered inventory view aligned with search_listings():
        # deleted records are an audit trail, not mini-app inventory.
        candidate_total = db.count_search(broker_id, {})
        rows = db.search_listings(broker_id, {}, limit=candidate_total,
                                  offset=0)

    if client_id:
        import db.send_rules as send_rules
        row_by_id = {row["id"]: row for row in rows}
        rows = [row_by_id[lid] for lid in send_rules.picker_listing_ids(
            broker_id, client_id) if lid in row_by_id]

    match_args = {"q": q, "min_price": min_price, "max_price": max_price,
                  "min_score": min_score, "furnishing": furnishing,
                  "pet_friendly": pet_friendly, "min_area": min_area}
    matched_rows = [r for r in rows
                    if listing_rules.listing_matches_summary_filters(r, **match_args)]
    # PERF5 13/12: only the page being returned needs its card built; the picker (client_id) titles every
    # row together, so that path still builds all.
    if client_id:
        items = [listing_summary(r, photo_token=photo_token, viewer_id=broker_id) for r in matched_rows]
    else:
        items = None

    if count_filters == filters and not client_id:
        count_rows = rows        # PERF5 13/12: same query as above, decode the rows once
    else:
        count_total = db.count_search(broker_id, count_filters)
        count_rows = db.search_listings(broker_id, count_filters,
                                       limit=count_total, offset=0)
    count_ids = [r["id"] for r in count_rows
                 if listing_rules.listing_matches_summary_filters(r, **match_args)]
    status_counts = db.listing_status_counts(broker_id, listing_ids=count_ids)
    count_id_set = set(count_ids)
    chip_flags = [listing_chip_flags(r) for r in count_rows if r["id"] in count_id_set]
    chip_counts = {"soon": sum(1 for f in chip_flags if f["soon"]),
                   "attn": sum(1 for f in chip_flags if f["attn"])}

    if client_id:
        visible_ids = {item["id"] for item in items}
        label_rows = [row for row in rows if row["id"] in visible_ids]
        labels = listing_rules.picker_labels(label_rows)
        card_titles = listing_rules.picker_card_titles(label_rows)
        for item in items:
            item["title"] = labels[item["id"]]
            item.update(card_titles[item["id"]])
    extra = {}
    if items is None and group:
        # BUNDLEGROUP 14/12 (phương án C): một bài nhiều loại căn = một dòng. Dữ liệu vẫn N tin; chỉ đổi cách xem.
        # `total` + offset/limit đếm DÒNG (để Xem thêm / nạp tiếp khớp), `listing_total` đếm CĂN thật (khớp các chip).
        from db import bundle_groups
        entries = bundle_groups.collapse(matched_rows)
        total = len(entries)
        extra["listing_total"] = len(matched_rows)
        items = [_group_entry(e, photo_token=photo_token, viewer_id=broker_id)
                 for e in entries[offset:offset + limit]]
    elif items is None:
        total = len(matched_rows)
        items = [listing_summary(r, photo_token=photo_token, viewer_id=broker_id)
                 for r in matched_rows[offset:offset + limit]]
    else:
        total = len(items)
        items = items[offset:offset + limit]
    return {"items": items, "total": total,
            "limit": limit, "offset": offset,
            "status_counts": status_counts,
            "status_group_counts": listing_rules.status_group_counts(status_counts),
            "chip_counts": chip_counts,
            "filter_groups": getattr(master_schema, "FILTER_GROUPS", {}), **extra}, 200


def _group_entry(members, *, photo_token=None, viewer_id=None):
    """One list row: a normal listing as before, or a bundle group = the summary of its representative row
    (cheapest open type) + item["group"] {key, ids, n, open_n, from_price_vnd, members: [summary...]}."""
    if len(members) == 1:
        return listing_summary(members[0], photo_token=photo_token, viewer_id=viewer_id)
    from db import bundle_groups
    info = bundle_groups.describe(members)
    summaries = [listing_summary(m, photo_token=photo_token, viewer_id=viewer_id) for m in members]
    item = dict(summaries[members.index(info["rep"])])
    item["soon"] = any(s.get("soon") for s in summaries)
    item["attn"] = any(s.get("attn") for s in summaries)
    # Hàng thông số «tối thiểu+» (Khanh 14/12): số nhỏ nhất trong các loại, thêm «+» khi các loại khác nhau.
    plus = {}
    for field, flag in (("bedrooms", "bed"), ("bathrooms", "bath"), ("area_m2", "area")):
        low, plus[flag] = bundle_groups.spec_min([s.get(field) for s in summaries])   # luật chính (Khanh chốt 14/12): bundle_groups.spec_min
        if low is not None:
            item[field] = low
    if item.get("bedrooms") == 0:
        item["bedroom_label"] = "Studio"   # 0 phòng ngủ = Studio, không «0PN»
    elif isinstance(item.get("bedrooms"), (int, float)):
        item["bedroom_label"] = next(s["bedroom_label"] for s in summaries if s.get("bedrooms") == item["bedrooms"])
    item["land_area_m2"] = item["floor_area_m2"] = None
    item["group"] = {"key": str(members[0]["id"]), "ids": [str(m["id"]) for m in members], "n": len(members),
                     "open_n": info["open_n"], "from_price_vnd": info["from_price_vnd"], "plus": plus,
                     "members": summaries}
    return item


def _tier_refusal_body(refusal):
    """403 body for a db.gate.feature_refusal payload (bot shows text_vi)."""
    return {"error": refusal["kind"], "kind": refusal["kind"],
            "feature": refusal["feature"],
            "required_tier": refusal["required_tier"],
            "error_vi": refusal["text_vi"]}


def _match_cards(client, candidates):
    """Enrich ranked candidates (client_matches items) into the Căn hợp row dicts."""
    import db.send_rules as send_rules
    items = []
    sent_by_id = {
        str(item.get("id")): item.get("sent_at")
        for item in (client.get("sent_listings") or [])
        if isinstance(item, dict) and item.get("id")
    }
    for candidate in candidates:
        row = candidate["listing"]
        item = listing_summary(row)
        item.update({"match_score": candidate["score"],
                     "savings_vnd": max(0, (client.get("budget_max") or 0) -
                                        (item.get("price_vnd") or 0)),
                     "age_days": candidate["freshness"]["age_days"],
                     "freshness_label": candidate["freshness"]["label"],
                     "warning_label": candidate["warning_label"],
                     "sent_at": sent_by_id.get(str(row["id"])),
                     "sent_label_vi": send_rules.sent_label_vi(
                         sent_by_id.get(str(row["id"])))})
        if candidate.get("pet_note_text"):
            item["pet_note"] = candidate["pet_note_text"]
        item["fit_matched"] = candidate.get("fit_matched") or []
        if candidate.get("fit_note_text"):
            item["fit_note"] = candidate["fit_note_text"]
        if candidate.get("over_budget_note"):
            item["over_budget_note"] = candidate["over_budget_note"]
        if candidate.get("floor_note_text"):
            item["floor_note"] = candidate["floor_note_text"]
        if candidate.get("softreq_line"):       # SOFTREQ: answers under the listing
            item["softreq_line"] = candidate["softreq_line"]
        items.append(item)
    card_titles = listing_rules.picker_card_titles([c["listing"] for c in candidates])
    for item in items:
        item.update(card_titles[item["id"]])
    return items


def similar_cards(broker_id, client, limit=5):
    """VIEWINGTIME 1b: up to `limit` homes like the one this client booked, from the broker's own stock,
    minus homes already sent to this client. [] when the client has no source home."""
    seed = client.get("source_listing_id")
    if not seed:
        return []
    sent = {str(i.get("id")) for i in (client.get("sent_listings") or []) if isinstance(i, dict)}
    found = matching.similar_listings(broker_id, seed, limit=limit, exclude_ids=sent)
    return _match_cards(client, found)


def get_client_matches(broker_id, client_id, include_stale=False, limit=30, like=None):
    """Return the shared matcher result, enriched for the mini-app cards.

    ``like`` (VIEWINGTIME 1b): a client without requirements gets homes like that listing instead of the
    empty "needs requirements" result; a client who has requirements ignores it."""
    client = db.get_client(client_id)
    if not client or client.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    # Owner decision 18/10/2026 (plan question 5 = A): automatic matching
    # needs Pro on bot AND web; the bot shows the manual picker instead.
    refusal = gate.feature_refusal(broker_id, "auto_match")
    if refusal:
        return _tier_refusal_body(refusal), 403
    if like and not matching.client_is_matchable(client):
        sent = {str(i.get("id")) for i in (client.get("sent_listings") or []) if isinstance(i, dict)}
        found = matching.similar_listings(broker_id, like, limit=limit, exclude_ids=sent)
        result = {"items": found, "total": len(found), "hidden_draft_count": 0,
                  "hidden_stale_count": 0, "hidden_budget_floor_count": 0}
    else:
        result = matching.client_matches(
            broker_id, client, include_stale=include_stale, limit=limit)
    items = _match_cards(client, result["items"])
    wanted = ("id", "name", "budget_min", "budget_max", "bedrooms", "accepted_bedrooms", "district", "ward", "property_type")
    payload = {"client": {k: client.get(k) for k in wanted}, "items": items,
            "total": result["total"], "include_stale": include_stale,
            "hidden_draft_count": result["hidden_draft_count"],
            "hidden_stale_count": result["hidden_stale_count"],
            "hidden_budget_floor_count": result["hidden_budget_floor_count"],
            "hidden": {"hard": [], "stale": result["hidden_stale_count"]}}
    if result.get("reason"):
        payload["reason"] = result["reason"]
    payload["client"]["area_label"] = client_rules.client_area_label(client)
    payload["client"]["accepted_bedrooms"] = client_rules.client_bedroom_choices(client)
    payload["client"]["bedroom_choice_labels"] = client_rules.bedroom_choice_labels_for_values(payload["client"]["accepted_bedrooms"])
    return payload, 200


def get_client_viewing_listings(broker_id, client_id):
    """Return the exact ordered listing sheet used by the bot picker."""
    client = db.get_client(client_id)
    if not client or client.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    items = []
    rows = []
    for listing_id in viewing_rules.viewing_listing_candidates(broker_id, client_id):
        row = gate.usable_listing(broker_id, listing_id)
        if row and row.get("status") in listing_rules.AVAILABLE_LISTING_STATUSES:
            items.append(listing_summary(row))
            rows.append(row)
    labels = listing_rules.picker_labels(rows)
    card_titles = listing_rules.picker_card_titles(rows)
    for item in items:
        item["title"] = labels[item["id"]]
        item.update(card_titles[item["id"]])
    return {"client": {"id": client_id, "name": client.get("name") or ""},
            "items": items, "total": len(items)}, 200


def set_listing_softreq(broker_id, listing_id, body):
    """POST /api/listing/<id>/softreq {answers: {key: "y"|"n"|"u"}} (SOFTREQ).

    Only the listing's owner writes; anyone else gets the same 404 as an unknown listing."""
    from db import softreq
    answers = (body or {}).get("answers")
    if not isinstance(answers, dict):
        return {"error": "bad_request", "error_vi": "Thiếu câu trả lời."}, 400
    try:
        stored = softreq.set_answers(listing_id, broker_id, answers)
    except softreq.SoftreqError as exc:
        if exc.kind == "not_found":
            return {"error": "not_found"}, 404
        return {"error": exc.kind, "error_vi": "Câu trả lời không hợp lệ."}, 400
    return {"answers": stored}, 200


def get_listing_clients(broker_id, listing_id, limit=20):
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    limit = listing_rules.LISTING_CLIENTS_LIMIT if limit is None else min(
        int(limit), listing_rules.LISTING_CLIENTS_LIMIT)
    result = matching.listing_clients(broker_id, row, limit=limit)
    items = [{"id": candidate["client"]["id"],
              "name": candidate["client"].get("name") or "",
              "status": candidate["client"].get("status"),
              "urgency": candidate["client"].get("urgency"),
              "match_score": candidate["score"],
              "warning_label": candidate["warning_label"],
              "pet_note": candidate.get("pet_note_text"),
              "fit_matched": candidate.get("fit_matched") or [],
              "fit_note": candidate.get("fit_note_text"),
              "over_budget_note": candidate.get("over_budget_note"),
              "floor_note": candidate.get("floor_note_text")}
             for candidate in result["items"]]
    return {"count": result["total"], "total": result["total"],
            "listing": listing_summary(row),
            "items": items, "include_stale": False,
            "hidden_draft_count": result["hidden_draft_count"],
            "hidden_stale_count": result["hidden_stale_count"],
            "hidden_budget_floor_count": result["hidden_budget_floor_count"]}, 200


def get_listing(broker_id, listing_id, *, photo_token=None):
    """GET /api/listing/<id>"""
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    result = listing_detail(row, photo_token=photo_token,
                            viewer_id=broker_id)
    # SRCINFO 13/12: «Nguồn tin» only here, after the owner check; never in listing_detail/summary (/s/, renter, xbroker).
    result["source"] = listing_source(row)
    result["activity"] = listing_rules.listing_activity(broker_id, listing_id)
    from db import rawdesc
    result["can_rewrite_description"] = rawdesc.can_rewrite(broker_id, listing_id)
    return result, 200


def listing_report(broker_id, listing_id, query=None, *, photo_token=None):
    """GET /api/listing/<id>/report?range=7d|30d|all (LISTINGREPORT L3, spec 6.1). Numbers and codes only; the screen builds the
    sentences. Free tier: 200 with Đã gửi / Lượt xem / Liên hệ and `locked`; the other numbers are not computed. Not his -> 404."""
    from db import listing_report as report
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    refusal = gate.feature_refusal(broker_id, "listing_report")
    result = report.listing_report(broker_id, listing_id, (query or {}).get("range"), full=refusal is None)
    if result is None:
        return {"error": "not_found"}, 404
    summary = listing_summary(row, photo_token=photo_token)
    urls = summary.get("photo_urls") or []
    result["listing"] = {"id": row["id"], "title": summary.get("title"), "price_text": summary.get("price"),
                         "photo": urls[0] if urls else "", "status": row.get("status")}
    result["locked"] = _tier_refusal_body(refusal) if refusal else None
    return result, 200


def _broker_page_module():
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import broker_page as bpage
    return bpage


def broker_page_report(broker_id, query=None):
    """GET /api/broker-page/report?range=... (spec 6.2). The page is always the caller's own (no broker id is read from the
    request). Same 402 as GET /api/broker-page when s_stock is locked; no page yet -> 402 no_page (L5: the screen then opens GET /api/broker-page, which creates the page)."""
    from db import listing_report as report
    locked = _broker_page_module()._locked(broker_id)
    if locked:
        return locked, 402
    refusal = gate.feature_refusal(broker_id, "listing_report")
    result = report.page_report(broker_id, (query or {}).get("range"), full=refusal is None)
    if result is None:
        return {"error": "no_page"}, 402
    result["locked"] = _tier_refusal_body(refusal) if refusal else None
    return result, 200


def broker_page_report_listings(broker_id, query=None):
    """GET /api/broker-page/report/listings?range=...&sort=views|contacts|cold (spec 6.3). Premium only (403)."""
    from db import listing_report as report
    locked = _broker_page_module()._locked(broker_id)
    if locked:
        return locked, 402
    refusal = gate.feature_refusal(broker_id, "listing_report")
    if refusal:
        return _tier_refusal_body(refusal), 403
    query = query or {}
    result = report.page_listings(broker_id, query.get("range"), query.get("sort"))
    if result is None:
        return {"error": "no_page"}, 402
    return result, 200


def _broker_ui_lang(broker_id):
    """The mini app language the broker chose (brokers.ui_lang); the share question and its answers use it."""
    try:
        from db.core import get_broker_ui_lang
        return "en" if get_broker_ui_lang(broker_id) == "en" else "vi"
    except Exception:
        return "vi"


def _submitted_listing_ids(broker_id, listing_ids):
    """Only a live (submitted) listing of this broker is asked about: «còn trống» on a draft or a rented home would
    publish it again, so those go on to the old flow and get its refusal."""
    rows = [(item, db.get_listing(item)) for item in listing_ids]
    return [item for item, row in rows
            if row and row.get("broker_id") == broker_id and row.get("status") == "submitted"]


def _availability_question(broker_id, listing_ids):
    """The 422 payload of the share sheet. Every sentence is an approved one (db/availability_text.py)."""
    from db import availability as availability_rules
    from db.availability_text import text as availability_text
    from db.brokers import broker_pronoun
    lang = _broker_ui_lang(broker_id)
    question = availability_rules.share_question(broker_id, listing_ids, lang=lang)
    count = len(question["rented_buttons"])
    # A8 with the number still being sent, for 1..n; with none left the button reads A2.
    question["send_buttons"] = [availability_text("A2", lang)] + [
        availability_text("A8", lang).replace("{n}", str(k)) for k in range(1, count + 1)]
    question["never_done"] = availability_text("S5", lang).replace(
        "{ban}", broker_pronoun(broker_id).capitalize())
    return question


def listing_link(broker_id, listing_id, body=None):
    """POST /api/listing/<id>/link -- thin HTTP adapter for COPYLINK."""
    with _db_reuse_connections():
        return _listing_link(broker_id, listing_id, body)


def _listing_link(broker_id, listing_id, body=None):
    from db import copylink
    body = body if isinstance(body, dict) else {}
    answer = None
    try:
        from db import availability as availability_rules
        mode = availability_rules.share_mode(broker_id)
        answers = body.get("availability")
        answer = answers.get(listing_id) if isinstance(answers, dict) else None
        live = mode != "off" and bool(_submitted_listing_ids(broker_id, [listing_id]))
        if live and (mode == "ask" or answer == "rented"):
            if answer not in ("available", "rented"):
                return {"error": "availability_required", "pending_ids": [listing_id],
                        "question": _availability_question(broker_id, [listing_id])}, 422
            check = availability_rules.confirm_before_share(
                broker_id, [listing_id], [listing_id] if answer == "rented" else (), source="web",
                lang=_broker_ui_lang(broker_id))
            if answer == "rented":
                from db.availability_text import text as availability_text
                return {"error": "all_rented", "error_vi": check["text"] or availability_text(
                    "A11", _broker_ui_lang(broker_id)).replace("{n}", "1")}, 422
        elif live:
            availability_rules.share_auto(broker_id, [listing_id])
    except Exception:
        # Availability is an add-on to copying the link; its failure must not block the old flow.
        __import__("logging").getLogger(__name__).exception("availability link check failed")
        if answer == "rented":
            return {"error": "availability_failed"}, 500    # never link a home the broker just called rented
    lang = body.get("lang") if isinstance(body, dict) else None
    result = copylink.listing_link(broker_id, listing_id, lang=lang)
    if not result.get("ok"):
        refusal = result["refusal"]
        status = {"not_found": 404, "no_public_url": 503}.get(
            refusal.get("kind"), 400)
        return {"error": refusal["kind"],
                "error_vi": refusal["text_vi"]}, status
    return {key: result[key] for key in ("token", "url", "reused", "lang")}, 200


# One edit contract shared with the bot.  Location is accepted through its
# individual web form fields and becomes the bot's friendly ``location`` edit.
EDITABLE_FIELDS = set(listing_rules.EDITABLE_LISTING_FIELDS)


def _expected_value_matches(field, expected, current):
    """Compare a form snapshot with the stored parsed value by field type."""
    expected_empty = (expected is None or expected == "" or
                      expected == "null" or expected == [])
    current_empty = (current is None or current == "" or
                     current == "null" or current == [])
    if expected_empty or current_empty:
        return expected_empty and current_empty
    if field == "price_vnd":
        try:
            parsed_expected = money.parse_price_answer(expected)
            return (parsed_expected is not None and current is not None and
                    float(parsed_expected) == float(current))
        except (TypeError, ValueError):
            return False
    if field in ("electricity_price", "water_price"):
        try:
            return float(expected) == float(current)
        except (TypeError, ValueError):
            return (isinstance(expected, str) and isinstance(current, str) and
                    expected.strip().casefold() == current.strip().casefold())
    if field == "furnishing":
        aliases = {"full": "full", "fully_furnished": "full",
                   "basic": "basic", "semi_furnished": "basic",
                   "empty": "empty", "none": "empty",
                   "unfurnished": "empty"}
        return aliases.get(str(expected).strip().casefold(), str(expected).strip().casefold()) == \
            aliases.get(str(current).strip().casefold(), str(current).strip().casefold())
    spec = master_schema.COMMON_SCHEMA.get(field)
    if spec is None:
        for group in master_schema.TYPE_DETAIL_SCHEMAS.values():
            if field in group:
                spec = group[field]
                break
    if spec and spec[0] == "number":
        try:
            return float(expected) == float(current)
        except (TypeError, ValueError):
            return False
    if isinstance(expected, bool):
        return bool(current) is expected
    if field == "amenities" and isinstance(expected, (list, tuple)) and isinstance(current, (list, tuple)):
        # Amenity chips are a set; their display order is not user data.
        return {str(x).strip() for x in expected} == {str(x).strip() for x in current}
    if current is None:
        return False
    return str(current).strip() == str(expected).strip()


def _web_photo_hashes(broker_id, urls):
    """DUPUPDATE2-L2: (url, dhash, phash) the server stored at upload, by url + broker_id.
    A URL that is not in the table (legacy photo, another broker's upload, external link) is skipped."""
    out = []
    for url in urls:
        codes = db.get_web_photo_hash(url, broker_id)
        if codes:
            out.append((url, codes[0], codes[1]))
    return out


def _photo_hash_map(broker_id, urls):
    """{url: (dhash, phash)} for ``dupupdate``: the codes the server stored at upload."""
    return {url: (dh, ph) for url, dh, ph in _web_photo_hashes(broker_id, urls)}


def _update_old_from_form(broker_id, old_id, fields, entries, urls, accept, choice=None):
    """DUPUPDATE2 L4: the form's "Cập nhật căn cũ" (duplicate_action "update"): the same
    ``update_listing_from_duplicate`` the bot's button runs, with the fields the broker chose
    (None = every changed field). No new home is made. L4b: ``choice`` = the "Sẽ tự thêm"
    ticks (``dupupdate.choice_from_request``)."""
    gone = {"error": "not_found", "error_vi": "Không thấy căn cũ này nữa ạ."}, 404
    old = db.get_listing(old_id)
    if not old or old.get("broker_id") != broker_id or old.get("status") == "deleted":
        return gone
    result = dupupdate.update_listing_from_duplicate(
        broker_id, old_id, parsed=fields, photos=entries,
        photo_hashes=_photo_hash_map(broker_id, urls), source="webapp",
        accept_fields=dupupdate.ALL_CHANGES if accept is None else set(accept),
        **(choice or {}))
    if not result.get("ok"):
        return gone
    fresh = db.get_listing(old_id)
    return {"id": old_id, "status": fresh.get("status"), "updated": result.get("updated") or [],
            "kept": result.get("kept") or [], "photos_added": result.get("photos_added", 0),
            "listing": listing_detail(fresh)}, 200


def _duplicate_conflict(broker_id, duplicate, preview=None):
    """The 409 answer both web saves give when a home looks already listed.

    ``preview`` (DUPUPDATE2 L4): what "update the old home" would do with this form
    (``dupupdate.dup_update_preview``), the same data the bot shows; the compare screen draws it."""
    parsed = (duplicate or {}).get("parsed") or {}
    candidate = {
        "id": duplicate.get("id"),
        "name": listing_rules.listing_display_name(parsed),
        "price_vnd": parsed.get("price_vnd"),
        "district": parsed.get("district"),
        "status": duplicate.get("status"),
        "photo_count": len(list_entries(duplicate)) if duplicate.get("id") else 0,
        "created_at": duplicate.get("created_at"),
    }
    if preview:
        candidate["preview"] = preview
    pronoun = broker_pronoun(broker_id).capitalize()
    return {
        "error": "duplicate_listing",
        "error_vi": (
            "Căn này có vẻ giống một căn đã đăng. "
            f"{pronoun} xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác."
        ),
        "candidates": [candidate],
    }, 409


def _same_post_conflict(broker_id, duplicate):
    """The shared same-post verdict rendered for either web save door."""
    parsed = (duplicate or {}).get("parsed") or {}
    candidate = {
        "id": duplicate.get("id"),
        "name": listing_rules.listing_display_name(parsed),
        "price_vnd": parsed.get("price_vnd"),
        "district": parsed.get("district"),
        "status": duplicate.get("status"),
        "photo_count": len(list_entries(duplicate)) if duplicate.get("id") else 0,
        "created_at": duplicate.get("created_at"),
    }
    pn = broker_pronoun(broker_id)
    return {
        "error": "same_post",
        "error_vi": (f"Bài này {pn.capitalize()} đã đăng thành căn {candidate['name']} rồi. "
                     f"Căn còn trống không {pn}?"),
        "same_post": candidate,
    }, 409


def _queue_default_offer(broker_id, changed_pairs):
    """FORMOFFER: one outbox message offering the fields this save really changed as defaults.
    Read-only on the offers table (the bot marks 'offered' when it sends); never breaks the save."""
    try:
        from db import listing_defaults
        offers = listing_defaults.offer_candidates(
            broker_id, [(n, v) for n, v in changed_pairs if n in listing_defaults.FIELDS])
        if offers:
            db.queue_notification("listing_default_offer",
                                  payload={"broker_id": broker_id, "offers": offers})
    except Exception:
        import logging
        logging.getLogger(__name__).exception("listing_default_offer queue failed")


def update_listing(broker_id, listing_id, fields, expected=None, duplicate_action="ask"):
    """PUT /api/listing/<id>  — fields: {name: value}"""
    from db import listing_history
    with listing_history.change_source("broker_edit", actor_id=broker_id):     # LISTINGHIST
        return _update_listing(broker_id, listing_id, fields, expected, duplicate_action)


def _update_listing(broker_id, listing_id, fields, expected=None, duplicate_action="ask"):
    if not listing_rules.usable_listing(broker_id, listing_id):
        return {"error": "not_found"}, 404
    if duplicate_action not in ("ask", "new"):
        raise db.FieldError("duplicate_action", "not_allowed")
    legacy_urls_key = "photo_" + "urls"
    photo_add_urls = (fields or {}).get("photo_add_urls",
                                        (fields or {}).get(legacy_urls_key))
    unknown = {name for name in (fields or {})
               if name not in (legacy_urls_key, "photo_add_urls") and
               master_schema.FIELD_ALIASES.get(name, name) not in EDITABLE_FIELDS}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(name, "unknown_field")
                                    for name in sorted(unknown)])
    if photo_add_urls is not None:
        if not isinstance(photo_add_urls, list) or not all(
                isinstance(url, str) and photos.is_public_photo_url(url)
                for url in photo_add_urls):
            raise db.FieldError("photos", "invalid")
        # The create form does not submit photos, but any future web photo
        # writer must use this shared cap and reason code.
        # Edit may remove every image (after_delete deliberately keeps the
        # listing status); it still may never exceed the shared maximum.
        if len(list_entries(db.get_listing(listing_id))) + len(photo_add_urls) > 20:
            reason = "too_many"
            return {"error": reason, "reason": reason,
                    "error_vi": photo_rules.REASON_MESSAGES[reason]}, 400
    normalized_fields = {}
    for name, value in (fields or {}).items():
        if name in (legacy_urls_key, "photo_add_urls"):
            continue
        key = master_schema.FIELD_ALIASES.get(name, name)
        if key == "available_from":
            value = listing_rules.normalize_available_from(value)
        normalized_fields[key] = value
    # Validate the complete request before making any change: a bad later
    # value must never leave the listing half-updated.
    from db.listings import _check_parsed_value
    checked = {}
    errors = []
    for name, value in normalized_fields.items():
        if name in EDITABLE_FIELDS and name not in ("description", "private_note", "location", "amenities", "highlights"):
            try:
                checked[name] = _check_parsed_value(name, value)
            except db.FieldError as exc:
                errors.append(exc)
    if normalized_fields.get("ward"):
        # LOCFORM: the ward must belong to the final district (sent value, else the stored one).
        stored_parsed = (db.get_listing(listing_id) or {}).get("parsed") or {}
        final_district = (normalized_fields["district"] if "district" in normalized_fields
                         else stored_parsed.get("district"))
        try:
            location_fields.check_area(final_district or None, normalized_fields["ward"])
        except db.FieldError as exc:
            errors.append(exc)
    if errors:
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    if expected is not None and not isinstance(expected, dict):
        return {"error": "bad_expected",
                "error_vi": f"Dữ liệu đối chiếu không hợp lệ, {broker_pronoun(broker_id)} thử lại nhé."}, 400
    updated = []
    expected = expected or {}
    # The webapp is one process (start-all.ps1); this lock covers the snapshot
    # read, expected comparison and the sole edit_listing_field write loop.
    with _listing_update_lock(listing_id):
        row = db.get_listing(listing_id)
        private_note = (row or {}).get("private_note") or ""
        was_handoff = "[bot_handoff_pending]" in private_note
        parsed = row.get("parsed") or {}
        conflicts = [name for name in normalized_fields
                     if name in expected and not _expected_value_matches(
                         name, expected[name], parsed.get(name))]
        if conflicts:
            return {"error": "conflict", "fields": conflicts,
                    "current": {name: parsed.get(name) for name in conflicts},
                    "error_vi": f"Căn đã được sửa ở nơi khác, {broker_pronoun(broker_id)} tải lại giúp em nhé."}, 409
        post_sync = None
        changed_pairs = []
        # district first: a ward is judged against the district it is saved with
        for name, value in sorted(normalized_fields.items(), key=lambda kv: kv[0] == "ward"):
            if name not in EDITABLE_FIELDS:
                continue
            value = checked.get(name, value)
            if name == "private_note" and was_handoff:
                value = (str(value or "").rstrip() + "\n[bot_handoff_pending]").strip()
            field = "location" if name in ("district", "street", "building_name") else name
            edit_value = {name: value} if field == "location" else value
            if name in listing_rules.REQUIRED_LISTING_FIELDS and name != "photos" and value in (None, "", []):
                return {"error": "missing_info", "field": name, "reason": "required",
                        "error_vi": listing_rules.listing_error_text(name, "required", broker_id=broker_id)}, 400
            old = parsed.get(name)
            if old == value and name != "description":
                continue
            result = listing_rules.edit_listing_field(broker_id, listing_id, field,
                                                      edit_value, source="webapp")
            if not result["ok"]:
                if result["kind"] == "not_found":
                    return {"error": "not_found"}, 404
                return {"error": result["kind"], "field": name,
                        "reason": result.get("reason"),
                        "error_vi": result.get("error_vi") or listing_rules.listing_error_text(name, "required", broker_id=broker_id)}, 400
            if result["kind"] != "unchanged":
                updated.append(name)
                changed_pairs.append((name, value))
            if result.get("post_sync") is not None:
                post_sync = result["post_sync"]
        area_edits = {name for name in normalized_fields if name in ("district", "ward")}
        if area_edits:
            fresh_parsed = dict(db.get_listing(listing_id).get("parsed") or {})
            remaining = [name for name in (fresh_parsed.get("guessed_fields") or [])
                         if name not in area_edits]
            if remaining:
                fresh_parsed["guessed_fields"] = remaining
            else:
                fresh_parsed.pop("guessed_fields", None)
            db.update_listing(listing_id, parsed=fresh_parsed)
    if photo_add_urls:
        entries = list_entries(row)
        for url in photo_add_urls:
            entries = add_entry(entries, web_url=url)
        db.update_listing(listing_id, photos=entries)
        for url, dhash, phash in _web_photo_hashes(broker_id, photo_add_urls):
            db.add_photo_hash(listing_id, url, dhash, phash)
        updated.append("photos")
    _queue_default_offer(broker_id, changed_pairs)
    fresh = db.get_listing(listing_id)
    # The web handoff is an explicit save boundary.  Field edits themselves
    # never publish a draft; once the complete draft is saved, use the same
    # writer as the bot to finish it.
    if fresh and fresh.get("status") in ("draft", "pending_info"):
        from listings import write_core
        missing = write_core._critical_missing(fresh)
        db.update_listing(listing_id, missing_fields=missing)
        if not missing:
            result = write_core.submit_listing(broker_id, listing_id, source="webapp",
                                               duplicate_action=duplicate_action, check_missing=True)
            if result.get("kind") == "debt_overdue":
                body = _debt_overdue_response(broker_id, result)
                body["updated"] = updated
                return body, 402
            if result.get("kind") == "same_post":
                return _same_post_conflict(broker_id, result.get("duplicate") or {})
            if result.get("kind") == "possible_duplicate":
                # Khanh 20/11 ("không hỏi lại"): a duplicate question already OPEN for exactly this pair
                # (this listing, that old home; still open after the DUPFIX2 recheck in db.update_listing)
                # stays the one question: the edit is saved, the draft stays a draft, no second ask (409).
                dup_id = (result.get("duplicate") or {}).get("id")
                asked = dup_id and any(
                    h.get("status") == "open" and dup_id in (h.get("old_ids") or [])
                    for h in dupupdate.list_holds_for_draft(broker_id, listing_id))
                if not asked:
                    return _duplicate_conflict(broker_id, result.get("duplicate") or {})
            fresh = db.get_listing(listing_id)
    if was_handoff and fresh and fresh.get("status") == "submitted":
        clean_note = (fresh.get("private_note") or "").replace("[bot_handoff_pending]", "").strip()
        db.update_listing(listing_id, private_note=clean_note)
        db.queue_notification("web_draft_saved", payload={
            "broker_id": broker_id, "listing_id": listing_id})
    response = {"updated": updated, "listing": listing_detail(fresh)}
    if post_sync is not None:
        response["post_sync"] = post_sync
    if "highlights" in normalized_fields:
        response["notice"] = listing_rules.highlight_repeat_notice(
            (fresh.get("parsed") or {}).get("highlights") if fresh else [])
    return response, 200


def delete_listing_photo(broker_id, listing_id, entry_id):
    """Delete one canonical entry, including its Telegram representation."""
    if not listing_rules.usable_listing(broker_id, listing_id):
        return {"error": "not_found"}, 404
    row = db.get_listing(listing_id)
    result = write_core.delete_listing_photos(broker_id, listing_id, [entry_id], source="web")
    if not result["ok"]:
        return {"error": result["kind"]}, 404
    return {"listing": listing_detail(db.get_listing(listing_id)), "hidden": result["hidden"]}, 200


def create_listing(broker_id, data):
    """POST /api/listings through the shared Telegram submission workflow."""
    data = data or {}
    unknown = set(data) - {"fields", "raw_text", "duplicate_action", "duplicate_of", "accept_fields",
                           "accept_fill", "add_photos"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    fields = data.get("fields")
    if not isinstance(fields, dict):
        raise db.FieldError("fields", "not_an_object")
    raw_text = data.get("raw_text", "")
    if not isinstance(raw_text, str):
        raise db.FieldError("raw_text", "invalid")
    legacy_urls_key = "photo_" + "urls"
    photo_add_urls = fields.get("photo_add_urls", fields.get(legacy_urls_key, []))
    if not isinstance(photo_add_urls, list) or not all(isinstance(url, str) and photos.is_public_photo_url(url) for url in photo_add_urls):
        raise db.FieldError("photos", "invalid")
    ok, reason = photo_rules.can_save(photo_add_urls)
    if not ok:
        return {"error": reason, "reason": reason,
                "error_vi": photo_rules.REASON_MESSAGES[reason]}, 400
    profile_phone = db.get_broker_phone(broker_id) or ""
    required_values = dict(fields)
    if not required_values.get("primary_phone"):
        required_values["primary_phone"] = profile_phone
    allowed_fields = set(master_schema.MASTER_SCHEMA) | set(master_schema.FIELD_ALIASES) | {legacy_urls_key, "photo_add_urls"}
    errors = [db.FieldError(key, "unknown_field") for key in sorted(set(fields) - allowed_fields)]
    errors.extend(
        db.FieldError(field, "required")
        for field in listing_rules.REQUIRED_LISTING_FIELDS
        if field != "photos"
        if required_values.get(field) in (None, "", [])
    )
    normalized = {}
    from db.listings import _check_parsed_value
    for key, value in fields.items():
        if key in (legacy_urls_key, "photo_add_urls"):
            continue
        canonical = master_schema.FIELD_ALIASES.get(key, key)
        if canonical not in master_schema.MASTER_SCHEMA:
            continue
        if canonical == "available_from":
            value = listing_rules.normalize_available_from(value)
        try:
            normalized[canonical] = location_fields.normalize_edit(
                canonical, _check_parsed_value(canonical, value))
        except db.FieldError as exc:
            errors.append(exc)
    if normalized.get("ward"):
        try:
            location_fields.check_area(normalized.get("district"), normalized["ward"])
        except db.FieldError as exc:
            errors.append(exc)
    if errors:
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    action = data.get("duplicate_action", "ask")
    if action not in ("ask", "new", "link", "update"):
        raise db.FieldError("duplicate_action", "not_allowed")
    if action in ("link", "update") and not data.get("duplicate_of"):
        raise db.FieldError("duplicate_of", "required")
    accept = data.get("accept_fields")
    if accept is not None and (action != "update" or not isinstance(accept, list)
                               or not all(isinstance(f, str) for f in accept)):
        raise db.FieldError("accept_fields", "not_allowed")
    # DUPUPDATE2 L4b: the "Sẽ tự thêm" ticks, only with "update"; not sent = fill all + add photos.
    choice = dupupdate.choice_from_request(data)
    if choice is None or (action != "update" and ("accept_fill" in data or "add_photos" in data)):
        raise db.FieldError("accept_fill" if "accept_fill" in data else "add_photos", "not_allowed")
    if action != "update":     # an update adds no home: no cap, no new-home rate limit
        refusal = listing_rules.listing_rate_limit_attempt(broker_id, source="webapp")
        if refusal:
            return ({"error": refusal["kind"], "error_vi": refusal["text_vi"]},
                    429 if refusal["kind"] == "rate_limited" else 403)
    fields = normalized
    if not fields.get("primary_phone"):
        fields["primary_phone"] = profile_phone
    entries = []
    for url in photo_add_urls:
        entries = add_entry(entries, web_url=url)
    if action == "update":
        return _update_old_from_form(broker_id, data["duplicate_of"], fields, entries,
                                     photo_add_urls, accept, choice)
    result = write_core.submit_listing(
        broker_id, raw_text=raw_text, photos=entries, parsed=fields,
        content_hash=utils.content_hash_for_listing(
            [json.dumps(fields, sort_keys=True, ensure_ascii=False)], []),
        source="webapp", duplicate_action=action,
        duplicate_of=data.get("duplicate_of"), lenient=False, check_missing=True,
        photo_hashes=_web_photo_hashes(broker_id, photo_add_urls))
    lid = result["listing_id"]
    if result.get("kind") == "debt_overdue":
        return _debt_overdue_response(broker_id, result), 402
    if result.get("kind") == "same_post":
        duplicate = result.get("duplicate") or {}
        discard_unsubmitted_draft(lid, broker_id)
        return _same_post_conflict(broker_id, duplicate)
    if result.get("kind") == "possible_duplicate":
        duplicate = result.get("duplicate") or {}
        discard_unsubmitted_draft(lid, broker_id)
        preview = None
        if duplicate.get("id") and duplicate.get("broker_id") == broker_id:
            preview = dupupdate.dup_update_preview(
                fields, entries, duplicate["id"],
                photo_hashes=_photo_hash_map(broker_id, photo_add_urls))
        return _duplicate_conflict(broker_id, duplicate, preview)
    listing = db.get_listing(lid)
    score = listing_rules.listing_quality(listing)
    return {"id": lid, "status": listing.get("status"), "quality_score": score,
             "missing_fields": listing.get("missing_fields") or [],
             "photos_deep_link": _photos_deep_link(lid),
             "listing": listing_detail(listing)}, 201


def _debt_overdue_response(broker_id, result):
    """DEBTGATE: the publish gate refused; the draft is kept and the body says why (HTTP 402 at the caller)."""
    from account import debt_text
    from db.deals import debt_grace_days
    return {"error": "debt_overdue", "listing_id": result["listing_id"], "debt": result.get("debt"),
            "grace_days": debt_grace_days(),
            "error_vi": debt_text.c1_text(broker_id, result["debt"])}


def set_status(broker_id, listing_id, status):
    """PUT /api/listing/<id>/status — {status}"""
    result = listing_rules.change_listing_status(broker_id, listing_id, status,
                                                 source="webapp")
    if not result["ok"] and result.get("kind") == "debt_overdue":
        return _debt_overdue_response(broker_id, {**result, "listing_id": listing_id}), 402
    if not result["ok"]:
        return ({"error": "not_found"}, 404) if result["kind"] == "not_found" else (
            {"error": result["kind"], "missing_fields": result.get("missing_fields", []),
             "error_vi": listing_rules.listing_status_refusal_text(result["kind"])}, 400)
    offer = db.deals.offer_deal_after_status(broker_id, status, result.get("kind"))
    # DEAL30 D7 + FLOWFIX-D F16: the same follow-up the bot asks (db.deal_outcome.after_rented_followup):
    # renter candidates AND the still-open viewings of this home.
    return {"status": status, "offer_deal": offer,
            **_rented_followup(broker_id, listing_id, status, result.get("kind"))}, 200


def _rented_followup(broker_id, listing_id, status, result_kind):
    """ask_renter / open_viewings / sentences for a home just marked rented (empty for any other status)."""
    from db import deal_outcome
    return deal_outcome.after_rented_followup(
        broker_id, listing_id, result_kind if status == "rented" else None)


def refresh_listing(broker_id, listing_id, claimed_status, *, _bulk=None):
    """POST /api/listing/<id>/refresh — broker verifies listing status.

    Body: {"status": "available" | "rented"} (Khanh 2026-10-16, revised:
    refresh is NOT 1-tap — broker must confirm real-world verification).
    - "available": bump updated_at, reset freshness age to 0, log claim.
    - "rented": set status to rented, log claim.
    False "available" claims are penalized (-10 profile points each;
    3 strikes -> 7-day propose cooldown).
    """
    # _bulk (BULKCONFIRM): None = normal; {"velocity": bool} = first claim of a batch (counted, carries the one flag);
    # {"velocity": None} = the rest of the batch (logged with source 'bulk', not counted, no velocity check).
    extra = {}
    if _bulk is not None:
        extra = ({"velocity": _bulk["velocity"]} if _bulk["velocity"] is not None
                 else {"check_velocity": False, "log_source": "bulk"})
    result = listing_rules.refresh_listing(broker_id, listing_id, claimed_status,
                                           source="webapp", **extra)
    if not result["ok"]:
        if result["kind"] == "not_found":
            return {"error": "not_found"}, 404
        if result["kind"] == "debt_overdue":
            return _debt_overdue_response(broker_id, {**result, "listing_id": listing_id}), 402
        if result["kind"] == "missing_info":
            return {"error": "missing_info", "missing_fields": result.get("missing_fields", []),
                    "error_vi": listing_rules.listing_status_refusal_text("missing_info", broker_id)}, 400
        return {"error": "invalid_status", "error_vi": "Trạng thái không hợp lệ."}, 400
    if claimed_status == "rented":
        # FLOWFIX-D F16: same follow-up as set_status / the bot (offer_deal, ask_renter, open viewings).
        return {"ok": True, "status": "rented",
                "message_vi": "Đã chuyển sang «Đã thuê».",
                "offer_deal": db.deals.offer_deal_after_status(broker_id, "rented", result.get("kind")),
                **_rented_followup(broker_id, listing_id, "rented", result.get("kind"))}, 200
    return {"ok": True, "status": "available", "age_days": 0.0,
            "freshness_emoji": "🟢", "freshness_label": "Mới",
            "velocity_flagged": result["velocity_warning"],
            "warning_vi": listing_rules.REFRESH_VELOCITY_WARNING}, 200


BULK_STATUS_MAX = 200


def bulk_listing_status(broker_id, ids, action):
    """POST /api/listings/bulk_status {ids, action: available|rented} (BULKCONFIRM 16/12).

    Per id the SAME logic as one listing: available -> refresh_listing (POST /refresh), rented -> set_status
    (PUT /status, followup = _rented_followup). Ownership is checked per id by those functions (usable_listing).
    Returns {"results": [{id, ok, error?, followup?}]}; ids deduplicated, at most BULK_STATUS_MAX."""
    if action not in ("available", "rented"):
        return {"error": "invalid_action"}, 400
    if not isinstance(ids, list) or not ids:
        return {"error": "ids_required"}, 400
    seen, clean = set(), []
    for raw in ids:
        if isinstance(raw, bool) or not isinstance(raw, (str, int)) or not str(raw).strip():
            return {"error": "invalid_ids"}, 400
        lid = str(raw).strip()
        if lid not in seen:
            seen.add(lid)
            clean.append(lid)
    if len(clean) > BULK_STATUS_MAX:
        return {"error": "too_many_ids", "max": BULK_STATUS_MAX}, 400
    results = []
    # «Một lần bấm = một lần đếm»: velocity kiểm MỘT lần trước vòng lặp; claim đầu thành công mang cờ + một thông báo, các căn
    # sau ghi log source 'bulk' (vẫn phạt báo sai, không vào count_recent_refreshes).
    batch_warning = db.check_refresh_velocity(broker_id) if action == "available" else False
    counted = False
    for lid in clean:
        try:
            if action == "available":
                body, code = refresh_listing(broker_id, lid, "available",
                                             _bulk={"velocity": None if counted else bool(batch_warning)})
                if code == 200:
                    counted = True
            else:
                body, code = set_status(broker_id, lid, "rented")
        except Exception:  # one bad row must not sink the rest
            results.append({"id": lid, "ok": False, "error": "server_error"})
            continue
        if code != 200:
            results.append({"id": lid, "ok": False, "error": (body or {}).get("error") or "error", "status": code})
            continue
        item = {"id": lid, "ok": True}
        if action == "rented":
            fu = {k: body.get(k) for k in ("ask_renter", "open_viewings", "ask_renter_text_vi",
                                           "viewings_head_vi", "viewings_ask_vi")}
            if fu["ask_renter"] or fu["open_viewings"]:
                item["followup"] = fu
        results.append(item)
    out = {"results": results}
    if batch_warning and counted:
        out["warning_vi"] = listing_rules.REFRESH_VELOCITY_WARNING
    return out, 200


def get_post(broker_id, listing_id, lang="vi"):
    """GET /api/post/<id>?lang=vi"""
    result = listing_rules.read_post(broker_id, listing_id, lang)
    if not result["ok"]:
        return {"error": result["kind"], "error_vi": result["error_vi"]}, (404 if result["kind"] == "not_found" else 400)
    return {"lang": lang, "text": result["text"], "langs": result["langs"],
            "outdated": result["outdated"],
            "vi_edit_pending": result["vi_edit_pending"],
            "can_use_as_description": result["can_use_as_description"],
            "share_files": _postshare_on(broker_id)}, 200


def _postshare_on(broker_id):
    """FBSHARE 11/12: the client only tries the share-with-photos path when the admin switch names this broker."""
    try:
        from db import postshare
        return postshare.enabled_for(broker_id)
    except Exception:
        return False


def _tg_len(text):
    """Telegram counts caption/message length in UTF-16 code units."""
    return len(str(text or "").encode("utf-16-le")) // 2


def share_photo_path(url):
    """FBSHARE 11/12: a signed /api/namedphoto/ URL served on /api/sharephoto/ (same signature, not counted as a download)."""
    return str(url or "").replace("/api/namedphoto/", "/api/sharephoto/", 1)


def prepare_post_share(broker_id, listing_id, lang, bot_token):
    """POST /api/listing/<id>/post-share-prepared (FBSHARE 11/12): a PreparedInlineMessage of the saved post for
    Telegram chats. Cover photo with the broker's name bar + the post as caption when it fits 1024; a longer post
    goes as text only (a photo caption cannot hold it). Returns {id, kind: photo|text}."""
    from db import postshare
    from webapp import photo_namebar
    if not postshare.enabled_for(broker_id):
        return {"error": "not_enabled"}, 403
    result = listing_rules.read_post(broker_id, listing_id, lang or "vi")
    if not result["ok"]:
        return {"error": result["kind"], "error_vi": result["error_vi"]}, (404 if result["kind"] == "not_found" else 400)
    text = (result.get("text") or "").strip()
    if not text:
        return {"error": "no_post"}, 400
    if _tg_len(text) > postshare.MESSAGE_MAX:
        return {"error": "too_long"}, 400
    items = photo_namebar.listing_items(broker_id, listing_id, bot_token)
    # Telegram fetches the photo itself: absolute https URL on the public host (signed, 30 minutes).
    cover = ("https://" + photo_namebar._host() + share_photo_path(items[0]["url"])) if items else ""
    rid = f"post-{listing_id}-{int(time.time())}"
    if cover and _tg_len(text) <= postshare.CAPTION_MAX:
        inline = {"type": "photo", "id": rid, "photo_url": cover, "thumbnail_url": cover, "caption": text}
        kind = "photo"
    else:
        inline = {"type": "article", "id": rid, "title": text.split("\n", 1)[0][:64] or "TrueNest",
                  "input_message_content": {"message_text": text}}
        if cover:
            inline["thumbnail_url"] = cover
        kind = "text"
    prepared, error = _telegram_api("savePreparedInlineMessage", {
        "user_id": broker_id, "result": inline,
        "allow_user_chats": True, "allow_bot_chats": False,
        "allow_group_chats": True, "allow_channel_chats": True,
    })
    if error == "missing_token":
        return {"error": "telegram_unavailable"}, 503
    if error or not prepared.get("id"):
        return {"error": "telegram_failed"}, 502
    return {"id": prepared["id"], "kind": kind, "photos": len(items)}, 200


def _parse_add(value):
    """"1,4" -> [1, 4]; anything that is not a plain non-negative number is ignored (SEC8 3.5)."""
    out = []
    for part in str(value or "")[:200].split(","):
        part = part.strip()
        if part.isascii() and part.isdigit() and len(part) <= 4 and int(part) not in out:
            out.append(int(part))
    return out[:100]


def preview_post_description(broker_id, listing_id, lang="vi", add=""):
    """GET /api/post/<id>/description-preview?add=1,4 — RAWDESC/SEC8: the AI rewrite from the information lines of
    the source post, not saved. ``dropped`` lists the lines left out (reason, warn, can_add); ``add`` puts some back."""
    from db import rawdesc
    result = rawdesc.preview_rewrite(broker_id, listing_id, add=_parse_add(add))
    if result["ok"]:
        return {"description": result["text"], "dropped": result.get("dropped") or []}, 200
    if result["kind"] == "not_found":
        return {"error": result["kind"], "error_vi": result["error_vi"]}, 404
    return {"error": result["kind"], "error_vi": result["error_vi"],
            "dropped": result.get("dropped") or []}, 400


def confirm_listing_description(broker_id, listing_id, body):
    """POST confirmation adapter; all ownership and optimistic rules live in db.descsrc."""
    from db import descsrc
    text = (body or {}).get("text", "")
    result = descsrc.confirm_description(
        broker_id, listing_id, descsrc.text_hash(text), source="webapp")
    if result.get("ok"):
        out = {"ok": True, "description_view": result["description_view"]}
        warning = result.get("directive_warning")
        price = result.get("price_warning")
        if warning or price:
            from core.utils import get_pronoun
            # M3: the mini app shows directive_warning.text; it now carries the price line too.
            out["directive_warning"] = dict(warning or {"kind": "none", "sentences": []},
                                            text=descsrc.confirm_warning_text(
                                                result, "vi", get_pronoun(broker_id)))
        if price:
            out["price_warning"] = price
        return out, 200
    if result.get("kind") == "not_found":
        return {"error": "not_found"}, 404
    return {"error": "conflict", "description": result.get("description", "")}, 409

def get_post_settings(broker_id):
    from webapp import photo_namebar
    return {"settings": db.get_post_settings(broker_id), "namebar": photo_namebar.settings_extra(broker_id)}, 200

def put_post_settings(broker_id, values):
    from listings.post_template import FieldError
    # NAMEBAR 11/12: only plans with "namebar_nobrand" may turn the TrueNest block off; nothing is saved otherwise.
    if isinstance(values, dict) and values.get("photo_namebar_brand") is False:
        from db import gate
        refusal = gate.feature_refusal(broker_id, "namebar_nobrand")
        if refusal:
            return {"error": "tier_required", "error_vi": refusal["text_vi"], "feature": refusal["feature"],
                    "required_tier": refusal["required_tier"]}, 402
    try:
        return {"settings": db.update_post_settings(broker_id, values)}, 200
    except FieldError as exc:
        return {"error": "invalid_post_settings", "error_vi": exc.reason}, 400


def get_named_photos(broker_id, listing_id, bot_token):
    """GET /api/listing/<id>/named-photos (NAMEBAR 11/12): one signed 30-minute URL per photo."""
    from webapp import photo_namebar
    if not listing_rules.usable_listing(broker_id, listing_id):
        return {"error": "not_found"}, 404
    info = photo_namebar.card_info(broker_id)
    return {"items": photo_namebar.listing_items(broker_id, listing_id, bot_token),
            "style": info["style"], "brand": info["brand"]}, 200


def put_post(broker_id, listing_id, lang, text):
    """PUT /api/post/<id> — {lang, text}"""
    result = listing_rules.save_post_edit(broker_id, listing_id, lang, text)
    if not result["ok"]:
        return {"error": result["kind"], "error_vi": result["error_vi"]}, (404 if result["kind"] == "not_found" else 400)
    sync = {"translated": [], "kept": [], "failed": [], "notice_vi": ""}
    if result["retranslate"]:
        from ai import translate
        sync = translate.retranslate_posts(listing_id, result["retranslate"])
    return {"lang": lang, "langs": db.get_saved_post_langs(listing_id), **sync}, 200


def generate_post(broker_id, listing_id, lang="vi"):
    """POST /api/post/<id>/generate — idempotently persist one post."""
    result = listing_rules.generate_post_for(broker_id, listing_id, lang)
    if not result["ok"]:
        return {"error": result["kind"], "error_vi": result["error_vi"]}, (404 if result["kind"] == "not_found" else 400)
    return {"lang": lang, "text": result["text"], "langs": result["langs"]}, 200


def regenerate_post(broker_id, listing_id, body):
    """POST /api/post/<id>/regenerate; the domain owns all policy."""
    result = listing_rules.regenerate_posts(
        broker_id, listing_id, confirm=body.get("confirm") is True)
    if result["ok"]:
        return {"regenerated": result["regenerated"], "skipped": result["skipped"],
                "failed": result["failed"]}, 200
    if result["kind"] == "not_found":
        return {"error": result["kind"], "error_vi": result["error_vi"]}, 404
    if result["kind"] == "hand_edited":
        return {"error": result["kind"], "error_vi": result["error_vi"],
                "langs": result["langs"]}, 409
    return {"error": result["kind"], "error_vi": result["error_vi"]}, 400


def use_post_as_description(broker_id, listing_id, body):
    """POST /api/post/<id>/use-as-description — removed by RAWDESC (08/11)."""
    return {"error": "removed",
            "error_vi": "Nút này đã bỏ. Dùng nút Viết lại từ tin gốc ở ô Mô tả."}, 400


# ---------------------------------------------------------------- trials

def get_trial(broker_id, feature):
    """GET /api/trial/<feature> — trial status for a paywalled feature."""
    if feature not in db.TRIAL_FEATURES:
        return {"error": "unknown_feature"}, 404
    allowed, remaining = db.check_trial(broker_id, feature)
    return {
        "feature": feature,
        "allowed": allowed,
        "remaining": remaining,  # -1 = unlimited (tier covers it)
        "limit": db.TRIAL_LIMITS[feature],
        "required_tier": db.TRIAL_TIER[feature],
    }, 200


def use_trial(broker_id, feature):
    """POST /api/trial/<feature>/use — consume one trial use."""
    if feature not in db.TRIAL_FEATURES:
        return {"error": "unknown_feature"}, 404
    allowed, remaining = db.check_trial(broker_id, feature)
    if not allowed:
        return {"error": "trial_exhausted",
                "required_tier": db.TRIAL_TIER[feature]}, 402
    if remaining == -1:
        # Tier covers it — no trial consumed.
        return {"feature": feature, "used": db.get_trial_usage(broker_id, feature),
                "remaining": -1, "limit": db.TRIAL_LIMITS[feature]}, 200
    # One UPDATE ... WHERE used < limit: two taps at once cannot both take
    # the last use (17/10: 12 parallel calls all got 200 with check-then-add)
    ok, used = db.consume_trial(broker_id, feature)
    if not ok:
        return {"error": "trial_exhausted",
                "required_tier": db.TRIAL_TIER[feature]}, 402
    left = db.TRIAL_LIMITS[feature] - used
    # Proactive: warn when 1 trial left (Khanh 2026-10-16)
    if left == 1:
        try:
            db.queue_notification(
                "trial_expiring", None,
                {"broker_id": broker_id, "feature": feature, "remaining": 1})
        except Exception:
            pass
    return {"feature": feature, "used": used,
            "remaining": left,
            "limit": db.TRIAL_LIMITS[feature]}, 200


def require_trial(broker_id, feature):
    """Gate helper for paywalled endpoints.

    Returns None when the broker may proceed (tier covers it or trial
    available — the caller should then call use_trial after success).
    Returns (error_dict, 402) when trials are exhausted.
    """
    if feature not in db.TRIAL_FEATURES:
        return {"error": "unknown_feature"}, 404
    allowed, _ = db.check_trial(broker_id, feature)
    if not allowed:
        return {"error": "trial_exhausted",
                "required_tier": db.TRIAL_TIER[feature]}, 402
    return None


# ---------------------------------------------------------------- share pages

def send_listings(broker_id, client_id=None, include_stale=False):
    import db.send_rules as send_rules
    result = send_rules.send_listing_options(
        broker_id, client_id, include_stale=include_stale, include_identity=True)
    if not result.get("ok"):
        refusal = result["refusal"]
        code = 402 if refusal.get("kind") == "tier_required" else (404 if refusal.get("kind") == "not_found" else 400)
        out = {"error": refusal.get("kind"), "error_vi": refusal.get("text_vi", "")}
        if refusal.get("kind") == "tier_required":
            out.update(feature=refusal.get("feature"), required_tier=refusal.get("required_tier"))
        return out, code
    for item in result.get("items", []):
        if not item.get("title"):
            parts = [item.get("bedrooms"), item.get("district"), _fmt_price(item.get("price_vnd"))]
            item["title"] = " · ".join(str(part) for part in parts if part not in (None, "", "—")) or "Căn chưa có tiêu đề"
    authorized = {item.get("id"): db.get_listing(item.get("id"))
                  for item in result.get("items", []) if item.get("id")}
    from db import share as share_rules
    result["items"] = share_rules.annotate_same_building(result.get("items", []), authorized)
    if result.get("client") and client_id:
        client = db.get_client(client_id, broker_id=broker_id)
        choices = client_rules.client_bedroom_choices(client or {})
        result["client"]["accepted_bedrooms"] = choices
        result["client"]["bedroom_choice_labels"] = client_rules.bedroom_choice_labels_for_values(choices)
    return result, 200


def send_clients(broker_id, listing_ids=None):
    import db.send_rules as send_rules
    result = send_rules.send_client_options(
        broker_id, include_needs=True, listing_ids=listing_ids)
    if not result.get("ok"):
        refusal = result["refusal"]
        out = {"error": refusal.get("kind"), "error_vi": refusal.get("text_vi", "")}
        return out, 402 if refusal.get("kind") == "tier_required" else 400
    return result, 200


def send_preview(broker_id, listing_ids, client_id=None, lang=None, template="greet", photo_token=None):
    import db.send_rules as send_rules
    warm_telegram()   # RANUT 08/12: «Gửi» on this screen then reuses a ready Bot API connection
    result = send_rules.preview_send(broker_id, listing_ids, client_id, lang=lang, template=template,
                                    photo_token=photo_token)
    if not result.get("ok"):
        refusal = result["refusal"]
        out = {"error": refusal["kind"], "error_vi": refusal["text_vi"]}
        return out, 402 if refusal["kind"] == "tier_required" else 400
    return {k: result[k] for k in ("text", "lang", "template", "templates",
                                    "max_chars", "text_limit", "listings",
                                    "reminder", "client", "softreq")}, 200


def create_share(broker_id, listing_ids, title="", client_id=None, lang=None,
                 session_token=None, template="greet", text=None,
                 record_send=True, availability=None):
    """Create a public share page and record the send."""
    import db.send_rules as send_rules
    from db import prepared_share
    valid = list(dict.fromkeys(listing_ids or []))
    avail_text = ""
    answers = availability if isinstance(availability, dict) else {}
    rented = []
    try:
        from db import availability as availability_rules
        mode = availability_rules.share_mode(broker_id)
        if mode != "off":
            live = _submitted_listing_ids(broker_id, valid)
            rented = [item for item in live if answers.get(item) == "rented"]
            if mode == "ask":
                pending = [item for item in live if answers.get(item) not in ("available", "rented")]
                if pending:
                    return {"error": "availability_required", "pending_ids": pending,
                            "question": _availability_question(broker_id, live)}, 422
            asked = live if mode == "ask" else rented
            if asked:
                availability_rules.confirm_before_share(
                    broker_id, asked, rented, source="web", lang=_broker_ui_lang(broker_id))
            if mode == "auto":
                availability_rules.share_auto(broker_id, [item for item in live if item not in rented])
    except Exception:
        # AVAIL failures never suppress a share that the old flow could create.
        __import__("logging").getLogger(__name__).exception("availability share check failed")
    if rented:
        # A home the broker called rented never goes out, whatever happened while recording it.
        from db.availability_text import text as availability_text
        total = len(valid)
        valid = [item for item in valid if item not in rented]
        ui_lang = _broker_ui_lang(broker_id)
        if not valid:
            return {"error": "all_rented",
                    "error_vi": availability_text("A11", ui_lang).replace("{n}", str(total))}, 422
        avail_text = availability_text("A10", ui_lang).replace(
            "{k}", str(len(rented))).replace("{m}", str(len(valid)))
        # The composed message and its page still name the rented home: write both again.
        text, session_token = None, None
    import db.send_rules as send_rules
    prepare = send_rules.prepare_send if record_send else prepared_share.prepare_send
    result = prepare(broker_id, valid, client_id, lang=lang,
                     existing_token=session_token,
                     template=template or "greet", text=text,
                     pronoun=__import__("core.utils", fromlist=["x"]).get_pronoun(broker_id))
    if not result.get("ok"):
        refusal = result["refusal"]
        out = {"error": refusal["kind"], "error_vi": refusal["text_vi"],
               "listing_ids": result.get("dropped_listing_ids", [])}
        if refusal["kind"] == "tier_required":
            out.update(feature=refusal["feature"], required_tier=refusal["required_tier"])
        return out, 402 if refusal["kind"] == "tier_required" else 400
    if client_id and record_send:
        send_rules.record_sent_to_client(broker_id, client_id, valid, source="web",
                                         lang=result.get("lang"))
    if not result.get("base_url"):
        send_rules.queue_missing_address_notice(broker_id)
    links = send_rules.share_links(result.get("base_url"), result.get("token"), len(valid))
    out = {"token": result.get("token"), "url": links.get("url"),
           "listing_count": len(valid), "message": result["message"],
           "title": result["title"], "client_name": result.get("client_name")}
    if avail_text:
        out["avail_text"] = avail_text
    if result.get("reminder"):
        out["reminder"] = result["reminder"]
    if links.get("compare_url"):
        out["compare_url"] = links["compare_url"]
    if result.get("notice"):
        out["notice"] = result["notice"]
    try:      # OGIMG 07/12: draw the link-preview card now, in the background (never blocks or fails the link)
        from webapp import share as _share
        _share.prerender_og(result.get("token"))
    except Exception:
        pass
    return out, 200


def get_share_mode(broker_id, lang=None):
    from db import availability as availability_rules
    from db.availability_text import text as availability_text
    from db.brokers import broker_pronoun
    lang = lang or _broker_ui_lang(broker_id)
    mode = availability_rules.share_mode(broker_id)
    return {"mode": mode, "title": availability_text("S1", lang), "options": [
        {"key": "ask", "label": availability_text("S2", lang)},
        {"key": "auto", "label": availability_text("S3", lang),
         "hint": availability_text("S6", lang).replace("{ban}", broker_pronoun(broker_id))},
    ]}, 200


def get_secretary_auto(broker_id):
    """SECEMBER 14/12: Settings > Secretary > auto-ask (the screen waits for an approved 390px mock)."""
    from db import secretary_screen
    return secretary_screen.screen_view(broker_id), 200


def put_secretary_auto(broker_id, body):
    from db import gate, secretary_auto
    refusal = gate.feature_refusal(broker_id, secretary_auto.FEATURE)
    if refusal:
        return dict(refusal, error="tier_required"), 403
    try:
        secretary_auto.set_settings(broker_id, body or {})
    except ValueError as exc:
        return {"error": str(exc)}, 400
    from db import secretary_screen
    return secretary_screen.screen_view(broker_id), 200


def put_share_mode(broker_id, body):
    from db import availability as availability_rules
    try:
        mode = availability_rules.set_share_mode(broker_id, (body or {}).get("mode"))
    except (AttributeError, TypeError, ValueError):
        return {"error": "bad_mode", "reason": "Chế độ chia sẻ không hợp lệ."}, 400
    return {"mode": mode}, 200


_tg_log = __import__("logging").getLogger("webapp.telegram")


# RANUT 08/12: keep-alive connections to the Bot API. urllib opened a new TCP+TLS connection on
# every call; from the VPS a handshake now and then stalls for 5-20 s (packet loss), and that stall
# sat inside «Gửi cho khách» (POST /api/share/prepare 18.8 s on 08/12). A connection kept from an
# earlier call -- or opened in the background while the send-review screen loads -- skips it.
import http.client as _httpclient  # noqa: E402
_TG_HOST = "api.telegram.org"
_TG_TIMEOUT = 10
_TG_IDLE_MAX = 4
_TG_IDLE_TTL = 110.0      # seconds an idle connection is trusted (Telegram keeps it >= 240 s, measured 08/12)
_tg_idle = []             # [(HTTPSConnection, monotonic time it went idle)]
_tg_idle_lock = threading.Lock()
_TG_STALE = (_httpclient.RemoteDisconnected, _httpclient.CannotSendRequest,
             _httpclient.BadStatusLine, BrokenPipeError, ConnectionResetError, ConnectionAbortedError)


def _tg_take():
    """(connection, reused): an idle kept connection if one is fresh enough, else a new one."""
    now = time.monotonic()
    with _tg_idle_lock:
        while _tg_idle:
            conn, idle_since = _tg_idle.pop()
            if now - idle_since < _TG_IDLE_TTL:
                return conn, True
            conn.close()
    return _httpclient.HTTPSConnection(_TG_HOST, timeout=_TG_TIMEOUT), False


def _tg_give(conn):
    with _tg_idle_lock:
        if len(_tg_idle) < _TG_IDLE_MAX:
            _tg_idle.append((conn, time.monotonic()))
            return
    conn.close()


def _tg_post(path, data):
    """POST to the Bot API on a kept connection. (status, body bytes); a 4xx/5xx raises HTTPError
    like urlopen did. A kept connection Telegram already closed is retried once on a new one."""
    for attempt in (0, 1):
        conn, reused = _tg_take()
        try:
            conn.request("POST", path, body=data, headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            body = response.read()
        except _TG_STALE:
            conn.close()
            if reused and attempt == 0:
                continue
            raise
        except BaseException:
            conn.close()
            raise
        if response.will_close:
            conn.close()
        else:
            _tg_give(conn)
        if response.status >= 400:
            raise _urlerror.HTTPError("https://" + _TG_HOST + "/bot…", response.status,
                                      response.reason, response.headers, __import__("io").BytesIO(body))
        return response.status, body


def warm_telegram():
    """Open one Bot API connection in the background when none is kept (the send-review screen
    calls this, so the tap on «Gửi» does not pay the handshake). Never raises, never blocks."""
    if os.environ.get("PYTEST_CURRENT_TEST") and not os.environ.get("TG_WARM_IN_TESTS"):
        return None
    if not (os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("BOT_TOKEN") or getattr(config, "BOT_TOKEN", "")):
        return None
    with _tg_idle_lock:
        if any(time.monotonic() - at < _TG_IDLE_TTL for _, at in _tg_idle):
            return None

    def run():
        conn = _httpclient.HTTPSConnection(_TG_HOST, timeout=_TG_TIMEOUT)
        try:
            conn.connect()
        except OSError:
            conn.close()
            return
        _tg_give(conn)
    thread = threading.Thread(target=run, name="tg-warm", daemon=True)
    thread.start()
    return thread


def _telegram_api(method, payload):
    """Call one Bot API method without exposing the bot token to the client."""
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or
             os.environ.get("BOT_TOKEN") or getattr(config, "BOT_TOKEN", ""))
    if not token:
        return None, "missing_token"
    try:
        _status, raw = _tg_post(f"/bot{token}/{method}", _json.dumps(payload).encode("utf-8"))
        body = _json.loads(raw.decode("utf-8"))
    except _urlerror.HTTPError as exc:
        # Telegram answers 4xx with a JSON description; log it (never the URL, it holds the token).
        try:
            description = _json.loads(exc.read().decode("utf-8")).get("description")
        except (ValueError, OSError, AttributeError):
            description = None
        _tg_log.warning("Telegram %s failed: HTTP %s %s", method, exc.code,
                        description or "(no description)")
        return None, "telegram_failed"
    except (_urlerror.URLError, TimeoutError, ValueError, OSError, _httpclient.HTTPException) as exc:
        _tg_log.warning("Telegram %s failed: %s", method, type(exc).__name__)
        return None, "telegram_failed"
    if not body.get("ok"):
        _tg_log.warning("Telegram %s failed: %s", method,
                        body.get("description") or "(no description)")
        return None, "telegram_failed"
    return body.get("result") or {}, None


def _public_photo_url(url):
    """Telegram fetches photo_url itself: a stored '/media/..' path must become absolute."""
    if not url:
        return ""
    if url.startswith(("https://", "http://")):
        return url
    if url.startswith("/"):
        import db.send_rules as send_rules
        base = send_rules.public_base_url()
        return base + url if base else ""
    return ""


def prepare_share(broker_id, listing_ids, title="", client_id=None, lang=None,
                  session_token=None, availability=None):
    """Create a just-in-time PreparedInlineMessage for Telegram 8+ clients."""
    created, status = create_share(broker_id, listing_ids, title=title,
                                   client_id=client_id, lang=lang,
                                   session_token=session_token,
                                   record_send=False, availability=availability)
    if status != 200:
        return created, status
    token = created.get("token")
    url = created.get("url") or ""
    answers = availability if isinstance(availability, dict) else {}
    rows = [db.get_listing(lid) for lid in dict.fromkeys(listing_ids or [])
            if not (created.get("avail_text") and answers.get(lid) == "rented")]
    row = next((item for item in rows if item and item.get("broker_id") == broker_id), None)
    if not row or not token or not url:
        return {"error": "not_found"}, 404
    entries = list_entries(row)
    first_photo = next((u for u in (_public_photo_url(web_url(entry)) for entry in entries)
                        if u), "")
    parsed = master_schema.normalize_parsed(row.get("parsed") or {})
    price = _fmt_price(parsed.get("price_vnd")) or "Liên hệ để biết giá"
    result = {
        "type": "photo" if first_photo else "article",
        "id": f"share-{token}",
        "title": created.get("title") or _title(parsed),
        "description": price,
        "caption": f"{created.get('title') or _title(parsed)} · {price}",
        "reply_markup": {"inline_keyboard": [[{"text": "Mở căn", "url": url}]]},
    }
    if first_photo:
        result.update(photo_url=first_photo, thumbnail_url=first_photo)
    else:
        result["input_message_content"] = {"message_text": f"{result['title']}\n{price}\n{url}"}
    prepared, error = _telegram_api("savePreparedInlineMessage", {
        "user_id": broker_id, "result": result,
        "allow_user_chats": True, "allow_bot_chats": False,
        "allow_group_chats": True, "allow_channel_chats": False,
    })
    if error == "missing_token":
        return {"error": "telegram_unavailable", "url": url}, 503
    if error or not prepared.get("id"):
        return {"error": "telegram_failed", "url": url}, 502
    out = {"id": prepared["id"], "url": url, "token": token,
           "client_name": created.get("client_name"),
           "expires_at": prepared.get("expiration_date")}
    if created.get("avail_text"):
        out["avail_text"] = created["avail_text"]
    return out, 200


def confirm_prepared_share(broker_id, token):
    """Record a Telegram prepared share only after shareMessage succeeds."""
    from db import prepared_share
    result = prepared_share.confirm_send(broker_id, token)
    if not result.get("ok"):
        kind = result.get("kind", "not_found")
        if kind == "not_prepared":
            return {"error": kind,
                    "error_vi": "Lần gửi này không dùng hộp chia sẻ Telegram."}, 409
        return {"error": kind}, 404
    return {"confirmed": True, "changed": result.get("changed", False),
            "client_name": result.get("client_name")}, 200


def list_shares(broker_id, client_id=None):
    """GET /api/shares — broker's share pages with views + bookings."""
    if client_id:
        client = db.get_client(client_id)
        if not client or client.get("broker_id") != broker_id:
            return {"error": "not_found"}, 404
    out = []
    import db.send_rules as send_rules
    for item in send_rules.share_list(broker_id, client_id=client_id):
        p = item["page"]
        out.append({
            "token": p["token"],
            "title": p["title"],
            "client_id": p["client_id"],
            "listing_count": len(p["listing_ids"]),
            "view_count": item["views"], "booking_count": item["bookings"],
            "client_name": p.get("client_name") or None,
            "created_at": p["created_at"],
            "expires_at": p["expires_at"],
            "cancelled": item["cancelled"], "expired": item["expired"],
        })
    return {"shares": out}, 200


def cancel_share(broker_id, token):
    import db.send_rules as send_rules
    if not send_rules.cancel_share(broker_id, token):
        return {"error": "not_found"}, 404
    return {"cancelled": True}, 200


def get_share(broker_id, token, *, photo_token=None):
    page = db.share_detail(broker_id, token)
    if not page:
        return {"error": "not_found"}, 404
    listings = []
    for lid in page["listing_ids"]:
        row = db.get_listing(lid)
        if row and row.get("broker_id") == broker_id:
            listings.append(listing_summary(row, photo_token=photo_token, viewer_id=broker_id))
    return {"token": token, "title": page.get("title") or "",
            "client": ({"id": page["client_id"], "name": page.get("client_name") or ""}
                       if page.get("client_id") else None),
            "listings": listings, "view_count": page.get("view_count") or 0,
            "created_at": page.get("created_at"), "expires_at": page.get("expires_at"),
            "active": not bool(page.get("cancelled_at")) and page.get("expires_at", 0) > __import__('time').time(),
            "bookings": page["bookings"]}, 200


def list_share_bookings(broker_id):
    out = []
    for booking in db.broker_share_bookings(broker_id):
        p = booking.pop("listing_parsed")
        out.append({"id": booking["id"], "token": booking["token"],
                    "link": f"{config.WEBAPP_URL.rstrip('/')}/s/{booking['token']}",
                    "listing_id": booking.get("listing_id"), "listing_title": _title(p),
                    "name": booking.get("name") or "", "phone": booking.get("phone") or "",
                    "phone_hidden": bool(booking.get("phone_hidden")),
                    "contact_channel": booking.get("contact_channel") or "call",
                    "preferred_date": booking.get("preferred_date") or "", "note": booking.get("note") or "",
                    "created_at": booking.get("created_at"), "share_view_count": booking.get("view_count") or 0})
    return {"items": out}, 200


# ---------------------------------------------------------------- propose flow

def freshness_info(row, now=None):
    """(age_days, emoji, label, multiplier, tier) for a listing row.

    Age is measured from confirmed_at (the broker's last "still available"
    confirmation; a price or photo edit does not count), falling back to
    updated_at/created_at.  Tiers and the stale cutoff come from the shared
    rule ``db.matching.freshness`` (stale only when age > STALE_AFTER_DAYS),
    so exactly 60.0 days is still "Rất cũ" on bot and web alike.
    """
    import time
    now = now if now is not None else time.time()
    ts = db.confirmed_ts(row) or now
    age_days = max(0.0, (now - ts) / 86400)
    fresh = matching.freshness(row, now)
    return (age_days, fresh["emoji"], fresh["label"], fresh["multiplier"],
            "stale" if fresh["stale"] else "fresh")


def get_propose(broker_id, request_id):
    """GET /api/propose/<request_id> — broker's propose view data.

    Returns request info, slot status, and own inventory scored by match.
    """
    import time

    req = db.get_propose_request(request_id)
    if not req:
        return {"error": "not_found"}, 404
    from db import renter
    hold_on_submit = req.get("broker_id") == renter.PLATFORM_BROKER_ID

    upfront_refusal = xmatch.propose_refusal(broker_id, req, [])
    if upfront_refusal and upfront_refusal["kind"] in ("closed", "expired", "debt", "banned", "full", "terms"):
        kind = upfront_refusal["kind"]
        error, status = {"closed": ("closed", 410), "expired": ("closed", 410),
                         "debt": ("debt", 403), "terms": ("terms_required", 403), "banned": ("propose_cooldown", 403),
                         "full": ("full", 410)}[kind]
        return {"error": error, "kind": kind,
                "error_vi": upfront_refusal["text_vi"]}, status

    now = db._now()
    is_x2 = db.xbroker.is_xbroker_request(request_id)
    # Each held slot has its own 60 minutes (X10): expires_at is THIS
    # broker's slot expiry while it holds an unsent old-style slot. XBROKER2
    # has no hold deadline, so its expiry is always None.
    slot_row = db.get_match_response(request_id, broker_id)
    has_slot = slot_row is not None
    expires_at = xmatch.propose_slot_expires_at(
        slot_row, no_hold=hold_on_submit or is_x2)
    is_open = xmatch.request_open(req, now)
    slot_expired = bool(expires_at is not None and now >= expires_at)
    expired = (not is_open) or slot_expired
    slot_minutes_left = (max(0, int((expires_at - now) // 60))
                         if expires_at is not None else None)
    existing = db.get_propose_response(request_id, broker_id)
    already_submitted = existing["listing_ids"] if existing else []
    x2_info = None
    if is_x2:
        proposed_total = db.xbroker._proposed_total(request_id)
        x2_info = {"cap": db.xbroker.XBROKER_MAX_LISTINGS_PER_REQUEST,
                   "proposed_total": proposed_total,
                   "mine": len(already_submitted),
                   "days_left": max(0, int(-(-(
                       (req.get("created_at") or now)
                       + db.xbroker.XBROKER_EXPIRE_DAYS * 86400 - now) // 86400)))}

    # SEC1 5: the request owner sees everything; a broker holding a slot sees the
    # criteria and the text with phones, @usernames and links masked; anyone else
    # (xbroker broadcast, no slot yet) sees only the public criteria and no free text.
    is_owner = req.get("broker_id") == broker_id
    if hold_on_submit or not (is_owner or has_slot):
        criteria = xmatch.public_request_criteria(req)
    else:
        criteria = xmatch.request_criteria(req)
        if not is_owner:
            # ANTICLONE 06/12: the slot holder gets the text only through raw_text (phones/links masked below);
            # request_criteria also carries the unmasked requirements_raw and the owner's ids.
            criteria = {k: v for k, v in criteria.items() if k not in ("requirements_raw", "id", "broker_id")}
    raw_text = req.get("requirements_raw") or ""
    if hold_on_submit or not (is_owner or has_slot):
        raw_text = ""
    elif not is_owner:
        from ai import translate
        from db.descsrc import clean_public_text
        raw_text = clean_public_text(translate.strip_phone_numbers(raw_text))
    result = xmatch.request_matching_listings(
        req, responder_broker_id=broker_id, limit=30, include_invited_near=True)
    priority = None
    priority_state = {"phase": "open", "window_ends_at": None}
    priority_block = None
    if hold_on_submit:
        from db import lead_priority
        priority = lead_priority.broker_priority(broker_id, req, now)
        priority_state = lead_priority.round_state(request_id, now)
        priority_block = {
            "locked": (priority_state["has_window"] is True
                       and priority_state["phase"] == "priority"
                       and not priority["qualifying_ids"]),
            "until": priority_state["window_ends_at"],
            "best_score": priority["best_score"],
            "missing": priority["missing"],
            "text_vi": lead_priority.priority_note(
                broker_id, req, now, state=priority_state),
        }
    scored = []
    from db import softreq
    softreq_keys = softreq.request_keys(req)
    for candidate in result["items"]:
        r = candidate["listing"]
        p = master_schema.normalize_parsed(r.get("parsed") or {})
        photo_count = listing_rules.listing_photo_count(r)
        qs, missing_detailed, potential = master_schema.quality_breakdown(
            p, photo_count)
        item = listing_summary(r)
        item["match_score"] = candidate["score"]
        item["quality_score"] = qs
        item["age_days"] = candidate["freshness"]["age_days"]
        item["freshness_emoji"] = candidate["freshness"]["emoji"]
        item["freshness_label"] = candidate["freshness"]["label"]
        item["freshness_mult"] = candidate["freshness"]["multiplier"]
        item["warning_label"] = candidate["warning_label"]
        if candidate.get("pet_note_text"):
            item["pet_note"] = candidate["pet_note_text"]
        if softreq_keys:        # SOFTREQ: the block asked in the mini app; fixed labels only
            item["softreq"] = softreq.listing_block(r["id"], softreq_keys)
        # Detailed quality info for improvement suggestions (Khanh 2026-10-16)
        item["quality_missing"] = [
            {"label": label, "weight": w} for label, w in missing_detailed
        ]
        item["potential_score"] = potential
        scored.append(item)
    # Releasing is an explicit POST action.  Keep slot_released for clients
    # that already consume this response shape; a GET never changes it.
    can_release = bool(has_slot and not already_submitted and not scored
                       and not expired)

    return {
        "request": {
            "id": request_id,
            "summary": req.get("requirements_summary") or "",
            "requirements": criteria,
            "requirements_raw": raw_text,
            "urgency": req.get("urgency") or "normal",
            "expires_at": expires_at,
            "expired": expired,
            "open": is_open,
            "status": req.get("status"),
        },
        "has_slot": has_slot,
        "slot_expires_at": expires_at,
        "slot_minutes_left": slot_minutes_left,
        "slot_expired": slot_expired,
        "slot_released": False,
        "can_release": can_release,
        "propose_cooldown_until": db.get_refresh_cooldown(broker_id),
        "already_submitted": already_submitted,
        "listings": scored,
        "failed_summary": {"stale": {
            "count": result["hidden_stale_count"], "label": "Quá cũ (>60 ngày)"
        }} if result["hidden_stale_count"] else {},
        "stale_count": result["hidden_stale_count"],
        "stale_ids": result["hidden_stale_ids"],
        "total": result["total"], "include_stale": False,
        "hidden_draft_count": result["hidden_draft_count"],
        "hidden_stale_count": result["hidden_stale_count"],
        "hidden_budget_floor_count": result["hidden_budget_floor_count"],
        "max_listings": (db.xbroker.XBROKER_MAX_PER_BROKER if is_x2
                         else db.PROPOSE_MAX_LISTINGS),
        "x2": is_x2,
        "x2_info": x2_info,
        "hold_on_submit": hold_on_submit,
        # ADMINBROKERS lượt 3: «Không có căn hợp» only for a broker who was sent this TrueNest lead
        "can_decline": db.lead_decline.can_decline(request_id, broker_id),
        "declined": db.lead_decline.is_declined(request_id, broker_id),
        "priority": priority_block,
        "preselect_ids": ([item["id"] for item in scored[:db.PROPOSE_MAX_LISTINGS]
                           if priority_state["has_window"] is not True
                           or priority_state["phase"] != "priority"
                           or item["id"] in priority["qualifying_ids"]]
                          if hold_on_submit and not already_submitted else []),
    }, 200


def decline_lead(broker_id, request_id):
    """POST /api/propose/<request_id>/decline - «Không có căn hợp», same function as the bot button
    (renter.feat_renter_dispatch.nofit_cb). The renter is told nothing."""
    result = db.lead_decline.decline(request_id, broker_id)
    if not result.get("ok"):
        return {"error": "not_lead", "error_vi": f"Yêu cầu này không gửi cho {broker_pronoun(broker_id)}."}, 404
    return {"ok": True, "already": bool(result.get("already")),
            "text_vi": db.lead_decline.done_text(broker_id)}, 200


def release_propose_slot(broker_id, request_id):
    """POST /api/propose/<request_id>/release — release an empty held slot."""
    data, code = get_propose(broker_id, request_id)
    if code != 200:
        return data, code
    if not data["can_release"]:
        return {"released": False}, 200

    if not db.release_empty_slot(request_id, broker_id):
        return {"released": False}, 200

    req = db.get_propose_request(request_id)
    db.queue_notification(
        "slot_reopened",
        request_id=request_id,
        payload={
            "summary": req.get("requirements_summary") or "",
            "released_broker_id": broker_id,
        },
    )
    return {"released": True}, 200


XBROKER_LIST_LIMIT = 20

# Same reason codes as the bot (db.post_xbroker_request); only the HTTP code is web's.
_XPOST_STATUS = {"client_not_found": 404, "not_matchable": 422,
                 "trial_exhausted": 403, "low_urgency": 422,
                 "already_open": 409, "daily_limit": 429,
                 "weekly_limit": 429, "cooldown": 429}


def post_client_xbroker(broker_id, client_id):
    """POST /api/clients/<id>/xbroker - the mini app's "Đăng tìm liên môi giới".

    Calls db.post_xbroker_request, the same function as the bot button
    (client:xpost:<id>); ownership is checked there, on the server."""
    result = db.post_xbroker_request(broker_id, client_id, "web")
    if result["ok"]:
        out = {"ok": True, "request_id": result["request_id"],
               "notified_count": result["notified_count"],
               "no_recipients": bool(result.get("no_recipients"))}
        if out["no_recipients"]:      # XBROKER3: same sentence as the bot
            out["message_vi"] = db.xbroker.NO_RECIPIENTS_TEXT_VI
        return out, 200
    reason = result["reason"]
    return {"error": reason, "reason": reason, "info": result.get("info") or {},
            "error_vi": db.xbroker.refusal_text_vi(
                result, broker_pronoun(broker_id))}, _XPOST_STATUS.get(reason, 400)


def get_xbroker_requests(broker_id):
    """GET /api/xbroker — open broadcast requests needing cross-broker help.

    Trial-gated: uses the existing xbroker_match trial (3 free → Max).
    """
    trial_ok, remaining = db.check_trial(broker_id, "xbroker_match")
    # One reader for this list and the home count (X7, X8, X9, H3): open by
    # status, not own, not already answered, fewer than 3 slots taken.
    # XBROKER2 R2B: db.xbroker.open_requests_for keeps an XBROKER2 row only when
    # this broker has a matching listing (or already answered) and adds x2 fields.
    reqs = db.xbroker.open_requests_for(broker_id, limit=XBROKER_LIST_LIMIT)
    items = []
    for r in reqs:
        items.append({
            "x2": bool(r.get("x2")),
            "match_count": r.get("match_count"),
            "my_count": r.get("my_count"),
            "seen_at": r.get("seen_at"),
            "seen_label": (db.xbroker.seen_label_vi(r.get("seen_at"))
                           if r.get("x2") and r.get("my_count") else ""),
            "proposed_total": r.get("proposed_total"),
            "cap": r.get("cap"),
            "days_left": r.get("days_left"),
            "id": r["id"],
            "summary": r.get("requirements_summary") or "",
            "urgency": r.get("urgency") or "normal",
            "response_count": r.get("response_count", 0),
            "max_responders": db.MAX_RESPONDERS,
            "created_at": r.get("created_at"),
            "budget_max": r.get("budget_max"),
            "bedrooms": r.get("bedrooms"),
            "district": r.get("district"),
            "has_slot": r["has_slot"],
            "slot_minutes_left": r["slot_minutes_left"],
            "answered": r["answered"],
        })
    return {
        "requests": items,
        "trial": {"allowed": trial_ok, "remaining": remaining,
                  "required_tier": "premium", "upgrade_text": "Nâng gói Premium"},
    }, 200


def hold_xbroker_slot(broker_id, request_id):
    """POST /api/xbroker/<request>/hold via the bot's shared slot owner."""
    result = xmatch.hold_slot(request_id, broker_id)
    kind = result["kind"]
    if kind in ("held", "already", "full"):
        return result, 200
    status = 410 if kind in ("closed", "expired") else 403
    return {"error": kind, "kind": kind,
            "error_vi": result.get("text_vi", "")}, status


def submit_propose(broker_id, request_id, listing_ids, availability=None):
    """POST /api/propose/<request_id> — save broker's proposed listings.

    Refusals come from the shared db.match.propose_refusal (same kinds as
    the bot's hold_slot): closed / expired 410, debt / banned 403, no_slot
    403, slot_expired 410 ("expired", the slot's own 60 minutes), stale 422.
    The first submission queues propose_submitted: the bot tells the
    requester (X6)."""
    req = db.get_propose_request(request_id)
    if not req:
        return {"error": "not_found"}, 404
    if not isinstance(listing_ids, list):
        return {"error": "bad_request"}, 400
    # Deduplicate, preserve order, cap at max
    seen = set()
    listing_ids = [lid for lid in listing_ids
                   if not (lid in seen or seen.add(lid))]
    listing_ids = listing_ids[:db.PROPOSE_MAX_LISTINGS]

    refusal = xmatch.propose_refusal(broker_id, req, listing_ids)
    if refusal:
        kind = refusal["kind"]
        error, status = {
            "closed": ("closed", 410), "expired": ("closed", 410),
            "debt": ("debt", 403), "banned": ("propose_cooldown", 403), "terms": ("terms_required", 403),
            "no_slot": ("no_slot", 403), "slot_expired": ("expired", 410),
            "stale": ("stale", 422), "full": ("full", 410),
            "priority_window": ("priority_window", 403),
            "priority_listing": ("priority_listing", 422),
            "request_full": ("request_full", 409), "broker_cap": ("broker_cap", 422),
            "confirmed_locked": ("confirmed_locked", 409),
        }[kind]
        return {"error": error, "kind": kind,
                "error_vi": refusal["text_vi"]}, status

    # Validate ownership
    valid = []
    for lid in listing_ids:
        row = db.get_listing(lid)
        if row and row.get("broker_id") == broker_id:
            valid.append(lid)

    # Recompute the complete shared candidate set server-side: frontend
    # filtering is bypassable, and stored scores must exactly be shown scores.
    candidates = xmatch.request_matching_listings(
        req, responder_broker_id=broker_id, limit=None, include_invited_near=True)
    candidates_by_id = {item["listing"]["id"]: item
                        for item in candidates["items"]}
    valid = [lid for lid in valid if lid in candidates_by_id]
    if not valid:
        return {"error": "no_eligible",
                "error_vi": "Không có tin nào đạt tiêu chí cứng của lead."}, 422

    scores = {lid: candidates_by_id[lid]["score"] for lid in valid}

    # XBROKER2 R2B: before EVERY send the broker confirms each listing is still
    # free (db.xbroker.confirm_available_before_send, the one function for bot
    # and web). "rented" -> the listing is marked rented and not sent.
    rented_ids = []
    if db.xbroker.is_xbroker_request(request_id):
        conf = db.xbroker.confirm_available_before_send(
            broker_id, valid, availability, source="webapp")
        if not conf["ok"]:
            return {"error": conf["reason"], "kind": conf["reason"],
                    "pending_ids": conf["pending"],
                    "error_vi": conf["text_vi"]}, 422
        rented_ids = conf["rented"]
        valid = conf["sendable"]
        if not valid:
            return {"error": "all_rented", "kind": "all_rented",
                    "rented_ids": rented_ids,
                    "error_vi": "Các căn này đã chuyển sang Đã thuê nên chưa gửi được ạ."}, 422
        scores = {lid: scores[lid] for lid in valid}

    from db import renter
    hold_on_submit = req.get("broker_id") == renter.PLATFORM_BROKER_ID
    slot_taken = False
    if hold_on_submit:
        slot_result = xmatch.take_slot_on_submit(request_id, broker_id)
        if slot_result.get("kind") not in ("held", "already"):
            kind = slot_result.get("kind", "full")
            error = "closed" if kind in ("closed", "expired") else kind
            status = 410 if kind in ("closed", "expired", "full") else 403
            return {"error": error, "kind": kind,
                    "error_vi": slot_result.get("text_vi", "")}, status
        slot_taken = slot_result.get("kind") == "held"

    trial_result = xmatch.consume_first_proposal_trial(request_id, broker_id)
    if trial_result["kind"] != "ok":
        return {"error": trial_result["kind"], "kind": trial_result["kind"],
                "error_vi": trial_result["text_vi"]}, 403
    first = trial_result["first"]
    if trial_result["kind"] == "legacy":
        from db import renter
        if req.get("broker_id") != renter.PLATFORM_BROKER_ID:
            allowed, remaining = db.check_trial(broker_id, "xbroker_match")
            if not allowed:
                return {"error": "trial_exhausted", "kind": "trial_exhausted",
                        "error_vi": "Đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé."}, 403
            if remaining != -1:
                ok, _used = db.consume_trial(broker_id, "xbroker_match")
                if not ok:
                    return {"error": "trial_exhausted", "kind": "trial_exhausted",
                            "error_vi": "Đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé."}, 403
                consumed = True
    try:
        db.save_propose_response(request_id, broker_id, valid, scores)
    except Exception:
        xmatch.refund_first_proposal_trial(broker_id, trial_result["consumed"])
        if hold_on_submit and slot_taken:
            db.release_empty_slot(request_id, broker_id)
        raise
    if first:
        # n = proposals sent so far, frozen now: the bot's old 1/3, 2/3,
        # full-summary sequence even when one tick drains several rows.
        db.queue_notification("propose_submitted", request_id=request_id,
                              payload={"responder_broker_id": broker_id,
                                       "n": xmatch.count_submitted_responses(
                                           request_id)})
    return {"ok": True, "submitted_count": len(valid),
            "submitted_ids": valid, "rented_ids": rented_ids}, 200


# ------------------------------------------------ XBROKER2 2C: the poster's board
# Every rule is in db.xbroker_confirm (bot = web); this layer only shapes JSON.
# Body keys are proposed_id / proposed_ids on purpose: listing_id(s) would be
# ownership-checked as the caller's own listings (they belong to other brokers).
_XC_STATUS = {"not_found": 404, "closed": 410, "expired": 410, "not_proposed": 409,
              "listing_rented": 409, "already_confirmed": 409, "nothing_selected": 422}


def _xc_reply(res, **extra):
    if res["ok"]:
        return dict({"ok": True, "listing_ids": res.get("listing_ids") or []}, **extra), 200
    return {"error": res["reason"], "kind": res["reason"], "error_vi": res["text_vi"],
            "listing_ids": res.get("listing_ids") or []}, _XC_STATUS.get(res["reason"], 400)


def _xc_item(row, open_contacts):
    """One proposed listing for the poster. The house number (street prefix) and the
    unit_number NEVER leave the server (XB2NOADDR, Khanh 18/11): confirming opens the
    phone of the broker who posted the listing, nothing about the address."""
    listing = row["listing"]
    p = master_schema.normalize_parsed(listing.get("parsed") or {})
    s = listing_summary(listing)
    full = (listing_detail(
        listing, photo_token=config.BOT_TOKEN,
        viewer_id=listing.get("broker_id"))
        if listing.get("broker_id") is not None else s)
    from db import descsrc
    detail_keys = (
        "amenities", "highlights", "floor_number", "balcony_direction",
        "view_labels", "view", "min_lease_months", "electricity_price",
        "water_price", "electricity_unit", "water_unit", "management_fee",
        "property_type", "furnishing", "pet_policy", "deposit_months",
        "available_from", "bedrooms", "bathrooms", "area_m2",
        "bedroom_label", "price", "price_vnd", "labels", "availability",
        "market",
    )
    detail = {key: full.get(key) for key in detail_keys if key in full}
    detail["photos"] = [
        (entry.get("web_url") or entry.get("thumbnail") or
         "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E")
        for entry in (full.get("photos") or [])
        if isinstance(entry, dict)
    ]
    detail["description"] = descsrc.strip_phones(full.get("description") or "")
    opened = bool(row["confirmed"])     # per listing (Khanh 18/11 popup); the broker's phone opens with the first one
    public_street = db.xbroker_confirm.mask_street(p.get("street"))
    # the display name embeds the street: build it from the street the poster may see
    title = _title(dict(p, street=public_street, unit_number=None))
    photo = next((e.get("thumbnail") or e.get("web_url") for e in (s.get("photos") or [])
                  if e.get("thumbnail") or e.get("web_url")), None)
    item = {
        "id": row["listing_id"], "label": row["label"], "score": row["score"],
        "shortlisted": row["shortlisted"], "skipped": row["skipped"],
        "confirmed": row["confirmed"], "rented": row["rented"], "status": listing.get("status"),
        "title": title, "price": s["price"], "price_vnd": s["price_vnd"],
        "bedroom_label": s["bedroom_label"], "bedrooms": s["bedrooms"],
        "area_m2": s["area_m2"], "bathrooms": s["bathrooms"],
        "district": s["district"], "ward": s["ward"], "availability": s["availability"],
        "furnishing": s["furnishing"], "pet_policy": s["pet_policy"],
        "deposit_months": p.get("deposit_months"), "photo": photo,
        "street": public_street,
        "contact_open": opened,
        "detail": detail,
    }
    return item


def get_xbroker_mine(broker_id):
    """GET /api/xbroker/mine - my own cross-broker requests (read only, owner = caller)."""
    return {"requests": db.xbroker.my_requests(broker_id)}, 200


def get_xbroker_board(broker_id, request_id):
    """GET /api/xbroker/<request>/board - the poster's proposals (owner only)."""
    import time as _t
    xc = db.xbroker_confirm
    req = xc.owner_request(request_id, broker_id)
    if not req:
        return {"error": "not_found"}, 404
    state = xc.request_state(req)
    open_contacts = xc.contact_open_for(request_id)
    rows = xc.board_rows(request_id)
    db.xbroker.mark_board_seen(request_id, broker_id)   # XBROKER3: first open stamps each responder's "seen"
    items = [_xc_item(r, open_contacts) for r in rows]
    from db import softreq
    wish_keys = softreq.request_keys(req)
    for item in items:      # SOFTREQ: the listing broker's answers as one line under the listing
        line = softreq.answer_line(wish_keys, softreq.effective_answers(item["id"]))
        if line:
            item["softreq_line"] = line
    contacts = []
    for rid, lids in xc.confirmed_by_responder(request_id).items():
        b = db.get_broker(rid) or {}
        label = next((r["label"] for r in rows if r["responder_id"] == rid), "")
        contacts.append({"label": label, "name": b.get("display_name") or b.get("name") or "",
                         "phone": b.get("phone") or "", "username": b.get("username") or "",
                         "listing_ids": lids})
    client = db.get_client(req["client_id"], broker_id=broker_id) or {}
    left = req["created_at"] + db.xbroker.XBROKER_EXPIRE_DAYS * 86400 - _t.time()
    live = [i for i in items if not i["rented"]]
    return {
        "request": {"id": request_id, "summary": req.get("requirements_summary") or "",
                    "client_name": client.get("name") or "", "state": state,
                    "days_left": max(0, int(-(-left // 86400))),
                    "expires_at": req["created_at"] + db.xbroker.XBROKER_EXPIRE_DAYS * 86400},
        "items": items, "contacts": contacts,
        "counts": {"proposed": len(items), "brokers": len({r["responder_id"] for r in rows}),
                   "shortlisted": sum(1 for i in live if i["shortlisted"] and not i["confirmed"]),
                   "confirmed": sum(1 for i in items if i["confirmed"])},
        "can_act": state == "open",
    }, 200


def post_xbroker_shortlist(broker_id, request_id, body):
    """POST /api/xbroker/<request>/shortlist {proposed_id, on}"""
    res = db.xbroker_confirm.set_shortlist(
        request_id, broker_id, str(body.get("proposed_id") or ""), on=body.get("on", True) is not False)
    return _xc_reply(res)


def post_xbroker_skip(broker_id, request_id, body):
    """POST /api/xbroker/<request>/skip {proposed_id, on}"""
    res = db.xbroker_confirm.set_skip(
        request_id, broker_id, str(body.get("proposed_id") or ""), on=body.get("on", True) is not False)
    return _xc_reply(res)


def post_xbroker_confirm(broker_id, request_id, body):
    """POST /api/xbroker/<request>/confirm {proposed_ids} - opens the contact of
    every broker owning a confirmed listing."""
    ids = body.get("proposed_ids")
    if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
        raise db.FieldError("proposed_ids", "not_a_list")
    res = db.xbroker_confirm.confirm_listings(request_id, broker_id, ids)
    return _xc_reply(res, responders=res.get("responders") or [])


def post_xbroker_close(broker_id, request_id):
    """POST /api/xbroker/<request>/close - the poster closes the request."""
    return _xc_reply(db.xbroker_confirm.close_by_owner(request_id, broker_id))


def admin_list_reports(broker_id):
    """GET /api/admin/reports — Khanh only. Unreviewed client reports."""
    if not config.is_admin(broker_id):
        return {"error": "forbidden"}, 403
    reports = db.list_unreviewed_reports()
    # Enrich with reason labels
    for r in reports:
        r["reason_vi"] = db.REPORT_REASON_VI.get(r["reason"], r["reason"])
    return {"reports": reports, "count": len(reports)}, 200


# ---------------------------------------------------------------- today
OPEN_CLIENTS_API_LIMIT = 10


def _today_trends(broker_id, start, listings, clients, show_fee):
    """Dashboard A: 4 tiles x 3 ranges (today/7d/30d), Vietnam days.

    Stock tiles (listings, clients): value = current stock, delta = new in
    range (created_at; exits carry no timestamp so cannot be subtracted),
    series = end-of-bucket stock. Flow tiles (viewings, fee): value = sum in
    range, delta = value - same-length range just before, series = per-bucket
    sums. 7 points: daily for today/7d, 7 day-groups for 30d."""
    day = 86400
    live = set(utils.PROFILE_ACTIVE_STATUSES)
    l_at = [float(l.get("created_at") or 0) for l in listings
            if l.get("status") in live]
    c_at = [float(c.get("created_at") or 0) for c in clients]
    v_at = [float(v["scheduled_at"]) for v in db.viewings.list_viewings_between(
        broker_id, start - 59 * day, start + day, limit=100000)
        if v.get("status") != "cancelled" and v.get("scheduled_at") is not None]
    d_at = [(float(d.get("closed_at") or 0), int(d.get("commission_vnd") or 0))
            for d in db.deals.list_deals(
                broker_id, start - 59 * day, start + day, limit=100000)]
    end = start + day

    def buckets(n):
        if n <= 7:
            return [(end - (7 - i) * day, end - (6 - i) * day) for i in range(7)]
        cuts = [(i * n) // 7 for i in range(8)]
        return [(end - (n - cuts[i]) * day, end - (n - cuts[i + 1]) * day)
                for i in range(7)]

    def stock(ts, n):
        lo = end - n * day
        series = [sum(1 for t in ts if t < b1) for _, b1 in buckets(n)]
        return {"value": len(ts), "delta": sum(1 for t in ts if t >= lo),
                "series": series}

    def flow(pairs, n):
        n_eff = n
        lo, prev_lo = end - n_eff * day, end - 2 * n_eff * day
        value = sum(w for t, w in pairs if lo <= t < end)
        prev = sum(w for t, w in pairs if prev_lo <= t < lo)
        series = [sum(w for t, w in pairs if b0 <= t < b1)
                  for b0, b1 in buckets(n)]
        return {"value": value, "delta": value - prev, "series": series}

    v_pairs = [(t, 1) for t in v_at]
    out = {}
    for key, n in (("today", 1), ("7d", 7), ("30d", 30)):
        out[key] = {"listings": stock(l_at, n), "clients": stock(c_at, n),
                    "viewings": flow(v_pairs, n),
                    # COMMREC 29/11 (Khanh): the tile sums commission, so it shows in trial mode too
                    # ("Hoa hồng đã chốt"); show_fee only hides the platform-fee fields of month_summary.
                    "fee": flow(d_at, n)}
    return out


def _pay_transfer_info(broker_id):
    """DEBTGATE: where the broker sends the money. Read from the environment (Khanh fills it); when nothing is
    set the screen says "chưa cấu hình" instead of showing a made-up account. PAYMENT_BANK (the older single-text
    setting the bot already shows) is the fallback."""
    env = os.environ
    bank = (env.get("PAYMENT_BANK_NAME") or "").strip()
    number = (env.get("PAYMENT_ACCOUNT_NO") or "").strip()
    holder = (env.get("PAYMENT_ACCOUNT_HOLDER") or "").strip()
    prefix = (env.get("PAYMENT_NOTE_PREFIX") or "TN").strip()
    legacy = (db.settings.get("PAYMENT_BANK") or "").strip()
    row = db.get_broker(broker_id) or {}
    digits = "".join(ch for ch in str(row.get("phone") or "") if ch.isdigit()) or str(broker_id)
    return {"configured": bool((bank and number) or legacy), "bank": bank, "account_no": number,
            "holder": holder, "note": f"{prefix} {digits[-4:]}".strip(), "bank_text": legacy}


def get_credit_api(broker_id):
    """GET /api/credit — balance and, only while open, top-up details."""
    enabled = gate.sponsor_enabled()
    topup_open = gate.sponsor_topup_open()
    pending = db.sponsor_credit.pending_topup(broker_id)
    body = {
        "available": db.sponsor_credit.available(broker_id),
        "total": db.sponsor_credit.total(broker_id),
        "held": db.sponsor_credit.held_count(broker_id),
        "enabled": enabled,
        "topup_open": topup_open,
        "closed_reason": None if topup_open else ("paysafe" if enabled else "off"),
        "pending": ({"amount_vnd": pending["amount_vnd"], "credits": pending["credits"],
                     "sent_at": pending["sent_at"]} if pending else None),
        "pn": broker_pronoun(broker_id),
    }
    if topup_open:
        body.update({"price_vnd": gate.sponsor_price_vnd(), "options": gate.sponsor_topup_options(),
                     "transfer": _pay_transfer_info(broker_id)})
    return body, 200


def get_sponsor_pick(broker_id, request_id):
    """SPONSOR2 H7: GET /api/sponsor/pick/<mr> - the broker's homes for the pick screen, or the reason there is none."""
    from db import sponsor_offers
    if not gate.sponsor_enabled():
        return {"error": "sponsor_closed"}, 403
    state = sponsor_offers.pick_state(str(request_id), broker_id)
    if state["state"] == "not_found":
        return {"error": "not_found"}, 404
    return {**state, "pn": broker_pronoun(broker_id), "price_vnd": gate.sponsor_price_vnd()}, 200


def post_sponsor_send(broker_id, request_id, body):
    """SPONSOR2 H7: POST /api/sponsor/send/<mr> {listing_id} - hold one credit for one home (the shared send())."""
    from db import sponsor_offers
    listing_id = body.get("listing_id") if isinstance(body, dict) else None
    if not isinstance(listing_id, str) or not listing_id.strip():          # listing ids are strings like "tg:abc123"
        return {"error": "bad_request"}, 400
    result = sponsor_offers.send(str(request_id), broker_id, listing_id.strip())
    if result.get("ok"):
        return {"ok": True, "available": db.sponsor_credit.available(broker_id)}, 200
    reason = result.get("reason")
    if reason == "off":
        return {"error": "sponsor_closed"}, 403
    if reason == "not_found":
        return {"error": "not_found"}, 404
    return {"error": reason}, 409


def get_terms(broker_id):
    """GET /api/terms (FEEBLOCK): the terms text with the numbers read from settings, and whether this broker agreed."""
    from db import broker_terms, consent
    if not db.get_broker(broker_id):
        return {"error": "not_found"}, 404
    payload = broker_terms.terms_payload(broker_id)
    payload.update({
        "tos_version": consent.TOS_VERSION,
        # FEEVERSION 06/12: after a fee change the box must be ticked again (new rate shown), so the tos box counts
        # as agreed only when the current fee-terms version is agreed too. consent.state is untouched: no full gate.
        "tos_accepted": consent._accepted(broker_id, "tos", consent.TOS_VERSION) and payload["accepted"],
        "privacy_version": consent.PRIVACY_VERSION,
        "privacy_accepted": consent._accepted(broker_id, "privacy", consent.PRIVACY_VERSION),
        "consent_state": consent.state(broker_id),
        "grace_until": consent.grace_until(broker_id),
        "consent_accepted_at": consent.accepted_at(broker_id),
    })
    return payload, 200


def get_legal(kind, lang):
    from account import legal_docs
    try:
        return legal_docs.doc(kind, lang), 200
    except ValueError:
        return {"error": "bad_document", "error_vi": "Văn bản pháp lý không hợp lệ."}, 400


def post_terms_accept(broker_id, body):
    """POST /api/terms/accept {version}: append one acceptance row. The version must be the current one (a page
    opened before a new version cannot agree to the old text). Already agreed: nothing is added."""
    from db import broker_terms, consent
    if not db.get_broker(broker_id):
        return {"error": "not_found"}, 404
    body = body or {}
    is_new = "tos_version" in body or "privacy_version" in body or "checks" in body
    if is_new:
        checks = body.get("checks") if isinstance(body.get("checks"), dict) else {}
        if checks.get("tos") is not True or checks.get("privacy") is not True:
            return {"error": "checks_required"}, 400
        fee_now = broker_terms.current_version()
        from db import terms_sync
        pend = terms_sync.pending()
        early = pend["version"] if pend and body.get("fee_version") == pend["version"] else None   # TERMSYNC: agree early
        if body.get("tos_version") != consent.TOS_VERSION or body.get("privacy_version") != consent.PRIVACY_VERSION                 or (body.get("fee_version", fee_now) != fee_now and not early):      # FEEVERSION: page opened before a fee change
            return {"error": "stale_version", "tos_version": consent.TOS_VERSION,
                    "privacy_version": consent.PRIVACY_VERSION, "fee_version": fee_now}, 409
        first = consent.accepted_at(broker_id) is None
        # The text he read = the mini app UI language sent in the body (vi/en, else vi); Telegram's language_code
        # is never used for brokers. BOTLANG (Khanh 09/12 bỏ TERMSLANG): that same UI language is also his
        # brokers.ui_lang (only when the page sent one), so the bot's thank-you is in the language he just read.
        lang = "en" if body.get("lang") == "en" else "vi"
        consent.accept(broker_id, body["tos_version"], body["privacy_version"], lang=lang, fee_version=early)
        if body.get("lang") in ("vi", "en"):
            from db.core import set_broker_ui_lang
            set_broker_ui_lang(broker_id, body["lang"])
        if first and consent.enabled():
            db.queue_notification("consent_ok", payload={"broker_id": broker_id, "language_code": "vi"})
        return {"ok": True, "consent_state": "ok" if consent.enabled() else "off"}, 200
    if consent.enabled():
        return {"error": "checks_required"}, 400
    version = body.get("version")
    if version != broker_terms.current_version():
        return {"error": "stale_version", "version": broker_terms.current_version(),
                "error_vi": f"Điều khoản vừa được cập nhật, {broker_pronoun(broker_id)} mở lại để đọc bản mới."}, 409
    if not broker_terms.has_accepted(broker_id):
        broker_terms.accept(broker_id, version)
    return {"ok": True, "version": version, "accepted": True}, 200


def get_pay(broker_id):
    """GET /api/pay: the data of the /v3/pay screen. PRIVACYBILL (Khanh 04/12/2026, option A): the screen lists EVERY
    unpaid fee (db.payable_fees), so a fresh fee has a bill door too; "blocking" is True when one of them is past the
    7-day mark (the publish block, db.overdue_fees, is unchanged). Rules live here, never in the page."""
    from account import fee_bill
    from db import vntime
    from db.deal_source import deal_fee_vnd, fee_enforced
    if not db.get_broker(broker_id):
        return {"error": "not_found"}, 404
    debt = db.payable_fees(broker_id)
    now = time.time()
    deals = []
    for deal_id in debt["deal_ids"]:
        deal = db.get_deal(deal_id)
        if not deal:
            continue
        closed = deal.get("closed_at")
        deals.append({
            "id": deal["id"], "label": fee_bill._deal_label(deal), "fee_vnd": int(deal_fee_vnd(deal)),
            "closed_at": closed, "closed_label": vntime.fmt(closed, "%d/%m") if closed else "",
            "overdue_days": max(0, int((now - float(closed)) // 86400) - db.deals.debt_grace_days()) if closed else 0,
            "bill_sent": deal.get("bill_sent_at") is not None})
    state = "none" if not deals else "pending" if all(d["bill_sent"] for d in deals) else "due"
    if state == "due" and _last_bill_rejected(broker_id, {d["id"] for d in deals if not d["bill_sent"]}):
        state = "rejected"
    return {"count": debt["count"], "total_vnd": debt["total_vnd"],
            "oldest_overdue_days": debt["oldest_overdue_days"], "deals": deals,
            "grace_days": db.deals.debt_grace_days(),
            "blocking": bool(debt["overdue_count"]), "state": state, "transfer": _pay_transfer_info(broker_id), "enforced": fee_enforced()}, 200


def _last_bill_rejected(broker_id, owed_ids):
    """DEBTGATE spec 2: a rejection clears bill_sent_at, so the only trace is bill_groups.status='rejected'.
    True when the broker's newest bill group was rejected, still covers a fee owed now, and no open group is newer."""
    from contextlib import closing
    from db.core import connect
    try:
        with closing(connect()) as conn:
            row = conn.execute("SELECT id, status FROM bill_groups WHERE broker_id=? "
                               "ORDER BY sent_at DESC, created_at DESC LIMIT 1", (broker_id,)).fetchone()
            if not row or row["status"] != "rejected":
                return False
            members = {r[0] for r in conn.execute(
                "SELECT deal_id FROM bill_group_deals WHERE group_id=?", (row["id"],)).fetchall()}
    except Exception:
        return False
    return bool(members & set(owed_ids))


def get_today(broker_id, first_name=None, seen=None):
    with today.request_memo():       # PERF5 13/12: the two Today builds of one request share one read of the published homes
        return _get_today(broker_id, first_name, seen)


def _get_today(broker_id, first_name=None, seen=None):
    """GET /api/today — the mini app's home screen in one call.

    "date" and the viewings window follow the Vietnam day (db.vntime), not
    the host's (the host runs in Calgary). Every viewing of that day is
    listed, including ones whose time has passed, earliest first.
    "counts" reuse the exact db calls of the single APIs (/api/listings,
    /api/clients, /api/viewings, /api/xbroker) so the numbers always agree
    with what those screens show.
    """
    import datetime as _dt
    # Valid Telegram users may open the mini app before sending /start.
    # Return only the onboarding envelope; do not expose dashboard data.
    if not db.get_broker(broker_id):
        username = (getattr(config, "BOT_USERNAME", "") or "").strip().lstrip("@")
        return {"registered": False,
                "bot_link": f"https://t.me/{username}" if username else ""}, 200
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import api_clients_deals as api2

    # H7 07/12: the Dashboard (seen=dashboard) and the brief's «Xem phễu» (seen=brief) count one look at the funnel.
    if seen in ("dashboard", "brief"):
        from db import funnel as _funnel
        _funnel.log_seen(broker_id, seen)
    now_vn = vntime.now()
    day = _dt.datetime(now_vn.year, now_vn.month, now_vn.day)
    start = vntime.to_ts(day)
    end = vntime.to_ts(day + _dt.timedelta(days=1))

    # -- viewings of the Vietnam day
    viewings = []
    client_names = {}
    for v in today.viewings_for_day(broker_id, start, end):
        state = db.viewings.viewing_state(v, now=now_vn)
        ids = v.get("listing_ids") or []
        lid = ids[0] if ids else v.get("listing_id")
        title = ""
        if lid:
            row = db.get_listing(lid)
            if row and row.get("broker_id") == broker_id:
                title = _title(master_schema.normalize_parsed(
                    row.get("parsed") or {}))
            else:
                lid = None      # never leak another broker's listing
        name = v.get("client_name") or ""
        cid = v.get("client_id")
        if not name and cid:
            if cid not in client_names:
                c = db.get_client(cid)
                client_names[cid] = (c.get("name") or "") if (
                    c and c.get("broker_id") == broker_id) else ""
            name = client_names[cid]
        viewings.append({
            "id": v["id"],
            "scheduled_at": v.get("scheduled_at"),
            "time": vntime.fmt(v["scheduled_at"], "%H:%M"),
            "client_id": cid,
            "client_name": name,
            "listing_id": lid,
            "listing_title": title,
            "status": v.get("status"),
            "state": state,
            "status_label": db.viewings.status_label(state),
        })

    # -- shared Today rules: urgent or quiet > 3 days since last contact
    now = vntime.to_ts(now_vn)
    all_listings = db.list_broker_listings(broker_id, limit=1_000_000)

    # PERF5 13/12: one request counts a client's matching homes once (the follow-up and open lists share clients).
    match_counts = {}

    def _match_count(c):
        key = (c.get("id"), c.get("updated_at"), c.get("status"))
        if key not in match_counts:
            match_counts[key] = int(matching.client_match_count(
                broker_id, c, listings=all_listings) or 0)
        return match_counts[key]

    def _today_client(c):
        contact_at = c.get("last_contact_at") or c.get("created_at") or now
        return {
            "id": c["id"],
            "name": c.get("name") or "—",
            "summary": (today.NO_SHOW_TEXT if c.get("noshow_at") is not None else
                        api2._client_summary(c)["req_summary"]),
            "days_since_update": int(max(0, now - contact_at) // 86400),
            "match_count": _match_count(c),
        }

    followups = []
    for c in today.followup_clients_for(broker_id, now=now):
        item = _today_client(c)
        item["urgency"] = c.get("urgency")
        if c.get("noshow_at") is not None:
            item["reason"] = "no_show"
        followups.append(item)
    open_all = today.open_clients_for(broker_id, now=now)
    open_clients = []
    for c in open_all[:OPEN_CLIENTS_API_LIMIT]:
        item = _today_client(c)
        item["needs_callback"] = bool(c.get("needs_callback"))
        open_clients.append(item)

    # -- shared Today rule: published and unconfirmed for more than 14 days
    window = today.REFRESH_AFTER_DAYS
    stale = today.stale_listing_count(broker_id, now=vntime.to_ts(now_vn))

    # -- counts: same db calls (and limits) as the single APIs
    status_counts = db.listing_status_counts(broker_id)
    listed_count = sum(status_counts.get(status, 0)
                       for status in utils.PROFILE_ACTIVE_STATUSES)
    summary = db.deals.month_summary(broker_id)
    counts = {
        "listings": sum(value for status, value in status_counts.items()
                         if status != "deleted"),
        "clients": db.following_client_count(broker_id),
        "viewings_upcoming": len(db.list_viewings(
            broker_id, upcoming_only=True, limit=10000)),
        "viewings_pending": today._pending_viewing_count(broker_id, now=now),
        "xbroker_pending": len(db.xbroker.open_requests_for(
            broker_id, limit=XBROKER_LIST_LIMIT)),
    }
    month_summary = {k: summary[k] for k in ("month", "total_commission_vnd", "fee_paid_vnd", "fee_owed_vnd")}
    if not gate.fee_is_shown(broker_id):
        month_summary["fee_paid_vnd"] = None
        month_summary["fee_owed_vnd"] = None
    # TIERSPLIT (Khanh 06/12): Dashboard statistics are Premium (gate feature "dashboard", admin switch
    # TIER_PREMIUM_DASHBOARD). A Free broker still gets the home-screen data; the statistics leave the server empty
    # and "dashboard_locked" carries the shared tier refusal, which the Dashboard screen shows as the Premium gate.
    dash_refusal = gate.feature_refusal(broker_id, "dashboard", source="web")
    funnel_cur = funnel_prev = None
    if dash_refusal:
        trends, month_summary = None, None
    else:
        trends = _today_trends(broker_id, start, all_listings, open_all,
                               gate.fee_is_shown(broker_id))
        # H7 07/12: «Khách xem căn» rides on this call (no new request); same ranges as the tiles, Premium only.
        try:
            from db import funnel as _funnel
            funnel_cur, funnel_prev = _funnel.dashboard_blocks(broker_id, start)
        except Exception:
            __import__("logging").getLogger(__name__).exception("funnel block failed")
    debt = db.overdue_fees(broker_id)
    fee_due = ({"count": debt["count"], "total_vnd": debt["total_vnd"],
                "oldest_overdue_days": debt["oldest_overdue_days"]} if debt["count"] else None)
    from core import pilot_progress
    # HUBSLIM 10/12: all Today items by type (hub tiles + /today). Rides on this call (no extra request);
    # a failing reader must never blank the home, so it degrades to the capped list.
    capped = today.today_items(broker_id)      # TODAYFIX 13/12: once per request, shared with today_all
    try:
        from db import today_all as _today_all
        all_today = _today_all.today_all(broker_id, capped=capped)
    except Exception:
        __import__("logging").getLogger(__name__).exception("today_all failed")
        all_today = {"items": capped, "kinds": capped, "total": len(capped)}
    return {
        "registered": True,
        "first_name": (first_name or "").strip(),
        "fee_due": fee_due,      # DEBTGATE: the "Phí cần thanh toán" line of the home screen
        "trends": trends,
        "funnel": funnel_cur,
        "funnel_prev": funnel_prev,
        "dashboard_locked": _tier_refusal_body(dash_refusal) if dash_refusal else None,
        "date": now_vn.strftime("%Y-%m-%d"),
        "viewings": viewings,
        "followups": followups,
        "open_clients": open_clients,
        "open_clients_total": len(open_all),
        "today_items": capped,
        "today_all": all_today["items"],
        "today_kinds": all_today["kinds"],
        "today_total": all_today["total"],
        "stale_listings": {"count": stale, "window_days": window},
        "status_counts": status_counts,
        "listed_count": listed_count,
        "counts": counts,
        "month_summary": month_summary,
        "pilot": pilot_progress.broker_summary(broker_id),
    }, 200
