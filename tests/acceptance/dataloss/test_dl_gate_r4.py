"""DATALOSS gate round 4: pins for the empty-value defect of the expected
check (webapp/api.py, the expected/409 comparison): the furnishing branch runs
before the empty-value step, and [] is not treated as empty.  Measured by the
gate probe (scratchpad probe4: test_p7.py).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Rule: when the form sends an expected value, [] / "" / None / "null" are all
"empty" and equal to each other, for every field, before any field branch.
  - XF: a listing with nothing stored for furnishing / amenities / highlights,
    the form sends a new value with expected "" or [] -> must be 200 and save
    (today: false 409).
  - control (no XF): a real conflict (stored value differs from a non-empty or
    empty expected) still gives 409; expected [] with stored [] saves.
"""
import json
import sqlite3
from contextlib import closing

import pytest

from dl_harness import Harness, stored



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _set_parsed(h, lid, drop=(), **over):
    """Write parsed directly (old rows, or rows with no value for a field)."""
    with closing(sqlite3.connect(h.db_path)) as conn:
        row = conn.execute("SELECT parsed FROM tg_listings WHERE id = ?", (lid,)).fetchone()
        parsed = json.loads(row[0])
        for k in drop:
            parsed.pop(k, None)
        parsed.update(over)
        conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                     (json.dumps(parsed, ensure_ascii=False), lid))
        conn.commit()
    for k in drop:
        assert stored(lid).get(k) in (None, "", []), f"setup: {k} still stored {stored(lid).get(k)!r}"
    for k, v in over.items():
        assert stored(lid).get(k) == v, f"setup: {k} not stored as {v!r}"
    return lid


def _put(h, lid, name, value, expected):
    return h.web("PUT", f"/api/listing/{lid}", {"fields": {name: value}, "expected": {name: expected}})


# ============================================ the three false 409s (XF)

def test_furnishing_with_nothing_stored_and_expected_blank_saves(h):
    lid = _set_parsed(h, h.listing(), drop=["furnishing"])
    status, body = _put(h, lid, "furnishing", "full", "")
    assert status == 200, f"stored None vs expected '' refused: {status} {str(body)[:200]}"
    assert stored(lid).get("furnishing") in ("full", "fully_furnished"), (
        f"furnishing not saved: {stored(lid).get('furnishing')!r}")


def test_amenities_with_nothing_stored_and_expected_empty_list_saves(h):
    lid = _set_parsed(h, h.listing(), drop=["amenities"])
    status, body = _put(h, lid, "amenities", ["pool"], [])
    assert status == 200, f"stored None vs expected [] refused: {status} {str(body)[:200]}"
    assert "pool" in (stored(lid).get("amenities") or []), (
        f"amenities not saved: {stored(lid).get('amenities')!r}")


def test_highlights_with_nothing_stored_and_expected_empty_list_saves(h):
    lid = _set_parsed(h, h.listing(), drop=["highlights"])
    status, body = _put(h, lid, "highlights", ["gần biển"], [])
    assert status == 200, f"stored None vs expected [] refused: {status} {str(body)[:200]}"
    assert "gần biển" in (stored(lid).get("highlights") or []), (
        f"highlights not saved: {stored(lid).get('highlights')!r}")


# ================================================== controls (no XF)

def test_amenities_stored_differs_from_empty_expected_still_conflicts(h):
    """Empty expected is not a wildcard: stored ['gym'] vs expected [] is a
    real conflict and must keep the stored value."""
    lid = _set_parsed(h, h.listing(), amenities=["gym"])
    status, body = _put(h, lid, "amenities", ["pool"], [])
    assert status == 409, f"a real amenities conflict was saved: {status} {str(body)[:200]}"
    assert stored(lid).get("amenities") == ["gym"], f"stored value lost: {stored(lid).get('amenities')!r}"


def test_amenities_expected_empty_list_and_stored_empty_list_saves(h):
    lid = _set_parsed(h, h.listing(), amenities=[])
    status, body = _put(h, lid, "amenities", ["pool"], [])
    assert status == 200, f"stored [] vs expected [] refused: {status} {str(body)[:200]}"
    assert "pool" in (stored(lid).get("amenities") or []), (
        f"amenities not saved: {stored(lid).get('amenities')!r}")
