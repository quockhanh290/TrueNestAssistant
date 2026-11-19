"""XBROKER2 round 2C acceptance: the poster's shortlist -> compare -> confirm -> open contact,
"Đã thuê" on open proposals from every rented path (2D), and the three small fixes.

Spec: handoff-2026-11-17/xbroker2-spec.md (5, 6, 9, 9b), xbroker2-dupupdate2-decisions.md (A, F).
Real paths: web = the real webapp/server.py Handler; bot = the harness' callback taps and the outbox
poller (feat_match.process_outbox_notifications); db = the shared functions. Fresh temporary SQLite per
test (gb_harness). Run through pytest only.
"""
import json
import pathlib
import re
import sqlite3
import sys
import time
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import listing_rules, xbroker_confirm as xc  # noqa: E402

MG = 7821
MG2 = 7822
ROOT = HERE.parents[2]
HOUSE = "Số 12 Võ Nguyên Giáp"
STREET = "Võ Nguyên Giáp"
UNIT = "A1205"
PHONE_A, PHONE_B = "0911222333", "0944555666"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")
    real = db.match.settings.get

    def relaxed(key, path=None):
        if key == "BROADCAST_COOLDOWN_HOURS":
            return 0
        if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT"):
            return 99
        return real(key, path)
    monkeypatch.setattr(db.match.settings, "get", relaxed)
    harness.broker(MG)
    harness.broker(MG2)
    db.update_broker(MG, phone=PHONE_A)
    db.update_broker(MG2, phone=PHONE_B)
    yield harness
    harness.close()


def post(h, uid=OWNER, **req):
    cid = h.client(uid, **req)
    res = db.post_xbroker_request(uid, cid, "web")
    assert res["ok"], res
    return cid, res["request_id"]


def propose(h, mg, rid, ids, ans="available"):
    body = {"listing_ids": ids}
    if ans == "available":
        body["availability"] = {x: "available" for x in ids}
    elif ans:
        body["availability"] = ans
    return h.web("POST", f"/api/propose/{rid}", body, uid=mg)


def mylisting(h, uid, **over):
    return h.listing(uid=uid, street=HOUSE, unit_number=UNIT, **over)


@pytest.fixture
def board(h):
    """Request with 2 listings from MG (A) and 1 from MG2 (B)."""
    a1, a2, b1 = mylisting(h, MG), mylisting(h, MG), mylisting(h, MG2)
    cid, rid = post(h)
    assert propose(h, MG, rid, [a1, a2])[0] == 200
    assert propose(h, MG2, rid, [b1])[0] == 200
    return {"cid": cid, "rid": rid, "a1": a1, "a2": a2, "b1": b1}


def get_board(h, rid, uid=OWNER):
    status, d = h.web("GET", f"/api/xbroker/{rid}/board", uid=uid)
    return status, d


def act(h, rid, what, body, uid=OWNER):
    return h.web("POST", f"/api/xbroker/{rid}/{what}", body, uid=uid)


def items(d):
    return {i["id"]: i for i in d["items"]}


def events(h, rid):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in conn.execute(
                "SELECT * FROM match_contact_events WHERE request_id = ? ORDER BY id", (rid,))]
        except sqlite3.OperationalError:          # nothing confirmed yet: the table is not even created
            return []


# ------------------------------------------------ (1) privacy: street + area only before confirm
def test_board_hides_house_number_names_and_phones_before_confirm(h, board):
    status, d = get_board(h, board["rid"])
    assert status == 200 and len(d["items"]) == 3 and d["contacts"] == []
    raw = json.dumps(d, ensure_ascii=False)
    for secret in (HOUSE, "12 Võ", UNIT, PHONE_A, PHONE_B, f"user{MG}", f"user{MG2}", f"User {MG}"):
        assert secret not in raw, secret
    it = items(d)[board["a1"]]
    assert it["street"] == STREET and it["district"] and it["contact_open"] is False
    assert {i["label"] for i in d["items"]} == {"A", "B"}


def test_mask_street_strips_only_the_house_number():
    assert xc.mask_street("Số 12 Võ Nguyên Giáp") == "Võ Nguyên Giáp"
    assert xc.mask_street("12/3 Nguyễn Xuân Khoát") == "Nguyễn Xuân Khoát"
    assert xc.mask_street("8, Khuê Mỹ Đông 3") == "Khuê Mỹ Đông 3"
    assert xc.mask_street("30 Tháng 4") == "30 Tháng 4"          # a street NAME, not a house number
    assert xc.mask_street("Võ Nguyên Giáp") == "Võ Nguyên Giáp"
    assert xc.mask_street(None) == ""


def test_only_the_poster_can_open_the_board(h, board):
    assert get_board(h, board["rid"], uid=MG)[0] == 404          # a proposing broker is not the poster
    assert get_board(h, board["rid"], uid=MG2)[0] == 404
    assert act(h, board["rid"], "confirm", {"proposed_ids": [board["a1"]]}, uid=MG)[0] == 404
    assert events(h, board["rid"]) == []


# ------------------------------------------------ (2) shortlist / skip
def test_shortlist_and_skip_toggle_each_other(h, board):
    rid, a1 = board["rid"], board["a1"]
    assert act(h, rid, "shortlist", {"proposed_id": a1})[0] == 200
    assert items(get_board(h, rid)[1])[a1]["shortlisted"]
    assert act(h, rid, "skip", {"proposed_id": a1})[0] == 200          # skip removes the shortlist mark
    it = items(get_board(h, rid)[1])[a1]
    assert it["skipped"] and not it["shortlisted"]
    assert a1 not in db.xbroker_confirm._marked("xbroker_shortlist", rid)   # the mark is really gone, not just hidden
    assert act(h, rid, "shortlist", {"proposed_id": a1})[0] == 200     # shortlist removes the skip
    it = items(get_board(h, rid)[1])[a1]
    assert it["shortlisted"] and not it["skipped"]
    assert act(h, rid, "shortlist", {"proposed_id": a1, "on": False})[0] == 200
    assert not items(get_board(h, rid)[1])[a1]["shortlisted"]


def test_a_listing_not_proposed_cannot_be_shortlisted(h, board):
    other = mylisting(h, MG)
    status, d = act(h, board["rid"], "shortlist", {"proposed_id": other})
    assert status == 409 and d["kind"] == "not_proposed"


# ------------------------------------------------ (3) confirm: many listings, contact per broker
def test_confirm_many_listings_opens_both_brokers_and_reveals_the_house_number(h, board):
    rid = board["rid"]
    status, d = act(h, rid, "confirm", {"proposed_ids": [board["a1"], board["b1"]]})
    assert status == 200 and sorted(d["responders"]) == [MG, MG2]
    ev = events(h, rid)
    assert {e["responder_id"] for e in ev} == {MG, MG2} and len(ev) == 2
    assert all(e["owner_id"] == OWNER and e["opened_at"] for e in ev)
    _s, b = get_board(h, rid)
    raw = json.dumps(b, ensure_ascii=False)
    assert PHONE_A in raw and PHONE_B in raw and f"user{MG}" in raw
    assert {c["label"] for c in b["contacts"]} == {"A", "B"}
    assert b["request"]["state"] == "open"                              # still open after confirming
    it = items(b)
    assert it[board["a1"]]["street"] == STREET and "unit_number" not in it[board["a1"]]    # XB2NOADDR
    assert it[board["a1"]]["contact_open"] and it[board["b1"]]["contact_open"]            # the phone, only
    assert it[board["a1"]]["confirmed"] and it[board["b1"]]["confirmed"]
    assert HOUSE not in raw and "12 Võ" not in raw and UNIT not in raw


def test_confirming_one_listing_opens_that_listing_only_not_the_brokers_other_ones(h, board):
    """Khanh 18/11 popup (replaces "opens the whole broker"): the broker's phone opens with the
    first confirmed listing, the house number + unit open per confirmed listing only."""
    rid = board["rid"]
    assert act(h, rid, "confirm", {"proposed_ids": [board["a1"]]})[0] == 200
    it = items(get_board(h, rid)[1])
    assert it[board["a1"]]["confirmed"] and not it[board["a2"]]["confirmed"]
    assert it[board["a1"]]["street"] == STREET and "unit_number" not in it[board["a1"]]    # XB2NOADDR
    assert it[board["a1"]]["contact_open"]
    assert it[board["a2"]]["street"] == STREET and not it[board["a2"]]["contact_open"]   # same broker, not confirmed
    assert "unit_number" not in it[board["a2"]]
    assert it[board["b1"]]["street"] == STREET and not it[board["b1"]]["contact_open"]   # MG B still hidden
    assert [e["responder_id"] for e in events(h, rid)] == [MG]
    raw = json.dumps(get_board(h, rid)[1], ensure_ascii=False)
    assert PHONE_B not in raw and f"user{MG2}" not in raw


def test_unconfirmed_listing_of_a_confirmed_broker_leaks_no_house_number_anywhere(h, board):
    """JSON board, bot DMs and outbox rows: the second listing of broker A stays street-only
    while the first one is confirmed (and gets rented, which queues a line to the poster)."""
    rid, a1, a2 = board["rid"], board["a1"], board["a2"]
    assert act(h, rid, "confirm", {"proposed_ids": [a1]})[0] == 200
    h.flush_outbox()
    db.set_listing_status(a2, "rented")                 # unconfirmed + rented: the poster gets a line
    _s, b = get_board(h, rid)
    mine = json.dumps(items(b)[a2], ensure_ascii=False)
    assert "12 Võ" not in mine and UNIT not in mine
    assert PHONE_A in json.dumps(b["contacts"], ensure_ascii=False)       # the phone is open
    rows = json.dumps([r for r in h.outbox_rows() if r.get("request_id") == rid], ensure_ascii=False)
    sent = " ".join(sent_to(h.flush_outbox(), OWNER))
    assert "đã thuê" in sent                                              # the line exists ...
    for blob in (sent, rows):                                             # ... without the number
        assert UNIT not in blob, blob
        assert "12 Võ" not in blob, blob


def test_confirmed_listing_never_shows_house_number_or_unit_anywhere_the_poster_looks(h, board):
    """XB2NOADDR (Khanh 18/11 popup): confirming opens the PHONE of the broker who posted the
    listing, never the house number / unit of another broker's listing: board JSON, the bot DM
    to the poster (summary list, "đã thuê" line), every outbox row bound for the poster."""
    rid, a1, a2 = board["rid"], board["a1"], board["a2"]
    assert act(h, rid, "confirm", {"proposed_ids": [a1, a2]})[0] == 200
    _s, b = get_board(h, rid)
    raw = json.dumps(b, ensure_ascii=False)
    assert PHONE_A in raw and b["contacts"]                               # the phone is open
    assert "12 Võ" not in raw and UNIT not in raw and "unit_number" not in raw
    assert items(b)[a1]["street"] == STREET and items(b)[a1]["district"]   # street name + area stay
    # the poster's bot summary (the list the bot sends when responders answered)
    from broker_clients import feat_match
    req = db.get_match_request(rid)
    text, _kb = feat_match._responses_text_kb(req, db.list_responses(rid))
    assert text and "12 Võ" not in text and UNIT not in text, text
    # every outbox row + the sent texts that go to the poster
    db.set_listing_status(a1, "rented")
    sent = " ".join(sent_to(h.flush_outbox(), OWNER))
    rows = [r for r in h.outbox_rows() if str(r.get("payload") or "").find(str(OWNER)) >= 0]
    for blob in (sent, json.dumps(rows, ensure_ascii=False)):
        assert "12 Võ" not in blob and UNIT not in blob, blob


def test_repeat_confirm_writes_no_new_row_and_a_later_listing_widens_the_same_row(h, board):
    rid = board["rid"]
    for _ in range(2):
        assert act(h, rid, "confirm", {"proposed_ids": [board["a1"]]})[0] == 200
    assert len(events(h, rid)) == 1
    assert act(h, rid, "confirm", {"proposed_ids": [board["a2"]]})[0] == 200
    ev = events(h, rid)
    assert len(ev) == 1 and json.loads(ev[0]["listing_ids_json"]) == [board["a1"], board["a2"]]


def test_confirm_needs_a_selection_and_a_proposed_listing(h, board):
    rid = board["rid"]
    assert act(h, rid, "confirm", {"proposed_ids": []})[1]["kind"] == "nothing_selected"
    status, d = act(h, rid, "confirm", {"proposed_ids": [board["a1"], mylisting(h, MG)]})
    assert status == 409 and d["kind"] == "not_proposed" and events(h, rid) == []     # all or nothing


def test_confirmed_listing_cannot_be_skipped_or_unshortlisted(h, board):
    rid, a1 = board["rid"], board["a1"]
    assert act(h, rid, "confirm", {"proposed_ids": [a1]})[0] == 200
    assert act(h, rid, "skip", {"proposed_id": a1})[1]["kind"] == "already_confirmed"
    assert act(h, rid, "shortlist", {"proposed_id": a1, "on": False})[1]["kind"] == "already_confirmed"
    assert items(get_board(h, rid)[1])[a1]["confirmed"]


def test_closed_request_is_read_only(h, board):
    rid = board["rid"]
    assert act(h, rid, "close", {})[0] == 200
    status, d = get_board(h, rid)
    assert status == 200 and d["request"]["state"] == "closed" and d["can_act"] is False
    assert act(h, rid, "confirm", {"proposed_ids": [board["a1"]]})[1]["kind"] == "closed"
    assert act(h, rid, "shortlist", {"proposed_id": board["a1"]})[1]["kind"] == "closed"


def test_request_older_than_7_days_is_read_only(h, board):
    rid = board["rid"]
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?", (time.time() - 8 * 86400, rid))
        conn.commit()
    assert act(h, rid, "confirm", {"proposed_ids": [board["a1"]]})[1]["kind"] == "expired"
    assert get_board(h, rid)[1]["request"]["state"] == "expired"


# ------------------------------------------------ (4) a confirmed listing cannot be withdrawn
def test_confirmed_listing_cannot_be_withdrawn_but_an_unconfirmed_one_can(h, board):
    rid, a1, a2 = board["rid"], board["a1"], board["a2"]
    assert act(h, rid, "confirm", {"proposed_ids": [a1]})[0] == 200
    status, d = propose(h, MG, rid, [a2])                               # drops the confirmed a1
    assert status == 409 and d["kind"] == "confirmed_locked"
    assert sorted(db.get_propose_response(rid, MG)["listing_ids"]) == sorted([a1, a2])
    assert db.xbroker.proposal_refusal(rid, MG, [a2])["reason"] == "confirmed_locked"
    assert propose(h, MG, rid, [a1])[0] == 200                          # drops only the unconfirmed a2
    assert db.get_propose_response(rid, MG)["listing_ids"] == [a1]
    assert a2 not in items(get_board(h, rid)[1])
    assert db.save_propose_response(rid, MG, [], {}) is False           # the one writer refuses too


def test_withdrawn_listing_cannot_be_confirmed(h, board):
    rid = board["rid"]
    assert propose(h, MG, rid, [board["a1"]])[0] == 200                 # a2 withdrawn
    status, d = act(h, rid, "confirm", {"proposed_ids": [board["a2"]]})
    assert status == 409 and d["kind"] == "not_proposed"


# ------------------------------------------------ (5) notifications
def sent_to(entries, chat):
    return [e["text"] for e in entries if e["chat_id"] == chat and e["text"]]


def test_confirm_tells_each_broker_once_with_the_posters_contact(h, board):
    rid = board["rid"]
    db.update_broker(OWNER, phone="0977000111")
    assert act(h, rid, "confirm", {"proposed_ids": [board["a1"], board["a2"], board["b1"]]})[0] == 200
    assert len(h.outbox_rows("xbroker_notice")) == 2                    # one per broker, not per listing
    out = h.flush_outbox()
    ta, tb = sent_to(out, MG), sent_to(out, MG2)
    assert len(ta) == 1 and len(tb) == 1 and "xác nhận" in ta[0] and "0977000111" in ta[0]
    assert act(h, rid, "confirm", {"proposed_ids": [board["a1"], board["a2"], board["b1"]]})[0] == 200
    assert len(h.outbox_rows("xbroker_notice")) == 2                    # a repeat confirm sends nothing
    assert not sent_to(h.flush_outbox(), MG)


# ------------------------------------------------ (6) 2D: rented on every path
def _deal(h, lid):
    db.create_deal(MG, client_name="Khach", listing_id=lid, commission_vnd=5_000_000)


RENTED_PATHS = {
    "set_listing_status": lambda h, lid: db.set_listing_status(lid, "rented"),
    "change_listing_status": lambda h, lid: listing_rules.change_listing_status(MG, lid, "rented", source="bot"),
    "web_put_status": lambda h, lid: h.web("PUT", f"/api/listing/{lid}/status", {"status": "rented"}, uid=MG),
    "web_refresh_rented": lambda h, lid: h.web("POST", f"/api/listing/{lid}/refresh", {"status": "rented"}, uid=MG),
    "bot_qrented": lambda h, lid: h.tap(MG, f"qrented:{lid}"),
    "bot_setstatus": lambda h, lid: h.tap(MG, f"setstatus:{lid}:rented:0:all"),
    "deal_close": _deal,
}


@pytest.mark.parametrize("path", sorted(RENTED_PATHS))
def test_every_rented_path_marks_open_proposals_rented_at_once(h, path):
    lid, other = mylisting(h, MG), mylisting(h, MG)
    _c1, r1 = post(h, name="Khach Mot")
    _c2, r2 = post(h, name="Khach Hai")
    for rid in (r1, r2):
        assert propose(h, MG, rid, [lid, other])[0] == 200
        assert act(h, rid, "shortlist", {"proposed_id": lid})[0] == 200
    RENTED_PATHS[path](h, lid)
    assert db.get_listing(lid)["status"] == "rented", path
    for rid in (r1, r2):
        it = items(get_board(h, rid)[1])
        assert it[lid]["rented"] is True and it[lid]["shortlisted"] is False
        assert it[other]["rented"] is False                              # only that listing
        assert act(h, rid, "shortlist", {"proposed_id": lid})[1]["kind"] == "listing_rented"
        status, d = act(h, rid, "confirm", {"proposed_ids": [lid]})
        assert status == 409 and d["kind"] == "listing_rented" and d["listing_ids"] == [lid]
        assert events(h, rid) == []
        # the one still free can be confirmed
        assert act(h, rid, "confirm", {"proposed_ids": [other]})[0] == 200
    texts = sent_to(h.flush_outbox(), OWNER)
    assert len([t for t in texts if "đã thuê" in t]) == 2                # one line per request, no spam


def test_reopening_a_rented_listing_removes_the_label(h, board):
    rid, a1 = board["rid"], board["a1"]
    db.set_listing_status(a1, "rented")
    assert items(get_board(h, rid)[1])[a1]["rented"]
    db.set_listing_status(a1, "submitted")
    assert items(get_board(h, rid)[1])[a1]["rented"] is False
    assert act(h, rid, "shortlist", {"proposed_id": a1})[0] == 200


def test_rented_after_confirm_keeps_the_contact_and_sends_no_line(h, board):
    rid, a1 = board["rid"], board["a1"]
    assert act(h, rid, "confirm", {"proposed_ids": [a1]})[0] == 200
    h.flush_outbox()
    db.set_listing_status(a1, "rented")
    it = items(get_board(h, rid)[1])[a1]
    assert it["rented"] and it["confirmed"] and it["street"] == STREET and "unit_number" not in it
    assert len(events(h, rid)) == 1
    assert not [t for t in sent_to(h.flush_outbox(), OWNER) if "đã thuê" in t]


def test_rented_listing_in_a_closed_request_sends_nothing(h, board):
    rid = board["rid"]
    act(h, rid, "close", {})
    h.flush_outbox()
    db.set_listing_status(board["a1"], "rented")
    assert not [t for t in sent_to(h.flush_outbox(), OWNER) if "đã thuê" in t]


def test_every_write_of_listing_status_goes_through_set_listing_status():
    """The hook lives in db.set_listing_status; no other code may UPDATE tg_listings.status."""
    allowed = {"db/listings.py"}
    pattern = re.compile(r"UPDATE\s+tg_listings\s+SET[^\"']*?\bstatus\b", re.I | re.S)
    hits = set()
    # only this repo's own files: a nested checkout (own .git, e.g. an old clone) is not ours
    for path in ROOT.rglob("*.py"):
        if any((d / ".git").exists() for d in path.parents if d != ROOT and ROOT in d.parents):
            continue
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("tests/", ".coord/", ".claude/", "scripts/", "UI/", "docs/")):
            continue
        if pattern.search(path.read_text("utf-8", "replace")) and rel not in allowed:
            hits.add(rel)
    assert not hits, hits


# ------------------------------------------------ (7) 3a: the "request closed" line really goes out
def test_client_cancel_sends_the_closed_line_to_every_proposing_broker(h, board):
    db.client_rules.cancel_client(OWNER, board["cid"])
    out = h.flush_outbox()
    for mg in (MG, MG2):
        lines = [t for t in sent_to(out, mg) if "đã đóng" in t]
        assert len(lines) == 1, (mg, sent_to(out, mg))
    assert not [t for t in sent_to(h.flush_outbox(), MG) if "đã đóng" in t]      # claimed once


def test_owner_close_sends_the_closed_line_once(h, board):
    assert act(h, board["rid"], "close", {})[0] == 200
    out = h.flush_outbox()
    assert len([t for t in sent_to(out, MG) if "đã đóng" in t]) == 1
    assert len([t for t in sent_to(out, MG2) if "đã đóng" in t]) == 1


# ------------------------------------------------ (8) 3b: the send flow does not feed the old speed window
def test_send_flow_claims_are_logged_but_do_not_count_into_the_old_speed_window(h):
    ids = [mylisting(h, MG) for _ in range(3)]
    for _ in range(2):                                                    # 6 "còn trống" claims in the send flow
        _c, rid = post(h)
        assert propose(h, MG, rid, ids)[0] == 200
    with closing(sqlite3.connect(h.db_path)) as conn:
        logged = conn.execute("SELECT COUNT(*) FROM listing_refresh_log WHERE broker_id = ?", (MG,)).fetchone()[0]
    assert logged == 6                                                    # still audited (false-claim penalty)
    assert db.count_recent_refreshes(MG) == 0
    assert db.check_refresh_velocity(MG) is False
    warned = [listing_rules.refresh_listing(MG, ids[i % 3], "available", source="webapp")["velocity_warning"]
              for i in range(6)]
    assert warned == [False] * 5 + [True]                                 # the old flow still warns at >= 5 before


# ------------------------------------------------ (9) 3c: sentence case
def test_empty_proposal_screen_starts_with_a_capital():
    src = (ROOT / "webapp/static/v2/pages-more.js").read_text("utf-8")
    assert "UI.address()} chưa có căn nào khớp" not in src
    assert "toUpperCase() + UI.address().slice(1)} chưa có căn nào khớp" in src


# ------------------------------------------------ (4) entry points: the bot button and the client link
def test_new_response_notice_opens_the_board_for_a_cross_broker_request():
    src = (ROOT / "broker_clients" / "feat_match.py").read_text("utf-8")
    assert 'webapp_url(f"/xbroker/board/{r[' in src and "Xem đề xuất" in src


def test_entry_links_and_route_exist_in_the_mini_app():
    v2 = ROOT / "webapp" / "static" / "v2"
    for name in ("pages-lists.js", "pages-more.js"):
        assert "/v2/xbroker/board/" in (v2 / name).read_text("utf-8"), name
    board = (v2 / "pages-board.js").read_text("utf-8")
    assert "'/xbroker/board/:id'" in board or '"/xbroker/board/:id"' in board
    assert "fetch(" not in board and not re.search(r"#[0-9a-fA-F]{3,6}", board)


def test_board_says_the_request_is_closed_even_after_a_contact_was_opened(h, board):
    """L1 (XB2WALK 18/11): with a confirmed listing, a closed request showed no status line."""
    rid = board["rid"]
    assert act(h, rid, "confirm", {"proposed_ids": [board["a1"]]})[0] == 200
    html = h.run_page("/xbroker/board/:id", {"id": rid}, [])["snapshots"][-1]["html"]
    assert "số nhà không hiện" in html and "chỉ xem được" not in html
    assert act(h, rid, "close", {})[0] == 200
    html = h.run_page("/xbroker/board/:id", {"id": rid}, [])["snapshots"][-1]["html"]
    assert "Yêu cầu đã đóng, chỉ xem được" in html
