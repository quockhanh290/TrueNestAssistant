"""Market price insights for share pages.

Honest stats computed from real tg_listings data — never fabricated.
Comparables: same district + bedrooms + property type, one count per real home, active statuses, all brokers
(anonymized aggregate). Fewer than MIN_COMPARABLES -> insufficient_data.
"""
import json

import db
from db import same_unit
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


def get_market_insight(parsed, exclude_id=None, path=None, lang="vi"):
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

    conn = db.connect(path)
    try:
        rows = conn.execute(
            "SELECT id, parsed FROM tg_listings"
            " WHERE status IN ('submitted', 'uncertain')"
            " AND duplicate_of IS NULL"
        ).fetchall()
    finally:
        conn.close()

    # Cell = (district, bedrooms, property type); a listing without a type is in no cell.
    cell = {}
    for r in rows:
        try:
            rp = master_schema.normalize_parsed(
                json.loads(r["parsed"] or "{}"))
        except (ValueError, TypeError):
            continue
        if rp.get("district") != district:
            continue
        if str(rp.get("property_type") or "").strip().lower() != ptype:
            continue
        try:
            rbr = float(rp.get("bedrooms"))
            rp_price = float(rp.get("price_vnd"))
        except (TypeError, ValueError):
            continue
        if rbr != br or rp_price <= 0:
            continue
        cell[r["id"]] = rp_price

    # Count real homes: copies of one home (several brokers) count once, at the lowest price; the
    # subject's own home (any copy) is not a comparable.
    ids = list(cell)
    if exclude_id and exclude_id in cell:
        del cell[exclude_id]
    if exclude_id:
        ids = [i for i in ids if i != exclude_id]
    groups = same_unit.same_unit_groups(([exclude_id] if exclude_id else []) + ids, path) if ids else []
    prices = []
    for group in groups:
        if exclude_id and exclude_id in group:
            continue
        prices.append(min(cell[i] for i in group))

    if len(prices) < MIN_COMPARABLES:
        return {"insufficient_data": True, "reason": "too_few",
                "count": len(prices)}

    prices.sort()
    median = _pct(prices, 0.5)
    p25 = _pct(prices, 0.25)
    p75 = _pct(prices, 0.75)
    vs_pct = (price - median) / median * 100

    if vs_pct < -15:
        label = public_text("market_very_good", lang)
    elif vs_pct < -5:
        label = public_text("market_good", lang)
    elif vs_pct <= 5:
        label = public_text("market_fair", lang)
    elif vs_pct <= 15:
        label = public_text("market_high", lang)
    else:
        label = public_text("market_very_high", lang)

    return {
        "median": median,
        "p25": p25,
        "p75": p75,
        "count": len(prices),
        "vs_median_pct": round(vs_pct, 1),
        "label": label,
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
    return {"vs_median_pct": insight["vs_median_pct"], "count": insight["count"],
            "label_vi": insight_badge_text(insight, lang), "source": "truenest",
            "source_label_vi": "so với căn trên TrueNest"}
