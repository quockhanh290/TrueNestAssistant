"""Owner popup 06/11: real channel run asked "có vẻ giống" 5 times, 4 were
other homes on another street (e.g. 1BR Trần Đức Thông 13tr vs 1PN Nguyễn
Xuân Khoát 13tr, both Sơn Trà). Two streets known and different -> not a
duplicate. Same street (also 'Đa Mặn 14' vs 'Đa Mặn'), unknown street, or
same building still match."""
import db


def _home(path, uid, **parsed):
    base = {"bedrooms": 1, "price_vnd": 13_000_000, "district": "Sơn Trà"}
    base.update(parsed)
    return db.create_listing(uid, raw_text="x", photo_file_ids=["p"], parsed=base,
                             status="submitted", path=path)


def _found(path, uid, **parsed):
    base = {"bedrooms": 1, "price_vnd": 13_000_000, "district": "Sơn Trà"}
    base.update(parsed)
    return db.find_potential_duplicates(uid, base, path=path)


def test_other_street_same_rooms_price_district_is_not_a_duplicate(tmp_path):
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    _home(path, 7, street="Trần Đức Thông")
    assert _found(path, 7, street="Đường Nguyễn Xuân Khoát") == []


def test_same_street_written_differently_still_matches(tmp_path):
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    _home(path, 7, street="Đa Mặn 14")
    assert len(_found(path, 7, street="đường Đa Mặn")) == 1
    assert len(_found(path, 7, street="Da Man street")) == 1


def test_unknown_street_still_matches(tmp_path):
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    _home(path, 7, street="Trần Đức Thông")
    assert len(_found(path, 7)) == 1


def test_same_building_matches_even_if_streets_differ(tmp_path):
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    _home(path, 7, street="Võ Nguyên Giáp", building_name="Monarchy")
    assert len(_found(path, 7, street="Trần Hưng Đạo", building_name="The Monarchy")) == 1


def test_old_home_that_lost_its_street_uses_the_street_in_its_text(tmp_path):
    """Real run 06/11: 'An Thượng 38 Street' saved with street None, so a
    Nguyễn Văn Thoại studio at the same price was asked as a duplicate."""
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    db.create_listing(7, raw_text="STUDIO | AN THƯỢNG 38 – NGŨ HÀNH SƠN. Location: An Thượng 38 "
                      "Street, Ngũ Hành Sơn District. 13 mil/month",
                      photo_file_ids=["p"], status="submitted", path=path,
                      parsed={"bedrooms": 0, "price_vnd": 13_000_000,
                              "district": "Ngũ Hành Sơn"})
    assert db.find_potential_duplicates(
        7, {"bedrooms": 0, "price_vnd": 13_000_000, "district": "Ngũ Hành Sơn",
            "street": "Đường Nguyễn Văn Thoại"}, path=path) == []


def test_one_shared_photo_with_clashing_fields_does_not_name_that_home(tmp_path):
    """Real run 06/11: the An Cư 5 studio (Sơn Trà, 10tr) was reposted; the
    agency had reused one photo in its An Thượng 38 studio (Ngũ Hành Sơn,
    13tr). The bot named An Thượng 38. It must name the An Cư 5 home."""
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    shared = "f" * 16
    other = db.create_listing(7, raw_text="An Thượng 38", photo_file_ids=["o1", "o2"],
                              status="submitted", path=path,
                              parsed={"bedrooms": 0, "price_vnd": 13_000_000,
                                      "district": "Ngũ Hành Sơn", "street": "An Thượng 38"})
    other = other[0] if isinstance(other, tuple) else other
    db.update_listing(other, path=path, photo_hashes={"u1": shared, "u2": "0" * 16})
    same = db.create_listing(7, raw_text="An Cư 5 studio", photo_file_ids=["s1"],
                             status="submitted", path=path,
                             parsed={"bedrooms": 0, "price_vnd": 10_000_000,
                                     "district": "Sơn Trà", "street": "An Cư 5"})
    same = same[0] if isinstance(same, tuple) else same
    new = {"bedrooms": 0, "price_vnd": 10_000_000, "district": "Sơn Trà",
           "street": "Đường An Cư 5"}
    hashes = {"n1": (shared, None), "n2": ("1234567890abcdef", None),
              "n3": ("fedcba0987654321", None)}
    found = db.find_duplicate_listing(7, parsed=new, raw_text="SON TRA | STUDIO | 10M",
                                      photo_hashes=hashes, path=path)
    assert found and found["id"] == same, found and found["id"]
    assert found["match_by"] == "fields"


def test_two_shared_photos_still_match_by_photo(tmp_path):
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    old = db.create_listing(7, raw_text="x", photo_file_ids=["o1", "o2"], status="submitted",
                            path=path, parsed={"bedrooms": 2, "price_vnd": 12_000_000,
                                               "district": "Sơn Trà"})
    old = old[0] if isinstance(old, tuple) else old
    db.update_listing(old, path=path, photo_hashes={"u1": "a" * 16, "u2": "b" * 16})
    found = db.find_duplicate_listing(
        # Same bedrooms (DUPFIX2 L5: other bedrooms = same building); price and district still clash.
        7, parsed={"bedrooms": 2, "price_vnd": 9_000_000, "district": "Hải Châu"},
        raw_text="y", photo_hashes={"n1": ("a" * 16, None), "n2": ("b" * 16, None)}, path=path)
    assert found and found["id"] == old and found["match_by"] == "photo"


def test_old_street_saved_without_its_number_uses_the_number_in_its_text(tmp_path):
    """Real run 06/11: old home text 'đường An Thượng 4' saved as street
    'An Thượng'; a 1BR on An Thượng 20 at the same price was asked."""
    path = str(tmp_path / "d.sqlite")
    db.init_db(path)
    db.create_listing(7, raw_text="Cho thuê căn hộ 1 phòng ngủ đường An Thượng 4, giá 9tr/tháng",
                      photo_file_ids=["p"], status="submitted", path=path,
                      parsed={"bedrooms": 1, "price_vnd": 9_000_000,
                              "district": "Ngũ Hành Sơn", "street": "An Thượng"})
    new = {"bedrooms": 1, "price_vnd": 9_000_000, "district": "Ngũ Hành Sơn"}
    assert db.find_potential_duplicates(7, dict(new, street="Đường An Thượng 20"), path=path) == []
    assert len(db.find_potential_duplicates(7, dict(new, street="An Thượng 4"), path=path)) == 1
