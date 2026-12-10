"""Watch the named Cloudflare tunnel of one environment (TUNNELWATCH 10/12/2026).

    python -m tgkit.tunnel_watch --env staging     # run by truenest-tunnel-watch@staging.timer every 2 minutes

Why: on 09/12 the staging cloudflared process stayed "active" for hours with zero connections (HTTP 530
from outside). systemd saw a live process, so no OnFailure alert; the local health check only calls
127.0.0.1; truenest-public-check@ was never enabled by any script. This check looks at the tunnel itself:
1. http://127.0.0.1:<metrics>/ready must report readyConnections >= 1;
2. WEBAPP_URL + /api/health must answer 200 from the public internet (short timeout).
Either one failing = a bad run. Two bad runs in a row (the single-failure case stays silent):
- restart the tunnel unit (sudo -n systemctl restart <unit>; the unit has TimeoutStopSec=10),
  again every RESTART_EVERY further bad runs while it stays down;
- exactly ONE ops message per incident (marker file in OPS_ALERT_DIR via admin_notify.incident);
- first good run afterwards: exactly one "reconnected" message (admin_notify.resolve), same
  incident/resolve pair the other ops checks use.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

from tgkit import admin_notify

HEALTH_PATH = "/api/health"
FAILS_TO_ACT = 2
RESTART_EVERY = 5          # after the first restart, retry every 5th further bad run (10 minutes)
READY_TIMEOUT = 3.0
PUBLIC_TIMEOUT = 8.0

# env -> (metrics port, tunnel unit). Ports match --metrics in the unit files (quick tunnel 20250).
TUNNELS = {
    "staging": (20251, "truenest-tunnel-named-staging.service"),
    "prod": (20252, "truenest-tunnel-named-prod.service"),
}

# TEXT PENDING KHANH APPROVAL (TUNNELWATCH 10/12): placeholder wording, not the final text.
DOWN_TEXT = ("🚨 [CÂU TẠM, chờ Khanh duyệt] Đường hầm {env} mất kết nối {fails} lần kiểm liền: {reason}.\n"
             "Địa chỉ: {base}\n"
             "Môi giới bấm Menu sẽ thấy lỗi 530, link /s/ gửi khách không mở được.\n"
             "{action}")
ACTION_RESTARTED = "Đã tự khởi động lại đường hầm ({unit})."
ACTION_RESTART_FAILED = "Tự khởi động lại đường hầm ({unit}) không được: {error}. Cần vào VPS xem."
UP_TEXT = "✅ [CÂU TẠM, chờ Khanh duyệt] Đường hầm {env} đã nối lại: {base}"


def _state(env, name):
    return admin_notify._alert_dir() / f"tunnel-{name}-{env}"


def _read(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _write(path, text):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError:
        pass


def probe_ready(port, timeout=READY_TIMEOUT):
    """'' when cloudflared reports >= 1 connection, else a short Vietnamese reason."""
    url = f"http://127.0.0.1:{port}/ready"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read(4096)
    except urllib.error.HTTPError as exc:
        body = exc.read(4096) if hasattr(exc, "read") else b""   # /ready answers 503 when it has no connection
    except (urllib.error.URLError, OSError):
        return "cloudflared không trả lời cổng /ready"
    try:
        count = int(json.loads(body.decode("utf-8", "replace")).get("readyConnections") or 0)
    except (ValueError, TypeError, AttributeError):
        return "cổng /ready trả dữ liệu lạ"
    return "" if count >= 1 else "cloudflared có 0 kết nối tới Cloudflare"


def probe_public(url, timeout=PUBLIC_TIMEOUT):
    """'' when the public URL answers 200, else a short Vietnamese reason."""
    try:
        code = admin_notify._http_status(url, timeout)
    except TimeoutError:
        return f"mở từ ngoài hết giờ chờ {timeout:g} giây"
    except OSError:
        return "mở từ ngoài không kết nối được"
    return "" if code == 200 else f"mở từ ngoài trả mã HTTP {code}"


def restart_unit(unit):
    """'' when the restart command succeeded, else the error text."""
    try:
        proc = subprocess.run(["sudo", "-n", "/usr/bin/systemctl", "restart", unit],
                              capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc) or exc.__class__.__name__
    return "" if proc.returncode == 0 else (proc.stderr or proc.stdout or f"mã {proc.returncode}").strip()[:200]


def check(env, base_url, port, unit, *, ready=probe_ready, public=probe_public, restart=restart_unit):
    """One run; returns 'ok', 'fail' (bad, below the threshold) or 'down' (acted)."""
    base = (base_url or "").strip().strip('"').rstrip("/")
    reasons = []
    why = ready(port)
    if why:
        reasons.append(why)
    if base.startswith("https://"):
        why = public(base + HEALTH_PATH)
        if why:
            reasons.append(why)
    key = f"tunnel-down:{env}"
    counter = _state(env, "fails")
    if not reasons:
        try:
            counter.unlink()
        except FileNotFoundError:
            pass
        admin_notify.resolve(key, UP_TEXT.format(env=env, base=base or unit))
        return "ok"
    try:
        fails = int(_read(counter) or 0) + 1
    except ValueError:
        fails = 1
    _write(counter, str(fails))
    if fails < FAILS_TO_ACT:
        return "fail"
    first = fails == FAILS_TO_ACT
    if first or (fails - FAILS_TO_ACT) % RESTART_EVERY == 0:
        error = restart(unit)
        action = (ACTION_RESTART_FAILED.format(unit=unit, error=error) if error
                  else ACTION_RESTARTED.format(unit=unit))
    else:
        action = ""
    # incident() sends only when the marker is new: the same incident never produces a second message.
    admin_notify.incident(key, DOWN_TEXT.format(env=env, fails=fails, reason="; ".join(reasons),
                                                base=base or unit, action=action).rstrip())
    return "down"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--env", default=os.environ.get("TRUENEST_ENV") or "staging")
    p.add_argument("--port", type=int, default=0, help="cloudflared --metrics port (default per env)")
    p.add_argument("--unit", default="", help="tunnel systemd unit (default per env)")
    args = p.parse_args(argv)
    default_port, default_unit = TUNNELS.get(args.env, (0, ""))
    port, unit = args.port or default_port, args.unit or default_unit
    if not port or not unit:
        print(f"skip: no tunnel configured for env {args.env}")
        return 0
    print(check(args.env, os.environ.get("WEBAPP_URL", ""), port, unit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
