"""Outside-in liveness check of the public mini app URL (PILOTPREP 27/11/2026).

    python -m tgkit.public_health --env staging

The local check (admin_notify check --registry) only calls 127.0.0.1, so a dead quick tunnel goes
unnoticed: the Menu button, every mini app button and every /s/ link sent to renters point at
WEBAPP_URL, which stops answering when cloudflared dies or restarts with a new random address.
This check GETs WEBAPP_URL + /api/health from outside:
- two failed checks in a row -> one ops incident naming the fix command; one pass resolves it;
- WEBAPP_URL itself changed since the last run -> one notice that links sent before now are dead.
State lives in OPS_ALERT_DIR (same directory as admin_notify markers).
"""
from __future__ import annotations

import argparse
import os
import sys

from tgkit import admin_notify

HEALTH_PATH = "/api/health"
FAILS_TO_ALERT = 2
FIX_HINT = ("Chạy trên Windows: ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s' "
            "< deploy/vps/staging_tunnel_fix.sh")


def _is_quick_tunnel(base):
    """True for a random *.trycloudflare.com address (changes on restart); False for a fixed domain."""
    host = base.split("://", 1)[-1].split("/", 1)[0].lower()
    return host.endswith(".trycloudflare.com")


def _state(env, name):
    return admin_notify._alert_dir() / f"public-{name}-{env}"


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


def _probe(url, timeout):
    """'' when healthy, else a short Vietnamese reason."""
    try:
        code = admin_notify._http_status(url, timeout)
    except TimeoutError:
        return f"hết giờ chờ {timeout:g} giây"
    except OSError:
        return "không kết nối được"
    return "" if code == 200 else f"mã HTTP {code}"


def check(env, base_url, timeout=10.0, hint=FIX_HINT):
    """Run one check; return 'ok', 'fail' or 'skip'."""
    base = (base_url or "").strip().strip('"').rstrip("/")
    if not base.startswith("https://"):
        return "skip"                      # no public URL configured (local dev, or before a domain)
    url_file = _state(env, "url")
    last = _read(url_file)
    if last and last != base:
        admin_notify.send_sync(
            f"ℹ️ Địa chỉ mini app ({env}) đã đổi:\n{last}\n→ {base}\n"
            "Mọi link /s/ đã gửi khách trước lúc này trỏ vào địa chỉ cũ và không mở được nữa: gửi lại cho khách.")
    if last != base:
        _write(url_file, base)
    key = f"public-down:{env}"
    counter = _state(env, "fails")
    reason = _probe(base + HEALTH_PATH, timeout)
    if not reason:
        try:
            counter.unlink()
        except FileNotFoundError:
            pass
        admin_notify.resolve(key, f"✅ Mini app ({env}) mở lại được từ ngoài: {base}")
        return "ok"
    try:
        fails = int(_read(counter) or 0) + 1
    except ValueError:
        fails = 1
    _write(counter, str(fails))
    if fails >= FAILS_TO_ALERT:
        if _is_quick_tunnel(base):
            cause = "Thường do đường hầm tạm chết hoặc đổi địa chỉ.\n"
            effect = "Lệnh tự tạo lại đường hầm, ghi địa chỉ mới vào WEBAPP_URL và khởi động lại web + 2 bot."
        else:
            cause = "Thường do đường hầm có tên (cloudflared) hoặc web staging đang dừng.\n"
            effect = ("Lệnh khởi động lại đường hầm có tên + web; địa chỉ giữ nguyên nên link /s/ đã gửi vẫn dùng được "
                      "khi mở lại. Vẫn hỏng thì xem trang Cloudflare Zero Trust > Tunnels.")
        admin_notify.incident(
            key,
            f"🚨 Mini app ({env}) không mở được từ ngoài {fails} lần kiểm liền: {reason}.\n"
            f"Địa chỉ: {base}\n"
            "Môi giới bấm Menu sẽ thấy trang trắng, link /s/ gửi khách không mở được. "
            f"{cause}"
            f"{hint}\n"
            f"{effect}")
    return "fail"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--env", default=os.environ.get("TRUENEST_ENV") or "staging")
    p.add_argument("--timeout", type=float, default=10.0)
    args = p.parse_args(argv)
    result = check(args.env, os.environ.get("WEBAPP_URL", ""), timeout=args.timeout)
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
