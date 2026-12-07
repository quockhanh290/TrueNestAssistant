"""Manual review delivery and decision rules for sponsored-credit top-ups."""
from __future__ import annotations

import os
import re

import db
from core import config
from db import sponsor_credit
from db.brokers import broker_pronoun
from tgkit import admin_notify

from . import admin_billing, sponsor_text

_ENV_NAME = re.compile(r"^[a-z][a-z0-9]{0,20}$")


def _money(amount):
    return f"{int(amount):,}".replace(",", ".")


def _name(broker_id):
    broker = db.get_broker(broker_id) or {}
    return broker.get("display_name") or broker.get("name") or broker.get("username") or f"ID {broker_id}"


def _ops_buttons(topup_id, token, env):
    bill_id = "credit:%s" % topup_id
    return {"inline_keyboard": [[
        {"text": "Duyệt", "callback_data": f"bill:{env}:confirm:{bill_id}.{token}"},
        {"text": "Từ chối", "callback_data": f"bill:{env}:reject:{bill_id}.{token}"},
    ]]}


def _broker_buttons(topup_id, token):
    bill_id = "credit:%s" % topup_id
    return {"inline_keyboard": [[
        {"text": "Duyệt", "callback_data": f"pay:confirm:{bill_id}.{token}"},
        {"text": "Từ chối", "callback_data": f"pay:reject:{bill_id}.{token}"},
    ]]}


def send_topup_bill(broker_id, topup, photo):
    if not admin_notify.admin_id():
        return "admin_not_configured"
    token = admin_billing.bill_token(topup["sent_at"])
    caption = sponsor_text.SC10.format(
        mg=_name(broker_id), so_tien=_money(topup["amount_vnd"]), n=topup["credits"])
    base = {"chat_id": admin_notify.admin_id(), "caption": admin_notify._label(caption)}
    env = os.environ.get("TRUENEST_ENV", "").strip()
    ops_token = os.environ.get("OPS_BOT_TOKEN", "").strip()
    delivered = False
    if ops_token and _ENV_NAME.fullmatch(env):
        try:
            delivered = bool(admin_notify._post_photo(
                ops_token, dict(base, reply_markup=_ops_buttons(topup["id"], token, env)), photo).get("ok"))
        except Exception:
            delivered = False
    if not delivered:
        broker_token = admin_notify._broker_token()
        if broker_token:
            try:
                delivered = bool(admin_notify._post_photo(
                    broker_token, dict(base, reply_markup=_broker_buttons(topup["id"], token)), photo).get("ok"))
            except Exception:
                delivered = False
    return "sent" if delivered else "send_failed"


def _processed(state, action):
    kind = "already_paid" if state == "approved" else "already_rejected"
    return {"ok": False, "kind": kind, "text": "Yêu cầu nạp này đã xử lý rồi.", "notice": None}


def decide(action, topup_id, token, path=None):
    topup = sponsor_credit.get_topup(topup_id, path=path)
    if not topup:
        return {"ok": False, "kind": "not_found", "text": "Yêu cầu nạp này không còn nữa.", "notice": None}
    if topup["status"] != "pending":
        return _processed(topup["status"], action)
    if not isinstance(token, str) or token != admin_billing.bill_token(topup["sent_at"]):
        return {"ok": False, "kind": "changed", "text": "Yêu cầu nạp này đã thay đổi.", "notice": None}
    result = sponsor_credit.decide_topup(
        topup_id, action, expected_sent_at=topup["sent_at"], actor="ops", path=path)
    if not result["decided_now"]:
        if result["state"] == "already":
            latest = sponsor_credit.get_topup(topup_id, path=path) or {}
            return _processed(latest.get("status"), action)
        return {"ok": False, "kind": result["state"], "text": "Yêu cầu nạp này đã thay đổi.", "notice": None}
    broker_id = result["broker_id"]
    if action == "confirm":
        notice = {"broker_id": broker_id,
                  "text": sponsor_text.SC11.format(n=result["credits"], tong=sponsor_credit.available(broker_id, path))}
        return {"ok": True, "kind": "confirmed", "text": "Đã cộng credit.", "notice": notice}
    pn = broker_pronoun(broker_id, path=path)
    text = sponsor_text.TOPUP_REJECTED.format(Pn=pn[:1].upper() + pn[1:])
    base = (config.WEBAPP_URL or "").rstrip("/")
    notice = {"broker_id": broker_id, "text": text, "reply_markup": {"inline_keyboard": [[
        {"text": "Nạp credit", "web_app": {"url": base + "/v3/credit"}}
    ]]}}
    return {"ok": True, "kind": "rejected", "text": "Đã báo môi giới kiểm tra lại.", "notice": notice}

