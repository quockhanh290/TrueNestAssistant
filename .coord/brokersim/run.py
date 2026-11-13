"""Chạy toàn bộ bài giả lập môi giới bằng một lệnh.

    python run.py <đường dẫn cây code> [--out DIR] [--prod D:\\TrueNest\\TrueNestAssistant] [--skip-report]

Ghi DB tạm dưới C:\\tmp\\brokersim, kết quả vào <out>/brokersim.json và brokersim.md.
Cây phải có scripts/e2e (hạ tầng bot giả) và tests/acceptance/multi/mt_harness.py (Chromium).
Các phần chạy song song trong các tiến trình riêng.
"""
import argparse
import os
import subprocess
import sys
import time

import common
import report

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("tree")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--prod", default=r"D:\TrueNest\TrueNestAssistant")
    ap.add_argument("--reuse", action="store_true", help="chỉ dựng báo cáo từ kết quả có sẵn trong C:\\tmp\\brokersim")
    a = ap.parse_args()
    tree = os.path.abspath(a.tree)
    for need in ("scripts/e2e/runner.py", "tests/acceptance/multi/mt_harness.py", "bot.py"):
        if not os.path.exists(os.path.join(tree, need)):
            sys.exit(f"cây {tree} thiếu {need}: không dựng được hạ tầng giả lập")
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(common.RUN, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    if not a.reuse:
        t0 = time.time()
        jobs = [("A", [sys.executable, os.path.join(HERE, "part_a.py"), tree, os.path.join(common.RUN, "A.json")]),
                ("D", [sys.executable, os.path.join(HERE, "part_d.py"), tree, os.path.join(common.RUN, "D.json")])]
        for t in ("free", "premium", "trial"):
            jobs.append((f"B_{t}", [sys.executable, os.path.join(HERE, "part_b.py"), tree, os.path.join(common.RUN, f"B_{t}.json"), t]))
        procs = []
        for name, cmd in jobs:
            log = open(os.path.join(common.RUN, name + ".log"), "w", encoding="utf-8")
            procs.append((name, subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=HERE)))
        for name, p in procs:
            p.wait()
            print(name, "xong, mã thoát", p.returncode, flush=True)
        print("chạy", round(time.time() - t0), "giây")
    report.build(common.RUN, tree, a.prod, a.out)
    print("đã ghi", os.path.join(a.out, "brokersim.json"), "và", os.path.join(a.out, "brokersim.md"))


if __name__ == "__main__":
    main()
