# Đặc tả UIFORM3-24-11 — 24/11/2026

Khanh chọn kiểu ghi giá "/người" (như "đ/kWh"). Điều phối chốt phương án C: giữ "/tháng" để không mất thông tin.

- `per_person` vi của CẢ điện và nước = **"đ/người/tháng"** (`data/listing_codes.json` dòng 10 và 11; trước: điện "Theo người", nước đã là "đ/người/tháng").
- 7 chỗ "Theo đầu người" đổi cùng chữ: `db/listing_rules.py` ×2 (`LISTING_VALUE_LABELS_VI`), `webapp/static/v2/pages-canxem.js`, `v3/pages-canxem.js`, `v3/pages-dupupdate.js` (mỗi tệp JS 2 chỗ điện + nước).
- en/ko/zh/ru giữ nguyên. Bài đăng nước giữ "100.000đ/người/tháng"; bản vàng labels_kzr phần nước không đổi.
- Hàm ghép giá `money` (v2 `pages-listings.js` ~475, v3 ~574) đã xử lý nhãn bắt đầu bằng "đ" → "100.000đ/người/tháng", không có " · "; test ghim hành vi này.
- Bản vàng được sửa đúng một chỗ: `tests/acceptance/labels_kzr/codes_main_d6936a2.json` (điện per_person vi "Theo người" → "đ/người/tháng"). Bốn test labels_kzr đỏ sẵn trước lượt này (property_type ko/zh, commercial vi/en) không thuộc lượt này.
- `tests/test_detailfix.py:85` dùng "Theo người" chỉ làm chuỗi ví dụ cho nhánh nhãn-không-phải-tiền-tệ; không đổi.

Test chấp nhận: `tests/test_uiform3_per_person_label.py` (đỏ 5 trước khi code) + `test_code_table_without_ko_zh_ru_is_the_table_of_main`.
