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
    assert len(_found(path, 7, street="Trần Hưng Đạo", building_name="Monarchy")) == 1
