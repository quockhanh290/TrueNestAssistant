"""DUPFIX acceptance: the one duplicate rule, case by case (Opus, round 0, 12/11/2026).

Spec: .coord/dupfix/spec.md sections 1 (L1-L4). Owner decision 12/11: "Ảnh khác hẳn thì không báo trùng".
Behaviour only (G10): which old listing the rule names, and by which rule (match_by). Tests named test_control_*
pin behaviour that must not change and are green on main 597c8a8.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupfix -q -p no:cacheprovider
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dupfix_common import H, add, ask, fresh_db, named  # noqa: E402


@pytest.fixture(autouse=True)
def _db(monkeypatch, tmp_path):
    fresh_db(monkeypatch, tmp_path)


# ------------------------------------------------------------------ L1: photos differ -> never the fields rule
def test_l1_both_have_photos_none_near_fields_identical_is_not_a_duplicate():
    old = add([H["a"], H["b"]])
    new = add([H["c"], H["d"]])                     # same street, PN, price, district; other photos
    result = ask(new)
    assert old not in named(result), ("spec L1: both have photo codes and no photo is near, so the fields rule "
                                      "must not name the old home", result)


def test_l1_one_photo_each_none_near_is_not_a_duplicate():
    old = add([H["a"]], building_name="Monarchy")
    new = add([H["e"]], building_name="Monarchy")
    assert old not in named(ask(new)), "spec L1: same building but different photos -> not asked"


def test_control_shared_photos_still_a_duplicate_even_with_a_new_price():
    old = add([H["a"], H["b"], H["c"]])
    new = add([H["a"], H["b"], H["f"]], price_vnd=15_000_000)      # repost with a new price (DUPUPDATE u3)
    result = ask(new)
    assert result and result["id"] == old and result.get("match_by") == "photo", result


def test_control_identical_text_still_a_duplicate():
    import db
    old = add([H["a"]])
    text = db.get_listing(old)["raw_text"]
    new = db.create_listing(7401, status="submitted", parsed=dict(db.get_listing(old)["parsed"]),
                            raw_text=text, photo_file_ids=["dft_x"])
    db.add_photo_hash(new, "https://example.com/dupfix/text.jpg", H["k"])
    result = ask(new)
    assert result and result["id"] == old and result.get("match_by") == "text", result


# ------------------------------------------------------------------ L2: fields only when one side has no codes
def test_control_new_without_photo_codes_full_fields_match_is_a_duplicate():
    old = add([H["a"]])
    new = add([])                                   # photos not hashed yet
    result = ask(new)
    assert result and old in named(result) and result.get("match_by") == "fields", result


def test_control_same_building_without_photo_codes_is_a_duplicate():
    old = add([H["a"]], street=None, building_name="Monarchy")
    new = add([], street=None, building_name="Monarchy")
    result = ask(new)
    assert result and old in named(result), result


@pytest.mark.parametrize("side", ["new", "old"])
def test_l2_missing_street_on_one_side_is_not_a_duplicate(side):
    old = add([H["a"]], drop=("street",) if side == "old" else ())
    new = add([], drop=("street",) if side == "new" else ())
    assert old not in named(ask(new)), (f"spec L2: street missing on the {side} side, no building -> not asked")


@pytest.mark.parametrize("field", ["bedrooms", "price_vnd"])
@pytest.mark.parametrize("side", ["new", "old"])
def test_l2_missing_bedrooms_or_price_on_one_side_is_not_a_duplicate(field, side):
    old = add([H["a"]], drop=(field,) if side == "old" else ())
    new = add([], drop=(field,) if side == "new" else ())
    assert old not in named(ask(new)), f"spec L2: {field} unknown on the {side} side -> not asked"


def test_l2_same_district_other_street_is_not_a_duplicate():
    old = add([H["a"]], street="Đường Võ Nguyên Giáp")
    new = add([])
    assert old not in named(ask(new))


def test_l2_both_without_codes_still_needs_the_full_fields():
    old = add([], drop=("street",))
    new = add([], drop=("street",))
    assert old not in named(ask(new)), "spec L2: district + PN + price without a street or building is not enough"


# ------------------------------------------------------------------ L3a: a photo on >= 3 other listings
def test_l3_photo_on_three_other_listings_does_not_count():
    building = H["m"]
    for own, street in ((H["b"], "Đường Lê Văn Duyệt"), (H["c"], "Đường Ngô Quyền"), (H["d"], "Đường Phạm Văn Đồng")):
        add([building, own], street=street, price_vnd=30_000_000, bedrooms=3)
    old = add([building, H["e"]])                  # the old home also shows the building photo
    new = add([building, H["f"]])                  # same fields as old, only the building photo in common
    result = ask(new)
    assert old not in named(result), ("spec L3a: the only shared photo is on >= 3 other listings of the broker, so it "
                                      "is not a shared photo; both have codes -> no fields rule either", result)
    assert not result, result


def test_control_photo_on_two_other_listings_still_counts():
    """The same home posted twice before (two agencies): the third post must still be asked (spec 1, L3 numbers)."""
    first = add([H["m"], H["n"]])
    second = add([H["m"], H["n"]])
    new = add([H["m"], H["n"], H["p"]])
    result = ask(new)
    assert result and result.get("match_by") == "photo" and result["id"] in (first, second), result


# ------------------------------------------------------------------ L3b: flat photos
@pytest.mark.parametrize("flat", ["0000000000000000", "0000000000000007", "ffffffffffffffff"])
def test_l3_flat_photo_does_not_count(flat):
    old = add([flat, H["a"]])
    new = add([flat, H["b"]])                      # only the flat photo in common, fields identical
    result = ask(new)
    assert old not in named(result), ("spec L3b: a flat photo (<= 8 or >= 56 one-bits) is not a shared photo "
                                      "(E2EGF 597c8a8: flat photos all hash 0)", result)


def test_control_two_real_shared_photos_beside_a_flat_one():
    old = add(["0000000000000000", H["a"], H["b"]])
    new = add(["0000000000000000", H["a"], H["b"]], price_vnd=13_000_000)
    result = ask(new)
    assert result and result["id"] == old and result.get("match_by") == "photo", result


# ------------------------------------------------------------------ L4 kept
def test_control_one_shared_photo_with_clashing_district_is_not_proof():
    old = add([H["a"], H["b"]], district="Ngũ Hành Sơn", street="Đường An Thượng 38")
    new = add([H["a"], H["c"]], street="Đường An Cư 5")
    assert old not in named(ask(new))
