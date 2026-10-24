import ast
import importlib.util
import os
import stat
import subprocess
import sys
import textwrap
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pregate_clean2", ROOT / "scripts/dev/pregate.py")
pregate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pregate)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def no_assertions(found):
    return [item for item in found if item.endswith("test has no assertion or expected exception")]


def old_loop_guard_matches(loop, expr, owner, owner_from_collection_view):
    if isinstance(expr, ast.Name) and expr.id == owner:
        return True
    if any(isinstance(child, ast.Name) and child.id == owner for child in ast.walk(expr)):
        return isinstance(loop.iter, ast.Name) or owner_from_collection_view
    if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute)
            and expr.func.attr in {"assertTrue", "assertFalse", "assertEqual", "assertIn", "assertNotEqual"}):
        return any(isinstance(arg, ast.Name) and arg.id == owner for arg in expr.args)
    return False


def old_loose_loop_guard_matches(loop, expr, owner, owner_from_collection_view):
    if isinstance(expr, ast.Name) and expr.id == owner:
        return True
    return any(isinstance(child, ast.Name) and child.id == owner for child in ast.walk(expr))


def test_c6_follows_asserting_helper_from_imported_local_module(tmp_path, monkeypatch):
    helper = tmp_path / "tests" / "helper.py"
    test = tmp_path / "tests" / "test_imported_helper.py"
    write(helper, """
        def _leaf(value):
            assert value

        def check(value):
            _leaf(value)
    """)
    write(test, """
        import helper as h

        def test_imported_helper():
            h.check([1])
    """)
    assert no_assertions(pregate._fake_asserts(test)) == []  # helper.py:2 assertion is the contract

    # In-process proof: restoring the old resolver makes this same assertion red.
    monkeypatch.setattr(pregate, "_cross_module_assertion_context", lambda *_: (lambda call: False))
    assert no_assertions(pregate._fake_asserts(test)), "old C6 must be red"


def test_c6_loop_guard_requires_the_loop_collection(tmp_path, monkeypatch):
    path = tmp_path / "tests" / "test_loop.py"
    write(path, """
        def test_unrelated_guard(h):
            assert h.live()
            for row in h.texts(1):  # h.live is unrelated to this collection
                assert row
    """)
    found = pregate._fake_asserts(path)
    assert any("possibly empty loop" in item for item in found)  # loop owns rows, not h

    monkeypatch.setattr(pregate, "_loop_guard_matches", old_loose_loop_guard_matches)
    assert not any("possibly empty loop" in item for item in pregate._fake_asserts(path)), "old loose guard must be red"


def test_c6_same_call_guards_and_unrelated_call(tmp_path):
    path = tmp_path / "tests" / "test_same_call.py"
    write(path, """
        def test_same_call_forms(h):
            assert h.texts(1)
            for row in h.texts(1):
                assert row

        def test_len_same_call(h):
            assert len(h.texts(2)) == 2
            for row in h.texts(2):
                assert row

        def test_unrelated_call(h):
            assert h.other()
            for row in h.texts(3):
                assert row
    """)
    warnings = [item for item in pregate._fake_asserts(path) if "possibly empty loop" in item]
    assert len(warnings) == 1  # only h.other() is unrelated to the loop collection


def test_c6_same_call_guards_are_red_with_old_rule(tmp_path, monkeypatch):
    path = tmp_path / "tests" / "test_same_call_old.py"
    write(path, """
        def test_same_call(h):
            assert h.texts(1)
            for row in h.texts(1):
                assert row
    """)
    assert not any("possibly empty loop" in item for item in pregate._fake_asserts(path))
    monkeypatch.setattr(pregate, "_loop_guard_matches", old_loop_guard_matches)
    assert any("possibly empty loop" in item for item in pregate._fake_asserts(path)), "old checks_iter must be red"


def test_c6_name_guards_require_nonempty_proof(tmp_path):
    path = tmp_path / "tests" / "test_name_guards.py"
    write(path, """
        def test_accepted(h, self):
            rows = h.texts()
            assert rows
            for row in rows:
                assert row
            rows = h.texts()
            assert len(rows) == 1
            for row in rows:
                assert row
            rows = h.texts()
            self.assertTrue(rows)
            for row in rows:
                assert row
            rows = h.texts()
            self.assertEqual(len(rows), 1)
            for row in rows:
                assert row
            rows = h.texts()
            assert rows[0]
            for row in rows:
                assert row

        def test_rejected(h):
            rows = h.texts()
            assert "x" not in rows
            for row in rows:
                assert row
            data = {"a": 1}
            assert data.get("a") is None
            for key, value in data.items():
                assert key
    """)
    warnings = [item for item in pregate._fake_asserts(path) if "possibly empty loop" in item]
    assert len(warnings) == 2  # membership and is-None do not prove non-empty


def test_c6_name_guard_probes_are_red_with_old_rule(tmp_path, monkeypatch):
    path = tmp_path / "tests" / "test_name_guards_old.py"
    write(path, """
        def test_rejected(h):
            rows = h.texts()
            assert "x" not in rows
            for row in rows:
                assert row
            data = {"a": 1}
            assert data.get("a") is None
            for key, value in data.items():
                assert key
    """)
    assert len([x for x in pregate._fake_asserts(path) if "possibly empty loop" in x]) == 2
    monkeypatch.setattr(pregate, "_loop_guard_matches", old_loop_guard_matches)
    assert len([x for x in pregate._fake_asserts(path) if "possibly empty loop" in x]) == 0, "old checks_iter must be red"


def test_c6_helper_raise_and_pytest_fail_are_assertions(tmp_path, monkeypatch):
    helper = tmp_path / "tests" / "helper.py"
    test = tmp_path / "tests" / "test_helper_assertions.py"
    write(helper, """
        import pytest
        def failer():
            pytest.fail("expected")
        def raiser():
            raise AssertionError("expected")
    """)
    write(test, """
        from helper import failer, raiser
        def test_failer():
            failer()
        def test_raiser():
            raiser()
    """)
    assert no_assertions(pregate._fake_asserts(test)) == []
    monkeypatch.setattr(pregate, "_cross_module_assertion_context", lambda *_: (lambda call: False))
    assert len(no_assertions(pregate._fake_asserts(test))) == 2, "old C6 must be red for both helper forms"


def test_c6_follows_helper_chain_across_two_imported_modules(tmp_path, monkeypatch):
    first = tmp_path / "tests" / "helper.py"
    second = tmp_path / "tests" / "other.py"
    test = tmp_path / "tests" / "test_helper_chain.py"
    write(second, """
        def check(value):
            assert value
    """)
    write(first, """
        import other
        def via_other(value):
            other.check(value)
    """)
    write(test, """
        import helper as hp
        def test_chain():
            hp.via_other([1])
    """)
    assert no_assertions(pregate._fake_asserts(test)) == []
    monkeypatch.setattr(pregate, "_cross_module_assertion_context", lambda *_: (lambda call: False))
    assert no_assertions(pregate._fake_asserts(test)), "old one-module resolver must be red"


def test_cleanup_retries_readonly_tree_with_onerror(tmp_path, monkeypatch):
    folder = tmp_path / "pregate-test-readonly"
    file = folder / "nested" / "result.xml"
    file.parent.mkdir(parents=True)
    file.write_text("x", encoding="utf-8")
    file.chmod(stat.S_IREAD)
    pregate._PREGATE_TEST_DIRS.add(folder)
    pregate.cleanup_pregate_test_dirs()
    assert not folder.exists()  # cleanup_pregate_test_dirs must remove read-only trees

    folder.mkdir()
    pregate._PREGATE_TEST_DIRS.add(folder)
    monkeypatch.setattr(pregate, "_remove_pregate_dir", lambda *_: None)
    pregate.cleanup_pregate_test_dirs()
    assert folder.exists(), "old no-op cleanup mutation must be red"


def test_direct_pregate_runs_cleanup_at_process_exit(tmp_path):
    temp_root = tmp_path / "temp"
    temp_root.mkdir()
    script = (
        "import importlib.util, pathlib\n"
        f"p=importlib.util.spec_from_file_location('p', r'{ROOT / 'scripts/dev/pregate.py'}')\n"
        "m=importlib.util.module_from_spec(p); p.loader.exec_module(m)\n"
        f"import tempfile; tempfile.tempdir=r'{temp_root}'\n"
        f"m._run_one_test(pathlib.Path(r'{tmp_path}'), 'tests/test_x.py')\n"
    )
    write(tmp_path / "tests/test_x.py", "def test_x():\n    assert True\n")
    proc = subprocess.run([sys.executable, "-c", script], cwd=tmp_path,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert proc.returncode == 0, proc.stdout.decode(errors="replace")
    assert not list(temp_root.glob("pregate-test-*"))  # atexit cleanup covers direct callers
