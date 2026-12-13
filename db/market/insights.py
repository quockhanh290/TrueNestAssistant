"""Luật chọn phát hiện của bản tin tuần (đặc tả 14.4). Hàm thuần: không đọc DB, không đọc giờ."""
from __future__ import annotations

import math

from .copy import TOPIC_LABELED

DISTRICTS = ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Hoà Vang", "Hội An")
BEDS = ("studio", "1", "2", "3+")

PARAMS = {
    "MIN_DEMAND_N": 30,
    "LEASE_ASK_MIN": 30.0,
    "LEASE_FIELD_MAX": 15.0,
    "LEASE_FOREIGN_MIN_N": 10,
    "GAP_MIN_N": 30,
    "GAP_MIN_M": 2.0,
    "AREA_MIN_CLIENTS": 5,     # MARKETVIZ2 13/12: thẻ Khu cần ≥ 5 khách nêu khu
    "FOREIGN_MIN_N": 30,
    "FOREIGN_ASK_MIN": 20.0,
    "FOREIGN_FIELD_MAX": 10.0,
    "Z_MIN": 2.0,
    "TREND_MIN_PREV_N": 30,
}


def _val(week, metric, dim=""):
    row = week.get((metric, dim))
    return None if not row or row.get("value") is None else row["value"]


def _n(week, metric, dim=""):
    row = week.get((metric, dim))
    return 0 if not row or row.get("n") is None else row["n"]


def _lease(week, p, demand_n):
    ask = _val(week, "topic_pct", "lease_term")
    field = _val(week, "field_pct", "contract_term")
    foreign_n = _val(week, "foreign_n") or 0
    if ask is None or field is None or ask < p["LEASE_ASK_MIN"] or field > p["LEASE_FIELD_MAX"]:
        return None
    if foreign_n < p["LEASE_FOREIGN_MIN_N"]:
        return None
    others = [_val(week, "topic_pct", t) for t in TOPIC_LABELED]
    if any(v is not None and v > ask for v in others):
        return None
    foreign_pct = _val(week, "foreign_topic_pct", "lease_term") or 0
    return {"ask_pct": ask, "field_pct": field, "foreign_pct": foreign_pct}


def _gap(week, p):
    best = None
    for bed in BEDS:
        budget, supply = _val(week, "budget_median", bed), _val(week, "apt_median", bed)
        share = _val(week, "budget_ge_apt", bed)
        if budget is None or supply is None or share is None:
            continue
        if _n(week, "budget_median", bed) < p["GAP_MIN_N"] or _n(week, "apt_median", bed) < p["GAP_MIN_N"]:
            continue
        gap = round(supply - budget, 6)
        if gap < p["GAP_MIN_M"]:
            continue
        if best is None or gap > best[0]:
            best = (gap, bed, budget, supply, share)
    if best is None:
        return None
    gap, bed, budget, supply, share = best
    return {"bed": bed, "budget_median": budget, "supply_median": supply,
            "gap": math.floor(2 * gap + 0.5) / 2, "share_ge": share}


def area_rows(week, min_clients=None):
    """MARKETVIZ2 13/12 (Khanh duyệt): thước khu = số khách trên 100 tin của khu.
    khách = số bài khách nêu khu đó (district_demand_pct × số bài có nêu khu / 100),
    tin = số lượt tin chào ở khu (district_supply_pct × số tin / 100); k = khách / tin × 100.
    Chỉ khu có ≥ min_clients khách và ≥ 1 tin; xếp k giảm dần (bằng nhau giữ thứ tự DISTRICTS)."""
    floor = PARAMS["AREA_MIN_CLIENTS"] if min_clients is None else min_clients
    rows = []
    for district in DISTRICTS:
        demand, supply = _val(week, "district_demand_pct", district), _val(week, "district_supply_pct", district)
        if demand is None or supply is None:
            continue
        clients = int(round(demand * _n(week, "district_demand_pct", district) / 100.0))
        listings = int(round(supply * _n(week, "district_supply_pct", district) / 100.0))
        if listings <= 0 or clients < floor:
            continue
        rows.append({"district": district, "k": round(100.0 * clients / listings, 1),
                     "clients": clients, "listings": listings})
    rows.sort(key=lambda row: -row["k"])
    return rows


def _area(week, p):
    rows = area_rows(week, p["AREA_MIN_CLIENTS"])
    return dict(rows[0]) if rows else None


def _foreign(week, p, demand_n):
    foreign_n = _val(week, "foreign_n") or 0
    wifi = _val(week, "foreign_topic_pct", "wifi")
    field = _val(week, "field_pct", "wifi")
    if foreign_n < p["FOREIGN_MIN_N"] or wifi is None or wifi < p["FOREIGN_ASK_MIN"]:
        return None
    if field is None or field > p["FOREIGN_FIELD_MAX"]:
        return None
    return {"foreign_pct": round(100.0 * foreign_n / demand_n, 1), "wifi": wifi,
            "quiet": _val(week, "foreign_topic_pct", "quiet") or 0,
            "workspace": _val(week, "foreign_topic_pct", "workspace") or 0, "field_wifi": field}


def _trend(trends, p):
    best = None
    for topic in TOPIC_LABELED:
        row = (trends or {}).get(topic)
        if not row or row.get("z") is None or (row.get("prev_n") or 0) < p["TREND_MIN_PREV_N"]:
            continue
        if row["z"] >= p["Z_MIN"] and (best is None or row["z"] > best[0]):
            best = (row["z"], topic, row)
    if best is None:
        return None
    row = best[2]
    return {"topic": best[1], "pct": row["pct"], "prev_pct": row["prev_pct"], "z": row["z"]}


def select_insights(week, prev_week, trends, params=None):
    p = {**PARAMS, **(params or {})}
    demand_n = _val(week, "demand_n") or 0
    if demand_n < p["MIN_DEMAND_N"]:
        return []
    found = [("lease", _lease(week, p, demand_n)), ("gap", _gap(week, p)), ("area", _area(week, p)),
             ("foreign", _foreign(week, p, demand_n)), ("trend", _trend(trends, p))]
    kept = [(kind, data) for kind, data in found if data is not None]
    return [{"rank": i, "kind": kind, "params": data} for i, (kind, data) in enumerate(kept, 1)]
