"""RENTSPEED 09/12 - kiem mini app moi gioi tieng Anh sau khi bo the preload JS moi gioi khoi head.

Rui ro: moi gioi chon English ma i18n-en.js khong nap -> chu Viet. Hai tang:
(1) doc index.html: i18n-en.js co trong danh sach script, dung truoc ui2.js, nam trong BROKER_ONLY, khong preload trong head;
(2) trinh duyet that (Playwright + may chu dev that): moi gioi English thay chu Anh o trang chinh, tep tai dung 1 lan;
    man khach khong tai tep nay.
"""
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)


def _index():
    return (V3 / "index.html").read_text(encoding="utf-8")


def _script_srcs(html):
    return re.findall(r'<script type="application/x-truenest-script" src="([^"]+)"', html)


def test_i18n_en_is_loaded_before_ui2_and_is_broker_only():
    html = _index()
    names = [u.split("?")[0].split("/")[-1] for u in _script_srcs(html)]
    assert names.count("i18n-en.js") == 1
    assert names.index("i18n-en.js") < names.index("ui2.js")
    m = re.search(r"var BROKER_ONLY = \[(.*?)\];", html, re.S)
    assert "'i18n-en'" in m.group(1)
    head = html.split("</head>", 1)[0]
    assert "i18n-en" not in head, "preload moi gioi chi duoc them bang JS sau chooseSet, khong nam trong head tinh"
    # khach: moi tep BROKER_ONLY (gom i18n-en) bi bo qua qua skip[name]
    assert re.search(r"if \(renter\) \{ renterMode = true; skip\[name\] = true; return; \}", html)


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def dev_server(tmp_path):
    port = _free_port()
    env = dict(os.environ, BOT_DB_PATH=str(tmp_path / "en_loader.db"), WEBAPP_DEV="1", WEBAPP_PORT=str(port),
               GROUPGATE_ENABLED="0", PYTHONIOENCODING="utf-8")
    code = ("import db; db.init_db(); db.get_or_create_broker(555001, 'Alex Tran'); "
            "db.update_broker(555001, status='approved', name='Alex Tran', phone='0900000101')")
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, check=True, timeout=60)
    proc = subprocess.Popen([sys.executable, "-m", "webapp.server"], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % port
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/v3/?demo=1&broker_id=555001", timeout=2).read(1)
                break
            except Exception:
                time.sleep(0.5)
        else:
            pytest.fail("may chu dev khong len")
        yield base
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            br = p.chromium.launch()
        except Exception as exc:  # chua cai trinh duyet
            pytest.skip("khong mo duoc chromium: %s" % exc)
        yield br
        br.close()


@pytest.mark.timeout(120)
def test_english_broker_home_is_english_and_table_loaded_once(dev_server, browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("localStorage.setItem('tn3.lang','en')")
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(dev_server + "/v3/?demo=1&broker_id=555001")
    page.wait_for_selector("section.view .tn-page", timeout=45000)
    page.wait_for_function("document.body.innerText.indexOf('Settings') >= 0 || /Cài đặt/.test(document.body.innerText)", timeout=45000)
    assert page.evaluate("!!window.TrueNestI18nEN")
    assert sum(1 for u in reqs if "/static/v3/i18n-en.js" in u) == 1, [u for u in reqs if "i18n-en" in u]
    text = page.evaluate("document.body.innerText")
    assert "Manage" in text and "Viewings" in text and "Settings" in text, text
    assert not VI.search(text), [ln for ln in text.split("\n") if VI.search(ln)]
    ctx.close()


@pytest.mark.timeout(120)
def test_renter_page_does_not_load_the_english_table(dev_server, browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("localStorage.setItem('tn3.lang','en')")
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(dev_server + "/v3/offers?demo=1&broker_id=555001")
    page.wait_for_timeout(6000)
    assert not [u for u in reqs if "i18n-en" in u], [u for u in reqs if "i18n-en" in u]
    assert any("/static/v2/ui2.js" in u for u in reqs)   # co tai ma dung chung -> phep do co nghia
    ctx.close()
