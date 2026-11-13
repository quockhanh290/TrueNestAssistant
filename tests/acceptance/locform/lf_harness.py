"""Shared harness for the LOCFORM acceptance tests (Opus, round 0, 08/11/2026).

Spec: .coord/locform/spec.md. ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or
xfail anything in this folder; make the tests pass in product code. If a test looks wrong, stop
and report file:line and the reason.

Real paths only (rule R7):
  web = tests/parity_helpers.web_call (a real HTTP server on port 0, demo broker),
  bot = listing_rules.edit_listing_field(..., source="bot"), the call feat_listings._finish_edit
        makes for every bot field edit (feat_listings.py:1280),
  page = the real ui2.js + forms.js + pages-forms.js in node with a small fake DOM
        (same approach as tests/acceptance/wardform/wf_harness.py).
Every test gets a fresh temporary SQLite file (never broker_bot.db). Never import this file
outside pytest (tests/conftest.py isolates the DB before bot/config are imported).
"""
import importlib
import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path

from core import config
import db
from parity_helpers import web_call

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"

BOT_BROKER = 7801
WEB_BROKER = 7802

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
    "furnishing": "full", "available_from": "2026-11-01",
    "min_lease_months": 6, "deposit_months": 1, "pet_policy": "allowed",
}

# 2025 units of former Da Nang with their old districts (locations._load()["unit_map"],
# origin danang_old; same table as tests/acceptance/wardform/wf_harness.py, measured on dc25b5d).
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


def wards_for(district):
    return {w for w, ds in NEW_WARDS.items() if district in ds}


def fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn").replace("đ", "d")


def location_fields():
    """The one shared module of spec section 2 (imported lazily: red per test, not at collection)."""
    try:
        return importlib.import_module("geo.location_fields")
    except ImportError as exc:
        raise AssertionError("location_fields.py does not exist yet (LOCFORM spec section 2): "
                             + str(exc)) from None


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        path = os.path.join(str(tmp_path), "locform_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.tmp_path = Path(tmp_path)
        db.init_db()
        for uid in (BOT_BROKER, WEB_BROKER):
            db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
            db.update_broker(uid, pronoun="anh")
            db.set_tier(uid, "max")

    def listing(self, uid=WEB_BROKER, **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        return db.create_listing(uid, status="submitted", parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"])

    @staticmethod
    def parsed(listing_id):
        return db.get_listing(listing_id).get("parsed") or {}

    @staticmethod
    def web(method, path, body=None, uid=WEB_BROKER):
        return web_call(method, path, body, uid)

    def web_put(self, listing_id, fields, uid=WEB_BROKER):
        return self.web("PUT", f"/api/listing/{listing_id}", {"fields": fields}, uid)

    def detail(self, listing_id, uid=WEB_BROKER):
        status, body = self.web("GET", f"/api/listing/{listing_id}", None, uid)
        assert status == 200, (status, body)
        return body

    @staticmethod
    def bot_edit(listing_id, field, value, uid=BOT_BROKER):
        from db import listing_rules
        return listing_rules.edit_listing_field(uid, listing_id, field, value, source="bot")

    def area_options(self):
        status, body = self.web("GET", "/api/area-options")
        assert status == 200, (status, body)
        return body

    def listing_codes(self):
        status, body = self.web("GET", "/api/listing-codes")
        assert status == 200, body
        return body.get("fields") or {}


# ---------------------------------------------------------------- node pages
FORM_DRIVER = r'''
const fs=require('fs'),vm=require('vm');
const args=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
const out={sent:[],snaps:{},errors:[],calls:[]};
function mk(){return {_html:'',hidden:false,listeners:{},
  set innerHTML(v){this._html=String(v);}, get innerHTML(){return this._html;},
  textContent:'',addEventListener(t,f){(this.listeners[t]||(this.listeners[t]=[])).push(f);},
  querySelector(){return null;},querySelectorAll(){return [];},setAttribute(){},getAttribute(){return null;},
  removeAttribute(){},classList:{toggle(){},add(){},remove(){},contains(){return false;}},scrollIntoView(){},insertAdjacentHTML(){},
  appendChild(){},focus(){},blur(){} };}
const banner=mk(), body=mk(), host=mk();
host.querySelector=function(sel){ if(sel==='[data-banner]')return banner; if(sel==='[data-body]')return body; return lookup(sel); };
const pickerHost=mk(); pickerHost.querySelector=function(){ const e=mk(); e.files=[]; return e; };
const extra={};
/* A suggestion list may be updated in place (keeps input focus on a real phone) instead of a full
 * repaint: any [data-suggest...] element the page looks up is a live fake whose content is snapped. */
function lookup(sel){ sel=String(sel); if(sel.indexOf('data-photo-picker')>=0) return pickerHost;
  if(sel.indexOf('data-suggest')>=0) return extra[sel]||(extra[sel]=mk()); return null; }
body.querySelector=lookup;
const routes={};
const P=(x)=>Promise.resolve(x);
const clone=(x)=>x===undefined?{}:JSON.parse(JSON.stringify(x));
const base={newKey:()=>'k',ApiError:(s,c,m,x)=>Object.assign(new Error(m||c),{status:s,code:c},x||{})};
const api=new Proxy(base,{get(t,n){
  if(n in t) return t[n];
  if(typeof n!=='string'||n==='then') return undefined;
  t[n]=function(){ const a=Array.prototype.slice.call(arguments); out.calls.push({name:n,args:a});
    if(/^(create|update)/.test(n)) out.sent.push({name:n,args:a});
    let spec=args.api[n];
    if(spec&&spec.byQuery){ const q=String(a[1]==null?'':a[1]); spec=Object.prototype.hasOwnProperty.call(spec.byQuery,q)?spec.byQuery[q]:(spec.other||{items:[]}); }
    if(spec&&spec.pending) return new Promise(()=>{});
    if(spec&&spec.reject) return Promise.reject(Object.assign(new Error(spec.reject.message||'x'),spec.reject));
    return P(clone(spec)); };
  return t[n]; }});
const noop=()=>{};
global.window={
  TrueNestApp:{route:(p,t,f)=>{routes[p]=f||t;},refreshChrome:noop,current:()=>args.path,replace:noop,back:noop,go:noop},
  TrueNestPlatform:{haptic:{tap:noop,select:noop,success:noop,error:noop},setClosingConfirm:noop,confirm:(m,cb)=>cb&&cb(true),openBotLink:noop,openTelegramShare:()=>false,authMode:()=>'telegram',inTelegram:()=>false,keyboardOpen:()=>false},
  TrueNestAPI:api, navigator:{}, scrollTo:noop, scrollBy:noop, setTimeout:setTimeout, clearTimeout:clearTimeout};
global.document={activeElement:null,createElement:mk,querySelector:()=>null,querySelectorAll:()=>[],addEventListener:noop,body:mk()};
function target(name,value,tag){ return {name:name,value:value,tagName:tag.toUpperCase(),type:'text',
  matches:(sel)=>sel.split(',').map(s=>s.trim()).indexOf(tag)>=0, closest:()=>null,
  getAttribute:()=>null, classList:{contains:()=>false,toggle:noop,add:noop,remove:noop}}; }
function pickTarget(attrs){ const t={tagName:'BUTTON',attrs:attrs,
  getAttribute:(a)=>Object.prototype.hasOwnProperty.call(attrs,a)?attrs[a]:null,
  hasAttribute:(a)=>Object.prototype.hasOwnProperty.call(attrs,a),
  matches:(sel)=>Object.keys(attrs).some(a=>sel.indexOf(a)>=0),
  classList:{contains:()=>false,toggle:noop,add:noop,remove:noop}};
  t.closest=(sel)=>Object.keys(attrs).some(a=>sel.indexOf('['+a)>=0)?t:null; return t; }
function fire(type,t){ (host.listeners[type]||[]).concat(body.listeners[type]||[]).forEach(fn=>{ try{fn({target:t,preventDefault:noop,stopPropagation:noop});}catch(e){out.errors.push(String(e&&e.stack||e));} }); }
const wait=(ms)=>new Promise(r=>setTimeout(r,ms||5));
(async()=>{
  let page;
  try{
    vm.runInThisContext(fs.readFileSync(args.ui,'utf8'));
    vm.runInThisContext(fs.readFileSync(args.forms,'utf8'));
    vm.runInThisContext(fs.readFileSync(args.page,'utf8'));
    page=routes[args.route]({el:host,path:args.path,params:args.params||{},query:{},setTitle:noop});
  }catch(e){ out.errors.push(String(e&&e.stack||e)); }
  await wait(60);
  for(const st of (args.steps||[])){
    try{
      if(st.change){ fire('change', target(st.change[0], st.change[1], 'select')); }
      if(st.input){ fire('input', target(st.input[0], st.input[1], 'input')); }
      if(st.click){ fire('click', pickTarget(st.click)); }
      if(st.snap){ out.snaps[st.snap]={html:body.innerHTML+banner.innerHTML+host.innerHTML+Object.keys(extra).map(k=>'<!--'+k+'-->'+extra[k].innerHTML+(extra[k].textContent||'')).join('')}; }
      if(st.submit){ page.buttons().main.onClick(); }
    }catch(e){ out.errors.push(String(e&&e.stack||e)); }
    await wait(st.wait||20);
  }
  console.log(JSON.stringify(out));
})();
'''


def run_form(tmp_path, route, path, api, steps, params=None):
    spec = {"ui": str(V2 / "ui2.js"), "forms": str(V2 / "forms.js"),
            "page": str(V2 / "pages-forms.js"), "route": route, "path": path,
            "params": params or {}, "api": api, "steps": steps}
    arg = Path(tmp_path) / ("node_locform_%d.json" % abs(hash(json.dumps(steps, sort_keys=True))))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(["node", "-e", FORM_DRIVER, str(arg)], capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"sent": [], "snaps": {}, "calls": [],
                "errors": [(proc.stderr or proc.stdout)[-2000:]]}


def select_options(html, name):
    m = re.search(r'<select[^>]*name="' + re.escape(name) + r'"[^>]*>(.*?)</select>', html, re.S)
    if not m:
        return None, None
    inner = m.group(1)
    values = [v for v in re.findall(r'<option value="([^"]*)"', inner) if v != ""]
    sel = re.search(r'<option value="([^"]*)"[^>]*\bselected\b', inner)
    return values, (sel.group(1) if sel else "")


def chip_buttons(html, name):
    """[(data-v, aria-pressed, text)] of a data-chips group."""
    m = re.search(r'data-chips="' + re.escape(name) + r'"[^>]*>(.*?)</div>', html, re.S)
    if not m:
        return None
    return re.findall(r'<button[^>]*data-v="([^"]*)"[^>]*aria-pressed="(true|false)"[^>]*>(.*?)</button>',
                      m.group(1), re.S)


def picks(html, field):
    """[(data-value, inner text)] of suggestion items for one field (attribute order free)."""
    out = []
    for tag in re.finditer(r'<(\w+)([^>]*\bdata-suggest-pick="' + re.escape(field) + r'"[^>]*)>(.*?)</\1>',
                           html, re.S):
        val = re.search(r'\bdata-value="([^"]*)"', tag.group(2))
        out.append((val.group(1) if val else None, re.sub(r"<[^>]+>", "", tag.group(3)).strip()))
    return out


def sent_fields(result):
    calls = [c for c in result.get("sent", []) if c["name"] == "updateListing"]
    assert len(calls) == 1, (result.get("sent"), result.get("errors"))
    return calls[0]["args"][1]
