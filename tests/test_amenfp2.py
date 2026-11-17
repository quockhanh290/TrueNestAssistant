"""AMENFP2 owner decisions, using wording from real rental.db posts."""
import os

import pytest

os.environ.setdefault("LISTING_AI", "0")

from db import listing_rules


def _codes(text):
    return set(listing_rules.auto_amenities(text))


def test_plain_laundry_facilities_do_not_claim_a_washing_machine():
    # grp:28705549859098549, C:/tmp/amenfp2_prompt.txt:4.
    codes = _codes("Fully, laundry facilities, suitable for 2 people")
    assert "washing_machine" not in codes


@pytest.mark.parametrize(
    "wording",
    [
        "Private laundry",  # grp:28681575688162633
        "Separate laundry",  # grp:28658183100501892
        "Shared laundry",  # grp:28676909335295935
        "Máy giặt riêng",  # grp:28701886379464897
    ],
)
def test_explicit_private_separate_shared_or_machine_laundry_stays_a_washer(wording):
    # C:/tmp/amenfp2_prompt.txt:4.
    assert "washing_machine" in _codes(wording)


def test_laundry_facilities_with_an_explicit_machine_still_claim_a_washer():
    # grp:28666669096319959, C:/tmp/amenfp2_prompt.txt:4.
    codes = _codes("Laundry Facilities: Private washing machine in-unit, shared dryer available")
    assert "washing_machine" in codes


@pytest.mark.parametrize(
    "wording",
    [
        "3BR Mini Villa With Jacuzzi Pool",  # grp:28592106347109568
        "Bể bơi Jacuzzi trên tầng, khu vực BBQ và vườn",  # grp:28526810883639115
        "10 m² heated hydro-jacuzzi pool",  # grp:28762035180116683
        "Hồ bơi jacuzzi",  # grp:28762396346747233
    ],
)
def test_jacuzzi_pool_wording_claims_both_pool_and_spa(wording):
    # C:/tmp/amenfp2_prompt.txt:5.
    assert {"pool", "spa_sauna"} <= _codes(wording)


@pytest.mark.parametrize(
    "wording",
    [
        "Private Jacuzzi",  # grp:28592705007049702
        "Jacuzzi trên tầng",  # grp:28526810883639115
        "HEATED JACUZZI",  # grp:28762035180116683
        "Có hồ sục",  # grp:28738507303667990
    ],
)
def test_jacuzzi_without_a_pool_word_stays_spa_only(wording):
    # C:/tmp/amenfp2_prompt.txt:5.
    codes = _codes(wording)
    assert "spa_sauna" in codes
    assert "pool" not in codes


@pytest.mark.parametrize(
    "wording",
    [
        "ROOFTOP POOL",  # grp:28704885275831674
        "Gym rooftop",  # grp:28592706173716252
        "Rooftop Infinity Pool",  # grp:28676079692045566
    ],
)
def test_rooftop_hosted_pool_or_gym_does_not_claim_a_terrace(wording):
    # C:/tmp/amenfp2_prompt.txt:6.
    assert "rooftop_terrace" not in _codes(wording)


@pytest.mark.parametrize(
    "wording",
    [
        "An ninh",  # grp:28690628573924011
        "An ninh tốt",  # grp:28701886379464897
    ],
)
def test_bare_security_praise_does_not_claim_security(wording):
    # C:/tmp/amenfp2_prompt.txt:7.
    assert "security" not in _codes(wording)


@pytest.mark.parametrize(
    "wording",
    [
        "An ninh 24/7",  # grp:28681896168130585
        "Camera an ninh 24/24",  # grp:28736783044623955
        "Bảo vệ",  # grp:28593535039624191
        "security guard",  # grp:28690430500119864
    ],
)
def test_explicit_security_evidence_still_claims_security(wording):
    # C:/tmp/amenfp2_prompt.txt:7.
    assert "security" in _codes(wording)
