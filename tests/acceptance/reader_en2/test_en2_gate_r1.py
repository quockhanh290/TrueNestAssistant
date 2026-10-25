"""READER-EN2 gate round 1: deciding tests (rules G1 NEW, R21).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests; make them pass in product code only.

Every test here is NEW (G1): each one reproduces a product bug of the round 1
lane code on the real path (bot paste and fix step through bot.on_callback /
bot.on_text, the mini app page in headless Chromium on a real server). On the
lane code each test is red by AssertionError (strict xfail); after the fix the
marks are removed by the gate.

Texts are written for these tests; phones are made-up 0905 222 9xx numbers.
"""
import datetime as dt

import pytest

import db
from en2_harness import OWNER, Harness, row_areas
from test_en2_paste_box import (env, open_form, read, wait_state, BEACH_TEXT,  # noqa: F401
                                HAICHAU_TEXT)

ST, NHS, HC = "Sơn Trà", "Ngũ Hành Sơn", "Hải Châu"
BASE = "Khách {name} {phone}: looking for a 2PN apartment {tail}"



@pytest.fixture
def h(monkeypatch, tmp_path):
    hh = Harness(monkeypatch, tmp_path)
    hh.freeze_today(dt.date(2026, 10, 23))
    return hh


# Item 2. Spec 3.2: "An answer it cannot read replies 'Em chưa hiểu ngày dọn vào ...'
# and changes nothing"; section 8: "No date from an answer the reader cannot read".
# Lane: client_request.read_move_in_answer returns any 20YY-MM-DD text as typed, the
# confirm shows "2026-02-30" and Đúng rồi then fails at db.create_client (ISO check).
@pytest.mark.parametrize("typed", ["2026-02-30", "2026-13-01"])
def test_gate_an_impossible_iso_answer_is_refused_and_the_client_still_saves(h, typed):
    text = BASE.format(name="Vy", phone="0905222901", tail="in Son Tra")
    _picker, replies, row = h.paste_fix_text(text, "move_in", typed)
    assert "Em chưa hiểu ngày dọn vào" in replies[0], replies[0]   # feat_clients.py:559
    assert row is not None, "Đúng rồi saved nothing after the answer"
    assert not row.get("move_in_date"), row.get("move_in_date")


# Item 3. Spec 1b point 5 and 3.1: the "📍 Khu vực" fix reads the typed text with the
# shared reader and a bare old district name stores no ward (owner ruling 24/10).
# Lane: feat_clients.py:535-536 drops parse_query when the paste had an outside place,
# so "Hải Châu" typed after "in Hoi An" stores ward Hải Châu, and the stale outside
# notice ("Hội An chưa có trong danh mục khu vực") stays on the confirm screen.
def test_gate_fix_after_an_outside_paste_reads_a_bare_district_without_ward(h):
    text = BASE.format(name="Tú", phone="0905222902", tail="in Hoi An")
    _picker, replies, row = h.paste_fix_text(text, "district", "Hải Châu")
    assert "chưa có trong danh mục khu vực" not in replies[0], replies[0]
    assert "📍 Khu vực: <b>Hải Châu</b>" in replies[0], replies[0]
    assert row_areas(row) == (HC, None, frozenset()), row_areas(row)


# Item 3. Spec 3.1: "Bot paste fix 📍 Khu vực before saving: the typed text ... replaces
# district, ward and accepted_areas." Lane: a typed district keeps the ward read from the
# paste, so the row is Sơn Trà with ward Hải Châu ("Sơn Trà · P. Hải Châu").
# G2 (coordinator ruling 24/10, gate round 2): this test asked for ward None after the fix
# "Sơn Trà". Main d8ef632 stores the ward of the same name at this step for a district name
# that is also a ward ("Sơn Trà" -> ("Sơn Trà", "Sơn Trà"); tests/acceptance/hoian/
# test_hoian_bot_paste.py pins it for Hải Châu). The intent of this test is only that the
# pasted ward Hải Châu is dropped, so it now accepts ward None or "Sơn Trà" (confirm label
# "Sơn Trà" or "Sơn Trà · P. Sơn Trà") and refuses the pasted ward.
def test_gate_fix_with_another_district_drops_the_pasted_ward(h):
    text = "Khách Hà 0905222903: cần căn 2PN ở phường Hải Châu, tầm 10tr"
    _picker, replies, row = h.paste_fix_text(text, "district", "Sơn Trà")
    assert ("📍 Khu vực: <b>Sơn Trà</b>" in replies[0]
            or "📍 Khu vực: <b>Sơn Trà · P. Sơn Trà</b>" in replies[0]), replies[0]
    district, ward, accepted = row_areas(row)
    assert district == ST and accepted == frozenset(), row_areas(row)
    assert ward in (None, ST) and ward != HC, row_areas(row)


# Item 4. Spec 3.1: the beach "does not fire ... after a negation in the same clause".
# Lane: client_request._beach_requested knows only does not / do not / don't / doesn't /
# no need / away from / far from / avoid, so these store Sơn Trà + Ngũ Hành Sơn.
# Corpus: "not in the middle of the beach area" (1 of the 988 RID leads). R17 pairs: the
# wish halves must still store both districts.
NEG = [
    ("not_by", "not by the beach, somewhere quiet", "by the beach, somewhere quiet"),
    ("not_close", "not close to the beach", "close to the beach"),
    ("not_in_middle", "so not downtown and not in the middle of the beach area",
     "so not downtown, in the middle of the beach area"),
    ("no_beach", "no beach please, we like the city", "beach please, we like the city"),
    ("without", "without the beach crowds nearby", "with the beach nearby"),
]


@pytest.mark.parametrize("case", NEG, ids=[c[0] for c in NEG])
def test_gate_a_negated_beach_stores_no_area_on_bot_and_web(h, case):
    _id, negated, wanted = case
    for n, (tail, expect) in enumerate(((wanted, (None, None, frozenset({ST, NHS}))),
                                        (negated, (None, None, frozenset())))):
        text = BASE.format(name="Lâm", phone=f"090522291{n}", tail=tail)
        web = h.web_requirements(text)
        assert row_areas(web) == expect, (tail, row_areas(web))
        row = h.paste_client(text)
        assert row_areas(row) == expect, (tail, row_areas(row))


# Item 5. Owner Q10: a beach the lead calls optional stores no area. Corpus: "distance to
# the beach does not matter" (1 of the 988 RID leads) stores both districts. This widens
# the Q10 marker list by meaning (CHANGED CRITERIA note in the fix list: coordinator may
# drop this test).
@pytest.mark.parametrize("tail", ["distance to the beach does not matter",
                                  "the beach doesn't matter to us"])
def test_gate_beach_does_not_matter_is_optional(h, tail):
    text = BASE.format(name="Khoa", phone="0905222920", tail=tail)
    assert row_areas(h.web_requirements(text)) == (None, None, frozenset())
    assert row_areas(h.paste_client(text)) == (None, None, frozenset())


# Item 6. CLAUDE.md (colours only through tokens, Be Vietnam Pro) and spec 3.4 point 8.
# Lane: the paste textarea uses classes that no stylesheet defines (tn-section,
# tn-input), so Chromium draws it with the browser default: monospace font, white /
# grey background, about 157 px wide. The form's own text fields are styled by
# app2.css (.field textarea / .tn-fr). The box must look like the form's fields.
def test_gate_paste_box_uses_the_form_field_style(env):
    page = open_form(env)
    st = page.evaluate("""() => {
      const t = document.querySelector('textarea[data-paste-text]');
      const n = document.querySelector('input[name=name]');
      const a = getComputedStyle(t), b = getComputedStyle(n);
      return {font: a.fontFamily, bg: a.backgroundColor, nbg: b.backgroundColor,
              color: a.color, ncolor: b.color, w: t.getBoundingClientRect().width,
              vw: document.documentElement.clientWidth}; }""")
    assert "Be Vietnam Pro" in st["font"], st
    assert st["bg"] == st["nbg"] and st["color"] == st["ncolor"], st
    assert st["w"] >= st["vw"] * 0.7, st


# Item 6. Spec 3.4 point 3 and point 5 ("the broker edits anything before Lưu khách"):
# the pasted text is the source the broker checks the filled fields against. Lane:
# formApi.refresh() repaints [data-body] and afterPaint inserts a new, empty box, so the
# pasted text is gone after "Đọc tin".
def test_gate_pasted_text_stays_in_the_box_after_reading(env):
    page = open_form(env)
    read(page, BEACH_TEXT)
    wait_state(page, "done")
    assert page.locator("textarea[data-paste-text]").count() == 1
    assert page.locator("textarea[data-paste-text]").input_value() == BEACH_TEXT


# Item 6. Spec 3.4 point 7: error = "the shared error text plus 'Bấm Đọc tin để thử
# lại.'". The shared text is TrueNestUI.errorText (webapp/static/v2/ui2.js:261); the lane
# writes its own "Chưa đọc được tin.".
def test_gate_paste_error_uses_the_shared_error_text(env):
    page = open_form(env)
    env["calls"]["mode"].append("500")
    read(page, HAICHAU_TEXT)
    wait_state(page, "error")
    shared = page.evaluate("() => (window.TrueNestUI || window.UI).errorText({status: 500, data: {}})")
    body = page.inner_text("body")
    assert shared and shared in body, (shared, body[:400])
    assert "Bấm Đọc tin để thử lại." in body


# GUARDS (no xfail, green on the lane): they kill gate mutations that survived the round 0
# tests (G5 beach list reversed, G9 English reader after an outside place, G18 an
# unreadable answer clears the date). They pin rules already in the spec.
def test_guard_beach_label_is_in_old_district_order(h):
    # spec 3.1 Label: OLD_DISTRICTS order, ", "
    text = BASE.format(name="Ly", phone="0905222930", tail="near the beach")
    assert "📍 Khu vực: <b>Sơn Trà, Ngũ Hành Sơn</b>" in h.paste_confirm(text)
    assert h.paste_client(BASE.format(name="Ly", phone="0905222931", tail="near the beach")
                          )["accepted_areas"] == [ST, NHS]


def test_guard_outside_place_stops_the_landmark_reader(h):
    # spec 1b point 2 and 3.1: an outside place returned by client_area stops the
    # English place reader and the beach rule
    text = BASE.format(name="Lê", phone="0905222932", tail="in Hoi An, close to Dragon Bridge")
    assert row_areas(h.web_requirements(text))[2] == frozenset()
    assert row_areas(h.paste_client(text)) == (None, None, frozenset())


def test_guard_unreadable_answer_keeps_the_pasted_date(h):
    # spec 3.2: an answer it cannot read ... changes nothing
    text = BASE.format(name="Mai", phone="0905222933", tail="in Son Tra, move in on 15 November")
    _picker, replies, row = h.paste_fix_text(text, "move_in", "abc")
    assert "Em chưa hiểu ngày dọn vào" in replies[0]
    assert row["move_in_date"] == "2026-11-15", row.get("move_in_date")
