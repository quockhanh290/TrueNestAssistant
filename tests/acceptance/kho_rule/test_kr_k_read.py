"""The read side (spec 2.C, 2.H, 2.K, 2.L, 4.4): age, grouping before the filter, the date, the admin numbers.

Cases green before the change are CONTROLS: asked [hidden_by_age] and [four_photos], admin numbers [incomplete] and [low_score].
"""
import json

import pytest

from khorule_harness import (  # noqa: F401
    A, ADMIN, B, C, D, DAY, INCOMPLETE, LOW, M, app, copy, others, world,
)


def open_asks(w):
    return {r["listing_id"] for r in w.rows("SELECT listing_id FROM kho_age_asks WHERE closed_at IS NULL")}


def shown(entry):
    return sorted({entry["price_vnd"], *others(entry)})


@pytest.mark.parametrize("how", ["incomplete", "low_score", "four_photos", "hidden_by_age"])
def test_k_every_live_listing_is_asked(world, how):
    over = INCOMPLETE if how == "incomplete" else LOW if how == "low_score" else {}
    lid = world.put(A, 12 * M, days=25 if how == "hidden_by_age" else 15, **over)
    if how == "four_photos":
        world.pictures(lid, *["e%d" % i for i in range(4)])
    if how not in ("hidden_by_age", "four_photos"):          # the photo bar is itself a change
        assert lid not in world.stock_ids(), "fixture: under the gate"
    world.tick()
    assert lid in open_asks(world)


def test_k_a_banned_broker_is_not_asked(world):
    lid = world.put(A, 12 * M, days=15)
    control = world.put(B, 9 * M, days=15)
    world.ban(A)
    world.tick()
    assert open_asks(world) == {control} and lid not in world.stock_ids()


@pytest.mark.parametrize("breakage", ["dropped", "renamed"])
def test_k_an_unreadable_age_table_shows_no_overdue_listing(world, breakage):
    control = world.put(C, 9 * M)
    old = world.put(A, 12 * M)
    world.hide(old)
    world.age(old, 60)
    world.sql("DROP TABLE kho_age_asks" if breakage == "dropped" else "ALTER TABLE kho_age_asks RENAME TO kho_age_gone")
    assert world.stock_ids() == [control]


def test_k_an_unreadable_age_table_does_not_release_a_held_home(world):
    r, _live = world.home(copy(A, 12 * M), copy(B, 12 * M))
    control = world.put(C, 9 * M)
    world.set_status(r, "rented")
    world.sql("UPDATE tg_listings SET updated_at=? WHERE id=?", (world.now, r))
    world.tick()
    assert world.stock_ids() == [control], "fixture: the home is held"
    world.sql("DROP TABLE kho_age_asks")
    assert world.stock_ids() == [control]


def test_k_an_old_hidden_question_does_not_hide_a_confirmed_listing(world):
    """Confirmed since, 14.01 days ago: it is hidden at 19, not at 14."""
    lid = world.put(A, 12 * M)
    world.hide(lid)
    world.age(lid, 14.01)
    assert world.stock_ids() == [lid]


@pytest.mark.parametrize("bare", [False, True])
def test_k_a_confirmation_closes_the_old_question_at_once(world, bare):
    lid = world.put(A, 12 * M, **(INCOMPLETE if bare else {}))
    world.hide(lid)
    from db import listing_rules
    assert listing_rules.refresh_listing(A, lid, "available", source="bot")["ok"]
    assert lid not in open_asks(world), "no job in between"
    assert world.stock_ids() == ([] if bare else [lid])


@pytest.mark.parametrize("middle", ["hidden", "never_asked", "incomplete_and_old"])
def test_k_the_grouping_comes_before_the_filter(world, middle):
    first, mid, last = world.home(copy(A, 12 * M), copy(B, 12 * M, **(INCOMPLETE if middle.startswith("inc") else {})),
                                  copy(C, 12 * M))
    if middle == "hidden":
        world.hide(mid)
    else:
        world.age(mid, 25)
    entry = world.one()
    assert entry["id"] in (first, last) and entry["copies"] == 2 and shown(entry) == [12 * M]


def test_k_a_label_bridges_through_a_rented_middle(world):
    first = world.put(A, 12 * M)
    mid = world.put(B, 12 * M)
    last = world.put(C, 12 * M)
    world.label(first, mid)
    world.label(mid, last)
    world.set_status(mid, "rented")
    world.age(mid, 30)                                       # an old report: no conflict
    entry = world.one()
    assert entry["id"] in (first, last) and entry["copies"] == 2


@pytest.mark.parametrize("bare", [False, True])
def test_h_the_confirmation_of_any_copy_dates_the_card(world, bare):
    ids = world.home(copy(A, 12 * M, days=10), copy(B, 12 * M, days=10, **(INCOMPLETE if bare else {})))
    other = next(i for i in ids if i != world.one()["id"])
    world.sql("UPDATE tg_listings SET confirmed_at=? WHERE id=?", (world.now, other))
    entry = world.one()
    assert entry["updated_at"] == pytest.approx(world.now, abs=2)


def _first_photo_without_url(w, lid):
    photos = w.listing(lid)["photos"]
    photos[0] = {"id": photos[0]["id"], "telegram_file_id": "file-%s" % lid}
    w.sql("UPDATE tg_listings SET photos=? WHERE id=?", (json.dumps(photos), lid))
    return photos[0]["id"]


def _fill(w, lid, entry_id, writer):
    from db import listings
    url = "https://cdn.truenest.test/filled/%s.jpg" % entry_id
    if writer == "web":
        assert listings.add_photo_url(lid, url, path=w.path)
    else:
        from media import listing_photos
        photos = listing_photos.set_web_url(w.listing(lid)["photos"], entry_id, url)
        listings.update_listing(lid, path=w.path, photos=photos)
    assert [p for p in w.listing(lid)["photos"] if p.get("web_url") == url], "fixture: the url was written"


@pytest.mark.parametrize("writer", ["bot", "web"])
def test_h_control_the_machine_filling_web_url_does_not_date_the_card(world, writer):
    """CONTROL (green before the change): the Codex draft of 22/11 fails it."""
    lid = world.put(A, 12 * M, days=8)
    entry_id = _first_photo_without_url(world, lid)
    before = world.one()["updated_at"]
    assert before == pytest.approx(world.now - 8 * DAY, abs=2)
    _fill(world, lid, entry_id, writer)
    assert world.one()["updated_at"] == pytest.approx(before, abs=2)


@pytest.mark.parametrize("writer", ["bot", "web"])
def test_h_web_url_does_not_move_the_date_of_a_row_without_a_confirmation(world, writer):
    """The date falls back to created_at, never to the moment the machine wrote the row."""
    lid = world.put(A, 12 * M, days=8)
    world.sql("UPDATE tg_listings SET confirmed_at=NULL WHERE id=?", (lid,))
    entry_id = _first_photo_without_url(world, lid)
    _fill(world, lid, entry_id, writer)
    assert world.one()["updated_at"] == pytest.approx(world.now - 8 * DAY, abs=2)


@pytest.mark.parametrize("how", ["banned", "incomplete", "low_score", "four_photos", "old"])
def test_admin_counts_the_real_cards(app, how):
    w = app.world
    w.put(C, 9 * M)
    over = INCOMPLETE if how == "incomplete" else LOW if how == "low_score" else {}
    lid = w.put(A, 12 * M, days=25 if how == "old" else 1, **over)
    if how == "banned":
        w.ban(A)
    elif how == "four_photos":
        w.pictures(lid, *["a%d" % i for i in range(4)])
    cards = w.stock()
    assert len(cards) == 1, "one real card"
    status, body, _ = app.call("GET", "/api/admin/khostock", uid=ADMIN)
    assert status == 200 and body["homes"] == 1, body


@pytest.mark.parametrize("route", ["/api/admin/khoreview/preview", "/api/admin/khoreview/publish"])
def test_b_the_copy_on_the_card_cannot_be_picked_by_hand(app, route):
    """Price-neutral: whatever copy the pair screen shows, the other one cannot be forced."""
    w = app.world
    a, b = w.maybe(copy(A, 12 * M), copy(B, 11 * M))
    from db import kho_review
    kho_review.scan(path=w.path, now=w.now)
    status, pair, _ = app.call("GET", "/api/admin/khoreview/pair?a=%s&b=%s" % (a, b), uid=ADMIN)
    assert status == 200 and pair["shown"] in (a, b), pair
    forced = b if pair["shown"] == a else a
    status, body, _ = app.call("POST", route, uid=ADMIN, body={"a": a, "b": b, "shown": forced})
    assert status == 400 and body.get("error") == "bad_request", (status, body)
