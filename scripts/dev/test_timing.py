"""Do thoi gian bo test TrueNest, tung tep mot (CHI DO, khong sua test/code).

Chay pytest (khong bao gio import code app ngoai pytest) cho tung tep voi
`--durations=0 --durations-min=0 -q -p no:cacheprovider`, roi gom:
  <out>/durations.csv  : file,test,phase,seconds        (moi dong = mot setup/call/teardown)
  <out>/files.csv      : file,wall_s,pytest_s,startup_s,n_pass,n_fail,n_skip,n_other,rc,summary
Co the chay lai: tep da co trong files.csv se bi bo qua (--redo de do lai).

Vi du:
  python scripts/dev/test_timing.py --list backups/vps-test-results-2026-11-15/res_pkg.txt \
      --out backups/test-timing-2026-11-15 --workers 2
"""
import argparse
import csv
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DUR_RE = re.compile(r"^\s*([0-9]+\.[0-9]+)s\s+(setup|call|teardown)\s+(\S.*?)\s*$")
SUMMARY_RE = re.compile(r"^=*\s*(.*?)\s+in\s+([0-9.]+)s(?:\s+\(.*\))?\s*=*$")
COUNT_RE = re.compile(r"(\d+)\s+(passed|failed|skipped|xfailed|xpassed|error|errors|deselected|warnings?)")

LOCK = threading.Lock()


def read_list(path):
    files = []
    prev = {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\S+\s+(\S+\.py)\s+(\d+)s\b", line)
        if m:
            files.append(m.group(1))
            prev[m.group(1)] = int(m.group(2))
    return files, prev


def kill_tree(proc):
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True)
        else:
            proc.kill()
    except Exception:
        pass


def run_one(repo, rel, tmp_root, timeout, extra):
    tmpdir = Path(tmp_root) / (re.sub(r"[^A-Za-z0-9]+", "_", rel)[-80:])
    tmpdir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(TMPDIR=str(tmpdir), TEMP=str(tmpdir), TMP=str(tmpdir),
               PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", rel, "--durations=0", "--durations-min=0",
           "-q", "-p", "no:cacheprovider"] + extra
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace")
    timed_out = False
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        kill_tree(proc)
        try:
            out, _ = proc.communicate(timeout=30)
        except Exception:
            out = ""
    wall = time.time() - t0
    rc = proc.returncode
    rows = []
    summary = ""
    pytest_s = None
    for line in (out or "").splitlines():
        m = DUR_RE.match(line)
        if m:
            rows.append((float(m.group(1)), m.group(2), m.group(3)))
            continue
        s = SUMMARY_RE.match(line)
        if s and COUNT_RE.search(s.group(1)):
            summary = s.group(1)
            pytest_s = float(s.group(2))
    counts = {k: 0 for k in ("passed", "failed", "skipped", "other")}
    for n, kind in COUNT_RE.findall(summary):
        k = kind if kind in counts else "other"
        counts[k] += int(n)
    if timed_out:
        summary = "TIMEOUT " + summary
    try:
        for p in tmpdir.glob("*"):
            pass
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)
    except Exception:
        pass
    startup = (wall - pytest_s) if pytest_s is not None else None
    return rel, wall, pytest_s, startup, counts, rc, summary, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True, help="tep ket qua cu (res_pkg.txt) hoac tep moi dong mot duong dan")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--keep-order", action="store_true", help="giu thu tu trong tep --list (mac dinh: tep lau nhat truoc)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--tmp", default="")
    args, extra = ap.parse_known_args()
    repo = args.repo
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp_root = args.tmp or str(out / "_tmp")

    files, prev = read_list(args.list)
    if not files:
        files = [l.strip() for l in Path(args.list).read_text().splitlines() if l.strip().endswith(".py")]
        prev = {}
    files = [f for f in files if (Path(repo) / f).exists()]
    if not args.keep_order:
        files.sort(key=lambda f: -prev.get(f, 0))  # tep lau nhat chay truoc -> can bang tai
    fcsv, dcsv = out / "files.csv", out / "durations.csv"
    done = set()
    if fcsv.exists() and not args.redo:
        with open(fcsv, newline="", encoding="utf-8") as fh:
            done = {r["file"] for r in csv.DictReader(fh)}
    todo = [f for f in files if f not in done]
    if args.limit:
        todo = todo[:args.limit]
    new_f = not fcsv.exists() or args.redo
    new_d = not dcsv.exists() or args.redo
    ff = open(fcsv, "w" if args.redo else "a", newline="", encoding="utf-8")
    dd = open(dcsv, "w" if args.redo else "a", newline="", encoding="utf-8")
    fw, dw = csv.writer(ff), csv.writer(dd)
    if new_f:
        fw.writerow(["file", "wall_s", "pytest_s", "startup_s", "n_pass", "n_fail", "n_skip", "n_other", "rc", "summary"])
    if new_d:
        dw.writerow(["file", "test", "phase", "seconds"])
    print(f"{len(todo)} tep can do ({len(done)} da xong), workers={args.workers}", flush=True)
    t_start = time.time()
    count = [0]

    def job(rel):
        res = run_one(repo, rel, tmp_root, args.timeout, extra)
        rel, wall, pytest_s, startup, c, rc, summary, rows = res
        with LOCK:
            fw.writerow([rel, f"{wall:.2f}", "" if pytest_s is None else f"{pytest_s:.2f}",
                         "" if startup is None else f"{startup:.2f}", c["passed"], c["failed"],
                         c["skipped"], c["other"], rc, summary[:120]])
            for sec, ph, test in rows:
                dw.writerow([rel, test, ph, f"{sec:.3f}"])
            ff.flush()
            dd.flush()
            count[0] += 1
            print(f"[{count[0]}/{len(todo)} +{time.time()-t_start:.0f}s] {rel} {wall:.0f}s rc={rc} {summary[:60]}", flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(job, todo))
    ff.close()
    dd.close()
    print(f"XONG sau {time.time()-t_start:.0f}s", flush=True)


if __name__ == "__main__":
    main()
