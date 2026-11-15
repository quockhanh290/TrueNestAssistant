"""LISTNAME acceptance (owner decisions 29/10: one display name for a listing).

Only 34% of 583 real posts name a building, so the name must work without one:
    "<kind + bedrooms> · <place>"
    kind:  Studio | 2PN (apartment / unknown type) | Nhà 3PN | Villa 4PN | Phòng | Mặt bằng
    place: building; else "street, district"; else district; else ward
    nothing at all -> "Căn chưa đủ thông tin" (never an id, "?", "Tin" or "")
No unit number (owner: "Không ghi"). Every place a broker sees in bot and web uses
db.listing_rules.listing_display_name; /s/ and messages to clients keep their own titles.
"""
import _layout  # reorg: topic dirs on sys.path
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

import db  # noqa: E402

ROOT = HERE.parents[2]
NONE = "Căn chưa đủ thông tin"


def _name(parsed):
    from db import listing_rules
    return listing_rules.listing_display_name(parsed)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


# --- the shared rule -----------------------------------------------------------

@pytest.mark.parametrize("parsed, want", [
    ({"building_name": "Monarchy", "bedrooms": 2, "property_type": "apartment",
      "street": "Trần Hưng Đạo", "district": "Sơn Trà", "unit_number": "11-01"}, "2PN · Monarchy"),
    ({"bedrooms": 3, "property_type": "house", "street": "Lê Văn Duy", "district": "Sơn Trà"},
     "Nhà 3PN · Lê Văn Duy, Sơn Trà"),
    ({"bedrooms": 0, "property_type": "apartment", "district": "Ngũ Hành Sơn"}, "Studio · Ngũ Hành Sơn"),
    ({"bedrooms": 1, "property_type": "studio", "district": "Hải Châu"}, "Studio · Hải Châu"),
    ({"bedrooms": 4, "property_type": "villa", "street": "Đường Võ Nguyên Giáp"},
     "Villa 4PN · Võ Nguyên Giáp"),
    ({"property_type": "room", "district": "Thanh Khê"}, "Phòng · Thanh Khê"),
    ({"property_type": "commercial", "street": "Nguyễn Văn Linh", "district": "Hải Châu"},
     "Mặt bằng · Nguyễn Văn Linh, Hải Châu"),
    ({"bedrooms": 2, "district": "Cẩm Lệ"}, "2PN · Cẩm Lệ"),
    ({"bedrooms": 2, "ward": "An Hải"}, "2PN · An Hải"),
    ({"property_type": "house"}, "Nhà"),
    ({"district": "Sơn Trà"}, "Sơn Trà"),
    ({}, NONE),
    (None, NONE),
])
def test_display_name_rule(parsed, want):
    assert _name(parsed) == want


def test_unit_number_is_never_in_the_name():
    got = _name({"building_name": "Monarchy", "unit_number": "11-01", "bedrooms": 2})
    assert "11-01" not in got


def test_blank_building_falls_back_to_street():
    assert _name({"building_name": "  ", "bedrooms": 2, "street": "Lê Văn Duy",
                  "district": "Sơn Trà"}) == "2PN · Lê Văn Duy, Sơn Trà"


# --- one rule, no hand-built names left -----------------------------------------

# Client-facing titles (/s/, the marketing post) and duplicate checks keep their own logic.
EXEMPT = {"db/listing_rules.py", "db/share.py", "webapp/share.py", "listings/feat_write.py",
          "db/listings.py"}
HAND_BUILT = re.compile(r"""building_name["']\)\s*or\s*\w+\.get\(\s*["'](district|street|id)""")


def _prod_py():
    for p in list(_layout.root_py(ROOT, "*.py")) + list((ROOT / "db").glob("*.py")) + list((ROOT / "webapp").glob("*.py")):
        rel = p.relative_to(ROOT).as_posix()
        if rel not in EXEMPT:
            yield rel, p.read_text(encoding="utf-8")


def test_no_hand_built_listing_names_left():
    hits = []
    for rel, text in _prod_py():
        for n, line in enumerate(text.splitlines(), 1):
            if HAND_BUILT.search(line):
                hits.append(f"{rel}:{n}: {line.strip()}")
    assert hits == [], "names still built by hand:\n" + "\n".join(hits)


# --- bot and web show the same name -------------------------------------------------

NAMELESS = {"building_name": None, "street": "Lê Văn Duy", "district": "Sơn Trà",
            "bedrooms": 2, "property_type": "apartment"}
WANT = "2PN · Lê Văn Duy, Sơn Trà"


def _titles(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("title", "listing_title", "listing_label") and isinstance(v, str):
                out.append(v)
            _titles(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _titles(v, out)
    return out


def test_send_picker_title(h):
    lid = h.listing(**NAMELESS)
    status, body = h.web("GET", "/api/send/listings")
    assert status == 200, body
    (item,) = [i for i in body["items"] if i["id"] == lid]
    assert item["title"] == WANT


def test_listings_page_title(h):
    lid = h.listing(**NAMELESS)
    status, body = h.web("GET", "/api/listings")
    assert status == 200, body
    (item,) = [i for i in body["items"] if i["id"] == lid]
    assert item["title"] == WANT


def test_deal_label_same_name(h):
    from db import deals
    lid = h.listing(**NAMELESS)
    assert deals.deal_listing_label(OWNER, {"listing_id": lid}) == WANT


def test_bot_listing_line_same_name(h):
    from core import utils
    lid = h.listing(**NAMELESS)
    assert WANT in utils.listing_line(db.get_listing(lid))
