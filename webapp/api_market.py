"""API Bản tin thị trường; xác thực do bảng route của server đảm nhiệm."""
from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

from db import gate, vntime
from db.market.bulletin import log_cards
from db.market.cards import cards
from db.market.copy import MARKET_TEXT, fmt_m, fmt_n, fmt_pct1
from db.market.listings import listing_inputs
from db.market.stats import price_arrow
from db.market.store import PRICE_LEVELS, load_market


DISTRICTS = ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Tất cả")
BEDS = ("studio", "1", "2", "3+")
_BED_LABEL = {"studio": "studio", "1": "1PN", "2": "2PN", "3+": "3PN+"}


def _now(value=None):
    value = value or vntime.now()
    if value.tzinfo is None:
        return value.replace(tzinfo=vntime.VN_TZ)
    return value.astimezone(vntime.VN_TZ)


def _txt(key, **values):
    return MARKET_TEXT[key].format(**values)


def _refusal(refusal):
    return {"error": refusal["kind"], "kind": refusal["kind"],
            "feature": refusal["feature"], "required_tier": refusal["required_tier"],
            "error_vi": refusal["text_vi"]}


def _week_label(start, end):
    try:
        a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    except (TypeError, ValueError):
        return ""
    return f"{a.day:02d}/{a.month:02d}–{b.day:02d}/{b.month:02d}"


def _insight_text(item):
    kind, p = item.get("kind"), item.get("params") or {}
    if kind == "lease":
        return (_txt("mk2.ins.lease.title"),
                _txt("mk2.ins.lease.why", ask_pct=fmt_pct1(p.get("ask_pct", 0)),
                     field_pct=fmt_pct1(p.get("field_pct", 0)),
                     foreign_pct=fmt_pct1(p.get("foreign_pct", 0))))
    if kind == "gap":
        bed = _BED_LABEL.get(str(p.get("bed")), str(p.get("bed") or ""))
        return (_txt("mk2.ins.gap.title", bed_label=bed, gap=fmt_m(p.get("gap", 0))),
                _txt("mk2.ins.gap.why", bed_label=bed, budget_median=fmt_m(p.get("budget_median", 0)),
                     supply_median=fmt_m(p.get("supply_median", 0)), share_ge=fmt_pct1(p.get("share_ge", 0))))
    if kind == "area":
        return (_txt("mk2.ins.area.title", district=p.get("district", "")),
                _txt("mk2.ins.area.why", district=p.get("district", ""),
                     demand_pct=fmt_pct1(p.get("demand_pct", 0)), supply_pct=fmt_pct1(p.get("supply_pct", 0))))
    if kind == "foreign":
        return (MARKET_TEXT["mk2.ins.foreign.title"],
                _txt("mk2.ins.foreign.why", **{key: fmt_pct1(p.get(key, 0))
                                               for key in ("foreign_pct", "wifi", "quiet", "workspace", "field_wifi")}))
    if kind == "trend":
        topic = {"deposit": "cọc"}.get(p.get("topic"), p.get("topic", ""))
        return (_txt("mk2.ins.trend.title", topic=topic),
                _txt("mk2.ins.trend.why", topic=topic, prev_pct=fmt_pct1(p.get("prev_pct", 0)),
                     pct=fmt_pct1(p.get("pct", 0))))
    return "", ""


def _market_tab(market, shown_cards):
    links = {"gap": "price", "foreign": "fields", "trend": "post"}
    card_no = {card["kind"]: card["n"] for card in shown_cards}
    items = []
    for insight in market.get("insights") or []:
        title, why = _insight_text(insight)
        if not title:
            continue
        kind = insight.get("kind")
        items.append({"rank": insight.get("rank"), "kind": kind, "title": title, "why": why,
                      "link_card": card_no.get(links.get(kind))})
    meta = market.get("meta") or {}
    return {"lead": _txt("mk2.mk.lead", week=_week_label(meta.get("week_start"), meta.get("week_end")),
                         n=fmt_n(len(items))),
            "items": items, "foot": MARKET_TEXT["mk2.mk.foot"]}


def _lookup(market, district, bed):
    cell = (market.get("cells") or {}).get((district, bed)) or {}
    levels = [{"price": price, "pct": cell.get("demand_ge", {}).get(float(price))}
              for price in PRICE_LEVELS[bed]]
    compare = []
    for name in DISTRICTS[:-1]:
        other = (market.get("cells") or {}).get((name, bed))
        if not other:
            continue
        enough = int(other.get("demand_budget_n") or 0) >= 30
        compare.append({"district": name, "median": other.get("supply_median"),
                        "p25": other.get("supply_p25"), "p75": other.get("supply_p75"),
                        "demand_median": other.get("demand_median") if enough else None})
    enough = int(cell.get("demand_budget_n") or 0) >= 30
    return {"district": district, "bed": bed, "supply_n": cell.get("supply_n", 0),
            "supply_median": cell.get("supply_median"), "supply_p25": cell.get("supply_p25"),
            "supply_p75": cell.get("supply_p75"), "demand_budget_n": cell.get("demand_budget_n", 0),
            "demand_median": cell.get("demand_median") if enough else None,
            "levels": levels, "compare": compare}


def _offer_prices(market, week_start):
    path = market.get("path")
    if not path:
        return []
    try:
        uri = Path(path).resolve().as_uri() + "?mode=ro&immutable=1"
        with sqlite3.connect(uri, uri=True) as conn:
            return [float(row[0]) for row in conn.execute(
                "SELECT price_m FROM supply_offer WHERE day >= ? AND ptype = 'apartment'",
                (week_start,))]
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return []


def _weekly(market):
    week, prev = market.get("week") or {}, market.get("prev_week") or {}
    apt = {}
    for bed in BEDS:
        this_row, prev_row = week.get(("apt_median", bed)), prev.get(("apt_median", bed))
        if not this_row and not prev_row:
            continue
        apt[bed] = {"this": (this_row or {}).get("value"), "prev": (prev_row or {}).get("value"),
                    "n": (this_row or {}).get("n", 0), "arrow": None}
    if "2" in apt:
        meta = market.get("meta") or {}
        this_prices = _offer_prices(market, meta.get("week_start"))
        prev_prices = _offer_prices(market, meta.get("prev_week_start"))
        if this_prices and prev_prices:
            apt["2"]["arrow"] = price_arrow(this_prices, prev_prices)
    return {"apt": apt,
            "demand": {"this": (week.get(("demand_n", "")) or {}).get("value"),
                       "prev": (prev.get(("demand_n", "")) or {}).get("value")},
            "supply": {"this": (week.get(("supply_n", "")) or {}).get("value"),
                       "prev": (prev.get(("supply_n", "")) or {}).get("value")}}


def _default_cell(listings, shown_cards):
    price = next((c for c in shown_cards if c.get("kind") in ("price", "threshold") and c.get("cell")), None)
    if price:
        return price["cell"]["district"], price["cell"]["bed"]
    if listings:
        return listings[0]["district"], listings[0]["bed"]
    return "Sơn Trà", "2"


def get_market_api(broker_id, now=None):
    now = _now(now)
    market = load_market()
    listings = listing_inputs(broker_id)
    refusal = gate.feature_refusal(broker_id, "market")
    tier = "free" if refusal else "premium"
    meta = (market or {}).get("meta") or {}
    yesterday = (now.date() - dt.timedelta(days=1)).isoformat()
    fresh = bool(market and meta.get("data_day") >= yesterday)
    shown_cards = cards(listings, market) if market else []
    visible_cards = shown_cards if tier == "premium" else shown_cards[:1]
    week = ({"start": meta.get("week_start"), "end": meta.get("week_end"),
             "prev_start": meta.get("prev_week_start")} if market else None)
    body = {"status": "ok" if fresh else "chua_ve", "tier": tier,
            "computed_at": now.isoformat(), "data_day": meta.get("data_day"),
            "built_at": meta.get("built_at"), "budget_window_days": int(meta.get("budget_window_days") or 90),
            "week": week, "todo": None, "market": None, "stats": None,
            "locked": _refusal(refusal) if refusal else None}
    if fresh:
        body["todo"] = {"lead": _txt("mk2.todo.lead", n=fmt_n(len(shown_cards)), listing_n=fmt_n(len(listings))),
                        "stamp": MARKET_TEXT["mk2.todo.stamp"], "cards": visible_cards,
                        "locked_count": len(shown_cards) - len(visible_cards),
                        "foot": MARKET_TEXT["mk2.todo.foot"]}
        log_cards(broker_id, visible_cards, meta.get("data_day"), "app", now)
    if market and tier == "premium":
        district, bed = _default_cell(listings, shown_cards)
        body["market"] = _market_tab(market, shown_cards)
        body["stats"] = {"lookup": _lookup(market, district, bed), "weekly": _weekly(market)}
    return body, 200


def get_market_lookup_api(broker_id, district=None, bed=None, now=None):
    refusal = gate.feature_refusal(broker_id, "market")
    if refusal:
        return _refusal(refusal), 403
    market = load_market()
    if not market:
        return {"error": "market_unavailable", "error_vi": "Số thị trường chưa về."}, 404
    listings = listing_inputs(broker_id)
    shown_cards = cards(listings, market)
    if not district or not bed:
        district, bed = _default_cell(listings, shown_cards)
    if district not in DISTRICTS:
        return {"error": "bad_field", "field": "district", "error_vi": "Quận không hợp lệ."}, 400
    if bed not in BEDS:
        return {"error": "bad_field", "field": "bed", "error_vi": "Số phòng ngủ không hợp lệ."}, 400
    return _lookup(market, district, bed), 200
