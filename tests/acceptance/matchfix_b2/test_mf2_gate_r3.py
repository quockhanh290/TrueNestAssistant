"""MATCHFIX B2 gate round 3: bugs found on the round 3 hand-in (rule G1, each reproduced).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail anything here; make these pass in product code, then remove only the xfail line.
The strict xfails are red on an AssertionError on the merged tree d6936a2 + lane round 3
(gate round 3, 23/10). The tests without a mark are guards that are green today and
must stay green (each one turns red under the mutation named in its comment).
"""
import json
import re
import sqlite3
import subprocess
from pathlib import Path

import pytest

import config
import db
from mf2_harness import OWNER, Harness, fold, render_page

V2 = Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2"
PAGES_LISTINGS_JS = V2 / "pages-listings.js"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _node(script, *payload):
    """Sources go through stdin as a JSON list (too long for argv on Windows)."""
    pre = "const __P=JSON.parse(require('fs').readFileSync(0,'utf8'));"
    out = subprocess.run(["node", "-e", pre + script], input=json.dumps(list(payload)),
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr[-1500:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def _src(name):
    return (V2 / name).read_text(encoding="utf-8")


DETAIL_JS = r'''
const vm=require('vm');
global.window={TrueNestApp:{route(){},refreshChrome(){}},TrueNestAPI:{},TrueNestPlatform:{}};
vm.runInThisContext(__P[0]);
vm.runInThisContext(__P[1].replace('})();','window.__renderDetail=renderDetail;})();'));
console.log(JSON.stringify({html:window.__renderDetail(__P[2],{mode:'broker',tier:'pro'})}));
'''

HUB_JS = r'''
const vm=require('vm'); const routes={}; const slots={};
function el(){return {innerHTML:'',querySelector(s){return slots[s]||(slots[s]={innerHTML:'',querySelector:()=>null});}};}
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f,refreshChrome(){}},TrueNestPlatform:{},
  TrueNestAPI:{profile:()=>Promise.resolve({name:'Gate',tier:'pro'}),today:()=>Promise.resolve(__P[2])}};
vm.runInThisContext(__P[0]); vm.runInThisContext(__P[1]);
routes['/']({el:el()});
setTimeout(()=>console.log(JSON.stringify({html:(slots['[data-today]']||{}).innerHTML||''})),50);
'''

# Real router.js; one click on an element that carries the given attributes.
ROUTER_JS = r'''
const vm=require('vm'); const events={}; const mounted=[];
function node(){return {style:{},children:[],className:'',parentNode:null,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},hasAttribute(){return false}}}
const host=node(); host.addEventListener=(k,fn)=>events[k]=fn;
global.window={document:{createElement:node,querySelector:()=>null},scrollTo:()=>{},setTimeout:(f)=>f(),
  getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'<header>'+t+'</header>',reloadStale:()=>{},ICON:{back:()=>''}},
  TrueNestPlatform:{query:()=>({}),path:()=>'/',startParam:()=>'',replace:()=>{},push:()=>{},historyBack:()=>{},
    onPop:()=>{},setSettings:()=>{},setBack:()=>{},setButtons:()=>({}),hasNativeBack:()=>true,
    haptic:{select:()=>{},tap:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(__P[0]);
const A=window.TrueNestApp;
A.route('/', '', ()=>({}));
A.route('/listings/:id', 'Chi tiết', (ctx)=>{mounted.push({route:'detail',params:ctx.params,query:ctx.query});return {};});
A.route('/listings/:id/edit', 'Sửa căn', (ctx)=>{mounted.push({route:'edit',params:ctx.params,query:ctx.query});return {};});
A.notFound((ctx)=>{mounted.push({route:'notfound',path:ctx.path});return {};});
A.start(host);
const attrs=__P[1];
const target={attrs, getAttribute(k){return k in attrs?attrs[k]:null},
  closest(sel){const m=/^\[([a-z-]+)\]$/.exec(sel);return m&&(m[1] in attrs)?this:null}};
events.click({target, preventDefault(){}, metaKey:false, ctrlKey:false, shiftKey:false, button:0});
console.log(JSON.stringify({mounted}));
'''


def _tag_attrs(html, text):
    """Attributes of the <a> or <button> whose own text is `text`."""
    for m in re.finditer(r"<(a|button)\b([^>]*)>([^<]*)</\1>", html):
        if m.group(3).strip() == text:
            return dict(re.findall(r'([a-z-]+)="([^"]*)"', m.group(2)))
    return None


def _tap_in_router(attrs):
    return _node(ROUTER_JS, _src("router.js"), attrs)["mounted"]


def _assert_opens_edit_at(mounted, lid, field):
    last = mounted[-1]
    assert last["route"] == "edit", mounted
    assert last["params"].get("id") == lid, mounted
    assert (last.get("query") or {}).get("field") == field, mounted


def _detail_payload(h, lid):
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200, body
    return body


def test_gate_r3_detail_banner_bo_sung_opens_the_edit_form_at_the_field(h):
    # pages-listings.js renders data-go="/listings/<id>/edit?field=deposit_months"; router.js
    # App.go matches routes on the whole string, so the query makes it "Không tìm thấy trang
    # này" (gate screenshot 390px, 23/10). The tap must open the edit form with field.
    lid = h.listing(drop=("deposit_months",))
    html = _node(DETAIL_JS, _src("ui2.js"), _src("pages-listings.js"), _detail_payload(h, lid))["html"]
    attrs = _tag_attrs(html, "Bổ sung")
    assert attrs, html[:1500]
    _assert_opens_edit_at(_tap_in_router(attrs), lid, "deposit_months")


def test_gate_r3_hub_today_missing_info_line_opens_the_edit_form_at_the_field(h):
    # db/today.py target "/listings/<id>/edit?field=<code>" (pinned by test_mf2_missing_info.py)
    # goes through UI.row({to}) -> data-go -> the same 404 page in the mini app hub.
    lid = h.listing(drop=("deposit_months",))
    status, today = h.web("GET", "/api/today")
    assert status == 200, today
    assert any(i.get("kind") == "missing_info" for i in today.get("today_items") or []), today
    html = _node(HUB_JS, _src("ui2.js"), _src("pages-hub.js"), today)["html"]
    rows = [dict(re.findall(r'([a-z-]+)="([^"]*)"', raw))
            for _, raw, inner in re.findall(r"<(a|button)\b([^>]*)>(.*?)</\1>", html, flags=re.S)
            if "thieu thong tin" in fold(inner)]
    assert len(rows) == 1, html[:1500]
    attrs = rows[0]
    _assert_opens_edit_at(_tap_in_router(attrs), lid, "deposit_months")


def test_gate_r3_router_guard_plain_paths_still_route(h):
    # Guard, green today: a plain data-go path keeps working after the router fix.
    mounted = _tap_in_router({"data-go": "/listings/tg%3Aabc/edit"})
    assert mounted[-1]["route"] == "edit" and mounted[-1]["params"]["id"] == "tg:abc", mounted
    mounted = _tap_in_router({"data-edit-path": "/listings/tg:abc/edit", "data-edit-field": "pet_policy"})
    _assert_opens_edit_at(mounted, "tg:abc", "pet_policy")


def test_gate_r3_web_listing_clients_page_shows_the_same_notes_as_the_bot(h, tmp_path):
    # Owner 23/10: the over-budget note shows on "căn hợp khách nào", bot = web. The bot screen
    # (lclients) and /api/listing/<id>/clients carry it, but the mini app page
    # /listings/:id/clients (pages-listings.js) prints only name, urgency and score.
    lid = h.listing(price_vnd=5_400_000, pet_policy="not_allowed", pet_friendly=False)
    cid = h.client(name="Tam", max_price=5_000_000, budget_approx=True, bedrooms=2,
                   district="Sơn Trà", pets="có mèo")
    status, body = h.web("GET", f"/api/listing/{lid}/clients")
    assert status == 200, body
    item = [i for i in body["items"] if i.get("id") == cid][0]
    assert item.get("over_budget_note") and item.get("pet_note"), item
    bot_text = fold(h.texts(h.tap(OWNER, f"lclients:{lid}")))
    assert fold(item["over_budget_note"]) in bot_text and fold(item["pet_note"]) in bot_text
    page = render_page(tmp_path, "/listings/:id/clients", {"id": lid},
                       {"listingClients": body}, page=PAGES_LISTINGS_JS)
    assert not page.get("error"), page.get("error")
    html = fold(page["html"])
    assert "tam" in html, page["html"][:800]
    assert fold(item["over_budget_note"]) in html, page["html"][:1500]
    assert fold(item["pet_note"]) in html, page["html"][:1500]


def test_gate_r3_detail_banner_lists_missing_labels_and_none_when_complete(h):
    # Guard, green today: removing the banner in pages-listings.js renderDetail (gate mutation
    # M11, round 3) survived every test.
    # PETLEGACY owner ruling 23/10: a stored legacy pet_friendly bool counts as a pet policy on
    # read surfaces, so the row drops pet_friendly too to keep the pet field missing.
    lid = h.listing(drop=("deposit_months", "pet_policy", "pet_friendly"))
    d = _detail_payload(h, lid)
    labels = [m["label"] for m in d.get("missing_required") or []]
    assert len(labels) == 2, d.get("missing_required")
    html = _node(DETAIL_JS, _src("ui2.js"), _src("pages-listings.js"), d)["html"]
    assert "Thiếu thông tin" in html, html[:1500]
    for label in labels:
        assert label in html, (label, html[:1500])
    full = _detail_payload(h, h.listing())
    assert full.get("missing_required") == [], full.get("missing_required")
    html_full = _node(DETAIL_JS, _src("ui2.js"), _src("pages-listings.js"), full)["html"]
    assert "Thiếu thông tin" not in html_full


@pytest.mark.real_init_db
def test_gate_r3_old_clients_table_gets_the_budget_approx_column(monkeypatch, tmp_path):
    # Guard, green today. Round 1 item 9 / round 2 item 12: removing the budget_approx ALTER in
    # db/core._migrate_clients alone must turn a test red. tests/test_matchfix_b2_round3.py stays
    # green under that mutation (gate M9): _decode_client returns False for a missing column too.
    path = str(tmp_path / "old-clients.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE clients (id TEXT PRIMARY KEY, broker_id INTEGER, name TEXT,"
                     " phone TEXT, status TEXT, budget_min REAL, budget_max REAL, bedrooms REAL,"
                     " district TEXT, ward TEXT, property_type TEXT, requirements_raw TEXT,"
                     " notes TEXT, created_at REAL, updated_at REAL)")
        conn.execute("INSERT INTO clients (id, broker_id, name, status) VALUES ('cli:old', 1, 'Old', 'new')")
        conn.commit()
    db.init_db()
    with sqlite3.connect(path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
    assert "budget_approx" in cols, sorted(cols)
    assert db.get_client("cli:old")["budget_approx"] is False
    db.update_client("cli:old", budget_max=5_000_000, budget_approx=True)
    assert db.get_client("cli:old")["budget_approx"] is True
