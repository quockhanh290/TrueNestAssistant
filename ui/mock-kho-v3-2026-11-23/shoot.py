"""Chup anh mau /kho v3. Chay: python shoot.py (tu bat ky dau). Phuc vu repo goc bang http.server, chup vao png/."""
import pathlib, socket, subprocess, sys, time
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "png"
OUT.mkdir(exist_ok=True)

# ten, tham so, che do chup, cuon toi (id), cac scheme
SHOTS = [
    ("01-home", "screen=home", "full", None, "ld"),
    ("02-list", "screen=list", "full", None, "ld"),
    ("03-list-loading", "screen=list&state=loading", "view", None, "l"),
    ("04-list-empty", "screen=list&state=empty", "view", None, "l"),
    ("05-list-error", "screen=list&state=error", "view", None, "l"),
    ("06-filter-sheet", "screen=filter", "view", None, "ld"),
    ("07-detail", "screen=detail&id=L2", "view", None, "ld"),
    ("08-detail-price-sheet", "screen=sheet&id=L2", "view", None, "ld"),
    ("09a-detail-specs", "screen=detail&id=L2", "view", "sp", "ld"),
    ("09b-detail-market-map", "screen=detail&id=L2", "view", "mk", "ld"),
    ("10-compare", "screen=compare", "view", None, "ld"),
    ("11a-list-en", "screen=list&lang=en", "full", None, "l"),
    ("11b-detail-en", "screen=detail&id=L2&lang=en", "view", None, "l"),
    ("12-list-ko", "screen=list&lang=ko", "full", None, "l"),
]

s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1.5)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, qs, mode, anchor, schemes in SHOTS:
            for ch in schemes:
                scheme = "light" if ch == "l" else "dark"
                ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
                pg = ctx.new_page()
                url = f"http://127.0.0.1:{port}/ui/mock-kho-v3-2026-11-23/index.html?bare=1&scheme={scheme}&{qs}"
                pg.goto(url, wait_until="networkidle")
                pg.evaluate("document.fonts.ready")
                if anchor:
                    pg.evaluate(f"window.scrollTo(0, document.getElementById('{anchor}').offsetTop - 70)")
                    pg.wait_for_timeout(150)
                pg.wait_for_timeout(250)
                f = OUT / f"{name}-{scheme}.png"
                pg.screenshot(path=str(f), full_page=(mode == "full"))
                ctx.close()
                print("ok", f.name)
        b.close()
finally:
    srv.terminate()
