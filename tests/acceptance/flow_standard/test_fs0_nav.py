"""ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything here; change product code only.

FLOW-STANDARD L0 (spec .coord/flow-standard-24-11/spec.md, section 5 rows 5.1, 5.2, 5.5 and section 7.3): navigation
fixes that a renter or a /kho visitor sees.
- 5.1  a renter opened straight on /deal/<id>/<home> presses Back and lands on the renter hub /me, never on the broker
       hub "/"; the broker deal screens (/deals, /deals/new, /deals/<id>) keep going back to "/".
- 5.2  a renter screen opened straight does not get the Telegram Settings button (it would open the broker /settings);
       broker screens keep it.
- 5.5  without RENTER_BOT_USERNAME the server says so (request_unavailable) and the /kho detail page shows a grey,
       unclickable "Tạm chưa nhận yêu cầu" button instead of a link with no target; with the bot set the button still
       opens t.me/<bot>?start=k_<code>.
Meaning only: the router runs for real in node (stubbed platform layer, as tests/acceptance/cb3/test_br06_home_target.py
does); when node cannot run (missing, or EPERM in a sandbox) the router checks fall back to reading router.js. The /kho
checks go through the real webapp.server over HTTP and the real page in Chromium (same harness as kho_public)."""
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import quote

import pytest

ROOT = Path(__file__).resolve().parents[3]
ROUTER = ROOT / "webapp" / "static" / "v2" / "router.js"
_KHO_TESTS = str(ROOT / "tests" / "acceptance" / "kho_public")
if _KHO_TESTS not in sys.path:
    sys.path.insert(0, _KHO_TESTS)

from kho_public_harness import A, B, HASH, add, db, flip  # noqa: E402,F401

import webapp.server as server  # noqa: E402  (puts webapp/ on sys.path)
import kho_public  # noqa: E402
from db import public_stock as ps  # noqa: E402

NODE = shutil.which("node")
GREY_VI = "Hỏi xem căn"          # KHO-M24: grey button keeps the normal label
NOBOT_VI = "Chưa có bot khách"  # ...and the reason sits beside it in the bottom bar
BOT = "truenest_sale_stagingbot"

RENTER_STARTS = ["/deal/abc123/k7", "/booked/abc123", "/me", "/offers/abc123"]
BROKER_STARTS = ["/", "/deals", "/deals/5", "/listings/5"]


# ---- router in node ----------------------------------------------------------------------------------------------

SCRIPT = r'''
const fs=require('fs'),vm=require('vm');
function node(){return {style:{},children:[],className:'',parentNode:null,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},addEventListener(){},hasAttribute(){return false}}}
let host=node(), replaces=[], settings=[];
global.window={document:{createElement:node,querySelector:()=>null},scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'',reloadStale:()=>{},ICON:{back:()=>''},setAddress:()=>{}},
  TrueNestPlatform:{query:()=>({}),path:()=>process.argv[2]||'/',startParam:()=>'',replace:(p)=>{replaces.push(p)},push:()=>{},
    replaceQuery:()=>{},historyBack:()=>{},onPop:()=>{},setSettings:(f)=>{settings.push(f===null||f===undefined?'none':typeof f)},
    setBack:()=>{},setButtons:()=>({}),hasNativeBack:()=>true,haptic:{select:()=>{},tap:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
let App=window.TrueNestApp;
['/','/me','/settings','/deals','/deals/new','/deals/:id','/deal/:id/:home','/booked/:id','/offers/:id','/listings/:id']
  .forEach(p=>App.route(p,'',()=>({})));
App.notFound(()=>({}));
App.start(host);
let atStart=replaces.length;
App.back();
console.log(JSON.stringify({settings:settings, backTo:replaces.slice(atStart)}));
'''

_node_broken = []


def _run_router(path):
    """Open the app straight on `path`, press Back once. None when node cannot run here (missing or sandbox EPERM)."""
    if not NODE or _node_broken:
        return None
    try:
        res = subprocess.run([NODE, "-e", SCRIPT, str(ROUTER), path], capture_output=True, text=True,
                             encoding="utf-8", timeout=30)
    except OSError:
        _node_broken.append(True)
        return None
    if res.returncode != 0 and "EPERM" in (res.stderr or ""):
        _node_broken.append(True)
        return None
    assert res.returncode == 0, ("router.js failed to start in node", path, res.stderr[-800:])
    return json.loads(res.stdout.strip().splitlines()[-1])


def _router_source():
    return ROUTER.read_text(encoding="utf-8")


def _renter_prefixes_from_source():
    m = re.search(r"RENTER_PAGES\s*=\s*\[([^\]]*)\]", _router_source())
    assert m, "router.js no longer declares RENTER_PAGES; the node path must be runnable to check this"
    return re.findall(r"'([^']*)'", m.group(1))


def _is_renter_by_source(path):
    """Same test as router.js isRenterPath: exact match or prefix match."""
    return any(path == p or path.startswith(p) for p in _renter_prefixes_from_source())


def test_deal_page_is_a_renter_page():
    """A renter opened straight on /deal/<id>/<home> who presses Back reaches the renter hub /me, not the broker hub.
    The broker deal screens /deals, /deals/new, /deals/<id> are broker pages and still go back to "/"."""
    renter, broker = "/deal/x/y", ["/deals", "/deals/new", "/deals/5"]
    if _run_router(renter) is not None:
        got = _run_router(renter)
        assert got["backTo"] == ["/me"], ("Back from a renter deal page goes to the broker hub", got["backTo"])
        for path in broker:
            got = _run_router(path)
            assert got["backTo"] == ["/"], ("a broker deal page is treated as a renter page", path, got["backTo"])
        return
    assert _is_renter_by_source(renter), ("/deal/ is not a renter page in RENTER_PAGES", _renter_prefixes_from_source())
    wrong = [p for p in broker if _is_renter_by_source(p)]
    assert not wrong, ("broker deal pages match a renter prefix", wrong)


def test_settings_button_not_set_on_renter_start():
    """Opening a renter screen straight (deal, booked viewing, renter hub, offers) shows no Telegram Settings button:
    the only settings behind it are the broker's /settings."""
    if _run_router(RENTER_STARTS[0]) is not None:
        shown = {}
        for path in RENTER_STARTS:
            got = _run_router(path)
            assert got["settings"], ("router never told the platform about the Settings button", path)
            shown[path] = got["settings"][-1]
        wrong = {p: v for p, v in shown.items() if v != "none"}
        assert not wrong, ("a renter screen still registers the broker Settings button", wrong)
        return
    lines = [ln for ln in _router_source().splitlines() if "PF.setSettings(" in ln and "App.go('/settings')" in ln]
    assert lines, "the broker Settings button registration is gone from router.js"
    assert all(re.search(r"renterPath|isRenterPath", ln) for ln in lines), \
        ("the Settings button is registered without looking at renter pages", [ln.strip() for ln in lines])


def test_settings_button_still_set_for_broker_start():
    """Guard: a broker screen opened straight (hub, deals, a deal, a listing) still has the Settings button."""
    if _run_router(BROKER_STARTS[0]) is not None:
        for path in BROKER_STARTS:
            got = _run_router(path)
            assert got["settings"] and got["settings"][-1] == "function", \
                ("a broker screen lost its Settings button", path, got["settings"])
        return
    src = _router_source()
    assert any("PF.setSettings(" in ln and "App.go('/settings')" in ln for ln in src.splitlines()), \
        "the broker Settings button is gone"


# ---- /kho: server meta and the page ------------------------------------------------------------------------------

class _Web:
    def __init__(self):
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            conn.request("GET", path)
            res = conn.getresponse()
            return res.status, json.loads(res.read().decode("utf-8", "replace"))
        finally:
            conn.close()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def web(db, monkeypatch):
    monkeypatch.setattr(server, "BOT_TOKEN", "123:test")
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    kho_public.reset()
    w = _Web()
    yield w
    w.close()
    kho_public.reset()


def _bot(monkeypatch, name):
    if name is None:
        monkeypatch.delenv("RENTER_BOT_USERNAME", raising=False)
    else:
        monkeypatch.setenv("RENTER_BOT_USERNAME", name)
    kho_public.reset()


def test_kho_meta_flags_missing_bot(web, monkeypatch):
    """With no renter bot configured, the /kho data the page reads says plainly that requests cannot be taken
    (request_unavailable true, no bot name), so the page never has to guess. With the bot set, the flag is off."""
    _bot(monkeypatch, None)
    status, meta = web.get("/api/kho/market?lang=vi")
    assert status == 200, (status, meta)
    assert meta.get("request_unavailable") is True, ("no request_unavailable flag when the bot is missing",
                                                     {k: meta.get(k) for k in ("renter_bot", "request_unavailable")})
    assert not meta.get("renter_bot"), ("a bot name is announced while none is set", meta.get("renter_bot"))
    _bot(monkeypatch, BOT)
    status, meta = web.get("/api/kho/market?lang=vi")
    assert status == 200 and meta.get("renter_bot") == BOT, (status, meta.get("renter_bot"))
    assert not meta.get("request_unavailable"), "the flag stays on although the bot is set"


pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def page(web, db):
    add(db, "tg:0123456789ab", A, hashes=[HASH[0], HASH[1]], price_vnd=13_500_000)
    add(db, "tg:0123456789cd", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=12_500_000)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="6"/>'
    with pw.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:
            pytest.skip("chromium not available: %s" % exc)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="vi-VN")
        pg = ctx.new_page()
        pg.route("**/cdn.truenest.test/**", lambda r: r.fulfill(status=200, content_type="image/svg+xml", body=svg))
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.base = "http://127.0.0.1:%d" % web.port
        yield pg
        browser.close()


def _open_detail(page, monkeypatch, bot):
    _bot(monkeypatch, bot)
    entry_id = ps.public_stock(kho_public.DB_PATH)[0]["id"]
    page.goto(page.base + "/kho/" + quote(entry_id, safe="") + "?lang=vi")
    page.wait_for_selector(".bar")
    return entry_id


def test_kho_never_renders_href_null(page, monkeypatch):
    """No renter bot: the request button of a /kho home is a grey button saying "Hỏi xem căn" (reason "Chưa có bot khách" beside it) that cannot be
    pressed; the page has no link without a target (no href="null", no <a> without href) anywhere."""
    _open_detail(page, monkeypatch, None)
    assert not page.errors, page.errors
    dead = page.evaluate("""() => Array.from(document.querySelectorAll('a')).filter(a => {
        const h = a.getAttribute('href'); return h === null || h === '' || h === 'null' || /\\/null$/.test(h);
    }).length""")
    assert dead == 0, ("a link with no target is drawn", dead)
    assert 'href="null"' not in page.content()
    assert page.locator(".bar a").count() == 0, "the request button is still a link while no bot is set"
    grey = page.locator(".bar button[disabled]")
    assert grey.count() == 1, "no disabled request button in the bottom bar"
    assert GREY_VI in grey.inner_text(), ("the locked button lost its label", grey.inner_text())
    assert NOBOT_VI in page.locator(".bar .nobot").inner_text(), "the bottom bar does not say there is no client bot"


def test_kho_bot_set_keeps_start_code(page, monkeypatch):
    """Guard: with the renter bot set, the request button opens that bot with the home's start code."""
    entry_id = _open_detail(page, monkeypatch, BOT)
    link = page.locator(".bar a.btn")
    assert link.count() == 1, "the request button is not a link although the bot is set"
    href = link.get_attribute("href")
    assert href == "https://t.me/%s?start=%s" % (BOT, ps.start_code(entry_id)), href
    assert re.fullmatch(r"https://t\.me/%s\?start=k_[a-z0-9_]+" % BOT, href), href
