"""REQSPECS-CLEAN2 acceptance (gate round 0, 23/10/2026): a contract term glued to the number.

Written by the gate. Codex must not edit this file (R21).
Gap 1, left by REQSPECS-CLEAN round 3 (commit 956a648 message, last sentence, and
tests/acceptance/reqspecs_clean/test_rc_gate_r3.py:13-16): parser.parse_deposit_lease reads
"hd" only as a whole word (parser.py:484 on dae7379), so "HĐ1 năm" reads empty while the spaced
"HĐ 1 năm" reads 12 and d6936a2 read 12. Rule: the glued form reads exactly as the spaced form.
The years reader keeps its guards: the "full HD" screen shape, a letter glued before "hd"
(FHD, UHD), the 60 month cap and an explicit minimum all win as they do for the spaced form.
Measured on the 9,960 RentInDanang posts read only: 0 posts have "hd" glued to a digit.
Synthetic phrases only.
"""
import pytest

from intake import parser


def _lease(text):
    return parser.parse_listing(text)["fields"].get("min_lease_months")


# Must read: each value equals what the spaced form reads on dae7379
# ("HĐ 1 năm" 12, "HĐ 1,5 năm" 18, "HĐ 1năm" 12, "HD 1 nam" 12; measured 23/10).
MUST_READ = [
    ("HĐ1 năm", 12),
    ("hđ2 năm", 24),
    ("Giá 9tr, HĐ2 năm", 24),
    ("HD1 nam", 12),
    ("HĐ1năm", 12),
    ("HĐ1,5 năm", 18),
    ("HĐ1 năm\nCọc 1 tháng", 12),
]


@pytest.mark.parametrize("text,months", MUST_READ, ids=[t for t, _ in MUST_READ])
def test_rc2_glued_contract_term_reads_like_the_spaced_form(text, months):
    # PINNED: red on dae7379 (reads None for every case).
    assert _lease(text) == months, text


# R17: as many must-stay-empty probes as must-read probes. Each one is empty on dae7379
# and on the spaced form ("Full HD 1 năm", "HĐ 6 năm", "HĐ 1-2 năm" read None).
MUST_STAY_EMPTY = [
    "full HD1 năm",
    "Full HD2 năm",
    "FHD1 năm",
    "UHD1 năm",
    "HĐ6 năm",
    "HĐ1-2 năm",
    "HD1080",
]


@pytest.mark.parametrize("text", MUST_STAY_EMPTY)
def test_rc2_glued_fix_keeps_the_guards(text):
    assert _lease(text) is None, text


def test_rc2_explicit_minimum_still_wins_over_a_glued_term():
    # parser.py:470-471 on dae7379: years never override an explicit minimum-month value.
    assert _lease("Thuê tối thiểu 6 tháng, HĐ1 năm") == 6
    assert _lease("HĐ 1 năm") == 12
    assert _lease("HĐ6 tháng") == 6
