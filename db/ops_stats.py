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
        return {"text": "📭 Chưa có báo cáo nào từ trang giới thiệu căn.", "buttons": []}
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


# ------------------------------------------------------------------ OPSTHREAD: Cung (supply) and Cau (demand), read-only

_UNKNOWN_DISTRICT = "chưa rõ khu"
_RADAR_DEMAND_DEFAULT = "/var/lib/radar-export/demand_counts.json"
BUDGET_BUCKETS = ((6, "dưới 6 triệu"), (10, "6–10 triệu"), (15, "10–15 triệu"), (None, "từ 15 triệu"))


def _district_of(parsed_json):
    import json
    try:
        parsed = json.loads(parsed_json or "{}")
    except (TypeError, ValueError):
        return _UNKNOWN_DISTRICT
    value = parsed.get("district") if isinstance(parsed, dict) else None
    value = str(value).strip() if value else ""
    return value or _UNKNOWN_DISTRICT


def _ranked(counter, top):
    """[(name, n)] biggest first (ties by name), the tail past `top` folded into one ('khác', n) item."""
    items = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    head, tail = items[:top], items[top:]
    if tail:
        head.append(("khác", sum(n for _, n in tail)))
    return head


def supply_24h(now, path=None):
    """New listings of the last 24 hours (VN clock is the caller's), by district and by broker, new kho cards and
    the listings that expired / were removed / were marked rented. Missing table = zeros."""
    since, before = now - 86400, now - 2 * 86400
    out = {"new": 0, "prev": 0, "by_district": [], "by_broker": [], "kho_new": 0, "kho_cards": 0,
           "expired": 0, "deleted": 0, "rented": 0, "old_30d": 0}
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT l.id, l.broker_id, l.parsed, l.created_at, COALESCE(b.display_name, b.name, '') AS bname "
                "FROM tg_listings l LEFT JOIN brokers b ON b.user_id = l.broker_id "
                "WHERE l.status != 'deleted' AND l.broker_id > 0 AND l.created_at >= ?", (before,)).fetchall()
            old = conn.execute(
                "SELECT COUNT(*) FROM tg_listings WHERE status != 'deleted' AND broker_id > 0 AND created_at < ?",
                (now - 30 * 86400,)).fetchone()[0]
            events = conn.execute(
                "SELECT new_status, COUNT(DISTINCT listing_id) FROM tg_events WHERE created_at >= ? "
                "AND created_at < ? AND new_status IN ('expired', 'deleted', 'rented') GROUP BY new_status",
                (since, now + 1)).fetchall()
    except sqlite3.Error:
        return out
    districts, brokers, fresh = {}, {}, set()
    for row in rows:
        ts = row["created_at"] or 0
        if ts >= since:
            out["new"] += 1
            fresh.add(row["id"])
            name = _district_of(row["parsed"])
            districts[name] = districts.get(name, 0) + 1
            who = (row["bname"] or str(row["broker_id"])).strip()
            brokers[who] = brokers.get(who, 0) + 1
        else:
            out["prev"] += 1
    out["by_district"] = _ranked(districts, 4)
    out["by_broker"] = _ranked(brokers, 3)
    out["old_30d"] = int(old)
    for status, n in events:
        out[status] = int(n)
    try:
        from db import public_stock
        entries = public_stock.public_stock(path)
        out["kho_cards"] = len(entries)
        out["kho_new"] = sum(1 for e in entries if e.get("id") in fresh)
    except Exception:
        pass
    return out


def _budget_bucket(value):
    if value is None:
        return "chưa rõ ngân sách"
    try:
        million = float(value)
    except (TypeError, ValueError):
        return "chưa rõ ngân sách"
    if million <= 0:
        return "chưa rõ ngân sách"
    if million >= 100000:
        million /= 1_000_000
    for limit, label in BUDGET_BUCKETS:
        if limit is None or million < limit:
            return label


def radar_demand(path=None):
    """People counted by Radar in the last 24 hours, from the export file Radar writes (TrueNest only reads it).
    None when the file is absent or unreadable. Contract: .coord/demandhook-2026-11-29/spec.md."""
    import json
    import os
    target = path or os.environ.get("DEMAND_COUNTS_PATH", "").strip() or _RADAR_DEMAND_DEFAULT
    try:
        with open(target, encoding="utf-8") as f:
            data = json.load(f)
        window = data["windows"]["24h"]
        return {"people_total": int(window["people_total"]), "people_with_district": int(window["people_with_district"])}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def demand_24h(now, path=None):
    """Renter requests of the last 24 hours: matched (some broker answered with a listing) or not, and the
    biggest unmatched group (budget bucket + district)."""
    since = now - 86400
    out = {"new": 0, "matched": 0, "unmatched": 0, "by_district": [], "top_unmatched": None, "radar": radar_demand()}
    try:
        from db.renter import PLATFORM_BROKER_ID
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT r.id, c.district, c.budget_max, EXISTS (SELECT 1 FROM match_responses m WHERE m.request_id = r.id "
                "AND ((m.listing_id IS NOT NULL AND m.listing_id != '') OR m.listing_ids NOT IN ('[]', ''))) AS hit "
                "FROM match_requests r LEFT JOIN clients c ON c.id = r.client_id "
                "WHERE r.created_at >= ? AND r.broker_id = ?", (since, PLATFORM_BROKER_ID)).fetchall()
    except sqlite3.Error:
        return out
    districts, misses = {}, {}
    for row in rows:
        out["new"] += 1
        name = (row["district"] or "").strip() or _UNKNOWN_DISTRICT
        districts[name] = districts.get(name, 0) + 1
        if row["hit"]:
            out["matched"] += 1
        else:
            out["unmatched"] += 1
            key = (_budget_bucket(row["budget_max"]), name)
            misses[key] = misses.get(key, 0) + 1
    out["by_district"] = _ranked(districts, 4)
    if misses:
        (bucket, name), n = sorted(misses.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        out["top_unmatched"] = {"budget": bucket, "district": name, "n": n}
    return out