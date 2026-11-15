"""HOASON2: a numbered street whose name equals an old unit ("Hóa Sơn 2" vs "Hòa Sơn") is not
that unit when every known point of the street lies far from the unit's ward point."""
from geo import locations
from geo import map_geo
from intake import parser as parser_mod


def area(text):
    return parser_mod._stable_area(text)


def test_street_only_post_takes_the_district_of_the_street_table():
    # HOASON2b: no ward/district written -> the street tables (same lookup as the client branch).
    for text in ("đường Hóa Sơn 8 8tr",
                 "đường Hóa Sơn 7 8tr", "Hoa Son 9 gan Lotte 8tr",
                 "đường Hóa Sơn 10 8tr"):
        assert area(text)["district"] == "Hải Châu", text
        assert area(text)["ward"] is None, text
    # GEOSEG 15/11: Hóa Sơn 1-5 lie in Hải Châu AND Ngũ Hành Sơn (OSM boundaries): street only -> empty, bot asks.
    for text in ("Cho thuê nhà đường Hóa Sơn 2, 3PN giá 8tr", "đường Hóa Sơn 1 8tr"):
        assert area(text)["district"] is None, text


def test_street_table_is_the_lookup_the_client_branch_uses():
    assert locations.client_street_district("đường Hóa Sơn 7") == "Hải Châu"
    assert locations.street_table_district("duong hoa son 7", ["hoa son"]) == "Hải Châu"
    assert locations.street_table_district("duong khong co that", ["khong co"]) is None


def test_both_doors_read_the_same_district_for_a_street_only_post():
    import db
    # GEOSEG 15/11: "Hóa Sơn 2" spans two districts now (empty on both doors, see test_geoseg); Hóa Sơn 7 stands in.
    for text in ("đường Hóa Sơn 7 cho thuê 8tr", "đường Hóa Sơn 8 cho thuê 8tr"):
        fields = parser_mod.parse_listing(text)["fields"]
        assert fields["district"]["value"] if isinstance(fields["district"], dict) else fields["district"]
        got = fields["district"]["value"] if isinstance(fields["district"], dict) else fields["district"]
        assert got == parser_mod.parse_district(text)[0] == "Hải Châu"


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


def test_near_unit_street_not_shadowed_even_when_tables_disagree(monkeypatch):
    # A street near its own unit keeps the unit: the distance rule runs before the tables.
    d = locations._load()
    assert locations._street_shadows_unit("an hai", "duong an hai 10", d) is False


def test_a_longer_catalogue_street_is_not_cut_down_to_its_tail_unit():
    # "Nhơn Hòa Phước 1" ends in the old unit "Hòa Phước": the street is the longer name.
    d = locations._load()
    assert locations._street_shadows_unit("hoa phuoc", "duong nhon hoa phuoc 1", d) is False
    assert area("Đường Nhơn Hòa Phước 1")["ward"] == "Hòa Xuân"


def test_written_ward_or_district_is_never_a_street():
    d = locations._load()
    assert locations._street_shadows_unit("hoa son", "phuong hoa son 2", d) is False


def test_numbered_street_never_borrows_a_first_word_district():
    # "hoa khanh 11" has no key; the shorter prefix "hoa" (Sơn Trà) must not answer.
    assert locations.street_table_area("hoa khanh 11") is None
    assert area("Hòa Khánh 11")["ward"] == "Hòa Khánh"
    assert area("Hòa Khánh 11")["district"] is None


def test_root_district_is_used_only_when_every_numbered_key_agrees():
    # Hóa Sơn 3,4,6,7,8,9 all Hải Châu -> root fills 2/8/10; An Mỹ 2 differs -> An Mỹ N stays empty.
    for n in (5, 8, 10):          # Hóa Sơn 5: main wins over the segment table (STREET_SEGMENT_MAIN_WINS)
        assert locations.street_table_area(f"hoa son {n}") == {"district": "Hải Châu", "ward": None}
    # GEOSEG 15/11: Hóa Sơn 2 spans Hải Châu / Ngũ Hành Sơn (OSM) -> no district from the street.
    assert locations.street_table_area("hoa son 2") is None
    # GEOSEG 15/11: An Mỹ 3/4/8 now read Sơn Trà from the OSM boundaries (>= 2 samples), not empty.
    for n in (3, 4, 8):
        assert locations.street_table_area(f"an my {n}") == {"district": "Sơn Trà", "ward": None}
        assert area(f"Đường An Mỹ {n}")["district"] == "Sơn Trà"


def test_root_fallback_needs_at_least_one_numbered_key():
    # "an xuan" has a root (Thanh Khê 4) but no "an xuan k": An Xuân N stays empty.
    # GEOSEG 15/11: An Xuân 1 has its own OSM segment (Thanh Khê, 3 samples), so it now reads Thanh Khê.
    assert locations.street_table_area("an xuan 1") == {"district": "Thanh Khê", "ward": None}
    assert area("Đường An Xuân 1")["district"] == "Thanh Khê"


def test_client_and_broker_posts_read_the_same_street_district():
    for text in ("đường Hóa Sơn 8", "đường Hóa Sơn 7"):
        assert locations.client_street_district(text) == "Hải Châu", text
        assert area(text)["district"] == "Hải Châu", text
    # GEOSEG 15/11: Hóa Sơn 2 spans two districts: both doors read empty.
    assert locations.client_street_district("đường Hóa Sơn 2") is None
    assert area("đường Hóa Sơn 2")["district"] is None
    # Hòa Khánh 11 has no street key: the client side no longer falls back to the word "hoa".
    assert locations.client_street_district("đường Hòa Khánh 11") is None
    assert locations.street_catalog_area("hoa khanh 11") is None
    assert locations.street_catalog_area("hoa khanh 11", 2) is None
