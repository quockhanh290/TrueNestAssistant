"""KHO-REINVITE: after a booked stock viewing was cancelled too late to reopen at once, the renter's next times
(or a new "Xin xem" of the same home) invite again the brokers that booking closed.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
Khanh 24/11, KHO-REOPEN Câu hỏi 3 = P2 ("dòng đóng bởi lịch đã huỷ được mở khi khách gửi giờ mới, B, C nhận tin
'Xin xem' thường"). Spec: .coord/kho-reopen/reinvite-spec.md (rules R1-R7).
Road walked (the real one): three brokers A, B, C of one card; the renter asks and sends 15:00 and 18:00 tomorrow;
A books 15:00 (B, C closed and told). The renter (or A) cancels at 14:30 tomorrow: no free time left, so nobody is
reopened at the cancel (KHO-REOPEN R5b). Then the renter sends new times for the day after tomorrow.
"""
import datetime as dt
import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from test_kho_reopen import (  # noqa: E402,F401  (app, rw, no_ops_send are fixtures)
    A, B, C, CLOSED_VI, M, REOPEN_KIND, REOPEN_VI, SLOT_A, SLOT_B, app, ask_all, book, booked_by_a, broker_cancel, lines, named,
    no_ops_send, page_ids, post_times, put, queue, renter_cancel, rw, states, told,
)
from cb3_harness import BASE_DAY, CONTACT, RENTER_TG, decline, vn_ts  # noqa: E402

ASK_KIND = "renter_viewing_ask"
NEW_9, NEW_15 = vn_ts(2, 9), vn_ts(2, 15)          # the day after tomorrow, both on the grid


def open_rows(rw, rid, uid):
    return rw.q("SELECT listing_id FROM renter_ask_prices WHERE request_id=? AND broker_id=? AND closed_at IS NULL",
                rid, uid)


def cancelled_too_late(app, rw, by="renter"):
    """A booked 15:00 tomorrow; cancelled at 14:30 tomorrow (no free time left): B and C stay closed, no message."""
    rid, closed = booked_by_a(app, rw)
    rw.at(1, 14, 30)
    status, body = renter_cancel(app, rid, A) if by == "renter" else broker_cancel(app, rw, rid, A)
    assert status == 200, ("fixture: %s cancels A's viewing at 14:30" % by, status, body)
    after = states(rw, rid)
    assert after[B] == "closed" and after[C] == "closed", ("fixture (KHO-REOPEN R5b): no reopen at the cancel", after)
    got = told(rw)
    assert not lines(got[B] + got[C], REOPEN_VI), got
    return rid, closed


def asked_again(rw, rid, uids):
    """Each broker in uids is pending, has exactly one queued 'Xin xem' and gets it (no reopen / closed line)."""
    after = states(rw, rid)
    for uid in uids:
        rows = queue(rw, rid, uid, ASK_KIND)
        assert after[uid] == "pending", (
            "broker %s was closed only by the cancelled booking: the renter's new times must invite him again "
            "(status pending); intents %s" % (uid, after))
        assert len(rows) == 1 and rows[0]["status"] == "queued", (uid, [dict(r) for r in rows])
        assert open_rows(rw, rid, uid), ("broker %s: the home row closed by the cancelled booking is open again" % uid)
    got = told(rw)
    for uid in uids:
        assert got[uid], ("broker %s gets the normal 'Xin xem' message" % uid, got[uid])
        assert not lines(got[uid], REOPEN_VI) and not lines(got[uid], CLOSED_VI), (
            "R5: the normal invitation, not 'lại cần xem' and not 'đã chốt'", uid, got[uid])
    return got


# ---- (r1) the renter cancelled late, then sends new times -------------------------------------------------------------

def test_r1_late_renter_cancel_then_new_times_invites_b_and_c(app, rw):
    """R1-R5: B and C pending again with one 'Xin xem' each; /pick shows the home; B books 09:00 the day after."""
    rid, _closed = cancelled_too_late(app, rw)
    status, body = post_times(app, rid, slots=[NEW_9, NEW_15])
    assert status == 200, (status, body)
    asked_again(rw, rid, (B, C))
    for uid in (B, C):
        status_page, ids = page_ids(app, rid, uid)
        assert status_page == "pending" and ids, ("broker %s /pick after the new times" % uid, status_page, ids)
    status, body = book(app, rid, B, NEW_9)
    assert status == 200, ("B books 09:00 the day after tomorrow", status, body)


def test_r1b_a_is_asked_again_as_before(app, rw):
    """R7 (regression guard): A, cancelled by the renter, is asked again through the existing reopen_count road."""
    rid, _closed = cancelled_too_late(app, rw)
    assert post_times(app, rid, slots=[NEW_9, NEW_15])[0] == 200
    assert states(rw, rid)[A] == "pending", states(rw, rid)
    assert rw.intent(rid, A)["reopen_count"] == 1


# ---- (r2) broker A cancelled late: today nobody at all is asked --------------------------------------------------------

def test_r2_broker_cancelled_late_then_new_times_invites_b_and_c(app, rw):
    """R1-R5: A cancelled himself, so he is not asked again (rebook_refused=1, unchanged); B and C must be, or the
    renter's times reach nobody."""
    rid, _closed = cancelled_too_late(app, rw, by="broker")
    status, body = post_times(app, rid, slots=[NEW_9, NEW_15])
    assert status == 200, (status, body)
    assert body.get("rebook_refused") == 1, body
    assert states(rw, rid)[A] == "cancelled", states(rw, rid)
    asked_again(rw, rid, (B, C))
    status, body = book(app, rid, C, NEW_15)
    assert status == 200, ("C books 15:00 the day after tomorrow", status, body)


# ---- (r3) the renter asks the same home again, then sends times --------------------------------------------------------

def test_r3_ask_same_home_again_then_times_invites_b_and_c(app, rw):
    """R1-R5: "Xin xem" again on the same card (offers screen road) then times -> B and C invited again."""
    rid, _closed = cancelled_too_late(app, rw)
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[NEW_9, NEW_15])
    assert status == 200, (status, body)
    asked_again(rw, rid, (B, C))


def test_r3b_bot_road_same_shared_function(app, rw):
    """Bot = web: the renter bot's "Xin xem" from the stock (renter_kho_ask.send_from_kho) invites B and C again."""
    from renter import renter_kho_ask
    rid, _closed = cancelled_too_late(app, rw)
    listing_id = open_rows(rw, rid, A)[0]["listing_id"] if open_rows(rw, rid, A) else \
        rw.q("SELECT listing_id FROM renter_ask_prices WHERE request_id=? AND broker_id=?", rid, A)[0]["listing_id"]
    day = (BASE_DAY + dt.timedelta(days=2)).isoformat()
    result = renter_kho_ask.send_from_kho(RENTER_TG, rid, listing_id, [(day, "morning")], "phone", CONTACT,
                                          rw.clock.t)
    assert result.get("ok"), result
    asked_again(rw, rid, (B, C))


# ---- (r4) who is not invited -------------------------------------------------------------------------------------------

def test_r4_declined_broker_stays_declined(app, rw):
    """R3: B declined before A booked. After the late cancel and new times: B declined, no message; C invited."""
    from test_kho_cb3_many_brokers import invited
    rid = invited(app, rw)
    assert decline(app, rid, B)[0] == 200, "fixture: B declines"
    assert book(app, rid, A, SLOT_A)[0] == 200, "fixture: A books"
    told(rw)
    rw.at(1, 14, 30)
    assert renter_cancel(app, rid, A)[0] == 200
    told(rw)
    assert post_times(app, rid, slots=[NEW_9, NEW_15])[0] == 200
    assert states(rw, rid)[B] == "declined", states(rw, rid)
    assert not queue(rw, rid, B, ASK_KIND) or queue(rw, rid, B, ASK_KIND)[0]["status"] != "queued"
    asked_again(rw, rid, (C,))


def test_r5_row_closed_by_a_still_booked_viewing_stays_closed(app, rw):
    """R2: B was asked X (with A) and W (with C). A books X 15:00, C books W 18:00 -> B closed. The renter cancels A
    at 14:30 and sends new times -> B's X opens (A's viewing is cancelled), W stays closed (C still booked);
    B pending with one home, one 'Xin xem'; C stays booked and is not asked."""
    named(rw)
    x_b = put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    w_b = put(rw, B, 9 * M, ["solo-1", "solo-2"])
    put(rw, C, 9 * M, ["solo-1", "solo-2"])
    rid = rw.request()
    ask_all(app, rid)
    assert post_times(app, rid, slots=[SLOT_A, SLOT_B])[0] == 200
    assert book(app, rid, A, SLOT_A)[0] == 200, "fixture: A books X"
    assert book(app, rid, C, SLOT_B)[0] == 200, "fixture: C books W"
    assert states(rw, rid)[B] == "closed", ("fixture: B closed by both bookings", states(rw, rid))
    told(rw)
    rw.at(1, 14, 30)
    assert renter_cancel(app, rid, A)[0] == 200
    told(rw)
    assert post_times(app, rid, slots=[NEW_9, NEW_15])[0] == 200
    opened = {row["listing_id"] for row in open_rows(rw, rid, B)}
    assert x_b in opened and w_b not in opened, ("only the row of the cancelled booking opens", opened, x_b, w_b)
    assert states(rw, rid)[C] == "booked", states(rw, rid)
    rows_c = queue(rw, rid, C, ASK_KIND)
    assert not rows_c or rows_c[0]["status"] != "queued", [dict(r) for r in rows_c]
    asked_again(rw, rid, (B,))


def test_r6_request_closed_new_times_refused(app, rw):
    """Regression guard: the renter closed the whole request -> sending times is refused, nobody is asked."""
    from kho_a1_harness import Chat
    rid, _closed = cancelled_too_late(app, rw)
    Chat(rw, uid=RENTER_TG, code="vi").tap("rb:closeyes:" + rid)
    status, body = post_times(app, rid, slots=[NEW_9, NEW_15])
    assert status == 409, (status, body)
    assert all(states(rw, rid)[uid] != "pending" for uid in (A, B, C)), states(rw, rid)


# ---- (r7-r9) a home the broker reported rented never opens again (Khanh 25/11, Câu hỏi 1 = P1) -----------------------

def report_rented(rw, rid, uid):
    """The broker reports every home of his on this request rented, through the product write (decision 49 road)."""
    ids = [row["listing_id"] for row in rw.q(
        "SELECT listing_id FROM renter_ask_prices WHERE request_id=? AND broker_id=?", rid, uid)]
    assert ids, "fixture: broker %s was asked" % uid
    rw.bind()
    for lid in ids:
        assert rw.db.set_listing_status(lid, "rented"), lid
    return ids


def test_r7_cancel_road_rented_home_is_not_reopened(app, rw):
    """R6(a), KHO-REOPEN road: A booked, B reports his copy rented, the renter cancels A at 08:00 (free time left)
    -> B stays closed, no 'lại cần xem'; C is invited again as before."""
    rid, _closed = booked_by_a(app, rw)
    report_rented(rw, rid, B)
    rw.at(0, 8, 0)
    assert renter_cancel(app, rid, A)[0] == 200
    after = states(rw, rid)
    assert after[B] == "closed", ("B reported the home rented: he is not invited again (Khanh 25/11 P1)", after)
    assert not open_rows(rw, rid, B), "B's rented row stays closed"
    assert not queue(rw, rid, B, REOPEN_KIND), [dict(r) for r in queue(rw, rid, B, REOPEN_KIND)]
    assert after[C] == "pending", after
    got = told(rw)
    assert not got[B], ("B gets nothing", got[B])
    assert len(lines(got[C], REOPEN_VI)) == 1, got[C]


def test_r8_new_times_road_rented_home_is_not_reopened(app, rw):
    """R6(b): late cancel, B reports his copy rented, the renter sends new times -> B stays closed, no message;
    C invited with the normal 'Xin xem'."""
    rid, _closed = cancelled_too_late(app, rw)
    report_rented(rw, rid, B)
    assert post_times(app, rid, slots=[NEW_9, NEW_15])[0] == 200
    after = states(rw, rid)
    assert after[B] == "closed", ("B reported the home rented: the new times do not invite him (P1)", after)
    assert not open_rows(rw, rid, B)
    rows_b = queue(rw, rid, B, ASK_KIND)
    assert not rows_b or rows_b[0]["status"] != "queued", [dict(r) for r in rows_b]
    got = asked_again(rw, rid, (C,))
    assert not got[B], ("B gets nothing", got[B])


def test_r9_only_the_home_not_reported_rented_reopens(app, rw):
    """R6: B had two cards, both taken by A's booking (X shared with A and C, Y shared with A). B reports X rented;
    the renter cancels A at 08:00 -> B pending with Y only, one 'lại cần xem' line naming Y, none naming X."""
    named(rw)
    x_b = put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    put(rw, C, 12 * M, ["pair-1", "pair-2"])
    y_b = put(rw, B, 9 * M, ["solo-1", "solo-2"])
    put(rw, A, 9 * M, ["solo-1", "solo-2"])
    rid = rw.request()
    ask_all(app, rid)
    assert post_times(app, rid, slots=[SLOT_A, SLOT_B])[0] == 200
    assert book(app, rid, A, SLOT_A)[0] == 200, "fixture: A books both cards"
    assert states(rw, rid)[B] == "closed", ("fixture: both of B's cards closed by A", states(rw, rid))
    told(rw)
    rw.bind()
    assert rw.db.set_listing_status(x_b, "rented")
    rw.at(0, 8, 0)
    assert renter_cancel(app, rid, A)[0] == 200
    opened = {row["listing_id"] for row in open_rows(rw, rid, B)}
    assert y_b in opened and x_b not in opened, ("only the home not reported rented opens", opened, x_b, y_b)
    assert states(rw, rid)[B] == "pending", states(rw, rid)
    payload = json.loads(queue(rw, rid, B, REOPEN_KIND)[0]["payload"] or "{}")
    assert x_b not in payload.get("listing_ids", []) and y_b in payload.get("listing_ids", []), payload
    got = told(rw)
    assert len(lines(got[B], REOPEN_VI)) == 1, got[B]
