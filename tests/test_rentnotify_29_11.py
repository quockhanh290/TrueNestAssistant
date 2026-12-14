"""RENTNOTIFY 29/11: the broker changes price / bedrooms / rented on a home a renter is looking at -> the renter's bot
tells him, once per change, never for other fields, never for a closed request, never before quiet hours end."""
import json
import os
import time
from contextlib import closing

import pytest

import db
from core import config
from db import renter as renter_db
from db.core import connect
from renter import feat_renter_outbox as outbox
from renter import renter_notify

BROKER = 7001
RENTER = 5551
_NEXT = [0]


@pytest.fixture(autouse=True)
def _fresh(tmp_path, monkeypatch):
    path = os.path.join(str(tmp_path), "rentnotify.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "b7001", "Broker 7001")


def _parsed(**kw):
    base = {"property_type": "apartment", "district": "Hai Chau", "bedrooms": 2, "price_vnd": 12_000_000}
    base.update(kw)
    return base


def _scene(via="shortlist", status="submitted"):
    listing_id = db.create_listing(BROKER, raw_text="x", parsed=_parsed(), status=status)
    _NEXT[0] += 1
    rid = renter_db.create_request(RENTER + _NEXT[0], "R", {}, "need a home", language="en")
    if via == "shortlist":
        with closing(connect()) as conn:
            conn.execute("INSERT INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
                         (rid, BROKER, listing_id, time.time()))
            conn.commit()
    else:
        mr = db.create_match_request(BROKER, "c:test", "need")
        renter_db.set_match_requests(rid, [mr]) if hasattr(renter_db, "set_match_requests") else None
        with closing(connect()) as conn:
            conn.execute("UPDATE renter_requests SET match_request_ids=? WHERE id=?", (json.dumps([mr]), rid))
            conn.execute(
                "INSERT INTO match_responses (id, request_id, responder_broker_id, listing_id, listing_ids,"
                " match_scores, messages, created_at, updated_at) VALUES (?,?,?,?,?,'{}','[]',?,?)",
                ("mresp:t", mr, BROKER, listing_id, json.dumps([listing_id]), time.time(), time.time()))
            conn.commit()
    return listing_id, rid


def _rows(rid=None):
    with closing(connect()) as conn:
        sql = "SELECT * FROM renter_message_queue WHERE kind='notice:listing_changed'"
        args = ()
        if rid:
            sql += " AND request_id=?"
            args = (rid,)
        return [dict(r, p=json.loads(r["payload"])) for r in conn.execute(sql, args)]


def test_price_change_queues_one_notice_with_old_and_new():
    lid, rid = _scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    rows = _rows(rid)
    assert len(rows) == 1 and rows[0]["p"]["change"] == "price"
    assert (rows[0]["p"]["old"], rows[0]["p"]["new"]) == (12_000_000, 13_500_000)


def test_price_change_through_update_listing_and_via_proposal():
    lid, rid = _scene(via="proposal")
    db.update_listing(lid, parsed=_parsed(price_vnd=11_000_000))
    rows = _rows(rid)
    assert [r["p"]["change"] for r in rows] == ["price"]


def test_bedrooms_and_rented_each_queue_a_notice():
    lid, rid = _scene()
    db.update_listing_field(lid, "bedrooms", 3)
    db.set_listing_status(lid, "rented")
    changes = sorted(r["p"]["change"] for r in _rows(rid))
    assert changes == ["bedrooms", "rented"]


def test_other_field_same_value_and_unwatched_home_queue_nothing():
    lid, rid = _scene()
    other, _ = _scene()
    db.update_listing_field(lid, "district", "Son Tra")
    db.update_listing_field(lid, "price_vnd", 12_000_000)         # same value
    db.update_listing(lid, parsed=_parsed(furnishing="full"))      # other field through the whole-parsed path
    db.set_listing_status(lid, "negotiating")
    assert _rows(rid) == []
    lone = db.create_listing(BROKER, raw_text="y", parsed=_parsed(), status="submitted")
    db.update_listing_field(lone, "price_vnd", 9_000_000)          # nobody holds it
    assert _rows() == []


def test_closed_request_gets_nothing():
    lid, rid = _scene()
    renter_db.close_request(rid)
    db.update_listing_field(lid, "price_vnd", 13_000_000)
    assert _rows(rid) == []


def test_same_change_is_not_queued_twice():
    lid, rid = _scene()
    db.update_listing_field(lid, "price_vnd", 13_000_000)
    assert renter_listing_watch_changed(lid, {"price": 12_000_000, "bedrooms": 2, "status": "submitted"}) == 0
    assert len(_rows(rid)) == 1


def renter_listing_watch_changed(lid, before):
    from renter import renter_listing_watch
    return renter_listing_watch.changed(lid, before)


def test_quiet_hours_defer_not_drop(monkeypatch):
    lid, rid = _scene()
    db.update_listing_field(lid, "price_vnd", 13_000_000)
    now = time.time()
    monkeypatch.setattr(renter_notify, "quiet_until", lambda t, path=None: t + 3600)
    assert renter_notify.outbox_batch(now + 5) == []
    assert len(_rows(rid)) == 1 and _rows(rid)[0]["sent_at"] is None and _rows(rid)[0]["failed_at"] is None
    monkeypatch.setattr(renter_notify, "quiet_until", lambda t, path=None: t)
    # The row was queued with next_try_at = the real end of the quiet hours (06:00 VN when the suite runs at night), so the
    # second pass must be later than that whatever the wall clock: a full day on is past it at any hour.
    due = renter_notify.outbox_batch(now + 86400 + 7200)
    assert "notice:listing_changed" in [d["row"]["kind"] for d in due]


def test_text_in_english_and_vietnamese_with_offers_button():
    lid, rid = _scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    db.update_listing_field(lid, "bedrooms", 3)
    db.set_listing_status(lid, "rented")
    rows = {r["p"]["change"]: r for r in _rows(rid)}
    request = renter_db.get_request(rid)
    texts = {}
    for lang in ("en", "vi"):
        request["language"] = lang
        for change, row in rows.items():
            body, markup = outbox._content(row, request)
            texts[(lang, change)] = body
            button = markup.inline_keyboard[0][0]
            assert button.web_app.url.endswith("/offers/" + rid) or "/offers/" in button.web_app.url
    assert "is now 13.5M" in texts[("en", "price")] or "13.5" in texts[("en", "price")]
    assert "(was " in texts[("en", "price")] and "12" in texts[("en", "price")]
    assert "has just been rented" in texts[("en", "rented")]
    assert "now has 3 bedrooms (was 2)" in texts[("en", "bedrooms")]
    assert "nay giá" in texts[("vi", "price")] and "vừa có người thuê" in texts[("vi", "rented")]
    assert "nay có 3 phòng ngủ (trước đó 2)" in texts[("vi", "bedrooms")]
    assert str(BROKER) not in "".join(texts.values())


def _changes(rid):
    return [(r["p"]["change"], r["p"]["old"], r["p"]["new"]) for r in sorted(_rows(rid), key=lambda r: r["created_at"])]


def test_price_back_and_forth_notifies_every_real_change():
    lid, rid = _scene()
    for price in (15_000_000, 12_000_000, 15_000_000):          # 12 -> 15 -> 12 -> 15
        db.update_listing_field(lid, "price_vnd", price)
    assert len(_rows(rid)) == 3
    assert sorted((r["p"]["old"], r["p"]["new"]) for r in _rows(rid)) == [
        (12_000_000, 15_000_000), (12_000_000, 15_000_000), (15_000_000, 12_000_000)]


def test_one_event_seen_by_two_hooks_gives_one_notice_even_after_a_back_and_forth():
    from renter import renter_listing_watch as watch
    lid, rid = _scene()
    db.update_listing_field(lid, "price_vnd", 15_000_000)
    db.update_listing_field(lid, "price_vnd", 12_000_000)
    before = watch.snapshot(lid)
    db.update_listing_field(lid, "price_vnd", 15_000_000)       # the third change, hook one
    assert watch.changed(lid, {**before}) == 0                  # hook two sees the same 12 -> 15: no second tin
    assert len(_rows(rid)) == 3


def test_rented_reopened_rented_notifies_both_times():
    lid, rid = _scene()
    db.set_listing_status(lid, "rented")
    db.set_listing_status(lid, "rented")                        # same status again: nothing
    db.set_listing_status(lid, "submitted")                     # reopened: marker only, no tin
    assert [c[0] for c in _changes(rid)] == ["rented"]
    db.set_listing_status(lid, "rented")
    assert [c[0] for c in _changes(rid)] == ["rented", "rented"]


def test_rented_through_update_listing_status_also_notifies():
    lid, rid = _scene()
    db.update_listing(lid, status="rented")
    assert [c[0] for c in _changes(rid)] == ["rented"]
    db.update_listing(lid, status="submitted")
    db.update_listing(lid, status="rented")
    assert [c[0] for c in _changes(rid)] == ["rented", "rented"]


def test_skipped_home_notifies_nobody_who_skipped_it():
    lid, rid = _scene()
    _, other = _scene()
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_offer_skips(request_id,listing_id,broker_id,created_at) VALUES (?,?,?,?)",
                     (rid, lid, BROKER, time.time()))
        conn.execute("INSERT INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
                     (other, BROKER, lid, time.time()))
        conn.commit()
    db.update_listing_field(lid, "price_vnd", 13_000_000)
    assert _rows(rid) == [] and len(_rows(other)) == 1           # the skipper is silent, the other renter is told


def test_notice_text_never_carries_broker_name_username_or_phone():
    lid, rid = _scene()
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET phone=?, name=?, display_name=? WHERE user_id=?", ("0905123456", "Tran Van Zed", "Tran Van Zed", BROKER))
        conn.commit()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    db.update_listing_field(lid, "bedrooms", 3)
    db.set_listing_status(lid, "rented")
    request = renter_db.get_request(rid)
    for lang in ("en", "vi"):
        request["language"] = lang
        for row in _rows(rid):
            body, markup = outbox._content(row, request)
            for secret in ("Tran Van Zed", "Zed", "b7001", "Broker 7001", "0905", "905123456", str(BROKER)):
                assert secret not in body
                assert secret not in str(markup)
