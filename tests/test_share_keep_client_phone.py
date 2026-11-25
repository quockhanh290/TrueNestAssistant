"""Khanh 24/11: khach quen go so KHAC so trong ho so -> GIU so cu trong ho so, so moi vao ghi chu + tin bao.

Dung ha tang cua tests/acceptance/ux_fix_2026_11_23 (server that, DB tam, dong ho gia).
"""
import pathlib
import sys

import pytest

_UX = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix_2026_11_23")
if _UX not in sys.path:
    sys.path.insert(0, _UX)

from ux_harness import BROKER, PHONE, book, deliver, flat, listing, q, to_broker, world  # noqa: E402
import db  # noqa: E402

OLD = "0900000009"
NEW = PHONE
LINE = "khách để lại số"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path)


def _client_phone(h, cid):
    return q(h, "SELECT phone, phone_hidden FROM clients WHERE id=?", cid)[0]


def _booking(h, out):
    return q(h, "SELECT note FROM share_bookings WHERE id=?", out["booking_id"])[0]


def _viewing_notes(h, out):
    return q(h, "SELECT notes FROM viewings WHERE id=?", out["viewing_id"])[0]["notes"] or ""


def _bound(h, phone=OLD):
    cid = db.create_client(BROKER, name="Lan quen", phone=phone, status="new")
    lid = listing("UXFIX Toa A")
    return cid, lid, db.create_share_page(BROKER, [lid], client_id=cid)


def test_different_number_keeps_profile_number_and_records_new_one(h):
    cid, lid, token = _bound(h)
    status, out, _t, _l = book(h, token=token, lid=lid)
    assert status == 200 and out.get("ok"), out
    row = _client_phone(h, cid)
    assert row["phone"] == OLD and row["phone_hidden"] == 0, row
    assert LINE in _booking(h, out)["note"] and NEW in flat(_booking(h, out)["note"])
    assert LINE in _viewing_notes(h, out) and NEW in flat(_viewing_notes(h, out))


def test_notice_to_broker_has_the_extra_number_line(h):
    cid, lid, token = _bound(h)
    status, out, _t, _l = book(h, token=token, lid=lid)
    assert status == 200, out
    deliver(h)
    sends = [m for m in to_broker(h) if m["kind"] == "send"]
    assert len(sends) == 1
    text = flat(sends[0]["text"] or "")
    assert LINE in text and NEW in text, text


@pytest.mark.parametrize("typed", (PHONE, "0938 471 256", "+84938471256", "84-938-471-256"))
def test_same_number_other_format_adds_no_note(h, typed):
    cid, lid, token = _bound(h, phone=PHONE)
    status, out, _t, _l = book(h, token=token, lid=lid, phone=typed)
    assert status == 200 and out.get("ok"), out
    assert _client_phone(h, cid)["phone"] == PHONE
    assert LINE not in _booking(h, out)["note"] and LINE not in _viewing_notes(h, out)
    deliver(h)
    assert all(LINE not in (m["text"] or "") for m in to_broker(h))


def test_profile_without_number_gets_the_typed_one(h):
    cid, lid, token = _bound(h, phone="")
    status, out, _t, _l = book(h, token=token, lid=lid)
    assert status == 200 and out.get("ok"), out
    row = _client_phone(h, cid)
    assert row["phone"] == NEW and row["phone_hidden"] == 0, row
    assert LINE not in _booking(h, out)["note"]


def test_stranger_page_is_unchanged_number_masked_no_note(h):
    status, out, token, _l = book(h)
    assert status == 200 and out.get("ok"), out
    assert LINE not in _booking(h, out)["note"] and LINE not in _viewing_notes(h, out)
    deliver(h)
    assert all(NEW not in flat(m["text"] or "") for m in to_broker(h))


def test_second_different_number_does_not_duplicate_the_note(h):
    cid, lid, token = _bound(h)
    status, out, _t, _l = book(h, token=token, lid=lid)
    assert status == 200, out
    # same renter taps again later with the same new number: refused (open booking), nothing doubled
    status2, out2, _t, _l = book(h, token=token, lid=lid)
    assert _client_phone(h, cid)["phone"] == OLD
    n = sum(r["note"].count(LINE) for r in q(h, "SELECT note FROM share_bookings"))
    assert n == 1, n
    assert _viewing_notes(h, out).count(LINE) == 1
