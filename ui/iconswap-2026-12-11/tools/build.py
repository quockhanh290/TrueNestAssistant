"""Dung bang doi + to anh. Dung: python -I build.py <repo> <items.json> <lucide_dir> <out_dir> <html_dir>"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapping import NAMED, KEEP, LOOSE_KEYS
REPO, ITEMS, LUC, OUT, HTML = sys.argv[1:6]
items = json.load(open(ITEMS, encoding="utf-8"))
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
    return frozenset(out)


def load(d):
    r = {}
    for f in glob.glob(os.path.join(d, "*.svg")):
        s = open(f, encoding="utf-8").read()
        m = re.search(r"<svg[^>]*>(.*)</svg>", s, re.S)
        r[os.path.basename(f)[:-4]] = re.sub(r"\s+", " ", m.group(1)).strip()
    return r


lib = load(os.path.join(LUC, "package", "icons"))
oldlibs = {v: load(os.path.join(LUC, "v" + v, "package", "icons")) for v in ("0.460.0", "0.400.0", "0.300.0", "0.200.0")}
oldsets = {v: {n: norm(s) for n, s in d.items()} for v, d in oldlibs.items()}
rows, missing = [], []
for it in items:
    if it["kind"] == "named":
        key, where = it["key"], f'{it["file"].replace("webapp/", "")}:{it["line"]}'
        if it["status"] == "ok":
            continue
        if key in KEEP:
            rows.append(dict(group="giu", where=where, key=key, cur=it["svg"], vb="0 0 24 24", prop=None, alts=[], choose=False,
                             what="logo / biểu tượng thương hiệu (Zalo, Telegram, WhatsApp): GIỮ NGUYÊN"))
            continue
        m = NAMED.get(key)
        if not m:
            missing.append(key)
            continue
        prop, alts, ch = m
        s = norm(it["svg"])
        hit = None
        for v, d in oldsets.items():
            for n, ss in d.items():
                if ss == s:
                    hit = (v, n)
                    break
            if hit:
                break
        if hit:
            what, grp = f"Lucide cũ {hit[0]} `{hit[1]}`", "cu"
        elif it["status"] == "lucide-cu":
            what, grp = "ghép từ nét Lucide cũ (nhiều bản)", "cu"
        elif ch == "!":
            what, grp = "tự vẽ, không có tên tương ứng trong Lucide", "khong-ten"
        else:
            what, grp = f"sửa tay / khác hình Lucide `{prop}`", "sua-tay"
        rows.append(dict(group=grp, where=where, key=key, cur=it["svg"], vb="0 0 24 24", prop=prop, alts=alts, choose=(ch == "!"), what=what))
    else:
        txt = re.sub(r"\s+", " ", it["svg"])
        where = it["where"][0].replace("webapp/", "") + (f' (+{len(it["where"]) - 1} chỗ)' if len(it["where"]) > 1 else "")
        key = "nét viết thẳng"
        if any(w.startswith(("webapp/broker_page.py", "webapp/static/v3/shell3.js")) or "pages-hub.js:188" in w for w in it["where"]) and "22.00 L32" in txt or "M12 22 L32 8" in txt or "M4 22 L24 8" in txt:
            rows.append(dict(group="giu", where=where, key="logo TrueNest", cur=it["svg"], vb=it["vb"], prop=None, alts=[], choose=False, what="logo TrueNest: GIỮ NGUYÊN"))
            continue
        if "_VIEW_ICONS" in txt:
            continue
        found = None
        for k, v in LOOSE_KEYS.items():
            if k in txt:
                found = v
                break
        if not found:
            rows.append(dict(group="viet-thang", where=where, key=key, cur=it["svg"], vb=it["vb"], prop=None, alts=[], choose=True, what="nét viết thẳng, chưa có đề xuất", unmapped=True))
            continue
        prop, alts, note = found
        rows.append(dict(group="viet-thang", where=where, key=key + (f" ({note})" if note else ""), cur=it["svg"], vb=it["vb"], prop=prop, alts=alts, choose=False,
                         what="nét viết thẳng trong mã"))
bad = [r["prop"] for r in rows if r["prop"] and r["prop"] not in lib and " / " not in r["prop"]] + [a for r in rows for a in r["alts"] if a not in lib]
print("thieu mapping:", missing)
print("ten Lucide khong ton tai trong 1.89:", sorted(set(bad)))
print("chua phan loai:", [r["where"] for r in rows if r.get("unmapped")])
from collections import Counter
print(Counter(r["group"] for r in rows), "can chon:", sum(1 for r in rows if r["choose"]))
for i, r in enumerate(rows, 1):
    r["n"] = i
json.dump(rows, open(os.path.join(HTML, "rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- HTML tung trang ----
TOK = open(os.path.join(REPO, "webapp", "static", "v3", "tokens.css"), encoding="utf-8").read()


def svg(inner, vb, px, extra=""):
    return (f'<svg viewBox="{vb}" width="{px}" height="{px}" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}>{inner}</svg>')


def cell(r, scheme):
    cur = svg(r["cur"], r["vb"], 24) + svg(r["cur"], r["vb"], 48)
    if r["prop"] and r["prop"] in lib:
        new = svg(lib[r["prop"]], "0 0 24 24", 24) + svg(lib[r["prop"]], "0 0 24 24", 48)
        for a in r["alts"][:2]:
            new += f'<span class="alt">{svg(lib[a], "0 0 24 24", 24)}</span>'
    else:
        new = '<span class="na">giữ nguyên</span>' if r["group"] == "giu" else '<span class="na">?</span>'
    return f'<div class="pn {scheme}"><div class="s">{cur}</div><div class="ar">→</div><div class="s">{new}</div></div>'


CSS = TOK + """
body{margin:0;font:13px/1.35 system-ui,Segoe UI,sans-serif;background:#fff;color:#222}
h1{font-size:15px;margin:10px 14px}
.row{display:grid;grid-template-columns:230px 1fr 1fr;gap:8px;align-items:center;padding:4px 10px;border-bottom:1px solid #ddd}
.row .lb b{font-size:12px}.row .lb i{display:block;color:#666;font-style:normal;font-size:11px;word-break:break-all}
.pn{display:flex;align-items:center;gap:8px;padding:6px 8px;border-radius:8px}
.pn.light{background:var(--b-bg);color:var(--b-ink)}
.pn.dark{background:#1f1e1d;color:#faf9f5}
.pn svg{color:var(--b-primary)}
.pn.dark svg{color:#d97757}
.s{display:flex;align-items:center;gap:8px}.ar{opacity:.5}
.alt{opacity:.9;border-left:1px dashed #888;padding-left:6px}.na{font-size:11px;opacity:.7}
.hd{display:grid;grid-template-columns:230px 1fr 1fr;padding:4px 10px;font-weight:600;background:#eee}
.hd.cmp{}
.ch{color:#b32616;font-weight:700}
"""
per = 40
pages = [rows[i:i + per] for i in range(0, len(rows), per)]
os.makedirs(HTML, exist_ok=True)
for pi, pg in enumerate(pages, 1):
    body = [f'<h1>Tờ {pi}/{len(pages)} — mỗi hình: trước 24px, 48px → sau (đề xuất Lucide 1.89) 24px, 48px; ô nét đứt = phương án khác</h1>',
            '<div class="hd"><div>#, tệp, khoá</div><div>nền sáng (bộ cl)</div><div>nền tối (bộ cl)</div></div>']
    for r in pg:
        lab = f'<b>#{r["n"]} {r["key"]}</b>' + (' <span class="ch">CHỌN</span>' if r["choose"] else '') + f'<i>{r["where"]}</i><i>→ {r["prop"] or "—"}' + (" | " + ", ".join(r["alts"]) if r["alts"] else "") + "</i>"
        body.append(f'<div class="row"><div class="lb">{lab}</div>{cell(r, "light")}{cell(r, "dark")}</div>')
    open(os.path.join(HTML, f"to-{pi:02d}.html"), "w", encoding="utf-8").write(
        f'<!doctype html><meta charset="utf-8"><html data-palette="cl"><style>{CSS}</style><body>' + "".join(body) + "</body></html>")
print("trang:", len(pages))
