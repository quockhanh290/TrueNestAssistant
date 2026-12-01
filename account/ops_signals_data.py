"""OPSACT turn 5: data signals (S20 kho_wait, S23 photo_fail, S06b report_wait), hide/show a listing (C08),
and the two numbers the reports read (S22 expired duplicate questions, S28 fee revenue).

Logic only (rules, reads, texts, state changes); no Telegram, no HTTP, no DOM. Spec: .coord/opsact/spec-5.md.
`hide_listing` / `show_listing` are shared by the ops bot buttons and the mini app; they check the admin themselves.
"""
from __future__ import annotations

import json
import time
from contextlib import closing

import db
from core import config
from db import ai_budget_overrides, pair_events, vntime
from db.core import connect
from db.listings import LISTING_STATUSES

HOUR = 3600
DAY = 86400
KHO_WAIT_AFTER = 3 * DAY
REPORT_WAIT_AFTER = 24 * HOUR
PHOTO_FAIL_MIN = 5
DEAD_STATUSES = ("draft", "pending_info", "rented", "expired", "deleted")
NOT_RESTORABLE = ("expired", "deleted")


def _day(ts):
    return vntime.from_ts(ts).date().isoformat()


def _name(broker_id, path):
    broker = db.get_broker(broker_id, path=path) or {}
    return str(broker.get("display_name") or broker.get("username") or broker_id)


# ------------------------------------------------------------------ S20 kho_wait

def _kho_review_url():
    from db import kho_review
    base = str(getattr(config, "WEBAPP_URL", "") or "")
    return base.rstrip("/") + kho_review.webapp_path(kho_review.REVIEW_PATH) if base.startswith("https://") else ""


def kho_wait(now, path=None):
    from db import kho_review
    with closing(connect(path)) as conn:
        rows = kho_review._open_pairs(conn)      # open and not yet labeled, same rule as the review screen
    old = [r for r in rows if float(r["first_seen"] or now) < now - KHO_WAIT_AFTER]
    if not old:
        return []
    day = _day(now)
    data = {"pairs": len(old), "oldest": min(float(r["first_seen"]) for r in old), "url": _kho_review_url()}
    return [{"key": f"kho_wait:{day}", "signal": "kho_wait", "target": day, "data": data}]


# ------------------------------------------------------------------ S23 photo_fail

def photo_fail(now, path=None):
    try:
        with closing(connect(path)) as conn:
            n = conn.execute("SELECT COUNT(*) FROM photo_upload_retries WHERE status='failed' AND updated_at>=?",
                             (now - HOUR,)).fetchone()[0]
    except Exception:
        return []                                  # table not created yet: nothing failed
    if n < PHOTO_FAIL_MIN:
        return []
    day = _day(now)
    return [{"key": f"photo_fail:{day}", "signal": "photo_fail", "target": day, "data": {"n": int(n)}}]


# ------------------------------------------------------------------ S06b report_wait

def report_wait(now, path=None):
    marks = ",".join("?" for _ in DEAD_STATUSES)
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT r.id,r.listing_id,r.broker_id,r.reason,r.created_at,l.parsed,l.status AS listing_status "
                "FROM listing_reports r JOIN tg_listings l ON l.id=r.listing_id "
                f"WHERE r.reviewed=0 AND l.status NOT IN ({marks}) ORDER BY r.created_at,r.id",
                DEAD_STATUSES).fetchall()
    except Exception:
        return []
    oldest = {}
    for row in rows:
        oldest.setdefault(row["listing_id"], row)          # oldest report of each listing
    out = []
    for row in oldest.values():
        if float(row["created_at"]) > now - REPORT_WAIT_AFTER:
            continue
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        data = {"report_id": row["id"], "listing_id": row["listing_id"], "listing_status": row["listing_status"],
                "broker_id": row["broker_id"], "name": _name(row["broker_id"], path),
                "code": parsed.get("building_name") or parsed.get("district") or "Tin đăng",
                "reason": db.REPORT_REASON_VI.get(row["reason"], row["reason"]),
                "hours": int((now - float(row["created_at"])) // HOUR)}
        out.append({"key": f"report_wait:{row['id']}", "signal": "report_wait",
                    "target": str(row["id"]), "data": data})
    return out


READERS = (kho_wait, photo_fail, report_wait)


# ------------------------------------------------------------------ texts

def _parts(first, ignored, todo):
    return f"{first}\n\n{ignored}\n\n{todo}"


def _text_kho_wait(d):
    return _parts(f"🧩 Kho có {int(d.get('pairs') or 0)} cặp tin chờ chấm quá 3 ngày, "
                  f"cũ nhất từ {vntime.fmt(d.get('oldest') or 0, '%d/%m')}.",
                  "Nếu bỏ mặc: tin trùng giữa các môi giới vẫn hiện thành nhiều thẻ trên /kho.",
                  "Nên làm: mở Quản trị chấm cùng căn hay khác căn.")


def _text_photo_fail(d):
    return _parts(f"📷 {int(d.get('n') or 0)} ảnh lỗi hẳn trong 1 giờ qua (đã hết lượt thử).",
                  "Nếu bỏ mặc: căn đăng thiếu ảnh, khách thấy căn trống.",
                  "Nên làm: xem log, khởi động lại bot nếu lỗi tải từ Telegram.")


def _text_report_wait(d):
    return _parts(f"🏚️ Căn {d.get('code')} của {d.get('name')} bị báo ảo ({d.get('reason')}), "
                  f"chờ duyệt {int(d.get('hours') or 0)} giờ.",
                  "Nếu bỏ mặc: khách gặp căn ảo, hoặc môi giới bị phạt oan.",
                  "Nên làm: xem rồi ẩn căn nếu đúng là căn ảo.")


TEXTS = {"kho_wait": _text_kho_wait, "photo_fail": _text_photo_fail, "report_wait": _text_report_wait}


def _labels_kho_wait(d):
    url = str(d.get("url") or "")
    return [("Chấm ngay", {"web_app": {"url": url}})] if url.startswith("https://") else []


def _labels_report_fake(d):
    from account import ops_signals_ai
    return list(ops_signals_ai.LABELS["report_fake"](d)) + [("Ẩn căn", "hide")]


LABELS = {
    "kho_wait": _labels_kho_wait,
    "photo_fail": lambda d: [("Xem log", "logs"), ("Khởi động lại bot", "restart")],
    "report_wait": lambda d: [("Ẩn căn", "hide")],
    "report_fake": _labels_report_fake,
}


# ------------------------------------------------------------------ hide / show a listing (C08)

def _audit(path, action, listing_id, actor, now, ok, kind):
    with closing(connect(path)) as conn:
        ai_budget_overrides.audit(conn, action, listing_id, actor, now, ok, kind)
        conn.commit()


def _answer(path, action, listing_id, actor, now, kind):
    _audit(path, action, listing_id, actor, now, kind == "ok", kind)
    return {"ok": kind == "ok", "kind": kind}


def _move(listing_id, old, new, now, path):
    """One conditional UPDATE (status must still be `old`) plus its tg_events row in the same transaction."""
    with closing(connect(path)) as conn:
        won = conn.execute("UPDATE tg_listings SET status=?, updated_at=? WHERE id=? AND status=?",
                           (new, now, listing_id, old)).rowcount
        if won:
            conn.execute("INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at) "
                         "VALUES (?, ?, ?, 'admin', ?)", (listing_id, old, new, now))
            pair_events.on_listing_status(conn, listing_id, old, new, "admin", now)
            conn.commit()
            return "ok"
        conn.rollback()
        exists = conn.execute("SELECT 1 FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    return "changed" if exists else "not_found"


def hide_listing(listing_id, seen_status, actor, now=None, path=None):
    now = time.time() if now is None else now
    if not config.is_admin(actor):
        return _answer(path, "hide", listing_id, actor, now, "not_admin")
    if seen_status in NOT_RESTORABLE or seen_status not in LISTING_STATUSES:
        kind = "changed"
    else:
        kind = _move(listing_id, seen_status, "expired", now, path)
    return _answer(path, "hide", listing_id, actor, now, kind)


def show_listing(listing_id, restore_status, actor, now=None, path=None):
    now = time.time() if now is None else now
    if not config.is_admin(actor):
        return _answer(path, "unhide", listing_id, actor, now, "not_admin")
    if restore_status in NOT_RESTORABLE or restore_status not in LISTING_STATUSES:
        return _answer(path, "unhide", listing_id, actor, now, "bad_status")
    return _answer(path, "unhide", listing_id, actor, now, _move(listing_id, "expired", restore_status, now, path))


def _hide(d, actor, now, path):
    result = hide_listing(d.get("listing_id"), d.get("listing_status"), actor, now=now, path=path)
    result["text"] = "Đã ẩn căn"
    return result


def _unhide(d, actor, now, path):
    result = show_listing(d.get("listing_id"), d.get("listing_status"), actor, now=now, path=path)
    result["text"] = "Đã hiện lại căn"
    return result


def _command(op, text):
    def run(d, actor, now, path):
        return {"ok": True, "kind": "run", "text": text, "run": {"op": op, "target": "broker"}}
    return run


def _hide_entry():
    # "sent": the CAS uses the status the admin saw when the message went out (d.listing_status), not a fresh read.
    return {"run": _hide, "confirm": True, "sent": True, "undo": "unhide", "undo_label": "Hiện lại",
            "confirm_tail": "Có thể Hiện lại sau."}   # Khanh 23/11: Ẩn căn has Hiện lại, so not "Không hoàn tác được."


ACTIONS = {
    ("report_wait", "hide"): _hide_entry(),
    ("report_wait", "unhide"): {"run": _unhide, "undo_of": "hide"},
    ("report_fake", "hide"): _hide_entry(),
    ("report_fake", "unhide"): {"run": _unhide, "undo_of": "hide"},
    ("photo_fail", "logs"): {"run": _command("logs", "Đã lấy log"), "confirm": False, "keep": True,
                             "undo": None, "undo_label": None},
    ("photo_fail", "restart"): {"run": _command("restart", "Đã gửi lệnh khởi động lại"), "confirm": True,
                                "keep": True, "undo": None, "undo_label": None},
}


# ------------------------------------------------------------------ numbers for the reports (S22, S28)

def expired_duplicate_questions(now, path=None):
    """Duplicate questions that timed out in the last 24 hours (status 'expired'; 'stale' and 'answered' are not)."""
    try:
        with closing(connect(path)) as conn:
            return int(conn.execute("SELECT COUNT(*) FROM listing_duplicate_holds WHERE status='expired' "
                                    "AND updated_at>=?", (now - DAY,)).fetchone()[0])
    except Exception:
        return 0


def fee_revenue(since, path=None):
    """(deals, vnd): the fee of paid deals closed since `since`, waived fees left out (no payment-time column)."""
    from db import deal_source, gate
    try:
        with closing(connect(path)) as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM deals WHERE paid=1 AND closed_at>=?", (since,))]
    except Exception:
        return 0, 0
    rows = [r for r in rows if not gate.deal_fee_waived(r, path=path)]
    return len(rows), sum(deal_source.deal_fee_vnd(r) for r in rows)
