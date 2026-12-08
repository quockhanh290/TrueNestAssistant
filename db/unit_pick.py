"""OFFERDEDUP: one real home, one shown copy (owner decisions 05/11 and 12/11/2026).

The stock page (renter_stock) and the renter's offers page (renter_offers) both call lowest_price_units, so the rule
"each real home once, the copy of the broker with the lowest price" lives in one place. "Same real home" is rule F of
db.same_unit.same_unit_groups; this module only adds which copy is shown.
"""
from contextlib import closing
from fractions import Fraction

from .core import connect
from . import same_unit as _same_unit

# A listing a renter can still take (same set as renter_offers.LIVE_STATUSES).
LIVE_STATUSES = frozenset(("submitted", "uncertain", "active"))


def same_unit_groups(listing_ids, path=None):
    """Rule F plus the admin's labels (KHOREVIEW2): the grouping the kho uses. (Kept as a module-level name: the
    mutation tests of the kho replace it.)"""
    return _same_unit.same_unit_groups(listing_ids, path, human_labels=True)


def _price(listing):
    value = (listing.get("parsed") or {}).get("price_vnd")
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def banned_brokers(broker_ids, path=None):
    """The brokers whose account is locked (spam_strikes.banned=1, the definition of db.renter.offer_broker)."""
    ids = list(dict.fromkeys(broker_ids))
    if not ids:
        return set()
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT broker_id FROM spam_strikes WHERE banned=1 AND broker_id IN (%s)" % ",".join("?" * len(ids)),
            ids).fetchall()
    return {row[0] for row in rows}


def copy_order(copies, pinned=()):
    """copies = [(broker_id, listing)] sorted by the shown-copy preference: live first, then a pinned one, then the
    lowest price (None last), then the smallest str(id). The first item is the copy lowest_price_units shows."""
    pinned = set(pinned or ())

    def order(pair):
        listing = pair[1]
        price = _price(listing)
        return (0 if listing.get("status") in LIVE_STATUSES else 1,
                0 if listing["id"] in pinned else 1,
                1 if price is None else 0, price or 0, str(listing["id"]))

    return sorted(copies, key=order)


def offer_order(copies, pinned=(), suspect_prices=()):
    """OFFERBAL 07/12 (Khanh decision 2 + Q3): the shown-copy order of the renter's offers page. copy_order with one
    step more: a copy whose price is suspect (decision 54/68, price_info) is never the shown copy while a copy at a
    sound price is live. Order: live, pinned (the renter's pick wins), sound price, lowest price, smallest str(id)."""
    pinned, suspect = set(pinned or ()), set(suspect_prices or ())

    def order(pair):
        listing = pair[1]
        price = _price(listing)
        return (0 if listing.get("status") in LIVE_STATUSES else 1,
                0 if listing["id"] in pinned else 1,
                1 if price in suspect else 0,
                1 if price is None else 0, price or 0, str(listing["id"]))

    return sorted(copies, key=order)


def suspect_against(copies, median_of):
    """OFFERBAL Q3: the prices of one home that are suspect against an area price: under a third or over three times
    median_of(listing) (None = unknown, never suspect). Same level rule as price_info: a price is suspect only when
    every copy at that price is flagged."""
    levels = {}
    for _broker_id, listing in copies:
        price = _price(listing)
        if price is None:
            continue
        median = median_of(listing)
        median = Fraction(str(median)) if median else None
        levels.setdefault(price, []).append(bool(median and (Fraction(price) > 3 * median
                                                             or 3 * Fraction(price) < median)))
    return sorted(price for price, flags in levels.items() if all(flags))


def other_copies(rep, copies):
    """OFFERBAL 2.2.2: the copies of one home shown as «other agents» of its shown copy ``rep``: live only, never the
    shown copy's own broker (B5: two posts of one broker are not two agents), one copy per broker (his lowest), price
    ascending (equal prices in offer_order). copies = [(broker_id, listing)] already without locked brokers."""
    best = {}
    for pair in copy_order(copies):
        broker_id, listing = pair
        if broker_id == rep[0] or listing.get("status") not in LIVE_STATUSES or _price(listing) is None:
            continue
        best.setdefault(broker_id, pair)
    return sorted(best.values(), key=lambda pair: (_price(pair[1]), str(pair[1]["id"])))


def _quality_order(pair):
    from . import listing_rules
    listing = pair[1]
    return (-listing_rules.listing_quality(listing),
            -(listing.get("confirmed_at") or listing.get("created_at") or 0), str(listing["id"]))


def price_info(copies, path=None):
    """Decision 54/68 for one already-grouped home."""
    from geo import market
    rows = []
    cells = None
    for pair in copies:
        price = _price(pair[1])
        if price is None:
            continue
        if cells is None:       # one home: every copy leaves the same group out, so the cells are read once
            cells = market._market_cells(path, pair[1]["id"])
        insight = market.get_market_insight(pair[1].get("parsed") or {}, exclude_id=pair[1]["id"], path=path,
                                            cells=cells)
        median = None if insight.get("insufficient_data") else insight.get("median")
        median = Fraction(str(median)) if median else None
        flagged = bool(median and (Fraction(price) > 3 * median or 3 * Fraction(price) < median))
        rows.append((pair, price, median, flagged))
    by_price = {}
    for pair, price, median, flagged in rows:
        by_price.setdefault(price, []).append((pair, median, flagged))
    suspect = {price for price, level in by_price.items() if all(item[2] for item in level)}
    ok = sorted(price for price in by_price if price not in suspect)
    if not ok:
        main_price = min(by_price)
    else:
        anchors = [(max(Fraction(price), median) / min(Fraction(price), median), price)
                   for _pair, price, median, flagged in rows if median and not flagged]
        if anchors:
            anchor = min(anchors)[1]
            choices = [price for price in ok if 5 * price >= 4 * anchor]
            main_price = min(choices) if choices else min(ok)
        else:
            main_price = min(ok)
    tied = [pair for pair, price, _median, _flagged in rows if price == main_price]
    return {"rep": sorted(tied, key=_quality_order)[0], "suspect_prices": sorted(suspect)}


def lowest_price_units(copies, pinned=(), path=None, human_labels=False, keep_ids=None):
    """copies = [(broker_id, listing dict)]; pinned = listing ids the renter already picked.

    Returns [{"copies": [(broker_id, listing)], "rep": (broker_id, listing)}], one per real home. A locked broker's
    copy is never the shown copy and is not in "copies"; a home with only locked copies is not returned. The shown
    copy: live first, then a pinned one, then the lowest price (None last), then the smallest str(id)."""
    by_id = {}
    for broker_id, listing in copies or ():
        by_id.setdefault(listing["id"], (broker_id, listing))
    if not by_id:
        return []
    banned = banned_brokers([broker_id for broker_id, _ in by_id.values()], path)
    keep = set(by_id) if keep_ids is None else set(keep_ids)
    from geo import market
    units = []
    groups = (same_unit_groups(list(by_id), path) if human_labels
              else _same_unit.same_unit_groups(list(by_id), path))
    with market.cells_scope():      # OFFERSPEED: one read of the market for every home, not one per home
        for group in groups:
            members = [by_id[listing_id] for listing_id in group
                       if listing_id in keep and by_id[listing_id][0] not in banned]
            if members:
                rep = price_info(members, path)["rep"] if human_labels else copy_order(members, pinned)[0]
                units.append({"copies": members, "rep": rep})
    return units
