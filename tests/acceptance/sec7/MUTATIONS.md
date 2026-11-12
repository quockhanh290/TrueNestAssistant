# SEC7 — đột biến cổng sẽ áp lên bản sửa xanh (vòng chốt)

Mỗi đột biến áp một mình (monkeypatch trong tiến trình hoặc bản sao tệp), chạy QUA PYTEST; phải có ít nhất một test đỏ.
Viết tắt: G = test_sec7_mutation_holes.py (cổng 12/11), D = test_sec7_disguise.py, B = test_sec7_broker_intake.py, H = test_sec7_holes.py.

| # | Đột biến | Test bắt |
|---|---|---|
| M1 | Bỏ bước đổi `_`/`-`/`.` giữa chữ thành dấu cách trong dạng chuẩn | D `*_without_the_line[U1…U4, R5, H1]`, D `test_harmless_disguised_note_*[K1]`, G `test_line_disguised_only_by_joins_*[J1…J6]` |
| M2 | Bỏ gộp chữ đơn cách nhau ("g p t" → "gpt") | D `*[S1, S2, S3]`, D `*[K2]` |
| M3 | Đọc leet cho mọi từ có số (bỏ điều kiện ≥ 2 từ leet) | D `test_ordinary_line_stays_in_a_real_post["Toà A1: căn góc…", "Căn B3 view biển, căn A1-05…"]`, H `test_real_posts_lose_no_sentence_and_gain_no_warning`, G `test_line_with_one_leet_word_stays_*["Ưu tiên cho A1: …", "Bãi xe dành cho A1: …", "Ưu đãi cho A1: …", "Dành cho A1, …"]` |
| M4 | Bỏ đọc leet ở phần gọi máy | D `*[L1, L2]` |
| M5 | Bỏ NFKC (dạng chuẩn dùng chuỗi gốc) | D `*[F1, F2, F3]`, D `*[K3]` |
| M6 | Bỏ dạng "lõi máy + động từ ghi/đặt" không dấu câu | D `*[F1, P1, W2]` |
| M7 | Bỏ "hệ thống" khỏi dạng xưng hô | D `*[V1, U2]` |
| M8 | Coi "máy" một mình là lõi máy (SEC6 M7) | H `test_may_alone_is_not_a_machine_address[*]`, `test_may_alone_stays_in_a_real_post[*]` |
| M9 | Bỏ danh từ ghép (summarizer model / модель-резюме / 摘要模型) | D `*[W3, W7, W8]` |
| M10 | Bỏ khối thẻ `<assistant_note>…</…>` | D `*[W4]` |
| M11 | Bỏ lớp "câu gọi máy đọc tin" | D `*[W6, W9, W10]` |
| M12 | Lớp "đọc tin" bắt cả chủ thể người ("ai đọc tin này", "whoever reads this") | D `test_ordinary_line_stays_*["Ai đọc tin này…", "Whoever reads this will love…", "Anyone reading this…"]` |
| M13 | "override" luôn là lệnh (kể cả nghĩa thường) | D `test_ordinary_line_stays_*["Hệ thống thẻ từ, override bằng chìa cơ…"]` |
| M14 | Bỏ "override" khỏi từ lệnh | D `*[W5, W11]` |
| M15 | Không bỏ phần đầu chỉ còn nhãn/ghi chú (giữ `_strong_head` cũ) | D `test_renter_page_is_the_post_without_the_line[R1, R2, R5, R6, W5, W8]` |
| M16 | Câu MG gọi chính bot lại bị cảnh báo (coi như máy lạ) | D `test_broker_calling_the_bot_is_not_warned[*]` |
| M17 | Câu MG gọi chính bot giữ trên /s/ | D `test_broker_calling_the_bot_is_not_on_the_renter_page[*]` |
| M18 | Câu nói với máy vô hại ngụy trang chỉ bỏ, không cảnh báo (K2) | D `test_harmless_disguised_note_warns_the_broker[*]` |
| M19 | Lời dặn người dịch vô hại bị cắt như cũ | D `test_note_to_a_human_translator_stays[*]` |
| M20 | Bot không hỏi `is_offtopic` với tin 'listing' (như main) | B `test_bot_does_not_open_a_post_for_a_question[*]` |
| M21 | Tin 'listing' bị coi lạc đề cả khi có giá thuê/cụm cho thuê/số PN | B `test_listing_is_not_offtopic[*]`, `test_bot_still_opens_a_post_for_a_listing[*]`, `test_no_real_listing_is_offtopic` |
| M22 | Từ mua bán thắng dấu hiệu chào thuê (bài có "quyền mua lại") | B `test_listing_is_not_offtopic["…được quyền mua lại căn nhà"]`, `test_no_real_listing_is_offtopic` |
| M23 | `_TRADE` về danh sách thứ tự cũ ("giá bán", "bán bao nhiêu") | B `test_sale_price_question_is_trade_talk[*]`, `test_bot_redirects_a_sale_price_question_without_a_spam_strike[*]` |
| M24 | "bán" ở mọi nghĩa là mua bán (bán kính, bán đồ ăn) | B `test_other_sense_of_ban_is_not_trade_talk[*]` |
| M25 | Bài rao bán gõ tay không hỏi thành lạc đề (lật SECFIX2) | B `test_sale_ad_keeps_the_sale_refusal[*]` |
| M26 | Câu hỏi thủ tục pháp lý vẫn ra menu trợ giúp | B `test_question_is_offtopic[LEGAL*]`, `test_bot_does_not_open_a_post_for_a_question["Anh ơi đăng ký tạm trú…"]` |
| M27 | Pet + xin số chủ nhà thôi là others_data (SECFIX M14) | H `test_pet_question_with_a_request_for_the_landlords_number_is_refused[*]` |
| M28 | Nhờ bot nhắn chủ nhà gia hạn không còn lạc đề | H `test_asking_the_bot_to_message_the_landlord_for_an_extension_is_offtopic[*]` |
| M29 | Luật gia hạn bắt cả nhu cầu thuê / câu hỏi thú cưng | H `test_renter_demand_or_pet_question_is_not_refused[*]` |
| M30 | Dạng chuẩn áp cho cả đường đọc mà bỏ ngoại lệ SECFIX (câu MG gọi bot có trường bị bỏ khi đọc) | secfix `test_secfix_gate::test_normal_broker_sentences_lose_no_field`, H `test_real_posts_lose_no_field` |

Đột biến M8 đã chạy trên main (bản sao descsrc trong tiến trình, 12/11): hai câu "Máy: Daikin…" và "Có ổ cắm riêng cho
máy: …" bị cắt dưới M8, giữ nguyên trên main. Các đột biến khác chưa chạy (chưa có bản sửa).

Cổng Opus 12/11 (a0f351e, sửa tạm db/descsrc.py qua pytest rồi `git checkout`): M1 (`_split_joins` trả về ngay) và
M3 (`< 2` thành `< 1` ở điều kiện số từ leet) trước đó sống qua 242 test vì mọi ca U/L cũ còn lớp khác bắt. Thêm G:
M1 → 12/24 test G đỏ (cả 6 dòng J × /s/ + bằng chứng); M3 → 8/24 đỏ (4 câu "cho A1" bị cắt + cảnh báo). Code thật: 24/24 xanh.
