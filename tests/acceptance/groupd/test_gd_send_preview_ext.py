"""SENDPREVIEW-EXT (Khanh duyệt 23/11/2026): POST /api/send/preview trả thêm thông tin để màn /send/review v3 vẽ
khối "Gửi cho <khách>" và dòng căn có ảnh + giá + tuổi (mẫu T7 ui/mock-v3-broker-2026-11-23/37-*.png).

ACCEPTANCE FILE (rule R21): do cổng viết. Codex/Sonnet không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.

Hợp đồng (chỉ THÊM khoá, không đổi khoá cũ: text, lang, template, templates, max_chars, text_limit, listings[].id/.title, reminder):
  - body["client"]: khi có client_id = {"name": <tên khách>, "summary": <chuỗi không rỗng tóm tắt nhu cầu>};
    khi không có client_id = None (khoá có mặt).
  - mỗi listings[i] thêm: "photo" (chuỗi URL ảnh đầu hoặc None khi căn không có ảnh), "price" (số VND nguyên; căn không có giá bị send_rules chặn "no_price" nên luôn có số),
    "age_days" (số nguyên >= 0, số ngày kể từ lần cập nhật gần nhất của căn).
  - Không rò số điện thoại: không khoá nào trong "client" hay "listings" chứa số điện thoại của khách hay của môi giới.
"""
import json

import pytest

from gd_harness import OTHER, Harness, make_client


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    harness.lid = harness.listing(building_name="Toa Lang")
    yield harness
    harness.close()


def test_preview_returns_client_name_and_summary(h):
    cid = make_client(name="Anh Minh")
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid], "client_id": cid})
    assert s == 200, body
    assert isinstance(body.get("client"), dict), sorted(body)
    assert body["client"]["name"] == "Anh Minh", body["client"]
    assert isinstance(body["client"]["summary"], str) and body["client"]["summary"].strip(), body["client"]


def test_preview_without_client_has_client_none(h):
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid]})
    assert s == 200, body
    assert "client" in body and body["client"] is None, sorted(body)


def test_preview_listing_has_photo_price_age(h):
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid]})
    assert s == 200, body
    row = body["listings"][0]
    assert row["id"] == h.lid and row["title"], row
    assert isinstance(row["photo"], str) and row["photo"], row  # căn có 3 ảnh
    assert row["price"] == 9_500_000, row
    assert isinstance(row["age_days"], int) and row["age_days"] >= 0, row


def test_preview_listing_without_photos_gives_photo_none(h):
    bare = h.listing(photos=0)
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [bare]})
    assert s == 200, body
    row = body["listings"][0]
    assert row["photo"] is None, row
    assert row["price"] == 9_500_000, row


def test_preview_old_keys_still_present(h):
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid]})
    assert s == 200, body
    for key in ("text", "lang", "template", "templates", "max_chars", "text_limit", "listings", "reminder"):
        assert key in body, key


def test_preview_extra_fields_do_not_leak_phone_numbers(h):
    cid = make_client(name="Anh Minh", phone="0905777888")
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid], "client_id": cid})
    assert s == 200, body
    extra = json.dumps({"client": body.get("client"), "listings": body["listings"]}, ensure_ascii=False)
    assert "0905777888" not in extra and "0905123456" not in extra, extra
