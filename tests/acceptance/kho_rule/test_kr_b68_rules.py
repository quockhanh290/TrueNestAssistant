"""Decision 68: each listing against the median of its own cell. Spec 2.B, 2.D, 2.I.

A price level has the label when every listing at it is flagged. No anchor: the lowest of the levels without label.
"No median" is here always fewer than five homes to compare with.
Not pinned: no median because a required field is empty (the other eleven fields wait for the owner).
"""
import itertools

import pytest

from khorule_harness import A, B, C, D, M, others, world  # noqa: F401

#        listings as (price, median of its own cell)     main  prices with the label
TABLE = [(((12, 12), (40, 40)),                          12,   ()),
         (((19, 20), (25, 30)),                          19,   ()),
         (((19, 24), (25, 20)),                          25,   ()),
         (((5, 5), (12, 30)),                            5,    ()),
         (((12, 40), (40, 12)),                          12,   (12, 40)),
         (((5, None), (12, 12)),                         12,   ()),
         (((1.2, 12), (8, None)),                        8,    (1.2,)),
         (((1.2, 12), (9, None), (14, None)),            9,    (1.2,)),
         (((1.2, None), (12, 12)),                       12,   ()),
         (((1.2, 12), (1.2, None), (12, 12)),            12,   ()),
         (((1.2, 12), (1.2, 10), (12, 12)),              12,   (1.2,)),
         (((1.2, 12), (1.2, 1.2), (12, 15)),             1.2,  ()),
         (((1.2, 12), (1.2, None), (8, None)),           1.2,  ())]
ROWS = []
for spec, main, flags in TABLE:
    name = "_".join("%s@%s" % (p, "none" if m is None else m) for p, m in spec)
    for dim in ("district", "property_type", "bedrooms"):
        for order in itertools.permutations(range(len(spec))):
            ROWS.append(pytest.param(spec, main, flags, dim, order, id="%s-%s-%s" % (name, dim, "".join(map(str, order)))))
CELLS = {"district": ("Hải Châu", "Sơn Trà", "Thanh Khê"), "property_type": ("apartment", "house", "villa"),
         "bedrooms": (1, 2, 3)}


def vnd(million):
    return int(round(million * M))


def compare(w, over, m, n=5):
    for _ in range(n):
        w.put(D, vnd(m), status="uncertain", **over)


@pytest.mark.parametrize("spec,main,flags,dim,order", ROWS)
def test_b68_each_listing_against_its_own_cell(world, spec, main, flags, dim, order):
    w = world
    over = [dict({"district": "Hải Châu"}, **{dim: CELLS[dim][i]}) for i in range(len(spec))]
    for i, (_price, m) in enumerate(spec):
        compare(w, over[i], 50 if m is None else m, 4 if m is None else 5)
    made = {}
    for i in order:
        names = ["link%d-%d" % (link, k) for link in (i - 1, i) for k in (0, 1) if 0 <= link < len(spec) - 1]
        made[i] = w.put((A, B, C)[i], vnd(spec[i][0]), [] if dim == "bedrooms" else names, complete=True, **over[i])
    if dim == "bedrooms":                                    # only the admin joins two numbers of bedrooms (72)
        for i in range(len(spec) - 1):
            w.label(made[i], made[i + 1])
    entry = w.one()
    levels = sorted({vnd(p) for p, _ in spec})
    assert entry["price_vnd"] == vnd(main)
    assert entry["id"] in [made[i] for i, (p, _) in enumerate(spec) if p == main]
    assert sorted([entry["price_vnd"], *others(entry)]) == levels, "every price is shown"
    assert entry.get("suspect_prices", []) == sorted(vnd(p) for p in flags), "the label"


@pytest.mark.parametrize("swapped", [False, True])
def test_b68_its_own_home_is_no_comparable_in_any_cell(world, swapped):
    """GUARD, green today: four homes and itself are not five.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    w = world
    two = [(A, 1.2, "Hải Châu"), (B, 11, "Sơn Trà")]
    for who, price, district in two[::-1] if swapped else two:
        compare(w, {"district": district}, 12, 4)
        w.put(who, vnd(price), ["own-1", "own-2"], complete=True, district=district)
    entry = w.one()
    assert entry["price_vnd"] == vnd(1.2) and "suspect_prices" not in entry


@pytest.mark.parametrize("order", list(itertools.permutations(range(3))), ids=lambda o: "".join(map(str, o)))
def test_b68_each_cell_takes_the_lowest_of_the_listings_that_write_it(world, monkeypatch, order):
    """GUARD, green today: grouping the whole home must not pour it into the cell of the main copy.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    from geo import market
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)
    specs = [(A, 12, "Hải Châu", ["a-1", "a-2"]), (B, 11, "Hải Châu", ["a-1", "a-2", "c-1", "c-2"]),
             (C, 9, "Sơn Trà", ["c-1", "c-2"])]
    for i in order:
        who, price, district, names = specs[i]
        world.put(who, vnd(price), names, complete=True, district=district)
    found = sorted((c["district"], c["n"], c["median"]) for c in market.market_table(world.path)["cells"])
    assert found == [("Hải Châu", 1, 11 * M), ("Sơn Trà", 1, 9 * M)]
