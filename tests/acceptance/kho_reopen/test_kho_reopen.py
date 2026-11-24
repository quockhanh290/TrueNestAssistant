"""KHO-REOPEN: a booked viewing of a stock home is cancelled -> the invitations that booking closed open again.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
Khanh 23/11 phương án P2. Spec: .coord/kho-reopen/reopen-spec.md (rules R1-R9, question answers Q1-Q3).
Road walked (the real one, same as tests/acceptance/kho_a1/test_kho_cb3_*): the renter asks "Xin xem" from the stock
-> sends free times 15:00 and 18:00 the next day -> every broker of the card gets an invitation -> broker A confirms on
/pick (the others close, kho_a1 rule) -> the renter cancels on her schedule page, or A cancels the viewing on the web.
Messages are read from what the broker bot really sends (rw.deliver + rw.told_calls), one delivery per step.
"""
import json
import pathlib
import re
import sys

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("kho_a1", "kho_rule", "kho", "khoreview", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_kho_cb3_many_brokers import (  # noqa: E402,F401  (app, rw, no_ops_send are fixtures)
    A, B, C, M, SLOT_A, SLOT_B, app, ask_all, confirm_at, invited, named, no_ops_send, post_times, put, rw, states,
)
from test_kho_cb3_photo_match import invited_without_card  # noqa: E402
from khorule_ask_harness import homes  # noqa: E402
from kho_a1_harness import Chat  # noqa: E402
from cb3_harness import BROKER_TOKEN, NAMES, RENTER_TG, SCHED, booked, view  # noqa: E402
from compare_harness import broker_key, page_of  # noqa: E402

CLOSED_KIND = "renter_viewing_closed"
REOPEN_KIND = "renter_viewing_reopened"
CLOSED_VI = "Khách đã chốt lịch với môi giới khác cho căn này"
REOPEN_VI = "Khách lại cần xem căn này"        # Khanh 23/11, word for word; the home's name goes first


# ---- steps on the real routes --------------------------------------------------------------------------------------

def agreed(app, rid, uid):
    """The price the broker accepts on /pick (needed when the renter was shown a lower price than his own)."""
    found = {h["listing_id"]: h["agree_price_vnd"] for h in homes(app, rid, uid) if h.get("agree_price_vnd") is not None}
    return found or None


def book(app, rid, uid, slot):
    return confirm_at(app, rid, uid, slot, agreed=agreed(app, rid, uid))


def renter_cancel(app, rid, uid):
    """The renter taps "Hủy lịch xem" for broker uid on her schedule page (POST /api/renter/schedule/<rid>/cancel)."""
    key = broker_key(page_of(app, rid), NAMES[uid])
    return app.call("POST", SCHED + rid + "/cancel", uid=RENTER_TG, body={"key": key})


def broker_cancel(app, rw, rid, uid):
    """The broker cancels the confirmed viewing on the web (POST /api/viewing/<id>/cancel)."""
    vid = rw.intent(rid, uid)["viewing_id"]
    assert vid, "fixture: broker %s holds a viewing" % uid
    return app.call("POST", "/api/viewing/%s/cancel" % vid, uid=uid, token=BROKER_TOKEN, body={})


def told(rw, uids=(A, B, C)):
    """Run the broker-bot sender once; what each broker got in this delivery."""
    bot = rw.deliver()
    return {uid: [c["text"] for c in rw.told_calls(bot, uid)] for uid in uids}


def lines(texts, sentence):
    return [line for text in texts for line in str(text).splitlines() if sentence in line]


def name_of(line, sentence):
    """'Alpha 12tr: <sentence>.' -> 'Alpha 12tr'. The line must have exactly that shape."""
    found = re.match(r"^([^\n:]*\S[^\n:]*): " + re.escape(sentence) + r"\.?\s*$", line)
    assert found, "message line must be '<tên căn>: %s.', got %r" % (sentence, line)
    return found.group(1)


def queue(rw, rid, uid, kind):
    return rw.q("SELECT * FROM send_queue WHERE request_id=? AND broker_id=? AND kind=?", rid, uid, kind)


def page_ids(app, rid, uid):
    status, body = view(app, rid, uid)
    assert status == 200, (status, body)
    return body.get("status"), {h.get("listing_id") for h in body.get("homes") or []}


def booked_by_a(app, rw):
    """Three brokers of one home; A books 15:00; B and C are closed and told once. Returns rid and the closed names."""
    rid = invited(app, rw)
    status, body = book(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: broker A books 15:00", status, body)
    got = told(rw)
    closed = {}
    for uid in (B, C):
        found = lines(got[uid], CLOSED_VI)
        assert len(found) == 1, ("fixture (kho_a1 rule): broker %s is told closed once" % uid, got[uid])
        closed[uid] = name_of(found[0], CLOSED_VI)
    assert states(rw, rid) == {A: "booked", B: "closed", C: "closed"}, states(rw, rid)
    return rid, closed


def check_reopened(app, rw, rid, closed, how):
    """After the cancel: B and C pending again, one message each with the same home name as the close, A nothing."""
    after = states(rw, rid)
    rows = {uid: queue(rw, rid, uid, REOPEN_KIND) for uid in (A, B, C)}
    assert after[B] == "pending" and after[C] == "pending", (
        "%s cancelled A's booked viewing: B and C must be invited again (status pending); intents %s; "
        "%s rows B=%d C=%d" % (how, after, REOPEN_KIND, len(rows[B]), len(rows[C])))
    assert after[A] == "cancelled", after
    assert len(rows[B]) == 1 and len(rows[C]) == 1 and not rows[A], {u: len(r) for u, r in rows.items()}
    got = told(rw)
    for uid in (B, C):
        found = lines(got[uid], REOPEN_VI)
        assert len(found) == 1, ("broker %s must get exactly one reopen line" % uid, got[uid])
        assert name_of(found[0], REOPEN_VI) == closed[uid], (
            "the reopen names the home exactly as the close did", found[0], closed[uid])
        assert not lines(got[uid], CLOSED_VI), got[uid]
    assert not lines(got[A], REOPEN_VI), ("A cancelled; he is not invited again", got[A])
    for uid in (B, C):
        status, ids = page_ids(app, rid, uid)
        assert status == "pending" and ids, ("broker %s /pick after reopen" % uid, status, ids)
    status, body = book(app, rid, B, SLOT_B)
    assert status == 200, ("B books 18:00 after the reopen", status, body)


# ---- (a) (b) the two cancel roads -----------------------------------------------------------------------------------

def test_a_renter_cancels_then_b_and_c_are_invited_again(app, rw):
    """R1-R4: the renter cancels A's viewing -> B, C pending again, one 'Khách lại cần xem căn này' each, B books."""
    rid, closed = booked_by_a(app, rw)
    status, body = renter_cancel(app, rid, A)
    assert status == 200, ("the renter cancels A's viewing", status, body)
    check_reopened(app, rw, rid, closed, "the renter")


def _web_urls(call):
    markup = call["kw"].get("reply_markup")
    if markup is None:
        return []
    return [b.web_app.url for row in markup.inline_keyboard for b in row if getattr(b, "web_app", None)]


def test_a2_reopen_message_carries_the_pick_button_of_the_invitation(app, rw):
    """Khanh 24/11 (câu hỏi 2, chọn đề xuất): the 'Khách lại cần xem căn này' message has the same button that opens
    the time-picking screen as the 'Xin xem' invitation. Compares the web_app URL of the reopen message with the
    URLs on the invitation B got before A booked."""
    rid = invited(app, rw)
    seen = []
    bot = rw.deliver()
    seen += rw.told_calls(bot, B)
    status, body = book(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: broker A books 15:00", status, body)
    bot = rw.deliver()
    seen += rw.told_calls(bot, B)
    invite_urls = {u for c in seen if CLOSED_VI not in str(c["text"]) for u in _web_urls(c)}
    assert invite_urls, ("fixture: B's invitation carries a web_app button", [c["text"] for c in seen])
    status, body = renter_cancel(app, rid, A)
    assert status == 200, ("the renter cancels A's viewing", status, body)
    bot = rw.deliver()
    reopen = [c for c in rw.told_calls(bot, B) if REOPEN_VI in str(c["text"])]
    assert len(reopen) == 1, [c["text"] for c in rw.told_calls(bot, B)]
    urls = _web_urls(reopen[0])
    assert urls and set(urls) & invite_urls, (
        "the reopen message must carry the invitation's time-picking button", urls, sorted(invite_urls))


def test_b_broker_a_cancels_then_b_and_c_are_invited_again(app, rw):
    """R1: broker A cancels his own confirmed viewing (web /api/viewing/<id>/cancel) -> same as (a)."""
    rid, closed = booked_by_a(app, rw)
    status, body = broker_cancel(app, rw, rid, A)
    assert status == 200, ("broker A cancels his viewing", status, body)
    check_reopened(app, rw, rid, closed, "broker A")


# ---- (c) one home of several -----------------------------------------------------------------------------------------

def test_c_closed_home_comes_back_beside_the_open_one(app, rw):
    """R2: B is asked for X (also A, C) and Y (only B). A books X -> B keeps Y. The renter cancels A -> X comes back
    to B's /pick beside Y, B gets one line naming X, B can take both."""
    named(rw)
    x_b = put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    put(rw, C, 12 * M, ["pair-1", "pair-2"])
    y_b = put(rw, B, 9 * M, ["solo-1", "solo-2"])
    rid = rw.request()
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[SLOT_A, SLOT_B])
    assert status == 200, (status, body)
    status, body = book(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: A books X", status, body)
    got = told(rw)
    [closed_line] = lines(got[B], CLOSED_VI)
    x_name = name_of(closed_line, CLOSED_VI)
    status, ids = page_ids(app, rid, B)
    assert status == "pending" and x_b not in ids and y_b in ids, ("fixture (kho_a1): B keeps only Y", status, ids)

    status, body = renter_cancel(app, rid, A)
    assert status == 200, ("the renter cancels A", status, body)
    status, ids = page_ids(app, rid, B)
    assert status == "pending" and {x_b, y_b} <= ids, (
        "after the cancel X must be back on B's /pick beside Y: homes %s (X=%s, Y=%s)" % (sorted(map(str, ids)), x_b, y_b))
    got = told(rw)
    found = lines(got[B], REOPEN_VI)
    assert len(found) == 1 and name_of(found[0], REOPEN_VI) == x_name, (
        "B gets one line, for X only (Y never closed)", got[B])
    assert len(lines(got[C], REOPEN_VI)) == 1, got[C]
    status, body = book(app, rid, B, SLOT_B)
    assert status == 200, ("B books X and Y at 18:00", status, body)
    held = str(rw.viewings(B)[-1].get("listing_ids") or "")
    assert x_b in held and y_b in held, held


def test_c2_only_the_rows_this_booking_closed_open_again(app, rw):
    """R2 (closed_by_viewing): B is asked for X (with A) and W (with C). A books X, C books W -> B closed on both.
    The renter cancels A -> only X opens for B; W stays closed because C's booking still stands."""
    named(rw)
    x_b = put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    w_b = put(rw, B, 9 * M, ["solo-1", "solo-2"])
    put(rw, C, 8 * M, ["solo-1", "solo-2"])
    rid = rw.request()
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[SLOT_A, SLOT_B])
    assert status == 200, (status, body)
    assert book(app, rid, A, SLOT_A)[0] == 200, "fixture: A books X at 15:00"
    assert book(app, rid, C, SLOT_B)[0] == 200, "fixture: C books W at 18:00"
    told(rw)
    assert states(rw, rid)[B] == "closed", ("fixture: both of B's homes closed", states(rw, rid))

    status, body = renter_cancel(app, rid, A)
    assert status == 200, ("the renter cancels A", status, body)
    status, ids = page_ids(app, rid, B)
    assert status == "pending" and x_b in ids and w_b not in ids, (
        "only X (closed by A's cancelled booking) may come back; W is still held by C: status %s homes %s "
        "(X=%s, W=%s); intents %s" % (status, sorted(map(str, ids)), x_b, w_b, states(rw, rid)))
    got = told(rw)
    found = lines(got[B], REOPEN_VI)
    assert len(found) == 1, got[B]
    assert states(rw, rid)[C] == "booked", states(rw, rid)
    assert not lines(got[C], REOPEN_VI), got[C]


# ---- (d) no reopen ---------------------------------------------------------------------------------------------------

def test_d1_no_free_time_left_no_reopen(app, rw):
    """R5 (regression guard, green before the feature): the renter cancels at 14:30 the next day. 15:00 is past the
    4 hour notice and 18:00 too (18:00 < 14:30 + 4h) -> nothing to book -> B, C stay closed, no message."""
    rid, _closed = booked_by_a(app, rw)
    rw.at(1, 14, 30)
    status, body = renter_cancel(app, rid, A)
    assert status == 200, (status, body)
    after = states(rw, rid)
    assert after[B] == "closed" and after[C] == "closed", after
    assert not queue(rw, rid, B, REOPEN_KIND) and not queue(rw, rid, C, REOPEN_KIND)
    got = told(rw)
    assert not lines(got[B] + got[C], REOPEN_VI), got


def test_d2_request_closed_no_reopen(app, rw):
    """R5 (regression guard): the renter closes the whole request in the client bot ("Đóng nhu cầu" -> yes) while
    A's viewing is booked. That cancels A's viewing too, but nobody is invited again and nobody gets 'lại cần xem'."""
    rid, _closed = booked_by_a(app, rw)
    Chat(rw, uid=RENTER_TG, code="vi").tap("rb:closeyes:" + rid)
    req = rw.q("SELECT status FROM renter_requests WHERE id=?", rid)[0]
    assert req["status"] == "closed", ("fixture: the request is closed", req["status"])
    assert states(rw, rid)[A] == "cancelled", ("fixture: closing cancelled A's viewing", states(rw, rid))
    assert all(states(rw, rid)[uid] != "pending" for uid in (B, C)), states(rw, rid)
    assert not queue(rw, rid, B, REOPEN_KIND) and not queue(rw, rid, C, REOPEN_KIND)
    got = told(rw)
    assert not lines(got[B] + got[C], REOPEN_VI), got


def test_d3_broker_booked_meanwhile_is_not_reopened(app, rw):
    """R5: B was asked for X (with A, C) and Y (only B). A books X 15:00, B books Y 18:00. The renter cancels A ->
    B is booked, his X stays closed and he gets no 'lại cần xem'; C (closed only by A) is invited again."""
    named(rw)
    x_b = put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    put(rw, C, 12 * M, ["pair-1", "pair-2"])
    put(rw, B, 9 * M, ["solo-1", "solo-2"])
    rid = rw.request()
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[SLOT_A, SLOT_B])
    assert status == 200, (status, body)
    assert book(app, rid, A, SLOT_A)[0] == 200, "fixture: A books X"
    assert book(app, rid, B, SLOT_B)[0] == 200, "fixture: B books Y"
    told(rw)

    status, body = renter_cancel(app, rid, A)
    assert status == 200, (status, body)
    after = states(rw, rid)
    assert after[C] == "pending", ("C was closed only by A's booking: invited again", after)
    assert after[B] == "booked", after
    open_x = rw.q("SELECT 1 FROM renter_ask_prices WHERE request_id=? AND broker_id=? AND listing_id=?"
                  " AND closed_at IS NULL", rid, B, x_b)
    assert not open_x, "B is booked: his X row stays closed"
    got = told(rw)
    assert not lines(got[B], REOPEN_VI), got[B]
    assert len(lines(got[C], REOPEN_VI)) == 1, got[C]


# ---- (e) loop ----------------------------------------------------------------------------------------------------------

def test_e_book_cancel_book_cancel_counts(app, rw):
    """R7: A books -> renter cancels A -> B books -> renter cancels B, delivering after each step.
    Expected messages: A 0 closed / 0 reopen; B 1 / 1; C 2 / 2. send_queue keeps one row per kind (UNIQUE), re-queued."""
    rid = invited(app, rw)
    seen = {uid: [] for uid in (A, B, C)}

    def step(label, call):
        status, body = call()
        assert status == 200, (label, status, body)
        for uid, texts in told(rw).items():
            seen[uid] += texts

    step("A books 15:00", lambda: book(app, rid, A, SLOT_A))
    step("renter cancels A", lambda: renter_cancel(app, rid, A))
    assert states(rw, rid)[B] == "pending", (
        "after the renter cancelled A, B must be invited again before he can book: intents %s; messages so far %s"
        % (states(rw, rid), {u: (len(lines(t, CLOSED_VI)), len(lines(t, REOPEN_VI))) for u, t in seen.items()}))
    step("B books 18:00", lambda: book(app, rid, B, SLOT_B))
    step("renter cancels B", lambda: renter_cancel(app, rid, B))
    counts = {uid: (len(lines(seen[uid], CLOSED_VI)), len(lines(seen[uid], REOPEN_VI))) for uid in (A, B, C)}
    assert counts == {A: (0, 0), B: (1, 1), C: (2, 2)}, (
        "messages (closed, reopened) per broker after book/cancel/book/cancel: %s; intents %s"
        % ({u: v for u, v in counts.items()}, states(rw, rid)))
    assert states(rw, rid) == {A: "cancelled", B: "cancelled", C: "pending"}, states(rw, rid)
    rows = queue(rw, rid, C, REOPEN_KIND)
    assert len(rows) == 1 and rows[0]["status"] == "sent", [dict(r) for r in rows]


def test_e2_quick_flip_before_sending_tells_nothing(app, rw):
    """Q1 (proposal followed): A books and the renter cancels before the sender ran. B and C's queued 'closed' is
    dropped together with the 'reopened' -> they get neither, and they are pending."""
    rid = invited(app, rw)
    assert book(app, rid, A, SLOT_A)[0] == 200
    status, body = renter_cancel(app, rid, A)
    assert status == 200, (status, body)
    after = states(rw, rid)
    assert after[B] == "pending" and after[C] == "pending", after
    got = told(rw)
    for uid in (B, C):
        assert not lines(got[uid], CLOSED_VI) and not lines(got[uid], REOPEN_VI), (uid, got[uid])


# ---- (f) photo-matched home --------------------------------------------------------------------------------------------

def test_f_photo_matched_home_reopens(app, rw):
    """R2 + kho_a1 rule 8: no shared card, two alike photos. A books, B closed; the renter cancels A -> B pending, one
    message, B books."""
    rid, _la, lb = invited_without_card(app, rw, ["pair-1", "pair-2"])
    agreed_a, agreed_b = agreed(app, rid, A), agreed(app, rid, B)
    assert confirm_at(app, rid, A, SLOT_A, agreed=agreed_a)[0] == 200, "fixture: A books"
    assert states(rw, rid)[B] == "closed", ("fixture (kho_a1 rule 8)", states(rw, rid))
    told(rw, (A, B))
    status, body = renter_cancel(app, rid, A)
    assert status == 200, (status, body)
    assert states(rw, rid)[B] == "pending", ("photo-matched home: B invited again", states(rw, rid))
    payload = json.loads(queue(rw, rid, B, REOPEN_KIND)[0]["payload"] or "{}")
    assert lb in payload.get("listing_ids", []), payload
    got = told(rw, (A, B))
    assert len(lines(got[B], REOPEN_VI)) == 1, got[B]
    status, body = confirm_at(app, rid, B, SLOT_B, agreed=agreed_b)
    assert status == 200, ("B books after the reopen", status, body)


# ---- (g) old shortlist flow ----------------------------------------------------------------------------------------------

def test_g_old_shortlist_flow_unchanged(app, rw):
    """R8 (regression guard, green before the feature): no renter_ask_prices rows (the renter ticked homes on the offers
    screen). Linh books, the renter cancels -> the other broker's invitation and shortlist do not change, no message."""
    from cb3_harness import L, T
    s = booked(app, rw, uids=(L, T), uid=L)
    assert not rw.q("SELECT 1 FROM renter_ask_prices WHERE request_id=?", s.rid), "fixture: old flow, no stock rows"
    before = (rw.intent(s.rid, T)["status"], [(r["broker_id"], r["listing_id"]) for r in rw.shortlist(s.rid)
                                               if r["broker_id"] == T])
    told(rw, (L, T))
    status, body = renter_cancel(app, s.rid, L)
    assert status == 200, (status, body)
    after = (rw.intent(s.rid, T)["status"], [(r["broker_id"], r["listing_id"]) for r in rw.shortlist(s.rid)
                                              if r["broker_id"] == T])
    assert after == before, (before, after)
    assert not rw.q("SELECT 1 FROM send_queue WHERE request_id=? AND kind IN (?,?)", s.rid, REOPEN_KIND, CLOSED_KIND)
    got = told(rw, (L, T))
    assert not lines(got[T], REOPEN_VI) and not lines(got[L], REOPEN_VI), got
