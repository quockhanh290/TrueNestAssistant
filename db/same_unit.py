"""Rule F: are two listings of two different brokers the same real home? (owner decision 05/11/2026)

Source: .coord/photohash/same-unit-measure.md sections 5-6.
- A photo is the same photo when the dHashes (tg_listings.photo_hashes, {url: 16 hex}) are at Hamming distance <= 5.
- A photo held by listings of >= 3 different brokers does not count (building photos: pool, gym, front).
- Two shared photos are enough; one shared photo also needs the same district, areas within 10% and the same bedrooms.
- Two listings of the same broker are never "the same home" here (that is the broker's own duplicate question).

Every place that needs "the same home" across brokers calls same_unit() or same_unit_groups(); both read the photo
hashes once per call and use a band index, so grouping N listings does not compare every pair against the database.
"""
import json
import re
import unicodedata
from collections import defaultdict
from contextlib import closing

from .core import connect

HAMMING_MAX = 5
COMMON_BROKERS = 3
# 64 bits in 6 bands: two hashes at distance <= 5 agree on at least one whole band (pigeonhole).
_BANDS = ((0, 11), (11, 11), (22, 11), (33, 11), (44, 10), (54, 10))


def _hashes(value):
    try:
        data = json.loads(value) if isinstance(value, str) else (value or {})
    except (TypeError, ValueError):
        return ()
    if not isinstance(data, dict):
        return ()
    out = []
    for item in data.values():
        try:
            number = int(str(item), 16)
        except (TypeError, ValueError):
            continue
        if 0 <= number < (1 << 64) and number not in out:
            out.append(number)
    return tuple(out)


def _near(a, b):
    return (a ^ b).bit_count() <= HAMMING_MAX


def _district(value):
    text = unicodedata.normalize("NFD", str(value or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn").replace("đ", "d").replace("Đ", "d").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\b(?:quan|huyen|q)\b", " ", text)
    return " ".join(text.split()) or None


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


class _Index:
    def __init__(self):
        self.buckets = defaultdict(list)

    def add(self, value, tag):
        for band, (shift, width) in enumerate(_BANDS):
            self.buckets[(band, (value >> shift) & ((1 << width) - 1))].append((value, tag))

    def near(self, value):
        """Every (hash, tag) within the distance, each once."""
        seen = set()
        for band, (shift, width) in enumerate(_BANDS):
            for other, tag in self.buckets.get((band, (value >> shift) & ((1 << width) - 1)), ()):
                if (other, tag) not in seen and _near(value, other):
                    seen.add((other, tag))
                    yield other, tag


class _Listing:
    __slots__ = ("id", "broker", "hashes", "district", "area", "bedrooms")

    def __init__(self, row):
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        parsed = parsed if isinstance(parsed, dict) else {}
        self.id = row["id"]
        self.broker = row["broker_id"]
        self.hashes = _hashes(row["photo_hashes"])
        self.district = _district(parsed.get("district"))
        self.area = _number(parsed.get("area_m2"))
        bedrooms = 0 if parsed.get("property_type") == "studio" else parsed.get("bedrooms")
        self.bedrooms = _number(bedrooms)


class Snapshot:
    """One read of every photo hash: which photos are common, and the rule between two listings."""

    def __init__(self, conn):
        rows = conn.execute(
            "SELECT id, broker_id, parsed, photo_hashes FROM tg_listings"
            " WHERE photo_hashes IS NOT NULL AND photo_hashes NOT IN ('', '{}', 'null')"
            " AND COALESCE(status, '') != 'deleted'").fetchall()
        self.listings = {}
        self.index = _Index()
        for row in rows:
            item = _Listing(row)
            self.listings[item.id] = item
            for value in item.hashes:
                self.index.add(value, item.broker)
        self._common = {}

    def listing(self, conn, listing_id):
        item = self.listings.get(listing_id)
        if item is None:
            row = conn.execute("SELECT id, broker_id, parsed, photo_hashes FROM tg_listings WHERE id=?",
                               (listing_id,)).fetchone()
            item = _Listing(row) if row else None
        return item

    def common(self, value):
        if value not in self._common:
            brokers = {tag for _, tag in self.index.near(value)}
            self._common[value] = len(brokers) >= COMMON_BROKERS
        return self._common[value]

    def counted(self, item):
        return [value for value in item.hashes if not self.common(value)]

    def same(self, a, b):
        if a is None or b is None or a.id == b.id or a.broker == b.broker:
            return False
        ha, hb = self.counted(a), self.counted(b)
        if not ha or not hb:
            return False
        shared = min(sum(1 for x in ha if any(_near(x, y) for y in hb)),
                     sum(1 for y in hb if any(_near(y, x) for x in ha)))
        if shared >= 2:
            return True
        if shared < 1:
            return False
        if not a.district or a.district != b.district:
            return False
        if a.bedrooms is None or a.bedrooms != b.bedrooms:
            return False
        if not a.area or not b.area or a.area <= 0 or b.area <= 0:
            return False
        return abs(a.area - b.area) * 10 <= min(a.area, b.area)


def same_unit(listing_id_a, listing_id_b, path=None):
    """Rule F between two listings (reads the database)."""
    with closing(connect(path)) as conn:
        snap = Snapshot(conn)
        return snap.same(snap.listing(conn, listing_id_a), snap.listing(conn, listing_id_b))


def same_unit_groups(listing_ids, path=None):
    """Group listings that are the same real home (rule F, transitive). Returns a list of lists of ids, every input id
    in exactly one group, groups in the order of their first id. Only pairs sharing a near photo are compared."""
    ids = list(dict.fromkeys(listing_ids or ()))
    parent = {listing_id: listing_id for listing_id in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    if len(ids) > 1:
        with closing(connect(path)) as conn:
            snap = Snapshot(conn)
            items = {listing_id: snap.listing(conn, listing_id) for listing_id in ids}
            local = _Index()
            for listing_id, item in items.items():
                for value in (item.hashes if item else ()):
                    local.add(value, listing_id)
            checked = set()
            for listing_id, item in items.items():
                for value in (item.hashes if item else ()):
                    for _, other in local.near(value):
                        pair = (listing_id, other) if listing_id < other else (other, listing_id)
                        if other == listing_id or pair in checked:
                            continue
                        checked.add(pair)
                        if find(listing_id) != find(other) and snap.same(item, items[other]):
                            parent[find(other)] = find(listing_id)
    groups = {}
    for listing_id in ids:
        groups.setdefault(find(listing_id), []).append(listing_id)
    return list(groups.values())
