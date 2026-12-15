"""RENTSPEED 09/12 - tang toc mini app khach thue v3 theo so do 09/12 (renter-lag-09-12).

Bon viec: (1) doi ngon ngu o chinh trang, khong location.reload; (2) khach khong tai tep/CSS cua moi gioi,
renter.css chi mot lan; (3) prefetchRenter phu /request, /kho, /debrief; (4) preload dung vai tep phong cua khung dau.
"""
import json
import os
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

from test_fastload import app, get  # noqa: F401  (fixture: real handler over a copy of static)

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
V3 = ROOT / "webapp" / "static" / "v3"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="can node")

BROKER_CSS = ("admin", "adminbrokers3", "adminops3", "pilotbug3", "pay3", "credit3", "sponsor3", "terms3", "report3", "pagereport3", "secretary3")


def _index():
    return (V3 / "index.html").read_text(encoding="utf-8")


def _head(html):
    return html.split("</head>", 1)[0]


def _broker_only(html):
    m = re.search(r"var BROKER_ONLY = \[(.*?)\];", html, re.S)
    assert m
    names = re.findall(r"'([^']+)'", m.group(1))
    assert len(names) > 30
    return set(names)


def _base(url):
    return url.split("?")[0].split("/")[-1].rsplit(".", 1)[0]


# ---------------------------------------------------------------- 1. ngon ngu khong tai lai

PRELUDE = """
global.window = global;
const calls = []; let reloads = 0; let auto = ''; const adopted = [];
global.fetch = (url, init) => {
  calls.push(String(url));
  let body = {ok: true};
  if (/renter\\/lang/.test(url)) body = {lang: 'vi'};
  if (/texts/.test(url)) body = {texts: {hub_title: 'T'}};
  return new Promise(res => setTimeout(() => res({ok: true, status: 200, text: () => Promise.resolve(JSON.stringify(body))}), 5));
};
global.TrueNestPlatform = {authParams: () => null, initData: () => 'x', authMode: () => 'tg',
  userLanguage: () => auto || 'en', autoLanguage: () => auto, chosenLanguage: () => '',
  adoptLanguage: (code, inPlace) => { adopted.push([code, inPlace === true]); if (inPlace !== true) reloads++; auto = code; return true; },
  settleLanguage: c => { auto = c; }};
require(FALLBACK_PATH);
require(API_PATH);
const API = window.TrueNestAPI;
"""


def run_node(body, tmp_path):
    script = ("const FALLBACK_PATH = %s, API_PATH = %s;\n" % (
        json.dumps(str(V2 / "renter-fallback.js")), json.dumps(str(V2 / "api2.js")))
        + PRELUDE + "(async () => {\n" + textwrap.dedent(body) + "\n})().then(() => process.exit(0),"
        " e => { console.error('FAIL', e && e.stack || e); process.exit(1); });\n")
    path = tmp_path / "t.js"
    path.write_text(script, encoding="utf-8")
    out = subprocess.run([NODE, str(path)], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert out.returncode == 0, out.stderr + out.stdout
    return json.loads(out.stdout.strip().splitlines()[-1])


@needs_node
def test_language_mismatch_on_first_open_adopts_in_place_and_answers_in_the_bot_language(tmp_path):
    r = run_node("""
        API.prefetchRenter('/me');
        const me = await API.renterMe('');
        const texts = await API.renterHubTexts();
        console.log(JSON.stringify({me, texts, calls, reloads, adopted}));
    """, tmp_path)
    assert r["me"]["ok"] is True and r["texts"]["texts"]["hub_title"] == "T"   # lenh KHONG treo (truoc: treo cho den khi tai lai)
    assert r["reloads"] == 0 and r["adopted"] == [["vi", True]]
    texts_urls = [c for c in r["calls"] if "/texts/" in c]
    assert texts_urls and all("hub-vi" in c for c in texts_urls), texts_urls   # khong hoi chu bang ngon ngu Telegram roi bo
    assert sum(1 for c in r["calls"] if c.endswith("/api/renter/lang")) == 1


def test_language_probe_has_no_reload_path_in_api2_and_platform_reloads_only_when_asked():
    api = (V2 / "api2.js").read_text(encoding="utf-8")
    probe = api[api.index("function langProbe"):api.index("ADMINFIX 06/12")]
    assert "reload" not in probe and "new Promise(function () {})" not in probe
    assert "adoptLanguage(lang, true)" in probe
    plat = (V2 / "platform.js").read_text(encoding="utf-8")
    body = plat[plat.index("function adoptLanguage"):plat.index("/* Doi ngon ngu: luu lua chon")]
    assert re.search(r"function adoptLanguage\(code, inPlace\)", body)
    assert re.search(r"if \(!inPlace\) safe\(function \(\) \{ root\.location\.reload\(\); \}\)", body)


# ---------------------------------------------------------------- 2. khach khong tai tep moi gioi

def test_static_head_has_no_broker_only_preload_and_no_broker_css():
    html = _index()
    head = re.sub(r"<template.*?</template>", "", _head(html), flags=re.S)    # template = khong tai
    broker = _broker_only(html)
    preloads = [_base(u) for u in re.findall(r'<link rel="preload" as="script" href="([^"]+)"', head)]
    assert preloads and not [n for n in preloads if n in broker], [n for n in preloads if n in broker]
    sheets = [_base(u) for u in re.findall(r'<link rel="stylesheet" href="([^"]+)"', head)]
    assert "renter3" in sheets and "tokens" in sheets
    assert not [n for n in sheets if n in BROKER_CSS], [n for n in sheets if n in BROKER_CSS]


def test_broker_still_gets_every_script_and_css_through_the_loader():
    html = _index()
    broker = _broker_only(html)
    body_scripts = {_base(u) for u in re.findall(r'<script type="application/x-truenest-script" src="([^"]+)"', html)}
    assert broker <= body_scripts            # moi tep moi gioi van nam trong danh sach nap
    loader = html[html.index('<script type="module">'):]
    templates = "".join(re.findall(r'<template id="tn-broker-css-[ab]">(.*?)</template>', html, re.S))
    in_template = {_base(u) for u in re.findall(r'href="([^"]+)"', templates)}
    assert in_template == set(BROKER_CSS)    # CSS cua moi gioi nam trong template (khong tai), loader chen khi khong phai man khach
    assert "insertBrokerCss('tn-broker-css-a'" in loader and "insertBrokerCss('tn-broker-css-b'" in loader
    assert re.search(r"if \(!renter\) \{\s*insertBrokerCss", loader)


def test_renter_css_is_requested_once_the_guard_matches_the_versioned_href():
    src = (V2 / "pages-me.js").read_text(encoding="utf-8")
    assert 'link[href="/static/v2/renter.css"]' not in src          # khop chinh xac se truot khi may chu them ?v=
    assert "renter.css" in src
    html = _index()
    assert len(re.findall(r'rel="stylesheet" href="/static/v2/renter.css"', html)) == 1   # MANCHO: preload as=style khong tinh la yeu cau CSS thu hai


@needs_node
def test_renter_css_not_added_again_when_the_served_link_has_a_version(tmp_path):
    js = (V2 / "pages-me.js").read_text(encoding="utf-8")
    block = js[js.index("if (root.document && root.document.head"):js.index("function goRows")]
    script = textwrap.dedent("""
        const added = [];
        function fake(links) {
          return {document: {head: {appendChild: n => added.push(n)},
            createElement: () => ({}),
            querySelector: sel => { const m = /href(\\^?)="([^"]+)"/.exec(sel); if (!m) return null;
              return links.find(h => m[1] ? h.indexOf(m[2]) === 0 : h === m[2]) ? {} : null; }}};
        }
        function run(links) { added.length = 0; const root = fake(links); new Function('root', %s)(root); return added.length; }
        console.log(JSON.stringify({versioned: run(['/static/v2/renter.css?v=abc123']), none: run([])}));
    """ % json.dumps(block))
    path = tmp_path / "css.js"
    path.write_text(script, encoding="utf-8")
    out = subprocess.run([NODE, str(path)], capture_output=True, text=True, timeout=30, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    r = json.loads(out.stdout.strip().splitlines()[-1])
    assert r == {"versioned": 0, "none": 1}          # co ?v= thi khong them; khong co link thi van them (duong lui)


# ---------------------------------------------------------------- 3. prefetch phu Yeu cau / Kho / Debrief

@needs_node
def test_prefetch_covers_request_kho_and_debrief_with_their_texts(tmp_path):
    r = run_node("""
        auto = 'vi';
        const seen = {};
        for (const p of ['/request/rr:abc', '/kho/rr:abc', '/debrief/rr:abc']) {
          const start = calls.length; API.prefetchRenter(p); seen[p] = calls.slice(start);
        }
        const before = calls.length;
        await API.renterRequest('rr:abc'); await API.renterTexts();
        await API.renterStock('rr:abc'); await API.renterKhoTexts();
        await API.renterDebrief('rr:abc'); await API.renterDebriefTexts();
        console.log(JSON.stringify({seen, extra: calls.length - before}));
    """, tmp_path)
    s = r["seen"]
    assert any("/api/renter/request/rr%3Aabc" in c or "/api/renter/request/rr:abc" in c for c in s["/request/rr:abc"])
    assert any("/api/renter/texts/vi" in c for c in s["/request/rr:abc"])
    assert any("/api/renter/stock/" in c for c in s["/kho/rr:abc"]) and any("texts/kho-vi" in c for c in s["/kho/rr:abc"])
    assert any("/api/renter/debrief/" in c for c in s["/debrief/rr:abc"]) and any("texts/debrief-vi" in c for c in s["/debrief/rr:abc"])
    assert r["extra"] == 0        # trang mo khong hoi lai: dung ket qua da bay san


# ---------------------------------------------------------------- 4. preload phong

def test_served_index_preloads_only_a_few_fonts_with_the_exact_css_url(app):
    status, headers, body = get(app, "/v3/request/rr:abcdefabcdef")
    assert status == 200
    page = body.decode("utf-8")
    fonts = re.findall(r'<link rel="preload" as="font" type="font/woff2" href="([^"]+)" crossorigin>', _head(page))
    assert 2 <= len(fonts) <= 5, fonts            # khong preload ca 9 tep
    for url in fonts:
        assert "?v=" not in url                   # phai giong het url trong @font-face (khong co ?v=), neu khong tai hai lan
        assert (ROOT / "webapp" / url.lstrip("/")).is_file(), url
    css = "".join((V3 / n).read_text(encoding="utf-8") for n in ("v3.css",))
    for url in fonts:
        assert "url(" + url + ")" in css, url
