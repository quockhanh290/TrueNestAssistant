import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp/static/v2"
def run_node(script, *args):
    env = os.environ.copy()
    env["BOT_DB_PATH"] = str(Path(os.environ.get("TEMP", ".")) / "tn_err1_unused.sqlite")
    return subprocess.run(["node", "-e", script, *map(str, args)], cwd=ROOT,
                          env=env, text=True, capture_output=True, check=True).stdout


def test_error_map_real_renderer_covers_server_codes_and_hides_raw_values():
    script = r"""
const fs = require('fs'), vm = require('vm');
const source = fs.readFileSync(process.argv[1], 'utf8');
global.window = {document: {getElementById: () => null, createElement: () => ({})},
  TrueNestPlatform: {authMode: () => 'telegram', haptic: {success(){}, select(){}, error(){}, tap(){}}}};
vm.runInThisContext(source);
const UI = window.TrueNestUI;
const codes = ['unauthorized','server_error','key_reused','idempotency_key_required',
  'bad_json','body_must_be_object','bad_content_length','empty_photo','incomplete_body',
  'invalid_image','photo_store_failed','photo_not_found','banned','debt','own','no_inventory',
  'not_an_id','legacy_status','in_the_past','too_long','unknown_placeholder','unknown_code'];
for (const code of codes) {
  const e = {status: 400, code, data: {error: code}};
  const text = UI.errorText(e);
  if (!text || text.includes(code)) throw new Error('raw code leaked: ' + code);
  const html = UI.errorState(e, 'dữ liệu');
  if (html.includes(code)) throw new Error('raw code in DOM: ' + code);
}
const server = UI.errorText({status: 409, code: 'debt', data: {error: 'debt', error_vi: 'Server refusal.'}});
if (server !== 'Server refusal.') throw new Error('server text was not preserved');
for (const error_vi of ['debt_pending', 'HTTP 500']) {
  const text = UI.errorText({status: 500, code: 'server_error', data: {error_vi}});
  if (text.includes(error_vi)) throw new Error('raw server text leaked: ' + error_vi);
}
if (UI.errorText({status: 401, code: 'whatever'}).includes('whatever')) throw new Error('401 leaked');
console.log('PASS map and renderer');
"""
    out = run_node(script, V2 / "ui2.js")
    assert "PASS map and renderer" in out
    mutated = (V2 / "ui2.js").read_text(encoding="utf-8").replace(
        "return serverText;", "return UNKNOWN_ERROR;", 1)
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
        handle.write(mutated)
        mutated_path = Path(handle.name)
    try:
        red = subprocess.run(["node", "-e", script, str(mutated_path)], cwd=ROOT,
                             text=True, capture_output=True)
    finally:
        mutated_path.unlink(missing_ok=True)
    assert red.returncode != 0

