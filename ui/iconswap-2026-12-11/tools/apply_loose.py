"""ICONSWAP buoc 2, nhom D: thay net ve viet thang bang noi dung Lucide 1.89 theo mapping.LOOSE_KEYS.
Dung: apply_loose.py <repo> <items.json> <lucide_dir>. Bo qua logo TrueNest, khoi nhieu icon va icon viewBox khac 24 (sua tay)."""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
from mapping import LOOSE_KEYS
REPO, ITEMS, LUC = sys.argv[1:4]
lib = {}
for f in glob.glob(os.path.join(LUC, "package", "icons", "*.svg")):
    s = open(f, encoding="utf-8").read()
    lib[os.path.basename(f)[:-4]] = re.sub(r"\s+", " ", re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1)).strip().replace('> <', '><').replace(' />', '/>')
SKIP_WHERE = ("pages-listings.js:788", "pages-viewings.js:60", "pages-booked.js:40", "pages-schedule.js:63", "pages-schedule.js:89")
n = 0
for it in json.load(open(ITEMS, encoding="utf-8")):
    if it["kind"] != "loose":
        continue
    txt = it["svg"]
    flat = re.sub(r"\s+", " ", txt)
    if "_VIEW_ICONS" in flat or "22.00 L32" in flat or "M12 22 L32 8" in flat or "M4 22 L24 8" in flat:
        continue
    if any(w.endswith(s) or s in w for w in it["where"] for s in SKIP_WHERE) or it["vb"] != "0 0 24 24":
        continue
    hit = next((v for k, v in LOOSE_KEYS.items() if k in flat), None)
    if not hit or hit[0] not in lib:
        print("BO QUA", it["where"][0])
        continue
    for w in it["where"]:
        rel = w.rsplit(":", 1)[0]
        p = os.path.join(REPO, rel)
        src = open(p, encoding="utf-8").read()
        if txt not in src:
            print("KHONG THAY", w)
            continue
        open(p, "w", encoding="utf-8", newline="").write(src.replace(txt, lib[hit[0]]))
        n += 1
print("da thay", n)

