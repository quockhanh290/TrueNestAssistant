"""The broker's pick page writes bedrooms and area the way a person would: "2 PN · 68 m²", never "2.0 PN · 68.0 m²".

A half square metre keeps one decimal with a Vietnamese comma ("68,5 m²"). Written 04/11/2026 before the fix.
"""
import json
import re
import sqlite3
from contextlib import closing

from cb3_harness import L, T, app, rw, stage, view  # noqa: F401


def _set_numbers(rw, uid, bedrooms, area):
    with closing(sqlite3.connect(rw.path)) as conn:
        rows = conn.execute("SELECT id, parsed FROM tg_listings WHERE broker_id=?", (uid,)).fetchall()
        assert rows, "the broker has no listing in the scene"
        for listing_id, parsed in rows:
            data = json.loads(parsed or "{}")
            data["bedrooms"], data["area_m2"] = bedrooms, area
            conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps(data), listing_id))
        conn.commit()


def _metas(app, rid, uid):
    status, body = view(app, rid, uid)
    assert status == 200, (status, body)
    metas = [h["meta_text"] for h in body["homes"]]
    assert metas, "the pick page lists no home"
    return metas


def test_whole_numbers_stored_as_floats_lose_the_trailing_zero(app, rw):
    s = stage(app, rw)
    _set_numbers(rw, L, 2.0, 68.0)
    for meta in _metas(app, s.rid, L):
        assert not re.search(r"\d\.0\b", meta), meta
        assert re.search(r"(^|\D)2 PN\b", meta), meta
        assert re.search(r"(^|\D)68 m²", meta), meta


def test_a_half_square_metre_keeps_one_decimal_with_a_comma(app, rw):
    s = stage(app, rw)
    _set_numbers(rw, T, 3, 68.5)
    for meta in _metas(app, s.rid, T):
        assert re.search(r"(^|\D)3 PN\b", meta), meta
        assert "68,5 m²" in meta, meta
