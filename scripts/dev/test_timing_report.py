"""Phan tich ket qua test_timing.py (CHI DOC): nhom thoi gian, top test cham, tang nhanh.

  python scripts/dev/test_timing_report.py --dirs backups/test-timing-2026-11-15/win backups/test-timing-2026-11-15/win2 \
      --repo . --out .coord/test-timing-2026-11-15
"""
import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

PAT = {
    "browser": re.compile(r"playwright|chromium|sync_playwright"),
    "subproc": re.compile(r"Popen|os\.system|uvicorn|sys\.executable|webapp[/\\]server\.py"),
    "parser": re.compile(r"_parse_listing_uncached|parse_listing|listing_parser|intake\.parser|intake import parser|parse_post|read_post"),
    "corpus": re.compile(r"floor_posts|corpus|parsegold|gold_posts|posts\.json|rid50|real_posts|\.coord|C:/tmp|D:/RentInDanang|golden|audit"),
    "realdb": re.compile(r"real_init_db|TESTFAST_OFF|db\.migrate|run_migrations|migrate\("),
    "sleep": re.compile(r"time\.sleep|asyncio\.sleep|wait_for_timeout|wait_for_selector|wait_for_function"),
}
IMPORT_RE = re.compile(r"^\s*(?:from\s+([\w\.]+)\s+import|import\s+([\w\.]+))", re.M)


def src_of(repo, rel):
    p = Path(repo) / rel
    try:
        txt = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    extra = []
    for m in IMPORT_RE.finditer(txt):
        mod = (m.group(1) or m.group(2)).split(".")[-1]
        for cand in (p.parent / f"{mod}.py", Path(repo) / "tests" / f"{mod}.py"):
            if cand.exists() and cand != p:
                try:
                    extra.append(cand.read_text(encoding="utf-8", errors="replace"))
                except Exception:
                    pass
    return txt + "\n" + "\n".join(extra)


def classify(repo, rel):
    s = src_of(repo, rel)
    return {k: bool(r.search(s)) for k, r in PAT.items()}


def group_of(flags):
    for g in ("browser", "subproc"):
        if flags[g]:
            return g
    if flags["parser"] and flags["corpus"]:
        return "parser+corpus"
    return "plain"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for d in a.dirs:
        f = Path(d) / "files.csv"
        if f.exists():
            with open(f, newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    files[r["file"]] = r
    dur = defaultdict(lambda: defaultdict(float))  # file -> phase -> s
    tests = []  # (sec, phase, test, file)
    for d in a.dirs:
        f = Path(d) / "durations.csv"
        if not f.exists():
            continue
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["file"] not in files:
                    continue
                s = float(r["seconds"])
                dur[r["file"]][r["phase"]] += s
                tests.append((s, r["phase"], r["test"], r["file"]))
    flags = {f: classify(a.repo, f) for f in files}
    # --- bang tung tep
    with open(out / "per_file.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "group", "wall_s", "pytest_s", "startup_s", "setup_s", "call_s", "teardown_s",
                    "n_pass", "n_fail", "flags"])
        for f, r in sorted(files.items(), key=lambda kv: -float(kv[1]["wall_s"])):
            d = dur[f]
            w.writerow([f, group_of(flags[f]), r["wall_s"], r["pytest_s"], r["startup_s"],
                        f"{d['setup']:.2f}", f"{d['call']:.2f}", f"{d['teardown']:.2f}",
                        r["n_pass"], r["n_fail"], "|".join(k for k, v in flags[f].items() if v)])
    # --- tong theo nhom
    agg = defaultdict(lambda: defaultdict(float))
    cnt = defaultdict(int)
    for f, r in files.items():
        g = group_of(flags[f])
        cnt[g] += 1
        agg[g]["wall"] += float(r["wall_s"])
        agg[g]["startup"] += float(r["startup_s"] or 0)
        for ph in ("setup", "call", "teardown"):
            agg[g][ph] += dur[f][ph]
    tot = sum(float(r["wall_s"]) for r in files.values())
    lines = [f"tep do: {len(files)}  tong wall: {tot/3600:.2f} gio  tong test-row: {len(tests)}"]
    lines.append("nhom | so tep | wall h | % | startup h | setup h | call h | teardown h")
    for g, d in sorted(agg.items(), key=lambda kv: -kv[1]["wall"]):
        lines.append(f"{g} | {cnt[g]} | {d['wall']/3600:.2f} | {100*d['wall']/tot:.1f} | {d['startup']/3600:.2f} | "
                     f"{d['setup']/3600:.2f} | {d['call']/3600:.2f} | {d['teardown']/3600:.2f}")
    tp = sum(d["setup"] for d in agg.values()); tc = sum(d["call"] for d in agg.values())
    tt = sum(d["teardown"] for d in agg.values()); ts = sum(d["startup"] for d in agg.values())
    lines.append(f"TONG: startup {ts/3600:.2f}h ({100*ts/tot:.1f}%), setup {tp/3600:.2f}h ({100*tp/tot:.1f}%), "
                 f"call {tc/3600:.2f}h ({100*tc/tot:.1f}%), teardown {tt/3600:.2f}h ({100*tt/tot:.1f}%)")
    other = tot - ts - tp - tc - tt
    lines.append(f"khac (wall - startup - setup/call/teardown; thu thap + ngoai test): {other/3600:.2f}h ({100*other/tot:.1f}%)")
    # --- fixture setup lon nhat (module/session fixtures nam trong setup cua test dau tien)
    top = sorted(tests, reverse=True)[:60]
    with open(out / "top_tests.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["seconds", "phase", "test"])
        for s, ph, t, f in top:
            w.writerow([f"{s:.2f}", ph, t])
    # --- test chung 1 ten (cung kieu) theo tham so: top 'kieu' test
    big = sum(s for s, *_ in tests)
    top30 = sum(s for s, *_ in sorted(tests, reverse=True)[:30])
    lines.append(f"30 test-row cham nhat: {top30/3600:.2f}h = {100*top30/tot:.1f}% wall")
    # --- phan bo test theo nguong
    for th in (1, 5, 10, 30, 60):
        sel = [s for s, *_ in tests if s >= th]
        lines.append(f"test-row >= {th}s: {len(sel)} cai, tong {sum(sel)/3600:.2f}h ({100*sum(sel)/tot:.1f}%)")
    (out / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
