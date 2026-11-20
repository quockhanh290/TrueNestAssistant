"""Real api2.js + status-banner.js in Node with a fake HTTP transport (no network)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def _run(path, lang, delayed, source=None):
    api = (V2 / "api2.js").read_text(encoding="utf-8")
    banner = source if source is not None else (V2 / "status-banner.js").read_text(encoding="utf-8")
    script = r"""
const vm=require('vm'), fs=require('fs');
const made=[];
const host={firstChild:null,insertBefore:(node)=>made.push(node)};
const document={createElement:()=>({setAttribute:function(k,v){this[k]=v;}})};
const platform={path:()=>process.argv[1],userLanguage:()=>process.argv[2],authMode:()=> 'none',authParams:()=>null,initData:()=>''};
const window={document,TrueNestPlatform:platform,crypto:global.crypto,
  fetch:(url)=>{window.called=url;return Promise.resolve({ok:true,text:()=>Promise.resolve(JSON.stringify({bot:url.includes('/renter/')?'renter':'broker',delayed:process.argv[3]==='true'}))});}};
const ctx={window,document,fetch:window.fetch,URLSearchParams,Uint8Array,Promise,console,setTimeout};
vm.createContext(ctx); vm.runInContext(fs.readFileSync(process.argv[4],'utf8'),ctx); vm.runInContext(fs.readFileSync(process.argv[5],'utf8'),ctx);
ctx.window.TrueNestStatusBanner.start(host);
setImmediate(()=>console.log(JSON.stringify({called:window.called,made:made.map(x=>({text:x.textContent,role:x.role,bot:x['data-bot-delay']}))})));
"""
    banner_path = V2 / ".status-banner-test.js"
    # Product source mutation is supplied through stdin-equivalent temp fixture only for this process.
    if source is not None:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
            handle.write(banner); actual_banner = handle.name
    else:
        actual_banner = str(V2 / "status-banner.js")
    try:
        result = subprocess.run(
            ["node", "-e", script, path, lang, str(delayed).lower(), str(V2 / "api2.js"), actual_banner],
            text=True, encoding="utf-8", capture_output=True, timeout=10, check=True)
        return json.loads(result.stdout)
    finally:
        if source is not None:
            Path(actual_banner).unlink(missing_ok=True)


def test_broker_banner_present_in_vietnamese_and_absent_when_healthy():
    delayed = _run("/", "vi", True)
    assert delayed["called"] == "/api/bot-status"
    # webapp/static/v2/status-banner.js: TEXT.vi — approved short, non-blocking banner copy.
    assert delayed["made"] == [{"text": "Tin nhắn từ bot đang chậm. Thao tác trong ứng dụng vẫn được lưu.",
                                "role": "status", "bot": "broker"}]
    assert _run("/", "vi", False)["made"] == []


def test_renter_banner_uses_renter_api_and_standard_english_fallback():
    result = _run("/offers/r1", "ru", True)
    assert result["called"] == "/api/renter/bot-status"
    # webapp/static/v2/status-banner.js: TEXT.en — non-Vietnamese renter languages use standard English.
    assert result["made"][0]["text"] == "Bot messages are delayed. Actions in the app are still saved."
    assert result["made"][0]["bot"] == "renter"


def test_delayed_guard_mutation_removes_banner_and_proves_presence_oracle():
    source = (V2 / "status-banner.js").read_text(encoding="utf-8")
    mutated = source.replace("if (!data || !data.delayed) return;", "if (!data || data.delayed) return;")
    assert mutated != source
    assert _run("/", "vi", True, mutated)["made"] == []
