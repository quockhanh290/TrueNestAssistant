"""HOASON2: a numbered street whose name equals an old unit ("Hóa Sơn 2" vs "Hòa Sơn") is not
that unit when every known point of the street lies far from the unit's ward point."""
import locations
import map_geo
import parser as parser_mod


def area(text):
    return parser_mod._stable_area(text)


def test_street_far_from_the_unit_it_is_named_after_gives_no_area_either_segment_or_none():
    # Both OSM segments of Hóa Sơn 2 (Hải Châu side and Ngũ Hành Sơn side) are 8+ km from Hòa Khánh.
    for text in ("Cho thuê nhà đường Hóa Sơn 2, 3PN giá 8tr",
                 "Hoa Son 2 gan Lotte 8tr",
                 "đường Hóa Sơn 9 8tr", "đường Hóa Sơn 1 8tr"):
        assert area(text) == {"district": None, "ward": None}, text


def test_street_still_takes_the_area_the_post_states_for_each_segment():
    assert area("Hóa Sơn 2, Hòa Cường Nam 8tr") == {"district": "Hải Châu", "ward": "Hòa Cường"}
    got = area("đường Hóa Sơn 2 Hòa Hải Ngũ Hành Sơn 8tr")
    assert got["district"] == "Ngũ Hành Sơn"
    assert area("đường Hóa Sơn 2 quận Hải Châu 8tr")["district"] == "Hải Châu"


def test_the_area_itself_is_still_read_when_written_without_a_number():
    assert area("nhà khu vực Hòa Sơn - Hòa Khánh 2PN 6tr")["ward"] == "Hòa Khánh"


def test_street_near_its_own_unit_keeps_the_unit_as_before():
    # An Hải 10 lies ~1.5 km from ward An Hải: the name is the ward's own.
    assert area("đường An Hải 10 8tr")["ward"] == "An Hải"


def test_shadow_decision_uses_every_known_point_of_the_street():
    d = locations._load()
    far = locations._street_shadows_unit("hoa son", "duong hoa son 2", d)
    near = locations._street_shadows_unit("an hai", "duong an hai 10", d)
    assert far is True and near is False
    # no number after the name -> never a street
    assert locations._street_shadows_unit("hoa son", "khu vuc hoa son", d) is False


def test_map_constant_is_the_one_shared_distance():
    assert locations.STREET_SHADOW_MAX_M == map_geo.CLUSTER_PICK_MAX_M
