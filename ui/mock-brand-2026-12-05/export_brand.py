"""BRAND 06/12: xuat bo tep logo chinh thuc (Khanh chot Rc cho >= 33 px, ban co nho kieu 1 cho <= 32 px).

Chay: python ui/mock-brand-2026-12-05/export_brand.py
Ra: webapp/static/brand/ (nguon chinh, may chu dung) va chep favicon/og sang landing v8/web/ qua build_web.py.
Hinh lay tu geo_r.py (cung tep da do khe), nen tep xuat ra trung voi so do trong README.
"""
import base64
import io
import json
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import geo_r  # noqa: E402
import build  # noqa: E402  (bang mau C, anh dai dien bot, ham og)

BIG, SMALL = "RcF", "RcFs"   # Khanh chot 06/12: mai 5,5, to 4,5, le bang Mf (F); <= 32 px cung hinh mo 100/82/64
C = build.C
OUT = REPO / "webapp" / "static" / "brand"
FONT = REPO / "webapp" / "static" / "v2" / "fonts" / "space-grotesk-700-latin.woff2"


def mark_svg(kind, fg, bg, rx=16, scale=1.0, size=None):
    """SVG doc lap: o nen bo goc rx (0 = vuong tran vien) + net logo. scale < 1 thu net vao giua (anh tron Telegram)."""
    inner = geo_r.svg(kind).replace("{fg}", fg)
    if scale != 1:
        inner = '<g transform="translate(32 32) scale(%g) translate(-32 -32)">%s</g>' % (scale, inner)
    wh = ' width="%d" height="%d"' % (size, size) if size else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"%s><rect width="64" height="64" rx="%g" fill="%s"/>%s</svg>'
            % (wh, rx, bg, inner))


def lockup_svg(fg_mark, bg_mark, ink, text_w):
    """Logo + chu TrueNest ngang. Chu dung Space Grotesk 700 (giong thanh dau landing), nhung phong woff2 trong tep."""
    font = base64.b64encode(FONT.read_bytes()).decode()
    w = 64 + 16 + text_w
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.1f 64"><style>@font-face{font-family:"TNSG";font-weight:700;'
            'src:url(data:font/woff2;base64,%s) format("woff2")}</style>'
            '<rect width="64" height="64" rx="16" fill="%s"/>%s'
            '<text x="80" y="45.5" font-family="TNSG,\'Space Grotesk\',sans-serif" font-weight="700" font-size="40" letter-spacing="-0.8" fill="%s">TrueNest</text></svg>'
            % (w, font, bg_mark, geo_r.svg(BIG).replace("{fg}", fg_mark), ink))


def shoot(pg, html, w, h, path, transparent=False):
    pg.set_viewport_size({"width": w, "height": h})
    pg.set_content("<!doctype html><html><head><style>*{margin:0}html,body{background:transparent}"
                   "svg{display:block;width:%dpx;height:%dpx}</style></head><body>%s</body></html>" % (w, h, html))
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(120)
    pg.screenshot(path=str(path), omit_background=transparent)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    light = ("#ffffff", C["clay"])
    dark = (C["on_clay_d"], C["clay_d"])
    # 1. SVG dau logo: ban lon + ban co nho, sang/toi
    for name, kind, (fg, bg) in (("truenest-mark.svg", BIG, light), ("truenest-mark-dark.svg", BIG, dark),
                                 ("truenest-mark-small.svg", SMALL, light), ("truenest-mark-small-dark.svg", SMALL, dark),
                                 ("favicon.svg", SMALL, light)):
        (OUT / name).write_text(mark_svg(kind, fg, bg), encoding="utf-8")
        files[name] = "svg"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        # do be rong chu de dat viewBox lockup vua khit
        pg.set_content("<style>@font-face{font-family:T;src:url(data:font/woff2;base64,%s)}</style>"
                       "<span id=t style='font:700 40px T;letter-spacing:-0.8px;white-space:nowrap'>TrueNest</span>"
                       % base64.b64encode(FONT.read_bytes()).decode())
        pg.evaluate("document.fonts.ready")
        text_w = pg.evaluate("document.getElementById('t').getBoundingClientRect().width")
        for name, (fg, bg), ink in (("truenest-lockup.svg", light, C["ink"]), ("truenest-lockup-dark.svg", dark, C["ink_d"])):
            (OUT / name).write_text(lockup_svg(fg, bg, ink, text_w), encoding="utf-8")
            files[name] = "svg"
        # 2. favicon.ico: 16/32/48 tu ban co nho, moi co ve rieng (khong thu nho tu mot anh lon)
        ico = []
        for s in (16, 32, 48):
            path = HERE / ("_ico%d.png" % s)
            shoot(pg, mark_svg(SMALL, *light), s, s, path, transparent=True)
            ico.append(Image.open(path).convert("RGBA"))
            path.unlink()
        ico[-1].save(OUT / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)], append_images=ico[:-1])
        files["favicon.ico"] = "16/32/48"
        # 3. icon PNG ban lon: apple-touch 180 (vuong tran vien, iOS tu bo goc), manifest 192/512
        for name, s in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
            shoot(pg, mark_svg(BIG, *light, rx=0), s, s, OUT / name)
            files[name] = "%dx%d" % (s, s)
        # 4. anh dai dien nhom Telegram 640: nen cam tran vien, net thu 0,82 de khong cham vong cat tron
        shoot(pg, mark_svg(BIG, *light, rx=0, scale=.82), 640, 640, OUT / "telegram-group-640.png")
        files["telegram-group-640.png"] = "640x640"
        # 5. og:image landing 1200x630 (chu da duyet giu nguyen, logo moi, Ember robot da chot)
        # dong Ember vi: Khanh chon cau 2 (06/12); ban en: Khanh duyet nguyen van 06/12 (tieu de, nhan, Daisy ban B, Ember)
        pg.set_viewport_size({"width": 1200, "height": 630})
        src = HERE / "_og.html"
        import shutil  # /gioi-thieu, /m/, /kho doc anh og o webapp/static/landing/og.jpg (en: og-en.jpg)
        for name, served, html in (
                ("og-landing.jpg", "og.jpg", build.og_landing(BIG, (build.EMBER_CHOT, C["surface2"], C["clay"]), "Tìm nhà thuê không tốn sức")),
                ("og-landing-en.jpg", "og-en.jpg", build.og_landing(BIG, (build.EMBER_CHOT, C["surface2"], C["clay"]), "Find a rental, effortlessly", "en"))):
            src.write_text(html, encoding="utf-8")
            pg.goto(src.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(200)
            raw = pg.screenshot()
            Image.open(io.BytesIO(raw)).convert("RGB").save(OUT / name, quality=88, optimize=True)
            files[name] = "1200x630"
            shutil.copyfile(OUT / name, REPO / "webapp" / "static" / "landing" / served)
        src.unlink()
        b.close()
    (OUT / "README.md").write_text(README % json.dumps(files, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in files.items():
        print(k, v, (OUT / k).stat().st_size, "byte")


README = """# Bo tep thuong hieu TrueNest (xuat boi ui/mock-brand-2026-12-05/export_brand.py, khong sua tay)

Logo Rc (Khanh chot 06/12): ban lon tu 33 px; ban co nho cung hinh 3 net, chi doi do mo 100/82/64 %% (ban lon 100/70/45 %%), tu 32 px tro xuong. Mai 5,5, net to 4,5; le toi mep o bang Mf (canh hep 12,5 %%).
Tep:
%s
"""

if __name__ == "__main__":
    main()
