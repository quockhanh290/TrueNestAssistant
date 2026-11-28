"""UX-BROKER-REST wave 2: items 8b, 12, 14, 22a (spec .coord/ux-broker-rest/spec.md).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.
RED = fails on main 01afd585 for the reason in the assert message; GUARD = passes today and must keep passing.
Wave 2 touches feat_viewings.py / feat_deals.py / feat_clients.py: handed to Codex only after ux-broker-flow merged.
"""
import db
from db import listing_rules
from ubr_harness import (OWNER, Question, at, buttons, cbs, edits, h, label_of, new_msgs, plain, rows,  # noqa: F401
                         tap_on, texts)

SAT = "20261114"            # the fake clock starts Tuesday 10/11/2026 08:00 Vietnam time


def _lan(h, **req):
    return h.client(OWNER, name="chị Lan", gender="female", **req)


def _name(lid):
    return listing_rules.listing_display_name(db.get_listing(lid)["parsed"])


def _viewings(h):
    return rows(h, "SELECT * FROM viewings WHERE broker_id = ? ORDER BY created_at", (OWNER,))


# ---------------------------------------------------------------- item 8b

def test_i8b_match_hits_screen_offers_the_cross_broker_post(h):           # RED
    cid = _lan(h)
    h.listing(OWNER)
    screen = h.tap(OWNER, f"client:match:{cid}")
    assert any(c.startswith("client:send:") or c.startswith("send2client:") for e in screen for c in cbs(e)), \
        f"setup: no match hits screen: {texts(screen)}"
    assert any(c == f"client:xpost:{cid}" for e in screen for c in cbs(e)), \
        f"item 8b: the match screen with hits has no 📣 Đăng tìm liên môi giới: {[cbs(e) for e in screen]}"
    assert all(len(buttons(e)) <= 6 for e in screen)


def test_i8b_web_entry_matches_the_bot_when_a_listing_fits(h):            # RED
    """Bot = web: the bot hits screen offers client:xpost, so the mini app payloads carry the entry too."""
    from db import send_rules, xbroker
    cid = _lan(h)
    h.listing(OWNER)
    assert db.get_client(cid) is not None
    opts = send_rules.send_listing_options(OWNER, cid)
    assert opts.get("ok") and opts.get("matched_count"), f"setup: no fitting listing: {opts.get('matched_count')}"
    assert opts.get("xbroker") == {"open_request_id": None},         f"item 8b: web match payload hides the entry while the bot shows it: {opts.get('xbroker')}"
    assert xbroker.entry_for_client(OWNER, cid) == opts["xbroker"]


# ---------------------------------------------------------------- item 12

def test_i12_schedule_from_listing_in_four_taps_with_time_and_buttons(h):  # RED
    cid = _lan(h)
    lid = h.listing(OWNER)
    h.tap(OWNER, f"vw:lc:{lid}")                                            # 1 Đặt lịch on the listing
    h.tap(OWNER, f"vw:cc:{cid}")                                            # 2 client
    h.tap(OWNER, f"vw:date:{SAT}")                                          # 3 date
    out = h.tap(OWNER, "vw:time:1400")                                      # 4 time
    vs = _viewings(h)
    assert len(vs) == 1, f"item 12: the 4th tap did not save the viewing (listing picker again?): {texts(out)}"
    vid = vs[0]["id"]
    screen = edits(out)[-1]
    assert plain(screen["text"]) == f"Đã đặt lịch xem ✓ Thứ 7 14:00, chị Lan, căn {_name(lid)}", screen["text"]
    first = [b for b in (screen["markup"].inline_keyboard[0])]
    assert [(b.text, b.callback_data) for b in first] == [
        ("🕙 Đổi giờ", f"vw:del:rs:{vid}"), ("❌ Hủy lịch", f"vw:del:{vid}")], first


def test_i12_schedule_from_client_says_the_same(h):                       # RED
    cid = _lan(h)
    lid = h.listing(OWNER)
    h.tap(OWNER, f"vw:c:{cid}")
    h.tap(OWNER, f"vw:lpick:toggle:{lid}")
    h.tap(OWNER, f"vw:date:{SAT}")
    out = h.tap(OWNER, "vw:time:1400")
    assert len(_viewings(h)) == 1, f"setup: client path did not save: {texts(out)}"
    assert plain(edits(out)[-1]["text"]) == f"Đã đặt lịch xem ✓ Thứ 7 14:00, chị Lan, căn {_name(lid)}"


# ---------------------------------------------------------------- item 14

def test_i14_saving_a_deal_is_one_message_plus_the_fee(h):               # RED
    from account import feat_payment
    cid = _lan(h)
    lid = h.listing(OWNER)
    h.tap(OWNER, f"deal:mc:{cid}")
    h.tap(OWNER, f"deal:ml:{lid}")
    out = h.text(OWNER, "15tr")
    msgs = [plain(e.get("text")) for e in new_msgs(out, OWNER)]
    deal = rows(h, "SELECT * FROM deals WHERE broker_id = ?", (OWNER,))
    assert len(deal) == 1, f"setup: deal not saved: {msgs}"
    fee = [m for m in msgs if m == plain(feat_payment.payment_instructions_text(db.get_deal(deal[0]["id"])))]
    rest = [m for m in msgs if m not in fee]
    assert rest == [f"Đã lưu giao dịch chị Lan: hoa hồng 15tr 🎉 Căn {_name(lid)} đã chuyển sang Đã cho thuê."], rest
    assert len(fee) == (1 if feat_payment.fee_is_shown_for_deal(db.get_deal(deal[0]["id"])) else 0)


# ---------------------------------------------------------------- item 22a

def _booked(h):
    cid = _lan(h)
    lid = h.listing(OWNER)
    vid = h.viewing(cid, lid, at=at(14, 0, plus_days=4), client_name="chị Lan")
    return vid


def test_i22a_cancel_viewing_asks_first(h):                              # RED
    vid = _booked(h)
    out = tap_on(h, Question(h, OWNER), f"vw:del:{vid}")
    assert db.get_viewing(vid)["status"] != "cancelled", "item 22: viewing cancelled with one tap"
    screen = edits(out)[-1]
    assert plain(screen["text"]) == "Hủy lịch xem chị Lan 14:00 thứ 7?", screen["text"]
    assert label_of(screen, f"vw:del:ok:{vid}") == "Hủy lịch"
    assert label_of(screen, f"vw:card:{vid}") == "Giữ lại"


def test_i22a_yes_cancels_once_and_locks(h):                             # RED
    vid = _booked(h)
    q = Question(h, OWNER)
    out = tap_on(h, q, f"vw:del:ok:{vid}")
    assert db.get_viewing(vid)["status"] == "cancelled", f"item 22: yes did not cancel: {texts(out)}"
    screen = edits(out)[-1]
    assert plain(screen["text"]) == "Đã hủy lịch xem ạ."
    assert [b.text for b in buttons(screen)] == ["✓ Đã hủy"], [b.text for b in buttons(screen)]
    again = tap_on(h, q, f"vw:del:ok:{vid}")
    assert "Đã hủy lịch xem ạ." not in texts(again), "item 22: second yes repeated the cancel"


def test_i22a_reminder_cancel_locks_too(h):                              # RED
    vid = _booked(h)
    out = tap_on(h, Question(h, OWNER), f"vw:cancelrem:y:{vid}")
    assert db.get_viewing(vid)["status"] == "cancelled"
    assert [b.text for b in buttons(edits(out)[-1])] == ["✓ Đã hủy"], cbs(edits(out)[-1])


def test_i22a_keep_leaves_the_viewing_open(h):                           # GUARD
    vid = _booked(h)
    tap_on(h, Question(h, OWNER), f"vw:card:{vid}")
    assert db.get_viewing(vid)["status"] != "cancelled"
