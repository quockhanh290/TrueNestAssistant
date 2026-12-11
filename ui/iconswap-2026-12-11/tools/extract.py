"""Trich icon dat ten (bang P) va nhom net ve viet thang thanh tung hinh.
Dung: python -I extract.py <repo> <items.json> <thu muc lucide (co package/icons va vX/package/icons)>"""
import glob, json, os, re, sys
REPO, OUT, LUC = sys.argv[1], sys.argv[2], sys.argv[3]
EL = re.compile(r"<(path|circle|rect|line|polyline|polygon|ellipse)\b([^>]*?)/?>(?:</\1>)?", re.S)
ATTR = re.compile(r'\b(d|cx|cy|r|x|y|width|height|rx|ry|x1|y1|x2|y2|points)="([^"]*)"')


def norm(svg):
    out = []
    for tag, attrs in EL.findall(svg):
        a = dict(ATTR.findall(attrs))
        if tag == "path":
            for seg in re.split(r"(?=[Mm])", a.get("d", "").strip()):
                if seg.strip():
                    out.append(("path", re.sub(r"\s+", " ", seg.strip())))
        else:
            out.append((tag, tuple(sorted(a.items()))))
    return out


lib189, owner, old = {}, {}, set()
for f in glob.glob(os.path.join(LUC, "package", "icons", "*.svg")):
    n = os.path.basename(f)[:-4]
    els = norm(open(f, encoding="utf-8").read())
    lib189[n] = frozenset(els)
    for e in els:
        owner.setdefault(e, n)
for v in ("0.460.0", "0.400.0", "0.300.0", "0.200.0"):
    for f in glob.glob(os.path.join(LUC, "v" + v, "package", "icons", "*.svg")):
        for e in norm(open(f, encoding="utf-8").read()):
            old.add(e)
TABLE = re.compile(r"""^\s*,?\s*'?([A-Za-z][A-Za-z0-9_]*)'?\s*:\s*'(<(?:path|circle|rect|line|polyline|polygon|ellipse|g)[^']*)'""", re.M)
named_files = ["webapp/static/v2/ui2.js", "webapp/broker_page_icons.py", "webapp/static/landing/demo.js", "webapp/static/kho/kho-ui.js"]
items = []
for rel in named_files:
    src = open(os.path.join(REPO, rel), encoding="utf-8").read()
    for m in TABLE.finditer(src):
        name, svg = m.group(1), m.group(2)
        line = src.count("\n", 0, m.start()) + 1
        s = frozenset(norm(svg))
        exact = [n for n, v in lib189.items() if v == s]
        if exact:
            status = "ok"
        elif s and all(e in owner or e in old for e in s) and any(e in old and e not in owner for e in s):
            status = "lucide-cu"
        else:
            status = "khong-khop"
        items.append(dict(kind="named", file=rel, key=name, line=line, svg=svg, status=status, exact=exact))
loose = {}
for rel in sorted(set(glob.glob(os.path.join(REPO, "webapp", "**", "*.js"), recursive=True) + glob.glob(os.path.join(REPO, "webapp", "*.py")))):
    r = os.path.relpath(rel, REPO).replace("\\", "/")
    if r in named_files or "/vendor/" in r:
        continue
    src = open(rel, encoding="utf-8").read()
    for sm in re.finditer(r"<symbol id=\"([^\"]+)\"([^>]*)>(.*?)</symbol>", src, re.S):
        inner = sm.group(3)
        s = frozenset(norm(inner)); exact = [n for n, v in lib189.items() if v == s]
        if exact: status = "ok"
        elif s and all(e in owner or e in old for e in s) and any(e in old and e not in owner for e in s): status = "lucide-cu"
        else: status = "khong-khop"
        line = src.count("\n", 0, sm.start()) + 1
        items.append(dict(kind="named", file=r, key=sm.group(1), line=line, svg=inner.strip(), status=status, exact=exact))
    src = re.sub(r"<symbol id=\"[^\"]+\"[^>]*>.*?</symbol>", lambda mm: " " * len(mm.group(0)), src, flags=re.S)
    groups, cur = [], []
    for m in EL.finditer(src):
        if cur:
            gap = src[cur[-1].end():m.start()]
            if "svg" in gap or "symbol" in gap or "id=" in gap or len(gap) > 60:
                groups.append(cur)
                cur = []
        cur.append(m)
    if cur:
        groups.append(cur)
    for g in groups:
        txt = src[g[0].start():g[-1].end()]
        els = norm(txt)
        if not any(e[0] == "path" and e not in owner for e in els):
            continue
        ctx = src[max(0, g[0].start() - 700):g[0].start()]
        vb = re.findall(r'viewBox="([^"]+)"', ctx)
        vb = vb[-1] if vb else "0 0 24 24"
        line = src.count("\n", 0, g[0].start()) + 1
        key = re.sub(r"\s+", " ", txt)
        loose.setdefault(key, dict(kind="loose", svg=txt, vb=vb, where=[]))["where"].append(f"{r}:{line}")
items.extend(loose.values())
json.dump(items, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(Counter((i["kind"], i.get("status")) for i in items))
print("loose groups:", len(loose), "occurrences:", sum(len(v["where"]) for v in loose.values()))

