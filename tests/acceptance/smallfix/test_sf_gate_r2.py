"""SMALLFIX gate round 2 (Opus gate, rules G1 and G2): deciding tests for the
product bugs the round 2 gate reproduced on main ceefb48 plus the SMALLFIX
lane (round 2 code). Each test is NEW (G1: reproduction in
_gate_smallfix_round2.md) and is a strict xfail until Codex fixes product code.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Sources (rule R8), measured 24/10 by the gate:
  main ceefb48 bot edit and intake read a price answer with parser.parse_price;
    it reads "8tr\\nth\u01b0\u01a1ng l\u01b0\u1ee3ng" and "Gi\u00e1: 8tr\\n(bao ph\u00ed qu\u1ea3n l\u00fd)" as 8,000,000,
    "5-7tr" as 7,000,000, "8-9tr" and "kho\u1ea3ng 8-9tr" as 9,000,000. The lane's
    db.money.parse_price_answer returns None for all of them (line-break
    guard and range guard), so the bot answers that it does not understand.
    Round 1 fix list item 1: "give every other text the same reading the bot
    had on main, so no main bot reading changes"; item 2 only forbids a pair.
  coordinator ruling before round 2: parser.parse_query range (round 1 item
    7) belongs to this lane. Lane: "can 2PN tu 5 trieu den 7 trieu" keeps
    only min_price 5,000,000 (the ASCII branch spells trieu as mojibake).
  lane parse_query drops max_price of a range when the text has no bedroom
    count ("c\u1ea7n nh\u00e0 t\u1eeb 5tr \u0111\u1ebfn 7tr H\u1ea3i Ch\u00e2u"). This conflicts with
    tests/test_client_request_reader.py line 18 ("l\u1ecdc tin t\u1eeb 10tr \u0111\u1ebfn 15tr"
    expected min_price only). Coordinator ruling 24/10: keep both ends of
    every client "tu X den Y" with or without a room count; line 18 was
    residue written before ranges were read, and the gate updated it to
    min 10tr and max 15tr.
"""
import pytest

import db
from intake import feat_intake
from sf_harness import OWNER, Harness



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _stored(lid):
    return db.get_listing(lid)["parsed"].get("price_vnd")


def _bot_edit(h, lid, typed):
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0")
    try:
        out = h.texts(h.text(OWNER, typed))
    except Exception as exc:
        out = exc
    return out, _stored(lid)


def _bot_intake(h, typed):
    import asyncio
    lid = h.listing(status="pending_info", drop=("price_vnd",))
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    try:
        out = h.texts(h.text(OWNER, typed))
    except Exception as exc:
        out = exc
    return out, _stored(lid)


# main ceefb48 parser.parse_price(typed)[0], gate probe 24/10
MAIN_READING = [
    ("5tr - 7tr", 5_000_000),          # must-stay partner (lane keeps it)
    ("t\u1eeb 5tr \u0111\u1ebfn 7tr", 5_000_000),  # must-stay partner (lane keeps it)
    ("8tr\nth\u01b0\u01a1ng l\u01b0\u1ee3ng", 8_000_000),
    ("Gi\u00e1: 8tr\n(bao ph\u00ed qu\u1ea3n l\u00fd)", 8_000_000),
    ("8tr/th\u00e1ng\nc\u1ecdc 1 th\u00e1ng", 8_000_000),
    # Cập nhật 17/11 theo PRICEVI 22db61cb: khoảng giá tháng lấy cận dưới.
    ("5-7tr", 5_000_000),
    ("8-9tr", 8_000_000),
    ("kho\u1ea3ng 8-9tr", 8_000_000),  # PRICEVI2 (điều phối duyệt 17/11): khoảng lấy cận dưới
]


def test_price_answer_with_a_line_break_or_a_range_keeps_main_reading(h):
    """Cập nhật 17/11 theo PRICEVI 22db61cb (khoảng giá lấy cận dưới)."""
    for typed, want in MAIN_READING:
        out, stored = _bot_edit(h, h.listing(), typed)
        assert stored == want, ("bot edit", typed, out, stored)
        out, stored = _bot_intake(h, typed)
        assert stored == want, ("bot intake", typed, out, stored)
        lid = h.listing()
        status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": typed}})
        # bot = mini app: the web box shares the same reader
        assert status == 200 and _stored(lid) == want, ("web", typed, status, body, _stored(lid))


def _web_need(h, text):
    status, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert status == 200, body
    fields = body.get("fields") or {}
    req = fields.get("requirements") or {}
    lo = fields.get("budget_min", req.get("min_price", req.get("budget_min")))
    hi = fields.get("budget_max", req.get("max_price", req.get("budget_max")))
    return lo, hi, body


def test_client_range_written_without_accents_in_trieu_keeps_both_ends(h):
    # must-stay partner (passes on the lane): accented trieu keeps both ends
    lo, hi, body = _web_need(h, "Kh\u00e1ch Lan 0905111222 c\u1ea7n 2PN t\u1eeb 5 tri\u1ec7u \u0111\u1ebfn 7 tri\u1ec7u H\u1ea3i Ch\u00e2u")
    assert (lo, hi) == (5_000_000, 7_000_000), body
    # lane: {'bedrooms': 2.0, 'min_price': 5000000.0}, the 7 trieu is lost
    lo, hi, body = _web_need(h, "Khach Lan 0905111222 can 2PN tu 5 trieu den 7 trieu Hai Chau")
    assert (lo, hi) == (5_000_000, 7_000_000), body
    saved = h.paste_client(OWNER, "Khach Hoa 0905444555 can 2PN tu 5 trieu den 7 trieu Hai Chau")
    assert saved, "paste saved nothing"
    assert (saved.get("budget_min"), saved.get("budget_max")) == (5_000_000, 7_000_000), saved


def test_parser_source_has_no_mojibake():
    import pathlib
    from intake import parser as listing_parser
    text = pathlib.Path(listing_parser.__file__).read_text(encoding="utf-8")
    # "tri\u00e1\u00bb\u2021u" is "tri\u1ec7u" saved as UTF-8 and read back as cp1252
    assert "\u00e1\u00bb" not in text and "\u00c4\u2018" not in text, "mojibake in parser.py"


def test_client_range_without_a_bedroom_count_keeps_both_ends(h):
    for text in ("Kh\u00e1ch Nam 0905222333 c\u1ea7n nh\u00e0 t\u1eeb 5tr \u0111\u1ebfn 7tr H\u1ea3i Ch\u00e2u",
                 "Kh\u00e1ch Nam 0905222333 t\u00ecm c\u0103n h\u1ed9 t\u1eeb 5tr \u0111\u1ebfn 7tr"):
        lo, hi, body = _web_need(h, text)
        # lane parse_query: min_price only when no bedroom count is written
        assert (lo, hi) == (5_000_000, 7_000_000), (text, body)
