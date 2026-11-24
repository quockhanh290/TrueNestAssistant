"""COMMON-SET: do truoc/sau luat photo-set (+ bien the A) tren bo 140 cap + 40 cap kho_x. CHI DO, RID chi doc.
Chay: python .coord/common-set/measure.py [--universe P|F]   (P = chi tin trong cac cap; F = ca ~6000 tin RID du dieu kien)
Hash anh lay tu RID (nhatot image_dhashes, facebook image_phashes), toi da 7 anh dau moi tin (nhu harness_k).
Khong in SDT / ten nguoi.
"""
import argparse
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".coord" / "dupharness"))
sys.path.insert(0, str(HERE))
_tmp = tempfile.mkdtemp(prefix="common-set-")
os.environ["BOT_DB_PATH"] = os.path.join(_tmp, "boot.db")

import kho_x_scan as X  # noqa: E402  (loaders RID, chi doc)
import variant_a  # noqa: E402
from db import same_unit  # noqa: E402

LABELS = Path(r"D:\TrueNest\handoff-2026-11-17\kho-labels-140-17-11.jsonl")
EDGES = ROOT / ".coord" / "dupharness" / "kho_x_edges.json"
KHOX_SKIP = {"e4", "e6", "e12"}
KHOX_FLAWED = {"e1", "e2", "e3", "e5", "e7", "e15", "e27", "e29", "e31", "e32", "e33", "e35", "e37", "e38", "e39"}
MAXP = 7


def load_pairs():
    pairs = []
    for line in LABELS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            pairs.append({"set": "140", "id": d["pair_id"], "a": d["a"], "b": d["b"], "label": d["label"],
                          "flag": ""})
    samp = json.loads(EDGES.read_text(encoding="utf-8"))["sample"]["sample"]
    for s in samp:
        doc = s["doc"]
        lab = "skip" if doc in KHOX_SKIP else "same"
        pairs.append({"set": "khox", "id": doc, "a": s["a"], "b": s["b"], "label": lab,
                      "flag": "dau_FB_sai" if doc in KHOX_FLAWED else ""})
    return pairs


def build(universe, need):
    nt = X.load_nhatot()
    fb = X.load_facebook()
    allrec = {r["uid"]: r for r in nt + fb}
    if universe == "F":
        use = {r["uid"]: r for r in X.eligible(nt + fb)}
        for u in need:
            if u in allrec:
                use[u] = allrec[u]
    else:
        use = {u: allrec[u] for u in need if u in allrec}
    sellers = sorted({r["seller"] for r in use.values()})
    broker = {s: i + 1 for i, s in enumerate(sellers)}
    path = os.path.join(_tmp, "u_%s.db" % universe)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE tg_listings(id TEXT, broker_id INTEGER, parsed TEXT, photo_hashes TEXT,"
                 " raw_text TEXT, status TEXT)")
    for u, r in use.items():
        hs = {k: r["hashes"][k] for k in sorted(r["hashes"], key=lambda s: int(s[1:]))[:MAXP]}
        p = dict(r["parsed"])
        conn.execute("INSERT INTO tg_listings VALUES(?,?,?,?,?,?)",
                     (u, broker[r["seller"]], json.dumps(p, ensure_ascii=False), json.dumps(hs),
                      r["text"] or r["title"] or "", "active"))
    conn.commit()
    conn.row_factory = sqlite3.Row
    return conn, use, len(allrec)


def run(conn, pairs, mode):
    variant_a.apply(mode)
    snap = same_unit.Snapshot(conn)
    out = {}
    for p in pairs:
        a, b = snap.listings.get(p["a"]), snap.listings.get(p["b"])
        if a is None or b is None:
            out[(p["set"], p["id"])] = None
            continue
        v = same_unit.same_home.judge_same_home(a, b, ctx=snap)
        ha = [x for x in a.hashes if not same_unit.same_home.flat_hash("%016x" % x)]
        hb = [x for x in b.hashes if not same_unit.same_home.flat_hash("%016x" % x)]
        sh = min(sum(1 for x in ha if any(same_unit.same_home.near(x, y) for y in hb)),
                 sum(1 for y in hb if any(same_unit.same_home.near(y, x) for x in ha)))
        out[(p["set"], p["id"])] = (v.label, sh, len(ha), len(hb), a.broker != b.broker)
    return out


def table(pairs, res, title, select):
    print("\n### " + title)
    print("| nhom | cung can: gop | cung can: khong gop | khac can: gop SAI | khac can: khong gop | khong do duoc | bo qua (skip) |")
    print("|---|---|---|---|---|---|---|")
    for name, mode in (("truoc", "before"), ("sau", "after"), ("A", "A")):
        for grp, pred in (("tat ca", lambda r: True), ("cross_broker", lambda r: r[4]),
                          ("same_broker", lambda r: not r[4])):
            c = dict(sg=0, sn=0, dg=0, dn=0, miss=0, skip=0)
            for p in pairs:
                if not select(p):
                    continue
                r = res[mode][(p["set"], p["id"])]
                if r is None:
                    c["miss"] += 1
                    continue
                if not pred(r):
                    continue
                if p["label"] == "skip":
                    c["skip"] += 1
                    continue
                gop = r[0] == same_unit.same_home.SURE
                key = ("s" if p["label"] == "same" else "d") + ("g" if gop else "n")
                c[key] += 1
            print("| %s / %s | %d | %d | %d | %d | %d | %d |" % (name, grp, c["sg"], c["sn"], c["dg"], c["dn"],
                                                                 c["miss"], c["skip"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--universe", default="P")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pairs = load_pairs()
    need = {x for p in pairs for x in (p["a"], p["b"])}
    conn, use, n_all = build(args.universe, need)
    print("universe=%s tin=%d (RID tong %d); cap=%d; tin thieu trong RID=%d" % (
        args.universe, len(use), n_all, len(pairs), len([u for u in need if u not in use])))
    res = {m: run(conn, pairs, m) for m in ("before", "after", "A")}
    lab = {}
    for p in pairs:
        lab[(p["set"], p["label"])] = lab.get((p["set"], p["label"]), 0) + 1
    print("nhan:", {"%s/%s" % k: v for k, v in sorted(lab.items())})
    table(pairs, res, "bo 140 cap", lambda p: p["set"] == "140")
    table(pairs, res, "40 cap kho_x (toan bo, nhan same/skip)", lambda p: p["set"] == "khox")
    table(pairs, res, "40 cap kho_x CHI 22 cap dau FB khong dinh loi", lambda p: p["set"] == "khox" and not p["flag"])
    print("\n### cap doi ket qua (truoc -> sau -> A); shared = so anh gan (bo anh phang), sizes = (a,b)")
    for p in pairs:
        k = (p["set"], p["id"])
        r = [res[m][k] for m in ("before", "after", "A")]
        if None in r:
            continue
        if len({x[0] for x in r}) > 1:
            print("%s %s label=%s %s group=%s: %s -> %s -> %s shared=%d sizes=(%d,%d)" % (
                p["set"], p["id"][:60], p["label"], p["flag"], "cross" if r[0][4] else "same",
                r[0][0], r[1][0], r[2][0], r[1][1], r[1][2], r[1][3]))
    print("\n### ca toa nha: cap nhan KHAC can (hoac moi nhan) chung dung 1-2 anh, trong do co anh do >=3 MG giu, khop quan+PN+dien tich 10%")
    sw = same_unit.same_home
    snap = same_unit.Snapshot(conn)
    n_diff_hit = 0
    for p in pairs:
        a, b = snap.listings.get(p["a"]), snap.listings.get(p["b"])
        if a is None or b is None or a.broker == b.broker:
            continue
        ha = [x for x in a.hashes if not sw.flat_hash("%016x" % x)]
        hb = [x for x in b.hashes if not sw.flat_hash("%016x" % x)]
        sh = min(sum(1 for x in ha if any(sw.near(x, y) for y in hb)),
                 sum(1 for y in hb if any(sw.near(y, x) for x in ha)))
        ca, cb = snap.counted(a), snap.counted(b)
        shc = min(sum(1 for x in ca if any(sw.near(x, y) for y in cb)),
                  sum(1 for y in cb if any(sw.near(y, x) for x in ca))) if ca and cb else 0
        if 1 <= sh <= 2 and shc < sh and variant_a.hard_match(a, b):
            if p["label"] == "different":
                n_diff_hit += 1
            print("%s %s label=%s shared_all=%d shared_counted=%d" % (p["set"], p["id"][:60], p["label"], sh, shc))
    print("so cap nhan 'different' thuoc ca nay:", n_diff_hit)
    missing = [(p["set"], p["id"]) for p in pairs if res["after"][(p["set"], p["id"])] is None]
    print("\ncap khong do duoc (thieu tin trong RID):", len(missing))


if __name__ == "__main__":
    main()
