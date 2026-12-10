"""Tinh do chinh xac cua dem tu khoa tu nhan tay.

manual_check.json: {"sample_seed": 11, "posts": {"<post_id>": {"fp": [topic,...], "fn": [topic,...],
"not_request": bool}}}.  fp = chu de script gan nhung bai KHONG noi toi; fn = chu de bai noi toi ma script bo sot
(chi ghi cac chu de nguoi cham nhin thay).  Mau (60 bai) do measure.py --dump-sample sinh ra va KHONG commit
(chua van ban that); file nhan chi giu ma bai + ten chu de.

    python check_labels.py <sample.json> <manual_check.json>
"""
import collections
import json
import sys

sample = json.load(open(sys.argv[1], encoding="utf-8"))
lab = json.load(open(sys.argv[2], encoding="utf-8"))["posts"]
tp = fp = fn = 0
by = collections.defaultdict(lambda: [0, 0, 0])
rows = [r for r in sample if r["post_id"] in lab]
req = [r for r in rows if not lab[r["post_id"]].get("not_request")]
for r in req:
    L = lab[r["post_id"]]
    det = set(r["topics"])
    bad = set(L.get("fp", []))
    miss = set(L.get("fn", []))
    unv = set(L.get("unverifiable", []))   # phan van ban nam ngoai 420 ky tu dau: khong xac minh duoc -> bo khoi mau so
    for t in det:
        if t in unv:
            continue
        if t in bad:
            fp += 1; by[t][1] += 1
        else:
            tp += 1; by[t][0] += 1
    for t in miss:
        fn += 1; by[t][2] += 1
print("bai da cham:", len(rows), "| khong phai yeu cau thue:", len(rows) - len(req))
print("instance dung:", tp, "sai:", fp, "bo sot:", fn)
print("precision = %.1f%%  recall(tren cac chu de nguoi cham nhin thay) = %.1f%%" % (100 * tp / max(1, tp + fp), 100 * tp / max(1, tp + fn)))
for t, (a, b, c) in sorted(by.items(), key=lambda x: -(x[1][0] + x[1][1])):
    print(f"  {t}: dung {a}, sai {b}, bo sot {c}")
