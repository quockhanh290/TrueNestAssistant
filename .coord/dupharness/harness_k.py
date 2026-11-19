"""DUPHARNESS-K: do luat trung tren BO KIEM 140 cap late-fusion (Khanh cham tay).

KHONG dung bo kiem de chinh bat ky nnguong/luat nao. Moi nguong lay co dinh tu harness.py (bo A):
dHash/pHash <= 5 bit (production), area_far 30%, G > 2 tin, DINO 0.88 + 5 muc duong cong, chac chan = >=2 anh + cung PN + gia +-10%.
Chay mot lan: python .coord/dupharness/harness_k.py   -> report_k.md + results_k.jsonl
Import lai harness.py (khong sua). Production chi duoc import SAU khi BOT_DB_PATH tro vao tep tam.
"""
from __future__ import annotations

import hashlib
import importlib
import itertools
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402

ROOT = H.ROOT
PAIRS = Path(r"D:\TrueNest\lf0c\tools\kho_label\pairs.jsonl")
LABELS_K = Path(r"C:\Users\quock\AppData\Local\Temp\claude\72bf9592db3b4ec4\c6576129-2331-4f68-946c-edde7bebaa98\scratchpad\labels-dump\labels.jsonl")
DATA_ROOT = Path(r"D:\TrueNest\kho_label_data")
EMB_DB = Path(r"D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline\data\cache\nhatot_semantic_embeddings.sqlite")
DINO_VERSION = "dinov2-vits14-cls-v1:dinov2_vits14"
HASH_CACHE = Path(tempfile.gettempdir()) / "dupharness_k_hashcache.json"
VARIANTS = ("T", "T+A", "T+G", "T+A+G", "T+V")
DINO_PRIMARY = 0.88  # co dinh tu harness.py (bo A)
MAX_PHOTOS = 7
CDN_KEY = re.compile(r"/([0-9a-f]{32})-\d+\.\w+$")


def safe_uid(uid):
    return re.sub(r"[^A-Za-z0-9_\-]", "_", str(uid))


def local_image(card_id, index, source):
    folder = DATA_ROOT / ("images" if source == "nhatot" else "fb_images") / safe_uid(card_id)
    for ext in (("jpg", "png", "webp") if source == "nhatot" else ("bin", "jpg", "png", "webp")):
        p = folder / f"{index}.{ext}"
        if p.is_file():
            return p
    return None


def load_hash_cache():
    try:
        return json.loads(HASH_CACHE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def compute_hashes(photos_mod, cache, path):
    st = path.stat()
    key = f"{path}|{st.st_mtime_ns}|{st.st_size}"
    if key not in cache:
        cache[key] = [photos_mod.compute_dhash(str(path)), photos_mod.compute_phash(str(path))]
    return cache[key]


def load_k(photos_mod):
    """Tra (pairs, labels, records, image_info, dhash_by_url)."""
    pairs = [json.loads(x) for x in PAIRS.read_text(encoding="utf-8").split("\n") if x.strip()]
    labels = {}
    for x in LABELS_K.read_text(encoding="utf-8").split("\n"):
        if x.strip():
            d = json.loads(x)
            labels[d["pair_id"]] = d["label"]
    cards = {}
    for p in pairs:
        for c in p["cards"].values():
            cards[c["id"]] = c
    sellers = sorted({c["seller"] for c in cards.values()})
    broker_of = {s: 20_000 + i for i, s in enumerate(sellers)}
    order = {cid: i for i, cid in enumerate(sorted(cards, key=lambda x: (x.split(":")[0], int(x.split(":")[1]))), 1)}
    cache = load_hash_cache()
    records, info = {}, {}
    for cid, c in cards.items():
        dh, ph, pp, missing, used = [], [], [], 0, []
        for i, url in enumerate(c["urls"][:MAX_PHOTOS]):
            f = local_image(cid, i, c["source"])
            if f is None:
                missing += 1
                continue
            d, p = compute_hashes(photos_mod, cache, f)
            if d:
                dh.append(d)
            if p:
                ph.append(p)
            if d or p:
                pp.append((d, p))
                used.append((i, url, d, p))
        records[cid] = {
            "id": cid, "broker_id": broker_of[c["seller"]], "phone": c["seller"],
            "bedrooms": c.get("bedrooms"), "area_m2": c.get("area_m2"), "price_vnd": c.get("price_vnd"),
            "district": c.get("district"), "street": c.get("street"),
            "raw_text": c.get("text") or c.get("title") or "",
            "observed_at": float(order[cid]), "dhashes": dh, "phashes": ph,
            "photo_pairs": [tuple(x for x in t if x) for t in pp], "source": c["source"],
        }
        info[cid] = {"n_urls": len(c["urls"][:MAX_PHOTOS]), "n_local": len(c["urls"][:MAX_PHOTOS]) - missing,
                     "used": used}
    try:
        HASH_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    except Exception:
        pass
    return pairs, labels, records, info


def merged(records):
    return {k: {**v, "broker_id": 1} for k, v in records.items()}


def sc5_dhash_vs_evidence(cards_info, records):
    """dHash tinh lai tu anh local phai khop media_fingerprints.dhash (khop theo URL anh)."""
    with H.ro_connect(H.EVIDENCE) as conn:
        rows = conn.execute("SELECT external_id,media_index,image_url,dhash FROM media_fingerprints "
                            "WHERE source='nhatot'").fetchall()
    by_url, by_ext = {}, defaultdict(list)
    for r in rows:
        by_url[r["image_url"]] = r["dhash"]
        by_ext[str(r["external_id"])].append((r["media_index"], r["dhash"]))
    total = match = no_ev_listing = no_ev_photo = 0
    hist = Counter()
    kinds = Counter()
    listings_in = set()
    for cid, inf in cards_info.items():
        if not cid.startswith("nt:"):
            continue
        ext = cid.split(":")[1]
        if ext not in by_ext:
            no_ev_listing += 1
            continue
        listings_in.add(cid)
        for i, url, d, _p in inf["used"]:
            ev = by_url.get(url)
            if ev is None:
                no_ev_photo += 1
                continue
            total += 1
            if d == ev:
                match += 1
                continue
            dist = H.hamming(d, ev)
            hist[dist] += 1
            comp = (int(d, 16) ^ 0xFFFFFFFFFFFFFFFF)
            if comp == int(ev, 16):
                kinds["bit_dao_toan_bo"] += 1
            else:
                near = min(H.hamming(d, e) for _, e in by_ext[ext])
                kinds["lech_gan_(<=5 bit)" if dist <= 5 else ("khop_voi_anh_khac_cung_tin" if near == 0 else "lech_xa")] += 1
    return {"total": total, "match": match, "listings_in_evidence": len(listings_in),
            "nt_cards_not_in_evidence": no_ev_listing, "photos_without_evidence_row": no_ev_photo,
            "mismatch_hamming_hist": dict(sorted(hist.items())), "mismatch_kinds": dict(kinds)}


def dino_scores(pairs, cards_info):
    """semantic_score = min(chamferAB, chamferBA) tren vector DINOv2 da cache (cung cong thuc semantic_image_matcher.py)."""
    import numpy as np
    conn = H.ro_connect(EMB_DB)
    def vecs(cid):
        out = []
        for i, url, _d, _p in cards_info[cid]["used"]:
            m = CDN_KEY.search(url)
            if not m:
                continue
            row = conn.execute("SELECT dims,vector FROM embeddings WHERE cache_key=? AND model_version=?",
                               (m.group(1), DINO_VERSION)).fetchone()
            if row:
                out.append(np.frombuffer(row["vector"], dtype=np.float16).astype(np.float32))
        return np.stack(out) if out else None
    cache, scores, cover = {}, {}, Counter()
    for p in pairs:
        a, b = p["a"], p["b"]
        if not (a.startswith("nt:") and b.startswith("nt:")):
            cover["khong_phai_NT-NT"] += 1
            continue
        for x in (a, b):
            if x not in cache:
                cache[x] = vecs(x)
        va, vb = cache[a], cache[b]
        if va is None or vb is None:
            cover["NT-NT_thieu_embedding"] += 1
            continue
        sim = va @ vb.T
        scores[p["pair_id"]] = float(min(sim.max(axis=1).mean(), sim.max(axis=0).mean()))
        cover["do_duoc"] += 1
    conn.close()
    return scores, dict(cover)


def common_photos(left, right):
    """So anh trai co ma (dHash HOAC pHash) trong <=5 bit voi anh phai (cung quy uoc production)."""
    n = 0
    for g in left.get("photo_pairs", ()):
        if any(H.hamming(a, b) <= 5 for a in g for b in right.get("dhashes", []) + right.get("phashes", [])):
            n += 1
    return n


def evaluate(name, pairs, labels, records, predictor, population, dino):
    rows = []
    for p in pairs:
        l, r = records[p["a"]], records[p["b"]]
        base, reason = predictor(l, r)
        pred, reason = H.apply_variant(name, base, reason, l, r, population, dino.get(p["pair_id"]), DINO_PRIMARY)
        rows.append({"pair_id": p["pair_id"], "a": p["a"], "b": p["b"], "group": p["group"], "kind": p["kind"],
                     "truth": labels[p["pair_id"]] == "same", "predicted": bool(pred), "reason": reason,
                     "price": [l.get("price_vnd"), r.get("price_vnd")], "bedrooms": [l.get("bedrooms"), r.get("bedrooms")],
                     "street": [l.get("street"), r.get("street")], "rule_f_same": p["rule_f_same"]})
    return rows


def met(rows):
    m = H.metrics(rows)
    m.pop("errors", None)
    m["n"] = len(rows)
    return m


def fmt(m):
    pr = H.fmt_ratio(m["precision"])
    rc = H.fmt_ratio(m["recall"])
    return f"{m['TP']}/{m['FP']}/{m['FN']}/{m['TN']} (n={m['n']}); dung {pr}; bat {rc}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    MAIN_DB = Path("D:/TrueNest/TrueNestAssistant/broker_bot.db")
    before_real = (H.raw_mtime(H.REAL_DB), H.raw_mtime(MAIN_DB))
    out = []  # results_k.jsonl rows
    with tempfile.TemporaryDirectory(prefix="dupharness-k-", ignore_cleanup_errors=True) as tmp:
        temp = Path(tmp)
        boot = temp / "bootstrap.db"
        os.environ["BOT_DB_PATH"] = str(boot)
        sys.path.insert(0, str(ROOT))
        from core import config
        config.DB_PATH = str(boot)
        import db
        from db import listings as db_listings
        from media import photos as photos_mod

        pairs, labels, rec_prod, info = load_k(photos_mod)
        rec_x = merged(rec_prod)
        pairs_eval = [p for p in pairs if labels[p["pair_id"]] != "skip"]
        lab_counts = Counter(labels[p["pair_id"]] for p in pairs)
        sc5 = sc5_dhash_vs_evidence(info, rec_prod)
        dino, dino_cover = dino_scores(pairs_eval, info)

        # DB tam: prod (broker theo seller) va x (mot broker, gia dinh mo rong).
        dbs = {}
        for mode, recs in (("prod", rec_prod), ("x", rec_x)):
            path = temp / f"k_{mode}.db"
            config.DB_PATH = str(path)
            H.build_db(db, path, recs)
            dbs[mode] = (path, recs, H.make_t_engine(db_listings, path, recs))
        # Kiem duong T tren bo B (SC2 cu): harness T van dung duong production.
        fix, rec_b = H.load_b()
        b_db = temp / "b.db"
        config.DB_PATH = str(b_db)
        H.build_db(db, b_db, rec_b, incremental=True)
        gate_b, _ = H.b_gate(db, db_listings, b_db, fix, rec_b)

        different_pairs = [(p["a"], p["b"]) for p in pairs_eval if labels[p["pair_id"]] == "different"]
        all_rows = {}
        edges_cache = {}
        for mode in ("prod", "x"):
            path, recs, t_engine = dbs[mode]
            population = list(recs.values())
            d_engine = (lambda l, r, _p=population: H.danang_rule_b_c1(l, r, _p))
            rules = [(v, t_engine) for v in VARIANTS] + [("D", d_engine)]
            for name, engine in rules:
                variant = "T" if name == "D" else name
                rows = evaluate(variant if name != "D" else "D", pairs_eval, labels, recs, engine, population, dino)
                all_rows[(mode, name)] = rows
                # Union-find tren toan bo tin (224), cac cap cung "broker" (prod) hoac moi cap (x).
                edges = set()
                for l, r in itertools.combinations(population, 2):
                    if l["broker_id"] != r["broker_id"]:
                        continue
                    base, reason = engine(l, r)
                    yes, _ = H.apply_variant(variant, base, reason, l, r, population, None, DINO_PRIMARY)
                    if yes:
                        edges.add(tuple(sorted((l["id"], r["id"]))))
                if name == "T+V":
                    # V chi lam duoc tren cap co diem DINO (NT-NT thuoc bo kiem); them canh cho cap do.
                    for p in pairs_eval:
                        s = dino.get(p["pair_id"])
                        if s is not None and s >= DINO_PRIMARY:
                            edges.add(tuple(sorted((p["a"], p["b"]))))
                edges_cache[(mode, name)] = edges
        config.DB_PATH = str(boot)
        from db import core as db_core
        db_core.enable_connection_pool(False)
        import gc
        gc.collect()

    # ---- Tong hop
    results = {}
    for (mode, name), rows in all_rows.items():
        m = met(rows)
        edges = edges_cache[(mode, name)]
        recs = rec_prod
        wrong = H.wrong_component_details(recs, edges, different_pairs)
        m["wrong_groups"] = len(wrong)
        by_group = {g: met([r for r in rows if r["group"] == g]) for g in ("cross_broker", "same_broker")}
        kinds = sorted({r["kind"] for r in rows})
        by_kind = {k: met([r for r in rows if r["kind"] == k]) for k in kinds}
        tp_same = m["TP"]
        gate = {"fp0": m["FP"] == 0, "recall_gt_19": tp_same > 19, "uf0": len(wrong) == 0}
        gate["pass"] = all(gate.values())
        results[(mode, name)] = {"all": m, "by_group": by_group, "by_kind": by_kind, "gate": gate, "wrong": wrong,
                                 "edges": len(edges)}
        out.append({"type": "metrics", "mode": mode, "rule": name, **m, "gate": gate,
                    "by_group": by_group, "by_kind": by_kind})
        out.extend({"type": "pair", "mode": mode, "rule": name, **r} for r in rows)
        out.extend({"type": "wrong_group", "mode": mode, "rule": name, **w} for w in wrong)

    # Duong cong DINO (T+V, 5 muc co dinh) tren cap do duoc
    curve = []
    t_rows = {r["pair_id"]: r for r in all_rows[("prod", "T")]}
    for th in H.DINO_LEVELS:
        rows = []
        for pid, r in t_rows.items():
            pred = r["predicted"] or (dino.get(pid) is not None and dino[pid] >= th)
            rows.append({**r, "predicted": pred})
        m = met(rows)
        curve.append({"threshold": th, **{k: m[k] for k in ("TP", "FP", "FN", "TN", "precision", "recall", "n")}})
        out.append({"type": "dino_curve", "mode": "prod", "threshold": th, **{k: m[k] for k in ("TP", "FP", "FN", "TN", "n")}})

    # Muc chac chan (T prod va x): >=2 anh chung (dHash hoac pHash) + cung PN + gia +-10%
    certain = {}
    for mode in ("prod", "x"):
        recs = dbs[mode][1]
        rows = []
        for r in all_rows[(mode, "T")]:
            if not r["predicted"]:
                continue
            l, rr = recs[r["a"]], recs[r["b"]]
            ok = (common_photos(l, rr) >= 2 and l.get("bedrooms") is not None and rr.get("bedrooms") is not None
                  and float(l["bedrooms"]) == float(rr["bedrooms"])
                  and H.price_within(l.get("price_vnd"), rr.get("price_vnd"), 0.10))
            if ok:
                rows.append(r)
        certain[mode] = met(rows)
        out.append({"type": "certain", "mode": mode, **certain[mode]})

    # Baseline rule_f_same hien tai
    base_rows = [{"truth": labels[p["pair_id"]] == "same", "predicted": bool(p["rule_f_same"]),
                  "group": p["group"], "kind": p["kind"]} for p in pairs_eval]
    base = met(base_rows)

    # ---- Tu kiem
    miss = Counter()
    for p in pairs:
        for cid in (p["a"], p["b"]):
            pass
        l, r = rec_prod[p["a"]], rec_prod[p["b"]]
        if not l["dhashes"] or not r["dhashes"]:
            miss["thieu_anh"] += 1
        if not l.get("street") or not r.get("street"):
            miss["thieu_duong"] += 1
        if l.get("bedrooms") is None or r.get("bedrooms") is None:
            miss["thieu_PN"] += 1
    miss["da_dem"] = len(pairs)
    n_img_missing = sum(i["n_urls"] - i["n_local"] for i in info.values())
    n_img_total = sum(i["n_urls"] for i in info.values())
    n_no_hash = sum(1 for r in rec_prod.values() if not r["dhashes"])
    by_src = Counter()
    for cid, r in rec_prod.items():
        by_src[(r["source"], "co_dHash" if r["dhashes"] else "KHONG_dHash")] += 1
        by_src[(r["source"], "co_pHash" if r["phashes"] else "KHONG_pHash")] += 1
    after_real = (H.raw_mtime(H.REAL_DB), H.raw_mtime(MAIN_DB))
    sc2 = (gate_b["G1_wrong"] <= 5 and gate_b["G1b_fields"] == 0 and gate_b["G2_kept"] == 13
           and gate_b["G3_kept"] == 22 and gate_b["G3_total"] == 22)
    checks = {
        "SC1": (len(pairs) == 140 and lab_counts == {"same": 83, "different": 53, "skip": 4},
                f"{len(pairs)} cap, nhan {dict(lab_counts)}"),
        "SC2": (sc2, f"duong T tren bo B: G1={gate_b['G1_wrong']}/50 (<=5), G1b={gate_b['G1b_fields']}/55, "
                     f"G2={gate_b['G2_kept']}/13, G3={gate_b['G3_kept']}/{gate_b['G3_total']}"),
        "SC3": (miss["da_dem"] == 140, f"140 cap: thieu anh={miss['thieu_anh']}, thieu duong={miss['thieu_duong']}, "
                                       f"thieu PN={miss['thieu_PN']}; anh local thieu {n_img_missing}/{n_img_total}; "
                                       f"tin khong co dHash nao={n_no_hash}/224"),
        "SC4": (after_real[0] == before_real[0], f"broker_bot.db worktree (khong ton tai): truoc={before_real[0]}, sau={after_real[0]}; DB chinh cua bot dang chay (thong tin, KHONG phai tieu chi vi bot tu ghi): truoc={before_real[1]}, sau={after_real[1]}; harness chi mo DB tam qua BOT_DB_PATH"),
        "SC5": (sc5["total"] > 0 and sc5["match"] == sc5["total"],
                f"dHash local khop evidence {sc5['match']}/{sc5['total']} anh ({sc5['listings_in_evidence']} tin NT trong evidence, "
                f"{sc5['nt_cards_not_in_evidence']} tin NT khong co trong evidence); lech: {sc5['mismatch_hamming_hist']} {sc5['mismatch_kinds']}"),
    }
    out.insert(0, {"type": "self_checks", **{k: {"pass": v[0], "detail": v[1]} for k, v in checks.items()}})
    out.append({"type": "baseline_rule_f", **base})
    out.append({"type": "dino_cover", **dino_cover})

    sha = hashlib.sha256(LABELS_K.read_bytes()).hexdigest()
    sha_p = hashlib.sha256(PAIRS.read_bytes()).hexdigest()
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = "khong doc duoc"
    n_lab = sum(1 for x in LABELS_K.read_text(encoding="utf-8").split(chr(10)) if x.strip())
    n_pair = sum(1 for x in PAIRS.read_text(encoding="utf-8").split(chr(10)) if x.strip())

    L = ["# DUPHARNESS-K - bo kiem 140 cap late-fusion (do mot lan, khong chinh gi tu day)", ""]
    L += [f"- Nhan Khanh: `{LABELS_K}` sha256 `{sha}` ({n_lab} dong). Cap: `{PAIRS}` sha256 `{sha_p}` ({n_pair} dong).",
          f"- Commit TrueNest `{commit}` (+ tep harness_k.py chua commit luc chay neu dang sua); Python {sys.version.split()[0]}; production import sau BOT_DB_PATH tam; DB nguon mo mode=ro.",
          "- LUU Y MAU LECH: 140 cap KHONG ngau nhien, duoc chon o vung luat hien tai chua chac (dac biet 'mot anh chung lech quan', 'chi anh toa nha', 'cung thong so khong anh'). So lieu o day khong ngoai suy ra toan bo kho; chi dung so sanh cac luat voi nhau tren cung mau.",
          "- Bo kiem KHONG duoc dung chinh nguong. Nguong co dinh tu bo A/spec: hamming<=5, DT lech>30%, G>2 tin, DINO 0.88 (5 muc duong cong), chac chan = >=2 anh + cung PN + gia +-10%. Neu can xem ket qua nay de chinh gi thi bo kiem het hieu luc.",
          f"- Danh gia tren n=136 (bo 4 skip); nhan {dict(lab_counts)} tren 140.", ""]
    L += ["## Tu kiem (SC)", ""] + [f"- [{'PASS' if ok else 'FAIL'}] {k}: {d}" for k, (ok, d) in checks.items()]
    L += ["", "## Du lieu anh / dHash / pHash", "",
          f"- dHash+pHash tinh bang `media.photos.compute_dhash/compute_phash` cua production (PIL {__import__('PIL').__version__}), tren anh local; thu tu ma hoa nhu T: moi anh = nhom (dHash,pHash), tung ma so voi nguong <=5 bit.",
          "- Phan nguon: " + ", ".join(f"{k[0]}/{k[1]}={v}" for k, v in sorted(by_src.items())),
          f"- Anh local thieu: {n_img_missing}/{n_img_total} (ghi nhan, khong tai them).",
          "- SC5 chi kiem duoc dHash (evidence chi co dHash, khong co pHash) va chi voi tin Nha Tot; anh Facebook khong co doi chieu.",
          "", "## Muc co gang: luat hien tai rule_f_same (moc)", "", f"- rule_f_same tren n=136: {fmt(base)}.", ""]
    L += ["## Ket qua (TP/FP/FN/TN), n=136", "",
          "Che do `prod` = T/D dung duong production (chi so sanh cung broker; cap khac seller luon la 'khong'). "
          "Che do `x` = GIA DINH mo rong (khong phai production): moi tin coi la mot broker de luat cung-broker chay tren cap khac seller; "
          "pho bien 'anh chung >=3 tin' tinh tren ca 224 tin. Muc dich: biet luat ANH+TRUONG chay cheo broker se ra sao.", ""]
    L += ["| Che do | Luat | TP/FP/FN/TN | dung | bat (n=83 cung) | so voi 19/83 | nhom noi nham | Cong (0FP; bat>19; 0 nhom) |", "|---|---|---|---|---|---|---|---|"]
    for (mode, name), res in results.items():
        m, g = res["all"], res["gate"]
        L.append(f"| {mode} | {name} | {m['TP']}/{m['FP']}/{m['FN']}/{m['TN']} | {H.fmt_ratio(m['precision'])} (n={m['TP']+m['FP']}) | "
                 f"{H.fmt_ratio(m['recall'])} ({m['TP']}/{m['TP']+m['FN']}) | {m['TP']} vs 19 | {m['wrong_groups']} | "
                 f"{'DAT' if g['pass'] else 'KHONG'} ({'0FP' if g['fp0'] else str(m['FP'])+'FP'}; {'>19' if g['recall_gt_19'] else '<=19'}; {m['wrong_groups']} nhom) |")
    L += ["", "### Tach theo group (TP/FP/FN/TN, n)", "", "| Che do | Luat | cross_broker | same_broker |", "|---|---|---|---|"]
    for (mode, name), res in results.items():
        L.append(f"| {mode} | {name} | {fmt(res['by_group']['cross_broker'])} | {fmt(res['by_group']['same_broker'])} |")
    L += ["", "### Tach theo kind (TP/FP/FN/TN, n)", ""]
    kinds = sorted(results[("prod", "T")]["by_kind"])
    L += ["| Che do | Luat | " + " | ".join(kinds) + " |", "|---|---|" + "---|" * len(kinds)]
    for (mode, name), res in results.items():
        L.append(f"| {mode} | {name} | " + " | ".join(
            f"{res['by_kind'][k]['TP']}/{res['by_kind'][k]['FP']}/{res['by_kind'][k]['FN']}/{res['by_kind'][k]['TN']} (n={res['by_kind'][k]['n']})"
            for k in kinds) + " |")
    L += ["", "Hai nhom rieng (TP/FP/FN/TN):", ""]
    for kind in ("one_photo_rule_no", "building_photos_only"):
        for (mode, name), res in results.items():
            m = res["by_kind"][kind]
            L.append(f"- {kind} | {mode} | {name}: {fmt(m)}")
    L += ["", "## T+V (DINOv2 da cache)", "",
          f"- Phu: {dino_cover}. Chi cap Nha Tot-Nha Tot co du embedding DINOv2 trong cache cu cua Danang moi do duoc; cap co Facebook = khong do duoc V (khong tai mo hinh).",
          "- Duong cong 5 muc tren luat T (che do prod), chi cac cap do duoc moi co the them:", "",
          "| nguong | TP/FP/FN/TN | dung | bat |", "|---|---|---|---|"]
    for c in curve:
        L.append(f"| {c['threshold']} | {c['TP']}/{c['FP']}/{c['FN']}/{c['TN']} (n={c['n']}) | {H.fmt_ratio(c['precision'])} | {H.fmt_ratio(c['recall'])} |")
    L += ["", "## Muc chac chan (>=2 anh chung dHash/pHash + cung PN + gia +-10%, trong cap T goi trung)", ""]
    for mode, m in certain.items():
        L.append(f"- {mode}: {m['TP']+m['FP']} cap = TP {m['TP']}, FP {m['FP']}; dung {H.fmt_ratio(m['precision'])} (n={m['TP']+m['FP']}).")
    L += ["", "## Nhom noi nham (union-find tren 224 tin; canh = cap luat goi trung)", ""]
    for (mode, name), res in results.items():
        L.append(f"- {mode}/{name}: {res['all']['wrong_groups']} nhom co >=1 cap different; so canh {res['edges']}.")
    biggest = []
    for (mode, name), res in results.items():
        if res["wrong"]:
            w = max(res["wrong"], key=lambda x: len(x["nodes"]))
            biggest.append((mode, name, w))
    L += ["", "### Nhom nham lon nhat moi luat (de soat tay)", ""]
    for mode, name, w in biggest:
        L.append(f"- {mode}/{name}: {len(w['nodes'])} tin; cap different: {w['different_pairs']}")
        for nid in w["nodes"][:12]:
            r = rec_prod[nid]
            L.append(f"    - {nid} | gia {r.get('price_vnd')} | PN {r.get('bedrooms')} | duong {r.get('street')} | seller {r['phone']}")
    L += ["", "## FP cua moi luat (de Khanh soat)", ""]
    for (mode, name), rows in all_rows.items():
        fps = [r for r in rows if r["predicted"] and not r["truth"]]
        if fps:
            L.append(f"- {mode}/{name}: {len(fps)} FP")
            for r in fps[:10]:
                L.append(f"    - {r['a']} - {r['b']} ({r['group']}/{r['kind']}) ly do {r['reason']}; gia {r['price']}; PN {r['bedrooms']}; duong {r['street']}")
    L += ["", "## Cho harness di lech duong production (can biet khi doc so)", "",
          "- Tin cua bo kiem khong co timestamp: observed_at = thu tu id trong tung nguon (NT roi FB); 'tin moi' trong judge_pair la tin co id lon hon.",
          "- parsed (PN, gia, DT, quan, duong) lay tu the RID cua cap, khong qua parser TrueNest; raw_text = text the.",
          "- broker_id = seller trong the; cap cung seller = cung broker (40/140 cap).",
          "- T luon 'khong' voi cap khac seller (dung nhu production: ngu canh theo broker). Che do `x` la gia dinh.",
          "- T+V dung vector DINOv2 cache cu cho NT; FB khong co. Chac chan dem anh bang ca dHash+pHash (harness bo A chi dHash)."]
    (HERE / "report_k.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with (HERE / "results_k.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for item in out:
            fh.write(json.dumps(item, ensure_ascii=False, sort_keys=True, default=str) + "\n")
    for k, (ok, d) in checks.items():
        print(f"[{'PASS' if ok else 'FAIL'}] {k}: {d}")
    for (mode, name), res in results.items():
        m = res["all"]
        print(f"{mode:4} {name:6} TP={m['TP']} FP={m['FP']} FN={m['FN']} TN={m['TN']} dung={H.fmt_ratio(m['precision'])} "
              f"bat={H.fmt_ratio(m['recall'])} nhom={m['wrong_groups']} cong={'DAT' if res['gate']['pass'] else 'KHONG'}")
    return 0 if all(ok for ok, _ in checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
