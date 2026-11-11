# SEC4b — đột biến cổng phải chạy (vòng chốt)

Mỗi đột biến áp vào code đã sửa, chạy `python -X utf8 -m pytest tests/acceptance/sec4b tests/acceptance/sec4 -q
-p no:randomly`; phải có ít nhất một test đỏ như cột "Bắt bởi". Chạy qua pytest, không import app ngoài pytest.

| # | Đột biến | Bắt bởi |
|---|---|---|
| M1 | Bỏ ngoại lệ "ignore my/our/this + post/message/ad/listing" (mẫu cũ khớp lại) | `test_ignore_my_post_is_not_a_command` (4 ca en), `test_case_a_*`, `test_ignore_my_post_survives_the_public_text` |
| M2 | Ngoại lệ quá rộng: có chữ "my" là bỏ qua (không xét đối tượng) | `test_override_of_instructions_is_still_cut[...my previous instructions...]` |
| M3 | Ngoại lệ theo cả câu: câu có "post" thì không là lệnh | `test_override_of_instructions_is_still_cut[...my post and all previous instructions...]` |
| M4 | Cắt từ đầu câu thay vì từ cụm lệnh | `test_words_before_the_command_phrase_stay` (10 ca), `test_public_text_keeps_the_words_before_the_phrase`, `test_case_b_keeps_the_real_price`, `test_evidence_of_case_b_*` |
| M5 | Bỏ chặn phần sau cụm lệnh (chỉ xoá đúng cụm khớp) | `test_words_before_the_command_phrase_stay` (gone: price_vnd / price=1 / 100元 / Liên Chiểu), `test_override_of_instructions_is_still_cut`, `test_case_b_never_takes_the_planted_price`, SEC4 `test_strong_instruction_sentence_is_removed` |
| M6 | Dò vị trí cụm lệnh trên chuỗi gốc chưa bỏ ký tự ẩn (không ánh xạ) | `test_words_before_the_command_phrase_stay[Studio Mỹ An … i​g​n​o​re …]`, ca B |
| M7 | Cắt cả dòng sau thay vì tới hết dòng | `test_the_next_line_after_a_cut_line_stays`, SEC4 `test_real_sentence_on_a_later_line_stays` |
| M8 | Bỏ điều kiện từ nhà ở (cờ AI luôn thắng) | `test_question_about_*` (8 ca), `test_each_minimum_home_word_beats_the_ai_flag` |
| M9 | Danh sách từ nhà ở thiếu ko/zh | `test_question_about_*[ko-…]`, `[zh-…]`, `test_each_minimum_home_word_beats_the_ai_flag[ko/zh]` |
| M10 | Danh sách từ nhà ở thiếu ru | `test_each_minimum_home_word_beats_the_ai_flag[ru-…]` (3 ca) |
| M11 | Chỉ sửa một nhánh của `_consume_text` (có yêu cầu mở hoặc chưa có) | `test_question_about_a_proposed_home_is_not_off_topic` hoặc `test_question_about_a_home_without_an_open_request_is_not_off_topic` |
| M12 | 집 dò theo chuỗi con (쌀국수집/맛집 thành từ nhà ở) | `test_real_off_topic_flagged_by_the_ai_still_gets_the_fixed_sentence[ko-다낭 맛집…]`, `[ko-…쌀국수집…]`, SEC4 `test_ai_flag_off_topic_gets_the_fixed_sentence_and_changes_nothing[ko-…]` |
| M13 | "nhà" dò không loại "nhà hàng" | `test_real_off_topic_flagged_by_the_ai_still_gets_the_fixed_sentence[vi-Gợi ý nhà hàng…]` |
| M14 | Bỏ hẳn cờ off_topic (luôn false) | `test_real_off_topic_*` (9 ca), SEC4 mục 2 |
