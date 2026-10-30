"""Orchestration and safe payloads for approximate listing maps."""
import datetime
import hashlib
import os

import db
import map_geo
import map_render
import photos


TICK_LIMIT = 5
NIGHTLY_LIMIT = 40
_LABELS = {
    "vi": "Vị trí gần đúng",
    "en": "Approximate location",
    "ko": "대략적인 위치",
    "zh": "大致位置",
    "ru": "Примерное расположение",
}


def _stored_file(stored):
    url = (stored or {}).get("url")
    if not isinstance(url, str) or not url.startswith("/media/"):
        return None
    name = url[len("/media/"):]
    if not photos.is_safe_local_photo_name(name):
        return None
    path = os.path.join(photos.get_photo_dir(), name)
    return path if os.path.isfile(path) else None


def refresh_listing_map(listing_id, *, catalog=None, path=None):
    try:
        row = db.get_listing(listing_id, path=path)
        if not row:
            return {"status": "missing"}
        parsed = row.get("parsed") or {}
        stored = parsed.get("map") if isinstance(parsed.get("map"), dict) else None
        target = map_geo.resolve_map_target(parsed, catalog=catalog)
        if target is None:
            if stored:
                db.set_listing_map(listing_id, None, path=path)
            return {"status": "skipped"}
        key = map_geo.map_src_key(target)
        if stored and stored.get("src_key") == key and _stored_file(stored):
            return {"status": "unchanged"}
        expected_name = hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".png"
        expected_path = os.path.join(photos.get_photo_dir(), expected_name)
        if os.path.isfile(expected_path):
            url = "/media/" + expected_name
        else:
            png = map_render.render_map_image(target)
            if png is None:
                if stored:
                    db.set_listing_map(listing_id, None, path=path)
                return {"status": "failed"}
            url = map_render.store_map_image(png, key)
        payload = dict(target, url=url, src_key=key,
                       built_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
        db.set_listing_map(listing_id, payload, path=path)
        return {"status": "drawn", "map": payload}
    except Exception:
        try:
            row = db.get_listing(listing_id, path=path)
            if row and (row.get("parsed") or {}).get("map"):
                db.set_listing_map(listing_id, None, path=path)
        except Exception:
            pass
        return {"status": "failed"}


def run_map_batch(limit, *, catalog=None, path=None):
    counts = {"drawn": 0, "failed": 0, "unchanged": 0, "skipped": 0}
    used = 0
    for row in db.list_listings_for_map(path=path):
        parsed = row.get("parsed") or {}
        target = map_geo.resolve_map_target(parsed, catalog=catalog)
        stored = parsed.get("map") if isinstance(parsed.get("map"), dict) else None
        current = map_geo.map_src_key(target)
        if target is None:
            result = refresh_listing_map(row["id"], catalog=catalog, path=path)
        elif stored and stored.get("src_key") == current and _stored_file(stored):
            result = {"status": "unchanged"}
        else:
            if used >= limit:
                continue
            used += 1
            result = refresh_listing_map(row["id"], catalog=catalog, path=path)
        status = result.get("status")
        if status in counts:
            counts[status] += 1
    return counts


def _fresh(row, catalog=None):
    parsed = row.get("parsed") or {}
    target = map_geo.resolve_map_target(parsed, catalog=catalog)
    stored = parsed.get("map") if isinstance(parsed.get("map"), dict) else None
    if not target or not stored or stored.get("src_key") != map_geo.map_src_key(target):
        return None, None
    if not _stored_file(stored):
        return None, None
    return target, stored


def broker_map_payload(row, *, catalog=None):
    target, stored = _fresh(row, catalog)
    if not target:
        return None
    return {"url": stored["url"], "level": target["level"],
            "label": _LABELS["vi"], "attribution": map_render.OSM_ATTRIBUTION,
            "maps_url": map_geo.google_maps_url(target), "radius_m": target["radius_m"]}


def public_map_payload(row, lang="vi", *, catalog=None):
    target, stored = _fresh(row, catalog)
    if not target:
        return None
    return {"url": stored["url"], "level": target["level"],
            "label": _LABELS.get(lang, _LABELS["en"]),
            "attribution": map_render.OSM_ATTRIBUTION,
            "maps_url": map_geo.google_maps_url(target)}
