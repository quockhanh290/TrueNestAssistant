"""Rule J on /kho: an old link or k_ code reaches the card of the same home. Spec 2.J."""
import pytest

from khorule_harness import A, B, C, INCOMPLETE, M, NAMES, app, copy, world  # noqa: F401

from db import public_stock


def follows(app, old, new):
    app.world.fresh_cache()
    status, body, _ = app.call("GET", f"/api/kho/{old}")
    assert status == 200, (status, body)
    assert (body["id"], body.get("moved_from")) == (new, old)
    assert body["start_code"] == public_stock.start_code(new), "Xin xem leads to the copy whose price shows"
    found = public_stock.entry_from_start_code(public_stock.start_code(old), path=app.world.path)
    assert found and found["id"] == new
    return body


def test_j_cheaper_copy_takes_over_an_auto_merged_home(app):
    w = app.world
    old = w.put(A, 12 * M, ["link-1", "link-2"])
    assert w.one()["id"] == old
    new = w.put(B, 11 * M, ["link-1", "link-2"])
    body = follows(app, old, new)
    assert NAMES[A] not in body["broker"]["name"]


def test_j_an_incomplete_copy_takes_over(app):
    w = app.world
    old = w.put(A, 12 * M, ["link-1", "link-2"])
    new = w.put(B, 11 * M, ["link-1", "link-2"], **INCOMPLETE)
    follows(app, old, new)


def test_j_a_price_change_moves_the_representative(app):
    a, b = app.world.home(copy(A, 11 * M), copy(B, 11.5 * M))
    app.world.set_parsed(b, price_vnd=10 * M)
    follows(app, a, b)


@pytest.mark.parametrize("how", ["rented", "banned", "hidden"])
def test_j_the_old_representative_left_before_any_tick(app, how):
    stays, old = app.world.home(copy(A, 12 * M), copy(B, 11 * M))
    assert app.world.one()["id"] == old
    app.world.leave(old, B, how)
    follows(app, old, stays)


def test_j_a_deleted_representative_is_remembered_after_a_tick(app):
    stays, old = app.world.home(copy(A, 12 * M), copy(B, 11 * M))
    app.world.tick()
    app.world.set_status(old, "deleted")
    follows(app, old, stays)


def test_j_links_follow_a_label_only_home(app):
    a, b = app.world.maybe(copy(A, 12 * M), copy(B, 11 * M))
    app.world.label(a, b)
    follows(app, a, b)


def test_j_the_exact_id_is_not_a_move(app):
    _, low = app.world.home(copy(A, 12 * M), copy(B, 11 * M))
    status, body, _ = app.call("GET", f"/api/kho/{low}")
    assert status == 200 and body["id"] == low and body.get("moved_from") is None


def test_j_an_alias_never_leads_to_a_home_labelled_different(app):
    w = app.world
    old, other = w.home(copy(A, 12 * M), copy(B, 11 * M))
    w.tick()
    w.label(old, other, "different")
    w.set_status(old, "rented")
    w.fresh_cache()
    assert w.stock_ids() == [other]
    assert app.call("GET", f"/api/kho/{old}")[0] == 404
    assert public_stock.entry_from_start_code(public_stock.start_code(old), path=w.path) is None


def test_j_unknown_ids_still_404(app):
    app.world.home(copy(A, 12 * M), copy(B, 11 * M))
    assert app.call("GET", "/api/kho/tg:ffffffffffff")[0] == 404
