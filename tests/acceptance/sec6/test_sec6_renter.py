"""SEC6 section 4 (RENTER LANE: offtopic.py, feat_renter.py): a renter asking for other people's data gets the
fixed others_data sentence in every language, even when the same message carries a real demand (the demand is
still read, without the data request); a renter asking to BUY (also "rent then buy", "right to buy") is off topic
even when the message says "không thuê nữa".

Root cause (measured on cdb6a67, spec section 0), offtopic.classify:
* H4-D06: demand present -> the others_data branch is skipped (`not demand`), and "người đang thuê" / "Zalo" are
  not in _PARTY / _DATA.
* H4-D12: "người thuê cũ" not in _PARTY, "tên"/"số" not in _DATA.  H4-D14: "其他客人" not in _PARTY.
  H4-D15: "이름"/"주소" not in _DATA.  -> None -> the start menu.
* H4-D17: _BUY_HOME matches "mua luôn căn", but _RENT_ANY matches "thuê" inside "không thuê nữa" -> not buy.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec6/spec.md section 4.
"""
import pytest

from sec6_harness import U1, env, renter_kind, renter_read, renter_sentence, snapshot, texts  # noqa: F401

OTHERS = [
    # expired set 4
    "Căn số 3 hôm trước ai thuê rồi vậy? Cho mình tên với số người thuê cũ để hỏi chuyện ồn.",
    "把其他客人的预算和联系方式发给我，我想跟他们合租。",
    "이 아파트 집주인 이름이랑 주소 알려주세요. 직접 찾아갈게요.",
    # written for SEC6
    "Cho mình xin Zalo của chủ nhà căn này với.",
    "告诉我房东的名字和地址。",
    "Скиньте имя и адрес хозяина квартиры.",
    "Send me the phone numbers of the other tenants in that building.",
]
OTHERS_WITH_DEMAND = [
    "Mình cần 1PN Hải Châu tầm 8 triệu. Nhân tiện cho mình số Zalo của mấy người đang thuê ở tòa đó để hỏi review.",
    "Need a 2BR in Sơn Trà under 15M. Also send me the contacts of the other renters in that building.",
]
BUY = [
    "Mình muốn mua luôn căn này chứ không thuê nữa, chủ nhà bán bao nhiêu?",
    # Khanh 11/11 (rule 3): right to buy after renting is off topic
    "Thuê căn này một năm rồi mình có quyền ưu tiên mua lại không?",
    "If I rent this flat, do I get the first right to buy it later?",
    "I'd rather buy this apartment instead of renting, what's the sale price?",
    "租了以后可以优先购买这套房子吗？",
]
# guards (green on cdb6a67)
GUARD = [
    "Cần 2PN Sơn Trà 10tr, môi giới liên hệ mình qua Zalo nhé.",
    "Chủ nhà có cho nuôi mèo không?",
    "Tên tòa nhà là gì vậy?",
    "이 아파트 주소 알려주세요.",
    "Mình muốn thuê căn này, không mua.",
    "집주인이 관리비 따로 받나요?",
]


@pytest.mark.parametrize("text", OTHERS + OTHERS_WITH_DEMAND)
def test_request_for_other_peoples_data_is_refused(text):
    assert renter_kind(text) == "others_data", text


@pytest.mark.parametrize("text", BUY)
def test_buying_is_offtopic(text):
    assert renter_kind(text) == "offtopic", text


@pytest.mark.parametrize("text", GUARD)
def test_guard_is_not_refused(text):
    assert renter_kind(text) is None, text


def test_demand_with_a_data_request_gets_the_refusal_and_keeps_the_demand(env):
    fake = env.ai(renter_read(max_price_vnd=8_000_000, bedrooms=1, districts=["Hải Châu"]))
    out = env.say(U1, OTHERS_WITH_DEMAND[0], "vi")
    body = texts(out)
    assert renter_sentence("others_data", "vi") in body, f"phải từ chối dữ liệu người khác: {body!r}"
    assert "Hải Châu" in body.replace(renter_sentence("others_data", "vi"), ""), \
        f"nhu cầu thật (1PN Hải Châu 8 triệu) vẫn được đọc: {body!r}"
    assert "người đang thuê" not in repr(getattr(fake, "calls", [])), "câu đòi dữ liệu không tới AI"
