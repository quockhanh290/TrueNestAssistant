"""Ra soat khach thue 15/11: ma toi thieu cho man khach, hoi du lieu som, chu du phong khi mat mang.

Chay api2.js that bang node voi fetch gia; khong dung mang, khong cham DB."""
import json
import os
import re
import shutil
import subprocess
import textwrap

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(ROOT, "webapp", "static", "v2")
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="can node")

PRELUDE = """
global.window = global;
const calls = [];
let mode = 'ok';
global.fetch = (url, init) => {
  calls.push(String(url));
  if (mode === 'down') return Promise.reject(new Error('down'));
  const isTexts = /texts/.test(url);
  const body = isTexts ? {texts: {hub_title: 'REAL'}} : {ok: true, url: String(url)};
  return Promise.resolve({ok: true, status: 200, text: () => Promise.resolve(JSON.stringify(body))});
};
global.TrueNestPlatform = {authParams: () => null, initData: () => 'x', authMode: () => 'tg',
  userLanguage: () => global.__lang === undefined ? 'vi' : global.__lang};
require(FALLBACK_PATH);
require(API_PATH);
const API = window.TrueNestAPI;
"""


def run_node(body, tmp_path):
    script = ("const FALLBACK_PATH = %s, API_PATH = %s;\n" % (
        json.dumps(os.path.join(V2, "renter-fallback.js")), json.dumps(os.path.join(V2, "api2.js")))
        + PRELUDE
        + "(async () => {\n" + textwrap.dedent(body) + "\n})().then(() => process.exit(0),"
        " e => { console.error('FAIL', e && e.stack || e); process.exit(1); });\n")
    path = tmp_path / "t.js"
    path.write_text(script, encoding="utf-8")
    out = subprocess.run([NODE, str(path)], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert out.returncode == 0, out.stderr + out.stdout
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_prefetch_hub_asks_data_and_texts_once_and_page_reuses_them(tmp_path):
    r = run_node("""
        API.prefetchRenter('/me');
        const before = calls.length;
        const me = await API.renterMe('');
        const texts = await API.renterHubTexts();
        console.log(JSON.stringify({before, after: calls.length, calls, me, texts}));
    """, tmp_path)
    assert r["before"] == 2 and r["after"] == 2            # khong them lenh nao khi trang mo
    assert any(c.endswith("/api/renter/me") for c in r["calls"])
    assert any("/api/renter/texts/hub-vi" in c for c in r["calls"])
    assert r["me"]["ok"] and r["texts"]["texts"]["hub_title"] == "REAL"


def test_prefetch_is_one_shot_so_retry_and_back_get_fresh_data(tmp_path):
    r = run_node("""
        API.prefetchRenter('/me');
        await API.renterMe('');
        const n = calls.length;
        await API.renterMe('');
        console.log(JSON.stringify({n, after: calls.length}));
    """, tmp_path)
    assert r["after"] == r["n"] + 1


def test_prefetch_covers_every_renter_screen_and_ignores_other_paths(tmp_path):
    r = run_node("""
        const seen = {};
        for (const p of ['/offers/rr:abc', '/schedule/rr:abc', '/booked/rr:abc', '/contacts/rr:abc', '/kept/rr:abc',
                         '/history/rr:abc', '/me/profile', '/clients', '/listings/5']) {
          const start = calls.length; API.prefetchRenter(p); seen[p] = calls.slice(start);
        }
        console.log(JSON.stringify(seen));
    """, tmp_path)
    for p in ["/offers/rr:abc", "/schedule/rr:abc", "/booked/rr:abc", "/contacts/rr:abc", "/kept/rr:abc",
              "/history/rr:abc", "/me/profile"]:
        assert any("/api/renter/" in c and "texts" not in c for c in r[p]), p
    assert r["/clients"] == [] and r["/listings/5"] == []   # man moi gioi khong bi hoi them


def test_texts_are_remembered_per_session_but_data_is_not(tmp_path):
    r = run_node("""
        await API.renterHubTexts(); await API.renterHubTexts();
        const t = calls.filter(c => /texts/.test(c)).length;
        await API.renterMe(''); await API.renterMe('');
        console.log(JSON.stringify({t, me: calls.filter(c => /renter\\/me/.test(c)).length}));
    """, tmp_path)
    assert r == {"t": 1, "me": 2}


@pytest.mark.parametrize("lang,expect", [("vi", "Phiên đã hết hạn."), ("en", "This session has expired."),
                                          ("ru", "Сессия истекла."), ("zh", "会话已过期。"), ("ko", "세션이 만료되었습니다."),
                                          ("fr", "This session has expired."), ("", "This session has expired.")])
def test_texts_failure_gives_fallback_with_all_states_not_blank(tmp_path, lang, expect):
    r = run_node("""
        global.__lang = %s; mode = 'down';
        const t = await API.renterHubTexts();
        mode = 'ok';
        const again = await API.renterHubTexts();
        console.log(JSON.stringify({t, again}));
    """ % json.dumps(lang), tmp_path)
    assert r["t"]["fallback"] is True and r["again"]["texts"]["hub_title"] == "REAL"   # khong nho ket qua du phong
    texts = r["t"]["texts"]
    for key in ("hub_error", "hub_expired", "hub_retry", "hub_open_bot", "renter_reopen_bot", "hub_empty_title"):
        assert texts.get(key), key
    assert expect in texts.values()


def test_history_has_all_four_states_from_fallback_before_data_arrives(tmp_path):
    r = run_node("""
        global.__lang = 'vi';
        console.log(JSON.stringify(API.fallbackTexts()));
    """, tmp_path)
    for key in ("history_loading", "history_empty", "history_error", "history_expired", "history_retry"):
        assert r.get(key), key


def _block(src, name):
    head = src.index("    %s: {" % name)
    return src[head:src.index("\n    }", head)]


def test_fallback_keys_cover_every_state_message_the_renter_pages_use():
    src = open(os.path.join(V2, "renter-fallback.js"), encoding="utf-8").read()
    vi = set(re.findall(r'"([a-z_0-9]+)": "', _block(src, "vi")))
    for other in ("en", "ru", "zh", "ko"):     # LANG 16/11: the safety net speaks all 5 languages
        assert vi == set(re.findall(r'"([a-z_0-9]+)": "', _block(src, other))), other
    assert len(vi) > 50
    state_keys = {"renter_reopen_bot", "hub_open_bot"}
    for page in ["me", "offers", "schedule", "booked", "kept", "contacts", "debrief", "profile", "kho"]:
        code = open(os.path.join(V2, "pages-%s.js" % page), encoding="utf-8").read()
        state_keys |= set(re.findall(
            r"""['"]((?:hub|offer|schedule|pick|booked|contacts|keep|debrief|history|kho)_[a-z_]*"""
            r"""(?:error|expired|retry|loading|empty|network)[a-z_]*)['"]""", code))
    skip = re.compile(r"_(context|contact|no_broker|send|confirm|decline|save|compare)")
    core = sorted(k for k in state_keys if k not in vi and not skip.search(k))
    assert not core, core


def test_fallback_matches_server_texts_so_it_cannot_drift():
    from renter import renter_text
    src = open(os.path.join(V2, "renter-fallback.js"), encoding="utf-8").read()
    for lang in ("vi", "en", "ru", "zh", "ko"):
        mine = dict(re.findall(r'"([a-z_0-9]+)": "((?:[^"\\]|\\.)*)"', _block(src, lang)))
        server = {}
        for feature in ("hub-" + lang, lang, "debrief-" + lang, "kho-" + lang):
            server.update(renter_text.public_miniapp_texts(feature))
        server.update(renter_text.public_schedule_texts(lang))
        wrong = {k: v for k, v in mine.items() if k in server and json.loads('"%s"' % v) != server[k]}
        assert not wrong, wrong
        assert mine and all(k in server for k in mine), [k for k in mine if k not in server]


def test_loader_and_index_register_the_fallback_script_and_prefetch():
    html = open(os.path.join(V2, "index.html"), encoding="utf-8").read()
    assert 'src="/static/v2/renter-fallback.js"' in html
    assert 'href="/static/v2/renter-fallback.js"' in html
    assert "prefetchRenter" in html and "TrueNestPlatform.path()" in html
