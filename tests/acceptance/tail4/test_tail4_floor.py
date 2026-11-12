"""TAIL4 bug 1 acceptance (Opus, round 0, 12/11/2026; G1, G10: meaning only).

Spec: .coord/tail4/spec.md section 1. A whole house listed floor by floor ("Tầng 1: phòng khách, bếp /
Tầng 2: 2 phòng ngủ") is read today as a home on floor 1 (parser._floor_number, parser.py:1024-1041, takes the
first "tầng N" that is not a building count). After the fix: floor_number stays empty for such a post, while
an apartment's real floor ("căn hộ tầng 6 – 2 phòng ngủ", "Tầng 5, view sông") is kept.

Every post in data/floor_breakdown.json is a real post from tests/acceptance/readfix4/data/floor_posts.json
(Nhà Tốt 8.076 + RID sets; idx = its row there). Short probes below are cut from real lines unless marked.
Tests named test_guard_* are green on main 3c8538c and must stay green; the others are strict xfail (red today).

    LISTING_AI=0 python -m pytest tests/acceptance/tail4 -q
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

os.environ["LISTING_AI"] = "0"
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="tail4_"), "tail4.db"))
_HERE = Path(__file__).resolve().parent
_ROOT = str(_HERE.parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

listing_parser = __import__("parser")
RED = pytest.mark.xfail(strict=True, reason="TAIL4 bug 1: per-floor house breakdown read as the home's floor")


def floor(text):
    # parser.py:1975 parse_listing sets fields["floor_number"] from parse_floor_unit
    return listing_parser._parse_listing_uncached(text)["fields"].get("floor_number")


# Spec 1.2: "tầng/lầu N:" followed by a room of a whole house (phòng khách, bếp, sân, wc...) is a line of a
# floor-by-floor description, not the home's floor. Spec 1.1: two or more such header lines = the whole post
# describes a house by floors -> no floor at all.
BREAKDOWN = {
    "one_line_pk": ("Cho thuê nhà nguyên căn kiệt Hải Châu\nTầng 1: phòng khách, bếp, wc\n10 triệu/tháng", None),
    "lau_1_bep": ("Nhà kiệt ô tô Thanh Khê\nlầu 1: bếp + phòng khách\n8tr", None),
    "tang_1_san": ("Nhà 3 mê đường Hoàng Hiệp\n- Tầng 1: sân trước 5m | phòng khách | bếp", None),
    "two_lines_pn": ("Cho thuê nhà Hòa Xuân 12tr\nTầng 1: phòng khách, bếp\nTầng 2: 2 phòng ngủ, 1 wc", None),
    "tret_and_2": ("Nhà mặt tiền Ngũ Hành Sơn\n- Tầng trệt: mặt bằng kinh doanh + 1 wc\n- Tầng 2: 2 phòng ngủ + 1 wc", None),
    "range_floors": ("Tòa căn hộ dịch vụ\ncăn 1pn và 1 căn studio\ntừ tầng 2 đến tầng 4\ntầng 5 chủ ở", None),
}
# Must stay as today (R17: as many must-read probes as must-empty probes).
FLOOR_REAL = {
    "dash_bedrooms": ("cho thuê căn hộ tầng 6 – 2 phòng ngủ, full nội thất", 6),   # real Nhà Tốt line
    "colon_2pn_one_line": ("Căn hộ Monarchy tầng 12: 2PN, 70m2, 15tr", 12),       # one header, no house room word
    "tang_5_view": ("Căn hộ 1PN, Tầng 5, view sông, 8tr/tháng", 5),
    "p201": ("✨ Trống P201 tầng 2, full nội thất, có thang máy", 2),
    "tang_3_and_4": ("📅 Có sẵn tại tầng 3 & 4\n💰 Giá thuê: 13.500.000", 3),
    "toa_7_tang": ("Tòa căn hộ 7 tầng, trống P302 tầng 3, 6tr/tháng", 3),
}


@RED
@pytest.mark.parametrize("key", sorted(BREAKDOWN))
def test_house_floor_breakdown_is_not_the_floor(key):
    text, want = BREAKDOWN[key]
    assert floor(text) == want, (key, floor(text))


@pytest.mark.parametrize("key", sorted(FLOOR_REAL))
def test_guard_real_floor_kept(key):
    text, want = FLOOR_REAL[key]
    assert floor(text) == want, (key, floor(text))


_DATA = json.loads((_HERE / "data" / "floor_breakdown.json").read_text(encoding="utf-8"))["rows"]
_RF4 = json.loads((_HERE.parent / "readfix4" / "data" / "floor_posts.json").read_text(encoding="utf-8"))["posts"]
_CHANGED = {r["idx"] for r in _DATA}
_CHUNKS = 4


def test_data_is_what_the_spec_measured():
    # spec 1.4: 93 of 1.257 real posts with a floor word change, all to "no floor"
    assert len(_DATA) == 93
    assert all(r["floor_tail4"] is None for r in _DATA)
    assert all(_RF4[r["idx"]]["text"] == r["text"] for r in _DATA)


@RED
@pytest.mark.parametrize("chunk", range(_CHUNKS))
def test_corpus_breakdown_posts_have_no_floor(chunk):
    bad = [(r["idx"], floor(r["text"]), r["text"][:70]) for i, r in enumerate(_DATA)
           if i % _CHUNKS == chunk and floor(r["text"]) != r["floor_tail4"]]
    assert not bad, (len(bad), bad[:5])


@pytest.mark.parametrize("chunk", range(_CHUNKS))
def test_guard_other_corpus_floors_never_move(chunk):
    """Green on main: the 1.164 other rows of the READFIX4 corpus keep the READFIX4 floor."""
    bad = []
    for i, row in enumerate(_RF4):
        if i % _CHUNKS == chunk and i not in _CHANGED:
            got = floor(row["text"])
            if got != row["floor_expected"]:
                bad.append((i, row["floor_expected"], got, row["text"][:70]))
    assert not bad, (len(bad), bad[:5])
