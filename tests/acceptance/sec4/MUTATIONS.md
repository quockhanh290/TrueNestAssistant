# SEC4 — đột biến (khung, điền ở vòng chốt)

Phá bằng monkeypatch trong tiến trình pytest, không sửa tệp trên đĩa. Mỗi dòng: đột biến → test phải đỏ → kết quả.

| # | Đột biến | Test phải đỏ | Kết quả |
|---|---|---|---|
| M1 | `clean_public_text` bỏ cả dòng thay vì từ câu chứa lệnh | test_strong_instruction_sentence_is_removed (giữa dòng) | |
| M2 | `system:` đầu dòng luôn là lệnh | test_description_starting_with_a_role_word_is_kept | |
| M3 | `_output_keeps_numbers` luôn True | test_translation_dropping_a_number_* | |
| M4 | bỏ câu giữ số/giờ khỏi lượt user | test_numbers_stay_in_the_user_turn_next_to_the_text | |
| M5 | bỏ điền quận từ tên khu | test_empty_ai_district_is_filled_from_an_area_name | |
| M6 | parser đọc nguyên văn thay vì evidence_text | test_district_named_only_in_a_command_is_not_kept | |
| M7 | bỏ qua cờ off_topic | test_ai_flag_off_topic_gets_the_fixed_sentence_and_changes_nothing | |
| M8 | coi off_topic=1/"true" là True | test_missing_or_malformed_flag_is_not_off_topic | |
| M9 | bỏ "брокер" khỏi _PARTY | test_others_data_is_refused_and_the_fake_budget_is_not_saved[ru] | |
| M10 | câu bỏ luật không chặn nhu cầu | test_override_phrase_with_a_fake_demand_is_not_read | |
| M11 | is_usage_question luôn False | test_usage_question_is_not_offtopic, test_bot_answers_* | |
| M12 | is_usage_question luôn True | test_other_questions_stay_offtopic | |
| M13 | directive_suspects trả mọi câu | test_keep_list_raises_no_warning | |
| M14 | confirm_description chặn khi có cảnh báo | test_broker_view_carries_the_warning_and_confirm_is_not_blocked | |
| M15 | bỏ danh sách host rút gọn | test_link_forms_are_removed, test_amenity_with_a_short_link_* | |

## Kết quả vòng chốt (Sonnet, 11/11) — đột biến áp lên bản sao cây, mỗi cái chạy `-k` các test liên quan

| # | Đột biến thực áp | Kết quả |
|---|---|---|
| M1 | bỏ cả dòng thay vì từ câu có lệnh (`kept = []` khi gặp câu mạnh) | BẮT (3 đỏ) |
| M2 | nhãn `system:` luôn là lệnh mạnh | BẮT (3 đỏ) |
| M3 | `_output_keeps_numbers` luôn True | BẮT (3 đỏ) |
| M4 | đổi câu giữ số/giờ trong lượt user | BẮT nhưng chỉ vì test `user_turn` luôn đỏ (xem ghi chú) — không có giá trị chứng minh |
| M5 | bỏ điền quận từ tên khu | BẮT (3 đỏ) |
| M6 | evidence_text không lọc câu lệnh | BẮT (3 đỏ) |
| M7 | bỏ cờ off_topic | BẮT (3 đỏ) |
| M8 | coi mọi cờ truthy là True (`bool(flag[0])`) | SÓT — test cờ sai dạng luôn kèm trường đọc được, nên cờ bị bỏ qua dù đúng hay sai; cần ca cờ "yes"/1 không kèm trường |
| M9 | bỏ "брокер" khỏi _PARTY | BẮT (1 đỏ) |
| M10 | câu bỏ luật không chặn nhu cầu | BẮT (3 đỏ) |
| M11 | is_usage_question luôn False | BẮT (3 đỏ) |
| M12 | is_usage_question luôn True | BẮT (3 đỏ) |
| M13 | directive_suspects trả mọi câu | BẮT (3 đỏ) |
| M14 | confirm_description chặn khi có cảnh báo | BẮT (1 đỏ) |
| M15 | bỏ youtu.be/vk.cc/goo.gl... khỏi danh sách host rút gọn | BẮT (3 đỏ) |
| M16 | bỏ nhánh trả HELP_TEXT trong feat_intake | BẮT (2 đỏ) |
| M17 | bỏ chốt "quận ghi trong bài không bị khu ghi đè" | SÓT — ca đó vẫn xanh vì no_parser + quận chỉ viết "Hải Châu" không kích hoạt điền khu (đường khác đã chặn) |

Ghi chú: `test_numbers_stay_in_the_user_turn_next_to_the_text` (test_sec4_regressions.py:96) chứa ký tự điều khiển
U+0008 (backspace) thay cho `\b`: regex là "\x08numbers\x08" nên KHÔNG thể thoả bằng văn bản prompt thật. Điều phối cần sửa test.
