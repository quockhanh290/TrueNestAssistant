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


# ---- BWFIX3 vòng 3 (Khanh 28/11) ----
def _texts(html, cls):
    return [n.text for n in n2.tree(html).nodes if cls in (n.attrs.get("class") or "").split()]


@needs_node
def test_match_row_head_first_type_on_row_two(tmp_path):
    """Căn hợp với khách: dòng đầu tên tòa (không có thì đường), loại + PN xuống hàng 2."""
    base = {"price_vnd": 12_000_000, "bedrooms": 1, "district": "Hải Châu", "status": "submitted",
            "match_score": 90, "matched": True, "stale": False, "property_type": "apartment"}
    items = [dict(base, id="L1", building_name="Sun Cosmo Residence", street="Trần Thị Lý"),
             dict(base, id="L2", street="Lê Duẩn", bedrooms=3, property_type="house")]
    replies = {"/api/send/listings": {"items": items, "total": 2, "empty_state": None, "stale_count": 0,
                                      "client": {"id": "c1", "name": "Lan"}, "max_listings": 3}}
    import test_v3_n3 as n3
    html = n3.v3(tmp_path, "/clients/c1/matches", replies=replies)["html"]
    l1 = [t.strip() for t in _texts(html, "v3-ml__l1")]
    l2 = _texts(html, "v3-ml__l2")
    assert l1[:2] == ["Sun Cosmo Residence", "Lê Duẩn"], l1
    assert "1PN" in l2[0] and "3PN" in l2[1], l2


def _status_text(tmp_path, **over):
    item = dict(n2._listing(1), **over)
    replies = dict(n2.LIST_REPLY, **{"/api/listings": {"items": [item], "total": 1, "status_group_counts": {}}})
    return " ".join(_texts(n2.v3(tmp_path, "/listings", replies=replies)["html"], "v3-st3"))


@needs_node
def test_draft_row_label_ready_vs_missing(tmp_path):
    assert "Chưa đăng" in _status_text(tmp_path, status="draft", missing_required=[], draft_label="Chưa đăng")
    assert "Bổ sung" in _status_text(tmp_path, status="draft", missing_required=[{"field": "bathrooms"}],
                                     draft_label="Bổ sung")


def test_server_draft_label_and_no_soon_on_drafts():
    """Một luật (listing_rules.draft_label) cho app và bot; trống/sắp trống chỉ cho căn đã đăng."""
    from webapp import api
    from db import listing_rules
    full = {"price_vnd": 18e6, "primary_phone": "0905000111", "district": "Hải Châu", "bedrooms": 3,
            "bathrooms": 2, "property_type": "house", "furnishing": "full", "available_from": "2099-12-01",
            "min_lease_months": 6, "deposit_months": 1, "pet_policy": "not_allowed"}
    ready = {"id": 1, "status": "draft", "parsed": full, "photo_file_ids": ["a"], "created_at": 0, "updated_at": 0}
    lack = dict(ready, parsed=dict(full, bathrooms=None))
    assert listing_rules.draft_label(ready) == "Chưa đăng"
    assert listing_rules.draft_label(lack) == "Bổ sung"
    assert listing_rules.draft_label(dict(ready, status="submitted")) is None
    assert api.listing_chip_flags(ready)["soon"] is False
    assert api.listing_chip_flags(dict(ready, status="submitted"))["soon"] is True
