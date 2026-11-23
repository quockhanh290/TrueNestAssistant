"""Rules A (same broker) and B (one card; with under five homes to compare the main price is the lowest, decision 54). Spec 2.A, 2.B."""
import pytest

from khorule_harness import A, ADMIN, B, C, D, INCOMPLETE, LOW, M, app, copy, others, world  # noqa: F401

PAIR = "/api/admin/khoreview/pair"
PREVIEW = "/api/admin/khoreview/preview"
PUBLISH = "/api/admin/khoreview/publish"


def test_a_same_broker_new_listing_joins_its_card(world):
    """Decisions 66, 67."""
    w = world
    w.put(A, 12 * M, ["s1", "s2"], complete=True)
    b = w.put(A, 11 * M, ["s1", "s2"], complete=True)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"], others(entry)) == (b, 11 * M, 2, [12 * M])


def test_a_same_broker_incomplete_copy_rides_on_the_complete_one(world):
    """SUY RA từ 2 + 66."""
    w = world
    w.put(A, 12 * M, ["s1", "s2"], complete=True)
    short = w.put(A, 10 * M, ["s1", "s2"], complete=False, **INCOMPLETE)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (short, 10 * M, 2)


def test_a_same_broker_price_gap_is_not_reported(world):
    w = world
    w.put(A, 12 * M, ["s1", "s2"], complete=True)
    w.put(A, 6 * M, ["s1", "s2"], complete=True)
    w.report()
    entry = w.one()
    assert (entry["price_vnd"], others(entry)) == (6 * M, [12 * M]) and w.sent == []


@pytest.mark.parametrize("prices", [(12, 11.5, 11), (11, 12, 11.5), (12, 11, 11.5, 10.5)])
def test_b_one_card_at_the_lowest_price(world, prices):
    ids = world.home(*[copy(broker, price * M) for broker, price in zip((A, B, C, D), prices)])
    entry = world.one()
    low = min(range(len(prices)), key=lambda i: prices[i])
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (ids[low], prices[low] * M, len(prices))


def test_b_a_lower_price_takes_the_card_at_once(world):
    a, b = world.home(copy(A, 11 * M), copy(B, 11.5 * M))
    assert world.one()["id"] == a
    world.set_parsed(b, price_vnd=10 * M)
    entry = world.one()
    assert (entry["id"], entry["price_vnd"]) == (b, 10 * M)


def test_b_tie_the_fuller_copy_wins_over_newer_and_over_id(world):
    from db import listing_rules
    w = world
    worse, better = w.home(copy(A, 12 * M, days=1, complete=True, balcony_direction=None, ward=None),
                           copy(B, 12 * M, days=5, complete=True))
    score = listing_rules.listing_quality
    assert score(w.listing(better)) > score(w.listing(worse)) and worse < better, "fixture"
    assert w.one()["id"] == better


def test_b_tie_the_newer_copy_wins_over_id(world):
    older, newer = world.home(copy(A, 12 * M, days=5), copy(B, 12 * M, days=1))
    assert older < newer
    assert world.one()["id"] == newer


def test_b_tie_the_smaller_id_is_last_and_does_not_depend_on_the_order_of_writing(world):
    w = world
    first, second = "tg:00000000000f", "tg:00000000000a"
    w.home(copy(A, 12 * M, lid=first), copy(B, 12 * M, lid=second))
    assert w.one()["id"] == second


def test_b_tie_a_complete_copy_wins_over_a_poor_newer_one(world):
    poor, full = world.home(copy(A, 12 * M, days=1, complete=False, **LOW), copy(B, 12 * M, days=5, complete=True))
    entry = world.one()
    assert (entry["id"], entry["copies"]) == (full, 2) and poor < full


def _queued(app, price_a=12 * M, price_b=11 * M):
    from db import kho_review
    a, b = app.world.maybe(copy(A, price_a), copy(B, price_b))
    kho_review.scan(path=app.world.path, now=app.world.now)
    return a, b


def test_b_pair_screen_refuses_a_hand_picked_copy(app):
    a, b = _queued(app)
    status, data, _ = app.call("GET", f"{PAIR}?a={a}&b={b}&shown={a}", uid=ADMIN)
    assert status == 400 and data.get("error") == "bad_request" and data.get("error_vi"), (status, data)
    status, data, _ = app.call("GET", f"{PAIR}?a={a}&b={b}", uid=ADMIN)
    assert status == 200 and data["shown"] == b, (status, data)


@pytest.mark.parametrize("route", [PREVIEW, PUBLISH])
def test_b_preview_and_publish_refuse_a_hand_picked_copy(app, route):
    a, b = _queued(app)
    status, data, _ = app.call("POST", route, uid=ADMIN, body={"a": a, "b": b, "shown": a})
    assert status == 400 and data.get("error") == "bad_request" and data.get("error_vi"), (status, data)
    assert app.world.rows("SELECT COUNT(*) AS n FROM kho_review_merges") == [{"n": 0}]


def test_b_publish_without_a_pick_shows_the_lowest_price(app):
    a, b = _queued(app)
    status, data, _ = app.call("POST", PUBLISH, uid=ADMIN, body={"a": a, "b": b})
    assert status == 200 and data["entry_id"] == b, (status, data)
    assert app.world.one()["price_vnd"] == 11 * M


def test_b_an_old_shown_flag_in_the_database_is_ignored(app):
    a, b = _queued(app)
    assert app.call("POST", PUBLISH, uid=ADMIN, body={"a": a, "b": b})[0] == 200
    app.world.sql("UPDATE kho_review_merges SET shown_set=1, shown_id=?", (a,))
    entry = app.world.one()
    assert (entry["id"], entry["price_vnd"]) == (b, 11 * M)
    status, data, _ = app.call("GET", f"{PAIR}?a={a}&b={b}", uid=ADMIN)
    assert status == 200 and data["shown"] == b, data


def test_b_publishing_a_dearer_pair_never_hides_a_cheaper_third_copy(app):
    w = app.world
    a, b = _queued(app, 12 * M, 11.5 * M)
    c = w.put(C, 11 * M, ["third-1", "third-2"])
    w.label(b, c)
    status, data, _ = app.call("POST", PUBLISH, uid=ADMIN, body={"a": a, "b": b})
    assert status == 200 and data["entry_id"] == c, (status, data)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (c, 11 * M, 3)


@pytest.mark.parametrize("recognised_by", ["rule", "admin_label"])
def test_b_the_rules_do_not_depend_on_who_recognised_the_home(world, recognised_by):
    """Same home is an input (spec 2.0): price, other prices, merged fields and date read the same for every source."""
    w = world
    dear, cheap = copy(A, 12 * M, days=1, highlights=["quiet"]), copy(B, 11 * M, days=8, highlights=["river view"])
    if recognised_by == "rule":
        _, low = w.home(dear, cheap)
    else:
        high, low = w.maybe(dear, cheap)
        w.label(high, low)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"], others(entry)) == (low, 11 * M, [12 * M])
    assert entry["highlights"] == ["river view", "quiet"]
    assert entry["updated_at"] == pytest.approx(w.now - 86400)
