"""V3FIX 27/11 (lượt form khó): sửa căn, hồ sơ, mẫu tin của mini app môi giới v3.

1. Sửa căn /v3/listings/<id>/edit: bấm "Lưu thay đổi" không báo gì. Đo trên máy chủ THẬT (webapp/server.py qua
   dl_harness) rồi đưa đúng JSON máy chủ trả vào form v3 (bộ chạy node của test_v3_n4b).
2. Ô "View" trong form căn -> chữ Việt.
3. Sửa hồ sơ: ô Zalo để trống = bỏ số (giao diện gửi "xoa"); câu gợi ý giữ nguyên vì test_v3_n4a f8 khoá
4. Sửa mẫu tin: mã biến {client_name} có chip chèn + dòng giải thích.
Chạy: python -m pytest tests/test_v3fix_hard_forms.py -q
"""
import _layout  # noqa: F401
import sys
from pathlib import Path

import pytest

import test_v3_n4b as b

sys.path.insert(0, str(Path(__file__).resolve().parent / "acceptance" / "dataloss"))
from dl_harness import Harness  # noqa: E402

PHOTO_URLS = ["/static/test-photo-a.jpg", "/static/test-photo-b.jpg"]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _missing4(h):
    """Căn thiếu 4 mục bắt buộc (như căn Khanh mở): cọc, thuê tối thiểu, thú cưng, vào ở từ."""
    lid = h.listing(deposit_months=None, min_lease_months=None, pet_policy=None, available_from=None, pet_friendly=None)
    status, d = h.web("GET", f"/api/listing/{lid}")
    assert status == 200, d
    return lid, d


def _as_l1(d):
    """JSON máy chủ thật, đổi id thành L1 để dùng bộ chạy node của test_v3_n4b (fetch giả theo đường dẫn)."""
    return dict(d, id="L1")


def _node_edit(tmp_path, detail, steps, put_reply=None):
    replies = b.merged(b.CODES, b.n4a.AREA, b.PROFILE, b.PHOTO_OK, {"/api/listing/L1": _as_l1(detail)},
                       {"PUT /api/listing/L1": put_reply if put_reply is not None else {"updated": []}})
    return b.run(tmp_path, "v3", b.F3, replies=replies, steps=steps)


FILL_DEPOSIT = [{"type": ["deposit_months", "2"]}, b.PRESS]


def test_edit_save_reaches_db_and_shows_saved_with_new_missing_count(h, tmp_path):
    """Đo: thân PUT do form v3 dựng, gửi máy chủ thật, đọc lại qua API; rồi phản hồi thật đưa lại vào form."""
    lid, d = _missing4(h)
    assert len(d["missing_required"]) == 4
    r1 = _node_edit(tmp_path, d, FILL_DEPOSIT)
    puts = b.writes_to(r1, "PUT", "/api/listing/L1")
    assert len(puts) == 1, "form v3 không gửi PUT khi bấm Lưu thay đổi"
    status, res = h.web("PUT", f"/api/listing/{lid}", puts[0][2])
    assert status == 200, res
    status, back = h.web("GET", f"/api/listing/{lid}")
    assert back["deposit_months"] == 2, "lưu không vào DB"
    assert len(back["missing_required"]) == 3
    r2 = _node_edit(tmp_path, d, FILL_DEPOSIT, put_reply=res)
    after = b.text_of(b.last(r2))
    assert "Đã lưu thay đổi" in after
    assert "success" in r2["afters"][-1]["haptics"]
    assert "Thiếu 4 mục" not in after, "màn sau khi lưu vẫn ghi số mục thiếu cũ"
    assert "Còn thiếu 3 mục" in after and "Ngày trống" in after and "Tiền cọc" not in after


def test_edit_missing_line_names_the_missing_fields(h, tmp_path):
    _lid, d = _missing4(h)
    html = b.text_of(_node_edit(tmp_path, d, [])["html"])
    assert "Thiếu 4 mục" in html
    for label in ("Ngày trống", "Thời hạn thuê tối thiểu", "Tiền cọc", "Chính sách thú cưng"):
        assert label in html, "dòng Thiếu N mục phải nêu tên mục: " + label


def test_edit_open_main_off_until_change(h, tmp_path):
    """Mở form bằng JSON thật, chưa đổi gì: nút Lưu thay đổi tắt (không có nút bật mà bấm không làm gì)."""
    _lid, d = _missing4(h)
    r = _node_edit(tmp_path, d, [])
    assert r["buttons0"]["main"] == {"text": "Lưu thay đổi", "disabled": True}


def test_edit_photo_only_change_saves_with_feedback(h, tmp_path):
    """Chỉ thêm ảnh: nút bật (extraChanged) nên bấm phải gửi và báo, không được im lặng."""
    _lid, d = _missing4(h)
    r = _node_edit(tmp_path, d, [b.PHOTO, b.PRESS], put_reply={"updated": [], "listing": d})
    puts = b.writes_to(r, "PUT", "/api/listing/L1")
    assert len(puts) == 1, "chỉ thêm ảnh rồi bấm Lưu thay đổi: không gửi gì (im lặng)"
    assert puts[0][2]["fields"].get("photo_add_urls"), puts
    assert "Đã lưu thay đổi" in b.text_of(b.last(r))


def test_edit_photo_delete_says_saved(h, tmp_path):
    """Xoá ảnh đã lưu ghi ngay ở máy chủ (DELETE), nên phải báo ngay là đã xoá; nút Lưu không bật vô ích."""
    _lid, d = _missing4(h)
    d = dict(d, photos=[{"id": "ph1", "web_url": "https://cdn.test/a.jpg"}, {"id": "ph2", "web_url": "https://cdn.test/b.jpg"}])
    r = b.run(tmp_path, "v3", b.F3, replies=b.merged(b.CODES, b.n4a.AREA, b.PROFILE, {"/api/listing/L1": _as_l1(d)},
                                                    {"DELETE /api/listing/L1/photo/ph2": {"ok": True}}),
              steps=[{"click": '@[data-photo-remove="1"]'}])
    assert b.writes_to(r, "DELETE", "/api/listing/L1/photo/ph2")
    assert any("Đã xóa ảnh" in t for t in r["afters"][-1]["toasts"]), r["afters"][-1]["toasts"]
    assert "success" in r["afters"][-1]["haptics"]
    assert r["afters"][-1]["buttons"]["main"]["disabled"] is True


# ---------------------------------------------------------------- 2. ô "View" -> chữ Việt
def test_listing_form_view_label_is_vietnamese(tmp_path):
    src = (b.V3 / b.MINE).read_text(encoding="utf-8")
    assert "label: 'View'" not in src
    html = b.text_of(b.sc(tmp_path, "v3", "f3_open")["html"])
    assert "Tầm nhìn" in html


# ---------------------------------------------------------------- 3. hồ sơ: bỏ số Zalo không cần gõ mã
import test_v3_n4a as a  # noqa: E402


def test_profile_empty_zalo_clears_via_server_word(tmp_path):
    rep = b.merged(a.R8, {"/api/profile": dict(a.R8["/api/profile"], zalo="0905111222")})
    r = a.v3(tmp_path, "/profile/edit", replies=rep, steps=[{"type": ["zalo", ""]}, b.PRESS])
    assert a.bodies(r, "F8") == [{"fields": {"zalo": "xoa"}}], "ô Zalo trống phải gửi lệnh xoá máy chủ hiểu"


def test_profile_empty_zalo_really_clears_on_server(h):
    """Máy chủ thật: chuỗi rỗng bị từ chối, chữ "xoa" bỏ được số (lý do lớp giao diện đổi ô trống thành "xoa")."""
    import db
    db.update_broker(7601, zalo="0905111222")
    st, _ = h.web("PUT", "/api/profile", {"fields": {"zalo": ""}})
    assert st == 400
    st, _ = h.web("PUT", "/api/profile", {"fields": {"zalo": "xoa"}})
    assert st == 200
    st, p = h.web("GET", "/api/profile")
    assert not p.get("zalo")


# ---------------------------------------------------------------- 4. mẫu tin: giải nghĩa mã biến
def test_template_edit_explains_codes_in_content(tmp_path):
    r = a.v3(tmp_path, "/tools/templates/t5/edit", replies=a.R9, steps=[{"type": ["content", "Chào {client_name}, giá {price}"]}])
    after = b.text_of(b.last(r))
    assert "{client_name} = tên khách" in after and "{price} = giá" in after
    assert "bot tự điền thông tin khi gửi" in after
    assert a.bodies(r, "F9e") == [], "chưa bấm lưu"


def test_template_edit_open_explains_and_keeps_chips(tmp_path):
    html = b.text_of(a.v3(tmp_path, "/tools/templates/t5/edit", replies=a.R9)["html"])
    assert "{client_name} = tên khách" in html and "Tên khách" in html
