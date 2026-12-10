"""ADMINFIX 06/12: «Về mặc định» ở ô «Giai đoạn ra mắt» trả 502 lúc 16:29:45 VN.

Nguyên nhân (journalctl staging): deploy 74516c70 tắt webapp 16:29:43, nghe lại 16:29:47.576; trong khoảng đó
cloudflared báo «dial tcp 127.0.0.1:18081: connect: connection refused» cho PUT /api/admin/settings -> 502.
Đường đặt lại ở máy chủ không lỗi (test 1). Sửa: api2.js thử lại lệnh an toàn khi gặp 502/503 không có thân JSON.
Thêm: landing/deploy.py chạy được trên console cp1252 mà không cần PYTHONIOENCODING.
Run: python -m pytest tests/test_adminfix_06_12.py -q --timeout=120 -p no:cacheprovider
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

API2 = ROOT / "webapp" / "static" / "v2" / "api2.js"
ADMIN = 777


# ---- 1. máy chủ: đặt lại LAUNCH_PHASE chạy đúng (lỗi không nằm ở route) ----------------------------------------------

@pytest.fixture
def admin_db(monkeypatch, tmp_path):
    from core import config
    import db
    from db import settings
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "s.db"))
    db.init_db()
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    settings._cache.clear()
    yield settings
    settings._cache.clear()


def test_reset_launch_phase_via_admin_route_returns_default(admin_db):
    from webapp import api_admin
    body, status = api_admin.put_setting_api(ADMIN, {"key": "LAUNCH_PHASE", "value": 3})
    assert status == 200 and body["new"] == 3
    body, status = api_admin.put_setting_api(ADMIN, {"key": "LAUNCH_PHASE", "reset": True})
    assert (status, body["old"], body["new"], body["changed"]) == (200, 3, 1, True)
    assert admin_db.get("LAUNCH_PHASE") == 1


# ---- 2. api2.js: thử lại qua khoảng webapp khởi động lại ----------------------------------------------------------

HARNESS = r'''
const fs = require('fs'), vm = require('vm');
const plan = JSON.parse(process.argv[2]);
let calls = [];
Object.defineProperty(globalThis, 'navigator', {value: {onLine: true}, configurable: true});
global.window = { crypto:{getRandomValues(a){return a}, randomUUID(){return 'k'}},
  TrueNestPlatform:{authParams(){return null}, initData(){return 'sig'}},
  setTimeout(fn){ fn(); } };
global.fetch = function(url, init) {
  calls.push(init.method + ' ' + url);
  const step = plan.steps[Math.min(calls.length - 1, plan.steps.length - 1)];
  if (step === 'net') return Promise.reject(new TypeError('Failed to fetch'));
  return Promise.resolve({ok: step[0] < 400, status: step[0], text(){ return Promise.resolve(step[1]); }});
};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
const A = window.TrueNestAPI;
const call = {
  reset: () => A.resetAdminSetting('LAUNCH_PHASE'),
  get: () => A.adminSettings(),
}[plan.call];
call().then(d => console.log(JSON.stringify({ok:true, calls:calls.length, data:d})),
            e => console.log(JSON.stringify({ok:false, calls:calls.length, status:e.status, code:e.code})));
'''

CF_502 = [502, "<!DOCTYPE html><html><title>502 Bad Gateway</title></html>"]
OK = [200, '{"key":"LAUNCH_PHASE","old":3,"new":1,"changed":true}']


def run_js(call, steps):
    import json
    out = subprocess.run(["node", "-e", HARNESS, str(API2), json.dumps({"call": call, "steps": steps})],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_reset_survives_cloudflare_502_during_restart():
    got = run_js("reset", [CF_502, CF_502, OK])          # 2 lần 502 (webapp đang khởi động), lần 3 trả lời
    assert got["ok"] and got["calls"] == 3 and got["data"]["new"] == 1


def test_gives_up_after_five_retries():
    got = run_js("reset", [CF_502])
    assert (got["ok"], got["calls"], got["status"]) == (False, 6, 502)


def test_server_json_502_is_a_real_answer_not_retried():
    got = run_js("reset", [[502, '{"error":"bill_send_failed"}']])
    assert (got["ok"], got["calls"], got["code"]) == (False, 1, "bill_send_failed")


def test_get_network_error_retries_twice_then_reports_but_writes_report_at_once():
    """EDGERETRY 10/12 (thay luật cũ «lỗi mạng báo ngay»): GET thử lại 1 lần (1 s); 502/530 thì 15 s; lệnh ghi vẫn báo ngay."""
    got = run_js("get", ["net", [200, '{"groups":[]}']])
    assert got["ok"] and got["calls"] == 2
    got = run_js("get", ["net"])
    assert (got["ok"], got["calls"], got["status"]) == (False, 2, 0)      # 1 lan thu lai (1 s) roi bao loi
    got = run_js("reset", ["net", OK])
    assert (got["ok"], got["calls"], got["status"]) == (False, 1, 0)


def test_cloudflare_530_without_json_is_retried_like_502():
    got = run_js("get", [[530, "error code: 1033"], [200, '{"groups":[]}']])
    assert got["ok"] and got["calls"] == 2


def test_get_also_retries_cloudflare_502():
    got = run_js("get", [CF_502, [200, '{"groups":[]}']])
    assert got["ok"] and got["calls"] == 2


# ---- 3. landing/deploy.py trên console cp1252 -------------------------------------------------------------------------

SNIPPET = ("import sys; sys.path.insert(0, %r); import deploy; %s"
           "print('Giai đoạn ra mắt ✓ ⛅')")


def _run_cp1252(call_fix):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["PYTHONIOENCODING"] = "cp1252"                    # giống console Windows mặc định
    code = SNIPPET % (str(ROOT / "landing"), "deploy.utf8_console(); " if call_fix else "")
    return subprocess.run([sys.executable, "-c", code], capture_output=True, env=env, timeout=60)


def test_deploy_console_cp1252_without_fix_fails():
    assert _run_cp1252(False).returncode != 0            # bằng chứng lỗi cũ: UnicodeEncodeError


def test_deploy_console_cp1252_with_fix_prints():
    r = _run_cp1252(True)
    assert r.returncode == 0, r.stderr
    assert "Giai đoạn ra mắt ✓ ⛅" in r.stdout.decode("utf-8")


def test_deploy_main_calls_utf8_console_first():
    src = (ROOT / "landing" / "deploy.py").read_text(encoding="utf-8")
    body = src.split("def main(argv=None):", 1)[1]
    assert body.lstrip().startswith("utf8_console()")
