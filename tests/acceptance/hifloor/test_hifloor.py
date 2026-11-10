"""HIFLOOR (Khanh 10/11, #44): broker templates write "- High floor 2" meaning floor 2. The AI renders it "tầng cao".
Rule: "tầng cao" is dropped (reason starts with "overclaim_") when the post's "high floor" phrase is followed by a
floor number <= 3. A number >= 4, a room count ("2 bedrooms", "2BR", "2PN"), or no number keeps "tầng cao".
The literal floor ("tầng 2") is always kept. Deterministic, no AI.
"""
import pytest

from db import rawdesc as R

PRE = pytest.mark.xfail(strict=True, reason="HIFLOOR pre-code")


def _template(line):
    return ("For rent apartment An Thuong\n- 2 bedrooms, fully furnished\n" + line +
            "\n- Price: 12 million/month\n- Pet friendly")


def _kept(vi, quote, line):
    raw = _template(line)
    src = R.filtered_source(raw)
    kept, drops = R.check_features([{"vi": vi, "quote": quote}], source=src, raw_text=raw, known={})
    return [k["vi"] for k in kept], drops


def _assert_dropped(vi, quote, line):
    kept, drops = _kept(vi, quote, line)
    assert kept == [], (kept, drops)
    assert any(k.startswith("overclaim_") for k in drops), drops


def _assert_kept(vi, quote, line):
    kept, drops = _kept(vi, quote, line)
    assert kept == [vi], (kept, drops)


# --------------------------------------------------------------------------- drop: high floor + number <= 3
@PRE
@pytest.mark.parametrize("line,quote", [
    ("- High floor 2", "High floor 2"),
    ("- High floor 3", "High floor 3"),
    ("- High floor 1", "High floor 1"),
    ("- High-floor 2", "High-floor 2"),
    ("- High floor: 2", "High floor: 2"),
])
def test_high_floor_small_number_drops_tang_cao(line, quote):
    _assert_dropped("căn hộ tầng cao", quote, line)


# --------------------------------------------------------------------------- keep
@pytest.mark.parametrize("line,quote", [
    ("- High floor 2", "High floor 2"),
    ("- High floor 3", "High floor 3"),
])
def test_literal_floor_number_is_kept(line, quote):
    vi = "căn hộ ở " + ("tầng 2" if "2" in line else "tầng 3")
    _assert_kept(vi, quote, line)


@pytest.mark.parametrize("line,quote", [
    ("- High floor 4", "High floor 4"),
    ("- High floor 12", "High floor 12"),
    ("- High floor (floor 25)", "High floor (floor 25)"),
    ("- High floor", "High floor"),
    ("- High floor, 2 bedrooms", "High floor"),
    ("- High floor 2 bedrooms", "High floor 2 bedrooms"),
    ("- High floor 2BR", "High floor 2BR"),
    ("- High floor 2PN", "High floor 2PN"),
])
def test_high_floor_without_small_floor_keeps_tang_cao(line, quote):
    _assert_kept("căn hộ tầng cao", quote, line)
