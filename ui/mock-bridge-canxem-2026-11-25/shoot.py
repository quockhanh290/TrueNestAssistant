"""Chup anh mau Can xem (cau Zalo). Chay: python shoot.py (tu bat ky dau). Ra thu muc png/, 390x844 (scale 2)."""
import pathlib, socket, subprocess, sys, time
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "png"
OUT.mkdir(exist_ok=True)
# ten tep, man hinh, scheme (l = sang, d = toi)
SHOTS = [
    ("01-danh-sach", "list", "ld"), ("02-ghep", "merge", "ld"), ("02b-ghep-doi-bai", "sheet", "l"),
    ("03-sau-khi-ghep", "done", "l"), ("04-khong-goi-y", "nosug", "l"),
    ("05-dang-tai", "loading", "l"), ("06-rong", "empty", "l"), ("07-loi-mang", "error", "l"), ("08-het-phien-401", "expired", "l"),
    ("09-tin-bao-zalo-goi-y-co-khong", "chat", "l"), ("09b-tin-bao-zalo-chac-chan", "chat2", "l"), ("09c-tin-bao-zalo-khong-goi-y", "chat3", "l"), ("09d-tin-bao-zalo-goi-y-tra-loi-khong", "chat4", "l"), ("09e-tin-bao-zalo-goi-y-tra-loi-co", "chat5", "l"),
]
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1.5)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, screen, schemes in SHOTS:
            for ch in schemes:
                scheme = "light" if ch == "l" else "dark"
                ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
                pg = ctx.new_page()
                pg.goto(f"http://127.0.0.1:{port}/ui/mock-bridge-canxem-2026-11-25/index.html?screen={screen}&scheme={scheme}", wait_until="networkidle")
                pg.evaluate("document.fonts.ready")
                pg.wait_for_timeout(250)
                suffix = "-sang" if ch == "l" else "-toi"
                f = OUT / f"{name}{suffix}.png"
                pg.screenshot(path=str(f))
                ctx.close()
                print("ok", f.name)
        b.close()
finally:
    srv.terminate()
