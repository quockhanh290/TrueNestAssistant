"""UNITREF: two texts that name a different unit code / floor are not the same home (16/11/2026)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "acceptance" / "dupfix"))
from dupfix_common import BROKER, FULL, H, ask, fresh_db, named  # noqa: E402
import db  # noqa: E402
import db.listings as dl  # noqa: E402


@pytest.fixture
def _db(monkeypatch, tmp_path):
    fresh_db(monkeypatch, tmp_path)


def _home(text, n):
    lid = db.create_listing(BROKER, status="submitted", parsed=dict(FULL), raw_text=text,
                            photo_file_ids=[f"ur{n}_0"])
    for i, code in enumerate([H["a"], H["b"]]):
        db.add_photo_hash(lid, f"https://example.com/ur/{n}/{i}.jpg", code, None)
    return lid


def _pair(old_text, new_text):
    old = _home(old_text, 1)
    new = _home(new_text, 2)
    return old, new


@pytest.mark.parametrize("old_text,new_text", [
    ("074 cho thuê căn hộ Sơn Trà", "265 cho thuê căn hộ Sơn Trà"),
    ("Mã căn A1205 view biển", "Mã căn A1206 view biển"),
    ("Căn hộ tầng 5 view biển", "Căn hộ Tầng 12 view biển"),
    ("Apartment B7 view biển", "Apartment B8 view biển") if False else ("Unit 1205 sea view", "Unit 1206 sea view"),
    ("Căn số 12 view biển", "Căn số 34 view biển"),
])
def test_different_explicit_ref_is_not_asked(_db, old_text, new_text):
    old, new = _pair(old_text, new_text)
    assert old not in named(ask(new))


@pytest.mark.parametrize("old_text,new_text", [
    ("074 cho thuê căn hộ Sơn Trà", "Cho thuê căn hộ Sơn Trà"),   # one side has no code
    ("074 cho thuê căn hộ Sơn Trà", "074 cho thuê căn hộ Sơn Trà đẹp"),   # same code
    ("Mã căn A1205 view biển", "view biển đẹp"),
    ("Căn hộ tầng 5", "Căn hộ tầng 5, nội thất đủ"),
])
def test_missing_or_same_ref_still_asked(_db, old_text, new_text):
    old, new = _pair(old_text, new_text)
    assert old in named(ask(new))


def test_mutation_without_guard_goes_red(_db, monkeypatch):
    old, new = _pair("Mã căn A1205 view biển", "Mã căn A1206 view biển")
    assert old not in named(ask(new))
    monkeypatch.setattr(dl, "_refs_conflict", lambda a, b: False)
    assert old in named(ask(new))     # without the guard the old rule asks


def test_refs_conflict_unit():
    assert dl._refs_conflict("Tầng 5", "Floor 12")
    assert not dl._refs_conflict("Tầng 5", "Tầng thứ 5")
    assert not dl._refs_conflict("", "Tầng 5")
