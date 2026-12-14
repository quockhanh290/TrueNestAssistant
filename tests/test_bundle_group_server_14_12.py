"""BUNDLEGROUP 14/12/2026 (phương án C): Quản lý căn gộp HIỂN THỊ các tin cùng một bài nhiều loại căn.

Dữ liệu vẫn N tin (khóa nhóm = parsed.bundle70.siblings). Ghim ở máy chủ:
  S0 đo hiện trạng: không xin gộp (group không bật) thì 5 tin ra 5 dòng, không có khóa `group`.
  S1 bật gộp: bài 3 loại (1 đã thuê) + 2 tin lẻ = 3 dòng; total = số dòng, listing_total = số căn thật.
  S2 nhóm: n, open_n, giá thấp nhất trong các loại CÒN TRỐNG, id đúng thứ tự loại, dòng đại diện = loại rẻ nhất còn trống.
  S3 mọi loại đã thuê: open_n = 0, không còn giá «từ».
  S4 lọc trạng thái: «Còn trống» chỉ còn thành viên còn trống; «Đã thuê» còn 1 thành viên -> dòng thường.
  S5 anh em đã xóa / của môi giới khác bị bỏ qua; còn dưới 2 thì không là nhóm.
  S6 phân trang theo dòng, một nhóm không bị cắt đôi giữa hai trang.
  S7 số chip (status_counts) không đổi khi gộp; chế độ ids / không xin gộp không đổi.
  S8 đột biến: bỏ gộp (collapse trả từng tin) -> S1, S2 đỏ.
"""
import _layout  # noqa: F401
import os
import tempfile
from types import SimpleNamespace

import pytest

import db
from core import config
from db import bundle_groups

B = 940077
OTHER = 940078


@pytest.fixture
def env(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_bgrp_")
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "bgrp.db"))
    db.init_db()
    db.get_or_create_broker(B, "bgrp", "Bundle Group")
    db.get_or_create_broker(OTHER, "bgrp2", "Other Broker")
    return B


def _mk(broker, bed, price, status="submitted", **extra):
    parsed = {"bedrooms": bed, "price_vnd": price, "street": "Nguyễn Văn Linh", "district": "Hải Châu",
              "building_name": "Toà Sunrise A"}
    parsed.update(extra)
    res = db.create_listing(broker, raw_text="Cho thuê %sPN" % bed, status=status, lenient=True, parsed=parsed)
    return res[0] if isinstance(res, tuple) else res


def bundle(broker, specs, answer="all"):
    """specs = [(bedrooms, price, status)]; marks written exactly like intake/bundle70._apply."""
    ids = [_mk(broker, b, p, s) for b, p, s in specs]
    for i in ids:
        others = [x for x in ids if x != i]
        row = db.get_listing(i)
        parsed = dict(row["parsed"])
        parsed["bundle70"] = {"answer": answer, "sibling": others[0], "siblings": others}
        db.update_listing(i, parsed=parsed)
    return ids


def listing(**kw):
    from webapp import api
    return api.get_listings(B, limit=kw.pop("limit", 50), **kw)


def three_plus_two():
    ids = bundle(B, [(0, 7_500_000, "submitted"), (1, 9_500_000, "rented"), (2, 14_000_000, "submitted")])
    singles = [_mk(B, 2, 12_000_000), _mk(B, 3, 20_000_000)]
    return ids, singles


# ---------------------------------------------------------------- S0
def test_s0_default_is_flat_like_before(env):
    ids, singles = three_plus_two()
    body, code = listing()
    assert code == 200 and body["total"] == 5 and len(body["items"]) == 5
    assert not any("group" in i for i in body["items"]) and "listing_total" not in body


# ---------------------------------------------------------------- S1 / S2
def test_s1_group_is_one_row_totals_split_rows_vs_listings(env):
    ids, singles = three_plus_two()
    body, _ = listing(group=True)
    assert len(body["items"]) == 3 and body["total"] == 3 and body["listing_total"] == 5
    assert sum(1 for i in body["items"] if i.get("group")) == 1
    assert sum((i["group"]["n"] if i.get("group") else 1) for i in body["items"]) == body["listing_total"]


def test_s2_group_facts(env):
    ids, singles = three_plus_two()
    body, _ = listing(group=True)
    g = next(i for i in body["items"] if i.get("group"))
    grp = g["group"]
    assert grp["ids"] == [str(x) for x in ids] and grp["n"] == 3 and grp["open_n"] == 2
    assert grp["from_price_vnd"] == 7_500_000, "«từ» phải là giá thấp nhất trong các loại CÒN TRỐNG"
    assert g["id"] == ids[0], "dòng đại diện = loại còn trống rẻ nhất"
    assert [m["id"] for m in grp["members"]] == ids and len(grp["members"]) == 3
    # loại rẻ nhất mà đã thuê không kéo giá «từ» xuống
    ids2 = bundle(B, [(0, 5_000_000, "rented"), (1, 9_000_000, "submitted"), (2, 11_000_000, "submitted")])
    body, _ = listing(group=True)
    g2 = next(i for i in body["items"] if i.get("group") and i["id"] == ids2[1])
    assert g2["group"]["from_price_vnd"] == 9_000_000 and g2["group"]["open_n"] == 2


def test_s2b_group_specs_min_plus_rule_PENDING_KHANH_studio_is_zero(env):
    """LUẬT TẠM, CHỜ KHANH CHỐT ca có Studio (14/12). Hàng thông số «tối thiểu+»: phòng ngủ/WC/m² lấy số nhỏ nhất,
    «+» chỉ khi các loại khác nhau; Studio = 0 phòng ngủ nên Studio 25 m² + 1PN + 2PN ra «Studio+», 25+ m², WC không «+»."""
    from webapp import api
    a = _mk(B, 1, 9_000_000, bathrooms=1, area_m2=40)
    b = _mk(B, 2, 12_000_000, bathrooms=1, area_m2=55)
    c = _mk(B, 0, 7_000_000, bathrooms=1, area_m2=25)
    ids = [c, a, b]
    for i in ids:
        row = db.get_listing(i)
        parsed = dict(row["parsed"])
        parsed["bundle70"] = {"answer": "all", "sibling": ids[0], "siblings": [x for x in ids if x != i]}
        db.update_listing(i, parsed=parsed)
    body, _ = listing(group=True)
    g = body["items"][0]
    assert g["group"]["plus"] == {"bed": True, "bath": False, "area": True}, g["group"]["plus"]
    assert g["bedrooms"] == 0 and g["bedroom_label"] == "Studio" and g["bathrooms"] == 1 and g["area_m2"] == 25
    # mọi loại bằng nhau thì không có «+» ở hàng đó
    same = bundle(B, [(2, 9_000_000, "submitted"), (2, 10_000_000, "submitted")])
    body, _ = listing(group=True)
    g2 = next(i for i in body["items"] if i.get("group") and i["group"]["n"] == 2)
    assert g2["group"]["plus"]["bed"] is False and g2["bedroom_label"] == "2PN"


def test_s2c_specs_rule_removed_turns_s2b_red_PENDING_KHANH(env, monkeypatch):
    """Mutation: gỡ luật tối thiểu+ (trả số đầu, không «+») thì test ca Studio + 1PN + 2PN phải đỏ."""
    monkeypatch.setattr(bundle_groups, "spec_min", lambda values: (next((v for v in values if v is not None), None), False))
    with pytest.raises(AssertionError):
        test_s2b_group_specs_min_plus_rule_PENDING_KHANH_studio_is_zero(env)


def test_spec_min_unit():
    assert bundle_groups.spec_min([1, 2, 2]) == (1, True) and bundle_groups.spec_min([2, 2]) == (2, False)
    assert bundle_groups.spec_min([0, 1, 2]) == (0, True) and bundle_groups.spec_min([None, None]) == (None, False)


# ---------------------------------------------------------------- S3
def test_s3_all_rented_group_has_no_from_price(env):
    ids = bundle(B, [(1, 8_000_000, "rented"), (2, 10_000_000, "rented")])
    body, _ = listing(group=True)
    assert len(body["items"]) == 1
    g = body["items"][0]
    assert g["group"]["open_n"] == 0 and g["group"]["from_price_vnd"] is None and g["status"] == "rented"


# ---------------------------------------------------------------- S4
def test_s4_status_filter_keeps_only_matching_members(env):
    ids, singles = three_plus_two()
    body, _ = listing(group=True, status="active")
    g = next(i for i in body["items"] if i.get("group"))
    assert g["group"]["n"] == 2 and g["group"]["open_n"] == 2 and g["group"]["ids"] == [str(ids[0]), str(ids[2])]
    assert body["listing_total"] == 4
    body, _ = listing(group=True, status="rented")
    assert len(body["items"]) == 1 and not body["items"][0].get("group") and body["items"][0]["id"] == ids[1]
    assert body["total"] == 1 and body["listing_total"] == 1


# ---------------------------------------------------------------- S5
def test_s5_deleted_or_foreign_sibling_is_ignored(env):
    ids = bundle(B, [(0, 5_000_000, "submitted"), (1, 7_000_000, "submitted"), (2, 9_000_000, "submitted")])
    db.update_listing(ids[2], status="deleted")
    body, _ = listing(group=True)
    g = body["items"][0]
    assert len(body["items"]) == 1 and g["group"]["n"] == 2 and g["group"]["ids"] == [str(ids[0]), str(ids[1])]
    db.update_listing(ids[1], status="deleted")
    body, _ = listing(group=True)
    assert len(body["items"]) == 1 and not body["items"][0].get("group")
    # tin của môi giới khác nằm trong danh sách anh em: không là thành viên
    foreign = _mk(OTHER, 1, 6_000_000)
    mine = _mk(B, 1, 6_500_000)
    row = db.get_listing(mine)
    parsed = dict(row["parsed"]); parsed["bundle70"] = {"answer": "all", "sibling": foreign, "siblings": [foreign]}
    db.update_listing(mine, parsed=parsed)
    body, _ = listing(group=True)
    assert all(not i.get("group") for i in body["items"])


# ---------------------------------------------------------------- S6
def test_s6_pagination_never_splits_a_group(env):
    ids, singles = three_plus_two()
    seen, offset = [], 0
    while True:
        body, _ = listing(group=True, limit=2, offset=offset)
        seen += body["items"]
        offset += len(body["items"])
        if not body["items"] or offset >= body["total"]:
            break
    assert body["total"] == 3 and len(seen) == 3
    covered = [str(i["id"]) if not i.get("group") else None for i in seen]
    grp = [i for i in seen if i.get("group")]
    assert len(grp) == 1 and len({i["id"] for i in seen}) == 3 and covered.count(None) == 1


# ---------------------------------------------------------------- S7
def test_s7_chip_counts_and_other_modes_unchanged(env):
    ids, singles = three_plus_two()
    flat, _ = listing()
    grouped, _ = listing(group=True)
    assert flat["status_counts"] == grouped["status_counts"]
    assert flat["status_group_counts"] == grouped["status_group_counts"]
    assert sum(flat["status_counts"].values()) == grouped["listing_total"] == 5
    by_ids, _ = listing(ids=[str(x) for x in ids], group=True)
    assert len(by_ids["items"]) == 3 and not any(i.get("group") for i in by_ids["items"])


def test_s7_route_reads_group_flag(env):
    from webapp import server
    ids, singles = three_plus_two()
    body, _ = server._get_listings(SimpleNamespace(q={"group": "1"}, broker=B))
    assert any(i.get("group") for i in body["items"])
    body, _ = server._get_listings(SimpleNamespace(q={}, broker=B))
    assert not any(i.get("group") for i in body["items"])


# ---------------------------------------------------------------- S8 mutation
def test_s8_mutation_without_collapse_turns_s1_red(env, monkeypatch):
    ids, singles = three_plus_two()
    monkeypatch.setattr(bundle_groups, "collapse", lambda rows: [[r] for r in rows])
    body, _ = listing(group=True)
    assert len(body["items"]) == 5, "bỏ gộp thì phải ra 5 dòng, tức là test S1 (3 dòng) sẽ đỏ"
    assert not any(i.get("group") for i in body["items"])


def test_collapse_unit_pure():
    rows = [{"id": 3, "parsed": {"bundle70": {"siblings": [1, 2]}}}, {"id": 9, "parsed": {}},
            {"id": 1, "parsed": {"bundle70": {"siblings": [2, 3]}}}, {"id": 2, "parsed": {"bundle70": {"siblings": [1, 3]}}}]
    out = bundle_groups.collapse(rows)
    assert [[r["id"] for r in e] for e in out] == [[1, 2, 3], [9]]
