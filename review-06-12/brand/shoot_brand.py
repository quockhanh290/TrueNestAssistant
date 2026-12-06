"""BRAND 06/12: chup landing ban web (v8/web) sau khi va logo Rc - 390 va 1280, Viet va Anh, them sang/toi va hai trang phap ly.
Chay: python review-06-12/brand/shoot_brand.py   (Playwright headless, may chu tinh tam trong tien trinh, cong ngau nhien)
In ra: trang thai HTTP cua favicon/apple-touch/og ma trang tro toi, va the og trong <head>.
"""
import functools
import http.server
import pathlib
import threading

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
WEB = HERE.parents[1] / "ui" / "mock-landing-2026-11-29" / "v8" / "web"


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB))
    h.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def main():
    srv = serve()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    shots = [("01-vi-390", "/", 390, 844, "vi", "light"), ("02-en-390", "/", 390, 844, "en", "light"),
             ("03-vi-1280", "/", 1280, 800, "vi", "light"), ("04-en-1280", "/", 1280, 800, "en", "light"),
             ("05-vi-390-toi", "/", 390, 844, "vi", "dark"), ("06-dieu-khoan-390", "/TrueNest-dieu-khoan.html", 390, 844, "vi", "light"),
             ("07-hoi-dap-1280", "/TrueNest-hoi-dap.html", 1280, 800, "vi", "light")]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, path, w, h, lang, scheme in shots:
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, device_scale_factor=2 if w < 500 else 1)
            pg = ctx.new_page()
            pg.goto(base + path, wait_until="load")
            pg.evaluate("l => document.documentElement.setAttribute('data-lang', l)", lang)
            if scheme == "dark":
                pg.evaluate("document.documentElement.setAttribute('data-scheme','dark')")
            pg.wait_for_timeout(400)
            pg.screenshot(path=str(HERE / (name + ".png")))
            if name == "01-vi-390":
                links = pg.evaluate("""[...document.querySelectorAll('link[rel~=icon],link[rel=apple-touch-icon],meta[property^="og:"]')]
                    .map(e => e.tagName === 'LINK' ? [e.rel, e.getAttribute('href').slice(0, 40)] : [e.getAttribute('property'), e.content])""")
                for row in links:
                    print("head:", row)
                for f in ("/favicon.ico", "/favicon.svg", "/apple-touch-icon.png", "/og-landing.jpg"):
                    r = pg.request.get(base + f)
                    print("GET", f, r.status, r.headers.get("content-type"), len(r.body()), "byte")
                box = pg.evaluate("(() => { const r = document.querySelector('[data-page]:not([hidden]) .bm, .bm').getBoundingClientRect(); return [r.width, r.height]; })()")
                print("logo thanh dau (px):", box)
            ctx.close()
            print(name)
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
