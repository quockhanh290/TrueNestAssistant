"""Rule D (owner 47, 51, 53): every price is shown; a price far from the area's median only carries a flag. Spec 2.D.

Price-neutral: a card is read as the whole set {price_vnd} + other_prices. The main price (54) is test_kr_b54_*.
"""
import pytest

from khorule_harness import (  # noqa: F401
    A, ADMIN, B, C, D, INCOMPLETE, LOW, M, app, copy, others, world,
)

ALWAYS = 50                                                  # far over every median used here, so always flagged


def vnd(*millions):
    return sorted(int(round(x * M)) for x in millions)


def area(w, *millions, **over):
    """Comparable homes of the same district, bedrooms and type, one listing each."""
    return [w.put(D, vnd(x)[0], **over) for x in (millions or (10,) * 5)]


def card(w, ids):
    found = [e for e in w.stock() if e["id"] in ids]
    assert len(found) == 1, [(e["id"], e["price_vnd"]) for e in found]
    return found[0]


def shown(entry):
    return sorted({entry["price_vnd"], *others(entry)})


def flagged(entry):
    return entry.get("suspect_prices", [])


@pytest.mark.parametrize("median,price,wrong", [(10, 3.3, True), (10, 3.4, False), (10, 30, False), (10, 30.1, True),
                                                (9, 3, False), (9, 27, False), (9, 2.9, True), (9, 27.1, True)])
def test_d_label_boundaries(world, median, price, wrong):
    area(world, *(median,) * 5)
    ids = world.home(copy(A, vnd(price)[0]), copy(B, ALWAYS * M))
    entry = card(world, ids)
    assert shown(entry) == vnd(price, ALWAYS)
    assert flagged(entry) == (vnd(price, ALWAYS) if wrong else vnd(ALWAYS))


def test_d_label_four_homes_are_too_few_five_are_enough(world):
    area(world, *(10,) * 4)
    lid = world.put(A, vnd(1.2)[0])
    assert "suspect_prices" not in card(world, [lid]), "four homes to compare with"
    area(world, 10)
    assert flagged(card(world, [lid])) == vnd(1.2)


def test_d_label_a_twin_is_one_comparable(world):
    area(world, *(10,) * 3)
    world.home(copy(B, 10 * M), copy(C, 10 * M))             # five listings, four homes
    lid = world.put(A, vnd(1.2)[0])
    assert "suspect_prices" not in card(world, [lid]), "one price per home"
    area(world, 10)
    assert flagged(card(world, [lid])) == vnd(1.2)


def test_d_label_the_whole_home_is_left_out_of_its_median(world):
    area(world, 10, 10, 10, 30, 30)                          # median 10, and 20 if the home counted itself
    ids = world.home(copy(A, vnd(31)[0]), copy(B, ALWAYS * M))
    assert flagged(card(world, ids)) == vnd(31, ALWAYS)


@pytest.mark.parametrize("field,value", [("district", "Sơn Trà"), ("bedrooms", 3), ("property_type", "villa")])
def test_d_label_never_falls_back_to_a_wider_cell(world, field, value):
    area(world)
    lid = world.put(A, vnd(1.2)[0], **{field: value})
    assert "suspect_prices" not in card(world, [lid]), "five homes of another cell are no comparables"
    area(world, **{field: value})
    assert flagged(card(world, [lid])) == vnd(1.2)


@pytest.mark.parametrize("how", ["uncertain", "four_photos", "incomplete", "low_score", "never_asked"])
def test_d_label_compares_with_the_broad_area(world, how):
    area(world, *(10,) * 4)
    fifth = world.put(D, 10 * M, status="uncertain" if how == "uncertain" else "submitted",
                      **(INCOMPLETE if how == "incomplete" else LOW if how == "low_score" else {}))
    if how == "four_photos":
        world.pictures(fifth, *["n%d" % i for i in range(4)])
    elif how == "never_asked":
        world.age(fifth, 25)
    if how not in ("never_asked", "four_photos"):            # hiding at read time and the photo bar are changes
        assert fifth not in world.stock_ids(), "fixture: not on the danh mục"
    lid = world.put(A, vnd(1.2)[0])
    assert flagged(card(world, [lid])) == vnd(1.2)


@pytest.mark.parametrize("prices,wrong", [((1.2, 12), (1.2,)), ((19, 25), ()), ((10, 12, 14), ()), ((12, 12.3, 30), ()),
                                          ((5, 5.5, 12, 12.5), ()), ((1.2, ALWAYS), (1.2, ALWAYS))])
def test_d_every_price_is_shown_and_the_admin_hears_nothing(world, prices, wrong):
    area(world)
    ids = world.home(*[copy(b, vnd(p)[0]) for b, p in zip((A, B, C, D), prices)])
    entry = card(world, ids)
    assert shown(entry) == vnd(*prices)
    assert flagged(entry) == vnd(*wrong)
    assert entry["copies"] == len(prices)
    assert world.report() == []


def test_d_a_flagged_copy_still_gives_its_fields(world):
    area(world)
    ids = world.home(copy(A, 12 * M, amenities=["pool", "gym"]), copy(B, vnd(1.2)[0], amenities=["pool", "sauna"]))
    entry = card(world, ids)
    assert flagged(entry) == vnd(1.2)
    assert {"gym", "sauna"} <= set(entry["amenities"])


def test_d_a_flagged_copy_still_gives_photos_to_the_bar(world):
    area(world)
    a, b = world.home(copy(A, 12 * M), copy(B, vnd(1.2)[0]))
    world.pictures(a, "fa-1", "fa-2", "fa-3")
    world.pictures(b, "fa-1", "fa-2", "fb-3", "fb-4")
    entry = card(world, [a, b])
    assert flagged(entry) == vnd(1.2)
    assert len(entry["photos"]) == 5


def test_d_a_flagged_copy_may_be_the_complete_one(world):
    area(world)
    ids = world.home(copy(A, 12 * M, **INCOMPLETE), copy(B, vnd(1.2)[0]))
    entry = card(world, ids)
    assert flagged(entry) == vnd(1.2) and shown(entry) == vnd(1.2, 12)


def test_d_list_and_detail_carry_the_flag(app):
    area(app.world)
    ids = app.world.home(copy(A, 12 * M), copy(B, vnd(1.2)[0]))
    status, body, _ = app.call("GET", "/api/kho")
    assert status == 200, body
    item = [i for i in body["items"] if i["id"] in ids]
    assert len(item) == 1 and shown(item[0]) == vnd(1.2, 12) and flagged(item[0]) == vnd(1.2), item
    status, detail, _ = app.call("GET", "/api/kho/" + item[0]["id"])
    assert status == 200 and shown(detail) == vnd(1.2, 12) and flagged(detail) == vnd(1.2), detail


def test_d_control_no_route_decides_a_price(app):
    """CONTROL (green before the change): there is no approve, hold or keep of a price."""
    lid = app.world.put(A, 12 * M)
    for method, path in (("GET", "/api/admin/khoprice"), ("POST", "/api/admin/khoprice/decide")):
        body = {"id": lid, "decision": "approve"} if method == "POST" else None
        assert app.call(method, path, uid=ADMIN, body=body)[0] in (404, 405), path


def test_d_control_a_flagged_price_stays_in_the_area_price(world):
    """CONTROL (green before the change): decision 17 counts a flagged home."""
    area(world)
    world.put(A, vnd(1.2)[0])
    from geo import market
    assert [c["n"] for c in market.market_table(world.path)["cells"]] == [6]
