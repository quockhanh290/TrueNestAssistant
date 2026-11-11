"""Compare two golden_dump.py dumps (old = main, new = geoseg) and write the case list for Khanh.
Usage: python .coord/geoseg/golden_diff.py dump_old.json dump_new.json out.md"""
import json
import re
import sys

sys.path.insert(0, ".")
import locations  # noqa: E402

old = json.load(open(sys.argv[1], encoding="utf-8"))
new = json.load(open(sys.argv[2], encoding="utf-8"))
table = json.load(open("data/street_segments.json", encoding="utf-8"))["entries"]


def short(text, n=110):
    return " ".join((text or "").split())[:n]


def label(area):
    return (area or {}).get("district") or "(trống)"


def group(before, after):
    if before and not after:
        return "có quận -> trống"
    if after and not before:
        return "trống -> có quận"
    return "quận A -> quận B"


def cause(text):
    tokens = locations._norm(text).replace(",", " ").replace(".", " ").split()
    for n in range(6, 0, -1):
        for i in range(len(tokens) - n + 1):
            key = " ".join(tokens[i:i + n])
            if key in table:
                return key
    return "?"


cases = []
for source, pairs in (("golden", zip(old["texts"], new["texts"])),
                      ("RID", ((old["rid"][k], new["rid"][k]) for k in old["rid"] if k in new["rid"]))):
    for a, b in pairs:
        for reader in ("listing", "client"):
            x, y = a[reader], b[reader]
            if (x.get("district"), x.get("ward")) != (y.get("district"), y.get("ward")):
                cases.append((source, reader, a["text"], x, y))
by = {}
for source, reader, text, x, y in cases:
    by.setdefault((source, reader, group(x.get("district"), y.get("district")) if x.get("district") != y.get("district") else "cùng quận, đổi phường"), []).append((text, x, y))
lines = ["# GEOSEG - ca đổi kết quả (golden multicity1 + RentInDanang)", "",
         "Nguồn: `golden_dump.py` chạy trên main (cũ) và nhánh geoseg (mới); mọi ca đổi ở listing reader "
         "(`guess_area`) hoặc client reader (`guess_client_area`). KHÔNG sửa `golden_multicity1.json` trước khi Khanh duyệt.", ""]
for (source, reader, grp), items in sorted(by.items()):
    lines.append(f"- {source} / {reader} / {grp}: **{len(items)}**")
lines.append("")
for (source, reader, grp), items in sorted(by.items()):
    lines += ["", f"## {source} / {reader} / {grp} ({len(items)})", ""]
    per_cause = {}
    for text, x, y in items:
        per_cause.setdefault(cause(text), []).append((text, x, y))
    for key, rows in sorted(per_cause.items(), key=lambda kv: -len(kv[1])):
        lines.append(f"- khoá `{key}`: {len(rows)} ca")
    shown = 0
    lines.append("")
    for text, x, y in items[:25 if source == "RID" else 200]:
        lines.append(f"- `{cause(text)}` | {short(text)} | {label(x)}/{x.get('ward') or '-'} -> {label(y)}/{y.get('ward') or '-'}")
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("cases", len(cases))
for k, v in sorted(by.items()):
    print(k, len(v))
