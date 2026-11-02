"""DETAILFIX: detail page tooltip rows, electricity/water units, 2-line spec tiles, amenity chip labels.

Set DETAILFIX_BASE=<git rev> to run the same tests against the sources of that revision
(read with `git show`, nothing on disk is touched) to prove they are red before the fix.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
V2 = "webapp/static/v2/"
BASE = os.environ.get("DETAILFIX_BASE")


def src(name):
    if BASE:
        return subprocess.check_output(["git", "show", f"{BASE}:{V2}{name}"], cwd=ROOT, text=True, encoding="utf-8")
    return (ROOT / V2 / name).read_text(encoding="utf-8")


def node(script, *args):
    """Payload goes through stdin as a JSON list (sources are too long for argv on Windows)."""
    pre = "const __P=JSON.parse(require(\"fs\").readFileSync(0,\"utf8\"));"
    return subprocess.run(["node", "-e", pre + script], input=json.dumps(list(args)), check=True, capture_output=True, text=True, encoding="utf-8").stdout


DETAIL = r'''
const vm=require('vm');
global.window={TrueNestApp:{route(){},refreshChrome(){}},TrueNestAPI:{},TrueNestPlatform:{}};
vm.runInThisContext(__P[0]);
let s=__P[1].replace('})();','window.__renderDetail=renderDetail;})();');
vm.runInThisContext(s);
const data=__P[2], U=window.TrueNestUI;
console.log(JSON.stringify({detail:window.__renderDetail(data,{mode:'broker',tier:'pro'}),
  navTo:U.row({to:'/x',label:'a'}), navBtn:U.row({btn:'data-x',label:'a'}), tip:U.row({tip:'data-tip="t"',label:'a',val:'v'})}));
'''


def render(data):
    out = node(DETAIL, src("ui2.js"), src("pages-listings.js"), data)
    return json.loads(out)


def quality(*fields):
    return [{"field": f, "label": f, "earned": 0, "max": 2, "ok": False, "reason": "x"} for f in fields]


def bare():
    return {"id": "tg:1", "description": "", "property_type": "apartment", "labels": {},
            "quality_rows": quality("electricity_price", "water_price", "management_fee", "street", "view", "description")}


def test_missing_detail_rows_navigate_and_ui_tip_helper_stays_available():
    got = render(bare())
    links = [m for m in re.findall(r'<button[^>]*class="tn-row[^"]*"[^>]*data-field="[^"]+"[^>]*>.*?</button>', got["detail"], re.S)]
    # webapp/static/v2/pages-listings.js:473 sends every broker-only missing row to its edit field.
    assert len(links) >= 3, "detail should render several add-information links"
    for link in links:
        assert "+ Chưa có" in link and 'data-edit-path="/listings/' in link and 'data-edit-field="' in link, link[:300]
        assert "tn-row__chev" in link, link[:300]
    # real navigation rows are unchanged
    assert "tn-row__chev" in got["navTo"]
    assert "tn-row__chev" in got["navBtn"]
    assert "tn-row__chev" in got["detail"]          # the 'Khách hợp với căn này' row still has its arrow
    # webapp/static/v2/ui2.js:504 keeps the shared tooltip-only row helper for spec tiles/other callers.
    assert "tn-row__chev" not in got["tip"] and "tn-row--tip" in got["tip"]


def test_electricity_and_water_price_show_the_unit_from_the_code_table():
    d = bare()
    d.update(electricity_price=3500, water_price=100000, management_fee=200000,
             labels={"electricity_unit": "đ/kWh", "water_unit": "đ/người/tháng"})
    html = render(d)["detail"]
    assert "3.500đ/kWh" in html
    assert "100.000đ/người/tháng" in html
    assert ">200.000đ<" in html           # management fee has no unit


def test_non_currency_unit_is_joined_after_the_price():
    d = bare()
    d.update(electricity_price=3500, labels={"electricity_unit": "Theo người"})
    assert "3.500đ · Theo người" in render(d)["detail"]


def edit_section(title):
    text = src("pages-forms.js")
    body = text[text.index("function listingEditSections"):text.index("var LISTING_NUMS")]
    chunk = body.split("{ title: '")
    for c in chunk[1:]:
        if c.startswith(title + "'"):
            return re.findall(r"name: '(\w+)'", c)
    raise AssertionError("section not found: " + title)


def test_unit_fields_sit_right_after_their_price_in_the_cost_group():
    names = edit_section("Giá và phí")
    assert names[names.index("electricity_price") + 1] == "electricity_unit"
    assert names[names.index("water_price") + 1] == "water_unit"
    terms = edit_section("Điều kiện thuê")
    assert "electricity_unit" not in terms and "water_unit" not in terms


CHIP = r'''
const fs=require('fs'), vm=require('vm');
function node(attrs){return {getAttribute(k){return attrs[k]==null?null:attrs[k]},closest(sel){return sel==='[data-tag-add]'?this:null}}}
function element(){let l={},html='',body={innerHTML:''};return {body,listeners:l,set innerHTML(v){html=v},get innerHTML(){return html},
 querySelector(sel){if(sel==='[data-banner]')return {innerHTML:''};if(sel==='[data-body]')return body;return null},querySelectorAll(){return []},
 addEventListener(t,f){(l[t]||(l[t]=[])).push(f)}}}
const window={TrueNestUI:{ICON:{},esc:s=>String(s).replace(/&/g,'&amp;'),sec:s=>s,chip:(s,o)=>'<chip '+((o&&o.attrs)||'')+'>'+s+'</chip>'},
 TrueNestAPI:{newKey:()=>'key'},TrueNestApp:{current:()=>'',refreshChrome(){}},
 TrueNestPlatform:{setClosingConfirm(){},haptic:{select(){},tap(){},error(){},success(){}}}};
vm.runInNewContext(__P[0],{window});
let saved; const el=element();
const api=window.TrueNestForms.create({el,path:'/a',query:{}},{sections:[{fields:[{name:'amenities',label:'Tiện ích',type:'tag_list',suggestions:()=>[['seaview','View biển'],['pool','Hồ bơi']]}]}],
 values:{amenities:['seaview']},mainText:'Lưu',build:v=>(saved=JSON.parse(JSON.stringify(v)),{}),send:()=>Promise.resolve({}),renderDone:()=>''});
const first=el.body.innerHTML;
el.listeners.click.forEach(f=>f({target:node({'data-tag-add':'amenities','data-tag-value':'pool'})}));
const second=el.body.innerHTML;
api.buttons().main.onClick();
console.log(JSON.stringify({first,second,saved:saved.amenities}));
'''


def test_chosen_amenity_chip_shows_the_label_but_sends_the_code():
    got = json.loads(node(CHIP, src("forms.js")))
    chosen = re.search(r'<chip [^>]*data-tag-remove="seaview"[^>]*>(.*?)</chip>', got["first"])
    assert chosen and chosen.group(1) == "View biển"
    added = re.search(r'<chip [^>]*data-tag-remove="pool"[^>]*>(.*?)</chip>', got["second"])
    assert added and added.group(1) == "Hồ bơi"
    assert got["saved"] == ["seaview", "pool"]


# FURN-UI gate ruling 24/10 (G2): the page now draws labels.furnishing sent by the server
# (listing_labels.fields), so this hand-written detail object carries it like the real API
# reply; fixture residue, not a design rule, and the 6-tile expectation stays.
SPEC_JS = r'''
const vm=require('vm');
global.window={TrueNestApp:{route(){},refreshChrome(){}},TrueNestAPI:{},TrueNestPlatform:{}};
vm.runInThisContext(__P[0]);
vm.runInThisContext(__P[1].replace('})();','window.__r=renderDetail;})();'));
const d={id:'tg:1',property_type:'apartment',bedrooms:2,bedroom_label:'2 PN',bathrooms:2,area_m2:80,furnishing:'full',floor_number:12,labels:{pet_policy:'Cho phép',furnishing:'Đầy đủ'},quality_rows:[{field:'description',label:'Mô tả',earned:0,max:2,ok:false,reason:'x'}]};
const h=window.__r(d,{mode:'broker',tier:'pro'});
const a=h.indexOf('<div class="tn-spec'); const b=h.indexOf('</button></div>',a)+15;
console.log(h.slice(a,b));
'''


def test_spec_tiles_are_two_lines_icon_with_number_then_label():
    sync = pytest.importorskip("playwright.sync_api")
    markup = node(SPEC_JS, src("ui2.js"), src("pages-listings.js"))
    css = (ROOT / V2 / "tokens.css").read_text(encoding="utf-8") + src("app2.css")
    page_html = "<html><head><style>" + css + "</style></head><body style='width:390px;margin:0;padding:0 16px;box-sizing:border-box'>" + markup + "</body></html>"
    with sync.sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 800})
        page.set_content(page_html)
        rows = page.evaluate("""() => [...document.querySelectorAll('.tn-spec__it')].map(it => {
          const r = x => x.getBoundingClientRect(), t = r(it.querySelector('.tn-tile')), b = r(it.querySelector('b')),
            l = r([...it.children].find(c => c.tagName === 'SPAN' && !c.classList.contains('tn-tile')));
          return {h: r(it).height, sameRow: Math.abs((t.top + t.bottom) / 2 - (b.top + b.bottom) / 2) <= 3, labelBelow: l.top >= t.bottom - 1, lines: new Set([Math.round(t.top), Math.round(l.top)]).size};
        })""")
        browser.close()
    assert len(rows) == 6
    for r in rows:
        assert r["sameRow"] and r["labelBelow"], rows
    print("spec heights", [round(r["h"]) for r in rows])
