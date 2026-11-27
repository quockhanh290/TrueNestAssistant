"""V3CUT Bước 1: máy quét route v3 môi giới + admin ở 390x844 (máy làm việc, không phải cổng đạt/trượt).
Mỗi route một test: ghi results/<NN>.json + ảnh. Gom bằng aggregate.py sau khi chạy:
  python -m pytest .coord/v3-cutover-step01/sweep/test_sweep.py -n 4 -q -p no:cacheprovider
  python .coord/v3-cutover-step01/sweep/aggregate.py
Dữ liệu bịa trong SQLite tạm (thế giới của tests/acceptance/v3rest), không DB thật.
"""
import importlib.util
import json
import re
import time
import urllib.parse
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "results"
SHOTS = ROOT / "ui" / "v3-cutover-sweep-2026-11-27"

_SPEC = importlib.util.spec_from_file_location("v3rest_world", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world
BROKER = R.BROKER

# (mẫu route, nhóm, đường dẫn cụ thể; {c1} {l1}... lấy từ world.ids, {deal} {viewing} {share} {tpl} lấy từ ext)
ROUTES = [
    ("/", "mg", "/"),
    ("/welcome", "mg", "/welcome"),
    ("/dashboard", "mg", "/dashboard"),
    ("/settings", "mg", "/settings"),
    ("/settings/post", "mg", "/settings/post"),
    ("/profile", "mg", "/profile"),
    ("/profile/edit", "mg", "/profile/edit"),
    ("/profile/notifications", "mg", "/profile/notifications"),
    ("/profile/upgrade", "mg", "/profile/upgrade"),
    ("/help", "mg", "/help"),
    ("/listings", "mg", "/listings"),
    ("/listings/new", "mg", "/listings/new"),
    ("/listings/:id", "mg", "/listings/{l1}"),
    ("/listings/:id/edit", "mg", "/listings/{l1}/edit"),
    ("/listings/:id/post", "mg", "/listings/{l1}/post"),
    ("/listings/:id/clients", "mg", "/listings/{l1}/clients"),
    ("/canxem", "mg", "/canxem"),
    ("/canxem/:kind/:id", "mg", "/canxem/draft/{draft}"),
    ("/dupupdate/:id", "mg", "/dupupdate/{duptok}"),
    ("/dupupdate/:id/:old", "mg", "/dupupdate/{duptok}/{l1}"),
    ("/send/clients", "mg", "/send/clients?ids={l1},{l2}"),
    ("/send/review", "mg", "/send/review?ids={l3},{l4}&client={c2}"),
    ("/clients", "mg", "/clients"),
    ("/clients/new", "mg", "/clients/new"),
    ("/clients/:id", "mg", "/clients/{c1}"),
    ("/clients/:id/edit", "mg", "/clients/{c1}/edit"),
    ("/clients/:id/matches", "mg", "/clients/{c1}/matches"),
    ("/viewings", "mg", "/viewings"),
    ("/viewings/new", "mg", "/viewings/new"),
    ("/viewings/:id", "mg", "/viewings/{viewing}"),
    ("/deals", "mg", "/deals"),
    ("/deals/new", "mg", "/deals/new"),
    ("/deals/:id", "mg", "/deals/{deal}"),
    ("/tools/marketing", "mg", "/tools/marketing"),
    ("/tools/templates", "mg", "/tools/templates"),
    ("/tools/templates/new", "mg", "/tools/templates/new"),
    ("/tools/templates/:key", "mg", "/tools/templates/{tpl}"),
    ("/tools/templates/:id/edit", "mg", "/tools/templates/{tpl}/edit"),
    ("/shares", "mg", "/shares"),
    ("/shares/:token", "mg", "/shares/{share}"),
    ("/xbroker", "mg", "/xbroker"),
    ("/xbroker/:id", "mg", "/xbroker/{xb_other}"),
    ("/xbroker/board/:id", "mg", "/xbroker/board/{xb_own}"),
    ("/pick/:id", "mg", "/pick/{pick}"),
    ("/tools", "mg-v2", "/tools"),   # cửa phụ còn ở v2 (kế hoạch mục 1), không nằm trong 44
    ("/admin", "admin", "/admin"),
    ("/admin/:group", "admin", "/admin/broker"),
    ("/admin/log", "admin", "/admin/log"),
    ("/admin/reviews", "admin", "/admin/reviews"),
    ("/admin/reviews/:broker", "admin", "/admin/reviews/" + str(BROKER)),
    ("/admin/khoreview", "admin", "/admin/khoreview"),
    ("/admin/khoreview/labeled", "admin", "/admin/khoreview/labeled"),
    ("/admin/khoreview/:a/:b", "admin", "/admin/khoreview/{kA}/{kB}"),
    ("/admin/khoreview/:a/:b/merge", "admin", "/admin/khoreview/{kA}/{kB}/merge"),
    ("/admin/khoreview/:a/:b/preview", "admin", "/admin/khoreview/{kA}/{kB}/preview"),
    ("/admin/khostock", "admin", "/admin/khostock"),
    ("/admin/khoage", "admin", "/admin/khoage"),
    ("/admin/khometrics", "admin", "/admin/khometrics"),
    ("/admin/zalo", "admin", "/admin/zalo"),
]
# bốn trạng thái: V3REST 7 route + Cần xem (bridge) + dán bài (/listings/new) + /admin/zalo
STATE_PATTERNS = ["/canxem", "/canxem/:kind/:id", "/send/clients", "/clients", "/clients/:id", "/clients/:id/matches",
                  "/listings/:id/clients", "/listings/new", "/admin/zalo"]
STATES = ["loading", "empty", "error", "401"]
CORE_V2 = ["platform", "api2", "router", "ui2", "forms", "status-banner", "renter-fallback"]


def slug(pattern):
    s = re.sub(r"[^a-z0-9]+", "-", pattern.lower()).strip("-")
    return s or "hub"


def num(i):
    return "%02d" % (i + 1)


FAKE_TG = R.FAKE_TG.replace("BackButton:b(),", "BackButton:BB,").replace(
    "(function(){var n=function(){};",
    "(function(){var n=function(){};var BB={visible:false,cbs:[],log:[],"
    "show:function(){BB.visible=true;BB.log.push('show')},hide:function(){BB.visible=false;BB.log.push('hide')},"
    "onClick:function(f){BB.cbs.push(f)},offClick:function(f){BB.cbs=BB.cbs.filter(function(x){return x!==f})},"
    "setParams:n,isVisible:false};window.__BB=BB;",
)

INIT_ROUTES = """(function(){
  window.__routes = []; var real;
  Object.defineProperty(window, 'TrueNestApp', { configurable: true, get: function(){ return real; }, set: function(v){
    real = v;
    if (v && typeof v.route === 'function' && !v.__wrapped) {
      var orig = v.route; v.__wrapped = true;
      v.route = function(p, t, f){ var s = document.currentScript && document.currentScript.src || '';
        window.__routes.push({p: p, src: s}); return orig.apply(this, arguments); };
    }
  }});
  window.__errs = [];
  window.addEventListener('error', function(e){ window.__errs.push('jserr: ' + e.message); });
})();"""


@pytest.fixture(scope="module")
def ext(world):
    import db
    from contextlib import closing  # noqa: F401
    from core import config
    config.ADMIN_TELEGRAM_ID = BROKER
    import server
    server.BOT_TOKEN = "123456:SWEEP-TEST-TOKEN"
    ids = {}
    c1, l1, l2 = world.ids["c1"], world.ids["l1"], world.ids["l2"]
    for name, fn in (
        ("deal", lambda: db.create_deal(BROKER, client_id=c1, client_name="Nguyễn Thị Lan", listing_id=l1, commission_vnd=3_000_000,
                                         notes="bịa")),
        ("viewing", lambda: db.create_viewing(BROKER, client_id=c1, listing_ids=[l1], scheduled_at=int(time.time()) + 86400)),
        ("share", lambda: db.create_share_page(BROKER, [l1, l2], title="Gợi ý bịa", client_id=c1)),
        ("tpl", lambda: db.create_template(BROKER, "Mẫu bịa", "Chào {name}, căn này giá {price}")),
    ):
        try:
            v = fn()
            ids[name] = v[0] if isinstance(v, (tuple, list)) else v
        except Exception as e:  # dữ liệu phụ lỗi thì dùng id giả, ghi chú
            ids[name] = "fake-" + name
            ids["_err_" + name] = repr(e)[:160]
    seeds_extra(db, world, ids)
    OUT.mkdir(parents=True, exist_ok=True)
    errs_seed = {k: v for k, v in ids.items() if k.startswith("_err_")}
    (OUT / ("seed-errors-%s.json" % world.base.rsplit(":", 1)[-1])).write_text(json.dumps(errs_seed, ensure_ascii=False, indent=1), encoding="utf-8")
    ids = {k: (urllib.parse.quote(str(v), safe="") if not k.startswith("_") else v) for k, v in ids.items()}
    return ids


def seeds_extra(db, world, ids):
    """Dữ liệu thật cho các route trước đó dùng id bịa. Mỗi mục lỗi thì ghi _err_<tên> và rơi về id giả."""
    import hashlib  # noqa: F401
    B2 = BROKER + 1
    l1, c1 = world.ids["l1"], world.ids["c1"]

    def attempt(name, fn):
        try:
            ids[name] = fn()
        except Exception as e:  # noqa: BLE001
            ids["_err_" + name] = repr(e)[:200]
            ids.setdefault(name, "fake-" + name)

    db.get_or_create_broker(B2, "sweepb2", "MG Hai")
    db.update_broker(B2, name="Môi giới Hai", phone="0902222333", zalo="0902222333", status="active")
    base = {"price_vnd": 10_500_000, "bedrooms": 2, "bathrooms": 2, "district": "Sơn Trà", "street": "Hồ Xuân Hương",
            "property_type": "apartment", "area_m2": 72, "primary_phone": "0905000111"}

    def mk(broker, raw, status="submitted", **over):
        lid, _ = db.create_listing(broker, raw_text=raw, status=status, photo_file_ids=["fake-%s-%d" % (raw[:3], i) for i in range(3)],
                                   parsed=dict(base, **over), lenient=True)
        return lid
    attempt("draft", lambda: mk(BROKER, "Nháp 2PN Hồ Xuân Hương 10.5tr", status="draft"))
    attempt("draft2", lambda: mk(BROKER, "Nháp hai 2PN Hồ Xuân Hương 10.5tr", status="draft"))
    attempt("duptok", lambda: db.create_duplicate_hold(BROKER, ids["draft2"], "listing", [l1])["token"])
    attempt("kA", lambda: mk(BROKER, "Kho A 2PN Hồ Xuân Hương 10.5tr"))
    attempt("kB", lambda: mk(B2, "Kho B 2PN Hồ Xuân Hương 10.6tr", price_vnd=10_600_000))

    def point_kho():
        import kho_public
        from core import config
        kho_public.DB_PATH = config.DB_PATH
    attempt("_kho", point_kho)

    def xb(owner, client):
        r = db.xbroker.post_xbroker_request(owner, client, "web")
        if not r.get("ok"):
            raise RuntimeError("xbroker: %s" % r.get("reason"))
        return r["request_id"]
    attempt("xb_own", lambda: xb(BROKER, c1))
    attempt("xb_other", lambda: (lambda cid: xb(B2, cid))(
        db.create_client(B2, name="Khách MG Hai", phone="0906000111", requirements={"max_price": 12_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                         urgency="urgent", status="new", requirements_raw="")))
    def pick():
        from contextlib import closing
        from db import renter
        from db.core import connect
        now = time.time()
        rid = renter.create_request(771401, "Khách Thuê Bịa", {}, "", now=now - 60, expires_at=now + 30 * 86400)
        with closing(connect()) as conn:
            conn.execute("UPDATE renter_requests SET status='chosen' WHERE id=?", (rid,))
            conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at) VALUES (?,?,?,?)", (rid, BROKER, "pending", now - 30))
            conn.execute("INSERT INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)", (rid, BROKER, l1, now - 20))
            for d in (2, 3):
                conn.execute("INSERT INTO renter_availability(request_id,slot_at) VALUES (?,?)", (rid, int(now // 3600 * 3600) + d * 86400))
            conn.commit()
        return rid
    attempt("pick", pick)

    def kho_pair():
        from contextlib import closing
        from db import kho_review as kr
        from db.core import connect
        key = tuple(sorted((ids["kA"], ids["kB"])))
        with closing(connect()) as conn:
            kr._migrate_kho_review(conn)
            kr._upsert_pair(conn, key, "lf", {}, 0.9, time.time())
            conn.commit()
    attempt("_khopair", kho_pair)


def concrete(world, ext, tpl):
    d = dict(world.ids)
    d.update({k: v for k, v in ext.items() if not k.startswith("_")})
    return tpl.format(**d)


def signed_init():
    """initData ký đúng chuẩn Telegram bằng token thử, để màn admin (không nhận ?demo=1) tải được dữ liệu."""
    import hashlib
    import hmac
    token = "123456:SWEEP-TEST-TOKEN"
    data = {"auth_date": str(int(time.time())), "query_id": "AAsweep",
            "user": json.dumps({"id": BROKER, "first_name": "Thu", "language_code": "vi"}, separators=(",", ":"))}
    check = "\n".join("%s=%s" % (k, data[k]) for k in sorted(data))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(data)


def new_page(world, path, scheme="light", api_handler=None):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme).replace("initData:'x'", "initData:'%s'" % signed_init())))
    ctx.add_init_script(INIT_ROUTES)
    if api_handler:
        ctx.route(re.compile(r"/api/"), api_handler)
    page = ctx.new_page()
    errs = []

    def on_console(m):
        if m.type != "error":
            return
        url = (m.location or {}).get("url", "") if isinstance(m.location, dict) else ""
        txt = m.text
        if re.search(r"maps\.|googleapis|\.(png|jpe?g|webp|gif|svg)(\?|$)|/photo|tgphoto|khophoto|/media|/img|/static/v2/fonts", url + " " + txt):
            return
        errs.append("console.error: " + txt[:200] + (" @" + url if url else ""))
    page.on("console", on_console)
    bad = []
    def on_resp(r):
        try:
            if r.status >= 400 and "/api/" in r.url:
                bad.append("%d %s %s" % (r.status, r.request.method + " " + r.url.split("?")[0].split("/api/", 1)[1], r.text()[:140]) + (" body=" + (r.request.post_data or "")[:140] if r.request.method == "POST" else ""))
        except Exception:  # noqa: BLE001
            pass
    page.on("response", on_resp)
    page.__bad = bad
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
    page.goto("%s/v3%s#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path),
              wait_until="domcontentloaded")
    return page, ctx, errs


STATE_JS = """() => { const a = document.getElementById('app'); if (!a) return {text: '', skel: false, retry: false};
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const text = (a.innerText || '').replace(/\\s+/g, ' ').trim();
  return {text: text, skel: [...a.querySelectorAll('.skels,.skel,[data-skeleton]')].some(vis) || /^Đang tải TrueNest/.test(text),
          retry: !!a.querySelector('[data-retry]'), msg: !!a.querySelector('.msg'),
          path: location.pathname + location.search}; }"""


def settle(page, limit=6.0):
    """Chờ tới khi có chữ và hết khung tải; trả (state, giây)."""
    t0 = time.time()
    st = page.evaluate(STATE_JS)
    while time.time() - t0 < limit:
        st = page.evaluate(STATE_JS)
        if st["text"] and not st["skel"]:
            break
        page.wait_for_timeout(250)
    page.wait_for_timeout(350)
    return page.evaluate(STATE_JS), round(time.time() - t0, 2)


def first_match(routes, path):
    for r in routes:
        rx = "^" + re.sub(r":[A-Za-z_]+", "[^/]+", re.escape(r["p"]).replace("\\:", ":")) + "/?$"
        if re.match(rx, path):
            return r
    return None


def base_of(src):
    return src.split("?")[0].split("/")[-1].replace(".js", "") if src else ""


@pytest.mark.parametrize("idx", range(len(ROUTES)), ids=[slug(r[0]) for r in ROUTES])
def test_route(world, ext, idx):
    pattern, group, tpl = ROUTES[idx]
    path = concrete(world, ext, tpl)
    OUT.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    page, ctx, errs = new_page(world, path)
    rec = {"n": num(idx), "pattern": pattern, "group": group, "path": "/v3" + path, "errors": errs}
    try:
        st, secs = settle(page)
        rec.update(settle_s=secs, text=st["text"][:90], blank=(not st["text"]) or st["skel"], skeleton_left=st["skel"])
        rec["chars"] = len(st["text"])
        page.screenshot(path=str(SHOTS / ("%s-%s.png" % (num(idx), slug(pattern)))))
        # nguồn route
        routes = page.evaluate("window.__routes || []")
        cur = page.evaluate("location.pathname").replace("/v3", "", 1) or "/"
        m = first_match(routes, cur) or first_match(routes, path.split("?")[0])
        rec["route_src"] = base_of(m["src"]) if m else "?"
        rec["route_src_full"] = m["src"].split("/static/", 1)[-1] if m else ""
        rec["v2"] = bool(m and "/static/v2/" in m["src"] and base_of(m["src"]) not in CORE_V2)
        # BackButton
        bb = page.evaluate("({v: window.__BB.visible, log: window.__BB.log.slice(-6), n: window.__BB.cbs.length})")
        rec["back_visible"] = bb["v"]
        is_hub = path.split("?")[0] in ("/", "/me")
        rec["back_expected"] = not is_hub
        rec["back_state_ok"] = (bb["v"] is False) if is_hub else (bb["v"] is True)
        before = page.evaluate("location.pathname + location.search")
        if bb["v"] and bb["n"]:
            page.evaluate("window.__BB.cbs.slice().forEach(function(f){ try { f(); } catch (e) { window.__errs.push('back: ' + e); } })")
            page.wait_for_timeout(900)
            st2 = page.evaluate(STATE_JS)
            after = st2["path"]
            rec["back_after"] = after
            rec["back_ok"] = (after.startswith("/v3") and after != before and bool(st2["text"]) and not st2["skel"])
            rec["back_after_text"] = st2["text"][:50]
        else:
            rec["back_after"] = ""
            rec["back_ok"] = None if is_hub else False
        rec["errors"] = errs + page.evaluate("window.__errs || []")
        rec["bad_api"] = list(page.__bad)
    except Exception as e:  # noqa: BLE001
        rec["exception"] = repr(e)[:300]
        rec["blank"] = True
    finally:
        ctx.close()
        (OUT / ("route-%s.json" % num(idx))).write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    assert "exception" not in rec, rec["exception"]


def _state_handler(state):
    def h(route):
        if state == "loading":
            return  # treo, không fulfill
        if state == "empty":
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"items": [], "clients": [], "listings": [], "groups": [], "rows": [], "results": []}))
        elif state == "error":
            route.abort()
        else:
            route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "unauthorized"}))
    return h


STATE_CASES = [(i, s) for i, r in enumerate(ROUTES) if r[0] in STATE_PATTERNS for s in STATES]


@pytest.mark.parametrize("idx,state", STATE_CASES, ids=["%s-%s" % (slug(ROUTES[i][0]), s) for i, s in STATE_CASES])
def test_state(world, ext, idx, state):
    pattern, group, tpl = ROUTES[idx]
    path = concrete(world, ext, tpl)
    OUT.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    page, ctx, errs = new_page(world, path, api_handler=_state_handler(state))
    rec = {"n": num(idx), "pattern": pattern, "state": state, "path": "/v3" + path}
    try:
        if state == "loading":
            page.wait_for_timeout(2500)
            st = page.evaluate(STATE_JS)
        else:
            st, _ = settle(page, 5.0)
        rec.update(text=st["text"][:120], skeleton=st["skel"], retry=st["retry"], msg=st.get("msg", False), chars=len(st["text"]))
        if state == "loading":
            rec["ok"] = bool(st["skel"] or st["text"])
            rec["note"] = "có khung tải" if st["skel"] else ("có chữ nhưng không thấy khung tải" if st["text"] else "TRẮNG khi treo API")
        elif state == "empty":
            rec["ok"] = bool(st["text"]) and not st["skel"]
        elif state == "error":
            rec["ok"] = bool(st["text"]) and not st["skel"]
            rec["note"] = "có nút Thử lại" if st["retry"] else "không có nút Thử lại"
        else:
            rec["ok"] = bool(st["text"]) and not st["skel"] and not st["retry"]
            rec["note"] = "không có nút Thử lại (đúng luật 401)" if not st["retry"] else "CÓ nút Thử lại ở 401"
        page.screenshot(path=str(SHOTS / ("%s-%s-%s.png" % (num(idx), slug(pattern), state))))
        rec["errors"] = [e for e in errs if not re.search(r"401|Failed to load resource|ERR_FAILED|unauthor", e, re.I)]
    except Exception as e:  # noqa: BLE001
        rec["exception"] = repr(e)[:300]
        rec["ok"] = False
    finally:
        ctx.close()
        (OUT / ("state-%s-%s.json" % (num(idx), state))).write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    assert "exception" not in rec, rec["exception"]
