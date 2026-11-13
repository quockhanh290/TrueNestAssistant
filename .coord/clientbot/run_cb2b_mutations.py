"""Chay tung dot bien CB2b trong tien trinh pytest rieng (plugin scripts/dev/gate_mut_plugin.py).
Usage: python run_cb2b_mutations.py [--tree D:\\TrueNest\\TrueNestCB1] [--snapshot] [--jobs 4] [--only M1,M2] [--out file]
--snapshot: chep cay ra thu muc tam (khong .git) va chay tren ban chep, de cay dang sua khong lam lech ket qua.
Ket qua tung dong: BAT (dung test dich do) | SONG (test dich xanh het) | LOI DUNG (patch khong ap duoc / pytest khong chay)
| THIEU TEST (ten test khong co) | NEN DO (test dich do ca khi khong dot bien).
"""
import argparse, concurrent.futures as cf, importlib.util, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
MUT_FILE = os.path.join(HERE, "cb2b_mutations.py")


def load_mutations():
    spec = importlib.util.spec_from_file_location("cb2b_mutations_meta", MUT_FILE)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.MUTATIONS


def run_pytest(tree, nodeids, mutation, extra_env=None, timeout=1500):
    tmp = tempfile.mkdtemp(prefix="cb2bmut_")
    env = dict(os.environ)
    env.update({"BOT_DB_PATH": os.path.join(tmp, "t.db"), "PYTHONIOENCODING": "utf-8",
                "PYTHONPATH": os.path.join(tree, "scripts", "dev") + os.pathsep + env.get("PYTHONPATH", "")})
    for k in ("GATE_MUTATION", "GATE_MUTATION_FILE"):
        env.pop(k, None)
    cmd = [sys.executable, "-m", "pytest", *nodeids, "-q", "--no-header", "-rf", "-p", "no:cacheprovider"]
    if mutation:
        env["GATE_MUTATION"] = mutation; env["GATE_MUTATION_FILE"] = MUT_FILE
        cmd += ["-p", "gate_mut_plugin"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=tree, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        out, rc = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out, rc = "TIMEOUT " + str(e.stdout or "")[-500:], 124
    shutil.rmtree(tmp, ignore_errors=True)
    return rc, out, time.time() - t0


def collect(tree):
    rc, out, _ = run_pytest(tree, ["tests/acceptance/cb2b", "--collect-only"], None)
    return [l.strip() for l in out.splitlines() if "::" in l and not l.startswith(("ERROR", "FAILED"))]


def resolve(spec, ids):
    base = spec.split("[")[0]
    frags = re.findall(r"\[([^\]]*)\]", spec)
    got = []
    for i in ids:
        name = i.split("::", 1)[1]
        if name.split("[")[0] != base:
            continue
        if frags and not any(f in name for f in frags):
            continue
        got.append(i)
    return got


def summarize(out):
    line = ""
    for l in out.splitlines():
        if re.search(r"\d+ (passed|failed|error)", l) and " in " in l:
            line = l.strip("= ").strip()
    red = sorted(set(re.findall(r"^FAILED (.+?)(?: - .*)?$", out, re.M)))
    return line, red


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=os.path.join(HERE, "mut_cb2b_results.txt"))
    a = ap.parse_args()
    tree = a.tree
    if a.snapshot:
        dst = tempfile.mkdtemp(prefix="cb2b_snap_")
        tree = os.path.join(dst, "tree")
        shutil.copytree(a.tree, tree, ignore=shutil.ignore_patterns(".git", "__pycache__", "TrueNestAssistant", "*.db", ".wrangler"))
    muts = load_mutations()
    names = [n for n in muts if not a.only or n in a.only.split(",")]
    ids = collect(tree)
    plan = {}
    for n in names:
        specs = muts[n][1]
        found = [resolve(s, ids) for s in specs]
        plan[n] = (specs, found)
    alltargets = sorted({i for n in names for f in plan[n][1] for i in f})
    f = open(a.out, "w", encoding="utf-8", buffering=1)
    f.write(f"# tree={tree} snapshot={a.snapshot} mutations={len(names)}\n")
    rc, out, dt = run_pytest(tree, alltargets, None)
    line, base_red = summarize(out)
    f.write(f"BASELINE rc={rc} | {line} | {dt:.0f}s | red: {base_red}\n")

    def one(n):
        specs, found = plan[n]
        missing = [s for s, g in zip(specs, found) if not g]
        nodes = sorted({i for g in found for i in g})
        if not nodes:
            return n, "THIEU TEST", f"missing: {missing}"
        rc, out, dt = run_pytest(tree, nodes, n)
        line, red = summarize(out)
        if "BUILD_ERROR" in out or "unknown mutation" in out:
            msg = re.search(r"RuntimeError: (BUILD_ERROR[^\n]*|unknown mutation[^\n]*)", out).group(1)
            return n, "LOI DUNG", msg
        if not line:
            return n, "LOI DUNG", f"rc={rc} no summary: {out[-300:]!r}"
        hit = [r for r in red if r in nodes]
        pre = [r for r in hit if r in base_red]
        note = f"{line} | {dt:.0f}s | targets_red={len(hit)}/{len(nodes)}" + (f" | missing_specs={missing}" if missing else "")
        if hit and len(pre) == len(hit):
            return n, "NEN DO", note
        if hit:
            return n, "BAT", note + " | red: " + ",".join(h.split("::", 1)[1] for h in hit[:3]) + (" +%d" % (len(hit) - 3) if len(hit) > 3 else "")
        return n, "SONG", note + (f" | other_red={len(red)}" if red else "")

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for n, status, note in ex.map(one, names):
            f.write(f"{n:5} {status:10} {note}\n")
    f.write("DONE\n"); f.close()


if __name__ == "__main__":
    main()
