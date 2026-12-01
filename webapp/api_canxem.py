"""HTTP face of the "Cần xem" screen (CANXEM 08/11/2026).

Parses the request and calls ``review_queue``, the same functions the bot buttons call (R24).
Codes: 200 ok; 400 bad input; 404 not found or not yours; 409 already settled or expired.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
from intake import bundle70, review_queue

KINDS = review_queue.KINDS
# kind -> actions the screen may call on it (a wrong pair is a 404, never a guess)
ACTIONS = {
    "hold": ("cancel", "merge"),
    "photohold": ("cancel", "text"),
    "stray": ("cancel", "attach", "new", "new_post"),
    "dup": ("update", "new", "keepold"),
    "draft": ("delete", "update", "keep", "bundle0", "bundle1", "bundleboth", "bundlepick"),
    "cap": ("capyes", "capno"),
}
_STATUS = {"not_found": 404, "gone": 409, "bad_target": 400, "empty_text": 400,
           "not_rental": 400, "photo_cap": 409, "rate_limited": 429, "field_error": 400,
           "debt_overdue": 402}


def _error(result):
    reason = result.get("reason") or "gone"
    body = {"ok": False, "error": reason, "error_vi": result.get("text_vi") or ""}
    return body, _STATUS.get(reason, 409)


def list_api(broker_id, photo_token=None):
    items = review_queue.list_items(broker_id, photo_token=photo_token)
    return {"items": items, "count": len(items)}, 200


def get_api(broker_id, kind, raw_id, photo_token=None):
    if kind not in KINDS:
        return {"ok": False, "error": "not_found", "error_vi": ""}, 404
    result = review_queue.get_item(broker_id, kind, raw_id, photo_token=photo_token)
    if not result.get("ok"):
        return _error(result)
    return result, 200


def act_api(broker_id, kind, raw_id, action, body):
    if kind not in ACTIONS or action not in ACTIONS[kind]:
        return {"ok": False, "error": "not_found", "error_vi": ""}, 404
    body = body if isinstance(body, dict) else {}
    source = "webapp"
    if action == "cancel":
        result = review_queue.cancel(broker_id, kind, raw_id, source=source)
    elif action in ("capyes", "capno"):
        result = review_queue.cap_answer(broker_id, raw_id, action == "capyes", source=source)
    elif action == "merge":
        result = review_queue.merge(broker_id, raw_id, source=source)
    elif action.startswith("bundle"):
        # SPLIT70: the several-home-types question; the same bundle70.apply the bot b70: buttons call.
        if action == "bundlepick":
            choice = body.get("keys")
            if not isinstance(choice, list) or not choice or not all(isinstance(k, str) for k in choice):
                return {"ok": False, "error": "bad_target", "error_vi": "Chọn ít nhất một loại căn ạ."}, 400
        else:
            choice = action[len("bundle"):]
        result = bundle70.apply(broker_id, raw_id, choice, source=source)
    elif action == "text":
        text = body.get("text")
        if text is not None and not isinstance(text, str):
            return {"ok": False, "error": "empty_text", "error_vi": ""}, 400
        result = review_queue.add_text(broker_id, raw_id, text or "", source=source)
    elif action == "attach":
        target_kind, target_id = body.get("target_kind"), body.get("target_id")
        if not isinstance(target_kind, str) or not isinstance(target_id, str) or not target_id:
            return {"ok": False, "error": "bad_target",
                    "error_vi": "Chọn căn hoặc bài để ghép trước ạ."}, 400
        result = review_queue.attach(broker_id, raw_id, target_kind, target_id, source=source)
    elif action == "new" and kind == "stray":
        result = review_queue.make_new(broker_id, raw_id, source=source, allow_park=False)
    elif action == "new_post" and kind == "stray":
        result = review_queue.new_post(broker_id, raw_id, source=source)
    elif action == "new":
        result = review_queue.dup_new(broker_id, raw_id, source=source)
    elif action == "keep":
        result = review_queue.draft_keep(broker_id, raw_id, source=source)
    elif action == "keepold":
        # Khanh 20/11: "Bỏ tin mới, giữ căn cũ" + the answer to "Căn này vẫn còn trống?".
        old_id, available = body.get("old_id"), body.get("available")
        if (old_id is not None and not isinstance(old_id, str)) or not isinstance(available, bool):
            return {"ok": False, "error": "bad_target", "error_vi": ""}, 400
        result = review_queue.dup_keep_old(broker_id, raw_id, old_id, still_available=available,
                                           source=source)
    elif action == "update":
        old_id = body.get("old_id")
        if old_id is not None and not isinstance(old_id, str):
            return {"ok": False, "error": "bad_target", "error_vi": ""}, 400
        # DUPUPDATE2 L3: no accept_fields = take every new value (the bot's "Cập nhật tất cả");
        # a list = only those changed fields (the L4 compare screen). Never the old conflicts.
        accept = body.get("accept_fields")
        if accept is None:
            accept = review_queue.dupupdate.ALL_CHANGES
        elif isinstance(accept, list) and all(isinstance(f, str) for f in accept):
            accept = set(accept)
        else:
            return {"ok": False, "error": "bad_target", "error_vi": ""}, 400
        # DUPUPDATE2 L4b: the "Sẽ tự thêm" ticks; not sent = fill all + add the photos.
        choice = review_queue.dupupdate.choice_from_request(body)
        if choice is None:
            return {"ok": False, "error": "bad_target", "error_vi": ""}, 400
        if kind == "draft":
            result = review_queue.draft_update(broker_id, raw_id, old_id, source=source)
        else:
            result = review_queue.dup_update(broker_id, raw_id, old_id, source=source,
                                             accept_fields=accept, **choice)
    else:  # delete
        result = review_queue.delete_draft(broker_id, raw_id, source=source)
    if not result.get("ok"):
        return _error(result)
    return _public(result), 200


def _public(result):
    """Only what the page needs: no rows, no internal ids of consumed records."""
    keep = ("ok", "listing_id", "hold_id", "open", "added", "left", "total", "kept", "draft_id", "kind",
            "text_vi")
    out = {key: result[key] for key in keep if key in result}
    detail = result.get("result")
    if isinstance(detail, dict) and "conflicts" in detail:
        out["conflicts"] = len(detail.get("conflicts") or [])
    out.setdefault("ok", True)
    return out
