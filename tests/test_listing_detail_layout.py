"""Contracts for the broker listing-detail layout and score explanation."""
import json
import os
import subprocess
import tempfile
import unittest
import re
from pathlib import Path
from unittest.mock import patch

import config
import db
import schema
from parity_helpers import web_call


ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "webapp" / "static" / "v2" / "pages-listings.js"
UI = ROOT / "webapp" / "static" / "v2" / "ui2.js"


def node_detail(data, *, mutation=""):
    """Render the real private renderer after exporting it in memory only."""
    script = r'''
const fs=require('fs'),vm=require('vm');
global.window={TrueNestApp:{route:function(){},refreshChrome:function(){}},TrueNestAPI:{},TrueNestPlatform:{}};
let u=fs.readFileSync(process.argv[1],'utf8'); if(process.argv[4]==='old-stale-label') u=u.replace('Cần kiểm tra lại', 'Cần cập nhật'); vm.runInThisContext(u);
let s=fs.readFileSync(process.argv[2],'utf8');
if(process.argv[4]==='erase-label') s=s.replace('label: r.label', "label: ''");
if(process.argv[4]==='bad-cost-count') s=s.replace("costRows.length + ' dòng", "99 + ' dòng");
if(process.argv[4]==='no-amenity-chip') s=s.replace('class="tn-am"', 'class="tn-plain"');
if(process.argv[4]==='no-highlight-chip') s=s.replace('tn-tg tn-tg--hl', 'tn-plain');
if(process.argv[4]==='no-muted-tile') s=s.replace("(x.missing ? ' is-missing' : '')", "''");
if(process.argv[4]==='no-client-count') s=s.replace("val:'…'", "val:''");
if(process.argv[4]==='old-field-icons') { s=s.replace("r('map','Khu vực'", "r('building','Khu vực'"); s=s.replace("r('door','Căn số'", "r('building','Căn số'"); s=s.replace("cost('receipt','Phí quản lý'", "cost('building','Phí quản lý'"); }
s=s.replace('})();','window.__renderDetail=renderDetail;window.__qualitySheetHtml=qualitySheetHtml;})();');
vm.runInThisContext(s); console.log(JSON.stringify({detail:window.__renderDetail(JSON.parse(process.argv[3]),{mode:'broker'}), sheet:window.__qualitySheetHtml(JSON.parse(process.argv[3]).quality_rows,JSON.parse(process.argv[3]).quality_score)}));
'''
    result = subprocess.run(["node", "-e", script, str(UI), str(PAGES), json.dumps(data), mutation],
                            check=True, capture_output=True, text=True, encoding="utf-8")
    return json.loads(result.stdout)


def node_route_states():
    """Exercise the actual two routes with a deliberately tiny fake DOM."""
    script = r'''
const fs=require('fs'),vm=require('vm'), routes={}, seen=[];
function el(){return {innerHTML:'',addEventListener:function(){},querySelector:function(){return null;}}}
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:()=>{}},TrueNestPlatform:{authMode:()=> 'none'},TrueNestAPI:{listingClients:()=>Promise.resolve({items:[]})}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
const U=window.TrueNestUI; U.load=(box,loader,render,o)=>{seen.push(o.skeleton); return loader().then(x=>{box.innerHTML=render(x);seen.push(box.innerHTML)},e=>{box.innerHTML=U.errorState(e,o.what);seen.push(box.innerHTML)});};
vm.runInThisContext(fs.readFileSync(process.argv[2],'utf8'));
async function one(route, result){let box=el(), host={querySelector:()=>box}; window.TrueNestAPI.listing=()=>result; window.TrueNestAPI.listingClients=()=>result; routes[route]({params:{id:'tg:1'},el:host}); await Promise.resolve(); await Promise.resolve(); return seen.splice(0);}
async function states(route, empty){return {loading:(await one(route,new Promise(()=>{})))[0],empty:(await one(route,Promise.resolve(empty))).slice(-1)[0],net:(await one(route,Promise.reject({status:0}))).slice(-1)[0],auth:(await one(route,Promise.reject({status:401}))).slice(-1)[0]};}
(async()=>{let bare={id:'tg:1',description:'',quality_rows:[{field:'description',label:'Mô tả',earned:0,max:2,ok:false,reason:'x'}]}; console.log(JSON.stringify({detail:await states('/listings/:id',bare),clients:await states('/listings/:id/clients',{items:[]})}));})();
'''
    out = subprocess.check_output(["node", "-e", script, str(UI), str(PAGES)], text=True, encoding="utf-8")
    return json.loads(out)


def node_matching_result(kind, *, mutation=False):
    """Use a colon ID through the actual detail route's match-count update."""
    script = r'''
const fs=require('fs'),vm=require('vm'),routes={};
let value={removed:false,textContent:'…',remove:function(){this.removed=true}};
let body={innerHTML:'',addEventListener:function(){},querySelectorAll:function(){return []},querySelector:function(s){return s==='[data-match-count]'?value:null;}};
let host={querySelector:function(){return body}};
let kind=process.argv[3], result=kind==='success'?Promise.resolve({count:3,items:[]}):Promise.reject(kind==='tier'?{status:403,data:{error_vi:'Tự động gợi ý tin cho khách cần gói Pro'}}:{status:0});
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:()=>{}},TrueNestPlatform:{},TrueNestAPI:{listing:()=>Promise.resolve({id:'tg:abc123',description:'',quality_rows:[{field:'description',label:'Mô tả',earned:0,max:2,ok:false,reason:'x'}] }),listingClients:()=>result}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8')); let s=fs.readFileSync(process.argv[2],'utf8'); if(process.argv[4]==='old-lookup')s=s.replaceAll("body.querySelector('[data-match-count]')", "body.querySelector('[data-go=\"/listings/' + id + '/clients\"] .tn-row__val')"); vm.runInThisContext(s);
let U=window.TrueNestUI; U.load=(el,loader,render,o)=>loader().then(d=>{el.innerHTML=render(d);o.onData(d)}); routes['/listings/:id']({params:{id:'tg:abc123'},el:host,setTitle:()=>{}}); Promise.resolve().then(()=>Promise.resolve()).then(()=>Promise.resolve()).then(()=>console.log(JSON.stringify(value)));
'''
    out = subprocess.check_output(["node", "-e", script, str(UI), str(PAGES), kind, "old-lookup" if mutation else ""], text=True, encoding="utf-8")
    return json.loads(out)


def node_booking_block(count):
    """Chạy route thật với DOM nhỏ để kiểm block booking 0 và 2 lượt."""
    script = r'''
const fs=require('fs'),vm=require('vm'),routes={};
let booking={hidden:true}, bk={innerHTML:'',addEventListener:()=>{}};
let body={innerHTML:'',addEventListener:()=>{},querySelectorAll:()=>[],querySelector:(s)=>s==='[data-bookings]'?booking:s==='[data-bk]'?bk:null};
let host={querySelector:()=>body}; let n=+process.argv[3];
let listing={id:'tg:abc123',description:'',quality_rows:[{field:'description',label:'Mô tả',earned:0,max:2,ok:false,reason:'x'}],quality_score:0,status:'submitted'};
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:()=>{}},TrueNestPlatform:{},TrueNestAPI:{listing:()=>Promise.resolve(listing),listingClients:()=>Promise.resolve({items:[]}),shareBookings:()=>Promise.resolve({items:Array.from({length:n},(_,i)=>({listing_id:'tg:abc123',name:'Khách '+i}))})}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8')); vm.runInThisContext(fs.readFileSync(process.argv[2],'utf8'));
let U=window.TrueNestUI; U.load=(el,loader,render,o)=>loader().then(d=>{el.innerHTML=render(d);o.onData(d)}); routes['/listings/:id']({params:{id:'tg:abc123'},el:host,setTitle:()=>{}});
Promise.resolve().then(()=>Promise.resolve()).then(()=>Promise.resolve()).then(()=>Promise.resolve()).then(()=>console.log(JSON.stringify({hidden:booking.hidden,html:bk.innerHTML})));
'''
    out = subprocess.check_output(["node", "-e", script, str(UI), str(PAGES), str(count)], text=True, encoding="utf-8")
    return json.loads(out)


def node_amenity_icons(values, *, mutation=False):
    script = r'''
const fs=require('fs'),vm=require('vm'); global.window={}; let s=fs.readFileSync(process.argv[1],'utf8');
if(process.argv[3]==='old-helper') s=s.replace('return ICON[icon](size || 14);', 'return ICON.check(12);');
vm.runInThisContext(s); console.log(JSON.stringify(JSON.parse(process.argv[2]).map(x=>window.TrueNestUI.amenityIcon(x))));
'''
    out = subprocess.check_output(["node", "-e", script, str(UI), json.dumps(values), "old-helper" if mutation else ""], text=True, encoding="utf-8")
    return json.loads(out)


def node_card_amenity_icon():
    script = r'''
const fs=require('fs'),vm=require('vm'); global.window={}; vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
console.log(window.TrueNestUI.listingCard({id:'tg:card',amenities:['wifi'],status:'submitted'}));
'''
    return subprocess.check_output(["node", "-e", script, str(UI)], text=True, encoding="utf-8")


def field_icon(markup, label):
    match = re.search(r'<span class="tn-row__icon"[^>]*>(<svg.*?</svg>)</span><span class="tn-row__lb">' + re.escape(label), markup)
    if not match:
        match = re.search(r'class="tn-spec__it[^>]*>.*?(<svg.*?</svg>)<span>' + re.escape(label) + r'</span>', markup)
    return match.group(1) if match else ""


def detail_field_icons(markup):
    return dict(re.findall(r'data-field="([^"]+)" data-icon="([^"]+)"', markup))


def detail_field_icon_pairs(markup, field):
    return re.findall(r'data-field="' + re.escape(field) + r'" data-icon="([^"]+)"', markup)


class ListingDetailLayout(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "detail.sqlite")
        db.init_db(); self.owner = 92101; db.get_or_create_broker(self.owner, "detail", "Detail")

    def tearDown(self):
        config.DB_PATH = self.old_path; self.tmp.cleanup()

    def test_quality_rows_are_the_single_scoring_explanation(self):
        samples = [
            ({}, 0),
            ({"price_vnd": 12_000_000, "property_type": "apartment",
              "amenities": ["wifi"]}, 3),
            ({"price_vnd": 12_000_000, "property_type": "house",
              "amenities": [str(n) for n in range(8)]}, 4),
        ]
        for parsed, photos in samples:
            score, _ = schema.quality_score(parsed, photos)
            self.assertEqual(score, sum(row["earned"] for row in schema.quality_rows(parsed, photos)))
        # Mutation proof: a scoring implementation that awards every row is
        # observably different without modifying files on disk.
        with patch.object(schema, "_field_score", return_value=(100, True)):
            with self.assertRaises(AssertionError):
                self.assertEqual(schema.quality_score({}, 0)[0], 0)

    def test_detail_source_has_approved_sections_and_no_old_actions(self):
        source = PAGES.read_text(encoding="utf-8")
        for text in ("Khách hợp với căn này", "Tiện ích", "Điểm nổi bật",
                     "Thông tin thêm", "Chi phí hằng tháng", "Khách đặt xem qua link",
                     "Ghi chú riêng", "Điểm AI", "data-act=\"status\""):
            self.assertIn(text, source)
        self.assertNotIn("Làm mới", source[source.index("function renderDetail"):source.index("App.route('/listings/:id',")])
        # Mutation proof: deleting a required marker in memory turns this red.
        with self.assertRaises(AssertionError):
            self.assertIn("Điểm AI", source.replace("Điểm AI", "", 1))

    def test_area_label_is_shared_by_card(self):
        script = r'''const fs=require('fs'),vm=require('vm');global.window={};vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));const u=window.TrueNestUI; console.log(JSON.stringify([u.areaLabel({ward:'Hải Châu'}),u.areaLabel({district:'Sơn Trà'}),u.areaLabel({ward:'Hải Châu',district:'Hải Châu'}),u.areaLabel({})]));'''
        out = subprocess.check_output(["node", "-e", script, str(UI)], text=True, encoding="utf-8")
        self.assertEqual(json.loads(out), ["Hải Châu", "Sơn Trà", "Hải Châu", ""])

    def test_real_render_detail_handles_full_bare_types_tooltip_and_score_sheet(self):
        parsed = {"price_vnd": 12_000_000, "property_type": "apartment", "bedrooms": 2,
                  "bathrooms": 2, "area_m2": 55, "furnishing": "full", "floor_number": 8,
                  "pet_friendly": True, "ward": "An Thượng", "district": "Sơn Trà",
                  "street": "Ngô Thì Sĩ", "building_name": "Ocean", "unit_number": "8A",
                  "balcony_direction": "east", "view": "Biển", "available_from": "2026-11-01",
                  "min_lease_months": 12, "deposit_months": 2, "electricity_price": 3500,
                  "water_price": 20000, "management_fee": 500000, "amenities": ["Wifi", "Hồ bơi", "Bảo vệ 24/7", "kitchen"],
                  "highlights": ["Gần biển", "seaview"], "description": "Đủ trường", "primary_phone": "0905123456"}
        rows = schema.quality_rows(parsed, 3); score = sum(r["earned"] for r in rows)
        full = {**parsed, "id":"tg:full", "quality_rows":rows, "quality_score":score, "status":"submitted", "photo_urls":["/a.jpg"]}
        rendered = node_detail(full)
        for text in ("Căn hộ", "Tầng", "An Thượng", "Điện", "Wifi", "Gần biển", "Tổng điểm", "Còn trống"):
            self.assertIn(text, rendered["detail"] + rendered["sheet"])
        self.assertEqual(sum(rendered["sheet"].count(r["label"]) for r in rows), len(rows))
        self.assertIn(f"{int(score + 0.5)}/100", rendered["sheet"])
        self.assertIn('<div class="tn-subhead">Chi phí hằng tháng</div>', rendered["detail"])
        self.assertNotIn('data-collapse="costs"', rendered["detail"])
        self.assertEqual(rendered["detail"].count('class="tn-am"'), len(parsed["amenities"]))
        self.assertEqual(rendered["detail"].count('tn-tg tn-tg--hl'), len(parsed["highlights"]))
        self.assertIn('data-go="/listings/tg:full/clients"', rendered["detail"])
        self.assertIn('tn-r__v" data-match-count>…</span>', rendered["detail"])
        bare_rows = schema.quality_rows({}, 0)
        bare = node_detail({"id":"tg:bare", "quality_rows":bare_rows, "quality_score":0, "status":"submitted"})
        # webapp/static/v2/pages-listings.js:473 renders broker-only empty values as an add action.
        self.assertIn("+ Chưa có", bare["detail"])
        self.assertNotIn("Không xác định", bare["detail"])
        self.assertIn('<div class="tn-subhead">Chi phí hằng tháng</div>', bare["detail"])
        self.assertIn('tn-fact is-missing', bare["detail"])
        spec_missing = next(r for r in bare_rows if r["field"] == "bedrooms")
        # webapp/static/v2/pages-listings.js:460 keeps quality tips on the "Chưa rõ" spec tiles.
        self.assertIn("+" + str(spec_missing["max"] - spec_missing["earned"]) + " điểm", bare["detail"])
        for kind, expected in (("apartment", "Tầng"), ("house", "Số tầng nhà"), ("room", "Nuôi thú cưng")):
            html = node_detail({"id":"tg:"+kind,"property_type":kind,
                                "quality_rows":schema.quality_rows({"property_type": kind}, 0),
                                "quality_score":0,"status":"submitted"})["detail"]
            self.assertIn(expected, html)
        # Mutation proof: removing the score-row mapper in memory loses every row.
        with self.assertRaises(AssertionError):
            self.assertIn(rows[0]["label"], node_detail(full, mutation="erase-label")["sheet"])
        with self.assertRaises(AssertionError):
            self.assertEqual(node_detail(full, mutation="no-amenity-chip")["detail"].count('class="tn-am"'), len(parsed["amenities"]))
        with self.assertRaises(AssertionError):
            self.assertEqual(node_detail(full, mutation="no-highlight-chip")["detail"].count('tn-tg tn-tg--hl'), len(parsed["highlights"]))
        with self.assertRaises(AssertionError):
            self.assertIn('tn-fact is-missing', node_detail(bare and {"id":"tg:bare", "quality_rows":bare_rows, "quality_score":0, "status":"submitted"}, mutation="no-muted-tile")["detail"])
        with self.assertRaises(AssertionError):
            self.assertIn('tn-row__val">…</span>', node_detail(full, mutation="no-client-count")["detail"])

    def test_stale_detail_status_badge_uses_owner_label(self):
        rows = schema.quality_rows({}, 0)
        stale = node_detail({"id":"tg:stale", "quality_rows":rows, "quality_score":0,
                             "status":"submitted", "needs_refresh":True, "refresh_days":14})["detail"]
        self.assertIn('data-act="status"', stale)
        self.assertIn('Cần kiểm tra lại', stale)
        with self.assertRaises(AssertionError):
            self.assertIn('Cần kiểm tra lại', node_detail({"id":"tg:stale", "quality_rows":rows, "quality_score":0, "status":"submitted", "needs_refresh":True}, mutation="old-stale-label")["detail"])

    def test_matching_client_tier_failure_removes_placeholder(self):
        self.assertEqual(node_matching_result("success")["textContent"], "3 khách")
        self.assertTrue(node_matching_result("tier")["removed"])
        self.assertTrue(node_matching_result("network")["removed"])
        with self.assertRaises(AssertionError):
            self.assertEqual(node_matching_result("success", mutation=True)["textContent"], "3 khách")
        with self.assertRaises(AssertionError):
            self.assertTrue(node_matching_result("tier", mutation=True)["removed"])
        with self.assertRaises(AssertionError):
            self.assertTrue(node_matching_result("network", mutation=True)["removed"])

    def test_booking_block_hides_empty_and_shows_the_real_count(self):
        self.assertTrue(node_booking_block(0)["hidden"])
        two = node_booking_block(2)
        self.assertFalse(two["hidden"])
        self.assertIn("2 lượt", two["html"])

    def test_detail_field_icons_are_unique_except_the_same_field(self):
        parsed = {"id":"tg:icons", "property_type":"apartment", "bedroom_label":"2PN", "bathrooms":2, "area_m2":55, "furnishing":"full", "floor_number":8, "pet_friendly":True, "address":"12 Lê Lợi", "ward":"An Thượng", "building_name":"Ocean", "unit_number":"8A", "balcony_direction":"east", "view":"Biển", "price_vnd":12000000, "available_from":"2026-11-01", "min_lease_months":12, "deposit_months":2, "electricity_price":3500, "water_price":20000, "management_fee":500000, "quality_rows":schema.quality_rows({"property_type":"apartment"}, 0), "quality_score":0, "status":"submitted"}
        html = node_detail(parsed)["detail"]
        fields = ["bedrooms", "bathrooms", "area_m2", "furnishing", "floor_number", "pet_policy", "street", "ward", "building_name", "unit_number", "property_type", "balcony_direction", "view", "price_vnd", "available_from", "min_lease_months", "deposit_months", "electricity_price", "water_price", "management_fee"]
        icons = detail_field_icons(html)
        icons = {field: icons.get(field, "") for field in fields}
        self.assertTrue(all(icons.values()))
        self.assertEqual(icons["pet_policy"], "paw")
        self.assertEqual(detail_field_icon_pairs(html, "pet_policy"), ["paw"])
        self.assertEqual(len(set(icons.values())), len(icons))
        # Mutation proof: reusing the bed icon for the bath fact is observable.
        old = html.replace('data-field="bathrooms" data-icon="bath"', 'data-field="bathrooms" data-icon="bed"')
        with self.assertRaises(AssertionError):
            old_icons = detail_field_icons(old)
            self.assertEqual(len({old_icons[x] for x in fields}), len(icons))

    def test_every_guided_amenity_has_its_own_icon_for_code_and_vietnamese_text(self):
        guided = ["pool", "gym", "parking", "seaview", "cityview", "balcony", "pet", "security", "laundry", "wifi", "kitchen", "ac", "cleaning"]
        text = ["Hồ bơi", "Gym", "Chỗ đậu xe", "View biển", "View thành phố", "Ban công", "Cho pet", "Bảo vệ 24/7", "Máy giặt riêng", "Wifi mạnh", "Bếp đầy đủ", "Điều hoà", "Dọn phòng", "Thang máy"]
        icons = node_amenity_icons(guided)
        text_icons = node_amenity_icons(text)
        generic = node_amenity_icons(["không rõ"])[0]
        self.assertTrue(all(icon != generic for icon in icons + text_icons))
        self.assertEqual(len(set(icons)), len(icons))
        with self.assertRaises(AssertionError):
            self.assertTrue(all(icon != node_amenity_icons(["không rõ"], mutation=True)[0]
                                for icon in node_amenity_icons(guided, mutation=True)))

    def test_detail_chips_are_neutral_14px_and_card_icons_stay_12px(self):
        detail = node_detail({"id":"tg:chips", "description":"x", "amenities":["wifi"], "highlights":["Gần biển"], "quality_rows":[], "quality_score":0, "status":"submitted"})["detail"]
        self.assertIn('<svg width="14" height="14"', detail)
        self.assertIn('<svg width="12" height="12"', node_card_amenity_icon())
        css = (ROOT / "webapp" / "static" / "v2" / "app2.css").read_text(encoding="utf-8")
        rule = re.search(r'\.tn-tagbox \.tn-am,.tn-tagbox \.tn-tg--hl \{([^}]+)\}', css).group(1)
        self.assertIn('min-height:26px', rule)
        self.assertIn('padding:0 10px', rule)
        self.assertIn('font:var(--t-meta)', rule)
        self.assertIn('color-mix(in srgb,var(--c-text) 7%,var(--c-surface))', rule)
        self.assertIn('color:var(--c-text)', rule)
        self.assertNotIn('--c-accent', rule)
        self.assertIn('color:var(--c-muted)', css)
        # Mutation proof: the old helper/default and accent CSS both violate this contract in memory.
        with self.assertRaises(AssertionError):
            self.assertIn('<svg width="14" height="14"', node_amenity_icons(["wifi"], mutation=True)[0])
        with self.assertRaises(AssertionError):
            self.assertNotIn('--c-accent', rule.replace('var(--c-text)', 'var(--c-accent)', 1))

    def test_detail_and_clients_routes_have_all_four_states(self):
        states = node_route_states()
        for page in states.values():
            self.assertIn("Đang tải", page["loading"])
            self.assertIn("Không tải được", page["net"])
            self.assertIn("Phiên đã hết hạn", page["auth"])
        # webapp/static/v2/pages-listings.js:489 renders the empty description with the same add wording.
        self.assertIn("+ Chưa có", states["detail"]["empty"])
        self.assertNotIn("Không xác định", states["detail"]["empty"])
        self.assertIn("Chưa có khách phù hợp", states["clients"]["empty"])
        # Mutation proof: deleting the clients empty title only in memory turns this contract red.
        with self.assertRaises(AssertionError):
            self.assertIn("Chưa có khách phù hợp", PAGES.read_text(encoding="utf-8").replace("Chưa có khách phù hợp", "", 1))

    def test_http_detail_quality_rows_equal_schema_and_bot_score_text(self):
        parsed = {"price_vnd": 10_000_000, "property_type":"house", "primary_phone":"0905123456",
                  "district":"Sơn Trà", "house_floors":2, "alley_info":"Hẻm 3m"}
        lid = db.create_listing(self.owner, parsed=parsed, photo_file_ids=["a", "b"])
        status, detail = web_call("GET", f"/api/listing/{lid}", None, self.owner)
        self.assertEqual(status, 200, detail)
        expected = schema.quality_rows(schema.normalize_parsed(parsed), 2)
        self.assertEqual(detail["quality_rows"], expected)
        self.assertEqual(detail["quality_score"], sum(x["earned"] for x in expected))
        # Mutation proof: replacing the HTTP schema rows in process makes parity red.
        with patch.object(schema, "quality_rows", return_value=[]):
            status, changed = web_call("GET", f"/api/listing/{lid}", None, self.owner)
            with self.assertRaises(AssertionError):
                self.assertEqual(changed["quality_rows"], expected)
