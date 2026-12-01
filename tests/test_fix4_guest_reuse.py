"""FIX4-3 + FIX4-6 (Khanh 30/11): guest mode (@bot in a chat) - ONE /s/ page per client chat.
Every listing the same broker sends to the same chat inside 24 hours is on one page; a listing sent later is added to it
(the link does not change); after 24 hours, or when the page was cancelled, a new page is made."""
import dataclasses
import re

import db
from broker_clients import feat_guest_wire as tg_guest
from db import guest_reply
from test_guestmode_29_11 import (  # noqa: F401  (fixtures: world builds brokers + listings, _clock moves the rate cap)
    ME, CLIENT_MSG, _clock, answer_text, guest_update, run, world)

DAY = 24 * 3600


def tokens(ctx):
    # the reply ends with ONE https://share.example/s/<token> (db/guest_reply.py compose)
    return re.findall(r"https://share\.example/s/([\w-]+)", answer_text(ctx))


def ids_on(token):
    return db.get_share_page(token, bump_view=False)["listing_ids"]


def ask(world, now, wall, qid, chat_id=-100123, text=CLIENT_MSG):
    now[0] += 10                                     # past MIN_GAP, so the rate cap lets the second query through
    update = guest_update(ME, reply=text, qid=qid)
    if chat_id == -100123:
        return run(update)
    real = tg_guest.read_update          # same update, summoned in another chat (GuestQuery.chat_id)
    tg_guest.read_update = lambda u: dataclasses.replace(real(u), chat_id=chat_id)
    try:
        return run(update)
    finally:
        tg_guest.read_update = real


def wall_clock(monkeypatch):
    wall = [1_800_000_000.0]
    monkeypatch.setattr(guest_reply, "_wall", lambda: wall[0])
    return wall


def page_count():
    conn = db.share.connect()
    try:
        return conn.execute("SELECT COUNT(*) FROM share_pages").fetchone()[0]
    finally:
        conn.close()


def test_one_link_for_all_listings_and_the_same_link_on_the_next_reply(world, _clock, monkeypatch):
    wall = wall_clock(monkeypatch)
    for i in range(3):
        world.mk(ME, building_name=f"Tower{i}")
    first = tokens(ask(world, _clock, wall, "Q1"))
    wall[0] += 3600
    second = tokens(ask(world, _clock, wall, "Q2"))
    assert len(first) == 1 and first == second                      # one link, the same one
    assert len(ids_on(first[0])) == 3 and page_count() == 1


def test_a_listing_sent_later_is_added_to_the_same_page(world, _clock, monkeypatch):
    wall = wall_clock(monkeypatch)
    a = world.mk(ME, building_name="Tower0")
    (first,) = tokens(ask(world, _clock, wall, "Q1"))
    assert ids_on(first) == [a]
    wall[0] += 3600
    b = world.mk(ME, building_name="Tower1")                        # a new listing the broker now sends
    (second,) = tokens(ask(world, _clock, wall, "Q2"))
    assert second == first and sorted(ids_on(first)) == sorted([a, b]) and page_count() == 1
    (third,) = tokens(ask(world, _clock, wall, "Q3"))                # asking again adds nothing twice
    assert third == first and len(ids_on(first)) == 2


def test_after_24_hours_a_new_page_is_made(world, _clock, monkeypatch):
    wall = wall_clock(monkeypatch)
    world.mk(ME, building_name="Monarchy")
    first = tokens(ask(world, _clock, wall, "Q1"))
    wall[0] += DAY - 60
    assert tokens(ask(world, _clock, wall, "Q2")) == first           # still inside the window
    wall[0] += 120                                                   # now > 24 h since the page was made
    third = tokens(ask(world, _clock, wall, "Q3"))
    assert len(third) == 1 and third != first
    assert tokens(ask(world, _clock, wall, "Q4")) == third           # and the new page is the one reused next


def test_another_chat_gets_its_own_page(world, _clock, monkeypatch):
    wall = wall_clock(monkeypatch)
    world.mk(ME, building_name="Monarchy")
    a = tokens(ask(world, _clock, wall, "Q1"))
    b = tokens(ask(world, _clock, wall, "Q2", chat_id=-100999))
    assert a != b


def test_a_cancelled_page_is_not_reused(world, _clock, monkeypatch):
    wall = wall_clock(monkeypatch)
    x = world.mk(ME, building_name="Monarchy")
    (first,) = tokens(ask(world, _clock, wall, "Q1"))
    assert db.share.cancel_share_page(first, ME)
    (second,) = tokens(ask(world, _clock, wall, "Q2"))
    assert second != first and ids_on(second) == [x]


def test_mutation_without_the_append_the_new_listing_is_missing(world, _clock, monkeypatch):
    wall = wall_clock(monkeypatch)
    a = world.mk(ME, building_name="Tower0")
    (first,) = tokens(ask(world, _clock, wall, "Q1"))
    monkeypatch.setattr(db.share, "add_listings_to_share_page", lambda *a_, **k: True)   # append switched off
    b = world.mk(ME, building_name="Tower1")
    (second,) = tokens(ask(world, _clock, wall, "Q2"))
    assert second == first and b not in ids_on(first)                 # the page would miss the new listing: the test above is red
