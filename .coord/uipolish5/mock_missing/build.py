"""Bản nháp chip thiếu đúng dòng: vá BẢN SAO ui2.js + app2.css, chụp 390px sáng/tối."""
import base64, io, json, pathlib, shutil
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
SRC = pathlib.Path(r"D:\TrueNest\TrueNestAssistant\webapp\static\v2")
OUT = HERE / "v2"
if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC, OUT)

ui = (OUT / "ui2.js").read_text(encoding="utf-8")
def sub(old, new):
    global ui
    assert ui.count(old) == 1, old
    ui = ui.replace(old, new)

sub("(missing.length ? missingChip(l, id, missing[0], missing.length) : '')", "''")
sub("var photoMarks =", """var gap = function (name) { var f = missing.filter(function (x) { return x.name === name; })[0]; return f ? '<button type="button" class="tn-gap"><i>+ ' + esc(f.label) + '</i></button>' : ''; };
    var photoMarks =""")
sub("""esc(price || 'Chưa có giá') + '</span>""", """esc(price || 'Chưa có giá') + '</span>""")
sub("""<span class="tn-price' + (price ? '' : ' is-none') + '">' + esc(price || 'Chưa có giá') + '</span>""",
    """' + (price ? '<span class="tn-price">' + esc(price) + '</span>' : gap('price_vnd')) + '""")
sub("if (br || wc || area) {", "if (br || wc || area || gap('bedrooms') || gap('bathrooms') || gap('area_m2')) {")
sub("""(br ? '<span>' + ICON.bed(13) + '<b>' + esc(br) + '</b></span>' : '')""",
    """(br ? '<span>' + ICON.bed(13) + '<b>' + esc(br) + '</b></span>' : gap('bedrooms'))""")
sub("""(wc ? '<span>' + ICON.bath(13) + '<b>' + esc(wc) + '</b></span>' : '')""",
    """(wc ? '<span>' + ICON.bath(13) + '<b>' + esc(wc) + '</b></span>' : gap('bathrooms'))""")
sub("""(area ? '<span>' + ICON.area(13) + '<b>' + esc(area) + '</b></span>' : '')""",
    """(area ? '<span>' + ICON.area(13) + '<b>' + esc(area) + '</b></span>' : gap('area_m2'))""")
sub("if (amenities.length) h += '<div class=\"tn-tags tn-tags--amenities\">'",
    "if (!amenities.length && gap('amenities')) h += '<div class=\"tn-tags tn-tags--amenities\">' + gap('amenities') + '</div>';\n    if (amenities.length) h += '<div class=\"tn-tags tn-tags--amenities\">'")
sub("""'<span>' + esc(fallback) + '</span>') + '</div><div class="tn-acts">'""",
    """(gap('available_from') || '<span>' + esc(fallback) + '</span>')) + '</div><div class="tn-acts">'""")
(OUT / "ui2.js").write_text(ui, encoding="utf-8")

css = """
.tn-gap { --tn-missing: var(--st-soon); --tn-missing-border: color-mix(in srgb, var(--st-soon) 65%, transparent); flex: none; padding: 0; border: 0; background: transparent; color: var(--tn-missing); font: inherit; }
:root[data-scheme="light"] .tn-gap { --tn-missing: var(--c-text-3); --tn-missing-border: color-mix(in srgb, var(--c-text-3) 70%, transparent); }
.tn-gap > i { display: flex; align-items: center; height: 22px; padding: 0 8px; border: 1.5px dashed var(--tn-missing-border); border-radius: var(--r-pill); font-style: normal; font-weight: 500; }
"""
with open(OUT / "app2.css", "a", encoding="utf-8") as f:
    f.write(css)

P = {"id": "x", "status": "submitted", "district": "Liên Chiểu", "photo_count": 5, "availability": {"label": "Trống ngay"}}
def card(i, **k):
    d = dict(P, id=f"c{i}"); d.update(k); return d
Q = lambda *f: [{"field": a, "label": b} for a, b in f]
WC, AM, AR, BR, PR, AV = ("bathrooms", "WC"), ("amenities", "tiện ích"), ("area_m2", "diện tích"), ("bedrooms", "phòng ngủ"), ("price_vnd", "giá"), ("available_from", "ngày trống")
cards = [
    card(1, title="2PN · Liên Chiểu", price_vnd=14000000, bedroom_label="2PN", area_m2=64, amenities=["View biển"], quality_missing=Q(WC)),
    card(2, title="2PN · Cẩm Lệ", district="Cẩm Lệ", price_vnd=24000000, bedroom_label="2PN", area_m2=72, quality_missing=Q(WC, AM)),
    card(3, title="1PN · Sơn Trà", district="Sơn Trà", price_vnd=21000000, bedroom_label="1PN", bathrooms=1, quality_missing=Q(AR, AM)),
    card(4, title="Nhà 3PN · Thanh Khê", district="Thanh Khê", bedroom_label="3PN", bathrooms=2, area_m2=50, amenities=["Thang máy"], quality_missing=Q(PR)),
    card(5, title="Studio · Hải Châu", district="Hải Châu", price_vnd=8000000, area_m2=30, bathrooms=1, amenities=["Ban công"], availability={}, quality_missing=Q(BR, AV)),
    card(6, title="2PN · Ngũ Hành Sơn", district="Ngũ Hành Sơn", price_vnd=16000000, bedroom_label="2PN", bathrooms=2, area_m2=70, amenities=["Hồ bơi", "Gym"], quality_missing=[]),
]
(HERE / "mock.html").write_text("""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="v2/tokens.css"><link rel="stylesheet" href="v2/app2.css"></head><body>
<div class="tn-page" style="padding:12px 16px"><div class="tn-list" id="list"></div></div>
<script src="v2/platform.js"></script><script src="v2/api2.js"></script><script src="v2/ui2.js"></script>
<script>document.getElementById('list').innerHTML = %s.map(function (l) { return TrueNestUI.listingCard(l); }).join('');</script></body></html>""" % json.dumps(cards, ensure_ascii=False), encoding="utf-8")

shot = Image.open(r"C:\Users\quock\.claude\uploads\80571e8e-8523-4804-986d-f921ca5b9762\a30c53f7-image.png").convert("RGB")
boxes = [(70, 635, 308, 864), (70, 1028, 308, 1216), (70, 1380, 308, 1568), (70, 1732, 308, 1920)]
pics = []
for b in boxes:
    buf = io.BytesIO(); shot.crop(b).save(buf, "JPEG", quality=85)
    pics.append("data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode())

with sync_playwright() as p:
    br = p.chromium.launch()
    for scheme in ("dark", "light"):
        page = br.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto((HERE / "mock.html").as_uri())
        page.evaluate("""([s, pics]) => { document.documentElement.setAttribute('data-scheme', s);
          document.querySelectorAll('.tn-lc .tn-ph').forEach((el, i) => { el.style.backgroundImage = 'url(' + pics[i % pics.length] + ')'; el.style.backgroundSize = 'cover'; el.style.backgroundPosition = 'center'; }); }""", [scheme, pics])
        page.wait_for_timeout(300)
        page.screenshot(path=str(HERE / f"mock-{scheme}.png"), full_page=True)
        print(scheme, "errors:", errs, "cards:", page.locator(".tn-lc").count(), "chips:", page.locator(".tn-gap").count(),
              "overflow:", page.evaluate("[...document.querySelectorAll('.tn-specs,.tn-tags--amenities,.tn-lc__price-row')].filter(e => e.scrollWidth > e.clientWidth + 1).length"),
              "card h:", page.evaluate("[...document.querySelectorAll('.tn-lc')].map(e => Math.round(e.getBoundingClientRect().height))"))
    br.close()
