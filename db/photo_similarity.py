"""Pure DINOv2 image-set similarity calculations."""
from . import photo_embeddings


PAIR_SIMILARITY = 0.88


def pair_score(left, right, *, pair_similarity=PAIR_SIMILARITY):
    left_count, right_count = len(left), len(right)
    empty = {"best": 0.0, "score": 0.0, "chamfer_ab": 0.0, "chamfer_ba": 0.0,
             "top3_mean": 0.0, "pairs_above": 0.0,
             "left_images": float(left_count), "right_images": float(right_count)}
    if not left or not right:
        return empty
    dims = len(left[0])
    if any(len(v) != dims for v in left) or any(len(v) != dims for v in right):
        raise ValueError("embedding dimensions differ")
    similarities = [[sum(a * b for a, b in zip(lvec, rvec)) for rvec in right] for lvec in left]
    chamfer_ab = sum(max(row) for row in similarities) / left_count
    chamfer_ba = sum(max(similarities[i][j] for i in range(left_count))
                     for j in range(right_count)) / right_count
    candidates = sorted(((similarities[i][j], i, j) for i in range(left_count)
                         for j in range(right_count)), reverse=True)
    selected, used_left, used_right = [], set(), set()
    for similarity, i, j in candidates:
        if i in used_left or j in used_right:
            continue
        selected.append(similarity)
        used_left.add(i)
        used_right.add(j)
    return {"best": float(selected[0]), "score": float(min(chamfer_ab, chamfer_ba)),
            "chamfer_ab": float(chamfer_ab), "chamfer_ba": float(chamfer_ba),
            "top3_mean": float(sum(selected[:3]) / 3) if len(selected) >= 3 else 0.0,
            "pairs_above": float(sum(value >= pair_similarity for value in selected)),
            "left_images": float(left_count), "right_images": float(right_count)}


def listing_image_evidence(left_listing_id, right_listing_id, *, model_version=None, path=None):
    left = photo_embeddings.listing_vectors(left_listing_id, model_version=model_version, path=path)
    right = photo_embeddings.listing_vectors(right_listing_id, model_version=model_version, path=path)
    return pair_score(left, right) if left and right else None
