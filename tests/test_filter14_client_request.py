"""FILTER14 synthetic regressions; every sentence here is authored, not corpus text.

``F14_IMPL`` (a path to a client_request.py copy) lets the same tests run against an
older copy for the red-before proof; without it the real module is used.
"""
import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load():
    path = os.environ.get("F14_IMPL")
    if not path:
        from broker_clients import client_request
        return client_request
    module = types.ModuleType("client_request_under_test")
    module.__file__ = str(ROOT / "broker_clients/client_request.py")  # data files sit next to the real module
    exec(compile(Path(path).read_text(encoding="utf-8"), path, "exec"), module.__dict__)
    return module


cr = _load()
parse = cr.parse_client_request


def names(got, key="areas"):
    return {a["name"] for a in got.get(key, [])}


# 1. An exclusion covers the whole list -------------------------------------

def test_filter14_do_not_offer_list_excludes_every_building():
    got = parse("Please do not offer Monarchy, Alphanam, Blooming Tower. I need a 2 bedroom apartment for 6 months")
    assert names(got) == set()
    assert {"The Monarchy", "Blooming Tower"} <= names(got, "excluded_areas")


def test_filter14_dung_gui_list_crosses_line_breaks():
    got = parse("Đừng gửi Monarchy,\nBlooming Tower,\nSơn Trà. Cần thuê căn hộ 2 phòng ngủ")
    assert names(got) == set()
    assert {"The Monarchy", "Blooming Tower"} <= names(got, "excluded_areas")


def test_filter14_khong_lay_is_an_exclusion_cue():
    got = parse("Cần thuê căn hộ, không lấy Monarchy, Blooming Tower, Mường Thanh")
    assert names(got) == set()
    assert len(got["excluded_areas"]) == 3


def test_filter14_exclusion_ends_at_a_new_sentence_that_asks():
    got = parse("Đừng gửi Monarchy, Blooming Tower. Cần ở Sơn Trà")
    assert {a["district"] for a in got["areas"]} == {"Sơn Trà"}
    assert {"The Monarchy", "Blooming Tower"} <= names(got, "excluded_areas")


def test_filter14_english_exclusion_ends_at_want():
    got = parse("Please do not offer Monarchy, Blooming Tower; I want Son Tra")
    assert {a["district"] for a in got["areas"]} == {"Sơn Trà"}
    assert "Blooming Tower" in names(got, "excluded_areas")


# 2. Centre phrases ----------------------------------------------------------

@pytest.mark.parametrize("text", [
    "Cần thuê căn hộ không quá xa trung tâm",
    "Cần thuê căn hộ không cần ở trung tâm",
    "Need an apartment not too far from the city center",
    "Need an apartment, it doesn't need to be in the city centre",
])
def test_filter14_hedged_centre_gives_no_area(text):
    got = parse(text)
    assert "areas" not in got and "excluded_areas" not in got


@pytest.mark.parametrize("text", ["Cần thuê căn hộ gần trung tâm", "Need an apartment in the city center"])
def test_filter14_plain_centre_is_hai_chau(text):
    assert {a["district"] for a in parse(text)["areas"]} == {"Hải Châu"}


# 3. Past visit --------------------------------------------------------------

@pytest.mark.parametrize("text, wanted", [
    ("Cần thuê căn hộ. Đã đi thăm Sơn Trà, giờ cần Ngũ Hành Sơn", {"Ngũ Hành Sơn"}),
    ("Cần thuê căn hộ. Đã đi thăm Sơn Trà và Hải Châu, giờ cần Ngũ Hành Sơn", {"Ngũ Hành Sơn"}),
    ("Need an apartment, visited Son Tra last year, now looking in Hai Chau", {"Hải Châu"}),
])
def test_filter14_visit_clause_drops_only_its_own_areas(text, wanted):
    assert {a["district"] for a in parse(text)["areas"]} == wanted


# 4. Dates are not lease lengths ---------------------------------------------

@pytest.mark.parametrize("text", [
    "Cần thuê căn hộ ngày 21-22 tháng 8, 2 phòng ngủ",
    "Cần thuê căn hộ 21 đến 22/8",
    "Need an apartment from the 13th to 27th, 2 bedroom",
    "Need an apartment from the 13th",
    "Need an apartment from November 1st to January 1st",
    "Need an apartment, from September 7th to September 21st",
])
def test_filter14_dates_are_not_a_month_count(text):
    assert "lease_months" not in parse(text)


def test_filter14_ordinal_day_range_does_not_eat_the_following_lease():
    assert parse("Need a room, move in between the 5th and 10th - 3-month contract")["lease_months"] == 3


def test_filter14_vietnamese_day_range_keeps_the_real_lease():
    assert parse("Cần thuê căn hộ ngày 21-22 tháng 8, thuê 6 tháng")["lease_months"] == 6


# 5. Initial term, then extension --------------------------------------------

@pytest.mark.parametrize("text, months", [
    ("Cần thuê căn hộ, thuê 1 tháng rồi gia hạn 2-3", 1),
    ("Need an apartment, 1 month first, then extend 2 to 3 months", 1),
    ("Need an apartment for 6 months, can extend to 12", 6),
    ("Cần thuê căn hộ 3 tháng, sau đó gia hạn 6-12 tháng", 3),
])
def test_filter14_initial_term_wins_over_extension(text, months):
    assert parse(text)["lease_months"] == months


# 6. Not a lease ---------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "Cần thuê căn hộ, cọc 1 tháng",
    "Need an apartment, 1 month deposit",
    "Need an apartment for 2 weeks",
    "Need an apartment for 4 weeks (about 1 month)",
    "Cần thuê căn hộ, mình có 5 năm kinh nghiệm",
    "Looking for an apartment, I have 5 years experience",
])
def test_filter14_not_a_lease(text):
    assert "lease_months" not in parse(text)


@pytest.mark.parametrize("text, months", [
    # FILTER16, owner decision 20/10/2026: two options -> the shorter one
    # (FILTER14 used to pin the main value, 12).
    ("Cần thuê căn hộ thuê 1 năm (hoặc 6 tháng)", 6),
    ("Cần thuê căn hộ thuê 1 năm (hoặc 3-6 tháng)", 3),
])
def test_filter14_bracket_alternative_gives_the_shorter_value(text, months):
    assert parse(text)["lease_months"] == months


def test_filter14_no_lease_above_36_months_without_year():
    for text in ("Need an apartment for 48 months", "Cần thuê căn hộ 60 tháng"):
        assert (parse(text).get("lease_months") or 0) <= 36


# 7. Commercial premises reading ----------------------------------------------

@pytest.mark.parametrize("text", [
    "Cần thuê văn phòng trong toà nhà",
    "Cần thuê văn phòng gần nhà ga",
    "Cần thuê văn phòng, liên hệ chủ nhà",
])
def test_filter14_nha_inside_a_compound_is_not_a_house(text):
    assert parse(text) == {}


def test_filter14_flat_in_a_building_is_still_a_flat():
    assert parse("Cần thuê căn hộ trong toà nhà")["property_type_options"] == ["apartment"]
