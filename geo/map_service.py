"""Fresh server-built payloads for approximate listing maps."""
from geo import map_geo
from geo import map_google
_LABELS = {
    "vi": "Vị trí gần đúng",
    "en": "Approximate location",
    "ko": "대략적인 위치",
    "zh": "大致位置",
    "ru": "Примерное расположение",
}


def _payload(row, lang, catalog=None, max_level=None):
    parsed = row.get("parsed") or {}
    if max_level == "ward":      # KHOREVIEW2 D34: area only; never a street, a building, a house number or a name
        parsed = {key: parsed.get(key) for key in ("district", "ward", "city", "guessed_fields")}
    target = map_geo.resolve_map_target(parsed, catalog=catalog)
    if not target:
        return None
    url = map_google.static_url(target, lang=lang)
    url_dark = map_google.static_url(target, lang=lang, dark=True)
    if not url or not url_dark:
        return None
    if max_level == "ward":
        if target["level"] != "ward":
            return None
        maps_url = map_geo.google_maps_url(target)
    else:
        maps_url = map_geo.maps_search_url(parsed, target, city=parsed.get("city"))
    return {"url": url, "url_dark": url_dark, "level": target["level"],
            "label": _LABELS.get(lang, _LABELS["en"]), "maps_url": maps_url}


def broker_map_payload(row, *, catalog=None):
    return _payload(row, "vi", catalog)


def public_map_payload(row, lang="vi", *, catalog=None, max_level=None):
    return _payload(row, lang, catalog, max_level)
