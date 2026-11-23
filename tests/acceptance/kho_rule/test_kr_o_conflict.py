"""Rule O (21/11 + owner 45, 46): one broker says rented, another says available. Spec 2.O.

R is the rented copy, L the available one. The window is |R.updated_at - L.confirmed_at| <= 7 days.
Not pinned: the moment the Rented button is pressed (decision 45 stands as written).
Cases green before the change are CONTROLS: window (2, 10, 1), five minutes [reporter],
survives [four_photos] and [old].
"""
import json

import pytest

from khorule_harness import (  # noqa: F401
    A, ADMIN, B, C, D, DAY, INCOMPLETE, LOW, M, app, copy, world,
)

FIVE_MINUTES = 5 / 1440


def stamp(w, lid, confirmed, updated, created=None):
    w.sql("UPDATE tg_listings SET created_at=?, confirmed_at=?, updated_at=? WHERE id=?",
          (w.now - (confirmed if created is None else created) * DAY, w.now - confirmed * DAY, w.now - updated * DAY, lid))


def rented(w, lid, confirmed=40, updated=0, created=None):
    w.set_status(lid, "rented")
    stamp(w, lid, confirmed, updated, created)


def pair(w, **over):
    r, live = w.home(copy(A, 12 * M), copy(B, 12 * M, **over))
    control = w.put(C, 9 * M)
    return r, live, control


def open_holds(w):
    return [set(json.loads(row["listing_ids"])) for row in
            w.rows("SELECT listing_ids FROM kho_age_holds WHERE resolved_at IS NULL")]


def show(app):
    found = app.world.rows("SELECT id FROM kho_age_holds WHERE resolved_at IS NULL")
    assert len(found) == 1, found
    status, body, _ = app.call("POST", "/api/admin/khoage/hold", uid=ADMIN,
                               body={"id": found[0]["id"], "action": "show"})
    assert status == 200, body


@pytest.mark.parametrize("r_confirmed,r_updated,l_confirmed,held", [
    (40, 0, 1, True),                                        # confirmed long ago, reported now
    (40, 10, 4, True),                                       # both moments older than today, six days apart
    (40, 8, 1, True),                                        # exactly seven days
    (40, 0, 7, True),                                        # exactly seven days the other way
    (3, 0, 7.01, False),                                     # 7.01 days; R's confirmation is nearer and does not count
    (3, 0, 9, False),
    (2, 10, 1, False),                                       # confirmed lately, but the report is old
])
def test_o_decision_45_the_window_is_report_against_confirmation(world, r_confirmed, r_updated, l_confirmed, held):
    r, live, control = pair(world)
    rented(world, r, r_confirmed, r_updated)
    stamp(world, live, l_confirmed, l_confirmed)
    world.tick()
    if held:
        assert len(open_holds(world)) == 1 and {r, live} <= open_holds(world)[0]
        assert world.stock_ids() == [control]
    else:
        assert open_holds(world) == []
        assert sorted(world.stock_ids()) == sorted([control, live])


@pytest.mark.parametrize("new_side", ["available", "reporter"])
def test_o_decision_46_a_copy_five_minutes_old_counts(world, new_side):
    r, live, control = pair(world)
    if new_side == "available":
        rented(world, r, 40, 0)
        stamp(world, live, FIVE_MINUTES, FIVE_MINUTES)
    else:
        rented(world, r, FIVE_MINUTES, 0, created=FIVE_MINUTES)
    world.tick()
    assert len(open_holds(world)) == 1
    assert world.stock_ids() == [control]
    assert [text for text, _b, _u in world.sent if "trái nhau" in text], "the owner is told"


def test_o_decision_46_hides_the_whole_home(world):
    r, first, second = world.home(copy(A, 12 * M), copy(B, 12 * M), copy(C, 12 * M))
    control = world.put(D, 9 * M)
    rented(world, r, 40, 0)
    stamp(world, first, 1, 1)
    stamp(world, second, 15, 15)                             # outside the window by itself, still the same home
    world.tick()
    assert world.stock_ids() == [control]
    assert {r, first, second} <= set().union(*open_holds(world))


@pytest.mark.parametrize("how", ["incomplete", "low_score", "four_photos", "old"])
def test_o_the_conflict_does_not_wait_for_the_gate(world, how):
    over = INCOMPLETE if how == "incomplete" else LOW if how == "low_score" else {}
    r, live, _control = pair(world, **over)
    confirmed = 25 if how == "old" else 1
    if how == "four_photos":
        world.pictures(r, "fp-1", "fp-2", "fp-r3", "fp-r4")
        world.pictures(live, "fp-1", "fp-2", "fp-l3", "fp-l4")
    rented(world, r, 40, 20 if how == "old" else 0)
    stamp(world, live, confirmed, confirmed)
    if how not in ("old", "four_photos"):                    # hiding at read time and the photo bar are changes
        assert live not in world.stock_ids(), "fixture: not through the gate"
    world.tick()
    assert len(open_holds(world)) == 1 and live in open_holds(world)[0]


@pytest.mark.parametrize("who", ["reporter", "available"])
def test_o_a_banned_broker_makes_no_conflict(world, who):
    r, live, _control = pair(world)
    rented(world, r, 1, 0)
    world.ban(A if who == "reporter" else B)
    world.tick()
    assert open_holds(world) == []


@pytest.mark.parametrize("how", ["incomplete", "low_score", "four_photos", "old"])
def test_o_a_hold_survives_a_drop_under_the_gate(world, how):
    r, live, control = pair(world)
    rented(world, r, 1, 0)
    world.tick()
    assert len(open_holds(world)) == 1, "fixture: the home is held"
    before = world.listing(live)
    if how == "four_photos":
        world.pictures(live, "dp-1", "dp-2", "dp-3", "dp-4")
    elif how == "old":
        world.age(live, 25)
    else:
        # [incomplete] is defensive, written by SQL: edit_listing_field refuses to empty a required field.
        fields = INCOMPLETE if how == "incomplete" else LOW
        world.sql("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps({**before["parsed"], **fields}), live))
    world.tick()
    assert len(open_holds(world)) == 1, "only a home with no live copy closes it"
    world.sql("UPDATE tg_listings SET parsed=?, photos=?, confirmed_at=? WHERE id=?",
              (json.dumps(before["parsed"]), json.dumps(before["photos"]), world.now, live))
    assert world.stock_ids() == [control], "nobody approved it"


def test_o_a_hold_survives_what_the_broker_really_can_edit_away(world):
    """The real road under the gate: optional fields emptied and photos deleted by the functions of the app.

    Shortcut on the way back: attach_photos gets made-up Telegram file ids, nothing is downloaded.
    """
    from db import listing_rules, public_stock
    from listings import write_core
    from media import listing_photos
    w = world
    r, live, control = pair(w)
    rented(w, r, 1, 0)
    w.tick()
    assert len(open_holds(w)) == 1, "fixture: the home is held"
    before = w.listing(live)
    fields = [("amenities", []), ("highlights", []), ("area_m2", None), ("street", None), ("building_name", None)]
    for field, empty in fields:
        assert listing_rules.edit_listing_field(B, live, field, empty, source="webapp")["ok"], field
    gone = 0
    for entry in reversed(listing_photos.list_entries(w.listing(live))):
        if listing_rules.listing_quality(w.listing(live)) <= 65:
            break
        assert write_core.delete_listing_photos(B, live, [entry["id"]], source="webapp")["ok"], "fixture: deleted"
        gone += 1
    now = w.listing(live)
    assert gone and listing_rules.listing_quality(now) <= 65 and now["status"] == "submitted", "fixture: under the gate"
    w.tick()
    assert len(open_holds(w)) == 1, "only a home with no live copy closes it"
    for field, _empty in fields:
        value = before["parsed"].get(field)
        if value not in (None, "", []):
            assert listing_rules.edit_listing_field(B, live, field, value, source="webapp")["ok"], field
    assert write_core.attach_photos(B, live, ["back-%d" % i for i in range(gone)], source="webapp")["ok"]
    assert public_stock.eligible(w.listing(live)), "fixture: up to the gate again"
    assert w.stock_ids() == [control], "nobody approved it"


@pytest.mark.parametrize("status", ["rented", "deleted"])
def test_o_control_a_hold_closes_when_no_live_copy_is_left(world, status):
    """CONTROL (green before the change)."""
    r, live, _control = pair(world)
    rented(world, r, 1, 0)
    world.tick()
    assert len(open_holds(world)) == 1, "fixture: the home is held"
    world.set_status(live, status)
    world.tick()
    assert open_holds(world) == []


def test_o_show_closes_that_case_and_the_same_case_stays_closed(app):
    w = app.world
    r, live, control = pair(w)
    rented(w, r, 40, 0)
    w.tick()
    show(app)
    w.tick()
    assert open_holds(w) == []
    assert sorted(w.stock_ids()) == sorted([control, live])


@pytest.mark.parametrize("again", ["same_broker", "another_broker"])
def test_o_after_show_a_new_report_is_a_new_case(app, again):
    w = app.world
    r, live, other = w.home(copy(A, 12 * M), copy(B, 12 * M), copy(C, 12 * M))
    control = w.put(D, 9 * M)
    rented(w, r, 3, 2)
    w.tick()
    show(app)
    if again == "same_broker":
        w.set_status(r, "submitted")
        w.age(r, 1)
        w.tick()
        assert open_holds(w) == [], "fixture: available again is no report"
        rented(w, r, 1, 0)
    else:
        rented(w, other, 1, 0)
    w.tick()
    assert len(open_holds(w)) == 1, "a new report is a new case"
    assert w.stock_ids() == [control]


def test_o_after_show_a_person_joining_does_not_reopen_it(app):
    w = app.world
    r, live, _control = pair(w)
    rented(w, r, 3, 2)
    w.tick()
    show(app)
    joined = w.put(D, 12 * M)
    w.label(live, joined)
    w.tick()
    assert open_holds(w) == [], "nobody reported anything new"


def test_o_the_owner_is_told_without_a_web_address(world, monkeypatch):
    """Decision 46: every contradiction tells the owner. How the message looks without a link is not pinned."""
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "WEBAPP_URL", "")
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, *a, **k: world.sent.append((text, None, None)) or True)
    r, _live, _control = pair(world)
    rented(world, r, 1, 0)
    world.tick()
    assert len(open_holds(world)) == 1, "fixture: the home is held"
    assert [text for text, _b, _u in world.sent if "trái nhau" in text]
