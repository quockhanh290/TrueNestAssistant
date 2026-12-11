"""Fast, mechanical pre-gate checks for a Codex worktree."""
from __future__ import annotations

import argparse
import atexit
import ast
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

CHECKS = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9")
EXCLUDED = ("_*.md", "_norm/", "TASK.md", "SCRATCHPAD.md")
_PREGATE_TEST_DIRS = set()
_PREGATE_CLEAN_DIRS = set()


class Proc:
    def __init__(self, returncode, stdout):
        self.returncode = returncode
        self.stdout = stdout


def _run(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=False)
    return Proc(p.returncode, p.stdout.decode("utf-8", errors="replace"))


def _excluded(name):
    n = name.replace("\\", "/")
    return (n == "TASK.md" or n == "SCRATCHPAD.md" or n.startswith("_norm/")
            or (n.startswith("_") and n.endswith(".md"))
            or bool(re.fullmatch(r"tests/_tmp_db_guard_.*", n)))


def _git_names(root, base):
    diff = _run(["git", "diff", "--name-only", base], root)
    if diff.returncode:
        return [], f"git diff failed: {diff.stdout.strip()}"
    names = {x.strip() for x in diff.stdout.splitlines()
             if x.strip() and not x.lower().startswith(("warning:", "error:"))}
    other = _run(["git", "ls-files", "--others", "--exclude-standard"], root)
    if other.returncode:
        return sorted(names), f"git ls-files failed: {other.stdout.strip()}"
    names.update(x.strip() for x in other.stdout.splitlines()
                 if x.strip() and not x.lower().startswith(("warning:", "error:")))
    return sorted(x for x in names if not _excluded(x)), None


def _git_deleted(root, base):
    diff = _run(["git", "diff", "--name-status", base], root)
    if diff.returncode:
        return set()
    return {line.split("\t", 1)[1].strip() for line in diff.stdout.splitlines()
            if line.startswith("D\t")}


def check_c1(root, base):
    names, error = _git_names(root, base)
    return ([error] if error else []), names


def _is_test(name):
    return (name.startswith("tests/") and name.endswith(".py")
            and Path(name).name.startswith("test"))


def _module_names(path):
    rel = path.replace("\\", "/")[:-3]
    if rel.endswith("/__init__"):
        rel = rel[:-9]
    return {rel.replace("/", "."), Path(rel).name}


def _imports_module(text, module_path):
    names = _module_names(module_path)
    for line in text.splitlines():
        m = re.match(r"\s*from\s+([\w.]+)\s+import\s+(.+)", line)
        if m:
            imported = [x.strip().split()[0] for x in m.group(2).split(",") if x.strip()]
            if m.group(1) in names or any(m.group(1) + "." + x in names for x in imported):
                return True
        m = re.match(r"\s*import\s+(.+)", line)
        if m and any(x.strip().split()[0].split(" as ")[0] in names for x in m.group(1).split(",")):
            return True
    return False


def _test_files_and_modules(root, names):
    changed_tests = {x for x in names if _is_test(x) and (root / x).is_file()}
    product = [x for x in names if x.endswith(".py") and not _is_test(x) and not x.startswith("scripts/")]
    tests_dir = root / "tests"
    if product and tests_dir.exists():
        for p in tests_dir.rglob("*.py"):
            rel = p.relative_to(root).as_posix()
            if rel in changed_tests or _excluded(rel) or not _is_test(rel):
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            if any(_imports_module(text, mod) for mod in product):
                changed_tests.add(rel)
    return sorted(changed_tests)


def _pytest_counts(xml_path):
    counts = {"passed": 0, "failed": 0, "xfailed": 0, "skipped": 0, "error": 0}
    if not xml_path.exists():
        counts["error"] = 1
        return counts
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        counts["error"] = 1
        return counts
    for case in root.iter("testcase"):
        skipped = case.find("skipped")
        if case.find("error") is not None:
            counts["error"] += 1
        elif case.find("failure") is not None:
            counts["failed"] += 1
        elif skipped is not None and "xfail" in ((skipped.get("type") or "") + (skipped.get("message") or "")).lower():
            counts["xfailed"] += 1
        elif skipped is not None:
            counts["skipped"] += 1
        else:
            counts["passed"] += 1
    return counts


def _pytest_case_results(xml_path):
    if not xml_path.exists():
        return {}
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        return {}
    results = {}
    for case in root.iter("testcase"):
        name = case.get("name", "")
        if case.find("error") is not None:
            status = "error"
        elif case.find("failure") is not None:
            status = "failed"
        elif case.find("skipped") is not None and "xfail" in (
                (case.find("skipped").get("type") or "") +
                (case.find("skipped").get("message") or "")).lower():
            status = "xfailed"
        elif case.find("skipped") is not None:
            status = "skipped"
        else:
            status = "passed"
        results[name] = status
    return results


def _pytest_failure_texts(xml_path):
    if not xml_path.exists():
        return {}
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        return {}
    return {case.get("name", ""): (case.find("failure").get("message", "") + "\n" +
                                      (case.find("failure").text or ""))
            for case in root.iter("testcase") if case.find("failure") is not None}


def _env_for(temp_path):
    home = temp_path / "home"
    home.mkdir(exist_ok=True)
    env = os.environ.copy()
    env.update({"BOT_DB_PATH": str(temp_path / "broker.db"), "HOME": str(home),
                "USERPROFILE": str(home), "APPDATA": str(home / "AppData"),
                "LOCALAPPDATA": str(home / "LocalAppData"), "PYTHONIOENCODING": "utf-8"})
    browser_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if not browser_path:
        parent_local = os.environ.get("LOCALAPPDATA")
        if parent_local:
            browser_path = str(Path(parent_local) / "ms-playwright")
    if browser_path:
        env["PLAYWRIGHT_BROWSERS_PATH"] = browser_path
    # pytest and its plugins may be installed in the invoking user's site;
    # retain that import path while isolating HOME/USERPROFILE and the DB.
    old_path = [p for p in sys.path if p]
    if old_path:
        env["PYTHONPATH"] = os.pathsep.join(old_path)
    return env


def _run_one_test(root, relative, extra=()):
    temp = Path(tempfile.mkdtemp(prefix="pregate-test-"))
    _PREGATE_TEST_DIRS.add(temp)
    xml = temp / "results.xml"
    proc = _run([sys.executable, "-m", "pytest", "-q", "-rxX", relative, *extra,
                 f"--junitxml={xml}"], root, _env_for(temp))
    counts = _pytest_counts(xml)
    if proc.returncode in (4, 5) or (sum(counts.values()) == 0):
        counts["error"] = max(1, counts["error"])
    return counts, proc, temp


def cleanup_pregate_test_dirs():
    for temp in list(_PREGATE_TEST_DIRS) + list(_PREGATE_CLEAN_DIRS):
        def clear_readonly(func, path, _exc):
            try:
                os.chmod(path, 0o700)
                func(path)
            except OSError:
                pass
        _remove_pregate_dir(temp, clear_readonly)
        if not temp.exists():
            _PREGATE_TEST_DIRS.discard(temp)
            _PREGATE_CLEAN_DIRS.discard(temp)


def _remove_pregate_dir(temp, onerror):
    # ignore_errors=True suppresses the retry path, so read-only files can
    # survive even though clear_readonly is supplied.
    try:
        shutil.rmtree(temp, onerror=onerror)
    except OSError:
        pass


atexit.register(cleanup_pregate_test_dirs)


def _run_files(root, files, extra=()):
    def one(f):
        return f, _run_one_test(root, f, extra)
    # TIER2Q 11/12 (Khanh duyet): 8 luong song song lam may 100% CPU cung tang 2;
    # mac dinh 2 luong va xep hang chung voi tang 2 (scripts/dev/tier2_queue.py).
    cap = max(1, int(os.environ.get("PREGATE_WORKERS", "2") or 2))
    workers = max(1, min(len(files) or 1, cap))
    import contextlib
    guard = contextlib.nullcontext()
    # Trong pytest (test cua chinh pregate, hay pregate chay ben trong tang 2) khong xep hang:
    # ve cua tang 2 dang giu luot, cho o day la tu khoa minh.
    if not os.environ.get("PYTEST_CURRENT_TEST") and not os.environ.get("TIER2_QUEUE_OFF"):
        here = str(Path(__file__).resolve().parent)
        try:
            sys.path.insert(0, here)
            import tier2_queue
            guard = tier2_queue.slot("pregate")
        except Exception:
            pass
        finally:
            if sys.path and sys.path[0] == here:
                sys.path.pop(0)
    with guard, ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(one, files))


def _failures_for(results):
    return [f"{f}: {v[0]} (exit {v[1].returncode})" for f, v in results.items()
            if v[0]["failed"] or v[0]["error"]]


def check_c2(root, names, cached=None, base=None, run_cache=None):
    files = _test_files_and_modules(root, names)
    results = cached if cached is not None else _run_files(root, files)
    if run_cache is not None and cached is None:
        run_cache.update(results)
    failures = _failures_for(results)
    if base and failures:
        try:
            holder, clean, _ = _copy_at_base(root, base, [])
            try:
                existing = [f for f in files if (clean / f).is_file()]
                base_results = _run_files(clean, [f for f in existing
                                                  if any(f + ":" in failure for failure in failures)])
                base_failed = set(_failures_for(base_results))
                failures = [failure + (" (also red at base)" if any(failure.startswith(item.split(":")[0] + ":") for item in base_failed) else "")
                            for failure in failures]
            finally:
                shutil.rmtree(holder, ignore_errors=True)
        except Exception:
            pass
    return failures, {f: v[0] for f, v in results.items()}, files


def _copy_at_base(root, base, overlay):
    destination = Path(tempfile.mkdtemp(prefix="pregate-clean-"))
    _PREGATE_CLEAN_DIRS.add(destination)
    clone = destination / "repo"
    p = _run(["git", "clone", "--shared", "--no-checkout", str(root), str(clone)], root)
    if p.returncode:
        raise RuntimeError(f"git clone failed: {p.stdout.strip()}")
    p = _run(["git", "checkout", "--quiet", base], clone)
    if p.returncode:
        raise RuntimeError(f"git checkout failed: {p.stdout.strip()}")
    applied = []
    for name in overlay:
        source = root / name
        if source.is_file() and not _excluded(name):
            target = clone / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            applied.append(name)
    return destination, clone, applied


def check_c3(root, base, names):
    changed_tests = sorted(x for x in names if _is_test(x) and (root / x).is_file())
    try:
        holder, clean, _ = _copy_at_base(root, base, names)
    except Exception as exc:
        return [str(exc)], {}, []
    try:
        results = _run_files(clean, changed_tests)
        return _failures_for(results), {f: v[0] for f, v in results.items()}, changed_tests
    finally:
        shutil.rmtree(holder, ignore_errors=True)


def _xfail_hint(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), str(path))
    except (OSError, SyntaxError):
        text = path.read_text(encoding="utf-8", errors="replace")
        return "xfail" in text and ("pytest.mark.xfail" in text or "marks=pytest.mark.xfail" in text)
    mark_names = {alias.asname or alias.name for node in tree.body
                  if isinstance(node, ast.ImportFrom) and node.module == "pytest"
                  for alias in node.names if alias.name == "mark"}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute) or node.attr != "xfail":
            continue
        mark = node.value
        if (isinstance(mark, ast.Attribute) and mark.attr == "mark"
                and isinstance(mark.value, ast.Name) and mark.value.id == "pytest"):
            return True
        if isinstance(mark, ast.Name) and mark.id in mark_names:
            return True
    return False


def check_c4(root, names, cached=None):
    files = [f for f in _test_files_and_modules(root, names) if _xfail_hint(root / f)]
    if cached is None:
        cached = _run_files(root, files)
    results = _run_files(root, files, ("--runxfail",))
    failures = []
    for f in files:
        counts, proc, temp = results[f]
        normal = cached.get(f) if cached else None
        xfail_names = set()
        if normal:
            xfail_names = {name for name, status in _pytest_case_results(normal[2] / "results.xml").items()
                           if status == "xfailed"}
            # Non-strict XPASS is serialized as a plain pass; -rxX keeps its node id
            # in stdout so it remains part of the blocker set.
            for line in normal[1].stdout.splitlines():
                match = re.search(r"XPASS(?:\s+\([^)]*\))?\s+(.+?)(?:\s+-\s+.*)?$", line)
                if match:
                    nodeid = match.group(1).strip()
                    xfail_names.add(nodeid)
                    xfail_names.add(nodeid.rsplit("::", 1)[-1])
        failure_texts = _pytest_failure_texts(temp / "results.xml")
        for name, status in _pytest_case_results(temp / "results.xml").items():
            if name not in xfail_names:
                continue
            if status in {"passed", "error"} or (status == "failed" and "AssertionError" not in failure_texts.get(name, "")):
                failures.append(f"{f}::{name}: xfail has status {status} with --runxfail")
    return failures, results


def _manual_blocks(root):
    blocks = []
    paths = list(root.glob("_manual_merge_*.md"))
    paths += [p for p in root.glob("*.md") if re.search(r"^#{1,6}\s+Manual merge\b", p.read_text(encoding="utf-8", errors="replace"), re.M)]
    header_re = re.compile(r"TARGET:\s*(\S+)\s*\|\s*MODE:\s*(after|replace)\s*\|\s*ANCHOR:\s*(.+)", re.I)
    for path in sorted(set(paths)):
        text = path.read_text(encoding="utf-8", errors="replace")
        matches = list(re.finditer(r"(?ms)^```[^\n]*\n(.*?)^```", text))
        for m in matches:
            lines = text[:m.start()].splitlines()
            has_end = len(lines) > 1 and lines[-1].strip().upper().startswith("END:")
            header_line = lines[-2] if has_end else (lines[-1] if lines else "")
            header = header_re.fullmatch(header_line.strip()) if header_line else None
            end = lines[-1].strip()[4:].strip() if has_end else None
            if not header:
                blocks.append((path, None, "invalid Manual merge header", ""))
            else:
                blocks.append((path, header.group(1), header.group(2).lower(), header.group(3), end, m.group(1)))
    return blocks


def _manual_paths(root):
    return sorted(set(list(root.glob("_manual_merge_*.md")) + [
        p for p in root.glob("*.md")
        if re.search(r"^#{1,6}\s+Manual merge\b", p.read_text(encoding="utf-8", errors="replace"), re.M)
    ]))


def check_c5(root, base=None):
    failures = []
    paths = _manual_paths(root)
    blocks = _manual_blocks(root)
    parsed_by_path = {block[0] for block in blocks}
    for path in paths:
        if path not in parsed_by_path:
            failures.append(f"{path.name}: manual merge file has zero parsed blocks")
    for block in blocks:
        if len(block) == 4:
            failures.append(f"{block[0].name}: fenced block lacks TARGET/MODE/ANCHOR directly above")
            continue
        source, target_name, mode, anchor, end, body = block
        target = root / target_name
        version = "working tree"
        if not target.is_file() and base:
            show = _run(["git", "show", f"{base}:{target_name}"], root)
            if show.returncode == 0:
                text = show.stdout
                version = f"base {base}"
            else:
                failures.append(f"{source.name}: target missing: {target_name}")
                continue
        else:
            if not target.is_file():
                failures.append(f"{source.name}: target missing: {target_name}")
                continue
            text = target.read_text(encoding="utf-8")
        if text.count(anchor) != 1:
            failures.append(f"{source.name}: anchor occurs {text.count(anchor)} times ({version})")
            continue
        if mode == "replace":
            if not end:
                failures.append(f"{source.name}: replace block lacks END directly above")
                continue
            if text.count(end) != 1:
                failures.append(f"{source.name}: END occurs {text.count(end)} times")
                continue
            start = text.index(anchor)
            end_at = text.index(end, start) + len(end)
            merged = text[:start] + body + text[end_at:]
        else:
            merged = text.replace(anchor, anchor + "\n" + body, 1)
        tmp = Path(tempfile.mkdtemp(prefix="pregate-merge-"))
        try:
            copy = tmp / target_name
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_text(merged, encoding="utf-8")
            cmd = ([sys.executable, "-m", "py_compile", str(copy)] if copy.suffix == ".py" else ["node", "--check", str(copy)] if copy.suffix == ".js" else None)
            if cmd and _run(cmd, tmp).returncode:
                failures.append(f"{source.name}: merged {target_name} ({version}) does not compile")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return failures


def _literal(v):
    return isinstance(v, (ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set))


def _loop_guard_matches(loop, expr, owner, owner_from_collection_view):
    def same_call(left, right):
        return isinstance(left, ast.Call) and isinstance(right, ast.Call) and ast.dump(left) == ast.dump(right)

    def nonempty_literal(node):
        return (isinstance(node, ast.Constant) and bool(node.value)) or (
            isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict)) and bool(node.elts)
        )

    def proves_name_nonempty(node):
        if isinstance(node, ast.Name) and node.id == owner:
            return True
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == owner:
            return isinstance(node.slice, ast.Constant) and node.slice.value == 0
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len":
            return len(node.args) == 1 and isinstance(node.args[0], ast.Name) and node.args[0].id == owner
        return False

    def proves_collection_nonempty(node):
        return proves_name_nonempty(node) or same_call(node, loop.iter)

    def call_len_guard(call):
        return (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "len"
                and len(call.args) == 1 and proves_collection_nonempty(call.args[0]))

    def compares_nonempty(test):
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and len(test.comparators) == 1:
            left, right = test.left, test.comparators[0]
            if isinstance(test.ops[0], (ast.Is, ast.IsNot, ast.NotIn, ast.In)):
                return False
            if proves_name_nonempty(left) and nonempty_literal(right):
                return isinstance(test.ops[0], (ast.Eq, ast.Gt, ast.GtE, ast.NotEq))
            if isinstance(left, ast.Constant) and nonempty_literal(left) and proves_name_nonempty(right):
                return isinstance(test.ops[0], (ast.Eq, ast.Lt, ast.LtE, ast.NotEq))
            if isinstance(left, ast.Call) and isinstance(left.func, ast.Name) and left.func.id == "len":
                return (len(left.args) == 1 and proves_collection_nonempty(left.args[0])
                        and isinstance(right, ast.Constant)
                        and isinstance(right.value, (int, float))
                        and ((isinstance(test.ops[0], ast.Gt) and right.value >= 0)
                             or (isinstance(test.ops[0], (ast.Eq, ast.GtE, ast.NotEq)) and right.value > 0)))
        return False

    if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.And):
        if any(proves_collection_nonempty(value) for value in expr.values):
            return True

    if same_call(expr, loop.iter):
        return True
    if isinstance(expr, ast.Name) and expr.id == owner:
        return True
    if compares_nonempty(expr) or proves_name_nonempty(expr):
        return True
    if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute)
            and expr.func.attr in {"assertTrue", "assertEqual", "assertGreater", "assertGreaterEqual"}):
        if expr.func.attr == "assertTrue":
            return any(proves_collection_nonempty(arg) for arg in expr.args)
        if expr.func.attr in {"assertGreater", "assertGreaterEqual"}:
            return len(expr.args) == 2 and call_len_guard(expr.args[0]) and isinstance(expr.args[1], ast.Constant)
        return (any(compares_nonempty(arg) or proves_collection_nonempty(arg) for arg in expr.args)
                or (len(expr.args) == 2 and isinstance(expr.args[0], ast.Call)
                    and isinstance(expr.args[0].func, ast.Name) and expr.args[0].func.id == "len"
                    and proves_collection_nonempty(expr.args[0].args[0])
                    and isinstance(expr.args[1], ast.Constant) and isinstance(expr.args[1].value, int)
                    and expr.args[1].value > 0))
    return False


def _has_assert_call(node):
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and (node.func.attr.startswith("assert") or node.func.attr.startswith("expect"))


def _function_assertion_graph(tree):
    functions = {node.name: node for node in tree.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    methods = {node.name: node for cls in tree.body if isinstance(cls, ast.ClassDef)
               for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}

    def direct_assertion(fn):
        for node in ast.walk(fn):
            if node is not fn and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, ast.Assert) or _has_assert_call(node):
                return True
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"raises", "assertRaises"}:
                return True
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "fail":
                return True
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "fail":
                return True
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and isinstance(node.exc.func, ast.Name) and node.exc.func.id == "AssertionError":
                return True
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id.startswith(("assert", "expect")):
                return True
            if isinstance(node, ast.With) and any(
                    isinstance(item.context_expr, ast.Call)
                    and ((isinstance(item.context_expr.func, ast.Attribute)
                          and item.context_expr.func.attr in {"assertRaises", "raises"})
                         or (isinstance(item.context_expr.func, ast.Name)
                             and item.context_expr.func.id == "raises"))
                    for item in node.items):
                return True
        return False

    calls = {}
    for name, fn in {**functions, **methods}.items():
        called = set()
        for node in ast.walk(fn):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in functions:
                    called.add(node.func.id)
                elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                    if node.func.value.id in {"self", "cls"} and node.func.attr in methods:
                        called.add(node.func.attr)
        calls[name] = called
    direct = {name: direct_assertion(fn) for name, fn in {**functions, **methods}.items()}
    memo = {}

    def has_assertion(name, visiting=()):
        if name in memo:
            return memo[name]
        if name in visiting:
            return False
        value = direct.get(name, False) or any(has_assertion(child, (*visiting, name))
                                              for child in calls.get(name, ()))
        memo[name] = value
        return value

    return functions, methods, has_assertion


def _local_module_path(path, module_name):
    """Resolve a local import beside the test (or one of its parents)."""
    parts = module_name.split(".")
    for parent in (path.parent, *path.parents):
        candidate = parent.joinpath(*parts).with_suffix(".py")
        if candidate.is_file():
            return candidate.resolve()
        package = parent.joinpath(*parts, "__init__.py")
        if package.is_file():
            return package.resolve()
    return None


def _cross_module_assertion_context(path, tree):
    """Return a bounded resolver for assertions made by imported helpers."""
    module_cache = {}
    result_cache = {}
    active = set()
    import_cache = {}
    module_aliases = {}
    symbol_aliases = {}
    class_aliases = {}

    def load(module_path):
        module_path = Path(module_path).resolve()
        if module_path in module_cache:
            return module_cache[module_path]
        try:
            parsed = ast.parse(module_path.read_text(encoding="utf-8", errors="replace"), str(module_path))
        except (OSError, SyntaxError):
            parsed = ast.Module(body=[], type_ignores=[])
        functions, methods, local_has = _function_assertion_graph(parsed)
        module_cache[module_path] = (parsed, functions, methods, local_has)
        return module_cache[module_path]

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_path = _local_module_path(path, alias.name)
                if module_path:
                    module_aliases[alias.asname or alias.name.split(".")[0]] = module_path
        elif isinstance(node, ast.ImportFrom) and node.module:
            module_path = _local_module_path(path, node.module)
            if not module_path:
                continue
            for alias in node.names:
                local = alias.asname or alias.name
                symbol_aliases[local] = (module_path, alias.name)
                parsed = load(module_path)[0]
                if any(isinstance(item, ast.ClassDef) and item.name == alias.name for item in parsed.body):
                    class_aliases[local] = (module_path, alias.name)

    # A pytest fixture often constructs the imported helper class and returns
    # it; map the corresponding test parameter to that class.
    fixture_types = {}
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        calls = {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        for local, target in class_aliases.items():
            if local in calls:
                fixture_types[node.name] = target

    def direct_or_called(module_path, symbol, depth):
        if depth > 8:
            return False
        key = (str(module_path), symbol)
        if key in result_cache:
            return result_cache[key]
        if key in active:
            return False
        active.add(key)
        parsed, functions, methods, local_has = load(module_path)
        fn = functions.get(symbol) or methods.get(symbol)
        if fn is None:
            result_cache[key] = False
            active.discard(key)
            return False
        if local_has(symbol):
            result_cache[key] = True
            active.discard(key)
            return True

        if module_path not in import_cache:
            module_aliases_local = {}
            symbol_aliases_local = {}
            for node in parsed.body:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported = _local_module_path(Path(module_path), alias.name)
                        if imported:
                            module_aliases_local[alias.asname or alias.name.split(".")[0]] = imported
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported = _local_module_path(Path(module_path), node.module)
                    if imported:
                        for alias in node.names:
                            symbol_aliases_local[alias.asname or alias.name] = (imported, alias.name)
            import_cache[module_path] = (module_aliases_local, symbol_aliases_local)
        module_aliases_local, symbol_aliases_local = import_cache[module_path]

        value = False
        for node in ast.walk(fn):
            if not isinstance(node, ast.Call):
                continue
            target = None
            if isinstance(node.func, ast.Name):
                target = symbol_aliases_local.get(node.func.id)
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                imported = module_aliases_local.get(node.func.value.id)
                if imported:
                    target = (imported, node.func.attr)
            if target and direct_or_called(*target, depth + 1):
                value = True
                break
        result_cache[key] = value
        active.discard(key)
        return value

    def call_has_assertion(call, depth=0):
        if depth > 8 or not isinstance(call, ast.Call):
            return False
        if isinstance(call.func, ast.Name):
            target = symbol_aliases.get(call.func.id)
            return bool(target and direct_or_called(*target, depth + 1))
        if not (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)):
            return False
        owner = call.func.value.id
        if owner in module_aliases:
            return direct_or_called(module_aliases[owner], call.func.attr, depth + 1)
        target_class = fixture_types.get(owner)
        if target_class:
            module_path, class_name = target_class
            parsed, _, methods, _ = load(module_path)
            cls = next((n for n in parsed.body if isinstance(n, ast.ClassDef) and n.name == class_name), None)
            if cls is None:
                return False
            method_names = {n.name for n in cls.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            return call.func.attr in method_names and direct_or_called(module_path, call.func.attr, depth + 1)
        return False

    return call_has_assertion


def _fake_asserts(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), str(path))
    except (OSError, SyntaxError) as exc:
        return [f"{path}: syntax error: {exc}"]
    failures = []
    functions, methods, helper_has_assertion = _function_assertion_graph(tree)
    imported_call_has_assertion = _cross_module_assertion_context(path, tree)
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test")]:
        bindings = {}
        def bind(name, literal):
            bindings.setdefault(name, []).append(literal)

        def bind_targets(target, literal):
            for item in ast.walk(target):
                if isinstance(item, ast.Name):
                    bind(item.id, literal)

        real = helper_has_assertion(fn.name)
        for arg in [*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs]:
                bind(arg.arg, False)
        if fn.args.vararg:
            bind(fn.args.vararg.arg, False)
        if fn.args.kwarg:
            bind(fn.args.kwarg.arg, False)
        name_asserts = []
        for n in ast.walk(fn):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    bind_targets(t, _literal(n.value))
            elif isinstance(n, ast.AnnAssign):
                bind_targets(n.target, _literal(n.value))
            elif isinstance(n, ast.AugAssign):
                bind_targets(n.target, False)
            elif isinstance(n, ast.NamedExpr):
                bind_targets(n.target, False)
            elif isinstance(n, ast.For):
                bind_targets(n.target, False)
            elif isinstance(n, (ast.With, ast.AsyncWith)):
                for item in n.items:
                    if item.optional_vars:
                        bind_targets(item.optional_vars, False)
            elif isinstance(n, ast.Assert):
                real = True
                name_asserts.append(n)
                if isinstance(n.test, ast.Constant):
                    failures.append(f"{path}:{n.lineno}: assert constant")
                if isinstance(n.test, ast.Compare) and len(n.test.comparators) == 1 and ast.dump(n.test.left) == ast.dump(n.test.comparators[0]):
                    failures.append(f"{path}:{n.lineno}: same expression on both sides")
            elif isinstance(n, ast.Call) and (_has_assert_call(n) or (isinstance(n.func, ast.Attribute) and n.func.attr == "raises") or (isinstance(n.func, ast.Name) and n.func.id.startswith(("assert", "expect")))):
                real = True
            elif imported_call_has_assertion(n):
                real = True
            elif isinstance(n, ast.With):
                if any(isinstance(i.context_expr, ast.Call) and ((isinstance(i.context_expr.func, ast.Attribute) and (i.context_expr.func.attr == "assertRaises" or i.context_expr.func.attr == "raises")) or (isinstance(i.context_expr.func, ast.Name) and i.context_expr.func.id == "raises")) for i in n.items):
                    real = True
        for n in name_asserts:
            if isinstance(n.test, ast.Name) and bindings.get(n.test.id) and all(bindings[n.test.id]):
                failures.append(f"{path}:{n.lineno}: assert name bound only to literals")
        if not real:
            failures.append(f"{path}:{fn.lineno}: test has no assertion or expected exception")
        for loop in [n for n in ast.walk(fn) if isinstance(n, ast.For) and any(isinstance(x, ast.Assert) or _has_assert_call(x) for x in ast.walk(n))]:
            it = ast.unparse(loop.iter)
            if isinstance(loop.iter, (ast.List, ast.Tuple, ast.Set, ast.Dict)) and loop.iter.elts:
                continue
            if isinstance(loop.iter, ast.Name) and bindings.get(loop.iter.id):
                # A name bound only to non-empty literal containers is an inline literal.
                literal_nodes = []
                for node in ast.walk(fn):
                    if isinstance(node, (ast.Assign, ast.AnnAssign)):
                        value = node.value
                        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                        if any(isinstance(t, ast.Name) and t.id == loop.iter.id
                               for target in targets for t in ast.walk(target)):
                            literal_nodes.append(value)
                if literal_nodes and all(isinstance(v, (ast.List, ast.Tuple, ast.Set, ast.Dict)) and v.elts
                                         for v in literal_nodes):
                    continue
            if (isinstance(loop.iter, ast.Call) and isinstance(loop.iter.func, ast.Name)
                    and loop.iter.func.id == "range" and loop.iter.args
                    and isinstance(loop.iter.args[0], ast.Constant)
                    and isinstance(loop.iter.args[0].value, int)
                    and loop.iter.args[0].value > 0):
                continue
            guarded = False
            for n in ast.walk(fn):
                if getattr(n, "lineno", 0) >= loop.lineno:
                    continue
                test = n.test if isinstance(n, ast.Assert) else None
                if test is None and isinstance(n, ast.Call) and _has_assert_call(n):
                    test = n
                if test is None:
                    continue
                owner = None
                owner_from_collection_view = False
                if isinstance(loop.iter, ast.Name):
                    owner = loop.iter.id
                elif (isinstance(loop.iter, ast.Call) and isinstance(loop.iter.func, ast.Attribute)
                      and isinstance(loop.iter.func.value, ast.Name)):
                    owner = loop.iter.func.value.id
                    owner_from_collection_view = loop.iter.func.attr in {"items", "values", "keys"}
                if owner is None:
                    continue

                def checks_iter(expr):
                    return _loop_guard_matches(loop, expr, owner, owner_from_collection_view)
                if checks_iter(test):
                    guarded = True
            if not guarded:
                failures.append(f"WARN {path}:{loop.lineno}: assert inside possibly empty loop without guard for {it}")
    return failures


def check_c6(root, names):
    return [x for f in sorted(x for x in names if _is_test(x) and (root / x).is_file()) for x in _fake_asserts(root / f)]


def check_c9(root, base, names):
    """Report only scanner rows newly introduced relative to base."""
    import importlib.util
    path = Path(__file__).with_name("pron_check.py")
    if not path.is_file():
        return []
    spec = importlib.util.spec_from_file_location("pregate_pron_check", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    found = []
    for rel in names:
        # C9 is a product-source check; scanners and acceptance helpers are
        # fixtures, not broker-facing source. ui/ (coordinator 30/11) holds design mocks, demo chats and shoot
        # scripts for screenshots; their sample lines never reach a broker, so they are not scanned either.
        if rel.startswith(("scripts/dev/", "tests/", "ui/")):
            continue
        p = root / rel
        if not p.is_file() or not (rel.endswith(".py") or rel.endswith(".js")):
            continue
        now = mod.scan_source(rel.replace("\\", "/"), p.read_text(encoding="utf-8-sig"))
        old_result = _run(["git", "show", f"{base}:{rel}"], root) if base else Proc(1, "")
        old_text = old_result.stdout if old_result.returncode == 0 else ""
        old = {(r[2], r[3]) for r in mod.scan_source(rel.replace("\\", "/"), old_text)}
        for row in now:
            if (row[2], row[3]) not in old:
                found.append(f"{rel}:{row[1]} {row[2]} {row[3]}")
    return found


def _load_claims(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data.get("files", data) if isinstance(data, dict) else data


def check_c7(claims_path, results):
    if not claims_path:
        return []
    failures = []
    for f, expected in _load_claims(claims_path).items():
        actual = results.get(f)
        if actual is None:
            failures.append(f"{f}: no C2 result")
            continue
        for key in ("passed", "failed", "xfailed", "skipped", "error"):
            if key in expected and int(expected[key]) != actual.get(key, 0):
                failures.append(f"{f} {key}: claimed {expected[key]}, printed {actual.get(key, 0)}")
    return failures


def _safe(label, func):
    started = time.monotonic()
    try:
        value = func()
        return value, time.monotonic() - started, None
    except Exception as exc:
        return None, time.monotonic() - started, exc


def _main_impl(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--claims")
    args = parser.parse_args(argv)
    root = Path.cwd()
    failed = False
    c1, elapsed, exc = _safe("C1", lambda: check_c1(root, args.base))
    if exc:
        print(f"FAIL C1: crashed: {exc}"); failed = True; names = []
    else:
        errs, names = c1; failed |= bool(errs)
        deleted = _git_deleted(root, args.base)
        displayed = [f"{name} (deleted)" if name in deleted else name for name in names]
        print((f"FAIL C1: {'; '.join(errs)}" if errs else f"PASS C1 changed files: {', '.join(displayed) or '(none)'}") + f" [{elapsed:.2f}s]")
    c2_cache = {}
    c2, elapsed, exc = _safe("C2", lambda: check_c2(root, names, base=args.base,
                                                      run_cache=c2_cache))
    results = {} if exc else c2[1]
    if exc: print(f"FAIL C2: crashed: {exc}"); failed = True
    else:
        errs, results, files = c2; failed |= bool(errs)
        print((f"FAIL C2: {'; '.join(errs)}" if errs else f"PASS C2 per-file run: {results}") + f" [{elapsed:.2f}s]")
    c3, elapsed, exc = _safe("C3", lambda: check_c3(root, args.base, names))
    if exc: print(f"FAIL C3: crashed: {exc}"); failed = True
    else:
        errs, _, files3 = c3; failed |= bool(errs)
        print((f"FAIL C3: {'; '.join(errs)}" if errs else f"PASS C3 clean Git clone ({files3})") + f" [{elapsed:.2f}s]")
    c4, elapsed, exc = _safe("C4", lambda: check_c4(root, names, cached=c2_cache))
    if exc: print(f"FAIL C4: crashed: {exc}"); failed = True
    else:
        errs, _ = c4; failed |= bool(errs)
        print((f"FAIL C4: {'; '.join(errs)}" if errs else "PASS C4 runxfail") + f" [{elapsed:.2f}s]")
    c5, elapsed, exc = _safe("C5", lambda: check_c5(root, args.base))
    if exc: print(f"FAIL C5: crashed: {exc}"); failed = True
    else:
        failed |= bool(c5); print((f"FAIL C5: {'; '.join(c5)}" if c5 else "PASS C5 manual merge") + f" [{elapsed:.2f}s]")
    c6, elapsed, exc = _safe("C6", lambda: check_c6(root, names))
    if exc: print(f"FAIL C6: crashed: {exc}"); failed = True
    else:
        hard_c6 = [finding for finding in c6 if not finding.startswith("WARN ")]
        warnings_c6 = [finding for finding in c6 if finding.startswith("WARN ")]
        failed |= bool(hard_c6)
        if hard_c6 or warnings_c6:
            labels = []
            if hard_c6:
                labels.append(f"FAIL C6: {'; '.join(hard_c6)}")
            if warnings_c6:
                labels.append(f"WARN C6: {'; '.join(warning[5:] for warning in warnings_c6)}")
            print("; ".join(labels) + f" [{elapsed:.2f}s]")
        else:
            print(f"PASS C6 fake asserts [{elapsed:.2f}s]")
    c7, elapsed, exc = _safe("C7", lambda: check_c7(args.claims, results))
    if exc: print(f"FAIL C7: crashed: {exc}"); failed = True
    else:
        failed |= bool(c7); print((f"FAIL C7: {'; '.join(c7)}" if c7 else ("PASS C7 claims" if args.claims else "SKIP C7 claims: no --claims")) + f" [{elapsed:.2f}s]")
    sep = root / "scripts/dev/sep_check.py"
    if not sep.exists():
        print("SKIP C8 separation: scripts/dev/sep_check.py not present [0.00s]")
    else:
        def run_c8():
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            return _run([sys.executable, str(sep), "--base", args.base], root, env)
        c8, elapsed, exc = _safe("C8", run_c8)
        if exc:
            failed = True
            print(f"FAIL C8: crashed: {exc} [{elapsed:.2f}s]")
        else:
            ok = c8.returncode == 0; failed |= not ok
            print(f"{'PASS' if ok else 'FAIL'} C8 separation exit={c8.returncode}: {c8.stdout.strip()} [{elapsed:.2f}s]" )
    c9, elapsed, exc = _safe("C9", lambda: check_c9(root, args.base, names))
    if exc:
        failed = True
        print(f"FAIL C9: crashed: {exc} [{elapsed:.2f}s]")
    else:
        failed |= bool(c9)
        print((f"FAIL C9: {'; '.join(c9)}" if c9 else "PASS C9 pronoun scanner diff") + f" [{elapsed:.2f}s]")
    return 1 if failed else 0


def main(argv=None):
    try:
        return _main_impl(argv)
    finally:
        cleanup_pregate_test_dirs()


if __name__ == "__main__":
    raise SystemExit(main())
