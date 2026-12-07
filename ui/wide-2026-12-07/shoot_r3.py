"""WIDE 07/12 (phần khách): chụp màn KHÁCH THUÊ v3 (r3) ở nhiều khổ, dựng dữ liệu bằng harness acceptance
như ui/mock-landing-2026-11-29/v4/shoot_r3_demo.py (máy chủ thật + DB tạm + đồng hồ giả, chữ ký bot khách thật).

Chạy từ gốc worktree:
    $env:WIDE_MODE='pair'; python -m pytest ui/wide-2026-12-07/shoot_r3.py -q -p no:cacheprovider -s --timeout=900
    $env:WIDE_MODE='wide'; python -m pytest ui/wide-2026-12-07/shoot_r3.py -q -p no:cacheprovider -s --timeout=900
pair: 390x844, mỗi màn hai ảnh cả trang liền nhau (chặn /static/v3/wide3.css = code trước lượt này, và nạp thật),
      so từng pixel; ghi WIDE_OUT/report-r3.json. wide: 768 / 1024 / 1440, sáng + tối, ảnh khung đầu.
"""
import json
import os
import pathlib
import sqlite3
import sys
import zlib
from contextlib import closing

from PIL import Image, ImageChops

ROOT = pathlib.Path(__file__).resolve().parents[2]
ACC = ROOT / "tests" / "acceptance"
for sub in ("renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12", "cb3", "contactlog", "clientbot",
            "compare", "multi", "kho", "reqedit", "cb2b"):
    p = str(ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)
for extra in (str(ROOT), str(ROOT / "tests"), str(ROOT / "webapp")):
    if extra not in sys.path:
        sys.path.insert(0, extra)

from rui6_harness import app, phone, rw, L, booked_two, at_ask, page_ok, homes  # noqa: E402,F401
from s9_harness import answer_all  # noqa: E402
from s5s12_harness import end_expired  # noqa: E402
from kho_harness import kho_ready  # noqa: E402
from cb3_harness import stage  # noqa: E402

MODE = os.environ.get("WIDE_MODE", "pair")
OUT = pathlib.Path(os.environ.get("WIDE_OUT", str(pathlib.Path(__file__).resolve().parent / ("r3-" + MODE))))
IMGS = sorted(p for p in (ROOT / "data" / "demo" / "img").glob("*.jpg") if ".400." not in p.name
              and p.name.startswith(("living", "bedroom", "kitchen", "pool", "exterior")))
SIZES = {"pair": [(390, 844)], "wide": [(768, 1024), (1024, 768), (1440, 900)]}[MODE]
if os.environ.get("WIDE_SIZES"):            # vd 1440x900,1024x768: chụp nhanh một khổ khi đang chỉnh luật
    SIZES = [tuple(int(v) for v in x.split("x")) for x in os.environ["WIDE_SIZES"].split(",")]
SCHEMES = [s == "toi" for s in os.environ.get("WIDE_SCHEMES", "sang,toi").split(",")]
DUMP = os.environ.get("WIDE_DUMP") == "1"   # ghi khung DOM của màn (để viết luật), không ảnh hưởng ảnh
OUTLINE = r"""() => { const out=[]; const walk=(el,d)=>{ if(d>6) return; for(const c of el.children){
  if(['svg','img','path','script','style','i','b','span','small','strong'].includes(c.tagName.toLowerCase())) continue;
  const r=c.getBoundingClientRect(); out.push('  '.repeat(d)+c.tagName.toLowerCase()+(c.className&&typeof c.className=='string'?'.'+c.className.trim().split(/\s+/).join('.'):'')
  +[...c.attributes].filter(a=>a.name.startsWith('data-')).map(a=>' ['+a.name+']').join('')+' '+Math.round(r.width)+'x'+Math.round(r.height));
  walk(c,d+1);} }; walk(document.body,0); return out.slice(0,160).join('\n'); }"""
REPORT = []
NO_ANIM = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}"


def photo_hook(route):
    url = route.request.url
    if "/media/" in url or "/tgphoto/" in url:
        name = url.rsplit("/", 1)[-1].split("?")[0]
        route.fulfill(status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(name.encode()) % len(IMGS)].read_bytes())
        return True
    return False


def diff(a, b):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return {"size": [ia.size, ib.size]}
    d = ImageChops.difference(ia, ib)
    if not d.getbbox():
        return 0
    m = d.convert("L").point(lambda v: 255 if v else 0)
    return {"pixels": sum(1 for v in m.getdata() if v), "bbox": d.getbbox()}


def one(phone, path, selector, dark, size, block, fn, after=None):
    p = phone(hook=photo_hook)
    p.page.route("https://cdn.truenest.test/**", lambda route: route.fulfill(
        status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(route.request.url.encode()) % len(IMGS)].read_bytes()))
    if block:
        p.page.route("**/static/v3/wide3.css*", lambda r: r.fulfill(status=200, content_type="text/css", body=""))
    elif os.environ.get("WIDE_CSS"):            # chụp phương án mẫu: thay wide3.css bằng tệp CSS mẫu
        css = pathlib.Path(os.environ["WIDE_CSS"]).read_text(encoding="utf-8")
        p.page.route("**/static/v3/wide3.css*", lambda r: r.fulfill(status=200, content_type="text/css", body=css))
    if dark:
        p.page.add_init_script("window.Telegram.WebApp.colorScheme = 'dark';")
    p.page.set_viewport_size({"width": size[0], "height": size[1]})
    errs = []
    p.page.on("pageerror", lambda e: errs.append(str(e)[:160]))
    note = ""
    try:
        p.page.goto(p.base + "/v3" + path, wait_until="domcontentloaded", timeout=45000)
        try:
            p.wait(selector, timeout=15000)
        except AssertionError as e:
            note = "selector %s không hiện: %s" % (selector, str(e)[:60])
        p.page.evaluate("document.fonts.ready.then(()=>1)")
        p.page.wait_for_timeout(900)
        if after:
            after(p)
            p.page.wait_for_timeout(500)
        p.page.add_style_tag(content=NO_ANIM)
        p.page.wait_for_timeout(150)
    except Exception as e:  # noqa: BLE001
        note = "lỗi mở trang: %s" % str(e)[:120]
    p.page.screenshot(path=str(fn), full_page=(MODE == "pair"))
    if DUMP:
        fn.with_suffix(".dom.txt").write_text(p.page.evaluate(OUTLINE), encoding="utf-8")
    return note, errs


def cap(phone, num, name, path, selector="[data-r3]", after=None):
    for dark in SCHEMES:
        tag = "toi" if dark else "sang"
        for size in SIZES:
            base = OUT / ("r%s-%s-%d-%s" % (num, name, size[0], tag))
            row = {"shot": "r%s-%s" % (num, name), "w": size[0], "scheme": tag}
            if MODE == "pair":
                n1, e1 = one(phone, path, selector, dark, size, True, base.with_name(base.name + "-block.png"), after)
                n2, e2 = one(phone, path, selector, dark, size, False, base.with_name(base.name + ".png"), after)
                row["diff"] = diff(base.with_name(base.name + "-block.png"), base.with_name(base.name + ".png"))
                row["note"], row["errors"] = [n for n in (n1, n2) if n], e1 + e2
            else:
                n2, e2 = one(phone, path, selector, dark, size, False, base.with_name(base.name + ".png"), after)
                row["note"], row["errors"] = [n2] if n2 else [], e2
            REPORT.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)


def to_compare(p):
    p.page.click(".actionbar[data-chrome] .actionbar__btn--secondary")
    p.wait("[data-offers-view=compare]", timeout=8000)


def _photos(rw):
    with closing(sqlite3.connect(rw.path)) as conn:
        for (lid,) in conn.execute("SELECT id FROM tg_listings").fetchall():
            conn.execute("UPDATE tg_listings SET photo_urls=? WHERE id=?",
                         (json.dumps(["/media/l%s-%d.jpg" % (lid, i) for i in range(3)]), lid))
        conn.commit()


def _save():
    path = OUT / "report-r3.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    keep = [r for r in old if (r["shot"], r["w"], r["scheme"]) not in {(x["shot"], x["w"], x["scheme"]) for x in REPORT}]
    path.write_text(json.dumps(keep + REPORT, ensure_ascii=False, indent=1), encoding="utf-8")


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_terms_gate(monkeypatch):
    """Harness acceptance dựng môi giới thử chưa đồng ý điều khoản phí (luật 06/12) nên không gửi được căn
    (terms_required). Bộ chụp chỉ cần dữ liệu màn khách: tắt cổng này trong tiến trình chụp, không sửa harness chung."""
    from db import broker_terms
    monkeypatch.setattr(broker_terms, "terms_block", lambda *a, **k: False)
    from core import group_gate                     # cổng nhóm thử nghiệm (05/12) mặc định bật: căn của MG thử bị ẩn
    monkeypatch.setattr(group_gate, "enabled", lambda *a, **k: False)


def test_wide_r3(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    s = booked_two(app, rw)
    rid = s.rid
    _photos(rw)
    cap(phone, "01", "trang-chinh", "/me", "[data-me-state=ready]")
    cap(phone, "02", "ngon-ngu", "/me/language", "[data-language-state=ready]")
    cap(phone, "03", "rieng-tu", "/me/privacy", "[data-privacy-state=ready]")
    cap(phone, "04", "ho-so", "/me/profile", "[data-profile-state=ready]")
    off = "/offers/" + rid
    cap(phone, "06", "de-xuat", off, "[data-offers-state=ready]")
    cap(phone, "06c", "so-sanh", off, "[data-offers-state=ready]", to_compare)
    probe = phone(hook=photo_hook)
    probe.page.goto(probe.base + "/v3" + off, wait_until="domcontentloaded", timeout=45000)
    probe.wait("[data-offer-card]", timeout=15000)
    key = probe.page.get_attribute("[data-offer-card]", "data-offer-card")
    cap(phone, "07", "chi-tiet-can", off + "/home/" + key, "[data-home-page][data-offers-state=ready]")
    cap(phone, "09", "lich-da-dat", "/booked/" + rid, "[data-booked-state=ready]")
    cap(phone, "10", "ai-co-so", "/contacts/" + rid, "[data-contacts-state=ready]")
    with closing(sqlite3.connect(rw.path)) as conn:
        before = conn.execute("SELECT status FROM renter_requests WHERE id=?", (rid,)).fetchone()[0]
        conn.execute("UPDATE renter_requests SET status='proposed' WHERE id=?", (rid,))
        conn.commit()
    for lid in [r["id"] for r in rw.q("SELECT id FROM tg_listings WHERE status='submitted'")]:
        try:
            kho_ready(rw, lid)
        except AssertionError:
            pass
    cap(phone, "05", "nhu-cau-sua", "/request/" + rid, "[data-request-state=form]")
    cap(phone, "13", "kho-can-khop", "/kho/" + rid, "[data-kho-page] [data-q=main]")
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET status=? WHERE id=?", (before, rid))
        conn.commit()
    at_ask(s, L)
    cap(phone, "11", "hoi-sau-xem", "/debrief/" + rid, "[data-debrief-state=ready] [data-verdict]")
    cap(phone, "15", "can-cua-ban", "/deal/" + rid + "/" + homes(page_ok(app, rid))[0]["key"], "[data-deal-state=ready]")
    answer_all(app, s, "may_close")
    cap(phone, "14", "lich-su", "/history/" + rid, "[data-history-state=ready]")
    end_expired(rw, rid)
    cap(phone, "12", "can-da-ung", "/kept/" + rid, "[data-kept-state=ready]")
    _save()


def test_wide_sched(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    s = stage(app, rw, uids=(L,))
    _photos(rw)
    cap(phone, "94", "chon-gio", "/schedule/" + s.rid, "[data-schedule-page]")
    _save()


def _grab(phone, path, wait, sels):
    p = phone(hook=photo_hook)
    p.page.set_viewport_size({"width": 420, "height": 900})
    p.page.goto(p.base + "/v3" + path, wait_until="domcontentloaded", timeout=45000)
    p.wait(wait, timeout=15000)
    p.page.wait_for_timeout(900)
    return {s: p.page.evaluate("s => { const e = document.querySelector(s); return e ? e.outerHTML : '<!--thiếu ' + s + '-->'; }", s)
            for s in sels}


def test_mock_r3(app, rw, phone):
    """Mẫu màn lớn phía khách (WIDE_MOCK=1): khối thật vẽ ở 420 rồi ghép vào khung mock-that/k*.html + shell-khach.css."""
    import re
    if os.environ.get("WIDE_MOCK") != "1":
        pytest.skip("chỉ chạy khi WIDE_MOCK=1")
    OUT.mkdir(parents=True, exist_ok=True)
    mdir = pathlib.Path(__file__).resolve().parent / "mock-that"
    s = booked_two(app, rw)
    rid = s.rid
    _photos(rw)
    off = "/offers/" + rid
    g = {}
    g.update({"me:" + k: v for k, v in _grab(phone, "/me", "[data-me-state=ready]", ["[data-today]", ".r3-req", "[data-me-nav]"]).items()})
    g.update({"off:" + k: v for k, v in _grab(phone, off, "[data-offers-state=ready]", ["main.r3"]).items()})
    probe = phone(hook=photo_hook)
    probe.page.goto(probe.base + "/v3" + off, wait_until="domcontentloaded", timeout=45000)
    probe.wait("[data-offer-card]", timeout=15000)
    key = probe.page.get_attribute("[data-offer-card]", "data-offer-card")
    g.update({"home:" + k: v for k, v in _grab(phone, off + "/home/" + key, "[data-home-page][data-offers-state=ready]",
                                               ["main.r3", ".actionbar"]).items()})
    g.update({"booked:" + k: v for k, v in _grab(phone, "/booked/" + rid, "[data-booked-state=ready]", ["main.r3", ".actionbar"]).items()})
    css = (mdir / "shell.css").read_text(encoding="utf-8") + chr(10) + (mdir / "shell-khach.css").read_text(encoding="utf-8")
    for tpl in sorted(mdir.glob("k*.html")):
        html = re.sub(r"\{\{([^}]+)\}\}", lambda m: g.get(m.group(1), "<!--thiếu %s-->" % m.group(1)), tpl.read_text(encoding="utf-8"))
        for dark in SCHEMES:
            for size in SIZES:
                p = phone(hook=photo_hook)
                if dark:
                    p.page.add_init_script("window.Telegram.WebApp.colorScheme = 'dark';")
                p.page.set_viewport_size({"width": size[0], "height": size[1]})
                p.page.goto(p.base + "/v3/me", wait_until="domcontentloaded", timeout=45000)
                p.wait("[data-me-state=ready]", timeout=15000)
                p.page.evaluate("([b, c]) => { document.body.innerHTML = b; const s = document.createElement('style'); s.textContent = c; document.head.appendChild(s); }", [html, css])
                p.page.add_style_tag(content=NO_ANIM)
                p.page.wait_for_timeout(1200)
                p.page.screenshot(path=str(OUT / ("%s-%d-%s.png" % (tpl.stem, size[0], "toi" if dark else "sang"))))
                print(json.dumps({"mock": tpl.stem, "w": size[0], "dark": dark}), flush=True)
