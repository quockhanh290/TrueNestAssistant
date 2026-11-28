"""BWFIX3 (broker-walk 28/11, 12/13): chi tiết căn NHÁP v3 không có nút chính "Gửi khách".

Nháp còn thiếu mục bắt buộc: "Bổ sung thông tin" (BWFIX2 H). Nháp đủ mục mà chưa đăng: "Đăng tin".
Căn đang đăng vẫn "Gửi khách" / "Hẹn xem".
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path

import test_v3_n2 as n2
from test_v3_n2fix import detail

needs_node = n2.needs_node


@needs_node
def test_complete_draft_main_button_is_publish(tmp_path):
    for status in ("draft", "pending_info"):
        r = n2.v3(tmp_path, "/listings/L1", replies=detail(status=status, missing_required=[]))
        assert n2.bottom(r["buttons0"])[0] == "Đăng tin", (status, r["buttons0"])


@needs_node
def test_live_listing_still_sends(tmp_path):
    r = n2.v3(tmp_path, "/listings/L1", replies=detail(status="submitted", missing_required=[]))
    assert n2.bottom(r["buttons0"]) == ("Gửi khách", "Hẹn xem"), r["buttons0"]


# ---- BWFIX3 phương án B (Khanh 28/11): dòng đầu = tên tòa nếu có, không thì tên đường (U3.listingHead) ----
def _rows(html):
    return [n.text for n in n2.tree(html).nodes if "v3-lr__t" in (n.attrs.get("class") or "")]


@needs_node
def test_list_row_head_is_building_then_street(tmp_path):
    items = [dict(n2._listing(1), building_name="Sun Cosmo Residence", street="Trần Thị Lý"),
             dict(n2._listing(2), street="Lê Duẩn")]
    replies = dict(n2.LIST_REPLY, **{"/api/listings": {"items": items, "total": 2, "status_group_counts": {"active": 2}}})
    heads = _rows(n2.v3(tmp_path, "/listings", replies=replies)["html"])
    assert heads[:2] == ["Sun Cosmo Residence", "Lê Duẩn"], heads


@needs_node
def test_detail_head_is_building_when_present(tmp_path):
    html = n2.v3(tmp_path, "/listings/L1", replies=detail(building_name="Sun Cosmo Residence"))["html"]
    h1 = [n.text for n in n2.tree(html).nodes if n.tag == "h1" and "tn-dn" in (n.attrs.get("class") or "")]
    assert h1 and h1[0].strip() == "Sun Cosmo Residence", h1


def test_server_summary_carries_building_name():
    from db import listing_rules
    row = {"id": 1, "status": "submitted", "parsed": {"building_name": "Sun Cosmo Residence", "street": "Trần Thị Lý"}}
    assert listing_rules.listing_summary_fields(row)["building_name"] == "Sun Cosmo Residence"
