"""Decisions 63, 66, 67: the kho finds duplicates of one broker by itself. Spec 2.0, 2.A, 2.I.

Same broker, by the same-broker photo rule: two shared photos join; exactly one photo = two cards, not queued (Khanh 29/11).
The broker answered "post as new" = two cards, also for two shared photos (Khanh 29/11, SAMEMG2).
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


def test_a67_the_question_alone_changes_nothing(world):
    """The intake rule would ask him (it finds the first); until he answers "post as new" the kho joins the SURE pair.
    His answer: test_a67_the_broker_said_post_as_new_two_sure_listings_two_cards (Khanh 29/11)."""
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
# SAMEMG2, Khanh 29/11 (popup, replaces decision 67 for one broker): a same-broker pair the rule calls MAYBE (e.g. exactly
# one shared photo) is NOT queued for the admin; the kho keeps two cards and the broker decides through "Cap nhat can cu".
# Khanh: the broker knows the home better, so when he answered "post as new" the kho keeps two cards even for a SURE
# pair. Pairs of two brokers keep the old rule (test_a66_control_two_brokers_keep_their_own_rule).


def test_a67_one_photo_two_cards_not_sent_to_the_admin(world):
    world.put(A, 12 * M, ["one"], complete=True)
    world.put(A, 11 * M, ["one"], complete=True)
    assert cards(world) == [(11 * M, 1), (12 * M, 1)]
    assert open_pairs(world) == set()
    assert world.report() == []


def test_a67_one_photo_of_one_broker_is_not_asked_beside_a_pair_of_two(world):
    w = world
    a = w.put(A, 12 * M, ["once", "ab1", "ab2"], complete=True)
    b = w.put(A, 11 * M, ["once", "bc1", "bc2"], complete=True)
    w.put(B, 12 * M, ["ab1", "ab2", "bc1", "bc2"], complete=True)
    w.put(A, 9 * M, ["solo"], complete=True)
    w.put(A, 8 * M, ["solo"], complete=True)
    waiting = tuple(w.maybe(copy(C, 12 * M), copy(D, 11 * M)))           # control: two brokers still wait
    assert open_pairs(w) == {tuple(sorted(waiting))}, (a, b)


def test_a67_a_one_broker_pair_queued_before_29_11_leaves_the_queue(app):
    """A pair the old scan queued (decision 67) is closed by the next hourly job; the admin page no longer shows it."""
    w = app.world
    a, b = sorted((w.put(A, 12 * M, ["one"], complete=True), w.put(A, 11 * M, ["one"], complete=True)))
    w.sql("INSERT INTO kho_review_pairs(a_id, b_id, source, diff, score, state, first_seen, last_seen)"
          " VALUES (?,?,'rule','[]',NULL,'open',?,?)", (a, b, w.now, w.now))
    assert open_pairs(w) == set()
    status, body, _ = app.call("GET", REVIEW, uid=ADMIN)
    assert (status, body["groups"]) == (200, [])
    assert len(w.stock()) == 2


def answer_post_as_new(broker, new_id, old_ids, status="answered"):
    """He tapped "Van tao tin moi" (review_queue.dup_new -> 'answered') or "Giu lam can moi" (keep_draft_hold -> 'kept')."""
    from db import listing_dupupdate
    hold = listing_dupupdate.create_duplicate_hold(broker, new_id, "listing", list(old_ids))
    listing_dupupdate.mark_duplicate_hold(broker, hold["token"], status=status)


@pytest.mark.parametrize("status", ["answered", "kept"])
def test_a67_the_broker_said_post_as_new_two_sure_listings_two_cards(world, status):
    w = world
    a = w.put(A, 12 * M, ["new1", "new2"], complete=True)
    b = w.put(A, 11 * M, ["new1", "new2"], complete=True)
    assert w.one()["copies"] == 2, "fixture: SURE, one card before the answer"
    answer_post_as_new(A, b, [a], status)
    assert cards(w) == [(11 * M, 1), (12 * M, 1)]
    assert open_pairs(w) == set() and w.report() == []


def test_a67_an_unanswered_question_still_joins(world):
    from db import listing_dupupdate
    a = world.put(A, 12 * M, ["wait1", "wait2"], complete=True)
    b = world.put(A, 11 * M, ["wait1", "wait2"], complete=True)
    listing_dupupdate.create_duplicate_hold(A, b, "listing", [a])
    assert world.one()["copies"] == 2


@pytest.mark.parametrize("bridge", [B, A], ids=["other_broker", "his_own"])
def test_a67_post_as_new_is_not_undone_by_a_third_listing(world, bridge):
    """Both of his listings share two photos with a third one: the kho must still not put his two in one card."""
    w = world
    a = w.put(A, 12 * M, ["t1", "t2", "t3", "t4"], complete=True)
    b = w.put(A, 11 * M, ["t1", "t2", "t3", "t4"], complete=True)
    c = w.put(bridge, 10 * M, ["t1", "t2", "t3", "t4"], complete=True)
    answer_post_as_new(A, b, [a])
    from db import same_unit
    groups = same_unit.analyse([a, b, c], w.path)["groups"]
    assert not any({a, b} <= set(g) for g in groups), groups
    assert len(w.stock()) >= 2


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
