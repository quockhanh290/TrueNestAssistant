"""OPSBOT spec 3.2-3.3 (Khanh 21/11, Q4 "Phải có lối ra chứ?"): Quản trị opened from the ops bot is the root.

Runs the real webapp/static/v2/router.js in node with a fake platform layer (same pattern as
tests/test_router_replace_query.py). The server decides ops_session; the router only reads /api/profile.

RED on main (reason): /api/profile has no ops_session flag; router.js has no ops mode, so /admin shows a Back
button, Back from a direct /admin/... goes to '/', the Settings button stays, and broker pages can be opened.
GREEN on main (must stay): without ops_session the router behaves as today.
"""
import json
import subprocess

import pytest

from opsbot_harness import ADMIN, BROKER_TOKEN, OPS_TOKEN, ROOT, web  # noqa: F401

ROUTER = ROOT / "webapp" / "static" / "v2" / "router.js"

SCRIPT = r'''
const fs=require('fs'),vm=require('vm');
const [file,start,ops,actions]=[process.argv[1],process.argv[2],process.argv[3]==='1',JSON.parse(process.argv[4])];
function node(){return {style:{},children:[],className:'',parentNode:null,hidden:false,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},addEventListener(){},hasAttribute(){return false}}}
let host=node(), mounted=[], urls=[], backs=[], settings=[], pop=null, path=start;
global.window={document:{createElement:node,querySelector:()=>null,querySelectorAll:()=>[]},scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'',reloadStale:()=>{},setAddress:()=>{},ICON:{back:()=>''}},
  TrueNestAPI:{profile:()=>Promise.resolve(ops?{is_admin:true,ops_session:true}:{is_admin:true,ops_session:false})},
  TrueNestPlatform:{query:()=>({}),path:()=>path,startParam:()=>'',prefGet:()=>null,prefSet:()=>{},
    replace:(p)=>{path=p;urls.push('replace '+p)},push:(p)=>{path=p;urls.push('push '+p)},
    replaceQuery:()=>{},historyBack:()=>{},onPop:(f)=>{pop=f},setSettings:(h)=>{settings.push(h?'fn':'null')},
    setBack:(h)=>{backs.push(h?'fn':'null')},setButtons:()=>({}),onSafeAreaChange:()=>{},
    hasNativeBack:()=>true,haptic:{select:()=>{},tap:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(file,'utf8'));
let A=window.TrueNestApp;
['/','/admin','/admin/reviews','/listings','/settings'].forEach(p=>A.route(p,p,()=>{mounted.push(p);return {};}));
A.notFound(()=>{mounted.push('notFound');return {};});
(async()=>{
  A.start(host);
  await new Promise(r=>setTimeout(r,0)); await new Promise(r=>setTimeout(r,0));
  for (const a of actions){
    const marks={backs:backs.length};
    if (a.startsWith('go:')) A.go(a.slice(3));
    else if (a.startsWith('replace:')) A.replace(a.slice(8));
    else if (a==='back') A.back();
    else if (a.startsWith('pop:')) pop({i:Number(a.slice(4))});
  }
  console.log(JSON.stringify({mounted,urls,backs,settings,current:A.current()}));
})();
'''


def run(start, ops, actions=()):
    out = subprocess.check_output(["node", "-e", SCRIPT, str(ROUTER), start, "1" if ops else "0",
                                   json.dumps(list(actions))], text=True, encoding="utf-8", timeout=25)
    return json.loads(out.strip().splitlines()[-1])


# ---------------------------------------------------------------- server decides the flag

def test_profile_says_ops_session_true_only_for_ops_signed_data(web):
    status, data = web.call("GET", "/api/profile", token=OPS_TOKEN, uid=ADMIN)
    assert status == 200, data
    assert data.get("ops_session") is True
    status, data = web.call("GET", "/api/profile", token=BROKER_TOKEN, uid=ADMIN)
    assert status == 200, data
    assert data.get("ops_session") is False


# ---------------------------------------------------------------- router in ops mode (RED on main)

def test_ops_admin_root_hides_back_and_settings():
    res = run("/admin", ops=True)
    assert res["current"] == "/admin"
    assert res["backs"][-1] == "null", res
    assert res["settings"][-1] == "null", res


def test_ops_sub_screen_has_back_and_returns_to_admin():
    res = run("/admin", ops=True, actions=["go:/admin/reviews"])
    assert res["current"] == "/admin/reviews" and res["backs"][-1] == "fn", res
    res = run("/admin", ops=True, actions=["go:/admin/reviews", "pop:0"])
    assert res["current"] == "/admin" and res["backs"][-1] == "null", res


def test_ops_direct_sub_screen_back_goes_to_admin_not_to_the_broker_hub():
    res = run("/admin/reviews", ops=True, actions=["back"])
    assert res["current"] == "/admin", res
    assert "replace /admin" in res["urls"]
    assert "/" not in res["mounted"]
    assert res["backs"][-1] == "null"


@pytest.mark.parametrize("action", ["go:/listings", "go:/", "replace:/settings", "go:/settings"])
def test_ops_mode_never_opens_a_broker_page(action):
    res = run("/admin", ops=True, actions=[action])
    assert res["current"] == "/admin", res
    assert res["mounted"] == ["/admin"], res


def test_admin_page_links_stay_inside_admin():
    import re
    src = (ROOT / "webapp" / "static" / "v2" / "pages-admin.js").read_text(encoding="utf-8")
    targets = re.findall(r'data-go="([^"]+)"', src) + re.findall(r"App\.go\(\s*'([^']+)'", src)
    targets = [t for t in targets if t.startswith("/")]   # KHOREVIEW2: skip JS-built targets (esc(o.to)), checked by the row calls
    targets += re.findall(r"\bto:\s*'([^']+)'", src)      # the row calls themselves (UI.row / krRow({ to: '...' }))
    assert targets, "pages-admin.js không còn lối vào màn con nào?"
    assert all(t.startswith("/admin") for t in targets), targets


# ---------------------------------------------------------------- without ops_session: unchanged (GREEN on main)

def test_broker_admin_page_keeps_its_back_button_to_the_hub():
    res = run("/admin", ops=False, actions=["back"])
    assert res["backs"][0] == "fn"
    assert res["current"] == "/", res


def test_broker_session_can_still_open_broker_pages():
    res = run("/admin", ops=False, actions=["go:/listings"])
    assert res["current"] == "/listings" and res["mounted"][-1] == "/listings", res
