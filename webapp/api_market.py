"""API Bản tin thị trường; xác thực do bảng route của server đảm nhiệm."""
from __future__ import annotations

import datetime as dt
import logging
import sqlite3
from pathlib import Path

from db import gate, vntime
from db.market.bulletin import log_cards
from db.market.cards import cards
from db.market import blocks as _blocks, cards_new, nenlam, signals
from db.market.build import APT_TYPES
from db.market import copy as _copy
from db.market.copy import TOPIC_LABELED, fmt_m, fmt_n, fmt_pct1, week_label
from db.market.listings import listing_inputs
from db.market.stats import price_arrow
from db.market.store import PRICE_LEVELS, load_market


DISTRICTS = ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Tất cả")
BEDS = ("studio", "1", "2", "3+")
ALL_DISTRICTS = ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Hoà Vang", "Hội An")
FEW_N = 30
# chủ đề khách ↔ trường tin (đặc tả 14.2), đúng thứ tự 4 cặp của mẫu 17
FIELD_PAIRS = (("lease_term", "contract_term"), ("utilities", "price_includes"), ("wifi", "wifi"), ("pets", "pets_allowed"))


def _now(value=None):
    value = value or vntime.now()
    if value.tzinfo is None:
        return value.replace(tzinfo=vntime.VN_TZ)
    return value.astimezone(vntime.VN_TZ)


def _txt(key, _lang="vi", **values):
    return _copy.text(key, _lang).format(**values)


def _lang_of(broker_id, lang):
    """lang truyền thẳng thì dùng; không thì theo ngôn ngữ môi giới đã chọn (core.broker_lang), mặc định 'vi'."""
    if lang is not None:
        return "en" if lang == "en" else "vi"
    from core.broker_lang import broker_lang
    return broker_lang(broker_id)


def _refusal(refusal):
    return {"error": refusal["kind"], "kind": refusal["kind"],
            "feature": refusal["feature"], "required_tier": refusal["required_tier"],
            "error_vi": refusal["text_vi"]}


def _plus_days(iso, days):
    try:
        return (dt.date.fromisoformat(iso) + dt.timedelta(days=days)).isoformat()
    except (TypeError, ValueError):
        return None


def _week_ranges(meta):
    """(tuần này, tuần trước) dạng (đầu, cuối) ISO; tuần trước dài 7 ngày từ prev_week_start."""
    start, end = meta.get("week_start"), meta.get("week_end")
    prev = meta.get("prev_week_start")
    return (start, end), (prev, _plus_days(prev, 6))


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _bed_label(bed, lang="vi"):
    table = _copy.MARKET_TEXT_EN if lang == "en" else _copy.MARKET_TEXT
    return table.get(f"mk2.bed.{bed}", str(bed or ""))


def _insight_text(item, lang="vi"):
    kind, p = item.get("kind"), item.get("params") or {}
    if kind == "lease":
        return (_txt("mk2.ins.lease.title", lang),
                _txt("mk2.ins.lease.why", lang, ask_pct=fmt_pct1(p.get("ask_pct", 0), lang),
                     field_pct=_copy.fmt_pct_about(p.get("field_pct", 0), lang),
                     foreign_pct=fmt_pct1(p.get("foreign_pct", 0), lang)))
    if kind == "gap":
        bed = _bed_label(p.get("bed"), lang)
        return (_txt("mk2.ins.gap.title", lang, bed_label=bed, gap=fmt_m(p.get("gap", 0), lang)),
                _txt("mk2.ins.gap.why", lang, bed_label=bed, budget_median=fmt_m(p.get("budget_median", 0), lang),
                     supply_median=fmt_m(p.get("supply_median", 0), lang), share_ge=fmt_pct1(p.get("share_ge", 0), lang)))
    if kind == "area":
        return (_txt("mk2.ins.area.title", lang, district=_copy.district_label(p.get("district", ""), lang)),
                _txt("mk2.ins.area.why", lang, district=_copy.district_label(p.get("district", ""), lang),
                     demand_pct=fmt_pct1(p.get("demand_pct", 0), lang), supply_pct=fmt_pct1(p.get("supply_pct", 0), lang)))
    if kind == "foreign":
        return (_copy.text("mk2.ins.foreign.title", lang),
                _txt("mk2.ins.foreign.why", lang, **{key: (_copy.fmt_pct_about if key == "field_wifi" else fmt_pct1)(p.get(key, 0), lang)
                                               for key in ("foreign_pct", "wifi", "quiet", "workspace", "field_wifi")}))
    if kind == "trend":
        label = _copy.text_get(f"mk2.topic.{p.get('topic')}", lang)
        if not label:
            return "", ""
        topic = _lower_first(label)
        return (_txt("mk2.ins.trend.title", lang, topic=topic),
                _txt("mk2.ins.trend.why", lang, topic=topic, prev_pct=fmt_pct1(p.get("prev_pct", 0), lang),
                     pct=fmt_pct1(p.get("pct", 0), lang)))
    return "", ""


def _market_tab(market, shown_cards, lang="vi"):
    links = {"gap": "price", "foreign": "fields", "trend": "post"}
    card_no = {card["kind"]: card["n"] for card in shown_cards}
    items = []
    for insight in market.get("insights") or []:
        title, why = _insight_text(insight, lang)
        if not title:
            continue
        kind = insight.get("kind")
        items.append({"rank": insight.get("rank"), "kind": kind, "title": title, "why": why,
                      "link_card": card_no.get(links.get(kind))})
    meta = market.get("meta") or {}
    label = week_label(meta.get("week_start"), meta.get("week_end"), lang)
    lead = (_txt("mk2.mk.lead", lang, week=label, n=fmt_n(len(items), lang)) if items
            else _txt("mk2.mk.none", lang, week=label))
    sent = _plus_days(meta.get("week_end"), 1)
    stamp = None
    if sent:
        day = dt.date.fromisoformat(sent)
        stamp = _txt("mk2.mk.sent", lang, date=_copy.day_label(day, lang))
    return {"lead": lead, "stamp": stamp, "items": items, "blocks": _blocks.market_blocks(market, shown_cards, lang),
            "foot": _copy.text("mk2.mk.foot", lang)}


def _lookup(market, district, bed, lang="vi"):
    cell = (market.get("cells") or {}).get((district, bed)) or {}
    levels = [{"price": price, "pct": cell.get("demand_ge", {}).get(float(price))}
              for price in PRICE_LEVELS[bed]]
    compare = []
    for name in DISTRICTS[:-1]:
        other = (market.get("cells") or {}).get((name, bed))
        if not other:
            continue
        enough = int(other.get("demand_budget_n") or 0) >= 30
        row = {"district": name, "median": other.get("supply_median"),
               "p25": other.get("supply_p25"), "p75": other.get("supply_p75"),
               "demand_median": other.get("demand_median") if enough else None}
        if lang == "en":
            row["district_label"] = _copy.district_label(name, lang)
        compare.append(row)
    enough = int(cell.get("demand_budget_n") or 0) >= 30
    out = {"district": district, "bed": bed, "supply_n": cell.get("supply_n", 0),
           "supply_median": cell.get("supply_median"), "supply_p25": cell.get("supply_p25"),
           "supply_p75": cell.get("supply_p75"), "demand_budget_n": cell.get("demand_budget_n", 0),
           "demand_median": cell.get("demand_median") if enough else None,
           "levels": levels, "compare": compare}
    if lang == "en":       # nhãn hiển thị; khoá "district" vẫn là tên Việt để gọi lại API
        out["district_label"] = _copy.district_label(district, lang)
        out["bed_label"] = _bed_label(bed, lang)
    out["blocks"] = _blocks.lookup_blocks(out, lang)   # MARKETVIZ2 13/12: thẻ kiểu A (câu + thước)
    return out


def _offer_prices(market, bed, start, end):
    """Giá chào căn hộ/condo/studio cùng số phòng ngủ, ngày trong [start, end] (cả hai đầu)."""
    path = market.get("path")
    if not path or not start or not end:
        return []
    marks = ",".join("?" for _ in APT_TYPES)
    try:
        uri = Path(path).resolve().as_uri() + "?mode=ro&immutable=1"
        with sqlite3.connect(uri, uri=True) as conn:
            return [float(row[0]) for row in conn.execute(
                "SELECT price_m FROM supply_offer WHERE day >= ? AND day <= ? AND bed = ? "
                f"AND ptype IN ({marks}) AND price_m IS NOT NULL",
                (start, end, bed, *sorted(APT_TYPES)))]
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return []


def _val(week, metric, dim=""):
    row = week.get((metric, dim))
    return None if not row or row.get("value") is None else row["value"]


def _n(week, metric, dim=""):
    row = week.get((metric, dim))
    return 0 if not row else int(row.get("n") or 0)


def _weekly_topics(week, trends, lang="vi"):
    pairs = [(topic, _val(week, "topic_pct", topic)) for topic in TOPIC_LABELED]
    pairs = [(topic, pct) for topic, pct in pairs if pct is not None]
    pairs.sort(key=lambda item: -item[1])        # sort ổn định: bằng nhau giữ thứ tự TOPIC_LABELED
    rows = []
    for topic, pct in pairs[:8]:
        z = (trends.get(topic) or {}).get("z")
        arrow = "up" if z is not None and z >= 2 else "down" if z is not None and z <= -2 else None
        rows.append({"topic": topic, "label": _copy.text(f"mk2.topic.{topic}", lang), "pct": pct, "arrow": arrow})
    return {"rows": rows}


def _weekly_budget(week, insights, lang="vi"):
    rows = []
    for bed in BEDS:
        median = _val(week, "budget_median", bed)
        if median is None:
            continue
        n = _n(week, "budget_median", bed)
        rows.append({"bed": bed, "budget_median": median, "supply_median": _val(week, "apt_median", bed),
                     "n": n, "few": n < FEW_N})
    by_bed = {row["bed"]: row for row in rows}
    lead_bed = None
    gap = next((i for i in insights if i.get("kind") == "gap"), None)
    if gap and str((gap.get("params") or {}).get("bed")) in by_bed:
        lead_bed = str(gap["params"]["bed"])
    if lead_bed is None or by_bed[lead_bed]["supply_median"] is None:
        usable = [row for row in rows if row["n"] >= FEW_N and row["supply_median"] is not None]
        lead_bed = max(usable, key=lambda row: row["n"])["bed"] if usable else None
    lead = None
    if lead_bed is not None:
        row = by_bed[lead_bed]
        lead = _txt("mk2.wk.budget.lead", lang, bed_label=_bed_label(lead_bed, lang), budget_median=fmt_m(row["budget_median"], lang),
                    supply_median=fmt_m(row["supply_median"], lang))
    return {"lead": lead, "rows": rows}


def _weekly_fields(week, lang="vi"):
    rows = []
    for topic, field in FIELD_PAIRS:
        ask, has = _val(week, "topic_pct", topic), _val(week, "field_pct", field)
        if ask is None or has is None:
            continue
        rows.append({"topic": topic, "label": _copy.text(f"mk2.wk.field.{topic}", lang), "ask_pct": ask, "field_pct": has})
    return {"rows": rows}


def _weekly_areas(week, lang="vi"):
    pairs = [(name, _val(week, "district_demand_pct", name)) for name in ALL_DISTRICTS]
    pairs = sorted([item for item in pairs if item[1] is not None], key=lambda item: -item[1])[:3]
    rows = [{"district": name, "demand_pct": pct, "supply_pct": _val(week, "district_supply_pct", name)}
            for name, pct in pairs]
    if lang == "en":
        for row in rows:
            row["district_label"] = _copy.district_label(row["district"], lang)
    area = _val(week, "area_pct")
    lead = _txt("mk2.wk.areas.lead", lang, pct=fmt_pct1(area, lang)) if area is not None else None
    return {"lead": lead, "rows": rows}


def _weekly(market, lang="vi"):
    week, prev = market.get("week") or {}, market.get("prev_week") or {}
    meta = market.get("meta") or {}
    (start, end), (prev_start, prev_end) = _week_ranges(meta)
    apt = {}
    for bed in BEDS:
        this_row, prev_row = week.get(("apt_median", bed)), prev.get(("apt_median", bed))
        if not this_row and not prev_row:
            continue
        apt[bed] = {"this": (this_row or {}).get("value"), "prev": (prev_row or {}).get("value"),
                    "n": (this_row or {}).get("n", 0), "arrow": None}
        this_prices = _offer_prices(market, bed, start, end)
        prev_prices = _offer_prices(market, bed, prev_start, prev_end)
        if this_prices and prev_prices:
            apt[bed]["arrow"] = price_arrow(this_prices, prev_prices)
    label, prev_label = week_label(start, end, lang), week_label(prev_start, prev_end, lang)
    out = {"title": _txt("mk2.wk.title", lang, week=label, prev_week=prev_label),
            "week_label": label, "prev_week_label": prev_label, "apt": apt,
            "demand": {"this": (week.get(("demand_n", "")) or {}).get("value"),
                       "prev": (prev.get(("demand_n", "")) or {}).get("value")},
            "supply": {"this": (week.get(("supply_n", "")) or {}).get("value"),
                       "prev": (prev.get(("supply_n", "")) or {}).get("value")},
            "topics": _weekly_topics(week, market.get("trends") or {}, lang),
            "budget": _weekly_budget(week, market.get("insights") or [], lang),
            "fields": _weekly_fields(week, lang), "areas": _weekly_areas(week, lang),
            "foot": _copy.text("mk2.wk.foot", lang)}
    out["section"] = _blocks.week_section(out, lang)          # MARKETVIZ2 13/12: thẻ kiểu A phần tuần
    out["blocks"] = _blocks.weekly_blocks(market, out, lang)
    return out


def _default_cell(listings, shown_cards):
    price = next((c for c in shown_cards if c.get("kind") in ("price", "threshold") and c.get("cell")), None)
    if price:
        return price["cell"]["district"], price["cell"]["bed"]
    if listings:
        return listings[0]["district"], listings[0]["bed"]
    return "Sơn Trà", "2"


def get_market_api(broker_id, now=None, lang=None):
    now = _now(now)
    lang = _lang_of(broker_id, lang)
    market = load_market()
    listings = listing_inputs(broker_id)
    refusal = gate.feature_refusal(broker_id, "market")
    tier = "free" if refusal else "premium"
    meta = (market or {}).get("meta") or {}
    yesterday = (now.date() - dt.timedelta(days=1)).isoformat()
    fresh = bool(market and meta.get("data_day") >= yesterday)
    shown_cards = cards(listings, market, lang=lang) if market else []
    if fresh:   # NENLAM9 12/12: 9 loại thẻ mới + trộn theo lớp + chống lặp (market_card_log)
        try:
            extra = cards_new.new_cards(signals.collect(broker_id, market, now), lang)
        except Exception:   # tín hiệu riêng lỗi thì vẫn giữ thẻ thị trường, không làm hỏng cả tab
            logging.getLogger(__name__).exception("nenlam signals broker=%s", broker_id)
            extra = []
        shown_cards = nenlam.mix(shown_cards, extra, broker_id, meta.get("data_day"), now)
    visible_cards = shown_cards if tier == "premium" else shown_cards[:1]
    week = ({"start": meta.get("week_start"), "end": meta.get("week_end"),
             "prev_start": meta.get("prev_week_start")} if market else None)
    body = {"status": "ok" if fresh else "chua_ve", "tier": tier,
            "computed_at": now.isoformat(), "data_day": meta.get("data_day"),
            "built_at": meta.get("built_at"), "budget_window_days": int(meta.get("budget_window_days") or 90),
            "week": week, "todo": None, "market": None, "stats": None,
            "locked": _refusal(refusal) if refusal else None}
    if fresh:
        body["todo"] = {"lead": _txt("mk2.todo.lead", lang, n=fmt_n(len(shown_cards), lang), listing_n=fmt_n(len(listings), lang)),
                        "stamp": _copy.text("mk2.todo.stamp", lang), "cards": visible_cards,
                        "locked_count": len(shown_cards) - len(visible_cards),
                        "foot": _copy.text("mk2.todo.foot", lang)}
        log_cards(broker_id, visible_cards, meta.get("data_day"), "app", now)
    if market and tier == "premium":
        district, bed = _default_cell(listings, shown_cards)
        body["market"] = _market_tab(market, shown_cards, lang)
        body["stats"] = {"lookup": _lookup(market, district, bed, lang), "weekly": _weekly(market, lang)}
    return body, 200


def get_market_lookup_api(broker_id, district=None, bed=None, now=None, lang=None):
    lang = _lang_of(broker_id, lang)
    refusal = gate.feature_refusal(broker_id, "market")
    if refusal:
        return _refusal(refusal), 403
    market = load_market()
    if not market:
        body = {"error": "market_unavailable", "error_vi": "Số thị trường chưa về."}
        if lang == "en":
            body["error_en"] = "Market numbers aren't in yet."
        return body, 404
    listings = listing_inputs(broker_id)
    shown_cards = cards(listings, market, lang=lang)
    if not district or not bed:
        district, bed = _default_cell(listings, shown_cards)
    if district not in DISTRICTS:
        body = {"error": "bad_field", "field": "district", "error_vi": "Quận không hợp lệ."}
        if lang == "en":
            body["error_en"] = "Invalid district."
        return body, 400
    if bed not in BEDS:
        body = {"error": "bad_field", "field": "bed", "error_vi": "Số phòng ngủ không hợp lệ."}
        if lang == "en":
            body["error_en"] = "Invalid number of bedrooms."
        return body, 400
    return _lookup(market, district, bed, lang), 200


OPEN_KINDS = frozenset(cards_new.LAYER)


def post_market_open_api(broker_id, body, now=None):
    """NENLAM9 12/12: ghi lần bấm nút của một thẻ «Nên làm» (đếm bấm theo loại; đã bấm thì nghỉ 7 ngày)."""
    body = body if isinstance(body, dict) else {}
    kind, key = body.get("kind"), body.get("key", "")
    if kind not in OPEN_KINDS or not isinstance(key, (str, int)) or len(str(key)) > 80:
        return {"error": "bad_field", "field": "kind", "error_vi": "Thẻ không hợp lệ."}, 400
    n = nenlam.mark_opened(broker_id, kind, str(key), _now(now).timestamp())
    return {"ok": True, "n": n}, 200
