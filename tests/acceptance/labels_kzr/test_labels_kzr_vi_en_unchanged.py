"""LABELS-KZR guard: vi and en stay byte for byte as on main d6936a2.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

These are regression guards, not xfail: they pass on main and must keep
passing (spec _spec_labels_kzr.md section F). The golden posts were produced
on main d6936a2 through POST /api/post/<id>/generate (webapp/server.py:317)
with this folder's fixtures; codes_main_d6936a2.json is data/listing_codes.json
of main d6936a2 copied unchanged.
"""
import json
from pathlib import Path

import pytest

from kzr_harness import FIXTURES, GOLDEN, KZR, Harness, codes_file

HERE = Path(__file__).resolve().parent
MAIN_CODES = HERE / "codes_main_d6936a2.json"
EN_LOCATION_LINES = {
    "apartment_full": ("🏠 2BR Apartment for Rent — Toa A, An Hai, Son Tra",
                       "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"),
    "villa_every_view_amenity": ("🏠 4BR Villa for Rent — Toa A, An Hai, Son Tra",
                                  "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"),
    "house_empty": ("🏠 3BR House for Rent — Toa A, An Hai, Son Tra",
                    "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"),
    "commercial": ("🏠 Commercial for Rent — Toa A, An Hai, Son Tra",
                   "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"),
    "room": ("🏠 1BR Room for Rent — Toa A, An Hai, Son Tra",
             "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"),
    "studio": ("🏠 Studio for Rent — Toa A, An Hai, Son Tra",
               "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"),
}


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.mark.parametrize("name,lang", [(n, l) for n in FIXTURES for l in ("vi", "en")])
def test_vi_and_en_posts_are_unchanged_byte_for_byte(h, name, lang):
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    uid = h.broker(99000 + list(FIXTURES).index(name) * 2 + (lang == "en"))
    text = h.web_post(uid, h.listing(uid, name), lang)
    expected = golden[f"{name}|{lang}"]
    if lang == "en":
        # POSTLANG D1 changes only the place-bearing title/address lines.
        lines = expected.splitlines()
        lines[0], lines[2] = EN_LOCATION_LINES[name]
        expected = "\n".join(lines)
    assert text == expected


def test_code_table_without_ko_zh_ru_is_the_table_of_main():
    """Only ko/zh/ru keys may be added; every other key and value is kept."""
    def strip(node):
        if isinstance(node, dict):
            return {k: strip(v) for k, v in node.items() if k not in KZR}
        if isinstance(node, list):
            return [strip(v) for v in node]
        return node
    main = json.loads(MAIN_CODES.read_text(encoding="utf-8"))
    current = strip(codes_file())
    current.pop("alley_info", None)  # LOCFORM Khanh 08/11: new code table alley_info added to listing_codes.json
    assert current == main
