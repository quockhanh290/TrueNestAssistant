"""Thin HTTP adapters for PILOTBUG broker APIs."""
from core import config, pilot_progress
from db import pilot_bugs


def _ops_sender(kind):
    def send(payload):
        from tgkit import admin_notify
        bug_id = payload["bug_id"]
        if kind == "bug_report":
            base = str(getattr(config, "WEBAPP_URL", "") or "").rstrip("/")
            target = base + f"/v3/admin/bugs/{bug_id}"
            buttons = [[("Mở báo lỗi", {"web_app": {"url": target}}),
                        ("Đang xử lý", f"pilotbug:doing:{bug_id}")]]
            scope = {"kind": "bug_report", "ref": f"bug:{bug_id}", "level": "info",
                     "broker_id": payload["broker_id"]}
        else:
            draft_id = payload["draft_id"]
            buttons = [[("Gửi vào nhóm", f"pilotdraft:send:{draft_id}"),
                        ("Sửa chữ", f"pilotdraft:edit:{draft_id}"), ("Bỏ", f"pilotdraft:drop:{draft_id}")]]
            scope = {"kind": "group_draft", "ref": f"draft:{draft_id}", "level": "info"}
        with admin_notify.event_scope(**scope):
            return admin_notify.send_ops_sync(payload["text"], buttons)
    return send


def get_pilot_me_api(broker_id):
    return pilot_progress.broker_view(broker_id), 200


def get_bug_meta_api(_broker_id):
    return pilot_bugs.meta(), 200


def post_bug_api(broker_id, body):
    try:
        out = pilot_bugs.create_report(
            broker_id, body.get("category"), body.get("text"), source="webapp",
            screen=body.get("screen"), photos=body.get("photos", []),
            notify_ops=_ops_sender("bug_report"))
        return out, 200
    except pilot_bugs.PilotBugError as exc:
        return {"error": exc.code, "error_vi": exc.error_vi}, exc.status


def get_my_bugs_api(broker_id):
    return {"items": pilot_bugs.list_mine(broker_id)}, 200


def get_my_bug_api(broker_id, bug_id):
    try:
        out = pilot_bugs.get_mine(broker_id, int(bug_id))
    except (TypeError, ValueError):
        out = None
    return (out, 200) if out else ({"error": "not_found", "error_vi": "Không thấy báo lỗi này."}, 404)


def admin_list_api(broker_id, signed, status=None):
    if not signed:
        return {"error": "unauthorized", "error_vi": "Cần đăng nhập bằng Telegram."}, 401
    if not config.is_admin(broker_id):
        return {"error": "not_admin", "error_vi": "Trang này chỉ dành cho quản trị."}, 403
    try:
        return pilot_bugs.admin_list(status), 200
    except pilot_bugs.PilotBugError as exc:
        return {"error": exc.code, "error_vi": exc.error_vi}, exc.status


def admin_get_api(broker_id, signed, bug_id):
    if not signed:
        return {"error": "unauthorized", "error_vi": "Cần đăng nhập bằng Telegram."}, 401
    if not config.is_admin(broker_id):
        return {"error": "not_admin", "error_vi": "Trang này chỉ dành cho quản trị."}, 403
    try:
        out = pilot_bugs.admin_get(int(bug_id))
    except (TypeError, ValueError):
        out = None
    return (out, 200) if out else ({"error": "not_found", "error_vi": "Không thấy báo lỗi này."}, 404)


def admin_put_api(broker_id, signed, bug_id, body):
    if not signed:
        return {"error": "unauthorized", "error_vi": "Cần đăng nhập bằng Telegram."}, 401
    if not config.is_admin(broker_id):
        return {"error": "not_admin", "error_vi": "Trang này chỉ dành cho quản trị."}, 403
    try:
        out = pilot_bugs.update_report(int(bug_id), body.get("status"), body.get("note", ""),
                                       notify_ops=_ops_sender("group_draft"))
    except pilot_bugs.PilotBugError as exc:
        return {"error": exc.code, "error_vi": exc.error_vi}, exc.status
    except (TypeError, ValueError):
        return {"error": "bad_input", "error_vi": "Dữ liệu báo lỗi không hợp lệ."}, 400
    return (out, 200) if out else ({"error": "not_found", "error_vi": "Không thấy báo lỗi này."}, 404)
