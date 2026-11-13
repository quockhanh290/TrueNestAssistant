import pytest
from intake import parser as P

SEEK = [
    "Нужна 2-комнатная квартира, бюджет $500 в месяц",
    "想找两房的公寓，预算$450每月",
    "2룸 아파트 구해요. 예산 월 $450",
    "Ищем студию в Дананге, бюджет 500$ в месяц",
]
OFFER = [
    "Сдаётся студия на Phan Tu, 8 млн/мес",
    "出租 公寓 一室一厅 每月800万越南盾",
    "임대합니다 스튜디오 월 700만동",
]


@pytest.mark.parametrize("t", SEEK)
def test_seekers_are_not_listings(t):
    assert P.intake_verdict(t)[0] != "listing", t


@pytest.mark.parametrize("t", OFFER)
def test_offers_are_listings(t):
    assert P.intake_verdict(t)[0] == "listing", t
