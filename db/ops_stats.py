"""Shared numbers for the ops morning report and the ops bot (OPSBOT2a, spec .coord/opsbot2/spec.md section 2).

Read-only (except report_action). No chat-app or web code: the ops CLI (tgkit/ops_report.py) renders these.
A missing table or column reads as the safe default (0 / empty), never an error.
"""
import sqlite3
import datetime as dt
from contextlib import closing

from db import settings, vntime
from db.core import connect

KHO_STALE_DAYS = 14                 # Khanh 21/11 (merged kho + listing age)
REPORTS_PER_PAGE = 5
REPORTS_SHOWN = 20
_DEFAULT_BUDGET = 5.0


def _budget(path, day=None):
    try:
        from ai.ai_budget import daily_budget_usd
        when = None
        if day is not None:
            date = dt.date.fromisoformat(day)
            when = vntime.to_ts(dt.datetime.combine(date, dt.time(12), tzinfo=vntime.VN_TZ))
        return float(daily_budget_usd(now=when, path=path))
    except Exception:
        return _DEFAULT_BUDGET


def ai_days(days, path=None):
    """One dict per VN day string, in the order asked."""
    out = []
    for day in days:
        budget = _budget(path, day)
        calls = failed = users = 0
        cost = 0.0
        cap = False
        try:
            with closing(connect(path)) as conn:
                row = conn.execute(
                    "SELECT COUNT(*), COALESCE(SUM(CASE WHEN ok = 0 THEN 1 ELSE 0 END), 0),"
                    " COALESCE(SUM(cost_usd), 0) FROM ai_calls WHERE vn_day = ?", (day,)).fetchone()
                calls, failed, cost = int(row[0]), int(row[1]), float(row[2])
        except sqlite3.Error:
            pass
        try:
            with closing(connect(path)) as conn:
                cap = conn.execute("SELECT 1 FROM ai_budget_notices WHERE kind = 'admin_cap' AND vn_day = ? LIMIT 1",
                                   (day,)).fetchone() is not None
                users = int(conn.execute("SELECT COUNT(DISTINCT target_id) FROM ai_budget_notices"
                                         " WHERE kind = 'user' AND vn_day = ?", (day,)).fetchone()[0])
        except sqlite3.Error:
            pass
        out.append({"day": day, "calls": calls, "failed": failed, "cost_usd": cost, "budget_usd": budget,
                    "system_cap": cap, "users_capped": users})
    return out


def business(since, path=None):
    """get_metrics_summary plus the debt totals (all-time unpaid)."""
    from db import core
    data = dict(core.get_metrics_summary(since, path=path))
    debts = data.get("debts") or []
    data["debt_brokers"] = len(debts)
    data["debt_total"] = sum(d["total"] for d in debts)
    return data


def kho_summary(now, path=None):
    from db import public_stock            # by module name so tests can replace public_stock.public_stock
    entries = public_stock.public_stock(path)
    limit = now - KHO_STALE_DAYS * 86400
    stale = 0
    for e in entries:
        ts = e.get("updated_at")
        if isinstance(ts, (int, float)) and ts < limit:
            stale += 1
    return {"cards": len(entries), "stale": stale, "views": None}   # views: kho_metrics table not built yet


def _state_text(penalty):
    return {"applied": "⚠️ đã phạt", "revoked": "↩️ đã gỡ phạt", "reserved": "⏳ chờ áp phạt"}.get(penalty, "không phạt")


def _short(s, n=40):
    s = str(s or "")
    return s if len(s) <= n else s[:n - 1] + "…"


def report_page(page, path=None):
    from db import share, listing_rules
    reports = share.list_recent_reports(REPORTS_SHOWN, path=path)
    if not reports:
        return {"text": "📭 Chưa có báo cáo nào từ trang chia sẻ.", "buttons": []}
    pages = (len(reports) - 1) // REPORTS_PER_PAGE + 1
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 0
    page = max(0, min(page, pages - 1))
    visible = reports[page * REPORTS_PER_PAGE:(page + 1) * REPORTS_PER_PAGE]
    blocks = [f"🚩 {len(reports)} báo cáo gần nhất — trang {page + 1}/{pages}"]
    buttons = []
    for r in visible:
        rid = int(r["id"])
        title = listing_rules.listing_display_name(r.get("listing_parsed") or {})
        who = r.get("broker_name") or (("@" + r["broker_username"]) if r.get("broker_username") else "") \
            or str(r.get("broker_id"))
        reason = share.REPORT_REASON_VI.get(r.get("reason"), r.get("reason") or "?")
        blocks.append(f"#{rid} · {vntime.fmt(r['created_at'], '%H:%M %d/%m')} giờ VN · {_short(title)}"
                      f" · môi giới {_short(who, 30)} ({r.get('broker_id')}) · Lý do: {reason}"
                      f" · {_state_text(r.get('penalty'))}")
        if not r.get("reviewed"):
            buttons.append([{"text": f"⚠️ Phạt #{rid}", "action": "pen", "id": rid},
                            {"text": f"✅ Bỏ qua #{rid}", "action": "dismiss", "id": rid}])
        elif r.get("penalty") == "applied":
            buttons.append([{"text": f"↩️ Gỡ phạt #{rid}", "action": "unpen", "id": rid}])
    nav = []
    if page:
        nav.append({"text": "⬅️", "action": "page", "id": page - 1})
    if page + 1 < pages:
        nav.append({"text": "➡️ Xem thêm", "action": "page", "id": page + 1})
    if nav:
        buttons.append(nav)
    return {"text": "\n\n".join(blocks), "buttons": buttons}


def report_action(action, report_id, path=None):
    from db import share
    if action == "unpen":
        res = share.revoke_report_penalty(report_id, path=path)
        if not res:
            return {"ok": False, "text": "Báo cáo này không còn lượt phạt để gỡ."}
        tail = " Đã mở khoá đề xuất." if res.get("unlocked") else ""
        return {"ok": True, "text": f"↩️ Đã gỡ phạt báo cáo #{report_id} cho môi giới {res['broker_id']}:"
                                    f" còn {int(res['false_count'])} lượt phạt.{tail}"}
    if action == "pen":
        if not share.approve_listing_report_penalty(report_id, path=path):
            return {"ok": False, "text": "Báo cáo đã xử lý hoặc không thể phạt."}
        return {"ok": True, "text": "Đã phạt môi giới."}
    if action == "dismiss":
        with closing(connect(path)) as conn:
            share._migrate_listing_reports(conn)
            cur = conn.execute("UPDATE listing_reports SET reviewed = 1 WHERE id = ? AND reviewed = 0",
                               (report_id,))
            conn.commit()
            changed = cur.rowcount == 1
        if not changed:
            return {"ok": False, "text": "Báo cáo đã xử lý."}
        return {"ok": True, "text": "Đã bỏ qua báo cáo."}
    return {"ok": False, "text": "Lệnh không hợp lệ."}
