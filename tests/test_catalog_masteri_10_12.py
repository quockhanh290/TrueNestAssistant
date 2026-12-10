"""Masteri Rivera Danang (Masterise Homes, 50 Quy My, Hoa Cuong Nam, Hai Chau): ten goi ngan phai nhan ra."""
import pytest

from geo import buildings


@pytest.mark.parametrize("text", [
    "Cho thue can ho Masteri 2PN full noi that",
    "can ho the masteri 1pn gia 12tr",
    "masterise da nang 2pn",
    "Masteri Rivera Danang tang cao",
    "Căn hộ Masteri Đà Nẵng cho thuê",
    "masterise rivera 3pn",
])
def test_masteri_aliases_resolve(text):
    b = buildings.find_building(text)
    assert b is not None and b["name"] == "Masteri Rivera Danang"
    assert b["ward"] == "Hòa Cường Nam" and b["district"] == "Hải Châu"


def test_masteri_single_entry():
    names = [b["name"] for b in buildings.load_catalog() if "masteri" in b["name"].lower()]
    assert names.count("Masteri Rivera Danang") == 1
