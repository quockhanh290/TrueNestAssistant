import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pregate", ROOT / "scripts/dev/pregate.py")
pregate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pregate)


@pytest.fixture(autouse=True)
def cleanup_pregate_temp_dirs():
    yield
    pregate.cleanup_pregate_test_dirs()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=True)


def repo_with_base(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    write(tmp_path / "app.py", "VALUE = 1\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "base")
    return git(tmp_path, "rev-parse", "HEAD").stdout.strip()


def test_c1_excludes_lane_scratch_and_keeps_deleted(monkeypatch, tmp_path):
    monkeypatch.setattr(pregate, "_run", lambda cmd, cwd, env=None: pregate.Proc(
        0, "deleted.py\nTASK.md\n_norm/x.py\ntests/_tmp_db_guard_x.py\nnew.py\n"))
    errors, names = pregate.check_c1(tmp_path, "base")
    assert not errors
    assert names == ["deleted.py", "new.py"]


def test_import_scan_matches_package_forms(tmp_path):
    write(tmp_path / "tests/test_x.py", "from db import listings\n\ndef test_x():\n    assert 1 == 1\n")
    assert pregate._test_files_and_modules(tmp_path, ["db/listings.py"]) == ["tests/test_x.py"]


def test_c2_skipped_is_not_error_and_empty_collection_is_error(tmp_path):
    write(tmp_path / "tests/test_x.py", "import pytest\n@pytest.mark.skip\ndef test_skip(): pass\n")
    errors, results, _ = pregate.check_c2(tmp_path, ["tests/test_x.py"])
    assert not errors
    assert results["tests/test_x.py"]["skipped"] == 1
    write(tmp_path / "tests/test_empty.py", "x = 1\n")
    errors, results, _ = pregate.check_c2(tmp_path, ["tests/test_empty.py"])
    assert errors and results["tests/test_empty.py"]["error"] == 1


def test_deleted_file_is_skipped_by_c6(tmp_path):
    assert pregate.check_c6(tmp_path, ["tests/test_deleted.py"]) == []


def test_c6_unittest_and_loop_guards(tmp_path):
    path = tmp_path / "tests/test_good.py"
    write(path, """import unittest
class T(unittest.TestCase):
    def test_rows(self):
        rows = list(range(2))
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertTrue(row is not None)
""")
    assert pregate._fake_asserts(path) == []


def test_c6_literal_binding_requires_all_bindings(tmp_path):
    path = tmp_path / "tests/test_good.py"
    write(path, """def test_rows():
    rows = []
    rows = list(range(1))
    assert rows
""")
    assert pregate._fake_asserts(path) == []


def test_c6_flags_attribute_and_call_loops(tmp_path):
    path = tmp_path / "tests/test_bad.py"
    write(path, """def f(): return []
def test_rows(obj):
    for row in obj.rows:
        assert row is not None
    for row in f():
        assert row is not None
""")
    findings = pregate._fake_asserts(path)
    assert len(findings) == 2
    assert all(finding.startswith("WARN ") for finding in findings)


def test_c5_fixed_header_and_each_block_header(tmp_path):
    write(tmp_path / "app.py", "A = 1\nB = 2\n")
    write(tmp_path / "_manual_merge_one.md", """TARGET: app.py | MODE: after | ANCHOR: A = 1
```python
C = 3
```
TARGET: app.py | MODE: after | ANCHOR: MISSING
```python
D = 4
```
""")
    errors = pregate.check_c5(tmp_path)
    assert errors and "occurs 0" in errors[0]


def test_c5_rejects_unparsed_manual_block(tmp_path):
    write(tmp_path / "app.py", "A = 1\n")
    write(tmp_path / "_manual_merge_one.md", "```python\nA = 2\n```\n")
    assert pregate.check_c5(tmp_path)


def test_c5_manual_heading_without_fence_is_rejected(tmp_path):
    write(tmp_path / "notes.md", "# Manual merge\nNo fenced block.\n")
    assert "zero parsed blocks" in pregate.check_c5(tmp_path)[0]


def test_c5_replace_removes_anchor_through_end_and_compiles(tmp_path):
    write(tmp_path / "app.py", "A = 1\nbroken =\nC = 3\n")
    write(tmp_path / "_manual_merge_one.md", """TARGET: app.py | MODE: replace | ANCHOR: A = 1
END: C = 3
```python
A = 2
```
""")
    assert pregate.check_c5(tmp_path) == []


def test_c4_only_evaluates_marked_xfails_and_rejects_import_error(tmp_path):
    path = tmp_path / "tests/test_mix.py"
    write(path, """import pytest
def test_normal():
    assert True
@pytest.mark.xfail(strict=True)
def test_good_xfail():
    assert False
@pytest.mark.xfail(strict=True)
def test_bad_xfail():
    from no_such_function_gate import missing
    missing()
""")
    cached = pregate._run_files(tmp_path, ["tests/test_mix.py"])
    errors, _ = pregate.check_c4(tmp_path, ["tests/test_mix.py"], cached)
    assert any("test_bad_xfail" in error for error in errors)
    assert not any("test_normal" in error for error in errors)


def test_c6_fixture_tuple_with_and_literal_container_loops_are_not_fake(tmp_path):
    path = tmp_path / "tests/test_good.py"
    write(path, """def test_rows(thing):
    a, b = divmod(7, 2)
    with open(__file__) as handle:
        value = handle.read()
    rows = [1, 2]
    for row in rows:
        assert row in rows
    assert thing
""")
    assert pregate._fake_asserts(path) == []


def test_c8_uses_utf8_child_and_crash_guard(tmp_path, monkeypatch, capsys):
    base = repo_with_base(tmp_path)
    write(tmp_path / "scripts/dev/sep_check.py", "print('cảnh báo — hợp lệ')\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pregate, "check_c1", lambda *args: ([], []))
    monkeypatch.setattr(pregate, "check_c2", lambda *args, **kwargs: ([], {}, []))
    monkeypatch.setattr(pregate, "check_c3", lambda *args: ([], {}, []))
    monkeypatch.setattr(pregate, "check_c4", lambda *args, **kwargs: ([], {}))
    monkeypatch.setattr(pregate, "check_c5", lambda *args: [])
    monkeypatch.setattr(pregate, "check_c6", lambda *args: [])
    monkeypatch.setattr(pregate, "check_c7", lambda *args: [])
    old = os.environ.pop("PYTHONIOENCODING", None)
    try:
        assert pregate.main(["--base", base]) == 0
    finally:
        if old is not None:
            os.environ["PYTHONIOENCODING"] = old
    output = capsys.readouterr().out
    assert "PASS C8" in output
    assert "cảnh báo" in output


def test_main_clean_repo_returns_zero_and_prints_eight_lines(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 8
    assert all(line.startswith(("PASS", "SKIP")) for line in lines)


def test_main_bad_repo_returns_one_and_names_check(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    monkeypatch.chdir(tmp_path)
    write(tmp_path / "tests/test_bad.py", "def test_bad():\n    assert True\n")
    result = pregate.main(["--base", base])
    output = capsys.readouterr().out
    assert result == 1
    assert "FAIL C6" in output


@pytest.mark.parametrize("check, marker", [(f"check_c{i}", f"FAIL C{i}") for i in range(1, 8)])
def test_main_check_crash_is_reported_and_does_not_abort(monkeypatch, tmp_path, capsys, check, marker):
    base = repo_with_base(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pregate, check, lambda *args: (_ for _ in ()).throw(RuntimeError("boom")))
    result = pregate.main(["--base", base])
    output = capsys.readouterr().out
    assert result == 1 and marker in output and "C8" in output


def test_main_c8_crash_is_reported_and_does_not_abort(monkeypatch, tmp_path, capsys):
    base = repo_with_base(tmp_path)
    write(tmp_path / "scripts/dev/sep_check.py", "print('ok')\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pregate, "check_c1", lambda root, base: ([], []))
    monkeypatch.setattr(pregate, "check_c2", lambda root, names, cached=None, base=None, run_cache=None: ([], {}, []))
    monkeypatch.setattr(pregate, "check_c3", lambda root, base, names: ([], {}, []))
    monkeypatch.setattr(pregate, "check_c4", lambda root, names, cached=None: ([], {}))
    monkeypatch.setattr(pregate, "check_c5", lambda root, base=None: [])
    monkeypatch.setattr(pregate, "check_c6", lambda root, names: [])
    monkeypatch.setattr(pregate, "check_c7", lambda claims_path, results: [])
    original_run = pregate._run
    def broken_run(cmd, cwd, env=None):
        if "sep_check.py" in " ".join(map(str, cmd)):
            raise RuntimeError("boom")
        return original_run(cmd, cwd, env)
    monkeypatch.setattr(pregate, "_run", broken_run)
    assert pregate.main(["--base", base]) == 1
    fails = [line for line in capsys.readouterr().out.splitlines() if line.startswith("FAIL")]
    assert fails and all(line.startswith("FAIL C8: crashed") for line in fails)


def test_child_env_preserves_playwright_browsers_path(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "real-local"))
    monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH", raising=False)
    env = pregate._env_for(tmp_path)
    assert env["LOCALAPPDATA"] == str(tmp_path / "home" / "LocalAppData")  # pregate.py:178 isolates child app data
    assert env["PLAYWRIGHT_BROWSERS_PATH"] == str(tmp_path / "real-local" / "ms-playwright")  # pregate.py:183 preserves browser discovery


def test_c6_collects_nonliteral_bindings_before_asserts(tmp_path):
    path = tmp_path / "tests/test_bindings.py"
    write(path, """def test_file_value():
    v = 0
    with open(__file__) as handle:
        v = handle.read()
    assert v

def test_augmented_value():
    n = 0
    n += len(__file__)
    assert n

def test_loop_value():
    last = None
    for last in open(__file__):
        pass
    assert last

def test_literal_only():
    v = 1
    assert v
""")
    errors = pregate._fake_asserts(path)
    assert len(errors) == 1 and errors[0].endswith(":20: assert name bound only to literals")


def test_c6_loop_guard_uses_only_assert_or_if_test(tmp_path):
    path = tmp_path / "tests/test_loops.py"
    write(path, """import json
def test_bad_print_guard():
    rows = json.loads('[1]')
    if rows is not None:
        print(rows)
    for row in rows:
        assert row

def test_bad_outer_guard():
    rows = json.loads('[1]')
    if json:
        for row in rows:
            assert row

def test_good_len_guard():
    rows = json.loads('[1]')
    assert len(rows) == 1
    for row in rows:
        assert row
""")
    errors = pregate._fake_asserts(path)
    warnings = [error for error in errors if "possibly empty loop" in error]
    assert len(warnings) == 2
    assert all(error.startswith("WARN ") for error in warnings)


def test_main_c6_loop_warning_does_not_set_failure_exit_code(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_loop.py", "import json\ndef test_loop():\n    rows = json.loads('[]')\n    for row in rows:\n        assert row\n")
    monkeypatch.chdir(tmp_path)
    result = pregate.main(["--base", base])
    output = capsys.readouterr().out
    assert result == 0
    assert "WARN C6:" in output
    assert "FAIL C6:" not in output


def test_c5_zero_blocks_is_reported_per_file_through_main(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "app.py", "A = 1\n")
    write(tmp_path / "_manual_merge_ok.md", "TARGET: app.py | MODE: after | ANCHOR: A = 1\n```python\nB = 2\n```\n")
    write(tmp_path / "NOTES.md", "# Manual merge\n")
    monkeypatch.chdir(tmp_path)
    result = pregate.main(["--base", base])
    output = capsys.readouterr().out
    assert result == 1 and "FAIL C5" in output and "NOTES.md" in output


def test_c2_new_file_failure_is_not_labelled_red_at_base(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_new.py", "def test_new():\n    assert 1 == 2\n")
    monkeypatch.chdir(tmp_path)
    result = pregate.main(["--base", base])
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("FAIL C2"))
    assert result == 1 and "also red at base" not in line


def test_c2_existing_failure_is_labelled_red_at_base(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_old.py", "def test_old():\n    assert 2 == 3\n")
    git(tmp_path, "add", "tests/test_old.py")
    git(tmp_path, "commit", "-qm", "old failing test")
    base = git(tmp_path, "rev-parse", "HEAD").stdout.strip()
    write(tmp_path / "tests/test_old.py", "def test_old():\n    assert 1 == 2\n")
    monkeypatch.chdir(tmp_path)
    result = pregate.main(["--base", base])
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("FAIL C2"))
    assert result == 1 and "also red at base" in line


def test_c4_reuses_c2_normal_run(tmp_path, monkeypatch):
    base = repo_with_base(tmp_path)
    log = tmp_path / "imports.log"
    write(tmp_path / "tests/test_x.py", "from pathlib import Path\nPath(r'%s').open('a').write(str(Path.cwd()) + '\\n')\nimport pytest\n@pytest.mark.xfail(strict=True)\ndef test_x():\n    assert 1 == 2\n" % log)
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 0
    assert log.read_text(encoding="utf-8").splitlines().count(str(tmp_path)) == 2  # C2 normal plus C4 --runxfail


def test_c4_detects_passing_module_xfail_through_main(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_x.py", "import pytest\npytestmark = pytest.mark.xfail\ndef test_x():\n    assert True\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C4" in capsys.readouterr().out


def test_c4_detects_passing_decorator_xfail_through_main(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_x.py", "import pytest\n@pytest.mark.xfail(reason='pending')\ndef test_x():\n    assert True\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C4" in capsys.readouterr().out


def test_c4_detects_passing_param_xfail_through_main(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_x.py", "import pytest\n@pytest.mark.parametrize('value', [pytest.param(2, marks=pytest.mark.xfail)])\ndef test_x(value):\n    assert value == 2\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C4" in capsys.readouterr().out


def test_main_c1_exit_code_is_owned_by_c1(tmp_path, capsys, monkeypatch):
    repo_with_base(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", "missing-base"]) == 1
    assert "FAIL C1" in capsys.readouterr().out


def test_main_c2_exit_code_is_owned_by_c2(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_new.py", "def test_new():\n    assert 1 == 2\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C2" in capsys.readouterr().out


def test_main_c3_exit_code_is_owned_by_c3(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_new.py", "from helper import value\ndef test_new():\n    assert value == 1\n")
    write(tmp_path / ".gitignore", "helper.py\n")
    write(tmp_path / "helper.py", "value = 1\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C3" in capsys.readouterr().out


def test_main_c4_exit_code_is_owned_by_c4(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_x.py", "import pytest\n@pytest.mark.xfail(strict=True)\ndef test_x():\n    raise ImportError('broken blocker')\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C4" in capsys.readouterr().out


def test_main_c5_exit_code_is_owned_by_c5(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "_manual_merge_bad.md", "TARGET: app.py | MODE: after | ANCHOR: MISSING\n```python\nX = 1\n```\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C5" in capsys.readouterr().out


def test_main_c6_exit_code_is_owned_by_c6(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_bad.py", "def test_bad():\n    assert True\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C6" in capsys.readouterr().out


def test_main_c7_exit_code_is_owned_by_c7(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "tests/test_ok.py", "def test_ok():\n    assert True\n")
    write(tmp_path / "claims.json", '{"files": {"tests/test_ok.py": {"passed": 2}}}\n')
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base, "--claims", "claims.json"]) == 1
    assert "FAIL C7" in capsys.readouterr().out


def test_main_c8_exit_code_is_owned_by_c8(tmp_path, capsys, monkeypatch):
    base = repo_with_base(tmp_path)
    write(tmp_path / "scripts/dev/sep_check.py", "print('FAIL from separation')\nraise SystemExit(1)\n")
    monkeypatch.chdir(tmp_path)
    assert pregate.main(["--base", base]) == 1
    assert "FAIL C8" in capsys.readouterr().out


def test_c8_utf8_pipe_is_verified_in_subprocess(tmp_path):
    base = repo_with_base(tmp_path)
    write(tmp_path / "scripts/dev/sep_check.py", "print('cảnh báo — hợp lệ')\n")
    env = os.environ.copy()
    env.pop("PYTHONIOENCODING", None)
    result = subprocess.run([os.sys.executable, str(ROOT / "scripts/dev/pregate.py"), "--base", base],
                            cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=False, check=False)
    output = result.stdout.decode("utf-8")
    lines = output.splitlines()
    assert result.returncode == 0 and len(lines) == 8 and "cảnh báo — hợp lệ" in lines[-1]
