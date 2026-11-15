"""Build data/street_segments.json (GEOSEG): for every named OSM street, the old districts
(and old wards) it passes through.  Run by hand once; the bot only reads the table.

Source: (c) OpenStreetMap contributors, ODbL 1.0.  Old (pre-merger) boundaries and way geometry are
fetched from Overpass at the historical date 2025-05-01 and cached OUTSIDE the repo.

    python scripts/geo/build_street_segments.py \
        --boundaries C:\\tmp\\geo\\old.json --ways C:\\tmp\\geo\\ways.json

A sample is a point every ~50 m along the full way geometry (each edge is cut into
n = max(1, floor(length / 50 m)) pieces, the first point of each piece is taken, plus the last
vertex of the way).  A district is a segment of a street only with >= STREET_GEO_MIN_POINTS samples.
Ray casting is written here (bounding box first, edges bucketed by latitude); no extra library.
"""
import argparse
import datetime
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from geo import locations  # noqa: E402

DATE = "2025-05-01T00:00:00Z"
BBOX = "15.90,107.80,16.22,108.35"
OVERPASS = "https://overpass-api.de/api/interpreter"
USER_AGENT = "TrueNestAssistant-geoseg/1.0 (street segment table builder)"
STEP_M = 50.0
MIN_POINTS = 2
KEEP_MIN_LISTINGS = 10
KEEP_MIN_SHARE = 0.9
OUT = os.path.join(ROOT, "data", "street_segments.json")
SOURCE = ("© OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright). "
          "Ranh giới quận/phường cũ và hình học đường: Overpass [date:\"2025-05-01T00:00:00Z\"]")
GENERIC = re.compile(r"^(so|khu|lo|duong so)\s*[a-z]?\d+[a-z]?$|^[a-z]{0,2}-?\d+[a-z]?$")

BOUNDARY_QUERY = (f'[out:json][timeout:600][date:"{DATE}"];'
                  f'(relation["boundary"="administrative"]["admin_level"~"^(6|8)$"]({BBOX}););out geom;')
WAYS_QUERY = (f'[out:json][timeout:600][date:"{DATE}"];'
              f'way({BBOX})["highway"]["name"];out geom;')


def fetch(query, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    request = urllib.request.Request(
        OVERPASS, data=urllib.parse.urlencode({"data": query}).encode(),
        headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=900) as resp, open(path, "wb") as out:
        out.write(resp.read())


def load_or_fetch(path, query):
    if not os.path.exists(path):
        print("downloading", path)
        fetch(query, path)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["elements"]


# --- geometry ---------------------------------------------------------------------------------

def assemble_rings(relation):
    ways = [[(p["lon"], p["lat"]) for p in m["geometry"]] for m in relation["members"]
            if m["type"] == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
    ways = [w for w in ways if len(w) > 1]
    rings = []
    while ways:
        ring = ways.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, w in enumerate(ways):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[::-1][1:]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[::-1][:-1] + ring
                else:
                    continue
                ways.pop(i)
                changed = True
                break
        rings.append(ring)
    return rings


class Ring:
    BINS = 64

    def __init__(self, points):
        self.points = points
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        self.minx, self.maxx, self.miny, self.maxy = min(xs), max(xs), min(ys), max(ys)
        self.span = (self.maxy - self.miny) or 1e-12
        self.buckets = [[] for _ in range(self.BINS)]
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            lo = self._bin(min(y1, y2))
            hi = self._bin(max(y1, y2))
            edge = (x1, y1, x2, y2)
            for b in range(lo, hi + 1):
                self.buckets[b].append(edge)

    def _bin(self, y):
        return max(0, min(self.BINS - 1, int((y - self.miny) / self.span * self.BINS)))

    def contains(self, x, y):
        if x < self.minx or x > self.maxx or y < self.miny or y > self.maxy:
            return False
        inside = False
        for x1, y1, x2, y2 in self.buckets[self._bin(y)]:
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                inside = not inside
        return inside


class Area:
    def __init__(self, name, rings):
        self.name = name
        self.rings = [Ring(r) for r in rings if len(r) > 3]

    def contains(self, x, y):
        inside = False
        for ring in self.rings:
            if ring.contains(x, y):
                inside = not inside
        return inside


def samples(geometry):
    out = []
    for a, b in zip(geometry, geometry[1:]):
        dy = (b["lat"] - a["lat"]) * 111320
        dx = (b["lon"] - a["lon"]) * 111320 * math.cos(math.radians(a["lat"]))
        n = max(1, int(math.hypot(dx, dy) // STEP_M))
        for i in range(n):
            t = i / n
            out.append((a["lon"] + (b["lon"] - a["lon"]) * t, a["lat"] + (b["lat"] - a["lat"]) * t))
    out.append((geometry[-1]["lon"], geometry[-1]["lat"]))
    return out


def strip_prefix(name):
    return re.sub(r"^(Quận|Huyện|Phường|Xã)\s+", "", name or "")


def build_areas(elements):
    districts, wards = {}, []
    open_rings = 0
    for e in elements:
        tags = e.get("tags") or {}
        name, level = tags.get("name") or "", tags.get("admin_level")
        rings = assemble_rings(e)
        if level == "6" and strip_prefix(name) in locations.OLD_DISTRICTS and (
                name.startswith("Quận") or name == "Huyện Hòa Vang"):
            open_rings += sum(1 for r in rings if r[0] != r[-1])
            districts[strip_prefix(name)] = Area(strip_prefix(name), rings)
        elif level == "8":
            open_rings += sum(1 for r in rings if r[0] != r[-1])
            wards.append(Area(strip_prefix(name), rings))
    return districts, wards, open_rings


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--boundaries", default=r"C:\tmp\geo\old.json")
    ap.add_argument("--ways", default=r"C:\tmp\geo\ways.json")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    districts, wards, open_rings = build_areas(load_or_fetch(args.boundaries, BOUNDARY_QUERY))
    in_districts = [w for w in wards if any(
        d.contains(*_inner_point(w)) for d in districts.values())]
    if len(districts) != 7 or open_rings or len(in_districts) < 40:
        sys.exit(f"boundary check failed: districts={len(districts)} open_rings={open_rings} "
                 f"wards_in_districts={len(in_districts)} (need 7 / 0 / >=40); nothing written")
    print(f"boundaries ok: 7 districts, {len(in_districts)} wards inside, 0 open rings")

    by_key = {}      # key -> {"names": set, "points": {district: {ward: n}}}
    total = inside = 0
    for way in load_or_fetch(args.ways, WAYS_QUERY):
        name = (way.get("tags") or {}).get("name")
        geometry = way.get("geometry") or []
        if not name or len(geometry) < 2:
            continue
        key = locations._strip_road_prefix(locations._norm(name))
        if not key:
            continue
        entry = by_key.setdefault(key, {"names": set(), "points": {}})
        entry["names"].add(name)
        for x, y in samples(geometry):
            total += 1
            district = next((n for n, area in districts.items() if area.contains(x, y)), None)
            if not district:
                continue
            inside += 1
            ward = next((w.name for w in in_districts if w.contains(x, y)), None)
            per = entry["points"].setdefault(district, {})
            per[ward] = per.get(ward, 0) + 1
    print(f"samples {total}, inside the 7 old districts {inside}")

    def segments_of(points):
        segs = []
        for district in sorted(points):
            wmap = points[district]
            n = sum(wmap.values())
            if n < MIN_POINTS:
                continue
            segs.append({"district": district, "points": n,
                         "wards": sorted(w for w in wmap if w)})
        return segs

    entries = {}
    for key, e in sorted(by_key.items()):
        segs = segments_of(e["points"])
        if not segs:
            continue
        row = {"names": sorted(e["names"]), "segments": segs}
        if GENERIC.match(key):
            row["generic"] = True
        entries[key] = row

    data = {
        "source": SOURCE,
        "license": "ODbL-1.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "builder": "scripts/geo/build_street_segments.py",
        "boundaries_date": "2025-05-01",
        "entries": entries,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, sort_keys=True, indent=0, separators=(",", ":"))
        fh.write("\n")
    summarise(entries)


def _inner_point(area):
    ring = max(area.rings, key=lambda r: len(r.points))
    xs = [p[0] for p in ring.points]
    ys = [p[1] for p in ring.points]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def summarise(entries):
    try:
        with open(os.path.join(ROOT, "data", "street_district_counts.json"), encoding="utf-8") as fh:
            counts = json.load(fh)
    except (OSError, ValueError):
        counts = {}
    catalog = {locations._strip_road_prefix(locations._norm(s["name"]))
               for s in locations._load()["streets"]}
    multi = kept = asked = 0
    asked_with, listings = [], 0
    geo_wins = []
    every = [0, 0, 0]
    for key, row in entries.items():
        districts = [s["district"] for s in row["segments"]]
        c = counts.get(key) if isinstance(counts.get(key), dict) else {}
        n = sum(v for v in c.values() if isinstance(v, int))
        top = max(c, key=c.get) if c else None
        in_catalog = key in catalog
        if len(districts) >= 2 or row.get("generic"):
            every[0] += 1
            multi += in_catalog
            if (not row.get("generic") and n >= KEEP_MIN_LISTINGS
                    and c[top] / n >= KEEP_MIN_SHARE and top in districts):
                every[1] += 1
                kept += in_catalog
            else:
                every[2] += 1
                asked += in_catalog
                if n and in_catalog:
                    asked_with.append((key, n))
                    listings += n
        elif c and top != districts[0] and in_catalog:
            geo_wins.append((key, districts[0], top))
    print(f"ALL table keys {len(entries)}: multi-district or generic {every[0]}, kept {every[1]}, "
          f"left empty {every[2]} (spec 1c: 195 / 12 / 183)")
    print(f"catalogue keys only: multi-district or generic {multi}; kept by overwhelming counts {kept}; "
          f"left empty {asked}; empty keys with Nha Tot posts {len(asked_with)} / posts {listings}; "
          f"one-district keys where boundaries beat the counts {len(geo_wins)}")
    print("boundaries win:", ", ".join(f"{k}->{d}" for k, d, _ in geo_wins))


if __name__ == "__main__":
    main()
