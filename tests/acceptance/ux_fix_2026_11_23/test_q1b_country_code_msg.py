"""Q1-B phone check, separate message for a foreign number typed without its country code (spec
docs/specs/ux-fix-2026-11-23.md section 8.2 rule 7b and 8.5 item 2, decided by Khanh 23/11/2026).

ACCEPTANCE FILE (rule R21): written before any code. Codex must not edit, rename, skip or xfail anything here;
make the tests pass by changing product code only.

What is pinned:
- A number with no "+"/"00" that is not a valid Vietnamese number and looks like a foreign national number
  (spec 8.2 rule 7b) is refused exactly like test_q1b_phone_validation.py says (400, error "invalid_phone",
  field "phone", nothing written) and in addition carries reason "missing_country_code" and the message of
  the new key "err_phone_country" in the page language, not the general "err_phone" message.
- "err_phone_country" exists in all 5 languages of webapp/share_text.py (vi, en, ko, zh, ru), is a real
  sentence (not the key echoed back, not empty), differs from "err_phone", and shows a country code example
  in the form "+<digit>" (for example +82...), so the renter sees what to type.
- Plain wrong numbers (wrong Vietnamese prefix, too short, placeholder, hotline, letters, empty) keep the
  general "err_phone" message and carry no "missing_country_code" reason.

All numbers are made up (0900000001 style, fictional US 555-01xx and UK 020 7946 0xxx ranges).
"""
import re

import pytest

from ux_harness import listing, outbox_rows, q, share_page, world
import share  # webapp/share.py (webapp/ is on sys.path through the harness chain)
from webapp import share_text  # same module object share.py uses (webapp/share.py line 41)

DAY = "2026-11-11"     # Wednesday after the harness clock (Tue 10/11 08:00 VN)
LANGS = ("vi", "en", "ko", "zh", "ru")
KEY = "err_phone_country"

# foreign national numbers typed without + or 00 (spec 8.3 row "so nuoc ngoai thieu ma nuoc")
NO_COUNTRY_CODE = [
    ("4155550100", "US number typed the American way, no +1"),
    ("010-0000-0001", "Korean mobile typed the Korean way, no +82"),
    ("44 20 7946 0958", "UK number with the code but without + or 00"),
]

# plain wrong numbers: the general message stays
GENERAL = [
    ("", "empty"),
    ("0900 0001", "8 digits, Vietnamese shape, too short"),
    ("0400000004", "04 is not a Vietnamese mobile prefix"),
    ("0999999999", "one digit repeated"),
    ("1900 0000", "1900 hotline"),
    ("09OO000001", "letter O typed for zero"),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    w = world(monkeypatch, tmp_path)
    share._rate_hits.clear()
    share._invalid_rate_hits.clear()
    return w


def _submit(phone, lang="vi"):
    lid = listing("UXFIX Toa A")
    token = share_page([lid])
    share._rate_hits.clear()
    share._invalid_rate_hits.clear()
    body = {"listing_id": lid, "name": "Khach Thu", "phone": phone, "note": "",
            "preferred_date": DAY, "band": "afternoon", "lang": lang, "contact_channel": "call", "consent": True}
    out, status = share.handle_booking(token, body, "198.51.100.7")
    return status, out


def _general(lang):
    return share_text.TEXT[lang]["err_phone"]


@pytest.mark.parametrize("lang", LANGS)
def test_country_code_text_exists_in_every_language(lang):
    table = share_text.TEXT[lang]
    assert KEY in table, f"share_text.TEXT[{lang!r}] has no {KEY!r}"
    msg = table[KEY]
    assert isinstance(msg, str) and msg.strip() and msg != KEY, f"{lang}: empty or echoed key: {msg!r}"
    assert msg != _general(lang), f"{lang}: same sentence as the general err_phone: {msg!r}"
    assert re.search(r"\+\d", msg), f"{lang}: no country code example like +82 in {msg!r}"
    if lang != "vi":
        assert msg != share_text.TEXT["vi"][KEY], f"{lang}: Vietnamese sentence copied, not translated"


@pytest.mark.parametrize("typed,why", NO_COUNTRY_CODE, ids=[w for _, w in NO_COUNTRY_CODE])
def test_foreign_number_without_country_code_gets_its_own_message(h, typed, why):
    status, out = _submit(typed)
    assert status == 400, f"{typed!r} ({why}) must be refused, got {status} {out}"
    assert out.get("error") == "invalid_phone" and out.get("field") == "phone", out
    assert out.get("reason") == "missing_country_code", \
        f"{typed!r} ({why}): expected reason 'missing_country_code', got {out.get('reason')!r}"
    assert out.get("message") == share_text.TEXT["vi"].get(KEY), \
        f"{typed!r}: expected the {KEY} message, got {out.get('message')!r}"
    assert q(h, "SELECT id FROM share_bookings") == [] and q(h, "SELECT id FROM clients") == [] \
        and outbox_rows(h) == [], f"{typed!r} was refused but something was written"


@pytest.mark.parametrize("lang", LANGS)
def test_country_code_message_follows_page_language(h, lang):
    status, out = _submit("4155550100", lang=lang)
    assert status == 400 and out.get("reason") == "missing_country_code", (status, out)
    assert out.get("message") == share_text.TEXT[lang].get(KEY), \
        f"{lang}: expected {share_text.TEXT[lang].get(KEY)!r}, got {out.get('message')!r}"


@pytest.mark.parametrize("typed,why", GENERAL, ids=[w for _, w in GENERAL])
def test_plain_wrong_number_keeps_general_message(h, typed, why):
    """Guard: these are not "forgot the country code" cases; the hint would mislead."""
    status, out = _submit(typed)
    assert status == 400 and out.get("error") == "invalid_phone", f"{typed!r} ({why}): {status} {out}"
    assert out.get("reason") != "missing_country_code", f"{typed!r} ({why}) got the country code hint"
    assert out.get("message") == _general("vi"), f"{typed!r} ({why}): {out.get('message')!r}"
