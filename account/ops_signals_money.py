"""Read-only OPSACT money signals."""
import math
from contextlib import closing

import db
from account import admin_billing
from db import deals as deals_mod
from db import premium
from db import vntime
from db.brokers import broker_pronoun
from db.core import connect
from db.money import format_vnd_full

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
    from db.deal_source import fee_enforced
    if not fee_enforced(path):
        return []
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
        # closed_at tie (deals are dated by day): the deal recorded first (rowid) is the oldest, never the random
        # uuid in deals.id -- else a same-day deal added later could take over the alert key and the open alert
        # would turn stale (R2REMIND 02/12). unpaid_deals() keeps its id order (OPSACT2C bill list).
        with closing(connect(path)) as conn:
            order = dict(conn.execute("SELECT id, rowid FROM deals WHERE broker_id=?", (broker_id,)).fetchall())
        debts.sort(key=lambda r: (r.get("closed_at") or now, order.get(r.get("id"), 0)))
        days = int((now - debts[0]["closed_at"]) // DAY)
        grace = deals_mod.debt_grace_days(path)       # ADMINSETTINGS DEBT_GRACE_DAYS (was a fixed 7)
        mark = 30 if days >= max(30, grace + 1) else grace if days >= grace else None
        if mark is None:
            continue
        oldest = debts[0]["id"]
        out.append({"key": f"fee_overdue:{broker_id}:{oldest}:{mark}", "signal": "fee_overdue",
                    "target": str(broker_id), "data": {"broker_id": broker_id, "oldest_deal_id": oldest,
                    "mark": mark, "amount": sum(r.get("fee_vnd") or 0 for r in debts),
                    "days": days, "count": len(debts), "name": _name(broker_id, path)}})
    return out


READERS = (bill_wait, premium_wait, premium_due, fee_overdue)


def _text_bill(d):
    return (f"🧾 Bill của {d['name']} đã chờ {d['hours']} giờ, số phí {format_vnd_full(d['fee'])}.\n\n"
            "Nếu bỏ mặc: môi giới đã chuyển tiền nhưng vẫn bị tính còn nợ.\n\n"
            "Nên làm: đối chiếu tài khoản rồi xác nhận hoặc từ chối bill.")


def _text_premium_wait(d):
    return (f"💎 {d['name']} xin Premium đã chờ {d['hours']} giờ.\n\n"
            "Nếu bỏ mặc: môi giới đã trả tiền nhưng chưa được dùng gói.\n\n"
            "Nên làm: đối chiếu tiền rồi duyệt hoặc từ chối.")


def _text_premium_due(d):
    return (f"⏳ Premium của {d['name']} còn {d['days']} ngày, hết hạn {vntime.fmt(d['expires_at'])}.\n\n"
            "Nếu bỏ mặc: tài khoản về gói Free, mất một khoản gia hạn.\n\n"
            "Nên làm: nhắc gia hạn.")


def _text_fee(d):
    return (f"💰 {d['name']} còn nợ {format_vnd_full(d['amount'])} phí TrueNest, khoản cũ nhất "
            f"{d['days']} ngày ({d['count']} deal).\n\n"
            "Nếu bỏ mặc: khoản phí càng cũ càng khó thu.\n\n"
            "Nên làm: nhắc gửi bill chuyển khoản.")


def _labels_bill(_data):
    return [("Đã nhận tiền", "confirm"), ("Chưa thấy tiền", "reject")]


def _labels_premium_wait(_data):
    return [("Duyệt", "approve"), ("Từ chối", "reject")]


def _labels_premium_due(_data):
    return [("Nhắc gia hạn", "remind")]


def _labels_fee(_data):
    from db import admin_brokers
    return [("Nhắc trả phí", "remind")] + admin_brokers.view_button(_data)


def _confirm_bill(d, actor, now, path):
    return admin_billing.confirm_bill(d["deal_id"], path=path, expected_sent_at=d["bill_sent_at"])


def _reject_bill(d, actor, now, path):
    return admin_billing.reject_bill(d["deal_id"], path=path, expected_sent_at=d["bill_sent_at"])


def _approve_premium(d, actor, now, path):
    return admin_billing.approve_premium(d["broker_id"], d["tier_requested"], path=path,
                                         request_id=d["request_id"])


def _reject_premium(d, actor, now, path):
    return admin_billing.reject_premium(d["broker_id"], path=path, request_id=d["request_id"])


def _reminder(d, button, path):
    pn = broker_pronoun(d["broker_id"], path=path)
    cap = pn[:1].upper() + pn[1:]
    if button:
        text = (f"{cap} ơi, gói Premium của {pn} hết hạn ngày {vntime.fmt(d['expires_at'])} ạ.\n"
                f"{cap} gia hạn trước ngày đó để không bị gián đoạn nhé.")
    else:
        text = (f"{cap} ơi, {pn} còn {format_vnd_full(d['amount'])} phí TrueNest chưa thanh toán, "
                f"khoản cũ nhất đã {d['days']} ngày ạ.\n"
                f"{cap} up bill chuyển khoản vào chat riêng với em giúp em nhé.")
    payload = {"broker_id": d["broker_id"], "text": text, "parse_mode": None}
    if not button:
        # DEBTGATE C18: with a fee past the 7-day mark the reminder says new posts are held and opens /v3/pay.
        from account import debt_text
        debt = db.overdue_fees(d["broker_id"], path=path)
        if debt["count"]:
            text = debt_text.reminder_text(d["broker_id"], debt)
            payload = {"broker_id": d["broker_id"], "text": text, "parse_mode": None,
                       "reply_markup": debt_text.pay_markup_dict("Thanh toán phí")}
    if button:
        payload["button"] = "premium_plans"
    return {"ok": True, "kind": "remind", "text": "Đã xếp gửi", "notice": payload,
            "confirm_text": text}


def _remind_premium(d, actor, now, path):
    return _reminder(d, True, path)


def _remind_fee(d, actor, now, path):
    return _reminder(d, False, path)


TEXTS = {"bill_wait": _text_bill, "premium_wait": _text_premium_wait,
         "premium_due": _text_premium_due, "fee_overdue": _text_fee}
LABELS = {"bill_wait": _labels_bill, "premium_wait": _labels_premium_wait,
          "premium_due": _labels_premium_due, "fee_overdue": _labels_fee}
ACTIONS = {
    ("bill_wait", "confirm"): {"run": _confirm_bill, "confirm": True, "undo": None, "undo_label": None},
    ("bill_wait", "reject"): {"run": _reject_bill, "confirm": True, "undo": None, "undo_label": None},
    ("premium_wait", "approve"): {"run": _approve_premium, "confirm": True, "undo": None, "undo_label": None},
    ("premium_wait", "reject"): {"run": _reject_premium, "confirm": True, "undo": None, "undo_label": None},
    ("premium_due", "remind"): {"run": _remind_premium, "confirm": True, "undo": None, "undo_label": None},
    ("fee_overdue", "remind"): {"run": _remind_fee, "confirm": True, "undo": None, "undo_label": None},
}
