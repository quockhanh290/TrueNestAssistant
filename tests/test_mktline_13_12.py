"""MKTLINE 13/12 (Khanh): the request confirmation / saved card drops the area price line when no cell has enough data
(like the two-hour message); with data the price line stays. No replacement sentence, no doubled blank line."""
import sqlite3
from contextlib import closing

import pytest

FIELDS = {"max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2,
          "areas": [{"name": "Hải Châu", "district": "Hải Châu", "ward": None}],
          "district": "Hải Châu", "ward": None, "max_brokers": 5}
NONE = {"vi": "Chưa đủ dữ liệu giá khu này.", "en": "Not enough price data for this area yet."}


def _store(monkeypatch, tmp_path, n):
    path = tmp_path / "market_cells.db"
    monkeypatch.setenv("MARKET_CELLS_PATH", str(path))
    with closing(sqlite3.connect(str(path))) as conn:
        conn.executescript("""
            CREATE TABLE market_points (source TEXT NOT NULL, district_key TEXT NOT NULL, bedrooms INTEGER,
                property_type TEXT, price_vnd INTEGER NOT NULL, day TEXT NOT NULL);
            CREATE TABLE market_basis (source TEXT PRIMARY KEY, as_of TEXT, rows_read INTEGER NOT NULL,
                rows_used INTEGER NOT NULL, built_at REAL NOT NULL);""")
        conn.executemany("INSERT INTO market_points VALUES (?,?,?,?,?,?)",
                         [(src, "hai chau", 2, "apartment", 10_000_000 + 250_000 * i, "2026-11-02")
                          for i in range(n) for src in ("facebook", "nhatot")])
        conn.executemany("INSERT INTO market_basis VALUES (?,?,?,?,?)",
                         [(src, "2026-11-02", n, n, 1.0) for src in ("facebook", "nhatot")])
        conn.commit()


def _cards(monkeypatch, lang):
    from db import renter
    from renter import feat_renter
    monkeypatch.setattr(renter, "get_request", lambda rid: {"id": "req:abc", "parsed_fields": dict(FIELDS), "expires_at": 1_800_000_000})
    saved, _ = feat_renter._saved_view("req:abc", lang)
    draft = {"language": lang, "token": "tok", "step": "summary", "parsed_fields": dict(FIELDS)}
    step, _ = feat_renter._step_view(draft)
    return saved, step


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_without_enough_data_the_line_is_gone_and_no_double_blank(monkeypatch, tmp_path, lang):
    _store(monkeypatch, tmp_path, 9)
    for body in _cards(monkeypatch, lang):
        assert NONE[lang] not in body and "price data" not in body.lower() and "dữ liệu giá" not in body
        assert "\n\n\n" not in body, repr(body)


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_without_a_store_the_line_is_gone(monkeypatch, tmp_path, lang):
    monkeypatch.setenv("MARKET_CELLS_PATH", str(tmp_path / "missing.db"))
    for body in _cards(monkeypatch, lang):
        assert NONE[lang] not in body and "\n\n\n" not in body


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_with_enough_data_the_price_line_shows(monkeypatch, tmp_path, lang):
    _store(monkeypatch, tmp_path, 12)
    from geo import market_cells
    line = market_cells.area_price_line(FIELDS, lang)
    assert line
    for body in _cards(monkeypatch, lang):
        assert line in body and NONE[lang] not in body and "\n\n\n" not in body
