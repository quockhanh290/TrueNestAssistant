"""LANDING4 gate: the old landing folder and a new build look and read the same.

  python landing/tools/compare_pages.py OLD_DIR NEW_DIR OUT_DIR [--block-net]

For each page (3) x language (vi, en) x width (390, 1280): full-page screenshot of both, count differing pixels;
compare the computed style + box of every body element (number/condition/Terms spans skipped, they are new); compare
the visible text (innerText). Timers are frozen and every image is loaded before the shot, so a demo that animates
or a lazy image cannot make a false difference. --block-net aborts every request that leaves the two local servers
(old pages call the staging server from price.js/gate.js; blocked, both sides show the printed numbers).
Writes OUT_DIR/report.json and the shots; prints one line per case. Exit 1 when anything differs.
"""
import argparse
import functools
import http.server
import json
import pathlib
import sys
import threading

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

PAGES = ("index.html", "TrueNest-hoi-dap.html", "TrueNest-dieu-khoan.html")

SNAP_JS = r"""() => {
  const skip = el => el.matches('script,style,link,[data-price],[data-n],[data-when]');
  const out = [];
  const walk = el => {
    for (const c of el.children) {
      if (skip(c)) { if (!c.matches('script,style,link')) walk(c); continue; }
      const cs = getComputedStyle(c), r = c.getBoundingClientRect();
      const props = [];
      for (let i = 0; i < cs.length; i++) props.push(cs[i]);
      props.sort();                      // custom properties are listed in stylesheet order: compare as a set
      let s = '';
      for (const p of props) s += p + ':' + cs.getPropertyValue(p) + ';';
      out.push({tag: c.tagName, cls: c.className && c.className.baseVal === undefined ? c.className : '',
                box: [r.x, r.y, r.width, r.height].map(v => Math.round(v * 10) / 10), style: s});
      walk(c);
    }
  };
  walk(document.body);
  return out;
}"""

PREP_JS = r"""async (lang) => {
  document.documentElement.setAttribute('data-lang', lang);
  for (let round = 0; round < 3; round++) {      // page scripts may swap image sources: settle three times
    for (const im of document.images) { im.loading = 'eager'; }
    await Promise.all([...document.images].map(im => im.decode().catch(() => 0)));
  }
  await document.fonts.ready;
  return document.body.innerText;
}"""


def serve(folder):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(folder))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def shoot(browser, url, width, lang, png, block_net, allowed, scheme="light"):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=1, reduced_motion="reduce",
                              color_scheme=scheme)
    page = ctx.new_page()
    if block_net:
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(allowed) else route.abort())
    page.clock.install(time=1765000000000)          # timers frozen: demos stay on their first frame
    page.goto(url, wait_until="load")
    page.wait_for_load_state("networkidle")
    text = page.evaluate(PREP_JS, lang)
    page.clock.run_for(50)
    snap = page.evaluate(SNAP_JS)
    page.screenshot(path=str(png), full_page=True)
    ctx.close()
    return text, snap


def pixel_diff(a, b):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return {"size_old": ia.size, "size_new": ib.size, "pixels": None}
    diff = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v else 0)
    return {"size": ia.size, "pixels": diff.histogram()[255], "bbox": diff.getbbox()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("out")
    ap.add_argument("--block-net", action="store_true")
    ap.add_argument("--widths", default="390,1280")
    ap.add_argument("--schemes", default="light", help="light,dark")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    so, uo = serve(a.old)
    sn, un = serve(a.new)
    report, bad = [], 0
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for name in PAGES:
            for lang, w, sc in [(l, int(x), s) for s in a.schemes.split(",") for l in ("vi", "en") for x in a.widths.split(",")]:
                if True:
                    tag = "%s-%s-%d%s" % (name.replace(".html", ""), lang, w, "" if sc == "light" else "-" + sc)
                    po, pn = out / ("%s-old.png" % tag), out / ("%s-new.png" % tag)
                    to, so_ = shoot(br, uo + name, w, lang, po, a.block_net, uo, sc)
                    tn, sn_ = shoot(br, un + name, w, lang, pn, a.block_net, un, sc)
                    px = pixel_diff(po, pn)
                    style_diff = [i for i, (x, y) in enumerate(zip(so_, sn_)) if x != y]
                    row = {"case": tag, "pixels": px, "elements_old": len(so_), "elements_new": len(sn_),
                           "style_diff": len(style_diff), "first_style_diff": style_diff[:3], "text_same": to == tn}
                    if style_diff:
                        i = style_diff[0]
                        po_ = dict(x.split(":", 1) for x in so_[i]["style"].split(";") if ":" in x)
                        pn_ = dict(x.split(":", 1) for x in sn_[i]["style"].split(";") if ":" in x)
                        row["example"] = {"old": {k: so_[i][k] for k in ("tag", "cls", "box")},
                                          "new": {k: sn_[i][k] for k in ("tag", "cls", "box")},
                                          "props": {k: [po_.get(k), pn_.get(k)] for k in set(po_) | set(pn_)
                                                    if po_.get(k) != pn_.get(k)}}
                    if to != tn:
                        k = next(j for j in range(min(len(to), len(tn))) if to[j] != tn[j]) if to[:len(tn)] != tn[:len(to)] else min(len(to), len(tn))
                        row["text_at"] = [to[max(0, k - 60):k + 60], tn[max(0, k - 60):k + 60]]
                    same = px.get("pixels") == 0 and not style_diff and len(so_) == len(sn_) and to == tn
                    bad += not same
                    if same:
                        pn.unlink()                    # keep one shot per case when nothing differs
                    report.append(row)
                    print("%-34s pixels=%s style_diff=%d elements=%d/%d text_same=%s" % (
                        tag, px.get("pixels"), len(style_diff), len(so_), len(sn_), to == tn))
        br.close()
    so.shutdown()
    sn.shutdown()
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("cases", len(report), "| differ", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
