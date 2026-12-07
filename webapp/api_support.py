"""HOTRO 07/12: HTTP adapters for support tickets (db.support). Broker routes are open to a banned or out-of-group
broker for HIS OWN tickets only (spec Q2/Q4); admin routes check signed + is_admin like the PILOTBUG admin pages."""
from core import config
from db import support


def _err(exc):
    out = {"error": exc.code, "error_vi": exc.error_vi}
    out.update({k: v for k, v in exc.extra.items() if k in ("n", "so")})
    return out, exc.status


def _ops():
    from account import ops_act
    return ops_act.support_ops_sender()


def _cap():
    from account import ops_act
    return ops_act.support_notice_sender("support")


def get_meta_api(broker_id):
    out = support.meta()
    lim = support.limits_for(broker_id)
    out["today"] = {"sent": support.count_today(broker_id), "limit": lim["per_day"]}
    out["banned"] = lim["kind"] == "banned"
    from db.pilot_bugs import app_version
    out["broker_id"], out["version"] = int(broker_id), app_version()      # khối «Gửi kèm tự động» (A11)
    return out, 200


def list_mine_api(broker_id):
    return {"items": support.list_mine(broker_id)}, 200


def get_mine_api(broker_id, ticket_id):
    try:
        out = support.get_mine(broker_id, int(ticket_id))
    except (TypeError, ValueError):
        out = None
    return (out, 200) if out else ({"error": "not_found", "error_vi": "Không thấy yêu cầu này."}, 404)


def post_ticket_api(broker_id, body):
    body = body if isinstance(body, dict) else {}
    try:
        out = support.create_ticket(broker_id, body.get("category"), body.get("text"), source="webapp",
                                    screen=body.get("screen"), photos=body.get("photos", []),
                                    notify_ops=_ops(), notify_cap=_cap())
    except support.SupportError as exc:
        return _err(exc)
    return out, 201


def post_message_api(broker_id, ticket_id, body):
    body = body if isinstance(body, dict) else {}
    try:
        out = support.add_message(broker_id, int(ticket_id), body.get("text"), source="webapp",
                                  photos=body.get("photos", []), notify_ops=_ops())
    except support.SupportError as exc:
        return _err(exc)
    except (TypeError, ValueError):
        return {"error": "not_found", "error_vi": "Không thấy yêu cầu này."}, 404
    return support.get_mine(broker_id, out["id"]), 200


def _admin_refusal(broker_id, signed):
    if not signed:
        return {"error": "unauthorized", "error_vi": "Cần đăng nhập bằng Telegram."}, 401
    if not config.is_admin(broker_id):
        return {"error": "not_admin", "error_vi": "Trang này chỉ dành cho quản trị."}, 403
    return None


def admin_list_api(broker_id, signed, status=None):
    refusal = _admin_refusal(broker_id, signed)
    if refusal:
        return refusal
    try:
        return support.admin_list(status), 200
    except support.SupportError as exc:
        return _err(exc)


def admin_get_api(broker_id, signed, ticket_id):
    refusal = _admin_refusal(broker_id, signed)
    if refusal:
        return refusal
    try:
        out = support.admin_get(int(ticket_id))
    except (TypeError, ValueError):
        out = None
    return (out, 200) if out else ({"error": "not_found", "error_vi": "Không thấy yêu cầu này."}, 404)


def admin_post_api(broker_id, signed, ticket_id, body):
    """{"reply": "..."} -> câu trả lời (S7 qua outbox); {"status": "doing"|"closed", "outcome": null|"fixed"|"notbug"}."""
    refusal = _admin_refusal(broker_id, signed)
    if refusal:
        return refusal
    body = body if isinstance(body, dict) else {}
    try:
        tid = int(ticket_id)
        if body.get("reply") is not None:
            return support.reply(tid, body.get("reply"), actor_id=broker_id), 200
        out, _changed = support.set_status(tid, body.get("status"), body.get("outcome"), actor="admin")
        out["broker_name"] = support.broker_name(out["broker_id"])
        return out, 200
    except support.SupportError as exc:
        return _err(exc)
    except (TypeError, ValueError):
        return {"error": "not_found", "error_vi": "Không thấy yêu cầu này."}, 404
