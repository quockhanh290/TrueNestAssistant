"""PARSER4 A: a ward name written without the word 'duong' is not a street."""
import json
import pathlib
import unicodedata

import pytest

from intake import parser as P

TEXTS = json.loads((pathlib.Path(__file__).parent / "data" / "parser4_ward_street.json")
                   .read_text(encoding="utf-8"))


def _fold(s):
    s = unicodedata.normalize("NFD", str(s or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip()


def _fields(text):
    return P.parse_listing(text, photo_count=4)["fields"]


@pytest.mark.parametrize("rid,ward_name", [("RID-622e2e1461", "an hai bac"),
                                           ("RID-1608b219da", "hoa quy")])
def test_a1_street_is_not_the_ward_name(rid, ward_name):
    street = _fields(TEXTS[rid]).get("street")
    assert not street or ward_name not in _fold(street), street


def test_a2_ward_and_district_unchanged():
    f1 = _fields(TEXTS["RID-622e2e1461"])
    f2 = _fields(TEXTS["RID-1608b219da"])
    assert (f1.get("district"), f1.get("ward")) == ("Sơn Trà", "An Hải")
    assert (f2.get("district"), f2.get("ward")) == ("Ngũ Hành Sơn", "Ngũ Hành Sơn")


@pytest.mark.parametrize("text", ["Cho thuê nhà đường Hòa Quý, Ngũ Hành Sơn, 3PN, 15 triệu",
                                  "Cho thuê nhà Đ. Hòa Quý, 3PN, 15 triệu"])
def test_a3_explicit_duong_stays_a_street(text):
    assert "hoa quy" in _fold(_fields(text).get("street"))
