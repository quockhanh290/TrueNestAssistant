"""Read-only OPSACT money signals."""
import math
from contextlib import closing

import db
from db import premium
from db.core import connect

DAY = 86400
PAID_TIERS = ("premium", "pro", "max")


def _name(broker_id, path):
    broker = db.get_broker(broker_id, path=path) or {}
    return str(broker.get("display_name") or broker.get("username") or broker_id)


def bill_wait(now, path=None):
    groups, member_ids = db.waiting_bill_groups(now - DAY, path=path)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id, broker_id, bill_sent_at, fee_vnd FROM deals "
            "WHERE paid=0 AND bill_sent_at IS NOT NULL AND bill_sent_at<=?",
            (now - DAY,)).fetchall()
    singles = [{"key": f"bill_wait:{r['id']}:{int(r['bill_sent_at'])}", "signal": "bill_wait",
             "target": str(r["id"]), "data": {"deal_id": r["id"], "broker_id": r["broker_id"],
             "bill_sent_at": r["bill_sent_at"], "fee": r["fee_vnd"] or 0,
             "hours": int((now - r["bill_sent_at"]) // 3600), "name": _name(r["broker_id"], path)}}
            for r in rows if r["id"] not in member_ids]
    grouped = [{"key": f"bill_wait:{r['id']}:{int(r['sent_at'])}", "signal": "bill_wait",
                "target": str(r["id"]), "data": {"deal_id": r["id"], "broker_id": r["broker_id"],
                "bill_sent_at": r["sent_at"], "fee": r["fee"],
                "hours": int((now - r["sent_at"]) // 3600), "name": _name(r["broker_id"], path)}}
               for r in groups]
    return singles + grouped


def premium_wait(now, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id, broker_id, tier_requested, created_at FROM premium_requests "
            "WHERE status='pending' AND created_at<=?", (now - DAY,)).fetchall()
    return [{"key": f"premium_wait:{r['id']}", "signal": "premium_wait", "target": str(r["id"]),
             "data": {"request_id": r["id"], "broker_id": r["broker_id"],
             "tier_requested": r["tier_requested"], "created_at": r["created_at"],
             "hours": int((now - r["created_at"]) // 3600), "name": _name(r["broker_id"], path)}}
            for r in rows]


def premium_due(now, path=None):
    if premium.premium_expiry_suppressed(path=path):
        return []
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT user_id, tier_expires_at FROM brokers WHERE tier IN ('premium','pro','max') "
            "AND user_id > 0 AND tier_expires_at>? AND tier_expires_at<=?", (now, now + 3 * DAY)).fetchall()
    return [{"key": f"premium_due:{r['user_id']}:{int(r['tier_expires_at'])}", "signal": "premium_due",
             "target": str(r["user_id"]), "data": {"broker_id": r["user_id"],
             "expires_at": r["tier_expires_at"], "days": int(math.ceil((r["tier_expires_at"] - now) / DAY)),
             "name": _name(r["user_id"], path)}} for r in rows]


def fee_overdue(now, path=None):
    if premium.premium_expiry_suppressed(path=path):
        return []
    with closing(connect(path)) as conn:
        brokers = [r[0] for r in conn.execute("SELECT user_id FROM brokers WHERE user_id > 0").fetchall()]
    out = []
    for broker_id in brokers:
        debts = [dict(r) for r in db.unpaid_deals(broker_id, path=path)
                 if r.get("bill_sent_at") is None and (r.get("fee_vnd") or 0) > 0]
        if not debts:
            continue
        debts.sort(key=lambda r: (r.get("closed_at") or now, str(r.get("id"))))
        days = int((now - debts[0]["closed_at"]) // DAY)
        mark = 30 if days >= 30 else 7 if days >= 7 else None
        if mark is None:
            continue
        oldest = debts[0]["id"]
        out.append({"key": f"fee_overdue:{broker_id}:{oldest}:{mark}", "signal": "fee_overdue",
                    "target": str(broker_id), "data": {"broker_id": broker_id, "oldest_deal_id": oldest,
                    "mark": mark, "amount": sum(r.get("fee_vnd") or 0 for r in debts),
                    "days": days, "count": len(debts), "name": _name(broker_id, path)}})
    return out


READERS = (bill_wait, premium_wait, premium_due, fee_overdue)
