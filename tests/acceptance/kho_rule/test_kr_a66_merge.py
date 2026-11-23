"""Decisions 63, 66, 67: the kho finds duplicates of one broker by itself. Spec 2.0, 2.A, 2.I.

Same broker, by the same-broker photo rule: two shared photos join, exactly one waits for the admin.
Four or more listings of one home and the direction of the score: test_kr_a73_copies.py (decision 73).
CONTROLS, green before the change: through another broker, label different, zero photos, intake, another broker's rule.
"""
import itertools
import json

import pytest

from khorule_harness import A, ADMIN, B, C, D, INCOMPLETE, LOW, M, app, copy, others, world  # noqa: F401

REVIEW = "/api/admin/khoreview"


def prices_of(entry):
    return sorted([entry["price_vnd"], *others(entry)])


def open_pairs(w):
    w.tick()
    return {(r["a_id"], r["b_id"]) for r in w.rows("SELECT a_id, b_id FROM kho_review_pairs WHERE state='open'")}


def cards(w):
    return sorted((e["price_vnd"], e["copies"]) for e in w.stock())


@pytest.mark.parametrize("prices", [(12, 11), (11, 12), (12, 11, 10), (10, 12, 11), (11, 11)])
def test_a66_one_broker_two_shared_photos_one_card(world, prices):
    ids = [world.put(A, p * M, ["s1", "s2"], complete=True) for p in prices]
    entry = world.one()
    assert (entry["price_vnd"], entry["copies"]) == (min(prices) * M, len(prices))
    assert prices_of(entry) == sorted({p * M for p in prices})
    assert entry["id"] in ids


@pytest.mark.parametrize("order", list(itertools.permutations(range(3))))
def test_a66_a_chain_in_one_broker_in_any_order(world, order):
    homes = [(12, ["c1", "c2"]), (11, ["c1", "c2", "c3", "c4"]), (10, ["c3", "c4"])]
    for i in order:
        world.put(A, homes[i][0] * M, homes[i][1], complete=True)
    entry = world.one()
    assert (entry["copies"], prices_of(entry)) == (3, [10 * M, 11 * M, 12 * M])


def test_a66_photos_one_bit_away_are_the_same_photos(world):
    a = world.put(A, 12 * M, complete=True)
    b = world.put(A, 11 * M, complete=True)
    world.pictures(a, "r1", "r2", "r3", "r4", "r5", "r6")
    world.pictures(b, "r1~1", "r2~1", "q3", "q4", "q5", "q6")
    assert world.one()["copies"] == 2


def test_a67_the_answer_still_create_changes_nothing(world):
    """The broker was asked (the intake rule finds the first) and kept two listings. The kho does not read that."""
    w = world
    a = w.put(A, 12 * M, ["n1", "n2"], complete=True)
    b = w.put(A, 11 * M, ["n1", "n2"], complete=True)
    new = w.listing(b)
    from db import listings
    found = listings.find_duplicate_listing(A, parsed=new["parsed"], photo_hashes=new["photo_hashes"], exclude_id=b,
                                            path=w.path)
    assert found and found["id"] == a, "fixture: he was asked"
    assert w.one()["copies"] == 2


@pytest.mark.parametrize("over", [INCOMPLETE, LOW], ids=["a_field_short", "low_quality"])
def test_a66_the_short_copy_rides_on_his_own_complete_one(world, over):
    world.put(A, 12 * M, ["s1", "s2"], complete=True)
    cheap = world.put(A, 11 * M, ["s1", "s2"], complete=False, **over)
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (cheap, 11 * M, 2)


def test_a66_the_photos_of_his_listings_add_up(world):
    a = world.put(A, 12 * M, complete=True)
    b = world.put(A, 11 * M, complete=True)
    world.pictures(a, "m1", "m2", "m3", "m4")
    world.pictures(b, "m1", "m2", "m5", "m6")
    assert world.one()["copies"] == 2


def test_a67_already_one_card_is_not_sent_to_the_admin(world):
    w = world
    w.put(A, 12 * M, ["two1", "two2"], complete=True)
    w.put(A, 6 * M, ["two1", "two2"], complete=True)
    w.report()
    assert w.one()["copies"] == 2
    assert open_pairs(w) == set() and w.sent == []


# ---- exactly one photo


def test_a67_one_photo_two_cards_waiting_for_the_admin(world):
    a = world.put(A, 12 * M, ["one"], complete=True)
    b = world.put(A, 11 * M, ["one"], complete=True)
    assert cards(world) == [(11 * M, 1), (12 * M, 1)]
    assert open_pairs(world) == {tuple(sorted((a, b)))}


def test_a67_one_photo_already_in_one_card_is_not_asked(world):
    w = world
    a = w.put(A, 12 * M, ["once", "ab1", "ab2"], complete=True)
    b = w.put(A, 11 * M, ["once", "bc1", "bc2"], complete=True)
    w.put(B, 12 * M, ["ab1", "ab2", "bc1", "bc2"], complete=True)
    waiting = (w.put(C, 12 * M, ["alone"], complete=True), w.put(C, 11 * M, ["alone"], complete=True))
    assert open_pairs(w) == {tuple(sorted(waiting))}, (a, b)


@pytest.mark.parametrize("answer,count", [("same", 1), ("different", 2)])
def test_a67_the_admin_can_judge_a_pair_of_one_broker(app, answer, count):
    w = app.world
    a, b = sorted((w.put(A, 12 * M, ["one"], complete=True), w.put(A, 11 * M, ["one"], complete=True)))
    assert open_pairs(w) == {(a, b)}
    status, body, _ = app.call("GET", REVIEW, uid=ADMIN)
    assert status == 200, body
    assert [(p["a"], p["b"]) for g in body["groups"] for p in g["pairs"]] == [(a, b)]
    status, body, _ = app.call("GET", "%s/pair?a=%s&b=%s" % (REVIEW, a, b), uid=ADMIN)
    assert status == 200, body
    # as with two brokers: "same" goes through preview and publish, "different" is the label
    if answer == "same":
        status, body, _ = app.call("POST", REVIEW + "/preview", uid=ADMIN, body={"a": a, "b": b})
        assert status == 200, body
        status, body, _ = app.call("POST", REVIEW + "/publish", uid=ADMIN, body={"a": a, "b": b})
    else:
        status, body, _ = app.call("POST", REVIEW + "/label", uid=ADMIN, body={"a": a, "b": b, "label": answer})
    assert status == 200, body
    assert len(w.stock()) == count
    w.tick()
    status, body, _ = app.call("GET", REVIEW, uid=ADMIN)
    assert (status, body["groups"]) == (200, []), "judged, it left the queue"


# ---- the same-broker rule keeps its guards


def joined(w):
    """Beside every guard: a pair the rule does join, so the guard is not green for want of merging."""
    return w.put(D, 9 * M, ["yes1", "yes2"], complete=True), w.put(D, 8 * M, ["yes1", "yes2"], complete=True)


@pytest.mark.parametrize("guard", ["bedrooms", "building", "unit_code", "one_colour"])
@pytest.mark.parametrize("swapped", [False, True], ids=["a_then_b", "b_then_a"])
def test_a66_a_guard_keeps_two_cards(world, guard, swapped):
    w = world
    joined(w)
    over = {"bedrooms": ({"bedrooms": 2}, {"bedrooms": 3}),
            "building": ({"building_name": "Azura Tower"}, {"building_name": "Monarchy"})}.get(guard, ({}, {}))
    made = {}
    for i in (1, 0) if swapped else (0, 1):
        made[i] = w.put(A, (12 - i) * M, ["g1", "g2"], complete=True, **over[i])
    if guard == "bedrooms":                                  # 72: not a case of the text step
        for i, text in ((0, "Cho thuê căn hộ hướng biển"), (1, "Nhà đẹp gần chợ")):
            w.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", (text, made[i]))
    if guard == "unit_code":
        for i, code in ((0, "A1201"), (1, "B0907")):
            w.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", ("Cho thuê căn hộ. Mã căn: %s." % code, made[i]))
    if guard == "one_colour":
        for lid in made.values():
            hashed = list(w.listing(lid)["photo_hashes"].items())
            flat = ["%016x" % 3, "%016x" % (2 ** 64 - 4)]
            hashed[:2] = [(url, value) for (url, _), value in zip(hashed, flat)]
            w.sql("UPDATE tg_listings SET photo_hashes=? WHERE id=?", (json.dumps(dict(hashed)), lid))
    assert cards(w) == [(8 * M, 2), (11 * M, 1), (12 * M, 1)]
    assert open_pairs(w) == set(), "refused by a guard is not a maybe"


def test_a73_photos_of_quite_other_homes_still_join_the_two_alike(world):
    """73: the count of posts is no guard any more, the rooms and the towers are."""
    w = world
    joined(w)
    names = ["pool", "gym"]
    w.put(A, 12 * M, names, complete=True)
    w.put(A, 11 * M, names, complete=True)
    for i, (price, beds, tower) in enumerate(((13, 1, "Azura Tower"), (14, 3, "Monarchy"), (15, 4, "Hiyori"))):
        lid = w.put(A, price * M, names, complete=True, bedrooms=beds, building_name=tower)
        w.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", ("Bài đăng kiểu %s" % "abc"[i], lid))
    assert cards(w) == [(8 * M, 2), (11 * M, 2), (13 * M, 1), (14 * M, 1), (15 * M, 1)]


@pytest.mark.parametrize("codes", ["different_photos", "no_codes"])
def test_a67_text_or_fields_without_a_photo_neither_join_nor_ask(world, codes):
    """Every fixture post has one text, one set of fields: the text and fields tiers would join these."""
    w = world
    joined(w)
    a = w.put(A, 12 * M, complete=True)
    b = w.put(A, 12 * M, complete=True)
    if codes == "no_codes":
        for lid in (a, b):
            w.sql("UPDATE tg_listings SET photo_hashes='{}' WHERE id=?", (lid,))
    assert cards(w) == [(8 * M, 2), (12 * M, 1), (12 * M, 1)]
    assert open_pairs(w) == set()


# ---- 63: through other brokers, labels


@pytest.mark.parametrize("between", [(B,), (B, C)], ids=["A_B_A", "A_B_C_A"])
@pytest.mark.parametrize("dear_first", [True, False])
def test_a63_through_other_brokers_one_card_with_every_price(world, between, dear_first):
    ends = (12, 5) if dear_first else (5, 12)
    copies = [copy(A, ends[0] * M), *[copy(who, 11 * M) for who in between], copy(A, ends[1] * M)]
    world.home(*copies)
    entry = world.one()
    assert (entry["copies"], prices_of(entry)) == (len(copies), [5 * M, 11 * M, 12 * M])


def test_a63_through_a_label_one_card(world):
    a1 = world.put(A, 12 * M, complete=True)
    b = world.put(B, 11 * M, complete=True)
    a2 = world.put(A, 5 * M, complete=True)
    world.label(a1, b)
    world.label(b, a2)
    assert prices_of(world.one()) == [5 * M, 11 * M, 12 * M]


def test_a67_different_still_separates_his_own_listings(world):
    w = world
    joined(w)
    a = w.put(A, 12 * M, ["d1", "d2"], complete=True)
    b = w.put(A, 11 * M, ["d1", "d2"], complete=True)
    w.label(a, b, "different")
    assert cards(w) == [(8 * M, 2), (11 * M, 1), (12 * M, 1)]


def test_a67_different_beats_a_bridge_of_his_own(world):
    """2.0: the person's labels first, then sure pairs by pair key."""
    w = world
    a = w.put(A, 12 * M, ["k1", "k2"], complete=True)
    b = w.put(A, 11 * M, ["k1", "k2", "k3", "k4"], complete=True)
    c = w.put(A, 10 * M, ["k3", "k4"], complete=True)
    assert a < b < c, "fixture: the pair keys"
    w.label(a, c, "different")
    assert cards(w) == [(10 * M, 1), (11 * M, 2)]


def test_a67_a_same_label_is_joined_before_the_photos(world):
    w = world
    a = w.put(A, 12 * M, ["k1", "k2"], complete=True)
    b = w.put(A, 11 * M, ["k1", "k2", "k3", "k4"], complete=True)
    c = w.put(A, 10 * M, ["k3", "k4"], complete=True)
    w.label(a, c, "different")
    w.label(b, c, "same")
    assert cards(w) == [(10 * M, 2), (12 * M, 1)]


def test_a67_his_own_rented_duplicate_does_not_hide_the_home(world):
    w = world
    joined(w)
    gone = w.put(A, 12 * M, ["h1", "h2"], complete=True)
    w.put(A, 11 * M, ["h1", "h2"], complete=True)
    assert (11 * M, 2) in cards(w), "fixture: one card"
    w.set_status(gone, "rented")
    w.sql("UPDATE tg_listings SET updated_at=?, confirmed_at=? WHERE id=?", (w.now, w.now - 86400, gone))
    w.tick()
    assert cards(w) == [(8 * M, 2), (11 * M, 1)]
    assert w.rows("SELECT listing_ids FROM kho_age_holds WHERE resolved_at IS NULL") == []


@pytest.mark.parametrize("names,count", [(["s1", "s2"], 1), (["s1"], 2)], ids=["two_photos", "one_photo"])
def test_a66_the_area_prices_group_the_same_way(world, monkeypatch, names, count):
    from geo import market
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)
    world.put(A, 12 * M, names, complete=True)
    world.put(A, 11 * M, names, complete=True)
    found = [(c["n"], c["median"]) for c in market.market_table(world.path)["cells"]]
    assert found == [(count, 11 * M if count == 1 else 11.5 * M)]


# ---- what does not change


@pytest.mark.parametrize("names", [["i1", "i2"], ["i1"]], ids=["two_photos", "one_photo"])
def test_a67_control_the_intake_still_asks(world, names):
    """CONTROL."""
    w = world
    a = w.put(A, 12 * M, names, complete=True)
    b = w.put(A, 11 * M, names, complete=True)
    new = w.listing(b)
    from db import listings
    found = listings.find_duplicate_listing(A, parsed=new["parsed"], photo_hashes=new["photo_hashes"], exclude_id=b,
                                            path=w.path)
    assert found and (found["id"], found["match_by"]) == (a, "photo")


@pytest.mark.parametrize("names,count", [(["x1"], 1), ([], 2)], ids=["rule_f_one_photo", "text_only"])
def test_a66_control_two_brokers_keep_their_own_rule(world, names, count):
    """CONTROL: one photo + district, bedrooms, area joins two brokers; text joins nobody."""
    world.put(A, 12 * M, names, complete=True)
    world.put(B, 11 * M, names, complete=True)
    assert len(world.stock()) == count
