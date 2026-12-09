"""MANCHO 09/12 - man cho moi cua mini app v3 (moi gioi + khach): logo TrueNest tu ve net + 3 cham (Khanh duyet phuong an A).

Hai tang:
(1) doc tep: man cho nam trong HTML tinh, mau chi qua bien token (khong hex), co reduced-motion, platform-early.js nap ngay sau
    telegram-web-app.js va TRUOC moi CSS lon, CSS lon van dung thu tu cascade (tokens.css dau tien, chi doi media);
(2) trinh duyet that: giu CSS lon lai, man cho van ve va dung sang/toi ngay (emulate dark -> nen toi); CSS ve xong thi man cho go,
    #app co noi dung, moi link deferred da media=all; reduced-motion hien logo tinh.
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
V2 = ROOT / "webapp" / "static" / "v2"
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def _index():
    return (V3 / "index.html").read_text(encoding="utf-8")


def _head(html):
    return html.split("</head>", 1)[0]


def test_splash_is_in_static_html_with_marks_and_a11y():
    html = _index()
    body = html.split("<body>", 1)[1]
    assert re.search(r'<div class="tn-splash" id="tn-splash" role="status" aria-label="TrueNest…" data-load-pending>', body)
    assert len(re.findall(r'class="st st[1-4]"', body)) == 4          # net mai nha + 3 net cong, tu ve lan luot
    assert body.count('pathLength="1"') == 4
    assert len(re.findall(r"<i></i>", body.split('class="tn-splash-dots"', 1)[1].split("</div>", 1)[0])) == 3
    assert ">TrueNest</div>" in body
    assert "data-load-error" in html                                   # duong loi van con
    assert 'id="app"></main>' in html                                  # man cho NGOAI #app: app.innerHTML='' khong lam no mat


def test_splash_uses_tokens_only_and_has_reduced_motion():
    html = _index()
    css = re.search(r'<style id="tn-splash-css">(.*?)</style>', html, re.S).group(1)
    assert not HEX.search(html), "ma hex ngoai tokens.css trong index.html"
    for token in ("var(--b-bg)", "var(--b-primary)", "var(--b-on-primary)", "var(--b-ink)"):
        assert token in css
    assert "@media (prefers-color-scheme" not in css                   # sang/toi chi qua data-scheme (token), khong nhan doi
    rm = css.split("@media (prefers-reduced-motion:reduce)", 1)[1]
    assert "stroke-dashoffset:0" in rm and "animation:none" in rm
    for kf in ("tn-sp-draw", "tn-sp-beat", "tn-sp-dot", "tn-sp-in"):
        assert "@keyframes " + kf in css
    # font rieng cung URL voi preload (khong ?v=)
    assert "/static/v2/fonts/be-vietnam-pro-600-latin.woff2" in css
    assert 'href="/static/v2/fonts/be-vietnam-pro-600-latin.woff2"' in html


def test_early_scheme_script_runs_right_after_telegram_and_before_any_big_css():
    head = _head(_index())
    tg = head.index("telegram-web-app.js")
    early = head.index("/static/v2/platform-early.js")
    first_sheet = head.index('<link rel="stylesheet"')
    assert tg < early < first_sheet
    src = (V2 / "platform-early.js").read_text(encoding="utf-8")
    assert not HEX.search(src) and "fetch(" not in src
    plat = (V2 / "platform.js").read_text(encoding="utf-8")
    assert "root.TrueNestEarly.scheme()" in plat                       # platform.js dung lai, khong tinh lai


def test_big_css_is_deferred_but_cascade_order_is_kept():
    head = re.sub(r"<template.*?</template>", "", _head(_index()), flags=re.S)
    sheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"([^>]*)>', head)
    hrefs = [h.split("?")[0] for h, _ in sheets]
    assert hrefs[0] == "/static/v3/tokens.css"
    assert "data-tn-defer" not in sheets[0][1]
    for href, attrs in sheets[1:]:
        assert 'media="print"' in attrs and "data-tn-defer" in attrs and "this.media='all'" in attrs, href
    order = ["/static/v2/renter.css", "/static/v2/app2.css", "/static/shared/day-picker.css", "/static/v3/v3.css",
             "/static/v3/renter3.css", "/static/v3/wide3.css", "/static/v3/shell3.css"]
    assert [hrefs.index(x) for x in order] == sorted(hrefs.index(x) for x in order)
    # media=print lam Chrome tai o muc uu tien thap nhat -> moi CSS lon co them preload as=style (uu tien cao)
    pre = re.findall(r'<link rel="preload" as="style" href="([^"]+)"', head)
    assert sorted(h.split("?")[0] for h in pre) == sorted(hrefs[1:])
    # link trong template (CSS moi gioi) do loader chen: khong deferred, khong media
    tpl = "".join(re.findall(r"<template.*?</template>", _head(_index()), flags=re.S))
    assert "media=" not in tpl and "data-tn-defer" not in tpl
    # diem chen cua loader (link[href^=...]) van ton tai trong head
    assert 'link[href^="/static/shared/day-picker.css"]' in _index() and 'link[href^="/static/v3/v3.css"]' in _index()


# ------------------------------------------------------------------ trinh duyet that
pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def dev_server(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("mancho")
    port = _free_port()
    env = dict(os.environ, BOT_DB_PATH=str(tmp / "mancho.db"), WEBAPP_DEV="1", WEBAPP_PORT=str(port),
               GROUPGATE_ENABLED="0", PYTHONIOENCODING="utf-8")
    code = ("import db; db.init_db(); db.get_or_create_broker(555077, 'Alex Tran'); "
            "db.update_broker(555077, status='approved', name='Alex Tran', phone='0900000177')")
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, check=True, timeout=60)
    proc = subprocess.Popen([sys.executable, "-m", "webapp.server"], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % port
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/v3/?demo=1&broker_id=555077", timeout=2).read(1)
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


@pytest.fixture(scope="module")
def browser():
    pw = sync_playwright().start()
    br = pw.chromium.launch()
    yield br
    br.close()
    pw.stop()


def _ctx(browser, scheme, reduced="no-preference"):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, reduced_motion=reduced)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=""))
    return ctx


@pytest.mark.parametrize("scheme,rgb", [("dark", "rgb(31, 30, 29)"), ("light", "rgb(245, 244, 238)")])
def test_splash_paints_with_right_scheme_while_big_css_is_still_loading(dev_server, browser, scheme, rgb):
    ctx = _ctx(browser, scheme)
    held = []
    ctx.route(re.compile(r"/static/(v2|v3|shared)/[\w-]+\.css"), lambda r: held.append(r)
              if "tokens.css" not in r.request.url else r.continue_())
    page = ctx.new_page()
    try:
        page.goto(dev_server + "/v3/?demo=1&broker_id=555077", wait_until="commit")
        page.wait_for_selector("#tn-splash", state="attached", timeout=15000)
        page.wait_for_timeout(900)                                      # qua 250 ms tre + 150 ms hien dan
        info = page.evaluate("""() => { const s = document.getElementById('tn-splash'), cs = getComputedStyle(s);
          return {scheme: document.documentElement.getAttribute('data-scheme'), bg: cs.backgroundColor, op: cs.opacity,
                  big: [...document.querySelectorAll('link[data-tn-defer]')].filter(l => l.media === 'print').length,
                  drawn: getComputedStyle(s.querySelector('.st1')).strokeDashoffset} }""")
        assert info["scheme"] == scheme
        assert info["bg"] == rgb, info
        assert float(info["op"]) == 1.0, info
        assert info["big"] >= 8, info                                   # CSS lon van dang giu (media=print) ma man cho da ve
        assert float(info["drawn"].replace("px", "")) == 0.0, info      # net dau tien da ve xong
        for r in held:
            r.continue_()
        page.wait_for_selector("#app > *", state="attached", timeout=30000)
        page.wait_for_function("!document.getElementById('tn-splash')", timeout=15000)
        left = page.evaluate("[...document.querySelectorAll('link[data-tn-defer]')].filter(l => l.media !== 'all').length")
        assert left == 0
    finally:
        ctx.close()


def test_reduced_motion_shows_static_logo(dev_server, browser):
    ctx = _ctx(browser, "light", reduced="reduce")
    held = []
    ctx.route(re.compile(r"/static/(v2|v3|shared)/[\w-]+\.css"), lambda r: held.append(r)
              if "tokens.css" not in r.request.url else r.continue_())
    page = ctx.new_page()
    try:
        page.goto(dev_server + "/v3/?demo=1&broker_id=555077", wait_until="commit")
        page.wait_for_selector("#tn-splash", state="attached", timeout=15000)
        page.wait_for_timeout(100)
        info = page.evaluate("""() => { const s = document.getElementById('tn-splash');
          const d = [...s.querySelectorAll('.st')].map(e => getComputedStyle(e).strokeDashoffset);
          return {op: getComputedStyle(s).opacity, anim: [getComputedStyle(s.querySelector('.tn-splash-mark')).animationName,
                  getComputedStyle(s.querySelector('.st2')).animationName, getComputedStyle(s.querySelector('i')).animationName], d: d} }""")
        assert float(info["op"]) == 1.0 and set(info["anim"]) == {"none"}, info
        assert all(float(x.replace("px", "")) == 0.0 for x in info["d"]), info
        for r in held:
            r.continue_()
    finally:
        ctx.close()


def test_fast_load_removes_splash_without_fade_and_app_renders(dev_server, browser):
    ctx = _ctx(browser, "light")
    page = ctx.new_page()
    try:
        page.goto(dev_server + "/v3/?demo=1&broker_id=555077")
        page.wait_for_selector("section.view", state="attached", timeout=30000)
        page.wait_for_function("!document.getElementById('tn-splash')", timeout=15000)
        assert page.evaluate("document.querySelectorAll('[data-load-pending]').length") == 0
    finally:
        ctx.close()
