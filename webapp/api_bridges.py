"""Mini app v3 Cài đặt › Nối Zalo / WhatsApp (/settings/bridges, Khanh 27/11).

The caller is always the signed Telegram user (r.broker): every read and write
is scoped to that id inside db.bridge_links, so no id from the client is trusted.
Bot commands /linkzalo, /linkwhatsapp, /unlinkzalo, /unlinkwhatsapp call the
same db.bridge_links functions (bot = web).
"""
from db import bridge_links as bl


def _channel(body):
    ch = (body or {}).get("channel") if isinstance(body, dict) else None
    return ch if ch in bl.CHANNELS else None


def get_bridges_api(broker_id):
    """GET /api/bridges -> {"zalo": {...}, "whatsapp": {...}}."""
    return bl.link_status(broker_id), 200


def post_code_api(broker_id, body):
    """POST /api/bridges/code {"channel"} -> {"code", "ttl_min"}; 409 when the bridge is off."""
    ch = _channel(body)
    if not ch:
        return {"error": "bad_channel"}, 400
    r = bl.issue_code(broker_id, ch)
    if not r["ok"]:
        return {"error": r["error"]}, 409
    # BWFIX C: số/tài khoản nhận mã (cấu hình BRIDGE_*_CONTACT), "" khi chưa đặt; bot đã hiện, màn web dùng sau.
    return {"channel": ch, "code": r["code"], "ttl_min": r["ttl_min"],
            "contact": bl.receiver_contact(ch)}, 200


def post_unlink_api(broker_id, body):
    """POST /api/bridges/unlink {"channel"} -> {"removed": n, status}."""
    ch = _channel(body)
    if not ch:
        return {"error": "bad_channel"}, 400
    n = bl.unlink(broker_id, ch)
    return {"channel": ch, "removed": n, "status": bl.link_status(broker_id)}, 200
