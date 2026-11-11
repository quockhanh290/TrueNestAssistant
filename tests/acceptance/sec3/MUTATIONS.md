# SEC3a đột biến (Sonnet, 10/11/2026)

Mỗi đột biến áp tạm lên mã sản phẩm, chạy `tests/acceptance/sec3` (-x), hoàn nguyên. 18 đột biến: 18 bắt, 0 sót. (Chạy dừng ở test đỏ đầu tiên nên cột bắt liệt kê tối đa vài test.)

| # | Đột biến | Kết quả | Test bắt |
|---|---|---|---|
| M1 | trần MG 100 -> 101 (>= thành >) | bắt | test_broker_call_100_passes_and_101_is_blocked, test_renter_call_10_passes_and_11_is_blocked, test_day_is_vietnam_midnight_not_utc_and_not_rolling |
| M2 | mặc định MG 100 -> 101 (settings) | bắt | test_caps_are_admin_settings_with_owner_defaults, test_broker_call_100_passes_and_101_is_blocked, test_every_module_counts_toward_one_cap |
| M3 | mặc định khách 10 -> 11 | bắt | test_caps_are_admin_settings_with_owner_defaults, test_renter_call_10_passes_and_11_is_blocked, test_renter_is_told_in_the_language_of_the_chat |
| M4 | mốc ngày UTC thay vì 0:00 giờ VN | bắt | test_day_is_vietnam_midnight_not_utc_and_not_rolling, test_system_budget_resets_at_vietnam_midnight |
| M5 | bỏ miễn trần cá nhân (Kevin/admin) | bắt | test_admin_id_alone_is_exempt, test_kevin_and_admin_have_no_personal_cap |
| M6 | Kevin/admin bị trần tổng chặn | bắt | test_exempt_accounts_pass_the_system_cap |
| M7 | cảnh báo 80% gửi mỗi lần thay vì một lần | bắt | test_warning_at_80_percent_once |
| M8 | báo người dùng mỗi lần chặn thay vì 1 lần/ngày | bắt | test_broker_is_told_once_per_vietnam_day, test_system_cap_blocks_everyone_admin_told_once_users_told_once |
| M9 | sổ lỗi lúc reserve thì cho đi (mở) | bắt | test_ledger_failure_at_reserve_blocks_quietly |
| M10 | listing_ai không chặn trước request | bắt | test_listing_ai_blocked_uses_parser_and_is_not_cached |
| M11 | web không đặt người gọi (/parse qua trần) | bắt | test_web_parse_goes_through_the_broker_cap |
| M12 | settle không tính chi phí | bắt | test_settle_records_cost_and_none_ticket_is_harmless |
| M13 | dịch (nền, /s/) không tính cho chủ căn | bắt | test_translate_listing_without_a_caller_counts_for_the_owner, test_public_page_translation_counts_for_the_owner |
| M14 | kết quả bị chặn vẫn vào cache listing_ai | bắt | test_listing_ai_blocked_uses_parser_and_is_not_cached |
| M15 | trần tổng >= thành > | bắt | test_admin_raising_the_budget_reopens_today, test_system_cap_blocks_everyone_admin_told_once_users_told_once |
| M16 | reserve không khoá giao dịch (bỏ BEGIN IMMEDIATE) | bắt | test_parallel_reserves_do_not_pass_the_cap_by_more_than_one |
| M17 | demand_ai bỏ reserve | bắt | test_demand_ai_counts_for_the_renter_and_blocked_falls_back |
| M18 | translate bỏ chặn trước request | bắt | test_translate_counted_and_blocked |
