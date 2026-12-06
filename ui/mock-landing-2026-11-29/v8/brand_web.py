"""BRAND 06/12: logo Rc (Khanh chot) cho landing v8 - dung chung cho build_v8 (trang gop), build_legal (Hoi dap, Dieu khoan)
va build_web (ban Cloudflare Pages).

- MARK: SVG noi tuyen o thanh dau, ban co nho (3 net cung hinh, mo 100/82/64) vi logo cao 28 px <= 32 px. Mau di qua token (.bm trong v8.css /
  legal.css): nen var(--b-primary), net var(--b-on-primary), nen toi tu doi theo data-scheme. Khong ma hex.
- FAVICON_HEAD: favicon SVG noi tuyen (chay ca ban mot tep cho Artifact).
- WEB_HEAD: them cho ban web: favicon.ico, apple-touch-icon, og:* (chu og lay nguyen van tu webapp/landing_public.py _META 'vi').
- copy_assets(out): chep tep tu webapp/static/brand/ (xuat boi ui/mock-brand-2026-12-05/export_brand.py) sang web/.
"""
import html
import pathlib
import shutil
import sys
import urllib.parse

V8 = pathlib.Path(__file__).resolve().parent
REPO = V8.parents[2]
BRAND = REPO / "webapp" / "static" / "brand"
sys.path.insert(0, str(REPO / "ui" / "mock-brand-2026-12-05"))
import geo_r  # noqa: E402

SMALL = "RcFs"   # Khanh chot 06/12: Rc mai 5,5 to 4,5, le bang Mf (F), <= 32 px cung hinh mo 100/82/64
SITE = "https://truenest.vn"   # ten mien landing (Cloudflare Pages); og:image phai la URL tuyet doi

MARK = ('<svg class="bm" viewBox="0 0 64 64" width="28" height="28" aria-hidden="true" focusable="false">'
        '<rect class="bm-bg" width="64" height="64" rx="16"/>' + geo_r.svg(SMALL).replace("{fg}", "currentColor") + '</svg>')

_fav = (BRAND / "favicon.svg").read_text(encoding="utf-8")
FAVICON_HEAD = '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%s">' % urllib.parse.quote(_fav, safe=":/= ")  # ma hoa ca dau " (06/12: de nguyen " lam dut thuoc tinh href)

OG_TITLE = "TrueNest · Kết nối môi giới và người thuê"
OG_DESC = "Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản."
WEB_HEAD = ('<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="apple-touch-icon" href="/apple-touch-icon.png">'
            '<meta name="description" content="%s">'
            '<meta property="og:type" content="website"><meta property="og:url" content="%s/">'
            '<meta property="og:title" content="%s"><meta property="og:description" content="%s">'
            '<meta property="og:image" content="%s/og-landing.jpg"><meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630"><meta property="og:locale" content="vi_VN">'
            '<meta name="twitter:card" content="summary_large_image">'
            % (html.escape(OG_DESC), SITE, html.escape(OG_TITLE), html.escape(OG_DESC), SITE))

ASSETS = ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "og-landing.jpg", "og-landing-en.jpg")  # en: Pages Function cua LANDING4 tro toi


def copy_assets(out):
    for name in ASSETS:
        shutil.copyfile(BRAND / name, out / name)
    return ASSETS
