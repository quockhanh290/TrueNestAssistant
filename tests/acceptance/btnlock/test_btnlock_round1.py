"""BTNLOCK lượt 1: a second tap on an answered question repeats nothing (spec docs/specs/btnlock-2026-11-24.md).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.

Measured on main 99b09216 (rule R8): tests marked RED fail today; tests marked GUARD pass today and must keep passing.
"""
from contextlib import closing
import sqlite3

import db
import db.paste_drafts as paste_drafts
from intake import feat_intake
from db.match import add_match_response, create_match_request, get_match_response
from btnlock_harness import (ADMIN, GROUP_ID, OTHER, OWNER, Question, at, h, sends, tap_on, texts,  # noqa: F401
                             to_user, truenest_renter, with_prefix)

PROPOSER = OTHER


def _hold(uid, i):
    paste_drafts.keep_buffer(uid, uid, [f"Cho thuê căn {i}PN Hải Châu 1{i}tr/tháng LH 09051234{i:02d}"], [])


def _held(uid):
    return len(feat_intake._cancellable_held(uid))


def _rows(h, sql, args=()):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


# ---------------------------------------------------------------- P1 paste:cancelallyes

def test_p1_cancelall_yes_cancels_only_what_was_asked(h):            # RED
    _hold(OWNER, 1)
    _hold(OWNER, 2)
    ask = Question(h, OWNER)
    tap_on(h, ask, "paste:cancelall:2")
    _hold(OWNER, 3)                                                  # arrives after the question was asked
    tap_on(h, ask, "paste:cancelallyes:2")
    assert _held(OWNER) == 1, "P1: 'Có, hủy 2 tin' cancelled a post that came after the question"


def test_p1_second_tap_on_yes_cancels_nothing_more(h):               # RED
    _hold(OWNER, 1)
    ask = Question(h, OWNER)
    tap_on(h, ask, "paste:cancelall:1")
    tap_on(h, ask, "paste:cancelallyes:1")
    assert _held(OWNER) == 0, "setup: first yes did not cancel"
    _hold(OWNER, 2)
    again = tap_on(h, ask, "paste:cancelallyes:1")
    assert _held(OWNER) == 1, "P1: second tap on the same yes cancelled a new post"
    assert "Em đã hủy" not in texts(again), texts(again)


def test_p1_a_new_question_still_cancels(h):                          # GUARD
    _hold(OWNER, 1)
    first = Question(h, OWNER)
    tap_on(h, first, "paste:cancelall:1")
    tap_on(h, first, "paste:cancelallyes:1")
    _hold(OWNER, 2)
    second = Question(h, OWNER)
    tap_on(h, second, "paste:cancelall:1")
    tap_on(h, second, "paste:cancelallyes:1")
    assert _held(OWNER) == 0, "P1: a new /huy question must still cancel"


# ---------------------------------------------------------------- P2 paste:cancelkindyes

def test_p2_cancelkind_yes_twice_cancels_only_what_was_asked(h):     # RED
    _hold(OWNER, 1)
    ask = Question(h, OWNER)
    tap_on(h, ask, "paste:cancelkind:hold")
    _hold(OWNER, 2)
    tap_on(h, ask, "paste:cancelkindyes:hold")
    assert _held(OWNER) == 1, "P2: group cancel took a post that came after the question"
    _hold(OWNER, 3)
    tap_on(h, ask, "paste:cancelkindyes:hold")
    assert _held(OWNER) == 2, "P2: second tap on the same group yes cancelled again"


# ---------------------------------------------------------------- P3/P4 mresp:connect, mresp:accept

def _match(h):
    cid = db.create_client(OWNER, name="Khách P3", phone="0911000777",
                           requirements={"bedrooms": 2, "district": "Hải Châu",
                                         "min_price": 8_000_000, "max_price": 13_000_000})
    rid = create_match_request(OWNER, cid, "2PN Hải Châu 8tr-13tr")
    lid = h.listing(PROPOSER)
    add_match_response(rid, PROPOSER, listing_ids=[lid])
    return rid


def _invites(entries):
    return [e for e in sends(entries, PROPOSER)
            if any((getattr(b, "callback_data", "") or "").startswith("mresp:accept:") for b in _buttons(e))]


def _buttons(entry):
    rows = getattr(entry.get("markup"), "inline_keyboard", None) or []
    return [b for row in rows for b in row]


def test_p3_second_connect_tap_sends_no_second_invitation(h):        # RED
    rid = _match(h)
    q = Question(h, OWNER)
    first = tap_on(h, q, f"mresp:connect:{rid}:{PROPOSER}")
    assert len(_invites(first)) == 1, "setup: the first Connect sent no invitation"
    second = tap_on(h, q, f"mresp:connect:{rid}:{PROPOSER}")
    assert _invites(second) == [], "P3: a second Connect tap sent the other broker another invitation"
    assert sends(second) == [], f"P3: a second Connect tap sent messages: {texts(sends(second))}"


def test_p3_connect_again_after_decline_still_invites(h):            # GUARD
    rid = _match(h)
    tap_on(h, Question(h, OWNER), f"mresp:connect:{rid}:{PROPOSER}")
    h.tap(PROPOSER, f"mresp:decline:{rid}")
    assert get_match_response(rid, PROPOSER)["requester_consent"] == 0, "setup: decline did not reset consent"
    again = tap_on(h, Question(h, OWNER), f"mresp:connect:{rid}:{PROPOSER}")
    assert len(_invites(again)) == 1, "P3: after a decline the owner must be able to ask again"


def test_p4_second_accept_reveals_nothing_again(h):                  # GUARD
    rid = _match(h)
    tap_on(h, Question(h, OWNER), f"mresp:connect:{rid}:{PROPOSER}")
    q = Question(h, PROPOSER)
    first = tap_on(h, q, f"mresp:accept:{rid}")
    assert "Kết nối thành công" in texts(sends(first, OWNER)), "setup: accept did not reveal"
    stats = _rows(h, "SELECT * FROM match_stats") if _has_table(h, "match_stats") else None
    second = tap_on(h, q, f"mresp:accept:{rid}")
    assert sends(second) == [], f"P4: second accept sent messages: {texts(sends(second))}"
    if stats is not None:
        assert _rows(h, "SELECT * FROM match_stats") == stats, "P4: second accept changed match stats"


def _has_table(h, name):
    return bool(_rows(h, "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,)))


# ---------------------------------------------------------------- P5 client:broadcast

def test_p5_second_broadcast_tap_posts_nothing_again(h):              # GUARD
    cid = h.client(name="Khách P5", district="Hải Châu")
    q = Question(h, OWNER)
    first = tap_on(h, q, f"client:broadcast:{cid}")
    assert len(sends(first, GROUP_ID)) == 1, f"setup: no group post: {texts(first)}"
    n_requests = len(_rows(h, "SELECT id FROM match_requests WHERE client_id = ?", (cid,)))
    second = tap_on(h, q, f"client:broadcast:{cid}")
    assert sends(second) == [], f"P5: second tap sent: {texts(sends(second))}"
    assert len(_rows(h, "SELECT id FROM match_requests WHERE client_id = ?", (cid,))) == n_requests


# ---------------------------------------------------------------- P6 dov:y

def test_p6_second_happened_tap_does_not_ask_the_homes_again(h):     # RED
    lid1, lid2 = h.listing(building_name="Toà Một"), h.listing(building_name="Toà Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    h.clock.set(at(12, 7))
    q = Question(h, OWNER)
    first = tap_on(h, q, "dov:y:" + tn["viewing_id"])
    assert len(with_prefix(first, "dol:")) == 2, "setup: no per-home questions"
    second = tap_on(h, q, "dov:y:" + tn["viewing_id"])
    assert with_prefix(second, "dol:") == [], "P6: second 'Có, đã xem' asked every home again"
    assert sends(second) == [], f"P6: second tap sent: {texts(sends(second))}"


# ---------------------------------------------------------------- P7/P8 deal:delok, deal:st

def _deal(h):
    from listings import write_core
    cid = h.client(name="Khách P7")
    lid = h.listing()
    result = write_core.record_deal(OWNER, client_id=cid, listing_id=lid, commission_vnd=10_000_000)
    assert result.get("ok"), f"setup: record_deal refused: {result!r}"
    return result["deal_id"], cid


def test_p7_second_delete_tap_tells_admin_nothing_again(h):          # GUARD
    deal_id, _ = _deal(h)
    q = Question(h, OWNER)
    first = tap_on(h, q, f"deal:delok:{deal_id}")
    assert len(sends(first, ADMIN)) == 1, f"setup: admin not told: {texts(first)}"
    audit = len(db.audit_for_admin(0, OWNER))
    second = tap_on(h, q, f"deal:delok:{deal_id}")
    assert sends(second) == [], f"P7: second delete tap sent: {texts(sends(second))}"
    assert len(db.audit_for_admin(0, OWNER)) == audit, "P7: second delete tap wrote another audit row"


def test_p8_old_status_button_does_not_overwrite_the_client(h):      # RED
    deal_id, cid = _deal(h)
    assert db.get_client(cid, broker_id=OWNER)["status"] == "rented", "setup: deal did not close the client"
    q = Question(h, OWNER)
    first = tap_on(h, q, f"deal:delok:{deal_id}")
    assert any(f"deal:st:{cid}:negotiating" == c for e in first for c in _datas(e)), "setup: no status question"
    tap_on(h, q, f"deal:st:{cid}:negotiating")
    # Measured 24/11: client ids are "cli:<hex>", so q.data.split(":", 3) (feat_deals.py:326) reads the wrong id
    # and the button never worked at all.
    assert db.get_client(cid, broker_id=OWNER)["status"] == "negotiating", \
        "P8: the first answer did not change the client (client id holds ':')"
    tap_on(h, q, f"deal:st:{cid}:deposited")
    assert db.get_client(cid, broker_id=OWNER)["status"] == "negotiating", \
        "P8: a second answer to the same status question overwrote the client"


def _datas(entry):
    return [getattr(b, "callback_data", "") or "" for b in _buttons(entry)]


# ---------------------------------------------------------------- P9 send2client:chose / nochoice

def _followup(h):
    from db import send_rules
    cid = h.client(name="Khách P9")
    lid1, lid2 = h.listing(building_name="Toà A"), h.listing(building_name="Toà B")
    send_rules.record_sent_to_client(OWNER, cid, [lid1, lid2], source="bot")
    q = Question(h, OWNER)
    shown = tap_on(h, q, f"send2client:followup:{cid}")
    datas = [c for e in shown for c in _datas(e)]
    assert f"send2client:chose:{lid1}" in datas, f"setup: followup screen: {datas}"
    return cid, lid1, lid2, q


def _choice(cid):
    import json
    raw = db.get_client(cid, broker_id=OWNER).get("client_choice") or ""
    return (json.loads(raw) if isinstance(raw, str) and raw else raw or {}).get("id")


def _notes(cid):
    return str(db.get_client(cid, broker_id=OWNER).get("notes") or "")


def test_p9_answer_then_other_listing_keeps_the_first_choice(h):    # RED
    cid, lid1, lid2, q = _followup(h)
    tap_on(h, q, f"send2client:chose:{lid1}")
    assert _choice(cid) == lid1
    tap_on(h, q, f"send2client:chose:{lid2}")
    assert _choice(cid) == lid1, "P9: a second answer on the same followup changed the client's choice"


def test_p9_answer_then_nochoice_adds_no_note(h):                    # RED
    cid, lid1, _lid2, q = _followup(h)
    tap_on(h, q, f"send2client:chose:{lid1}")
    tap_on(h, q, "send2client:nochoice")
    assert "không ưng căn nào" not in _notes(cid), "P9: 'Khách không ưng căn nào' after the client chose"


def test_p9_nochoice_twice_writes_one_note(h):                       # GUARD
    cid, _lid1, _lid2, q = _followup(h)
    tap_on(h, q, "send2client:nochoice")
    tap_on(h, q, "send2client:nochoice")
    assert _notes(cid).count("không ưng căn nào") == 1, _notes(cid)


def test_p9_reopened_followup_is_a_new_question(h):                  # GUARD
    cid, lid1, lid2, q = _followup(h)
    tap_on(h, q, f"send2client:chose:{lid1}")
    again = Question(h, OWNER)
    tap_on(h, again, f"send2client:followup:{cid}")
    tap_on(h, again, f"send2client:chose:{lid2}")
    assert _choice(cid) == lid2, "P9: reopening the followup screen must allow a new answer"


# ---------------------------------------------------------------- P10 delconfirm (listing), client:delconfirm

def test_p10_second_listing_delete_tap_writes_nothing(h):            # GUARD
    lid = h.listing()
    q = Question(h, OWNER)
    first = tap_on(h, q, f"delconfirm:{lid}:0:a")
    assert db.get_listing(lid)["status"] == "deleted", f"setup: not deleted: {texts(first)}"
    before = db.get_listing(lid)
    second = tap_on(h, q, f"delconfirm:{lid}:0:a")
    assert sends(second) == []
    assert db.get_listing(lid) == before, "P10: second delete tap changed the listing row"


def test_p10_second_client_delete_tap_writes_nothing(h):             # GUARD
    cid = h.client(name="Khách P10")
    q = Question(h, OWNER)
    tap_on(h, q, f"client:delconfirm:{cid}")
    before = db.get_client(cid, broker_id=OWNER)
    assert before["status"] == "cancelled"
    h.clock.advance(60)
    second = tap_on(h, q, f"client:delconfirm:{cid}")
    assert sends(second) == []
    assert db.get_client(cid, broker_id=OWNER) == before, "P10: second client delete tap wrote the row again"
