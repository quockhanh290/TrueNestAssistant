"""ERR1 contract: each UI layer must render through the shared error map."""
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp/static/v2"


JS = r'''
const fs = require('fs'), vm = require('vm');
function fn(src, name) {
  const mark = 'function ' + name + '(';
  const start = src.indexOf(mark);
  if (start < 0) throw new Error('missing ' + name);
  const open = src.indexOf('{', start); let depth = 0, quote = null;
  for (let i = open; i < src.length; i++) {
    const c = src[i], p = src[i - 1];
    if (quote) { if (c === quote && p !== '\\') quote = null; continue; }
    if (c === "'" || c === '"') { quote = c; continue; }
    if (c === '{') depth++;
    if (c === '}' && --depth === 0) return src.slice(start, i + 1);
  }
  throw new Error('unclosed ' + name);
}
const source = fs.readFileSync(process.argv[1], 'utf8');
const helper = process.argv[2];
global.window = { document: {}, TrueNestPlatform: {} };
vm.runInThisContext(fs.readFileSync(process.argv[3], 'utf8'));
const UI = window.TrueNestUI;
const ctx = { UI, esc: x => String(x), toolRows: () => '', ctxRow: () => '', st: {},
  API: {}, PF: {haptic:{}}, app: {banner(){}}, banner(){}, root:{} };
const code = helper === 'reasonText' ? '(' + fn(source, helper) + ')' : '(' + fn(source, helper) + ')';
const f = vm.runInNewContext(code, ctx);
const e = {status: 400, code: 'bad_field', data: {error: 'bad_field', reason: 'out_of_range'}};
const out = helper === 'reasonText' ? f('out_of_range') : f(e);
if (typeof out !== 'string' || !out.includes('Giá trị')) throw new Error(helper + ' bypassed errorText: ' + out);
if (out.includes('bad_field') || out.includes('out_of_range')) throw new Error('raw code leaked');
console.log('PASS ' + helper);
'''


def _run(path, helper, mutation=None):
    text = path.read_text(encoding="utf-8")
    if mutation:
        old, new = mutation
        assert old in text, f"mutation target missing in {path.name}"
        text = text.replace(old, new, 1)
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
        f.write(text)
        temp = Path(f.name)
    try:
        return subprocess.run(["node", "-e", JS, str(temp), helper, str(V2 / "ui2.js")],
                              cwd=ROOT, text=True, capture_output=True)
    finally:
        temp.unlink(missing_ok=True)


def test_every_ui_file_uses_real_shared_renderer_and_mutation_turns_red():
    cases = [
        ("forms.js", "reasonText", ("UI.errorText({ code: r })", "r.message")),
        ("pages-forms.js", "noteError", ("return UI.errorText(e);", "return e.message;")),
        ("pages-listings.js", "mutateError", ("return UI.errorText(e);", "return e.message;")),
        ("pages-lists.js", "vwErr", ("return UI.errorText(e);", "return e.message;")),
        ("pages-more.js", "askText", ("function askText(e) {\n      return UI.errorText(e);", "function askText(e) {\n      return e.message;")),
    ]
    for name, helper, mutation in cases:
        path = V2 / name
        assert _run(path, helper).returncode == 0, _run(path, helper).stderr
        assert _run(path, helper, mutation).returncode != 0, name

    # templates has several route-local errorHtml callbacks; exercise the first
    # real callback with a fake DOM-independent renderer and the same mutation.
    path = V2 / "pages-tools.js"
    source = path.read_text(encoding="utf-8")
    start = source.index("errorHtml: function (e) {")
    body = source[start:source.index("\n      }", start) + 8]
    body = "function errorHtml(e) " + body.split("errorHtml: function (e) ", 1)[1]
    script = JS.replace("const code = helper === 'reasonText' ? '(' + fn(source, helper) + ')' : '(' + fn(source, helper) + ')';", "const code = '(' + process.env.ERR_FN + ')';")
    import os
    env = os.environ.copy(); env["ERR_FN"] = body
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
        f.write(source); temp = Path(f.name)
    try:
        ok = subprocess.run(["node", "-e", script, str(temp), "errorHtml", str(V2 / "ui2.js")], cwd=ROOT, env=env, text=True, capture_output=True)
        assert ok.returncode == 0, ok.stderr
        env["ERR_FN"] = body.replace("UI.errorText(e)", "e.message", 1)
        red = subprocess.run(["node", "-e", script, str(temp), "errorHtml", str(V2 / "ui2.js")], cwd=ROOT, env=env, text=True, capture_output=True)
        assert red.returncode != 0, "pages-tools.js"
    finally:
        temp.unlink(missing_ok=True)
