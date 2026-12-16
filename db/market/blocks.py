"""MARKETVIZ2 13/12: khối thẻ của tab Thị trường và Số liệu (kiểu A mọi khối, Khanh duyệt 13/12).

Mỗi khối: {kind, label, lead, why, src, link_card, viz}. Câu chỉ lấy từ db/market/copy.py (nguyên văn đã duyệt);
viz chỉ chứa số thô + tông màu ('o' khách, 'b' tin/giá chào, 'n' trung tính, 'h' tuần trước) để lớp giao diện vẽ.
Hàm thuần: không đọc DB, không đọc giờ.
"""
from __future__ import annotations

import math

from . import copy as _copy
from .copy import fill, fmt_m, fmt_n, fmt_pct1, week_label
from .insights import area_rows

BED_ORDER = ("studio", "1", "2", "3+")
FEW_N = 30


def _t(key, lang):
    return _copy.text(key, lang)


def _pct(value, lang):
    return fmt_pct1(value, lang) + "%"


def _money(value, lang):
    return fmt_m(value, lang) + ("M" if _copy.is_en(lang) else " tr")


def _cap(text):
    return text[:1].upper() + text[1:] if text else ""


def _lower_first(text):
    return text[:1].lower() + text[1:] if text else ""


def _bed(bed, lang):
    return (_copy.MARKET_TEXT_EN if _copy.is_en(lang) else _copy.MARKET_TEXT).get(f"mk2.bed.{bed}", str(bed or ""))


def _parts(key, lang):
    return _t(key, lang).split(" / ")


def _dirs(template, token, words):
    """Thay lần lượt từng chỗ «{tăng/giảm}» bằng từ tương ứng (hai vế câu có thể khác chiều)."""
    for word in words:
        template = template.replace(token, word, 1)
    return template


def _dir_word(change, lang):
    if _copy.is_en(lang):
        return "rose" if change >= 0 else "fell"
    return "tăng" if change >= 0 else "giảm"


def _dir_token(lang):
    return "{rose/fell}" if _copy.is_en(lang) else "{tăng/giảm}"


def x10(pct):
    """Số người trên 10, làm tròn thường; dưới 10% trả None (câu ghi «chưa tới 1»)."""
    if pct is None or pct < 10:
        return None
    return int(math.floor(pct / 10.0 + 0.5))


def _x10_text(pct, lang):
    v = x10(pct)
    return _t("mk3.x10.under1", lang) if v is None else str(v)


def _x10_bar(pct):
    v = x10(pct)
    return "< 1/10" if v is None else f"{v}/10"


def _val(week, metric, dim=""):
    row = week.get((metric, dim))
    return None if not row or row.get("value") is None else row["value"]


def _n(week, metric, dim=""):
    row = week.get((metric, dim))
    return 0 if not row else int(row.get("n") or 0)


def _block(kind, label, lead=None, viz=None, src=None, why=None, link_card=None):
    return {"kind": kind, "label": label, "lead": lead, "why": why, "src": src, "link_card": link_card, "viz": viz}


def _scale(values, pad, step=5):
    vals = [v for v in values if v is not None]
    lo = max(0, math.floor((min(vals) - pad) / step) * step)
    hi = math.ceil((max(vals) + pad) / step) * step
    if hi <= lo:
        hi = lo + step
    return lo, hi


def _ticks(lo, hi, step=5):
    return [t for t in range(int(lo), int(hi) + 1, step)]


# ---------------------------------------------------------------- khối Khu (cả hai tab): khách trên 100 tin
def area_viz(rows, lang):
    top = max([r["k"] for r in rows] or [1]) or 1
    return {"type": "bars", "max": top, "legend": [{"tone": "o", "text": _t("mk3.area.bar", lang)}],
            "rows": [{"label": _copy.district_label(r["district"], lang), "v": r["k"], "text": fmt_pct1(r["k"], lang),
                      "tone": "o" if i == 0 else "n"} for i, r in enumerate(rows)]}


def area_block(week, lang):
    rows = area_rows(week)
    if not rows:
        return None
    best = rows[0]
    district = _copy.district_label(best["district"], lang)
    return _block("area", fill(_t("mk2.ins.area.title", lang), district=district),
                  fill(_t("mk3.ins.area.lead", lang), district=district, k=fmt_pct1(best["k"], lang)),
                  area_viz(rows, lang), _t("mk3.ins.area.src", lang), why=_t("mk2.ins.area.why", lang))


# ---------------------------------------------------------------- tab Thị trường
def week_block(market, lang):
    week, prev = market.get("week") or {}, market.get("prev_week") or {}
    meta = market.get("meta") or {}
    d, dp = _val(week, "demand_n"), _val(prev, "demand_n")
    s, sp = _val(week, "supply_n"), _val(prev, "supply_n")
    if d is None or s is None:
        return None
    label = fill(_t("mk3.week.label", lang), week=week_label(meta.get("week_start"), meta.get("week_end"), lang))
    tiles, lead = [], None
    changes = []
    for key, this, before in (("mk2.wk.demand", d, dp), ("mk2.wk.supply", s, sp)):
        change = (100.0 * (this / before - 1)) if before else None
        changes.append(change)
        delta = None if change is None else ("▲ " if change >= 0 else "▼ ") + _pct(abs(change), lang)
        tiles.append({"label": _t(key, lang), "value": fmt_n(this, lang), "delta": delta,
                      "prev": fill(_t("mk3.week.prev", lang), n=fmt_n(before, lang)) if before else None})
    if all(c is not None for c in changes):
        lead = _dirs(_t("mk3.week.lead", lang), _dir_token(lang), [_dir_word(c, lang) for c in changes])
        lead = fill(lead, d_pct=_pct(abs(changes[0]), lang), s_pct=_pct(abs(changes[1]), lang))
    return _block("week", label, lead, {"type": "tiles", "tiles": tiles})


def _lease(p, week, lang):
    ask, field = p.get("ask_pct", 0), p.get("field_pct", 0)
    return _block("lease", _t("mk2.topic.lease_term", lang),
                  fill(_t("mk3.ins.lease.lead", lang), ask10=_x10_text(ask, lang), field10=_x10_text(field, lang)),
                  {"type": "bars", "max": 100, "rows": [
                      {"label": _t("mk3.bars.ask", lang), "v": ask, "text": _x10_bar(ask), "tone": "o"},
                      {"label": _t("mk3.bars.has", lang), "v": field, "text": _x10_bar(field), "tone": "b"}]},
                  fill(_t("mk3.ins.lease.src", lang), ask_pct=_pct(ask, lang), field_pct=_copy.fmt_pct_about(field, lang) + "%",
                       n=fmt_n(_val(week, "demand_n") or 0, lang)))


def _gap(p, week, lang):
    bed = str(p.get("bed"))
    budget, supply, gap = p.get("budget_median", 0), p.get("supply_median", 0), p.get("gap", 0)
    span = max(1.0, supply - budget)
    return _block("gap", fill(_t("mk3.ins.gap.label", lang), bed_label=_bed(bed, lang)),
                  fill(_t("mk3.ins.gap.lead", lang), budget_median=fmt_m(budget, lang),
                       supply_median=fmt_m(supply, lang), gap=fmt_m(gap, lang)),
                  {"type": "track", "lo": budget - span, "hi": supply + span, "band": [budget, supply],
                   "dots": [{"v": budget, "tone": "o", "label": fill(_t("mk2.lk.ruler.demand", lang), price=fmt_m(budget, lang))},
                            {"v": supply, "tone": "b", "label": fill(_t("mk2.lk.ruler.supply", lang), price=fmt_m(supply, lang))}]},
                  fill(_t("mk3.ins.gap.src", lang), share_ge=_pct(p.get("share_ge", 0), lang),
                       supply_median=fmt_m(supply, lang), n=fmt_n(_n(week, "budget_median", bed), lang)))


def _foreign(p, week, lang):
    names = _parts("mk3.ins.foreign.rows", lang)
    vals = [(p.get("wifi", 0), "o"), (p.get("quiet", 0), "o"), (p.get("workspace", 0), "o"), (p.get("field_wifi", 0), "b")]
    return _block("foreign", _t("mk3.ins.foreign.label", lang),
                  fill(_t("mk3.ins.foreign.lead", lang), wifi10=_x10_text(p.get("wifi", 0), lang),
                       field10=_x10_text(p.get("field_wifi", 0), lang)),
                  {"type": "bars", "max": 100, "rows": [{"label": name, "v": v, "text": _pct(v, lang), "tone": tone}
                                                        for name, (v, tone) in zip(names, vals)]},
                  fill(_t("mk3.ins.foreign.src", lang), foreign_pct=_pct(p.get("foreign_pct", 0), lang)))


def _trend(p, week, lang):
    label = _copy.text_get(f"mk2.topic.{p.get('topic')}", lang)
    if not label:
        return None
    before, now = p.get("prev_pct", 0), p.get("pct", 0)
    names = _parts("mk3.wk.price.legend", lang)
    return _block("trend", _cap(label),
                  fill(_t("mk3.ins.trend.lead", lang), topic=_lower_first(label), prev_pct=_pct(before, lang), pct=_pct(now, lang)),
                  {"type": "cols", "cols": [{"label": names[0], "v": before, "text": _pct(before, lang), "tone": "h"},
                                            {"label": names[1], "v": now, "text": _pct(now, lang), "tone": "o"}]},
                  _t("mk3.ins.trend.src", lang))


MARKET_ORDER = ("week", "lease", "gap", "area", "foreign", "trend")
_INSIGHT = {"lease": _lease, "gap": _gap, "foreign": _foreign, "trend": _trend}
LINKS = {"gap": "price", "foreign": "fields", "trend": "post"}


def market_blocks(market, shown_cards, lang="vi"):
    """Thứ tự cố định: Tóm tắt tuần, Thời hạn, Lệch giá, Khu, Khách nước ngoài, Chủ đề tăng (khối nào không đủ số thì bỏ)."""
    week = market.get("week") or {}
    stored = {item.get("kind"): item.get("params") or {} for item in market.get("insights") or []}
    card_no = {card["kind"]: card["n"] for card in shown_cards}
    out = []
    for kind in MARKET_ORDER:
        if kind == "week":
            block = week_block(market, lang)
        elif kind == "area":
            block = area_block(week, lang)     # tính lại từ số tuần theo thước mới, không dựa params cũ
        elif kind in stored:
            block = _INSIGHT[kind](stored[kind], week, lang)
        else:
            block = None
        if block is None:
            continue
        number = card_no.get(LINKS.get(kind))
        if number is not None:
            block["link_card"] = number
            block["link"] = fill(_t("mk3.ins.link", lang), n=number)
        out.append(block)
    return out


# ---------------------------------------------------------------- tab Số liệu: phần tra quận + phòng
def _nearest(levels, value):
    return min(levels, key=lambda lv: (abs(lv["price"] - value), lv["price"]))


def lookup_blocks(lookup, lang="vi"):
    bed, district = lookup.get("bed"), lookup.get("district")
    bed_label = _bed(bed, lang)
    supply, demand = lookup.get("supply_median"), lookup.get("demand_median")
    p25, p75 = lookup.get("supply_p25"), lookup.get("supply_p75")
    legend = _parts("mk3.lk.legend", lang)
    blocks = []
    # 1) giá chào và khách trả (thước)
    lead = None
    if supply is not None and demand is not None:
        lead = fill(_t("mk3.lk.lead", lang), supply_median=fmt_m(supply, lang), demand_median=fmt_m(demand, lang),
                    gap=fmt_m(round(supply - demand, 1), lang))
    vals = [v for v in (supply, demand, p25, p75) if v is not None]
    viz = None
    if vals:
        lo, hi = _scale(vals, 4)
        dots = []
        if demand is not None:
            dots.append({"v": demand, "tone": "o", "label": fill(_t("mk2.lk.ruler.demand", lang), price=fmt_m(demand, lang))})
        if supply is not None:
            dots.append({"v": supply, "tone": "b", "label": fill(_t("mk2.lk.ruler.supply", lang), price=fmt_m(supply, lang))})
        viz = {"type": "ruler", "lo": lo, "hi": hi, "ticks": _ticks(lo, hi),
               "band": [p25, p75] if p25 is not None and p75 is not None else None, "dots": dots,
               "legend": ([{"tone": "band", "text": fill(legend[3], range=fmt_m(p25, lang) + "–" + fmt_m(p75, lang))}]
                          if p25 is not None and p75 is not None else [])}
    blocks.append(_block("lk_price", fill(_t("mk3.lk.label", lang), bed_label=bed_label,
                                          district=_copy.district_label(district, lang)), lead, viz,
                         fill(_t("mk3.lk.src", lang), n=fmt_n(lookup.get("supply_n") or 0, lang),
                              k=fmt_n(lookup.get("demand_budget_n") or 0, lang))))
    # 2) mức giá -> bao nhiêu khách đủ tiền
    levels = [lv for lv in lookup.get("levels") or [] if lv.get("pct") is not None]
    lead = None
    if len(levels) >= 2:
        second = _nearest(levels, supply if supply is not None else levels[-1]["price"])
        first = _nearest(levels, demand if demand is not None else levels[0]["price"])
        if first["price"] == second["price"]:
            idx = levels.index(second)
            first = levels[idx - 1] if idx > 0 else levels[idx + 1]
        first, second = sorted((first, second), key=lambda lv: lv["price"])
        lead = fill(_t("mk3.lk.levels.lead", lang), p1=fmt_m(first["price"], lang), x1=x10(first["pct"]) or 0,
                    p2=fmt_m(second["price"], lang), x2=x10(second["pct"]) or 0)
    blocks.append(_block("lk_levels", _t("mk3.lk.levels.label", lang), lead,
                         {"type": "levels", "rows": [{"label": _money(lv["price"], lang), "v": lv.get("pct"),
                                                      "text": "—" if lv.get("pct") is None else _pct(lv["pct"], lang)}
                                                     for lv in lookup.get("levels") or []]}))
    # 3) so các quận (thước từng quận)
    rows = [r for r in lookup.get("compare") or [] if r.get("median") is not None]
    if rows:
        cheapest = min(r["median"] for r in rows)
        names = [r.get("district_label") or _copy.district_label(r["district"], lang) for r in rows if r["median"] == cheapest]
        joiner = " and " if _copy.is_en(lang) else " và "
        vals = [v for r in rows for v in (r.get("p25"), r.get("p75"), r.get("median"), r.get("demand_median")) if v is not None]
        lo, hi = _scale(vals, 2)
        few = [r.get("district_label") or _copy.district_label(r["district"], lang) for r in rows if r.get("demand_median") is None]
        out_rows = []
        for r in rows:
            dots = ([{"v": r["demand_median"], "tone": "o"}] if r.get("demand_median") is not None else []) + \
                   [{"v": r["median"], "tone": "b"}]
            band = [r["p25"], r["p75"]] if r.get("p25") is not None and r.get("p75") is not None else None
            out_rows.append({"label": r.get("district_label") or _copy.district_label(r["district"], lang),
                             "on": r["district"] == district, "band": band, "dots": dots, "text": _money(r["median"], lang)})
        blocks.append(_block("lk_compare", fill(_t("mk2.lk.compare", lang), bed_label=bed_label),
                             fill(_t("mk3.lk.cmp.lead", lang), districts=joiner.join(names), price=fmt_m(cheapest, lang)),
                             {"type": "rows", "lo": lo, "hi": hi, "ticks": _ticks(lo, hi), "rows": out_rows,
                              "legend": [{"tone": "b", "text": legend[0]}, {"tone": "band", "text": legend[1]},
                                         {"tone": "o", "text": legend[2]}]},
                             fill(_t("mk3.lk.cmp.few", lang), district=", ".join(few)) if few else None))
    return blocks


# ---------------------------------------------------------------- tab Số liệu: phần tuần
def _price_week(market, lang):
    week, prev = market.get("week") or {}, market.get("prev_week") or {}
    rows, changes, total = [], [], 0
    legend = _parts("mk3.wk.price.legend", lang)
    missing_prev = []
    for bed in BED_ORDER:
        this, before = _val(week, "apt_median", bed), _val(prev, "apt_median", bed)
        if this is None:
            continue
        total += _n(week, "apt_median", bed)
        if before is None:
            missing_prev.append(bed)
        else:
            changes.append((bed, 100.0 * (this / before - 1), before, this))
        rows.append({"bed": bed, "this": this, "prev": before})
    if not rows:
        return None
    lead = None
    rising = [c for c in changes if c[1] > 0]
    if rising:   # câu duyệt viết «{prev} tr lên {this} tr» nên vế đầu luôn là loại tăng nhiều nhất
        first = max(rising, key=lambda c: c[1])
        others = [c for c in changes if c[0] != first[0] and round(c[1], 1) != 0]
        template = _t("mk3.wk.price.lead", lang)
        token = _dir_token(lang)
        if others:
            second = max(others, key=lambda c: abs(c[1]))
            lead = _dirs(template, token, [_dir_word(first[1], lang), _dir_word(second[1], lang)])
            lead = fill(lead, bed2=_cap(_bed(second[0], lang)), pct2=_pct(abs(second[1]), lang))
        else:
            lead = _dirs(template.split(" {bed2}")[0], token, [_dir_word(first[1], lang)])
        lead = _cap(fill(lead, bed_label=_bed(first[0], lang), pct=_pct(abs(first[1]), lang),
                         prev=fmt_m(round(first[2], 1), lang), this=fmt_m(round(first[3], 1), lang)))
    vals = [v for r in rows for v in (r["this"], r["prev"]) if v is not None]
    lo, hi = _scale(vals, 2)
    on = max(rising, key=lambda c: c[1])[0] if rising else None
    out = []
    for r in rows:
        dots = ([{"v": r["prev"], "tone": "h"}] if r["prev"] is not None else []) + [{"v": r["this"], "tone": "b"}]
        seg = sorted([r["prev"], r["this"]]) if r["prev"] is not None else None
        out.append({"label": _cap(_bed(r["bed"], lang)), "on": r["bed"] == on, "seg": seg, "dots": dots,
                    "text": _money(r["this"], lang)})
    leg = [{"tone": "h", "text": legend[0]}, {"tone": "b", "text": legend[1]}]
    leg += [{"tone": None, "text": fill(legend[2], bed_label=_cap(_bed(bed, lang)))} for bed in missing_prev]
    return _block("wk_price", _t("mk2.wk.price", lang), lead,
                  {"type": "rows", "lo": lo, "hi": hi, "rows": out, "legend": leg},
                  fill(_t("mk3.wk.price.src", lang), n=fmt_n(total, lang)))


def _topics(weekly_topics, lang):
    rows = (weekly_topics or {}).get("rows") or []
    if not rows:
        return None
    top = rows[0]
    return _block("wk_topics", _t("mk2.wk.topics", lang),
                  fill(_t("mk3.wk.topics.lead", lang), topic=top["label"], pct=_pct(top["pct"], lang)),
                  {"type": "top", "max": max(r["pct"] for r in rows) * 1.05,
                   "rows": [{"label": r["label"], "v": r["pct"], "text": _pct(r["pct"], lang), "arrow": r.get("arrow")}
                            for r in rows]},
                  _t("mk3.wk.topics.src", lang))


def _budget(weekly_budget, lang):
    rows = [r for r in (weekly_budget or {}).get("rows") or [] if r.get("supply_median") is not None]
    if not rows:
        return None
    lead = None
    if all(r["budget_median"] < r["supply_median"] for r in rows):
        pool = [r for r in rows if not r["few"]] or rows
        widest = max(pool, key=lambda r: r["supply_median"] - r["budget_median"])
        lead = fill(_t("mk3.wk.budget.lead", lang), bed_label=_bed(widest["bed"], lang),
                    gap=fmt_m(round(widest["supply_median"] - widest["budget_median"], 1), lang))
    else:   # chưa có câu duyệt cho «không phải mọi loại phòng»: dùng câu cũ đã duyệt 11/12
        lead = (weekly_budget or {}).get("lead")
    vals = [v for r in rows for v in (r["budget_median"], r["supply_median"])]
    lo, hi = _scale(vals, 2)
    few = [r for r in rows if r["few"]]
    out = []
    for r in rows:
        diff = round(r["budget_median"] - r["supply_median"], 1)
        sign = "−" if diff < 0 else "+" if diff > 0 else ""
        out.append({"label": _cap(_bed(r["bed"], lang)), "on": False, "few": r["few"],
                    "seg": sorted([r["budget_median"], r["supply_median"]]),
                    "dots": [{"v": r["budget_median"], "tone": "o"}, {"v": r["supply_median"], "tone": "b"}],
                    "text": sign + _money(abs(diff), lang)})
    return _block("wk_budget", _t("mk2.wk.budget", lang), lead,
                  {"type": "rows", "lo": lo, "hi": hi, "rows": out,
                   "legend": [{"tone": "o", "text": _t("mk2.wk.budget.demand", lang)},
                              {"tone": "b", "text": _t("mk2.wk.budget.supply", lang)}]},
                  fill(_t("mk3.wk.budget.few", lang), bed_label=_cap(_bed(few[0]["bed"], lang)), n=fmt_n(few[0]["n"], lang))
                  if few else None)


def _fields(weekly_fields, lang):
    rows = (weekly_fields or {}).get("rows") or []
    if not rows:
        return None
    more = [(r, r["ask_pct"] / r["field_pct"]) for r in rows if r["field_pct"] and r["ask_pct"] > r["field_pct"]]
    lead = None
    if more:
        ratios = [int(math.floor(x + 0.5)) for _, x in more]
        sep = ", "
        lead = fill(_t("mk3.wk.fields.lead", lang), topics=sep.join(_lower_first(r["label"]) for r, _ in more),
                    lo=min(ratios), hi=max(ratios))
    hi = math.ceil(max(max(r["ask_pct"], r["field_pct"]) for r in rows) / 10.0) * 10 or 10
    out = []
    for r in rows:
        ratio = (r["ask_pct"] / r["field_pct"]) if r["field_pct"] else None
        out.append({"label": r["label"], "on": False, "seg": sorted([r["field_pct"], r["ask_pct"]]),
                    "dots": [{"v": r["field_pct"], "tone": "b"}, {"v": r["ask_pct"], "tone": "o"}],
                    "text": "×" + str(int(math.floor(ratio + 0.5))) if ratio else "—"})
    return _block("wk_fields", _t("mk2.wk.fields", lang), lead,
                  {"type": "rows", "lo": 0, "hi": hi, "rows": out,
                   "legend": [{"tone": "o", "text": _t("mk2.wk.fields.ask", lang)},
                              {"tone": "b", "text": _t("mk2.wk.fields.has", lang)}]})


def _areas(market, lang):
    rows = area_rows(market.get("week") or {})
    if not rows:
        return None
    return _block("wk_areas", _t("mk2.wk.areas", lang), _t("mk3.wk.areas.lead", lang), area_viz(rows, lang),
                  _t("mk3.ins.area.src", lang))


STATS_WEEK_ORDER = ("wk_price", "wk_topics", "wk_budget", "wk_fields", "wk_areas")


def weekly_blocks(market, weekly, lang="vi"):
    found = [_price_week(market, lang), _topics(weekly.get("topics"), lang), _budget(weekly.get("budget"), lang),
             _fields(weekly.get("fields"), lang), _areas(market, lang)]
    return [b for b in found if b is not None]


def week_section(weekly, lang="vi"):
    return fill(_t("mk3.wk.section", lang), week=weekly.get("week_label") or "", prev_week=weekly.get("prev_week_label") or "")
