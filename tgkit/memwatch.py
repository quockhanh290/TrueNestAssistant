"""Memory history + early warning for one environment slice (TUNNELWATCH round 2, 10/12/2026).

    python -m tgkit.memwatch --env staging run        # every 5 minutes (truenest-memwatch@<env>.timer)
    python -m tgkit.memwatch --env staging summary    # growth in MB/hour per unit from the CSV

Why: on 09/12 truenest-staging.slice sat at MemoryHigh (900M, services ~903M; memory.events "high" 61 million times)
and the tunnel was throttled until it stopped answering. Nobody had a memory history to tell leak from steady load.

run:
- appends one CSV row per scope (the slice and each *.service cgroup inside it) to
  /var/lib/truenest/<env>/logs/memwatch.csv: ts,scope,current_bytes,peak_bytes,high_events,psi_some_avg10
  (peak/high/psi empty when the kernel does not provide them); rows older than 14 days are dropped;
- alert: slice memory.current >= 80% of its memory.high on 2 runs in a row -> ONE ops message per incident;
  below 70% -> one recovery message.
summary: least-squares slope of memory.current per unit over the last --hours (default 48).
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from tgkit import admin_notify

CGROOT = Path(os.environ.get("MEMWATCH_CGROOT", "/sys/fs/cgroup"))
PARENT = "truenest.slice"
KEEP_DAYS = 14
HIGH_PCT, LOW_PCT, RUNS_TO_ALERT = 80, 70, 2
HEADER = "ts,scope,current_bytes,peak_bytes,high_events,psi_some_avg10"

# [CÂU TẠM, chờ Khanh duyệt] (TUNNELWATCH round 2): placeholder wording, final text pending Khanh.
HIGH_TEXT = ("⚠️ [CÂU TẠM, chờ Khanh duyệt] Bộ nhớ {env} đạt {pct}% ngưỡng ({cur} MB / {high} MB) {runs} lần kiểm liền.\n"
             "Dịch vụ dùng nhiều nhất: {top}.\n"
             "Chạm ngưỡng thì hệ thống làm chậm cả nhóm {env}, đường hầm có thể ngạt và mini app không mở được.")
OK_TEXT = "✅ [CÂU TẠM, chờ Khanh duyệt] Bộ nhớ {env} đã xuống {pct}% ngưỡng ({cur} MB / {high} MB)."


def slice_dir(env, root=None):
    return (root or CGROOT) / PARENT / f"truenest-{env}.slice"


def _num(path):
    try:
        text = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return int(text) if text.isdigit() else None        # "max" -> None


def _events_high(path):
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition(" ")
            if key == "high" and value.strip().isdigit():
                return int(value)
    except OSError:
        pass
    return None


def _psi(path):
    """avg10 of the 'some' line of memory.pressure, or None."""
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("some "):
                for part in line.split():
                    if part.startswith("avg10="):
                        return part[6:]
    except OSError:
        pass
    return None


def sample(directory):
    return {"current": _num(directory / "memory.current"), "peak": _num(directory / "memory.peak"),
            "high_events": _events_high(directory / "memory.events"), "psi": _psi(directory / "memory.pressure"),
            "high": _num(directory / "memory.high")}


def collect(env, root=None):
    """[(scope, sample)] for the slice and every service cgroup inside it; [] when the slice is absent."""
    base = slice_dir(env, root)
    if not base.is_dir():
        return []
    rows = [(f"truenest-{env}.slice", sample(base))]
    for child in sorted(base.iterdir()):
        if child.is_dir() and child.name.endswith(".service"):
            rows.append((child.name, sample(child)))
    return rows


def _csv_path(env, logs=None):
    return Path(logs) if logs else Path(f"/var/lib/truenest/{env}/logs/memwatch.csv")


def _cell(value):
    return "" if value is None else str(value)


def append_rows(path, rows, now):
    stamp = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fresh = not path.exists()
        with open(path, "a", encoding="utf-8") as stream:
            if fresh:
                stream.write(HEADER + "\n")
            for scope, s in rows:
                stream.write(",".join([stamp, scope, _cell(s["current"]), _cell(s["peak"]),
                                       _cell(s["high_events"]), _cell(s["psi"])]) + "\n")
    except OSError:
        return False
    return True


def _parse_ts(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def rotate(path, now, keep_days=KEEP_DAYS):
    """Drop rows older than keep_days. Rewrites only when the oldest row is out of range."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    if len(lines) < 2:
        return
    cutoff = now - keep_days * 86400
    try:
        if _parse_ts(lines[1].split(",", 1)[0]) >= cutoff:
            return
    except ValueError:
        return
    kept = [lines[0]]
    for line in lines[1:]:
        try:
            if _parse_ts(line.split(",", 1)[0]) >= cutoff:
                kept.append(line)
        except ValueError:
            continue
    try:
        path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    except OSError:
        pass


def _mb(value):
    return int((value or 0) // (1024 * 1024))


def _state(env, name):
    return admin_notify._alert_dir() / f"mem-{name}-{env}"


def _read(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def alert(env, rows, send=None):
    """Apply the 80%/70% rule on the slice row; returns 'high', 'ok' or 'skip'."""
    if not rows:
        return "skip"
    scope, top_sample = rows[0]
    cur, high = top_sample["current"], top_sample["high"]
    if cur is None or not high:
        return "skip"
    pct = int(cur * 100 // high)
    key = f"mem-high:{env}"
    counter = _state(env, "runs")
    units = sorted(((s["current"] or 0, n) for n, s in rows[1:]), reverse=True)
    top = ", ".join(f"{n.replace('truenest-', '').replace('.service', '')} {_mb(c)} MB" for c, n in units[:3]) or "không rõ"
    if pct >= HIGH_PCT:
        try:
            runs = int(_read(counter) or 0) + 1
        except ValueError:
            runs = 1
        try:
            counter.parent.mkdir(parents=True, exist_ok=True)
            counter.write_text(str(runs), encoding="utf-8")
        except OSError:
            pass
        if runs >= RUNS_TO_ALERT:
            admin_notify.incident(key, HIGH_TEXT.format(env=env, pct=pct, cur=_mb(cur), high=_mb(high),
                                                        runs=runs, top=top))
        return "high"
    try:
        counter.unlink()
    except FileNotFoundError:
        pass
    if pct < LOW_PCT:
        admin_notify.resolve(key, OK_TEXT.format(env=env, pct=pct, cur=_mb(cur), high=_mb(high)))
    return "ok"


def run(env, root=None, csv=None, now=None):
    now = time.time() if now is None else now
    rows = collect(env, root)
    if not rows:
        return "skip"
    path = _csv_path(env, csv)
    append_rows(path, rows, now)
    rotate(path, now)
    return alert(env, rows)


def summary(env, hours=48.0, csv=None, now=None):
    """{scope: MB/hour slope of memory.current over the last `hours`}; scopes with < 3 points are omitted."""
    now = time.time() if now is None else now
    path = _csv_path(env, csv)
    series = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[1:]
    except OSError:
        return {}
    for line in lines:
        parts = line.split(",")
        if len(parts) < 3 or not parts[2].isdigit():
            continue
        try:
            t = _parse_ts(parts[0])
        except ValueError:
            continue
        if now - t <= hours * 3600:
            series.setdefault(parts[1], []).append((t / 3600.0, int(parts[2]) / (1024 * 1024)))
    result = {}
    for scope, points in series.items():
        if len(points) < 3:
            continue
        n = len(points)
        mx = sum(p[0] for p in points) / n
        my = sum(p[1] for p in points) / n
        den = sum((p[0] - mx) ** 2 for p in points)
        if den == 0:
            continue
        result[scope] = (sum((p[0] - mx) * (p[1] - my) for p in points) / den, points[-1][1], n)
    return result


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--env", default=os.environ.get("TRUENEST_ENV") or "staging")
    p.add_argument("--hours", type=float, default=48.0)
    p.add_argument("command", nargs="?", default="run", choices=("run", "summary"))
    args = p.parse_args(argv)
    if args.command == "run":
        print(run(args.env))
        return 0
    result = summary(args.env, args.hours)
    if not result:
        print("chưa đủ dữ liệu (cần ≥ 3 mẫu mỗi mục)")
        return 0
    print(f"{'mục':45} {'MB/giờ':>9} {'MB nay':>8} {'mẫu':>5}   (cửa sổ {args.hours:g} giờ; > 0 liên tục = nghi rò rỉ)")
    for scope, (slope, last, n) in sorted(result.items(), key=lambda kv: -kv[1][0]):
        print(f"{scope:45} {slope:9.2f} {last:8.0f} {n:5d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
