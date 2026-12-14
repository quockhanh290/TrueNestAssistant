"""SPLIT70 trên v3 (14/12/2026): nhóm `bundle` («Bài nhiều loại căn») ở màn Cần xem.

Lỗi gốc: v3/pages-canxem.js chỉ vẽ nhóm có trong GROUP_ORDER, mà `bundle` không có, nên tin nhiều loại căn bị ẩn
trong khi dòng «{n} mục bot đang giữ» vẫn đếm chúng. Ở đây ghim:
  B1 danh sách: nhóm bundle hiện, đứng sau cap trước hold, số đếm = số dòng.
  B2 lưới an toàn: nhóm lạ máy chủ trả về vẫn hiện ở cuối, không bị bỏ.
  B3 chi tiết 2 loại: câu hỏi lấy từ máy chủ, 3 dòng, mỗi dòng gọi đúng action.
  B4 chi tiết 3+ loại (multi): tick, «Chọn tất cả», nút đáy «Đăng N căn» gọi bundlepick.
  B5 sau khi trả lời: toast = text_vi của máy chủ.
  B6 bốn trạng thái của màn chi tiết.
Dùng bộ chạy node của test_v3_n2 (không sửa).
"""
import _layout  # noqa: F401
import json
import re

import pytest

import test_v3_n2 as n2

needs_node = n2.needs_node
NOW = n2.NOW

ASK2 = ("Bài này có 2 loại căn: 1PN giá 7tr, 2PN giá 9tr. Anh muốn đăng căn nào?")
OPTS2 = [{"key": "0", "label": "1PN · 7tr"}, {"key": "1", "label": "2PN · 9tr"},
         {"key": "both", "label": "Cả hai, tách 2 tin"}]
ASK3 = "Bài này có 3 loại căn. Anh muốn đăng căn nào?"
OPTS3 = [{"key": "0", "label": "Studio · 5tr"}, {"key": "1", "label": "1PN · 7tr"},
         {"key": "2", "label": "2PN · 9tr"}, {"key": "all", "label": "Tất cả, tách 3 tin"}]


def bundle_item(i, title, options, multi, n=3):
    return {"kind": "draft", "group": "bundle", "id": i, "received_at": NOW - 600, "expires_at": None,
            "expiring_soon": False, "photo_count": n, "title": title, "sub": "%d loại căn" % (len(options) - 1),
            "thumb": None, "multi": multi, "options": options, "thumbs": [], "missing_count": 0, "old_id": None, "ok": True}


B2 = bundle_item("b2", ASK2, OPTS2, False)
B3 = bundle_item("b3", ASK3, OPTS3, True)
CAP = {"kind": "cap", "group": "cap", "id": "c1", "received_at": NOW - 60, "expires_at": NOW + 500,
       "expiring_soon": False, "photo_count": 0, "title": "Câu hỏi", "sub": "", "thumb": None}
HOLD = {"kind": "hold", "group": "hold", "id": "h1", "received_at": NOW - 60, "expires_at": NOW + 7200,
        "expiring_soon": False, "photo_count": 1, "title": "Bài chờ ảnh", "sub": "", "thumb": None}


def list_html(items, tmp_path):
    return n2.v3(tmp_path, "/canxem", replies={"/api/canxem": {"items": items, "count": len(items)}})["html"]


def posts(r, step=0):
    return [(u[1].split("?")[0], u[2]) for u in r["afters"][step]["urls"] if u[0] == "POST"]


# ---------------------------------------------------------------- B1
@needs_node
def test_list_shows_bundle_group_between_cap_and_hold(tmp_path):
    html = list_html([HOLD, B2, CAP], tmp_path)
    assert n2.go_nodes(html, "/canxem/draft/b2"), "dòng nhóm bundle không hiện"
    order = [m.group(1) for m in re.finditer(r'data-cx-group="(\w+)"', html)]
    assert order == ["cap", "bundle", "hold"], order
    assert "Bài nhiều loại căn" in n2.text_of(html)


@needs_node
def test_list_count_line_equals_rows_drawn(tmp_path):
    items = [CAP, B2, B3, HOLD]
    html = list_html(items, tmp_path)
    shown = len(re.findall(r"data-cx-row\b", html))
    m = re.search(r"(\d+) (?:mục|items?)", n2.text_of(html))
    assert shown == len(items) and m and int(m.group(1)) == shown, (shown, n2.text_of(html)[:200])


# ---------------------------------------------------------------- B2
@needs_node
def test_unknown_group_is_not_hidden(tmp_path):
    odd = dict(HOLD, id="x1", group="brand_new_group", kind="hold")
    html = list_html([CAP, odd], tmp_path)
    assert n2.go_nodes(html, "/canxem/hold/x1"), "nhóm lạ bị ẩn"
    order = [m.group(1) for m in re.finditer(r'data-cx-group="(\w+)"', html)]
    assert order == ["cap", "brand_new_group"], order


# ---------------------------------------------------------------- B3
def detail(item):
    return {"/api/canxem/draft/%s" % item["id"]: item}


@needs_node
def test_detail_two_types_question_from_server_and_three_rows(tmp_path):
    r = n2.v3(tmp_path, "/canxem/draft/b2", replies=detail(B2))
    t = n2.text_of(r["html"])
    assert ASK2 in t and "1PN · 7tr" in t and "2PN · 9tr" in t and "Cả hai, tách 2 tin" in t, t[:400]
    assert len(re.findall(r"data-cx-bundle=", r["html"])) == 3
    assert "data-cx-tick" not in r["html"] and r["buttons0"] == {}, "2 loại: không tick, không nút đáy"


@needs_node
@pytest.mark.parametrize("key,action", [("0", "bundle0"), ("1", "bundle1"), ("both", "bundleboth")])
def test_detail_two_types_each_row_calls_its_action(tmp_path, key, action):
    reply = dict(detail(B2), **{"/api/canxem/draft/b2/" + action: {"ok": True, "text_vi": "Đã ghi 1PN ạ."}})
    r = n2.v3(tmp_path, "/canxem/draft/b2", replies=reply, steps=[{"click": '@[data-cx-bundle="%s"]' % key}])
    assert [p for p, _ in posts(r)] == ["/api/canxem/draft/b2/" + action], posts(r)


# ---------------------------------------------------------------- B4
@needs_node
def test_detail_many_types_tick_and_post_bundlepick(tmp_path):
    reply = dict(detail(B3), **{"/api/canxem/draft/b3/bundlepick": {"ok": True, "text_vi": "Đã tách 2 tin."}})
    steps = [{"click": '@[data-cx-tick="0"]'}, {"click": '@[data-cx-tick="2"]'}, {"press": "main"}]
    r = n2.v3(tmp_path, "/canxem/draft/b3", replies=reply, steps=steps)
    assert r["buttons0"] == {}, "chưa tick thì không có nút đáy"
    assert len(re.findall(r"data-cx-tick=", r["html"])) == 3 and "data-cx-bundle=" not in r["html"], "multi: chỉ dòng tick, không dòng «Tất cả»"
    assert r["afters"][1]["buttons"]["main"]["text"] == "Đăng 2 căn"
    p = posts(r, 2)
    assert [x for x, _ in p] == ["/api/canxem/draft/b3/bundlepick"] and json.loads(p[0][1]) == {"keys": ["0", "2"]}, p


@needs_node
def test_detail_many_types_select_all_toggle(tmp_path):
    r = n2.v3(tmp_path, "/canxem/draft/b3", replies=detail(B3), steps=[{"click": "@[data-cx-tickall]"}, {"click": "@[data-cx-tickall]"}])
    assert r["afters"][0]["buttons"]["main"]["text"] == "Đăng 3 căn"
    assert r["afters"][1]["buttons"] == {}, "bỏ chọn hết thì nút đáy biến mất"


# ---------------------------------------------------------------- B5
@needs_node
def test_after_answer_toast_is_server_text_vi(tmp_path):
    reply = dict(detail(B2), **{"/api/canxem/draft/b2/bundleboth": {"ok": True, "text_vi": "Em đã tách thành 2 nháp, Anh xem ở Cần xem nhé."}})
    r = n2.v3(tmp_path, "/canxem/draft/b2", replies=reply, steps=[{"click": '@[data-cx-bundle="both"]'}])
    assert any("tách thành 2 nháp" in t for t in r["afters"][0]["toasts"]), r["afters"][0]["toasts"]


# ---------------------------------------------------------------- B6
@needs_node
def test_detail_loading_network_401(tmp_path):
    r = n2.v3(tmp_path, "/canxem/draft/b2", mode="delay")
    assert n2.is_loading(r["html"])
    r = n2.v3(tmp_path, "/canxem/draft/b2", mode="network")
    assert "Thử lại" in r["html"] and r["buttons"] == {}
    r = n2.v3(tmp_path, "/canxem/draft/b2", mode="401")
    assert re.search(r"mở lại", r["html"], re.I) and not n2.has_retry(r["html"]) and r["buttons"] == {}


@needs_node
def test_list_empty_state(tmp_path):
    r = n2.v3(tmp_path, "/canxem", replies={"/api/canxem": {"items": [], "count": 0}})
    assert "Không có gì cần xem" in n2.text_of(r["html"])
