"""UX luồng bot môi giới, lượt B mục 13 (spec docs/specs/ux-broker-flow-2026-11-24.md, B1).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.

TrueNest viewing feedback: one message per home with the four outcomes + "Khách không đến", no separate
"Buổi xem có diễn ra không?" step. Built on the DEAL30 harness (fake clock, reminder_tick).
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "deal30"))

import db  # noqa: E402
from deal30_harness import (OWNER, at, callbacks, h, need, set_clock, tick,  # noqa: E402,F401
                            truenest_renter, with_prefix)
from tgkit import keyboard_policy  # noqa: E402

OUTCOMES = {"closed", "closing", "considering", "dropped"}


def _home_msgs(entries, vid):
    return [e for e in entries if any(c.startswith("dol:") and vid in c for c in callbacks(e))]


def _codes(entry):
    return {c.split(":")[1] for c in callbacks(entry) if c.startswith("dol:")}


def _index(entry):
    return {c.rsplit(":", 1)[1] for c in callbacks(entry) if c.startswith("dol:")}


def _rows(entry):
    markup = entry.get("markup")
    return list(getattr(markup, "inline_keyboard", None) or [])


def test_b1_first_ask_is_one_message_per_home(h):                                 # RED
    lid1, lid2 = h.listing(building_name="Toà Một"), h.listing(building_name="Toà Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    out = tick(h, at(12, 5))
    assert not with_prefix(out, "dov:"), "the separate 'did it happen?' question is still sent"
    homes = _home_msgs(out, vid)
    assert len(homes) == 2, [callbacks(e) for e in out]
    by_index = {next(iter(_index(e))): e for e in homes}
    assert sorted(by_index) == ["0", "1"]
    assert "Toà Một" in (by_index["0"].get("text") or "") and "Toà Hai" in (by_index["1"].get("text") or "")
    for e in homes:
        assert _codes(e) == OUTCOMES, callbacks(e)
        assert "vw:noshow:" + vid in callbacks(e), "each home message keeps 'Khách không đến'"
        assert not any(c.startswith("vw:cancelrem:") for c in callbacks(e))
        rows = _rows(e)
        assert sum(len(r) for r in rows) <= keyboard_policy.MAX_BUTTONS
        assert all(len(r) <= keyboard_policy.MAX_PER_ROW for r in rows)
        assert not keyboard_policy.labels_overflow(rows), [[b.text for b in r] for r in rows]


def test_b1_one_tap_records_the_home(h):                                          # GUARD (dol already sets happened)
    lid = h.listing(building_name="Toà Một Chạm")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    set_clock(h, at(12, 7))
    after = h.tap(OWNER, f"dol:closed:{vid}:0")
    assert need("db.deal_outcome", "listing_outcomes")(vid) == {lid: "closed"}
    assert need("db.deal_outcome", "is_answered")(vid)
    assert any(f"deal:tn:{vid}:0" in callbacks(e) for e in after)


def test_b1_nudge_with_nothing_answered_asks_per_home(h):                         # RED
    lid1, lid2 = h.listing(building_name="Toà Nhắc Một"), h.listing(building_name="Toà Nhắc Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    nudge = tick(h, at(12, 10, plus_days=1))
    assert not with_prefix(nudge, "dov:"), [callbacks(e) for e in nudge]
    homes = _home_msgs(nudge, vid)
    assert sorted(i for e in homes for i in _index(e)) == ["0", "1"], [callbacks(e) for e in nudge]
    assert "Nhắc nhẹ" in (homes[0].get("text") or "")


def test_b1_no_show_stops_the_questions(h):                                       # RED
    lid1, lid2 = h.listing(building_name="Toà Vắng Một"), h.listing(building_name="Toà Vắng Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    set_clock(h, at(12, 7))
    h.tap(OWNER, "vw:noshow:" + vid)
    h.tap(OWNER, "vw:noshow:y:" + vid)
    assert need("db.deal_outcome", "is_answered")(vid), "no-show must answer the TrueNest question"
    refused = h.tap(OWNER, f"dol:closed:{vid}:1")
    assert need("db.deal_outcome", "listing_outcomes")(vid) == {}, "an outcome was written after no-show"
    text = " ".join(e.get("text") or "" for e in refused)
    assert "không đến" in text, text
    for day in (1, 3):
        assert _home_msgs(tick(h, at(12, 10, plus_days=day)), vid) == [], day


def test_b1_no_show_after_an_answered_home_is_refused(h):                         # RED
    lid1, lid2 = h.listing(building_name="Toà Đã Xem Một"), h.listing(building_name="Toà Đã Xem Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    set_clock(h, at(12, 7))
    h.tap(OWNER, f"dol:considering:{vid}:0")
    h.tap(OWNER, "vw:noshow:" + vid)
    out = h.tap(OWNER, "vw:noshow:y:" + vid)
    assert db.get_viewing(vid)["status"] != "cancelled", "the viewing was closed as no-show after it happened"
    text = " ".join(e.get("text") or "" for e in out)
    assert "đã có căn ghi kết quả" in text, text


def test_b1_back_from_no_show_returns_the_home_question(h):                       # RED
    lid = h.listing(building_name="Toà Quay Lại")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    h.tap(OWNER, "vw:noshow:" + vid)
    back = h.tap(OWNER, "vw:noshow:n:" + vid)
    assert _home_msgs(back, vid), [callbacks(e) for e in back]
    assert not any(c.startswith(("vw:seen:", "vw:liked:")) for e in back for c in callbacks(e))


def test_b1_no_show_asks_before_writing(h):                                       # GUARD (confirm step exists)
    lid = h.listing(building_name="Toà Hỏi Lại")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    ask = h.tap(OWNER, "vw:noshow:" + vid)
    assert db.get_viewing(vid)["status"] != "cancelled", "no-show written without asking"
    assert any(c == "vw:noshow:y:" + vid for e in ask for c in callbacks(e)), [callbacks(e) for e in ask]


def test_b1_no_show_updates_the_other_home_messages(h, monkeypatch):              # RED
    from gb_harness import FakeBot
    sent, edits = [], []
    real_send = FakeBot.send_message

    async def send(self, chat_id=None, text=None, reply_markup=None, **kw):
        msg = await real_send(self, chat_id=chat_id, text=text, reply_markup=reply_markup, **kw)
        sent.append({"chat_id": chat_id, "message_id": msg.message_id, "markup": reply_markup})
        return msg

    async def edit(self, chat_id=None, message_id=None, text=None, reply_markup=None, **kw):
        edits.append({"chat_id": chat_id, "message_id": message_id, "text": text or "", "markup": reply_markup})
        return None

    monkeypatch.setattr(FakeBot, "send_message", send)
    monkeypatch.setattr(FakeBot, "edit_message_text", edit)
    lid1, lid2 = h.listing(building_name="Toà Gỡ Một"), h.listing(building_name="Toà Gỡ Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    tick(h, at(12, 5))
    home_ids = {}
    for s in sent:
        for c in callbacks({"markup": s["markup"]}):
            if c.startswith("dol:") and vid in c:
                home_ids[c.rsplit(":", 1)[1]] = s["message_id"]
    assert sorted(home_ids) == ["0", "1"], f"setup: home messages not sent through bot.send_message: {sent}"
    set_clock(h, at(12, 7))
    h.tap(OWNER, "vw:noshow:" + vid)
    h.tap(OWNER, "vw:noshow:y:" + vid)
    # the tap came from one message; every other home message of the viewing loses its buttons
    touched = {e["message_id"]: e for e in edits}
    others = [mid for mid in home_ids.values() if mid in touched]
    assert others, f"no other home message was updated after no-show: {edits}"
    for mid in others:
        e = touched[mid]
        assert "Khách không đến" in e["text"], e["text"]
        assert not callbacks({"markup": e["markup"]}), callbacks({"markup": e["markup"]})


def test_b1_old_did_it_happen_button_still_works(h):                              # GUARD
    lid = h.listing(building_name="Toà Tin Cũ")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    set_clock(h, at(12, 7))
    assert with_prefix(h.tap(OWNER, "dov:y:" + vid), "dol:")
