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
    assert text == golden[f"{name}|{lang}"]


def test_code_table_without_ko_zh_ru_is_the_table_of_main():
    """Only ko/zh/ru keys may be added; every other key and value is kept."""
    def strip(node):
        if isinstance(node, dict):
            return {k: strip(v) for k, v in node.items() if k not in KZR}
        if isinstance(node, list):
            return [strip(v) for v in node]
        return node
    main = json.loads(MAIN_CODES.read_text(encoding="utf-8"))
    assert strip(codes_file()) == main
