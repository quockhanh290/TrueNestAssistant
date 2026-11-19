"""KHO-X scan: luat T mo rong cheo moi gioi (judge_pair production, moi tin coi nhu mot moi gioi) tren TOAN BO tin RID
Da Nang (Nha Tot active + Facebook), bo cac canh da co trong 140 cap + nhom Ha Huy Tap, giu nhom co >= 1 canh MOI.

Chi doc. Khong sua production. Khong dung bo 140 cap de chinh luat.
Dong co nhanh (FastCtx) dung lai CHINH _DupContext.judge_pair/photo_score cua production; chi thay phan khoi tao
(doc lai ca bang cho moi tin) va phep dem "anh pho bien" (is_common) bang chi muc dHash. Tu kiem:
  SC-A: tren 224 tin cua bo 140 cap (hash tinh tu anh local, nhu harness_k) dong co nhanh == H.make_t_engine tren moi cap.
  SC-B: tren toan bo RID, mau 150 cap (75 noi + 75 khong noi) so voi _DupContext that tren DB tam day du.
  SC-C: 57 'same' / 0 'different' tren 140 cap (cung so da do trong report_k.md) khi dung hash cua harness.
Chay: python .coord/dupharness/kho_x_scan.py [--out DIR]     -> kho_x_edges.json (+ stats) trong DIR
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import re
import sqlite3
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import harness_k as K  # noqa: E402

RID_ROOT = os.environ.get("RID_ROOT", r"D:\RentInDanang")
NHATOT_JSON = os.path.join(RID_ROOT, "DanangRental", "sale-leads", "hidden_files", "nhatot_recent_180d",
                           "combined.full.with-image-hashes.json")
FB_DB = os.path.join(RID_ROOT, "rental-leads", "rental.db")
HHT_IDS = ["fb:28625708753749327", "fb:28625983350388534", "fb:28626012717052264", "nt:135006800"]
MAX_FANOUT = 40        # mot anh gan > 40 tin = anh pho bien => is_common luon dung => khong tao cap ung vien
MIN_HASHES = 2         # cung dieu kien eligible cua rid_source (RID_SOURCE: toi thieu 2 hash)
SEED = 20261118


# ---- nap RID (sao nguyen tu tools/kho_label/rid_source.py cua lf0c, khong sua) --------------------------------------
def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _phone(value):
    first = re.split(r"[,;/]+", str(value or "").strip())[0]
    digits = re.sub(r"\D", "", first)
    if digits.startswith("84") and len(digits) >= 11:
        digits = "0" + digits[2:]
    return digits or None


def _hex_ok(code):
    try:
        return 0 <= int(str(code), 16) < (1 << 64)
    except (TypeError, ValueError):
        return False


def load_nhatot():
    with open(NHATOT_JSON, encoding="utf-8") as fh:
        rows = json.load(fh)
    out = []
    for row in rows:
        seller = (row.get("seller") or {}).get("account_id")
        if not seller or row.get("listing_status") != "active":
            continue
        hashes = row.get("image_dhashes") or []
        urls = row.get("images") or []
        out.append({
            "uid": f"nt:{row['external_id']}", "ext_id": str(row["external_id"]), "source": "nhatot",
            "seller": f"nt:{seller}", "status": row.get("listing_status"), "url": row.get("source_url"),
            "title": row.get("title") or "", "text": row.get("description") or "",
            "parsed": {"price_vnd": row.get("price_vnd"), "district": row.get("district"),
                       "bedrooms": row.get("bedrooms"), "area_m2": row.get("area_m2"),
                       "building_name": (row.get("project") or {}).get("name") or "",
                       "street": row.get("address") or ""},
            "hashes": {f"i{i}": h for i, h in enumerate(hashes) if _hex_ok(h)},
            "urls": [u for u in urls if isinstance(u, str)],
        })
    return out


def load_facebook():
    conn = sqlite3.connect("file:" + os.path.abspath(FB_DB).replace("\\", "/") + "?mode=ro", uri=True)
    try:
        hashes = defaultdict(dict)
        for post_id, idx, code in conn.execute("SELECT post_id, img_index, phash FROM image_phashes"):
            if _hex_ok(code):
                hashes[str(post_id)][f"i{idx}"] = code
        rows = conn.execute(
            "SELECT id, source_post_id, title, excerpt, full_text, price_vnd, bedrooms, area_m2, district_std,"
            " phones, post_url, image_urls, street_norm FROM listings WHERE qc_verdict='PASS' AND price_vnd>0"
            " AND phones IS NOT NULL AND phones!='' AND district_std IS NOT NULL AND bedrooms IS NOT NULL").fetchall()
    finally:
        conn.close()
    out = []
    for lid, post_id, title, excerpt, full_text, price, beds, area, district, phones, url, image_urls, street in rows:
        seller = _phone(phones)
        hash_map = hashes.get(str(post_id))
        if not seller or not hash_map:
            continue
        try:
            urls = json.loads(image_urls) if image_urls else []
        except ValueError:
            urls = []
        out.append({
            "uid": f"fb:{post_id}", "ext_id": str(post_id), "source": "facebook", "seller": f"fb:{seller}",
            "status": None, "url": url, "title": title or "", "text": full_text or excerpt or "",
            "parsed": {"price_vnd": price, "district": district, "bedrooms": beds, "area_m2": area,
                       "building_name": "", "street": street or ""},
            "hashes": hash_map, "urls": [u for u in urls if isinstance(u, str)] if isinstance(urls, list) else [],
        })
    return out


def eligible(records):
    return [r for r in records
            if (_num(r["parsed"].get("price_vnd")) or 0) > 0 and r["parsed"].get("district")
            and _num(r["parsed"].get("bedrooms")) is not None and len(r["hashes"]) >= MIN_HASHES and r["urls"]]


def to_record(r, order):
    p = r["parsed"]
    return {"id": r["uid"], "broker_id": 1, "phone": r["seller"], "bedrooms": p.get("bedrooms"),
            "area_m2": p.get("area_m2"), "price_vnd": p.get("price_vnd"), "district": p.get("district"),
            "street": p.get("street"), "raw_text": r["text"] or r["title"] or "",
            "observed_at": float(order), "dhashes": [r["hashes"][k] for k in sorted(r["hashes"], key=lambda s: int(s[1:]))],
            "phashes": [], "source": r["source"]}


def order_key(uid):
    return (uid.split(":")[0], int(uid.split(":")[1]))


# ---- dong co nhanh ------------------------------------------------------------------------------------------------
class Engine:
    """judge_pair production cho nhieu cap tren mot DB tam da build bang H.build_db (moi tin = mot moi gioi)."""

    def __init__(self, db_listings, db_path, records):
        from db.core import connect
        from contextlib import closing
        from db import same_unit
        self.m = db_listings
        self.records = records
        with closing(connect(str(db_path))) as conn:
            rows = conn.execute("SELECT * FROM tg_listings WHERE status != 'deleted'").fetchall()
        self.stored = {}
        self.codes_by_owner = {}
        for row in rows:
            d = db_listings._listing_dict(row)
            self.stored[d["id"]] = d
            self.codes_by_owner[d["id"]] = db_listings._DupContext.stored_codes(d)
        self.index = same_unit._Index()
        self.flat = []
        for oid, codes in self.codes_by_owner.items():
            for c in codes:
                if db_listings._is_hex(c):
                    x = int(c, 16)
                    self.flat.append((oid, x))
                    self.index.add(x, oid)
        self.near_owners = {}
        self.ctx = {}
        outer = self

        class FastCtx(db_listings._DupContext):
            def is_common(self, code, owner_id):
                key = (code, owner_id)
                cache = outer.common_cache
                if key in cache:
                    return cache[key]
                result = db_listings._flat_hash(code)
                if not result and db_listings._is_hex(code):
                    owners = outer.owners_near(int(code, 16)) - {owner_id}
                    result = len(owners) >= 3
                cache[key] = result
                return result

        self.FastCtx = FastCtx
        self.common_cache = {}

    def owners_near(self, x):
        got = self.near_owners.get(x)
        if got is None:
            got = {tag for _, tag in self.index.near(x)}
            self.near_owners[x] = got
        return got

    def context(self, new_id):
        ctx = self.ctx.get(new_id)
        if ctx is not None:
            return ctx
        m = self.m
        rec = self.records[new_id]
        ctx = object.__new__(self.FastCtx)
        ctx.exclude_id = new_id
        ctx.candidates = []
        groups = [tuple(x for x in pair if x) for pair in (rec.get("photo_pairs") or [(v,) for v in rec.get("dhashes", ())])]
        ctx.photo_groups = [g for g in groups if g]
        ctx.new_has_codes = bool(ctx.photo_groups or self.codes_by_owner.get(new_id))
        ctx._flat_codes = self.flat
        ctx._common_cache = {}
        ctx.usable_groups = []
        for group in ctx.photo_groups:
            kept = tuple(c for c in group if not ctx.is_common(c, new_id))
            if kept:
                ctx.usable_groups.append(kept)
        self.ctx[new_id] = ctx
        return ctx

    def judge(self, left_id, right_id):
        a, b = self.records[left_id], self.records[right_id]
        new, old = H.later_first(a, b)
        ctx = self.context(new["id"])
        reason = ctx.judge_pair(H.parsed(new), new.get("raw_text") or "", self.stored[old["id"]])
        return reason


def candidates(engine, records):
    """Cap ung vien: chia se mot ma anh gan nhau (<=5 bit), hoac cung van ban chuan hoa. Anh gan > MAX_FANOUT tin bi bo
    (production coi la anh pho bien: is_common=True cho moi chu so huu => khong the noi)."""
    from db.paste_drafts import _normal_intake_text
    cands = set()
    for x_owner, x in engine.flat:
        near = engine.owners_near(x)
        if len(near) > MAX_FANOUT:
            continue
        for other in near:
            if other != x_owner:
                cands.add((x_owner, other) if x_owner < other else (other, x_owner))
    by_text = defaultdict(list)
    for rid, rec in records.items():
        t = _normal_intake_text(rec.get("raw_text"))
        if t:
            by_text[t].append(rid)
    text_pairs = 0
    for ids in by_text.values():
        if 1 < len(ids) <= MAX_FANOUT:
            for a, b in itertools.combinations(sorted(ids), 2):
                if (a, b) not in cands:
                    text_pairs += 1
                cands.add((a, b))
    return cands, text_pairs, sum(1 for v in by_text.values() if len(v) > MAX_FANOUT)


def union_find(edges):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in edges:
        parent[find(a)] = find(b)
    groups = defaultdict(list)
    for x in list(parent):
        groups[find(x)].append(x)
    return [sorted(g, key=order_key) for g in groups.values()]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    args = ap.parse_args()
    out_dir = Path(args.out)
    t0 = time.time()
    stats = {"seed": SEED}
    with tempfile.TemporaryDirectory(prefix="khox-", ignore_cleanup_errors=True) as tmp:
        temp = Path(tmp)
        os.environ["BOT_DB_PATH"] = str(temp / "bootstrap.db")
        sys.path.insert(0, str(H.ROOT))
        from core import config
        config.DB_PATH = str(temp / "bootstrap.db")
        import db
        from db import listings as db_listings
        from media import photos as photos_mod

        # ---- SC-A / SC-C: bo 140 cap voi hash tinh tu anh local (cung nguon harness_k)
        pairs, labels, rec_prod, info = K.load_k(photos_mod)
        rec_x = K.merged(rec_prod)
        known_pairs = {frozenset((p["a"], p["b"])) for p in pairs}
        known_pairs |= {frozenset(e) for e in itertools.combinations(HHT_IDS, 2)}
        path_k = temp / "k_x.db"
        config.DB_PATH = str(path_k)
        H.build_db(db, path_k, rec_x)
        slow = H.make_t_engine(db_listings, path_k, rec_x)
        fast_k = Engine(db_listings, path_k, rec_x)
        diff = 0
        n_cmp = 0
        t_edges_224 = set()
        for a, b in itertools.combinations(sorted(rec_x), 2):
            s, _ = slow(rec_x[a], rec_x[b])
            f = bool(fast_k.judge(a, b))
            n_cmp += 1
            diff += (s != f)
            if f:
                t_edges_224.add((a, b))
        stats["SC_A"] = {"pairs_compared": n_cmp, "mismatch": diff, "pass": diff == 0}
        tp = fp = fn = tn = 0
        for p in pairs:
            lab = labels[p["pair_id"]]
            if lab == "skip":
                continue
            pred = bool(fast_k.judge(p["a"], p["b"]))
            tp += pred and lab == "same"
            fp += pred and lab == "different"
            fn += (not pred) and lab == "same"
            tn += (not pred) and lab == "different"
        stats["SC_C"] = {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "expect": "57/0/27/52 (report_k.md)",
                         "pass": (tp, fp, fn, tn) == (57, 0, 27, 52)}
        print("SC-A", stats["SC_A"], flush=True)
        print("SC-C", stats["SC_C"], flush=True)
        del slow, fast_k

        # ---- Toan bo RID (hash RID: NT dHash, FB image_phashes; KHONG co pHash tinh lai)
        nt, fb = load_nhatot(), load_facebook()
        rows = eligible(nt + fb)
        rows.sort(key=lambda r: order_key(r["uid"]))
        rec_all = {r["uid"]: to_record(r, i + 1) for i, r in enumerate(rows)}
        by_uid = {r["uid"]: r for r in rows}
        stats["rid"] = {"nhatot_active_raw": len(nt), "facebook_raw": len(fb), "eligible": len(rows),
                        "eligible_nt": sum(1 for r in rows if r["source"] == "nhatot"),
                        "eligible_fb": sum(1 for r in rows if r["source"] == "facebook"),
                        "sellers": len({r["seller"] for r in rows})}
        print("RID", stats["rid"], flush=True)
        path_all = temp / "all.db"
        config.DB_PATH = str(path_all)
        H.build_db(db, path_all, rec_all)
        eng = Engine(db_listings, path_all, rec_all)
        cands, text_pairs, big_text_blocks = candidates(eng, rec_all)
        stats["candidates"] = {"pairs": len(cands), "by_text_only": text_pairs, "text_blocks_over_fanout": big_text_blocks,
                               "elapsed_s": round(time.time() - t0)}
        print("cands", stats["candidates"], flush=True)
        edges = {}
        for i, (a, b) in enumerate(sorted(cands)):
            reason = eng.judge(a, b)
            if reason:
                edges[(a, b)] = reason
            if i and i % 50000 == 0:
                print("judged", i, len(edges), round(time.time() - t0), flush=True)
        stats["t_edges_total"] = len(edges)
        stats["t_edges_by_reason"] = dict(Counter(edges.values()))
        stats["edges_cross_seller"] = sum(1 for (a, b) in edges if by_uid[a]["seller"] != by_uid[b]["seller"])
        stats["edges_same_seller"] = len(edges) - stats["edges_cross_seller"]
        stats["edges_by_source"] = dict(Counter("|".join(sorted((by_uid[a]["source"], by_uid[b]["source"]))) for a, b in edges))

        # ---- SC-B: mau 150 cap so voi _DupContext that tren DB tam day du
        rnd = random.Random(SEED)
        pos = rnd.sample(sorted(edges), min(75, len(edges)))
        neg_pool = [c for c in sorted(cands) if c not in edges]
        neg = rnd.sample(neg_pool, min(75, len(neg_pool)))
        mismatch = 0
        real_ctx = {}
        for a, b in pos + neg:
            ra, rb = rec_all[a], rec_all[b]
            new, old = H.later_first(ra, rb)
            if new["id"] not in real_ctx:
                real_ctx[new["id"]] = db_listings._DupContext(
                    new["broker_id"], photo_hashes=H.hash_groups(new), exclude_id=new["id"], path=str(path_all))
            real = real_ctx[new["id"]].judge_pair(H.parsed(new), new.get("raw_text") or "",
                                                  db_listings.get_listing(old["id"], path=str(path_all)))
            fast = eng.judge(a, b)
            mismatch += (bool(real) != bool(fast))
        stats["SC_B"] = {"sampled": len(pos) + len(neg), "positives": len(pos), "mismatch": mismatch, "pass": mismatch == 0}
        print("SC-B", stats["SC_B"], flush=True)
        config.DB_PATH = str(temp / "bootstrap.db")
        from db import core as db_core
        db_core.enable_connection_pool(False)

    # ---- canh moi, nhom
    new_edges = {e: r for e, r in edges.items() if frozenset(e) not in known_pairs}
    known_hit = {e: r for e, r in edges.items() if frozenset(e) in known_pairs}
    groups_all = union_find(edges)
    new_nodes = {x for e in new_edges for x in e}
    groups = [g for g in groups_all if set(g) & new_nodes]
    sizes = Counter(len(g) for g in groups)
    stats["known_edges_hit_by_t"] = len(known_hit)
    stats["new_edges"] = len(new_edges)
    stats["groups_with_new_edge"] = len(groups)
    stats["group_size_distribution"] = dict(sorted(sizes.items()))
    stats["largest_group"] = max((len(g) for g in groups), default=0)
    stats["tins_in_groups"] = sum(len(g) for g in groups)
    stats["new_edges_by_reason"] = dict(Counter(new_edges.values()))
    stats["new_edges_cross_seller"] = sum(1 for (a, b) in new_edges if by_uid[a]["seller"] != by_uid[b]["seller"])
    stats["new_edges_by_source"] = dict(Counter("|".join(sorted((by_uid[a]["source"], by_uid[b]["source"]))) for a, b in new_edges))
    stats["elapsed_s"] = round(time.time() - t0)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"stats": stats,
               "new_edges": [{"a": a, "b": b, "reason": r, "seller_a": by_uid[a]["seller"], "seller_b": by_uid[b]["seller"]}
                             for (a, b), r in sorted(new_edges.items())],
               "groups": groups}
    (out_dir / "kho_x_edges.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "kho_x_cards.json").write_text(json.dumps({u: {"source": by_uid[u]["source"], "seller": by_uid[u]["seller"],
        "url": by_uid[u]["url"], "title": by_uid[u]["title"], "text": by_uid[u]["text"], "parsed": by_uid[u]["parsed"],
        "urls": by_uid[u]["urls"], "hashes": by_uid[u]["hashes"]} for g in groups for u in g}, ensure_ascii=False),
        encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
