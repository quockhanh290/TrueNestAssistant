"""Hàm thuần duy nhất sinh thẻ “Nên làm” cho cả app và bot."""
from __future__ import annotations

from .copy import MARKET_TEXT, fmt_m, fmt_n, fmt_pct1

PARAMS = {
    "MIN_BUDGET_N": 30,
    "PRICE_MAX_SHARE": 50.0,
    "STEP_BACK": 0.5,
    "STEP_GAIN_PTS": 5.0,
    "Z_MIN": 2.0,
    "LOW_N": 10,
    "FIELD_ASK_MIN": 20.0,
    "FIELD_LIST_MAX": 10.0,
    "SEND_CHEAPER_MIN": 50.0,
    "SEND_MIN_SUPPLY": 30,
    "SEND_MAX_WEEK_DEMAND": 10,
    "MAX_CARDS": 5,
}

_BED = {"studio": "studio", "1": "1 phòng ngủ", "2": "2 phòng ngủ", "3+": "3 phòng ngủ trở lên"}
_TOPIC = {"wifi": "wifi", "quiet": "độ yên tĩnh", "lease_term": "thời hạn thuê", "deposit": "số tháng cọc"}
_FIELD = {"wifi": "wifi", "lease_term": "contract_term"}


def _txt(key, **values):
    return MARKET_TEXT[key].format_map(values)


def _base(kind, ids, title, why, button, sure, target, cell, nums, low=False):
    return {"n": 0, "kind": kind, "listing_ids": ids, "title": title, "why": why, "button": button,
            "sure": sure, "low_data": low, "target": target, "cell": cell, "nums": nums}


def _week_label(meta):
    a, b = meta.get("week_start", ""), meta.get("week_end", "")
    if len(a) >= 10 and len(b) >= 10:
        return f"{int(a[8:10])}/{int(a[5:7])}–{int(b[8:10])}/{int(b[5:7])}"
    return ""


def cards(listings, market, params=None):
    """Sinh thẻ mà không đọc DB/giờ và không thay đổi đầu vào."""
    if not market or not listings:
        return []
    p = dict(PARAMS)
    if params:
        p.update(params)
    cells, week = market.get("cells", {}), market.get("week", {})
    week_label = _week_label(market.get("meta", {}))
    price, threshold, sends = [], [], []
    threshold_ids = set()

    for listing in listings:
        lid, bed, district, amount = listing["id"], listing["bed"], listing["district"], float(listing["price_m"])
        own, all_cell = cells.get((district, bed)), cells.get(("Tất cả", bed))
        if not own:
            continue
        old = all_cell and all_cell["demand_ge"].get(amount)
        new_price = amount - p["STEP_BACK"]
        new = all_cell and all_cell["demand_ge"].get(new_price)
        if (all_cell and all_cell.get("demand_budget_n", 0) >= p["MIN_BUDGET_N"] and old is not None and
                new is not None and new - old >= p["STEP_GAIN_PTS"]):
            nums = {"price": amount, "new_price": new_price, "share_old": old, "share_new": new,
                    "base_n": all_cell["demand_budget_n"], "week_median": own.get("week_supply_median"),
                    "week_n": own.get("week_supply_n", 0)}
            bed_label, bed_area = _BED[bed], f"{_BED[bed]} {district}"
            threshold.append(_base(
                "threshold", [lid],
                _txt("mk2.act.threshold.title", title=listing["title"], new_price=fmt_m(new_price), price=fmt_m(amount)),
                _txt("mk2.act.threshold.why", new_price=fmt_m(new_price), bed_label=bed_label,
                     share_new=fmt_pct1(new), share_old=fmt_pct1(old), price=fmt_m(amount),
                     week_n=fmt_n(own.get("week_supply_n", 0)), bed_area=bed_area,
                     week_median=fmt_m(own.get("week_supply_median") or 0)),
                MARKET_TEXT["mk2.act.threshold.btn"],
                _txt("mk2.sure.budget", n=fmt_n(all_cell["demand_budget_n"])),
                f"/listings/{lid}/edit?field=price_vnd", {"district": district, "bed": bed}, nums))
            threshold_ids.add(lid)

        share = own["demand_ge"].get(amount)
        if (lid not in threshold_ids and own.get("demand_budget_n", 0) >= p["MIN_BUDGET_N"] and
                share is not None and share < p["PRICE_MAX_SHARE"]):
            lower = own.get("supply_median") if own.get("supply_median") is not None and own["supply_median"] < amount else None
            share_all = all_cell and all_cell["demand_ge"].get(amount)
            share_all_lower = all_cell and lower is not None and all_cell["demand_ge"].get(float(lower))
            nums = {"share": share, "budget_n": own["demand_budget_n"], "week_n": own.get("week_supply_n", 0),
                    "week_le": own["week_supply_le"].get(amount), "share_all": share_all,
                    "lower_price": lower, "share_all_lower": share_all_lower}
            if nums["week_le"] is not None and share_all is not None:
                lower_text = fmt_m(lower) if lower is not None else fmt_m(amount)
                lower_share_text = fmt_pct1(share_all_lower) if share_all_lower is not None else fmt_pct1(share_all)
                price.append(_base(
                    "price", [lid],
                    _txt("mk2.act.price.title", title=listing["title"], price=fmt_m(amount)),
                    _txt("mk2.act.price.why", share=fmt_pct1(share), bed_label=_BED[bed], district=district,
                         price=fmt_m(amount), week_le=fmt_pct1(nums["week_le"]), week_n=fmt_n(nums["week_n"]),
                         share_all=fmt_pct1(share_all), lower_price=lower_text,
                         share_all_lower=lower_share_text),
                    MARKET_TEXT["mk2.act.price.btn"], _txt("mk2.sure.budget", n=fmt_n(own["demand_budget_n"])),
                    f"/listings/{lid}/edit?field=price_vnd", {"district": district, "bed": bed}, nums))

        week_le = own["week_supply_le"].get(amount)
        cheaper = None if week_le is None else 100.0 - week_le
        demand_n = own.get("demand_week_n", 0)
        if (own.get("week_supply_n", 0) >= p["SEND_MIN_SUPPLY"] and cheaper is not None and
                cheaper >= p["SEND_CHEAPER_MIN"] and demand_n < p["SEND_MAX_WEEK_DEMAND"]):
            nums = {"cheaper_pct": round(cheaper, 1), "week_median": own.get("week_supply_median"),
                    "week_demand_n": demand_n}
            low = demand_n < p["LOW_N"]
            sure = (_txt("mk2.sure.low", n=fmt_n(demand_n)) if low else
                    _txt("mk2.sure.week", n=fmt_n(demand_n), week=week_label))
            bed_area = f"{_BED[bed]} {district}"
            sends.append(_base(
                "send", [lid], _txt("mk2.act.send.title", title=listing["title"], price=fmt_m(amount)),
                _txt("mk2.act.send.why", cheaper_pct=fmt_pct1(cheaper), bed_area=bed_area,
                     week_median=fmt_m(own.get("week_supply_median") or 0),
                     bed_area_with_at=f"{_BED[bed]} ở {district}", week_demand_n=fmt_n(demand_n)),
                MARKET_TEXT["mk2.act.send.btn"], sure, f"/listings/{lid}/clients",
                {"district": district, "bed": bed}, nums, low))

    price.sort(key=lambda c: -next(float(x["price_m"]) for x in listings if x["id"] == c["listing_ids"][0]))

    missing = {t: [x for x in listings if not (x.get("fields") or {}).get(t)] for t in _TOPIC}
    candidates = []
    foreign_n = int((week.get(("foreign_n", "")) or {}).get("n") or 0)
    for topic, rows in missing.items():
        ask = (week.get(("foreign_topic_pct", topic)) or {}).get("value")
        field_name = _FIELD.get(topic)
        field = (week.get(("field_pct", field_name)) or {}).get("value") if field_name else None
        if rows and ask is not None and ask >= p["FIELD_ASK_MIN"] and (field is None or field <= p["FIELD_LIST_MAX"]):
            candidates.append((topic, ask, field, rows))
    fields_cards = []
    if candidates:
        chosen = sorted(candidates, key=lambda x: (-x[1], x[0]))[:2]
        ids = sorted({x["id"] for _, _, _, rows in chosen for x in rows})
        topics = [x[0] for x in chosen]
        ask_pct = {x[0]: x[1] for x in chosen}
        field_pct = {x[0]: x[2] for x in chosen}
        labels = " và ".join(_TOPIC[t] for t in topics)
        first_field = next((field_pct[t] for t in topics if field_pct[t] is not None), 0)
        topic1 = topics[0]
        topic2 = topics[1] if len(topics) > 1 else topics[0]
        target = (f"/listings/{ids[0]}/edit?field={_FIELD.get(topics[0], topics[0])}" if len(ids) == 1 else
                  "/listings?ids=" + ",".join(ids))
        nums = {"topics": topics, "ask_pct": ask_pct, "field_pct": field_pct, "foreign_n": foreign_n}
        low = foreign_n < p["LOW_N"]
        sure = (_txt("mk2.sure.low", n=fmt_n(foreign_n)) if low else
                _txt("mk2.sure.week", n=fmt_n(foreign_n), week=week_label))
        fields_cards.append(_base(
            "fields", ids, _txt("mk2.act.fields.title", topics_label=labels, listing_n=fmt_n(len(ids))),
            _txt("mk2.act.fields.why", foreign_n=fmt_n(foreign_n), ask1=fmt_pct1(ask_pct[topic1]),
                 ask2=fmt_pct1(ask_pct[topic2]), field_pct=fmt_pct1(first_field)),
            MARKET_TEXT["mk2.act.fields.btn"], sure, target, None, nums, low))

    posts = []
    trend = (market.get("trends") or {}).get("deposit")
    if trend and trend.get("z", 0) >= p["Z_MIN"]:
        nums = {"topic": "deposit", "pct": trend["pct"], "prev_pct": trend["prev_pct"], "z": trend["z"]}
        posts.append(_base(
            "post", [], MARKET_TEXT["mk2.act.post.title"],
            _txt("mk2.act.post.why", prev_pct=fmt_pct1(trend["prev_pct"]), pct=fmt_pct1(trend["pct"])),
            MARKET_TEXT["mk2.act.post.btn"],
            _txt("mk2.sure.week", n=fmt_n(trend.get("n", 0)), week=week_label),
            "/tools/marketing", None, nums, trend.get("n", 0) < p["LOW_N"]))

    result = (price + threshold + fields_cards + sends + posts)[:int(p["MAX_CARDS"])]
    for n, card in enumerate(result, 1):
        card["n"] = n
    return result
