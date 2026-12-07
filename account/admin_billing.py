"""Admin billing rules shared by the broker bot (kept one week) and the ops bot CLI (OPSBOT2b, spec 15.2).

One rule for both doors: bill confirm/reject, Premium approve/reject, pending list, deal audit text.
Never imports telegram, core.utils or webapp. Action functions do not send anything: they return
{"ok", "kind", "text", "notice"} where `notice` (a message for the broker) is set ONLY by the call that won the
atomic UPDATE, so a double tap or two processes at once cannot tell the broker twice.
"""
from __future__ import annotations

import time
import re
from contextlib import closing

import db
from db import vntime
from db.brokers import TIER_ALIASES, broker_pronoun
from db.core import _now, connect

DEALLOG_DAYS = 7
_LEGACY_LABEL = "Premium"
_BILL_TOKEN_RE = re.compile(r"^[0-9a-z]{1,10}$")


def _result(ok, kind, text, notice=None):
    return {"ok": ok, "kind": kind, "text": text, "notice": notice}


def _cap(word):
    return word[:1].upper() + word[1:]


def _notice(broker_id, text, parse_mode=None):
    return {"broker_id": broker_id, "text": text, "parse_mode": parse_mode}


# ---------------------------------------------------------------- bills

def bill_sent_now():
    return int(_now() * 1000) / 1000


def bill_token(sent_at):
    """Return the compact base-36 mark for one bill send time."""
    value = round(sent_at * 1000)
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while value:
        value, digit = divmod(value, 36)
        out = chars[digit] + out
    return out or "0"


def decide_bill(action, deal_id, token=None, path=None):
    """Decide only the bill send identified by *token*."""
    if str(deal_id).startswith("credit:"):
        raw_id = str(deal_id)[7:]
        if not raw_id.isdigit():
            return _result(False, "not_found", "Yêu cầu nạp này không còn nữa.")
        from account import sponsor_topup
        return sponsor_topup.decide(action, int(raw_id), token, path=path)
    if str(deal_id).startswith("many:"):
        group = db.get_bill_group(deal_id, path=path)
        if not group:
            return _result(False, "not_found", "Deal này không còn nữa.")
        sent_at = group["sent_at"]
        if not isinstance(token, str) or not _BILL_TOKEN_RE.fullmatch(token) \
                or token != bill_token(sent_at):
            return _result(False, "changed", "Bill này đã thay đổi.")
        fn = confirm_bill if action == "confirm" else reject_bill
        return fn(deal_id, path=path, expected_sent_at=sent_at)
    deal = db.get_deal(deal_id, path=path)
    if not deal:
        return _result(False, "not_found", "Deal này không còn nữa.")
    if deal.get("paid"):
        text = "Deal này đã xác nhận thanh toán rồi." if action == "confirm" \
            else "Deal này đã xác nhận thanh toán rồi, không từ chối được."
        return _result(False, "already_paid", text)
    sent_at = deal.get("bill_sent_at")
    if sent_at is None:
        return _result(False, "already_rejected", "Bill này đã xử lý rồi.")
    if not isinstance(token, str) or not _BILL_TOKEN_RE.fullmatch(token) \
            or token != bill_token(sent_at):
        return _result(False, "changed", "Bill này đã thay đổi.")
    fn = confirm_bill if action == "confirm" else reject_bill
    result = fn(deal_id, path=path, expected_sent_at=sent_at)
    if result["kind"] != "changed":
        return result
    current = db.get_deal(deal_id, path=path)
    if not current:
        return _result(False, "not_found", "Deal này không còn nữa.")
    if current.get("paid"):
        text = "Deal này đã xác nhận thanh toán rồi." if action == "confirm" \
            else "Deal này đã xác nhận thanh toán rồi, không từ chối được."
        return _result(False, "already_paid", text)
    if current.get("bill_sent_at") is None:
        return _result(False, "already_rejected", "Bill này đã xử lý rồi.")
    return result

def _held_drafts_markup(held):
    """DEBTGATE: one row per held draft, "Lưu tin" (cfm:save:<id>) + "Sửa" (cfm:edit:<id>), as a Telegram JSON dict."""
    return {"inline_keyboard": [
        [{"text": "Lưu tin" if len(held) == 1 else f"Lưu tin {i}", "callback_data": f"cfm:save:{lid}"},
         {"text": "Sửa", "callback_data": f"cfm:edit:{lid}"}]
        for i, lid in enumerate(held, 1)]}


def _confirmed_notice(broker_id, path):
    """DEBTGATE (Khanh 01/12/2026): with drafts held by the publish gate the notice is C15 and re-shows them with
    their Luu button (never posts by itself); otherwise the old text."""
    from db import debtgate
    from account import debt_text
    held = debtgate.held_listing_ids(broker_id, path=path)
    if held:
        for lid in held:
            debtgate.release(lid, path=path)
        notice = _notice(broker_id, debt_text.approved_text(broker_id))
        notice["reply_markup"] = _held_drafts_markup(held)
        return notice
    pn = broker_pronoun(broker_id, path=path)
    middle = "" if db.unpaid_deals(broker_id, path=path) else "Công nợ đã được xóa. "
    return _notice(
        broker_id,
        f"✅ Đã xác nhận thanh toán, cảm ơn {pn}!\n{middle}{_cap(pn)} tiếp tục nhé 🎉")


def _rejected_notice(broker_id, path, old_text):
    """DEBTGATE: a broker still blocked by overdue fees (or holding a gated draft) gets C16 + the pay button."""
    from db import debtgate
    from account import debt_text
    if db.overdue_fees(broker_id, path=path)["count"] or debtgate.held_listing_ids(broker_id, path=path):
        notice = _notice(broker_id, debt_text.rejected_text(broker_id))
        notice["reply_markup"] = debt_text.pay_markup_dict()
        return notice
    return _notice(broker_id, old_text)


def _group_refusal(action, state):
    if state == "not_found":
        return _result(False, "not_found", "Deal này không còn nữa.")
    if state == "confirmed":
        text = "Deal này đã xác nhận thanh toán rồi." if action == "confirm" \
            else "Deal này đã xác nhận thanh toán rồi, không từ chối được."
        return _result(False, "already_paid", text)
    if state == "rejected":
        return _result(False, "already_rejected", "Bill này đã xử lý rồi.")
    return _result(False, "changed", "Bill này đã thay đổi.")


def _group_result(action, group_id, expected_sent_at, path):
    result = db.decide_bill_group(action, group_id, expected_sent_at=expected_sent_at, path=path)
    state = result["state"]
    broker_id = result.get("broker_id")
    if not result.get("decided_now"):
        return _group_refusal(action, state)
    if state == "confirmed":
        return _result(True, "confirmed", "Đã xác nhận nhận tiền.", _confirmed_notice(broker_id, path))
    pn = broker_pronoun(broker_id, path=path)
    return _result(True, "rejected", "Đã báo môi giới kiểm tra lại.", _rejected_notice(
        broker_id, path,
        f"{_cap(pn)} kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\n"
        f"{_cap(pn)} up lại bill giúp em 📸"))


def confirm_bill(deal_id, path=None, expected_sent_at=None):
    if str(deal_id).startswith("many:"):
        return _group_result("confirm", deal_id, expected_sent_at, path)
    deal = db.get_deal(deal_id, path=path)
    if not deal:
        return _result(False, "not_found", "Deal này không còn nữa.")
    if db.open_bill_group_for_deal(deal_id, path=path):
        return _result(False, "changed", "Bill này đã thay đổi.")
    # mark_deal_paid is one `UPDATE ... WHERE paid = 0`: only one caller sees rowcount 1.
    if not db.mark_deal_paid(deal_id, path=path, expected_sent_at=expected_sent_at):
        again = db.get_deal(deal_id, path=path)
        if db.open_bill_group_for_deal(deal_id, path=path):
            return _result(False, "changed", "Bill này đã thay đổi.")
        if expected_sent_at is not None and not again:
            return _result(False, "not_found", "Deal này không còn nữa.")
        if expected_sent_at is not None:
            if again.get("paid"):
                return _result(False, "already_paid", "Deal này đã xác nhận thanh toán rồi.")
            return _result(False, "changed", "Bill này đã thay đổi.")
        return _result(False, "already_paid", "Deal này đã xác nhận thanh toán rồi.")
    return _result(True, "confirmed", "Đã xác nhận nhận tiền.",
                   _confirmed_notice(deal["broker_id"], path))


def _record_single_rejection(path, deal):
    """DEBTGATE spec 2: a rejected one-deal bill leaves the same trace as a rejected group (a bill_groups row with
    status 'rejected'), so GET /api/pay can say "Bill chưa được duyệt". Inert for every open-group reader."""
    import secrets
    from db import bill_groups
    try:
        with closing(connect(path)) as conn:
            conn.executescript(bill_groups._SCHEMA)
            gid = "one:" + secrets.token_hex(6)
            now = _now()
            conn.execute("INSERT INTO bill_groups (id, broker_id, sent_at, status, created_at) VALUES (?, ?, ?, 'rejected', ?)",
                         (gid, deal["broker_id"], deal.get("bill_sent_at") or now, now))
            conn.execute("INSERT INTO bill_group_deals (group_id, deal_id) VALUES (?, ?)", (gid, deal["id"]))
            conn.commit()
    except Exception:
        pass   # the trace is optional: the rejection itself already stands


def reject_bill(deal_id, path=None, expected_sent_at=None):
    if str(deal_id).startswith("many:"):
        return _group_result("reject", deal_id, expected_sent_at, path)
    deal = db.get_deal(deal_id, path=path)
    if not deal:
        return _result(False, "not_found", "Deal này không còn nữa.")
    if deal.get("paid"):
        return _result(False, "already_paid", "Deal này đã xác nhận thanh toán rồi, không từ chối được.")
    with closing(connect(path)) as conn:
        sent_guard = "" if expected_sent_at is None else " AND bill_sent_at = ?"
        args = [_now(), deal_id]
        if expected_sent_at is not None:
            args.append(expected_sent_at)
        cur = conn.execute(
            "UPDATE deals SET bill_sent_at = NULL, updated_at = ? "
            "WHERE id = ? AND paid = 0 AND bill_sent_at IS NOT NULL" + sent_guard,
            args)
        won = cur.rowcount == 1
        grouped = False
        if won and db.open_bill_group_for_deal(deal_id, conn=conn):
            conn.rollback()
            won = False
            grouped = True
        else:
            conn.commit()
            if won:
                _record_single_rejection(path, deal)
    if not won:
        if grouped:
            return _result(False, "changed", "Bill này đã thay đổi.")
        again = db.get_deal(deal_id, path=path)
        if expected_sent_at is not None and not again:
            return _result(False, "not_found", "Deal này không còn nữa.")
        again = again or {}
        if again.get("paid"):
            return _result(False, "already_paid", "Deal này đã xác nhận thanh toán rồi, không từ chối được.")
        if expected_sent_at is not None:
            return _result(False, "changed", "Bill này đã thay đổi.")
        return _result(False, "already_rejected", "Bill này đã xử lý rồi.")
    pn = broker_pronoun(deal["broker_id"], path=path)
    return _result(True, "rejected", "Đã báo môi giới kiểm tra lại.", _rejected_notice(
        deal["broker_id"], path,
        f"{_cap(pn)} kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\n{_cap(pn)} up lại bill giúp em 📸"))


# ---------------------------------------------------------------- Premium

def _date(ts):
    return vntime.fmt(ts) if ts else "không giới hạn"


def _days_vi(d):
    return f"{d:.1f}".replace(".", ",")


def _conversion_line(decided, tier):
    credit = decided.get("converted_credit_days") or 0.0
    if credit <= 0:
        return ""
    left = decided.get("converted_days_left") or 0.0
    old = decided.get("converted_from_tier") or ""
    old_name = _LEGACY_LABEL if old in TIER_ALIASES or old == "premium" else old
    prices = {t: f"{db.tier_price_vnd(t) // 1000}k" for t in db.TIER_PRICE_VND}
    return (f"{_days_vi(left)} ngày {old_name} còn lại được quy đổi thành {_days_vi(credit)} ngày Premium"
            f" (theo giá {prices.get(old)} / {prices.get(tier)}), cộng thêm vào 30 ngày.")


def _granted(target_id, exp, conv, path):
    pn = broker_pronoun(target_id, path=path)
    text = f"Đã kích hoạt Premium 💎 cho {target_id} (hết hạn {_date(exp)}) ✅" + (f"\n{conv}" if conv else "")
    notice = _notice(
        target_id,
        f"🎉 Gói <b>Premium 💎</b> của {pn} đã được kích hoạt!\n" + (f"{conv}\n" if conv else "")
        + f"Dùng tới {_date(exp)}. Dùng /premium để xem chi tiết nhé 😊", "HTML")
    return _result(True, "approved", text, notice)


def approve_premium(target_id, tier_word="premium", path=None, request_id=None):
    tier = TIER_ALIASES.get(str(tier_word).lower(), str(tier_word).lower())
    if tier != "premium":
        return _result(False, "bad_tier", "Gói phải là Premium.")
    broker = db.get_broker(target_id, path=path)
    if not broker:
        return _result(False, "no_broker", "Không tìm thấy broker này.")
    if request_id is None:
        req = db.get_pending_premium_request(target_id, path=path)
    else:
        req = next((row for row in db.list_pending_premium_requests(path=path)
                    if row.get("id") == request_id), None)
        if not req or req.get("broker_id") != target_id or req.get("status") != "pending":
            return _result(False, "changed", "Yêu cầu Premium này đã thay đổi.")
    if req:
        # The pending -> approved flip is atomic in the DB; only the winner grants the tier.
        decided = db.decide_premium_request(req["id"], True, tier=tier, days=30, path=path)
        if not (decided or {}).get("decided_now"):
            return _result(False, "changed" if request_id is not None else "already_decided",
                           "Yêu cầu này đã được xử lý rồi.")
        return _granted(target_id, decided.get("expires_at"), _conversion_line(decided, tier), path)
    if db.get_tier(target_id, path=path) == "premium":
        exp = (db.get_broker(target_id, path=path) or {}).get("tier_expires_at")
        return _result(False, "already_active",
                       f"Môi giới này đang dùng Premium tới {_date(exp)}, không cộng thêm.")
    exp = db.set_tier(target_id, tier, days=30, path=path)
    return _granted(target_id, exp, "", path)


def reject_premium(target_id, path=None, request_id=None):
    if not db.get_broker(target_id, path=path):
        return _result(False, "no_broker", "Không tìm thấy broker này.")
    if request_id is None:
        req = db.get_pending_premium_request(target_id, path=path)
    else:
        req = next((row for row in db.list_pending_premium_requests(path=path)
                    if row.get("id") == request_id), None)
        if not req or req.get("broker_id") != target_id or req.get("status") != "pending":
            return _result(False, "changed", "Yêu cầu Premium này đã thay đổi.")
    if not req:
        return _result(False, "no_request", "Môi giới này không có yêu cầu Premium nào đang chờ.")
    decided = db.decide_premium_request(req["id"], False, path=path)
    if not (decided or {}).get("decided_now"):
        return _result(False, "changed" if request_id is not None else "already_decided",
                       "Yêu cầu này đã được xử lý rồi.")
    pn = broker_pronoun(target_id, path=path)
    return _result(True, "rejected", f"Đã từ chối yêu cầu Premium của {target_id}.", _notice(
        target_id,
        f"{_cap(pn)} ơi, em chưa xác nhận được chuyển khoản cho gói Premium 💎. "
        f"{_cap(pn)} kiểm tra lại giúp em, hoặc gửi lại yêu cầu bằng /premium nhé."))


def pending_premium_text(path=None):
    pending = db.list_pending_premium_requests(path=path)
    if not pending:
        return "Không có yêu cầu Premium nào đang chờ.\nCú pháp: /approve <telegram_id> premium"
    lines = ["⏳ Yêu cầu Premium đang chờ:"]
    for r in pending[:10]:
        broker = db.get_broker(r["broker_id"], path=path) or {}
        name = broker.get("display_name") or broker.get("username") or ""
        head = f"• {r['broker_id']} {name}".rstrip()
        lines.append(f"{head} — /approve {r['broker_id']} premium · /reject {r['broker_id']}")
    return "\n".join(lines)


# ---------------------------------------------------------------- deal audit

def deallog_text(now=None, path=None):
    now = time.time() if now is None else now
    rows = db.audit_for_admin(now - DEALLOG_DAYS * 86400, path=path)
    if not rows:
        return "📭 7 ngày qua chưa có sửa hoặc xóa deal."
    groups = {}
    for row in rows:
        groups.setdefault(row["broker_id"], []).append(row)
    lines = ["📒 Nhật ký deal — 7 ngày"]
    for broker_id, entries in groups.items():
        broker = db.get_broker(broker_id, path=path) or {}
        name = str(broker.get("display_name") or broker.get("username") or broker_id)
        edits = sum(r["action"] == "edit" for r in entries)
        deletes = sum(r["action"] == "delete" for r in entries)
        delta = sum((r["fee_new"] or 0) - (r["fee_old"] or 0) for r in entries)
        lines.append(f"\n👤 {name}: {edits} sửa, {deletes} xóa, chênh phí {delta:+,}đ")
        for r in entries[:10]:
            action = "ĐÃ XOÁ" if r["action"] == "delete" else f"{r['field']}: {r['old_value']} → {r['new_value']}"
            lines.append(f"• {vntime.fmt(r['at'], '%H:%M %d/%m')} — {action}")
    return "\n".join(lines)[:4000]
