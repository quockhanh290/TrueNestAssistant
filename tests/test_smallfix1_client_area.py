"""SMALLFIX1: client-area reading follows AREAACCENT (owner 05/11)."""

from geo import locations


def _mutation_accept_every_shape():
    locations._accents_contradict = lambda *_args, **_kwargs: False


def _mutation_reject_every_shape():
    locations._accents_contradict = lambda *_args, **_kwargs: True


MUTATIONS = {
    "client_accept_every_shape": (_mutation_accept_every_shape, ["locations._accents_contradict"]),
    "client_reject_every_shape": (_mutation_reject_every_shape, ["locations._accents_contradict"]),
}


def ward(text):
    return locations.guess_client_area(text).get("ward")


def test_client_area_rejects_hai_van_from_other_letter_shape():
    assert ward("Trạm hải văn") != "Hải Vân"


def test_client_area_rejects_thang_an_from_other_letter_shape():
    assert ward("Khách cần thuê 3 tháng An") != "Thăng An"


def test_client_area_ignores_tone_mark_style():
    assert ward("Khách tìm nhà Hoà Khánh") == ward("Khách tìm nhà Hòa Khánh") == "Hòa Khánh"


def test_client_area_still_accepts_unaccented_place_text():
    assert ward("khach tim nha hoa khanh") == "Hòa Khánh"


def test_normal_client_request_still_reads_its_area():
    assert ward("Khách cần thuê căn hộ 2PN ở Mỹ An") == "Ngũ Hành Sơn"
