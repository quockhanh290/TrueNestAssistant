"""Shared harness for the R2WEB acceptance tests (gate round 0, rule G1).

R2WEB = the web propose screen (GET/POST /api/propose/<request>) reads the
client's full criteria: bedroom choices (accepted_bedrooms, studio included),
area choices (accepted_areas), excluded areas (excluded_areas) and ward, the
same way the bot's cross-broker reader db.match.request_matching_listings
does (XB0, 50cc575).

Spec: _spec_r2web.md at the worktree root (copy of
docs/design/matchfix-b2-r2web-2026-10-23.md, part R2WEB).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7): web = tests/parity_helpers.web_call (real HTTP
server on port 0, demo broker); bot side = the shared reader the bot lead and
the bot hold use (db.match.request_matching_listings, feat_match.py:607,
1033); page = ui2.js + pages-more.js run in node with the real payload.
Fresh temporary SQLite file per test (never broker_bot.db).
"""
import json
import os
import subprocess
from pathlib import Path

from core import config
import db
from parity_helpers import web_call

ROOT = Path(__file__).resolve().parents[3]
UI_JS = ROOT / "webapp" / "static" / "v2" / "ui2.js"
PAGES_MORE_JS = ROOT / "webapp" / "static" / "v2" / "pages-more.js"

REQUESTER = 7301   # broker who owns the client and posts the request
RESPONDER = 7302   # broker who proposes listings on the web

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "district": "Hải Châu", "bedrooms": 2, "bathrooms": 1,
    "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        path = os.path.join(str(tmp_path), "r2w_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        self.tmp_path = tmp_path
        db.init_db()
        for uid in (REQUESTER, RESPONDER):
            db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
            db.update_broker(uid, pronoun="anh")
            db.set_tier(uid, "max")

    def listing(self, uid=RESPONDER, **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        return db.create_listing(uid, status="submitted", parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"])

    def request(self, **requirements):
        cid = db.create_client(REQUESTER, name="Lan", requirements=requirements)
        rid = db.create_match_request(REQUESTER, cid, "khách")
        return rid, cid

    def bot_set(self, rid):
        """Listing ids the bot's shared cross-broker reader gives RESPONDER."""
        req = db.get_match_request(rid)
        res = db.match.request_matching_listings(
            req, responder_broker_id=RESPONDER, limit=None)
        return {i["listing"]["id"] for i in res["items"]}

    @staticmethod
    def web(method, path, body=None, uid=RESPONDER):
        return web_call(method, path, body, uid)

    def web_set(self, rid):
        status, view = self.web("GET", f"/api/propose/{rid}")
        assert status == 200, view
        return {row["id"] for row in view.get("listings", [])}, view

    def hold(self, rid):
        status, body = self.web("POST", f"/api/xbroker/{rid}/hold")
        assert status == 200 and body.get("kind") in ("held", "already"), body
        return body


NODE_DRIVER = r'''
const fs=require('fs'),vm=require('vm'),routes={};
const args=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
function el(){return {innerHTML:'',textContent:'',hidden:false,addEventListener:()=>{},querySelectorAll:()=>[],querySelector:()=>null,setAttribute:()=>{},scrollIntoView:()=>{}};}
const body=el(); const host={innerHTML:'',querySelector:()=>body,querySelectorAll:()=>[],addEventListener:()=>{}};
const P=(x)=>Promise.resolve(x);
const api={newKey:()=>'k'};
Object.keys(args.api).forEach(k=>{api[k]=()=>P(args.api[k]);});
const noop=()=>{};
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:noop},
  TrueNestPlatform:{haptic:{tap:noop,select:noop,success:noop,error:noop},openTelegramShare:()=>false},
  TrueNestAPI:api,navigator:{}};
let out={};
try{
  vm.runInThisContext(fs.readFileSync(args.ui,'utf8'));
  vm.runInThisContext(fs.readFileSync(args.page,'utf8'));
  const U=window.TrueNestUI;
  U.load=(e,loader,render,o)=>{loader().then(d=>{e.innerHTML=render(d);if(o&&o.onData)o.onData(d);}).catch(err=>{out.error=String(err&&err.stack||err);});return {reload:noop};};
  routes[args.route]({params:args.params,el:host,setTitle:noop});
}catch(err){out.error=String(err&&err.stack||err);}
setTimeout(()=>{out.html=body.innerHTML;console.log(JSON.stringify(out));},50);
'''


def render_page(tmp_path, route, params, api_payloads):
    spec = {"ui": str(UI_JS), "page": str(PAGES_MORE_JS), "route": route,
            "params": params, "api": api_payloads}
    arg = Path(tmp_path) / "node_args.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    out = subprocess.run(["node", "-e", NODE_DRIVER, str(arg)],
                         capture_output=True, text=True, encoding="utf-8",
                         timeout=60)
    try:
        return json.loads(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"html": "", "error": (out.stderr or out.stdout)[-2000:]}
