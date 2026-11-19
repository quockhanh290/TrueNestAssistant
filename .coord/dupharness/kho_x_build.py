"""KHO-X build: lay mau canh chéo nguoi dang tu ket qua kho_x_scan.py va dung trang soi (Artifact `kho_x`, cham mu).

Doc:  <IN>/kho_x_edges.json, <IN>/kho_x_cards.json  (do kho_x_scan.py ghi)
Ghi:  <OUT>/index.html, <OUT>/data.json, <OUT>/img/*.jpg ; <IN>/kho_x_sample.json (mau canh + ly do noi, KHONG len trang)
Chi doc ben ngoai: tai anh cong khai (NT/FB r2.dev) tuan tu, nghi 0.25 s, vao OUT.
Chay: python .coord/dupharness/kho_x_build.py --inp DIR --out DIR [--tpl PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

SEED = 20261118
TARGET = 40
MAX_BIG_GROUP = 7          # nhom ngau nhien chi lay co 3..7 tin; nhom lon nhat co canh cheo duoc lay rieng
MAX_PHOTOS = 6
THUMB_W = 300
UA = "Mozilla/5.0 (compatible; truenest-label-tool)"
PHONE = re.compile(r"(?<![\d.,])(?:\+?84|0)[\s.\-]?\d(?:[\s.\-]?\d){7,9}(?![\d.,])")


def mask(text):
    return PHONE.sub("•••", text or "")


def near(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1") <= 5


def fetch(url):
    if not isinstance(url, str) or not url.startswith("https://"):
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25) as r:
            data = r.read(8_000_001)
    except (urllib.error.URLError, OSError, ValueError):
        return None
    return data if len(data) <= 8_000_000 else None


def sample_edges(payload, dead=frozenset()):
    groups = payload["groups"]
    g_of = {x: i for i, g in enumerate(groups) for x in g}
    by_group = defaultdict(list)
    for e in payload["new_edges"]:
        if e["seller_a"] != e["seller_b"] and e["a"] not in dead and e["b"] not in dead:
            by_group[g_of[e["a"]]].append(e)
    rnd = random.Random(SEED)
    chosen, picked = [], []
    # 1) nhom lon nhat co canh cheo
    biggest = max(by_group, key=lambda i: (len(groups[i]), len(by_group[i]), -i))
    chosen += by_group[biggest]
    picked.append(biggest)
    # 2) nhom 3..7 tin, ngau nhien, nguyen nhom
    mid = sorted(i for i in by_group if 3 <= len(groups[i]) <= MAX_BIG_GROUP and i != biggest)
    rnd.shuffle(mid)
    for i in mid:
        if len(chosen) + len(by_group[i]) <= TARGET - 4:
            chosen += by_group[i]
            picked.append(i)
    # 3) nhom 2 tin
    pairs = sorted(i for i in by_group if len(groups[i]) == 2)
    rnd.shuffle(pairs)
    for i in pairs:
        if len(chosen) >= TARGET:
            break
        chosen += by_group[i]
        picked.append(i)
    return chosen, picked, groups, {i: len(v) for i, v in by_group.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tpl", required=True)
    ap.add_argument("--dead", default="", help="uid cach nhau: tin da go (anh 404), bo khoi mau")
    args = ap.parse_args()
    inp, out = Path(args.inp), Path(args.out)
    (out / "img").mkdir(parents=True, exist_ok=True)
    payload = json.loads((inp / "kho_x_edges.json").read_text(encoding="utf-8"))
    cards = json.loads((inp / "kho_x_cards.json").read_text(encoding="utf-8"))
    edges, picked, groups, cross_counts = sample_edges(payload, frozenset(x for x in args.dead.split(",") if x))
    from PIL import Image

    # nhom tren trang = cac nhom da chon, chi gom tin xuat hien trong canh da chon
    page_groups = []
    for gi in picked:
        es = [e for e in edges if e["a"] in groups[gi]]
        ids = sorted({x for e in es for x in (e["a"], e["b"])}, key=lambda u: (u.split(":")[0], int(u.split(":")[1])))
        page_groups.append({"gi": gi, "ids": ids, "edges": es})
    rnd = random.Random(SEED + 1)
    rnd.shuffle(page_groups)  # thu tu ngau nhien: khong de lo nhom lon/nho
    fetched = failed = 0
    data_groups, doc_n = [], 0
    sample_rows = []
    for n, pg in enumerate(page_groups, 1):
        letters = {uid: chr(65 + k) for k, uid in enumerate(pg["ids"])}
        cs = []
        for uid in pg["ids"]:
            c = cards[uid]
            idxs = sorted(int(k[1:]) for k in c["hashes"])[:MAX_PHOTOS]
            imgs = []
            for k in idxs:
                if k >= len(c["urls"]):
                    continue
                safe = re.sub(r"[^A-Za-z0-9_\-]", "_", uid) + f"_{k}.jpg"
                path = out / "img" / safe
                if not path.exists():
                    data = fetch(c["urls"][k])
                    time.sleep(0.25)
                    ok = False
                    if data:
                        try:
                            im = Image.open(io.BytesIO(data)).convert("RGB")
                            im = im.resize((THUMB_W, max(1, round(im.height * THUMB_W / im.width))))
                            im.save(path, "JPEG", quality=58, optimize=True)
                            ok = True
                        except Exception:  # noqa: BLE001
                            ok = False
                    if not ok:
                        failed += 1
                        continue
                    fetched += 1
                imgs.append({"k": k, "src": f"img/{safe}", "h": c["hashes"][f"i{k}"]})
            cs.append({"id": uid, "letter": letters[uid], "source": c["source"], "url": c["url"] or "",
                       "title": mask(c["title"]), "text": mask(c["text"])[:700],
                       "price": c["parsed"].get("price_vnd"), "bedrooms": c["parsed"].get("bedrooms"),
                       "area": c["parsed"].get("area_m2"), "street": mask(c["parsed"].get("street") or ""),
                       "district": c["parsed"].get("district") or "",
                       "seller": hashlib.sha1(c["seller"].encode()).hexdigest()[:4].upper(), "imgs": imgs})
        # anh giong nhau giua cac tin trong nhom: thong tin anh that, khong phai loi cua luat
        for c in cs:
            for im in c["imgs"]:
                im["with"] = sorted({o["letter"] for o in cs if o["id"] != c["id"]
                                     for oi in o["imgs"] if near(im["h"], oi["h"])})
        es = []
        for e in pg["edges"]:
            doc_n += 1
            es.append({"doc": f"e{doc_n}", "a": letters[e["a"]], "b": letters[e["b"]], "a_id": e["a"], "b_id": e["b"],
                       "pair_id": f"{e['a']}|{e['b']}", "group": n})
            sample_rows.append({"doc": f"e{doc_n}", "group": n, "pair_id": f"{e['a']}|{e['b']}", "a": e["a"], "b": e["b"],
                                "reason": e["reason"], "group_size_all": len(groups[pg["gi"]])})
        for c in cs:
            for im in c["imgs"]:
                del im["h"]
        data_groups.append({"n": n, "cards": cs, "edges": es})
    page = {"groups": data_groups, "n_edges": doc_n, "sample_of": sum(cross_counts.values()),
            "n_groups_total": len(cross_counts)}
    (out / "data.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
    tpl = Path(args.tpl).read_text(encoding="utf-8")
    (out / "index.html").write_text(
        tpl.replace("__DATA__", json.dumps(page, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")),
        encoding="utf-8", newline="\n")
    (inp / "kho_x_sample.json").write_text(json.dumps(
        {"seed": SEED, "target": TARGET, "sample": sample_rows, "cross_new_edges_total": sum(cross_counts.values()),
         "cross_groups_total": len(cross_counts)}, ensure_ascii=False, indent=1), encoding="utf-8")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(json.dumps({"groups": len(data_groups), "edges": doc_n, "tins": sum(len(g["cards"]) for g in data_groups),
                      "photos_fetched": fetched, "photos_failed": failed, "bytes": size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
