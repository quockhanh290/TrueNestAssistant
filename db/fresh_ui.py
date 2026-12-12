"""AVAIL «UI độ tươi» (11/12/2026): màu/nhãn tuổi của căn theo mốc P (ưu tiên), W (báo trước), Z (ẩn), nhóm «căn sắp hết
ưu tiên» (vàng) và xác nhận hàng loạt. Tất cả sau công tắc AVAIL_FRESH_UI_ENABLED (mặc định TẮT) và cần AVAIL_ENABLED.

n = số ngày nguyên kể từ mốc tươi riêng (listings.fresh_ts, như availability.own_state).
xanh 0 ≤ n ≤ P−W−1 · vàng P−W ≤ n ≤ P · đỏ P+1 (n > Z vẫn đỏ, kèm hidden). Chỉ căn submitted/uncertain có khối.
Phạm vi + hợp đồng: docs/design/availability-fresh-ui-scope-2026-12-11.md."""
import time
from contextlib import closing

from . import fresh_text
from .core import connect, reuse_connections

DAY = 86400.0
LIVE_STATUSES = ("submitted", "uncertain")
MAX_BULK = 50


def enabled(path=None):
    try:
        from . import availability, settings
        return bool(availability.enabled(path) and settings.get("AVAIL_FRESH_UI_ENABLED", path))
    except Exception:
        return False


def config(path=None):
    """{"p", "w", "z"} read from Quản trị; W is kept below P even if a stored value is stale."""
    from . import settings
    p = int(settings.get("AVAIL_PRIORITY_DAYS", path))
    w = int(settings.get("AVAIL_WARN_DAYS", path))
    z = int(settings.get("AVAIL_HIDE_DAYS", path))
    return {"p": p, "w": max(1, min(w, p - 1)), "z": z}


def age_days(row, now=None):
    from . import listings
    now = time.time() if now is None else now
    base = listings.confirmed_ts(row) or row.get("created_at") or now
    return max(0, int((now - listings.fresh_ts(dict(row, confirmed_at=base))) / DAY))


def level_of(n, cfg):
    if n <= cfg["p"] - cfg["w"] - 1:
        return "green"
    return "yellow" if n <= cfg["p"] else "red"


def row_block(row, now=None, cfg=None, path=None):
    """The "fresh" block of a listing row, or None (not a live status). Caller checks enabled() first."""
    if not row or row.get("status") not in LIVE_STATUSES:
        return None
    cfg = cfg or config(path)
    n = age_days(row, now)
    code = "fresh.agotoday" if n == 0 else "fresh.ago"
    return {"level": level_of(n, cfg), "days": n,
            "text": fresh_text.text(code, "vi", n=n), "text_en": fresh_text.text(code, "en", n=n),
            "hidden": n > cfg["z"]}


def yellow_rows(broker_id, now=None, path=None):
    """The broker's live listings whose level is yellow (priority ending soon), oldest first."""
    from . import listings
    now = time.time() if now is None else now
    cfg = config(path)
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT * FROM tg_listings WHERE broker_id=? AND status IN (%s)"
                            % ",".join("?" * len(LIVE_STATUSES)), (broker_id, *LIVE_STATUSES)).fetchall()
    out = []
    for raw in rows:
        row = listings._listing_dict(raw)
        n = age_days(row, now)
        if level_of(n, cfg) == "yellow":
            out.append((n, row))
    out.sort(key=lambda pair: -pair[0])
    return [row for _, row in out]


def hub_item(rows):
    """The «{n} căn sắp hết ưu tiên» Today kind (replaces «stale» when the switch is on)."""
    n = len(rows)
    return {"kind": "fresh_soon", "label": fresh_text.text("fresh.fall", "vi", n=n), "sub": "",
            "label_tpl": fresh_text.TEXTS["fresh.fall"]["vi"], "args": {"n": n},
            "ids": [str(r["id"]) for r in rows], "count": n, "target": "/listings/fresh"}


def screen(broker_id, summary, now=None, path=None):
    """GET /api/listings/fresh. summary(row) -> the listing_summary dict (supplied by webapp.api)."""
    if not enabled(path):
        return {"enabled": False, "items": []}
    cfg = config(path)
    rows = yellow_rows(broker_id, now, path)
    items = [summary(r) for r in rows]
    return {"enabled": True, "p": cfg["p"], "w": cfg["w"], "z": cfg["z"], "n": len(items), "items": items,
            "explain": fresh_text.pair("fresh.explain", p=cfg["p"], z=cfg["z"]),
            "legend": fresh_text.pair("fresh.lgtxt", z=cfg["z"]),
            "title": fresh_text.pair("fresh.btitle"), "faq": fresh_text.pair("fresh.faq"),
            "button": fresh_text.pair("fresh.allavail", n=len(items))}


def bulk_confirm(broker_id, ids, now=None, path=None):
    """POST /api/listings/confirm-available: «still available» for the broker's own yellow/red listings, in one
    transaction (RefreshBatch). -> {"ok": [...], "failed": [{"id","kind"}], "skipped": [{"id","reason"}]}."""
    from . import listing_rules, listings
    from .listings import RefreshBatch
    now = time.time() if now is None else now
    cfg = config(path)
    ok, failed, skipped, todo = [], [], [], []
    with reuse_connections():
        for lid in dict.fromkeys(str(i) for i in ids):
            row = listings.get_listing(lid, path=path)
            if not row or row.get("broker_id") != broker_id or row.get("status") == "deleted":
                skipped.append({"id": lid, "reason": "not_owner"})
            elif row.get("status") not in LIVE_STATUSES:
                skipped.append({"id": lid, "reason": "status"})
            elif level_of(age_days(row, now), cfg) == "green":
                skipped.append({"id": lid, "reason": "not_due"})
            else:
                todo.append(lid)
        batch = RefreshBatch(path)
        added = []
        for lid in todo:
            try:
                res = listing_rules.refresh_listing(broker_id, lid, source="bulk", check_velocity=False,
                                                    log_source="bulk", batch=batch)
            except Exception:
                failed.append({"id": lid, "kind": "error"})
                continue
            if res.get("ok"):
                added.append(lid)
            else:
                failed.append({"id": lid, "kind": res.get("kind") or "failed"})
        try:
            batch.flush()
            ok = added
        except Exception:
            failed.extend({"id": lid, "kind": "error"} for lid in added)
    return {"ok": ok, "failed": failed, "skipped": skipped}

