"""RENTERUI1 picture gate (closing round only; NOT a pytest file). Opus round 0, 08/11/2026. R21: do not edit.

Ideas from UI/mock-renter-2026-11-08/tools/check.py, applied to the REAL page from render_share_page,
served by the real webapp/server.py so /static/v2/tokens.css + renter.css load as in production.

Run (from the worktree root):  python tests/acceptance/renterui1/shots_check.py [--out DIR]
Safety: the script points BOT_DB_PATH at a fresh temp file BEFORE importing any app module and refuses to
run otherwise (importing the app against the real broker_bot.db is forbidden).
Exit 1 on any FAIL. Pictures: <out>/<screen>-<theme>.png at 390x844.

Checks per screen (s1 list, s2 detail, s2 detail no-phone, s3 booking open, s4 report open, s5 states) x
(light, dark):
  C1 [data-q=main] bottom <= innerHeight - visible [data-actionbar] height, no scroll (s1, s2).
  C2 at most one visible [data-actionbar], at most 2 a/button inside; no tab bar / FAB.
  C3 body background = computed var(--c-bg); light and dark backgrounds differ (prefers-color-scheme).
  C4 [data-action=book] background = computed var(--c-primary) (Q10 palette button, not teal).
  C5 no request leaves 127.0.0.1 except maps.googleapis.com (Q1); no console errors.
  C6 Space Grotesk is the computed font of the price in [data-q=main]; Be Vietnam Pro on body.
Then LOOK at the pictures next to UI/mock-renter-2026-11-08/shots (direction B) - a human/Sonnet step.
"""
import argparse
import os
import pathlib
import sys
import tempfile
import threading

_tmp = tempfile.mkdtemp(prefix="rui_shots_")
os.environ["BOT_DB_PATH"] = os.path.join(_tmp, "shots.db")
ROOT = pathlib.Path(__file__).resolve().parents[3]
for p in (ROOT, ROOT / "webapp"):
    sys.path.insert(0, str(p))

from core import config  # noqa: E402
assert os.path.abspath(config.DB_PATH).startswith(os.path.abspath(_tmp)), "refusing: DB is not the temp file"
import db  # noqa: E402

BROKER = 7101
FAILS = []


def fail(screen, check, msg):
    FAILS.append(f"FAIL {screen} {check}: {msg}")


def seed():
    db.init_db()
    db.get_or_create_broker(BROKER, "shots", "Shots")
    db.update_broker(BROKER, display_name="Trần Minh Khoa", phone="0905123456", zalo="0905123456")

    def lst(name, price, status="submitted"):
        lid = db.create_listing(BROKER, status=status, raw_text=name, missing_fields=[], parsed={
            "district": "Sơn Trà", "building_name": name, "bedrooms": 2.0, "bathrooms": 2.0, "area_m2": 70.0,
            "price_vnd": price, "property_type": "apartment", "floor_number": 9, "furnishing": "full",
            "amenities": ["Hồ bơi", "Thang máy"], "description": "Căn hộ sáng, gần biển. " * 8})
        db.update_listing(lid, photo_urls=[f"/media/{lid}-{i}.jpg" for i in range(4)])
        return lid
    a, b, c = lst("Azura", 9e6), lst("Monarchy", 12.5e6), lst("Hilton", 15e6, "rented")
    tokens = {"list": db.create_share_page(BROKER, [a, b, c]), "detail": db.create_share_page(BROKER, [b])}
    gone = db.create_share_page(BROKER, [a])
    from db import share as share_db
    share_db.cancel_share_page(gone, BROKER)
    tokens["expired"] = gone
    return tokens


JS_MAIN = """()=>{const e=document.querySelector('[data-q=main]');const bars=[...document.querySelectorAll('[data-actionbar]')]
 .filter(b=>b.getClientRects().length>0);
 const bh=bars.length?bars[0].getBoundingClientRect().height:0;const r=e?e.getBoundingClientRect():null;
 return {has:!!e,bottom:r&&r.bottom,bar:bh,bars:bars.length,btn:bars.length?bars[0].querySelectorAll('a,button').length:0,
 h:innerHeight,tab:document.querySelectorAll('[role=tablist],[data-fab],.tabbar,.fab').length}}"""
JS_COLORS = """()=>{const probe=(v)=>{const d=document.createElement('i');d.style.color=`var(${v})`;document.body.appendChild(d);
 const c=getComputedStyle(d).color;d.remove();return c};const bg=getComputedStyle(document.body).backgroundColor;
 const book=document.querySelector('[data-action=book]');
 return {bg,cbg:(()=>{const d=document.createElement('i');d.style.backgroundColor='var(--c-bg)';document.body.appendChild(d);
 const c=getComputedStyle(d).backgroundColor;d.remove();return c})(),accent:probe('--c-primary'),
 book:book?getComputedStyle(book).backgroundColor:null,
 body_font:getComputedStyle(document.body).fontFamily,
 price_font:(()=>{const m=document.querySelector('[data-q=main]');if(!m)return '';const n=[...m.querySelectorAll('*')].find(x=>/\\d/.test(x.textContent)&&!x.children.length);return n?getComputedStyle(n).fontFamily:''})()}}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "tests" / "acceptance" / "renterui1" / "shots"))
    out = pathlib.Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    tokens = seed()
    import server
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    from playwright.sync_api import sync_playwright
    screens = [("s1", f"/s/{tokens['list']}", None), ("s2", f"/s/{tokens['detail']}", None),
               ("s3", f"/s/{tokens['detail']}", "[data-action=book]"),
               ("s4", f"/s/{tokens['detail']}", "[data-form=report] ~ *, [data-report-open]"),
               ("s5", f"/s/{tokens['expired']}", None)]
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        bgs = {}
        for theme in ("light", "dark"):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, color_scheme=theme)
            for sid, path, click in screens:
                page = ctx.new_page()
                errors, outside, docs = [], [], []
                page.on("console", lambda m: m.type == "error" and "/media/" not in (m.location or {}).get("url", "")
                        and errors.append(m.text))
                page.on("response", lambda r: r.request.resource_type == "document" and docs.append(r.status))
                page.on("request", lambda r: (not r.url.startswith(base) and "maps.googleapis.com" not in r.url
                                              and not r.url.startswith("data:")) and outside.append(r.url))
                page.goto(base + path)
                page.wait_for_load_state("networkidle")
                if click:
                    el = page.query_selector(click)
                    if el:
                        el.click()
                        page.wait_for_timeout(200)
                    else:
                        fail(sid, "open", f"nothing to tap: {click}")
                m = page.evaluate(JS_MAIN)
                if sid in ("s1", "s2"):
                    if not m["has"]:
                        fail(sid, "C1", "no [data-q=main]")
                    elif m["bottom"] > m["h"] - m["bar"]:
                        fail(sid, "C1", f"main question bottom {m['bottom']:.0f} > {m['h']} - bar {m['bar']:.0f}")
                if m["bars"] > 1 or m["btn"] > 2 or m["tab"]:
                    fail(sid, "C2", m)
                c = page.evaluate(JS_COLORS)
                if c["bg"] != c["cbg"]:
                    fail(sid, "C3", f"body bg {c['bg']} != --c-bg {c['cbg']}")
                bgs.setdefault(sid, set()).add(c["bg"])
                if sid == "s2" and c["book"] != c["accent"]:
                    fail(sid, "C4", f"book button {c['book']} != --c-primary {c['accent']}")
                if outside:
                    fail(sid, "C5", outside[:3])
                if sid != "s5" and any(code >= 400 for code in docs):
                    fail(sid, "C5", f"main document status {docs}")
                if errors and sid != "s5":
                    fail(sid, "C5", errors[:3])
                if "Be Vietnam Pro" not in c["body_font"]:
                    fail(sid, "C6", c["body_font"])
                if sid in ("s1", "s2") and "Space Grotesk" not in c["price_font"]:
                    fail(sid, "C6", f"price font {c['price_font']}")
                page.screenshot(path=str(out / f"{sid}-{theme}.png"))
                page.close()
            ctx.close()
        for sid, values in bgs.items():
            if len(values) != 2:
                fail(sid, "C3", "light and dark backgrounds are the same")
        br.close()
    srv.shutdown()
    print("\n".join(FAILS) or "ALL PASS")
    print(f"shots: {out}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
