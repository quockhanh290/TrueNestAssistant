"""ACCEPTANCE CXBACK (Khanh 27/11, sau khi thử link cầu BRIDGELINK trên Telegram Web) — viết trước code, người code không sửa.

1. Mở chi tiết Cần xem bằng link startapp (cx_h_/cx_s_/cx_d_/cx_u_...) thì ngăn xếp chỉ có một trang; BackButton đang về
   thẳng trang chính. Phải về danh sách Cần xem (/canxem); từ danh sách bấm Back mới về trang chính.
2. Màn ảnh chờ ghép (v3 pages-canxem.js, kind stray) in "Bài gần nhất cách 746 giây." / "sau bài 45 giây": phải đổi
   sang phút/giờ ("cách 12 phút"). Mini app môi giới chỉ có tiếng Việt (không có lớp dịch), nên chỉ một ngôn ngữ.
Chạy hàm thật bằng node: router.js khởi động với startParam, rồi gọi App.back(); gapText trích từ pages-canxem.js.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ROUTER = ROOT / "webapp" / "static" / "v2" / "router.js"
CANXEM3 = ROOT / "webapp" / "static" / "v3" / "pages-canxem.js"
H16, H12 = "5b4e8ac5f2cc423d", "0c053e2045a4"

SCRIPT = r'''
const fs=require('fs'),vm=require('vm');
function node(){return {style:{},children:[],className:'',parentNode:null,hidden:false,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertBefore(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},addEventListener(){},hasAttribute(){return false}}}
let host=node(), log=[];
global.window={document:{createElement:node,querySelector:()=>null,querySelectorAll:()=>[]},scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'',reloadStale:()=>{},ICON:{back:()=>''}},
  TrueNestPlatform:{query:()=>({}),path:()=>process.argv[3]||'/',startParam:()=>process.argv[2]||'',
    replace:(p)=>log.push(['replace',p]),push:(p)=>log.push(['push',p]),replaceQuery:()=>{},historyBack:()=>log.push(['historyBack']),
    onPop:()=>{},setSettings:()=>{},setBack:()=>{},setButtons:()=>({}),hasNativeBack:()=>true,haptic:{select:()=>{},tap:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
let A=window.TrueNestApp;
A.route('/', '', ()=>{log.push(['mount','/']);return {};});
A.route('/canxem', '', ()=>{log.push(['mount','/canxem']);return {};});
A.route('/canxem/:kind/:id', '', (c)=>{log.push(['mount','/canxem/'+c.params.kind+'/'+c.params.id]);return {};});
A.route('/listings/:id', '', (c)=>{log.push(['mount','/listings/'+c.params.id]);return {};});
A.notFound(()=>{log.push(['notFound']);return {};});
A.start(host);
const backs=+(process.argv[4]||0);
for(let i=0;i<backs;i++){log.push(['back']);A.back();}
console.log(JSON.stringify(log));
'''


def _run(start_param="", path="/", backs=0):
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    out = subprocess.run([node, "-e", SCRIPT, str(ROUTER), start_param, path, str(backs)],
                         capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def _mounts_after_back(log):
    i = log.index(["back"])
    return [e[1] for e in log[i:] if e[0] == "mount"]


@pytest.mark.parametrize("code,detail", [
    (f"cx_h_{H16}", f"/canxem/hold/pd:{H16}"),
    (f"cx_s_{H16}", f"/canxem/stray/ph:{H16}"),
    (f"cx_d_{H12}", f"/canxem/draft/tg:{H12}"),
    (f"cx_u_{H12}", f"/canxem/dup/{H12}"),
])
def test_back_from_a_startapp_detail_lands_on_the_canxem_list(code, detail):
    log = _run(code, "/", backs=1)
    first = [e[1] for e in log if e[0] == "mount"][0]
    assert first == detail, ("tiền đề: link mở thẳng chi tiết", log)
    assert _mounts_after_back(log) == ["/canxem"], ("Back từ chi tiết phải về danh sách Cần xem", log)
    assert ["replace", "/canxem"] in log[log.index(["back"]):], ("URL phải đổi thành /canxem (thay, không thêm)", log)


def test_second_back_from_the_list_goes_to_the_hub():
    log = _run(f"cx_h_{H16}", "/", backs=2)
    backs = [i for i, e in enumerate(log) if e == ["back"]]
    after_second = [e[1] for e in log[backs[1]:] if e[0] == "mount"]
    assert after_second == ["/"], ("Back lần hai (từ danh sách) về trang chính", log)


def test_a_detail_url_opened_directly_also_backs_to_the_list():
    assert _mounts_after_back(_run("", f"/canxem/stray/ph:{H16}", backs=1)) == ["/canxem"]


def test_the_canxem_list_itself_and_other_pages_still_back_to_the_hub():
    assert _mounts_after_back(_run("cx", "/", backs=1)) == ["/"], "danh sách Cần xem mở bằng link: Back về trang chính"
    assert _mounts_after_back(_run(f"l_{H12}", "/", backs=1)) == ["/"], "chi tiết căn mở bằng link: giữ như cũ"


# ------------------------------------------------------------------ khoảng cách giữa ảnh và bài: phút/giờ, không giây thô
def _fn(src, name):
    start = src.index("function " + name + "(")
    depth, i = 0, src.index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        if depth == 0:
            return src[start:i + 1]
        i += 1


def _gap(values):
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    stub = "function T(s, o) { return s.replace(/\\{(\\w+)\\}/g, (m, k) => o[k]); }\n"
    js = stub + _fn(CANXEM3.read_text(encoding="utf-8"), "gapText") + \
        "\nconsole.log(JSON.stringify(" + json.dumps(values) + ".map(gapText)));"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return dict(zip(values, json.loads(out.stdout)))


def test_gap_text_reads_in_minutes_and_hours():
    got = _gap([0, 45, 59, 60, 746, 600, 3599, 3600, 5400, 7200, 86400, 200000])
    assert got == {
        0: "dưới 1 phút", 45: "dưới 1 phút", 59: "dưới 1 phút",
        60: "1 phút", 746: "12 phút", 600: "10 phút", 3599: "59 phút",
        3600: "1 giờ", 5400: "1 giờ 30 phút", 7200: "2 giờ",
        86400: "1 ngày", 200000: "2 ngày",
    }, got


def test_stray_hint_no_longer_prints_raw_seconds():
    src = CANXEM3.read_text(encoding="utf-8")
    assert not re.search(r"gap_s\s*\+\s*'\s*giây", src), "còn chỗ nối gap_s với chữ 'giây'"
    assert re.search(r"T\(\s*'Bài gần nhất cách \{gap\}\.'\s*,\s*\{\s*gap:\s*gapText\(\s*d\.no_suggest_reason\.nearest_gap_s\s*\)", src)
    assert re.search(r"T\(\s*'Bot gợi ý sẵn · sau bài \{gap\}'\s*,\s*\{\s*gap:\s*gapText\(\s*d\.suggest\.gap_s\s*\)", src)
