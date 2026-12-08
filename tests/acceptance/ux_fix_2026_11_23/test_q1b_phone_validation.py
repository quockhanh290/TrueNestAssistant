"""Q1-B phone check (spec docs/specs/ux-fix-2026-11-23.md section 8, answer to section 7 question 2): the /s/
booking form checks the renter's number properly instead of "at least 8 digits" (webapp/share.py
_handle_booking_raw, the `len(digits) < 8` line).

ACCEPTANCE FILE (rule R21): written before any code. Codex must not edit, rename, skip or xfail anything here;
make the tests pass by changing product code only.

What is pinned (section 8 table):
- A Vietnamese number in any common typing (+84, 0084, 84, spaces, dots, dashes, brackets, a trunk 0 after +84)
  is accepted and STORED in the domestic form "0" + digits: 10 digits for mobiles 03/05/07/08/09, 11 digits
  for landlines 02x. This is the form intake.normalize.normalize_phone already returns and the form
  test_q1_mask_phone.py pins (PHONE stored as typed "0938471256", zalo.me/<that>, wa.me/84<rest>).
- A foreign number written with "+" or "00" and a country code other than 84, 8 to 15 digits in total
  (E.164), is accepted and STORED as "+" + digits (foreigners renting in Da Nang are real customers).
- Everything else is refused with 400 {"error": "invalid_phone", "field": "phone"} and nothing is written
  (no share_bookings row, no client, no outbox row).
- The check runs on the whole typed value, never on the value cut to 20 characters (a cut must not turn
  an 11-digit typo into a valid 10-digit number).

All numbers below are made up (0900000001 style, fictional foreign ranges such as US 555-01xx and UK
020 7946 0xxx); none belongs to a real person. Calls go through share.handle_booking, the function the real
route POST /s/<token>/book calls (webapp/server.py); one test goes through the real HTTP route.
"""
import sqlite3

import pytest

from ux_harness import book, listing, outbox_rows, q, share_page, world
import db
import share  # webapp/share.py (webapp/ is on sys.path through the harness chain, like ux_harness.Web)

DAY = "2026-11-11"     # Wednesday after the harness clock (Tue 10/11 08:00 VN)

# (typed value, stored value): accepted, stored in this exact form in share_bookings.phone and clients.phone
ACCEPT = [
    # Vietnamese mobile, every prefix family 03/05/07/08/09, plain domestic form (guards: already accepted
    # and stored as typed today)
    ("0900000001", "0900000001"),
    ("0300000003", "0300000003"),
    ("0500000005", "0500000005"),
    ("0700000007", "0700000007"),
    ("0800000008", "0800000008"),
    # separators people type
    ("090 000 0001", "0900000001"),
    ("090.000.0001", "0900000001"),
    ("090-000-0001", "0900000001"),
    ("(090) 000 0001", "0900000001"),
    ("  0900000001  ", "0900000001"),
    # country code forms of a Vietnamese number
    ("+84 900 000 002", "0900000002"),
    ("+84900000002", "0900000002"),
    ("84900000002", "0900000002"),
    ("0084 900 000 002", "0900000002"),
    ("(+84) 900-000-002", "0900000002"),
    ("+84 0900 000 002", "0900000002"),        # trunk 0 kept after +84 (very common)
    # landline 02x, 11 digits (Da Nang 0236)
    ("0236 000 0001", "02360000001"),
    ("+84 236 000 0001", "02360000001"),
    # foreign renters: + or 00 then a country code other than 84, 8..15 digits -> E.164
    ("+1 (415) 555-0100", "+14155550100"),     # US fictional 555-01xx
    ("+44 20 7946 0958", "+442079460958"),     # UK Ofcom drama range
    ("0044 20 7946 0958", "+442079460958"),
    ("+82 10-0000-0001", "+821000000001"),     # Korea mobile
    ("+7 900 000-00-01", "+79000000001"),      # Russia
    ("+86 130 0000 0001", "+8613000000001"),   # China, 13 digits
    ("+61 491 570 156", "+61491570156"),       # Australia fictional range
    ("+65 8000 0001", "+6580000001"),          # Singapore, 10 digits
]

# (typed value, why it is refused)
REFUSE = [
    ("", "empty"),
    ("   ", "only spaces"),
    ("0900 0001", "8 digits: passes today's >=8 rule, too short for any Vietnamese number"),
    ("090000001", "9 digits starting 09: one digit missing"),
    ("09000000011", "11 digits starting 09: one digit too many"),
    ("0400000004", "04 is not a Vietnamese mobile prefix"),
    ("0600000006", "06 is not a Vietnamese mobile prefix"),
    ("01200000001", "old 11-digit 01x mobile, retired in 2018"),
    ("+84 400 000 004", "+84 with a prefix that is not mobile or landline"),
    ("+84 900 000 02", "+84 with 8 digits"),
    ("1900 0000", "1900 hotline: cannot be called back as a person"),
    ("1800 000 001", "1800 hotline"),
    ("0999999999", "national number is one digit repeated: placeholder, not a number"),
    ("+84 999 999 999", "same placeholder with +84"),
    ("0900000001 0900000001", "the same number typed twice"),
    ("0900000001 / 0900000002", "two numbers in one field"),
    ("0900abc001", "letters mixed in"),
    ("09OO000001", "letter O typed for zero (the form asks again instead of guessing)"),
    ("+1 234 567", "foreign with 7 digits: below E.164 minimum we accept (8)"),
    ("+1234567890123456", "foreign with 16 digits: above E.164 maximum (15)"),
    ("+0 123 456 789", "country code cannot start with 0"),
    ("00 0000 0000", "00 followed by 0: not a country code"),
    ("4155550100", "foreign number without + or 00: country unknown, cannot be dialled from Viet Nam"),
    ("010-0000-0001", "Korean domestic form without +82: 01x is not Vietnamese either"),
    ("0 9 0 0 0 0 0 0 0 1 7", "21 characters, 11 digits: cutting to 20 characters would hide the extra digit"),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    w = world(monkeypatch, tmp_path)
    share._rate_hits.clear()            # per-IP limits are module state (webapp/share.py:65-102)
    share._invalid_rate_hits.clear()
    return w


def _submit(phone, band="afternoon"):
    lid = listing("UXFIX Toa A")
    token = share_page([lid])
    share._rate_hits.clear()
    share._invalid_rate_hits.clear()
    body = {"listing_id": lid, "name": "Khach Thu", "phone": phone, "note": "",
            "preferred_date": DAY, "band": band, "lang": "vi", "contact_channel": "call", "consent": True}
    out, status = share.handle_booking(token, body, "198.51.100.7")
    return status, out


def _stored(h, out):
    rows = q(h, "SELECT phone FROM share_bookings WHERE id=?", out["booking_id"])
    assert len(rows) == 1, rows
    viewing = db.get_viewing(out["viewing_id"])
    assert viewing and viewing.get("client_id"), viewing
    clients = q(h, "SELECT phone FROM clients WHERE id=?", viewing["client_id"])
    assert len(clients) == 1, clients
    return rows[0]["phone"], clients[0]["phone"]


def _nothing_written(h):
    return (q(h, "SELECT id FROM share_bookings"), q(h, "SELECT id FROM clients"), outbox_rows(h))


@pytest.mark.parametrize("typed,stored", ACCEPT, ids=[a for a, _ in ACCEPT])
def test_valid_number_is_accepted_and_stored_normalised(h, typed, stored):
    status, out = _submit(typed)
    assert status == 200 and out.get("ok") and out.get("booking_id"), \
        f"{typed!r} is a valid number but the form refused it: {status} {out}"
    booking_phone, client_phone = _stored(h, out)
    assert booking_phone == stored, \
        f"{typed!r}: share_bookings.phone should be {stored!r}, got {booking_phone!r}"
    assert client_phone == stored, \
        f"{typed!r}: the new client's phone should be {stored!r}, got {client_phone!r}"


@pytest.mark.parametrize("typed,why", REFUSE, ids=[w for _, w in REFUSE])
def test_wrong_number_is_refused_and_nothing_saved(h, typed, why):
    status, out = _submit(typed)
    assert status == 400, f"{typed!r} ({why}) must be refused, got {status} {out}"
    assert out.get("error") == "invalid_phone" and out.get("field") == "phone", out
    assert out.get("message"), f"no message for the renter: {out}"
    bookings, clients, outbox = _nothing_written(h)
    assert bookings == [] and clients == [] and outbox == [], \
        f"{typed!r} was refused but something was written: {bookings} {clients} {outbox}"


def test_same_number_typed_two_ways_is_one_renter(h):
    """+84 form and domestic form are the same person: the second booking finds the first client
    (find_duplicate_clients on the stored form), no second client row."""
    s1, o1 = _submit("0900000001")
    s2, o2 = _submit("+84 900 000 001", band="evening")
    assert s1 == 200 and s2 == 200, (o1, o2)
    c1 = db.get_viewing(o1["viewing_id"])["client_id"]
    c2 = db.get_viewing(o2["viewing_id"])["client_id"]
    phones = [r["phone"] for r in q(h, "SELECT phone FROM share_bookings ORDER BY created_at")]
    assert phones == ["0900000001", "0900000001"], phones
    assert c1 == c2, f"the same number made two clients: {c1} {c2}"


def test_route_end_to_end_stores_normalised_number(h):
    """Same rule through the real HTTP route POST /s/<token>/book (webapp/server.py)."""
    status, out, _token, _lid = book(h, phone="(+84) 900-000-002", channel="call")
    assert status == 200 and out.get("ok"), (status, out)
    assert q(h, "SELECT phone FROM share_bookings WHERE id=?", out["booking_id"])[0]["phone"] == "0900000002"
    status, out, _token, _lid = book(h, phone="0900 0001", channel="call")
    assert status == 400 and out.get("error") == "invalid_phone" and out.get("field") == "phone", (status, out)
