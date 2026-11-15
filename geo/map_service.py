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


def _payload(row, lang, catalog=None):
    parsed = row.get("parsed") or {}
    target = map_geo.resolve_map_target(parsed, catalog=catalog)
    if not target:
        return None
    url = map_google.static_url(target, lang=lang)
    url_dark = map_google.static_url(target, lang=lang, dark=True)
    if not url or not url_dark:
        return None
    return {"url": url, "url_dark": url_dark, "level": target["level"],
            "label": _LABELS.get(lang, _LABELS["en"]),
            "maps_url": map_geo.maps_search_url(parsed, target, city=parsed.get("city"))}


def broker_map_payload(row, *, catalog=None):
    return _payload(row, "vi", catalog)


def public_map_payload(row, lang="vi", *, catalog=None):
    return _payload(row, lang, catalog)
