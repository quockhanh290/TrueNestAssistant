"""HUBSLIM 10/12: every Today item by type, for the hub tiles and the /today screen.

Reuses db.today and does not copy its rules or its wording: today_items() still gives the
capped list the bot uses; here the same readers run once more with no cap. Head/tail types
(canxem, pending_viewings, xbroker) are never dropped by today_items(), so they are taken
from it verbatim (their text, including any translation wrapper, stays in one place).
"""
import re

from . import today, vntime

# Hub priority = display order. A "kind" is one tile on the hub / one group row type on /today.
KIND_ORDER = ("canxem", "pending_viewings", "viewing", "stale", "fresh_soon", "missing_info", "followup", "xbroker")
_HEAD_TAIL = ("canxem", "pending_viewings", "xbroker")
_TIME = re.compile(r"^(\d{2}:\d{2})")


def _now_pair(now):
    if now is None:
        now_vn = vntime.now()
    elif isinstance(now, (int, float)):
        now_vn = vntime.from_ts(now)
    else:
        now_vn = now.astimezone(vntime.VN_TZ) if now.tzinfo else now.replace(tzinfo=vntime.VN_TZ)
    return now_vn, vntime.to_ts(now_vn)


def _with_extras(item, broker_id, now_ts):
    out = dict(item)
    kind = out.get("kind")
    if kind == "viewing":
        m = _TIME.match(out.get("sub_base") or "")
        out["time"] = m.group(1) if m else ""
        base = out.get("sub_base") or ""
        out["listing_title"] = base.split(" · ", 1)[1] if m and " · " in base else ("" if m else base)
    elif kind in ("stale", "fresh_soon", "missing_info"):
        out["count"] = int((out.get("args") or {}).get("n") or 0)
    elif kind == "followup":
        cs = today.followup_clients_for(broker_id, limit=None, now=now_ts)
        c = cs[0] if cs else {}
        at = c.get("last_contact_at") or c.get("created_at") or now_ts
        out["days"] = int(max(0, now_ts - at) // 86400)
        out["count"] = len(cs)
    return out


def today_all(broker_id, now=None, capped=None):
    """{"items": every row in hub order, "kinds": one row per type, "total": number of rows}.

    kinds[viewing] is the nearest viewing that has not passed (else the first of the day).
    followup stays the single first client, exactly as today_items() picks it.
    TODAYFIX 13/12: `capped` = the caller's own today_items() result, so one request counts "Cần xem" once.
    """
    now_vn, now_ts = _now_pair(now)
    if capped is None:
        capped = today.today_items(broker_id, now=now_ts)
    by_kind = {k: [] for k in KIND_ORDER}
    for item in capped:
        if item.get("kind") in _HEAD_TAIL:
            by_kind[item["kind"]].append(item)
    for item in today._today_slots(broker_id, now_vn, now_ts, 10 ** 6):
        if item.get("kind") in by_kind:
            by_kind[item["kind"]].append(item)
    items, kinds = [], []
    for kind in KIND_ORDER:
        rows = [_with_extras(i, broker_id, now_ts) for i in by_kind[kind]]
        if not rows:
            continue
        items.extend(rows)
        pick = next((r for r in rows if r.get("state") != "past"), rows[0])
        kinds.append(pick)
    # total = real rows (what /today lists), not the number of types; the hub tile rule uses len(kinds)
    return {"items": items, "kinds": kinds, "total": len(items)}
