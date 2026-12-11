"""Dò icon không phải Lucide gốc: so từng icon có tên (bảng P/PATHS) và từng path d rời với Lucide 0.200/0.300/0.400/0.460/1.89."""
import glob, json, os, re, sys

LUC = os.path.join(os.path.dirname(__file__), "lucide")
REPO = sys.argv[1]
VERS = [("1.89", os.path.join(LUC, "package", "icons"))] + [
    (v, os.path.join(LUC, "v" + v, "package", "icons")) for v in ("0.460.0", "0.400.0", "0.300.0", "0.200.0")]
ELEM = re.compile(r"<(path|circle|rect|line|polyline|polygon|ellipse)\b([^>]*?)/?>", re.S)
ATTR = re.compile(r'\b(d|cx|cy|r|x|y|width|height|rx|ry|x1|y1|x2|y2|points)="([^"]*)"')


def norm_elems(svg):
    out = []
    for tag, attrs in ELEM.findall(svg):
        a = dict(ATTR.findall(attrs))
        if tag == "path":
            # tách «M.. M..» nhiều đoạn trong một d thành từng đoạn để so được khi dự án gộp path
            for seg in re.split(r"(?=[Mm])", a.get("d", "").strip()):
                if seg.strip():
                    out.append(("path", re.sub(r"\s+", " ", seg.strip())))
        else:
            out.append((tag, tuple(sorted((k, v) for k, v in a.items()))))
    return out


lib = {}       # version -> {name: frozenset(elems)}
elem_owner = {}  # elem -> (version, name)
for ver, d in VERS:
    lib[ver] = {}
    for f in glob.glob(os.path.join(d, "*.svg")):
        name = os.path.basename(f)[:-4]
        els = norm_elems(open(f, encoding="utf-8").read())
        lib[ver][name] = frozenset(els)
        for e in els:
            elem_owner.setdefault(e, (ver, name))
by_set = {}
for ver in lib:
    for name, s in lib[ver].items():
        by_set.setdefault(s, (ver, name))


def kebab(n):
    return re.sub(r"(?<!^)(?=[A-Z0-9])", "-", n).lower()


TABLE = re.compile(r"""^\s*'?([A-Za-z][A-Za-z0-9_]*)'?\s*:\s*'(<(?:path|circle|rect|line|polyline|polygon|ellipse)[^']*)'""", re.M)
report = {"named": [], "loose": []}
named_files = ["webapp/static/v2/ui2.js", "webapp/broker_page_icons.py", "webapp/static/landing/demo.js", "webapp/static/kho/kho-ui.js"]
for rel in named_files:
    src = open(os.path.join(REPO, rel), encoding="utf-8").read()
    for name, svg in TABLE.findall(src):
        s = frozenset(norm_elems(svg))
        hit = by_set.get(s)
        if hit:
            status = "ok" if hit[0] == "1.89" else "lucide-cu"
        else:
            bad = [e for e in s if e not in elem_owner]
            status = "khong-khop" if bad else "ghep-tu-lucide"
            hit = elem_owner.get(next(iter(s)), ("", "")) if s else ("", "")
        report["named"].append({"file": rel, "name": name, "status": status, "lucide": hit[1], "ver": hit[0],
                                "kebab_exists": kebab(name) in lib["1.89"]})
seen = set()
for rel in sorted(set(glob.glob(os.path.join(REPO, "webapp", "**", "*.js"), recursive=True) +
                      glob.glob(os.path.join(REPO, "webapp", "*.py")))):
    r = os.path.relpath(rel, REPO).replace("\\", "/")
    if r in named_files or "/vendor/" in r:
        continue
    src = open(rel, encoding="utf-8").read()
    for e in norm_elems(src):
        if e[0] != "path" or e in elem_owner or (r, e) in seen:
            continue
        seen.add((r, e))
        report["loose"].append({"file": r, "d": e[1][:90]})
json.dump(report, open(os.path.join(os.path.dirname(__file__), "icon_audit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(Counter((x["file"], x["status"]) for x in report["named"]))
print("loose unmatched paths:", Counter(x["file"] for x in report["loose"]))
