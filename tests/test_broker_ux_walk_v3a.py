"""V3a (đi thử 16/11, Khanh duyệt 17/11): nhãn tiếng Anh/cụt trong danh sách và chi tiết căn.
Chạy qua callback thật (menu:list, detail:) của bot."""
import asyncio
from unittest.mock import AsyncMock, patch

import db
from core import config
from listings import feat_listings
from test_flows import MockCallbackQuery, MockChat, MockContext, MockMessage, MockUpdate, MockUser


def _setup(tmp_path, monkeypatch, n):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "walk3a.db"))
    db.init_db()
    uid = 7731
    db.get_or_create_broker(uid, "walker3a", "Walker3a")
    ids = []
    for i in range(n):
        ids.append(db.create_listing(
            uid, status="submitted", photo_file_ids=[f"v3a-{i}"], raw_text=f"Cho thue v3a {i}",
            parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "bedrooms": 1.0, "bathrooms": 1.0,
                    "area_m2": 40.0, "price_vnd": 9_000_000.0 + i * 100_000, "furnishing": "full",
                    "pet_policy": "allowed", "primary_phone": "0911222333", "building_name": f"V3A{i}"},
            missing_fields=[]))
    return uid, ids


def _tap(uid, data, fn):
    outbox = []
    q = MockCallbackQuery(outbox, data, MockUser(uid), MockMessage(outbox, MockChat(uid), MockUser(uid), text="x"))
    with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
        asyncio.run(fn(MockUpdate(callback_query=q), MockContext(outbox)))
    return outbox[-1]


def _labels(o):
    return [b.text for row in o["markup"].inline_keyboard for b in row]


def test_list_rows_say_xem_and_page_buttons_have_words(tmp_path, monkeypatch):
    uid, _ = _setup(tmp_path, monkeypatch, 7)
    first = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)
    assert "👀 0 xem" in first["text"], first["text"]
    labels = _labels(first)
    assert "➡️ Xem thêm" in labels, labels
    assert "⬅️" not in labels and "➡️" not in labels
    second = _tap(uid, "menu:list:1:s:a", feat_listings.show_my_listings)
    assert "⬅️ Trang trước" in _labels(second), _labels(second)


def test_detail_has_vietnamese_labels(tmp_path, monkeypatch):
    uid, ids = _setup(tmp_path, monkeypatch, 1)
    text = _tap(uid, f"detail:{ids[0]}:0:s:a", feat_listings.show_detail)["text"]
    assert "Availability:" not in text and "Pets:" not in text, text
    assert "Còn trống:" in text and "Thú cưng:" in text, text


# ---- V3b: danh sách gọn (9 hàng nút -> 5), một nút Lọc, nút số, giá thiếu ghi 'chưa có giá' ----
def test_list_has_one_filter_button_and_one_number_row(tmp_path, monkeypatch):
    uid, ids = _setup(tmp_path, monkeypatch, 5)
    first = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)
    rows = [[b.text for b in r] for r in first["markup"].inline_keyboard]
    assert not any(t.endswith("Chi tiết") for r in rows for t in r), rows
    assert not any("🛏️ PN" in t for r in rows for t in r), rows
    assert [t for r in rows for t in r if "Lọc" in t] == ["🔎 Lọc theo PN · Giá · Khu vực"], rows
    assert ["1", "2", "3", "4", "5"] in rows, rows
    assert len(rows) <= 5, rows
    data = [b.callback_data for r in first["markup"].inline_keyboard for b in r]
    assert any(d.startswith(f"detail:{ids[0]}:") for d in data), data


def test_filter_button_opens_picker_with_three_kinds(tmp_path, monkeypatch):
    uid, _ = _setup(tmp_path, monkeypatch, 2)
    first = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)
    flt = [b.callback_data for r in first["markup"].inline_keyboard for b in r if "Lọc" in b.text][0]
    picker = _tap(uid, flt, feat_listings.show_filter_picker)
    assert {"🛏️ PN", "💰 Giá", "📍 Khu vực"} <= set(_labels(picker)), _labels(picker)
    pn = [b.callback_data for r in picker["markup"].inline_keyboard for b in r if "PN" in b.text][0]
    assert _tap(uid, pn, feat_listings.show_filter_picker)["text"].startswith("Chọn số phòng ngủ")


def test_missing_price_reads_chua_co_gia(tmp_path, monkeypatch):
    uid, ids = _setup(tmp_path, monkeypatch, 1)
    db.create_listing(uid, status="draft", photo_file_ids=["np"], raw_text="x",
                      parsed={"district": "Hải Châu", "bedrooms": 1.0}, missing_fields=["price_vnd"])
    text = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)["text"]
    assert "chưa có giá" in text and "?/tháng" not in text, text


# ---- V3b nháp: căn nháp xếp cuối (qua mọi trang) + "nháp — thiếu N mục" ----
def test_drafts_sort_to_the_end_across_pages_and_show_missing_count(tmp_path, monkeypatch):
    uid, ids = _setup(tmp_path, monkeypatch, 3)
    draft = db.create_listing(uid, status="draft", photo_file_ids=["dr"], raw_text="x",
                              parsed={"district": "Hải Châu", "bedrooms": 1.0}, missing_fields=["price_vnd"])
    db.create_listing(uid, status="submitted", photo_file_ids=["l4"], raw_text="y",
                      parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 12_000_000.0,
                              "primary_phone": "0911222333"}, missing_fields=[])
    for i in range(3):
        db.create_listing(uid, status="submitted", photo_file_ids=[f"x{i}"], raw_text="z",
                          parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 13_000_000.0 + i,
                                  "primary_phone": "0911222333"}, missing_fields=[])
    p0 = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)["text"]
    p1 = _tap(uid, "menu:list:1:s:a", feat_listings.show_my_listings)["text"]
    assert "nháp" not in p0, p0                      # trang 1 toàn căn thường
    assert "nháp — thiếu" in p1 and " mục" in p1, p1  # nháp nằm cuối, kèm số mục thiếu
    assert p1.rstrip().rfind("nháp") > p1.find("🏠"), p1


# ---- V3c (staging 17/11): môi giới tìm được căn nháp của mình bằng một chạm ----
def test_draft_filter_button_lists_only_drafts_and_is_hidden_without_drafts(tmp_path, monkeypatch):
    uid, ids = _setup(tmp_path, monkeypatch, 6)
    first = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)
    assert "Nháp" not in " ".join(_labels(first)), _labels(first)      # chưa có nháp thì không hiện nút
    for i in range(2):
        db.create_listing(uid, status="draft", photo_file_ids=[f"d{i}"], raw_text="x",
                          parsed={"district": "Hải Châu", "bedrooms": 1.0, "building_name": f"DRAFT{i}"},
                          missing_fields=["price_vnd"])
    first = _tap(uid, "menu:list:0:s:a", feat_listings.show_my_listings)
    btn = [b for r in first["markup"].inline_keyboard for b in r if b.text.endswith("Nháp")]
    assert len(btn) == 1, _labels(first)
    shown = _tap(uid, btn[0].callback_data, feat_listings.show_my_listings)
    assert "Tin của" in shown["text"] and "(2)" in shown["text"], shown["text"]
    assert shown["text"].count("nháp") >= 2 and "V3A0" not in shown["text"], shown["text"]
