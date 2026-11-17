"""DUPHARNESS: đo luật trùng cùng môi giới, không thay đổi code production.

Mọi SQLite nguồn được mở mode=ro.  Module production chỉ được import sau khi
BOT_DB_PATH đã trỏ vào một tệp nằm trong TemporaryDirectory.
"""
from __future__ import annotations

import argparse
import difflib
import gc
import hashlib
import itertools
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LABELS = Path(r"D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline\data\processed\nhatot_pair_labels.jsonl")
EVIDENCE = Path(r"D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db")
FIXTURE = ROOT / "tests" / "acceptance" / "dupfix" / "fixture_rid302.json"
DINO_CONFIG = Path(r"D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline\configs\config_nhatot.yaml")
REAL_DB = ROOT / "broker_bot.db"
DINO_LEVELS = (0.70, 0.80, 0.88, 0.92, 0.95)
CANDIDATES = ("T+A", "T+2IMG", "T+COMMON3", "T+UNIT")


def ro_connect(path: Path) -> sqlite3.Connection:
    """Mở tuyệt đối chỉ đọc; URI ba slash hoạt động đúng với ổ đĩa Windows."""
    uri = "file:///" + path.resolve().as_posix() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def strip_accents(value: str) -> str:
    value = unicodedata.normalize("NFD", value).replace("đ", "d").replace("Đ", "D")
    return "".join(ch for ch in value if not unicodedata.combining(ch))


_STREET_PREFIX_RE = re.compile(r"^(?:duong|street|st\.?|road|rd\.?|pho)\s+", re.I)


def normalize_street(street):
    # v2_dedup_worker.py:137-148, dependency of the cited street_similar rule.
    if not street:
        return ""
    value = strip_accents(str(street)).lower().strip()
    value = _STREET_PREFIX_RE.sub("", value)
    return re.sub(r"\s+", " ", value).strip()


def street_similar(left, right, threshold=0.85):
    # v2_dedup_worker.py:151-158.
    a, b = normalize_street(left), normalize_street(right)
    if not a or not b:
        return False
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= threshold


def price_within(left, right, pct=0.15):
    # v2_dedup_worker.py:161-166.
    if not left or not right:
        return False
    ratio = right / left if left else 0
    return (1 - pct) <= ratio <= (1 + pct)


def area_far(left, right):
    if not left or not right:
        return False
    try:
        return abs(float(left) - float(right)) / max(float(left), float(right)) > 0.30
    except (TypeError, ValueError, ZeroDivisionError):
        return False


def danang_rule_b_c1(left, right, population):
    """B + C1 nguyên nghĩa nguồn; trả (khớp, lý do).

    Rule B: v2_dedup_worker.py:173-244. C1: :251-384.  Mỗi broker_id
    là một phone bucket nên khoá SĐT được giữ đúng theo đặc tả harness.
    """
    if left["broker_id"] != right["broker_id"]:
        return False, None
    # Rule B strict fields, source lines 218-239.
    b_rule = (
        left.get("bedrooms") is not None
        and right.get("bedrooms") is not None
        and float(left["bedrooms"]) == float(right["bedrooms"])
        and price_within(left.get("price_vnd"), right.get("price_vnd"), 0.15)
        and not area_far(left.get("area_m2"), right.get("area_m2"))
        and street_similar(left.get("street"), right.get("street"))
    )
    if b_rule:
        return True, "rule_b"

    # C1: street + district + bedrooms-not-conflicting, price bucket, one
    # phone bucket; missing PN or bucket >2 is not merged (:289-384).
    if not price_within(left.get("price_vnd"), right.get("price_vnd"), 0.15):
        return False, None
    if not street_similar(left.get("street"), right.get("street")):
        return False, None
    if (left.get("district") or "").lower() != (right.get("district") or "").lower():
        return False, None
    if left.get("bedrooms") is None or right.get("bedrooms") is None:
        return False, None
    if float(left["bedrooms"]) != float(right["bedrooms"]):
        return False, None
    bucket = []
    for item in population:
        if item["broker_id"] != left["broker_id"]:
            continue
        if (item.get("district") or "").lower() != (left.get("district") or "").lower():
            continue
        if not street_similar(left.get("street"), item.get("street")):
            continue
        if item.get("bedrooms") is not None and float(item["bedrooms"]) != float(left["bedrooms"]):
            continue
        if price_within(left.get("price_vnd"), item.get("price_vnd"), 0.15):
            bucket.append(item)
    # Critical C1 guard source lines 359-384.
    return (len(bucket) == 2 and all(x.get("bedrooms") is not None for x in bucket),
            "c1" if len(bucket) == 2 and all(x.get("bedrooms") is not None for x in bucket) else None)


def hamming(a, b):
    try:
        return (int(a, 16) ^ int(b, 16)).bit_count()
    except (TypeError, ValueError):
        return 10**9


def shared_photos(left, right):
    return sum(1 for code in left.get("dhashes", ())
               if any(hamming(code, old) <= 5 for old in right.get("dhashes", ())))


def photo_match_details(left, right, population):
    """Chi tiết từng dHash bên trái có một ảnh gần nhất bên phải.

    ``same_broker_listings`` đếm số tin của chính môi giới chứa ảnh gần mã
    đại diện.  Mốc ba tin mang nghĩa ảnh dùng chung/ảnh tiện ích, không phải
    ngưỡng được dò từ nhãn FP.
    """
    details = []
    for code in left.get("dhashes", ()):
        nearby = [(hamming(code, old), old) for old in right.get("dhashes", ())
                  if hamming(code, old) <= 5]
        if not nearby:
            continue
        distance, old = min(nearby)
        owners = {
            item["id"] for item in population
            if item["broker_id"] == left["broker_id"]
            and any(hamming(code, candidate) <= 5 for candidate in item.get("dhashes", ()))
        }
        details.append({"left_hash": code, "right_hash": old, "distance": distance,
                        "same_broker_listings": len(owners)})
    return details


_LEADING_REF_RE = re.compile(r"^\s*(\d{2,6})\s+(?:cho thue|can ho|nha|villa)\b", re.I)
_UNIT_REF_RE = re.compile(r"\b(?:ma can|can so|unit|apartment)\s*[:#-]?\s*([a-z]?\d{2,6}[a-z]?)\b", re.I)
_FLOOR_REF_RE = re.compile(r"\b(?:tang|floor)\s*(?:thu\s*)?([a-z]?\d{1,2})\b", re.I)


def raw_refs(record):
    """Bóc bảo thủ mã đầu tin, mã căn và tầng từ raw_text đã chuẩn hoá."""
    text = record.get("raw_text") or ""
    leading = set(_LEADING_REF_RE.findall(text))
    units = set(_UNIT_REF_RE.findall(text))
    floors = set(_FLOOR_REF_RE.findall(text))
    return {"leading": sorted(leading), "unit": sorted(units), "floor": sorted(floors)}


def refs_conflict(left, right):
    a, b = raw_refs(left), raw_refs(right)
    return any(a[key] and b[key] and set(a[key]).isdisjoint(b[key])
               for key in ("leading", "unit", "floor"))


def raw_mtime(path: Path):
    try:
        stat = path.stat()
        return (stat.st_mtime_ns, stat.st_size)
    except FileNotFoundError:
        return None


def load_a():
    raw_lines = LABELS.read_text(encoding="utf-8").splitlines()
    labels = [json.loads(line) for line in raw_lines if line.strip()]
    locations = defaultdict(set)
    for pair in labels:
        for side in ("left_id", "right_id"):
            locations[str(pair[side])].add(pair.get("location_block") or "")

    with ro_connect(EVIDENCE) as conn:
        obs = {str(row["external_id"]): dict(row)
               for row in conn.execute("SELECT * FROM normalized_observations WHERE source='nhatot'")}
        media = defaultdict(list)
        for row in conn.execute(
                "SELECT external_id,media_index,dhash FROM media_fingerprints "
                "WHERE source='nhatot' ORDER BY external_id,media_index"):
            if row["dhash"]:
                media[str(row["external_id"])].append(row["dhash"])

    ids = sorted({str(p[k]) for p in labels for k in ("left_id", "right_id")})
    # ``feat_same_seller`` is the labelled seller identity for this corpus.  Most
    # Nhà Tốt rows have no public phone, so treating every missing phone as a new
    # seller silently split 142/160 same-seller pairs across broker IDs.  Build
    # seller components from every labelled edge instead.
    parent = {ext: ext for ext in ids}

    def find(ext):
        while parent[ext] != ext:
            parent[ext] = parent[parent[ext]]
            ext = parent[ext]
        return ext

    def union(left, right):
        a, b = find(left), find(right)
        if a != b:
            parent[b] = a

    for pair in labels:
        if pair.get("feat_same_seller") == 1.0:
            union(str(pair["left_id"]), str(pair["right_id"]))
    roots = {root: 10_000 + order for order, root in enumerate(sorted({find(x) for x in ids}))}
    records = {}
    for ext in ids:
        row = obs[ext]
        full = json.loads(row["normalized_json"])
        phone = row.get("phone_norm") or ""
        broker = roots[find(ext)]
        locs = sorted(x for x in locations[ext] if x.startswith("street:"))
        street = locs[0].split(":", 1)[1] if locs else None
        records[ext] = {
            "id": ext, "broker_id": broker, "phone": phone,
            "bedrooms": row.get("bedrooms"), "area_m2": row.get("area_m2"),
            "price_vnd": row.get("price_vnd"), "district": row.get("district_norm"),
            "street": street, "raw_text": row.get("text_norm") or "",
            "observed_at": float(full.get("observed_at") or 0) / 1000.0,
            "dhashes": media.get(ext, []), "phashes": [],
        }
    return raw_lines, labels, records


def load_b():
    fix = json.loads(FIXTURE.read_text(encoding="utf-8"))
    records = {}
    for order, item in enumerate(fix["listings"], 1):
        fields = item["fields"]
        records[item["id"]] = {
            "id": item["id"], "broker_id": 7401, "phone": "fixture",
            "bedrooms": fields.get("bedrooms"), "area_m2": fields.get("area_m2"),
            "price_vnd": fields.get("price_vnd"), "district": fields.get("district"),
            "street": fields.get("street"), "building_name": fields.get("building_name"),
            "raw_text": f"DUPFIX fixture {item['id']} " + "x" * 40,
            "observed_at": float(order),
            "dhashes": [p[0] for p in item.get("photos", []) if p and p[0]],
            "phashes": [p[1] for p in item.get("photos", []) if len(p) > 1 and p[1]],
            "photo_pairs": item.get("photos", []),
        }
    return fix, records


def parsed(record):
    return {key: record[key] for key in
            ("bedrooms", "area_m2", "price_vnd", "district", "street", "building_name")
            if record.get(key) is not None}


def hash_groups(record, include_phash=True):
    if record.get("photo_pairs"):
        return [tuple(x for x in pair if x) for pair in record["photo_pairs"]]
    # Nhà Tốt chỉ có dHash; pHash cố ý để trống.
    return [(value,) for value in record.get("dhashes", ())]


def insert_broker(conn, broker_id, now=1.0):
    conn.execute("INSERT OR IGNORE INTO brokers(user_id,status,created_at,updated_at) VALUES(?,'approved',?,?)",
                 (broker_id, now, now))


def insert_listing(conn, record, status="submitted"):
    photos = {f"evidence://{record['id']}/{i}": value
              for i, value in enumerate(record.get("dhashes", ())) if value}
    phashes = {f"evidence://{record['id']}/{i}": value
               for i, value in enumerate(record.get("phashes", ())) if value}
    conn.execute(
        "INSERT INTO tg_listings(id,broker_id,raw_text,photos,photo_file_ids,parsed,missing_fields,status,"
        "created_at,updated_at,photo_hashes,photo_phashes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (record["id"], record["broker_id"], record.get("raw_text") or "", "[]", "[]",
         json.dumps(parsed(record), ensure_ascii=False), "[]", status,
         record.get("observed_at") or 1.0, record.get("observed_at") or 1.0,
         json.dumps(photos), json.dumps(phashes)))


def build_db(db, path: Path, records, *, incremental=None):
    db.init_db(path=str(path))
    from db.core import connect
    with connect(str(path)) as conn:
        for broker in sorted({x["broker_id"] for x in records.values()}):
            insert_broker(conn, broker)
        conn.commit()
    if incremental is None:
        with connect(str(path)) as conn:
            for item in sorted(records.values(), key=lambda x: (x["observed_at"], x["id"])):
                insert_listing(conn, item)
            conn.commit()


def later_first(left, right):
    return (left, right) if (left["observed_at"], left["id"]) >= (right["observed_at"], right["id"]) else (right, left)


def make_t_engine(db_listings, db_path, records):
    stored = {}
    contexts = {}
    decisions = {}

    def judge(left, right):
        if left["broker_id"] != right["broker_id"]:
            return False, None
        key = tuple(sorted((left["id"], right["id"])))
        if key in decisions:
            return decisions[key]
        new, old = later_first(left, right)
        if new["id"] not in contexts:
            contexts[new["id"]] = db_listings._DupContext(
                new["broker_id"], photo_hashes=hash_groups(new), exclude_id=new["id"], path=str(db_path))
        if old["id"] not in stored:
            stored[old["id"]] = db_listings.get_listing(old["id"], path=str(db_path))
        reason = contexts[new["id"]].judge_pair(parsed(new), new.get("raw_text") or "", stored[old["id"]])
        decisions[key] = (bool(reason), reason)
        return decisions[key]
    return judge


def diagnose_t_none(db_listings, db_path, pairs, records, predictor, *, label="DIAG"):
    """Trace real production photo_score/judge_pair for near-photo T misses."""
    from db.core import connect

    rows = []
    for pair in pairs:
        left, right = records[str(pair["left_id"])], records[str(pair["right_id"])]
        distances = [(hamming(a, b), a, b) for a in left.get("dhashes", ())
                     for b in right.get("dhashes", ())]
        minimum, left_code, right_code = min(distances, default=(10**9, None, None))
        predicted, _ = predictor(left, right)
        if left["broker_id"] != right["broker_id"] or minimum > 5 or predicted:
            continue

        new, old = later_first(left, right)
        # Keep the displayed closest hashes in new/old order.
        new_code, old_code = ((left_code, right_code) if new["id"] == left["id"]
                              else (right_code, left_code))
        ctx = db_listings._DupContext(
            new["broker_id"], photo_hashes=hash_groups(new), exclude_id=new["id"],
            path=str(db_path))
        old_stored = db_listings.get_listing(old["id"], path=str(db_path))
        old_codes = ctx.stored_codes(old_stored)
        raw_photo_count = sum(
            1 for group in ctx.usable_groups
            if any(db_listings._hamming_hex(code, previous) <= 5
                   and not ctx.is_common(previous, old["id"])
                   for code in group for previous in old_codes))
        # These are the real production calls; calculations above only name the
        # branch that made their returned 0/None observable.
        photo_score = ctx.photo_score(parsed(new), old_stored)
        judged = ctx.judge_pair(parsed(new), new.get("raw_text") or "", old_stored)

        def owners_near(code, owner_id):
            if not code:
                return 0
            x = int(code, 16)
            return len({oid for oid, value in ctx._flat_codes
                        if oid != owner_id and (x ^ value).bit_count() <= 5})

        new_flat = db_listings._flat_hash(new_code)
        old_flat = db_listings._flat_hash(old_code)
        new_common_n = owners_near(new_code, new["id"])
        old_common_n = owners_near(old_code, old["id"])
        new_common = ctx.is_common(new_code, new["id"])
        old_common = ctx.is_common(old_code, old["id"])
        if raw_photo_count and db_listings._bedrooms_differ(parsed(new), db_listings._old_parsed(old_stored)):
            photo_branch = "L5_PN_khac"
        elif (raw_photo_count == 1 and len(ctx.photo_groups) > 1
              and db_listings._fields_contradict(parsed(new), db_listings._old_parsed(old_stored))):
            photo_branch = "1_anh_truong_mau_thuan"
        elif new_flat or old_flat:
            photo_branch = "L3_anh_phang"
        elif new_common or old_common:
            photo_branch = "L3_anh_chung_>=3_tin_khac"
        elif not raw_photo_count:
            photo_branch = "photo_score_khong_con_anh_khop"
        else:
            photo_branch = "photo_score_0_khac"
        judge_branch = "L1_co_hash_khong_photo_duoc_nhan" if judged is None else str(judged)
        reason = f"{photo_branch} -> {judge_branch}"
        with connect(str(db_path)) as conn:
            broker_rows = conn.execute(
                "SELECT COUNT(*) FROM tg_listings WHERE broker_id=? AND status!='deleted'",
                (new["broker_id"],)).fetchone()[0]
        row = {
            "left_id": left["id"], "right_id": right["id"], "verdict": pair["verdict"],
            "min_hamming": minimum, "left_images": len(left.get("dhashes", ())),
            "right_images": len(right.get("dhashes", ())), "broker_rows": broker_rows,
            "new_common": new_common, "new_common_other_listings": new_common_n,
            "old_common": old_common, "old_common_other_listings": old_common_n,
            "new_flat": new_flat, "old_flat": old_flat,
            "left_bedrooms": left.get("bedrooms"), "right_bedrooms": right.get("bedrooms"),
            "left_district": left.get("district"), "right_district": right.get("district"),
            "left_street": left.get("street"), "right_street": right.get("street"),
            "photo_score": photo_score, "judge_pair": judged, "branch": reason,
        }
        rows.append(row)

    reasons = Counter(row["branch"] for row in rows)
    for row in rows:
        print(label + " " + json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(label + " TỔNG HỢP")
    for reason, count in sorted(reasons.items()):
        print(f"{reason}: {count}")
    return rows, reasons


def legacy_broker_records(records):
    """Recreate the pre-fix phone/missing-phone broker mapping for diagnosis."""
    legacy = {item_id: dict(item) for item_id, item in records.items()}
    phone_to_broker = {}
    for item_id in sorted(legacy):
        phone = legacy[item_id].get("phone") or "__missing__" + item_id
        legacy[item_id]["broker_id"] = phone_to_broker.setdefault(
            phone, 10_000 + len(phone_to_broker))
    return legacy


def g_group_size(item, population):
    return sum(1 for other in population
               if other["broker_id"] == item["broker_id"]
               and street_similar(item.get("street"), other.get("street"))
               and price_within(item.get("price_vnd"), other.get("price_vnd"), 0.15))


def apply_variant(name, base, reason, left, right, population, dino_score=None, threshold=0.88):
    predicted, why = base, reason
    if name in ("T+A", "T+A+G") and predicted and area_far(left.get("area_m2"), right.get("area_m2")):
        return False, None
    if name in ("T+G", "T+A+G") and predicted and why == "fields":
        if max(g_group_size(left, population), g_group_size(right, population)) > 2:
            return False, None
    if name == "T+V" and not predicted and dino_score is not None and float(dino_score) >= threshold:
        return True, "visual"
    if name == "T+2IMG" and predicted and why == "photo" and shared_photos(left, right) < 2:
        return False, None
    if name == "T+COMMON3" and predicted and why == "photo":
        if any(x["same_broker_listings"] >= 3
               for x in photo_match_details(left, right, population)):
            return False, None
    if name == "T+UNIT" and predicted and refs_conflict(left, right):
        return False, None
    return predicted, why


class UnionFind:
    def __init__(self, ids):
        self.parent = {x: x for x in ids}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def wrong_components(records, edges, different_pairs):
    uf = UnionFind(records)
    for left, right in edges:
        uf.union(left, right)
    roots = set()
    for left, right in different_pairs:
        if uf.find(left) == uf.find(right):
            roots.add(uf.find(left))
    return len(roots)


def wrong_component_details(records, edges, different_pairs):
    """Trả thành phần sai, cạnh T và đường nối ngắn nhất tới cặp different."""
    uf = UnionFind(records)
    graph = defaultdict(set)
    for left, right in edges:
        uf.union(left, right)
        graph[left].add(right)
        graph[right].add(left)
    bad = defaultdict(list)
    for left, right in different_pairs:
        if uf.find(left) == uf.find(right):
            bad[uf.find(left)].append((left, right))

    def path_between(start, goal):
        queue = [start]
        previous = {start: None}
        for node in queue:
            if node == goal:
                break
            for nxt in sorted(graph[node]):
                if nxt not in previous:
                    previous[nxt] = node
                    queue.append(nxt)
        if goal not in previous:
            return []
        path = []
        node = goal
        while previous[node] is not None:
            path.append((previous[node], node))
            node = previous[node]
        return list(reversed(path))

    details = []
    for root, labelled in sorted(bad.items()):
        nodes = sorted(item for item in records if uf.find(item) == root)
        component_edges = sorted(edge for edge in edges if edge[0] in nodes and edge[1] in nodes)
        details.append({
            "nodes": nodes,
            "edges": component_edges,
            "different_pairs": sorted(labelled),
            "chains": [{"different": pair, "path": path_between(*pair)} for pair in sorted(labelled)],
        })
    return details


def full_pair_detail(left, right, reason, population):
    matches = photo_match_details(left, right, population)
    fields = ("bedrooms", "price_vnd", "area_m2", "district", "street", "building_name")
    return {
        "left_id": left["id"], "right_id": right["id"], "reason": reason,
        "shared_photos": len(matches),
        "photo_matches": matches,
        "left": {**{key: left.get(key) for key in fields}, "raw_refs": raw_refs(left)},
        "right": {**{key: right.get(key) for key in fields}, "raw_refs": raw_refs(right)},
    }


def metrics(pair_rows):
    counts = Counter()
    reasons = Counter()
    errors = []
    for row in pair_rows:
        truth, pred = row["truth"], row["predicted"]
        counts["TP" if truth and pred else "FP" if pred else "FN" if truth else "TN"] += 1
        if pred:
            reasons[row.get("reason") or "unknown"] += 1
        if truth != pred:
            errors.append(row)
    tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    return {**{k: counts[k] for k in ("TP", "FP", "FN", "TN")},
            "precision": precision, "recall": recall, "reasons": dict(reasons), "errors": errors}


def pair_detail(left, right):
    return {"left_id": left["id"], "right_id": right["id"],
            "left": {k: left.get(k) for k in ("price_vnd", "bedrooms", "street")},
            "right": {k: right.get(k) for k in ("price_vnd", "bedrooms", "street")}}


def evaluate_pairs(name, pairs, records, predictor, population, *, dino_threshold=0.88):
    rows = []
    for pair in pairs:
        left, right = records[str(pair["left_id"])], records[str(pair["right_id"])]
        base, reason = predictor(left, right)
        pred, reason = apply_variant(name, base, reason, left, right, population,
                                     pair.get("dino_score"), dino_threshold)
        truth = pair.get("verdict") == "duplicate" if "verdict" in pair else pair.get("label") == "same"
        rows.append({**pair_detail(left, right), "truth": truth, "predicted": pred,
                     "reason": reason, "label": pair.get("verdict", pair.get("label"))})
    return rows


def missing_counts(pairs, records):
    out = Counter()
    for pair in pairs:
        left, right = records[str(pair["left_id"])], records[str(pair["right_id"])]
        if not left.get("dhashes") or not right.get("dhashes"):
            out["missing_images"] += 1
        if not left.get("street") or not right.get("street"):
            out["missing_street"] += 1
        if left.get("bedrooms") is None or right.get("bedrooms") is None:
            out["missing_bedrooms"] += 1
    out["counted"] = len(pairs)
    return dict(out)


def all_edges(records, predictor, variant, label_score=None, threshold=0.88):
    population = list(records.values())
    edges = set()
    for left, right in itertools.combinations(population, 2):
        if left["broker_id"] != right["broker_id"]:
            continue
        base, reason = predictor(left, right)
        key = frozenset((left["id"], right["id"]))
        score = label_score.get(key) if label_score else None
        yes, _ = apply_variant(variant, base, reason, left, right, population, score, threshold)
        if yes:
            edges.add(tuple(sorted((left["id"], right["id"]))))
    return edges


def b_gate(db, db_listings, db_path, fix, records):
    """Dựng đúng thứ tự test_dupfix_gate.py và trả bốn số cổng."""
    pairs = fix["pairs"]

    def near(a, b):
        return bool(a and b and hamming(a, b) <= 5)

    def shared(new, old):
        return sum(1 for p in new.get("photo_pairs", [])
                   if any(near(x, y) for x in p for q in old.get("photo_pairs", []) for y in q))

    order = list(records)
    two = [(order[i], order[j]) for i in range(len(order)) for j in range(i)
           if shared(records[order[i]], records[order[j]]) >= 2]
    wanted = {p["new"] for p in pairs} | {new for new, _ in two}
    answers = {}
    from db.core import connect
    with connect(str(db_path)) as conn:
        for item_id in order:
            insert_listing(conn, records[item_id])
            conn.commit()
            if item_id in wanted:
                item = records[item_id]
                result = db_listings.find_duplicate_listing(
                    item["broker_id"], parsed=parsed(item), raw_text=item["raw_text"],
                    photo_hashes=hash_groups(item), exclude_id=item_id, path=str(db_path))
                answers[item_id] = None if not result else {
                    "match_by": result.get("match_by"), "id": result["id"],
                    "named": {result["id"]} | {x["id"] for x in result.get("candidates", [])}}
    wrong = [p for p in pairs if p["label"] in ("different", "building")
             and answers[p["new"]] and p["old"] in answers[p["new"]]["named"]]
    fields = [p for p in pairs if p["asked_by"] == "fields"]
    asked_fields = [p for p in fields if answers[p["new"]]
                    and answers[p["new"]]["match_by"] == "fields"
                    and p["old"] in answers[p["new"]]["named"]]
    same = [p for p in pairs if p["label"] == "same"]
    kept = [p for p in same if answers[p["new"]] and answers[p["new"]]["match_by"] == "photo"
            and shared(records[p["new"]], records[answers[p["new"]]["id"]]) >= 1]
    same_home = [(new, old) for new, old in two
                 if records[new].get("bedrooms") is None or records[old].get("bedrooms") is None
                 or float(records[new]["bedrooms"]) == float(records[old]["bedrooms"])]
    kept_two = [(new, old) for new, old in same_home
                if answers[new] and answers[new]["match_by"] == "photo"]
    return {"G1_wrong": len(wrong), "G1_total": 50, "G1b_fields": len(asked_fields),
            "G1b_total": 55, "G2_kept": len(kept), "G2_total": 13,
            "G3_kept": len(kept_two), "G3_total": len(same_home),
            "G2_pairs": [(p["new"], p["old"]) for p in same],
            "G3_pairs": same_home}, answers


def candidate_b_guards(name, gate_b, records, predictor):
    population = list(records.values())
    out = {}
    for guard in ("G2", "G3"):
        kept = 0
        for left_id, right_id in gate_b[f"{guard}_pairs"]:
            left, right = records[left_id], records[right_id]
            base, reason = predictor(left, right)
            yes, _ = apply_variant(name, base, reason, left, right, population)
            kept += int(yes)
        out[guard] = {"kept": kept, "total": len(gate_b[f"{guard}_pairs"])}
    return out


def reask_measure(db, db_listings, db_path, records, t_predictor):
    """5 cặp T gọi trùng; ask -> hold -> 'căn khác' -> gọi lại T."""
    import db.listing_dupupdate as dupupdate
    from intake import review_queue
    from listings import write_core
    # Các hàm hold không nhận path; buộc global connect của chính module vào DB tạm.
    from db.core import connect as real_connect
    original_connect = dupupdate.connect
    dupupdate.connect = lambda path=None: real_connect(str(db_path))
    selected = []
    for left, right in itertools.combinations(records.values(), 2):
        yes, _ = t_predictor(left, right)
        if yes:
            selected.append((left, right))
        if len(selected) == 5:
            break
    asked = reasked = 0
    from db.core import connect
    conn = connect(str(db_path))
    try:
        # Tách từng cặp bằng broker riêng để đường write_core chỉ thấy đúng căn cũ.
        for index, (left0, right0) in enumerate(selected):
            new0, old0 = later_first(left0, right0)
            broker = 90_000 + index
            insert_broker(conn, broker)
            old = dict(old0, id=f"reask:{index}:old", broker_id=broker, observed_at=1.0)
            new = dict(new0, id=f"reask:{index}:new", broker_id=broker, observed_at=2.0)
            insert_listing(conn, old, "submitted")
            insert_listing(conn, new, "draft")
            conn.commit()
            result = write_core.submit_listing(broker, new["id"], source="webapp",
                                               duplicate_action="ask", check_missing=False)
            if result.get("kind") != "possible_duplicate":
                continue
            asked += 1
            duplicate = result["duplicate"]
            old_ids = [duplicate["id"]] + [x["id"] for x in duplicate.get("candidates", [])
                       if x["id"] != duplicate["id"]]
            hold = dupupdate.create_duplicate_hold_once(broker, new["id"], old_ids)
            # Real shared choice path: bot feat_intake.dup_action_cb and web
            # api_canxem.act_api both call review_queue.dup_new.
            review_queue.dup_new(broker, hold["token"], source="bot")
            again = db_listings.find_duplicate_listing(
                broker, parsed=parsed(new), raw_text=new["raw_text"],
                photo_hashes=hash_groups(new), exclude_id=new["id"], path=str(db_path))
            reasked += int(bool(again))
    finally:
        conn.close()
        dupupdate.connect = original_connect
    return {"selected": len(selected), "asked_first": asked, "reasked": reasked}


def fmt_ratio(value):
    return "—" if value is None else f"{100 * value:.1f}%"


def metric_line(name, value):
    return (f"| {name} | {value['TP']} | {value['FP']} | {value['FN']} | {value['TN']} | "
            f"{fmt_ratio(value['precision'])} | {fmt_ratio(value['recall'])} | "
            f"{value.get('wrong_groups', '—')} | {value.get('gate', '—')} |")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnose", action="store_true",
                        help="in trace các cặp A có dHash gần nhưng T trả None")
    parser.add_argument("--fp", action="store_true",
                        help="in chi tiết 6 FP, 7 nhóm nối sai và FP mức chắc chắn")
    args = parser.parse_args(argv)
    before_real = raw_mtime(REAL_DB)
    raw_lines, labels_a, records_a = load_a()
    fix, records_b = load_b()
    primary = [p for p in labels_a if p.get("feat_same_seller") == 1.0 and p.get("verdict") != "skip"]
    secondary = [p for p in labels_a if p.get("feat_same_seller") == 0.0 and p.get("verdict") != "skip"]
    b_pairs = [{"left_id": p["new"], "right_id": p["old"], **p} for p in fix["pairs"]]

    results = []
    diagnosis_rows, diagnosis_reasons = [], Counter()
    legacy_diagnosis_rows, legacy_diagnosis_reasons = [], Counter()
    legacy_split = Counter()
    legacy_caught = Counter()
    report_metrics = {}
    with tempfile.TemporaryDirectory(prefix="dupharness-", ignore_cleanup_errors=True) as tmp:
        temp = Path(tmp)
        # Ràng buộc an toàn: đặt path trước bất kỳ import production nào.
        bootstrap_db = temp / "bootstrap.db"
        os.environ["BOT_DB_PATH"] = str(bootstrap_db)
        sys.path.insert(0, str(ROOT))
        from core import config
        config.DB_PATH = str(bootstrap_db)
        import db
        from db import listings as db_listings

        a_db = temp / "a.db"
        config.DB_PATH = str(a_db)
        build_db(db, a_db, records_a)
        t_a = make_t_engine(db_listings, a_db, records_a)
        d_a = lambda left, right: danang_rule_b_c1(left, right, list(records_a.values()))
        if args.diagnose:
            diagnosis_rows, diagnosis_reasons = diagnose_t_none(
                db_listings, a_db, primary, records_a, t_a)
            results.extend({"type": "diagnosis", **row} for row in diagnosis_rows)

            # Rebuild the exact pre-fix mapping to make the original 7/115
            # result explainable, not merely compare it with the corrected run.
            legacy_records = legacy_broker_records(records_a)
            legacy_db = temp / "a-legacy-brokers.db"
            config.DB_PATH = str(legacy_db)
            build_db(db, legacy_db, legacy_records)
            legacy_t = make_t_engine(db_listings, legacy_db, legacy_records)
            legacy_diagnosis_rows, legacy_diagnosis_reasons = diagnose_t_none(
                db_listings, legacy_db, primary, legacy_records, legacy_t,
                label="DIAG_TRƯỚC_SỬA")
            for pair in primary:
                left = legacy_records[str(pair["left_id"])]
                right = legacy_records[str(pair["right_id"])]
                minimum = min((hamming(a, b) for a in left.get("dhashes", ())
                               for b in right.get("dhashes", ())), default=10**9)
                if minimum > 5:
                    continue
                verdict = pair["verdict"]
                if left["broker_id"] != right["broker_id"]:
                    legacy_split[verdict] += 1
                elif legacy_t(left, right)[0]:
                    legacy_caught[verdict] += 1
            results.append({
                "type": "diagnosis_pre_fix", "broker_split": dict(legacy_split),
                "production_reasons": dict(legacy_diagnosis_reasons),
                "caught": dict(legacy_caught)})
            config.DB_PATH = str(a_db)

        b_db = temp / "b.db"
        config.DB_PATH = str(b_db)
        build_db(db, b_db, records_b, incremental=True)
        gate_b, answers_b = b_gate(db, db_listings, b_db, fix, records_b)
        t_b = make_t_engine(db_listings, b_db, records_b)
        d_b = lambda left, right: danang_rule_b_c1(left, right, list(records_b.values()))

        different = [(str(p["left_id"]), str(p["right_id"]))
                     for p in primary + secondary if p["verdict"] == "different"]
        score_map = {frozenset((str(p["left_id"]), str(p["right_id"]))): p.get("dino_score")
                     for p in primary + secondary}
        variants = ("T", "T+G", "T+A+G", "T+V") + CANDIDATES
        a_population = list(records_a.values())
        b_population = list(records_b.values())
        b_different = [(str(pair["left_id"]), str(pair["right_id"]))
                       for pair in b_pairs if pair.get("label") != "same"]
        t_edges = set()
        t_rows = []
        for name in variants:
            rows = evaluate_pairs(name, primary, records_a, t_a, a_population)
            met = metrics(rows)
            edges = all_edges(records_a, t_a, name, score_map, 0.88)
            if name == "T":
                t_rows, t_edges = rows, edges
            met["wrong_groups"] = wrong_components(records_a, edges, different)
            met["gate"] = "ĐẠT" if met["precision"] is not None and met["precision"] >= 0.97 and met["wrong_groups"] == 0 else "KHÔNG"
            report_metrics[("A-cùng", name)] = met
            results.append({"type": "metrics", "dataset": "A_same_seller", "rule": name,
                            **{k: v for k, v in met.items() if k != "errors"}})
            rows_other = evaluate_pairs(name, secondary, records_a, t_a, a_population)
            om = metrics(rows_other)
            report_metrics[("A-khác", name)] = om
            results.append({"type": "metrics", "dataset": "A_other_seller", "rule": name,
                            **{k: v for k, v in om.items() if k != "errors"}})
            if name != "T+V":
                bm = metrics(evaluate_pairs(name, b_pairs, records_b, t_b, b_population))
                b_edges = all_edges(records_b, t_b, name)
                bm["wrong_groups"] = wrong_components(records_b, b_edges, b_different)
                report_metrics[("B", name)] = bm
                results.append({"type": "metrics", "dataset": "B", "rule": name,
                                **{k: v for k, v in bm.items() if k != "errors"}})

        wrong_details = wrong_component_details(records_a, t_edges, different)
        fp_details = []
        for row in t_rows:
            if row["predicted"] and not row["truth"]:
                fp_details.append(full_pair_detail(
                    records_a[row["left_id"]], records_a[row["right_id"]],
                    row["reason"], a_population))
        candidate_guards = {name: candidate_b_guards(name, gate_b, records_b, t_b)
                            for name in CANDIDATES}
        results.extend({"type": "fp_detail", **item} for item in fp_details)
        results.extend({"type": "wrong_component", "number": number, **item}
                       for number, item in enumerate(wrong_details, 1))
        results.extend({"type": "candidate_b_guards", "rule": name, **guard}
                       for name, guard in candidate_guards.items())

        for dataset, pairs, records, predictor, pop in (
                ("A-cùng", primary, records_a, d_a, a_population),
                ("A-khác", secondary, records_a, d_a, a_population),
                ("B", b_pairs, records_b, d_b, b_population)):
            dm = metrics(evaluate_pairs("D", pairs, records, predictor, pop))
            if dataset == "A-cùng":
                edges = all_edges(records_a, d_a, "D")
                dm["wrong_groups"] = wrong_components(records_a, edges, different)
            report_metrics[(dataset, "D")] = dm
            results.append({"type": "metrics", "dataset": dataset, "rule": "D",
                            **{k: v for k, v in dm.items() if k != "errors"}})

        curve = []
        for threshold in DINO_LEVELS:
            rows = evaluate_pairs("T+V", primary, records_a, t_a, a_population,
                                  dino_threshold=threshold)
            value = metrics(rows)
            curve.append({"threshold": threshold, **{k: value[k] for k in
                          ("TP", "FP", "FN", "TN", "precision", "recall")}})
        results.extend({"type": "dino_curve", **x} for x in curve)

        certain_rows = []
        for pair in primary:
            left, right = records_a[str(pair["left_id"])], records_a[str(pair["right_id"])]
            yes, reason = t_a(left, right)
            certain = (yes and shared_photos(left, right) >= 2
                       and left.get("bedrooms") is not None and right.get("bedrooms") is not None
                       and float(left["bedrooms"]) == float(right["bedrooms"])
                       and price_within(left.get("price_vnd"), right.get("price_vnd"), 0.10))
            if certain:
                certain_rows.append({**pair_detail(left, right), "truth": pair["verdict"] == "duplicate",
                                     "predicted": True, "reason": reason, "label": pair["verdict"]})
        certain = metrics(certain_rows)
        certain_fp = next((full_pair_detail(
            records_a[row["left_id"]], records_a[row["right_id"]], row["reason"], a_population)
            for row in certain_rows if not row["truth"]), None)
        results.append({"type": "certain", **{k: v for k, v in certain.items() if k != "errors"},
                        "count": len(certain_rows), "false_positive": certain_fp})

        # DB riêng cho việc hỏi lại, vẫn trong TemporaryDirectory.
        q_db = temp / "reask.db"
        config.DB_PATH = str(q_db)
        db.init_db(path=str(q_db))
        reask = reask_measure(db, db_listings, q_db, records_a, t_a)
        results.append({"type": "reask", **reask})
        # sqlite3 context managers commit/rollback but do not close.  Ép thu hồi
        # mọi object chu kỳ trước khi TemporaryDirectory xoá file trên Windows.
        from db import core as db_core
        db_core.enable_connection_pool(False)
        config.DB_PATH = str(bootstrap_db)
        gc.collect()

    after_real = raw_mtime(REAL_DB)
    counts_a = Counter(p["verdict"] for p in primary)
    sc1 = (len(primary) == 160 and counts_a == {"duplicate": 115, "different": 45}
           and len(fix["pairs"]) == 77)
    sc2 = (gate_b["G1_wrong"] <= 5 and gate_b["G1b_fields"] == 0
           and gate_b["G2_kept"] == 13 and gate_b["G3_kept"] == 22
           and gate_b["G3_total"] == 22)
    missing = {"A-cùng": missing_counts(primary, records_a),
               "A-khác": missing_counts(secondary, records_a),
               "B": missing_counts(b_pairs, records_b)}
    sc3 = all(v["counted"] == n for v, n in zip(missing.values(), (160, 42, 77)))
    sc4 = before_real == after_real
    checks = {
        "SC1": (sc1, f"A={len(primary)} ({counts_a['duplicate']}/{counts_a['different']}), B={len(fix['pairs'])}"),
        "SC2": (sc2, f"G1={gate_b['G1_wrong']}/50 (<=5), G1b={gate_b['G1b_fields']}/55, "
                       f"G2={gate_b['G2_kept']}/13, G3={gate_b['G3_kept']}/{gate_b['G3_total']}"),
        "SC3": (sc3, "; ".join(f"{k}: ảnh={v.get('missing_images',0)}, đường={v.get('missing_street',0)}, "
                                 f"PN={v.get('missing_bedrooms',0)}, đã đếm={v['counted']}" for k, v in missing.items())),
        "SC4": (sc4, f"{REAL_DB}: trước={before_real}, sau={after_real}"),
    }

    sha = hashlib.sha256(LABELS.read_bytes()).hexdigest()
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = "không đọc được"
    def compact(met):
        return (f"{met['TP']}/{met['FP']}/{met['FN']}/{met['TN']}; "
                f"đúng {fmt_ratio(met['precision'])}; bắt {fmt_ratio(met['recall'])}")

    lines = [
        "# DUPHARNESS — FP và bộ lọc ứng viên",
        "",
        f"- Nguồn A sha256 `{sha}` ({len(raw_lines)} dòng); commit `{commit}`; Python {sys.version.split()[0]}; DB nguồn chỉ đọc.",
        "- Lệnh kiểm: `python .coord/dupharness/harness.py` và `python .coord/dupharness/harness.py --fp`; mã thoát 0 khi SC1–SC4 PASS.",
        "- Tự kiểm: " + "; ".join(f"{key}={'PASS' if ok else 'FAIL'}" for key, (ok, _) in checks.items()),
        "- Cảnh báo: 6 cặp FP này đã được dùng để đặt bộ lọc nên kết quả trên chúng là lạc quan — cần bộ giữ riêng.",
        "",
        "## Bốn tín hiệu (đặt sau T, không sửa production)",
        "",
        "- T+A: lệch diện tích >30% theo Rule B; T+2IMG: ảnh chỉ đủ mạnh khi ≥2 ảnh độc lập; T+COMMON3: ảnh có ở ≥3 tin cùng môi giới là ảnh dùng chung; T+UNIT: mã đầu tin/mã căn/tầng tường minh khác nhau là hai căn.",
        "## Kết quả A và B (TP/FP/FN/TN)",
        "",
        "| Luật | Bộ A; đúng; bắt; nhóm sai; cổng | Bộ B; đúng; bắt; nhóm sai | Giữ G2 / G3 ở B |",
        "|---|---|---|---|",
    ]
    for name in ("T",) + CANDIDATES:
        am, bm = report_metrics[("A-cùng", name)], report_metrics[("B", name)]
        guard = ({"G2": {"kept": gate_b["G2_kept"], "total": gate_b["G2_total"]},
                  "G3": {"kept": gate_b["G3_kept"], "total": gate_b["G3_total"]}}
                 if name == "T" else candidate_guards[name])
        lines.append(f"| {name} | {compact(am)}; nhóm {am['wrong_groups']}; {am['gate']} | "
                     f"{compact(bm)}; nhóm {bm['wrong_groups']} | "
                     f"{guard['G2']['kept']}/{guard['G2']['total']} / "
                     f"{guard['G3']['kept']}/{guard['G3']['total']} |")
    lines += ["## Sáu FP của T", ""]
    for item in fp_details:
        refs = f"mã {item['left']['raw_refs']}≠{item['right']['raw_refs']}" if refs_conflict(
            records_a[item["left_id"]], records_a[item["right_id"]]) else "không bóc được mã mâu thuẫn"
        if item["reason"] == "text":
            why = "text chuẩn hoá giống hệt"
        else:
            distances = ",".join(str(x["distance"]) for x in item["photo_matches"])
            owners = max((x["same_broker_listings"] for x in item["photo_matches"]), default=0)
            why = f"{item['shared_photos']} ảnh chung (d={distances}), ảnh xuất hiện tối đa {owners} tin"
        left, right = item["left"], item["right"]
        lines.append(f"- `{item['left_id']}–{item['right_id']}`: T={item['reason']} vì {why}; "
                     f"PN {left['bedrooms']}/{right['bedrooms']}, giá {left['price_vnd']}/{right['price_vnd']}, "
                     f"DT {left['area_m2']}/{right['area_m2']}; {refs}.")
    lines += ["## Bảy nhóm nối sai", ""]
    for number, item in enumerate(wrong_details, 1):
        paths = ["→".join([chain["path"][0][0]] + [edge[1] for edge in chain["path"]])
                 if chain["path"] else "(không có đường)" for chain in item["chains"]]
        labelled = [f"{a}≠{b}" for a, b in item["different_pairs"]]
        lines.append(f"- Nhóm {number}: chuỗi {', '.join(paths)}; cặp `different`: {', '.join(labelled)}.")
    achieved = [name for name in ("T",) + CANDIDATES
                if report_metrics[("A-cùng", name)]["gate"] == "ĐẠT"]
    lines += [
        f"- Mức chắc chắn: {len(certain_rows)} cặp = TP {certain['TP']}, FP {certain['FP']}; FP duy nhất "
        f"`{certain_fp['left_id']}–{certain_fp['right_id']}` ({certain_fp['shared_photos']} ảnh chung).",
        "- Đạt cổng ≥97% và 0 nhóm nối sai: " + (", ".join(achieved) if achieved else "không có bộ lọc nào"),
    ]

    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    error_rows = []
    for (dataset, name), met in report_metrics.items():
        for row in met["errors"]:
            error_rows.append({"type": "pair_error", "dataset": dataset, "rule": name, **row})
    checks_json = [{"type": "self_check", "id": key, "passed": ok, "detail": detail}
                   for key, (ok, detail) in checks.items()]
    with (HERE / "results.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for item in checks_json + results + error_rows:
            handle.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")

    # Theo đặc tả: toàn bộ self-check được in trước kết quả.
    for key, (ok, detail) in checks.items():
        print(f"[{'PASS' if ok else 'FAIL'}] {key}: {detail}")
    print("KẾT QUẢ CHÍNH (A cùng môi giới)")
    for name in ("T",) + CANDIDATES:
        value = report_metrics[("A-cùng", name)]
        print(f"{name}: TP={value['TP']} FP={value['FP']} FN={value['FN']} TN={value['TN']} "
              f"đúng={fmt_ratio(value['precision'])} bắt={fmt_ratio(value['recall'])} "
              f"nhóm_nối_sai={value.get('wrong_groups','—')} cổng={value.get('gate','—')}")
    if args.fp:
        print("CHI TIẾT 6 FP")
        for number, item in enumerate(fp_details, 1):
            print(f"FP{number} " + json.dumps(item, ensure_ascii=False, sort_keys=True))
        print("CHI TIẾT 7 NHÓM NỐI SAI")
        for number, item in enumerate(wrong_details, 1):
            print(f"NHÓM{number} " + json.dumps(item, ensure_ascii=False, sort_keys=True))
        print("FP MỨC CHẮC CHẮN " + json.dumps(certain_fp, ensure_ascii=False, sort_keys=True))
    print(f"HỎI LẠI: {reask['reasked']}/{reask['asked_first']} (chọn {reask['selected']})")
    return 0 if all(ok for ok, _ in checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
