"""PRONOUN acceptance: the note saved on a viewing booked from a /s/ page with
no time picked ("the client did not pick a time, call the client") is read
by the page owner, so it uses the page owner's word (spec section 3.3; owner
23/10, ERR1-CLEAN Q4 sent db/share.py PENDING_VIEWING_NO_TIME_NOTE here).

Real path: POST /s/<token>/book through the real HTTP server (the renter's
page), then the note as stored and as the mini app client detail returns it.
"""
import pytest

from core import config
import db
import webapp.server as public_server
from parity_helpers import web_call
from pron_harness import KINDS, address_problems, plain, word_for



@pytest.fixture()
def fresh(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "pron_booking.db"))
    monkeypatch.setenv("BOT_DB_PATH", str(tmp_path / "pron_booking.db"))
    with public_server.share._rate_lock:
        prior = {k: v.copy() for k, v in public_server.share._rate_hits.items()}
        public_server.share._rate_hits.clear()
    db.init_db()
    try:
        yield
    finally:
        with public_server.share._rate_lock:
            public_server.share._rate_hits.clear()
            public_server.share._rate_hits.update(prior)


def test_no_time_booking_note_uses_page_owners_word(fresh):
    from datetime import timedelta
    from db import vntime
    day = (vntime.now() + timedelta(days=3)).date().isoformat()  # /s/ bookings now need a day + band (band_required)
    bad = []
    for i, p in enumerate(KINDS):
        uid = 7900 + i
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        if p:
            db.update_broker(uid, pronoun=p)
        lid = db.create_listing(uid, status="submitted", parsed={"district": "Sơn Trà"},
                                photo_file_ids=[f"bk-{uid}"])
        token = db.create_share_page(uid, [lid])
        status, body = web_call("POST", f"/s/{token}/book", {
            "listing_id": lid, "name": "Lan", "phone": f"09051234{i:02d}",
            "preferred_date": day, "band": "evening",
            "contact_channel": "call", "consent": True}, uid)  # /s/ bookings now need a contact channel (channel_required)
        assert status == 200 and body.get("viewing_id"), (p, status, body)
        note = db.get_viewing(body["viewing_id"])["notes"]
        assert "chưa chọn giờ" in note, (p, note)
        line = [ln for ln in note.splitlines() if "chưa chọn giờ" in ln][0]
        probs = address_problems(line, p)
        if probs:
            bad.append(("stored note", word_for(p), probs, line))
        # the page owner reads it on the mini app client detail
        cid = db.get_viewing(body["viewing_id"]).get("client_id")
        assert cid, (p, "booking made no client")
        st, detail = web_call("GET", f"/api/client/{cid}", None, uid)
        assert st == 200, (p, st, detail)
        shown = [v.get("notes") or "" for v in detail.get("viewings") or []]
        assert any("chưa chọn giờ" in s for s in shown), (p, shown)
        for s in shown:
            for ln in s.splitlines():
                if "chưa chọn giờ" in ln:
                    probs = address_problems(ln, p)
                    if probs:
                        bad.append(("mini app client detail", word_for(p), probs, plain(ln)))
    assert not bad, bad
