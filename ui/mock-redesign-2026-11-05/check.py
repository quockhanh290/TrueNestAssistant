"""Chụp + cổng kiểm cho bản thiết kế lại 05/11. Cần máy chủ tĩnh cổng 8792 (đang chạy).
Ảnh: shots/<man>-<light|dark>-<first|full>.png, board-<scheme>.png (6 màn), vs-<man>.png (cũ | mới).
Kết quả: shots/gates.json + in tóm tắt."""
import hashlib, json, os, re, sys
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "mock-final-2026-11-04", "shots")
BASE = "http://127.0.0.1:8792/UI/mock-redesign-2026-11-05/"
MEN = ["home", "list", "matches", "matches-selected", "detail", "detail-free"]
BAR_OK = {"detail", "detail-free", "matches-selected"}
SH = os.path.join(HERE, "shots")
os.makedirs(SH, exist_ok=True)

fails, info = [], {}


def bad(g, m):
    fails.append("%s %s" % (g, m))


# G1 không mã màu; G4 biến đều có định nghĩa
tok = open(os.path.join(HERE, "..", "..", "webapp", "static", "v2", "tokens.css"), encoding="utf-8").read()
defined = set(re.findall(r"(--[\w-]+)\s*:", tok))
for fn in [f for f in os.listdir(HERE) if f.endswith((".html", ".css"))]:
    s = open(os.path.join(HERE, fn), encoding="utf-8").read()
    s_nosvg = re.sub(r'<symbol[^>]*>.*?</symbol>', '', s)
    for m in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", s_nosvg):
        bad("G1", "%s có %s" % (fn, m))
    defined |= set(re.findall(r"(--[\w-]+)\s*:", s))
for fn in [f for f in os.listdir(HERE) if f.endswith((".html", ".css"))]:
    s = open(os.path.join(HERE, fn), encoding="utf-8").read()
    for v in set(re.findall(r"var\((--[\w-]+)", s)) - defined:
        bad("G4", "%s dùng biến lạ %s" % (fn, v))

JS = r"""() => {
 const vw = innerWidth, vh = innerHeight, out = {};
 const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
 out.hscroll = document.documentElement.scrollWidth - vw;
 out.scrollH = document.documentElement.scrollHeight;
 // chữ < 12px
 out.small = [];
 document.querySelectorAll('body *').forEach(e => {
   if (![...e.childNodes].some(x => x.nodeType == 3 && x.textContent.trim()) || !vis(e)) return;
   if (parseFloat(getComputedStyle(e).fontSize) < 12) out.small.push(e.textContent.trim().slice(0, 30)); });
 // vùng bấm
 const taps = [...document.querySelectorAll('button:not(.chip), a')].filter(vis);
 out.tapSmall = taps.map(e => [e, e.getBoundingClientRect()]).filter(([e, r]) => r.height < 43.5 || r.width < 43.5)
   .map(([e, r]) => e.textContent.trim().slice(0, 20) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
 out.overlap = [];
 for (let i = 0; i < taps.length; i++) for (let j = i + 1; j < taps.length; j++) {
   const a = taps[i], b = taps[j]; if (a.contains(b) || b.contains(a)) continue;
   if (!!a.closest('.bar') != !!b.closest('.bar')) continue;
   const r = a.getBoundingClientRect(), s = b.getBoundingClientRect();
   const w = Math.min(r.right, s.right) - Math.max(r.left, s.left), h = Math.min(r.bottom, s.bottom) - Math.max(r.top, s.top);
   if (w > 0.5 && h > 0.5) out.overlap.push(a.textContent.trim().slice(0, 15) + ' / ' + b.textContent.trim().slice(0, 15)); }
 // chữ trong nút: không xuống dòng, không tràn
 out.btnWrap = [];
 document.querySelectorAll('button, .tb, .chip').forEach(e => { if (!vis(e)) return;
   const lh = parseFloat(getComputedStyle(e).lineHeight) || 20;
   const range = document.createRange(); range.selectNodeContents(e); const rr = range.getBoundingClientRect();
   if (e.scrollWidth > e.clientWidth + 1 || (e.textContent.trim() && rr.height > lh * 1.5)) out.btnWrap.push(e.textContent.trim().slice(0, 25)); });
 // phần phải của mỗi hàng chữ (giá, trạng thái, nhãn) không bị cắt; phần trái được rút gọn bằng dấu ...
 out.rightCut = []; out.leftCut = 0;
 document.querySelectorAll('.ln').forEach(l => { const k = [...l.children];
   k.slice(1).forEach(c => { if (c.scrollWidth > c.clientWidth + 1) out.rightCut.push(c.textContent.trim()); });
   if (k[0] && k[0].scrollWidth > k[0].clientWidth + 1) out.leftCut++; });
 // phần tử ghim đáy
 out.fixed = [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).position == 'fixed').map(e => e.className);
 const bar = document.querySelector('.bar'); out.barTop = bar ? bar.getBoundingClientRect().top : vh;
 // nút đáy chia đều
 out.barBtns = bar ? [...bar.querySelectorAll('.btn')].map(b => Math.round(b.getBoundingClientRect().width)) : [];
 // dòng trọn trong khung đầu
 out.rowsFull = [...document.querySelectorAll('.grp .cr')].filter(e => { const r = e.getBoundingClientRect();
   return r.top >= 0 && r.bottom <= out.barTop; }).length;
 out.rowH = [...document.querySelectorAll('.grp .cr')].map(e => Math.round(e.getBoundingClientRect().height));
 const y = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().bottom) : null; };
 out.y = {price: y('.dp'), facts: y('.facts'), contact: y('.grp:nth-of-type(1)') , last: null};
 const grps = [...document.querySelectorAll('.grp')];
 out.grpBottom = grps.map(g => Math.round(g.getBoundingClientRect().bottom));
 // phông
 out.priceFam = [...document.querySelectorAll('.pr, .dp .num, .num')].map(e => getComputedStyle(e).fontFamily.split(',')[0]);
 out.mono = [];
 document.querySelectorAll('body *').forEach(e => { if (![...e.childNodes].some(x => x.nodeType == 3 && x.textContent.trim())) return;
   if (getComputedStyle(e).fontFamily.indexOf('JetBrains') >= 0) out.mono.push(e.textContent.trim()); });
 return out; }"""

hashes = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for man in MEN:
        for sch in ("light", "dark"):
            for W in (390, 320):
                ctx = br.new_context(viewport={"width": W, "height": 844}, device_scale_factor=2)
                pg = ctx.new_page()
                pg.goto(BASE + man + ".html", wait_until="load")
                pg.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", sch)
                pg.evaluate("Promise.all([document.fonts.load('600 16px \"Be Vietnam Pro\"','Việt'), document.fonts.load('400 14px \"Be Vietnam Pro\"','Việt'), document.fonts.load('500 16px \"JetBrains Mono\"','0912')]).then(()=>document.fonts.ready)")
                pg.wait_for_timeout(300)
                r = pg.evaluate(JS)
                k = "%s-%s-%d" % (man, sch, W)
                info[k] = r
                if W == 390:
                    for kind, full in (("first", False), ("full", True)):
                        fn = os.path.join(SH, "%s-%s-%s.png" % (man, sch, kind))
                        pg.screenshot(path=fn, full_page=full)
                        hashes["%s-%s-%s" % (man, sch, kind)] = hashlib.sha256(open(fn, "rb").read()).hexdigest()
                ctx.close()
                if r["hscroll"] > 0: bad("G-ngang", "%s tràn ngang %dpx" % (k, r["hscroll"]))
                if r["btnWrap"]: bad("G14", "%s chữ nút xuống dòng/tràn: %s" % (k, r["btnWrap"]))
                if r["rightCut"]: bad("G8", "%s phần phải bị cắt: %s" % (k, r["rightCut"]))
                if W != 390: continue
                if r["small"]: bad("G-chữ", "%s chữ <12px: %s" % (k, r["small"][:3]))
                if r["tapSmall"]: bad("G15", "%s vùng bấm <44: %s" % (k, r["tapSmall"][:4]))
                if r["overlap"]: bad("G15", "%s vùng bấm chồng: %s" % (k, r["overlap"][:3]))
                if r["fixed"] and man not in BAR_OK: bad("G2", "%s có fixed: %s" % (k, r["fixed"]))
                if man in BAR_OK and not r["fixed"]: bad("G2", "%s thiếu nút đáy" % k)
                if len(set(r["barBtns"])) > 1 and max(r["barBtns"]) - min(r["barBtns"]) > 2: bad("G9", "%s nút đáy lệch %s" % (k, r["barBtns"]))
                if any(f != '"Be Vietnam Pro"' for f in r["priceFam"]): bad("G5", "%s phông giá %s" % (k, set(r["priceFam"])))
                if any(not re.fullmatch(r"[\d ]+", t) for t in r["mono"]): bad("G5", "%s mono ngoài SĐT: %s" % (k, r["mono"]))
                if man == "home" and r["scrollH"] > 844: bad("G-home", "%s phải cuộn: %d" % (k, r["scrollH"]))
                if man == "list" and r["rowsFull"] < 6: bad("G6", "%s chỉ %d dòng trọn" % (k, r["rowsFull"]))
                if man.startswith("matches") and r["rowsFull"] < 5: bad("G6", "%s chỉ %d dòng trọn" % (k, r["rowsFull"]))
                if man.startswith("detail"):
                    # giá, thông số, liên hệ, nhóm hành động trọn trên nút đáy, cách ≥ 16px
                    g2 = r["grpBottom"][1] if len(r["grpBottom"]) > 1 else 9999
                    if g2 > r["barTop"] - 16: bad("G3", "%s nhóm hành động đáy %d, nút đáy %d" % (k, g2, r["barTop"]))
    br.close()

for man in MEN:
    for kind in ("first", "full"):
        if hashes.get("%s-light-%s" % (man, kind)) == hashes.get("%s-dark-%s" % (man, kind)):
            bad("G5", "%s %s sáng = tối" % (man, kind))


def font(sz):
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def board(items, out, dark):
    ims = [(lab, Image.open(fn).convert("RGB")) for lab, fn in items if os.path.exists(fn)]
    w = max(i.width for _, i in ims); h = max(i.height for _, i in ims) + 90
    bg, fg = ((24, 24, 27), (255, 255, 255)) if dark else ((236, 236, 240), (20, 20, 20))
    im = Image.new("RGB", (len(ims) * (w + 24) + 24, h), bg); d = ImageDraw.Draw(im)
    for n, (lab, i) in enumerate(ims):
        x = 24 + n * (w + 24); d.text((x, 20), lab, fill=fg, font=font(40)); im.paste(i, (x, 80))
    im.save(out)


for sch in ("light", "dark"):
    board([(m, os.path.join(SH, "%s-%s-first.png" % (m, sch))) for m in MEN], os.path.join(SH, "board-%s.png" % sch), sch == "dark")
for m in MEN:
    board([("Bản 05/11 cũ", os.path.join(OLD, "%s-light-first.png" % m)), ("Thiết kế lại", os.path.join(SH, "%s-light-first.png" % m))],
          os.path.join(SH, "vs-%s.png" % m), False)

summ = {k: {"rowsFull": v["rowsFull"], "rowH": sorted(set(v["rowH"])), "scrollH": v["scrollH"], "grpBottom": v["grpBottom"][:3],
            "barTop": round(v["barTop"]), "leftCut": v["leftCut"]} for k, v in info.items() if k.endswith("dark-390")}
json.dump({"fails": fails, "summary": summ}, open(os.path.join(SH, "gates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in summ.items(): print(k, v)
print("FAILS", len(fails)); [print(" ", f) for f in fails]
sys.exit(1 if fails else 0)
