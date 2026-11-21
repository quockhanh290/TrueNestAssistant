"""OFFERDEDUP: one real home, one shown copy (owner decisions 05/11 and 12/11/2026).

The stock page (renter_stock) and the renter's offers page (renter_offers) both call lowest_price_units, so the rule
"each real home once, the copy of the broker with the lowest price" lives in one place. "Same real home" is rule F of
db.same_unit.same_unit_groups; this module only adds which copy is shown.
"""
from contextlib import closing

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


def lowest_price_units(copies, pinned=(), path=None, human_labels=False):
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
    units = []
    groups = (same_unit_groups(list(by_id), path) if human_labels
              else _same_unit.same_unit_groups(list(by_id), path))
    for group in groups:
        members = [by_id[listing_id] for listing_id in group if by_id[listing_id][0] not in banned]
        if members:
            units.append({"copies": members, "rep": copy_order(members, pinned)[0]})
    return units
