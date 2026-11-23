"""KHO PUBLIC harness: a temporary SQLite file (real schema), listings written straight into it.
Not the CB3 world: /kho never touches renters, so the fixture is only brokers + tg_listings."""
import json
import os
import sqlite3
import sys
import time
from contextlib import closing

import pytest

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from db import core  # noqa: E402

A, B, C, D = 9001, 9002, 9003, 9004
NAMES = {A: "Linh Nguyen", B: "Tuan Tran", C: "Hoa Le", D: "Nam Pham"}
PHONES = {A: "0901234567", B: "0912345678", C: "0923456789", D: "0934567890"}
HASH = [0x0123456789ABCDEF, 0xFEDCBA9876543210, 0x0F0F0F0F0F0F0F0F, 0x3C3C3C3C3C3C3C3C]


def flip(value, bits):
    for i in range(bits):
        value ^= 1 << (i * 7)
    return value


def good_parsed(**over):
    parsed = {
        "price_vnd": 12_000_000, "primary_phone": "0909999999", "district": "Hải Châu", "ward": "Thạch Thang",
        "bedrooms": 2, "bathrooms": 2, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-12-01", "min_lease_months": 6, "deposit_months": 1, "pet_policy": "no",
        "area_m2": 65, "floor_number": 5, "management_fee": 0, "balcony_direction": "east",
        "electricity_price": 3500, "water_price": 20000,
        "amenities": ["pool", "gym", "elevator", "parking", "security", "washer"],
        "highlights": ["river view", "new building", "near market"],
        "street": "Bach Dang", "building_name": "Secret Tower", "location": "12 Bach Dang",
    }
    parsed.update(over)
    return parsed


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "kho_public.db")
    core.init_db(path)
    now = time.time()
    with closing(sqlite3.connect(path)) as conn:
        for uid in (A, B, C, D):
            conn.execute("INSERT INTO brokers(user_id, name, display_name, phone, created_at, updated_at)"
                         " VALUES (?,?,?,?,?,?)", (uid, NAMES[uid], NAMES[uid], PHONES[uid], now, now))
        conn.commit()
    return path


def add(path, lid, broker, hashes=(), photos=5, status="submitted", **over):
    """One listing written straight into tg_listings. KHO-RULE (spec .coord/kho-rule/spec.md 2.L lines 222-228, 3.6
    line 318, 8 line 468): the card needs 5 photos with web_url, so every photo has a synthetic public CDN url next to
    its Telegram file id (default 5; was 4 Telegram-only photos, which now empties the kho). The dHashes in `hashes`
    stay keyed apart from these urls, so they drive rule F without dropping card photos."""
    parsed = good_parsed(**over)
    entries = [{"id": f"p{lid}_{i}", "telegram_file_id": f"f{lid}_{i}",
                "web_url": f"https://cdn.truenest.test/pub/{lid}/{i}.jpg"} for i in range(photos)]
    hashed = {f"u{lid}_{i}": "%016x" % value for i, value in enumerate(hashes)}
    now = time.time()
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            "INSERT INTO tg_listings(id, broker_id, raw_text, photos, parsed, status, created_at, updated_at,"
            " photo_hashes) VALUES (?,?,?,?,?,?,?,?,?)",
            (lid, broker, "raw post 0909999999", json.dumps(entries), json.dumps(parsed, ensure_ascii=False),
             status, now, now, json.dumps(hashed)))
        conn.commit()
    return lid
