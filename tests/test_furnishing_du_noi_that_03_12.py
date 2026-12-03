"""RENTERINTAKE A (điều phối đồng ý 03/12): «đủ nội thất» đọc thành full ở cả hai phía.

Phía khách (bot Ember) và phía môi giới (MG nhập yêu cầu của khách) đều đi qua db.request_fields.read_furnishing;
phía MG còn đi qua broker_clients.client_request.parse_client_request. Đây là đổi hành vi phía MG có chủ đích.
"""
import pytest

from broker_clients.client_request import parse_client_request
from db.request_fields import read_furnishing


@pytest.mark.parametrize("text, expected", [
    ("Cần căn 2 phòng ngủ đủ nội thất, 15 triệu", "full"),           # câu mới: trước 03/12 ra basic
    ("can ho 1pn du noi that gan bien", "full"),                       # không dấu
    ("Cần căn đầy đủ nội thất", "full"),                               # đối chứng: vốn đã full
    ("Cần căn nội thất cơ bản", "basic"),                              # đối chứng
    ("Cần căn có nội thất", "basic"),                                  # đối chứng
    ("Không cần nội thất, nhà trống cũng được", "empty"),              # đối chứng
    ("Cần căn 2 phòng ngủ 15 triệu", None),                            # không nói thì không đoán
])
def test_read_furnishing_both_sides(text, expected):
    assert read_furnishing(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Khách cần căn 2pn đủ nội thất Sơn Trà dưới 15tr", "full"),
    ("Khách cần căn 2pn nội thất cơ bản Sơn Trà dưới 15tr", "basic"),
    ("Khách cần căn 2pn không cần nội thất Sơn Trà dưới 15tr", "empty"),
])
def test_broker_client_request_reads_du_noi_that(text, expected):
    assert parse_client_request(text).get("furnishing") == expected
