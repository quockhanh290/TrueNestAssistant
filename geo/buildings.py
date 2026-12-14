"""Da Nang building catalog: load, find, fuzzy search, add.

Sources (merged):
- data/building_catalog.json (curated by Khanh + broker-added entries) — wins on dedupe
- data/danang_locations.json -> projects_buildings (952 OSM buildings, junk-filtered)

Matching is accent-insensitive (NFD normalize) and covers aliases.
"""
import json
import os
import re
import unicodedata
from geo import cities

_CATALOG = None
_CATALOG_PATH = cities.catalog_path("building_catalog")


def _norm(s):
    nfkd = unicodedata.normalize("NFD", s or "")
    stripped = "".join(c for c in nfkd if unicodedata.category(c) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D").lower()


def _prep_entry(b):
    keys = [_norm(b.get("name", ""))]
    keys += [_norm(a) for a in b.get("aliases", []) if a]
    keys = [k for k in keys if k]
    keys.sort(key=len, reverse=True)  # most specific first
    b["_keys"] = keys
    # word-boundary patterns: "ori garden" must not match "hiyori garden"
    b["_patterns"] = [
        (re.compile(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])"),
         len(k))
        for k in keys
    ]
    # TODAYFIX 13/12: the "generic OSM name" flag is computed once per entry here, not on every search.
    b["_generic_osm"] = _is_generic_osm(b.get("name"))
    # DUPROOT 13/12: the folded name is read on every search (the not-a-building list); fold it once here.
    b["_norm_name"] = _norm(b.get("name"))
    return b


def load_catalog():
    """Load (and cache) the merged building list.

    User catalog first (Khanh's 57 + broker-added), then the 952 OSM
    buildings, deduped by normalized name — user entries win.
    """
    global _CATALOG
    if _CATALOG is None:
        with open(_CATALOG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        entries = [_prep_entry(b) for b in data.get("buildings", [])]
        seen = {_norm(b.get("name", "")) for b in entries}
        # merge OSM catalog buildings (junk already filtered in locations.py)
        try:
            from geo import locations as _loc
            for p in _loc.catalog_buildings():
                if _norm(p["name"]) in seen:
                    continue
                seen.add(_norm(p["name"]))
                entries.append(_prep_entry({
                    "name": p["name"],
                    "aliases": [],
                    "source": "osm",
                }))
        except Exception:
            pass
        _CATALOG = entries
    return _CATALOG


def reload_catalog():
    global _CATALOG
    _CATALOG = None
    return load_catalog()


def find_building(text):
    """Return the catalog entry whose name/alias appears in text.

    Word-boundary matching ("ori garden" won't match "hiyori garden");
    picks the most specific (longest) key match across all entries.
    Returns None when nothing matches.
    """
    t = _norm(text)
    if not t:
        return None
    best, best_len = None, 0
    for b in load_catalog():
        for pat, klen in b.get("_patterns", []):
            if klen > best_len and pat.search(t):
                best, best_len = b, klen
    return best

# ---- PARSER5: building the home is IN (not a place it is near, a generic word or a street) ----
_PROX = (r"(?:gan(?:\s+voi)?|canh|ke\s+ben|sat(?:\s+ben)?|doi\s+dien|cach|near(?:by)?|next\s+to|"
         r"close\s+to|opposite|walk(?:ing)?(?:\s+distance)?\s+to|"
         r"\d+\s*(?:mins?|minutes?|phut)(?:\s+(?:to|toi|den))?)")
_PROX_TAIL = re.compile(r"(?<![a-z0-9])" + _PROX + r"(?:\s+[^\s]+){0,2}\s*$")
_CLAUSE_END = re.compile(r"[.,;:!?|\u2022\n\r]")
_GENERIC_WORDS = {
    "benh vien", "ngan hang", "bank", "bach hoa", "mart", "mall", "market", "sieu thi", "cho", "ga",
    "truong", "dai hoc", "vien", "trung tam", "chi nhanh", "chi cuc", "cong ty", "cty", "ubnd",
    "karaoke", "nha hang", "quan", "cafe", "coffee", "restaurant", "khach san", "hotel", "homestay",
    "spa", "nha tho", "chua", "office", "vincom", "lotte", "aeon", "coopmart", "winmart",
}
# Names that are streets, not buildings (owner decision 09/11/2026); OSM also lists them as buildings.
_NOT_BUILDINGS = {"con dau 18"}
# Alias keys that are a generic phrase or a street name: they still tell locations the district, but
# must never fill the Building box.
_NOT_BUILDING_KEYS = {"ocean view", "an trung", "con dau 18"}
_STREET_AFTER = re.compile(r"\s*(?:street|st|road)(?![a-z0-9])")
_STREET_BEFORE = re.compile(r"(?<![a-z0-9])(?:duong|kiet|hem|street)\s*$")


def is_near_prefix(prefix):
    """True when the text just before a place name says the home is only NEAR it."""
    p = _norm(prefix)
    ends = list(_CLAUSE_END.finditer(p))
    seg = p[ends[-1].end():] if ends else p
    return bool(_PROX_TAIL.search(seg))


def _is_generic_osm(name):
    n = str(name or "")
    f = _norm(n)
    words = f.split()
    if not words:
        return True
    if n == n.lower() or len(words) == 1:
        return True
    if re.fullmatch(r"nha \S{1,2}", f):
        return True
    for g in _GENERIC_WORDS:
        gw = g.split()
        for i in range(len(words) - len(gw) + 1):
            if words[i:i + len(gw)] == gw:
                return True
    return False


def find_home_building(text):
    """Like find_building, but skips mentions that are not the building the home is in:
    a place the post says it is near, a generic OSM name, a street name. Longest key wins."""
    t = _norm(text)
    if not t:
        return None
    best, best_len = None, 0
    for b in load_catalog():
        norm_name = b.get("_norm_name")
        if (norm_name if norm_name is not None else _norm(b.get("name"))) in _NOT_BUILDINGS:
            continue
        if b.get("source") == "osm":
            flag = b.get("_generic_osm")
            if flag is None:
                flag = _is_generic_osm(b.get("name"))
            if flag:
                continue
        for key, (pat, klen) in zip(b.get("_keys", []), b.get("_patterns", [])):
            if klen <= best_len or key in _NOT_BUILDING_KEYS:
                continue
            for m in pat.finditer(t):
                if is_near_prefix(t[:m.start()]):
                    continue
                if _STREET_AFTER.match(t, m.end()) or _STREET_BEFORE.search(t[:m.start()]):
                    continue
                best, best_len = b, klen
                break
    return best


def search_buildings(query, limit=5):
    """Fuzzy search: top-N entries matching a partial query.

    Scoring: 3 = name/key starts with query, 2 = query is a substring
    of a key, 1 = all query tokens appear in a key (any order).
    """
    q = _norm(query).strip()
    if not q:
        return []
    scored = []
    for b in load_catalog():
        best_score = -1
        for k in b.get("_keys", []):
            if not k:
                continue
            if k.startswith(q):
                s = 3
            elif q in k:
                s = 2
            else:
                tokens = q.split()
                s = 1 if (tokens and all(tok in k for tok in tokens)) else -1
            if s > best_score:
                best_score = s
        if best_score >= 0:
            scored.append((best_score, b.get("name", ""), b))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [b for _, _, b in scored[:limit]]


def buildings_in_district(district_name, area_hint=""):
    """Catalog entries for a district (accent-insensitive), optionally
    ranked by area-keyword overlap for the guided landmark step."""
    dn = _norm(district_name)
    area_words = [w for w in _norm(area_hint).split() if len(w) > 2]
    scored = []
    for b in load_catalog():
        if _norm(b.get("district", "")) != dn:
            continue
        hay = " ".join(b.get("_keys", []))
        score = sum(1 for w in area_words if w in hay)
        scored.append((score, b.get("name", ""), b))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [b for _, _, b in scored]


def add_building(name):
    """Append a broker-added building to the catalog JSON (atomic write).

    Entry shape: {"name": ..., "aliases": [], "added_by": "broker"}.
    Returns the new (or existing, if already known) entry.
    """
    name = (name or "").strip()
    if not name:
        return None
    existing = find_building(name)
    if existing and _norm(existing.get("name", "")) == _norm(name):
        return existing
    entry = {"name": name, "aliases": [], "added_by": "broker"}
    with open(_CATALOG_PATH, encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("buildings", []).append(entry)
    tmp = _CATALOG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, _CATALOG_PATH)
    reload_catalog()
    # return the cached entry (with _keys) for convenience
    return find_building(name) or entry
