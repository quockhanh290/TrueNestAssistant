"""VIEWFIX 12/12: the renter price-change notice and offer card named «Sea Breeze Tower» only «Tower» (a generic
one-word OSM catalogue entry). The renter title now uses the PARSER5 building lookup, which skips generic OSM names:
a name outside the catalogue gives type + bedrooms + area, as before for any unknown name."""
from renter import renter_offers, renter_text


def _title(name, lang="vi"):
    return renter_offers.safe_title({"building_name": name, "property_type": "apartment", "bedrooms": 2,
                                     "district": "Sơn Trà"}, lang)


def test_generic_osm_word_is_not_the_title():
    assert _title("Sea Breeze Tower") != "Tower"
    assert _title("Sea Breeze Tower") == _title("")         # unknown name: same title as no name


def test_price_change_text_names_the_home_not_tower():
    text = renter_text.price_changed_text("vi", _title("Sea Breeze Tower"), 16_500_000, 17_000_000)
    assert "Tower" not in text and "Sơn Trà" in text


def test_a_real_catalogue_building_keeps_its_name():
    from geo import buildings
    named = next(b for b in buildings.load_catalog()
                 if b.get("source") != "osm" and buildings.find_home_building(b["name"]) is b)
    assert _title(named["name"]) == named["name"]
