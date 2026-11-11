# CHATFIX đột biến (11/11) - đổi nguồn trong tiến trình (sitecustomize + CF_MUT), không sửa đĩa
Bộ: tests/acceptance/chatfix (25 test). Ghi: id | thay đổi | test chết.
A1m1 chỉ chặn chuỗi bắt đầu "-" | chết: a1_negative_price_with_label_also_rejected
A1m2 chặn giá nhưng báo "cập nhật 5tr" | chết: a1_negative_price_reply_is_asked_again
A1m3 coi mọi dấu "-" là âm | SỐNG (25 passed). Bù: kiểm tay has_negative_amount("10-12tr"/"0901-234-567"/"12tr - full") = False
A2m1 bỏ câu hỏi giá trên thẻ, chỉ thêm "?" vào dòng nhãn | chết: a2_missing_price_asked_when_summary_shown
A2m2 hỏi giá cả khi đã có giá | chết: a2_guard_price_known_no_price_question
A2m3 tự gán giá 1tr trước khi lưu | chết: a2_missing_price_asked_after_save, a2_guard_missing_price_keeps_listing_unpriced_and_draft
A2m4 bỏ "hỏi giá trước" khi bấm lưu | chết: a2_missing_price_asked_after_save
B1m1 bỏ câu báo đã lưu | chết: b1_district_button_gives_one_reply, b1_guard_district_saved_and_listing_submitted
B1m2 bỏ gộp (hai tin) | chết: b1_district_button_gives_one_reply
B2m1 bỏ nút lưu mọi thẻ | chết 7 test (cả b2_guard_new_post_still_has_save_button)
B2m2 kết quả cập nhật căn cũ vẫn có nút lưu | chết: b2_no_save_button_after_duplicate_update
C1m1 bỏ tên kênh khỏi tóm tắt | chết: c2_guard_source_channel_still_shown
C1m2 bỏ nút menu ở câu từ chối đường gõ tay (bot.py) | SỐNG (harness chỉ phủ đường forward)
C2m1 trả "Em nhận text" | chết: c1_paste_wait_message_has_no_word_text
C3m1 một nút về trang chính mang nhãn "☰ Menu" | chết: c3_one_label_for_back_to_main_menu
D1m1 tin tuyển dụng về lý do chuyện phiếm | chết: d1_job_post_verdict_has_own_reason, d1_job_forward_reply_differs_from_chitchat
D1m2 mở rộng bắt "người đi làm", bỏ loại trừ cho thuê | chết: d1_guard_rental_posts_still_accepted
D1m3 vẫn tính strike cho tin tuyển dụng (bot.py gõ tay) | SỐNG (không test nào đếm strike)

## Đính chính 11/11 (DUTDIEM)
C1m2/D1m3 "SỐNG" ở trên là sai phép đo: bộ đột biến so đường dẫn chưa chuẩn hoá, tiến trình con nạp bot.py qua "tests\..\bot.py" nên đột biến không được áp. Ngoài ra tin gõ tay của môi giới mới không đi qua khối bot.py:1200 mà qua route_action "refuse" -> feat_intake.send_intake_refusal. Đột biến trên đường thật: E1a bỏ nút menu -> chết test_e1_typed_refusal_has_back_to_main_button; E1b tính lỗi rác cho tin tuyển dụng -> chết test_e1_typed_job_posts_are_not_counted_as_spam. Khối bot.py:1200 (đường dự phòng) chưa có kịch bản nào đi tới.
