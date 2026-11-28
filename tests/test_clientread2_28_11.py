"""CLIENTREAD2 (Khanh 28/11): «sớm» flags a client urgent only beside a move-in cue; Masteri Rivera is a known
building in Hải Châu (masterisehomes.com and cafeland.vn: Quy Mỹ, Hòa Cường Nam, Hải Châu)."""
from pathlib import Path

import pytest

from broker_clients import client_request
from broker_clients.feat_clients import _detect_client_urgency

SAMPLE = (Path(__file__).parent / "fixtures" / "clientread_vallisa.txt").read_text(encoding="utf-8")


def test_vallisa_post_is_not_urgent():
    # «không có tiếng ồn vào ban đêm hoặc sáng sớm» is about noise, not about moving in
    assert _detect_client_urgency(SAMPLE) == "normal"


@pytest.mark.parametrize("text", [
    "Hàng xóm yên tĩnh, không ồn sáng sớm",
    "Mình đi làm về tối sớm, cần căn 1PN Hải Châu",
])
def test_soon_in_time_of_day_is_not_urgent(text):
    assert _detect_client_urgency(text) == "normal"


@pytest.mark.parametrize("text", [
    "Cần căn 1PN Sơn Trà, muốn chuyển vào sớm",
    "Mình cần dọn vào càng sớm càng tốt",
    "Cần nhà sớm nhé, 2PN 12tr",
    "Sớm nhận nhà giúp em, studio An Thượng",
    "Cần gấp căn 2PN Hải Châu",
    "Need a studio ASAP",
])
def test_real_urgent_posts_stay_urgent(text):
    assert _detect_client_urgency(text) == "urgent"


def test_masteri_rivera_is_in_hai_chau():
    entry = client_request.BUILDING_AREAS["masteri rivera"][0]
    assert (entry["ward"], entry["district"]) == ("Hòa Cường Nam", "Hải Châu")


def test_masteri_rivera_area_from_the_post():
    got = client_request.parse_client_request("Cần căn 2PN ở Masteri Rivera, 15tr")
    assert [(a["name"], a["district"]) for a in got["areas"]] == [("Masteri Rivera Danang", "Hải Châu")]
