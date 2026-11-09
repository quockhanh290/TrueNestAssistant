"""Hợp đồng router cho thanh tên trang và cử chỉ quay lại (red bằng mutation bộ nhớ)."""
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def source(name):
    return (V2 / name).read_text(encoding="utf-8")


def node_swipe(start_x, end_x, *, gallery=False, hub=False, sheet=False):
    script = r'''
const fs=require('fs'),vm=require('vm'), events={}; let overlay=process.argv[5]==='1', backs=0;
function node(){return {style:{},children:[],className:'',parentNode:null,scrollWidth:0,clientWidth:0,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},hasAttribute(k){return this.gallery&&k==='data-gallery'}}}
let host=node(); host.addEventListener=(k,fn)=>events[k]=fn;
let doc={createElement:node,querySelector:()=>overlay?{}:null};
let routes={};
global.window={document:doc,scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),TrueNestUI:{pageHeader:t=>'<header>'+t+'</header>',reloadStale:()=>{},ICON:{back:()=>''}},TrueNestPlatform:{query:()=>({}),path:()=>process.argv[4]==='1'?'/':'/detail',startParam:()=>'',replace:()=>{},push:()=>{},historyBack:()=>{},onPop:()=>{},setSettings:()=>{},setBack:()=>{},setButtons:()=>({}),hasNativeBack:()=>true,haptic:{select:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
let A=window.TrueNestApp; A.route('/', '', ()=>({})); A.route('/detail','Chi tiết',()=>({})); A.start(host);
let real=A.back; A.back=()=>{backs++;real()}; let target={gallery:process.argv[3]==='1',parentNode:host,hasAttribute(k){return this.gallery&&k==='data-gallery'}};
function ev(x){return {target, touches:[{clientX:x,clientY:10}],changedTouches:[{clientX:x,clientY:10}]}}
events.touchstart(ev(+process.argv[2])); events.touchmove(ev(+process.argv[6])); events.touchend(ev(+process.argv[6])); console.log(backs);
'''
    out = subprocess.check_output(["node", "-e", script, str(V2 / "router.js"), str(start_x), "1" if gallery else "0", "1" if hub else "0", "1" if sheet else "0", str(end_x)], text=True, encoding="utf-8")
    return int(out.strip())


def test_registered_routes_declare_title_and_router_builds_header():
    texts = "\n".join(source(p.name) for p in V2.glob("pages-*.js"))
    lines = [line for line in texts.splitlines() if "App.route(" in line]
    assert lines and all(line.count(",") >= 2 for line in lines)
    router, ui = source("router.js"), source("ui2.js")
    assert "pageHeader(titleFor(entry, null))" in router
    assert "setTitle: function (data)" in router
    assert "function pageHeader(title)" in ui
    assert node_swipe(10, 120) == 1


def test_headerless_home_uses_the_same_safe_top_band_and_all_routes_are_covered():
    router, css = source("router.js"), source("app2.css")
    header = css[css.index(".tn-page-header"):css.index(".tn-page-header__title")]
    # UIROW Khanh 08/11: the hub has the same header as every route; no headerless exception left.
    assert "view--no-header" not in router and "view--no-header" not in css
    for token in ("env(safe-area-inset-top, 0px)", "var(--tg-safe-area-inset-top, 0px)", "var(--tg-content-safe-area-inset-top, 0px)"):
        assert token in header
    pages = "\n".join(source(p.name) for p in V2.glob("pages-*.js"))
    patterns = [line.split("App.route(", 1)[1].split(",", 1)[0] for line in pages.splitlines() if "App.route(" in line]
    assert "'/'" in patterns
    # Router inserts a header for every route, the hub included.
    assert "if (path !== '/') el.insertAdjacentHTML" not in router
    assert "el.insertAdjacentHTML('afterbegin', root.TrueNestUI.pageHeader(titleFor(entry, null)))" in router
    assert len([p for p in patterns if p == "'/'"]) == 1


def test_dynamic_title_screens_show_the_app_name_and_the_name_once_in_content():
    """Khanh 08/11 (LISTINGHEAD): the Telegram header was cutting long listing titles;
    screens whose title came from data (listing, client, cross-broker request) now show
    the app name, and the name/address is shown once inside the page content."""
    listings, clients, more = source("pages-listings.js"), source("pages-lists.js"), source("pages-more.js")
    for src, route in ((listings, "/listings/:id"), (clients, "/clients/:id"), (more, "/xbroker/:id")):
        assert "App.route('" + route + "', 'TrueNest'," in src, route
    assert "ctx.setTitle(d)" not in listings and "ctx.setTitle(c)" not in clients and "ctx.setTitle(d)" not in more
    client = clients[clients.index("App.route('/clients/:id'"):clients.index("App.route('/viewings'")]
    assert client.count("<h1>") == 1          # the client name, once, in the card
    detail = listings[listings.index("function renderDetail"):listings.index("App.route('/listings/:id',")]
    assert detail.count("<h1") == 1           # one address line, no separate title + address


def test_edge_swipe_threshold_and_guards():
    assert node_swipe(10, 120) == 1
    assert node_swipe(60, 120) == 0
    assert node_swipe(10, 120, gallery=True) == 0
    assert node_swipe(10, 120, hub=True) == 0
    assert node_swipe(10, 120, sheet=True) == 0
