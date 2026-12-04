"""BROKERKHO-GROUPS (04/12/2026): lỗi bắt khi thử Telegram Web staging b2e40765 (C:\\tmp\\tgweb-0412\\14, 17).

1. Màn sửa nhóm không có nút «Lưu thay đổi»: nút đáy chỉ vẽ lúc vào màn (nhóm chưa tải), tải xong không ai gọi refreshChrome.
2. Xoá nhóm trả 400: api2.js gửi thân "null" (JSON.stringify(null)) cho DELETE, máy chủ từ chối body_must_be_object.
3. Căn ẩn / Nhóm / Ảnh xem trước chỉ lấy 100 (50) căn đầu: MG nhiều căn thiếu căn. API.listingsAll lấy theo trang tới đủ total.
"""
import json
import pathlib
import re
import subprocess

from brokerkho_harness import P, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
API2 = ROOT / "webapp" / "static" / "v2" / "api2.js"
PAGE = ROOT / "webapp" / "static" / "v3" / "pages-broker-page.js"

_NODE = r"""
const vm=require('vm'), fs=require('fs');
const calls=[]; const TOTAL=Number(process.argv[2]);
const platform={path:()=>'/settings/kho',userLanguage:()=>'vi',authMode:()=>'none',authParams:()=>null,initData:()=>''};
function fakeFetch(url, init){
  calls.push({url:url, method:init.method, body:init.body});
  const u=new URL(url,'http://x'); const off=Number(u.searchParams.get('offset')||0), lim=Number(u.searchParams.get('limit')||50);
  const items=[]; for(let i=off;i<Math.min(off+lim,TOTAL);i++) items.push({id:'L'+i});
  const body=u.pathname==='/api/listings'?{items:items,total:TOTAL,limit:lim,offset:off}:{ok:true};
  return Promise.resolve({ok:true,status:200,text:()=>Promise.resolve(JSON.stringify(body))});
}
const window={TrueNestPlatform:platform,crypto:global.crypto,fetch:fakeFetch,setTimeout:setTimeout};
const ctx={window,fetch:fakeFetch,URLSearchParams,Uint8Array,Promise,console,setTimeout};
vm.createContext(ctx); vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);
const API=ctx.window.TrueNestAPI;
(async()=>{
  await API.deletePageGroup(7);
  await API.deleteZaloQr();
  const all = API.listingsAll ? await API.listingsAll() : null;
  console.log(JSON.stringify({calls:calls, all: all && all.length}));
})().catch(e=>{console.log(JSON.stringify({error:String(e)}));});
"""


def _run_node(total):
    out = subprocess.run(["node", "-e", _NODE, str(API2), str(total)], text=True, encoding="utf-8",
                         capture_output=True, timeout=20, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_delete_group_sends_no_null_body():
    r = _run_node(0)
    dele = [c for c in r["calls"] if c["method"] == "DELETE"]
    assert dele, r
    assert len(dele) == 2, dele
    bad = [c for c in dele if c.get("body") is not None]
    assert not bad, f"DELETE (nhóm, mã QR Zalo) không được gửi thân 'null' (máy chủ trả 400): {bad!r}"


def test_server_rejects_a_null_body_which_is_why_the_client_must_not_send_one(app):
    open_page(app, P)
    status, g, raw, _ = app.call("POST", "/api/broker-page/groups", P, {"title": "Thu"})
    assert status in (200, 201), raw[:200]
    status, _d, _raw, _ = app.call("DELETE", f"/api/broker-page/groups/{g['id']}", P)
    assert status == 200, "xoá nhóm không thân phải được"


def test_listings_all_pages_until_total():
    r = _run_node(250)
    assert r.get("all") == 250, f"API.listingsAll phải lấy đủ 250 căn qua nhiều trang, nhận {r!r}"
    pages = [c["url"] for c in r["calls"] if "/api/listings" in c["url"]]
    assert len(pages) == 3, pages


def test_page_screens_use_listings_all():
    js = PAGE.read_text(encoding="utf-8")
    assert "API.listings(" not in js, "màn trang kho không lấy một trang căn cố định (thiếu căn khi MG > 100 căn)"
    assert js.count("API.listingsAll(") >= 3, "Căn ẩn, Nhóm, Ảnh xem trước đều dùng listingsAll"


def test_group_detail_redraws_the_bottom_button_after_load():
    js = PAGE.read_text(encoding="utf-8")
    block = js[js.index("App.route('/settings/kho/groups/:id'"):js.index("/* ---------------------------------------------------------------- Căn ẩn")]
    assert re.search(r"onData:\s*function\s*\(\)\s*\{\s*App\.refreshChrome\(\)", block), \
        "tải nhóm xong phải gọi App.refreshChrome() để nút «Lưu thay đổi» hiện"
