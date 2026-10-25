"""READER-EN2 acceptance, part B: a move-in date written in a pasted client
text ("move in on 15 November 2026", "from 1 December", "starting January
2027", "move-in date: 10/12/2026", "asap") is saved as the client's
move_in_date on the bot paste (gate round 0, rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Why (measured 23/10 on 0f503be, read only, spec section 1): the broker paste
stores no move-in date from text at all (parse_client_freetext returns none,
feat_clients.py:826-830 saves none); the renter reader
client_request._move_in_iso (client_request.py:674-797) reads one in 179 of
the 979 leads; a hand check of 30 of them found 27 correct, 0 wrong, 3
unclear.

The Vietnam date is fixed to 23/10/2026 through vntime.today (the one clock,
en2_harness.freeze_today). A date without a year is the next such date from
today (client_request.py:690-700). Rule R17: must-read and must-stay-empty
texts are paired.

Owner Q6 (23/10/2026): the bot confirm screen has a move-in line, the mini
app form fills the date, the broker can change it before saving, bot = web.
The confirm line and the fix step are tested here; the mini app side is
tested at the server contract (POST /api/clients/parse returns the date,
POST /api/clients stores it: test_en2_two_areas.py web create test). The
mini app add form has no paste box at 0f503be (spec 3.2), so its filling is
checked by the screen gate, not by these tests.
"""
import datetime as dt

import pytest

from en2_harness import Harness


TODAY = dt.date(2026, 10, 23)
BASE = "Khách {name} {phone}: looking for a 2PN apartment in Sơn Trà, {tail}"

# (id, must-read tail, expected ISO date), must-stay-empty tail
PAIRS = [
    (("day_month_year", "move in on 15 November 2026", "2026-11-15"), "for 3 months"),
    (("from_day_month", "from 1 December", "2026-12-01"), "budget 15 million for 2 people"),
    (("starting_month_year", "starting January 2027", "2027-01-01"), "until 20 December 2026"),
    (("numeric_date", "move-in date: 10/12/2026", "2026-12-10"), "free for a viewing from 5 November"),
    (("year_rolls_over", "from 5 January", "2027-01-05"), "lease of 6-12 months"),
    (("early_month", "move in early December", "2026-12-01"), "50m2, floor 12"),
    (("asap", "need to move in asap", "2026-10-23"), "please reply within 2 days"),
]
IDS = [p[0][0] for p in PAIRS]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.freeze_today(TODAY)
    return harness


def _phone(n):
    return f"0905222{n:03d}"


@pytest.mark.parametrize("pair", PAIRS, ids=IDS)
def test_bot_paste_saves_the_move_in_date_and_ignores_other_numbers(h, pair):
    (_id, tail, expected), empty_tail = pair
    saved = h.paste_client(BASE.format(name="Hana", phone=_phone(201), tail=tail))
    assert saved is not None, "paste flow saved nothing"
    # db/clients.py:40-49 column move_in_date
    assert saved.get("move_in_date") == expected, (tail, saved.get("move_in_date"))
    other = h.paste_client(BASE.format(name="Ivan", phone=_phone(202), tail=empty_tail))
    assert other is not None
    assert not other.get("move_in_date"), (empty_tail, other.get("move_in_date"))
    assert other.get("bedrooms") == 2


def test_web_parse_returns_the_same_move_in_date_as_the_bot(h):
    """Bot = web (memory: Bot = mini app): POST /api/clients/parse returns the
    date in fields.requirements.move_in_date, the key db.create_client stores,
    and returns none for a text without a move-in date."""
    for n, tail in enumerate(("move in on 15 November 2026", "from 5 January", "for 3 months")):
        text = BASE.format(name=f"Jo{n}", phone=_phone(210 + n), tail=tail)
        saved = h.paste_client(text)
        web = h.web_requirements(text)
        assert (web.get("move_in_date") or None) == (saved.get("move_in_date") or None), (tail, web, saved.get("move_in_date"))
    assert h.web_requirements(BASE.format(name="Kai", phone=_phone(219),
                                          tail="from 1 December")).get("move_in_date") == "2026-12-01"


def test_bot_confirm_screen_shows_the_move_in_line(h):
    """Owner Q6 (23/10): the confirm screen has a move-in line. Wording
    (spec 3.2, coordinator proposal, same pattern as the lines above it):
    "📅 Dọn vào: <b>15/11/2026</b>", and "(chưa rõ)" when none is read, placed
    after "📍 Khu vực" and before "Độ gấp"."""
    shown = h.paste_confirm(BASE.format(name="Lam", phone=_phone(230), tail="move in on 15 November 2026"))
    assert "📅 Dọn vào: <b>15/11/2026</b>" in shown, shown
    assert shown.index("📍 Khu vực") < shown.index("📅 Dọn vào") < shown.index("Độ gấp"), shown
    none = h.paste_confirm(BASE.format(name="Mia", phone=_phone(231), tail="for 3 months"))
    assert "📅 Dọn vào: <b>(chưa rõ)</b>" in none, none


def test_bot_move_in_can_be_fixed_before_saving(h):
    """Owner Q6: the broker can change the date before saving. The paste fix
    picker (feat_clients.py:396-414) gets "📅 Dọn vào"; the typed answer is
    read by the same shared reader ("1/12" -> 2026-12-01, an ISO date as
    typed), "xóa" clears it, an unreadable answer asks again and changes
    nothing (R17 pair)."""
    h.tap(7501, "clients:new")
    h.tap(7501, "clients:addmode:paste")
    h.text(7501, BASE.format(name="Nam", phone=_phone(240), tail="move in on 15 November 2026"))
    assert "📅 Dọn vào" in h.fix_picker_labels(), h.fix_picker_labels()
    _picker, replies, row = h.paste_fix_text(
        BASE.format(name="Oli", phone=_phone(241), tail="move in on 15 November 2026"), "move_in", ["abc", "1/12"])
    assert "Dọn vào" not in replies[0] and "Em chưa hiểu ngày dọn vào" in replies[0], replies[0]
    assert "📅 Dọn vào: <b>01/12/2026</b>" in replies[1], replies[1]
    assert row is not None and row.get("move_in_date") == "2026-12-01", row and row.get("move_in_date")
    _picker, replies, row = h.paste_fix_text(
        BASE.format(name="Pia", phone=_phone(242), tail="for 3 months"), "move_in", "2027-01-05")
    assert row.get("move_in_date") == "2027-01-05", row.get("move_in_date")
    _picker, replies, row = h.paste_fix_text(
        BASE.format(name="Quy", phone=_phone(243), tail="move in on 15 November 2026"), "move_in", "xóa")
    assert "📅 Dọn vào: <b>(chưa rõ)</b>" in replies[-1], replies[-1]
    assert not row.get("move_in_date"), row.get("move_in_date")
