"""DEALNOTE 11/12: a clause about other renters / the deal state never reaches the renter page.

Staging /m/kakhokhao1/tg:4d2c089d816e showed «..., đang có khách đặt lịch xem lần hai.» (demo seed L14 text).
Only that clause is removed; the rest of the broker's sentence stays.
"""
import pytest

from db import descsrc

CUT = [
    ("Căn 2 phòng ngủ tầng 15 nhìn sông Hàn, đang có khách đặt lịch xem lần hai.",
     "Căn 2 phòng ngủ tầng 15 nhìn sông Hàn."),
    ("Nhà 3 tầng 4 phòng ngủ, sân vườn trước nhà, khách vừa đặt cọc.",
     "Nhà 3 tầng 4 phòng ngủ, sân vườn trước nhà."),
    ("Nhà 2 tầng trong kiệt yên tĩnh, đã cho thuê.", "Nhà 2 tầng trong kiệt yên tĩnh."),
    ("Studio mới. Đã có 2 khách hẹn xem chiều nay. Gần biển.", "Studio mới. Gần biển."),
    ("Căn góc view biển, hiện có nhiều người hỏi.", "Căn góc view biển."),
    ("Đang có khách đặt lịch xem lần hai.", ""),
    ("2BR on the 15th floor, another tenant has booked a second viewing.", "2BR on the 15th floor."),
    ("Sea view studio. It is already rented.", "Sea view studio."),
    ("2-bedroom apartment on the 15th floor overlooking the Han River, with a second viewing booked by a guest.",
     "2-bedroom apartment on the 15th floor overlooking the Han River."),
]

KEEP = [
    "Phù hợp khách nước ngoài làm việc từ xa.",
    "Chủ nhà đã cho thuê 5 năm, rất dễ tính.",
    "Hỗ trợ khách xem nhà mọi lúc, báo trước 30 phút.",
    "Có chỗ đậu xe cho khách đến chơi.",
    "Đã có máy giặt, tủ lạnh, bếp từ.",
    "Already furnished, move in now.",
    "Good for guests who work remotely; two bedrooms.",
]


@pytest.mark.parametrize("raw,want", CUT)
def test_deal_note_clause_leaves_public_text(raw, want):
    assert descsrc.clean_public_text(raw) == want


@pytest.mark.parametrize("raw", KEEP)
def test_home_facts_stay(raw):
    assert descsrc.clean_public_text(raw) == raw


@pytest.mark.parametrize("raw,_want", CUT)
def test_cleaner_stays_idempotent(raw, _want):
    once = descsrc.clean_public_text(raw)
    assert descsrc.clean_public_text(once) == once


def test_public_description_of_confirmed_listing():
    listing = {"description_source": "broker",
               "parsed": {"description": CUT[0][0]}}
    assert descsrc.public_description(listing) == "Căn 2 phòng ngủ tầng 15 nhìn sông Hàn."
    # the broker's own text is untouched (only the renter view drops the clause)
    assert listing["parsed"]["description"] == CUT[0][0]


def test_renter_render_vi_drops_clause():
    from ai import translate
    listing = {"id": "tg:dealnote", "description_source": "broker",
               "parsed": {"description": CUT[0][0], "highlights": ["View sông"], "amenities": []}}
    out = translate.listing_for_public_render(listing, "vi", schedule_missing=False)
    assert "lần hai" not in out["parsed"]["description"]
    assert out["parsed"]["description"] == "Căn 2 phòng ngủ tầng 15 nhìn sông Hàn."
