"""RENTNOTIFY3 29/11: a listing-changed notice is rechecked when it is SENT, not only when it is queued: a home that was
rented and reopened before 07:00, a price that went back, a Skip pressed after queuing, or a request closed after
queuing -> the notice is dropped (failed_at set), never sent."""
import os
import time
from contextlib import closing

import pytest

import db
from core import config
from db import renter as renter_db
from db.core import connect
from renter import renter_listing_watch, renter_notify, renter_text
import test_rentnotify_29_11 as base

BROKER = base.BROKER


@pytest.fixture(autouse=True)
def _fresh(tmp_path, monkeypatch):
    path = os.path.join(str(tmp_path), "rentnotify3.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "b7001", "Broker 7001")
    monkeypatch.setattr(renter_notify, "quiet_until", lambda t, path=None: t)


def _due_kinds(now=None):
    return [d["row"]["kind"] for d in renter_notify.outbox_batch(now or time.time() + 10)
            if d["row"]["kind"] == "notice:listing_changed"]


def _failed(rid):
    return [r["failed_at"] for r in base._rows(rid)]


def test_rented_then_reopened_before_send_is_dropped():
    lid, rid = base._scene()
    db.set_listing_status(lid, "rented")
    db.set_listing_status(lid, "submitted")
    assert len(base._rows(rid)) == 1
    assert _due_kinds() == []
    assert all(_failed(rid))


def test_rented_and_still_rented_is_sent():
    lid, rid = base._scene()
    db.set_listing_status(lid, "rented")
    assert _due_kinds() == ["notice:listing_changed"]


def test_price_back_to_the_old_value_is_dropped_but_new_value_is_sent():
    lid, rid = base._scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    db.update_listing_field(lid, "price_vnd", 12_000_000)       # back to what the renter already saw
    assert _due_kinds() == []
    lid2, rid2 = base._scene()
    db.update_listing_field(lid2, "price_vnd", 13_500_000)
    assert _due_kinds() == ["notice:listing_changed"]


def test_bedrooms_back_to_the_old_value_is_dropped():
    lid, rid = base._scene()
    db.update_listing_field(lid, "bedrooms", 3)
    db.update_listing_field(lid, "bedrooms", 2)
    assert _due_kinds() == []


def test_skip_pressed_after_queuing_is_dropped():
    lid, rid = base._scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_offer_skips(request_id,listing_id,broker_id,created_at) VALUES (?,?,?,?)",
                     (rid, lid, BROKER, time.time()))
        conn.commit()
    assert _due_kinds() == []
    assert all(_failed(rid))


def test_request_closed_after_queuing_is_dropped():
    lid, rid = base._scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    renter_db.close_request(rid)
    assert _due_kinds() == []
    assert all(_failed(rid))


def test_the_recheck_is_what_drops_it(monkeypatch):
    """Mutation: without the send-time check a reopened home's 'rented' notice goes out."""
    lid, rid = base._scene()
    db.set_listing_status(lid, "rented")
    db.set_listing_status(lid, "submitted")
    monkeypatch.setattr(renter_listing_watch, "notice_still_due", lambda *a, **k: True)
    assert _due_kinds() == ["notice:listing_changed"]


@pytest.mark.parametrize("lang", ["ko", "zh", "ru", "vi", "en"])
def test_every_language_has_every_change(lang):
    for change in ("price", "rented", "bedrooms"):
        assert change in renter_text._LISTING_CHANGED[lang]
        text = renter_text.listing_changed_text(lang, change, "H", 12_000_000, 13_500_000)
        assert "{" not in text and "H" in text
