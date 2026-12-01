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

ROOT = pathlib.Path(__file__).resolve().parents[3]
ACC = ROOT / "tests" / "acceptance"
for sub in ("renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12", "cb3", "contactlog", "clientbot", "compare", "multi", "kho", "reqedit", "cb2b"):
    p = str(ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)
for extra in (str(ROOT), str(ROOT / "tests"), str(ROOT / "webapp")):
    if extra not in sys.path:
        sys.path.insert(0, extra)

from rui6_harness import app, phone, rw, L, RENTER_TG, booked_two, at_ask, page_ok, homes  # noqa: E402,F401
from s9_harness import answer_all  # noqa: E402
from s5s12_harness import end_expired  # noqa: E402
from kho_harness import kho_ready  # noqa: E402
from cb3_harness import stage  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "r3png"
IMGS = sorted(p for p in (ROOT / "data" / "demo" / "img").glob("*.jpg") if ".400." not in p.name and p.name.startswith(("living", "bedroom", "kitchen", "pool", "exterior")))
ONLY = set(filter(None, os.environ.get("R3_ONLY", "").split(",")))   # vd R3_ONLY=01,02 chi chup cac so do
LOG, FAILS = [], []
NOBODY_TG = 990001   # khach chua co yeu cau nao -> trang thai rong that cua may chu
CHECK = """()=>{const q=document.querySelector('.view:not([hidden]) [data-q=main]');const b=q?q.getBoundingClientRect():null;
  const bar=document.querySelector('.actionbar[data-chrome]');const bh=bar?bar.getBoundingClientRect().height:0;
  return {qb:b?b.bottom:null,bar:bh,h:innerHeight,btn:bar?bar.querySelectorAll('button').length:0,
    tab:document.querySelectorAll('.tabbar,.fab,nav.tabs').length,sw:document.documentElement.scrollWidth,
    miss:[...document.querySelectorAll('.view:not([hidden]) img')].filter(i=>!i.complete||i.naturalWidth===0).length,
    font:document.fonts.check('600 16px "Be Vietnam Pro"'),r3:!!document.querySelector('.view:not([hidden]) [data-r3]'),
    scheme:document.documentElement.getAttribute('data-scheme'),
    cards:[...document.querySelectorAll('.view:not([hidden]) [data-offer-card]')].filter(c=>c.getBoundingClientRect().bottom<=innerHeight-bh).length,
    gap:(()=>{const c=[...document.querySelectorAll('.view:not([hidden]) [data-offer-card]')];return c.length>1?Math.round(c[1].getBoundingClientRect().top-c[0].getBoundingClientRect().bottom):0})(),
    card_h:(()=>{const c=document.querySelector('.view:not([hidden]) [data-offer-card]');return c?Math.round(c.getBoundingClientRect().height):0})()}}"""
# Khoang cach cua MAU 28/11 (truoc khi siet): the 156px = dem 12 + anh 74 + 20 + nut 38 + 12, hang nut lui 98px duoi anh, cach the 10px.
MOCK_SPACING = """.r3 .r3-oc{grid-template-columns:74px 1fr;row-gap:0;padding:12px 14px 12px 12px;margin-top:10px}
.r3 .r3-oc__ph{grid-row:1;height:74px;min-height:74px;align-self:start}
.r3 .r3-oc__acts{grid-column:1 / span 2;padding:20px 0 0 86px}
.r3 .r3-ob{min-height:38px}"""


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
    p.page.route("https://cdn.truenest.test/**", lambda route: route.fulfill(     # anh web cua can kho mau (kho_ready)
        status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(route.request.url.encode()) % len(IMGS)].read_bytes()))
    if dark:
        p.page.add_init_script("window.Telegram.WebApp.colorScheme = 'dark';")
    p.errs = []
    p.page.on("pageerror", lambda e: p.errs.append(str(e)))
    return p


def shoot(p, num, name, path, selector="[data-r3]", after=None):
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
        if after:
            after(p)
            p.page.wait_for_timeout(500)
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
    extra = " the_thay=%d cao_the=%d cach=%d" % (info["cards"], info["card_h"], info["gap"]) if info["card_h"] else ""
    LOG.append("%-28s %-44s q_day=%s nut=%d scheme=%s%s %s" % (num + "-" + name, path, None if info["qb"] is None else int(info["qb"]),
                                                            info["btn"], info["scheme"], extra, "LOI " + "; ".join(bad) if bad else "ok"))
    if bad:
        FAILS.append((num, name, bad))


def both(phone, num, name, path, selector="[data-r3]", after=None, **kw):
    for dark in (False, True):
        shoot(make_phone(phone, dark=dark, **kw), num, name + ("-toi" if dark else "-sang"), path, selector, after)


def to_compare(p):
    p.page.click(".actionbar[data-chrome] .actionbar__btn--secondary")
    p.wait("[data-offers-view=compare]", timeout=8000)


def mock_spacing(p):
    p.page.add_style_tag(content=MOCK_SPACING)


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
    # nhom (b): De xuat (truoc/sau siet khoang trong), So sanh, Chi tiet can + bon trang thai
    off = "/offers/" + rid
    shoot(make_phone(phone), "06t", "de-xuat-truoc-khi-siet-sang", off, "[data-offers-state=ready]", mock_spacing)
    both(phone, "06", "de-xuat", off, "[data-offers-state=ready]")
    both(phone, "06c", "so-sanh", off, "[data-offers-state=ready]", to_compare)
    probe = make_phone(phone)
    probe.page.goto(probe.base + "/v3" + off, wait_until="domcontentloaded", timeout=45000)
    probe.wait("[data-offer-card]", timeout=15000)
    key = probe.page.get_attribute("[data-offer-card]", "data-offer-card")
    both(phone, "07", "chi-tiet-can", off + "/home/" + key, "[data-home-page][data-offers-state=ready]")
    shoot(make_phone(phone, api=("/api/renter/offers/", "hang")), "06s1", "de-xuat-dang-tai", off, "[data-offers-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "06s2", "de-xuat-rong", off, "[data-offers-state]")
    shoot(make_phone(phone, api=("/api/renter/offers/", "network")), "06s3", "de-xuat-loi-mang", off, "[data-offers-state=error]")
    shoot(make_phone(phone, api=("/api/renter/offers/", "401")), "06s4", "de-xuat-het-phien", off, "[data-offers-state=expired]")
    shoot(make_phone(phone, api=("/api/renter/offers/%s/home/" % rid, "401")), "07s4", "chi-tiet-het-phien", off + "/home/" + key, "[data-offers-state=expired]")
    # nhom (d): Lich da dat, Ai co so cua ban + bon trang thai
    bk, ct = "/booked/" + rid, "/contacts/" + rid
    both(phone, "09", "lich-da-dat", bk, "[data-booked-state=ready]")
    both(phone, "10", "ai-co-so", ct, "[data-contacts-state=ready]")
    shoot(make_phone(phone, api=("/api/renter/booked/", "hang")), "09s1", "lich-da-dat-dang-tai", bk, "[data-booked-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "09s2", "lich-da-dat-rong", bk, "[data-booked-state]")
    shoot(make_phone(phone, api=("/api/renter/booked/", "network")), "09s3", "lich-da-dat-loi-mang", bk, "[data-booked-state=error]")
    shoot(make_phone(phone, api=("/api/renter/booked/", "401")), "09s4", "lich-da-dat-het-phien", bk, "[data-booked-state=expired]")
    shoot(make_phone(phone, api=("/api/renter/contacts/", "network")), "10s3", "ai-co-so-loi-mang", ct, "[data-contacts-state=error]")
    shoot(make_phone(phone, api=("/api/renter/contacts/", "401")), "10s4", "ai-co-so-het-phien", ct, "[data-contacts-state=expired]")
    # nhom (c): Nhu cau (sua + da khoa), Kho + bon trang thai
    rq, kh = "/request/" + rid, "/kho/" + rid
    with closing(sqlite3.connect(rw.path)) as conn:       # lich da dat khoa nhu cau (chosen): mo tam cho anh 05a/05b
        before = conn.execute("SELECT status FROM renter_requests WHERE id=?", (rid,)).fetchone()[0]
        conn.execute("UPDATE renter_requests SET status='proposed' WHERE id=?", (rid,))
        conn.commit()
    for lid in [r["id"] for r in rw.q("SELECT id FROM tg_listings WHERE status='submitted'")]:
        try:                                               # can mau len du chuan the kho (12 truong, 5 anh web)
            kho_ready(rw, lid)
        except AssertionError:
            pass
    both(phone, "05a", "nhu-cau-sua", rq, "[data-request-state=form]")
    both(phone, "13", "kho-can-khop", kh, "[data-kho-page] [data-q=main]")
    shoot(make_phone(phone, api=("/api/renter/request/", "hang")), "05s1", "nhu-cau-dang-tai", rq, "[data-request-state=edit_loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "05s2", "nhu-cau-rong", rq, "[data-request-state]")
    shoot(make_phone(phone, api=("/api/renter/request/", "network")), "05s3", "nhu-cau-loi-mang", rq, "[data-request-state=edit_error_network]")
    shoot(make_phone(phone, api=("/api/renter/request/", "401")), "05s4", "nhu-cau-het-phien", rq, "[data-request-state=edit_session_expired]")
    shoot(make_phone(phone, api=("/api/renter/stock/", "hang")), "13s1", "kho-dang-tai", kh, "[data-kho-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "13s2", "kho-rong", kh, "[data-kho-state]")
    shoot(make_phone(phone, api=("/api/renter/stock/", "network")), "13s3", "kho-loi-mang", kh, "[data-kho-state=error]")
    shoot(make_phone(phone, api=("/api/renter/stock/", "401")), "13s4", "kho-het-phien", kh, "[data-kho-state=expired]")
    with closing(sqlite3.connect(rw.path)) as conn:       # het luot sua -> nhu cau khoa (05b)
        conn.execute("UPDATE match_requests SET change_count=99, pending_sync=0")
        conn.commit()
    both(phone, "05b", "nhu-cau-da-khoa", rq, "[data-request-state=edit_limit_reached]")
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET status=? WHERE id=?", (before, rid))
        conn.commit()
    # nhom (e): Hoi sau xem, Can cua ban, Lich su, Can da ung + bon trang thai
    db, hs = "/debrief/" + rid, "/history/" + rid
    at_ask(s, L)                                           # dong ho toi gio hoi sau buoi xem
    both(phone, "11", "hoi-sau-xem", db, "[data-debrief-state=ready] [data-verdict]")
    shoot(make_phone(phone, api=("/api/renter/debrief/", "hang")), "11s1", "hoi-sau-xem-dang-tai", db, "[data-debrief-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "11s2", "hoi-sau-xem-rong", db, "[data-debrief-state]")
    shoot(make_phone(phone, api=("/api/renter/debrief/", "network")), "11s3", "hoi-sau-xem-loi-mang", db, "[data-debrief-state=error]")
    shoot(make_phone(phone, api=("/api/renter/debrief/", "401")), "11s4", "hoi-sau-xem-het-phien", db, "[data-debrief-state=session]")
    dl = "/deal/" + rid + "/" + homes(page_ok(app, rid))[0]["key"]
    both(phone, "15", "can-cua-ban", dl, "[data-deal-state=ready]")
    shoot(make_phone(phone, api=("/api/renter/deal-check/", "hang")), "15s1", "can-cua-ban-dang-tai", dl, "[data-deal-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "15s2", "can-cua-ban-rong", dl, "[data-deal-state]")
    shoot(make_phone(phone, api=("/api/renter/deal-check/", "network")), "15s3", "can-cua-ban-loi-mang", dl, "[data-deal-state=error]")
    shoot(make_phone(phone, api=("/api/renter/deal-check/", "401")), "15s4", "can-cua-ban-het-phien", dl, "[data-deal-state=session]")
    answer_all(app, s, "may_close")                       # da cham ca hai can -> lich su co nhan
    both(phone, "14", "lich-su", hs, "[data-history-state=ready]")
    shoot(make_phone(phone, api=("/api/renter/history/", "hang")), "14s1", "lich-su-dang-tai", hs, "[data-history-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "14s2", "lich-su-rong", hs, "[data-history-state]")
    shoot(make_phone(phone, api=("/api/renter/history/", "network")), "14s3", "lich-su-loi-mang", hs, "[data-history-state=error]")
    shoot(make_phone(phone, api=("/api/renter/history/", "401")), "14s4", "lich-su-het-phien", hs, "[data-history-state=expired]")
    kp = "/kept/" + rid
    end_expired(rw, rid)                                   # yeu cau het han -> hoi giu cac can da ung
    both(phone, "12", "can-da-ung", kp, "[data-kept-state=ready]")
    shoot(make_phone(phone, api=("/api/renter/kept/", "hang")), "12s1", "can-da-ung-dang-tai", kp, "[data-kept-state=loading]")
    shoot(make_phone(phone, tg=NOBODY_TG), "12s2", "can-da-ung-rong", kp, "[data-kept-state]")
    shoot(make_phone(phone, api=("/api/renter/kept/", "network")), "12s3", "can-da-ung-loi-mang", kp, "[data-kept-state=error]")
    shoot(make_phone(phone, api=("/api/renter/kept/", "401")), "12s4", "can-da-ung-het-phien", kp, "[data-kept-state=session]")
    (OUT.parent / "r3-log.txt").write_text("\n".join(LOG) + "\nANH: %d  LOI: %d\n" % (len(LOG), len(FAILS)), encoding="utf-8")
    assert not FAILS, FAILS


def test_shoot_sched(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    s = stage(app, rw, uids=(L,))
    with closing(sqlite3.connect(rw.path)) as conn:
        for (lid,) in conn.execute("SELECT id FROM tg_listings").fetchall():
            conn.execute("UPDATE tg_listings SET photo_urls=? WHERE id=?", (json.dumps(["/media/l%s-%d.jpg" % (lid, i) for i in range(3)]), lid))
        conn.commit()
    both(phone, "94", "chon-gio", "/schedule/" + s.rid, "[data-schedule-page]")
    from db import renter as _rdb
    _rdb.set_renter_language(RENTER_TG, "en", path=rw.path)
    both(phone, "95", "chon-gio-en", "/schedule/" + s.rid, "[data-schedule-page]")


def test_shoot_en(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    s = booked_two(app, rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        for (lid,) in conn.execute("SELECT id FROM tg_listings").fetchall():
            conn.execute("UPDATE tg_listings SET photo_urls=? WHERE id=?", (json.dumps(["/media/l%s-%d.jpg" % (lid, i) for i in range(3)]), lid))
        conn.commit()
    from db import renter as _rdb
    _rdb.set_renter_language(RENTER_TG, "en", path=rw.path)
    both(phone, "91", "trang-chinh-en", "/me", "[data-me-state=ready]")
    both(phone, "92", "de-xuat-en", "/offers/" + s.rid, "[data-offers-state=ready]")
