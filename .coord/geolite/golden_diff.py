"""Compare two golden_dump.py dumps (old = main ca4141a, new = geolite) and write the list of changed cases.
Usage: python .coord/geolite/golden_diff.py old.json new.json out.md"""
import json
import sys


def short(text, n=110):
    return " ".join((text or "").split())[:n]


def lab(x):
    if isinstance(x, dict) and "district" in x:
        return "%s/%s" % (x.get("district") or "(trong)", x.get("ward") or "-")
    return json.dumps(x, ensure_ascii=False, default=repr)[:60]


old = json.load(open(sys.argv[1], encoding="utf-8"))
new = json.load(open(sys.argv[2], encoding="utf-8"))
pairs = [("golden", a, b) for a, b in zip(old["texts"], new["texts"])]
pairs += [("RID", old["rid"][k], new["rid"][k]) for k in old["rid"] if k in new["rid"]]
changed = []
for source, a, b in pairs:
    for reader in ("area", "client", "street", "ward", "read"):
        if a[reader] != b[reader]:
            changed.append((source, reader, a["text"], a[reader], b[reader]))
cases = {(c[0], c[2]) for c in changed}
lines = ["# GEOLITE - ca golden/RID doi ket qua (main ca4141a -> geolite)", "",
         "Tong ca doi (theo van ban): %d / %d. Khong sua golden_multicity1.json truoc khi Khanh duyet. "
         "Cot cuoi de trong: Khanh danh dau dung/sai." % (len(cases), len(pairs)), ""]
by = {}
for c in changed:
    by.setdefault((c[0], c[1]), []).append(c)
for (source, reader), items in sorted(by.items()):
    lines.append("- %s / %s: %d" % (source, reader, len(items)))
for (source, reader), items in sorted(by.items()):
    lines += ["", "## %s / %s (%d)" % (source, reader, len(items)), ""]
    for _s, _r, text, x, y in items[:300]:
        lines.append("- %s | %s -> %s | dung/sai: ?" % (short(text), lab(x) if reader in ("area", "client") else json.dumps(x, ensure_ascii=False, default=repr)[:80],
                                                       lab(y) if reader in ("area", "client") else json.dumps(y, ensure_ascii=False, default=repr)[:80]))
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("changed cases", len(cases), "of", len(pairs))
for k, v in sorted(by.items()):
    print(k, len(v))
