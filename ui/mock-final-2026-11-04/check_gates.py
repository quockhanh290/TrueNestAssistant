"""Cổng G1-G8 cho mẫu polish. Cần máy chủ tĩnh cổng 8792 đang chạy và shot_after.py đã chạy."""
import re, os, json, glob
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
TOK = os.path.join(HERE, "..", "..", "webapp", "static", "v2", "tokens.css")
BASE = "http://127.0.0.1:8792/UI/mock-final-2026-11-04/"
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
  const b = e.getBoundingClientRect(); if (b.bottom >= 700 || (p === 'sticky' && getComputedStyle(e).bottom !== 'auto')) r.push({cls: e.className, pos: p, bottom: Math.round(b.bottom), h: Math.round(b.height)}); });
  return r; }"""
MEASURE = """() => { const q = s => document.querySelector(s); const R = e => e && e.getBoundingClientRect();
  const cards = [...document.querySelectorAll('.card, .drow')].map(e => R(e));
  return {bodyH: document.documentElement.scrollHeight, contentBottom: Math.round([...document.querySelectorAll('body > *:not(script):not(svg)')].reduce((a, e) => Math.max(a, e.getBoundingClientRect().bottom), 0)),
    price: R(q('.d-price')) && Math.round(R(q('.d-price')).bottom), contact: R(q('.contact')) && Math.round(R(q('.contact')).bottom),
    matchBottom: R(q('.mrow:last-child, .lockbox, .mmore, .mmore2')) && Math.round(R(q('.mrow:last-child, .lockbox, .mmore, .mmore2')).bottom), dact: R(q('.dact')) && Math.round(R(q('.dact')).bottom), fRows: [...document.querySelectorAll('.frow')].length, sendMin: Math.round(Math.min(...[...document.querySelectorAll('.send,.sendn,.chk,.tap,.btn')].map(e => Math.min(e.getBoundingClientRect().height, e.getBoundingClientRect().width)).concat([99]))), bar: R(q('.bar')) && Math.round(R(q('.bar')).height), barTop: R(q('.bar')) && Math.round(R(q('.bar')).top), miss: R(q('.miss')) && Math.round(R(q('.miss')).bottom), missClipped: q('.miss span') ? q('.miss span').scrollWidth > q('.miss span').clientWidth : null,
    missClipped: q('.miss span') ? q('.miss span').scrollWidth > q('.miss span').clientWidth : null,
    cardH: cards.map(c => Math.round(c.height)), cardsIn: cards.filter(c => c.top >= 0 && c.bottom <= 844).length}; }"""

GAP = """() => { const v = []; document.querySelectorAll('button, a').forEach(b => {
  const cs = getComputedStyle(b); const bg = cs.backgroundColor;
  if (bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent') return;
  const host = b.closest('.card, .frow, .mrow, .selbar'); if (!host) return;
  const r = b.getBoundingClientRect(), h = host.getBoundingClientRect();
  const dB = Math.round((h.bottom - r.bottom) * 10) / 10, dR = Math.round((h.right - r.right) * 10) / 10;
  let top = -1e9; host.querySelectorAll('*').forEach(e => { if (e.contains(b) || b.contains(e)) return; const q = e.getBoundingClientRect();
    if (q.width < 1 || q.height < 1 || q.bottom > r.top + 0.5) return; if (e.children.length && !e.matches('svg')) return; top = Math.max(top, q.bottom); });
  const dT = top > -1e8 ? Math.round((r.top - top) * 10) / 10 : 99;
  if (dB < 8 || dR < 8 || dT < 8) v.push({cls: b.className, txt: (b.textContent || '').trim().slice(0, 20), host: host.className, dB: dB, dR: dR, dT: dT}); });
  return v; }"""


LAB = """() => { const v = []; document.querySelectorAll('.card').forEach((h, i) => { const hr = h.getBoundingClientRect();
  h.querySelectorAll('.phchip, .sentl, .lack, .mscore, .chosen, .st').forEach(e => { const r = e.getBoundingClientRect(); if (r.width < 1) return;
    const d = {l: r.left - hr.left, r: hr.right - r.right, t: r.top - hr.top, b: hr.bottom - r.bottom};
    const m = Math.round(Math.min(d.l, d.r, d.t, d.b) * 10) / 10; const clip = e.scrollWidth > e.clientWidth + 0.5;
    if (m < 8 || clip) v.push({card: i, cls: e.className, txt: e.textContent.trim().slice(0, 20), minEdge: m, clipped: clip}); }); });
  return v; }"""

CALL = """() => { const v = []; document.querySelectorAll('.card').forEach((h, i) => { const bs = [...h.querySelectorAll('.card__foot3 > button')];
  if (!bs.length) { v.push({card: i, n: 0, spread: 99, minH: 0}); return; } const w = bs.map(b => b.getBoundingClientRect().width), hh = bs.map(b => { const q = getComputedStyle(b, '::before'); const r = b.getBoundingClientRect(); return (q.position === 'absolute' && q.content !== 'none' && q.content !== 'normal') ? r.height - parseFloat(q.top) - parseFloat(q.bottom) : r.height; });
  v.push({card: i, n: bs.length, spread: Math.round((Math.max(...w) - Math.min(...w)) * 10) / 10, minH: Math.round(Math.min(...hh) * 10) / 10}); }); return v; }"""

G10 = """() => { const v = []; document.querySelectorAll('.card, .drow').forEach((h, i) => { const pr = h.querySelector('.card__pr'); if (!pr) return;
  const col = pr.parentElement.getBoundingClientRect(), p = pr.querySelector('.card__price').getBoundingClientRect();
  const kids = [...pr.children]; const used = Math.max(...kids.map(k => k.getBoundingClientRect().right)), empty = Math.round((col.right - Math.max(used, p.right)) * 10) / 10;
  v.push({card: i, empty: empty, col: Math.round(col.width), clipped: pr.querySelector('.card__price').scrollWidth > p.width + 0.5}); }); return v; }"""

G11 = """() => { const v = []; document.querySelectorAll('.card').forEach((h, i) => { const body = h.querySelector('.card__body'), img = h.querySelector('.card__img');
  const rows = [...body.children].map(e => e.getBoundingClientRect()); const ib = img.getBoundingClientRect();
  const gaps = []; for (let k = 1; k < rows.length; k++) gaps.push(Math.round((rows[k].top - rows[k-1].bottom) * 10) / 10);
  const steps = []; for (let k = 1; k < rows.length; k++) steps.push(Math.round((rows[k].top - rows[k-1].top) * 10) / 10);
  v.push({card: i, rows: rows.length, gaps: gaps, steps: steps, overflow: Math.round((rows[rows.length-1].bottom - ib.bottom) * 10) / 10, cardH: Math.round(h.getBoundingClientRect().height)}); }); return v; }"""

# G13: logic của audit_space.py (hàng flex ngang: phần tử chiếm < 30% bề rộng hàng và <= 2 phần tử) áp trong từng thẻ
G13 = """() => { const v = []; const vis = e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  document.querySelectorAll('.card').forEach((card, ci) => { card.querySelectorAll('*').forEach(c => { const cs = getComputedStyle(c); if (c.matches('.fbtn')) return;
    if (!(cs.display === 'flex' || cs.display === 'inline-flex') || cs.flexDirection.startsWith('column') || !vis(c)) return;
    const kids = [...c.children].filter(vis); const tn = [...c.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
    if (!kids.length && !tn.length) return; const cr = c.getBoundingClientRect();
    const W = cr.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight); if (W < 80) return;
    const rs = kids.map(k => k.getBoundingClientRect()).concat(tn.map(n => { const rg = document.createRange(); rg.selectNodeContents(n); return rg.getBoundingClientRect(); }).filter(r => r.width > 0));
    const lines = []; rs.forEach(r => { const l = lines.find(l => Math.min(l.b, r.bottom) - Math.max(l.y, r.top) > 0.5 * Math.min(l.b - l.y, r.bottom - r.top)); if (l) { l.items.push(r); l.y = Math.min(l.y, r.top); l.b = Math.max(l.b, r.bottom); } else lines.push({y: r.top, b: r.bottom, items: [r]}); });
    lines.forEach(l => { const used = l.items.reduce((a, r) => a + r.width, 0); if (used / W < 0.30 && l.items.length <= 2) v.push({card: ci, row: c.className, items: l.items.length, usedPct: Math.round(100 * used / W)}); }); }); });
  return v; }"""


G14 = """(narrow) => { const v = []; const sel = narrow ? 'button, a.send, .btn' : 'button, a.send, .btn, .chip, .st, .lack, .sentl, .mscore, .phchip, .mk-chip, .hero__ai, .hero__n, .sec__n, .chosen, .more';
  document.querySelectorAll(sel).forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return;
    const ws = [e, ...e.querySelectorAll('*')].filter(x => x.scrollWidth > x.clientWidth + 0.5 && getComputedStyle(x).display !== 'inline' && x.clientWidth > 0);
    const tops = new Set(); const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n; while (n = w.nextNode()) { if (!n.textContent.trim()) continue; const rg = document.createRange(); rg.selectNodeContents(n); [...rg.getClientRects()].forEach(q => { if (q.width > 0) tops.add(Math.round(q.top / 6)); }); }
    if (tops.size > 1 || ws.length) v.push({cls: e.className.toString().slice(0, 20), txt: e.textContent.trim().slice(0, 24), lines: tops.size, overflow: ws.length}); });
  return v; }"""
G15 = """() => { const v = []; const els = [...document.querySelectorAll('button, a.send, a.miss, .mmore, .mmore2 a, a.row')].filter(e => e.getBoundingClientRect().width > 0);
  const T = els.map(e => { const r = e.getBoundingClientRect(), q = getComputedStyle(e, '::before'); const has = q.position === 'absolute' && q.content !== 'none' && q.content !== 'normal';
    const t = has ? parseFloat(q.top) : 0, b = has ? parseFloat(q.bottom) : 0, l = has ? parseFloat(q.left) : 0, rr = has ? parseFloat(q.right) : 0;
    return {e, x0: r.left + l, x1: r.right - rr, y0: r.top + t, y1: r.bottom - b, n: (e.className.toString() + ' ' + e.textContent.trim().slice(0, 12))}; });
  T.forEach(a => { if (a.x1 - a.x0 < 43.99 || a.y1 - a.y0 < 43.99) v.push({small: a.n, w: Math.round(a.x1 - a.x0), h: Math.round(a.y1 - a.y0)}); });
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const a = T[i], b = T[j]; if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
    const ox = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0), oy = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0); if (ox > 0.5 && oy > 0.5) v.push({overlap: [a.n, b.n], ox: Math.round(ox * 10) / 10, oy: Math.round(oy * 10) / 10}); }
  return v; }"""
BTN = """() => [...document.querySelectorAll('button, a.send')].filter(e => e.getBoundingClientRect().width > 0 && !e.matches('.sqr')).map(e => { const cs = getComputedStyle(e); return e.getBoundingClientRect().height - parseFloat(cs.paddingTop) * (e.matches('.call') ? 2 : 0); })"""

res = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for man in ("home", "matches", "matches-selected", "detail", "detail-free", "list"):
        pg = br.new_page(viewport={"width": 390, "height": 844})
        pg.goto(BASE + man + ".html", wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => 1)")
        res[man] = {"fix": pg.evaluate(FIX), "m": pg.evaluate(MEASURE), "gap": pg.evaluate(GAP), "lab": pg.evaluate(LAB) if man in ("matches", "matches-selected", "list") else [], "g11": pg.evaluate(G11) if man in ("matches", "matches-selected", "list") else [], "g10": pg.evaluate(G10) if man in ("matches", "matches-selected", "list") else [], "g13": pg.evaluate(G13) if man in ("matches", "matches-selected", "list") else [], "call": pg.evaluate(CALL) if man in ("matches", "matches-selected", "list") else [], "g14": pg.evaluate(G14, False) + [dict(x, vp=320) for x in (lambda: (pg.set_viewport_size({"width": 320, "height": 844}), pg.evaluate(G14, True))[1])()] if False else None, "g15": pg.evaluate(G15), "btn": pg.evaluate(BTN)}
        if True:
            r14 = pg.evaluate(G14, False); pg.set_viewport_size({"width": 320, "height": 844}); r14 += [dict(x, vp=320) for x in pg.evaluate(G14, True)]
            res[man]["g14"] = r14
        pg.close()
    br.close()

# G2
g2 = {m: len(v["fix"]) for m, v in res.items()}
ok2 = all(g2[m] == 0 for m in ("home", "matches", "matches-selected", "list")) and g2["detail"] == 1 and g2["detail-free"] == 1
out(ok2, "G2 phần tử fixed/sticky ở đáy (bottom>=700): %s" % g2)

# G3 (detail + detail-free; đáy khối khách hợp phải <= 772)
for nm in ("detail", "detail-free"):
    d = res[nm]["m"]; lim = 844 - d["bar"]
    out(d["price"] < lim and d["contact"] < lim and d["miss"] is not None and d["miss"] < lim and d["missClipped"] is False and d["matchBottom"] <= 772,
        "G3 %s: đáy giá y=%s, đáy liên hệ y=%s, đáy hàng Sửa/Bài đăng y=%s, đáy biểu ngữ y=%s, chữ biểu ngữ bị cắt=%s, đáy khối khách y=%s (<=772), giới hạn=%s"
        % (nm, d["price"], d["contact"], d["dact"], d["miss"], d["missClipped"], d["matchBottom"], lim))
out(res["detail"]["m"]["matchBottom"] == res["detail-free"]["m"]["matchBottom"], "G3b khối khoá cùng chiều cao khối khách: %s vs %s" % (res["detail"]["m"]["matchBottom"], res["detail-free"]["m"]["matchBottom"]))

# G5
mj = json.load(open(os.path.join(HERE, "shots", "measure.json"), encoding="utf-8"))
H = mj["hashes"]; same = [k for k in H if k.endswith("-light-first") and H[k] == H[k.replace("light", "dark")]]
same += [k for k in H if k.endswith("-light-full") and H[k] == H[k.replace("light", "dark")]]
schemes_ok = all(v["scheme"] == k.split("-")[-1] for k, v in mj["meas"].items())
fonts_ok = all(all(v["fonts"]) for v in mj["meas"].values())
price_ok = all(f.startswith('"Be Vietnam Pro"') or f.startswith("Be Vietnam Pro") or f.startswith("'Be Vietnam Pro'") for v in mj["meas"].values() for f in v["fam"]["price"])
n_price = sum(len(v["fam"]["price"]) for v in mj["meas"].values())
import re as _re
mono_txt = sorted({t for v in mj["meas"].values() for t in v["fam"]["mono"]})
mono_ok = all(_re.fullmatch(r"[0-9 ]{9,13}", t) for t in mono_txt)
out(not same and schemes_ok and fonts_ok and price_ok and n_price > 0 and mono_ok, "G5 ảnh sáng/tối khác hash (trùng: %s), data-scheme đúng: %s, phông đã nạp (Be Vietnam Pro 600, Be Vietnam Pro 600 số, JetBrains Mono 500 mọi ảnh): %s; phần tử giá/số=%d đều Be Vietnam Pro: %s; chữ dùng JetBrains Mono (chỉ SĐT): %s -> %s" % (same, schemes_ok, fonts_ok, n_price, price_ok, mono_txt, mono_ok))

# G7: nút nền đặc cách mép thẻ/hàng (dưới, phải) >= 8px và cách phần tử nội dung gần nhất phía trên (ảnh, dòng chữ) >= 8px
gv = {m: res[m]["gap"] for m in res if res[m]["gap"]}
out(not gv, "G7 nút nền đặc cách mép thẻ (dưới, phải) và phần tử nội dung phía trên >= 8px (home, matches, list, detail, detail-free), vi phạm: %s" % (gv or "không"))

# G8: nhãn/chip trong thẻ cách mép trong thẻ >= 8px và không bị cắt chữ
g8v = {m: res[m]["lab"] for m in res if res[m]["lab"]}
out(not g8v, "G8 nhãn/chip trong thẻ (matches, matches-selected, list) cách mép thẻ >= 8px, không bị cắt; vi phạm: %s" % (g8v or "không"))

# G9b (thay G9 từ 5/11): các nút trong hàng đáy thẻ chia đều (lệch bề rộng <= 2px), cao >= 44px, đúng số nút (list 3, matches 2)
g9 = {}
for m, n in (("matches", (2,)), ("matches-selected", (2,)), ("list", (2, 3))):
    cs = res[m]["call"]
    bad = [c for c in cs if c["n"] not in n or c["spread"] > 2 or c["minH"] < 44]
    if bad or not cs:
        g9[m] = bad or "không tìm thấy hàng đáy"
if not any(c["n"] == 2 for c in res["list"]["call"]):
    g9["list"] = "không có thẻ ẩn Gọi (2 nút)"
out(not g9, "G9b nút hàng đáy thẻ chia đều (lệch <= 2px), cao >= 44px (list 3 nút, matches 2 nút); thẻ vi phạm: %s" % (g9 or "không"))

# G14 / G15 (6/11): xem hàm G14_15 ở trên; kết quả res[m]["g14"], res[m]["g15"]
g14 = {m: res[m]["g14"] for m in res if res[m]["g14"]}
out(not g14, "G14 nút/nhãn không xuống dòng, không tràn (số dòng chữ = 1, scrollWidth <= clientWidth; 390 và 320 rộng), vi phạm: %s" % (g14 or "không"))
g15 = {m: res[m]["g15"] for m in res if res[m]["g15"]}
out(not g15, "G15 vùng bấm (phần nhìn thấy + ::before) >= 44px mỗi chiều và không chồng nhau; vi phạm: %s" % (g15 or "không"))
tot = {m: res[m]["btn"] for m in res}
print("CỠ NÚT (nhìn thấy cao px, theo màn):", {m: sorted({round(x) for x in v}) for m, v in tot.items()})
# G6
hh = {m: (res[m]["m"]["bodyH"], res[m]["m"]["contentBottom"]) for m in ("home",)}
okc = True; txt = []
for nm in ("list", "matches", "matches-selected"):
    l = res[nm]["m"]; txt.append("%s: thẻ trọn khung đầu=%s, cao nhất=%spx (%s)" % (nm, l["cardsIn"], max(l["cardH"]), l["cardH"]))
    lim = 168 if nm.startswith("list") else 164  # list 168 (quyết 5/11, hàng đáy 3 nút chữ), matches 164 (quyết 4/11)
    okc = okc and l["cardsIn"] >= 3 and max(l["cardH"]) <= lim
out(all(v[0] <= 844 for v in hh.values()) and okc, "G6 home (cao trang, đáy nội dung)=%s; %s" % (hh, "; ".join(txt)))
# G10: hàng giá không để trống bên phải quá 50% chiều rộng cột chữ; giá không bị cắt
g10 = {}; px = {}
for m in ("matches", "matches-selected", "list"):
    px[m] = [c["empty"] for c in res[m]["g10"]]
    bad = [c for c in res[m]["g10"] if c["empty"] > c["col"] * 0.5 or c["clipped"]]
    if bad or not res[m]["g10"]:
        g10[m] = bad or "không có hàng giá"
out(not g10, "G10 hàng giá: khoảng trống phải (px) theo thẻ = %s; vi phạm (>50%% cột hoặc giá bị cắt): %s" % (px, g10 or "không"))
# G11: khoảng hở dọc giữa hai dòng chữ liên tiếp <= 4px, 4 dòng, chữ không tràn khỏi đáy ảnh
g11 = {}; st = {}
for m in ("matches", "matches-selected", "list"):
    st[m] = [c["steps"] for c in res[m]["g11"]]
    bad = [c for c in res[m]["g11"] if c["rows"] != 4 or max(c["gaps"]) > 4 or c["overflow"] > 0]
    if bad or not res[m]["g11"]:
        g11[m] = bad or "không có thẻ"
out(not g11, "G11 khe dọc giữa các dòng chữ <= 4px, đủ 4 dòng (list bỏ dòng điều khoản từ 5/11), đáy dòng cuối <= đáy ảnh; bước dòng (px) thẻ đầu = %s; vi phạm: %s" % ({m: v[0] for m, v in st.items()}, g11 or "không"))

# G12: đáy khối khách / khối khoá cách đỉnh nút đáy >= 24px (detail, detail-free)
g12 = {nm: (res[nm]["m"]["barTop"] - res[nm]["m"]["matchBottom"]) for nm in ("detail", "detail-free")}
out(all(v >= 24 for v in g12.values()), "G12 đáy khối khách/khoá tới đỉnh nút đáy (px, cần >= 24): %s" % g12)
# G13
g13 = {m: res[m]["g13"] for m in ("list", "matches", "matches-selected") if res[m]["g13"]}
out(not g13, "G13 hàng gần rỗng trong thẻ (phần tử chiếm < 30%% bề rộng hàng, <= 2 phần tử), vi phạm: %s" % (g13 or "không"))
json.dump(res, open(os.path.join(HERE, "shots", "gates.json"), "w", encoding="utf-8"), indent=1)
print("TỔNG: %s" % ("TẤT CẢ ĐẠT" if not fails else "%d cổng đỏ" % len(fails)))
