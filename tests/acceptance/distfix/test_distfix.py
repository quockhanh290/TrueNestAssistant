"""DISTFIX acceptance (owner decisions 28/10, after Khanh's review of 62 posts).

A. A district the post does not write is not taken from the AI; it is filled only
   from strong street/ward evidence, otherwise left blank.
B. Old 92-street table entries that nhatot contradicts are not used.
C. An old district name in the text is not copied into the new ward when that old
   district split into several new wards (Ngũ Hành Sơn stays: it became one ward).
"""
import pytest

import listing_ai
import locations


def _read(monkeypatch, text, ai):
    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **kw: dict(ai))
    listing_ai._CACHE.clear()
    return listing_ai.read_listing(text)["fields"]


# --- A: AI-guessed district when the post names none -------------------------

@pytest.mark.parametrize("text, ai, wrong", [
    # nhatot: Tú Quỳ is Liên Chiểu 12/13; the AI guessed Hải Châu.
    ("Cho thuê nguyên căn 3 tầng mặt tiền Tú Quỳ, gần bến xe trung tâm. Giá thuê: 13tr/tháng",
     {"street": "Tú Quỳ", "district": "Hải Châu", "price_vnd": 13_000_000}, "Hải Châu"),
    # nhatot: Chính Hữu is Sơn Trà 10/12; the AI guessed Ngũ Hành Sơn.
    ("Cozy apartment for rent. Address: 27 Chinh Huu Street. Price 9,000,000 VND/month",
     {"street": "Chính Hữu", "district": "Ngũ Hành Sơn", "price_vnd": 9_000_000}, "Ngũ Hành Sơn"),
    # nhatot: Trương Quyền is Sơn Trà (Mân Thái); the AI guessed Hải Châu.
    ("BRAND-NEW MODERN 1BR | NEAR BEACH. Truong Quyen, Da Nang. 11,000,000 VND/month",
     {"street": "Trương Quyền", "district": "Hải Châu", "price_vnd": 11_000_000}, "Hải Châu"),
    # nhatot: Phùng Chí Kiên is Thanh Khê/Liên Chiểu; the AI guessed Ngũ Hành Sơn.
    ("Tôi cần cho thuê nhà đẹp 3 tầng đường Phùng Chí Kiên Đà Nẵng, gần biển. Giá 15tr",
     {"street": "Phùng Chí Kiên", "district": "Ngũ Hành Sơn", "price_vnd": 15_000_000}, "Ngũ Hành Sơn"),
])
def test_ai_district_not_in_post_is_not_kept(monkeypatch, text, ai, wrong):
    fields = _read(monkeypatch, text, ai)
    assert fields.get("district") != wrong


def test_strong_street_table_still_fills_district(monkeypatch):
    # nhatot: Lương Thế Vinh is Sơn Trà; the post names no district, the AI gives none.
    fields = _read(monkeypatch, "Cho thuê căn hộ 1PN đường Lương Thế Vinh, giá 7tr/tháng",
                   {"street": "Lương Thế Vinh", "district": None, "price_vnd": 7_000_000})
    assert fields.get("district") == "Sơn Trà"


def test_district_written_in_post_is_kept(monkeypatch):
    fields = _read(monkeypatch, "CHO THUÊ NHÀ 3 TẦNG kiệt ô tô LÊ ĐÌNH LÝ - HẢI CHÂU. Cho thuê 12 triệu/tháng",
                   {"street": "Lê Đình Lý", "district": "Hải Châu", "price_vnd": 12_000_000})
    assert fields.get("district") == "Hải Châu"


# --- B: old 92-street table entries contradicted by nhatot --------------------

@pytest.mark.parametrize("street, wrong", [
    ("Trần Cao Vân", "Hải Châu"),        # nhatot Thanh Khê 56/67
    ("Kinh Dương Vương", "Thanh Khê"),   # nhatot Liên Chiểu 24/26
    ("Xô Viết Nghệ Tĩnh", "Sơn Trà"),    # nhatot Hải Châu 27/32
    ("Minh Mạng", "Cẩm Lệ"),             # nhatot Ngũ Hành Sơn 24/24
])
def test_contradicted_old_table_entries_are_not_used(monkeypatch, street, wrong):
    fields = _read(monkeypatch, f"CĂN HỘ 2PN FULL NT - {street.upper()}. Giá thuê: 12.000.000đ/tháng",
                   {"street": street, "district": None, "price_vnd": 12_000_000})
    assert fields.get("district") != wrong
    assert locations.guess_area(f"Cho thuê nhà đường {street}").get("district") != wrong


# --- C: old district name copied into the new ward ---------------------------

@pytest.mark.parametrize("text", [
    "Vị trí: 31 An Nhơn 3, Sơn Trà, Đà Nẵng",
    "STUDIO APARTMENT IN SON TRA. Hoang Bich Son, Son Tra",
    "Vị trí: Đường Ỷ Lan Nguyên Phi gần ĐH Đông Á, trung tâm Hải Châu",
])
def test_split_old_district_name_is_not_used_as_ward(text):
    got = locations.guess_area(text)
    assert got.get("district") in ("Sơn Trà", "Hải Châu")
    assert got.get("ward") not in ("Sơn Trà", "Hải Châu")


def test_old_ward_in_text_gives_new_ward():
    got = locations.guess_area("SUPER NEW BUILDING – SON TRA. Le Van Quy, An Hai")
    assert got.get("district") == "Sơn Trà"
    assert got.get("ward") == "An Hải"


def test_ngu_hanh_son_still_gives_ward():
    # Ngũ Hành Sơn became one whole new ward (Nghị quyết 1659), so the copy is right.
    got = locations.guess_area("Cho thuê căn hộ Mỹ An 7, Ngũ Hành Sơn")
    assert got.get("district") == "Ngũ Hành Sơn"
    assert got.get("ward") == "Ngũ Hành Sơn"


def test_explicit_new_ward_is_kept():
    got = locations.guess_area("Căn hộ tại phường Sơn Trà, đường Trương Định")
    assert got.get("ward") == "Sơn Trà"


# --- Vòng 3 (chủ dự án quyết 28/10): chỉ bỏ quận AI khi nhatot nói ngược ------

@pytest.mark.parametrize("text, ai, want", [
    # (SEC2, Khanh quyết 10/11 Q2: quận chỉ suy từ mốc "Nam Việt Á" không còn được giữ — xem test ngay dưới.)
    # nhatot: Trần Phú là Hải Châu 12/14 → quận AI không bị nói ngược, giữ.
    ("CĂN HỘ – TRẦN PHÚ | GẦN SÔNG HÀN. Giá thuê: 5tr9/tháng. Kiệt Trần Phú, cách sông Hàn ~30m",
     {"street": "Trần Phú", "district": "Hải Châu", "price_vnd": 5_900_000}, "Hải Châu"),
])
def test_ai_district_kept_when_nhatot_does_not_contradict(monkeypatch, text, ai, want):
    assert _read(monkeypatch, text, ai).get("district") == want


def test_ai_district_from_a_landmark_only_is_dropped(monkeypatch):
    # SEC2 (Khanh quyết 10/11 Q2): bài không ghi quận, phường hay đường nào; "khu Nam Việt Á" là mốc chưa có
    # danh mục → quận AI không có bằng chứng, bỏ (lùi về parser). Danh mục toà nhà/mốc để lượt sau.
    fields = _read(monkeypatch, "CHO THUÊ VILLA 3 TẦNG KHU NAM VIỆT Á (HỒ BƠI). Giá thuê : 37 triệu / tháng",
                   {"district": "Ngũ Hành Sơn", "price_vnd": 37_000_000})
    assert fields.get("district") != "Ngũ Hành Sơn"


def test_old_ward_wholly_in_one_district_fills_district(monkeypatch):
    # Phường cũ Hòa Xuân thuộc trọn Cẩm Lệ (phường mới Hòa Xuân thì gồm cả Hòa Vang).
    fields = _read(monkeypatch, "CHO THUÊ NHÀ 3 TẦNG – HUỲNH NGỌC ĐỦ, HÒA XUÂN. Giá thuê: 18 TRIỆU/THÁNG",
                   {"street": "Huỳnh Ngọc Đủ", "district": None, "price_vnd": 18_000_000})
    assert fields.get("district") == "Cẩm Lệ"


def test_filled_ward_also_fills_its_district(monkeypatch):
    # Không được có phường mà trống quận khi phường nằm trọn trong một quận cũ.
    fields = _read(monkeypatch, "BRAND-NEW MODERN 1BR | NEAR BEACH. Truong Quyen, Da Nang. 11,000,000 VND/month",
                   {"street": "Trương Quyền", "district": "Hải Châu", "price_vnd": 11_000_000})
    if fields.get("ward") == "Sơn Trà":
        assert fields.get("district") == "Sơn Trà"
