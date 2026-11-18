"""App.replace phải tách ?query như App.go (lỗi 17/11: Cần xem "Mở form xác nhận" gọi
App.replace('/listings/tg:5/edit?field=bathrooms') → "Không tìm thấy trang").

Chạy router.js thật trong node với lớp nền giả; đột biến: bỏ splitPathQuery khỏi replace → đỏ.
"""
import json
import subprocess
from pathlib import Path

V2 = Path(__file__).resolve().parents[1] / "webapp" / "static" / "v2"

SCRIPT = r'''
const fs=require('fs'),vm=require('vm');
function node(){return {style:{},children:[],className:'',parentNode:null,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},addEventListener(){},hasAttribute(){return false}}}
let host=node(), mounted=[], urls=[];
global.window={document:{createElement:node,querySelector:()=>null},scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'',reloadStale:()=>{},ICON:{back:()=>''}},
  TrueNestPlatform:{query:()=>({}),path:()=>'/canxem/draft/1',startParam:()=>'',replace:(p)=>urls.push('replace '+p),push:(p)=>urls.push('push '+p),
    replaceQuery:(p,q)=>urls.push('query '+p+' '+JSON.stringify(q)),historyBack:()=>{},onPop:()=>{},setSettings:()=>{},setBack:()=>{},setButtons:()=>({}),
    hasNativeBack:()=>true,haptic:{select:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
let A=window.TrueNestApp;
A.route('/', '', ()=>({}));
A.route('/canxem/:kind/:id','Cần xem',(c)=>{mounted.push(['canxem',c.params]);return {};});
A.route('/listings/:id/edit','Sửa căn',(c)=>{mounted.push(['edit',c.params,c.query]);return {};});
A.notFound(()=>{mounted.push(['notFound']);return {};});
A.start(host);
A.replace(process.argv[2]);
console.log(JSON.stringify({mounted:mounted, urls:urls, current:A.current()}));
'''


def run(path):
    out = subprocess.check_output(["node", "-e", SCRIPT, str(V2 / "router.js"), path],
                                  text=True, encoding="utf-8")
    return json.loads(out.strip().splitlines()[-1])


def test_replace_with_query_mounts_the_edit_form_not_not_found():
    res = run("/listings/tg:5/edit?field=bathrooms")
    last = res["mounted"][-1]
    assert last[0] == "edit", res
    assert last[1] == {"id": "tg:5"}
    assert last[2] == {"field": "bathrooms"}
    assert res["current"] == "/listings/tg:5/edit"
    assert "replace /listings/tg:5/edit" in res["urls"]


def test_replace_without_query_is_unchanged():
    res = run("/listings/tg:5/edit")
    assert res["mounted"][-1][:2] == ["edit", {"id": "tg:5"}], res
    assert not any(u.startswith("query ") for u in res["urls"])
