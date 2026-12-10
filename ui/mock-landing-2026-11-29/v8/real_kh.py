"""Trang gioi thieu NGUOI THUE (Ember) - man + tin THAT (chu du an 02/12: "tach rieng va lam tuong tu nhu trang moi gioi,
day du cac luong cua khach thue").
Chay code that tren bo the gioi thu cua tests/acceptance (cb3 -> s9 -> s5s12 -> rui6: DB tam, dong ho gia, may chu that,
Playwright + Telegram gia), giong v4/shoot_r3_demo.py nhung khung 390x820 (khung dien thoai cua trang gioi thieu), xuat JPEG 540px.
Mau: khach Sơn Trà (cb3 'Sample D'), 4 moi gioi de xuat 5 can; khach chon 2 can cua Linh, gui gio ranh, Linh chot gio.
Tin bot: ham that feat_renter._step_view / _saved_view / keep_ask_content va feat_renter_outbox._content tren dong
renter_message_queue that (renter_notify.plan), moi tin hai ngon ngu vi + en; moi lan rw.tick() cung gui that de doi chieu.
Chay (o goc worktree):
  $env:PYTHONIOENCODING='utf-8'; $env:PYTHONUTF8='1'
  python -m pytest ui/mock-landing-2026-11-29/v8/real_kh.py -q -p no:cacheprovider -s --timeout 900
Ra: v8/shots_kh/*.jpg (sang + '-toi') va v8/shots_kh/real.json."""
import json
import pathlib
import sqlite3
import sys
import zlib
from contextlib import closing

ROOT = pathlib.Path(__file__).resolve().parents[3]
ACC = ROOT / "tests" / "acceptance"
for sub in ("renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12", "cb3", "contactlog", "clientbot",
            "compare", "multi", "kho", "reqedit", "cb2b"):
    p = str(ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)
for extra in (str(ROOT), str(ROOT / "tests"), str(ROOT / "webapp")):
    if extra not in sys.path:
        sys.path.insert(0, extra)

from rui6_harness import app, phone, rw, L, RENTER_TG  # noqa: E402,F401
from types import SimpleNamespace  # noqa: E402
# tep nay nam ngoai tests/ nen tests/conftest.py khong tu nap: lay cac fixture autouse cua bo test (dieu khoan moi gioi
# FEEBLOCK, dong ho Viet Nam, trinh duyet dung chung...) de the gioi thu chay dung nhu trong bo test
from conftest import (_brokers_agreed_to_terms, _no_connection_pool_leak, _photo_fetch_cache_isolation,  # noqa: E402,F401
                      _asyncio_run_beside_shared_phone_browser, _no_real_telegram_getfile_in_renter_ui_suites,
                      _close_shared_phone_browser, _real_init_db_marker, _forced_vietnam_clock,
                      _isolate_named_test_clocks_and_fwdfix_env)
from s9_harness import at_ask  # noqa: E402
from s5s12_harness import end_expired  # noqa: E402
from cb3_harness import (PHONES, SLOTS, post_times, confirm, home_keys, page_of, post_shortlist,  # noqa: E402
                         vn_ts)
import compare_harness as ch  # noqa: E402
from PIL import Image  # noqa: E402

V8 = pathlib.Path(__file__).resolve().parent
OUT = V8 / "shots_kh"
W, H, OW = 390, 820, 540
IMGS = sorted(p for p in (ROOT / "data" / "demo" / "img").glob("*.jpg")
              if ".400." not in p.name and p.name.startswith(("living", "bedroom", "kitchen", "exterior")))

# khung 390x820 + anh 540px nhu cac anh that cua trang moi gioi (real_dash.py): moi Phone cua harness tao context qua
# _shared_browser().new_context -> boc lai de doi kich thuoc; Telegram gia bao viewportStableHeight 820
_orig_browser = ch._shared_browser


class _Sized:
    def __init__(self, b):
        self.b = b

    def new_context(self, **kw):
        kw.update(viewport={"width": W, "height": H}, device_scale_factor=OW / W)
        return self.b.new_context(**kw)

    def __getattr__(self, k):
        return getattr(self.b, k)


ch._shared_browser = lambda: _Sized(_orig_browser())
ch.TG_STUB = ch.TG_STUB.replace("viewportHeight: 844, viewportStableHeight: 844", "viewportHeight: %d, viewportStableHeight: %d" % (H, H))
assert "viewportStableHeight: %d" % H in ch.TG_STUB

# ten khach tren man "Chào ..." lay tu initData (harness ky voi first_name "T"): ky lai dung cach Telegram, ten mau Sarah
def _sign(token, user_id, auth_date=None, tamper=False):
    import hashlib, hmac, time
    from urllib.parse import urlencode
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())), "query_id": "AAH_test",
            "user": json.dumps({"id": user_id, "first_name": "Sarah"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


ch.sign_init_data = _sign
LOG, TEXT, SHOTS = [], {}, {}


def photo_hook(route):
    url = route.request.url
    if "/media/" in url or "/tgphoto/" in url:
        name = url.rsplit("/", 1)[-1].split("?")[0]
        route.fulfill(status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(name.encode()) % len(IMGS)].read_bytes())
        return True
    return False


def make(phone, dark):
    p = phone(hook=photo_hook)
    # LANDAUDIT 10/12: ban do minh hoa (Google Maps JS khong co khoa o day) - route gia, khong dung khoa that
    p.page.route('**/api/renter/near/mapmode*', lambda r: r.fulfill(status=200, content_type='application/json',
                 body=json.dumps({'mode': 'dynamic', 'key': 'demo', 'center': [16.0544, 108.2022]})))
    p.page.route('https://maps.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript',
                 body=(ROOT / 'ui/mock-landhero-2026-12-10/map-stub/stub.js').read_text(encoding='utf-8')))
    p.page.route('https://tile.local/**', lambda r: r.fulfill(status=200, content_type='image/png', body=(ROOT / 'ui/mock-landhero-2026-12-10/map-stub/tile.png').read_bytes()))
    p.page.route("https://cdn.truenest.test/**", lambda route: route.fulfill(
        status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(route.request.url.encode()) % len(IMGS)].read_bytes()))
    if dark:
        p.page.add_init_script("window.Telegram.WebApp.colorScheme = 'dark';")
    p.errs = []
    p.page.on("pageerror", lambda e: p.errs.append(str(e)))
    return p


TAPS = {}


def box(p, sel):
    """Khung that (bounding box) cua nut se cham, ti le theo khung 390x820 - vong cham tren trang gioi thieu."""
    el = p.page.query_selector(sel) if isinstance(sel, str) else sel
    assert el, sel
    b = el.bounding_box()
    return [round(b["x"] / W, 4), round(b["y"] / H, 4), round(b["width"] / W, 4), round(b["height"] / H, 4)]


def shoot(phone, name, path, selector, after=None, langs=("vi", "en"), tap=None, full=False):
    """Chup man that sang + toi, vi + en; after(p) = thao tac trong man truoc khi chup (vd cham tab So sanh);
    tap = bo chon nut khach se cham tiep tren man nay (ghi khung that vao TAPS[name][lang])."""
    from db import renter as _rdb
    for lang in langs:
        _rdb.set_renter_language(RENTER_TG, lang, path=phone.rw.path)
        for dark in (False, True):
            p = make(phone, dark)
            try:
                p.page.goto(p.base + "/v3" + path, wait_until="domcontentloaded", timeout=45000)
            except Exception:
                import faulthandler
                with open(OUT / "stack.txt", "w") as fh:
                    faulthandler.dump_traceback(fh, all_threads=True)
                raise
            p.wait(selector, timeout=15000)
            p.page.evaluate("document.fonts.ready.then(()=>1)")
            p.page.wait_for_timeout(900)
            if after:
                after(p)
                p.page.wait_for_timeout(600)
            if tap and not dark:
                TAPS.setdefault(name, {})[lang] = box(p, tap)
            fn = OUT / ("%s%s%s.jpg" % (name, "" if lang == "vi" else "-" + lang, "-toi" if dark else ""))
            if full:
                # LANDAUDIT 3: man dai lien (nhap thong tin + o tim + ban do), an thanh nut day, keo khung cao bang trang
                p.page.add_style_tag(content='.actionbar,[data-chrome]{display:none!important}')
                sh = p.page.evaluate("Math.max(document.documentElement.scrollHeight, ...Array.from(document.querySelectorAll('*')).map(e => (e.scrollHeight > e.clientHeight + 5 && getComputedStyle(e).overflowY !== 'visible') ? e.scrollHeight + e.getBoundingClientRect().top + window.scrollY : 0))")
                print('FULLH', sh)
                p.page.set_viewport_size({'width': W, 'height': int(sh)})
                p.page.wait_for_timeout(900)
                im = Image.open(__import__("io").BytesIO(p.page.screenshot(type="png"))).convert("RGB")
            else:
                im = Image.open(__import__("io").BytesIO(p.page.screenshot(type="png"))).convert("RGB")
                assert im.size == (OW, round(OW * H / W)) or abs(im.width / im.height - W / H) < .005, im.size
            im.save(fn, "JPEG", quality=80)
            if not dark:
                SHOTS[name + ("" if lang == "vi" else "-" + lang)] = {
                    "path": path, "text": p.page.inner_text(".view:not([hidden])")[:1500],
                    "main": (p.page.inner_text(MAIN) if p.page.query_selector(MAIN) else None)}
            assert not p.errs, (name, p.errs)
            LOG.append("ok %s %s" % (fn.name, path))
    _rdb.set_renter_language(RENTER_TG, "vi", path=phone.rw.path)


def rows_of(markup):
    return [[b.text for b in r] for r in (markup.inline_keyboard if markup else [])]


def keep(key, fn):
    """fn(lang) -> (text, markup) qua ham that; ghi ca vi + en."""
    TEXT[key] = {lang: {"text": t, "rows": rows_of(m)} for lang in ("vi", "en") for t, m in [fn(lang)]}


def notice(rw, rid, kind, key):
    """Dong that trong renter_message_queue (do renter_notify.plan xep) -> feat_renter_outbox._content, vi + en."""
    from renter import feat_renter_outbox as ob
    rw.plan()
    found = rw.notices(rid, kind)
    assert found, (kind, [n["kind"] for n in rw.notices(rid)])
    row = dict(found[-1])
    req = dict(rw.rr(rid))

    def fn(lang):
        out = ob._content(row, dict(req, language=lang))
        assert out and out[0], (kind, lang, out)
        return out[0], out[1]
    keep(key, fn)
    TEXT[key]["kind"] = kind
    TEXT[key]["payload"] = row.get("payload")


def tick(rw, key):
    """Gui that (renter_tick) - ghi lai tin vi da gui de doi chieu voi ban dung tu _content."""
    bot = rw.tick()
    TEXT.setdefault("_sent", {})[key] = [{"text": c["text"], "rows": rows_of(c["kw"].get("reply_markup"))}
                                         for c in rw.told_calls(bot, acks=True)]   # acks: ca tin "da gui gio ranh" (RENTERTIMESACK)


def to_compare(p):
    p.page.click(".actionbar[data-chrome] .actionbar__btn--secondary")
    p.wait("[data-offers-view=compare]", timeout=8000)


MAIN = ".actionbar[data-chrome] .actionbar__btn--main"
BAND = "[data-band=morning]"            # 'Ca buoi' buoi Sang cua ngay xem (09-11h)
SLOT14 = '.s3-slot[data-slot="%d"]' % SLOTS[2]   # 14:00 cung ngay


def pick_band(p):
    p.page.click(BAND)
    p.wait(BAND + "[aria-pressed=true]", timeout=5000)


def pick_times(p):
    """Man chon gio: cham 'Ca buoi' Sang (09, 10, 11) roi gio le 14:00 (thao tac that cua khach)."""
    pick_band(p)
    p.page.click(SLOT14)
    p.wait(SLOT14 + "[aria-pressed=true]", timeout=5000)


def choose_home(p):
    """Chi tiet can: cham nut day 'Chon can nay' -> ve danh sach De xuat, can da danh dau, nut day btn_schedule_n
    ('Dat lich xem 1 can' / 'Book viewings (1)')."""
    p.page.click(MAIN)
    p.wait("[data-offers-state=ready]:not([data-home-page]) [data-offer-card]", timeout=10000)
    p.page.wait_for_function("(s) => { const b = document.querySelector(s); return b && /(^|\\D)1(\\D|$)/.test(b.innerText); }",
                             arg=MAIN, timeout=8000)


def test_real_kh(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    phone.rw = rw
    from renter import feat_renter as fr
    from renter import renter_text as rt
    # 1. /start: chon ngon ngu -> cach noi nhu cau -> o viet nhu cau (_step_view that, khong can Telegram)
    keep("lang", lambda lang: fr._step_view({"language": lang, "token": "t0", "step": "lang"}))
    keep("mode", lambda lang: fr._step_view({"language": lang, "token": "t0", "step": "mode"}))
    keep("ask_text", lambda lang: fr._step_view({"language": lang, "token": "t0", "step": "text"}))

    # mau cb3 'Sample D': khach Sơn Trà, nuoi thu cung; 4 moi gioi de xuat 5 can (Linh 2, Tuan, Mai, Hung)
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    # RENTERMSG2: tin 'da luu nhu cau' gui ngay khi luu, LUC DO chua co de xuat (nut So sanh de xuat chi hien khi da co)
    # -> hoan cac lan rw.offer cua mau toi sau khi dung tin nay; cung cac buoc that, chi doi thu tu.
    held, offer = [], rw.offer
    rw.offer = lambda *a, **k: held.append((a, k))
    rid, mr, ids = rw.scene(lang="vi", tg=RENTER_TG)
    keep("saved", lambda lang: fr._saved_view(rid, lang))
    rw.offer = offer
    for a, k in held:
        rw.offer(*a, **k)
    # anh can: 3 anh web moi can (web_url trong cot photos, cach kho_harness lam) -> moi man (de xuat, hoi sau xem,
    # can da ung) cung mot anh cho cung mot can; trinh duyet nhan anh CC0 data/demo/img qua route cdn.truenest.test
    from media.listing_photos import list_entries
    with closing(sqlite3.connect(rw.path)) as conn:
        for (lid,) in conn.execute("SELECT id FROM tg_listings").fetchall():
            entries = list_entries(rw.db.get_listing(lid))[:3]
            safe = str(lid).replace(":", "-")
            for i in range(3):
                if i >= len(entries):
                    entries.append({"id": "kw%d" % i, "telegram_file_id": None})
                entries[i]["web_url"] = "https://cdn.truenest.test/kho/%s/%d.jpg" % (safe, i)
            conn.execute("UPDATE tg_listings SET photos=? WHERE id=?", (json.dumps(entries), lid))
        conn.commit()
    req = dict(rw.rr(rid))
    pf = req.get("parsed_fields")
    pf = json.loads(pf) if isinstance(pf, str) else pf
    TEXT["_request"] = {"id": rid, "parsed_fields": pf, "now": rw.clock.t}
    # 2. the xac nhan nhu cau (buoc confirm cua _step_view) + tin da luu (_saved_view, can DB)
    keep("confirm", lambda lang: fr._step_view({"language": lang, "token": "t0", "step": "confirm", "parsed_fields": pf}))
    # 3. de xuat ve: 11:00 (sau RENTER_FIRST_NOTICE_MINUTES, nhu cb3 scene_proposals) renter_notify.plan xep
    # notice:proposals voi payload {count, brokers} tu _new_offer_numbers -> feat_renter_outbox._content (HTML)
    rw.at(0, 11)
    notice(rw, rid, "notice:proposals", "proposals")
    pl = json.loads(TEXT["proposals"]["payload"])
    assert pl == {"count": 5, "brokers": 4}, pl          # mau: 5 can cua 4 moi gioi (Linh 2, Tuan, Mai, Hung)
    # gui that (renter_tick) de doi chieu: lam SAU khi trinh duyet dung chung da mo (tick truoc do lam treo may chu thu)
    # man mini app truoc khi dat lich: trang chinh, nhu cau, de xuat, so sanh, chi tiet can
    def _pin(p, scroll=False):
        p.page.wait_for_selector('.r3-near__gm', timeout=15000)
        p.page.evaluate("document.querySelector('.r3-near__gm').scrollIntoView({block:'center'})"); p.page.wait_for_timeout(400)
        el = p.page.query_selector('.r3-near__gm'); b = el.bounding_box()
        p.page.mouse.click(b['x'] + b['width'] * 0.5, b['y'] + b['height'] * 0.5)
        p.page.wait_for_timeout(1500)
        if scroll:
            p.page.evaluate("document.querySelector('.r3-near__gm').scrollIntoView({block:'center'})")
            p.page.wait_for_timeout(500)
    shoot(phone, "kh-request", "/request/" + rid, "[data-request-state=form]", after=lambda p: _pin(p, False), full=True)
    tick(rw, "proposals")
    off = "/offers/" + rid
    shoot(phone, "kh-offers", off, "[data-offers-state=ready]", tap=".actionbar[data-chrome] .actionbar__btn--secondary")
    # can khach mo xem = can dau cua Linh (moi gioi se chot lich o buoc sau)
    key = home_keys(page_of(app, rid), L)[0]
    shoot(phone, "kh-compare", off, "[data-offers-state=ready]", to_compare, tap='[data-home="%s"]' % key)
    shoot(phone, "kh-home", off + "/home/" + key, "[data-home-page][data-offers-state=ready]", tap=MAIN)
    # cham 'Chon can nay' that: ve danh sach De xuat voi can do da chon, nut day 'Chon gio xem (1)'
    shoot(phone, "kh-offers-picked", off + "/home/" + key, "[data-home-page][data-offers-state=ready]", choose_home, tap=MAIN)

    # 4. 'Chon gio xem (1)' = renterShortlist (confirmContact, pages-r3-offers.js) tren dung can do -> man chon gio.
    # Dong ho sang 18:00 hom nay: gio hom nay deu < 4 tieng nen man mo ngay mai (ngay cua SLOTS cb3).
    st, body = post_shortlist(app, rid, [key])
    assert st == 200, (st, body)
    rw.clock.t = vn_ts(0, 18)
    sch = "/schedule/" + rid
    shoot(phone, "kh-schedule0", sch, "[data-schedule-page] " + BAND, tap=BAND)
    shoot(phone, "kh-schedule1", sch, "[data-schedule-page] " + BAND, pick_band, tap=SLOT14)
    shoot(phone, "kh-schedule", sch, "[data-schedule-page] " + BAND, pick_times, tap=MAIN)
    # gio da chon tren man (doc tu DOM) = gio gui len may chu; may chu xep tin hoi gio cho MOI GIOI
    # (renter_schedule.save_schedule -> send_queue 'renter_viewing_ask') va tin bao khach 'notice:times_sent' (RENTERTIMESACK)
    probe = make(phone, False)
    probe.page.goto(probe.base + "/v3" + sch, wait_until="domcontentloaded", timeout=45000)
    probe.wait(BAND, timeout=15000)
    pick_times(probe)
    chosen = sorted(int(x) for x in probe.page.eval_on_selector_all(
        ".s3-slot[aria-pressed=true]", "els => els.map(e => e.dataset.slot)"))
    assert chosen == [SLOTS[0], SLOTS[1], SLOTS[0] + 7200, SLOTS[2]], chosen
    st, body = post_times(app, rid, slots=chosen)
    assert st == 200, (st, body)
    notice(rw, rid, "notice:times_sent", "times_sent")
    tick(rw, "times_sent")
    TEXT["_after_times"] = {"queued_notices": [n["kind"] for n in rw.notices(rid)]}
    shoot(phone, "kh-schedule-sent", sch, "[data-schedule-page]")
    st, body = confirm(app, rid, L, SLOTS[0])
    assert st == 200, (st, body)
    s = SimpleNamespace(rid=rid, rw=rw, slot=SLOTS[0], slots=list(SLOTS))
    TEXT["_booked"] = {"id": rid, "slot": s.slot, "slots": s.slots}
    notice(rw, rid, "notice:booked", "booked")
    tick(rw, "booked")
    shoot(phone, "kh-booked", "/booked/" + rid, "[data-booked-state=ready]")
    shoot(phone, "kh-me", "/me", "[data-me-state=ready]", langs=("vi", "en"))
    # 5. nhac truoc buoi xem: 20:00 toi hom truoc + 30 phut truoc (renter_prep)
    rw.at(0, 20, 0)
    notice(rw, rid, "notice:prep_evening", "prep_evening")
    tick(rw, "prep_evening")
    rw.clock.t = s.slot - 30 * 60
    notice(rw, rid, "notice:prep_soon", "prep_soon")
    tick(rw, "prep_soon")
    # 6. sau buoi xem: hoi cam nhan tung can (S9)
    at_ask(s, L)
    notice(rw, rid, "notice:debrief_ask", "debrief_ask")
    tick(rw, "debrief_ask")
    shoot(phone, "kh-debrief", "/debrief/" + rid, "[data-debrief-state=ready] [data-verdict]")
    # 7. huy lich: chu that cua notice_viewing_cancelled (renter_text) + nut dat gio khac
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    at = fr.vntime.from_ts(s.slot).strftime("%H:%M %d/%m") if hasattr(fr, "vntime") else ""
    keep("cancelled", lambda lang: (rt.get("notice_viewing_cancelled", lang, at=at),
                                    InlineKeyboardMarkup([[InlineKeyboardButton(rt.get("schedule_book_other", lang), callback_data="x")]])))
    # 8. yeu cau het han -> hoi giu danh sach can da ung (S12)
    end_expired(rw, rid)
    keep("keep_ask", lambda lang: fr.keep_ask_content(rid, lang))
    try:
        notice(rw, rid, "notice:expired", "expired")
    except AssertionError as e:
        LOG.append("expired: %s" % str(e)[:200])
    shoot(phone, "kh-kept", "/kept/" + rid, "[data-kept-state=ready]")
    (OUT / "real.json").write_text(json.dumps({"text": TEXT, "shots": SHOTS, "taps": TAPS}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (OUT / "log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
