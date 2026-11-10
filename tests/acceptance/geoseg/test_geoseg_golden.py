"""GEOSEG golden guard (owner decision 10/11/2026, point 4). Spec: .coord/geoseg/spec.md section 7.

Every multicity1 golden text (and every RentInDanang post when the corpus is present) whose area
readers now give a different answer must name a street that GEOSEG is allowed to change:
a key of data/street_segments.json that has >= 2 districts or is generic, or a one-district key
whose district differs from the old tables (Nhà Tốt counts top district or the 92-street catalogue).
Any other change is a case that was right and turned wrong: it fails here.

This test does NOT decide whether the listed changes are right: the lane writes them to
.coord/geoseg/golden-diff.md for Khanh, and golden_multicity1.json is not patched before approval.
Green today (nothing changed yet). Slow: it reads ~13k texts + ~10k posts with all four readers.
"""
import json
import os
import re
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_MC1 = _HERE.parent / "multicity1"
if str(_MC1) not in sys.path:
    sys.path.insert(0, str(_MC1))

import cities  # noqa: E402
import golden_common as gc  # noqa: E402
import locations  # noqa: E402

GOLDEN = json.loads((_MC1 / "golden_multicity1.json").read_text(encoding="utf-8"))


def _load(name):
    try:
        with open(cities.catalog_path(name), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _changeable_keys():
    """Street keys whose reading GEOSEG may change (empty before the table exists)."""
    table = _load("street_segments").get("entries") or {}
    counts = _load("street_district_counts")
    legacy = locations._load().get("street_districts", {})
    keys = set()
    for key, entry in table.items():
        districts = {s.get("district") for s in entry.get("segments") or []}
        if len(districts) != 1 or entry.get("generic"):
            keys.add(key)
            continue
        only = next(iter(districts))
        c = counts.get(key)
        if isinstance(c, dict) and c and max(c, key=c.get) != only:
            keys.add(key)
        elif key in legacy and legacy[key] != only:
            keys.add(key)
    # A changed numbered key can unblock or block the root fallback of its siblings (HOASON2c:
    # "my an 7" decides every "Mỹ An N" without its own key), so the root explains them too.
    for key in list(keys):
        root = re.match(r"^(.+?)\s+\d+$", key)
        if root:
            keys.add(root.group(1))
    return keys


def _explained(text, keys):
    folded = locations._norm(text or "")
    return any(re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", folded) for k in keys)


def test_every_changed_golden_text_names_a_geoseg_street():
    keys = _changeable_keys()
    unstable = set(GOLDEN["hash_order_texts"])
    changed, unexplained = [], []
    for i, (text, want) in enumerate(zip(GOLDEN["texts"], GOLDEN["text_outputs"])):
        if i in unstable or gc.digest(gc.text_outputs(locations, text)) == want:
            continue
        changed.append(text)
        if not _explained(text, keys):
            unexplained.append(text)
    print(f"GEOSEG golden: {len(changed)} texts changed, {len(unexplained)} unexplained")
    assert not unexplained, f"{len(unexplained)} changes outside GEOSEG streets, first: {unexplained[:8]}"


@pytest.mark.skipif(not os.path.exists(gc.RID_DB), reason="RentInDanang corpus absent")
def test_every_changed_rid_post_names_a_geoseg_street():
    keys = _changeable_keys()
    unstable = set(GOLDEN["hash_order_rid"])
    changed, unexplained = [], []
    for row_id, text in gc.rid_rows():
        key, want = GOLDEN["rid"].get(str(row_id), (None, None))
        if key != gc.text_key(text) or row_id in unstable:
            continue
        if gc.digest(gc.text_outputs(locations, text)) == want:
            continue
        changed.append(row_id)
        if not _explained(text, keys):
            unexplained.append(row_id)
    print(f"GEOSEG RID: {len(changed)} posts changed, {len(unexplained)} unexplained")
    assert not unexplained, f"{len(unexplained)} posts changed outside GEOSEG streets, ids {unexplained[:10]}"
