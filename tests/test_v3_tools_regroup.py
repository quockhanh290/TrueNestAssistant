"""TOOLSREGROUP acceptance (spec docs/design/v3-tools-regroup-spec-2026-11-23.md, Khanh chose "Bỏ Công cụ, chia lại",
"Giữ hai dòng" and "Nút ở buổi xem xong" on 23/11).

Written BEFORE the code, on main 463565f0: red because /tools is still a v3 route, Hồ sơ and Cài đặt still carry the
old rows, /clients and /listings do not have the regrouped rows, and a finished viewing has no "Ghi deal" button.
The two GUARD tests are green on purpose: they stop an implementation from deleting the kept pages or from putting
"Ghi deal" on viewings that are not finished.

Same Node DOM driver as tests/test_v3_n1.py / n2 / n3 / n5 (one module per page, as those files do).
"""
import re
from pathlib import Path

import pytest

import test_v3_n1 as n1
import test_v3_n2 as n2
import test_v3_n3 as n3
import test_v3_n4a as n4a
import test_v3_n5 as n5

needs_node = n1.needs_node
XF = "chờ PENDVIEW + picker gộp (pages-viewings.js); bỏ dấu xfail khi làm nút Ghi deal"
V3 = n1.V3


def _goes(html):
    return n1.scan(html).goes


def _targets(html):
    return {g for g, _t in _goes(html)}


def _labels(html, target):
    return [t for g, t in _goes(html) if g == target]


# ----------------------------------------------------------------------------- 1. the /tools page is gone
def test_tools_route_is_not_registered_in_v3():
    hits = []
    for f in sorted(Path(V3).glob("*.js")):
        for m in re.finditer(r"""route\(\s*['"]/tools['"]""", f.read_text(encoding="utf-8")):
            hits.append(f.name)
    assert not hits, "trang Công cụ (/tools) phải bỏ khỏi v3, còn đăng ký ở: %s" % hits


def test_no_v3_row_points_to_tools_page():
    bad = []
    for f in sorted(Path(V3).glob("*.js")):
        txt = f.read_text(encoding="utf-8")
        if re.search(r"""(to|go|href)\s*:\s*['"]/tools['"]|data-go=\\?["']/tools\\?["']""", txt):
            bad.append(f.name)
    assert not bad, "còn dòng/nút trỏ về /tools trong: %s" % bad


# ----------------------------------------------------------------------------- 2. Quản lý khách = /clients
@needs_node
def test_clients_page_has_regrouped_rows(tmp_path):
    r = n3.v3(tmp_path, "/clients", replies=n3.CLIENTS_REPLY)
    got = _targets(r["html"])
    for must in ("/deals", "/tools/templates", "/xbroker"):
        assert must in got, "Quản lý khách phải có dòng → %s (đang có %s)" % (must, sorted(got))
    for gone in ("/viewings", "/shares", "/tools/marketing"):
        assert gone not in got, "Quản lý khách không còn dòng → %s (chuyển đi chỗ khác)" % gone
    assert any("Yêu cầu đang tìm" in t for t in _labels(r["html"], "/xbroker")), "dòng /xbroker tên 'Yêu cầu đang tìm'"


# ----------------------------------------------------------------------------- 3. Quản lý căn = /listings
@needs_node
def test_listings_page_has_shares_and_marketing_rows(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=n2.LIST_REPLY)
    got = _targets(r["html"])
    assert "/shares" in got and "/tools/marketing" in got, "Quản lý căn phải có dòng Căn đã gửi + Bài đăng sẵn: %s" % sorted(got)
    assert any("Căn đã gửi" in t for t in _labels(r["html"], "/shares"))
    assert any("Bài đăng sẵn" in t for t in _labels(r["html"], "/tools/marketing"))


# ----------------------------------------------------------------------------- 4. Hồ sơ giữ ít dòng
@needs_node
def test_profile_page_keeps_only_edit_and_upgrade_rows(tmp_path):
    r = n1.render(tmp_path, "/profile", mode="data")
    got = _targets(r["html"])
    for gone in ("/tools", "/xbroker", "/profile/notifications", "/help", "/deals"):
        assert gone not in got, "Hồ sơ không còn dòng → %s" % gone
    assert "/profile/edit" in got and "/profile/upgrade" in got, "Hồ sơ giữ Sửa hồ sơ + Nâng cấp gói: %s" % sorted(got)


# ----------------------------------------------------------------------------- 5. Cài đặt: thêm Trợ giúp, đổi tên thông báo
@needs_node
def test_settings_page_has_help_and_renamed_notifications(tmp_path):
    r = n1.render(tmp_path, "/settings", mode="data")
    got = _targets(r["html"])
    assert "/help" in got, "Cài đặt phải có dòng Trợ giúp"
    notif = _labels(r["html"], "/profile/notifications")
    assert notif and any("Cài đặt thông báo" in t for t in notif), "dòng thông báo trong Cài đặt tên 'Cài đặt thông báo': %s" % notif
    assert "/profile/upgrade" not in got, "Nâng cấp gói chỉ còn ở Hồ sơ, không lặp trong Cài đặt"
    assert "/settings/post" in got, "giữ dòng Bài đăng hiện gì"


# ----------------------------------------------------------------------------- 6. GUARD: trang giữ lại vẫn dựng được
@needs_node
def test_guard_kept_tool_pages_still_render_without_tools_row(tmp_path):
    """GUARD (xanh trên main): /tools/marketing và /tools/templates còn sống, và không có dòng nào về /tools."""
    for path, rep, need in (("/tools/marketing", n5.POSTS, "/listings/L1/post"), ("/tools/templates", n5.TEMPLATES, "/tools/templates/")):
        r = n5.v3(tmp_path, path, replies=rep)
        got = _targets(r["html"])
        assert "/tools" not in got, path + ": không dòng nào trỏ /tools"
        assert any(g.startswith(need.rstrip("/")) for g in got), path + ": mất nội dung chính"


# ----------------------------------------------------------------------------- 7. nút "Ghi deal" ở buổi xem xong
@needs_node
def test_done_viewing_detail_has_deal_button(tmp_path):
    r = n5.v3(tmp_path, "/viewings/v4", replies=n5.VIEWINGS)
    acts = n5.vw_actions(n5.all_html(r))
    assert "deal" in acts.get("v4", set()), "buổi xem đã xong (done) phải có nút data-vw=deal 'Ghi nhận giao dịch': %s" % acts
    labels = [n.text for n in n5.tree(n5.all_html(r)).nodes if n.attrs.get("data-vw") == "deal"]
    assert labels and all("Ghi nhận giao dịch" in t for t in labels), labels


@needs_node
def test_deal_button_click_opens_commission_form(tmp_path):
    rep = n4a.merged(n5.VIEWINGS, n4a.R7)
    r = n5.v3(tmp_path, "/viewings/v4", replies=rep, steps=[{"click": '@[data-vw="deal"][data-id="v4"]'}])
    assert r["afters"] and r["afters"][-1]["hit"], "không có nút Ghi nhận giao dịch để bấm"
    after = r["afters"][-1]
    assert after["buttons"]["main"]["text"] == "Lưu giao dịch", "bấm Ghi nhận giao dịch phải mở form F7 (nút đáy 'Lưu giao dịch')"
    # đi cùng khách của buổi xem (client_id c1 -> máy chủ nhận đúng khách khi lưu): form F7 tự chọn khách, không bắt chọn lại
    assert "Chọn khách…" not in n5.text_of(after["html"]) or "Chị Lan" in n5.text_of(after["html"]), "form phải điền sẵn khách c1"


# DEALPREFILL (Khanh 01/12): buổi xem đúng một căn -> Ghi deal mang sẵn căn đó sang form; nhiều căn -> để môi giới chọn
@needs_node
def test_deal_button_prefills_the_single_viewed_home(tmp_path):
    r = n5.v3(tmp_path, "/viewings/v4", replies=n4a.merged(n5.VIEWINGS, n4a.R7), steps=[{"click": '@[data-vw="deal"][data-id="v4"]'}])
    assert r["afters"][-1]["buttons"]["main"]["text"] == "Lưu giao dịch"
    # form F7 kiểm căn điền sẵn còn thuộc tài khoản (validateRoutePrefill -> GET /api/listing/<id>) chỉ khi có căn điền sẵn
    assert any(c.split("?")[0] == "GET /api/listing/L1" for c in r["calls"]), "form phải điền sẵn căn L1 của buổi xem: %s" % r["calls"]


@needs_node
def test_deal_button_leaves_home_empty_when_viewing_has_several(tmp_path):
    two = dict(n5.V_DONE, listing_ids=["L1", "L2"], listing_titles=["2PN Hoàng Sa", "1PN Mỹ Khê"])
    rep = n4a.merged({"/api/viewings": {"viewings": [two], "awaiting_feedback": []}}, n4a.R7)
    r = n5.v3(tmp_path, "/viewings/v4", replies=rep, steps=[{"click": '@[data-vw="deal"][data-id="v4"]'}])
    assert r["afters"][-1]["buttons"]["main"]["text"] == "Lưu giao dịch"
    assert not any(c.startswith("GET /api/listing/") for c in r["calls"]), "buổi xem nhiều căn: không tự chọn căn nào: %s" % r["calls"]


@needs_node
@pytest.mark.parametrize("vid", ["v1", "v2", "v3"])
def test_guard_deal_button_absent_when_not_finished(tmp_path, vid):
    """GUARD (xanh trên main): chờ chốt (v1), đã hẹn (v2), chờ phản hồi (v3) không có Ghi deal."""
    r = n5.v3(tmp_path, "/viewings/" + vid, replies=n5.VIEWINGS)
    assert "deal" not in n5.vw_actions(n5.all_html(r)).get(vid, set())


# ----------------------------------------------------------------------------- 8. link cũ /tools chuyển về trang chính v3
@needs_node
@pytest.mark.parametrize("path", ["/tools", "/tools?x=1"])
def test_legacy_tools_link_redirects_to_v3_home(tmp_path, path):
    """Link cũ /v3/tools không rơi về trang Công cụ của v2: chuyển về Quản lý căn '/listings'
    (V3CUT 27/11, kế hoạch v3-cutover-plan-2026-11-26 mục 3.2; trước đó về '/')."""
    r = n5.run(tmp_path, n5.v3_scripts(), path)
    assert r["pushes"][-1] == "/listings", "mở %s phải thay bằng '/listings', pushes=%s" % (path, r["pushes"])
