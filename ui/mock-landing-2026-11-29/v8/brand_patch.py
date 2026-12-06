"""BRAND 06/12: va logo Rc + favicon + og thang vao cac tep landing dang deploy.

Vi sao va thay vi dung lai: cac dot GROUPGATE (gate.js, price.js) va LANDINGTGFIX sua thang web/*.html, khong qua build_*.py,
nen chay build_web.py se xoa mat cac sua do. Tep nay chi them, chay lai khong doi gi (bo qua tep da co class="bm").
Chay (o thu muc v8): python brand_patch.py
"""
import pathlib
import re

import brand_web as BW

V8 = pathlib.Path(__file__).resolve().parent
OLD_BRAND_CSS = ".brand{font:700 21px/1 'Space Grotesk',sans-serif;text-decoration:none;letter-spacing:-.02em}"
NEW_BRAND_CSS = (".brand{font:700 21px/1 'Space Grotesk',sans-serif;text-decoration:none;letter-spacing:-.02em;"
                 "display:inline-flex;align-items:center;gap:9px}")
# trang phap ly: thanh dau nen cam (hero), nen logo dao mau: o theo mau chu hero, net theo mau nen hero
BM_MAIN = ".bm{flex:none;display:block;color:var(--b-on-primary)}.bm-bg{fill:var(--b-primary)}"
BM_LEGAL = ".bm{flex:none;display:block;color:var(--b-hero-bg)}.bm-bg{fill:var(--b-hero-fg)}"
LEGAL_HEAD = BW.FAVICON_HEAD + ('<link rel="icon" href="/favicon.ico" sizes="48x48">'
                                '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')
TARGETS = {  # tep -> (so logo thanh dau, phan them sau </title>, mau logo)
    "web/index.html": (2, BW.FAVICON_HEAD + BW.WEB_HEAD, BM_MAIN),
    "web/TrueNest-dieu-khoan.html": (1, LEGAL_HEAD, BM_LEGAL),
    "web/TrueNest-hoi-dap.html": (1, LEGAL_HEAD, BM_LEGAL),
    "TrueNest-landing-v8.html": (2, BW.FAVICON_HEAD, BM_MAIN),   # ban mot tep (Artifact): khong co tep ico/og di kem
}


MARK_RE = re.compile(r'<svg class="bm".*?</svg>', re.S)
FAV_RE = re.compile(r'<link rel="icon" type="image/svg\+xml" href="data:image/svg\+xml,.*?%3C/svg%3E">', re.S)


def refresh(text):
    """Logo da va truoc do (06/12 lan dau): thay hinh logo + favicon noi tuyen bang ban hien tai, khong dung gi khac."""
    n1 = len(MARK_RE.findall(text))
    text = MARK_RE.sub(lambda m: BW.MARK, text)
    text, n2 = FAV_RE.subn(lambda m: BW.FAVICON_HEAD, text)
    assert n2 == 1, n2
    return text, "thay logo %d + favicon %d" % (n1, n2)


def patch(text, n_brand, head, bm):
    if 'class="bm"' in text:
        text, st = refresh(text)
        if bm == BM_LEGAL and BM_MAIN in text:   # ban va dau (06/12) dung mau sai tren nen cam: sua
            return text.replace(BM_MAIN, BM_LEGAL), st + ", sua mau logo"
        return text, st
    anchors = re.findall(r'<a class="brand"[^>]*>', text)
    assert len(anchors) == n_brand, anchors
    text = re.sub(r'(<a class="brand"[^>]*>)', lambda m: m.group(1) + BW.MARK, text)
    assert text.count(OLD_BRAND_CSS) == 1
    text = text.replace(OLD_BRAND_CSS, NEW_BRAND_CSS + bm)
    assert text.count("</title>") == 1
    text = text.replace("</title>", "</title>" + head, 1)
    assert not re.search(r'#[0-9a-fA-F]{6}\b', BW.MARK + NEW_BRAND_CSS + bm)
    return text, "da va"


if __name__ == "__main__":
    for rel, (n, head, bm) in TARGETS.items():
        p = V8 / rel
        new, st = patch(p.read_text(encoding="utf-8"), n, head, bm)
        p.write_text(new, encoding="utf-8")
        print(rel, st, p.stat().st_size)
    names = set(BW.copy_assets(V8 / "web"))
    print("chep tep thuong hieu vao web/:", sorted(names))
