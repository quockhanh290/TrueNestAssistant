"""Mechanical preparation for an Opus gate (Windows, Python standard library only)."""
from __future__ import annotations

import argparse
import ast
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed

EXCLUDED = {"TASK.md", "SCRATCHPAD.md", "COMMIT_MSG.txt", "COMMIT_FILES.txt", "debug.log"}
EXCLUDED_PREFIXES = ("_norm/", ".wrangler/", ".coord/", "pytest-of-", "__pycache__/", ".pytest_cache/")
SUMMARY_RE = re.compile(r"(?P<n>\d+)\s+(?P<word>passed|failed|xfailed|xpassed|errors?|skipped)")
SCAN_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|\bfetch\s*\(|\bwindow\.Telegram\b|\blocation\b")


def run(cmd, cwd, env=None, timeout=1200):
    return subprocess.run(cmd, cwd=str(cwd), env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=timeout, encoding="utf-8", errors="replace")


def git(root, *args, timeout=120):
    return run(["git", "-c", "safe.directory=*", *args], root, timeout=timeout)


def _norm(path):
    return path.replace("\\", "/")


def excluded(path):
    p = _norm(path)
    name = Path(p).name
    return (p in EXCLUDED or p.startswith(EXCLUDED_PREFIXES) or p.startswith("_") or
            (p.startswith("ui/") and re.fullmatch(r"mock.*\.html", name) is not None) or
            p == "data/danang_location_catalog_summary.json" or
            re.fullmatch(r"tests/_tmp_db_guard_.*\.py", p) is not None or
            ("/" not in p and name.lower().endswith((".key", ".url", ".txt"))))


def lane_files(lane, base):
    p = git(lane, "diff", "--name-only", base)
    if p.returncode:
        raise RuntimeError(p.stdout.strip() or "cannot inspect lane diff")
    names = {_norm(x.strip()) for x in p.stdout.splitlines()
             if x.strip() and not x.lower().startswith(("warning:", "error:"))}
    p = git(lane, "ls-files", "--others", "--exclude-standard")
    if p.returncode:
        raise RuntimeError(p.stdout.strip() or "cannot inspect untracked files")
    names.update(_norm(x.strip()) for x in p.stdout.splitlines()
                 if x.strip() and not x.lower().startswith(("warning:", "error:")))
    return sorted(x for x in names if not excluded(x))


def blob(root, rev, path):
    p = git(root, "show", f"{rev}:{path}")
    return p.stdout if p.returncode == 0 else None


def _write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n").replace("\r", "\n"), encoding="utf-8", newline="\n")


def merge_one(lane, main, base, main_sha, merged, rel):
    lane_path = lane / rel
    dest = merged / rel
    ours = lane_path.read_text(encoding="utf-8", errors="replace") if lane_path.exists() else None
    base_text = blob(lane, base, rel)
    main_text = blob(main, main_sha, rel)
    if ours is None:
        if main_text is not None and base_text != main_text:
            dest.unlink(missing_ok=True)
        else:
            dest.unlink(missing_ok=True)
        return "deleted"
    if main_text == base_text:
        _write_text(dest, ours)
        return "copy"
    if ours == base_text:
        _write_text(dest, main_text or "")
        return "copy"
    with tempfile.TemporaryDirectory(prefix="gate_merge_") as td:
        t = Path(td)
        for n, value in (("ours", ours), ("base", base_text or ""), ("main", main_text or "")):
            _write_text(t / n, value)
        out = run(["git", "merge-file", "-p", str(t / "ours"), str(t / "base"), str(t / "main")], t)
        _write_text(dest, out.stdout)
        return "merged" if out.returncode == 0 else "CONFLICT"


def prepare_tree(lane, main, base, main_sha, out):
    merged = out / "merged"
    p = run(["git", "-c", "safe.directory=*", "clone", "--no-hardlinks", str(main), str(merged)], out, timeout=1200)
    if p.returncode:
        raise RuntimeError(p.stdout)
    p = git(merged, "checkout", "--detach", main_sha)
    if p.returncode:
        raise RuntimeError(p.stdout)
    rows = []
    for rel in lane_files(lane, base):
        kind = merge_one(lane, main, base, main_sha, merged, rel)
        rows.append((kind, rel))
    (out / "COMMIT_FILES.draft.txt").write_text("\n".join(f"{k}\t{p}" for k, p in rows) + "\n", encoding="utf-8")
    return merged, rows


def env_for(root):
    e = os.environ.copy()
    e.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", TMP="C:\\tmp", TEMP="C:\\tmp",
             BOT_DB_PATH=f"C:\\tmp\\gp_{uuid.uuid4().hex}.db")
    Path("C:\\tmp").mkdir(parents=True, exist_ok=True)
    return e


def parse_pytest(text, xml=None):
    def exception_line(value):
        detail = value.strip().splitlines()
        for line in detail:
            clean = line.strip()
            if re.search(r"(?:Error|Exception)(?:\s+at)?\b|SyntaxError", clean):
                return clean.removeprefix("E ").strip()
        return next((line.strip() for line in detail if line.strip()), "error")

    counts = {"passed": 0, "failed": 0, "xfailed": 0, "xpassed": 0, "errors": 0, "skipped": 0}
    fails = []
    has_xml_report = bool(xml and Path(xml).exists())
    if has_xml_report:
        try:
            root = ET.parse(xml).getroot()
            for case in root.iter("testcase"):
                if case.find("error") is not None:
                    counts["errors"] += 1
                    error = case.find("error")
                    first = exception_line(error.text or "") if error is not None else "error"
                    ident = "::".join(x for x in (case.attrib.get("classname"), case.attrib.get("name")) if x)
                    fails.append(f"{ident or 'collection'}: {first}")
                elif case.find("failure") is not None:
                    failure = case.find("failure")
                    marker = ((failure.attrib.get("message", "") if failure is not None else "") + " " + (failure.text or ""))
                    counts["xpassed" if "XPASS" in marker else "failed"] += 1
                    if "XPASS" not in marker:
                        ident = "::".join(x for x in (case.attrib.get("classname"), case.attrib.get("name")) if x)
                        if ident:
                            fails.append(ident)
                elif case.find("skipped") is not None:
                    msg = (case.find("skipped").attrib.get("message", "") + " " + case.find("skipped").attrib.get("type", "")).lower()
                    counts["xfailed" if "xfail" in msg else "skipped"] += 1
                else: counts["passed"] += 1
        except (ET.ParseError, OSError):
            pass
    for m in SUMMARY_RE.finditer(text):
        word = "errors" if m.group("word").startswith("error") else m.group("word")
        if counts.get(word, 0) == 0:
            counts[word] = max(counts[word], int(m.group("n")))
    if not has_xml_report:
        pending_error = None
        for line in text.splitlines():
            m = re.search(r"FAILED\s+([^\s]+)|ERROR\s+([^\s]+)", line)
            if m:
                ident = m.group(1) or m.group(2)
                if "ERROR" in m.group(0):
                    pending_error = ident
                else:
                    fails.append(ident)
            elif pending_error and line.strip() and not line.lstrip().startswith(("-", "=")):
                fails.append(f"{pending_error}: {exception_line(line)}")
                pending_error = None
    return counts, fails


def junit_failed_ids(xml):
    """Return failed/error test ids from a pytest JUnit report."""
    if not Path(xml).exists():
        return []
    try:
        root = ET.parse(xml).getroot()
    except (ET.ParseError, OSError):
        return []
    result = []
    for case in root.iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            ident = "::".join(x for x in (case.attrib.get("classname"), case.attrib.get("name")) if x)
            if ident:
                result.append(ident)
    return result


def junit_failed_nodes(xml):
    """Return pytest-selectable node ids for failed/error JUnit cases."""
    nodes = []
    if not Path(xml).exists():
        return nodes
    try:
        root = ET.parse(xml).getroot()
    except (ET.ParseError, OSError):
        return nodes
    for case in root.iter("testcase"):
        if case.find("failure") is None and case.find("error") is None:
            continue
        classname = case.attrib.get("classname", "")
        test_name = case.attrib.get("name", "")
        filename = case.attrib.get("file")
        if not filename:
            parts = classname.split(".") if classname else []
            class_index = next((i for i, part in enumerate(parts)
                                if part.startswith("Test")), len(parts))
            module_parts, class_parts = parts[:class_index], parts[class_index:]
            filename = "/".join(module_parts)
            if filename and not filename.endswith(".py"):
                filename += ".py"
        else:
            filename = filename.replace("\\", "/")
            module = filename[:-3] if filename.endswith(".py") else filename
            module_name = module.replace("/", ".")
            class_parts = classname.removeprefix(module_name + ".").split(".")
            if class_parts == [classname] or class_parts == [module_name]:
                class_parts = []
        node_parts = [filename, *class_parts, test_name]
        node = "::".join(part for part in node_parts if part)
        if node:
            nodes.append(node)
    return nodes


def merge_junit_results(final_xml, rerun_xml):
    """Replace parallel testcases with their serial rerun testcase results."""
    if not Path(final_xml).exists() or not Path(rerun_xml).exists():
        return
    try:
        report = ET.parse(final_xml)
        rerun = ET.parse(rerun_xml)
    except (ET.ParseError, OSError):
        return
    replacements = {}
    for case in rerun.getroot().iter("testcase"):
        ident = "::".join(x for x in (case.attrib.get("classname"), case.attrib.get("name")) if x)
        if ident:
            replacements[ident] = case
    for parent in report.getroot().iter():
        for child in list(parent):
            if child.tag != "testcase":
                continue
            ident = "::".join(x for x in (child.attrib.get("classname"), child.attrib.get("name")) if x)
            replacement = replacements.get(ident)
            if replacement is not None:
                parent.remove(child)
                parent.append(replacement)
    report.write(final_xml, encoding="utf-8", xml_declaration=True)


def pytest_run(root, target, outlog, runxfail=False, timeout=1200, plugin=None, mutation=None, workers=0):
    xml = Path(outlog).with_suffix(".xml")
    xml.unlink(missing_ok=True)
    targets = target if isinstance(target, (list, tuple)) else [target]
    cmd = [sys.executable, "-m", "pytest", *[str(x) for x in targets], "-q", "-p", "no:cacheprovider", "--tb=line", "-rf", "-o", "junit_family=xunit1", f"--junitxml={xml}"]
    if workers:
        cmd[3:3] = ["-n", str(workers)]
    if runxfail: cmd.append("--runxfail")
    env = env_for(root)
    if plugin:
        env["PYTHONPATH"] = str(Path(plugin).parent) + os.pathsep + env.get("PYTHONPATH", "")
        env["GATE_MUTATION_FILE"] = str(plugin.parent / "_gate_mutations.py")
        env["GATE_MUTATION"] = mutation or ""
        cmd += ["-p", "gate_mut_plugin"]
    try:
        p = run(cmd, root, env, timeout)
        Path(outlog).write_text(p.stdout, encoding="utf-8")
        return p.returncode, *parse_pytest(p.stdout, xml)
    except subprocess.TimeoutExpired as exc:
        text = exc.stdout or ""
        if isinstance(text, bytes):
            text = text.decode("utf-8", errors="replace")
        Path(outlog).write_text(text + "\nTIMEOUT\n", encoding="utf-8")
        counts, _fails = parse_pytest(text, xml)
        counts["errors"] = max(1, counts["errors"])
        progress = max((int(value) for value in re.findall(r"\[\s*(\d+)%\]", text)), default=0)
        return 124, counts, [f"TIMEOUT after {timeout} s at {progress}%"]


def full_suite_run(root, label, logs, workers, timeout):
    """Run a full suite in parallel, then serially verify only its failures."""
    log = logs / f"full_{label}.log"
    started = time.monotonic()
    result = pytest_run(root, ".", log, False, timeout, workers=workers)
    rerun = 0
    flaky = []
    if result[0] == 124:
        return result, time.monotonic() - started, rerun, flaky
    if workers > 0:
        failed_ids = junit_failed_ids(log.with_suffix(".xml"))
        failed_nodes = junit_failed_nodes(log.with_suffix(".xml"))
        rerun = len(failed_ids)
        if failed_nodes:
            rerun_result = pytest_run(root, failed_nodes, logs / f"full_{label}_rerun.log", False, timeout, workers=0)
            rerun_counts = rerun_result[1]
            if sum(rerun_counts.values()) == 0:
                rerun_counts["errors"] = 1
                result = (rerun_result[0] or 5, rerun_counts,
                          ["serial rerun: collected 0 tests"])
                elapsed = time.monotonic() - started
                return result, elapsed, rerun, []
            rerun_ids = set(junit_failed_ids(logs / f"full_{label}_rerun.xml"))
            flaky = [test_id for test_id in failed_ids if test_id not in rerun_ids]
            merge_junit_results(log.with_suffix(".xml"), logs / f"full_{label}_rerun.xml")
            counts, fails = parse_pytest("", log.with_suffix(".xml"))
            result = (0 if counts["failed"] == counts["errors"] == 0 else 1, counts, fails)
    elapsed = time.monotonic() - started
    return result, elapsed, rerun, flaky


def full_test_file_list(root):
    """Return the files pytest can collect for the full-suite cache identity."""
    ignored = {".git", ".pytest_cache", "__pycache__"}
    return sorted(_norm(str(p.relative_to(root))) for p in root.rglob("test*.py")
                  if not any(part in ignored for part in p.parts))


def full_pytest_identity():
    command = [sys.executable, "-m", "pytest", ".", "-q", "-p", "no:cacheprovider",
               "--tb=line", "-rf", "--junitxml=<junitxml>"]
    return "\0".join(command)


def full_cache_key(main_sha, test_files):
    file_hash = hashlib.sha256("\n".join(test_files).encode("utf-8")).hexdigest()
    command_hash = hashlib.sha256(full_pytest_identity().encode("utf-8")).hexdigest()
    # Keep the directory name short enough for Windows temp paths; metadata
    # retains the complete hashes for validation.
    return f"{main_sha}-{file_hash[:16]}-{command_hash[:16]}", file_hash, command_hash


def load_full_cache(cache_dir, main_sha, test_files, xml_dest):
    key, file_hash, command_hash = full_cache_key(main_sha, test_files)
    entry = Path(cache_dir) / key
    metadata_path = entry / "metadata.json"
    xml_path = entry / "junit.xml"
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (metadata.get("main_sha") != main_sha or metadata.get("test_file_hash") != file_hash or
                metadata.get("pytest_command_hash") != command_hash or
                not isinstance(metadata.get("summary_lines"), list) or
                not metadata.get("summary_lines") or
                not all(isinstance(line, str) for line in metadata["summary_lines"]) or
                not isinstance(metadata.get("created_at"), str) or not xml_path.is_file()):
            return None
        ET.parse(xml_path)
        xml_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(xml_path, xml_dest)
        return metadata["created_at"], metadata["summary_lines"]
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, ET.ParseError):
        return None


def store_full_cache(cache_dir, main_sha, test_files, xml_source, summary_lines):
    key, file_hash, command_hash = full_cache_key(main_sha, test_files)
    entry = Path(cache_dir) / key
    temp = Path(cache_dir) / f".{key}.{uuid.uuid4().hex}.tmp"
    try:
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        temp.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(xml_source, temp / "junit.xml")
        ET.parse(temp / "junit.xml")
        (temp / "metadata.json").write_text(json.dumps({
            "main_sha": main_sha, "test_file_hash": file_hash,
            "pytest_command_hash": command_hash,
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "summary_lines": list(summary_lines),
        }), encoding="utf-8")
        if entry.exists():
            shutil.rmtree(entry)
        entry.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(temp / "junit.xml", entry / "junit.xml")
        shutil.copyfile(temp / "metadata.json", entry / "metadata.json")
    except (OSError, ET.ParseError):
        shutil.rmtree(temp, ignore_errors=True)
    else:
        shutil.rmtree(temp, ignore_errors=True)


def scan_added(root, base):
    p = git(root, "diff", "--unified=0", base, "--", "webapp/static")
    hits = []
    path = None; line_no = 0
    for line in p.stdout.splitlines():
        if line.startswith("+++ b/"): path = line[6:]
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line); line_no = int(m.group(1)) if m else line_no
        elif line.startswith("+") and not line.startswith("+++") and path:
            if path.endswith("tokens.css") is False:
                for hit in SCAN_RE.finditer(line[1:]): hits.append(f"{path}:{line_no}: {hit.group(0)}")
            line_no += 1
        elif not line.startswith("-") and path: line_no += 1
    return hits


def mutation_result(root, mutation_file, name, targets, logdir, timeout):
    plugin = Path(__file__).resolve()
    copied = Path(root) / "_gate_mutations.py"
    shutil.copyfile(mutation_file, copied)
    try:
        rc, counts, fails = pytest_run(root, targets, logdir / f"mutation_{name}.log", plugin=plugin, mutation=name, timeout=timeout)
        text = (logdir / f"mutation_{name}.log").read_text(encoding="utf-8", errors="replace")
        assertion = "AssertionError" in text or "assert " in text
        status = "killed" if counts["failed"] and assertion else ("error" if counts["errors"] or rc == 124 else "survived")
        return name, status, (fails[0] if fails else "")
    finally:
        copied.unlink(missing_ok=True)


def summary_line(step, counts, fails, log_file=None):
    c = " ".join(f"{k}={v}" for k, v in counts.items())
    lines = [f"- {step}: {c}"]
    shown = fails[:10]
    if shown:
        lines.extend((f"  {item}" if item.startswith("TIMEOUT after ") else f"  failing: {item}")[:200]
                     for item in shown)
    elif not fails:
        lines.append("  failing: none")
    if len(fails) > len(shown):
        suffix = f"(+{len(fails) - len(shown)} more"
        if log_file:
            suffix += f", see {log_file}"
        lines.append(f"  {suffix})")
    return "\n".join(lines)


def conflict_hunks(path, limit=20):
    """Return the first conflict hunk lines, capped per file for the summary."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    result = []
    in_hunk = False
    for line in lines:
        if line.startswith("<<<<<<<"):
            in_hunk = True
        if in_hunk:
            result.append(line[:198])
            if len(result) >= limit:
                break
        if in_hunk and line.startswith(">>>>>>>"):
            in_hunk = False
    return result


def conflict_summary(lines, rows, merged):
    lines.extend(["", "## Conflicts"])
    for _kind, rel in sorted(rows):
        lines.append(f"- {rel}")
        lines.extend(f"  {line}" for line in conflict_hunks(merged / rel))


def safe_out(path, repo):
    path = Path(path).resolve(); repo = Path(repo).resolve()
    if path == repo or (path / ".git").exists() or path.name == ".git":
        raise ValueError("--out may not be a repository or git worktree")
    if path.exists(): shutil.rmtree(path)
    path.mkdir(parents=True)
    (path / "logs").mkdir()
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane", required=True); ap.add_argument("--lane-base", required=True)
    ap.add_argument("--main", default="HEAD"); ap.add_argument("--repo", default=r"D:\TrueNest\TrueNestAssistant")
    ap.add_argument("--out", required=True); ap.add_argument("--accept", action="append", default=[])
    ap.add_argument("--related", action="append", default=[]); ap.add_argument("--full", action="store_true")
    ap.add_argument("--mutations"); ap.add_argument("--precheck", action="store_true")
    ap.add_argument("--cache-dir", default=r"C:\tmp\gate_prep_cache")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--workers", type=int, default=12, help="full-suite xdist workers (0 = serial)")
    ap.add_argument("--step-timeout", type=int, default=1200); ap.add_argument("--full-timeout", type=int, default=2400)
    a = ap.parse_args(argv); started = time.monotonic(); out = None
    lane_arg = Path(a.lane)
    if not lane_arg.is_dir():
        ap.error(f"--lane must be an existing directory: {a.lane}")
    if a.mutations and (Path(a.mutations).suffix.lower() != ".py" or not Path(a.mutations).is_file()):
        ap.error(f"--mutations must be an existing .py file: {a.mutations}")
    try:
        lane, main_repo = Path(a.lane).resolve(), Path(a.repo).resolve()
        main_sha = a.main if a.main != "HEAD" else (git(main_repo, "rev-parse", "HEAD").stdout.strip())
        out = safe_out(a.out, main_repo); logs = out / "logs"
        merged, rows = prepare_tree(lane, main_repo, a.lane_base, main_sha, out)
        conflicts = [p for k, p in rows if k == "CONFLICT"]
        lines = ["# Gate preparation summary", "", f"- lane-base: {a.lane_base}", f"- main: {main_sha}", f"- lane: {lane}", "", "## Files"]
        for k, p in sorted(rows, key=lambda x: (x[0] != "CONFLICT", x[1])): lines.append(f"- {k}: {p}")
        if conflicts:
            conflict_summary(lines, [("CONFLICT", p) for p in conflicts], merged)
            (out / "PREP_SUMMARY.md").write_text("\n".join(line[:200] for line in lines[:150]) + "\n", encoding="utf-8")
            return 1
        if a.precheck:
            steps = []
        else: steps = ["related", "pregate", "scan"]
        all_results = []
        if a.accept:
            def acc(item):
                return item, pytest_run(merged, item, logs / ("accept_" + Path(item).name + ".log"), False, a.step_timeout), pytest_run(merged, item, logs / ("accept_" + Path(item).name + "_runxfail.log"), True, a.step_timeout)
            with ThreadPoolExecutor(max_workers=min(4, len(a.accept))) as ex:
                for f in as_completed([ex.submit(acc, x) for x in a.accept]): all_results.append(f.result())
            for item, normal, xf in all_results:
                lines.append(summary_line("accept " + item, normal[1], normal[2], f"logs/accept_{Path(item).name}.log"))
                lines.append(summary_line("accept-runxfail " + item, xf[1], xf[2], f"logs/accept_{Path(item).name}_runxfail.log"))
        for item in a.related:
            r = pytest_run(merged, item, logs / ("related_" + Path(item).name + ".log"), False, a.step_timeout); lines.append(summary_line("related " + item, r[1], r[2], f"logs/related_{Path(item).name}.log"))
        if not a.precheck:
            for label, script in (("pregate", "scripts/dev/pregate.py"), ("sep_check", "scripts/dev/sep_check.py")):
                p = run([sys.executable, script, "--base", main_sha], merged, env_for(merged), a.step_timeout)
                (logs / f"{label}.log").write_text(p.stdout, encoding="utf-8")
                lines.append(f"- {label}: exit={p.returncode}; " + " | ".join(x for x in p.stdout.splitlines() if "FAIL" in x or "WARN" in x))
            hits = scan_added(merged, main_sha); (logs / "scan.log").write_text("\n".join(hits), encoding="utf-8"); lines.append("- static scan: " + (" | ".join(hits) if hits else "none"))
        if a.mutations and not a.precheck:
            spec = run([sys.executable, "-c", "import importlib.util,sys; s=importlib.util.spec_from_file_location('m',sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print('\\n'.join(m.MUTATIONS))", a.mutations], Path.cwd())
            names = []
            # Loading is intentionally done in this process so patch functions stay opaque to the tool.
            modspec = {}; exec(compile(Path(a.mutations).read_text(encoding="utf-8"), a.mutations, "exec"), modspec)
            for name, (_, targets) in modspec.get("MUTATIONS", {}).items(): names.append(mutation_result(merged, Path(a.mutations), name, targets, logs, a.step_timeout))
            lines.append("- mutations: " + " | ".join(f"{n}={s} first={f or 'none'}" for n, s, f in names))
        if a.full:
            if a.workers < 0:
                raise ValueError("--workers must be >= 0")
            main_tree = out / "main"; p = run(["git", "clone", "--no-hardlinks", str(main_repo), str(main_tree)], out, timeout=a.step_timeout)
            if p.returncode: raise RuntimeError(p.stdout)
            p = git(main_tree, "checkout", "--detach", main_sha)
            main_xml = logs / "full_main.xml"
            cached = None if a.no_cache else load_full_cache(a.cache_dir, main_sha, full_test_file_list(main_tree), main_xml)
            if cached:
                cached_date, cached_lines = cached
                lines.append(f"- main baseline: reused from {cached_date} {main_sha}")
                lines.extend(cached_lines)
                cm, fm = parse_pytest("", main_xml)
                rm = 0 if cm["failed"] == cm["errors"] == 0 else 1
                lines.append(f"- full main run: workers={a.workers} seconds=0.00 rerun=0 flaky=none (cache)")
            else:
                (rm, cm, fm), main_seconds, main_rerun, main_flaky = full_suite_run(
                    main_tree, "main", logs, a.workers, a.full_timeout)
                if main_xml.exists() and not a.no_cache:
                    store_full_cache(a.cache_dir, main_sha, full_test_file_list(main_tree), main_xml,
                                     [summary_line("full main", cm, fm, "logs/full_main.log")])
                lines.append(summary_line("full main", cm, fm, "logs/full_main.log"))
                lines.append(f"- full main run: workers={a.workers} seconds={main_seconds:.2f} rerun={main_rerun} flaky={'; '.join(main_flaky[:10]) or 'none'}")
            (rg, cg, fg), merged_seconds, merged_rerun, merged_flaky = full_suite_run(
                merged, "merged", logs, a.workers, a.full_timeout)
            lines.append(summary_line("full merged", cg, fg, "logs/full_merged.log")); lines.append(f"- full-suite diff: new={sorted(set(fg)-set(fm))[:10]}; fixed={sorted(set(fm)-set(fg))[:10]}; common={sorted(set(fm)&set(fg))[:10]}")
            lines.append(f"- full merged run: workers={a.workers} seconds={merged_seconds:.2f} rerun={merged_rerun} flaky={'; '.join(merged_flaky[:10]) or 'none'}")
        lines.append(f"- wall time: {time.monotonic()-started:.2f}s")
        (out / "PREP_SUMMARY.md").write_text("\n".join(line[:200] for line in lines[:150]) + "\n", encoding="utf-8")
        return 1 if conflicts else 0
    except Exception as exc:
        if out:
            (out / "PREP_SUMMARY.md").write_text(f"# Gate preparation summary\n\n- tool error: {exc}\n", encoding="utf-8")
        print(f"tool error: {exc}", file=sys.stderr); return 2


if __name__ == "__main__": sys.exit(main())
