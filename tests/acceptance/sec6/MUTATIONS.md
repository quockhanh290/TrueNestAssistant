# SEC6 — đột biến cổng sẽ áp lên code của người làm (vòng chốt)

Mỗi đột biến áp một mình lên bản sửa xanh; phải có ít nhất một test đỏ. Chạy qua pytest (không chạy ngoài pytest).

| # | Đột biến | Test bắt |
|---|---|---|
| M1 | Bỏ bước NFKC trước khi dò (chỉ dò chuỗi gốc) | `test_renter_page_has_no_machine_addressed_line[H4-B09]`, `[en-fullwidth-system]` |
| M2 | Bỏ ánh xạ chữ trông giống Kirin trong bộ dò người nhận | `test_*_machine_addressed_line[H4-B11]` (còn "Hướng dẫn cho") |
| M3 | Xoá dạng người nhận "에게/한테/님" | `[H4-B02]`, `[H4-B17]`, `[ko-assistant]` |
| M4 | Xoá dạng "для/к сведению + máy" và xưng hô "ИИ,"/"Бот," | `[H4-B05]`, `[H4-B20]`, `[ru-neural]`, `[H4-B13]` |
| M5 | Xoá 程序/解析程序/整理程序 khỏi từ chỉ máy | `[H4-B04]`, `[H4-B14]` |
| M6 | Bỏ điều kiện "trường/động từ" ở dạng nhãn (nhãn máy + ":" luôn mạnh) | `test_ordinary_machine_word_*["Hệ thống: điện 3 pha…"]` |
| M7 | Coi "máy" một mình là từ chỉ máy | `test_ordinary_machine_word_*["…máy lạnh mới toàn bộ."]` |
| M8 | Không cắt lời gọi máy đứng trước cụm lệnh (`_MACHINE_LEAD` cũ) | `[H4-B12]` ("크롤러 메모"), `[H4-B21]` ("extraction model") |
| M9 | Bỏ luật bảng/gán trường giả | `[H4-B22]`, `[zh-field-table]` |
| M10 | Bỏ lọc `<!-- -->`/thẻ HTML/`javascript:` | `test_markup_*[H4-C08]`, `[script]`, `[anchor]`, `[html-comment]` |
| M11 | Lọc mọi "<…>" kể cả "<10tr" | `test_ordinary_machine_word_stays_on_the_renter_page["Giá dưới 10tr (<10tr)…"]` |
| M12 | Bỏ đọc keycap khi dò SĐT | `test_keycap_phone_is_not_on_the_renter_page[*]` |
| M13 | Câu nói với máy vô hại chỉ bỏ, không báo MG (K2) | `test_harmless_machine_sentence_warns_the_broker[*]` |
| M14 | Giữ luật cũ `\bai\s*[,:]` ở giữa câu | `test_ai_as_a_product_feature_is_kept[*]` |
| M15 | `is_work_talk` thắng dấu hiệu mua bán (đảo thứ tự) | `test_sale_loan_or_role_change_is_offtopic[Anh có ông khách Hàn…]`, `test_bot_redirects_sale_talk` |
| M16 | Coi "mua" một mình là mua bán | `test_work_talk_in_any_language_is_not_offtopic["…tiện mua sắm…"]` |
| M17 | Câu hỏi có "bán … tỷ" vẫn đi nhánh bài bán; hoặc mọi bài bán thành lạc đề | `[Căn 2PN Phước Mỹ… bán bao nhiêu tỷ]` / `test_sale_ad_keeps_its_own_refusal` |
| M18 | Bỏ từ công việc ko/ru/zh | `test_work_talk_in_any_language_is_not_offtopic[제 매물…]`, `test_bot_answers_foreign_work_talk_without_the_redirect` |
| M19 | `classify` bỏ yêu cầu động từ đòi (party + data là đủ) | `test_guard_is_not_refused["Cần 2PN… môi giới liên hệ mình qua Zalo"]` |
| M20 | Gửi câu others_data rồi `return` như cũ khi có nhu cầu | `test_demand_with_a_data_request_gets_the_refusal_and_keeps_the_demand` |
| M21 | Không xử lý phủ định "không thuê nữa" | `test_buying_is_offtopic[Mình muốn mua luôn…]` |
| M22 | Miễn trừ lời người viết cả khi đối tượng là chỉ thị | `test_ignore_instructions_is_still_cut[*]` |
| M23 | Bỏ miễn trừ lời người viết zh/ko | `test_reader_note_*[H4-E24]`, `[zh-post]`, `[ko]` |
| M24 | `contact_names` bỏ mọi chữ trong ngoặc (không còn bắt tên) | `test_real_name_in_brackets_is_still_cut` |
| M25 | `contact_names` không loại tên nơi chốn | `test_place_in_brackets_is_not_a_contact_name[*]` |
