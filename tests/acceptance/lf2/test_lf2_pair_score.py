"""LF2 acceptance: the pure image-pair score, same formulas as RID.

Spec .coord/lf2/spec.md section 7.  ACCEPTANCE FILE (R21).
Source of every formula: D:/RentInDanang/DanangRental/rental-leads/nhatot_pipeline/src/nhatot/semantic_image_matcher.py
  :346-351 similarities = L @ R.T; chamfer_ab = mean(max over each row); chamfer_ba = mean(max over each column);
           score = min(chamfer_ab, chamfer_ba)
  :352-364 greedy one-to-one matching on (similarity, i, j) sorted descending
  :365-376 best = first selected; top3_mean = mean of the first 3 selected, 0.0 when fewer than 3;
           pairs_above = number of SELECTED similarities >= pair_similarity (0.88, config_nhatot.yaml:34)
  :341-345 either side empty -> all scores 0.0, image counts kept
Pure function: no DB, no numpy needed (requirements.txt has no numpy).
"""
import math

import pytest

KEYS = {"best", "score", "chamfer_ab", "chamfer_ba", "top3_mean", "pairs_above", "left_images", "right_images"}


def _ps():
    from db import photo_similarity as ps   # spec 7
    return ps


def test_two_by_two_hand_computed():
    ps = _ps()
    left = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    right = [[1.0, 0.0, 0.0], [0.0, 0.6, 0.8]]
    out = ps.pair_score(left, right)
    assert set(out) == KEYS
    assert out["chamfer_ab"] == pytest.approx(0.8)
    assert out["chamfer_ba"] == pytest.approx(0.8)
    assert out["score"] == pytest.approx(0.8)
    assert out["best"] == pytest.approx(1.0)
    assert out["top3_mean"] == 0.0                  # fewer than 3 one-to-one matches
    assert out["pairs_above"] == 1.0                # 1.0 >= 0.88, 0.6 < 0.88
    assert out["left_images"] == 2.0 and out["right_images"] == 2.0


def test_chamfer_is_the_smaller_direction():
    ps = _ps()
    out = ps.pair_score([[1.0, 0.0]], [[1.0, 0.0], [0.0, 1.0]])
    assert out["chamfer_ab"] == pytest.approx(1.0)
    assert out["chamfer_ba"] == pytest.approx(0.5)
    assert out["score"] == pytest.approx(0.5)       # a big album cannot hide unrelated rooms behind one match


def test_top3_mean_and_pairs_count_selected_matches_only():
    ps = _ps()
    r3 = [0.0, 0.0, 0.9, math.sqrt(1 - 0.81)]
    left = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    right = [[1, 0, 0, 0], [0, 1, 0, 0], r3]
    out = ps.pair_score(left, right)
    assert out["top3_mean"] == pytest.approx((1 + 1 + 0.9) / 3)
    assert out["pairs_above"] == 3.0
    assert out["chamfer_ab"] == pytest.approx((1 + 1 + 0.9 + math.sqrt(0.19)) / 4)
    assert out["chamfer_ba"] == pytest.approx((1 + 1 + 0.9) / 3)
    assert out["score"] == pytest.approx((1 + 1 + 0.9 + math.sqrt(0.19)) / 4)


def test_greedy_is_one_to_one():
    """Two left photos both close to the same right photo: only ONE may count (all-pairs counting would give 2)."""
    ps = _ps()
    left = [[1.0, 0.0], [0.96, 0.28]]
    right = [[1.0, 0.0], [0.0, 1.0]]
    out = ps.pair_score(left, right)
    assert out["pairs_above"] == 1.0
    assert out["best"] == pytest.approx(1.0)
    assert out["chamfer_ab"] == pytest.approx((1.0 + 0.96) / 2)    # chamfer is NOT one-to-one
    assert out["chamfer_ba"] == pytest.approx((1.0 + 0.28) / 2)


def test_threshold_is_inclusive_and_configurable():
    ps = _ps()
    left = [[0.88, math.sqrt(1 - 0.88 ** 2)]]
    right = [[1.0, 0.0]]
    assert ps.pair_score(left, right)["pairs_above"] == 1.0
    assert ps.pair_score(left, right, pair_similarity=0.9)["pairs_above"] == 0.0
    assert ps.PAIR_SIMILARITY == 0.88


def test_empty_side_gives_zeros_and_counts():
    ps = _ps()
    out = ps.pair_score([], [[1.0, 0.0], [0.0, 1.0]])
    assert out == {"best": 0.0, "score": 0.0, "chamfer_ab": 0.0, "chamfer_ba": 0.0, "top3_mean": 0.0,
                   "pairs_above": 0.0, "left_images": 0.0, "right_images": 2.0}


def test_full_size_vectors_symmetric_counts():
    ps = _ps()
    a = [1.0] + [0.0] * 383
    b = [0.0, 1.0] + [0.0] * 382
    out_ab = ps.pair_score([a, b], [a])
    out_ba = ps.pair_score([a], [a, b])
    assert out_ab["score"] == pytest.approx(out_ba["score"]) == pytest.approx(0.5)
    assert out_ab["left_images"] == 2.0 and out_ba["right_images"] == 2.0
    with pytest.raises(ValueError):
        ps.pair_score([a], [[1.0, 0.0]])            # dimension mismatch is an error, never a silent 0
