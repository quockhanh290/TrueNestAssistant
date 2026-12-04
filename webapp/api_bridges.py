"""Mini app v3 Cài đặt › Nối Zalo / WhatsApp (/settings/bridges, Khanh 27/11).

The caller is always the signed Telegram user (r.broker): every read and write
is scoped to that id inside db.bridge_links, so no id from the client is trusted.
Bot commands /linkzalo, /linkwhatsapp, /unlinkzalo, /unlinkwhatsapp call the
same db.bridge_links functions (bot = web).
"""
from db import bridge_links as bl
from db import bridge_tier


def _pn(broker_id):
    from db.brokers import broker_pronoun
    return broker_pronoun(broker_id)


def _channel(body):
    ch = (body or {}).get("channel") if isinstance(body, dict) else None
    return ch if ch in bl.CHANNELS else None


def get_bridges_api(broker_id):
    """GET /api/bridges -> {"zalo": {...}, "whatsapp": {...}}.

    LINKQR: kênh bật thì thêm contact, contact_copy, open_url, qr, texts (link chưa có mã). Chỉ đọc."""
    out = bl.link_status(broker_id)
    for ch, st in out.items():
        if st.get("enabled"):
            st.update(bl.link_payload(ch, pn=_pn(broker_id)))
    out["tier"] = bridge_tier.tier_status(broker_id)
    return out, 200


def _tier_error(broker_id):
    refusal = bridge_tier.bridge_refusal(broker_id)
    if refusal is None:
        return None
    return {
        "error": "tier_required",
        "feature": "bridge",
        "text": refusal["text_vi"],
        "trial_available": refusal["trial_available"],
    }, 402


def post_code_api(broker_id, body):
    """POST /api/bridges/code {"channel"} -> {"code", "ttl_min"}; 409 when the bridge is off."""
    tier_error = _tier_error(broker_id)
    if tier_error is not None:
        return tier_error
    ch = _channel(body)
    if not ch:
        return {"error": "bad_channel"}, 400
    r = bl.issue_code(broker_id, ch)
    if not r["ok"]:
        return {"error": r["error"]}, 409
    # BWFIX C + LINKQR: số nhận mã, link mở thẳng app (wa.me có mã điền sẵn / zalo.me), QR của đúng link đó.
    return dict({"channel": ch, "code": r["code"], "ttl_min": r["ttl_min"]}, **bl.link_payload(ch, r["code"], pn=_pn(broker_id))), 200


def post_send_api(broker_id, body):
    """POST /api/bridges/send {"channel"} -> gửi lại nút + QR vào chat Telegram của chính môi giới.

    Dùng mã còn hạn mới nhất; hết hạn thì cấp mã mới (hẹn nhắc như thường). Tin đi qua outbox
    (ntype bridge_link_send) như mọi tin web -> bot. Trả cùng dạng /api/bridges/code + "queued"."""
    tier_error = _tier_error(broker_id)
    if tier_error is not None:
        return tier_error
    ch = _channel(body)
    if not ch:
        return {"error": "bad_channel"}, 400
    if not bl.channel_enabled(ch):
        return {"error": "not_enabled"}, 409
    cur = bl.current_code(broker_id, ch)
    if not cur:
        r = bl.issue_code(broker_id, ch)
        if not r["ok"]:
            return {"error": r["error"]}, 409
        cur = {"code": r["code"], "ttl_min": r["ttl_min"]}
    from db import notify
    notify.queue_notification("bridge_link_send", payload={"telegram_id": int(broker_id), "channel": ch,
                                                           "code": cur["code"]})
    return dict({"channel": ch, "code": cur["code"], "ttl_min": cur["ttl_min"], "queued": True},
                **bl.link_payload(ch, cur["code"], pn=_pn(broker_id))), 200


def post_unlink_api(broker_id, body):
    """POST /api/bridges/unlink {"channel"} -> {"removed": n, status}."""
    ch = _channel(body)
    if not ch:
        return {"error": "bad_channel"}, 400
    n = bl.unlink(broker_id, ch)
    return {"channel": ch, "removed": n, "status": bl.link_status(broker_id)}, 200
