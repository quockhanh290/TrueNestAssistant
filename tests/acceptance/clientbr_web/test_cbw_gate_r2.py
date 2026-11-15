"""CLIENTBR-WEB gate round 2: deciding tests (gate file, rule G1 NEW items).

ACCEPTANCE FILE (rule R21): written by the gate.  Codex must not edit, rename,
skip or xfail it; make it pass in product code.  Measured 24/10/2026 in the
merged tree D:/TrueNest/g_clientbr2 (main d8ef632 plus the round 2 lane, r2b
included):

- R1 owner ruling 24/10: the upper end of a range or an alternative keeps its
  exact count ("2-4 PN" = 2, 3, 4; "3 hoặc 4" = 3, 4); only "4PN+", "trở lên",
  "ít nhất", "tối thiểu", "or more", "at least" or one standalone count of 4 or
  more becomes "n+".  parser.parse_query turns every count >= 4 into "n+"
  whatever stands next to it (its has_range_or_alt check only stops the
  plus_counts update, the list comprehension still widens n >= 4), so
  "2-4 PN" stores [2, 3, "4+"] (main d8ef632 [2, 3, 4]), "3 hoặc 4 phòng ngủ"
  [3, "4+"], "4-5PN" ["4+", "5+"]; "từ 2PN đến 3PN" stores only 2.  Measured on
  the 988 RentInDanang leads: 4 leads read a range or alternative upper end as
  "n+" (3 of them "2-4 bedrooms" / "3 hoặc 4 phòng ngủ" that main read exactly).
- R1b "at least N bedrooms" reads nothing as a minimum and "N bedrooms or more"
  is read as the alternative [N] (the "or" alternative rule).
- R2 spec 3.7 "counts 4 to 10" and "a count above 10 is left as today":
  parse_query gives "12+" for "12PN" (and "15+", "18+" on 4 RentInDanang
  posts), which the validator refuses (n+ only for n 1-10).
- R3 the r2b front-end alias (forms.js legacyAliases, values.__legacy_bedrooms,
  pages-forms.js legacyAliases and the "bedrooms" branches of clientBody) is
  reachable only from a change event on an element named "bedrooms"; the
  client form draws no such element after this lane, so only the WARDFORM
  node harness (a fabricated change target) reaches it.  Test-fitting dead
  code; the gate updates the two WARDFORM tests instead (G2, fixture residue).
- R4 round 1 N7 is still open: feat_clients.parse_client_freetext keeps its
  own scalar-to-list rule, client_bedroom_picker_cb computes the scalar
  through the private db.clients._bedroom_scalar_from_choices, and "n+" is read
  with endswith("+") in db/client_rules.py, db/matching.py and parser.py
  instead of the one helper db.clients.bedroom_or_more (spec 3.7).
"""
import re
from pathlib import Path

import pytest

import db
from intake import parser as listing_parser
from cbw_harness import OWNER, ROOT, Harness

R2 = "CLIENTBR-WEB gate r2: "


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _src(rel):
    return (Path(ROOT) / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------------- R1
RANGES = [
    ("cần 2-4 PN", [2, 3, 4]),
    ("cần 2–4 bedrooms", [2, 3, 4]),
    ("cần 3 hoặc 4 phòng ngủ", [3, 4]),
    ("cần 4-5PN", [4, 5]),
    ("cần 2PN hoặc 4PN", [2, 4]),
    ("cần 4PN hoặc 5PN", [4, 5]),
    ("cần từ 2PN đến 3PN", [2, 3]),
]


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("need,want", RANGES)
def test_bot_paste_keeps_the_exact_upper_end_of_a_range_or_alternative(h, need, want):
    row = h.bot_paste_client(OWNER, f"Chị Hà {need} Hải Châu")
    assert row is not None, h.outbox[-3:]
    # owner ruling 24/10: "2-4 PN" = 2, 3, 4; "3 hoặc 4" = 3, 4
    assert row["accepted_bedrooms"] == want, row
    assert row["bedrooms"] == min(want), row


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("need,want", [("cần 2-4 PN", [2, 3, 4]), ("cần 3 hoặc 4PN", [3, 4])])
def test_bot_requirement_edit_keeps_the_exact_upper_end(h, need, want):
    cid = h.client(district="Hải Châu", bedrooms=2.0)
    row = h.bot_edit_requirements(OWNER, cid, need)
    assert row["accepted_bedrooms"] == want, row


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("need", ["cần at least 3 bedrooms", "cần 3 bedrooms or more"])
def test_english_or_more_phrases_store_n_plus(h, need):
    row = h.bot_paste_client(OWNER, f"Anh Tú {need} Hải Châu")
    assert row is not None, h.outbox[-3:]
    assert row["accepted_bedrooms"] == ["3+"], row
    assert row["bedrooms"] == 3, row


# Must stay green (no xfail): what the ruling keeps as "n+".  A fix that looks
# for any "a-b" in the text would wrongly keep an exact 4 next to a budget or
# head-count range.
@pytest.mark.parametrize("need", [
    "cần 4PN", "cần 4PN+", "cần 4 phòng ngủ trở lên", "cần 4PN, ngân sách 15-20tr",
    "cần căn 4PN giá 10-12tr", "cần 4PN cho 2-3 người ở",
])
def test_a_standalone_four_or_or_more_phrase_still_gives_four_plus(h, need):
    row = h.bot_paste_client(OWNER, f"Anh Nam {need} Hải Châu")
    assert row is not None, h.outbox[-3:]
    assert row["accepted_bedrooms"] == ["4+"], row


@pytest.mark.parametrize("need,want", [("cần 1PN hay 2PN", [1, 2]), ("cần 2-3PN", [2, 3])])
def test_small_alternatives_stay_exact(h, need, want):
    row = h.bot_paste_client(OWNER, f"Anh Nam {need} Hải Châu")
    assert row is not None, h.outbox[-3:]
    assert row["accepted_bedrooms"] == want, row


# Must stay green (no xfail): the round 1 Today test asserts only the 200 and
# the id although its name promises the label (G6: name wider than the
# assert).  Gate mutation G1 (db.today._safe_json_list returns []) survived it.
@pytest.mark.parametrize("stored,label", [(["studio", 1], "Studio hoặc 1PN"), (["4+"], "4PN+")])
def test_today_follow_up_line_prints_every_bedroom_choice(h, stored, label):
    cid = h.client(district="Hải Châu", accepted_bedrooms=stored)
    db.update_client(cid, urgency="urgent")
    status, body = h.web("GET", "/api/today")
    assert status == 200, (status, body)
    item = next(f for f in body.get("followups") or [] if f.get("id") == cid)
    # webapp/api.get_today follow-up line: "summary" = _client_summary req_summary
    assert (item.get("summary") or "").startswith(label), item


# ---------------------------------------------------------------- R2
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("text", ["cần 12PN", "nhà 15 phòng ngủ"])
def test_counts_above_ten_are_not_turned_into_or_more(text):
    got = listing_parser.parse_query(text)
    plus = [x for x in (got.get("accepted_bedrooms") or []) if isinstance(x, str) and x.endswith("+")]
    # spec 3.7: "every count ... with n from 4 to 10"; "a count above 10 is left as today"
    assert plus == [], got


# ---------------------------------------------------------------- R3
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_client_form_has_no_hidden_single_bedrooms_path():
    # The form draws no element named "bedrooms" (spec 3.1: the form no longer
    # sends the scalar bedrooms); a code path reachable only from a fabricated
    # event is not product behaviour.  PUT /api/client still accepts a scalar
    # "bedrooms" from old callers (server side, unchanged).
    forms = _src("webapp/static/v2/forms.js")
    pages = _src("webapp/static/v2/pages-forms.js")
    assert "legacyAliases" not in forms and "legacyAliases" not in pages
    assert "__legacy_bedrooms" not in forms and "__legacy_bedrooms" not in pages


# ---------------------------------------------------------------- R4 (round 1 N7)
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_bot_ui_holds_no_bedroom_rule_of_its_own():
    src = _src("broker_clients/feat_clients.py")
    # G8 / R24: the scalar-to-list rule lives in db.client_rules only
    assert not re.search(r"\[\"accepted_bedrooms\"\]\s*=\s*\[int\(", src)
    # spec 3.3: the db layer computes the scalar; no private db helper in the bot
    assert "_bedroom_scalar_from_choices" not in src


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("rel", ["db/client_rules.py", "db/matching.py", "intake/parser.py"])
def test_or_more_choice_is_read_by_the_one_helper(rel):
    # spec 3.7: one helper reads "n+" (db.clients.bedroom_or_more)
    assert 'endswith("+")' not in _src(rel) and "endswith('+')" not in _src(rel)


# ---------------------------------------------------------------- R5 (new)
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_a_row_with_stored_json_text_reads_its_choices():
    from db import client_rules
    # db/client_rules.client_bedroom_choices promises to read a raw row whose
    # accepted_bedrooms is the stored JSON text; the module never imports json,
    # so that branch raises NameError (measured on the live rows, read only).
    try:
        got = client_rules.client_bedroom_choices({"accepted_bedrooms": '["studio", 1]'})
    except NameError as exc:
        got = f"NameError: {exc}"
    assert got == ["studio", 1], got