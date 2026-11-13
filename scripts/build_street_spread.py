"""Measure how far apart the OSM ways of each multi-way street name lie (MAPFIX1).

Writes data/street_spread.json: {"generated_at", "source", "entries": {name: {spread_m, ways, found,
points, clusters}}} (MAPFIX2 adds the way points and the single-linkage clusters, link CLUSTER_LINK_M).
Nominatim policy: one request per second, identifying User-Agent (no personal e-mail).
Run: python scripts/build_street_spread.py   (about 150 lookups, a few minutes)
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import itertools
import json
import math
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "TrueNest-street-spread/1.0 (rental listing map accuracy check)"
LOOKUP_URL = "https://nominatim.openstreetmap.org/lookup"
SOURCE = "Nominatim /lookup of OSM way points"
CLUSTER_LINK_M = 1000
_PREFIX = {"way": "W", "node": "N", "relation": "R"}


def _haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def _lookup_id(osm_id):
    kind, _, num = str(osm_id).partition("/")
    if kind != "way" or not num.isdigit():
        return None
    return "W" + num


def _clusters(ordered):
    """Single-linkage groups of (way_key, (lat, lon)) pairs; deterministic order (first member's position)."""
    n = len(ordered)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if _haversine(ordered[i][1], ordered[j][1]) <= CLUSTER_LINK_M:
                parent[find(j)] = find(i)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    for members in sorted(groups.values(), key=lambda m: m[0]):
        pts = [ordered[k][1] for k in members]
        span = max((_haversine(a, b) for a, b in itertools.combinations(pts, 2)), default=0.0)
        out.append({"lat": round(sum(p[0] for p in pts) / len(pts), 6),
                    "lon": round(sum(p[1] for p in pts) / len(pts), 6),
                    "span_m": round(span, 1),
                    "osm_ids": [ordered[k][0] for k in members]})
    return out


def nominatim_fetch(ids):
    url = LOOKUP_URL + "?format=json&osm_ids=" + ",".join(ids)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build(streets, *, fetch, sleep=time.sleep, batch_size=50, pause_s=1.0, now=None):
    multi = []
    for street in streets:
        raw_ids = street.get("osm_ids") or []
        if len(raw_ids) >= 2:
            multi.append((street["name"], len(raw_ids), [i for i in map(_lookup_id, raw_ids) if i]))
    wanted = list(dict.fromkeys(i for _, _, ids in multi for i in ids))
    points = {}
    batches = [wanted[k:k + batch_size] for k in range(0, len(wanted), batch_size)]
    for n, batch in enumerate(batches):
        if n:
            sleep(pause_s)
        try:
            rows = fetch(batch)
        except Exception:
            continue
        for row in rows or []:
            try:
                key = _PREFIX[row["osm_type"]] + str(int(row["osm_id"]))
                points[key] = (float(row["lat"]), float(row["lon"]))
            except (KeyError, TypeError, ValueError):
                continue
    entries = {}
    for name, ways, ids in multi:
        pts = [points[i] for i in ids if i in points]
        spread = None
        if len(pts) >= 2:
            spread = round(max(_haversine(a, b) for a, b in itertools.combinations(pts, 2)), 1)
        entries[name] = {"spread_m": spread, "ways": ways, "found": len(pts)}
        ordered = [("way/" + i[1:], points[i]) for i in ids if i in points]
        if ordered:
            entries[name]["points"] = {k: [p[0], p[1]] for k, p in ordered}
            entries[name]["clusters"] = _clusters(ordered)
    stamp = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"generated_at": stamp, "source": SOURCE, "entries": entries}


def write_spread(result, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    sys.path.insert(0, str(ROOT))
    import cities
    with open(cities.catalog_path("locations"), encoding="utf-8") as f:
        streets = json.load(f).get("streets", [])
    result = build(streets, fetch=nominatim_fetch, pause_s=1.1)
    write_spread(result, cities.catalog_path("street_spread"))
    vals = [e["spread_m"] for e in result["entries"].values()]
    print(f"streets={len(vals)} measured={sum(v is not None for v in vals)} "
          f">1km={sum(v is not None and v > 1000 for v in vals)}")


if __name__ == "__main__":
    main()
