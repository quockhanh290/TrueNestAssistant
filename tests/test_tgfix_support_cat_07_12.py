"""TGFIX 07/12 mục 1: bấm dòng danh mục ở «Tạo yêu cầu hỗ trợ» (/support/new -> /support/new?cat=khac) phải mở form.

Gốc: router.js App.go so `top().path === path` và bỏ qua lời gọi khi chỉ khác ?query, nên bấm chỉ rung, không đổi màn.
Phần 1: router.js thật trong node (lớp nền giả) — cùng path khác query thì dựng màn mới, cùng query thì vẫn bỏ qua.
Phần 2: Chromium 390x844 thật, server.py thật (tĩnh), API giả: bấm dòng «Câu hỏi khác» -> form, «Màn đang mở» = /support/new.
"""
import _layout  # noqa: F401
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"

SCRIPT = r'''
const fs=require('fs'),vm=require('vm');
function node(){return {style:{},children:[],className:'',parentNode:null,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},addEventListener(){},hasAttribute(){return false}}}
let host=node(), mounted=[], urls=[];
global.window={document:{createElement:node,querySelector:()=>null},scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'',reloadStale:()=>{},ICON:{back:()=>''}},
  TrueNestPlatform:{query:()=>({demo:'1',broker_id:'5'}),path:()=>'/support/new',startParam:()=>'',replace:(p)=>urls.push('replace '+p),push:(p)=>urls.push('push '+p),
    replaceQuery:(p,q)=>urls.push('query '+p+' '+JSON.stringify(q)),historyBack:()=>{},onPop:()=>{},setSettings:()=>{},setBack:()=>{},setButtons:()=>({}),
    hasNativeBack:()=>true,haptic:{select:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
let A=window.TrueNestApp;
A.route('/', '', ()=>({}));
A.route('/support/new','Tạo yêu cầu hỗ trợ',(c)=>{mounted.push(c.query.cat||'');return {};});
A.start(host);
JSON.parse(process.argv[2]).forEach(p=>A.go(p));
console.log(JSON.stringify({mounted:mounted, urls:urls}));
'''


def _run(paths):
    out = subprocess.check_output(["node", "-e", SCRIPT, str(V2 / "router.js"), json.dumps(paths)],
                                  text=True, encoding="utf-8", timeout=60)
    return json.loads(out.strip().splitlines()[-1])


def test_same_path_other_query_mounts_a_new_screen():
    res = _run(["/support/new?cat=khac"])
    assert res["mounted"] == ["", "khac"], res            # màn chọn mục (mở bằng ?demo=1&broker_id) rồi form
    assert "push /support/new" in res["urls"] and 'query /support/new {"cat":"khac"}' in res["urls"]


def test_same_path_same_query_is_still_ignored():
    res = _run(["/support/new?cat=khac", "/support/new?cat=khac", "/support/new"])
    assert res["mounted"] == ["", "khac", ""], res        # bấm hai lần không chồng hai form; bỏ ?cat là màn khác


# ------------------------------------------------------------------ trình duyệt thật

@pytest.fixture(scope="module")
def world(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    os.environ["WEBAPP_MIN"] = "0"
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("tgfixcat") / "c.db")
    server.DEV_MODE = True
    db.init_db()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def test_tapping_a_category_row_opens_the_form(world):
    from test_v3fix_post import FAKE_TG
    from db import support
    meta = dict(support.meta(), today={"sent": 0, "limit": 10}, banned=False, broker_id=790883, version="abc12345")
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))

    def api(route):
        path = route.request.url.split("?", 1)[0]
        body = meta if path.endswith("/api/support/meta") else {"name": "Kevin", "address": ""}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        page.goto(world.base + "/v3/support/new?demo=1&broker_id=790883#tgWebAppData=x&tgWebAppVersion=8.0",
                  wait_until="domcontentloaded")
        row = page.wait_for_selector('[data-go="/support/new?cat=khac"]', timeout=10000)
        row.click()
        page.wait_for_selector("#hs-text", timeout=5000)                       # form mở, không còn đứng ở màn chọn mục
        assert "cat=khac" in page.url, page.url
        auto = re.sub(r"\s+", " ", page.inner_text(".view:not([hidden]) .pb-auto"))
        assert "Màn đang mở /support/new" in auto, auto
        assert "Phiên bản abc12345" in auto, auto
        assert not errs, errs
    finally:
        ctx.close()
