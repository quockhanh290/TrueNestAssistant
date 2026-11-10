"""Compare a lane's full pytest suite with a detached base worktree."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET


def run(command, cwd, *, env=None, timeout=120):
    return subprocess.run(command, cwd=str(cwd), env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", timeout=timeout)


def git(root, *args, timeout=120):
    return run(["git", "-c", "safe.directory=*", *args], root, timeout=timeout)


def pytest_xdist_processes():
    """Return command lines of other pytest processes using xdist."""
    if os.name == "nt":
        command = ["powershell", "-NoProfile", "-Command",
                   "Get-CimInstance Win32_Process | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"]
        result = run(command, Path.cwd())
        if result.returncode:
            raise RuntimeError("cannot inspect running processes: " + result.stdout.strip())
        raw = json.loads(result.stdout or "[]")
        rows = raw if isinstance(raw, list) else [raw]
        candidates = [(int(row.get("ProcessId", 0)), row.get("CommandLine") or "") for row in rows]
    else:
        result = run(["ps", "-eo", "pid=,args="], Path.cwd())
        if result.returncode:
            raise RuntimeError("cannot inspect running processes: " + result.stdout.strip())
        candidates = []
        for line in result.stdout.splitlines():
            match = re.match(r"\s*(\d+)\s+(.*)", line)
            if match:
                candidates.append((int(match.group(1)), match.group(2)))
    found = []
    for pid, command_line in candidates:
        if pid == os.getpid():
            continue
        if re.search(r"(?:^|[\\/\s])pytest(?:\.exe)?(?:\s|$)", command_line, re.I) and re.search(r"(?:^|\s)-n(?:\s|=|$)", command_line):
            found.append(f"PID {pid}: {command_line}")
    return found


def _case_id(case):
    return "::".join(value for value in (case.attrib.get("classname"), case.attrib.get("name")) if value)


def _case_node(case):
    filename = case.attrib.get("file")
    classname = case.attrib.get("classname", "")
    name = case.attrib.get("name", "")
    if not filename:
        return None
    filename = filename.replace("\\", "/")
    module = filename[:-3] if filename.endswith(".py") else filename
    module_name = module.replace("/", ".")
    if not classname or classname == module_name:
        classes = []
    elif classname.startswith(module_name + "."):
        classes = classname[len(module_name) + 1:].split(".")
    else:
        classes = []
    # Collection errors have the module name in ``name`` but no classname.
    # Rerun the file so pytest can reproduce and explain the collection error.
    if not classname:
        name = ""
    else:
        # JUnit XML decodes pytest's escaped non-ASCII parameter IDs, while
        # collection still addresses them with literal ``\\u...`` escapes.
        name = name.encode("ascii", "backslashreplace").decode("ascii")
    return "::".join(part for part in (filename, *classes, name) if part)


def junit_result(path):
    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
    failures = {}
    root = ET.parse(path).getroot()
    for case in root.iter("testcase"):
        ident = _case_id(case)
        if case.find("failure") is not None:
            counts["failed"] += 1
            failures[ident] = _case_node(case)
        elif case.find("error") is not None:
            counts["errors"] += 1
            failures[ident] = _case_node(case)
        elif case.find("skipped") is not None:
            counts["skipped"] += 1
        else:
            counts["passed"] += 1
    return counts, failures


def failure_diff(base_xml, lane_xml, base_rerun_xml=None, lane_rerun_xml=None):
    """Return persistent new/fixed failures and failures that passed on rerun."""
    _base_counts, base_initial = junit_result(base_xml)
    _lane_counts, lane_initial = junit_result(lane_xml)

    def verified(initial, rerun_xml):
        if not rerun_xml or not Path(rerun_xml).is_file():
            return set(initial), set()
        try:
            root = ET.parse(rerun_xml).getroot()
        except (OSError, ET.ParseError):
            return set(initial), set()
        passed = {
            _case_id(case) for case in root.iter("testcase")
            if case.find("failure") is None and case.find("error") is None
            and case.find("skipped") is None
        }
        flaky = set(initial) & passed
        return set(initial) - flaky, flaky

    base_failed, base_flaky = verified(base_initial, base_rerun_xml)
    lane_failed, lane_flaky = verified(lane_initial, lane_rerun_xml)
    return {
        "new": sorted(lane_failed - base_failed),
        "fixed": sorted(base_failed - lane_failed),
        "flaky": sorted(base_flaky | lane_flaky),
    }


def finished_junit(path):
    try:
        root = ET.parse(path).getroot()
        return any(True for _ in root.iter("testcase"))
    except (OSError, ET.ParseError):
        return False


def _progress(log):
    try:
        text = Path(log).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    return max((int(value) for value in re.findall(r"\[\s*(\d+)%\]", text)), default=0)


def _stop_process(process):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        process.kill()


def pytest_run(root, xml, log, workers, timeout, progress_file, label, targets=(".",)):
    command = [sys.executable, "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider", "--tb=line", "-rf",
               "-o", "junit_family=xunit1", f"--junitxml={xml}"]
    if workers:
        command[3:3] = ["-n", str(workers)]
    env = os.environ.copy()
    db_path = Path(tempfile.gettempdir()) / f"full_compare_{uuid.uuid4().hex}.db"
    env.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", BOT_DB_PATH=str(db_path))
    started = time.monotonic()
    with Path(log).open("w", encoding="utf-8") as output:
        process = subprocess.Popen(command, cwd=str(root), env=env, text=True, stdout=output,
                                   stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        while process.poll() is None:
            elapsed = time.monotonic() - started
            progress_file.write_text(f"{label} {_progress(log)}% ({int(elapsed)} s)\n", encoding="utf-8")
            if elapsed >= timeout:
                _stop_process(process)
                db_path.unlink(missing_ok=True)
                raise TimeoutError(f"{label} TIMEOUT after {timeout} s at {_progress(log)}%")
            try:
                process.wait(timeout=min(60, max(1, timeout - elapsed)))
            except subprocess.TimeoutExpired:
                pass
    db_path.unlink(missing_ok=True)
    progress_file.write_text(f"{label} 100% ({int(time.monotonic() - started)} s)\n", encoding="utf-8")
    return process.returncode


def _write_incomplete(out, progress_file, label, message, log):
    try:
        log_lines = Path(log).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        log_lines = []
    lines = [f"INCOMPLETE: {message}"]
    if log_lines:
        lines.extend(["", *log_lines[-20:]])
    (Path(out) / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(progress_file).write_text(f"{label} INCOMPLETE\n", encoding="utf-8")


def _checked_pytest_run(root, xml, log, workers, timeout, progress_file, label, out):
    try:
        code = pytest_run(root, xml, log, workers, timeout, progress_file, label)
    except TimeoutError as exc:
        _write_incomplete(out, progress_file, label, str(exc), log)
        return 124
    if not finished_junit(xml):
        _write_incomplete(
            out, progress_file, label,
            f"{label} pytest exited {code} without a junit report", log,
        )
        return code or 2
    return None


def rerun_failures(root, initial_xml, rerun_xml, rerun_log, timeout, progress_file, label):
    _counts, failures = junit_result(initial_xml)
    if not failures:
        return None
    expected = len(failures)
    nodes = [node for node in failures.values() if node]
    cases = []
    logs = []
    broken_exit = False

    def batches(items, max_items=80, max_chars=12000):
        batch, size = [], 0
        for item in items:
            if batch and (len(batch) >= max_items or size + len(item) + 1 > max_chars):
                yield batch
                batch, size = [], 0
            batch.append(item)
            size += len(item) + 1
        if batch:
            yield batch

    with tempfile.TemporaryDirectory(prefix="full_compare_rerun_") as temp_dir:
        temp = Path(temp_dir)
        sequence = 0

        def run_batch(batch):
            nonlocal sequence, broken_exit
            sequence += 1
            xml = temp / f"batch_{sequence}.xml"
            log = temp / f"batch_{sequence}.log"
            rc = pytest_run(root, xml, log, 0, timeout, progress_file,
                            f"{label} rerun", tuple(batch))
            text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
            try:
                found = list(ET.parse(xml).getroot().iter("testcase"))
            except (OSError, ET.ParseError):
                found = []
            if (rc not in (0, 1) or not found) and len(batch) > 1:
                for node in batch:
                    run_batch([node])
                return
            broken_exit |= rc not in (0, 1)
            cases.extend(found)
            logs.append(text)

        for batch in batches(nodes):
            run_batch(batch)

    suite = ET.Element("testsuite", {"tests": str(len(cases))})
    suite.extend(cases)
    ET.ElementTree(suite).write(rerun_xml, encoding="utf-8", xml_declaration=True)
    Path(rerun_log).write_text("\n".join(logs), encoding="utf-8")
    ran = len(cases)
    if broken_exit or ran < expected:
        return f"RERUN BROKEN: ran {ran} of {expected}"
    return None


def prepare_base_worktree(lane, sha, path, reusable):
    if path.exists():
        head = git(path, "rev-parse", "HEAD").stdout.strip()
        if head != sha:
            raise RuntimeError(f"base worktree exists at {path} with HEAD {head}, expected {sha}")
        if reusable:
            return
        removed = git(lane, "worktree", "remove", "--force", str(path), timeout=1200)
        if removed.returncode:
            raise RuntimeError(removed.stdout.strip() or f"cannot refresh {path}")
    added = git(lane, "worktree", "add", "--detach", str(path), sha, timeout=1200)
    if added.returncode:
        raise RuntimeError(added.stdout.strip() or "cannot create base worktree")
    head = git(path, "rev-parse", "HEAD").stdout.strip()
    if head != sha:
        raise RuntimeError(f"base worktree HEAD {head} does not equal {sha}")


def write_summary(out, sha, base_xml, lane_xml, base_rerun, lane_rerun, rerun_status=None):
    base_counts, _ = junit_result(base_xml)
    lane_counts, _ = junit_result(lane_xml)
    diff = failure_diff(base_xml, lane_xml, base_rerun, lane_rerun)
    rerun_status = rerun_status or {}
    lines = ["# Full-suite comparison", "", f"- base: {sha}",
             "- base counts: " + " ".join(f"{key}={value}" for key, value in base_counts.items()),
             "- lane counts: " + " ".join(f"{key}={value}" for key, value in lane_counts.items()),
             f"- NEW failures in lane: {len(diff['new'])}",
             f"- Fixed failures: {len(diff['fixed'])}",
             f"- Flaky (passed on serial rerun): {len(diff['flaky'])}"]
    for side in ("base", "lane"):
        if rerun_status.get(side):
            lines.append(f"- {side} {rerun_status[side]}")
    lines.extend(["", "## NEW failures in lane"])
    lines.extend(f"- {item}" for item in diff["new"][:6])
    if not diff["new"]:
        lines.append("- none")
    elif len(diff["new"]) > 6:
        lines.append(f"- +{len(diff['new']) - 6} more")
    lines.extend(["", "## Fixed failures"])
    lines.extend(f"- {item}" for item in diff["fixed"][:6])
    if not diff["fixed"]:
        lines.append("- none")
    elif len(diff["fixed"]) > 6:
        lines.append(f"- +{len(diff['fixed']) - 6} more")
    lines.extend(["", "## Flaky (passed on serial rerun)"])
    lines.extend(f"- {item}" for item in diff["flaky"][:6])
    if not diff["flaky"]:
        lines.append("- none")
    elif len(diff["flaky"]) > 6:
        lines.append(f"- +{len(diff['flaky']) - 6} more")
    if len(lines) > 40:
        lines = lines[:39] + ["- … truncated; see JUnit files"]
    (out / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--lane", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=5400)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    lane = Path(args.lane).resolve()
    if not lane.is_dir():
        parser.error(f"--lane must be an existing directory: {args.lane}")
    if args.workers < 1 or args.timeout < 1:
        parser.error("--workers and --timeout must be positive")
    active = pytest_xdist_processes()
    if active and not args.force:
        parser.error("other pytest -n processes are running:\n" + "\n".join(active))
    sha_result = git(lane, "rev-parse", "--verify", f"{args.base_sha}^{{commit}}")
    if sha_result.returncode:
        parser.error(sha_result.stdout.strip() or f"unknown base SHA: {args.base_sha}")
    sha = sha_result.stdout.strip()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    base_xml = out / f"base_{sha}.xml"
    lane_xml = out / "lane.xml"
    base_rerun = out / f"base_{sha}_rerun.xml"
    lane_rerun = out / "lane_rerun.xml"
    progress = out / "progress.txt"
    base_tree = Path(r"D:\TrueNest") / f"_fullref_{sha}"
    reusable = finished_junit(base_xml)
    prepare_base_worktree(lane, sha, base_tree, reusable)
    if git(base_tree, "rev-parse", "HEAD").stdout.strip() != sha:
        raise RuntimeError("base worktree HEAD verification failed")
    if not reusable:
        incomplete = _checked_pytest_run(
            base_tree, base_xml, out / "base.log", args.workers,
            args.timeout, progress, "base", out,
        )
        if incomplete is not None:
            return incomplete
        base_rerun_status = rerun_failures(base_tree, base_xml, base_rerun, out / "base_rerun.log", args.timeout, progress, "base")
    else:
        base_rerun_status = None
    incomplete = _checked_pytest_run(
        lane, lane_xml, out / "lane.log", args.workers,
        args.timeout, progress, "lane", out,
    )
    if incomplete is not None:
        return incomplete
    lane_rerun_status = rerun_failures(lane, lane_xml, lane_rerun, out / "lane_rerun.log", args.timeout, progress, "lane")
    write_summary(out, sha, base_xml, lane_xml,
                  base_rerun if base_rerun.exists() else None,
                  lane_rerun if lane_rerun.exists() else None,
                  {"base": base_rerun_status, "lane": lane_rerun_status})
    return 0


if __name__ == "__main__":
    sys.exit(main())
