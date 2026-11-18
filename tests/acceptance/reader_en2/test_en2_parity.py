"""READER-EN2 acceptance, part C: the bot paste, the web parse and the bot
requirement edit read the same English area (gate round 0, rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Owner Q1/Q2 (23/10/2026): a place on two units and the beach store both
districts in accepted_areas, no district, no ward (test_en2_two_areas.py).
Rule R17: the texts below hold 5 must-read and 4 must-stay-empty cases.
"""
import pytest

from en2_harness import Harness, row_areas


BASE = "Khách {name} {phone}: 2PN, {tail}"
ST, HC, NHS = "Sơn Trà", "Hải Châu", "Ngũ Hành Sơn"
NOTHING = (None, None, frozenset())
# Cập nhật 17/11 theo V6.5 981e8846: địa danh đứng riêng -> các phường trong bán kính (3 km khi "near/close to").
AH, HCU, TK = "An Hải", "Hòa Cường", "Thanh Khê"
NEAR_BRIDGE = (None, None, frozenset({AH, HCU, HC, TK}))
TEXTS = [
    ("near My Khe beach", (None, None, frozenset({AH, HC, NHS}))),
    ("close to Dragon Bridge", NEAR_BRIDGE),
    ("near the beach", (None, None, frozenset({ST, NHS}))),
    ("near Marble Mountains", (NHS, NHS, frozenset())),
    ("in FPT City", (None, None, frozenset({"Hòa Xuân", NHS}))),   # 5 km quanh FPT City
    ("near a nice park", NOTHING),
    ("anywhere except My Khe beach", NOTHING),
    ("10 min to the bridge", NOTHING),
    ("does not need to be by the beach", NOTHING),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_bot_paste_and_web_parse_give_the_same_area(h):
    """Cập nhật 17/11 theo V6.5 981e8846 (kỳ vọng My Khe / Dragon Bridge)."""
    for n, (tail, expected) in enumerate(TEXTS):
        text = BASE.format(name=f"Lan{n}", phone=f"0905222{300 + n:03d}", tail=tail)
        saved = h.paste_client(text)
        assert saved is not None, tail
        web = row_areas(h.web_requirements(text))
        assert row_areas(saved) == web, (tail, row_areas(saved), web)
        assert web == expected, (tail, web)


def test_bot_requirement_edit_reads_an_english_place(h):
    """db/client_rules.py:143-158 merge_requirements: an edit that names an
    English place replaces the area; an edit without a place keeps it.
    Cập nhật 17/11 theo V6.5 981e8846: "close to Dragon Bridge" -> các phường trong 3 km."""
    saved = h.paste_client(BASE.format(name="Mai", phone="0905222320", tail="dưới 15tr"))
    assert saved is not None and row_areas(saved) == NOTHING, row_areas(saved)
    edited = h.edit_requirements(saved["id"], "2PN dưới 15tr, near Marble Mountains")
    assert edited.get("district") == NHS, edited.get("district")
    kept = h.edit_requirements(saved["id"], "2PN dưới 12tr")
    assert kept.get("district") == NHS, kept.get("district")
    two = h.edit_requirements(saved["id"], "2PN dưới 12tr, close to Dragon Bridge")
    assert row_areas(two) == NEAR_BRIDGE, row_areas(two)
