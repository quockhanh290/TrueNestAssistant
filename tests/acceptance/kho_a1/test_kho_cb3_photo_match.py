"""CB3 close by photos: one home listed by two brokers under their own listing ids, with no shared stock card.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
Spec .coord/kho-a1/cb3-close-spec.md, rule 8 (coordinator approved 24/11): two open renter_ask_prices rows are the
same home when they share >= 2 photos (same_home.hamming_hex <= same_home.HAMMING_MAX), because with an empty
`card` the key falls back to listing_id and every broker lists the home under his own listing_id. One shared photo
does not lock (Khanh 22/11: the stock merges on >= 2 photos).
Road walked (the real one): the renter asks "Xin xem" from the stock -> sends free times 15:00 and 18:00 the next
day -> each broker gets an invitation -> broker A confirms 15:00 on /pick -> broker B tries 18:00.
"""
import json
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("kho_rule", "kho", "khoreview", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from khorule_ask_harness import (  # noqa: E402,F401
    L, M, T, app, ask_all, confirm_at, homes, named, no_ops_send, post_times, put, rw, sql,
)
from cb3_harness import vn_ts  # noqa: E402

A, B = T, L                                       # T holds the cheap copy
SLOT_A, SLOT_B = vn_ts(1, 15), vn_ts(1, 18)
CLOSED_KIND = "renter_viewing_closed"


def codes(rw, lid):
    row = rw.q("SELECT photo_hashes FROM tg_listings WHERE id=?", lid)[0]
    return json.loads(row["photo_hashes"] or "{}")


def near(code, bits=3):
    """The same photo re-encoded: `bits` bits away, inside same_home.HAMMING_MAX."""
    value = int(code, 16)
    for i in range(bits):
        value ^= 1 << (7 + 13 * i)
    return "%016x" % value


def shared(rw, a, b):
    from db import same_home
    other = list(codes(rw, b).values())
    return sum(1 for c in codes(rw, a).values()
               if any(same_home.hamming_hex(c, o) <= same_home.HAMMING_MAX for o in other))


def invited_without_card(app, rw, b_names):
    """A lists the home with photos pair-1, pair-2; B with `b_names`. The renter asks both and sends two times.

    The real ask writes a stock card key into renter_ask_prices.card (the kho merges the two copies when they share
    >= 2 photos). Rule 8 is about the case where that key is empty and each broker's row is keyed by his own
    listing_id, so after the real ask the test empties `card` with rw (UPDATE ... SET card='').
    """
    named(rw)
    la = put(rw, A, 11 * M, ["pair-1", "pair-2"])
    lb = put(rw, B, 12 * M, b_names)
    rid = rw.request()
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[SLOT_A, SLOT_B])
    assert status == 200, (status, body)
    sql(rw, "UPDATE renter_ask_prices SET card='' WHERE request_id=?", (rid,))
    rows = rw.q("SELECT broker_id, listing_id, card FROM renter_ask_prices WHERE request_id=? AND closed_at IS NULL",
                rid)
    by = {r["broker_id"]: r for r in rows}
    assert set(by) == {A, B}, "fixture: both brokers hold an open ask row, got %s" % [dict(r) for r in rows]
    assert by[A]["listing_id"] == la and by[B]["listing_id"] == lb and la != lb, [dict(r) for r in rows]
    assert all(not r["card"] for r in rows), "fixture: card must be empty, got %s" % [dict(r) for r in rows]
    states = {r["broker_id"]: r["status"] for r in rw.intents(rid)}
    assert states == {A: "pending", B: "pending"}, "fixture: both brokers invited, got %s" % states
    return rid, la, lb


def agreed_on_pick(app, rid, uid):
    """What the broker accepts on /pick before confirming: the price the renter was shown, per home that asks one.

    Read before A books (afterwards B's closed rows may leave /pick empty). Without it B's confirm is refused with
    price_agreement, which would hide whether rule 8 closed him.
    """
    return {home["listing_id"]: home["agree_price_vnd"] for home in homes(app, rid, uid)
            if home.get("agree_price_vnd") is not None}


def closed_rows(rw, rid, uid):
    return rw.q("SELECT * FROM send_queue WHERE request_id=? AND broker_id=? AND kind=?", rid, uid, CLOSED_KIND)


def test_two_brokers_same_photos_empty_card_second_gets_409(app, rw):
    """Rule 8: no shared card, two photos alike (one exact, one a few bits off) -> after A books, B is refused."""
    rid, la, lb = invited_without_card(app, rw, ["pair-1", "pair-2"])
    hashes = codes(rw, lb)
    url = next(u for u in hashes if u.endswith("/1.jpg"))       # pair-2: put() keeps the named photos first
    assert hashes[url] in codes(rw, la).values(), "fixture: pair-2 is A's photo too"
    hashes[url] = near(hashes[url])                 # same photo, not byte-identical: still within HAMMING_MAX
    sql(rw, "UPDATE tg_listings SET photo_hashes=? WHERE id=?", (json.dumps(hashes), lb))
    assert hashes[url] not in codes(rw, la).values()
    assert shared(rw, lb, la) == 2, "fixture: exactly two alike photos, got %d" % shared(rw, lb, la)

    agreed_a, agreed_b = agreed_on_pick(app, rid, A), agreed_on_pick(app, rid, B)
    status, body = confirm_at(app, rid, A, SLOT_A, agreed=agreed_a or None)
    assert status == 200, ("broker A books 15:00", status, body)
    status, body = confirm_at(app, rid, B, SLOT_B, agreed=agreed_b or None)
    states = {r["broker_id"]: r["status"] for r in rw.intents(rid)}
    assert status == 409, (
        "B booked the same home (2 alike photos, empty card) after A: HTTP %s error=%s; intents %s"
        % (status, (body or {}).get("error"), states))
    assert (body or {}).get("error") != "price_agreement", body
    assert states[B] != "booked", states
    told = closed_rows(rw, rid, B)
    assert len(told) == 1, "B must get exactly one %s row, got %d" % (CLOSED_KIND, len(told))
    assert lb in json.loads(told[0]["payload"] or "{}").get("listing_ids", []), told[0]["payload"]


def test_one_shared_photo_does_not_lock(app, rw):
    """Rule 8: only one alike photo (the rest far apart) is not the same home -> B still books, gets no close."""
    rid, la, lb = invited_without_card(app, rw, ["pair-1", "far-2"])
    assert shared(rw, lb, la) == 1, "fixture: exactly one alike photo, got %d" % shared(rw, lb, la)

    agreed_a, agreed_b = agreed_on_pick(app, rid, A), agreed_on_pick(app, rid, B)
    status, body = confirm_at(app, rid, A, SLOT_A, agreed=agreed_a or None)
    assert status == 200, ("broker A books 15:00", status, body)
    status, body = confirm_at(app, rid, B, SLOT_B, agreed=agreed_b or None)
    states = {r["broker_id"]: r["status"] for r in rw.intents(rid)}
    assert status == 200, (
        "one alike photo locked B out: HTTP %s error=%s; intents %s" % (status, (body or {}).get("error"), states))
    assert not closed_rows(rw, rid, B), "B got a %s row though only one photo matched" % CLOSED_KIND
