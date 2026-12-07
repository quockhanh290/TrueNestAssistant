"""Ops morning report + pull commands for the ops bot (OPSBOT2a, spec .coord/opsbot2/spec.md sections 3-4).

    python -m tgkit.ops_report [--env-file P]... --env ENV <command>
      report [--kind auto|daily|weekly] [--force] [--registry P] [--var D]   send the report through admin_notify
      metrics                                                                  print the 7-day business view
      reports [--page N]                                                       print the share-report page as JSON
      report-action ACTION ID                                                  print the result as JSON
      premium-list | premium-approve ID [TIER] | premium-reject ID            Premium requests (OPSBOT2b)
      bill-confirm DEAL | bill-reject DEAL | deallog                           bills and deal audit (OPSBOT2b)

Only stdlib is imported at module level: the env files must be loaded before core.config reads the environment,
so every application import happens inside main() after that. The only places that touch the system are
_run (child process), _disk and _now; tests replace them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ENV_RE = re.compile(r"^[a-z][a-z0-9]{0,20}$")
TELEGRAM_ID_RE = re.compile(r"^\d{1,15}$")
DEAL_ID_RE = re.compile(r"^[A-Za-z0-9:_-]{1,48}$")
ACT_ID_RE = re.compile(r"^\d{1,12}$")
ACT_CODE_RE = re.compile(r"^[a-z0-9_.]{1,20}$")
LOG_NAMES = ("bot.log", "renter_bot.log", "webapp.log")
WARN_FREE_GB = 15                       # deploy/vps/disk_guard.sh WARN_FREE_GB
_STAMP = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)")
_ERROR = re.compile(r"error|traceback", re.I)   # same rule as deploy/vps/staging_check.sh
# open-incident keys written by admin_notify (label shown in the report)
_INCIDENTS = (("bots-down:{env}", "cả hai bot im"), ("web-down:{env}", "web không phản hồi"),
              ("backup-stale:{env}", "sao lưu cũ"), ("disk", "ổ đĩa đầy"),
              ("unit:truenest-backup.service", "sao lưu R2 lỗi"),
              ("unit:truenest-restore-test.service", "thử khôi phục lỗi"))


# ------------------------------------------------------------------ the system edge (replaced in tests)

def _run(argv, timeout=10):
    try:
        p = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, errors="replace")
    except (subprocess.TimeoutExpired, OSError):
        return 1, ""
    return p.returncode, p.stdout or ""


def _disk(path):
    usage = shutil.disk_usage(path)
    return usage.free, usage.total


def _now():
    return time.time()


# ------------------------------------------------------------------ small helpers

def _load_env_files(paths):
    """Same rule as admin_notify._load_env (never override a variable already set), kept here because importing
    admin_notify would import core.config before these files are read."""
    for path in paths:
        try:
            lines = Path(path).read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def _read_first_line(path):
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return (text.splitlines() or [""])[0].strip()


def _money(vnd):
    from db import money
    return money.format_vnd(vnd) or "0đ"


def _services(registry, env):
    """[(name, unit)] of this env's [[service]] blocks, ops excluded."""
    try:
        import tomllib
        with open(registry, "rb") as f:
            data = tomllib.load(f)
    except (OSError, ValueError, ImportError):
        return None
    out = []
    for s in data.get("service", []):
        if s.get("env") == env and s.get("kind") != "ops" and s.get("unit"):
            out.append((str(s.get("name") or s["unit"]), str(s["unit"])))
    return out


# ------------------------------------------------------------------ operations section

def _ops_services(registry, env):
    services = _services(registry, env)
    if services is None:
        return "• Dịch vụ: không đọc được registry", []
    down = []
    for name, unit in services:
        rc, out = _run(["systemctl", "is-active", unit])
        if out.strip() != "active":
            down.append(name)
    line = f"• Dịch vụ: {len(services) - len(down)}/{len(services)} đang chạy"
    if down:
        line += "; không chạy: " + ", ".join(down)
    return line, services


def _restart_total(services):
    total = 0
    for _name, unit in services:
        rc, out = _run(["systemctl", "show", "-p", "NRestarts", "--value", unit])
        try:
            total += int(out.strip())
        except ValueError:
            pass
    return total


def _restart_line(services, state_file):
    """Returns (line, total) so the caller can store the new baseline after the report was delivered."""
    total = _restart_total(services)
    try:
        previous = int(json.loads(Path(state_file).read_text(encoding="utf-8"))["total"])
    except (OSError, ValueError, KeyError, TypeError):
        return "• Tự khởi động lại sau lỗi: chưa có mốc (lần đầu đo)", total
    delta = total - previous
    if delta < 0:                       # counter reset by a deploy or a manual restart
        delta = total
    return f"• Tự khởi động lại sau lỗi: {delta}", total


def _count_errors(path, since, until):
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    count = 0
    stamp = None
    with f:
        for line in f:
            m = _STAMP.match(line)
            if m:
                try:
                    stamp = time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))
                except (ValueError, OverflowError):
                    stamp = None
            if stamp is not None and since <= stamp <= until and _ERROR.search(line):
                count += 1
    return count


def _log_line(logs_dir, now):
    parts = []
    for name in LOG_NAMES:
        n = _count_errors(logs_dir / name, now - 86400, now)
        parts.append(f"{name} không có tệp" if n is None else f"{name} {n}")
    return "• Dòng lỗi trong log: " + " · ".join(parts)


def _backup_lines(logs_dir, now):
    ok = logs_dir / "backup_r2.last_ok"
    first = _read_first_line(ok)
    if first is None:
        backup = "• Sao lưu R2: chưa có bản nào"
    else:
        try:
            hours = max(0, int((now - ok.stat().st_mtime) // 3600))
        except OSError:
            hours = 0
        backup = f"• Sao lưu R2: {first} ({hours} giờ trước)"
    restore = _read_first_line(logs_dir / "restore_r2.last_ok")
    return [backup, "• Thử khôi phục: " + (restore if restore is not None else "chưa chạy")]


def _disk_line(var):
    try:
        free, total = _disk(str(var))
    except OSError:
        return "• Ổ đĩa: không đọc được"
    free_gb, total_gb = free // 2 ** 30, total // 2 ** 30
    line = f"• Ổ đĩa: còn {free_gb} GB / {total_gb} GB"
    if free_gb < WARN_FREE_GB:
        line += f" — dưới ngưỡng {WARN_FREE_GB} GB"
    return line


def _incident_line(env):
    from tgkit import admin_notify
    open_ = [label for key, label in _INCIDENTS if admin_notify._marker(key.format(env=env)).exists()]
    return "• Sự cố đang mở: " + (", ".join(open_) if open_ else "không có")


# ------------------------------------------------------------------ business / ai / kho

def _business_lines(biz, revenue=None):
    """`revenue` = (deals, vnd) of the fee collected (S28); only the reports pass it, `metrics` does not."""
    lines = [f"• Môi giới hoạt động: {biz['brokers_active']} · mới: {biz['brokers_new']}",
             f"• Căn (chưa xóa): {biz['listings_total']}",
             f"• Ghép khách: {biz['match_broadcast']} yêu cầu MG · {biz['renter_requests']} yêu cầu khách"
             f" · {biz['match_reserve']} giữ chỗ · {biz['match_submit']} gửi căn · {biz['match_chosen']} khách chọn",
             f"• Hoa hồng: {biz['deals_count']} deal · {_money(biz['commission_total'])}"]
    if revenue is not None:
        from db import money
        lines.insert(len(lines) - 1, f"• Doanh thu TrueNest (phí đã thu): {revenue[0]} deal · "
                                      f"{money.format_vnd_full(revenue[1])}")
    if biz["debt_brokers"]:
        lines.append(f"• Công nợ: {biz['debt_brokers']} môi giới · {_money(biz['debt_total'])} chưa thanh toán")
    else:
        lines.append("• Công nợ: không có")
    return lines


def _kho_lines(now, daily=False):
    from db import ops_stats
    try:
        kho = ops_stats.kho_summary(now)
    except Exception:
        return ["• Danh mục: không đọc được"]
    views = "chưa đủ dữ liệu" if kho["views"] is None else str(kho["views"])
    lines = [f"• Thẻ trên danh mục công khai: {kho['cards']} · tin cũ hơn {ops_stats.KHO_STALE_DAYS} ngày: {kho['stale']}",
             f"• Lượt xem danh mục công khai: {views}"]
    if daily:
        from account import ops_signals_data
        lines.append(f"• Câu hỏi trùng hết hạn 24 giờ: {ops_signals_data.expired_duplicate_questions(now)}")
    return lines


def _pilot_lines():
    """PILOTTRACK 06/12: the same count as Quan tri > Thu nghiem (core.pilot_progress); never breaks the report."""
    try:
        from core import pilot_progress
        return pilot_progress.report_lines()
    except Exception:  # noqa: BLE001 - import or anything else: the rest of the report still goes out
        return ["• Nhóm thử nghiệm: không đọc được số nhóm"]


def _pilot_bug_lines():
    """HOTRO O7 (thay dòng Báo lỗi PILOTBUG O3: báo lỗi đã gộp vào phiếu hỗ trợ): chỉ hiện khi có việc."""
    try:
        from db import support
        new, doing, failed = support.ops_counts()
        return [support.text("O7", n=new, m=doing, k=failed)] if new or doing or failed else []
    except Exception:  # noqa: BLE001 - an optional report line cannot break the report
        return []


def _tasks(now, limit=3):
    """[(text, buttons)] of the open tasks, exactly as the scan sent them (spec-5 section 5)."""
    from account import ops_act
    from db import ops_act as store
    _, texts, labels, _ = ops_act._registries()
    out = []
    for row in store.open_tasks(limit=limit):
        if row["signal"] not in texts:
            continue
        data = ops_act._data(row)
        out.append((ops_act._text(row["signal"], data, texts),
                    ops_act._buttons(row["signal"], data, row["id"], labels)))
    return out


_BLANK_LINE = "\n\n"


def _tasks_block(tasks):
    if not tasks:
        return ["Việc hôm nay: không có việc cần làm."]
    return ["📌 Việc hôm nay"] + [f"{i}. {text.split(_BLANK_LINE)[0]}" for i, (text, _) in enumerate(tasks, 1)]


def _ops_block(env, registry, var, now, daily):
    """Returns (lines, restart_total_or_None)."""
    logs = Path(var) / env / "logs"
    svc_line, services = _ops_services(registry, env)
    lines = ["⚙️ Vận hành", svc_line]
    from account.ops_signals_bridge import bridge_lines
    bridges = bridge_lines(env, now, registry)
    if bridges and bridges != [f"Không có cầu nào ở {env}."]:
        short = [line.replace(f" ({env}):", ":", 1) for line in bridges]
        lines.append("• Cầu: " + "; ".join(short))
    total = None
    if daily:
        restart, total = _restart_line(services, _alert_path(f"report-restarts-{env}.json"))
        lines += [restart, _log_line(logs, now)]
    lines += _backup_lines(logs, now)
    lines += [_disk_line(var), _incident_line(env)]
    return lines, total


def _alert_path(name):
    from tgkit import admin_notify
    return admin_notify._alert_dir() / name


# ------------------------------------------------------------------ report texts

def build_report(kind, env, registry, var, now, radar=False, tasks=None):
    """Returns (text, restart_total). kind is 'daily' or 'weekly'."""
    from db import ops_stats, vntime
    daily = kind == "daily"
    local = vntime.from_ts(now)
    today = local.date()
    hhmm = local.strftime("%H:%M")
    ops_lines, restart_total = _ops_block(env, registry, var, now, daily)
    if daily:
        head = f"📋 Báo cáo sáng {local.strftime('%d/%m/%Y')} — 24 giờ tới {hhmm} giờ VN"
        day = (today - dt.timedelta(days=1)).isoformat()
        (ai,) = ops_stats.ai_days([day])
        ai_lines = [f"💸 Chi phí AI hôm qua ({(today - dt.timedelta(days=1)).strftime('%d/%m')})",
                    f"• {ai['calls']} lượt gọi, {ai['failed']} lỗi, {ai['cost_usd']:.2f} USD / trần {ai['budget_usd']:.2f} USD",
                    f"• Chạm trần hệ thống: {'có' if ai['system_cap'] else 'không'}"
                    f" · tài khoản chạm trần riêng: {ai['users_capped']}"]
        biz_title, since = "💼 Kinh doanh 24 giờ", now - 86400
    else:
        first, last = today - dt.timedelta(days=7), today - dt.timedelta(days=1)
        head = (f"📊 Tổng tuần {first.strftime('%d/%m')}–{last.strftime('%d/%m/%Y')}"
                f" (7 ngày tới {hhmm} giờ VN)")
        days = [(today - dt.timedelta(days=n)) for n in range(7, 0, -1)]
        rows = ops_stats.ai_days([d.isoformat() for d in days])
        ai_lines = ["💸 Chi phí AI 7 ngày"]
        for d, r in zip(days, rows):
            ai_lines.append(f"• {d.strftime('%d/%m')}: {r['calls']} lượt, {r['cost_usd']:.2f} USD"
                            + (" — chạm trần" if r["system_cap"] else ""))
        ai_lines.append(f"• Cộng: {sum(r['calls'] for r in rows)} lượt, {sum(r['cost_usd'] for r in rows):.2f} USD")
        biz_title, since = "💼 Kinh doanh 7 ngày", now - 7 * 86400
    from account import ops_signals_data
    biz_lines = [biz_title] + _business_lines(ops_stats.business(since), ops_signals_data.fee_revenue(since))
    kho_lines = ["🏠 Danh mục"] + _kho_lines(now, daily)
    blocks = [[head], ops_lines, ai_lines, biz_lines, kho_lines]
    if daily:
        blocks.append(["🧪 Thử nghiệm"] + _pilot_lines() + _pilot_bug_lines())
    if radar:
        blocks.append(["📡 Radar: chưa nối (chờ phiên Radar đồng ý)"])
    if daily and tasks is not None:
        blocks.append(_tasks_block(tasks))
    return "\n\n".join("\n".join(b) for b in blocks), restart_total


def build_metrics(env, now):
    from db import ops_stats
    biz = ops_stats.business(now - 7 * 86400)
    lines = [f"📊 Số liệu kinh doanh 7 ngày ({env})"] + _business_lines(biz)
    for d in biz["debts"][:10]:
        lines.append(f"  └ {d['name']}: {_money(d['total'])} ({d['deals']} deal, quá hạn {d['days_overdue']} ngày)")
    pending = biz.get("pending_confirm") or []
    lines.append(f"• Deal cần xác nhận (30 ngày): {len(pending)}" if pending else "• Không có deal nào cần xác nhận")
    flagged = biz.get("flagged_brokers") or []
    if flagged:
        bits = []
        for f in flagged[:5]:
            tag = "BAN" if f["banned"] else "mute" if f["muted"] else f"{f['strikes']} strike"
            bits.append(f"{f['name']} ({tag})")
        lines.append("• Môi giới vi phạm: " + ", ".join(bits))
    else:
        lines.append("• Không có môi giới vi phạm")
    return "\n".join(lines)


# ------------------------------------------------------------------ sending (once per VN day)

def _claim(path):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        return True
    except FileExistsError:
        return False


def _delta(now_n, prev_n):
    diff = now_n - prev_n
    return "bằng hôm trước" if diff == 0 else (f"tăng {diff}" if diff > 0 else f"giảm {-diff}") + " so với hôm trước"


def _pairs(items):
    return " · ".join(f"{name} {n}" for name, n in items) or "chưa có"


def build_supply(now):
    """OPSTHREAD topic Cung: new listings in 24 hours by district and broker, new kho cards, expired / removed."""
    from db import ops_stats, vntime
    s = ops_stats.supply_24h(now)
    head = f"🏠 Cung — 24 giờ qua (tính đến {vntime.from_ts(now).strftime('%H:%M %d/%m/%Y')}, giờ VN)"
    lines = [head,
             f"• Căn mới: {s['new']} ({_delta(s['new'], s['prev'])})",
             f"• Theo khu: {_pairs(s['by_district'])}",
             f"• Theo môi giới: {_pairs(s['by_broker'])}",
             f"• Danh mục: {s['kho_new']} thẻ mới / {s['kho_cards']} thẻ trên danh mục công khai",
             f"• Tin hết hạn hoặc được dọn: hết hạn {s['expired']} · đã thuê {s['rented']} · đã xóa {s['deleted']}",
             f"• Tin cũ hơn 30 ngày: {s['old_30d']}"]
    return "\n".join(lines)


def build_demand(now):
    """OPSTHREAD topic Cầu: renter requests in 24 hours, matched or not, the biggest unmatched group, Radar count."""
    from db import ops_stats, vntime
    d = ops_stats.demand_24h(now)
    head = f"🎯 Cầu — 24 giờ qua (tính đến {vntime.from_ts(now).strftime('%H:%M %d/%m/%Y')}, giờ VN)"
    lines = [head,
             f"• Nhu cầu thuê mới: {d['new']} · khớp ít nhất 1 căn: {d['matched']} · không khớp: {d['unmatched']}",
             f"• Theo khu: {_pairs(d['by_district'])}"]
    top = d["top_unmatched"]
    if top:
        lines.append(f"• Không khớp nhiều nhất: {top['budget']} ở {top['district']} ({top['n']})")
    radar = d["radar"]
    if radar:
        lines.append(f"• Radar: {radar['people_total']} người tìm thuê, {radar['people_with_district']} người có khu vực xác định")
    return "\n".join(lines)


def _send_supply_demand(now, env, day, force):
    """08:00 with the morning report: Cung and Cầu go to their own topics. Nothing is sent while the topics are off
    (the morning report stays as it was). Returns True when something failed."""
    from tgkit import admin_notify, ops_topics
    failed = False
    for name, topic, build in (("supply", ops_topics.CUNG, build_supply), ("demand", ops_topics.CAU, build_demand)):
        if ops_topics.thread_id(topic) is None:
            continue
        marker = _alert_path(f"report-{name}-{env}-{day}")
        if not force and not _claim(marker):
            continue
        with admin_notify.topic_scope(topic):
            ok = admin_notify.send_sync(build(now))
        if not ok:
            failed = True
            if not force:
                try:
                    marker.unlink()
                except OSError:
                    pass
    return failed


def cmd_report(args, now):
    from db import vntime
    from tgkit import admin_notify
    env = args.env
    local = vntime.from_ts(now)
    day = local.strftime("%Y-%m-%d")
    kinds = []
    if args.kind in ("auto", "daily"):
        kinds.append("daily")
    if args.kind == "weekly" or (args.kind == "auto" and local.weekday() == 0):
        kinds.append("weekly")
    radar = os.environ.get("OPS_REPORT_RADAR", "").strip() == "1"
    failed = False
    for kind in kinds:
        marker = _alert_path(f"report-{kind}-{env}-{day}")
        if not args.force and not _claim(marker):
            continue
        tasks = _tasks(now) if kind == "daily" else None
        text, restart_total = build_report(kind, env, args.registry, args.var, now, radar, tasks)
        with admin_notify.topic_scope("report_" + kind):        # OPSTHREAD: topic Báo cáo
            sent = admin_notify.send_sync(text)
        if sent:
            if kind == "daily" and _send_supply_demand(now, env, day, args.force):
                failed = True
            # one message per task, after the report: the ops bot edits the pressed message, not the report
            for task_text, task_buttons in tasks or ():
                if not admin_notify.send_ops_sync(task_text, task_buttons):
                    failed = True
            if restart_total is not None:
                try:
                    _alert_path(f"report-restarts-{env}.json").write_text(
                        json.dumps({"total": restart_total}), encoding="utf-8")
                except OSError:
                    pass
        else:
            failed = True
            if not args.force:
                try:
                    marker.unlink()
                except OSError:
                    pass
    return 1 if failed else 0


# ------------------------------------------------------------------ entry point

def _env_arg(value):
    if not ENV_RE.fullmatch(value or ""):
        raise argparse.ArgumentTypeError("bad env")
    return value


def _telegram_id_arg(value):
    if not TELEGRAM_ID_RE.fullmatch(value or ""):
        raise argparse.ArgumentTypeError("bad telegram id")
    return int(value)


def _deal_id_arg(value):
    if not DEAL_ID_RE.fullmatch(value or ""):
        raise argparse.ArgumentTypeError("bad deal id")
    return value


def _bill_token_arg(value):
    if not re.fullmatch(r"[0-9a-z]{1,10}", value or ""):
        raise argparse.ArgumentTypeError("bad bill token")
    return value


def _parser():
    p = argparse.ArgumentParser(prog="ops_report")
    p.add_argument("--env-file", action="append", default=[])
    p.add_argument("--env", required=True, type=_env_arg)
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("report")
    r.add_argument("--kind", choices=("auto", "daily", "weekly"), default="auto")
    r.add_argument("--force", action="store_true")
    r.add_argument("--registry", default="/etc/truenest/registry.toml")
    r.add_argument("--var", default="/var/lib/truenest")
    sub.add_parser("metrics")
    sub.add_parser("bridges")
    rp = sub.add_parser("reports")
    rp.add_argument("--page", type=int, default=0)
    ra = sub.add_parser("report-action")
    ra.add_argument("action")
    ra.add_argument("id", type=int)
    sub.add_parser("premium-list")
    pa = sub.add_parser("premium-approve")
    pa.add_argument("id", type=_telegram_id_arg)
    pa.add_argument("tier", nargs="?", default="premium")
    pr = sub.add_parser("premium-reject")
    pr.add_argument("id", type=_telegram_id_arg)
    for name in ("bill-confirm", "bill-reject"):
        bill = sub.add_parser(name)
        bill.add_argument("deal", type=_deal_id_arg)
        bill.add_argument("token", nargs="?", type=_bill_token_arg)
    grant = sub.add_parser("credit-grant")
    grant.add_argument("id", type=_telegram_id_arg)
    grant.add_argument("credits", type=int)
    grant.add_argument("note", nargs="?", default=None)
    adjust = sub.add_parser("credit-adjust")
    adjust.add_argument("id", type=_telegram_id_arg)
    adjust.add_argument("credits", type=int)
    adjust.add_argument("note")
    sub.add_parser("deallog")
    sub.add_parser("act-scan")
    act = sub.add_parser("act")
    act.add_argument("id", type=lambda v: int(v) if ACT_ID_RE.fullmatch(v or "") else (_ for _ in ()).throw(argparse.ArgumentTypeError("bad alert id")))
    act.add_argument("code", type=lambda v: v if ACT_CODE_RE.fullmatch(v or "") else (_ for _ in ()).throw(argparse.ArgumentTypeError("bad action")))
    act.add_argument("--actor", required=True, type=_telegram_id_arg)
    cmd = sub.add_parser("act-command")                      # PILOTBUG: /thongbao of the ops bot
    cmd.add_argument("name", choices=("thongbao",))
    cmd.add_argument("--actor", required=True, type=_telegram_id_arg)
    cmd.add_argument("--text", default="")
    txt = sub.add_parser("act-text")                         # PILOTBUG: Khanh's next typed text («Sửa chữ»)
    txt.add_argument("--actor", required=True, type=_telegram_id_arg)
    txt.add_argument("--text", default="")
    sr = sub.add_parser("support-reply")                     # HOTRO 07/12: Khanh trả lời tin O2; chữ qua stdin
    sr.add_argument("ticket", type=lambda v: int(v) if ACT_ID_RE.fullmatch(v or "") else (_ for _ in ()).throw(argparse.ArgumentTypeError("bad ticket")))
    sr.add_argument("--actor", required=True, type=_telegram_id_arg)
    return p


def _print(text):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(text)


_BILLING_COMMANDS = ("premium-list", "premium-approve", "premium-reject", "bill-confirm", "bill-reject", "deallog",
                     "credit-grant", "credit-adjust")


def _billing_command(args, now):
    """OPSBOT2b 15.5: one process per ops-bot tap. Prints JSON {ok, kind, text}; a broker notice is queued ONCE
    in the outbox (only the call that won the atomic UPDATE has one) and the broker bot sends it."""
    from account import admin_billing
    cmd = args.command
    if cmd == "premium-list":
        _print(admin_billing.pending_premium_text())
        return 0
    if cmd == "deallog":
        _print(admin_billing.deallog_text(now))
        return 0
    if cmd in ("credit-grant", "credit-adjust"):
        import db
        from account import sponsor_text
        try:
            if cmd == "credit-grant":
                db.sponsor_credit.grant(args.id, args.credits, actor="ops", note=args.note)
                total = db.sponsor_credit.available(args.id)
                db.queue_notification("admin_action_notice", payload={
                    "broker_id": args.id,
                    "text": sponsor_text.SC11.format(n=args.credits, tong=total),
                })
            else:
                db.sponsor_credit.adjust(args.id, args.credits, actor="ops", note=args.note)
        except ValueError as exc:
            _print(json.dumps({"ok": False, "kind": str(exc), "text": str(exc)}, ensure_ascii=False))
            return 0
        _print(json.dumps({"ok": True, "kind": cmd, "text": "ok"}, ensure_ascii=False))
        return 0
    if cmd == "premium-approve":
        res = admin_billing.approve_premium(args.id, args.tier)
    elif cmd == "premium-reject":
        res = admin_billing.reject_premium(args.id)
    elif cmd == "bill-confirm":
        res = admin_billing.decide_bill("confirm", args.deal, args.token)
    else:
        res = admin_billing.decide_bill("reject", args.deal, args.token)
    notice = res.pop("notice", None)
    if notice:
        import db
        db.queue_notification("admin_action_notice", payload=notice)
    _print(json.dumps(res, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit:
        return 2
    _load_env_files(args.env_file)
    now = _now()
    if args.command == "support-reply":
        from account import ops_act
        from tgkit import admin_notify
        try:
            sys.stdin.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
        body = sys.stdin.read()[:4000]
        res = ops_act.support_reply(args.ticket, body, args.actor, now=now)
        res["text"] = admin_notify._label(res["text"])
        _print(json.dumps(res, ensure_ascii=False))
        return 0
    if args.command in ("act-command", "act-text"):
        from account import ops_act
        from tgkit import admin_notify
        res = (ops_act.command(args.name, args.text, args.actor, now=now) if args.command == "act-command"
               else ops_act.text(args.text, args.actor, now=now))
        res = res or {"ok": False, "kind": "none", "text": "", "buttons": []}
        res["text"] = admin_notify._label(res["text"])
        _print(json.dumps(res, ensure_ascii=False))
        return 0
    if args.command in ("act-scan", "act"):
        from account import ops_act
        if args.command == "act-scan":
            res = ops_act.scan(now=now)
            _print(json.dumps(res, ensure_ascii=False))
            return 1 if res["failed"] else 0
        res = ops_act.act(args.id, args.code, args.actor, now=now)
        from tgkit import admin_notify
        res["text"] = admin_notify._label(res["text"])
        _print(json.dumps(res, ensure_ascii=False))
        return 0
    if args.command == "report":
        return cmd_report(args, now)
    if args.command == "bridges":
        from account.ops_signals_bridge import bridge_lines
        _print("\n".join(bridge_lines(args.env, now)))
        return 0
    if args.command in _BILLING_COMMANDS:
        return _billing_command(args, now)
    from db import ops_stats
    if args.command == "metrics":
        _print(build_metrics(args.env, now))
    elif args.command == "reports":
        _print(json.dumps(ops_stats.report_page(args.page), ensure_ascii=False))
    else:
        _print(json.dumps(ops_stats.report_action(args.action, args.id), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
