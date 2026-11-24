"""Edges of the close rule: when one broker books a home of a stock card, the other brokers' invitations for THAT home close.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
Khanh 23/11 cách (a). Spec: .coord/kho-a1/cb3-close-spec.md
Road walked (the real one, same as test_kho_cb3_many_brokers.py): the renter asks "Xin xem" from the stock -> sends free
times 15:00 and 18:00 the next day -> every broker of the card gets an invitation -> brokers confirm on /pick.
"""
import re
import threading

import pytest

from test_kho_cb3_many_brokers import (  # noqa: F401  (app, rw, no_ops_send are fixtures)
    A, B, C, M, SLOT_A, SLOT_B, app, ask_all, confirm_at, first_booked, invited, named, no_ops_send, post_times, put,
    rw, states,
)
from cb3_harness import view  # noqa: E402

CLOSED_KIND = "renter_viewing_closed"
CLOSED_VI = "Khách đã chốt lịch với môi giới khác cho căn này"


def _home_ids(app, rid, uid):
    status, body = view(app, rid, uid)
    assert status == 200, (status, body)
    return status, body, {h.get("listing_id") for h in body.get("homes") or []}


def test_a_broker_invited_for_two_homes_keeps_the_other_open(app, rw):
    """Khanh 23/11 cách (a). B is asked for two homes: X (also listed by A and C) and Y (only B). A books X.
    Only X leaves B's invitation; B can still book Y, and the viewing he books holds Y only."""
    named(rw)
    x_b = put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    put(rw, C, 12 * M, ["pair-1", "pair-2"])
    y_b = put(rw, B, 9 * M, ["solo-1", "solo-2"])
    rid = rw.request()
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[SLOT_A, SLOT_B])
    assert status == 200, (status, body)
    _s, _b, before = _home_ids(app, rid, B)
    assert {x_b, y_b} <= before, "fixture: B is asked for both X and Y, got homes %s" % sorted(map(str, before))

    status, body = confirm_at(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: broker A books X at 15:00", status, body)

    _s, page, after = _home_ids(app, rid, B)
    assert x_b not in after and y_b in after, (
        "after A booked X, B's invitation must keep only Y: homes now %s (X=%s, Y=%s); page status %s; intents %s"
        % (sorted(map(str, after)), x_b, y_b, page.get("status"), states(rw, rid)))
    assert page.get("status") == "pending", ("Y is still open for B", page.get("status"))

    status, body = confirm_at(app, rid, B, SLOT_B)
    assert status == 200, ("B must still book Y at 18:00", status, body)
    viewing = rw.viewings(B)
    assert len(viewing) == 1, viewing
    held = str(viewing[0].get("listing_ids") or "")
    assert y_b in held and x_b not in held, ("B's viewing must hold Y only", held)


@pytest.mark.parametrize("round_", range(5))
def test_only_one_broker_wins_when_both_book_at_once(app, rw, round_):
    """Khanh 23/11 cách (a). A and B press "confirm" for the same home at the same moment (A 15:00, B 18:00).
    Two threads wait on one Barrier and then post to the real HTTP server, five rounds (fresh world each), because a
    single run of a race proves nothing: exactly one gets 200, the other 409, the renter gets one booked message."""
    rid = invited(app, rw)
    gate = threading.Barrier(2)
    got = {}

    def press(uid, slot):
        gate.wait(timeout=10)
        got[uid] = confirm_at(app, rid, uid, slot)

    threads = [threading.Thread(target=press, args=(A, SLOT_A)), threading.Thread(target=press, args=(B, SLOT_B))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    codes = sorted(got[uid][0] for uid in (A, B))
    booked = rw.notices(rid, "notice:booked")
    assert codes == [200, 409], (
        "round %d: both brokers pressed confirm at once: HTTP A=%s B=%s (errors A=%s B=%s); intents %s; %d booked notices"
        % (round_, got[A][0], got[B][0], (got[A][1] or {}).get("error"), (got[B][1] or {}).get("error"),
           states(rw, rid), len(booked)))
    assert len(booked) == 1, ("round %d: renter booked notices" % round_, len(booked))
    winner = A if got[A][0] == 200 else B
    loser = B if winner == A else A
    after = states(rw, rid)
    assert after[winner] == "booked" and after[loser] not in ("booked", "pending"), after


def test_the_closed_broker_gets_the_message_in_his_language(app, rw):
    """Khanh 23/11 cách (a). Brokers have no language setting today (brokers table has a pronoun, no language;
    every BROKER_VIEWING_TEXT line is Vietnamese only, renter/renter_text.py BROKER_VIEWING_TEXT). So this checks the
    approved Vietnamese sentence word for word, once per closed broker, with kind renter_viewing_closed, and the
    /pick page of a closed broker says closed and refuses a confirm. If brokers get a language later, this test grows."""
    rid = invited(app, rw)
    status, body = confirm_at(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: broker A books 15:00", status, body)
    kinds = {uid: [r["kind"] for r in rw.q("SELECT kind FROM send_queue WHERE request_id=? AND broker_id=?", rid, uid)]
             for uid in (A, B, C)}
    bot = rw.deliver()
    texts = {uid: [c["text"] for c in rw.told_calls(bot, uid)] for uid in (A, B, C)}
    for uid in (B, C):
        assert kinds[uid].count(CLOSED_KIND) == 1, ("broker %s queue kinds" % uid, kinds[uid], states(rw, rid))
        assert sum(CLOSED_VI in t for t in texts[uid]) == 1, ("broker %s got" % uid, texts[uid])
        # Khanh 23/11: the home's name goes first, "Alpha 12tr: Khách đã chốt lịch với môi giới khác cho căn này."
        [closed] = [t for t in texts[uid] if CLOSED_VI in t]
        assert re.search(r"(?m)^[^\n:]*\S[^\n:]*: " + re.escape(CLOSED_VI) + r"\.?\s*$", closed), closed
    assert CLOSED_KIND not in kinds[A] and not any(CLOSED_VI in t for t in texts[A]), (kinds[A], texts[A])
    status, page = view(app, rid, B)
    assert status == 200 and page.get("status") == "closed", (status, page.get("status"))
    status, body = confirm_at(app, rid, B, SLOT_B)
    assert status == 409, ("a closed invitation cannot be confirmed", status, body)
