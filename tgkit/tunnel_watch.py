"""Watch the named Cloudflare tunnel of one environment (TUNNELWATCH 10/12/2026).

    python -m tgkit.tunnel_watch --env staging     # run by truenest-tunnel-watch@staging.timer every 2 minutes

Why: on 09/12 the staging cloudflared process stayed "active" for hours with zero connections (HTTP 530
from outside). systemd saw a live process, so no OnFailure alert; the local health check only calls
127.0.0.1; truenest-public-check@ was never enabled by any script. This check looks at the tunnel itself:
Since round 3 every env runs TWO replicas of the tunnel (same token, different cgroups, metrics ports
20251/20253 staging, 20252/20254 prod), so Cloudflare keeps serving while one replica is dead. Each run:
1. every replica: http://127.0.0.1:<metrics>/ready must report readyConnections >= 1;
2. WEBAPP_URL + /api/health must answer 200 from the public internet (short timeout).
A replica that is bad 2 runs in a row is restarted ALONE (again every RESTART_EVERY further bad runs).
- "down" incident (approved text, ONE message per incident) only when the PUBLIC URL fails 2 runs in a row
  (with no https URL: when every replica is bad); first good run afterwards -> one "reconnected" message;
- one replica bad 2 runs while the public URL is fine -> ONE light notice per replica incident
  (+ one recovery notice). Same incident/resolve pair the other ops checks use.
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

# env -> [(label, metrics port, systemd unit)]. Ports match --metrics in the unit files (quick tunnel 20250).
TUNNELS = {
    "staging": [("a", 20251, "truenest-tunnel-named-staging.service"),
                ("b", 20253, "truenest-tunnel-named-staging-b.service")],
    "prod": [("a", 20252, "truenest-tunnel-named-prod.service"),
             ("b", 20254, "truenest-tunnel-named-prod-b.service")],
}

# Texts approved verbatim by Khanh (TUNNELWATCH round 2, 10/12/2026).
DOWN_TEXT = ("🚨 Đường hầm {env} mất kết nối {fails} lần kiểm liền: {reason}.\n"
             "Địa chỉ: {base}\n"
             "Môi giới bấm Menu sẽ thấy lỗi 530, link /s/ gửi khách không mở được.\n"
             "{action}")
ACTION_RESTARTED = "Đã tự khởi động lại đường hầm ({unit})."
ACTION_RESTART_FAILED = "Tự khởi động lại đường hầm ({unit}) không được: {error}. Cần vào VPS xem."
# Light-notice texts approved verbatim by Khanh (TUNNELWATCH round 4, 10/12/2026).
REPLICA_DOWN_TEXT = ("⚠️ Đường hầm {env} bản {label} hỏng ({reason}) {fails} lần kiểm liền; "
                     "mini app vẫn mở được qua bản còn lại.\n{action}")
REPLICA_UP_TEXT = "✅ Đường hầm {env} bản {label} đã nối lại, đủ hai bản."
# TEMPORARY (TUNNELWATCH round 5): [CÂU TẠM, chờ Khanh duyệt] one notice when the outside probe is refused (HTTP 4xx).
BLOCKED_TEXT = ("⚠️ [CÂU TẠM, chờ Khanh duyệt] Bộ canh đường hầm {env} bị chặn khi kiểm từ ngoài ({reason}); "
                "tạm thời không biết mini app có mở được từ ngoài hay không. Không restart đường hầm vì lỗi này.")
UP_TEXT = "✅ Đường hầm {env} đã nối lại: {base}"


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


AGENT = "TrueNest-tunnel-watch/1"
BLOCKED = "chặn:"        # reason prefix: the probe itself was refused (HTTP 4xx), which says nothing about the tunnel


def probe_public(url, timeout=PUBLIC_TIMEOUT):
    """'' when the public URL answers 200; BLOCKED+text for HTTP 4xx (probe refused, NOT a tunnel fault);
    else a short Vietnamese reason (5xx incl. Cloudflare 530, timeout, no connection)."""
    try:
        code = admin_notify._http_status(url, timeout, agent=AGENT)
    except TimeoutError:
        return f"mở từ ngoài hết giờ chờ {timeout:g} giây"
    except OSError:
        return "mở từ ngoài không kết nối được"
    if code == 200:
        return ""
    if 400 <= code < 500:
        return f"{BLOCKED}mở từ ngoài trả mã HTTP {code}"
    return f"mở từ ngoài trả mã HTTP {code}"


def restart_unit(unit):
    """'' when the restart command succeeded, else the error text."""
    try:
        proc = subprocess.run(["sudo", "-n", "/usr/bin/systemctl", "restart", unit],
                              capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc) or exc.__class__.__name__
    return "" if proc.returncode == 0 else (proc.stderr or proc.stdout or f"mã {proc.returncode}").strip()[:200]


def _bump(path):
    try:
        n = int(_read(path) or 0) + 1
    except ValueError:
        n = 1
    _write(path, str(n))
    return n


def _clear(path):
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def _due(n):
    """True on the 2nd bad run and every RESTART_EVERY-th after it."""
    return n >= FAILS_TO_ACT and (n - FAILS_TO_ACT) % RESTART_EVERY == 0


def check(env, base_url, replicas, *, ready=probe_ready, public=probe_public, restart=restart_unit):
    """One run over all replicas [(label, port, unit)]; returns 'ok', 'fail', 'degraded' or 'down'."""
    base = (base_url or "").strip().strip('"').rstrip("/")
    reasons = {label: ready(port) for label, port, _unit in replicas}
    bad = [label for label in reasons if reasons[label]]
    pub = public(base + HEALTH_PATH) if base.startswith("https://") else ""
    blocked = pub.startswith(BLOCKED)
    blocked_reason = pub[len(BLOCKED):] if blocked else ""
    if blocked:
        pub = ""
    has_url = base.startswith("https://")
    restarted, errors, counts = [], [], {}
    for label, _port, unit in replicas:
        counter = _state(env, f"fails-{label}")
        if not reasons[label]:
            _clear(counter)
            continue
        counts[label] = _bump(counter)
        if _due(counts[label]):
            error = restart(unit)
            (errors.append((unit, error)) if error else restarted.append(unit))
    down_reasons = [pub] if pub else []
    if not has_url and replicas and len(bad) == len(replicas):
        down_reasons = [reasons[label] for label in bad]
    key = f"tunnel-down:{env}"
    pub_counter = _state(env, "pubfails")
    result = "ok"
    if down_reasons:
        n = _bump(pub_counter)
        if n >= FAILS_TO_ACT:
            if not bad and _due(n):                  # public fails although every replica looks ready: bounce one, alternating
                label, _port, unit = replicas[((n - FAILS_TO_ACT) // RESTART_EVERY) % len(replicas)]
                error = restart(unit)
                (errors.append((unit, error)) if error else restarted.append(unit))
            action = " ".join(
                ([ACTION_RESTARTED.format(unit=", ".join(restarted))] if restarted else [])
                + ([ACTION_RESTART_FAILED.format(unit=", ".join(u for u, _e in errors), error="; ".join(e for _u, e in errors))]
                   if errors else []))
            admin_notify.incident(key, DOWN_TEXT.format(env=env, fails=n, reason="; ".join(down_reasons),
                                                        base=base or env, action=action).rstrip())
            result = "down"
        else:
            result = "fail"
    elif not blocked:
        _clear(pub_counter)
        admin_notify.resolve(key, UP_TEXT.format(env=env, base=base or env))
    # Probe refused (4xx): unknown, not "down" -> never restart on it, keep any open incident as it is.
    # One TEMPORARY notice per blocked streak (no recovery text: the marker is just cleared when the probe works again).
    bkey = f"tunnel-probe-blocked-{env}"
    if blocked:
        admin_notify.incident(bkey, BLOCKED_TEXT.format(env=env, reason=blocked_reason))
    else:
        _clear(admin_notify._marker(bkey))
    for label, _port, unit in replicas:
        rkey = f"tunnel-replica-{env}-{label}"
        if reasons[label]:
            if result != "down" and counts.get(label, 0) >= FAILS_TO_ACT:
                action = ACTION_RESTARTED.format(unit=unit) if any(r == unit for r in restarted) else ""
                admin_notify.incident(rkey, REPLICA_DOWN_TEXT.format(
                    env=env, label=label, reason=reasons[label], fails=counts[label], action=action).rstrip())
                if result == "ok":
                    result = "degraded"
            elif result == "ok":
                result = "fail"
        else:
            admin_notify.resolve(rkey, REPLICA_UP_TEXT.format(env=env, label=label))
    return result


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--env", default=os.environ.get("TRUENEST_ENV") or "staging")
    args = p.parse_args(argv)
    replicas = TUNNELS.get(args.env)
    if not replicas:
        print(f"skip: no tunnel configured for env {args.env}")
        return 0
    print(check(args.env, os.environ.get("WEBAPP_URL", ""), replicas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
