"""AREAFIX acceptance (17/11/2026): two owner decisions on the client area, bot = web.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail anything here; make it pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Quyết định Khanh 17/11 (popup), thay chỗ V6.1 8e5e6d7a / V6.5 981e8846 đọc sai:
1. "Phường, quận chứa nó" là PHÂN CẤP, không phải liệt kê: "Hòa Xuân, Cẩm Lệ" lưu một khu
   (district Cẩm Lệ, ward Hòa Xuân), accepted_areas trống. Chỉ áp khi phường thật sự thuộc
   quận đó; phường của quận khác ("Hòa Xuân, Sơn Trà") vẫn là liệt kê theo V6.1 (lưu cả hai).
2. "đường X", hoặc tên đường theo sau là quận, là ĐƯỜNG: không dùng luật 5 km của V6.5;
   khu = quận đi kèm (hoặc quận của đường theo HOIAN Q4: Bạch Đằng = Hải Châu).
   Không bao giờ trả "Thông tin này chưa đúng" rồi bỏ khách: khách phải được lưu.

Đo trên main 6355ff02 (17/11): "Hòa Xuân, Cẩm Lệ" lưu accepted_areas [Hòa Xuân, Cẩm Lệ],
không quận; "đường Núi Thành, Hải Châu" và "Hoàng Sa, Sơn Trà" bị từ chối (bot "Thông tin
này chưa đúng", web 400 accepted_areas not_in_catalog) vì read_area_choices
(broker_clients/client_request.py) coi dấu phẩy là từ nối và đưa xã trùng tên đường vào
danh sách; "gần đường Bạch Đằng" lưu 6 phường trong 5 km.

Mỗi ca chạy qua bot (dán khách, bấm xác nhận: hoian_harness.bot_paste) và web (ô dán của
mini app: parse rồi tạo, decided_harness.web_paste_decided), rồi so hàng đã lưu: bot = web.
Các ca gốc (hoian n7, n2_guard, n4_guard, hoang_sa_son_tra; wardform r1 "1PN An Hải, Sơn Trà")
giữ nguyên ở tệp của chúng; ở đây phủ lại trên cả hai đường.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hoian"))

import db  # noqa: E402
from decided_harness import LANDMARK_5KM, set_pronoun, web_paste_decided  # noqa: E402
from hoian_harness import PHONE, UID, bot_paste, fresh_db  # noqa: E402,F401

WEB = UID + 1700
ST, HC, NHS, CL = "Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Cẩm Lệ"
REFUSED = "chưa đúng"     # "Thông tin này chưa đúng, chị nhập lại giúp em nhé."


def _text(place):
    return f"Chị Lan {PHONE} cần thuê 2PN {place} dưới 10tr"


def _row(cid):
    c = db.get_client(cid)
    return c.get("district"), c.get("ward"), frozenset(c.get("accepted_areas") or [])


def _bot(place, monkeypatch):
    set_pronoun(UID)
    confirm, reply, errors, rows = bot_paste(UID, _text(place), monkeypatch)
    assert REFUSED not in (reply or ""), ("bot refused the client", place, reply)
    assert rows, ("bot saved no client", place, reply, errors)
    return _row(rows[0]["id"])


def _web(place):
    parsed, status, created = web_paste_decided(WEB, _text(place))
    assert status == 201, ("web did not save the client", place, status, created, parsed)
    return _row(created["id"])


def _both(place, monkeypatch):
    bot, web = _bot(place, monkeypatch), _web(place)
    assert bot == web, ("bot != web", place, bot, web)
    return bot


# ------------------------------------------------------------------ (1) phân cấp
HIERARCHY = [
    ("ở Hòa Xuân, Cẩm Lệ", (CL, "Hòa Xuân")),                              # hoian n7 ward_district
    ("ở đường Nguyễn Phước Lan, Hòa Xuân, Cẩm Lệ", (CL, "Hòa Xuân")),     # hoian n7 street_ward_district
    ("1PN An Hải, Sơn Trà", (ST, "An Hải")),                               # wardform r1
]


@pytest.mark.parametrize("place, want", HIERARCHY, ids=["ward_district", "street_ward_district", "an_hai_son_tra"])
def test_ward_then_its_own_district_is_one_area(place, want, fresh_db, monkeypatch):
    """(1) Phường + dấu phẩy + quận chứa nó -> một khu (quận, phường), không liệt kê."""
    district, ward, accepted = _both(place, monkeypatch)
    assert (district, ward) == want and accepted == frozenset(), (place, district, ward, sorted(accepted))


LISTING = [
    ("ở Hòa Xuân, Sơn Trà", frozenset({"Hòa Xuân", ST})),    # Hòa Xuân thuộc Cẩm Lệ, không thuộc Sơn Trà
    ("Sơn Trà, Khuê Mỹ", frozenset({ST, NHS})),              # Khuê Mỹ (cũ) thuộc Ngũ Hành Sơn
]


@pytest.mark.parametrize("place, want", LISTING, ids=["hoa_xuan_son_tra", "son_tra_khue_my"])
def test_guard_ward_of_another_district_stays_a_list(place, want, fresh_db, monkeypatch):
    """Guard (R17 cặp của test trên, xanh trên main 6355ff02): phường của quận KHÁC vẫn là
    liệt kê theo V6.1 8e5e6d7a -> lưu cả hai khu, không quận, không phường."""
    district, ward, accepted = _both(place, monkeypatch)
    assert (district, ward, accepted) == (None, None, want), (place, district, ward, sorted(accepted))


# ------------------------------------------------------------------ (2) đường
STREETS = [
    ("đường Núi Thành, Hải Châu", HC),     # hoian n2_guard
    ("ở Hoàng Sa, Sơn Trà", ST),           # hoian bot_paste hoang_sa_son_tra (tên đường theo sau là quận)
    ("Núi Thành, Hải Châu", HC),           # tên đường không có chữ "đường", theo sau là quận
    ("gần đường Bạch Đằng", HC),           # hoian n4_guard: HOIAN Q4 Bạch Đằng = Hải Châu
]


@pytest.mark.parametrize("place, district", STREETS,
                         ids=["duong_nui_thanh_hai_chau", "hoang_sa_son_tra", "nui_thanh_hai_chau", "gan_duong_bach_dang"])
def test_a_street_is_saved_under_its_district_not_the_5km_rule(place, district, fresh_db, monkeypatch):
    """(2) "đường X" / tên đường + quận -> khu = quận đó; không accepted_areas theo bán kính,
    phường không phải tên đường; khách luôn được lưu (bot không trả "chưa đúng", web 201).
    Phường chỉ được trống hoặc là phường cùng tên quận (luật trùng tên HOIAN 24/10)."""
    got_district, ward, accepted = _both(place, monkeypatch)
    assert got_district == district, (place, got_district, ward, sorted(accepted))
    assert accepted == frozenset(), (place, "5 km rule used on a street", sorted(accepted))
    assert ward in (None, district), (place, ward)


def test_district_then_landmark_then_street_is_saved_with_its_district(fresh_db, monkeypatch):
    """(2) + wardform r2 re_read: "Sơn Trà, gần cầu Rồng, Đông Giang" (Đông Giang là đường ở Sơn Trà,
    cũng là tên huyện cũ Quảng Nam). Khách phải được lưu trên bot và web (main 6355ff02: bot trả
    "Thông tin này chưa đúng"), Sơn Trà không mất, không có khu "Đông Giang". Dạng lưu chính xác
    (chỉ quận, hay quận + phường quanh cầu Rồng) do tests/acceptance/wardform test_re_read_... ghim."""
    district, ward, accepted = _both("2PN Sơn Trà, gần cầu Rồng, Đông Giang", monkeypatch)
    assert district == ST or ST in accepted, (district, ward, sorted(accepted))
    assert "Đông Giang" not in accepted and ward != "Đông Giang", (district, ward, sorted(accepted))


def test_guard_a_landmark_alone_still_uses_the_5km_rule(fresh_db, monkeypatch):
    """Guard (xanh trên main 6355ff02): địa danh không có chữ "đường" và không có quận theo sau
    ("ở An Thượng") vẫn theo V6.5 981e8846: các phường trong 5 km, không quận."""
    got = _both("ở An Thượng", monkeypatch)
    assert got == (None, None, frozenset(LANDMARK_5KM["An Thượng"])), got


def mutation_guide():
    """Đột biến code sản phẩm -> test phải đỏ (chạy qua pytest, mỗi đột biến một lần, rồi hoàn lại).

    M1 Bỏ nhánh phân cấp (phường, quận chứa nó vẫn đi vào chuỗi liệt kê V6.1 trong
       read_area_choices) -> đỏ: test_ward_then_its_own_district_is_one_area[*] (3 ca).
    M2 Áp phân cấp cho MỌI cặp phường + quận (bỏ kiểm phường thuộc quận) -> đỏ:
       test_guard_ward_of_another_district_stays_a_list[hoa_xuan_son_tra, son_tra_khue_my].
    M3 Bỏ nhận "đường X" (chữ "đường" không chặn luật 5 km) -> đỏ:
       test_a_street_is_saved_under_its_district_not_the_5km_rule[gan_duong_bach_dang,
       duong_nui_thanh_hai_chau].
    M4 Bỏ nhận "tên đường theo sau là quận" (chỉ nhận khi có chữ "đường") -> đỏ:
       test_a_street_...[hoang_sa_son_tra, nui_thanh_hai_chau].
    M5 Coi mọi địa danh là đường (tắt luật 5 km cho địa danh đứng riêng) -> đỏ:
       test_guard_a_landmark_alone_still_uses_the_5km_rule.
    M6 Sửa chỉ ở bot (feat_clients) hoặc chỉ ở web (api_clients_deals / parse) thay vì hàm
       đọc khu dùng chung -> đỏ ở assert "bot != web" hoặc "web did not save" của mọi test trên.
    M7 Nhận đường nhưng vẫn từ chối khách khi gặp xã ngoài danh mục trùng tên đường (Núi Thành,
       Hoàng Sa) -> đỏ: test_a_street_...[duong_nui_thanh_hai_chau, hoang_sa_son_tra,
       nui_thanh_hai_chau] và test_district_then_landmark_then_street_is_saved_with_its_district
       ở assert "bot refused the client" / "web did not save".
    """
    return [line.strip() for line in mutation_guide.__doc__.splitlines() if line.strip().startswith("M")]
