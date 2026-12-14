"""Admin settings API (ADMINCFG, spec section 3). Only config.ADMIN_TELEGRAM_ID may read or write; the check is here
and again in db.settings.set, so a bot command or a script cannot get around it."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
from core import config
import db
from db import settings

_NOT_ADMIN = ({"error": "not_admin", "error_vi": "Trang này chỉ dành cho quản trị."}, 403)


_NO_DEMO = ({"error": "unauthorized", "error_vi": "Cần đăng nhập bằng Telegram."}, 401)


def _is_admin(broker_id):
    return config.is_admin(broker_id)


def get_settings_api(broker_id, signed=True):
    """GET /api/admin/settings -> groups of described settings + the latest audit rows."""
    if not signed:                      # the ?demo=1 shortcut never reaches the admin settings
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    items = settings.describe()
    for item in items:
        if item.get("key") == "RENTERGATE_MODE":   # RENTWAIT 13/12: the number in the «open to everyone» confirmation
            from db import rentwait
            item["rentwait_pending"] = rentwait.pending_count()
    groups = [{"id": gid, "label_vi": label, "items": [i for i in items if i["group"] == gid]}
              for gid, label in settings.GROUPS]
    from db.deal_source import pilot_fee_shadow   # COMMREC 29/11: admin-only trial-mode fee stats
    from db import terms_sync                     # TERMSYNC 08/12: the four Terms numbers wait 7 days before they apply
    return {"groups": groups, "audit": settings.history(20), "cache_seconds": settings.CACHE_SECONDS,
            "pilot_fee_shadow": pilot_fee_shadow(), "terms_check": terms_sync.admin_state()}, 200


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
    from renter import broker_review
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
    from renter import broker_review
    return broker_review.admin_detail(target, _days(days)), 200


_BAD_FIELD = ({"error": "bad_field"}, 400)


def get_timeline_api(broker_id, q, signed=True):
    """GET /api/admin/timeline?request_id=&broker_id=&listing_id=&limit= -> {"items": [...]} (PAIRLOG; admin only).
    At least one filter; broker_id and limit must be numbers."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    q = q or {}
    try:
        target = int(q["broker_id"]) if q.get("broker_id") not in (None, "") else None
        limit = int(q["limit"]) if q.get("limit") not in (None, "") else 200
    except (TypeError, ValueError):
        return _BAD_FIELD
    request_id = q.get("request_id") or None
    listing_id = q.get("listing_id") or None
    if request_id is None and target is None and listing_id is None:
        return _BAD_FIELD
    from db import pair_events
    body = {"items": pair_events.timeline(request_id=request_id, broker_id=target, listing_id=listing_id,
                                          limit=limit)}
    if request_id is not None and target is not None:
        body["summary"] = pair_events.pair_summary(request_id, target)
    return body, 200


def get_listing_history_api(broker_id, listing_id, signed=True):
    """GET /api/admin/listings/{lid}/history -> {"listing_id", "items": [...], "prices": [...]} (LISTINGHIST 06/12;
    admin only). items: every logged change oldest first (field, old_value, new_value, changed_at, source, actor_id,
    src_listing_id, src_broker_id); prices: the price points. 404 for a listing that does not exist."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    if not listing_id or not db.get_listing(listing_id):
        return {"error": "not_found", "error_vi": "Không tìm thấy căn."}, 404
    from db import listing_history
    return {"listing_id": listing_id, "items": listing_history.listing_history(listing_id),
            "prices": listing_history.price_history(listing_id),
            "sources": list(listing_history.SOURCES)}, 200


def get_renewal_mismatches_api(broker_id, signed=True):
    """GET /api/admin/renewal-mismatches -> {"items": [...]} (RENEWCARD 13/12; admin only): renewals where the renter
    said «Ở tiếp» and the broker said «Khách không gia hạn», newest first."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from db import deal_renewal
    return {"items": deal_renewal.open_mismatches()}, 200


def get_timeline_pairs_api(broker_id, q, signed=True):
    """GET /api/admin/timeline/pairs?q=&limit= -> {"pairs": [...]}: the picker of the Dong thoi gian screen."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    q = q or {}
    try:
        limit = int(q["limit"]) if q.get("limit") not in (None, "") else 60
    except (TypeError, ValueError):
        return _BAD_FIELD
    only = q.get("broker_id")
    if only not in (None, ""):
        try:
            only = int(only)
        except (TypeError, ValueError):
            return _BAD_FIELD
    else:
        only = None
    from db import pair_events
    return {"pairs": pair_events.pair_list(q.get("q"), limit, broker_id=only)}, 200


def post_timeline_nudge_api(broker_id, body, signed=True):
    """POST /api/admin/timeline/nudge {request_id, broker_id}: queue the broker one reminder to record the deal
    (same notice as the ops "Nhac ghi deal" button; the screen asks the admin to confirm first)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    body = body if isinstance(body, dict) else {}
    try:
        target = int(body.get("broker_id"))
    except (TypeError, ValueError):
        return _BAD_FIELD
    request_id = body.get("request_id")
    if not isinstance(request_id, str) or not request_id:
        return _BAD_FIELD
    from db import pair_events
    out = pair_events.remind_record_deal(request_id, target)
    if out and out.get("error") == "already_today":
        return {"error": "already_today", "error_vi": "Hôm nay đã nhắc cặp này rồi."}, 429
    return (out, 200) if out else ({"error": "not_found"}, 404)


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
        from db import terms_sync
        if key in terms_sync.KEYS and (body.get("reset") is True or "value" in body):
            # TERMSYNC 08/12: a Terms number is saved as a pending version, effective 7 days later
            res = terms_sync.schedule({key: None if body.get("reset") is True else body["value"]}, broker_id,
                                      source="webapp")
            return {"key": key, "old": res["old"][key], "new": res["values"][key], "changed": res["changed"],
                    "pending": res.get("pending", False), "effective_at": res.get("effective_at")}, 200
        if body.get("reset") is True:
            res = settings.reset(key, broker_id, source="webapp")
        elif "value" in body:
            res = settings.set(key, body["value"], broker_id, source="webapp")
        else:
            return {"error": "bad_request", "key": key, "error_vi": settings._TEXT_VI["bad_request"]}, 400
    except settings.SettingError as err:
        return {"error": err.code, "key": err.key or key, "error_vi": err.text_vi}, \
            (403 if err.code == "not_admin" else 400)
    out = {"key": key, "old": res["old"], "new": res["new"], "changed": res["changed"]}
    if key == "RENTERGATE_MODE" and res["new"] == 3 and body.get("notify_waitlist") is True:
        # RENTWAIT 13/12: only a confirmed «open to everyone» (the confirmation shows the number) tells the waiting renters
        from db import rentwait
        out["rentwait_queued"] = rentwait.queue_open_notice()
    return out, 200


# ---- KHOREVIEW (kho "same home" review; spec .coord/khoreview/spec.md) --------------------------------------------

def _kho_call(broker_id, signed, fn):
    """401 without signed initData, 403 for a non-admin, KhoReviewError -> its status and body."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from db import kho_review
    try:
        return fn(kho_review), 200
    except kho_review.KhoReviewError as err:
        return err.body(), err.status


def _kho_path():
    import kho_public
    return kho_public.DB_PATH


def _forget_if_ok(out):
    if out[1] == 200:
        import kho_public
        kho_public.forget_stock()
    return out


def _int_or(value, default):
    try:
        return max(1, min(200, int(value)))
    except (TypeError, ValueError):
        return default


def get_khoreview_api(broker_id, token, signed=True):
    return _kho_call(broker_id, signed, lambda kr: kr.review_payload(_kho_path(), photo_token=token))


def get_khoreview_pair_api(broker_id, q, token, signed=True):
    return _kho_call(broker_id, signed, lambda kr: kr.pair_view(
        broker_id, q.get("a"), q.get("b"), q.get("shown"), path=_kho_path(), photo_token=token))


def post_khoreview_label_api(broker_id, body, signed=True):
    body = body if isinstance(body, dict) else {}
    return _forget_if_ok(_kho_call(broker_id, signed, lambda kr: kr.set_label(
        broker_id, body.get("a"), body.get("b"), body.get("label"), path=_kho_path())))


def post_khoreview_preview_api(broker_id, body, signed=True):
    body = body if isinstance(body, dict) else {}
    return _kho_call(broker_id, signed, lambda kr: kr.merge_preview(
        broker_id, body.get("a"), body.get("b"), body.get("shown"), body.get("choices"), path=_kho_path()))


def post_khoreview_publish_api(broker_id, body, signed=True):
    body = body if isinstance(body, dict) else {}
    return _forget_if_ok(_kho_call(broker_id, signed, lambda kr: kr.publish(
        broker_id, body.get("a"), body.get("b"), body.get("shown"), body.get("choices"), path=_kho_path())))


def post_khoreview_unmerge_api(broker_id, body, signed=True):
    body = body if isinstance(body, dict) else {}
    return _forget_if_ok(_kho_call(broker_id, signed, lambda kr: kr.unmerge(
        broker_id, body.get("a"), body.get("b"), path=_kho_path())))


def get_khoreview_labeled_api(broker_id, q, signed=True):
    return _kho_call(broker_id, signed, lambda kr: kr.labeled(
        _kho_path(), q.get("label") or "all", _int_or(q.get("limit"), 50)))


# ---- KHOREVIEW2 L2 / L3: stock numbers, age of the kho, kho metrics ----------------------------------------------

def get_khostock_api(broker_id, signed=True):
    from db import kho_age
    return _kho_call(broker_id, signed, lambda kr: kho_age.stock_numbers(_kho_path()))


def get_khosources_api(broker_id, q, signed=True):
    from db import kho_sources
    listing_id = str((q or {}).get("id") or "").strip()

    def read(kr):
        if not listing_id:
            raise kr.KhoReviewError("bad_request", "Thiếu mã căn.", 400)
        return {"current": kho_sources.current(broker_id, listing_id, path=_kho_path()),
                "history": kho_sources.history(broker_id, listing_id, path=_kho_path())}
    return _kho_call(broker_id, signed, read)


def get_khoage_api(broker_id, signed=True):
    from db import kho_age
    return _kho_call(broker_id, signed, lambda kr: kho_age.dashboard(_kho_path()))


def post_khoage_hold_api(broker_id, body, signed=True):
    from db import kho_age
    body = body if isinstance(body, dict) else {}
    return _forget_if_ok(_kho_call(broker_id, signed, lambda kr: kho_age.hold_action(
        broker_id, body.get("id"), body.get("action"), path=_kho_path())))


def get_khometrics_api(broker_id, days, signed=True):
    from db import kho_metrics

    def run(kr):
        if str(days) not in ("7", "30"):
            raise kr.KhoReviewError("bad_request", "Số ngày chỉ được là 7 hoặc 30.", 400)
        return kho_metrics.report(int(days), _kho_path())
    return _kho_call(broker_id, signed, run)


def get_zalo_qr_api(broker_id, signed, token):
    """GET /api/admin/zalo/qr -> {status, qr_png_b64, expires_in_s} from the Zalo bridge (ZALOQR Q3; admin only)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from webapp import zalo_qr
    return zalo_qr.call_bridge("GET", "/zalo/qr", token), 200


def post_zalo_pair_api(broker_id, signed, token):
    """POST /api/admin/zalo/pair -> ask the bridge to start QR pairing (ZALOQR Q3; admin only)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from webapp import zalo_qr
    return zalo_qr.call_bridge("POST", "/zalo/pair", token), 200


def get_brokers_api(broker_id, q, signed=True):
    """GET /api/admin/brokers?filter=&q=&offset=&limit= (ADMINBROKERS, spec 5.1; admin only, read only).
    Counts only: no client name, phone or id ever leaves through this screen."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    import time as _time
    from db import admin_brokers
    q = q or {}
    flt = q.get("filter") or "all"
    if flt not in admin_brokers.FILTERS:
        return _BAD_FIELD
    try:
        limit = int(q["limit"]) if q.get("limit") not in (None, "") else 50
        offset = int(q["offset"]) if q.get("offset") not in (None, "") else 0
    except (TypeError, ValueError):
        return _BAD_FIELD
    limit, offset = max(1, min(200, limit)), max(0, offset)
    text = str(q.get("q") or "").strip()
    now = _time.time()
    everyone = admin_brokers.rows(now=now)
    totals, counts = admin_brokers.summary(everyone, now)
    picked = [r for r in everyone if admin_brokers.in_filter(r, flt, now) and admin_brokers.matches(r, text)]
    page = picked[offset:offset + limit]
    _add_late(page, now)
    return {"totals": totals, "counts_by_flag": counts,
            "flags_ready": {code: True for code in admin_brokers.FLAG_CODES},
            "settings": admin_brokers.thresholds(), "filter": flt, "q": text, "offset": offset, "limit": limit,
            "total": len(picked), "items": page}, 200


def _add_late(items, now):
    """BOOKALL 08/12 (mẫu B08): per broker the visits confirmed more than 2 awake hours after the guest booked, last 30
    days, split «Khách riêng» (share, a /s/ booking) and «Khách TrueNest» (renter bot). item["late"] =
    {share_late, share_total, renter_late, renter_total, share_hot, renter_hot}; hot = late rate >= 30%.
    Counts only; no name or number."""
    from db import viewing_listings
    ids = [i.get("broker_id") for i in items if i.get("broker_id") is not None]
    counts = viewing_listings.late_counts(ids, now=now) if ids else {}
    for item in items:
        item["late"] = viewing_listings.late_summary(counts.get(item.get("broker_id")))


def get_broker_detail_api(broker_id, target, signed=True):
    """GET /api/admin/brokers/{id} (ADMINBROKERS 5.2; admin only, counts only)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from db import admin_brokers
    out = admin_brokers.detail(target)
    if out:
        import time as _time
        from db import viewing_listings
        bid = int(out.get("broker_id") or target)      # the path gives a str; late_counts keys are ints
        out["late"] = viewing_listings.late_summary(
            viewing_listings.late_counts([bid], now=_time.time()).get(bid))
    return (out, 200) if out else ({"error": "not_found"}, 404)


def get_pilot_api(broker_id, signed=True):
    """GET /api/admin/pilot (PILOTTRACK 06/12; admin only, read only): the trial group's progress on the things to try.
    Same count as the ops morning report (core.pilot_progress.progress)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from core import pilot_progress
    out = pilot_progress.progress()
    state = pilot_progress.group_state()
    out["group"] = {"state": state,
                    "member_count": pilot_progress.member_count() if state == "on" else None}
    return out, 200


def get_pilot_detail_api(broker_id, target, signed=True):
    """GET /api/admin/pilot/{id} (PILOTTRACK 06/12): one member, task by task."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    try:
        target = int(target)
    except (TypeError, ValueError):
        return {"error": "not_found"}, 404
    from core import pilot_progress
    out = pilot_progress.detail(target)
    if out:
        from db import pilot_log   # PILOTLOG 06/12: last 20 errors + last 20 bot replies; None = that part unreadable
        out.update(pilot_log.detail_block(target, 20))
        from db import pilot_bugs
        out.update(pilot_bugs.broker_blocks(target))
    return (out, 200) if out else ({"error": "not_found", "error_vi": "Môi giới này không có trong nhóm thử nghiệm."}, 404)


def get_broker_chart_api(broker_id, target, signed=True):
    """GET /api/admin/brokers/{id}/chart (ADMINBROKERS 5.3)."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from db import admin_brokers
    if not admin_brokers.exists(target):
        return {"error": "not_found"}, 404
    return admin_brokers.chart(int(target)), 200


def get_opslog_api(broker_id, q, signed=True):
    """GET /api/admin/ops?tab=open|all|mg|sent&level=&source=&broker=&since=&limit=&offset= (OPSLOG 06/12; admin only,
    read only). Tokens and phone numbers are masked; no broker message text, no bill image."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from account import ops_log
    q = q or {}
    body, bad = ops_log.list_view(str(q.get("tab") or "open"), q)
    if bad:
        return {"error": "bad_field", "field": bad}, 400
    return body, 200


def get_opslog_detail_api(broker_id, eid, signed=True):
    """GET /api/admin/ops/{eid} (OPSLOG 06/12): one event, its message to the admin, steps, related events."""
    if not signed:
        return _NO_DEMO
    if not _is_admin(broker_id):
        return _NOT_ADMIN
    from account import ops_log
    ev = ops_log.detail(eid)
    if ev is None:
        return {"error": "not_found", "error_vi": "Sự kiện này không còn trong nhật ký."}, 404
    return ev, 200
