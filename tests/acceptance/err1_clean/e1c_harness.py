"""Shared harness for the ERR1-CLEAN acceptance tests (gate round 0, G1/G9).

ERR1-CLEAN = the follow-up of lane ERR1 (593e2c9): every place where the mini
app shows an error to the broker is guarded by a test that renders the real
page code, dead error code is removed, and the client note sheet shows the
server's own sentence. Spec: _spec_err1_clean.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass with product code
and with the guard test file named in the spec (tests/test_err1_clean_sites.py).

Two tools:
  * run_in_copy(): copies the tree to a temporary folder, optionally rewrites
    one v2 JS file there (a mutation from e1c_mutations.py), runs the given
    test files in ONE pytest process with its own temporary BOT_DB_PATH, and
    returns the outcome. The working files are never touched.
  * run_node(): runs a node driver against the real v2 JS files.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
GUARD_FILE = "tests/test_err1_clean_sites.py"
# Test files ERR1 (593e2c9) added or edited; under an equivalent rewrite of
# the page files they must stay green (a source grep would turn red).
ERR1_TEST_FILES = [
    "tests/test_miniapp_u1b.py", "tests/test_miniapp_u1b2.py", "tests/test_miniapp_u1c.py",
    "tests/test_miniapp_u1e.py", "tests/test_miniapp_fresh_after_write.py",
    "tests/test_v2_errors.py", "tests/test_err1_round4.py",
]
_IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", ".pytest_cache", "*.db", "*.sqlite", "*.db-*", "node_modules",
    "stitch_ui", "TrueNestAssistant", ".coord", ".wrangler", "_norm", "acceptance")


def read_sources():
    from e1c_mutations import FILES
    return {f: (V2 / f).read_text(encoding="utf-8") for f in FILES}


def make_copy(tag):
    dst = Path(tempfile.mkdtemp(prefix=f"e1c_{tag}_"))
    tree = dst / "tree"
    shutil.copytree(ROOT, tree, ignore=_IGNORE)
    return tree


def run_pytest(tree, files):
    """Run the given test files in one pytest process inside the copy."""
    present = [f for f in files if (tree / f).exists()]
    if not present:
        return {"rc": None, "failed": [], "summary": "no test file present: " + ", ".join(files)}
    env = os.environ.copy()
    fd, dbp = tempfile.mkstemp(suffix=".sqlite", prefix="e1c_db_")
    os.close(fd)
    os.unlink(dbp)
    env["BOT_DB_PATH"] = dbp
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("WEBAPP_PORT", None)
    env.pop("PYTEST_ADDOPTS", None)
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        "--no-header", "-rf", *present],
                       cwd=str(tree), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    out = p.stdout + p.stderr
    failed = sorted(set(re.findall(r"^FAILED (\S+)", out, re.M)))
    lines = [ln for ln in out.splitlines() if re.search(r"\d+ (passed|failed|error)", ln)]
    return {"rc": p.returncode, "failed": failed,
            "summary": lines[-1] if lines else out[-600:], "files": present}


def write_v2(tree, file, text):
    with open(tree / "webapp" / "static" / "v2" / file, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def read_v2(tree, file):
    with open(tree / "webapp" / "static" / "v2" / file, encoding="utf-8", newline="") as fh:
        return fh.read()


# --------------------------------------------------------------------------
# node driver for the client note sheet (pages-forms.js F.noteSheet)
# --------------------------------------------------------------------------
NOTE_DRIVER = r'''
const fs = require('fs'), vm = require('vm'), path = require('path');
const a = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const noop = () => {};
function el(extra) {
  const h = {};
  return Object.assign({ innerHTML: '', textContent: '', hidden: false, disabled: false, value: '',
    classList: { toggle: noop, add: noop, remove: noop, contains: () => false },
    addEventListener: (t, f) => { (h[t] = h[t] || []).push(f); },
    fire: (t, ev) => (h[t] || []).forEach(f => f(ev || {})),
    querySelector: () => null, querySelectorAll: () => [], setAttribute: noop, getAttribute: () => null,
    appendChild: noop, removeChild: noop, focus: noop }, extra || {});
}
global.window = global;
global.document = { createElement: () => el(), getElementById: () => null, body: el(), addEventListener: noop,
  querySelector: () => null, querySelectorAll: () => [] };
global.TrueNestPlatform = { authParams: () => ({ broker_id: 1 }), initData: () => '', authMode: () => 'demo',
  haptic: { tap: noop, select: noop, success: noop, error: noop }, confirm: (m, cb) => cb(true) };
global.TrueNestApp = { route: noop, refreshChrome: noop, go: noop };
const calls = [];
global.fetch = (url, init) => { calls.push({ url, method: init && init.method });
  return Promise.resolve({ ok: false, status: a.status, text: () => Promise.resolve(a.body) }); };
const out = {};
try {
  for (const f of ['ui2.js', 'api2.js', 'forms.js', 'pages-forms.js'])
    vm.runInThisContext(fs.readFileSync(path.join(a.v2, f), 'utf8'), { filename: f });
  const UI = window.TrueNestUI, F = window.TrueNestForms;
  const els = { '#n-text': el({ value: a.note }), '[data-err]': el({ hidden: true }), '[data-ok]': el(),
    '[data-count]': el(), '[data-cancel]': el() };
  UI.sheet = (title, build) => { const body = el({ querySelector: s => els[s] || null }); build(body, { close: noop }); };
  F.noteSheet('c1', noop);
  els['[data-ok]'].fire('click');
  setTimeout(() => { out.err = els['[data-err]'].textContent; out.hidden = els['[data-err]'].hidden;
    out.calls = calls; console.log(JSON.stringify(out)); }, 60);
} catch (err) { out.error = String(err && err.stack || err); console.log(JSON.stringify(out)); }
'''

FORMS_EXPORT_DRIVER = r'''
const fs = require('fs'), vm = require('vm'), path = require('path');
const v2 = process.argv[1];
const noop = () => {};
global.window = global;
global.document = { createElement: () => ({}), getElementById: () => null, body: {}, addEventListener: noop };
global.TrueNestPlatform = { authParams: () => null, initData: () => '', haptic: {} };
global.TrueNestApp = { route: noop };
const out = {};
try {
  for (const f of ['ui2.js', 'api2.js', 'forms.js'])
    vm.runInThisContext(fs.readFileSync(path.join(v2, f), 'utf8'), { filename: f });
  out.exports = Object.keys(window.TrueNestForms || {}).sort();
} catch (err) { out.error = String(err && err.stack || err); }
console.log(JSON.stringify(out));
'''


def run_node(driver, *args):
    p = subprocess.run(["node", "-e", driver, *[str(x) for x in args]],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (p.stderr or p.stdout)[-2000:]}


def note_sheet(tmp_path, status, body, note="Khách hẹn xem thứ bảy"):
    spec = {"v2": str(V2), "status": status,
            "body": body if isinstance(body, str) else json.dumps(body, ensure_ascii=False),
            "note": note}
    arg = Path(tmp_path) / "note_args.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return run_node(NOTE_DRIVER, arg)
