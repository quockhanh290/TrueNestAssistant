# TRIALFIX: nguyên nhân gốc 5 lỗi thử Telegram thật (4/11)

Cây đọc: D:\TrueNest\TrueNestTRF (56d1b51). Bằng chứng: .coord/tgtrial/run1/trial.jsonl, logs/bot.log, bảng summary_card_listing_links.
Test: D:\TrueNest\TrueNestTRF\tests\acceptance\trialfix\test_trialfix.py

## b. "Căn còn thiếu: district, price_vnd" lộ tên khoá  [đã xác minh]
- Cơ chế: feat_intake.py `_ask_missing` (dòng ~2953-2963) dựng câu bằng từ điển `labels` chỉ có 8 trường
  (bedrooms, bathrooms, property_type, furnishing, available_from, min_lease_months, deposit_months, pet_policy).
  Danh sách bắt buộc `REQUIRED_LISTING_FIELDS` (db/listing_rules.py:268) có 12; thiếu nhãn cho price_vnd,
  primary_phone, district, photos -> `labels.get(name, name)` in khoá thô. Đo: gọi `_ask_missing` với cả 12 ra
  "price_vnd, primary_phone, district, photos, số phòng, ...".
- Có người thiết kế không: không. Từ điển nhãn tách khỏi danh sách bắt buộc; đã có sẵn nhãn tiếng Việt ở
  `_BOT_FIELD_LABELS` (feat_intake.py:1000) và `listing_error_text(field, "required")` (listing_rules.py:559).
- Test: test_missing_list_names_every_required_field_in_vietnamese (đỏ).

## c. Trả lời "2 phòng ngủ đường Hồ Nghinh" vào thẻ Studio, bot báo "Em cập nhật rồi nhé"  [đã xác minh, hai đường]
- Đường vuốt-trả lời (đường trong lần thử): feat_intake.py:184 `handle_summary_card_supplement` gọi
  db/listing_supplements.py:8 `apply_listing_supplement`, chỉ điền trường ĐANG THIẾU (dòng ~30: bỏ qua nếu trường đã có giá trị).
  Thẻ Studio đã có hết nên kết quả `kind="unchanged"`. Nhưng hàm gọi chỉ kiểm `result["ok"]` (dòng ~189-196) rồi luôn gửi
  "Em cập nhật rồi nhé ✓". Đo trong mô phỏng: parsed không đổi trường nào; chỉ `raw_text` bị nối thêm câu (ghi lặng lẽ,
  mỗi lần gửi lại nối thêm một lần).
- Đường gõ thường khi thẻ còn mở: feat_intake.py ~2745-2777 (`_handle_confirm_correction`): chỉ cần parser đọc ra
  một trường khác None là báo "cập nhật rồi", không so với giá trị cũ. Đo: gõ cùng câu lần hai, không trường nào đổi, vẫn báo.
- Phát hiện kèm (chưa viết test, cần chủ dự án quyết): gõ thường "2 phòng ngủ" lên thẻ Studio ghi bedrooms 0 -> 2
  (Studio mà 2 phòng ngủ, đo được), thẻ hiện "Phòng ngủ: 2" mà không hỏi mâu thuẫn. Đường vuốt-trả lời thì bỏ qua lặng lẽ.
  Câu hỏi: khi môi giới nói điều trái với thẻ (Studio vs 2PN) thì bot ghi đè, bỏ qua, hay hỏi lại?
- Phát hiện kèm 2: ở lần thử cảnh 7, "hết hợp đồng tháng 12" vuốt-trả lời vào thẻ Studio không có ngày trống:
  bot báo "cập nhật rồi" nhưng thẻ không hiện "Trống từ". Chưa tìm cơ chế (có thể do thẻ có "Tình trạng" đã điền hay
  AI không đọc ra). Thiếu bằng chứng.
- Có người thiết kế không: không với câu báo vô điều kiện; "chỉ điền trường thiếu" thì có (REPLYJOIN 3/11).
- Test (đỏ): test_swipe_reply_that_changes_nothing_does_not_claim_update, test_same_swipe_reply_twice_..., test_plain_text_repeated_...;
  đối chứng xanh: test_control_swipe_that_fills_the_missing_price_still_updates_and_shows_it.
  Test chỉ cấm câu báo cập nhật khi không đổi; không ép câu thay thế phải là gì.

## d. "khách đang thuê tới 15/12" bị coi là nhu cầu tìm nhà  [đã xác minh]
- Cơ chế: parser.py `_RENTER_SEEK_VI` (dòng 1861-1862): `(?:(can|muon|dang|hien|tim|kiem)\s+){1,3}thue` khớp "dang thue"
  trong "khach dang thue toi 15/12". `looks_like_renter_request` (1892) không có điều kiện loại cụm "đang thuê tới/đến <ngày>"
  (chỉ `_is_sale_post` có chú thích về "dang thue"); `intake_verdict` (1916) -> "renter_request"; paste_drafts.intake_route trả "renter_request";
  bot.py:828 gọi send_renter_suggestion. Đo 8 biến thể: chỉ nhóm "đang thuê tới/đến" lỗi (5 câu); "khách thuê tới", "đang có khách tới tháng 12",
  "hết hợp đồng tháng 12" đã đúng (không phải nhu cầu).
- Có người thiết kế không: không. `occupied_until_date` (listing_rules.py:~300) đã coi "đang thuê tới <ngày>" là ngày trống (BF2), bộ phân loại không biết.
- Test: test_occupied_until_phrase_is_not_a_home_search (5/8 biến thể đỏ, 3 xanh làm hồi quy);
  đối chứng xanh: test_control_real_home_search_is_still_a_renter_request (4 câu). Sửa phải ở parser.py (không thuộc tệp TrueNestCC đang sửa).

## e. Tin "Căn còn thiếu" tới 18-32 giây  [đã xác minh: phần lớn là ảo ảnh của công cụ đo; KHÔNG viết test]
- Số đo: trial.jsonl `latency_ms` của lần bấm "lưu tin" -> "Căn còn thiếu" = 1406-2047 ms (đã gồm 2 giây im lặng của công cụ). Không có
  lượt nào 18-32 giây ở bước đó. Con số 24-30 giây là của bước GỬI ẢNH -> thẻ tóm tắt.
- Đối chiếu độc lập: summary_card_listing_links.linked_at (giờ bot gửi thẻ) so với giờ gửi ảnh trong trial.jsonl:
  cảnh 1: 10:46:43.4 -> 10:46:54.4 (11 s); cảnh 2: 10:47:40.1 -> 10:47:46.8 (6,7 s); cảnh 7: 10:53:06.1 -> 10:53:20.6 (14,5 s),
  trong khi công cụ ghi 24-30 s. Khoảng chênh 10-17 s là công cụ (run_trial.py `wait_bot`: thăm dò Telethon + 2 s im lặng + throttle), không phải bot.
- Phần của bot (6,7-14,5 s) là: chờ cố ý 5 giây "COLLECT_WINDOW" (utils.py:424, "5s im lặng rồi mới xử lý", cũng hiện trong câu
  "gửi ảnh trong 5s" của chính bot) + AI đọc 2,7-4,2 s (bot.log) + gõ giả 1,0-1,5 s (feat_intake.py:1513) + tin gợi ý. REPLY_DELAY=0 (config.py:32).
  Là thiết kế (cửa sổ gom ảnh), không phải tàn dư. Có thể đo lại bằng cửa sổ gom, cần chủ dự án quyết nếu muốn rút.
- Chưa kiểm: giờ nhận thật trên điện thoại (cần dấu thời gian Telegram `message.date`; run_trial.py hiện không ghi).
  Đề xuất: ghi `message.date` vào trial.jsonl rồi so với linked_at.

## f. "Anh không chọn nên em giữ bài chờ ảnh" x3 rồi "Em đã bỏ bài cũ nhất"  [đã xác minh; không có lỗi chắc chắn để test]
- Lặp 3 lần = ba bài khác nhau, không phải một bài nhắc ba lần: cảnh 6 tạo 3 câu hỏi "💡 Tin này có vẻ giống tin..." (id 40, 42, 44);
  mỗi câu hẹn giờ 60 giây (feat_intake.py:2124 + `_dup_check_timeout` 2137). Hết hạn thì mỗi bài gửi một câu "⏰ ... không chọn nên em giữ bài chờ ảnh"
  (id 49, 50, 53). Mỗi bài đúng 1 lần (có cờ answered/auto_created chặn lặp). Lỗi thật: ba câu giống hệt nhau, không nói bài nào
  (không tên căn/giá) nên trông như nhắc lặp. Đây là chỉnh nội dung, chưa viết test.
- "Bỏ bài cũ nhất": db/paste_drafts.py:10 `PASTE_DRAFT_MAX = 5`, create_paste_draft xoá bài cũ nhất khi vượt. Thiết kế: chủ dự án quyết
  21/10 (memory project-paste-share-decisions-21-10: "Bài thứ 6 khi đã có 5 bài chờ ảnh: giữ bài mới, xoá bài chờ lâu nhất và báo rõ").
  Trong lần thử, bài chờ tích tụ từ các cảnh 6-7 làm chạm trần 5 ở cảnh TEXTFIRST. Hành vi đúng thiết kế; câu báo hiện ở feat_intake.py:224.
- Câu hỏi cho chủ dự án (không viết test): (1) câu "⏰ không chọn" và "đã bỏ bài cũ nhất" có nên nêu tên bài (loại + đường + giá) để môi giới biết bài nào? 
  (2) bài chỉ-có-chữ do hết hạn 60 giây tự thành bài chờ ảnh có nên tính vào trần 5 hay không, vì lần thử chạm trần chỉ sau vài cảnh?

## Kết quả chạy
`PYTHONUTF8=1 python -m pytest tests/acceptance/trialfix -q -p no:cacheprovider` trên 56d1b51: 9 đỏ, 8 xanh (17 test).
Đỏ: b (1), c (3), d (5). Xanh: đối chứng c (1), d 3 biến thể không lỗi + 4 câu tìm nhà thật.
Tệp TrueNestCC đang sửa (bot.py, db/core.py, db/send_queue.py, locations.py): test không buộc sửa tệp nào trong đó; sửa b ở feat_intake.py,
c ở feat_intake.py + db/listing_supplements.py, d ở parser.py.

## Quyết định chủ dự án 04/11 (popup)
- c2: thẻ có trường đã có giá trị (vd Studio = 0PN) mà tin bổ sung ghi giá trị khác (2 PN) → bot HỎI LẠI kèm 2 nút Đổi / Giữ; không lặng lẽ ghi đè. Áp cho cả vuốt-trả lời và gõ thường khi thẻ mở.
- f1: câu "Anh không chọn nên em giữ bài chờ ảnh" và "Em đã bỏ bài cũ nhất…" phải nêu bài: loại nhà, đường, giá (trường nào có).
- f2: bài tự giữ do hết 60 giây vẫn tính vào trần 5 bài chờ ảnh (giữ như hiện nay).
- Khanh muốn: thử hết các mục còn lại rồi sửa một lần (vòng 2 của Codex gộp c2, f1 và lỗi mới từ run2).
- Ảnh đơn (04/11): chỉ một căn mở/chờ → vào căn đó; ≥2 căn → hỏi "Ảnh này cho căn nào?" nêu từng căn.
- Luật TRÍCH TIN (04/11, gộp TRIALFIX): câu hỏi về tin/ảnh → reply vào tin/ảnh đó; câu về một căn → reply vào thẻ căn; nút chọn căn ghi loại·đường·giá, không "Bài 1"; tin chung không bắt buộc; tin gốc xoá vẫn gửi. Hiện trạng run2: 10/49 tin có nút có trích.

## Vòng 2 (4/11, Sonnet viết test) — test: TrueNestTRF/tests/acceptance/trialfix/test_trialfix2.py (đặc tả ngắn từng mục ở đầu tệp)
Chạy trên 56d1b51: test_trialfix2 = 47 đỏ, 4 xanh (đối chứng: N1 nhánh nút, ảnh đơn một căn, gợi ý tiền thuê "triệu", cọc điền ngay khi vuốt-trả lời). test_trialfix cũ vẫn 9 đỏ / 8 xanh.
- c2 [đã xác minh bằng mô phỏng]: vuốt-trả lời chỉ điền trường thiếu (db/listing_supplements.py:25-31) nên mâu thuẫn bị bỏ qua lặng lẽ; gõ thường ghi đè (feat_intake.py `_continue_confirm_correction` ~2735-2764, `_try_bot_field_update` 1040). Đo: Studio+"2 phòng ngủ" gõ thường bedrooms 0->2; 7,5tr+"12tr cọc 1 tháng" gõ thường price 7,5tr->12tr. Chưa có cơ chế nhận câu "sửa rõ" (grep "nhầm|sửa giá" không ra): phải thêm. Parser đã đọc đúng "sửa giá 8tr", "nhầm, 2PN".
- f1 [đã xác minh]: `_dup_check_timeout` feat_intake.py:2152 và `_kept_notice` :224 là chuỗi cố định, không có tên bài; `create_paste_draft` (db/paste_drafts.py:131-140) xoá bài cũ nhất nhưng chỉ trả bool, không trả bài bị xoá (sửa cần trả hàng bị xoá).
- N1 [đã xác minh một nhánh]: `_finalize_after_confirm` (feat_intake.py:~1960) khi thiếu trường gọi `_ask_missing` rồi KHÔNG gọi `_promote_next_confirming`; nhánh nhiều trường thiếu chuyển form web (`awaiting.web_required_fields`) nên B chỉ hiện khi `handle_web_draft_saved`. Nhánh hỏi từng nút thì B hiện sau câu cuối (đối chứng xanh). Thứ tự chọn: hiện B ngay khi A chuyển form web (A không còn chiếm chat).
- N2 [đã xác minh]: bước chữ gọi `listing_rate_limit_attempt` không album_key (phạt 1), bước ảnh `_complete_kept_photo` feat_intake.py:258 gọi lại với album_key=id bài (phạt 2). Đo: hạn mức 1, chữ+ảnh -> strikes 2. db/listing_rules.py:466-483: ở level 1 vẫn ghép "gửi lại sau 1 giờ". Còn lỗi phụ chưa test: "anh Anh đã gửi đủ..." (lặp xưng hô, listing_rules.py:455 + _address_text). [Chưa có quyết định] bản nháp chưa lưu có tính vào 10 tin/giờ: `count_recent_listings` (db/listings.py:809) đếm mọi dòng tg_listings kể cả draft; ERR1 23/10 không nói; cần Khanh quyết, không test.
- N3 [đã xác minh]: `route_photo` db/paste_drafts.py:195-206 lấy mọi bài có raw_text qua `list_paste_drafts`, kể cả source='duplicate_hold' (hàng chờ câu hỏi trùng). Nút `Bài {i+1}` ở feat_intake.py:856/882/3296/3908.
- N4 [đã xác minh bằng mô phỏng, nằm ở bot.py:1069]: tin "Đang đợi ảnh... trong 5s" gửi lúc nhận chữ, 5 giây sau `_kept_notice` gửi "giữ 3 ngày". bot.py thuộc phiên CONCUR: test không ép vị trí sửa (có thể sửa ở feat_intake bằng cách bỏ/sửa tin sau, hoặc báo để CONCUR).
- Dòng ngày [đã xác minh]: vuốt-trả lời chỉ ghi `available_from` (edit_listing_field), còn thẻ đọc `availability_note` ("from 15/12"; đường gõ thường ghi cả hai, feat_intake.py:5212 cho thấy chỗ dựng). Thẻ dựng ở `_confirm_summary` feat_intake.py:168.
- L1 [đã xác minh bằng AI giả]: `retranslate_posts` (translate.py:405-455) nhánh sửa-tay-tiếng-Việt gọi `translate_post` đưa cả dòng giá "12.000.000đ/tháng" cho AI; lần tạo đầu dùng `build_post` (post_template.py:52 " VND/month", `_fmt_money` :94) nên đúng dạng. Sửa: chèn giá bằng mã (token như số điện thoại ở `_protect_post_phones`).
- N6 [đã xác minh bằng đọc mã]: không có CSS cho `.tn-photo-picker__placeholder` (app2.css:725-726 chỉ định nghĩa nút × absolute right:4px 32px); `moneyHint` (forms.js:165) cố định chữ "triệu" mọi trường, trong khi máy chủ hỏi "nghìn" cho `price_maybe_thousands` (listing_rules.py:545). Chưa kiểm: trường nào thực sự sinh price_maybe_thousands (giả định phí quản lý/điện/nước).
- REPLYLOG: chưa có gì trong repo (không bảng, không hàm). Tên bảng/hàm Codex theo đặc tả đầu tệp test. Chỗ gắn: `handle_summary_card_supplement` (feat_intake.py:184) và `_continue_confirm_correction`; nút bấm gắn ở callback "Đúng rồi" (`_finalize_after_confirm`). [Thiếu bằng chứng] ý nghĩa của "intent": test chỉ đòi chuỗi khác rỗng.
- Mục 11 [quyết định Khanh 4/11]: ảnh đơn một căn -> vào căn đó; >= 2 căn (A mở + B xếp hàng/bài chữ chờ ảnh) -> hỏi "căn/bài nào" với nút nêu căn. Hiện: ảnh đơn đi `_handle_confirm_photo` (feat_intake.py:2781) vào A lặng lẽ, kể cả khi B xếp hàng (đo cả hai ca). Nhánh album đã có `_ask_summary_photo_choice` (:872) nhưng nhãn "Bài 1" và không tính căn xếp hàng; ảnh đơn thì bỏ qua.
- Mục 12 TRÍCH TIN [quyết định Khanh 4/11]: đo trong bot giả đã vá reply_to: trong chat riêng `message.reply_text` không tự trích (PTB: quote mặc định chỉ ở nhóm) nên mọi tin gọi `reply_text` không kèm reply_to_message_id đều không trích; các hàm chính: feat_intake.py:184 (cập nhật), _ask_missing (:2911), _keep_and_tell (:243, chỉ truyền khi có reply_to_message_id; nhánh buffer chữ không truyền), câu hỏi ảnh :856/882/3296/3908. Chưa có allow_sending_without_reply ở đâu. Nếu cần sửa qua bot.py hoặc db/send_queue.py thì báo CONCUR.
- Hạn mức 10 tin/giờ (04/11): chỉ đếm tin ĐÃ LƯU, nháp không tính (count_recent_listings db/listings.py:809). Quyết sau khi Codex r2 đã chạy → đưa vào vòng sau + cần test (Sonnet).
