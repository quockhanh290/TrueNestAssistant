r"""PRONOUN-1 acceptance: the full-string scanner becomes a permanent gate
(owner 23/10, Q5). Spec section A6.

Interface pinned here:
- scripts/dev/pron_check.py (product code, not under tests/):
  - scan_source(rel, src) -> list of rows (rel, line, kind, text); kind is
    "address" (a sentence with a fixed anh / chị / bạn / anh/chị),
    "second_rule" (a bare word used as a default or a mapping) or
    "column_read" (the pronoun column read outside db/brokers.py). rel is the
    posix path from the repo root; .js files are read as JS with escapes
    decoded.
  - scan_tree(root) -> the rows of every product file (the .py files at the
    root, in db/ and in webapp/, and webapp/static/v2/*.js).
  - EXEMPTIONS: the one list of what is not an address, each entry a dict with
    a non-empty "what" and a non-empty "reason" (renter text, anh em, Anh =
    English, example names, bạn = friend, 2 bạn, the pronoun choice sites).
- scripts/dev/pregate.py: "C9" in CHECKS and check_c9(root, base, names) ->
  list of finding strings, one per row of a changed file that is not in the
  same file at base (so an old row that a lane only moves is not reported,
  and a new one always is).
- tests/test_pron_check.py: a normal test that runs scan_tree on the repo and
  fails on any row in a .py file (PRONOUN-2 extends it to .js).
"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def _load(rel, name):
    path = ROOT / rel
    assert path.exists(), f"{rel} missing"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PLANTED = r'''
A = "Anh gửi ảnh giúp em nhé"
B = "Gói này không cao hơn gói anh/chị đang dùng."
C = "anh em nào có căn reply nhé"
D = "Bài tiếng Anh đã sẵn sàng"
E = "Ví dụ: chị Lan 0905123456"
F = "Đợi bên kia xác nhận nữa là em kết nối 2 bạn nhé"
G = r"(?<!\w)anh(?!\w)"
H = "Rủ bạn bè cùng dùng nhé"
def f(b):
    return b.get("pronoun") or "anh"
'''
PLANTED_RENTER = '''
def build_client_message(c):
    return "Anh/chị ưng căn nào để em sắp xếp đi xem ạ?"
def link_missing_line():
    return "Anh gửi lại link giúp em nhé"
'''
PLANTED_MULTI = '''
TEMPLATES = {"short": {"vi": "Chào {client}, em gửi {pronoun} {count} căn nhé"}}
NO_NAME_TEMPLATES = {"short": {"vi": "Chào bạn! Em gửi bạn {count} căn nhé"}}
def client_pronoun(pn):
    return pn if pn in {"anh", "chị"} else "anh/chị"
def fill_template(key, client):
    return (client or {}).get("name") or "anh/chị"
def dead_link_line():
    return "Anh gửi lại link giúp em nhé"
'''


def _kinds(rows, kind):
    return sorted(r[3] for r in rows if r[2] == kind)


def test_scanner_flags_new_text_and_keeps_the_exemptions():
    pc = _load("scripts/dev/pron_check.py", "pron_check_acc")
    rows = pc.scan_source("feat_new.py", PLANTED)
    assert all(r[0] == "feat_new.py" for r in rows), rows
    assert _kinds(rows, "address") == sorted(["Anh gửi ảnh giúp em nhé",
                                              "Gói này không cao hơn gói anh/chị đang dùng."]), rows
    assert _kinds(rows, "second_rule") == ["anh"], rows
    assert [r[1] for r in rows if r[2] == "column_read"] == [11], rows
    # renter text: exempt by its function in the composer, whole file for the
    # /s/ page and the templates; the broker line next to it still counts
    rows = pc.scan_source("db/send_message.py", PLANTED_RENTER)
    assert [(r[2], r[3]) for r in rows] == [("address", "Anh gửi lại link giúp em nhé")], rows
    # Refreshed on 3d84d4a: MULTI's renter template tables, the template filler
    # and the renter address rule in db/send_message.py are renter text (spec
    # section 0 and A6); a broker line in the same file still counts.
    rows = pc.scan_source("db/send_message.py", PLANTED_MULTI)
    assert [(r[2], r[3]) for r in rows] == [("address", "Anh gửi lại link giúp em nhé")], rows
    for rel in ("webapp/share.py", "listings/templates_core.py"):
        assert pc.scan_source(rel, 'X = "Anh/chị xem căn này nhé"\n') == [], rel
    # db/brokers.py owns the words and the column
    assert pc.scan_source("db/brokers.py", 'def f(b):\n    return b.get("pronoun") or "bạn"\n') == []
    # JS: escapes are decoded
    rows = pc.scan_source("webapp/static/v2/x.js", "var x = 'B\\u1ea1n ch\\u01b0a c\\u00f3 m\\u1eabu.';\n")
    assert _kinds(rows, "address") == ["Bạn chưa có mẫu."], rows


def test_every_exemption_says_why():
    pc = _load("scripts/dev/pron_check.py", "pron_check_acc2")
    ex = pc.EXEMPTIONS
    assert isinstance(ex, (list, tuple)) and len(ex) >= 6, ex
    bad = [e for e in ex if not (isinstance(e, dict) and str(e.get("what") or "").strip()
                                 and str(e.get("reason") or "").strip())]
    assert not bad, bad


def test_product_scanner_finds_no_python_row_in_the_repo():
    pc = _load("scripts/dev/pron_check.py", "pron_check_acc3")
    rows = [r for r in pc.scan_tree(ROOT) if r[0].endswith(".py")]
    assert rows == [], (len(rows), rows[:15])


def _git(cwd, *args):
    p = subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                        "-c", "core.autocrlf=false", *args],
                       cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, (args, p.stderr)
    return p.stdout.strip()


def test_pregate_c9_reports_only_new_rows(tmp_path):
    pg = _load("scripts/dev/pregate.py", "pregate_acc")
    assert "C9" in pg.CHECKS, pg.CHECKS
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "feat_a.py").write_text('OLD = "Anh gửi ảnh giúp em nhé"\n', encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "feat_a.py").write_text(
        '\n\nOLD = "Anh gửi ảnh giúp em nhé"\nNEW = "Chị xem lại giúp em nhé"\n'
        'FINE = "anh em nào có căn reply nhé"\n', encoding="utf-8")
    (repo / "feat_b.py").write_text('X = "Bạn thử lại sau nhé"\n', encoding="utf-8")
    found = pg.check_c9(repo, base, ["feat_a.py", "feat_b.py"])
    text = "\n".join(found)
    assert len(found) == 2, found
    assert "Chị xem lại giúp em nhé" in text and "Bạn thử lại sau nhé" in text, found
    assert "Anh gửi ảnh" not in text and "anh em" not in text, found
    assert pg.check_c9(repo, base, []) == []


def test_normal_test_runs_the_scanner():
    path = ROOT / "tests" / "test_pron_check.py"
    assert path.exists(), "tests/test_pron_check.py missing"
    assert "pron_check" in path.read_text(encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", str(path), "-q",
                        "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    assert p.returncode == 0, p.stdout[-2000:]
