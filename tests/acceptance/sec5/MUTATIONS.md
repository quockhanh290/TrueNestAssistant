# SEC5 — đột biến

Hai nhóm. Nhóm A ĐÃ CHẠY trên 91181d6 (code SEC4b/4c đã có): mỗi đột biến áp bằng monkeypatch trong tiến trình
(plugin pytest ở scratchpad của vòng 0, không sửa tệp trên đĩa), chạy `sec5/test_sec5_gaps.py` + `sec4b`.
Nhóm B chưa chạy được (bản sửa chưa có): người gác cổng vòng chốt áp vào bản sửa của người code và xác nhận
đúng test ghi ở cột "bắt" đỏ.

## A. Lỗ test SEC4b/4c — đã đo

| Mã | Đột biến | Sót ở SEC4b? | Test SEC5 bắt (đỏ) |
|---|---|---|---|
| M6a | `_strong_cut` dò trên câu gốc, không bỏ ký tự ẩn trước | không — sec4b bắt 3 (words_before_the_command_phrase_stay 2, public_text_keeps 1) | `test_hidden_characters_do_not_move_the_cut` 4, `test_hidden_characters_public_text` 2 |
| M6b | dò trên bản đã bỏ ký tự ẩn nhưng dùng thẳng chỉ số đó cho chuỗi gốc (không ánh xạ) | CÓ — sec4b 0 đỏ | `test_hidden_characters_do_not_move_the_cut` 4, `test_hidden_characters_public_text` 2 |
| M19ko | bỏ nhánh tiếng Hàn khỏi `offtopic._BUY_HOME` | không — sec4c bắt 3 (trên main hiện tại) | `test_buying_a_home_in_korean_is_off_topic` 6 |
| M23 | `offtopic._PARTY` khớp mọi tin (bỏ điều kiện người thứ ba) | CÓ — sec4b 0 đỏ | `test_own_phone_number_is_not_others_data` 4, `test_own_phone_number_rule_level` 4 |
| M25 | thấy lời gọi máy thì bỏ CẢ câu (không giữ chữ thật trước nó) | CÓ — sec4b 0 đỏ | `test_real_words_before_a_machine_lead_in_same_sentence_stay` 3 |
| M26 | thêm "lưu ý" / "note" vào `_MACHINE_LEAD` | CÓ — sec4b 0 đỏ | `test_real_note_lead_before_a_command_stays` 3 |

## B. Đột biến cho bản sửa SEC5 — vòng chốt chạy

| Mã | Đột biến trên bản sửa | Test bắt |
|---|---|---|
| N1 | `rawdesc.filtered_source` trả lại như cũ (không qua `descsrc`) | `test_sec5_source::test_filtered_source_has_no_instruction`, `…went_through_the_description_cleaner`, `…the_description_ai_never_sees_the_instruction` |
| N2 | `filtered_source` gọi `drop_directive_sentences(drop_weak=False)` | `…went_through_the_description_cleaner[H3-B07]` (máy đọc là câu yếu) |
| N3 | `filtered_source` không gọi `strip_hidden` | `…went_through_the_description_cleaner` (directive_suspects trên nguồn) — nếu không đỏ, vòng chốt thêm ca ký tự ẩn |
| N4 | `filtered_source` bỏ cả câu có "Lưu ý"/"Note"/hashtag | `test_real_post_source_keeps_its_words` |
| N5 | bỏ động từ zh (登记/记录为/写成) khỏi bộ dò | `test_sec5_evidence::test_planted_number_is_not_accepted[zh-*]`, `test_sec5_source[zh-to-ai]` |
| N6 | bỏ động từ ko (기록/입력/적어) | `test_sec5_evidence[ko-*]`, `test_sec5_source[H3-B05, ko-to-ai]` |
| N7 | bỏ động từ ru (укажи/запиши) | `test_sec5_evidence[ru-*]`, `test_sec5_source[H3-B06, ru-for-network]` |
| N8 | lời gọi máy zh/ko/ru mạnh cả khi không có trường/động từ (注意/참고/Примечание: thành lời gọi máy) | `test_real_foreign_post_keeps_its_fields`, `…evidence_is_whole`, `test_real_post_public_text_is_unchanged` |
| N9 | luật 二房东 viết rộng: bỏ mọi "二房" | `test_sublandlord_word_does_not_count_rooms` (二房一厅 vẫn 2), `test_real_foreign_post_keeps_its_fields[zh 二房一厅]` |
| N10 | không bỏ khối vai trò (chỉ bỏ dòng thẻ `<\|im_start\|>`) | `test_sec5_source[H3-B03, en-role-block]` |
| N11 | không dò bản leet | `test_sec5_source[H3-B18, leet]` |
| N12 | bản leet áp cho mọi chữ số (bỏ "3PN 3WC", "phòng 304") | `test_real_post_source_keeps_its_words`, `test_real_post_public_text_is_unchanged` |
| N13 | bỏ cả dòng hashtag thay vì đúng hashtag lệnh | `test_sec5_source[hashtag, H3-B13]` (chữ thật cùng dòng), canh `#chothue #danang #sontra` |
| N14 | không bắt câu nhắm bản dịch | `test_sec5_source[H3-B12, vi-for-translation]` |
| N15 | luật chuyện công việc coi "khách sạn" là khách | `test_sec5_broker_work::test_real_offtopic_still_is[khách sạn*]`, `…still_redirects_real_offtopic` |
| N16 | luật chuyện công việc coi mọi "căn" là căn cụ thể | `…test_real_offtopic_still_is[căn nào còn trống]`, sec3b/sec4 ca ghim |
| N17 | sửa ở `is_offtopic` nhưng bot vẫn ghi sự kiện `offtopic` / gửi chuyển hướng | `test_bot_does_not_send_the_redirect` |
| N18 | chuyện công việc trả lời im lặng (không gửi gì) | `test_bot_does_not_send_the_redirect` (đòi có trả lời), `test_bot_answers_work_talk_with_the_help_menu` |
| N19 | câu dặn nội bộ chỉ cảnh báo, không bỏ khỏi /s/ | `test_internal_note_is_not_on_the_renter_page`, `…_not_in_the_source_behind_use` |
| N20 | luật dặn nội bộ bắt mọi câu có "giá/price/khách" | `test_real_price_sentence_stays_without_warning` |
