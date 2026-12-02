# Landing v5 — "máy bay giấy": một luồng trọn từ môi giới gửi 3 căn tới chốt giao dịch

Khanh duyệt 01/12/2026: tệp landing riêng (bản v4 giữ nguyên, mốc 7666f3d5 / eff798bb), gửi **3 căn**, điện thoại
khách dùng **Telegram**, kết thúc theo đúng code (khách /s/ không được Ember hỏi ưng/không ưng, không chấm sao),
nhưng không dừng hẫng ở câu hỏi kết quả: chạy tới chốt + ghi hoa hồng.

Mọi chữ của bot/mini app lấy từ hàm thật (src/v5_real.json do real_text_v5.py sinh). Chữ do người gõ (khách nhắn
môi giới, môi giới gõ số tiền) là lời nhân vật, ghi rõ trong bảng dưới.

| # | Máy | Màn | Nguồn chữ |
|---|-----|-----|-----------|
| 1 | MG (mini app) | Căn hợp với khách Emma Wilson: bấm "Chọn 3 căn hợp nhất" → 3 dòng tick → nút đáy "Gửi 3 căn cho Emma Wilson" | webapp/static/v3/pages-matches.js:162,234 |
| 2 | MG (mini app) | Xem lại: Gửi cho (Emma) · 3 căn sẽ gửi · Mẫu tin · Ngôn ngữ (English) → nút đáy "Gửi cho Emma Wilson" | pages-post3.js:204-310 |
| 3 | MG (Telegram) | Hộp chọn cuộc trò chuyện của Telegram → chọn Emma Wilson | shareMessage (Telegram vẽ) |
| ✈ | — | Cả điện thoại gấp thành máy bay giấy, bay một vòng, mở ra thành điện thoại của Emma | — |
| 4 | Khách (Telegram) | Chat với môi giới: tin ảnh + chú thích "title · giá" + nút "Mở căn" (via @bot) | webapp/api.py:1395 prepare_share |
| 5 | Khách (/s/) | Danh sách "3 homes selected for you" | webapp/share.py:1473, share_text.py |
| 6 | Khách (/s/) | "Compare 3 homes" — bảng so sánh | share.py:952 _compare_table |
| 7 | Khách (/s/) | Chi tiết Coral Bay → form "Book a viewing" (Tomorrow · Morning · tên · SĐT · Telegram) → "Send request →" | share.py:744-823 |
| 8 | Khách (/s/) | "Request sent" — The agent will contact you to confirm… | share.py:807-812 |
| ✈ | — | Máy bay về lại điện thoại môi giới | — |
| 9 | MG (Daisy) | Tin báo khách đặt lịch + Xác nhận / Đổi giờ / Từ chối → chạm Xác nhận → tin đã xác nhận | reminders/feat_notify.py notify_new_booking; feat_viewings._vw_card_action |
| 10 | MG (Daisy) | "⏰ … còn 30 phút nữa là lịch xem nhà" | feat_remind_viewings.py:45-79 |
| 11 | MG (Daisy) | "💬 Sáng nay anh dẫn Emma Wilson đi xem … Khách phản ứng thế nào ạ?" → "👍 Khách thích" → "Đã ghi: Khách thích ✓" | feat_remind_viewings.py:86-93,243-251; feat_viewings.vw_liked |
| ✈ | — | (ngắn) tin của Emma bay sang: "I'll take Coral Bay! When can I sign?" — LỜI KHÁCH | nhân vật |
| 12 | MG (Daisy) | (chú thích: anh đổi trạng thái sang Đã kí HĐ; bộ chọn trạng thái không vẽ) → "🎉 Chúc mừng anh! Khách Emma Wilson đã kí HĐ căn … Hoa hồng giao dịch này bao nhiêu ạ?" | feat_deals.prompt_commission_for_client:749 |
| 13 | MG (Daisy) | MG gõ số tiền (LỜI MG) → tin đã ghi giao dịch | feat_deals (luồng adding_deal) |
| 14 | — | Kết ở tin "Đã lưu giao dịch … hoa hồng 12,5tr 🎉" + chú thích trọn vòng (màn Hoa hồng mini app CHƯA dựng) | — |

Chưa có trong code, KHÔNG dựng như thật: nhắc lịch cho khách /s/, Ember hỏi ưng/không ưng cho khách /s/, chấm sao
cho khách /s/ (chỉ khách Ember có — renter/broker_review.py).

Ghi chú khi dựng (01/12):
- Tin khách nhận khi gửi qua Telegram (prepare_share) chỉ có ảnh căn đầu + chú thích tiếng Việt "Căn cho Emma Wilson · 12,5tr" + nút "Mở căn", kể cả khi chọn English; lời nhắn tiếng Anh ở màn Xem lại KHÔNG đi kèm tin này. Landing vẽ đúng như vậy.
- SĐT khách gõ ở form /s/ = số trong hồ sơ Emma (0900000201) để tin báo, xác nhận, nhắc 30 phút cùng một số.
- Hộp chọn chat do Telegram vẽ: chữ là minh hoạ, không phải chữ của app.
