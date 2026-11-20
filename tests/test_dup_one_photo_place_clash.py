"""DUPFIX3 (Khanh 20/11): a single shared photo is not enough when the two posts place the home
differently. Real pairs from the staging account (same broker, one picture reused by two homes):
Ocean View 11tr vs Monarchy 14tr (dhash 966d6d6c6d9998ca), Studio Pham Van Dong 7,5tr vs Studio
An Thuong 6,5tr (dhash 6248483031341e07, phash 82bc5c63b7c8fc10). Not blocked by price: a repost with
a new price and one same photo is still the same home (DUPUPDATE u3)."""
import pytest
import db

UID = 8801


def _make(path, parsed, text, photo):
    lid = db.create_listing(UID, raw_text=text + " " + "x" * 40, photo_file_ids=["p"], parsed=parsed,
                            status="submitted", path=path)
    db.add_photo_hash(lid, "https://example.com/%s.jpg" % lid, photo[0], photo[1], path=path)
    return lid


def _ask(path, parsed, text, photo, exclude):
    return db.find_duplicate_listing(UID, parsed=parsed, raw_text=text + " " + "y" * 40,
                                     photo_hashes=[tuple(h for h in photo if h)],
                                     exclude_id=exclude, path=path)


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "d.sqlite")
    db.init_db(p)
    return p


OCEAN = {"bedrooms": 2, "price_vnd": 11_000_000, "district": "Sơn Trà", "building_name": "Sơn Trà Ocean View"}
MONARCHY = {"bedrooms": 2, "price_vnd": 14_000_000, "district": "Sơn Trà", "building_name": "Monarchy"}
PVD = {"bedrooms": 0, "price_vnd": 7_500_000, "district": "Sơn Trà", "street": "Phạm Văn Đồng"}
ANTHUONG = {"bedrooms": 0, "price_vnd": 6_500_000, "district": "Ngũ Hành Sơn", "street": "An Thượng"}
PH_A = ("966d6d6c6d9998ca", None)
PH_B = ("6248483031341e07", "82bc5c63b7c8fc10")


def test_two_buildings_with_one_shared_photo_are_two_homes(path):
    _make(path, OCEAN, "Can 2PN Son Tra Ocean View 11tr", PH_A)
    new = _make(path, MONARCHY, "Can 2PN Monarchy 14tr", PH_A)
    assert _ask(path, MONARCHY, "Can 2PN Monarchy 14tr", PH_A, new) is None


def test_two_places_with_one_shared_photo_are_two_homes(path):
    _make(path, ANTHUONG, "Studio An Thuong 6,5tr", PH_B)
    new = _make(path, PVD, "Studio Pham Van Dong 7,5tr", PH_B)
    assert _ask(path, PVD, "Studio Pham Van Dong 7,5tr", PH_B, new) is None


def test_same_building_new_price_one_photo_still_same_home(path):
    _make(path, MONARCHY, "Can 2PN Monarchy 14tr", PH_A)
    again = dict(MONARCHY, price_vnd=15_000_000)
    new = _make(path, again, "Can 2PN Monarchy 15tr", PH_A)
    found = _ask(path, again, "Can 2PN Monarchy 15tr", PH_A, new)
    assert found and found["match_by"] == "photo"


def test_building_name_word_order_is_same_building(path):
    """20/11 staging: 'Sơn Trà Ocean View' vs 'Ocean View Sơn Trà' is one building."""
    swapped = dict(OCEAN, price_vnd=11_500_000, building_name="Ocean View Sơn Trà")
    _make(path, OCEAN, "Can 2PN Son Tra Ocean View 11tr", PH_A)
    new = _make(path, swapped, "Can 2PN Ocean View Son Tra 11,5tr", PH_A)
    found = _ask(path, swapped, "Can 2PN Ocean View Son Tra 11,5tr", PH_A, new)
    assert found and found["match_by"] == "photo"


def test_building_names_compare_as_word_sets():
    from db.listings import _buildings_differ as d
    assert not d("Sơn Trà Ocean View", "Ocean View Sơn Trà")
    assert not d("Tòa Monarchy", "The Monarchy")
    assert not d("Ocean View", "Sơn Trà Ocean View")
    assert d("Ocean View", "Monarchy")
    assert d("Sơn Trà Ocean View", "Monarchy")
