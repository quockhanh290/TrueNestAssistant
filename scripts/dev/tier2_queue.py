"""Xep hang tang 2: moi luc chi mot lan `pytest -n 4` chay tren may Windows (Khanh duyet 11/12).

Do 11/12 07:47 Calgary: 3 lan tang 2 (-n 4) + 3 lan test ngan chay cung luc, CPU 100%,
mot lan tang 2 chay mot minh ~7 phut keo len > 27 phut.

Cach dung (cwd = worktree cua ban; goi bang duong dan tuyet doi nen khong can keo main):
    python D:/TrueNest/TrueNestAssistant/scripts/dev/tier2_queue.py
    python D:/TrueNest/TrueNestAssistant/scripts/dev/tier2_queue.py -- -x -q      # chi co co: them vao lenh mac dinh
    python D:/TrueNest/TrueNestAssistant/scripts/dev/tier2_queue.py -- tests/acceptance/kho_rule -n 2 -q
        # co doi so vi tri (duong dan/test id): nguoi goi tu chon dich, bo `tests --ignore=tests/acceptance`

Lenh pytest mac dinh: tests --ignore=tests/acceptance -n 4 --timeout=120 -p no:cacheprovider
Ghep lenh (ham build_cmd): co nao nguoi goi tu dat (-n, --timeout...) thi khong them co mac dinh cung loai;
luon co --timeout (mac dinh 120). Lenh that duoc in `[tier2] lenh: ...` va ghi vao ve (khoa `cmd`).
Gia tri cua co (vd `-k foo`, `-n 2`) khong tinh la dich.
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
# Co pytest di kem mot gia tri o token ke tiep (token do khong phai dich).
VALUE_FLAGS = {"-n", "-k", "-m", "-p", "-o", "-c", "-W", "-r", "--timeout", "--dist", "--ignore", "--ignore-glob",
               "--deselect", "--maxfail", "--durations", "--rootdir", "--basetemp", "--junitxml", "--tb",
               "--timeout-method", "--confcutdir", "--import-mode", "--log-level", "--color", "--capture",
               "--override-ini", "--numprocesses", "--max-worker-restart", "--lf-name", "--cov", "--reruns"}
DEFAULT_TIMEOUT = "--timeout=120"


def _groups(tokens: list[str]) -> list[list[str]]:
    """Gom token thanh nhom: co + gia tri di kem la mot nhom, doi so vi tri la mot nhom."""
    out, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t.startswith("-") and t in VALUE_FLAGS and i + 1 < len(tokens):
            out.append([t, tokens[i + 1]])
            i += 2
        else:
            out.append([t])
            i += 1
    return out


def _is_target(g: list[str]) -> bool:
    """Nhom la dich: doi so vi tri, hoac --ignore (chon dich mac dinh)."""
    t = g[0]
    return not t.startswith("-") or t.split("=")[0] in ("--ignore", "--ignore-glob")


def _flag_key(g: list[str]):
    t = g[0]
    if t.startswith("--"):
        return t.split("=")[0] if t.split("=")[0] != "-p" else t
    if t == "-p":
        return ("-p", g[1]) if len(g) > 1 else "-p"
    if t.startswith("-n") and t[2:].isdigit():
        return "-n"
    return t


def build_cmd(default: list[str], extra: list[str]) -> list[str]:
    """Ghep doi so pytest (ham thuan, khong chay gi). Xem docstring dau tep."""
    egroups = _groups(extra)
    caller_picks_target = any(not g[0].startswith("-") for g in egroups)
    ekeys = {_flag_key(g) for g in egroups if g[0].startswith("-")}
    kept = []
    for g in _groups(default):
        if _is_target(g):
            if caller_picks_target:
                continue
        elif _flag_key(g) in ekeys:
            continue
        kept.append(g)
    cmd = [t for g in kept for t in g] + list(extra)
    if not any(t == "--timeout" or t.startswith("--timeout=") for t in cmd):
        cmd.append(DEFAULT_TIMEOUT)
    return cmd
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
        cmd = build_cmd(DEFAULT, extra)
        line = "pytest " + " ".join(cmd)
        try:
            data = json.loads(me.read_text(encoding="utf-8"))
            data["cmd"] = line
            me.write_text(json.dumps(data), encoding="utf-8")
        except Exception:
            pass
        print(f"[tier2] {time.strftime('%H:%M')} toi luot sau {int(time.time() - t0)} s, chay pytest", flush=True)
        print(f"[tier2] lenh: {line}", flush=True)
        t1 = time.time()
        rc = subprocess.call([sys.executable, "-m", "pytest", *cmd])
        print(f"[tier2] xong ma {rc} sau {int(time.time() - t1)} s", flush=True)
        return rc
    finally:
        me.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
