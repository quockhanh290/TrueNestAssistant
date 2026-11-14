"""Cổng G1-G6 cho mẫu polish. Cần máy chủ tĩnh cổng 8792 đang chạy và shot_after.py đã chạy."""
import re, os, json, glob
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
TOK = os.path.join(HERE, "..", "..", "..", "webapp", "static", "v2", "tokens.css")
BASE = "http://127.0.0.1:8792/UI/mock-concept-2026-11-04/c-gui-khach-nhanh/"
fails = []

def out(ok, msg):
    print(("[PASS] " if ok else "[FAIL] ") + msg)
    if not ok:
        fails.append(msg)

# G1: không có mã hex trong html/css của thư mục mẫu (không tính tokens.css, nằm ngoài thư mục)
files = [f for f in glob.glob(os.path.join(HERE, "*")) if f.endswith((".html", ".css"))]
hits = []
for f in files:
    for i, ln in enumerate(open(f, encoding="utf-8"), 1):
        for m in re.finditer(r"#[0-9a-fA-F]{3,6}\b", ln):
            hits.append("%s:%d:%s" % (os.path.basename(f), i, m.group(0)))
        if re.search(r"\brgba?\(|\bhsla?\(", ln):
            hits.append("%s:%d:rgb/hsl" % (os.path.basename(f), i))
out(len(files) > 0 and not hits, "G1 hex/rgb trong mẫu: %d kết quả; số tệp đã quét: %d %s" % (len(hits), len(files), hits[:5]))

# G4: biến var(--x) đều có trong tokens.css hoặc định nghĩa trong mẫu; màu phi-theme chỉ st-/acc-
tok = open(TOK, encoding="utf-8").read()
defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", tok))
css = open(os.path.join(HERE, "mock.css"), encoding="utf-8").read()
local = set(re.findall(r"(--mk-[a-z0-9-]+)\s*:", css))
used = set()
for f in files:
    used |= set(re.findall(r"var\((--[a-z0-9-]+)", open(f, encoding="utf-8").read()))
unknown = sorted(v for v in used if v not in defined and v not in local)
out(not unknown, "G4 biến lạ: %s" % unknown)
bad_src = []
for name, body in re.findall(r"(--mk-[a-z0-9-]+)\s*:\s*([^;]+);", css):
    for src in re.findall(r"var\((--[a-z0-9-]+)", body):
        if not (src.startswith("--st-") or src.startswith("--acc-") or src in ("--c-surface",)):
            bad_src.append((name, src))
out(not bad_src, "G4 color-mix chỉ dựng từ --st-/--acc-/--c-surface: %s" % (bad_src or "ok"))

FIX = """() => { const r = []; document.querySelectorAll('body *').forEach(e => {
  const p = getComputedStyle(e).position; if (p !== 'fixed' && p !== 'sticky') return;
  const b = e.getBoundingClientRect(); if (b.bottom >= 700 || (p === 'sticky')) r.push({cls: e.className, pos: p, bottom: Math.round(b.bottom), h: Math.round(b.height)}); });
  return r; }"""
MEASURE = """() => { const q = s => document.querySelector(s); const R = e => e && e.getBoundingClientRect();
  const cards = [...document.querySelectorAll('.card, .drow')].map(e => R(e));
  return {bodyH: document.documentElement.scrollHeight, contentBottom: Math.round([...document.querySelectorAll('body > *:not(script):not(svg)')].reduce((a, e) => Math.max(a, e.getBoundingClientRect().bottom), 0)),
    price: R(q('.d-price')) && Math.round(R(q('.d-price')).bottom), contact: R(q('.contact')) && Math.round(R(q('.contact')).bottom),
    matchBottom: R(q('.mrow:last-child')) && Math.round(R(q('.mrow:last-child')).bottom), fRows: [...document.querySelectorAll('.frow')].length, sendMin: Math.round(Math.min(...[...document.querySelectorAll('.send,.sendn,.chk,.tap,.btn')].map(e => Math.min(e.getBoundingClientRect().height, e.getBoundingClientRect().width)).concat([99]))), bar: R(q('.bar')) && Math.round(R(q('.bar')).height), miss: R(q('.miss')) && Math.round(R(q('.miss')).bottom),
    missClipped: q('.miss span') ? q('.miss span').scrollWidth > q('.miss span').clientWidth : null,
    cardH: cards.map(c => Math.round(c.height)), cardsIn: cards.filter(c => c.top >= 0 && c.bottom <= 844).length}; }"""

res = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for man in ("detail", "list", "home", "list-select-bar"):
        pg = br.new_page(viewport={"width": 390, "height": 844})
        pg.goto(BASE + man + ".html", wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => 1)")
        res[man] = {"fix": pg.evaluate(FIX), "m": pg.evaluate(MEASURE)}
        pg.close()
    br.close()

# G2
g2 = {m: len(v["fix"]) for m, v in res.items()}
ok2 = all(g2[m] == 0 for m in g2 if m not in ("detail", "list-select-bar")) and g2["detail"] == 1 and g2["list-select-bar"] == 1
out(ok2, "G2 phần tử fixed/sticky ở đáy (bottom>=700): %s" % g2)

# G3
d = res["detail"]["m"]; lim = 844 - d["bar"]
out(d["price"] < lim and d["contact"] < lim and not d["missClipped"],
    "G3 detail: đáy khối giá y=%s, đáy thẻ liên hệ y=%s, đáy biểu ngữ y=%s, giới hạn=%s (844-%s), biểu ngữ bị cắt chữ=%s"
    % (d["price"], d["contact"], d["miss"], lim, d["bar"], d["missClipped"]))

# G5
mj = json.load(open(os.path.join(HERE, "shots", "measure.json"), encoding="utf-8"))
H = mj["hashes"]; same = [k for k in H if k.endswith("-light-first") and H[k] == H[k.replace("light", "dark")]]
same += [k for k in H if k.endswith("-light-full") and H[k] == H[k.replace("light", "dark")]]
schemes_ok = all(v["scheme"] == k.split("-")[-1] for k, v in mj["meas"].items())
fonts_ok = all(all(v["fonts"]) for v in mj["meas"].values())
out(not same and schemes_ok and fonts_ok, "G5 ảnh sáng/tối khác hash (trùng: %s), data-scheme đúng: %s, phông đã nạp (3/3 mọi ảnh): %s" % (same, schemes_ok, fonts_ok))

# G6
hh = {m: (res[m]["m"]["bodyH"], res[m]["m"]["contentBottom"]) for m in ("home",)}
l = res["list"]["m"]
out(all(v[0] <= 844 for v in hh.values()) and l["cardsIn"] >= 3 and max(l["cardH"]) <= 150,
    "G6 (cao trang, đáy nội dung) home=%s; list: thẻ trọn khung đầu=%s, cao nhất=%spx (các thẻ %s)" % (hh, l["cardsIn"], max(l["cardH"]), l["cardH"]))
json.dump(res, open(os.path.join(HERE, "shots", "gates.json"), "w", encoding="utf-8"), indent=1)
print("TỔNG: %s" % ("TẤT CẢ ĐẠT" if not fails else "%d cổng đỏ" % len(fails)))
