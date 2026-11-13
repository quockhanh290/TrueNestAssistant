"""Admin settings API (ADMINCFG, spec section 3). Only config.ADMIN_TELEGRAM_ID may read or write; the check is here
and again in db.settings.set, so a bot command or a script cannot get around it."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import config
import db
from db import settings

_NOT_ADMIN = ({"error": "not_admin", "error_vi": "Trang này chỉ dành cho quản trị."}, 403)


_NO_DEMO = ({"error": "unauthorized", "error_vi": "Cần đăng nhập bằng Telegram."}, 401)


def _is_admin(broker_id):
    return bool(config.ADMIN_TELEGRAM_ID) and broker_id == config.ADMIN_TELEGRAM_ID


def get_settings_api(broker_id, signed=True):
    """GET /api/admin/settings -> groups of described settings + the latest audit rows."""
    if not signed:                      # the ?demo=1 shortcut never reaches the admin settings
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    items = settings.describe()
    groups = [{"id": gid, "label_vi": label, "items": [i for i in items if i["group"] == gid]}
              for gid, label in settings.GROUPS]
    return {"groups": groups, "audit": settings.history(20), "cache_seconds": settings.CACHE_SECONDS}, 200


def _days(value):
    """?days=N (default 90; "all" or 0 = no limit)."""
    if value in (None, ""):
        return 90
    if str(value).lower() == "all":
        return None
    try:
        days = int(value)
    except (TypeError, ValueError):
        return 90
    return days if days > 0 else None


def get_reviews_api(broker_id, days=None, signed=True):
    """GET /api/admin/reviews[?days=N] -> {"brokers": [one row per broker]} (B8; internal, admin only)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    import broker_review
    return broker_review.admin_summary(_days(days)), 200


def get_review_detail_api(broker_id, target, days=None, signed=True):
    """GET /api/admin/reviews/{broker}[?days=N] -> {"reviews": [...]} without the renter's identity."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    try:
        target = int(target)
    except (TypeError, ValueError):
        return {"error": "not_found"}, 404
    import broker_review
    return broker_review.admin_detail(target, _days(days)), 200


def put_setting_api(broker_id, body, signed=True):
    """PUT /api/admin/settings {"key", "value"} or {"key", "reset": true}."""
    if not signed:                      # the ?demo=1 shortcut never reaches the admin settings
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    if not isinstance(body, dict) or not isinstance(body.get("key"), str) or not body.get("key"):
        return {"error": "bad_request", "error_vi": settings._TEXT_VI["bad_request"]}, 400
    key = body["key"]
    try:
        if body.get("reset") is True:
            res = settings.reset(key, broker_id, source="webapp")
        elif "value" in body:
            res = settings.set(key, body["value"], broker_id, source="webapp")
        else:
            return {"error": "bad_request", "key": key, "error_vi": settings._TEXT_VI["bad_request"]}, 400
    except settings.SettingError as err:
        return {"error": err.code, "key": err.key or key, "error_vi": err.text_vi}, \
            (403 if err.code == "not_admin" else 400)
    return {"key": key, "old": res["old"], "new": res["new"], "changed": res["changed"]}, 200
