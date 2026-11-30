"""Mini app v3 Cài đặt › Thông tin liên lạc (/settings/contacts, CONTACTSET 29/11/2026).

GET đi cùng GET /api/profile (khoá "contacts"), nên chỉ có một route ghi:
POST /api/profile/contacts/zalo-qr (bytes, 2 MB, png/jpg/webp; Handler._upload_zalo_qr) và DELETE cùng đường dẫn xoá ảnh mã QR Zalo.
PUT /api/profile/contacts {"channels": {"telegram": {"value", "show"}, "zalo": {...}, "whatsapp": {...}}}
Người gọi luôn là người dùng Telegram đã ký (r.broker); không tin id nào từ client. Cả ba kênh được kiểm trước khi ghi:
một kênh sai thì 400 kèm kênh đó và câu tiếng Việt, không kênh nào bị ghi.
"""
import db
from db import broker_contacts as bc


def get_contacts_api(broker_id):
    """GET /api/profile/contacts -> the same object GET /api/profile carries under "contacts"."""
    return bc.view(db.get_broker(broker_id) or {}), 200


def put_contacts_api(broker_id, body):
    channels = (body or {}).get("channels") if isinstance(body, dict) else None
    if not isinstance(channels, dict) or not channels:
        return {"error": "no_fields"}, 400
    # Report every bad channel at once so the screen can mark all of them (mini app loop = one field per call elsewhere).
    bad = []
    for ch, item in channels.items():
        if ch not in bc.CHANNELS:
            return {"error": "bad_field", "field": str(ch)[:40]}, 400
        try:
            if not isinstance(item, dict):
                raise db.FieldError(ch, "bad_type")
            value = item.get("value", "")
            {"telegram": bc.normalize_telegram, "zalo": bc.normalize_zalo, "whatsapp": bc.normalize_whatsapp}[ch](value)
        except db.FieldError as exc:
            bad.append({"field": exc.field, "reason": exc.reason, "error_vi": bc.refusal_text(exc.field, exc.reason)})
    if bad:
        return {"error": "bad_field", "field": bad[0]["field"], "reason": bad[0]["reason"],
                "error_vi": bad[0]["error_vi"], "fields": bad}, 400
    try:
        return {"ok": True, "contacts": bc.save(broker_id, channels)}, 200
    except db.FieldError as exc:
        return {"error": "bad_field", "field": exc.field, "reason": exc.reason,
                "error_vi": bc.refusal_text(exc.field, exc.reason)}, 400


def delete_zalo_qr_api(broker_id):
    """DELETE /api/profile/contacts/zalo-qr: remove the Zalo QR image (the file itself stays in the photo store)."""
    return {"ok": True, "contacts": bc.clear_zalo_qr(broker_id)}, 200
