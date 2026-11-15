"""Tom tat ban dem tu junitxml + dau ra pytest. Dung boi nightly_full.ps1.
  python nightly_summary.py --out a.out [--out b.out] --junit a.xml [--junit b.xml] [--top 30]
In ra: dong ket qua, ten test do/loi, 30 test cham nhat, va dong 'CHAY HONG' neu so lieu khong khop.
Ma thoat: 0 = so lieu khop, 4 = CHAY HONG."""
import argparse
import re
import sys
import xml.etree.ElementTree as ET


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", action="append", default=[])
    ap.add_argument("--junit", action="append", default=[])
    ap.add_argument("--top", type=int, default=30)
    a = ap.parse_args()
    text = ""
    for p in a.out:
        try:
            text += open(p, encoding="utf-8", errors="replace").read() + "\n"
        except OSError:
            pass
    cases, bad = [], []
    for p in a.junit:
        try:
            root = ET.parse(p).getroot()
        except (OSError, ET.ParseError) as e:
            bad.append("khong doc duoc junitxml %s (%s)" % (p, e))
            continue
        for tc in root.iter("testcase"):
            name = "%s::%s" % (tc.get("classname", ""), tc.get("name", ""))
            t = float(tc.get("time") or 0)
            kind = None
            if tc.find("failure") is not None:
                kind = "FAILED"
            elif tc.find("error") is not None:
                kind = "ERROR"
            elif tc.find("skipped") is not None:
                kind = "SKIPPED"
            cases.append((name, t, kind))
    failed = sorted({n for n, _, k in cases if k in ("FAILED", "ERROR")})
    n_skip = sum(1 for _, _, k in cases if k == "SKIPPED")
    res_lines = re.findall(r"^=*\s*(\d+ [a-z]+[^=\n]*? in [\d.]+s[^=\n]*?)\s*=*$", text, re.M)
    tot = {"failed": 0, "error": 0, "passed": 0}
    for ln in res_lines:
        for n, w in re.findall(r"(\d+) (failed|errors?|passed)", ln):
            tot["error" if w.startswith("error") else w] += int(n)
    problems = list(bad)
    if "INTERNALERROR" in text:
        problems.append("pytest co INTERNALERROR")
    nd = re.findall(r"node down:[^\n]*|worker '?gw\d+'? crashed[^\n]*", text)
    if nd:
        problems.append("%d worker chet (%s)" % (len(nd), nd[0][:80]))
    if not res_lines:
        problems.append("khong co dong tong ket cua pytest")
    if a.junit and not cases:
        problems.append("junitxml khong co testcase nao")
    red = tot["failed"] + tot["error"]
    if res_lines and len(failed) != red:
        problems.append("dong ket qua noi %d do/loi nhung junitxml doc duoc %d ten" % (red, len(failed)))
    if res_lines and cases and len(cases) - n_skip != red + tot["passed"]:
        problems.append("so test junitxml (%d, skip %d) lech dong ket qua (passed %d + do/loi %d)"
                        % (len(cases), n_skip, tot["passed"], red))
    print("Ket qua pytest: " + (" | ".join(res_lines) if res_lines else "(khong doc duoc)"))
    print("junitxml: %d testcase, %d skip" % (len(cases), n_skip))
    if problems:
        print("** CHAY HONG ** (ket qua khong dang tin, dung doc nhu 'sach'): " + "; ".join(problems))
    print("")
    print("Test do / loi (%d):" % len(failed))
    for n in failed:
        print("  FAILED " + n)
    if not failed:
        print("  (khong co)")
    print("")
    print("%d test cham nhat:" % a.top)
    slow = sorted(cases, key=lambda c: -c[1])[: a.top]
    for n, t, _ in slow:
        print("  %7.2fs %s" % (t, n))
    if not slow:
        print("  (khong co du lieu junitxml)")
    return 4 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
