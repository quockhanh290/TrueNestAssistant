"""Read-only OPSACT AI/abuse signals and their shared actions."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing

import db
from ai import ai_budget
from core import config
from db import ai_budget_overrides as overrides
from db import settings, vntime
from db.core import connect


DAY = 86400


def _day(now):
    return vntime.from_ts(now).date().isoformat()


def _name(broker_id, path):
    broker = db.get_broker(broker_id, path=path) or {}
    return str(broker.get("display_name") or broker.get("username") or broker_id)


def _calls(conn, day, where="", args=()):
    try:
        return conn.execute(
            "SELECT id,actor_id,role,called_at,cost_usd,pool,share_token FROM ai_calls "
            "WHERE vn_day=? " + where + " ORDER BY called_at,id", (day,) + tuple(args)).fetchall()
    except Exception:
        return []


def _crossing(rows, threshold):
    spent = 0.0
    for row in rows:
        spent += float(row["cost_usd"] or 0)
        if spent >= threshold:
            return spent, float(row["called_at"])
    return None


def _top_user(rows, path):
    grouped = {}
    from db import gate
    for row in rows:
        actor = row["actor_id"]
        if not isinstance(actor, int) or actor <= 0 or config.is_admin(actor) or gate.is_unlimited(actor):
            continue
        count, cost = grouped.get(actor, (0, 0.0))
        grouped[actor] = (count + 1, cost + float(row["cost_usd"] or 0))
    if not grouped:
        return None, None, 0
    actor, (count, _) = min(grouped.items(), key=lambda item: (-item[1][0], -item[1][1], item[0]))
    return actor, _name(actor, path), count


def ai_spend(now, path=None):
    day = _day(now)
    budget = ai_budget.daily_budget_usd(now=now, path=path)
    with closing(connect(path)) as conn:
        rows = _calls(conn, day)
    crossed = _crossing(rows, 0.6 * budget)
    if crossed is None:
        return []
    spent, at = crossed
    local = vntime.from_ts(at)
    if local.hour >= 12:
        return []
    top_id, top, n = _top_user(rows, path)
    data = {"spent": spent, "budget": budget, "crossed_at": at, "top_id": top_id,
            "top": top, "n": n, "cap_raised": overrides.cap_raised(now=now, path=path)}
    return [{"key": f"ai_spend:{day}", "signal": "ai_spend", "target": day, "data": data}]


def ai_cap(now, path=None):
    day = _day(now)
    budget = ai_budget.daily_budget_usd(now=now, path=path)
    with closing(connect(path)) as conn:
        rows = _calls(conn, day)
    crossed = _crossing(rows, budget)
    if crossed is None:
        return []
    _, at = crossed
    data = {"budget": budget, "crossed_at": at,
            "cap_raised": overrides.cap_raised(now=now, path=path)}
    return [{"key": f"ai_cap:{day}", "signal": "ai_cap", "target": day, "data": data}]


def ai_new_broker(now, path=None):
    day = _day(now)
    personal = int(settings.get("AI_NEW_BROKER_DAILY_CAP", path=path))
    pool_cap = float(settings.get("AI_NEW_BROKER_DAILY_USD", path=path))
    try:
        rows = _new_broker_rows(day, now, path)
    except sqlite3.OperationalError:
        return []          # ai_calls / brokers / tg_listings not created yet: nothing to report
    if not rows:
        return []
    pool_hit = sum(float(r["cost"] or 0) for r in rows) >= pool_cap
    return _new_broker_items(rows, pool_hit, personal, day, now, path)


def _new_broker_rows(day, now, path):
    with closing(connect(path)) as conn:
        return conn.execute(
            "SELECT c.actor_id,COUNT(*) n,COALESCE(SUM(c.cost_usd),0) cost,b.created_at "
            "FROM ai_calls c JOIN brokers b ON b.user_id=c.actor_id "
            "WHERE c.vn_day=? AND c.pool='new' AND b.created_at>? "
            "AND NOT EXISTS (SELECT 1 FROM tg_listings l WHERE l.broker_id=b.user_id "
            "AND l.status NOT IN ('draft','pending_info')) GROUP BY c.actor_id,b.created_at",
            (day, now - 3 * DAY)).fetchall()


def _new_broker_items(rows, pool_hit, personal, day, now, path):
    chosen = ([min(rows, key=lambda r: (-int(r["n"]), -float(r["cost"] or 0), int(r["actor_id"])))]
              if pool_hit else [r for r in rows if int(r["n"]) >= personal])
    out = []
    for row in chosen:
        broker_id = int(row["actor_id"])
        data = {"broker_id": broker_id, "name": _name(broker_id, path), "n": int(row["n"]),
                "age": int((now - float(row["created_at"])) // DAY)}
        out.append({"key": f"ai_new_broker:{broker_id}:{day}", "signal": "ai_new_broker",
                    "target": str(broker_id), "data": data})
    return out


def ai_share(now, path=None):
    day = _day(now)
    cap = float(settings.get("AI_SHARE_DAILY_USD", path=path))
    with closing(connect(path)) as conn:
        rows = _calls(conn, day, "AND role='share'")
    spent = sum(float(r["cost_usd"] or 0) for r in rows)
    if spent < cap:
        return []
    totals = {}
    for row in rows:
        token = row["share_token"]
        if token:
            totals[token] = totals.get(token, 0.0) + float(row["cost_usd"] or 0)
    token = min(totals, key=lambda value: (-totals[value], value)) if totals else None
    data = {"spent": spent, "cap": cap, "share_token": token,
            "short": str(token)[:4] if token else None}
    return [{"key": f"ai_share:{day}", "signal": "ai_share", "target": day, "data": data}]


def spam_lock(now, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT s.* FROM spam_strikes s WHERE s.last_strike_at IS NOT NULL "
            "AND (s.banned=1 OR s.muted_until>?) AND NOT EXISTS ("
            "SELECT 1 FROM spam_events e WHERE e.broker_id=s.broker_id "
            "AND e.event_type='admin_lock' AND e.created_at>s.last_strike_at)", (now,)).fetchall()
    return [{"key": f"spam_lock:{r['broker_id']}:{int(r['last_strike_at'])}", "signal": "spam_lock",
             "target": str(r["broker_id"]), "data": {"broker_id": r["broker_id"],
             "name": _name(r["broker_id"], path), "strikes": r["strikes"], "banned": bool(r["banned"])}}
            for r in rows]


def report_fake(now, path=None):
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT p.report_id,p.reason,p.listing_id,r.broker_id,l.parsed,l.status AS listing_status FROM report_penalties p "
                "JOIN listing_reports r ON r.id=p.report_id LEFT JOIN tg_listings l ON l.id=p.listing_id "
                "WHERE p.applied_at IS NOT NULL AND p.revoked_at IS NULL").fetchall()
    except Exception:
        return []
    out = []
    for row in rows:
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        code = parsed.get("building_name") or parsed.get("district") or "Tin đăng"
        data = {"report_id": row["report_id"], "broker_id": row["broker_id"],
                "name": _name(row["broker_id"], path), "code": code,
                "listing_id": row["listing_id"], "listing_status": row["listing_status"],
                "reason": db.REPORT_REASON_VI.get(row["reason"], row["reason"])}
        out.append({"key": f"report_fake:{row['report_id']}", "signal": "report_fake",
                    "target": str(row["report_id"]), "data": data})
    return out


def _text_ai_spend(d):
    tail = (f"Nên làm: xem ai dùng nhiều nhất ({d['top']}: {d['n']} lượt)." if d.get("top")
            else "Nên làm: xem ai dùng nhiều nhất.")
    return (f"🤖 AI đã dùng {d['spent']:.2f}/{d['budget']:.2f} USD lúc {vntime.fmt(d['crossed_at'], '%H:%M')}.\n\n"
            "Nếu bỏ mặc: có thể chạm trần trong ngày, bot lùi về bộ đọc luật.\n\n" + tail)


def _text_ai_cap(d):
    return (f"⛔ AI chạm trần {d['budget']:.2f} USD lúc {vntime.fmt(d['crossed_at'], '%H:%M')}.\n\n"
            "Nếu bỏ mặc: mọi người dùng bộ đọc luật tới 0:00.\n\n"
            "Nên làm: nâng trần riêng hôm nay nếu là dùng thật.")


def _text_new(d):
    return (f"🆕 Tài khoản mới {d['name']} tạo {d['age']} ngày trước dùng {d['n']} lượt AI.\n\n"
            "Nếu bỏ mặc: tài khoản rác ăn ngân sách AI.\n\n"
            "Nên làm: khoá AI nếu không phải môi giới thật.")


def _text_share(d):
    return (f"🌐 Dịch trang khách dùng {d['spent']:.2f}/{d['cap']:.2f} USD hôm nay.\n\n"
            "Nếu bỏ mặc: khách nước ngoài thấy bản tiếng Việt.\n\n"
            "Nên làm: tắt dịch link dùng nhiều nhất.")


def _text_spam(d):
    return (f"🚫 {d['name']} bị khoá tự động ({d['strikes']} lần).\n\n"
            "Nếu bỏ mặc: khoá nhầm thì môi giới thật không làm việc được.\n\n"
            "Nên làm: xem rồi gỡ nếu nhầm.")


def _text_report(d):
    return (f"🏚️ Căn {d['code']} của {d['name']} bị báo ảo ({d['reason']}).\n\n"
            "Nếu bỏ mặc: khách gặp căn ảo, hoặc môi giới bị phạt oan.\n\n"
            "Nên làm: xem rồi hủy phạt hoặc ẩn căn.")


def _labels_spend(d):
    out = []
    if d.get("top_id") is not None:
        out.append((f"Khoá AI {d['top']} tới 0:00", "ai_lock"))
    if not d.get("cap_raised"):
        out.append(("Nâng trần hôm nay", "cap_up"))
    return out


def _labels_cap(d):
    return [] if d.get("cap_raised") else [("Nâng trần hôm nay", "cap_up")]


def _labels_new(d):
    return [("Khoá AI tới 0:00", "ai_lock")]


def _labels_share(d):
    return [(f"Tắt dịch link {d['short']}…", "share_off")] if d.get("share_token") else []


def _labels_spam(d):
    out = [("Gỡ khoá", "unlock")]
    if not d.get("banned"):
        out.append(("Khoá tài khoản", "lock"))
    return out


def _labels_report(d):
    return [("Hủy phạt", "revoke")]


def _ai_lock(d, actor, now, path):
    broker_id = d.get("top_id") or d.get("broker_id")
    result = overrides.lock_ai(broker_id, actor, now=now, path=path)
    result["text"] = f"Đã khoá AI {_name(broker_id, path)} tới 0:00"
    return result


def _ai_unlock(d, actor, now, path):
    broker_id = d.get("top_id") or d.get("broker_id")
    result = overrides.unlock_ai(broker_id, actor, now=now, path=path)
    result["text"] = f"Đã gỡ khoá AI {_name(broker_id, path)}"
    return result


def _cap_up(d, actor, now, path):
    result = overrides.raise_cap(actor, now=now, path=path)
    result["text"] = f"Đã nâng trần hôm nay lên {result.get('budget', 0):.2f} USD"
    return result


def _share_off(d, actor, now, path):
    result = overrides.disable_share(d.get("share_token"), actor, now=now, path=path)
    result["text"] = f"Đã tắt dịch link {d.get('short')}…"
    return result


def _share_on(d, actor, now, path):
    result = overrides.enable_share(d.get("share_token"), actor, now=now, path=path)
    result["text"] = f"Đã bật lại dịch link {d.get('short')}…"
    return result


def _account_lock(d, actor, now, path):
    from db import spam
    result = spam.admin_lock(d["broker_id"], actor, now=now, path=path)
    result["text"] = f"Đã khoá tài khoản {d['name']}"
    return result


def _account_unlock(d, actor, now, path):
    from db import spam
    result = spam.admin_unlock(d["broker_id"], actor, now=now, path=path)
    result["text"] = f"Đã gỡ khoá {d['name']}"
    return result


def _revoke(d, actor, now, path):
    result = db.revoke_report_penalty(d["report_id"], path=path)
    return {"ok": bool(result), "kind": "ok" if result else "already", "text": "Đã hủy phạt"}


READERS = (ai_spend, ai_cap, ai_new_broker, ai_share, spam_lock, report_fake)
TEXTS = {"ai_spend": _text_ai_spend, "ai_cap": _text_ai_cap, "ai_new_broker": _text_new,
         "ai_share": _text_share, "spam_lock": _text_spam, "report_fake": _text_report}
LABELS = {"ai_spend": _labels_spend, "ai_cap": _labels_cap, "ai_new_broker": _labels_new,
          "ai_share": _labels_share, "spam_lock": _labels_spam, "report_fake": _labels_report}
ACTIONS = {
    ("ai_spend", "ai_lock"): {"run": _ai_lock, "confirm": False, "sent": True, "undo": "ai_unlock", "undo_label": "Gỡ khoá AI"},
    ("ai_spend", "ai_unlock"): {"run": _ai_unlock, "undo_of": "ai_lock"},
    ("ai_spend", "cap_up"): {"run": _cap_up, "confirm": True, "undo": None, "undo_label": None},
    ("ai_cap", "cap_up"): {"run": _cap_up, "confirm": True, "undo": None, "undo_label": None},
    ("ai_new_broker", "ai_lock"): {"run": _ai_lock, "confirm": False, "sent": True, "undo": "ai_unlock", "undo_label": "Gỡ khoá AI"},
    ("ai_new_broker", "ai_unlock"): {"run": _ai_unlock, "undo_of": "ai_lock"},
    ("ai_share", "share_off"): {"run": _share_off, "confirm": False, "undo": "share_on", "undo_label": "Bật lại dịch link"},
    ("ai_share", "share_on"): {"run": _share_on, "undo_of": "share_off"},
    ("spam_lock", "unlock"): {"run": _account_unlock, "confirm": True, "undo": None, "undo_label": None,
                                "undo_of": "lock"},
    ("spam_lock", "lock"): {"run": _account_lock, "confirm": True, "undo": "unlock", "undo_label": "Gỡ khoá"},
    ("report_fake", "revoke"): {"run": _revoke, "confirm": True, "undo": None, "undo_label": None},
}
