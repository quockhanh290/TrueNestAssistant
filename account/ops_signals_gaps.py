"""OPSACT turn 6: the signals that had no data yet (S10, S11, S14, S19, S21, S25). Contract: .coord/opsact/spec-6.md.

Logic only (rules, reads, texts); no Telegram, no HTTP. Every source is a log line, a small file in OPS_ALERT_DIR
or a table the web / bots already write. Nothing here changes how the broker or renter bot behaves.
No Telegram id list, no full IP and no hash of the list is ever put in a message or in `ops_alerts.data`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from contextlib import closing
from pathlib import Path

from db import ops_act as store
from db import vntime
from db.core import connect
from tgkit import admin_notify

from account.ops_signals_system import DAY, HOUR, _day, _env, _hhmm, _log_lines, _table_exists, _webapp_log

PROBE_WINDOW = 600
PROBE_MIN = 20
AI_FAIL_MIN = 5
MAPS_DEFAULT_LIMIT = 1000
BILLING_URL = "https://console.cloud.google.com/billing"
_SEC = re.compile(r"^\S+ \S+ WARNING webapp\.security \[\d+\] sec (\d{3}) ip=(\S+) tg=(\d+|-) (/\S*)$")
_HASH = re.compile(r"^[0-9A-Za-z._/-]{1,100}$")


def _security_lines(now, window):
    out = []
    for ts, line in _log_lines(_webapp_log(), now - window, tail_bytes=8 * 2 ** 20):
        m = _SEC.match(line)
        if m and ts <= now:
            out.append((ts, int(m.group(1)), m.group(2), m.group(3), m.group(4)))
    return out


# ------------------------------------------------------------------ S10, S11

def admin_stranger(now, path=None):
    per = {}
    for ts, code, _ip, tg, route in _security_lines(now, DAY):
        if code == 403 and tg != "-" and route.startswith("/api/admin/"):
            item = per.setdefault(tg, {"n": 0, "at": 0, "path": route, "ip": _ip})
            item["n"] += 1
            if ts >= item["at"]:
                item.update(at=ts, path=route, ip=_ip)
    return [{"key": f"admin_stranger:{tg}:{_day(now)}", "signal": "admin_stranger", "target": tg,
             "data": {"tg": int(tg), "n": v["n"], "path": v["path"], "ip": v["ip"]}} for tg, v in sorted(per.items())]


def login_probe(now, path=None):
    per = {}
    for _ts, code, ip, _tg, _route in _security_lines(now, PROBE_WINDOW):
        if code == 401:
            per[ip] = per.get(ip, 0) + 1
    return [{"key": f"login_probe:{ip}:{_day(now)}", "signal": "login_probe", "target": ip,
             "data": {"ip": ip, "n": n}} for ip, n in sorted(per.items()) if n >= PROBE_MIN]


# ------------------------------------------------------------------ S14

def _unlimited_ids():
    ids = set()
    for raw in os.environ.get("UNLIMITED_TELEGRAM_IDS", "").split(","):
        value = raw.strip()
        if value.isdigit() and int(value) > 0:
            ids.add(int(value))
    return sorted(ids)


def _unlimited_hash():
    return hashlib.sha256(",".join(str(i) for i in _unlimited_ids()).encode("ascii")).hexdigest()


def _baseline_path():
    return admin_notify._alert_dir() / "unlimited-ids.sha"


def unlimited_changed(now, path=None):
    mark = _baseline_path()
    current = _unlimited_hash()
    try:
        was = mark.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.write_text(current + "\n", encoding="ascii")        # first scan: this is the baseline, not a change
        return []
    if was == current:
        return []
    return [{"key": f"unlimited_changed:{current[:8]}", "signal": "unlimited_changed", "target": _env(),
             "data": {"n_now": len(_unlimited_ids()), "h8": current[:8]}}]


# ------------------------------------------------------------------ S19

def deploy_fail(now, path=None):
    env = _env()
    try:
        info = json.loads((admin_notify._alert_dir() / f"deploy-{env}.json").read_text(encoding="utf-8"))
        at = float(info["at"])
        ref = str(info["hash"])
        failed = info.get("result") == "fail"
    except (OSError, ValueError, KeyError, TypeError):
        return []
    if not failed or not _HASH.match(ref) or not (now - DAY <= at <= now + 60):
        return []
    return [{"key": f"deploy_fail:{env}:{ref}", "signal": "deploy_fail", "target": env,
             "data": {"hash": ref[:40], "env": env, "at": at}}]


# ------------------------------------------------------------------ S21

def ai_fail(now, path=None):
    with closing(connect(path)) as conn:
        if not _table_exists(conn, "ai_calls"):
            return []
        since = now - HOUR
        bad = conn.execute("SELECT COUNT(*) FROM ai_calls WHERE called_at >= ? AND ok = 0", (since,)).fetchone()[0]
        if bad < AI_FAIL_MIN:
            return []
        total = conn.execute("SELECT COUNT(*) FROM ai_calls WHERE called_at >= ?", (since,)).fetchone()[0]
        top = conn.execute("SELECT module FROM ai_calls WHERE called_at >= ? AND ok = 0 GROUP BY module "
                           "ORDER BY COUNT(*) DESC, module LIMIT 1", (since,)).fetchone()
    return [{"key": f"ai_fail:{_day(now)}", "signal": "ai_fail", "target": _env(),
             "data": {"n": bad, "total": total, "module": (top[0] if top else "") or ""}}]


# ------------------------------------------------------------------ S25

def _maps_limit():
    try:
        value = int(os.environ.get("OPS_MAPS_DAILY_LIMIT", "").strip() or MAPS_DEFAULT_LIMIT)
    except ValueError:
        return MAPS_DEFAULT_LIMIT
    return value if value > 0 else MAPS_DEFAULT_LIMIT


def maps_usage(now, path=None):
    n = store.get_counter("maps_url", now=now, path=path)
    limit = _maps_limit()
    if n < limit:
        return []
    return [{"key": f"maps_usage:{_day(now)}", "signal": "maps_usage", "target": _env(),
             "data": {"n": n, "limit": limit}}]


READERS = (admin_stranger, login_probe, unlimited_changed, deploy_fail, ai_fail, maps_usage)


# ------------------------------------------------------------------ texts (spec-6 section 3)

def _parts(first, ignored, todo):
    return f"{first}\n\nNếu bỏ mặc: {ignored}\n\nNên làm: {todo}"


def _text_admin_stranger(d):
    return _parts(f"🚷 Có người không phải Khanh gọi API Quản trị: tài khoản {d.get('tg')}, {int(d.get('n') or 0)} lần.",
                  "có thể là người đang dò quyền để vào trang Quản trị.",
                  "xem log; nếu tài khoản lạ thì khoá tài khoản đó.")


def _text_login_probe(d):
    return _parts(f"🔑 IP {d.get('ip')} bị từ chối đăng nhập {int(d.get('n') or 0)} lần trong 10 phút.",
                  "người lạ có thể đang dò chữ ký đăng nhập, làm web chậm.",
                  "xem log; nếu còn tăng thì chặn IP ở Cloudflare.")


def _text_unlimited_changed(d):
    return _parts(f"🔓 Danh sách tài khoản không giới hạn vừa đổi, giờ có {int(d.get('n_now') or 0)} tài khoản.",
                  "tài khoản lạ có thể dùng AI không hạn mức, tốn tiền.",
                  "kiểm lại tệp cấu hình; đúng ý Khanh thì bấm xác nhận.")


def _text_deploy_fail(d):
    return _parts(f"🚢 Deploy {d.get('hash')} ({d.get('env')}) hỏng lúc {vntime.fmt(d.get('at') or 0, '%H:%M %d/%m')}.",
                  "bản mới không chạy; có thể đã quay lại bản cũ.",
                  "xem log, sửa rồi deploy lại.")


def _text_ai_fail(d):
    return _parts(f"🤖 {int(d.get('n') or 0)}/{int(d.get('total') or 0)} lời gọi AI hỏng trong 1 giờ qua.",
                  "bot trả lời bằng bộ luật cũ, hiểu tin kém hơn.",
                  "xem log; kiểm khoá và hạn mức Anthropic.")


def _text_maps_usage(d):
    return _parts(f"🗺️ Bản đồ Google đã ký {int(d.get('n') or 0)} ảnh hôm nay (ngưỡng {int(d.get('limit') or 0)}).",
                  "hoá đơn Google có thể tăng.",
                  "xem hoá đơn Google, tắt bản đồ nếu bất thường.")


TEXTS = {"admin_stranger": _text_admin_stranger, "login_probe": _text_login_probe,
         "unlimited_changed": _text_unlimited_changed, "deploy_fail": _text_deploy_fail,
         "ai_fail": _text_ai_fail, "maps_usage": _text_maps_usage}

LABELS = {
    "admin_stranger": lambda d: [("Xem log", "logs")],
    "login_probe": lambda d: [("Xem log", "logs")],
    "unlimited_changed": lambda d: [("Đúng là tôi", "ack")],
    "deploy_fail": lambda d: [("Xem log", "logs")],
    "ai_fail": lambda d: [("Xem log", "logs")],
    "maps_usage": lambda d: [("Xem hoá đơn Google", {"url": BILLING_URL})],
}


# ------------------------------------------------------------------ actions

def _logs(target):
    def run(data, actor, now, path):
        return {"ok": True, "kind": "run", "text": "Đã lấy log", "run": {"op": "logs", "target": target}}
    return run


def _ack(data, actor, now, path):
    """`Đúng là tôi`: the list now in the environment becomes the baseline, unless it changed again meanwhile."""
    current = _unlimited_hash()
    if current[:8] != data.get("h8"):
        return {"ok": False, "kind": "changed", "text": "Danh sách đã đổi tiếp"}
    mark = _baseline_path()
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(current + "\n", encoding="ascii")
    return {"ok": True, "kind": "done", "text": "Đã ghi nhận, đóng tin"}


def _action(run, keep):
    entry = {"run": run, "confirm": False, "undo": None, "undo_label": None}
    if keep:
        entry["keep"] = True
    return entry


ACTIONS = {
    ("admin_stranger", "logs"): _action(_logs("web"), True),
    ("login_probe", "logs"): _action(_logs("web"), True),
    ("deploy_fail", "logs"): _action(_logs("web"), True),
    ("ai_fail", "logs"): _action(_logs("broker"), True),
    ("unlimited_changed", "ack"): _action(_ack, False),
}
