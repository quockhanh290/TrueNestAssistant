"""Chup + kiem mini app KHACH THUE v3 (code that) 390x844, sang + toi, de dat canh mau ui/mock-v3-renter-2026-11-28.

May chu that + DB tam + dong ho gia cua bo harness tests/acceptance (renterui6 -> s9one -> ... -> cb3), giong
ui/renter-now-2026-11-28/test_shoot.py (anh v2 hien tai). Duong dan /v3/... thay /v2/...
Chay: python -m pytest ui/v3-renter-code-2026-11-28/test_shoot_r3.py -q -p no:cacheprovider -s
Kiem trong trang (moi anh): khoi data-q=main nam tron khung dau tru nut day; <= 2 nut day; khong tran ngang;
anh khong vo; phong Be Vietnam Pro da nap; khong loi JS. Ket qua ghi shoot-log.txt; co loi thi test do.
"""
import json
import os
import pathlib
import sqlite3
import sys
import zlib
from contextlib import closing

ROOT = pathlib.Path(__file__).resolve().parents[2]
ACC = ROOT / "tests" / "acceptance"
for sub in ("renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12", "cb3", "contactlog", "clientbot", "compare", "multi"):
    p = str(ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)
for extra in (str(ROOT), str(ROOT / "tests"), str(ROOT / "webapp")):
    if extra not in sys.path:
        sys.path.insert(0, extra)

from rui6_harness import app, phone, rw, L, RENTER_TG, booked_two, at_ask, page_ok, homes  # noqa: E402,F401
from s9_harness import answer_all  # noqa: E402
from s5s12_harness import end_expired  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "png"
IMGS = sorted(p for p in (ROOT / "ui" / "mock-renter-2026-11-08" / "_base" / "img").glob("*.jpg") if p.stat().st_size > 30_000)
ONLY = set(filter(None, os.environ.get("R3_ONLY", "").split(",")))   # vd R3_ONLY=01,02 chi chup cac so do
LOG, FAILS = [], []
NOBODY_TG = 990001   # khach chua co yeu cau nao -> trang thai rong that cua may chu
CHECK = """()=>{const q=document.querySelector('.view:not([hidden]) [data-q=main]');const b=q?q.getBoundingClientRect():null;
  const bar=document.querySelector('.actionbar[data-chrome]');const bh=bar?bar.getBoundingClientRect().height:0;
  return {qb:b?b.bottom:null,bar:bh,h:innerHeight,btn:bar?bar.querySelectorAll('button').length:0,
    tab:document.querySelectorAll('.tabbar,.fab,nav.tabs').length,sw:document.documentElement.scrollWidth,
    miss:[...document.querySelectorAll('.view:not([hidden]) img')].filter(i=>!i.complete||i.naturalWidth===0).length,
    font:document.fonts.check('600 16px "Be Vietnam Pro"'),r3:!!document.querySelector('.view:not([hidden]) [data-r3]'),
    scheme:document.documentElement.getAttribute('data-scheme')}}"""


def photo_hook(route):
    url = route.request.url
    if "/media/" in url or "/tgphoto/" in url:
        name = url.rsplit("/", 1)[-1].split("?")[0]
        route.fulfill(status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(name.encode()) % len(IMGS)].read_bytes())
        return True
    return False


def make_phone(phone, dark=False, tg=None, api=None):
    """api: (duong dan api chua chuoi nay, 'hang'|'network'|'401') -> trang thai dang tai / loi mang / het phien."""
    def hook(route):
        if photo_hook(route):
            return True
        if api and api[0] in route.request.url and "/texts/" not in route.request.url:
            if api[1] == "hang":
                return True          # khong tra loi -> man dang tai
            if api[1] == "network":
                route.abort()
                return True
            route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "unauthorized"}))
            return True
        return False
    p = phone(hook=hook, **({"tg": tg} if tg else {}))
    if dark:
        p.page.add_init_script("window.Telegram.WebApp.colorScheme = 'dark';")
    p.errs = []
    p.page.on("pageerror", lambda e: p.errs.append(str(e)))
    return p


def shoot(p, num, name, path, selector="[data-r3]"):
    if ONLY and num.split("-")[0] not in ONLY:
        return
    note = ""
    try:
        p.page.goto(p.base + "/v3" + path, wait_until="domcontentloaded", timeout=45000)
        try:
            p.wait(selector, timeout=15000)
        except AssertionError as e:
            note = "selector %s khong hien: %s" % (selector, str(e)[:80])
        p.page.evaluate("document.fonts.ready.then(()=>1)")
        p.page.wait_for_timeout(900)
    except Exception as e:  # noqa: BLE001
        note = "loi mo trang: %s" % str(e)[:120]
    info = p.page.evaluate(CHECK)
    p.page.screenshot(path=str(OUT / ("%s-%s.png" % (num, name))))
    bad = []
    if note:
        bad.append(note)
    if not info["r3"]:
        bad.append("khong phai trang v3 (thieu data-r3)")
    if info["qb"] is None:
        bad.append("khong co data-q=main")
    elif info["qb"] > info["h"] - info["bar"]:
        bad.append("cau hoi chinh day %d > %d" % (info["qb"], info["h"] - info["bar"]))
    if info["btn"] > 2 or info["tab"]:
        bad.append("nut day %d tab %d" % (info["btn"], info["tab"]))
    if info["sw"] > 390:
        bad.append("tran ngang %d" % info["sw"])
    if info["miss"]:
        bad.append("%d anh vo" % info["miss"])
    if not info["font"]:
        bad.append("chua nap phong")
    if p.errs:
        bad.append("js: " + p.errs[0][:100])
    LOG.append("%-28s %-44s q_day=%s nut=%d scheme=%s %s" % (num + "-" + name, path, None if info["qb"] is None else int(info["qb"]),
                                                          info["btn"], info["scheme"], "LOI " + "; ".join(bad) if bad else "ok"))
    if bad:
        FAILS.append((num, name, bad))


def both(phone, num, name, path, selector="[data-r3]", **kw):
    for dark in (False, True):
        shoot(make_phone(phone, dark=dark, **kw), num, name + ("-toi" if dark else "-sang"), path, selector)


def test_shoot_r3(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    s = booked_two(app, rw)
    rid = s.rid
    with closing(sqlite3.connect(rw.path)) as conn:
        for (lid,) in conn.execute("SELECT id FROM tg_listings").fetchall():
            conn.execute("UPDATE tg_listings SET photo_urls=? WHERE id=?", (json.dumps(["/media/l%s-%d.jpg" % (lid, i) for i in range(3)]), lid))
        conn.commit()
    # nhom (a): trang chinh, ngon ngu, rieng tu, ho so
    both(phone, "01", "trang-chinh", "/me", "[data-me-state=ready]")
    both(phone, "02", "ngon-ngu", "/me/language", "[data-language-state=ready]")
    both(phone, "03", "rieng-tu", "/me/privacy", "[data-privacy-state=ready]")
    both(phone, "04", "ho-so", "/me/profile", "[data-profile-state=ready]")
    # bon trang thai cua trang chinh (sang)
    shoot(make_phone(phone, api=("/api/renter/me", "hang")), "01s1", "trang-chinh-dang-tai", "/me", "[data-me-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "01s2", "trang-chinh-rong", "/me", "[data-me-state=empty]")
    shoot(make_phone(phone, api=("/api/renter/me", "network")), "01s3", "trang-chinh-loi-mang", "/me", "[data-me-state=error]")
    shoot(make_phone(phone, api=("/api/renter/me", "401")), "01s4", "trang-chinh-het-phien", "/me", "[data-me-state=expired]")
    shoot(make_phone(phone, api=("/api/renter/profile", "401")), "04s4", "ho-so-het-phien", "/me/profile", "[data-profile-state=expired]")
    (OUT.parent / "shoot-log.txt").write_text("\n".join(LOG) + "\nANH: %d  LOI: %d\n" % (len(LOG), len(FAILS)), encoding="utf-8")
    assert not FAILS, FAILS
