"""Chay noi tiep cac buoc may cua vong chot COMPARE; mot buoc do khong dung cac buoc sau. Moi buoc ghi tep rieng trong compare-gate-out\\.
Khong sua cay CB1, khong commit, khong dung DB that. Usage: python run_compare_gate.py [--tree D:\\TrueNest\\TrueNestCB1]
"""
import argparse, json, os, pathlib, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "compare-gate-out"
MAIN_TREE = pathlib.Path(r"D:\TrueNest\TrueNestAssistant")


def sh(cmd, cwd, outfile, env_extra=None, timeout=5400):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("ANTHROPIC_API_KEY", None)
    env.update(env_extra or {})
    t0 = time.time()
    with open(outfile, "w", encoding="utf-8", errors="replace") as fh:
        try:
            p = subprocess.run(cmd, cwd=str(cwd), env=env, stdout=fh, stderr=subprocess.STDOUT, timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = "TIMEOUT"
    return rc, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    ap.add_argument("--only", default="abcde")
    ap.add_argument("--out", default="compare-gate-out")
    a = ap.parse_args()
    tree = pathlib.Path(a.tree)
    global OUT
    OUT = HERE / a.out
    OUT.mkdir(exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="cmpgate_"))
    steps = {}
    cur_on = lambda k: k in a.only

    def rec(name, rc, secs):
        steps[name] = {"rc": rc, "seconds": round(secs, 1)}
        (OUT / "steps.json").write_text(json.dumps(steps, indent=1), encoding="utf-8")
        print(name, rc, round(secs), flush=True)

    head = subprocess.run(["git", "-c", "safe.directory=*", "rev-parse", "HEAD"], cwd=tree, capture_output=True, text=True).stdout.strip()
    status = subprocess.run(["git", "-c", "safe.directory=*", "status", "--short"], cwd=tree, capture_output=True, text=True, encoding="utf-8").stdout
    (OUT / "tree.txt").write_text("HEAD " + head + "\n" + status, encoding="utf-8")
    pyexe = sys.executable
    db = lambda tag: {"BOT_DB_PATH": str(tmp / (tag + ".db"))}

    # (a) reqedit gate
    if cur_on("a"):
        rc, s = sh([pyexe, "-m", "pytest", "tests/acceptance/reqedit/test_reqedit_gate.py", "-q", "-p", "no:cacheprovider", "--tb=short", "-rfE"],
                   tree, OUT / "a_reqedit_gate.txt", db("a"))
        rec("a_reqedit_gate", rc, s)

    # (b) full suite (gate_prep needs a committed lane base; the tree is uncommitted, so plain pytest xdist 12 workers)
    if cur_on("b"):
        rc, s = sh([pyexe, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-n", "12", "--tb=short", "-rfE"],
                   tree, OUT / "b_full_suite.txt", db("b"))
        rec("b_full_suite", rc, s)

    # (c) sim: the tree has no .coord corpus, so run in a temp copy that carries it; results go to the copy's own _e2e_run
    if cur_on("c"):
        simtree = tmp / "sim"

        def ig(d, names):
            rel = os.path.relpath(d, tree).replace("\\", "/")
            out = {n for n in names if n in (".git", "__pycache__", ".wrangler", "_norm", "_e2e_run", ".pytest_cache")}
            if rel == ".":
                out |= {n for n in names if n in ("docs", "stitch_ui", "ui", "UI", "logs")}
            return out
        shutil.copytree(tree, simtree, ignore=ig)
        corpus = MAIN_TREE / ".coord" / "fwdfix" / "sim" / "corpus.json"
        (simtree / ".coord" / "fwdfix" / "sim").mkdir(parents=True)
        shutil.copy(corpus, simtree / ".coord" / "fwdfix" / "sim" / "corpus.json")
        runroot = simtree / "_e2e_run"
        rc, s = sh([pyexe, "-m", "scripts.e2e.runner", "--all"], simtree, OUT / "c_sim.txt", {"E2E_RUN_DIR": str(runroot)})
        rec("c_sim", rc, s)
        rep = runroot / "latest-report.json"
        if rep.exists():
            shutil.copy(rep, OUT / "c_sim_report.json")
        shutil.rmtree(simtree, ignore_errors=True)

    # (d) mutations
    if cur_on("d"):
        rc, s = sh([pyexe, str(HERE / "run_mutations_compare.py"), "--tree", str(tree), "--jobs", "4", "--out", str(OUT / "d_mutations_results.txt")],
                   HERE, OUT / "d_mutations_stdout.txt")
        rec("d_mutations", rc, s)

    # (e) screenshots
    if cur_on("e"):
        rc, s = sh([pyexe, str(HERE / "shots_compare.py"), "--tree", str(tree), "--out", str(HERE / "compare-shots")], HERE, OUT / "e_shots.txt")
        rec("e_shots", rc, s)
    shutil.rmtree(tmp, ignore_errors=True)
    (OUT / "DONE").write_text("done", encoding="utf-8")


if __name__ == "__main__":
    main()
