"""Market price insights for share pages.

Honest stats computed from real tg_listings data — never fabricated.
Comparables: same district + bedrooms + property type, one count per real home, active statuses, all brokers
(anonymized aggregate). Fewer than MIN_COMPARABLES -> insufficient_data.
"""
import contextlib
import contextvars
import json

import db
from db import same_unit, unit_pick
from core import schema as master_schema
from listings.listing_codes import public_text

MIN_COMPARABLES = 5
ACTIVE_STATUSES = ("submitted", "uncertain")


def _pct(sorted_vals, q):
    """Linear-interpolation percentile (works for any n >= 1)."""
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * q
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return float(sorted_vals[f])
    return float(sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f))


_LEVEL_TEXT = {"very_low": "market_very_good", "low": "market_good", "fair": "market_fair",
               "high": "market_high", "very_high": "market_very_high"}


def level(vs_pct):
    """The one place that turns "percent versus the median" into a level (5% and 15% are the owner's cut-offs)."""
    if vs_pct < -15:
        return "very_low"
    if vs_pct < -5:
        return "low"
    if vs_pct <= 5:
        return "fair"
    if vs_pct <= 15:
        return "high"
    return "very_high"


def _parsed_row(row):
    try:
        return master_schema.normalize_parsed(json.loads(row["parsed"] or "{}"))
    except (ValueError, TypeError):
        return {}


def _cell_key(parsed):
    district = parsed.get("district")
    ptype = str(parsed.get("property_type") or "").strip().lower()
    try:
        bedrooms = float(parsed.get("bedrooms"))
        price = float(parsed.get("price_vnd"))
    except (TypeError, ValueError):
        return None, None
    if not district or not ptype or bedrooms != int(bedrooms) or price <= 0:
        return None, None
    return (district, int(bedrooms), ptype), price


# OFFERSPEED 28/11: one read of the market per request. The grouping of every active home does not depend on which
# home is left out, so a request that prices many homes (the kho, the offers page) reads and groups once, then each
# home only drops its own group's contributions. Outside a scope every call reads fresh, as before.
_SCOPE = contextvars.ContextVar("market_cells_scope", default=None)


@contextlib.contextmanager
def cells_scope():
    """Inside: _market_cells reads the database and groups the market once per path (nested scopes share it). Use it
    only around read-only work: a listing written inside the scope is not seen by the cells."""
    if _SCOPE.get() is not None:
        yield
        return
    token = _SCOPE.set({})
    try:
        yield
    finally:
        _SCOPE.reset(token)


def _market_cells(path=None, exclude_id=None):
    """Decision 17/68/74/76: group first, then contribute once per cell. The group holding exclude_id gives
    nothing (a home is not its own comparable)."""
    memo = _SCOPE.get()
    if memo is None:
        base = _market_base(path)
    else:
        base = memo.get(path)
        if base is None:
            base = memo[path] = _market_base(path)
    pairs, group_of = base
    skip = group_of.get(exclude_id) if exclude_id else None
    if skip is None:
        return {key: [price for _gi, price in items] for key, items in pairs.items()}
    cells = {}
    for key, items in pairs.items():
        prices = [price for gi, price in items if gi != skip]
        if prices:
            cells[key] = prices
    return cells


def _market_base(path=None):
    """({cell key: [(group index, lowest price of that group in the cell)]} in group order, {listing id: group
    index}): the one read and grouping _market_cells derives every answer from."""
    conn = db.connect(path)
    try:
        rows = conn.execute(
            "SELECT id, broker_id, parsed FROM tg_listings"
            " WHERE status IN ('submitted', 'uncertain') AND duplicate_of IS NULL").fetchall()
    finally:
        conn.close()
    parsed = {row["id"]: _parsed_row(row) for row in rows}
    # Empty bedrooms cannot bridge the kho/market grouping (74). Other missing
    # cell fields may still bridge, so they remain in ids.
    ids = []
    for row in rows:
        listing_id = row["id"]
        try:
            float(parsed[listing_id].get("bedrooms"))
        except (TypeError, ValueError):
            continue
        ids.append(listing_id)
    brokers = {row["id"]: row["broker_id"] for row in rows}
    banned = unit_pick.banned_brokers(brokers.values(), path)
    groups = same_unit.same_unit_groups(ids, path, human_labels=True) if ids else []
    pairs, group_of = {}, {}
    for gi, group in enumerate(groups):
        for listing_id in group:
            group_of[listing_id] = gi
        per_cell = {}
        for listing_id in group:
            if brokers.get(listing_id) in banned:
                continue
            key, price = _cell_key(parsed.get(listing_id, {}))
            if key is not None:
                per_cell[key] = min(price, per_cell.get(key, price))
        for key, price in per_cell.items():
            pairs.setdefault(key, []).append((gi, price))
    return pairs, group_of


def get_market_insight(parsed, exclude_id=None, path=None, lang="vi", cells=None):
    """Price positioning vs comparable listings.

    Returns {"median","p25","p75","count","vs_median_pct","label"} or
    {"insufficient_data": True, ...} when comparables are too few or the
    listing lacks district/bedrooms/price.
    """
    p = master_schema.normalize_parsed(parsed or {})
    district = p.get("district")
    price = p.get("price_vnd")
    ptype = str(p.get("property_type") or "").strip().lower()
    try:
        br = float(p.get("bedrooms"))
        price = float(price)
    except (TypeError, ValueError):
        br, price = None, None
    if not district or br is None or not price or price <= 0 or not ptype:
        return {"insufficient_data": True, "reason": "missing_fields"}

    if cells is None:
        cells = _market_cells(path, exclude_id)
    prices = list(cells.get((district, int(br), ptype), ()))

    if len(prices) < MIN_COMPARABLES:
        return {"insufficient_data": True, "reason": "too_few",
                "count": len(prices)}

    prices.sort()
    median = _pct(prices, 0.5)
    p25 = _pct(prices, 0.25)
    p75 = _pct(prices, 0.75)
    vs_pct = (price - median) / median * 100

    level_code = level(vs_pct)
    label = public_text(_LEVEL_TEXT[level_code], lang)

    return {
        "median": median,
        "p25": p25,
        "p75": p75,
        "min": prices[0],
        "max": prices[-1],
        "count": len(prices),
        "vs_median_pct": round(vs_pct, 1),
        "label": label,
        "level": level_code,
    }


def insight_badge_text(insight, lang="vi"):
    """Short Vietnamese line for the share-page badge, e.g.
    'thấp hơn 12% so với trung bình khu vực'."""
    if insight.get("insufficient_data"):
        return None
    pct = abs(insight["vs_median_pct"])
    if pct < 0.5:
        return public_text("market_equal", lang)
    key = "market_lower" if insight["vs_median_pct"] < 0 else "market_higher"
    return public_text(key, lang, pct=f"{pct:.0f}")


def listing_market_summary(listing, lang="vi", path=None):
    """Market line for the broker's listing detail, or None without data.

    Same call as the share page (webapp/share.py), so both agree.
    """
    insight = get_market_insight(listing["parsed"], exclude_id=listing["id"], path=path, lang=lang)
    if insight.get("insufficient_data"):
        return None
    price = master_schema.normalize_parsed(listing.get("parsed") or {}).get("price_vnd")
    return {"vs_median_pct": insight["vs_median_pct"], "count": insight["count"],
            "label_vi": insight_badge_text(insight, lang), "source": "truenest",
            "source_label_vi": "so với căn trên TrueNest", "price": price,
            "median": insight["median"], "p25": insight["p25"], "p75": insight["p75"],
            "min": insight["min"], "max": insight["max"]}


def market_table(path=None):
    """Median asking price per cell (district, bedrooms, property type) for the public /kho price table.

    Same cell, same counting as get_market_insight: active listings, one count per real home (several brokers = one,
    at the lowest price). A cell below MIN_COMPARABLES homes gets median None and only its count: never a lookup into a
    wider cell. Returns {"min_n": MIN_COMPARABLES, "cells": [{district, bedrooms, property_type, n, median}]}.
    """
    out = []
    for (district, bedrooms, ptype), values in sorted(_market_cells(path).items()):
        prices = sorted(values)
        out.append({"district": district, "bedrooms": bedrooms, "property_type": ptype, "n": len(prices),
                    "median": _pct(prices, 0.5) if len(prices) >= MIN_COMPARABLES else None})
    return {"min_n": MIN_COMPARABLES, "cells": out}
