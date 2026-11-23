"""Chụp 390px và tự kiểm: ảnh nạp, tràn/cắt chữ, khung đầu, tương phản nhãn, hex, SĐT."""
import functools
import http.server
import pathlib
import re
import socketserver
import threading

from playwright.sync_api import sync_playwright

H = pathlib.Path(__file__).resolve().parent
UI = H.parent
REPO = UI.parent
SH = H / "shots"
SH.mkdir(exist_ok=True)
ALLOWED = ("/ui/mock-kho-gia-2026-11-22/", "/ui/mock-kho-lf-2026-11-22/", "/ui/mock-kho-2026-11-18/",
           "/webapp/static/", "/static/")


class Handler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        path = self.path.split("?")[0]
        if ".." in path or not path.startswith(ALLOWED):
            self.send_error(404)
            return None
        if path.startswith("/static/"):
            self.path = "/webapp" + path
        return super().send_head()

    def log_message(self, *a):
        pass


CHECK = r"""() => {
  const bad = [];
  if (document.documentElement.scrollWidth > 390) bad.push('horizontal scroll');
  for (const e of document.querySelectorAll('.row *,.lv *,.hero *,.brk *,.bar *,.priv *')) {
    if (e.closest('svg')) continue;
    const r = e.getBoundingClientRect();
    if (r.width && (r.right > 390.5 || r.left < -0.5)) bad.push('outside ' + e.className);
    if (e.clientWidth && e.scrollWidth > e.clientWidth + 1) bad.push('clipped ' + e.className + ' ' + e.textContent.slice(0, 30));
  }
  for (const i of document.querySelectorAll('img')) if (!i.complete || !i.naturalWidth) bad.push('image ' + i.src);
  const bar = document.querySelector('.bar'), last = document.querySelector('.brk');
  if (bar && last && last.getBoundingClientRect().bottom > bar.getBoundingClientRect().top) bad.push('request text under bar');
  const rgb = s => (s.match(/[\d.]+/g) || []).map(Number);
  const lum = c => c.slice(0, 3).map(v => v / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
    .reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0);
  const base = [...document.querySelectorAll('.flag')].map(e => {
    const cs = getComputedStyle(e), f = rgb(cs.color); let b = rgb(cs.backgroundImage.match(/rgba?\([^)]*\)/)[0]);
    const u = rgb(cs.backgroundColor);
    if (b.length === 4) b = [0, 1, 2].map(i => b[i] * b[3] + u[i] * (1 - b[3]));
    const x = lum(f), y = lum(b);
    return +((Math.max(x, y) + .05) / (Math.min(x, y) + .05)).toFixed(2);
  });
  const under = e => {
    const stack = [];
    for (let n = e; n; n = n.parentElement) {
      const c = rgb(getComputedStyle(n).backgroundColor), a = c.length === 4 ? c[3] : 1;
      if (a === 0) continue;
      stack.push([c, a]);
      if (a === 1) break;
    }
    let out = [255, 255, 255];
    for (const [c, a] of stack.reverse()) out = out.map((v, i) => c[i] * a + v * (1 - a));
    return out;
  };
  const more = {}, sizes = {};
  for (const s of ['.best', '.price.lead', '.hero .p.lead', '.bar .p.lead', '.lv__r--lo .lv__p', '.lv__r:not(.lv__r--lo) .lv__p', '.row .l4']) {
    const e = document.querySelector(s);
    if (!e) continue;
    const x = lum(rgb(getComputedStyle(e).color)), y = lum(under(e));
    more[s] = +((Math.max(x, y) + .05) / (Math.min(x, y) + .05)).toFixed(2);
    sizes[s] = getComputedStyle(e).fontSize;
    if (more[s] < 4.5) bad.push('contrast ' + s);
  }
  return {bad, more, sizes, contrast: base, height: document.documentElement.scrollHeight,
          font: [...document.fonts].some(f => f.family.includes('Space Grotesk') && f.status === 'loaded')};
}"""

srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(REPO)))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}/ui/mock-kho-gia-2026-11-22/"
with sync_playwright() as p:
    br = p.chromium.launch()
    for name in ("list", "gan", "xa", "nham", "ba", "mot"):
        pg = br.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pg.goto(base + name + ".html", wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.screenshot(path=str(SH / f"{name}-first.png"))
        print(name, pg.evaluate(CHECK))
        pg.close()
    for n in (1, 2):
        pg = br.new_page(viewport={"width": 1340, "height": 1100})
        pg.goto(f"{base}sheet-{n}.html", wait_until="networkidle")
        pg.wait_for_timeout(700)
        pg.screenshot(path=str(SH / f"gia-v2-{n}.png"), full_page=True)
        pg.close()
    br.close()
srv.shutdown()
for f in [*H.glob("*.html"), H / "gia.css"]:
    t = f.read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", t), f
    assert not re.search(r"\b0\d{9,10}\b|\+84", t), f
print("hex/phone clean")
