"""BUNDLEGROUP 14/12/2026 (phương án C) trên v3: bài nhiều loại căn là MỘT dòng ở Quản lý căn.

Máy chủ gộp (tests/test_bundle_group_server_14_12.py); ở đây ghim phía màn hình, bằng khung node của test_v3_n2:
  G1 danh sách: nhóm 3 loại = một dòng «từ {giá}», «{n} loại · {m} còn trống», chạm mở chi tiết nhóm; tin lẻ không đổi.
  G2 số đếm: «{n} căn» và «Hiển thị a / b căn» đếm CĂN thật (listing_total), không đếm dòng.
  G3 mọi loại đã thuê: dòng mờ «đã thuê», không còn «từ xx».
  G4 hàng thông số «tối thiểu+». Khanh chốt 14/12: Studio = 0, hiện «Studio+».
  G5 chọn để gửi: chạm dòng nhóm = chọn cả nhóm (loại gửi được), bỏ bớt từng loại, giới hạn sendMax, loại đã thuê không vào.
  G6 trang nhóm = trang chi tiết căn + thanh chọn loại (đổi loại đổi cả nút đáy); bốn trạng thái.
  G7 tiếng Anh. G8 đột biến: gỡ «+» / gỡ giá «từ» -> kiểm tra tương ứng đỏ.
"""
import _layout  # noqa: F401
import re
from pathlib import Path

import pytest

import test_v3_n1 as n1
import test_v3_n2 as n2

needs_node = n2.needs_node
V3 = n1.V3

_OLD_Q = "query: () => ({}), path: () => a.path || '/'"
_NEW_Q = ("query: () => Object.fromEntries(new URLSearchParams(String(a.path || '').split('?')[1] || '')), "
          "path: () => String(a.path || '/').split('?')[0]")


@pytest.fixture(autouse=True)
def _driver_reads_query(monkeypatch):
    assert n2.DRIVER.count(_OLD_Q) == 1
    monkeypatch.setattr(n2, "DRIVER", n2.DRIVER.replace(_OLD_Q, _NEW_Q))


def mem(i, bed, price, status="submitted", area=40, bath=1, label=None):
    return {"id": i, "title": "", "price_vnd": price, "bedrooms": bed, "bedroom_label": label or ("%dPN" % bed), "bathrooms": bath,
            "area_m2": area, "district": "Hải Châu", "ward": "", "street": "Nguyễn Văn Linh", "building_name": "Toà Sunrise A",
            "status": status, "photo_count": 1, "photos": [{"thumbnail": "https://img.test/%s-t.jpg" % i, "web_url": "https://img.test/%s.jpg" % i}],
            "has_post": True, "created_at": 1763800000, "updated_at": 1763800000, "quality_score": 80, "amenities": [], "highlights": [],
            "soon": False, "attn": False}


def group_item(members, rep, from_price, plus=None, **over):
    ms = [dict(m) for m in members]
    item = dict(next(m for m in ms if m["id"] == rep))
    item["group"] = {"key": ms[0]["id"], "ids": [m["id"] for m in ms], "n": len(ms),
                     "open_n": sum(1 for m in ms if m["status"] == "submitted"), "from_price_vnd": from_price,
                     "plus": plus or {"bed": False, "bath": False, "area": False}, "members": ms}
    item.update(over)
    return item


S, P1, P2 = mem("g1a", 0, 7_500_000, area=25, label="Studio"), mem("g1b", 1, 9_500_000, "rented", area=40), mem("g1c", 2, 14_000_000, area=55, bath=2)
G1 = group_item([S, P1, P2], "g1a", 7_500_000, plus={"bed": True, "bath": True, "area": True},
                bedrooms=0, bedroom_label="Studio", bathrooms=1, area_m2=25)
SINGLE = mem("s1", 2, 12_000_000, area=60)
R1, R2 = mem("r1", 1, 8_000_000, "rented"), mem("r2", 2, 10_000_000, "rented")
GRENTED = group_item([R1, R2], "r1", None)
GRENTED["group"]["open_n"] = 0

SEND = {"items": [{"id": "g1a"}, {"id": "g1c"}, {"id": "s1"}], "max_listings": 5}


def listing_reply(items, listing_total, send=SEND):
    return {"/api/listings": {"items": items, "total": len(items), "listing_total": listing_total,
                              "status_counts": {"submitted": listing_total}, "status_group_counts": {"active": listing_total}},
            "/api/send/listings": send}


LIST = listing_reply([G1, SINGLE], 4)


def rows(html):
    return [n for n in n2.tree(html).nodes if "v3-lr" in n.cls and n.attrs.get("data-id") and n.tag == "a"]


def row_of(html, rid):
    return next(n for n in rows(html) if n.attrs["data-id"] == rid)


def spec_text(node):
    return " ".join(x.text for x in node.walk() if "v3-lr__spec" in x.cls)


# ---------------------------------------------------------------- scripts mutated for G8
def mutated(tmp_path, old, new):
    src = (V3 / "pages-listings.js").read_text(encoding="utf-8")
    assert src.count(old) == 1, old
    out = Path(tmp_path) / "mut"
    out.mkdir(exist_ok=True)
    f = out / "pages-listings.js"
    f.write_text(src.replace(old, new), encoding="utf-8")
    return [str(f) if Path(x).name == "pages-listings.js" and "v3" in x else x for x in n2.v3_scripts()]


# ---------------------------------------------------------------- G1
def check_group_row(html):
    assert [n.attrs["data-id"] for n in rows(html)] == ["g1a", "s1"], "3 loại phải là MỘT dòng, tin lẻ một dòng"
    g = row_of(html, "g1a")
    assert g.attrs["data-go"].startswith("/listings/group/g1a?ids=") and set(g.attrs["data-go"].split("ids=")[1].split(",")) == {"g1a", "g1b", "g1c"}
    t = g.text
    assert "từ 7,5tr" in t and "3 loại · 2 còn trống" in t, t


@needs_node
def test_list_group_is_one_row_from_price_and_counts_text(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=LIST)
    check_group_row(r["html"])
    s = row_of(r["html"], "s1")
    assert "loại" not in s.text and s.attrs["data-go"] == "/listings/s1", "tin một loại không đổi"
    n2.assert_v3_links(r["html"], "danh sách nhóm")


@needs_node
def test_list_request_asks_server_for_group(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=LIST)
    first = [u[1] for u in r["urls"] if u[0] == "GET" and u[1].startswith("/api/listings")]
    assert first and "group=1" in first[0], first


# ---------------------------------------------------------------- G2
@needs_node
def test_list_counts_are_listings_not_rows(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=LIST)
    t = n2.text_of(r["html"])
    assert "4 căn" in t and "Hiển thị 4 / 4 căn" in t and "Hiển thị 2 / 2" not in t, t[-300:]
    assert "Xem thêm" not in t


@needs_node
def test_list_more_button_counts_remaining_listings(tmp_path):
    rep = listing_reply([G1, SINGLE], 9)
    rep["/api/listings"]["total"] = 5     # 5 dòng, 2 đã nạp; còn 9 - 4 = 5 căn
    r = n2.v3(tmp_path, "/listings", replies=rep)
    assert "Xem thêm (5 căn)" in n2.text_of(r["html"]) and "Hiển thị 4 / 9 căn" in n2.text_of(r["html"])


# ---------------------------------------------------------------- G3
def check_all_rented(html):
    g = row_of(html, "r1")
    pr = " ".join(x.text for x in g.walk() if "v3-lr__pr" in x.cls)
    assert "từ" not in pr and pr.strip() == "", pr
    assert "is-rented" in g.cls and "2 loại · 0 còn trống" in g.text


@needs_node
def test_list_all_rented_group_shows_rented_without_from_price(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=listing_reply([GRENTED], 2))
    check_all_rented(r["html"])
    assert "Đã thuê" in row_of(r["html"], "r1").text


# ---------------------------------------------------------------- G4
def check_specs_pending(html):
    sp = spec_text(row_of(html, "g1a"))
    assert sp.startswith("Studio+ · 25+ m²"), sp


@needs_node
def test_list_group_specs_min_plus_studio_is_zero(tmp_path):
    """Luật chính (Khanh chốt 14/12): nhóm Studio 25 m² + 1PN + 2PN hiện «Studio+», WC «1+ WC», «25+ m²»; mọi loại bằng nhau không «+»."""
    r = n2.v3(tmp_path, "/listings", replies=LIST)
    check_specs_pending(r["html"])
    g = row_of(r["html"], "g1a")
    assert "1+ WC" in g.text
    flat_g = group_item([mem("e1", 2, 9_000_000), mem("e2", 2, 10_000_000)], "e1", 9_000_000)
    r2 = n2.v3(tmp_path, "/listings", replies=listing_reply([flat_g], 2))
    assert "+" not in spec_text(row_of(r2["html"], "e1")), "mọi loại bằng nhau thì không có «+»"


# ---------------------------------------------------------------- G5
GRP = '@[data-pick-group="g1a"]'


def pick(i):
    return {"click": '@[data-pick="%s"]' % i}


@needs_node
def test_select_group_row_picks_every_sendable_type(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=LIST, steps=[n2.SELECT, {"click": GRP}])
    start, a = r["afters"]
    assert any(n.attrs.get("data-pick-group") == "g1a" for n in n2.tree(start["html"]).nodes)
    assert a["buttons"]["main"]["text"] == "Tiếp (2)", "Studio + 2PN gửi được, 1PN đã thuê không vào: %s" % a["buttons"]
    picked = {n.attrs["data-pick"] for n in n2.tree(a["html"]).nodes if n.attrs.get("aria-checked") == "true" and n.attrs.get("data-pick")}
    assert picked == {"g1a", "g1c"}, picked


@needs_node
def test_select_group_drop_one_type_and_send_goes_with_the_rest(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=LIST, steps=[n2.SELECT, {"click": GRP}, pick("g1c"), {"press": "main"}])
    drop = r["afters"][2]
    assert drop["buttons"]["main"]["text"] == "Tiếp (1)"
    last = r["afters"][-1]
    assert any(p == "/send/clients" and q.get("ids") == "g1a" for p, q in last["queries"]), last["queries"]


@needs_node
def test_select_group_tap_again_clears_whole_group(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=LIST, steps=[n2.SELECT, {"click": GRP}, {"click": GRP}])
    assert r["afters"][2]["buttons"] == {}


@needs_node
def test_select_group_respects_send_max(tmp_path):
    send = dict(SEND, max_listings=1)
    r = n2.v3(tmp_path, "/listings", replies=listing_reply([G1, SINGLE], 4, send), steps=[n2.SELECT, {"click": GRP}])
    a = r["afters"][1]
    assert a["buttons"]["main"]["text"] == "Tiếp (1)" and any("Tối đa 1 căn" in t for t in a["toasts"]), (a["buttons"], a["toasts"])


@needs_node
def test_select_group_with_no_sendable_type_is_refused(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=listing_reply([GRENTED, SINGLE], 3), steps=[n2.SELECT, {"click": '@[data-pick-group="r1"]'}])
    assert r["afters"][1]["buttons"] == {} and r["afters"][1]["haptics"][-1] == "error"


# ---------------------------------------------------------------- G6 trang nhóm = trang chi tiết căn + thanh chọn loại
DPATH = "/listings/group/g1a?ids=g1a,g1b,g1c"


def det(i, bed, price, status, desc, label=None):
    return dict(n2.DETAIL, id=i, status=status, price_vnd=price, bedrooms=bed, bedroom_label=label or "%dPN" % bed,
                description=desc, area_m2=25 + bed * 15, bathrooms=1 if bed < 2 else 2, street="Nguyễn Văn Linh",
                address="12 Nguyễn Văn Linh", building_name="Toà Sunrise A")


def group_replies(members=None, details=None):
    members = [S, P1, P2] if members is None else members
    details = details if details is not None else [det("g1a", 0, 7_500_000, "submitted", "Mô tả Studio", "Studio"), det("g1b", 1, 9_500_000, "rented", "Mô tả 1PN"),
                          det("g1c", 2, 14_000_000, "submitted", "Mô tả 2PN")]
    rep = {"/api/listings": {"items": members, "total": len(members)}, "/api/profile": {"tier": "pro", "name": "K", "stats": {}}}
    for d in details:
        rep["/api/listing/%s" % d["id"]] = d
        rep["/api/listing/%s/clients" % d["id"]] = {"items": [], "count": 0}
    return rep


def chips(html):
    return [n for n in n2.tree(html).nodes if n.attrs.get("data-lg-type")]


def check_bar(html):
    cs = chips(html)
    assert [c.attrs["data-lg-type"] for c in cs] == ["g1a", "g1b", "g1c"], "thanh chọn loại thiếu hoặc sai thứ tự"
    assert [c.attrs.get("aria-pressed") for c in cs] == ["true", None, None] or [c.attrs.get("aria-pressed") for c in cs][0] == "true"
    assert cs[0].text.startswith("Studio") and cs[1].text.startswith("1PN") and "Đã thuê" in cs[1].text and cs[2].text.startswith("2PN")


def selected_id(html):
    m = re.search(r'data-detail-id="([^"]+)"', html)
    return m.group(1) if m else None


@needs_node
def test_group_page_is_the_detail_page_with_type_bar_default_cheapest_open(tmp_path):
    r = n2.v3(tmp_path, DPATH, replies=group_replies())
    check_bar(r["html"])
    assert selected_id(r["html"]) == "g1a", "mặc định = loại còn trống rẻ nhất (Studio 7,5tr)"
    t = n2.text_of(r["html"])
    assert "Mô tả Studio" in t and "Khách phù hợp với căn này" in t, t[:300]
    assert r["buttons0"]["main"]["text"] == "Gửi khách" and r["buttons0"]["secondary"]["text"] == "Hẹn xem"
    n2.assert_v3_links(r["html"], "trang nhóm")


@needs_node
def test_group_page_default_skips_rented_cheapest(tmp_path):
    ms = [mem("g1a", 0, 5_000_000, "rented", label="Studio"), mem("g1b", 1, 9_500_000, "submitted"), P2]
    ds = [det("g1a", 0, 5_000_000, "rented", "D0", "Studio"), det("g1b", 1, 9_500_000, "submitted", "D1"), det("g1c", 2, 14_000_000, "submitted", "D2")]
    r = n2.v3(tmp_path, DPATH, replies=group_replies(ms, ds))
    assert selected_id(r["html"]) == "g1b"


def check_switch(r):
    a = r["afters"][0]
    assert selected_id(a["html"]) == "g1c" and "Mô tả 2PN" in n2.text_of(a["html"]) and "Mô tả Studio" not in n2.text_of(a["html"]), "đổi loại phải đổi cả phần chung"
    assert n2.go_nodes(a["html"], r"/listings/g1c/edit") and not n2.go_nodes(a["html"], r"/listings/g1a/edit"), "Sửa phải đi tới căn của loại đang chọn"
    gets = [u[1].split("?")[0] for u in r["urls"] if u[0] == "GET"]
    assert "/api/listing/g1c" in gets
    assert a["buttons"]["main"]["text"] == "Gửi khách"
    last = r["afters"][-1]
    assert any(p == "/send/clients" and q.get("ids") == "g1c" for p, q in last["queries"]), "nút Gửi khách phải dùng id của loại đang chọn: %s" % last["queries"]


@needs_node
def test_group_page_switching_type_swaps_data_and_bottom_button_id(tmp_path):
    r = n2.v3(tmp_path, DPATH, replies=group_replies(), steps=[{"click": '@[data-lg-type="g1c"]'}, {"press": "main"}])
    check_switch(r)


@needs_node
def test_group_page_rented_type_selected(tmp_path):
    r = n2.v3(tmp_path, DPATH, replies=group_replies(), steps=[{"click": '@[data-lg-type="g1b"]'}])
    a = r["afters"][0]
    assert selected_id(a["html"]) == "g1b" and "Đã thuê" in n2.text_of(a["html"]) and "Mô tả 1PN" in n2.text_of(a["html"])


@needs_node
def test_group_page_four_states(tmp_path):
    r = n2.v3(tmp_path, DPATH, mode="delay")
    assert n2.is_loading(r["html"]) and r["buttons"] == {}
    r = n2.v3(tmp_path, DPATH, mode="network")
    assert "Thử lại" in r["html"] and r["buttons"] == {}
    r = n2.v3(tmp_path, DPATH, mode="401")
    assert re.search(r"mở lại", r["html"], re.I) and not n2.has_retry(r["html"]) and r["buttons"] == {}
    r = n2.v3(tmp_path, DPATH, replies=group_replies([], []))
    assert "Chưa có căn nào" in n2.text_of(r["html"]) and not chips(r["html"]) and r["buttons"] == {}


@needs_node
def test_plain_detail_page_has_no_type_bar(tmp_path):
    r = n2.v3(tmp_path, "/listings/L1", replies=n2.detail_reply())
    assert not chips(r["html"]) and 'data-lg-types' not in r["html"]


@needs_node
def test_mutation_without_type_bar_turns_group_page_red(tmp_path):
    sc = mutated(tmp_path, "typeBar: cfg.group ? typeBar() : ''", "typeBar: ''")
    r = n2.run(tmp_path, sc, DPATH, replies=group_replies())
    with pytest.raises(AssertionError):
        check_bar(r["html"])


@needs_node
def test_mutation_switch_keeps_old_id_turns_switch_check_red(tmp_path):
    sc = mutated(tmp_path, "id = nid; listing = null;", "listing = null;")
    r = n2.run(tmp_path, sc, DPATH, replies=group_replies(), steps=[{"click": '@[data-lg-type="g1c"]'}, {"press": "main"}])
    with pytest.raises(AssertionError):
        check_switch(r)


# ---------------------------------------------------------------- G7 tiếng Anh
def en_scripts():
    base = n2.v3_scripts()
    i = [Path(x).name for x in base].index("ui2.js")
    return base[:i] + [str(V3 / "i18n-en.js")] + base[i:]


@needs_node
def test_english_texts_and_plus_placement(tmp_path):
    r = n2.run(tmp_path, en_scripts(), "/listings", replies=LIST, prefs={"tn3.lang": "en"})
    g = row_of(r["html"], "g1a")
    assert "from 7.5M" in g.text or "from 7,5" in g.text or "from " in g.text, g.text
    assert "3 types · 2 available" in g.text, g.text
    assert "Studio+" in spec_text(g) and "25+ m²" in spec_text(g), spec_text(g)


# ---------------------------------------------------------------- G8 đột biến
@needs_node
def test_mutation_without_plus_turns_specs_check_red(tmp_path):
    sc = mutated(tmp_path, "function groupSpecLabel(l, key, text) {", "function groupSpecLabel(l, key, text) { return text;")
    r = n2.run(tmp_path, sc, "/listings", replies=LIST)
    with pytest.raises(AssertionError):
        check_specs_pending(r["html"])


@needs_node
def test_mutation_without_from_price_turns_group_row_red(tmp_path):
    sc = mutated(tmp_path, "if (g) price = g.open_n > 0 && g.from_price_vnd ?", "if (false) price = g.open_n > 0 && g.from_price_vnd ?")
    r = n2.run(tmp_path, sc, "/listings", replies=LIST)
    with pytest.raises(AssertionError):
        check_group_row(r["html"])


@needs_node
def test_mutation_group_ignored_by_row_turns_group_row_red(tmp_path):
    sc = mutated(tmp_path, "l.group ? '/listings/group/'", "false ? '/listings/group/'")
    r = n2.run(tmp_path, sc, "/listings", replies=LIST)
    with pytest.raises(AssertionError):
        check_group_row(r["html"])
