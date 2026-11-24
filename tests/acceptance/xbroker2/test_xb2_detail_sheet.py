"""XBDETAIL (Khanh 23/11/2026): bảng trượt "Chi tiết" trên bảng đề xuất cần đủ thông tin căn nhưng KHÔNG lộ số nhà,
liên hệ, tên môi giới, bản đồ chính xác. API: mỗi item của GET /api/xbroker/<rid>/board có thêm khoá "detail" (chỉ THÊM,
khoá cũ giữ nguyên, không thêm endpoint GET mới).

ACCEPTANCE FILE (rule R21): do cổng viết. Codex/Sonnet không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.

Hợp đồng item["detail"] (dict):
  - "photos": list URL (chuỗi) của MỌI ảnh căn (căn thử có 3 ảnh -> 3 phần tử).
  - "description": chuỗi (mô tả đã lọc số điện thoại; "" nếu không có).
  - có mặt các khoá (giá trị có thể None/rỗng): amenities, highlights, floor_number, balcony_direction, view_labels,
    min_lease_months, electricity_price, water_price, management_fee, property_type, market.
  - KHÔNG có khoá nào trong FORBIDDEN, ở item lẫn detail; toàn bộ JSON của item không chứa số nhà, số căn, số điện thoại
    nào (của môi giới hay trong mô tả).
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_xb2_r2c import (HOUSE, MG, MG2, PHONE_A, PHONE_B, UNIT, get_board, h, mylisting, post, propose)  # noqa: E402,F401

FORBIDDEN = ("phone", "landlord_phone", "primary_phone", "raw_text", "house_number", "unit_number", "private_note",
             "address", "map", "map_hint", "landlord_name", "owner_name", "broker_name", "broker_phone")
NEEDED = ("amenities", "highlights", "floor_number", "balcony_direction", "view_labels", "min_lease_months",
          "electricity_price", "water_price", "management_fee", "property_type", "market")
DESC_PHONE = "0905123456"


@pytest.fixture
def one(h):
    lid = mylisting(h, MG, description="Căn đẹp gần biển. Gọi chủ nhà %s để xem." % DESC_PHONE, floor_number=12)
    cid, rid = post(h)
    assert propose(h, MG, rid, [lid])[0] == 200
    status, board = get_board(h, rid)
    assert status == 200, board
    return next(i for i in board["items"] if i["id"] == lid)


def test_item_has_detail_dict_with_all_photos(one):
    d = one.get("detail")
    assert isinstance(d, dict), sorted(one)
    assert isinstance(d["photos"], list) and len(d["photos"]) == 3, d["photos"]
    assert all(isinstance(u, str) and u for u in d["photos"])


def test_detail_has_needed_keys_and_description(one):
    d = one["detail"]
    for key in NEEDED:
        assert key in d, key
    assert isinstance(d["description"], str) and "gần biển" in d["description"]
    assert d["floor_number"] == 12


def test_detail_hides_contact_house_number_and_exact_map(one):
    for scope in (one, one["detail"]):
        bad = [k for k in FORBIDDEN if k in scope]
        assert not bad, bad
    blob = json.dumps(one, ensure_ascii=False)
    for secret in (UNIT, HOUSE, "Số 12", PHONE_A, PHONE_B, DESC_PHONE):
        assert secret not in blob, secret


def test_old_item_keys_still_present(one):
    for key in ("id", "label", "score", "shortlisted", "skipped", "confirmed", "rented", "title", "price_vnd",
                "bedroom_label", "area_m2", "photo", "street", "contact_open"):
        assert key in one, key


def test_non_owner_still_gets_404(h, one):
    status, _ = h.web("GET", "/api/xbroker/zzz/board", uid=MG2)
    assert status in (403, 404)
