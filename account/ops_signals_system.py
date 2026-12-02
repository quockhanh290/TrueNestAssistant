"""OPSACT turn 4: security and reliability signals (S12a, S12b, S13, S15-S18, S19b) and their buttons.

Logic only (rules, reads, texts); no Telegram, no HTTP, no DOM. Every system read goes through
`subprocess.run` with an argument list (no shell) or a file named by env, so tests can fake it.
A command button never copies text from `data` into its `run`: the target comes from a fixed table.
The bot never edits sshd settings, authorized keys or env files: no action here does.
"""
from __future__ import annotations

import datetime as dt
import glob
import os
import re
import subprocess
import time
from contextlib import closing
from pathlib import Path

from db import vntime
from db.core import connect
from db.logsetup import default_log_dir
from tgkit import admin_notify, bot_health

HOUR = 3600
DAY = 86400
WINDOW = 600
STUCK_AFTER = 600
SSH_TIMEOUT = 20
KNOWN_FP_ENV = "OPS_SSH_KNOWN_FP"

_JOURNAL = re.compile(r"^(\d+(?:\.\d+)?)\s+\S+\s+sshd[\w-]*(?:\[\d+\])?:\s+(.*)$")
_ACCEPTED = re.compile(r"^Accepted (password|publickey) for (\S+) from (\S+) port \d+"
                       r"(?:\s+ssh2)?(?::\s*\S+\s+(SHA256:\S+))?")
_FAILED = re.compile(r"^Failed password for ")
_STAMP = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)")
_ACCESS = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d{3} INFO webapp\.access \[\d+\] "
                     r"([A-Z]+) (/\S*) (\d{3}) (\d+)ms$")
_USER = re.compile(r"^[A-Za-z0-9._-]{1,32}$")
_DEV_WARNING = "WEBAPP_DEV=1 bi bo qua"
_RESTORE_UNIT = "unit:truenest-restore-test.service"

SERVICE_NAMES = {"broker": "Bot môi giới", "renter": "Bot khách", "web": "Web"}
ROW_NAMES = {"outbox": "tin môi giới", "send_queue": "gửi môi giới", "renter_queue": "tin khách"}
ROW_TARGET = {"outbox": "broker", "send_queue": "renter", "renter_queue": "renter"}  # renter/renter_schedule.py


# ------------------------------------------------------------------ shared helpers

def _env():
    return os.environ.get("TRUENEST_ENV", "").strip()


def _is_host_env():
    """Whole-machine signals run in one env only (OPS_HOST_ENV, default prod): one process per env, one VPS."""
    return _env() == ((os.environ.get("OPS_HOST_ENV") or "").strip() or "prod")


def _day(ts):
    return vntime.from_ts(ts).date().isoformat()


def _hhmm(ts):
    return vntime.fmt(ts, "%H:%M")


def _run(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=SSH_TIMEOUT, stdin=subprocess.DEVNULL)


def mask_ip(ip):
    """203.0.113.77 -> 203.0.113.x ; 2001:db8:85a3::8a2e -> 2001:db8::x (the full address is never kept)."""
    ip = str(ip or "")
    if ":" in ip:
        groups = [g for g in ip.split(":") if g][:2]
        return ":".join(groups) + "::x" if groups else "?"
    parts = ip.split(".")
    return ".".join(parts[:3]) + ".x" if len(parts) == 4 else "?"


def _log_lines(path, since, tail_bytes=None):
    """(time, line) of the lines of `path` stamped >= since (host clock, like tgkit.ops_report). Raises if unreadable."""
    out = []
    with open(path, "rb") as f:
        if tail_bytes:
            size = f.seek(0, os.SEEK_END)
            f.seek(max(0, size - tail_bytes))
        raw = f.read()
    for line in raw.decode("utf-8", errors="replace").splitlines():
        m = _STAMP.match(line)
        if not m:
            continue
        try:
            ts = time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))
        except (ValueError, OverflowError):
            continue
        if ts >= since:
            out.append((ts, line))
    return out


def _webapp_log():
    return Path(default_log_dir()) / "webapp.log"


def _table_exists(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def _columns(conn, name):
    return {row[1] for row in conn.execute(f"PRAGMA table_info({name})")}


# ------------------------------------------------------------------ SSH (S12a, S12b)

def _known_fingerprints():
    return {x for x in re.split(r"[,\s]+", os.environ.get(KNOWN_FP_ENV, "")) if x}


def _journal(now):
    """Parsed sshd journal lines of the last 24 hours: [(ts, message)]. Raises when journalctl fails."""
    argv = ["journalctl", "-u", "ssh", "--since", f"@{int(now - DAY)}", "-o", "short-unix", "--no-pager", "-q"]
    proc = _run(argv)
    if proc.returncode != 0:
        raise RuntimeError("journalctl failed")
    rows = []
    for line in (proc.stdout or "").splitlines():
        m = _JOURNAL.match(line.strip())
        if not m:
            continue
        ts = float(m.group(1))
        if now - DAY <= ts <= now + 60:
            rows.append((ts, m.group(2)))
    return rows


def _unknown_logins(now):
    known = _known_fingerprints()
    logins = []
    for ts, message in _journal(now):
        m = _ACCEPTED.match(message)
        if not m:
            continue
        how, user, ip, fp = m.groups()
        if how == "publickey" and fp in known:
            continue
        user = user if _USER.match(user) else "?"
        if how == "password":
            tag, fp8 = "pw", ""
        else:
            tag = fp[len("SHA256:"):][:12] if fp else "nofp"
            fp8 = fp[len("SHA256:"):][:8] if fp else ""
        logins.append({"at": ts, "user": user, "how": "pw" if how == "password" else "key",
                       "tag": tag, "fp8": fp8, "ip": mask_ip(ip)})
    return sorted(logins, key=lambda row: row["at"])


def ssh_login(now, path=None):
    if not _is_host_env():
        return []
    logins = _unknown_logins(now)
    recent = [{k: row[k] for k in ("at", "how", "fp8", "ip")} for row in logins[-5:]][::-1]
    groups = {}
    for row in logins:
        groups[(row["tag"], _day(row["at"]))] = row           # later rows replace earlier ones
    items = []
    for (tag, day), row in groups.items():
        items.append({"key": f"ssh_login:{tag}:{day}", "signal": "ssh_login", "target": tag,
                      "data": {"user": row["user"], "how": row["how"], "fp8": row["fp8"],
                               "at": row["at"], "recent": recent}})
    return items


def _password_auth_enabled(config_path):
    """The first PasswordAuthentication value wins (Include expanded in place); absent = OpenSSH default yes."""
    base = Path(config_path).parent
    state = {"value": None, "unreadable": None}

    def walk(file):
        if state["value"] is not None or state["unreadable"]:
            return
        try:
            with open(file, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:                                        # PermissionError etc.
            state["unreadable"] = str(file)                    # may hide the value: stop here
            return
        for line in lines:
            if state["value"] is not None or state["unreadable"]:
                return
            words = line.strip().split(None, 1)
            if not words or words[0].startswith("#"):
                continue
            key = words[0].lower()
            arg = words[1].strip() if len(words) > 1 else ""
            if key == "match":
                return                                         # conditional settings: not the global value
            if key == "include":
                for pattern in arg.split():
                    pattern = pattern if os.path.isabs(pattern) or re.match(r"^[A-Za-z]:[\\/]", pattern) \
                        else str(base / pattern)
                    for found in sorted(glob.glob(pattern)):
                        walk(found)
            elif key == "passwordauthentication":
                state["value"] = (arg.split() or [""])[0].lower()
    walk(config_path)
    if state["value"] is None and state["unreadable"]:
        return None, state["unreadable"]                       # unknown: unreadable file before any value
    return state["value"] != "no", None


def ssh_password(now, path=None):
    if not _is_host_env():
        return []
    config = os.environ.get("OPS_SSHD_CONFIG") or "/etc/ssh/sshd_config"
    enabled, unreadable = _password_auth_enabled(config)
    if enabled is False:
        return []
    probes = sum(1 for _, message in _journal(now) if _FAILED.match(message))
    year, week, _ = vntime.from_ts(now).isocalendar()
    key = f"ssh_password:{year}-W{week:02d}"
    data = {"probes": probes}
    if enabled is None:
        data["unknown_file"] = os.path.basename(unreadable)
    return [{"key": key, "signal": "ssh_password", "target": f"{year}-W{week:02d}", "data": data}]


# ------------------------------------------------------------------ WEBAPP_DEV and web log (S13, S16, S17)

def webapp_dev(now, path=None):
    on = os.environ.get("WEBAPP_DEV", "") == "1"
    if not on:
        try:
            on = any(_DEV_WARNING in line for _, line in _log_lines(_webapp_log(), now - DAY))
        except OSError:
            on = False
    if not on:
        return []
    env = _env()
    return [{"key": f"webapp_dev:{env}:{_day(now)}", "signal": "webapp_dev", "target": env, "data": {"env": env}}]


def _access_rows(now):
    rows = []
    for ts, line in _log_lines(_webapp_log(), now - WINDOW, tail_bytes=8 * 2 ** 20):
        m = _ACCESS.match(line)
        if m and ts <= now:
            rows.append((m.group(2), m.group(3), int(m.group(4)), int(m.group(5))))
    return rows


def web_slow(now, path=None):
    times = sorted(ms for _, _, _, ms in _access_rows(now))
    n = len(times)
    if n < 20:
        return []
    p95 = times[(95 * n + 99) // 100 - 1]
    if p95 <= 3000:
        return []
    env = _env()
    return [{"key": f"web_slow:{env}:{_day(now)}", "signal": "web_slow", "target": env,
             "data": {"p95": p95, "n": n}}]


def web_5xx(now, path=None):
    n = sum(1 for method, _, code, _ in _access_rows(now)
            if 500 <= code <= 599 and not (method == "HEAD" and code == 501))
    if n < 5:
        return []
    env = _env()
    return [{"key": f"web_5xx:{env}:{_day(now)}", "signal": "web_5xx", "target": env, "data": {"n": n}}]


# ------------------------------------------------------------------ stuck messages (S15)

def _stuck_rows(conn, now):
    cutoff = now - STUCK_AFTER
    rows = []
    if _table_exists(conn, "outbox_notifications"):
        for r in conn.execute("SELECT id, created_at FROM outbox_notifications "
                              "WHERE sent_at IS NULL AND created_at < ?", (cutoff,)):
            rows.append(("outbox", r["id"], float(r["created_at"])))
    if _table_exists(conn, "send_queue"):
        for r in conn.execute("SELECT id, next_try_at FROM send_queue "
                              "WHERE status='queued' AND next_try_at < ?", (cutoff,)):
            rows.append(("send_queue", r["id"], float(r["next_try_at"])))
    if _table_exists(conn, "renter_message_queue"):
        cols = _columns(conn, "renter_message_queue")
        retry = "COALESCE(next_try_at, 0)" if "next_try_at" in cols else "0"
        failed = " AND failed_at IS NULL" if "failed_at" in cols else ""
        for r in conn.execute(f"SELECT id, MAX(created_at, {retry}) AS since FROM renter_message_queue "
                              f"WHERE sent_at IS NULL{failed} AND MAX(created_at, {retry}) < ?", (cutoff,)):
            rows.append(("renter_queue", r["id"], float(r["since"])))
    return rows


def queue_stuck(now, path=None):
    with closing(connect(path)) as conn:
        rows = _stuck_rows(conn, now)
    if not rows:
        return []
    table, row_id, since = min(rows, key=lambda row: row[2])
    return [{"key": f"queue_stuck:{table}:{row_id}", "signal": "queue_stuck", "target": table,
             "data": {"n": len(rows), "min": int((now - since) // 60), "row": table}}]


# ------------------------------------------------------------------ restore test (S18)

def _timer_enabled():
    try:
        proc = _run(["systemctl", "is-enabled", "truenest-restore-test.timer"])
    except Exception:
        return False
    return proc.returncode == 0 and (proc.stdout or "").strip() == "enabled"


def _last_ok():
    try:
        first = (Path(default_log_dir()) / "restore_r2.last_ok").read_text(encoding="utf-8").splitlines()[0]
        return dt.date.fromisoformat(first.strip())
    except (OSError, IndexError, ValueError):
        return None


def restore_fail(now, path=None):
    if not _is_host_env():
        return []
    marker = admin_notify._marker(_RESTORE_UNIT)
    if marker.exists():
        at = marker.stat().st_mtime
        return [{"key": f"restore_fail:{int(at)}", "signal": "restore_fail", "target": "failed",
                 "data": {"kind": "fail", "at": at}}]
    if not _timer_enabled():
        return []
    last = _last_ok()
    today = vntime.from_ts(now).date()
    if last is not None and (today - last).days <= 35:
        return []
    return [{"key": f"restore_fail:overdue:{today.strftime('%Y-%m')}", "signal": "restore_fail",
             "target": "overdue", "data": {"kind": "overdue", "last_ok": last.isoformat() if last else None}}]


# ------------------------------------------------------------------ silent service (S19b)

def service_silent(now, path=None):
    items = []
    env = _env()
    for kind in bot_health.BOT_KINDS:
        status = bot_health.status(kind, now=now)
        if not status.get("known") or not status.get("delayed"):
            continue
        state = bot_health._read(kind) or {}
        origin = state.get("failure_started")
        if origin is None:
            origin = state.get("last_success")
        if origin is None:
            origin = now - status["silence_seconds"]
        items.append({"key": f"service_silent:{kind}:{int(origin)}", "signal": "service_silent", "target": kind,
                      "data": {"service": kind, "min": int(status["silence_seconds"] // 60), "env": env}})
    marker = admin_notify._marker(f"web-down:{env}")
    if env and marker.exists():
        at = marker.stat().st_mtime
        items.append({"key": f"service_silent:web:{int(at)}", "signal": "service_silent", "target": "web",
                      "data": {"service": "web", "min": max(0, int((now - at) // 60)), "env": env}})
    return items


def ai_broken(now, path=None):
    """AIKEY 29/11: Anthropic calls fail (ai.ai_health records them from the bot and web processes in this
    env's DB). 401/403: one alert at once, then at most one an hour while it lasts (the key carries the hour
    count since the first failure). Other errors: >= 5 in a row inside 10 minutes. A success ends it."""
    from ai import ai_health
    state = ai_health.broken(now, path=path)
    if not state:
        return []
    since = state["since"]
    at = vntime.fmt(since, "%H:%M")
    if vntime.fmt(since, "%Y-%m-%d") != vntime.fmt(now, "%Y-%m-%d"):
        at += vntime.fmt(since, " ngày %d/%m")
    return [{"key": f"ai_broken:{state['kind']}:{int(since)}:{state['bucket']}", "signal": "ai_broken",
             "target": state["kind"], "data": dict(state, at=at)}]


READERS = (ssh_login, ssh_password, webapp_dev, queue_stuck, web_slow, web_5xx, restore_fail, service_silent,
           ai_broken)


# ------------------------------------------------------------------ texts

def _parts(first, ignored, todo):
    return f"{first}\n\n{ignored}\n\n{todo}"


def _text_ssh_login(data):
    how = "mật khẩu" if data.get("how") == "pw" else f"khoá lạ SHA256:{data.get('fp8') or ''}…"
    return _parts(f"🔐 Có đăng nhập {data.get('user') or '?'} bằng {how} lúc {_hhmm(data.get('at') or 0)}.",
                  "Nếu bỏ mặc: người lạ có thể nắm cả máy chủ.",
                  "Nên làm: kiểm ngay, đổi khoá nếu không phải Khanh.")


def _text_ssh_password(data):
    if data.get("unknown_file"):
        return _parts(f"🔓 Chưa biết SSH có còn nhận mật khẩu không: không đọc được tệp {data['unknown_file']}.",
                      "Nếu bỏ mặc: SSH có thể vẫn nhận mật khẩu mà không ai hay.",
                      "Nên làm: cho dịch vụ đọc được tệp đó hoặc tự kiểm cấu hình SSH.")
    return _parts(f"🔓 SSH còn nhận mật khẩu, {int(data.get('probes') or 0)} lần dò trong 24 giờ.",
                  "Nếu bỏ mặc: đoán trúng là mất máy chủ.",
                  "Nên làm: chạy lệnh siết SSH trên máy Khanh.")


def _text_webapp_dev(data):
    return _parts(f"🧪 Chế độ demo đang bị bật ở {data.get('env') or ''}.",
                  "Nếu bỏ mặc: một bản code lỗi có thể mở dữ liệu không cần đăng nhập.",
                  "Nên làm: đặt về 0 rồi khởi động lại web.")


def _text_queue_stuck(data):
    return _parts(f"📮 {int(data.get('n') or 0)} tin kẹt, cũ nhất {int(data.get('min') or 0)} phút "
                  f"({ROW_NAMES.get(data.get('row'), '?')}).",
                  "Nếu bỏ mặc: môi giới hoặc khách không nhận tin.",
                  "Nên làm: khởi động lại bot rồi xem log.")


def _text_web_slow(data):
    ms = f"{int(data.get('p95') or 0):,}".replace(",", ".")
    return _parts(f"🐢 Web chậm: p95 {ms} ms trên {int(data.get('n') or 0)} yêu cầu.",
                  "Nếu bỏ mặc: mini app treo, người dùng bỏ.",
                  "Nên làm: xem log, khởi động lại web.")


def _text_web_5xx(data):
    return _parts(f"💥 Web trả {int(data.get('n') or 0)} lỗi 5xx trong 10 phút.",
                  "Nếu bỏ mặc: người dùng không làm việc được.",
                  "Nên làm: xem log, lùi bản nếu vừa deploy.")


def _text_restore_fail(data):
    if data.get("kind") == "overdue":
        last = data.get("last_ok")
        shown = (f"lần đạt cuối {dt.date.fromisoformat(last).strftime('%d/%m/%Y')}" if last else "chưa đạt lần nào")
        first = f"💾 Thử khôi phục quá hạn, {shown}."
    else:
        first = f"💾 Thử khôi phục trượt lúc {vntime.fmt(data.get('at') or 0, '%H:%M %d/%m')}."
    return _parts(first, "Nếu bỏ mặc: có sao lưu nhưng không chắc khôi phục được.", "Nên làm: chạy lại rồi xem log.")


def _text_service_silent(data):
    name = SERVICE_NAMES.get(data.get("service"), "Dịch vụ")
    return _parts(f"🔇 {name} im {int(data.get('min') or 0)} phút ở {data.get('env') or ''}.",
                  "Nếu bỏ mặc: người dùng nhắn không ai trả lời.",
                  "Nên làm: khởi động lại.")


def _text_ai_broken(data):
    if data.get("kind") == "auth":
        return (f"⚠️ AI hỏng: khoá Anthropic bị từ chối ({data.get('status')}) từ {data.get('at')}. "
                "Bot đang đọc tin bằng luật. Chạy deploy/vps/set-ai-key.ps1 để đặt khoá mới.")
    kinds = ", ".join(data.get("kinds") or []) or "lỗi"
    return (f"⚠️ AI hỏng: {int(data.get('n') or 0)} lỗi liên tiếp trong 10 phút ({kinds}) từ {data.get('at')}. "
            "Bot đang đọc tin bằng luật. Nên làm: xem log ai_error; kéo dài thì xem status.anthropic.com.")


TEXTS = {"ssh_login": _text_ssh_login, "ssh_password": _text_ssh_password, "webapp_dev": _text_webapp_dev,
         "queue_stuck": _text_queue_stuck, "web_slow": _text_web_slow, "web_5xx": _text_web_5xx,
         "restore_fail": _text_restore_fail, "service_silent": _text_service_silent,
         "ai_broken": _text_ai_broken}

LABELS = {
    "ssh_login": lambda d: [("Xem đăng nhập", "ssh_view"), ("Đúng là tôi", "mine")],
    "ssh_password": lambda d: [("Kiểm lại" if d.get("unknown_file") else "Đã siết, kiểm lại", "recheck")],
    "webapp_dev": lambda d: [("Khởi động lại web", "restart")],
    "queue_stuck": lambda d: [("Khởi động lại", "restart"), ("Xem log", "logs")],
    "web_slow": lambda d: [("Khởi động lại web", "restart"), ("Xem log", "logs")],
    "web_5xx": lambda d: [("Xem log", "logs"), ("Lùi bản", "rollback")],
    "restore_fail": lambda d: [("Thử lại", "restore_test")],
    "service_silent": lambda d: [("Khởi động lại", "restart"), ("Xem log", "logs")],
}


# ------------------------------------------------------------------ actions

def _target(signal, data):
    """The service a command acts on: a fixed table, never a string copied from `data`."""
    if signal in ("webapp_dev", "web_slow", "web_5xx"):
        return "web"
    if signal == "queue_stuck":
        return ROW_TARGET.get(data.get("row"))
    if signal == "service_silent":
        service = data.get("service")
        return service if service in SERVICE_NAMES else None
    return None


def _bad():
    return {"ok": False, "kind": "failed", "text": "Chưa làm được"}


def _command(op, text, signal=None):
    def run(data, actor, now, path):
        target = _target(signal, data) if op in ("restart", "logs") else None
        if op in ("restart", "logs") and target is None:
            return _bad()
        return {"ok": True, "kind": "run", "text": text, "run": {"op": op, "target": target}}
    return run


def _ssh_view(data, actor, now, path):
    rows = []
    for item in (data.get("recent") or [])[:5]:
        how = "mật khẩu" if item.get("how") == "pw" else f"khoá {item.get('fp8') or '?'}"
        rows.append(f"• {vntime.fmt(item.get('at') or 0, '%H:%M %d/%m')} {how} · IP {item.get('ip') or '?'}")
    return {"ok": True, "kind": "view", "text": "Đăng nhập gần nhất:\n" + "\n".join(rows)}


def _mine(data, actor, now, path):
    return {"ok": True, "kind": "done", "text": "Đã ghi nhận, đóng tin"}


def _recheck(data, actor, now, path):
    # act() only reaches here while the reader still returns the key: sshd still takes passwords.
    return {"ok": False, "kind": "failed", "text": "SSH vẫn nhận mật khẩu"}


def _action(run, confirm, keep=True):
    entry = {"run": run, "confirm": confirm, "undo": None, "undo_label": None}
    if keep:
        entry["keep"] = True
    return entry


ACTIONS = {
    ("ssh_login", "ssh_view"): _action(_ssh_view, False),
    ("ssh_login", "mine"): _action(_mine, False, keep=False),
    ("ssh_password", "recheck"): _action(_recheck, False, keep=False),
    ("webapp_dev", "restart"): _action(_command("restart", "Đã gửi lệnh khởi động lại", "webapp_dev"), True),
    ("queue_stuck", "restart"): _action(_command("restart", "Đã gửi lệnh khởi động lại", "queue_stuck"), True),
    ("queue_stuck", "logs"): _action(_command("logs", "Đã lấy log", "queue_stuck"), False),
    ("web_slow", "restart"): _action(_command("restart", "Đã gửi lệnh khởi động lại", "web_slow"), True),
    ("web_slow", "logs"): _action(_command("logs", "Đã lấy log", "web_slow"), False),
    ("web_5xx", "logs"): _action(_command("logs", "Đã lấy log", "web_5xx"), False),
    ("web_5xx", "rollback"): _action(_command("rollback", "Đã gửi lệnh lùi bản"), True),
    ("restore_fail", "restore_test"): _action(_command("restore_test", "Đã gửi lệnh thử khôi phục"), True),
    ("service_silent", "restart"): _action(_command("restart", "Đã gửi lệnh khởi động lại", "service_silent"), True),
    ("service_silent", "logs"): _action(_command("logs", "Đã lấy log", "service_silent"), False),
}
