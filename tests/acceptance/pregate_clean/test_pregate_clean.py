"""PREGATE-CLEAN acceptance tests (gate round 0, G1/G9). Written by the gate.

Codex may not edit, rename, skip or xfail this file (R21). Spec:
_spec_pregate_clean.md at the worktree root. Mutations: MUTATIONS.md here.

Every test is a strict xfail and is red on 2d7f582 with an AssertionError
under --runxfail. Each test first checks behaviour that is already right on
2d7f582 (controls), then the behaviour this lane adds.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PREGATE_PATH = ROOT / "scripts/dev/pregate.py"
LANE = "PREGATE-CLEAN"


def load_pregate():
    spec = importlib.util.spec_from_file_location("pregate_acc", PREGATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pregate = load_pregate()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)


def repo_with_base(path):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "Test")
    write(path / "app.py", "VALUE = 1\n")
    git(path, "add", ".")
    git(path, "commit", "-qm", "base")
    return git(path, "rev-parse", "HEAD").stdout.strip()


def loop_warning_lines(path):
    # pregate.py:504 prints loop findings as
    # "WARN <path>:<line>: assert inside possibly empty loop without guard for <iter>"
    found = pregate._fake_asserts(path)
    lines = set()
    for item in found:
        if "possibly empty loop" in item:
            assert item.startswith("WARN "), item  # owner 23/10: loop rule stays WARN only
            lines.add(int(item.rsplit(":", 2)[-2]))
    return lines


def no_assert_lines(path):
    # pregate.py:457 "<path>:<line>: test has no assertion or expected exception"
    return {int(item.rsplit(":", 2)[-2]) for item in pregate._fake_asserts(path)
            if item.endswith("test has no assertion or expected exception")}


def line_of(path, needle):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return number
    raise AssertionError(f"fixture line not found: {needle}")


def pregate_test_dirs(folder):
    return sorted(p.name for p in Path(folder).iterdir()
                  if p.is_dir() and p.name.startswith("pregate-test-"))


# ---------------------------------------------------------------- item 1: C6 loop guards

def test_c6_len_of_owner_name_guards_loop_over_its_method_call(tmp_path):
    path = tmp_path / "tests/test_loops.py"
    write(path, """
        def test_guarded_items(make):
            clients = make()
            assert len(clients) == 4
            for cid, row in clients.items():  # GUARDED-ITEMS
                assert row

        def test_guarded_values_by_gt(make):
            clients = make()
            assert len(clients) > 0
            for row in clients.values():  # GUARDED-VALUES
                assert row

        def test_unguarded_items(make):
            clients = make()
            for cid, row in clients.items():  # UNGUARDED-ITEMS
                assert row

        def test_guard_on_other_name(make):
            clients = make()
            other = make()
            assert len(other) == 2
            for row in clients.values():  # OTHER-NAME
                assert row

        def test_guard_after_loop(make):
            clients = make()
            for row in clients.items():  # AFTER-LOOP
                assert row
            assert len(clients) == 4
    """)
    warned = loop_warning_lines(path)
    must_warn = {line_of(path, "# UNGUARDED-ITEMS"), line_of(path, "# OTHER-NAME"),
                 line_of(path, "# AFTER-LOOP")}
    assert must_warn <= warned, (warned, must_warn)  # control: right on 2d7f582
    assert warned == must_warn, (warned, must_warn)  # new: GUARDED-* lines are not warned


def test_c6_self_assert_of_name_guards_loop(tmp_path):
    path = tmp_path / "tests/test_unit_loops.py"
    write(path, """
        import unittest

        class T(unittest.TestCase):
            def test_kinds(self):
                kinds = make()
                self.assertTrue(kinds)
                for k in kinds:  # SELF-NAME
                    self.assertIn(k, "ab")

            def test_items(self):
                rows = make()
                self.assertTrue(rows)
                for key, value in rows.items():  # SELF-METHOD
                    self.assertTrue(value)

            def test_len_equal(self):
                rows = make()
                self.assertEqual(len(rows), 2)
                for row in rows:  # SELF-LEN
                    self.assertTrue(row)

            def test_unguarded(self):
                kinds = make()
                for k in kinds:  # SELF-UNGUARDED
                    self.assertTrue(k)

            def test_guard_names_other(self):
                kinds = make()
                other = make()
                self.assertTrue(other)
                for k in kinds:  # SELF-OTHER
                    self.assertTrue(k)
    """)
    warned = loop_warning_lines(path)
    must_warn = {line_of(path, "# SELF-UNGUARDED"), line_of(path, "# SELF-OTHER")}
    assert must_warn <= warned, (warned, must_warn)
    assert line_of(path, "# SELF-LEN") not in warned  # control: len() inside an assert call
    assert warned == must_warn, (warned, must_warn)


def test_c6_enclosing_if_is_not_a_guard(tmp_path):
    path = tmp_path / "tests/test_if_loops.py"
    write(path, """
        def test_if_name(make):
            rows = make()
            if rows:
                for row in rows:  # IF-NAME
                    assert row

        def test_if_len(make):
            rows = make()
            if len(rows) > 0:
                for row in rows:  # IF-LEN
                    assert row

        def test_if_method(make):
            clients = make()
            if len(clients):
                for row in clients.items():  # IF-METHOD
                    assert row

        def test_assert_guard(make):
            rows = make()
            assert rows
            for row in rows:  # ASSERT-GUARD
                assert row

        def test_assert_then_if(make):
            rows = make()
            assert len(rows) == 3
            if rows:
                for row in rows:  # ASSERT-THEN-IF
                    assert row
    """)
    warned = loop_warning_lines(path)
    assert line_of(path, "# ASSERT-GUARD") not in warned  # control
    assert line_of(path, "# ASSERT-THEN-IF") not in warned  # a real assert still guards
    must_warn = {line_of(path, "# IF-NAME"), line_of(path, "# IF-LEN"),
                 line_of(path, "# IF-METHOD")}
    assert warned == must_warn, (warned, must_warn)


# ---------------------------------------------------------------- item 2: C8 crash test

MUTANT_TAIL = '''

# --- PREGATE-CLEAN acceptance mutant: a C8 crash alone no longer sets exit 1 ---
import io as _acc_io
import sys as _acc_sys
_acc_original_main = main


def main(argv=None):
    buffer = _acc_io.StringIO()
    saved = _acc_sys.stdout
    _acc_sys.stdout = buffer
    try:
        code = _acc_original_main(argv)
    finally:
        _acc_sys.stdout = saved
    text = buffer.getvalue()
    print(text, end="")
    fails = [line for line in text.splitlines() if line.startswith("FAIL")]
    if code == 1 and fails and all(line.startswith("FAIL C8: crashed") for line in fails):
        return 0
    return code
'''


def run_c8_crash_tests(tmp_path, mutate):
    work = tmp_path / ("mutant" if mutate else "plain")
    (work / "tests").mkdir(parents=True)
    (work / "scripts/dev").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/test_pregate.py", work / "tests/test_pregate.py")
    source = PREGATE_PATH.read_text(encoding="utf-8")
    if mutate:
        source += MUTANT_TAIL
    (work / "scripts/dev/pregate.py").write_text(source, encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "--rootdir", str(work), str(work / "tests/test_pregate.py"),
         "-k", "c8 and crash"],
        cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace")


def test_c8_crash_test_turns_red_when_a_c8_crash_does_not_set_exit_one(tmp_path):
    code, output = run_c8_crash_tests(tmp_path, mutate=False)
    assert code == 0 and "passed" in output, output  # control: green on real pregate
    code, output = run_c8_crash_tests(tmp_path, mutate=True)
    # On 2d7f582 the C8 crash test stubs check_c2 as lambda *args, main calls it
    # with base= and run_cache= (pregate.py:559), so C2 crashes and sets exit 1
    # by itself: the test stays green even when a C8 crash does not fail.
    assert code != 0, output
    assert "failed" in output, output


# ---------------------------------------------------------------- item 3: temp folders

def test_main_removes_every_pregate_test_folder_it_created(tmp_path, monkeypatch, capsys):
    temp_root = tmp_path / "temp_root"
    temp_root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp_root))
    leftovers = {}

    def run(name, body, expect_code, expect_text, crash_c4=False):
        repo = tmp_path / name
        base = repo_with_base(repo)
        write(repo / "tests/test_x.py", body)
        monkeypatch.chdir(repo)
        with monkeypatch.context() as m:
            if crash_c4:
                def broken_c4(root, names, cached=None):
                    raise RuntimeError("boom")
                m.setattr(pregate, "check_c4", broken_c4)
            code = pregate.main(["--base", base])
        output = capsys.readouterr().out
        assert code == expect_code, output
        assert expect_text in output, output
        leftovers[name] = pregate_test_dirs(temp_root)

    # A: a strict xfail red by AssertionError -> exit 0 (pregate.py:304)
    run("clean", """
        import pytest
        @pytest.mark.xfail(strict=True)
        def test_x():
            assert 1 == 2
    """, 0, "PASS C4")
    # B: C4 must still read the C2 run (pregate.py:290): an ImportError xfail fails C4
    run("import_error", """
        import pytest
        @pytest.mark.xfail(strict=True)
        def test_x():
            raise ImportError("broken blocker")
    """, 1, "FAIL C4")
    # C: a crash in C4 still cleans what C2 created
    run("crash", """
        import pytest
        @pytest.mark.xfail(strict=True)
        def test_x():
            assert 1 == 2
    """, 1, "FAIL C4: crashed", crash_c4=True)
    assert leftovers == {"clean": [], "import_error": [], "crash": []}, leftovers


def test_pregate_test_file_leaves_no_pregate_test_folders(tmp_path):
    temp_root = tmp_path / "suite_temp"
    temp_root.mkdir()
    env = os.environ.copy()
    env.update({"TEMP": str(temp_root), "TMP": str(temp_root), "TMPDIR": str(temp_root),
                "PYTHONIOENCODING": "utf-8"})
    # These two existing tests call check_c2 / _run_files / check_c4 directly, not
    # through main, so a cleanup inside main alone does not reach them. Run alone
    # they leave pregate-test-* folders on 2d7f582. (A test that goes through main
    # must not be selected here: its cleanup would also remove what these left.)
    selection = ("test_c2_skipped_is_not_error_and_empty_collection_is_error or "
                 "test_c4_only_evaluates_marked_xfails_and_rejects_import_error")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         str(ROOT / "tests/test_pregate.py"), "-k", selection],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = proc.stdout.decode("utf-8", errors="replace")
    assert proc.returncode == 0 and "2 passed" in output, output
    assert pregate_test_dirs(temp_root) == []


# ---------------------------------------------------------------- item 4: xfail markers by ast

def test_c4_selects_files_by_real_xfail_markers_not_by_strings(tmp_path):
    files = {
        "tests/test_strings.py": '''
            SNIPPET = """import pytest
            @pytest.mark.xfail(strict=True)
            def test_x():
                assert False
            """
            OTHER = "pytestmark = pytest.mark.xfail"
            PARAM = "pytest.param(2, marks=pytest.mark.xfail)"

            def test_strings_only():
                assert "xfail" in SNIPPET + OTHER + PARAM
        ''',
        "tests/test_deco.py": """
            import pytest
            @pytest.mark.xfail(strict=True, reason="pending")
            def test_x():
                assert 1 == 2
        """,
        "tests/test_module_mark.py": """
            import pytest
            pytestmark = [pytest.mark.xfail(strict=True)]
            def test_x():
                assert 1 == 2
        """,
        "tests/test_param.py": """
            import pytest
            @pytest.mark.parametrize("value", [pytest.param(2, marks=pytest.mark.xfail(strict=True))])
            def test_x(value):
                assert value == 3
        """,
        "tests/test_alias.py": """
            from pytest import mark
            @mark.xfail(strict=True)
            def test_x():
                assert 1 == 2
        """,
        "tests/test_sqlite_xfail.py": """
            import sqlite3
            import pytest
            @pytest.mark.xfail(strict=False)
            def test_x():
                sqlite3.connect(":memory:").execute("SELECT * FROM clients")
        """,
    }
    for name, body in files.items():
        write(tmp_path / name, body)
    failures, results = pregate.check_c4(tmp_path, sorted(files))
    # control (item 5a): an xfail that errors on a missing table is a C4 FAIL
    assert any("test_sqlite_xfail.py::" in f for f in failures), failures
    assert not any("test_deco.py" in f or "test_module_mark.py" in f or "test_param.py" in f
                   for f in failures), failures
    assert {"tests/test_deco.py", "tests/test_module_mark.py", "tests/test_param.py",
            "tests/test_sqlite_xfail.py"} <= set(results)
    assert set(results) == {"tests/test_deco.py", "tests/test_module_mark.py",
                            "tests/test_param.py", "tests/test_alias.py",
                            "tests/test_sqlite_xfail.py"}, sorted(results)


# ---------------------------------------------------------------- item 5b: same-file helpers

def test_c6_counts_assertions_made_in_same_file_helpers(tmp_path):
    path = tmp_path / "tests/test_helpers.py"
    write(path, """
        import unittest

        def _assert_rows(rows):
            assert rows

        def _calls_assert_helper(rows):
            _assert_rows(rows)

        def _no_check(rows):
            return rows

        def test_module_helper():  # MODULE-HELPER
            _assert_rows([1])

        def test_two_level_helper():  # TWO-LEVEL
            _calls_assert_helper([1])

        def test_helper_without_assert():  # NO-ASSERT-HELPER
            _no_check([1])

        def test_unknown_call():  # UNKNOWN-CALL
            some_other_module_function()

        class T(unittest.TestCase):
            def _assert_blocked(self):
                with self.assertRaises(ValueError):
                    int("x")

            def _plain(self):
                return 1

            def test_method_helper(self):  # METHOD-HELPER
                self._assert_blocked()

            def test_method_without_assert(self):  # METHOD-NO-ASSERT
                self._plain()
    """)
    found = no_assert_lines(path)
    must_flag = {line_of(path, "# NO-ASSERT-HELPER"), line_of(path, "# UNKNOWN-CALL"),
                 line_of(path, "# METHOD-NO-ASSERT")}
    assert must_flag <= found, (found, must_flag)  # control
    assert found == must_flag, (found, must_flag)
