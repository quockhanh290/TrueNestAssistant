"""FREE403: trang chi tiết không gọi matching cho môi giới Free."""
import json
import subprocess
import unittest
from pathlib import Path

import db
from test_backend_hardening import HTTPCase, A


ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "webapp" / "static" / "v2" / "ui2.js"
PAGES = ROOT / "webapp" / "static" / "v2" / "pages-listings.js"


def detail_load(tier):
    """Chạy route thật với DOM tối thiểu, đồng thời đếm request clients."""
    script = r'''
const fs=require('fs'),vm=require('vm'),routes={};
let body={innerHTML:'',addEventListener:()=>{},querySelectorAll:()=>[],querySelector:()=>null};
let match={innerHTML:'',addEventListener:()=>{}}, host={querySelector:()=>body}, matchHost={querySelector:()=>match}, clients=0;
let listing={id:'tg:free403',description:'',quality_rows:[{field:'description',label:'Mô tả',earned:0,max:2,ok:false,reason:'x'}],quality_score:0,status:'submitted'};
global.window={TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:()=>{}},TrueNestPlatform:{},TrueNestAPI:{listing:()=>Promise.resolve(listing),profile:()=>Promise.resolve({tier:process.argv[3]}),listingClients:()=>{clients++;return Promise.resolve({count:1,items:[{id:'c1',name:'Lan'}]});},shareBookings:()=>Promise.resolve({items:[]})}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8')); vm.runInThisContext(fs.readFileSync(process.argv[2],'utf8'));
let U=window.TrueNestUI; U.load=(el,loader,render,o)=>loader().then(d=>{el.innerHTML=render(d);if(o.onData)o.onData(d)});
routes['/listings/:id']({params:{id:'tg:free403'},el:host,setTitle:()=>{}});
Promise.resolve().then(()=>Promise.resolve()).then(()=>Promise.resolve()).then(()=>Promise.resolve()).then(()=>{
  let detailClients=clients;
  routes['/listings/:id/clients']({params:{id:'tg:free403'},el:matchHost});
  return Promise.resolve().then(()=>Promise.resolve()).then(()=>console.log(JSON.stringify({detailClients,html:body.innerHTML,match:match.innerHTML})));
});
'''
    out = subprocess.check_output(["node", "-e", script, str(UI), str(PAGES), tier],
                                  text=True, encoding="utf-8")
    return json.loads(out)


class TestFreeListingDetail(unittest.TestCase):
    def test_free_detail_shows_pro_line_without_clients_request(self):
        result = detail_load("free")
        self.assertEqual(result["detailClients"], 0)
        self.assertIn("Khách hợp với căn này", result["html"])
        self.assertIn('data-go="/listings/tg%3Afree403/clients"', result["html"])

    def test_pro_detail_keeps_clients_request_and_shows_matching_list(self):
        result = detail_load("pro")
        self.assertEqual(result["detailClients"], 1)
        self.assertIn('data-go="/listings/tg%3Afree403/clients"', result["html"])
        self.assertIn("Lan", result["match"])


class TestFreeListingClientsServerGate(HTTPCase):
    def test_free_server_still_refuses_listing_clients(self):
        ids = self.world()
        db.update_broker(A, tier="free")
        status, body = self.req("GET", f"/api/listing/{ids[A]['listing']}/clients")
        self.assertEqual(status, 200, body)
        self.assertIsInstance(body.get("items"), list)
