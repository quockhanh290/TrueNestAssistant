# SEC3b mutations (Sonnet, 11/11/2026)

Mỗi đột biến sửa một chỗ trong code sản phẩm, chạy tests/acceptance/sec3b, rồi hoàn nguyên. Test
test_album_crossing_the_cap_keeps_the_photos_inside_it đỏ sẵn (kiểm sau h.close() đã xoá bộ đệm) nên bị loại khỏi phép đếm.

| Đột biến | Kết quả | Test bắt (tối đa 2) |
|---|---|---|
| M1 ngưỡng 5->6 | BẮT | 4 ['test_offtopic_strike_function', 'test_repeat_setting_matches_the_approved_number'] |
| M2 ngưỡng 5->4 | BẮT | 6 ['test_offtopic_and_spam_counts_are_separate', 'test_offtopic_strike_function'] |
| M3 phạt không đếm lại | BẮT | 2 ['test_offtopic_strike_function', 'test_the_text_after_a_strike_starts_a_new_count'] |
| M4 sự kiện của phạt tính là lạc đề (lệch đếm) | BẮT | 2 ['test_offtopic_strike_function', 'test_the_text_after_a_strike_starts_a_new_count'] |
| M5 lạc đề gọi AI/mạng | BẮT | 3 ['test_long_offtopic_text_is_redirected_not_warned', 'test_offtopic_text_gets_the_redirect_without_ai_or_strike'] |
| M6 tin forward/có ảnh bị coi lạc đề | BẮT | 1 ['test_forwarded_or_with_photo_is_never_offtopic'] |
| M7 bài bán bị coi lạc đề | BẮT | 2 ['test_posts_spam_and_sale_are_not_offtopic[B\\xe1n', 'test_sale_post_keeps_its_reasoned_refusal'] |
| M8 trần ảnh 500->501 | BẮT | 5 ['test_bot_photo_over_the_cap_is_dropped_with_one_notice_a_day', 'test_cap_setting_matches_the_approved_number'] |
| M9 bot và mini app đếm riêng | BẮT | 3 ['test_bot_photo_over_the_cap_is_dropped_with_one_notice_a_day', 'test_counter_stops_at_the_cap_and_resets_at_vietnam_midnight'] |
| M10 Kevin/admin bị trần ảnh | BẮT | 2 ['test_unlimited_accounts_are_never_refused', 'test_web_unlimited_account_is_not_capped'] |
| M11 vượt trần web vẫn lưu ảnh | BẮT | 1 ['test_web_upload_counts_and_is_refused_at_the_cap'] |
| M12 vượt trần bot vẫn nhận ảnh | BẮT | 2 ['test_bot_photo_over_the_cap_is_dropped_with_one_notice_a_day', 'test_notice_follows_telegram_language_and_comes_again_next_day'] |
| M13 báo 2 lần/ngày (luôn báo) | BẮT | 1 ['test_bot_photo_over_the_cap_is_dropped_with_one_notice_a_day'] |
| M14 vượt trần tính vi phạm spam | BẮT (sau khi Opus thêm kiểm 11/11) | 2 [over_the_cap, album_crossing] |
| M15 mốc ngày UTC | BẮT | 1 ['test_counter_stops_at_the_cap_and_resets_at_vietnam_midnight'] |
| M16 album khôi phục không acting_as | BẮT | 3 ['test_a_failing_album_does_not_leak_its_broker', 'test_an_outer_caller_is_restored_after'] |

16 đột biến: 16 bị bắt (M14 sót ở lượt Sonnet, Opus thêm kiểm strikes/spam_content trong test bot 11/11).

M14 sót vì không test nào gửi ảnh vượt trần qua bot rồi kiểm số vi phạm spam (test đếm chỉ kiểm `take()` thuần).
Cần thêm một test: sau ảnh vượt trần qua `feat_intake.on_photo`, `strikes(uid) == 0` và `events(uid, 'spam_content') == 0`.
