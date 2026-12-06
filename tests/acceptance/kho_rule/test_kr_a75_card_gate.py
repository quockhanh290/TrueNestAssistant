"""Decision 75 (Khanh 23/11): the 12 required fields and "above 65 points" are checked on the MERGED card, not per copy.

Spec 2.0 ("DA QUYET 75", "Bon lop"), 2.C, table 5. Only the bedrooms field stays a per-copy bar (74). The card is one
listing built from the candidates of the home: parsed = the union of fields (decision 2), photos = the distinct photos of
the card (technical default of the spec, Khanh has not decided). A card whose copies each lack a different field is on
the kho; a card still lacking a field, or at 65 points or less, is not. kho_age reads the candidates before the card gate.
Cases called CONTROL are green on HEAD on purpose: the old per-copy gate gives the same answer there.
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import pytest

from khorule_harness import A, B, C, D, DAY, INCOMPLETE, LOW, M, PHOTOS_EACH, copy, others, world  # noqa: F401
from khorule_renter_harness import L, T, app, put, responses, rw, sql, stock_ok, STOCK, RENTER_TG  # noqa: F401
from khorule_ask_harness import named, no_ops_send  # noqa: F401

NO_DEPOSIT = {"deposit_months": None}
# two required fields, each copy lacks one of them (never district or type: they decide the cell and the match)
SPLITS = [("deposit_months", "furnishing"), ("available_from", "pet_policy"), ("bathrooms", "min_lease_months")]
SPLIT_IDS = ["deposit+furnishing", "date+pets", "bathrooms+lease"]


def prices(entry):
    return sorted({entry["price_vnd"], *others(entry)})


def card(w, ids):
    found = [e for e in w.stock() if e["id"] in ids]
    assert len(found) == 1, [(e["id"], e["price_vnd"]) for e in found]
    return found[0]


def area(w, million, n=5):
    """Five comparable homes of D, one listing each, so every copy of the home has an m (68)."""
    return [w.put(D, million * M) for _ in range(n)]


# ---- Khanh's example: A 7M complete, B 5M of the same home has bedrooms but no deposit

@pytest.mark.parametrize("median,main", [(None, 5), (6, 7)], ids=["no_area_lowest", "area_at_6_rule_54"])
def test_a75_khanh_example_one_card_with_both_prices(world, median, main):
    if median:
        area(world, median)
    full, short = world.home(copy(A, 7 * M, complete=True), copy(B, 5 * M, complete=False, **NO_DEPOSIT))
    entry = card(world, [full, short])
    assert entry["copies"] == 2, "the copy without a deposit is in the home"
    assert prices(entry) == [5 * M, 7 * M]
    assert (entry["id"], entry["price_vnd"]) == ({5: short, 7: full}[main], main * M), "the main price follows 54"
    from db import public_stock
    for lid in (full, short):
        found = public_stock.entry_from_start_code(public_stock.start_code(lid), path=world.path) or {}
        assert found.get("id") == entry["id"], lid


@pytest.mark.parametrize("first,second", SPLITS, ids=SPLIT_IDS)
def test_a75_two_copies_each_missing_another_field_are_on_the_kho(world, first, second):
    a, b = world.home(copy(A, 12 * M, complete=False, **{first: None}),
                      copy(B, 11 * M, complete=False, **{second: None}))
    entry = card(world, [a, b])
    assert (entry["id"], entry["price_vnd"], entry["copies"], others(entry)) == (b, 11 * M, 2, [12 * M])
    assert entry.get(first) is not None and entry.get(second) is not None, "each field comes from the other copy"


def test_a75_three_copies_none_complete_fill_one_card(world):
    ids = world.home(copy(A, 12 * M, complete=False, **NO_DEPOSIT), copy(B, 11.5 * M, complete=False, **LOW),
                     copy(C, 11 * M, complete=False, **INCOMPLETE))
    entry = card(world, ids)
    assert (entry["id"], entry["copies"], prices(entry)) == (ids[2], 3, [11 * M, 11.5 * M, 12 * M])


@pytest.mark.parametrize("missing", ["deposit_months", "furnishing", "available_from"])
def test_a75_control_a_card_still_missing_a_field_is_not_on_the_kho(world, missing):
    """CONTROL: no copy is complete, so HEAD shows nothing either."""
    control = world.put(C, 9 * M, complete=True)
    world.home(copy(A, 12 * M, complete=False, **{missing: None}),
               copy(B, 11 * M, complete=False, **{missing: None}, **LOW))
    assert world.stock_ids() == [control]


# ---- the score of the card. A copy has PHOTOS_EACH photos, the card of two copies more (distinct photos of the card)

def _score(monkeypatch, copy_score, card_score):
    from db import listing_rules
    monkeypatch.setattr(listing_rules, "listing_quality",
                        lambda listing: card_score if len(listing.get("photos") or []) > PHOTOS_EACH else copy_score)


@pytest.mark.parametrize("card_score", [65, 40])
def test_a75_a_card_at_65_points_or_less_is_not_on_the_kho(world, monkeypatch, card_score):
    a, b = world.home(copy(A, 12 * M), copy(B, 11 * M))
    control = world.put(C, 9 * M)
    _score(monkeypatch, 90, card_score)
    assert world.stock_ids() == [control], "each copy is at 90, the card is not"


def test_a75_a_card_above_65_points_is_on_the_kho_though_each_copy_is_under(world, monkeypatch):
    a, b = world.home(copy(A, 12 * M), copy(B, 11 * M))
    _score(monkeypatch, 60, 66)
    from db import listing_rules
    assert listing_rules.listing_quality(world.listing(a)) == 60, "fixture: the copy alone is under the bar"
    assert world.stock_ids() == [b]


# ---- a copy leaves and the card lacks a field again

@pytest.mark.parametrize("how", ["rented", "deleted", "draft", "banned", "hidden"])
def test_a75_a_copy_that_leaves_takes_the_whole_home_when_the_card_misses_a_field(world, how):
    a, b = world.home(copy(A, 12 * M, complete=False, **INCOMPLETE), copy(B, 11 * M, complete=False, **NO_DEPOSIT))
    control = world.put(C, 9 * M, complete=True)
    assert world.stock_ids() == sorted([b, control]), "the merged card is complete (the control is there too)"
    world.leave(b, B, how)
    assert world.stock_ids() == [control], "without the deposit of B the card lacks a field"


@pytest.mark.parametrize("how", ["banned", "hidden"])          # still live: the bridge holds (2.0, 1-3)
def test_a75_a_copy_that_leaves_a_complete_card_keeps_the_home(world, how):
    a, b, c = world.home(copy(A, 12 * M, complete=False, **INCOMPLETE), copy(B, 11 * M, complete=False, **NO_DEPOSIT),
                         copy(C, 11.5 * M, complete=True))
    world.leave(b, B, how)
    entry = world.one()
    assert (entry["id"], entry["copies"], prices(entry)) == (c, 2, [11.5 * M, 12 * M])


# ---- 74 stays: an empty bedrooms field gives nothing and bridges nothing

def test_a75_control_a_copy_without_bedrooms_still_gives_nothing(world):
    """CONTROL (74): green on HEAD, must stay green."""
    full, bare = world.home(copy(A, 12 * M, complete=True), copy(B, 9 * M, complete=False, bedrooms=None))
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"], others(entry)) == (full, 12 * M, 1, [])


def test_a75_control_a_middle_without_bedrooms_does_not_fill_the_card(world):
    """CONTROL (74): A lacks a deposit, C lacks the furnishing; only the middle without bedrooms joins them."""
    control = world.put(D, 9 * M, complete=True)
    world.home(copy(A, 12 * M, complete=False, **NO_DEPOSIT), copy(B, 11 * M, complete=False, bedrooms=None),
               copy(C, 11.5 * M, complete=False, **INCOMPLETE))
    assert world.stock_ids() == [control]


def test_a75_a_middle_with_bedrooms_but_no_deposit_is_a_bridge(world):
    a, b, c = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **NO_DEPOSIT),
                         copy(C, 11.5 * M, complete=True))
    entry = world.one()
    assert (entry["id"], entry["copies"], prices(entry)) == (b, 3, [11 * M, 11.5 * M, 12 * M])


# ---- kho_age reads the candidates before the card gate

def _asks(w):
    return {r["listing_id"] for r in w.rows("SELECT listing_id FROM kho_age_asks WHERE closed_at IS NULL")}


@pytest.mark.parametrize("card_passes", [True, False], ids=["card_on_the_kho", "card_not_on_the_kho"])
def test_a75_the_age_job_asks_a_copy_missing_another_field(world, card_passes):
    w = world
    second = INCOMPLETE if card_passes else dict(NO_DEPOSIT, **LOW)
    a, b = w.home(copy(A, 12 * M, days=15, complete=False, **NO_DEPOSIT),
                  copy(B, 11 * M, days=15, complete=False, **second))
    control = w.put(C, 9 * M, days=15, complete=True)
    assert (a in w.stock_ids() or b in w.stock_ids()) is card_passes, "the card is (not) through the gate (75)"
    from db import kho_age
    kho_age.tick(w.path, w.now)
    assert _asks(w) == {a, b, control}


def test_a75_the_age_job_asks_a_lone_copy_missing_a_deposit(world):
    w = world
    lid = w.put(A, 12 * M, days=15, complete=False, **NO_DEPOSIT)
    control = w.put(C, 9 * M, days=15, complete=True)
    assert w.stock_ids() == [control], "fixture: alone it is not on the danh mục"
    from db import kho_age
    kho_age.tick(w.path, w.now)
    assert _asks(w) == {lid, control}


# ---- the two doors: /kho and the client bot stock, and "Xin xem" at the main price

def _drop(rw, lid, field):
    sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.%s', NULL) WHERE id=?" % field, (lid,))


DOOR_CASES = {"khanh_example": (None, "deposit_months"), "each_misses_another": ("furnishing", "deposit_months"),
              "both_miss_the_deposit": ("deposit_months", "deposit_months")}


def _door_home(rw, case):
    named(rw)
    dear_miss, cheap_miss = DOOR_CASES[case]
    dear = put(rw, L, 7 * M, ["a75-1", "a75-2"])
    cheap = put(rw, T, 5 * M, ["a75-1", "a75-2"])
    for lid, field in ((dear, dear_miss), (cheap, cheap_miss)):
        if field:
            _drop(rw, lid, field)
    from db import public_stock
    assert not public_stock.eligible(rw.db.get_listing(cheap)), "fixture: the cheap copy alone is under the bar"
    rid = rw.request()
    rw.bind()
    import kho_public
    kho_public.reset()
    return dear, cheap, rid


@pytest.mark.parametrize("case", list(DOOR_CASES))
def test_a75_both_doors_show_the_same_card(app, rw, case):
    dear, cheap, rid = _door_home(rw, case)
    status, body = app.call("GET", "/api/kho")
    assert status == 200, status
    bot = stock_ok(app, rid)["items"]
    if case == "both_miss_the_deposit":                      # the card still lacks the deposit: in neither (red on HEAD: rule K)
        assert (body["items"], bot) == ([], [])
        return
    [item] = body["items"]
    assert (item["id"], item["price_vnd"], item.get("other_prices", [])) == (cheap, 5 * M, [7 * M])
    assert [(i["price_vnd"], i.get("other_prices", [])) for i in bot] == [(5 * M, [7 * M])]


@pytest.mark.parametrize("case", ["khanh_example", "each_misses_another"])
def test_a75_the_renter_asks_at_the_main_price(app, rw, case):
    dear, cheap, rid = _door_home(rw, case)
    [item] = stock_ok(app, rid)["items"]
    assert item["price_vnd"] == 5 * M, "the stock the renter presses in"
    status, _ = app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG,
                         body={"keys": [item["key"]], "seen_prices": {item["key"]: 5 * M}})
    assert status == 200, status
    rw.table("renter_ask_prices")
    written = rw.q("SELECT listing_id, quoted_price_vnd FROM renter_ask_prices WHERE request_id=?", rid)
    assert sorted((r["listing_id"], r["quoted_price_vnd"]) for r in written) == sorted([(dear, 5 * M), (cheap, 5 * M)])
    assert responses(rw, rw.mr_of(rid)) == {L: [dear], T: [cheap]}
