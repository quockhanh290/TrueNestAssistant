"""NENLAM9 12/12: đọc tín hiệu cho 9 loại thẻ mới (chỉ SELECT; DB bot + market.db chế độ chỉ đọc).

Không dùng hàm đọc trường của db/market/listings.py (phiên MKFIELDS đang sửa): thời hạn đọc thẳng
``parsed.min_lease_months``. Mọi khối đọc lỗi/thiếu bảng thì coi như không có tín hiệu.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from db import vntime

from . import cards_new as N

OPEN_CLIENT_EXCLUDE = ("deposited", "contracted", "rented", "cancelled")
MONTH_DAYS = 30.44


def _bed(parsed):
    if parsed.get("property_type") == "studio":
        return "studio"
    try:
        n = float(parsed.get("bedrooms"))
    except (TypeError, ValueError):
        return None
    return "studio" if n == 0 else "1" if n == 1 else "2" if n == 2 else "3+"


def _bed_choice(choice):
    if choice == "studio":
        return "studio"
    try:
        n = int(float(choice))
    except (TypeError, ValueError):
        return None
    return "studio" if n == 0 else "1" if n == 1 else "2" if n == 2 else "3+"


def _json(value, default):
    if isinstance(value, (list, dict)):
        return value
    try:
        out = json.loads(value or "")
    except (TypeError, ValueError):
        return default
    return out if isinstance(out, type(default)) else default


def _int(value):
    try:
        out = int(float(value))
    except (TypeError, ValueError):
        return None
    return out if out > 0 else None


def broker_listings(broker_id, path=None, every_status=False):
    """Căn của môi giới: id, title, price_m, bed, district, photos, lease (tháng tối thiểu), pets_ok."""
    from db.listings import list_broker_listings
    from db.listing_rules import AVAILABLE_LISTING_STATUSES, listing_display_name, listing_pet_policy
    rows = list_broker_listings(broker_id, limit=100000, statuses=None if every_status else AVAILABLE_LISTING_STATUSES,
                               path=path)
    out = []
    for row in rows:
        parsed = row.get("parsed") or {}
        try:
            price_m = float(parsed.get("price_vnd")) / 1_000_000
        except (TypeError, ValueError):
            price_m = None
        out.append({"id": row["id"], "title": listing_display_name(parsed), "price_m": price_m,
                    "bed": _bed(parsed), "district": parsed.get("district"),
                    "photos": len(row.get("photos") or []), "lease": _int(parsed.get("min_lease_months")),
                    "pets_ok": listing_pet_policy(parsed) in ("allowed", "small_only"),
                    "status": row.get("status")})
    return out


def _clients(conn, broker_id):
    from db.client_rules import client_bedroom_choices
    marks = ",".join("?" * len(OPEN_CLIENT_EXCLUDE))
    out = []
    for r in conn.execute(f"SELECT * FROM clients WHERE broker_id=? AND status NOT IN ({marks}) ORDER BY id",
                          (broker_id, *OPEN_CLIENT_EXCLUDE)):
        d = dict(r)
        beds = {b for b in (_bed_choice(x) for x in client_bedroom_choices(d)) if b}
        areas = set(_json(d.get("accepted_areas"), []))
        if d.get("district"):
            areas.add(d["district"])
        try:
            budget = float(d["budget_max"]) / 1_000_000 if d.get("budget_max") else None
        except (TypeError, ValueError):
            budget = None
        out.append({"id": d["id"], "name": (d.get("name") or "").strip() or "?", "beds": beds, "areas": areas,
                    "budget_m": budget, "lease": _int(d.get("lease_months")),
                    "sent": [str(s.get("id")) for s in _json(d.get("sent_listings"), []) if isinstance(s, dict)]})
    return out


def budget_gap(clients, listings):
    """N6: mỗi khách đang mở, căn cùng khu + loại phòng có giá cao hơn trần ngân sách ≤ 1 tr (gần nhất)."""
    out = []
    for c in clients:
        if not c["budget_m"]:
            continue
        best = None
        for lst in listings:
            if not lst["price_m"] or lst["bed"] not in c["beds"] or lst["district"] not in c["areas"]:
                continue
            gap = round(lst["price_m"] - c["budget_m"], 3)
            if 0 < gap <= N.N6_GAP_MAX + 1e-9 and (best is None or gap < best[0]):
                best = (gap, lst)
        if best:
            out.append({"client": {"id": c["id"], "name": c["name"]}, "listing": best[1],
                        "budget_m": c["budget_m"], "gap_m": best[0]})
    return sorted(out, key=lambda s: (s["gap_m"], str(s["client"]["id"])))


def lease_gap(clients, all_listings, shared):
    """N3b: khách cần ít tháng hơn mức thuê tối thiểu của căn đã gửi cho chính khách đó."""
    by_id = {str(lst["id"]): lst for lst in all_listings}
    out = []
    for c in clients:
        if not c["lease"]:
            continue
        sent = list(dict.fromkeys(c["sent"] + shared.get(str(c["id"]), [])))
        worst = None
        for lid in sent:
            lst = by_id.get(lid)
            if lst and lst["lease"] and lst["lease"] > c["lease"] and (worst is None or lst["lease"] > worst["lease"]):
                worst = lst
        if worst:
            out.append({"client": {"id": c["id"], "name": c["name"]}, "listing": worst,
                        "want": c["lease"], "need": worst["lease"]})
    return out


def _shares(conn, broker_id):
    try:
        return [dict(r) for r in conn.execute(
            "SELECT token, client_id, listing_ids, created_at, expires_at, cancelled_at, view_count "
            "FROM share_pages WHERE broker_id=?", (broker_id,))]
    except sqlite3.Error:
        return []


def unopened(clients, shares, now_ts):
    """N7: trang /s/ gửi khách đang mở ≥ 48 giờ (trong 14 ngày) mà 0 lượt mở; days = trang mới nhất."""
    names = {str(c["id"]): c for c in clients}
    latest = {}
    for s in shares:
        cid = str(s.get("client_id") or "")
        if cid not in names or s.get("cancelled_at"):
            continue
        age_h = (now_ts - float(s["created_at"])) / 3600.0
        if age_h > 14 * 24:
            continue
        if age_h < N.N7_HOURS or int(s.get("view_count") or 0) > 0:
            latest[cid] = None          # có trang mới hơn 48 giờ hoặc đã mở: khách này chưa cần nhắc
            continue
        if cid in latest and latest[cid] is None:
            continue
        days = int(age_h // 24)
        latest[cid] = days if cid not in latest else min(latest[cid], days)
    rows = [{"id": names[cid]["id"], "name": names[cid]["name"], "days": d} for cid, d in latest.items() if d is not None]
    if not rows:
        return None
    rows.sort(key=lambda r: (r["days"], str(r["id"])))
    return {"clients": rows, "days": rows[0]["days"]}


def lease_end(conn, broker_id, all_listings, clients_all, now_ts):
    """N10: deal đã chốt + thời hạn (khách ghi, không có thì tháng tối thiểu của căn); hết trong ≤ 45 ngày."""
    by_id = {str(lst["id"]): lst for lst in all_listings}
    out = []
    try:
        deals = [dict(r) for r in conn.execute(
            "SELECT id, client_id, listing_id, closed_at FROM deals WHERE broker_id=?", (broker_id,))]
    except sqlite3.Error:
        return out
    for d in deals:
        lst = by_id.get(str(d.get("listing_id") or ""))
        if not lst:
            continue
        months = clients_all.get(str(d.get("client_id") or "")) or lst["lease"]
        if not months:
            continue
        days_left = int((float(d["closed_at"]) + months * MONTH_DAYS * 86400 - now_ts) // 86400)
        if 0 < days_left <= N.N10_DAYS:
            out.append({"deal_id": d["id"], "listing": lst, "months": months, "days_left": days_left})
    return sorted(out, key=lambda s: s["days_left"])


def price_result(conn, broker_id, listings, now_ts):
    """N11: căn hạ giá 7–14 ngày trước; lượt mở trang căn 7 ngày sau so với 7 ngày trước lần hạ."""
    from db import funnel
    from db.listing_report import _view_days
    out = []
    for lst in listings:
        try:
            rows = conn.execute(
                "SELECT old_value, new_value, changed_at FROM listing_changes WHERE listing_id=? "
                "AND field='parsed.price_vnd' AND changed_at>=? AND changed_at<=? ORDER BY changed_at DESC",
                (str(lst["id"]), now_ts - 14 * 86400, now_ts - 7 * 86400)).fetchall()
        except sqlite3.Error:
            return out
        for old, new, at in rows:
            try:
                old_m, new_m = float(json.loads(old)) / 1e6, float(json.loads(new)) / 1e6
            except (TypeError, ValueError):
                continue
            if new_m >= old_m:
                continue
            at = float(at)
            try:
                days = _view_days(conn, broker_id, str(lst["id"]), funnel.vn_day(at - 7 * 86400),
                                  funnel.vn_day(at + 7 * 86400), at - 7 * 86400, at + 7 * 86400)
            except sqlite3.Error:
                days = {}
            cut = funnel.vn_day(at)
            before = sum(n for d, n in days.items() if d < cut)
            after = sum(n for d, n in days.items() if d >= cut)
            out.append({"listing": lst, "old_m": round(old_m, 2), "new_m": round(new_m, 2),
                        "before": before, "after": after})
            break
    return sorted(out, key=lambda s: -(s["after"] - s["before"]))


def _market_ro(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro&immutable=1"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    return con


def demand(market, listings):
    """N5: bài khách 7 ngày tới data_day, cùng khu + loại phòng, ngân sách ≥ giá căn; căn nhiều khách nhất."""
    path, day = market.get("path"), (market.get("meta") or {}).get("data_day")
    if not path or not day:
        return None
    try:
        end = dt.date.fromisoformat(day)
    except ValueError:
        return None
    days = [(end - dt.timedelta(days=6 - i)).isoformat() for i in range(7)]
    try:
        with closing(_market_ro(path)) as con:
            posts = [(r["day"], r["bed"], r["budget_m"], _json(r["districts"], []))
                     for r in con.execute("SELECT day, bed, budget_m, districts FROM demand_post WHERE day>=? AND day<=? "
                                          "AND budget_m IS NOT NULL", (days[0], days[-1]))]
    except (sqlite3.Error, OSError):
        return None
    best = None
    for lst in listings:
        if not lst["price_m"] or not lst["bed"] or not lst["district"]:
            continue
        per = {d: 0 for d in days}
        for d, bed, budget, districts in posts:
            if bed == lst["bed"] and lst["district"] in districts and float(budget) >= lst["price_m"]:
                per[d] += 1
        week_n, day_n = sum(per.values()), per[days[-1]]
        if (day_n >= N.N5_DAY_MIN or week_n >= N.N5_WEEK_MIN) and (best is None or (week_n, day_n) > (best["week_n"], best["day_n"])):
            best = {"listing": lst, "days": [(d, per[d]) for d in days], "day_n": day_n, "week_n": week_n}
    return best


def _week_val(market, metric, dim):
    row = (market.get("week") or {}).get((metric, dim))
    return None if not row or row.get("value") is None else float(row["value"])


def photos(market, listings):
    """N1: căn < 5 ảnh (ít ảnh nhất trước); ask_pct = % bài khách tuần xin thêm ảnh."""
    ask = _week_val(market, "topic_pct", "ask_photos")
    few = sorted([lst for lst in listings if lst["photos"] < N.FEW_PHOTOS], key=lambda x: (x["photos"], str(x["id"])))
    return [{"listing": lst, "photos": lst["photos"], "ask_pct": ask} for lst in few]


def lease_edge(market, listings):
    """N3a: mọi căn đang chào đều ghi thời hạn."""
    if not listings or any(not lst["lease"] for lst in listings):
        return None
    return {"ask_pct": _week_val(market, "topic_pct", "lease_term"),
            "field_pct": _week_val(market, "field_pct", "contract_term"),
            "n": len(listings), "first_id": listings[0]["id"]}


def pets(market, listings):
    """N9 chủ đề thú cưng: số khách = % bài nêu thú cưng × số bài tuần; tin cho nuôi trên 100 tin."""
    pct, per100 = _week_val(market, "topic_pct", "pets"), _week_val(market, "field_pct", "pets_allowed")
    total = _week_val(market, "demand_n", "")
    mine = [lst for lst in listings if lst["pets_ok"]]
    if pct is None or per100 is None or total is None or not mine:
        return None
    return {"renters": int(round(pct * total / 100.0)), "per100": int(round(per100)),
            "need_per100": int(round(pct)), "mine": len(mine), "first_id": mine[0]["id"]}


def collect(broker_id, market, now=None, path=None):
    """Bộ tín hiệu đủ cho new_cards(); market None thì chỉ tín hiệu của riêng môi giới."""
    from db.core import connect
    now = now or vntime.now()
    now_ts = now.timestamp()
    listings = [x for x in broker_listings(broker_id, path=path) if x["price_m"] and x["price_m"] > 0]
    out = {}
    with closing(connect(path)) as conn:
        try:
            clients = _clients(conn, broker_id)
            lease_all = {str(r[0]): _int(r[1]) for r in conn.execute(
                "SELECT id, lease_months FROM clients WHERE broker_id=?", (broker_id,))}
        except sqlite3.Error:
            clients, lease_all = [], {}
        all_listings = broker_listings(broker_id, path=path, every_status=True)
        shares = _shares(conn, broker_id)
        shared = {}
        for s in shares:
            if s.get("client_id"):
                shared.setdefault(str(s["client_id"]), []).extend(str(x) for x in _json(s.get("listing_ids"), []))
        out["budget_gap"] = budget_gap(clients, listings)
        out["lease_gap"] = lease_gap(clients, all_listings, shared)
        out["unopened"] = unopened(clients, shares, now_ts)
        out["lease_end"] = lease_end(conn, broker_id, all_listings, lease_all, now_ts)
        out["result"] = price_result(conn, broker_id, listings, now_ts)
    if market:
        out["demand"] = demand(market, listings)
        out["photos"] = photos(market, listings)
        out["lease_edge"] = lease_edge(market, listings)
        out["pets"] = pets(market, listings)
    return out
