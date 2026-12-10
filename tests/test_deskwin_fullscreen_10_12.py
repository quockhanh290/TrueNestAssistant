"""DESKWIN 10/12: toan man hinh chi tren dien thoai; may tinh/web chi expand(). Chay platform.js that trong node, gia lap t.platform."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PLATFORM = Path(__file__).resolve().parents[1] / "webapp" / "static" / "v2" / "platform.js"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node missing")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const [file, platform, version] = process.argv.slice(1);
const calls = {fs: 0, expand: 0};
const n = () => {};
const tg = {initData: 'x', version, platform, isVersionAtLeast: v => parseFloat(v) <= parseFloat(version),
  ready: n, expand: () => calls.expand++, requestFullscreen: () => calls.fs++, disableVerticalSwipes: n, onEvent: n,
  themeParams: {}, colorScheme: 'light', setHeaderColor: n, setBackgroundColor: n, setBottomBarColor: n,
  safeAreaInset: {top:0,bottom:0,left:0,right:0}, contentSafeAreaInset: {top:0,bottom:0,left:0,right:0}};
const el = {classList: {toggle: n, add: n, remove: n}, style: {setProperty: n, removeProperty: n}, setAttribute: n, getAttribute: () => null};
const doc = {documentElement: el, body: el, querySelector: () => null, querySelectorAll: () => [], getElementById: () => null,
  createElement: () => el, addEventListener: n, head: el};
const root = {Telegram: {WebApp: tg}, document: doc, location: {href: 'http://x/v3/', search: '', hash: '#tgWebAppData=x', pathname: '/v3/', origin: 'http://x'},
  history: {state: null, pushState: n, replaceState: n}, addEventListener: n, screen: {width: 1920},
  matchMedia: () => ({matches: false, addEventListener: n, addListener: n}), sessionStorage: {getItem: () => null, setItem: n},
  localStorage: {getItem: () => null, setItem: n}, innerWidth: 600, innerHeight: 800, navigator: {language: 'vi'}, setTimeout, clearTimeout};
root.getComputedStyle = () => ({getPropertyValue: () => ''});
root.window = root;
vm.createContext(root);
vm.runInContext(fs.readFileSync(file, 'utf8'), root);
root.TrueNestPlatform.init();
console.log(JSON.stringify({calls, willGoWide: root.TrueNestPlatform.willGoWide()}));
"""


def run(platform, version="8.0"):
    out = subprocess.run(["node", "-e", DRIVER, str(PLATFORM), platform, version], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-600:]
    return json.loads(out.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("platform", ["ios", "android", "android_x"])
def test_phone_goes_fullscreen(platform):
    r = run(platform)
    assert r["calls"] == {"fs": 1, "expand": 0}, r


@pytest.mark.parametrize("platform", ["tdesktop", "macos", "weba", "webk", "web", "unigram", "unknown"])
def test_desktop_and_web_only_expand_and_never_assume_wide(platform):
    r = run(platform)
    assert r["calls"] == {"fs": 0, "expand": 1}, r
    assert r["willGoWide"] is False, r


def test_old_phone_only_expands():
    assert run("ios", "7.10")["calls"] == {"fs": 0, "expand": 1}
