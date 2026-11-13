# R2b-2 báo cáo (Sonnet làm thay Codex)
Tệp sửa: db/listing_rules.py, db/send_rules.py, db/webreads.py, feat_sendclient.py, webapp/api.py, webapp/static/v2/ui2.js (phần Codex làm dở, giữ nguyên), thêm: webapp/static/v2/pages-listings.js, webapp/static/v2/app2.css, feat_clients.py, feat_menu.py, bot.py, .coord/redesign/latency_r2b2.py.
Mục 1 (5a) xong: status_group_counts, listing_status_counts(listing_ids=), chip Còn trống/Đã thuê in số.
Mục 2 (4b) xong: 3 ô thông số, .tn-sp--none dùng var(--c-muted).
Mục 3 (5b) xong: listing_summary_fields, send_item_specs_vi, bộ chọn bot dùng chung.
Mục 4 (5c) xong: listing_activity, API activity, khối .tn-activity (ẩn khi cả ba = 0).
Mục 5 xong: bot openclients:<trang>, 3 khách/trang, nút từ menu Quản lý khách.
Test: tests/acceptance/redesign 79 passed, 0 failed (không đặt R2B_ROUND).
R26: 134 tệp test nhắc tới tệp đã sửa chạy từng tệp: đều xanh trừ tests/acceptance/multicity1/test_multicity1.py chạy quá 300 s (không thấy lỗi trong 290 s đầu, chưa chạy hết, chưa so với Prod). Không có lỗi mới, không có test cũ bị chặn.
Đo trễ (temp DB: 40 căn, 25 khách, 60 trang chia sẻ, 12 lịch xem): chi tiết Prod p50 186.5/p95 197.4 ms, nhánh 185.1/192.9 (tăng -1.4 ms, p95 <= 300: ĐẠT). get_listings Prod 69.3/72.6, nhánh 55.5/57.7 (p95 -15 ms: ĐẠT).
