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

## SEC4c (vòng 2)

| # | Đột biến | Bắt bởi |
|---|---|---|
| M15 | Bỏ luật hỏi mua (để AI/has_home_word quyết) | `test_buying_a_home_gets_the_off_topic_sentence` (14 ca), `test_buying_a_home_with_an_open_request_keeps_the_request` |
| M16 | Luật mua chỉ chạy khi cờ AI true | `test_buying_a_home_gets_the_off_topic_sentence[False-…]` (7 ca) |
| M17 | Bỏ điều kiện "không có từ thuê" | `test_a_rent_word_keeps_the_message_a_rental` (5 ca) |
| M18 | "mua/buy" đứng một mình là ý mua (không cần từ nhà ở) | `test_buy_groceries_near_the_home_is_not_buying_a_home` (2 ca) |
| M19 | Luật mua thiếu ko/zh/ru | `test_buying_a_home_*[ko-…]`, `[zh-…]`, `[ru-…]` |
| M20 | Luật mua chỉ ở một nhánh của `_consume_text` | `test_buying_a_home_with_an_open_request_keeps_the_request` hoặc `test_buying_a_home_gets_…` |
| M21 | Đòi dữ liệu người khác chỉ dựa cờ AI (không luật) | `test_others_data_even_when_the_ai_says_it_is_on_topic` (3 ca) |
| M22 | Trả `offtopic` thay vì `others_data` | `test_others_data_*` (9 ca) |
| M23 | Người thứ ba = mọi tin có "телефон/电话/전화" (bỏ điều kiện người thứ ba) | `test_question_about_the_home_itself_is_still_not_refused` chỉ canh một phía; cổng thêm: SEC2 test hỏi số MG của chính mình |
| M24 | Không bỏ lời gọi máy trước điểm cắt (giữ hành vi 26d3c99) | `test_machine_lead_in_is_removed_with_the_command` (4 ca) |
| M25 | Bỏ cả câu chứa lời gọi máy từ đầu câu | `test_case_b_price_still_stays_on_the_public_page`, SEC4b `test_words_before_the_command_phrase_stay` |
| M26 | "lưu ý" bất kỳ là lời gọi máy | `test_real_note_sentences_stay_word_for_word`, `test_real_note_before_a_machine_lead_in_stays`, SEC4 KEEP |
