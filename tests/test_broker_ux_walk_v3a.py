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
