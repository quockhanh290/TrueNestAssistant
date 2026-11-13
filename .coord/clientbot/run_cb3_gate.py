"""Chay noi tiep cac buoc may cua cong CB3; mot buoc do khong dung cac buoc sau.

Moi buoc ghi tep rieng. Test do duoc chay lai tung test, moi test trong mot
pytest process rieng, va duoc ghi red-alone/green-alone. Thu thap 0 test la
loi cong cu, khong phai green.

Usage: python run_cb3_gate.py [--tree D:\\TrueNest\\TrueNestCB1]
       [--only abcde] [--out cb3-gate-out]
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET


HERE = pathlib.Path(__file__).resolve().parent
MAIN_TREE = pathlib.Path(r"D:\TrueNest\TrueNestAssistant")


def run(cmd, cwd, outfile, env_extra=None, timeout=5400):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("ANTHROPIC_API_KEY", None)
    env.update(env_extra or {})
    started = time.time()
    try:
        with open(outfile, "w", encoding="utf-8", errors="replace") as stream:
            proc = subprocess.run(cmd, cwd=str(cwd), env=env, stdout=stream,
                                  stderr=subprocess.STDOUT, timeout=timeout)
        return proc.returncode, time.time() - started
    except subprocess.TimeoutExpired:
        return "TIMEOUT", time.time() - started
    except Exception as exc:
        pathlib.Path(outfile).write_text("TOOL FAILURE: %r\n" % exc, encoding="utf-8")
        return "TOOL_FAILURE", time.time() - started


def xml_counts(path):
    counts = {"tests": 0, "passed": 0, "failures": 0, "errors": 0, "skipped": 0}
    if not path.exists():
        return counts, "missing-junit"
    try:
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
        if root.tag != "testsuite":
            suites = [x for x in suites if not list(x.findall("testsuite"))]
        for suite in suites:
            for key in ("tests", "failures", "errors", "skipped"):
                counts[key] += int(suite.attrib.get(key, 0))
        counts["passed"] = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
        return counts, None
    except Exception as exc:
        return counts, "bad-junit:%s" % exc


def failed_nodes(output_file):
    nodes = []
    text = output_file.read_text(encoding="utf-8", errors="replace") if output_file.exists() else ""
    for line in text.splitlines():
        match = re.match(r"^(?:FAILED|ERROR)\s+(.+?)(?:\s+-\s+.*)?$", line)
        if match and "::" in match.group(1):
            node = match.group(1).strip()
            if node not in nodes:
                nodes.append(node)
    return nodes


def rerun_failures(step, tree, nodes, out, db_root):
    results = []
    for index, node in enumerate(nodes, 1):
        log = out / ("%s_rerun_%03d.txt" % (step, index))
        junit = out / ("%s_rerun_%03d.xml" % (step, index))
        cmd = [sys.executable, "-m", "pytest", node, "-q", "-p", "no:cacheprovider",
               "--tb=short", "-rfE", "--junitxml=" + str(junit)]
        rc, seconds = run(cmd, tree, log, {"BOT_DB_PATH": str(db_root / ("%s_rerun_%03d.db" % (step, index)))}, 1800)
        counts, xml_error = xml_counts(junit)
        if xml_error or counts["tests"] == 0:
            result = "tool-failure-zero-tests" if counts["tests"] == 0 else "tool-failure-" + xml_error
        else:
            result = "green-alone" if rc == 0 else "red-alone"
        results.append({"node": node, "result": result, "rc": rc,
                        "seconds": round(seconds, 1), "counts": counts})
    report = out / (step + "_reruns.txt")
    report.write_text("\n".join("%s | %s | rc=%s | tests=%s" %
                                (x["result"], x["node"], x["rc"], x["counts"]["tests"])
                                for x in results) + ("\n" if results else ""), encoding="utf-8")
    return results


def main():
    parser = argparse.ArgumentParser(description="Cong may CB3, tiep tuc sau moi buoc do.")
    parser.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    parser.add_argument("--only", default="abcde")
    parser.add_argument("--out", default="cb3-gate-out")
    args = parser.parse_args()
    tree = pathlib.Path(args.tree).resolve()
    out_arg = pathlib.Path(args.out)
    out = out_arg if out_arg.is_absolute() else HERE / out_arg
    out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="cb3gate_"))
    steps = {}

    def record(name, rc, seconds, counts=None, note=None, reruns=None):
        steps[name] = {"rc": rc, "seconds": round(seconds, 1),
                       "counts": counts or {"tests": 0, "passed": 0, "failures": 0, "errors": 0, "skipped": 0}}
        if note:
            steps[name]["note"] = note
        if reruns is not None:
            steps[name]["reruns"] = reruns
        (out / "steps.json").write_text(json.dumps(steps, indent=2, ensure_ascii=False), encoding="utf-8")
        print(name, rc, steps[name]["counts"], flush=True)

    def pytest_step(letter, name, targets, extra=()):
        log, junit = out / (name + ".txt"), out / (name + ".xml")
        cmd = [sys.executable, "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider",
               *extra, "--tb=short", "-rfE", "--junitxml=" + str(junit)]
        rc, seconds = run(cmd, tree, log, {"BOT_DB_PATH": str(tmp / (letter + ".db"))})
        counts, note = xml_counts(junit)
        nodes = failed_nodes(log) if rc != 0 else []
        reruns = rerun_failures(name, tree, nodes, out, tmp) if nodes else []
        if rc != 0 and not nodes:
            note = (note + "; " if note else "") + "pytest do nhung khong doc duoc nodeid de chay lai"
        record(name, rc, seconds, counts, note, reruns)

    try:
        head = subprocess.run(["git", "-c", "safe.directory=*", "rev-parse", "HEAD"], cwd=tree,
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        status = subprocess.run(["git", "-c", "safe.directory=*", "status", "--short"], cwd=tree,
                                capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        (out / "tree.txt").write_text("HEAD " + head + "\n" + status, encoding="utf-8")

        if "a" in args.only:
            pytest_step("a", "a_cb3_gate", ["tests/acceptance/cb3"])
        if "b" in args.only:
            pytest_step("b", "b_full_suite", ["tests"], ("-n", "12"))
        if "c" in args.only:
            simtree = tmp / "sim"

            def ignore(directory, names):
                rel = os.path.relpath(directory, tree).replace("\\", "/")
                ignored = {n for n in names if n in (".git", "__pycache__", ".wrangler", "_norm", "_e2e_run", ".pytest_cache")}
                if rel == ".":
                    ignored |= {n for n in names if n in ("docs", "stitch_ui", "ui", "UI", "logs")}
                return ignored

            started = time.time()
            try:
                shutil.copytree(tree, simtree, ignore=ignore)
                corpus = MAIN_TREE / ".coord" / "fwdfix" / "sim" / "corpus.json"
                (simtree / ".coord" / "fwdfix" / "sim").mkdir(parents=True, exist_ok=True)
                shutil.copy(corpus, simtree / ".coord" / "fwdfix" / "sim" / "corpus.json")
                runroot = simtree / "_e2e_run"
                rc, seconds = run([sys.executable, "-m", "scripts.e2e.runner", "--all"], simtree,
                                  out / "c_sim.txt", {"E2E_RUN_DIR": str(runroot)})
                report = runroot / "latest-report.json"
                if report.exists():
                    shutil.copy(report, out / "c_sim_report.json")
                record("c_sim", rc, seconds, {"tests": 1, "passed": int(rc == 0), "failures": int(rc != 0), "errors": 0, "skipped": 0})
            except Exception as exc:
                record("c_sim", "TOOL_FAILURE", time.time() - started, note=repr(exc))
            finally:
                shutil.rmtree(simtree, ignore_errors=True)
        if "d" in args.only:
            rc, seconds = run([sys.executable, str(HERE / "run_mutations_cb3.py"), "--tree", str(tree),
                               "--jobs", "4", "--out", str(out / "d_mutations_results.txt")],
                              HERE, out / "d_mutations_stdout.txt")
            record("d_mutations", rc, seconds, {"tests": 1, "passed": int(rc == 0), "failures": int(rc != 0), "errors": 0, "skipped": 0})
        if "e" in args.only:
            rc, seconds = run([sys.executable, str(HERE / "shots_cb3.py"), "--tree", str(tree),
                               "--out", str(HERE / "cb3-shots")], HERE, out / "e_shots.txt")
            record("e_shots", rc, seconds, {"tests": 1, "passed": int(rc == 0), "failures": int(rc != 0), "errors": 0, "skipped": 0})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    summary = []
    for name, item in steps.items():
        c = item["counts"]
        rerun_counts = {key: sum(1 for r in item.get("reruns", []) if r["result"] == key)
                        for key in ("red-alone", "green-alone", "tool-failure-zero-tests")}
        summary.append("%s tests=%d pass=%d fail=%d error=%d skip=%d red-alone=%d green-alone=%d rerun-tool-failure=%d rc=%s" %
                       (name, c["tests"], c["passed"], c["failures"], c["errors"], c["skipped"],
                        rerun_counts["red-alone"], rerun_counts["green-alone"],
                        rerun_counts["tool-failure-zero-tests"], item["rc"]))
    (out / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("SUMMARY", out / "summary.txt")
    return 0 if all(item["rc"] == 0 for item in steps.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
