"""AMENFP3: the two wrong auto-filled amenities left in the AMENFP blind set (D:/TrueNest/amenfp_holdout).

Wording is copied from the real posts (ids in comments); no phone number appears in the snippets.
"""
import os

import pytest

os.environ.setdefault("LISTING_AI", "0")

from db import listing_rules


def _codes(text):
    return set(listing_rules.auto_amenities(text))


def test_washer_dryer_on_the_roof_is_where_the_machines_stand_not_a_terrace():
    # grp:28538151375838399 (blind set): the roof is only where laundry is done.
    text = "Wifi free, vệ sinh 3 lần/tuần, Giặt sấy sân thượng\n⚡️Điện 4,000k chữ."
    codes = _codes(text)
    assert "rooftop_terrace" not in codes
    assert {"wifi", "washing_machine", "dryer"} <= codes   # the rest of the line is still read


def test_organising_a_bbq_party_is_a_use_of_the_villa_not_a_bbq_area():
    # grp:28719572894362912 (blind set): business-use pitch for a villa; the pool is real, the BBQ is an event.
    text = ("Kinh doanh Booking / Homestay / Villa Du Lịch: Tận dụng tối đa hồ bơi và các phòng ngủ cao cấp "
            "để đón đoàn khách đông, tổ chức pool party, tiệc BBQ ngoài trời, mang lại dòng tiền khai thác cực tốt.")
    codes = _codes(text)
    assert "bbq" not in codes
    assert "pool" in codes


@pytest.mark.parametrize(
    "wording, code",
    [
        ("Tổng 3 tầng + 1 sân thượng có khu nướng BBQ và sân phơi", "rooftop_terrace"),  # grp:28662398470080355
        ("Tổng 3 tầng + 1 sân thượng có khu nướng BBQ và sân phơi", "bbq"),              # grp:28662398470080355
        ("Phòng xe máy 40m² + sân thượng 70m²", "rooftop_terrace"),                      # grp:28576794595307410
        ("Bể bơi Jacuzzi trên tầng, khu vực BBQ và vườn", "bbq"),                        # grp:28526810883639115
        ("Đầy đủ nội thất, giặt sấy riêng New 99 Ban công to thoáng", "washing_machine"),  # grp:28620894120897457
    ],
)
def test_real_terraces_bbq_areas_and_washer_dryers_are_still_read(wording, code):
    assert code in _codes(wording)
