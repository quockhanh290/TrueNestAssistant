"""PINGEO 09/12: tha ghim / doi ban kinh o mini app khach -> quan lay tu hinh hoc, KHONG goi AI (Khanh duyet 09/12).
Chay: python -m pytest tests/test_pingeo_09_12.py -q --timeout=120
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as dt
import time

import pytest

from renter import renter_rules as rules

NOW = dt.datetime(2026, 12, 9, 5, 0, tzinfo=dt.timezone.utc)


def _boom(*args, **kwargs):
    raise AssertionError("the pin must not call the AI reader")


@pytest.fixture
def with_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    monkeypatch.setattr(rules.demand_ai, "read_demand_ex", _boom)
    monkeypatch.setattr(rules.demand_ai, "read_demand", _boom, raising=False)


def test_read_pin_never_calls_the_ai_even_with_a_key(with_key):
    result = rules.read_pin(5, 16.0544, 108.2472, 2, NOW, "vi")
    assert result["ok"] is True


@pytest.mark.parametrize("lat,lon,km,expected", [
    (16.0544, 108.2472, 2, ["Sơn Trà", "Hải Châu"]),          # My Khe beach, Hai Chau centre 3.1 km (inside 2 + 1)
    (16.0678, 108.2208, 1, ["Hải Châu", "Sơn Trà"]),          # Han market, 1 km + 1 km buffer
    (16.0613, 108.2270, 1, ["Hải Châu", "Sơn Trà"]),          # Dragon bridge, on the border
    (15.8800, 108.3300, 2, []),                               # Hoi An: no district of the six
    (16.0678, 108.2208, 3, ["Hải Châu", "Sơn Trà", "Thanh Khê"]),
    (16.0030, 108.2630, 2, ["Ngũ Hành Sơn"]),                 # Marble Mountains
    (16.0700, 108.1500, 2, ["Liên Chiểu"]),                   # Hoa Khanh (Hoa Vang is not a pick-able area)
    (16.0439, 108.1990, 1, ["Cẩm Lệ", "Thanh Khê", "Hải Châu"]),  # airport, near a border
])
def test_areas_come_from_the_geometry(with_key, lat, lon, km, expected):
    assert rules.read_pin(5, lat, lon, km, NOW, "vi")["areas"] == expected


def test_areas_are_standard_names_and_unique(with_key):
    for km in (1, 2, 3):
        areas = rules.read_pin(5, 16.0439, 108.1990, km, NOW)["areas"]
        assert areas and len(areas) == len(set(areas))
        assert all(name in rules.AREA_KEYS.values() for name in areas)


def test_other_fields_and_errors_are_unchanged(with_key):
    result = rules.read_pin(5, 16.0544, 108.2472, 2, NOW, "vi")
    assert result["near"] == {"lat": 16.054, "lon": 108.247, "radius_m": 2000}
    assert result["sentence"].startswith("Cần thuê chỗ ở ") and "bán kính 2 km" in result["sentence"]
    assert rules.read_pin(5, 16.0544, 108.2472, 10.5, NOW)["reason"] == "out_of_range"
    assert rules.read_pin(5, 10.8, 106.7, 2, NOW)["reason"] == "outside"


def test_read_pin_is_fast(with_key):
    rules.read_pin(5, 16.0544, 108.2472, 2, NOW)       # warm the catalogue
    start = time.perf_counter()
    for _ in range(5):
        rules.read_pin(5, 16.0544, 108.2472, 2, NOW)
    assert (time.perf_counter() - start) / 5 < 0.2
