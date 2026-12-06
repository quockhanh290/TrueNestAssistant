"""Rule I on /kho and the market price: one home, one count, grouped before the cells. Spec 2.I."""
import pytest

from khorule_harness import A, B, C, D, INCOMPLETE, LOW, M, app, copy, world  # noqa: F401

from geo import market


@pytest.fixture(autouse=True)
def _one_home_is_enough(monkeypatch):
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)        # the median of a one-home cell is that home's price


def cells(world):
    table = market.market_table(world.path)
    assert table["cells"], "the fixture must reach the market"
    return sorted((c["district"], c["n"], c["median"]) for c in table["cells"])


def insight(world, district="Hải Châu", exclude=None):
    return market.get_market_insight({"district": district, "bedrooms": 2, "property_type": "apartment",
                                      "price_vnd": 10 * M}, exclude_id=exclude, path=world.path)


def test_i_same_label_across_two_cells_counts_once_in_each_cell(world):
    """CONTROL, green before and after 68: today the cells are split before grouping."""
    a, b = world.maybe(copy(A, 12 * M), copy(B, 11 * M))
    world.label(a, b)
    assert world.one()["district"] == "Sơn Trà"
    assert cells(world) == [("Hải Châu", 1, 12 * M), ("Sơn Trà", 1, 11 * M)]
    assert insight(world, "Hải Châu").get("count") == 1
    assert insight(world, "Sơn Trà").get("count") == 1


def test_i_rule_home_across_two_cells_counts_once(world):
    """CONTROL, green before and after 68: today the cells are split before grouping."""
    world.home(copy(A, 12 * M, district="Hải Châu"), copy(B, 11 * M, district="Sơn Trà"))
    assert cells(world) == [("Hải Châu", 1, 12 * M), ("Sơn Trà", 1, 11 * M)]


def test_i_same_label_in_one_cell_counts_once(world):
    a, b = world.maybe(copy(A, 12 * M, bedrooms=2), copy(B, 11 * M, district="Hải Châu", bedrooms=2, area_m2=100))
    world.label(a, b)
    assert cells(world) == [("Hải Châu", 1, 11 * M)]
    assert insight(world)["count"] == 1 and insight(world)["median"] == 11 * M


def test_i_different_label_is_two_homes_everywhere(world):
    a, b = world.home(copy(A, 12 * M), copy(B, 11 * M))
    world.label(a, b, "different")
    assert world.stock_ids() == sorted([a, b])
    assert cells(world) == [("Hải Châu", 2, 11.5 * M)]


@pytest.mark.parametrize("how", [None, "rented", "draft", "banned", "hidden", "incomplete"])
def test_i_human_labels_bridge_a_middle_that_is_filtered_out(world, how):
    """CONTROL in 1 of its 6 cases: green on HEAD 7459bf0c, must stay green after the rule.

    [banned]: decision 76, the banned middle gives no price to its own cell (Son Tra) and still joins a and c."""
    w = world
    bare = INCOMPLETE if how == "incomplete" else {}
    a = w.put(A, 12 * M, ["ab"], district="Hải Châu")
    b = w.put(B, 11 * M, ["ab", "bc"], district="Sơn Trà", **bare)
    c = w.put(C, 11.5 * M, ["bc"], district="Thanh Khê")
    w.label(a, b)
    w.label(b, c)
    out = how not in (None, "incomplete")
    if out:
        w.leave(b, B, how)
    entry = w.one()
    assert (entry["id"], entry["copies"]) == ((c, 2) if out else (b, 3))
    each = [("Hải Châu", 1, 12 * M), ("Thanh Khê", 1, 11.5 * M)]         # 68: each cell the lowest of who writes it
    if not out or how == "hidden":                           # decision 17: hidden still counts
        each.append(("Sơn Trà", 1, 11 * M))
    assert cells(w) == sorted(each)


def test_i_a_deleted_middle_voids_its_labels(world):
    w = world
    a = w.put(A, 12 * M, ["ab"], district="Hải Châu")
    b = w.put(B, 11 * M, ["ab", "bc"], district="Sơn Trà")
    c = w.put(C, 11.5 * M, ["bc"], district="Thanh Khê")
    w.label(a, b)
    w.label(b, c)
    w.set_status(b, "deleted")
    assert w.stock_ids() == sorted([a, c])                   # D11 of KHOREVIEW


@pytest.mark.parametrize("filtered", [False, True])
def test_i_different_label_survives_a_bridge(world, filtered):
    w = world
    a, b, c = w.home(copy(A, 12 * M), copy(B, 11 * M, **(INCOMPLETE if filtered else {})), copy(C, 11.5 * M))
    w.label(a, c, "different")
    cards = w.stock()
    assert cards
    by_copy = {a: None, c: None}
    from db import public_stock
    for lid in by_copy:
        found, _ = public_stock.find_entry(lid, path=w.path)
        assert found, lid
        by_copy[lid] = found["id"]
    assert by_copy[a] != by_copy[c], "two homes the admin called different must not share a card"
    assert len(cards) == 2


def test_i_rule_bridge_through_another_cell_counts_once(world):
    world.home(copy(A, 12 * M), copy(B, 11.5 * M, district="Sơn Trà"), copy(C, 11 * M))
    assert cells(world) == [("Hải Châu", 1, 11 * M), ("Sơn Trà", 1, 11.5 * M)]


def test_i_a_listing_without_a_district_is_in_no_cell(world):
    """CONTROL, green before and after 68: grouping must not move it into a cell."""
    world.home(copy(A, 12 * M), copy(B, 11 * M, district=None))
    assert cells(world) == [("Hải Châu", 1, 12 * M)]         # 68: it writes no cell


BROAD = ["uncertain", "hidden", "four_photos", "incomplete", "low_score", "never_asked"]


def outside_the_kho(w, broker, price, how, names=()):
    over = INCOMPLETE if how == "incomplete" else LOW if how == "low_score" else {}
    lid = w.put(broker, price, names, status="uncertain" if how == "uncertain" else "submitted", **over)
    if how == "hidden":
        w.hide(lid)
    elif how == "never_asked":
        w.age(lid, 25)
    elif how == "four_photos":
        w.pictures(lid, *["mk-%s-%d" % (lid, i) for i in range(4)])
    return lid


@pytest.mark.parametrize("how", BROAD)
def test_i_decision_17_the_market_counts_what_the_kho_does_not_show(world, how):
    outside_the_kho(world, A, 11 * M, how)
    assert world.stock() == [], "fixture: not on the danh mục"
    assert cells(world) == [("Hải Châu", 1, 11 * M)]
    got = insight(world)
    assert (got["count"], got["median"]) == (1, 11 * M)


@pytest.mark.parametrize("how", ["uncertain", "hidden", "never_asked"])
def test_i_decision_17_such_a_twin_counts_once_at_the_lower_price(world, how):
    dear = world.put(A, 12 * M, ["tw-1", "tw-2"])
    low = outside_the_kho(world, B, 11 * M, how, ["tw-1", "tw-2"])
    from db import same_unit
    assert len(same_unit.same_unit_groups([dear, low], world.path)) == 1, "fixture: one home"
    assert world.one()["price_vnd"] == 12 * M, "fixture: the kho does not use it"
    assert cells(world) == [("Hải Châu", 1, 11 * M)]


def test_i_the_subjects_home_is_never_a_comparable_in_another_cell(world):
    a, b = world.maybe(copy(A, 12 * M), copy(B, 11 * M))
    world.label(a, b)
    world.put(C, 9 * M, district="Sơn Trà")
    got = insight(world, "Sơn Trà", exclude=a)
    assert (got["count"], got["median"]) == (1, 9 * M)


def test_i_market_route_agrees_with_the_kho(app):
    w = app.world
    a, b = w.maybe(copy(A, 12 * M), copy(B, 11 * M, district="Hải Châu", area_m2=100))
    w.label(a, b)
    w.put(D, 20 * M, district="Thanh Khê")
    status, stock, _ = app.call("GET", "/api/kho")
    assert status == 200 and stock["items"]
    status, table, _ = app.call("GET", "/api/kho/market")
    assert status == 200 and table["cells"]
    assert sorted((c["district"], c["median"]) for c in table["cells"]) == \
        sorted((i["district"], i["price_vnd"]) for i in stock["items"])
