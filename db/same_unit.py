"""Rule F: are two listings of two different brokers the same real home? (owner decision 05/11/2026)

Source: .coord/photohash/same-unit-measure.md sections 5-6.
- A photo is the same photo when the dHashes (tg_listings.photo_hashes, {url: 16 hex}) are at Hamming distance <= 5.
- A photo held by listings of >= 3 different brokers does not count (building photos: pool, gym, front).
- Two shared photos are enough; one shared photo also needs the same district, areas within 10% and the same bedrooms.
- Two listings of the same broker follow the same rule (Khanh 29/11, SAMEMG2: SURE merges one card); a same-broker MAYBE
  is not merged and never enters the admin queue (see analyse).

Every place that needs "the same home" across brokers calls same_unit() or same_unit_groups(); both read the photo
hashes once per call and use a band index, so grouping N listings does not compare every pair against the database.
"""
import json
import re
import unicodedata
from collections import defaultdict
from contextlib import closing

from .core import connect
from . import same_home

# Tên cũ giữ cho tools/kho_label/suggest_pairs.py (DUPUPDATE2-L1 dời phép so ảnh sang same_home).
_near = same_home.near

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
                if (other, tag) not in seen and same_home.near(value, other):
                    seen.add((other, tag))
                    yield other, tag


class _Listing:
    __slots__ = ("id", "broker", "hashes", "district", "area", "bedrooms", "raw_text", "building_name")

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
        self.raw_text = (row["raw_text"] if "raw_text" in row.keys() else "") or ""
        self.building_name = parsed.get("building_name")


def _raw_col(conn):
    """raw_text when the table has it (a label-tool snapshot table may not), else an empty string."""
    names = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    return "raw_text" if "raw_text" in names else "''"


def same_broker(a, b):
    """Owner decision 29/11: a same-broker pair is judged like any other, but a MAYBE is neither merged nor queued."""
    return a is None or b is None or a.broker == b.broker


class Snapshot:
    """One read of every photo hash: which photos are common, and the rule between two listings."""

    def __init__(self, conn):
        rows = conn.execute(
            "SELECT id, broker_id, parsed, photo_hashes, " + _raw_col(conn) + " AS raw_text FROM tg_listings"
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
        self._same_broker_common = {}
        self.scope = same_home.CROSS_BROKER
        self.fusion_score = None      # late-fusion hook (DUPUPDATE2), unused in L1

    def listing(self, conn, listing_id):
        item = self.listings.get(listing_id)
        if item is None:
            row = conn.execute("SELECT id, broker_id, parsed, photo_hashes, " + _raw_col(conn) +
                               " AS raw_text FROM tg_listings WHERE id=?",
                               (listing_id,)).fetchone()
            item = _Listing(row) if row else None
        return item

    def common(self, value):
        if value not in self._common:
            brokers = {tag for _, tag in self.index.near(value)}
            self._common[value] = same_home.common_cross_broker(brokers)
        return self._common[value]

    def counted(self, item):
        return [value for value in item.hashes if not self.common(value)]

    def same_broker_counted(self, item):
        out = []
        for value in item.hashes:
            key = (item.broker, item.id, value)
            if key not in self._same_broker_common:
                owners = {listing.id for listing in self.listings.values()
                          if listing.broker == item.broker and listing.id != item.id
                          and any(same_home.near(value, other) for other in listing.hashes)}
                self._same_broker_common[key] = len(owners) >= same_home.COMMON_HOMES
            if not self._same_broker_common[key] and not same_home.flat_hash("%016x" % value):
                out.append(value)
        return out

    def same(self, a, b):
        # Khanh 29/11 (SAMEMG2, decisions 63/66 + 73): a same-broker pair with a SURE verdict is one home (one kho card),
        # exactly as analyse() already treats it; only a missing listing is never the same. A same-broker MAYBE is not SURE.
        if a is None or b is None:
            return False
        return same_home.judge_same_home(a, b, ctx=self).label == same_home.SURE


def same_unit(listing_id_a, listing_id_b, path=None):
    """Rule F between two listings (reads the database)."""
    with closing(connect(path)) as conn:
        snap = Snapshot(conn)
        return snap.same(snap.listing(conn, listing_id_a), snap.listing(conn, listing_id_b))


def same_unit_groups(listing_ids, path=None, human_labels=False):
    """Group listings that are the same real home (rule F, transitive). Returns a list of lists of ids, every input id
    in exactly one group, groups in the order of their first id. Only pairs sharing a near photo are compared.

    human_labels=True (KHOREVIEW2): the admin's current "same" labels join homes and "different" labels keep them
    apart (see analyse). Without labels the result is identical to human_labels=False."""
    if human_labels:
        return constrained_groups(listing_ids, path)[0]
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


def analyse(listing_ids, path=None, human_labels=True):
    """One read of the photo hashes, three answers (KHOREVIEW2 6.2, 5):
    {"groups": same shape as same_unit_groups, "refused": [(a, b)] sure edges the human labels turned down,
     "verdicts": {(a, b): "sure" | "maybe"} for every pair of different brokers sharing a near photo (a < b),
     "items": {id: _Listing}}.

    Order of joining: the admin's "same" labels (oldest first, then pair key), then rule F sure edges by pair key.
    An edge is refused when a "different" label sits between the two homes it would join."""
    ids = list(dict.fromkeys(listing_ids or ()))
    parent = {listing_id: listing_id for listing_id in ids}
    members = {listing_id: [listing_id] for listing_id in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    labels = {"same": [], "different": []}
    if human_labels and len(ids) > 1:
        from . import kho_review
        with closing(connect(path)) as conn:
            for a, b, label in kho_review.current_label_rows(ids, conn):
                if label in labels:
                    labels[label].append((a, b))
    cannot = {frozenset(pair) for pair in labels["different"]}
    kept_apart = set()      # SAMEMG2: pairs the broker answered "post as new"; they beat the admin's "same" label

    def blocked(x, y):
        rx, ry = find(x), find(y)
        return any(frozenset((m1, m2)) in cannot for m1 in members[rx] for m2 in members[ry])

    def join(x, y):
        rx, ry = find(x), find(y)
        if rx == ry:
            return True
        if blocked(x, y):
            return False
        parent[ry] = rx
        members[rx].extend(members.pop(ry))
        return True

    verdicts, items = {}, {}
    if len(ids) > 1:
        with closing(connect(path)) as conn:
            snap = Snapshot(conn)
            items = {listing_id: snap.listing(conn, listing_id) for listing_id in ids}
            from .listing_dupupdate import broker_separate_pairs
            apart = broker_separate_pairs(conn, ids)
            by_str = {str(i): i for i in ids}
            for pair in apart:
                x, y = (by_str.get(v) for v in pair)
                if x is not None and y is not None and same_broker(items[x], items[y]):
                    kept_apart.add(frozenset((x, y)))
            cannot |= kept_apart          # a third listing can not join the two again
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
                        if (same_broker(items[pair[0]], items[pair[1]])
                                and frozenset((str(pair[0]), str(pair[1]))) in apart):
                            continue          # SAMEMG2: the broker answered "post as new" -> the kho keeps two cards
                        label = same_home.judge_same_home(items[pair[0]], items[pair[1]], ctx=snap).label
                        if label in (same_home.SURE, same_home.MAYBE):
                            verdicts[pair] = label
    for a, b in labels["same"]:
        if a in parent and b in parent and frozenset((a, b)) not in kept_apart:
            join(a, b)
    refused = []
    for pair in sorted(p for p, label in verdicts.items() if label == same_home.SURE):
        if not join(*pair):
            refused.append(pair)
    groups = {}
    for listing_id in ids:
        groups.setdefault(find(listing_id), []).append(listing_id)
    return {"groups": list(groups.values()), "refused": refused, "verdicts": verdicts, "items": items}


def constrained_groups(listing_ids, path=None):
    """(groups, refused) with the admin's labels applied (KHOREVIEW2 6.2). Without labels = same_unit_groups."""
    out = analyse(listing_ids, path, human_labels=True)
    return out["groups"], out["refused"]
