"""Chay dot bien CB3 tu MUTATIONS.md tren cac ban sao tam, khong sua cay nguon.

BAT = it nhat mot test duoc neu trong dong do. SONG = tat ca van xanh.
KHONG AP DUOC = khong tim duoc mot phep thay the duy nhat/an toan, loi cu phap,
hoac pytest khong thu thap duoc test; trang thai nay khong duoc tinh la pass.

Usage: python run_mutations_cb3.py [--tree D:\\TrueNest\\TrueNestCB1]
       [--jobs 4] [--only 1,2] [--out file] [--list]
"""
import argparse
import concurrent.futures as cf
import os
import pathlib
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import time


HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_TREE = pathlib.Path(r"D:\TrueNest\TrueNestCB1")
ABBR = {
    "o": "test_cb3_outbox.py",
    "ti": "test_cb3_timing.py",
    "sh": "test_cb3_shortlist.py",
    "sc": "test_cb3_schedule.py",
    "pk": "test_cb3_pick.py",
    "pr": "test_cb3_privacy.py",
    "af": "test_cb3_after.py",
    "ui": "test_cb3_ui.py",
}


def _plain(cell):
    return re.sub(r"`([^`]*)`", r"\1", cell).strip()


def _tests(cell, previous=()):
    names = list(re.finditer(r"test_[A-Za-z0-9_]+(?:\[[^\]]+\])?", cell))
    if not names and "hai test tr" in cell:
        return list(previous)
    out = []
    for hit in names:
        prefixes = list(re.finditer(r"(?<![A-Za-z])(o|ti|sh|sc|pk|pr|af|ui)(?![A-Za-z])", cell[:hit.start()]))
        if not prefixes:
            raise ValueError("test khong co viet tat tep: " + hit.group(0))
        prefix = prefixes[-1].group(1)
        out.append((ABBR[prefix], hit.group(0)))
    if not out:
        raise ValueError("khong doc duoc test bat")
    return out


def parse_mutations(path):
    specs, bad, table_lines = [], [], 0
    previous_tests = ()
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not re.match(r"^\|\s*\d+\s*\|", raw):
            continue
        table_lines += 1
        try:
            cols = [x.strip() for x in raw.strip().strip("|").split("|")]
            if len(cols) != 6:
                raise ValueError("can 6 cot, co %d" % len(cols))
            number = int(cols[0])
            file_name = _plain(cols[1]).rstrip("*")
            file_name = re.sub(r":\d+$", "", file_name).replace("/", os.sep)
            tests = _tests(cols[5], previous_tests)
            previous_tests = tuple(tests)
            specs.append({
                "id": number,
                "file": file_name,
                "find": cols[2],
                "replace": cols[3],
                "intent": _plain(cols[4]),
                "tests": tests,
                "line": line_no,
            })
        except Exception as exc:  # malformed input must be visible to the operator
            bad.append((line_no, raw, str(exc)))
    return specs, bad, table_lines


def build_base(src, tmp):
    """Copy only what CB3 tests need. The source tree remains read-only."""
    src = os.path.abspath(src)
    base = os.path.join(tmp, "base")

    def ignore(directory, names):
        rel = os.path.relpath(directory, src).replace("\\", "/")
        out = {n for n in names if n in ("__pycache__", ".wrangler", ".pytest_cache", "_norm", "node_modules", "_e2e_run")}
        if ".git" in names:
            out.add(".git")
        if rel == ".":
            out |= {n for n in names if n in ("docs", "ui", "UI", "stitch_ui", "logs", "TrueNestAssistant", ".coord")}
        if rel == "tests":
            keep = {"acceptance", "conftest.py", "__init__.py", "parity_helpers.py", "test_flows.py"}
            out |= {n for n in names if n not in keep}
        if rel == "tests/acceptance":
            keep = {"cb3", "compare", "reqedit", "cb2a", "cb2b", "conftest.py", "__init__.py"}
            out |= {n for n in names if n not in keep}
        return out

    shutil.copytree(src, base, ignore=ignore)
    return base


def _target(root, stated):
    direct = pathlib.Path(root, stated)
    if direct.is_file():
        return direct
    matches = [p for p in pathlib.Path(root).rglob(pathlib.Path(stated).name)
               if "tests" not in p.parts and ".git" not in p.parts]
    return matches[0] if len(matches) == 1 else None


def _tokens(cell):
    return sorted({x for x in re.findall(r"`([^`]*)`", cell) if x}, key=len, reverse=True)


def _replacement_pairs(find_cell, replace_cell):
    olds, news = _tokens(find_cell), _tokens(replace_cell)
    pairs = []
    for old in olds:
        for new in news:
            candidate = new
            if "=" in old and "=" not in new and old.rstrip().split("=", 1)[1].strip():
                candidate = old.split("=", 1)[0] + "= " + new
            pairs.append((old, candidate))
    return sorted(set(pairs), key=lambda pair: len(pair[0]), reverse=True)


def apply_mutation(root, spec):
    path = _target(root, spec["file"])
    if path is None:
        return False, "khong tim thay duy nhat tep %s" % spec["file"]
    text = path.read_text(encoding="utf-8")
    matches = []
    for old, new in _replacement_pairs(spec["find"], spec["replace"]):
        count = text.count(old)
        if count == 1 and old != new:
            matches.append((old, new))
    if len(matches) != 1:
        detail = "khong co" if not matches else "co %d" % len(matches)
        return False, "%s phep thay the duy nhat trong %s" % (detail, path.relative_to(root))
    old, new = matches[0]
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="")
    if path.suffix == ".py":
        try:
            py_compile.compile(str(path), doraise=True)
        except py_compile.PyCompileError as exc:
            return False, "dot bien loi cu phap: %s" % str(exc).splitlines()[-1]
    return True, "%s: %r -> %r" % (path.relative_to(root), old, new)


def run_named_tests(root, spec, tmp):
    nodes = ["tests/acceptance/cb3/%s::%s" % pair for pair in spec["tests"]]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               BOT_DB_PATH=os.path.join(tmp, "mutation_%s.db" % spec["id"]))
    env.pop("ANTHROPIC_API_KEY", None)
    cmd = [sys.executable, "-m", "pytest", *nodes, "-q", "-p", "no:cacheprovider", "--tb=no", "-rfE"]
    try:
        proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=1500)
    except subprocess.TimeoutExpired:
        return None, "pytest TIMEOUT"
    output = (proc.stdout + "\n" + proc.stderr).strip()
    if re.search(r"(?:collected 0 items|no tests ran)", output, re.I) or proc.returncode == 5:
        return None, "pytest thu thap 0 test"
    tail = output.splitlines()[-1] if output else "khong co output"
    return proc.returncode, tail


def one(spec, base, tmp):
    work = os.path.join(tmp, "w_%03d" % spec["id"])
    shutil.copytree(base, work)
    started = time.time()
    try:
        applied, detail = apply_mutation(work, spec)
        if not applied:
            return spec["id"], "KHONG AP DUOC", detail
        rc, tail = run_named_tests(work, spec, tmp)
        if rc is None:
            return spec["id"], "KHONG AP DUOC", "%s | %s" % (detail, tail)
        status = "SONG" if rc == 0 else "BAT"
        return spec["id"], status, "%s | %s | %.0fs" % (detail, tail, time.time() - started)
    except Exception as exc:
        return spec["id"], "KHONG AP DUOC", "loi cong cu: %r" % exc
    finally:
        shutil.rmtree(work, ignore_errors=True)


def print_list(specs, bad, table_lines):
    for spec in specs:
        nodes = ", ".join("%s::%s" % x for x in spec["tests"])
        print("%03d | %s | %s | %s" % (spec["id"], spec["file"], nodes, spec["intent"]))
    print("PARSED %d / %d mutations" % (len(specs), table_lines))
    if bad:
        print("KHONG PARSE DUOC %d dong:" % len(bad))
        for line_no, raw, reason in bad:
            print("  dong %d: %s | %s" % (line_no, reason, raw))
    else:
        print("KHONG PARSE DUOC 0 dong")


def main():
    parser = argparse.ArgumentParser(description="Chay cac dot bien CB3 tren ban sao tam cua cay san pham.")
    parser.add_argument("--tree", default=str(DEFAULT_TREE))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--only", default="", help="danh sach so, vi du 1,2,37")
    parser.add_argument("--out", default=str(HERE / "mut_cb3_results.txt"))
    parser.add_argument("--list", action="store_true", help="chi parse va in MUTATIONS.md; khong copy hay chay test")
    args = parser.parse_args()
    tree = pathlib.Path(args.tree).resolve()
    mutation_file = tree / "tests" / "acceptance" / "cb3" / "MUTATIONS.md"
    specs, bad, table_lines = parse_mutations(mutation_file)
    if args.list:
        print_list(specs, bad, table_lines)
        return 0 if not bad and len(specs) == table_lines else 2
    wanted = {int(x) for x in args.only.split(",") if x.strip()} if args.only else None
    specs = [s for s in specs if wanted is None or s["id"] in wanted]
    tmp = tempfile.mkdtemp(prefix="cb3mut_")
    lines = ["PARSED %d / %d; unparsed=%d" % (len(specs), table_lines, len(bad))]
    counts = {"BAT": 0, "SONG": 0, "KHONG AP DUOC": 0}
    try:
        base = build_base(str(tree), tmp)
        with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            for number, status, detail in pool.map(lambda s: one(s, base, tmp), specs):
                counts[status] += 1
                line = "%03d %-15s %s" % (number, status, detail)
                lines.append(line)
                print(line, flush=True)
        summary = "SUMMARY BAT=%d SONG=%d KHONG_AP_DUOC=%d TOTAL=%d" % (
            counts["BAT"], counts["SONG"], counts["KHONG AP DUOC"], len(specs))
        lines.append(summary)
        print(summary)
        pathlib.Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if counts["SONG"] == 0 and counts["KHONG AP DUOC"] == 0 and not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
