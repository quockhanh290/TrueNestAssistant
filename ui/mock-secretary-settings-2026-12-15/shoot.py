"""Chụp MẪU 390x844 Cài đặt › Thư ký (SECUI 15/12). Trình duyệt headless riêng của playwright, không đụng trình duyệt người dùng.
Chạy: python ui/mock-secretary-settings-2026-12-15/shoot.py   ->  png/01..08"""
import mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
STATIC = HERE.parents[1] / "webapp" / "static"
SHOTS = [("01-da-kich-hoat-sang", "active", "light"), ("01b-tu-gui-bat", "autosend", "light"), ("02-da-kich-hoat-toi", "active", "dark"),
         ("03-chua-kich-hoat", "inactive", "light"), ("04-goi-mien-phi-khoa", "free", "light"),
         ("05-chon-phut-cho", "sheet-wait", "light"), ("05b-chon-khung-gio", "sheet-hours", "light"),
         ("06-dang-tai", "loading", "light"), ("07-loi-mang", "error", "light"), ("08-soan-cau-chao", "sheet-greet", "light")]


def handle(route):
    p = route.request.url.split("://", 1)[1].split("/", 1)[1].split("?")[0]
    f = HERE / "mock.html" if p == "mock.html" else HERE / p.replace("mock/", "", 1) if p.startswith("mock/") else STATIC / p.replace("static/", "", 1)
    if not f.is_file():
        route.fulfill(status=404, body="")
        return
    route.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(str(f))[0] or "text/plain")


def main():
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, s, scheme in SHOTS:
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.route("http://mock.test/**", handle)
            page.goto("http://mock.test/mock.html?s=%s&scheme=%s" % (s, scheme))
            page.wait_for_timeout(500)
            page.screenshot(path=str(out / (name + ".png")), full_page=False)
            h = page.evaluate("document.documentElement.scrollHeight")
            print(name, "scrollH", h, errs)
            ctx.close()
        b.close()


if __name__ == "__main__":
    main()
