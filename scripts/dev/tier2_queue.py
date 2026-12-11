"""Xep hang tang 2: moi luc chi mot lan `pytest -n 4` chay tren may Windows (Khanh duyet 11/12).

Do 11/12 07:47 Calgary: 3 lan tang 2 (-n 4) + 3 lan test ngan chay cung luc, CPU 100%,
mot lan tang 2 chay mot minh ~7 phut keo len > 27 phut.

Cach dung (cwd = worktree cua ban; goi bang duong dan tuyet doi nen khong can keo main):
    python D:/TrueNest/TrueNestAssistant/scripts/dev/tier2_queue.py
    python D:/TrueNest/TrueNestAssistant/scripts/dev/tier2_queue.py -- -x -q      # them doi so cho pytest

Lenh pytest mac dinh: tests --ignore=tests/acceptance -n 4 --timeout=120 -p no:cacheprovider
Luat lay luot:
  * moi lan goi tao mot ve trong D:/TrueNest/.tier2-queue/ (ten = thoi diem ns + pid);
  * chay khi ve cua minh la ve cu nhat con song VA khong co pytest -n nao khac dang chay
    (bat ca lan chay khong qua hang doi);
  * ve cua tien trinh da chet bi xoa; cho qua 90 phut thi thoat ma 3.
Thoat bang ma thoat cua pytest. Khong dung tien trinh nao.
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

QUEUE = Path(os.environ.get("TIER2_QUEUE_DIR", "D:/TrueNest/.tier2-queue"))
DEFAULT = ["tests", "--ignore=tests/acceptance", "-n", "4", "--timeout=120", "-p", "no:cacheprovider"]
# Chi de tu thu script: TIER2_ARGS thay lenh mac dinh, TIER2_IGNORE_OTHERS=1 bo qua pytest ngoai hang.
if os.environ.get("TIER2_ARGS"):
    DEFAULT = os.environ["TIER2_ARGS"].split()
POLL_S = 10
MAX_WAIT_S = int(os.environ.get("TIER2_MAX_WAIT_MIN", "300") or 300) * 60  # 11/12: 90 phut lam ve het han khi hang co 5 luot ~55 phut


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
    k32.CloseHandle(h)
    return bool(ok) and code.value == 259  # STILL_ACTIVE


def other_parallel_pytest(own_pid: int) -> list[str]:
    """pid cac pytest -n dang chay khong phai cua minh (ke ca lan chay khong qua hang doi)."""
    if os.name != "nt":
        return []
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "Where-Object { $_.CommandLine -match 'pytest' -and $_.CommandLine -match ' -n ?\\d' } | "
          "ForEach-Object { \"$($_.ProcessId) $($_.ParentProcessId)\" }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return []
    found = []
    for row in out.strip().splitlines():
        parts = row.split()
        if len(parts) == 2 and parts[0].isdigit() and own_pid not in (int(parts[0]), int(parts[1])):
            found.append(parts[0])
    return found


def live_tickets() -> list[Path]:
    tickets = []
    for t in sorted(QUEUE.glob("*.json")):
        try:
            pid = int(json.loads(t.read_text(encoding="utf-8"))["pid"])
        except Exception:
            pid = -1
        if pid_alive(pid):
            tickets.append(t)
        else:
            t.unlink(missing_ok=True)
    return tickets


def _wait_turn(me: Path, t0: float) -> bool:
    """Cho toi luot cua ve `me`. True = toi luot, False = qua MAX_WAIT_S."""
    last_note = 0.0
    while True:
        tickets = live_tickets()
        pos = tickets.index(me) if me in tickets else 0
        check = pos == 0 and not os.environ.get("TIER2_IGNORE_OTHERS")
        others = other_parallel_pytest(os.getpid()) if check else []
        if pos == 0 and not others:
            return True
        if time.time() - t0 > MAX_WAIT_S:
            return False
        if time.time() - last_note > 60:
            note = f"; pytest -n ngoai hang: {','.join(others)}" if others else ""
            print(f"[tier2] {time.strftime('%H:%M')} dang cho: {pos} ve truoc{note}", flush=True)
            last_note = time.time()
        time.sleep(POLL_S)


class slot:
    """Giu mot luot trong hang tang 2 (dung cho pregate.py va cac script khac):
        with tier2_queue.slot("pregate"):
            ... chay test ...
    Qua MAX_WAIT_S van chay tiep (khong chan cong), chi in canh bao."""

    def __init__(self, label: str = ""):
        self.label = label
        self.me = None

    def __enter__(self):
        QUEUE.mkdir(parents=True, exist_ok=True)
        self.me = QUEUE / f"{time.time_ns()}-{os.getpid()}.json"
        self.me.write_text(json.dumps({"pid": os.getpid(), "cwd": os.getcwd(), "label": self.label,
                                       "since": time.strftime("%H:%M:%S")}), encoding="utf-8")
        t0 = time.time()
        if not _wait_turn(self.me, t0):
            print(f"[tier2] {self.label}: cho qua {MAX_WAIT_S // 60} phut, chay luon", flush=True)
        elif time.time() - t0 > 5:
            print(f"[tier2] {self.label}: toi luot sau {int(time.time() - t0)} s", flush=True)
        return self

    def __exit__(self, *exc):
        if self.me is not None:
            self.me.unlink(missing_ok=True)
        return False


def main(argv: list[str]) -> int:
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    QUEUE.mkdir(parents=True, exist_ok=True)
    me = QUEUE / f"{time.time_ns()}-{os.getpid()}.json"
    me.write_text(json.dumps({"pid": os.getpid(), "cwd": os.getcwd(),
                              "since": time.strftime("%H:%M:%S")}), encoding="utf-8")
    t0, last_note = time.time(), 0.0
    try:
        while True:
            tickets = live_tickets()
            pos = tickets.index(me) if me in tickets else 0
            check = pos == 0 and not os.environ.get("TIER2_IGNORE_OTHERS")
            others = other_parallel_pytest(os.getpid()) if check else []
            if pos == 0 and not others:
                break
            if time.time() - t0 > MAX_WAIT_S:
                print(f"[tier2] cho qua {MAX_WAIT_S // 60} phut, thoat", flush=True)
                return 3
            if time.time() - last_note > 60:
                ahead = []
                for t in tickets[:pos]:
                    try:
                        ahead.append(json.loads(t.read_text(encoding="utf-8")).get("cwd", "?"))
                    except Exception:
                        ahead.append("?")
                note = f"; pytest -n ngoai hang: {','.join(others)}" if others else ""
                print(f"[tier2] {time.strftime('%H:%M')} dang cho: {pos} ve truoc {ahead}{note}", flush=True)
                last_note = time.time()
            time.sleep(POLL_S)
        print(f"[tier2] {time.strftime('%H:%M')} toi luot sau {int(time.time() - t0)} s, chay pytest", flush=True)
        t1 = time.time()
        rc = subprocess.call([sys.executable, "-m", "pytest", *DEFAULT, *extra])
        print(f"[tier2] xong ma {rc} sau {int(time.time() - t1)} s", flush=True)
        return rc
    finally:
        me.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
