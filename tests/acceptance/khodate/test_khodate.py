"""KHODATE (Khanh 21/11/2026, .coord/khoreview/spec.md mục 17, D35): a move-in date must reach /kho, phone numbers
must still never reach it.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything here (R21).

Red on main, for one reason: db/public_stock.py:29 _LONG_DIGITS = r"\\d[\\d .\\-]{6,}\\d" matches an ISO date
("2026-12-01" = 8 digits joined by '-'), so _clean() turns available_from into None and drops any text holding an
ISO date. The phone cases below are guards: they are green on main and must stay green after the fix.
Every test gets its own temporary SQLite file (tmp_path); the real broker_bot.db is never opened."""
import json
import pathlib
import re
import sqlite3
import sys
import time
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
A = 9201
POST_PHONE = "0909999999"


def _parsed(**over):
    parsed = {
        "price_vnd": 12_000_000, "primary_phone": POST_PHONE, "district": "Hải Châu", "ward": "Hải Châu",
        "bedrooms": 2, "bathrooms": 2, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-12-01", "min_lease_months": 6, "deposit_months": 1, "pet_policy": "no",
        "area_m2": 65, "floor_number": 5, "management_fee": 0, "balcony_direction": "east",
        "electricity_price": 3500, "water_price": 20000,
        "amenities": ["pool", "gym", "elevator", "parking", "security", "washer"],
        "highlights": ["river view", "new building", "near market"],
    }
    parsed.update(over)
    return parsed


@pytest.fixture
def db(tmp_path, monkeypatch):
    from core import config
    from db import core
    path = str(tmp_path / "khodate.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    assert str(pathlib.Path(path).resolve()).lower() != REAL_DB
    core.init_db(path)
    now = time.time()
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("INSERT INTO brokers(user_id, name, display_name, phone, created_at, updated_at)"
                     " VALUES (?,?,?,?,?,?)", (A, "Linh Nguyen", "Linh Nguyen", "0901234567", now, now))
        conn.commit()
    return path


def _add(path, lid, **over):
    # KHO-RULE card gate (db/public_stock.py card_eligible): at least 5 public web photos.
    entries = [{"id": f"p{lid}_{i}", "telegram_file_id": f"f{lid}_{i}", "web_url": f"https://img.example/{lid}_{i}.jpg"}
               for i in range(6)]
    now = time.time()
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            "INSERT INTO tg_listings(id, broker_id, raw_text, photos, parsed, status, created_at, updated_at,"
            " photo_hashes) VALUES (?,?,?,?,?,?,?,?,?)",
            (lid, A, f"raw post {POST_PHONE}", json.dumps(entries), json.dumps(_parsed(**over), ensure_ascii=False),
             "submitted", now, now, "{}"))
        conn.commit()
    return lid


def _entry(path, lid):
    from db import public_stock
    found = [e for e in public_stock.public_stock(path) if e["id"] == lid]
    assert found, f"fixture {lid} is not on the kho (check eligibility, not the date rule)"
    return found[0]


@pytest.mark.parametrize("value", ["2026-12-01", "2027-01-15", "01/12/2026", "1/12"])
def test_available_from_reaches_the_kho_in_every_written_form(db, value):
    from db import listing_rules, public_stock
    _add(db, "kd", available_from=value)
    from db.listings import _listing_dict
    with closing(sqlite3.connect(db)) as conn:
        conn.row_factory = sqlite3.Row
        row = _listing_dict(conn.execute("SELECT * FROM tg_listings WHERE id='kd'").fetchone())
    assert public_stock.eligible(row), f"{value!r}: listing not eligible ({listing_rules.listing_quality(row)})"
    assert _entry(db, "kd")["available_from"] == value


def test_iso_date_reaches_the_json_the_page_reads(db):
    from db import public_stock
    _add(db, "kd")
    data = json.loads(public_stock.public_stock_json(db))
    assert data[0]["available_from"] == "2026-12-01"


@pytest.mark.parametrize("text", ["Trống từ 2026-12-01", "Trống từ 01/12/2026", "Dọn vào 1/12",
                                  "Hợp đồng 2026-12-01 - 2027-06-01"])
def test_a_highlight_with_a_date_is_kept(db, text):
    _add(db, "kd", highlights=["river view", text])
    assert _entry(db, "kd")["highlights"] == ["river view", text]


@pytest.mark.parametrize("text", ["Gọi 0909999999", "0909 999 999", "0909.999.999", "0909-999-999",
                                  "+84 909 999 999", "+84909999999", "(+84) 909.999.999", "Zalo 0905 123 456",
                                  "20261201"])
def test_a_phone_is_still_dropped(db, text):
    _add(db, "kd", highlights=["river view", text], amenities=["pool", text])
    entry = _entry(db, "kd")
    assert entry["highlights"] == ["river view"] and entry["amenities"] == ["pool"], text


@pytest.mark.parametrize("text", ["Trống 2026-12-01, gọi 0909999999", "01/12/2026 0909 999 999",
                                  "2026-12-01 +84 909 999 999", "1/12 liên hệ 0909.999.999"])
def test_a_text_with_a_date_and_a_phone_is_dropped(db, text):
    _add(db, "kd", highlights=["river view", text])
    assert _entry(db, "kd")["highlights"] == ["river view"], text


def test_no_phone_and_no_eight_digit_run_in_the_public_json(db):
    from db import public_stock
    _add(db, "kd", highlights=["Trống từ 2026-12-01", "Gọi 0909999999", "+84 909 999 999",
                               "Trống 01/12/2026 gọi 0905 123 456"])
    raw = public_stock.public_stock_json(db)
    assert POST_PHONE not in raw and "909 999 999" not in raw and "0905 123 456" not in raw
    assert not re.search(r"(?<!\d)(0|84)\d{8,10}(?!\d)", raw)                    # no phone-shaped run (price is not)
    assert "2026-12-01" in raw
