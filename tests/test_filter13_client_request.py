"""FILTER13 synthetic regressions; these examples are authored, not corpus text."""
from broker_clients.client_request import is_renter_request, parse_client_request


def test_filter13_exclusion_clause_can_be_followed_by_a_wanted_area():
    got = parse_client_request("Avoid My An please, prefer Son Tra")
    assert got["district"] == "Sơn Trà"
    assert len(got["excluded_areas"]) == 1


def test_filter13_east_of_han_river_means_east_bank_only():
    got = parse_client_request("Need a room east of the Han River")
    assert {area["district"] for area in got["areas"]} == {"Sơn Trà"}


def test_filter13_negative_city_centre_is_not_a_wanted_area():
    assert "areas" not in parse_client_request("Need a room that doesn't need to be in the city centre")


def test_filter13_past_visit_of_an_area_is_not_a_preference():
    assert "areas" not in parse_client_request("Need a room; I visited Son Tra last year")


def test_filter13_building_is_named_once_with_its_location():
    got = parse_client_request("Need a room near Wyndham Golden Bay")
    assert got["areas"] == [{"name": "Danang Golden Bay", "district": "Sơn Trà", "ward": "Sơn Trà"}]


def test_filter13_furama_is_a_sourced_landmark():
    assert parse_client_request("Need a room near Furama")["district"] == "Ngũ Hành Sơn"


def test_filter13_date_range_does_not_hide_a_month_lease():
    assert parse_client_request("Need a room from 20-22/11, for 6 months")["lease_months"] == 6


def test_filter13_fraction_unrelated_to_lease_does_not_erase_it():
    assert parse_client_request("Need 2/3br for 6 months")["lease_months"] == 6


def test_filter13_month_choices_and_decimals_choose_the_lowest_whole_term():
    assert parse_client_request("Need 3, 6, or 9 months")["lease_months"] == 3
    assert parse_client_request("Need 3 to 5.5 months")["lease_months"] == 3


def test_filter13_supply_after_a_seeking_word_is_not_a_renter_request():
    assert is_renter_request("Need an apartment; owner price only 5m") is False


def test_filter13_roommate_offer_is_not_a_renter_request():
    assert is_renter_request("Looking for a roommate to share my apartment") is False


def test_filter13_living_near_an_office_and_a_shophouse_are_housing_requests():
    assert is_renter_request("Need apartment near company office") is True
    assert is_renter_request("Need shophouse to live in") is True
    got = parse_client_request("Need 4 to 5 apartments plus one shophouse as an office")
    assert is_renter_request("Need 4 to 5 apartments plus one shophouse as an office") is True
    assert got["property_type"] == "apartment"
