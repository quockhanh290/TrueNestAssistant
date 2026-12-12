"""Anh nhap trang Tin nhan (KHOWEB buoc 2, 11/12). python -I shoot.py <worktree>. Mau tinh, khong phai code that."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(sys.argv[1]); HERE = Path(__file__).resolve().parent
def serve(route):
    path = route.request.url.split("mock.local", 1)[1].split("?")[0]
    f = (HERE / path[len("/mock/"):]) if path.startswith("/mock/") else ROOT / "webapp" / path.lstrip("/")
    ct = {"css": "text/css", "html": "text/html", "woff2": "font/woff2"}.get(f.suffix[1:], "application/octet-stream")
    route.fulfill(status=200 if f.exists() else 404, body=f.read_bytes() if f.exists() else b"", headers={"content-type": ct})
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg.route("http://mock.local/**", serve)
    for name in ("01-tin-nhan", "02-luong", "03-email"):
        pg.goto(f"http://mock.local/mock/{name}.html"); pg.wait_for_timeout(400)
        pg.screenshot(path=str(HERE / f"{name}.png"))
    b.close()
print("ok")
