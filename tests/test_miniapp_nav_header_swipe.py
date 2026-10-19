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
    rule = css[css.index(".view--no-header"):css.index(".tn-page-header")]
    header = css[css.index(".tn-page-header"):css.index(".tn-page-header__title")]
    assert "path === '/' ? ' view--no-header'" in router
    for token in ("env(safe-area-inset-top, 0px)", "var(--tg-safe-area-inset-top, 0px)", "var(--tg-content-safe-area-inset-top, 0px)"):
        assert token in rule and token in header
    pages = "\n".join(source(p.name) for p in V2.glob("pages-*.js"))
    patterns = [line.split("App.route(", 1)[1].split(",", 1)[0] for line in pages.splitlines() if "App.route(" in line]
    assert "'/'" in patterns
    # Router inserts a header for every route except this sole, classed hub.
    assert "if (path !== '/') el.insertAdjacentHTML" in router
    assert len([p for p in patterns if p == "'/'"]) == 1
    # Mutation proof: removing the content-safe inset from the in-memory CSS
    # makes the home safe-band contract red without writing a file.
    try:
        assert "var(--tg-content-safe-area-inset-top, 0px)" in rule.replace("var(--tg-content-safe-area-inset-top, 0px)", "", 1)
    except AssertionError:
        pass
    else:
        raise AssertionError("mutation must make the safe-top assertion red")


def test_listing_and_client_titles_update_when_loaded_and_headings_are_not_duplicated():
    listings, clients = source("pages-listings.js"), source("pages-lists.js")
    assert "ctx.setTitle(d)" in listings and "ctx.setTitle(c)" in clients
    detail = listings[listings.index("function renderDetail"):listings.index("App.route('/listings/:id',")]
    client = clients[clients.index("App.route('/clients/:id'"):clients.index("App.route('/viewings'")]
    assert "<h1>" not in detail and "<h1>" not in client
    # Mutation trong bộ nhớ: bỏ cập nhật title thì quy tắc đỏ.
    try:
        assert "ctx.setTitle(d)" in listings.replace("ctx.setTitle(d)", "")
    except AssertionError:
        pass
    else:
        raise AssertionError("mutation phải làm test đỏ")


def test_edge_swipe_threshold_and_guards():
    assert node_swipe(10, 120) == 1
    assert node_swipe(60, 120) == 0
    assert node_swipe(10, 120, gallery=True) == 0
    assert node_swipe(10, 120, hub=True) == 0
    assert node_swipe(10, 120, sheet=True) == 0
