"""Q1-B (Khanh 23/11/2026): the /s/ booking hides the renter's number from the broker until the broker
confirms the viewing (CB3 rule: broker fixes the time, then the contact opens); the renter picks a contact
channel (call / zalo / telegram / whatsapp, default call), stored in share_bookings.contact_channel.

Spec: docs/specs/ux-fix-2026-11-23.md section 1. Rule R21: Codex must not edit this file.
Meaning, not sentences: the number's first 7 digits must not appear (any separator) before Xác nhận on any
way out to the broker; after Xác nhận the full number and the channel link appear.
"""
import json
import sqlite3
from contextlib import closing

import pytest

from ux_harness import (BROKER, DAY, HOUR, INTL, MASKED, PHONE, api, book, columns, confirm_in_bot, deliver,
                        flat, leaks, listing, outbox_rows, q, to_broker, urls, world)
import db

BROKER_READS = ("/api/share-bookings", "/api/shares", "/api/clients", "/api/viewings?scope=all", "/api/today")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path)


def _booked(h, **kw):
    status, out, token, lid = book(h, **kw)
    assert status == 200 and out.get("ok"), (status, out)
    return out["booking_id"], out["viewing_id"], token, lid


# ---------------------------------------------------------------- channel is stored
@pytest.mark.parametrize("channel", ("call", "zalo", "telegram", "whatsapp"))
def test_channel_is_saved_on_the_booking(h, channel):
    bid, _vid, _t, _l = _booked(h, channel=channel)
    assert "contact_channel" in columns(h, "share_bookings"), "share_bookings has no contact_channel column"
    row = q(h, "SELECT contact_channel FROM share_bookings WHERE id=?", bid)[0]
    assert row["contact_channel"] == channel


def test_missing_channel_means_call(h):
    bid, _vid, _t, _l = _booked(h, send_channel=False)
    assert "contact_channel" in columns(h, "share_bookings"), "share_bookings has no contact_channel column"
    assert q(h, "SELECT contact_channel FROM share_bookings WHERE id=?", bid)[0]["contact_channel"] == "call"


def test_unknown_channel_is_refused_and_nothing_saved(h):
    status, out, _t, _l = book(h, channel="fax")
    assert status == 400, (status, out)
    assert out.get("field") == "contact_channel", out
    assert q(h, "SELECT id FROM share_bookings") == [] and outbox_rows(h) == []


# ---------------------------------------------------------------- hidden before Xác nhận
def test_outbox_payload_carries_no_number(h):
    _booked(h, channel="zalo", note=f"goi em {PHONE} nhe")
    rows = outbox_rows(h)
    assert len(rows) == 1, rows
    payload = json.loads(rows[0]["payload"])
    assert not leaks(payload), f"the queued notification still carries the number: {payload}"
    assert payload.get("contact_channel") == "zalo", payload


def test_bot_message_masks_number_and_names_channel(h):
    _booked(h, channel="zalo")
    deliver(h)
    msgs = [m for m in to_broker(h) if m["kind"] == "send"]
    assert len(msgs) == 1, [m["text"][:80] for m in msgs]
    text = msgs[0]["text"]
    assert not leaks(text), f"number visible before Xác nhận: {text}"
    assert MASKED in text, f"masked number {MASKED!r} missing: {text}"
    assert "Zalo" in text and "xác nhận" in text.lower(), f"channel line missing: {text}"
    assert not any(u.startswith(("tel:", "https://zalo.me", "https://wa.me", "https://t.me/+")) for u in urls(msgs)), \
        "a contact link is offered before Xác nhận"


def test_note_with_the_number_is_masked_in_bot_message(h):
    _booked(h, channel="call", note=f"goi em so {PHONE[:4]} {PHONE[4:7]} {PHONE[7:]} nhe")
    deliver(h)
    text = "\n".join(m["text"] for m in to_broker(h) if m["kind"] == "send")
    assert text and not leaks(text), f"number typed in the note leaks: {text}"


@pytest.mark.parametrize("path", BROKER_READS + ("/api/share/{token}", "/api/client/{client}"))
def test_broker_api_hides_number_before_confirm(h, path):
    _bid, vid, token, _l = _booked(h, channel="whatsapp", note=f"so em {PHONE}")
    client = db.get_viewing(vid)["client_id"]
    body = api(h, path.format(token=token, client=client))
    assert not leaks(body), f"{path} shows the number before Xác nhận: {flat(json.dumps(body, ensure_ascii=False))[:400]}"


def test_share_bookings_api_shape_before_confirm(h):
    bid, _vid, _t, _l = _booked(h, channel="telegram")
    items = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == bid]
    assert len(items) == 1
    item = items[0]
    assert item["phone"] == MASKED and item.get("phone_hidden") is True, item
    assert item.get("contact_channel") == "telegram", item


# ---------------------------------------------------------------- open after Xác nhận
@pytest.mark.parametrize("channel,link", [("zalo", "https://zalo.me/" + PHONE),
                                          ("whatsapp", "https://wa.me/" + INTL),
                                          ("telegram", "https://t.me/+" + INTL)])
def test_confirm_in_bot_shows_number_and_channel_link(h, channel, link):
    _bid, vid, _t, _l = _booked(h, channel=channel)
    deliver(h)
    since = confirm_in_bot(h, vid)
    after = to_broker(h, since)
    text = flat("\n".join(m["text"] or "" for m in after))
    assert PHONE in text, f"full number not shown after Xác nhận: {text}"
    assert link in urls(after), f"no {channel} link after Xác nhận: {urls(after)}"
    assert not any(u.startswith("tel:") for u in urls(after)), "tel: is not a valid Telegram button URL"


def test_confirm_call_channel_shows_number_in_text(h):
    _bid, vid, _t, _l = _booked(h, channel="call")
    deliver(h)
    since = confirm_in_bot(h, vid)
    assert PHONE in flat("\n".join(m["text"] or "" for m in to_broker(h, since)))


def test_confirm_opens_number_in_every_broker_api(h):
    bid, vid, token, _l = _booked(h, channel="zalo")
    deliver(h)
    confirm_in_bot(h, vid)
    item = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == bid][0]
    assert item["phone"] == PHONE and item.get("phone_hidden") is False, item
    detail = api(h, f"/api/share/{token}")
    assert PHONE in flat(json.dumps(detail, ensure_ascii=False))
    client = db.get_viewing(vid)["client_id"]
    clients = [c for c in api(h, "/api/clients")["clients"] if c["id"] == client]
    assert clients and clients[0]["phone"] == PHONE, clients
    assert api(h, f"/api/client/{client}")["phone"] == PHONE


def test_decline_never_opens_the_number(h):
    bid, vid, _t, _l = _booked(h, channel="zalo")
    deliver(h)
    since = h.tap(BROKER, f"vw:dc:{vid}")
    assert db.get_viewing(vid)["status"] != "scheduled"
    assert not leaks([m["text"] for m in to_broker(h, since)])
    for path in BROKER_READS:
        assert not leaks(api(h, path)), path


def test_second_confirm_tap_keeps_first_release_time(h):
    bid, vid, _t, _l = _booked(h, channel="zalo")
    deliver(h)
    confirm_in_bot(h, vid)
    assert "contact_released_at" in columns(h, "share_bookings")
    first = q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", bid)[0]["contact_released_at"]
    assert first, "contact_released_at not set by Xác nhận"
    h.move_clock(120)
    h.tap(BROKER, f"vw:cfh:{HOUR}:{vid}")          # the same button tapped twice
    again = q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", bid)[0]["contact_released_at"]
    assert again == first


# ---------------------------------------------------------------- old data and an old client
def test_existing_client_with_same_number_keeps_his_number(h):
    cid = db.create_client(BROKER, name="Lan cu", phone=PHONE, status="new")
    _bid, vid, _t, _l = _booked(h, channel="call", name="Lan cu")
    assert db.get_viewing(vid)["client_id"] == cid, "booking should attach to the client with the same number"
    clients = [c for c in api(h, "/api/clients")["clients"] if c["id"] == cid]
    assert clients[0]["phone"] == PHONE, "a number the broker saved himself must stay visible"
    items = api(h, "/api/share-bookings")["items"]
    assert items and all(i["phone"] == MASKED for i in items), "the booking row itself stays masked"


def test_migration_on_a_database_with_old_bookings(h):
    """A database from before the fix: share_bookings without the new columns, one booking the broker
    already saw in full. Migration adds the columns (twice is harmless), the old row reads as call and
    stays visible (it was shown before the fix: hiding it now would only confuse)."""
    with closing(sqlite3.connect(h.db_path)) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(share_bookings)")}
        for c in ("contact_channel", "contact_released_at", "viewing_id", "nudged_at"):
            if c in cols:
                conn.execute(f"ALTER TABLE share_bookings DROP COLUMN {c}")
        ccols = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
        if "phone_hidden" in ccols:
            conn.execute("ALTER TABLE clients DROP COLUMN phone_hidden")
        conn.commit()
    lid = listing("UXFIX Old")
    token = db.create_share_page(BROKER, [lid])
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("INSERT INTO share_bookings (id, token, broker_id, listing_id, name, phone, preferred_date,"
                     " note, status, created_at) VALUES ('sb:old1', ?, ?, ?, 'Khach cu', ?, ?, '', 'new', ?)",
                     (token, BROKER, lid, PHONE, DAY, 1_700_000_000.0))
        conn.commit()
    db.init_db()
    db.init_db()
    assert {"contact_channel", "contact_released_at", "viewing_id", "nudged_at"} <= columns(h, "share_bookings")
    assert "phone_hidden" in columns(h, "clients")
    item = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == "sb:old1"][0]
    assert item["phone"] == PHONE and item.get("contact_channel") == "call", item
