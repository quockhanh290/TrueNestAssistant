"""SHARESENT: Telegram prepared shares count only after callback true."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

import err1_site_driver as driver


PREVIEW = {"text": "Chào John Smith", "lang": "vi", "listings": [
    {"id": "L1", "title": "Căn 1PN"}], "templates": []}
PREPARED = {"id": "prepared-1", "token": "share-token", "url": "https://x/s/share-token",
            "client_name": "John Smith"}


def _run_ui_cases(cases):
    """Run the existing real-JS DOM driver entirely over stdin.

    Pregate checks out changed files below the Windows user temp directory,
    which the sandboxed Node binary cannot traverse.  Python reads the real
    product sources and sends them to Node, so the test path stays identical
    without asking Node to open a filesystem path.
    """
    node = shutil.which("node")
    if not node:
        pytest.skip("node is required for the prepared-share UI contract")
    sources = {name: (driver.V2 / name).read_text(encoding="utf-8")
               for name in driver.PAGE_FILES}
    dom = driver.DOM_JS.replace(
        "module.exports = { Element, Text, Event, makeDocument, parseSelector };",
        "const D = { Element, Text, Event, makeDocument, parseSelector };")
    body = driver.DRIVER_JS
    start = body.index("const fs = require('fs')")
    end = body.index("const noop = () => {};")
    prelude = ("const vm = require('vm');\nconst spec = " +
               json.dumps({"files": driver.PAGE_FILES, "cases": cases}, ensure_ascii=False) +
               ";\nconst sourceMap = " + json.dumps(sources, ensure_ascii=False) +
               ";\nconst scripts = {};\nfunction script(f) { if (!scripts[f]) "
               "scripts[f] = new vm.Script(sourceMap[f], {filename:f}); return scripts[f]; }\n")
    body = body[:start] + prelude + body[end:]
    body = body.replace(
        "fs.writeFileSync(spec.out, JSON.stringify(res), 'utf8');",
        "process.stdout.write(JSON.stringify(res));")
    done = subprocess.run([node], input=dom + "\n" + body, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    assert done.returncode == 0, done.stderr
    return {row["id"]: row for row in json.loads(done.stdout)}


def _case(case_id, callback_ok):
    return {
        "id": case_id,
        "replies": {
            "POST /api/send/preview": [200, PREVIEW],
            "POST /api/share/prepare": [200, PREPARED],
            "POST /api/share/share-token/confirm": [200, {
                "confirmed": True, "changed": True, "client_name": "John Smith"}],
        },
        "script": """
          let copied = 0, success = 0;
          window.TrueNestPlatform.canSharePrepared = () => true;
          window.TrueNestPlatform.copyText = () => { copied++; return Promise.resolve(true); };
          window.TrueNestPlatform.haptic.success = () => { success++; };
          window.TrueNestPlatform.sharePrepared = (_id, cb) => { queueMicrotask(() => cb(%s)); return true; };
          h.mount('/send/review', {ids: 'L1', client: 'c1'}); await h.settle();
          h.main(); await h.settle();
          return {toast: h.toast(), result: h.text('[data-result]'), copied, success,
                  confirms: h.calls.filter(x => x.key === 'POST /api/share/share-token/confirm').length};
        """ % ("true" if callback_ok else "false"),
    }


def test_cancelled_picker_is_not_reported_or_copied():
    result = _run_ui_cases([_case("cancel", False)])["cancel"]
    assert "error" not in result, result
    # Owner-approved SHARESENT 20/11 item 2: exact cancellation toast.
    assert result["where"] == {"toast": "Chưa gửi", "result": "", "copied": 0,
                               "success": 0, "confirms": 0}


def test_success_callback_confirms_before_showing_sent():
    result = _run_ui_cases([_case("sent", True)])["sent"]
    assert "error" not in result, result
    # webapp/static/v2/pages-more.js: sent result sentence approved in the brief.
    assert result["where"] == {"toast": "Chọn cuộc trò chuyện để gửi",
                               "result": "Đã gửi 1 căn cho John Smith", "copied": 0,
                               "success": 1, "confirms": 1}


def _run_platform(source):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is required for the platform callback contract")
    script = """
      const vm=require('vm'); let callback, seen=[];
      const tg={version:'8.0', initData:'signed', isVersionAtLeast:()=>true,
        shareMessage:(_id, cb)=>{callback=cb;}, HapticFeedback:{}};
      const window={Telegram:{WebApp:tg}, navigator:{}, document:{documentElement:{style:{}},
        addEventListener(){}, body:{}}, addEventListener(){}, location:{}, history:{}};
      window.window=window; vm.runInNewContext(%s, window);
      window.TrueNestPlatform.sharePrepared('p', ok=>seen.push(ok));
      callback(undefined); callback(false); callback(true);
      process.stdout.write(JSON.stringify(seen));
    """ % json.dumps(source)
    # stdin, khong dung -e: platform.js > 29 KB vuot gioi han dong lenh Windows (32 KB, WinError 206).
    done = subprocess.run([node], input=script, capture_output=True, text=True, encoding="utf-8", timeout=20)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_platform_accepts_only_explicit_true_callback():
    source = (Path(__file__).resolve().parents[1] / "webapp/static/v2/platform.js").read_text(
        encoding="utf-8")
    assert _run_platform(source) == [False, False, True]


def test_platform_callback_contract_detects_old_product_mutation():
    source = (Path(__file__).resolve().parents[1] / "webapp/static/v2/platform.js").read_text(
        encoding="utf-8")
    mutated = source.replace("ok === true", "ok !== false")
    assert mutated != source
    with pytest.raises(AssertionError):
        assert _run_platform(mutated) == [False, False, True]
