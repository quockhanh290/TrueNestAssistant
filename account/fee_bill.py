"""Shared platform-fee bill rules for the broker bot and web app."""
from __future__ import annotations

import html
import os
import re

import db
from account import admin_billing
from db import vntime
from db.brokers import broker_pronoun
from db.deal_source import deal_fee_vnd
from db.money import format_vnd
from tgkit import admin_notify


_ENV_NAME = re.compile(r"^[a-z][a-z0-9]{0,20}$")


def _deal_label(deal):
    """Build the existing broker-facing deal label without importing Telegram."""
    name = deal.get("client_name") or "Khách"
    listing_id = deal.get("listing_id")
    if not listing_id:
        return name
    try:
        listing = db.get_listing(listing_id)
    except Exception:
        listing = None
    if not listing:
        return name
    from db.listing_rules import listing_display_name
    return f"{name} - {listing_display_name(listing.get('parsed') or {})}"


def bill_caption(broker_id, deal, *, deal_label_fn=None):
    """Return the single HTML caption used for a fee bill from either door."""
    broker = db.get_broker(broker_id) or {}
    broker_name = (broker.get("display_name") or broker.get("username")
                   or f"ID {broker_id}")
    closed_at = deal.get("closed_at")
    closed_date = vntime.fmt(closed_at, "%d/%m/%Y") if closed_at else "?"
    label = (deal_label_fn or _deal_label)(deal)
    return (
        f"💰 Broker <b>{html.escape(str(broker_name))}</b> vừa up bill chuyển khoản!\n\n"
        f"💵 Số tiền: <b>{format_vnd(deal_fee_vnd(deal)) or '?'}</b>\n"
        f"📝 Deal: {html.escape(str(label))}\n"
        f"📅 Ngày chốt: {closed_date}\n\n"
        f"{broker_pronoun(admin_notify.admin_id()).capitalize()} check tài khoản giúp em nhé 👇"
    )


def bill_refusal(deal):
    """Return the first shared refusal for a bill, in contract order."""
    if deal.get("paid"):
        return "deal_paid"
    if not db.gate.fee_owed_for_deal(deal):
        return "no_fee_due"
    if deal.get("bill_sent_at") is not None:
        return "already_sent"
    return None


def ops_buttons(deal_id, token, env):
    return {"inline_keyboard": [
        [{"text": "✅ Đã nhận tiền",
          "callback_data": f"bill:{env}:confirm:{deal_id}.{token}"}],
        [{"text": "❌ Chưa thấy",
          "callback_data": f"bill:{env}:reject:{deal_id}.{token}"}],
    ]}


def broker_buttons(deal_id, token):
    return {"inline_keyboard": [
        [{"text": "✅ Đã nhận tiền",
          "callback_data": f"pay:confirm:{deal_id}.{token}"}],
        [{"text": "❌ Chưa thấy",
          "callback_data": f"pay:reject:{deal_id}.{token}"}],
    ]}


def send_bill_bytes(broker_id, deal, photo: bytes, *, sent_at=None,
                    broker_fallback=True, mark_sent=True):
    """Synchronously send bill bytes through ops then broker bot fallback.

    Optional keyword arguments let the existing async bot retain Telegram's
    reusable ``file_id`` for its broker-bot fallback while sharing this exact
    ops-bot sender.
    """
    if not admin_notify.admin_id():
        return "admin_not_configured"
    sent_at = admin_billing.bill_sent_now() if sent_at is None else sent_at
    token = admin_billing.bill_token(sent_at)
    caption = bill_caption(broker_id, deal)
    base = {"chat_id": admin_notify.admin_id(),
            "caption": admin_notify._label(caption), "parse_mode": "HTML"}
    env = os.environ.get("TRUENEST_ENV", "").strip()
    ops_token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    sent = False
    if ops_token and _ENV_NAME.fullmatch(env):
        payload = dict(base, reply_markup=ops_buttons(deal["id"], token, env))
        try:
            sent = bool(admin_notify._post_photo(ops_token, payload, photo).get("ok"))
        except Exception:
            sent = False
    if not sent and broker_fallback:
        broker_token = admin_notify._broker_token()
        if broker_token:
            payload = dict(base, reply_markup=broker_buttons(deal["id"], token))
            try:
                sent = bool(admin_notify._post_photo(
                    broker_token, payload, photo).get("ok"))
            except Exception:
                sent = False
    if not sent:
        return "send_failed"
    if mark_sent:
        db.set_deal_bill_sent(deal["id"], sent_at)
    return "sent"


# ---------------------------------------------------------------- DEBTGATE: one bill for every overdue fee
def _vnd(amount):
    return f"{int(amount):,}".replace(",", ".") + " ₫"


def overdue_caption(broker_id, deals, ai_note):
    """C19: the ops caption of one bill that pays every unpaid fee ("Bill phí từ <MG>: N khoản, T ₫."); no AI line."""
    broker = db.get_broker(broker_id) or {}
    name = broker.get("display_name") or broker.get("username") or f"ID {broker_id}"
    total = sum(int(deal_fee_vnd(d)) for d in deals)
    lines = []
    for deal in deals[:6]:
        closed = deal.get("closed_at")
        when = vntime.fmt(closed, "%d/%m/%Y") if closed else "?"
        lines.append(f"• {html.escape(str(_deal_label(deal)))} · chốt {when} · {_vnd(deal_fee_vnd(deal))}")
    if len(deals) > 6:
        lines.append(f"• … và {len(deals) - 6} khoản nữa")
    return (f"💰 Bill phí từ <b>{html.escape(str(name))}</b>: {len(deals)} khoản, <b>{_vnd(total)}</b>.\n"
            + (f"{html.escape(ai_note)}.\n" if ai_note else "")   # BILLNOAI 04/12: the server passes "" (no AI)
            + "\n" + "\n".join(lines) + "\n\n"
            f"{broker_pronoun(admin_notify.admin_id()).capitalize()} check tài khoản giúp em nhé 👇")


def send_overdue_bill(broker_id, deals, photo: bytes, ai_note):
    """Send ONE bill photo that pays every deal in *deals* (all the broker's overdue fees).

    One deal: the ordinary deal bill; two or more: one bill group ("many:" id), recorded once the photo is
    delivered. Returns "sent", "admin_not_configured" or "send_failed"."""
    if not admin_notify.admin_id():
        return "admin_not_configured"
    sent_at = admin_billing.bill_sent_now()
    token = admin_billing.bill_token(sent_at)
    group = len(deals) > 1
    bill_id = db.new_bill_group_id() if group else deals[0]["id"]
    base = {"chat_id": admin_notify.admin_id(),
            "caption": admin_notify._label(overdue_caption(broker_id, deals, ai_note)), "parse_mode": "HTML"}
    env = os.environ.get("TRUENEST_ENV", "").strip()
    ops_token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    delivered = False
    if ops_token and _ENV_NAME.fullmatch(env):
        try:
            delivered = bool(admin_notify._post_photo(
                ops_token, dict(base, reply_markup=ops_buttons(bill_id, token, env)), photo).get("ok"))
        except Exception:
            delivered = False
    if not delivered:
        broker_token = admin_notify._broker_token()
        if broker_token:
            try:
                delivered = bool(admin_notify._post_photo(
                    broker_token, dict(base, reply_markup=broker_buttons(bill_id, token)), photo).get("ok"))
            except Exception:
                delivered = False
    if not delivered:
        return "send_failed"
    if group:
        snapshots = [{"id": d["id"], "fee": int(deal_fee_vnd(d)), "bill_sent_at": d.get("bill_sent_at"),
                      "label": _deal_label(d)} for d in deals]
        if not db.record_bill_group(bill_id, broker_id, sent_at, snapshots):
            return "send_failed"
    else:
        db.set_deal_bill_sent(bill_id, sent_at)
    return "sent"
