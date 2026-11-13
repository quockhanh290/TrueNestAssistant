"""Shared harness for the WARDFORM acceptance tests (gate round 0, rule G1/G9).

WARDFORM = the mini app client form gets an optional ward (phuong/xa) choice
after the district choice, filtered by the chosen old district, and the bot
keeps the ward the same way on every path (guided add, requirement edit,
detail text). Spec: _spec_wardform.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  web  = tests/parity_helpers.web_call (real HTTP server on port 0, demo broker)
  bot  = bot.on_text / bot.on_callback with the test_flows Telegram mocks
  page = the real ui2.js + forms.js + pages-forms.js (or pages-lists.js) run
         in node with a small fake DOM (no jsdom), fed with payloads that the
         real server returned in the same test.
Fresh temporary SQLite file per test (never broker_bot.db).
"""
import asyncio
import json
import os
import re
import subprocess
from pathlib import Path

from geo import cities
from core import config
import db

from parity_helpers import bot_call, web_call

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"

BOT_BROKER = 7601   # broker who works on the bot
WEB_BROKER = 7602   # broker who works in the mini app

# The 15 current (2025) units of the former Da Nang city, minus the Hoang Sa
# special zone (owner 23/10, HOIAN Q5: a bare Hoang Sa is a Son Tra street).
# Source: locations._load()["unit_map"], origin danang_old, measured on 2d7f582.
NEW_WARDS = {
    "Hải Châu": ["Hải Châu"], "Hòa Cường": ["Hải Châu"],
    "Thanh Khê": ["Thanh Khê"], "An Khê": ["Cẩm Lệ", "Thanh Khê"],
    "An Hải": ["Sơn Trà"], "Sơn Trà": ["Sơn Trà"],
    "Ngũ Hành Sơn": ["Ngũ Hành Sơn"],
    "Hòa Khánh": ["Liên Chiểu", "Hòa Vang"], "Hải Vân": ["Liên Chiểu", "Hòa Vang"],
    "Liên Chiểu": ["Liên Chiểu", "Hòa Vang"],
    "Cẩm Lệ": ["Cẩm Lệ"], "Hòa Xuân": ["Cẩm Lệ", "Hòa Vang"],
    "Hòa Vang": ["Hòa Vang"], "Hòa Tiến": ["Hòa Vang"], "Bà Nà": ["Hòa Vang"],
}

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
    "furnishing": "full", "available_from": "2026-11-01",
    "min_lease_months": 6, "deposit_months": 1, "pet_policy": "allowed",
}


def wards_for(district):
    return {w for w, ds in NEW_WARDS.items() if district in ds}


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        path = os.path.join(str(tmp_path), "wardform_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        self.tmp_path = Path(tmp_path)
        db.init_db()
        for uid in (BOT_BROKER, WEB_BROKER):
            db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
            db.update_broker(uid, pronoun="anh")
            db.set_tier(uid, "max")

    # ------------------------------------------------------------ data
    def listing(self, uid, **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        return db.create_listing(uid, status="submitted", parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"])

    # ------------------------------------------------------------ web
    @staticmethod
    def web(method, path, body=None, uid=WEB_BROKER):
        return web_call(method, path, body, uid)

    def area_options(self):
        """GET /api/area-options (new in WARDFORM, spec section 4.2)."""
        status, body = self.web("GET", "/api/area-options")
        assert status == 200, (status, body)
        assert isinstance(body, dict) and body.get("wards"), body
        return body

    def listing_codes(self):
        status, body = self.web("GET", "/api/listing-codes")
        assert status == 200, body
        return body.get("fields") or {}

    def web_client(self, cid, uid=WEB_BROKER):
        status, body = self.web("GET", f"/api/client/{cid}", None, uid)
        assert status == 200, body
        return body

    def web_match_ids(self, cid, uid=WEB_BROKER):
        status, body = self.web("GET", f"/api/client/{cid}/matches?limit=100", None, uid)
        assert status == 200, body
        return {item["id"] for item in body.get("items", [])}, body

    # ------------------------------------------------------------ bot
    @staticmethod
    def bot(uid, text=None, callback=None, user_data=None):
        """Route one real update through bot.py; user_data is carried in and out."""
        import bot as bot_module
        state = user_data if user_data is not None else {}

        async def routed(update, ctx):
            ctx.user_data.update(state)
            if callback is not None:
                await bot_module.on_callback(update, ctx)
            else:
                await bot_module.on_text(update, ctx)
            state.clear()
            state.update(ctx.user_data)
        return asyncio.run(bot_call(routed, uid, text=text, callback=callback))

    @staticmethod
    def bot_match_ids(uid, cid):
        """Listing ids of the shared matcher the bot's Goi y tin screen calls
        (feat_clients._run_match_and_show -> db.matching.client_matches)."""
        from db import matching
        client = db.get_client(cid, broker_id=uid)
        result = matching.client_matches(uid, client, limit=100)
        return {item["listing"]["id"] for item in result["items"]}


# ---------------------------------------------------------------- node pages
FORM_DRIVER = r'''
const fs=require('fs'),vm=require('vm');
const args=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
const out={sent:[],snaps:{},errors:[],calls:[]};
function mk(){return {_html:'',hidden:false,listeners:{},
  set innerHTML(v){this._html=String(v);}, get innerHTML(){return this._html;},
  textContent:'',addEventListener(t,f){(this.listeners[t]||(this.listeners[t]=[])).push(f);},
  querySelector(){return null;},querySelectorAll(){return [];},setAttribute(){},getAttribute(){return null;},
  classList:{toggle(){},add(){},remove(){},contains(){return false;}},scrollIntoView(){},insertAdjacentHTML(){} };}
const banner=mk(), body=mk(), host=mk();
host.querySelector=function(sel){ if(sel==='[data-banner]')return banner; if(sel==='[data-body]')return body; return null; };
const routes={};
const P=(x)=>Promise.resolve(x);
function stub(name){ const spec=args.api[name];
  return function(){ out.calls.push(name); const a=Array.prototype.slice.call(arguments);
    if(name==='createClient'||name==='updateClient') out.sent.push({name:name,args:a});
    if(spec&&spec.reject) return Promise.reject(Object.assign(new Error('x'),spec.reject));
    return P(spec===undefined?{}:spec); }; }
const api={newKey:()=>'k'};
['listingCodes','areaOptions','createClient','updateClient','client','clients','profile','listings'].forEach(n=>{api[n]=stub(n);});
const noop=()=>{};
let currentPath=args.path;
global.window={
  TrueNestApp:{route:(p,t,f)=>{routes[p]=f||t;},refreshChrome:noop,current:()=>currentPath,replace:noop,back:noop,go:noop},
  TrueNestPlatform:{haptic:{tap:noop,select:noop,success:noop,error:noop},setClosingConfirm:noop,confirm:(m,cb)=>cb&&cb(true),openBotLink:noop,openTelegramShare:()=>false,authMode:()=>'telegram',inTelegram:()=>false},
  TrueNestAPI:api, navigator:{}, scrollTo:noop, scrollBy:noop, setTimeout:setTimeout,
  // the <meta name="tn-districts"> the server puts on /v2/ (webapp.server.v2_city_meta); no body, so the cover node is skipped
  document:{querySelector:(sel)=>sel==='meta[name="tn-districts"]'
    ?{getAttribute:(n)=>n==='content'?JSON.stringify(args.districts):null}:null}};
function target(name,value,tag){ return {name:name,value:value,tagName:tag.toUpperCase(),
  matches:(sel)=>sel.split(',').map(s=>s.trim()).indexOf(tag)>=0,
  classList:{contains:()=>false,toggle:noop,add:noop,remove:noop}}; }
function fire(type,t){ (host.listeners[type]||[]).forEach(fn=>{ try{fn({target:t,preventDefault:noop,stopPropagation:noop});}catch(e){out.errors.push(String(e&&e.stack||e));} }); }
const wait=(ms)=>new Promise(r=>setTimeout(r,ms||5));
(async()=>{
  let page;
  try{
    vm.runInThisContext(fs.readFileSync(args.ui,'utf8'));
    vm.runInThisContext(fs.readFileSync(args.forms,'utf8'));
    vm.runInThisContext(fs.readFileSync(args.page,'utf8'));
    page=routes[args.route]({el:host,path:args.path,params:args.params||{},query:{},setTitle:noop});
  }catch(e){ out.errors.push(String(e&&e.stack||e)); }
  await wait(30);
  for(const st of (args.steps||[])){
    try{
      if(st.change){ fire('change', target(st.change[0], st.change[1], 'select')); }
      if(st.snap){ out.snaps[st.snap]={html:body.innerHTML+banner.innerHTML,
        main: page&&page.buttons?(function(){const b=page.buttons().main||{};return {text:b.text===undefined?null:b.text,disabled:!!b.disabled};})():null}; }
      if(st.submit){ page.buttons().main.onClick(); }
    }catch(e){ out.errors.push(String(e&&e.stack||e)); }
    await wait(st.wait||15);
  }
  out.calls=out.calls; console.log(JSON.stringify(out));
})();
'''


def run_form(tmp_path, route, path, api, steps, params=None):
    """Run a pages-forms.js route in node with the real ui2.js and forms.js."""
    spec = {"ui": str(V2 / "ui2.js"), "forms": str(V2 / "forms.js"),
            "page": str(V2 / "pages-forms.js"), "route": route, "path": path,
            "params": params or {}, "api": api, "steps": steps,
            "districts": list(cities.districts(cities.DEFAULT_CITY))}
    arg = Path(tmp_path) / ("node_form_%d.json" % abs(hash(json.dumps(steps))))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(["node", "-e", FORM_DRIVER, str(arg)], capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"sent": [], "snaps": {}, "calls": [],
                "errors": [(proc.stderr or proc.stdout)[-2000:]]}


DETAIL_DRIVER = r'''
const fs=require('fs'),vm=require('vm'),routes={};
const args=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
function el(){return {innerHTML:'',textContent:'',hidden:false,addEventListener:()=>{},querySelectorAll:()=>[],querySelector:()=>null,setAttribute:()=>{},scrollIntoView:()=>{}};}
const body=el(); const host={innerHTML:'',querySelector:()=>body,querySelectorAll:()=>[],addEventListener:()=>{}};
const P=(x)=>Promise.resolve(x);
const api={newKey:()=>'k'};
Object.keys(args.api).forEach(k=>{api[k]=()=>P(args.api[k]);});
const noop=()=>{};
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:noop,current:()=>'',replace:noop,back:noop,go:noop},
  TrueNestPlatform:{haptic:{tap:noop,select:noop,success:noop,error:noop},openTelegramShare:()=>false,setClosingConfirm:noop},
  TrueNestAPI:api,TrueNestForms:{open:noop,take:()=>({}),clientPill:()=>''},navigator:{}};
let out={};
try{
  vm.runInThisContext(fs.readFileSync(args.ui,'utf8'));
  vm.runInThisContext(fs.readFileSync(args.page,'utf8'));
  const U=window.TrueNestUI;
  U.load=(e,loader,render,o)=>{loader().then(d=>{e.innerHTML=render(d);if(o&&o.onData)o.onData(d);}).catch(err=>{out.error=String(err&&err.stack||err);});return {reload:noop};};
  U.bindCalls=noop;
  routes[args.route]({params:args.params,el:host,setTitle:noop,path:'/x'});
}catch(err){out.error=String(err&&err.stack||err);}
setTimeout(()=>{out.html=body.innerHTML;console.log(JSON.stringify(out));},50);
'''


def render_detail(tmp_path, page_file, route, params, api_payloads):
    spec = {"ui": str(V2 / "ui2.js"), "page": str(V2 / page_file), "route": route,
            "params": params, "api": api_payloads}
    arg = Path(tmp_path) / "node_detail.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(["node", "-e", DETAIL_DRIVER, str(arg)], capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"html": "", "error": (proc.stderr or proc.stdout)[-2000:]}


# ---------------------------------------------------------------- html reading
def select_options(html, name):
    """(option values without the empty placeholder, selected value) of a select."""
    m = re.search(r'<select[^>]*name="' + re.escape(name) + r'"[^>]*>(.*?)</select>', html, re.S)
    if not m:
        return None, None
    inner = m.group(1)
    values = [v for v in re.findall(r'<option value="([^"]*)"', inner) if v != ""]
    sel = re.search(r'<option value="([^"]*)"[^>]*\bselected\b', inner)
    return values, (sel.group(1) if sel else "")


def field_row(html, name):
    m = re.search(r'<div class="tn-fr" data-row="' + re.escape(name) + r'">(.*?)<div class="tn-fr__err"',
                  html, re.S)
    return m.group(1) if m else None


def sent_body(result, name):
    calls = [c for c in result.get("sent", []) if c["name"] == name]
    assert len(calls) == 1, (name, result.get("sent"), result.get("errors"))
    args = calls[0]["args"]
    return args[1] if name == "updateClient" else args[0]
