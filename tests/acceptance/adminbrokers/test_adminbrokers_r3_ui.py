"""ADMINBROKERS lượt 3 (06/12/2026), phần giao diện v3 chạy JS thật trong node:
- câu ghi chú cuối màn Danh sách môi giới (Khanh duyệt nguyên văn);
- giá trị chữ dài (link mời nhóm thử nghiệm) xuống hàng phụ, nhãn một dòng;
- nút «Không có căn hợp» ở màn đề xuất /xbroker/:id (cùng hàm với nút trong bot).
"""
import adminbrokers_harness  # noqa: F401  (puts tests/ on sys.path)
import test_adminbrokers_ui as abui
import test_v3_admin as va
import test_v3_n5 as n5
from test_v3_n2 import text_of, tree

needs_node = abui.needs_node
NOTE = ("Cột phải: số căn đang đăng. Nhãn «Cần chú ý»: nợ phí quá hạn, không hoạt động quá số ngày đã đặt, có tin bị báo sai chưa "
        "xử lý, bỏ lỡ khách TrueNest, chưa ghi nhận giao dịch, lịch xem quá giờ chưa ghi kết quả, điểm đánh giá của khách thấp, hoặc Premium "
        "sắp hết hạn. Nhãn «Ngoài nhóm» cho biết môi giới đã rời nhóm thử nghiệm.")   # Khanh duyệt 06/12
DONE = "Đã ghi: bạn không có căn hợp khách này. Lần này không tính là bỏ lỡ khách."
LINK = "https://t.me/+AbCdEfGhIjKlMnOp"


@needs_node
def test_note_sentence_verbatim_when_group_sign_on(tmp_path):
    body = dict(abui.LIST_BODY, flags_ready=dict(abui.LIST_BODY["flags_ready"], outside_group=True))
    r = abui.v3(tmp_path, "/admin/brokers", replies=va.merged(abui.ALL, {"/api/admin/brokers": body}))
    assert NOTE in text_of(r["html"]), text_of(r["html"])[-700:]


def _settings_with_link(value):
    s = va.SETTINGS["/api/admin/settings"]
    groups = [dict(g, items=g["items"] + [va._item("GROUPGATE_INVITE_LINK", "Link mời nhóm thử nghiệm", "text",
                                                   value, "", "db")]) if g["id"] == "broker" else g
              for g in s["groups"]]
    return {"/api/admin/settings": dict(s, groups=groups)}


def _row(html, key):
    return [n for n in tree(html).nodes if n.attrs.get("data-akey") == key]


@needs_node
def test_long_link_goes_to_sub_line(tmp_path):
    r = abui.v3(tmp_path, "/admin/broker", replies=va.merged(abui.ALL, _settings_with_link(LINK)))
    html = r["html"]
    i = html.rindex("<button", 0, html.index('data-akey="GROUPGATE_INVITE_LINK"'))
    row = html[i:html.index("</button>", i)]
    assert "data-long-val" in row and "tn-row__sub" in row and LINK in row, row
    assert "tn-row__val" not in row, row


@needs_node
def test_short_text_value_stays_right(tmp_path):
    r = abui.v3(tmp_path, "/admin/broker", replies=va.merged(abui.ALL, _settings_with_link("")))
    html = r["html"]
    i = html.rindex("<button", 0, html.index('data-akey="GROUPGATE_INVITE_LINK"'))
    row = html[i:html.index("</button>", i)]
    assert "tn-row__val" in row and "Chưa đặt" in row and "data-long-val" not in row, row


def test_long_value_css_uses_tokens_only():
    css = (abui.V3 / "v3.css").read_text(encoding="utf-8")
    line = [x for x in css.splitlines() if x.startswith(".tn-row[data-long-val]")]
    assert line and "var(--" in line[0] and "#" not in line[0], line


LEAD = {"/api/propose/m1": {"x2": False, "request": {"open": True, "requirements": {"bedrooms": 2}},
                            "listings": [], "max_listings": 5, "already_submitted": [], "can_decline": True,
                            "declined": False},
        "POST /api/propose/m1/decline": {"ok": True, "already": False, "text_vi": DONE}}


@needs_node
def test_xbroker_decline_button_posts(tmp_path):
    r = n5.v3(tmp_path, "/xbroker/m1", replies=LEAD, steps=[{"click": "@[data-decline]"}])
    assert n5.writes_to(r, "POST", "/api/propose/m1/decline"), r.get("clickErrors")


@needs_node
def test_xbroker_declined_shows_sentence_and_no_button(tmp_path):
    rep = {"/api/propose/m1": dict(LEAD["/api/propose/m1"], declined=True)}
    r = n5.v3(tmp_path, "/xbroker/m1", replies=rep)
    assert DONE in text_of(r["html"]) and "data-decline>" not in r["html"]


@needs_node
def test_xbroker_no_button_when_server_says_no(tmp_path):
    rep = {"/api/propose/m1": dict(LEAD["/api/propose/m1"], can_decline=False)}
    r = n5.v3(tmp_path, "/xbroker/m1", replies=rep)
    assert "data-decline>" not in r["html"]
