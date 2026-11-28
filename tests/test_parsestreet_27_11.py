"""PARSESTREET 27/11: a street written without accents must not be read as a shorter catalog
street inside its own name. WhatsApp test 27/11: "Le Dinh Duong" (Lê Đình Dương) was read as
"Lê Đỉnh": "Le Dinh" is also a catalog street, and the last word "Duong" was taken for the road
word "đường", which scores the shorter name up. Posts are real RentInDanang posts (fixture)."""
import json
from pathlib import Path

import pytest

from geo import location_fields
from intake import parser

_POSTS = {p["id"]: p["text"] for p in json.loads(
    (Path(__file__).parent / "fixtures" / "parsestreet_rid_le_dinh_duong.json").read_text(encoding="utf-8"))["posts"]}


def test_fixture_holds_the_four_real_posts():
    assert len(_POSTS) == 4
    assert all("Le Dinh Du" in text for text in _POSTS.values())


@pytest.mark.parametrize("post_id", [
    "grp:28583935067926696",    # "Location: Ong Ich Khiem Street (Near Le Dinh Duong intersection)"
    "grp:28643531308633738",    # "House for Rent on Ong Ich Khiem Street ... near Le Dinh Duong"
    "grp:28700155789637956",    # "... at the Le Dinh Duong – Ong Ich Khiem intersection"
])
def test_house_on_ong_ich_khiem_near_le_dinh_duong_reads_ong_ich_khiem(post_id):
    street = parser.parse_listing(_POSTS[post_id])["fields"].get("street")
    assert street == "Ông Ích Khiêm"


def test_location_line_cut_mid_word_does_not_become_le_dinh():
    # The preview cut the location line at "Le Dinh Duo"; the full line follows further down
    # ("At the intersection of Le Dinh Duong & Ong Ich Khiem").
    street = parser.parse_listing(_POSTS["grp:28675914168728785"])["fields"].get("street")
    assert street != "Lê Đỉnh"
    assert street in {"Lê Đình Dương", "Ông Ích Khiêm"}


@pytest.mark.parametrize("written, expected", [
    ("Le Dinh Duong", "Lê Đình Dương"),
    ("Cho thue nha nguyen can duong Le Dinh Duong, gia 10tr/thang", "Lê Đình Dương"),
    ("Lê Đình Dương", "Lê Đình Dương"),
    # the same mechanism: "Duong 1" inside "Huong Duong 1" was read as the road "Đường 1"
    ("Cho thue nha nguyen can duong Huong Duong 1, gia 10tr/thang", "Đường Hướng Dương 1"),
])
def test_catalog_name_without_accents_is_not_cut_to_a_shorter_street(written, expected):
    street, confidence = parser.parse_street(written)
    assert (street, confidence) == (expected, "high")


def test_le_dinh_is_still_read_when_it_is_the_street():
    # The longest-match rule must not hide the shorter street when it stands alone.
    street, _ = parser.parse_street("Cho thue nha nguyen can duong Le Dinh, gia 10tr/thang")
    assert street == "Lê Đỉnh"


def test_ai_street_le_dinh_duong_is_canonicalised_whole():
    # The AI path canonicalises the whole phrase; it never produced Lê Đỉnh. Pinned so it stays so.
    assert location_fields.canonical_street("Le Dinh Duong") == "Lê Đình Dương"
