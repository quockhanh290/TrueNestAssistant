# Soát dịch ngược bản en, câu chữ khách thuê (11/11/2026, main eb8c9ee). Sonnet, chỉ đọc.

## 1. Số khoá
| Nơi khai | Khoá | Có bản en |
|---|---|---|
| renter_text.py (bot khách + mini app khách: edit, offers, schedule/pick, contacts, debrief, prep, hub, kho, profile, booked, followup, deal_check) | 544 | 544 |
| webapp/share_text.py (trang /s/) | 166 | 166 |
| offtopic_text.py (offtopic, others_data, budget_check, phone_typed) | 4 | 4 |
| ai_budget_text.py renter_cap (khách thấy) | 1 | 1 |
| Tổng | 715 | 715 |
Cả 5 ngôn ngữ đủ khoá, không thiếu ô nào.

## 2. Phủ cũ và mới
- Không tìm thấy tệp "60 ô TEXTFIX2" dạng bảng. Dựng lại bằng git: khoá đổi ở 99da65c (TEXTFIX2, 31 khoá chạm), 06411ef (TEXTFIX3, 17), 9b63a87 (TEXTFIX, 16), cộng review 06/11 (.coord/clientbot/backtrans-0611/review.md, 52 khoá, khoá lấy từ diff faa6b05 + 3511945 + f416ddf = 53). Hợp: 86 khoá renter_text đã soát chắc chắn (xác minh qua git).
- CB3 (.coord/clientbot/cb3-backtrans/review.md, 47 khoá): diff 55b422d cho 72 khoá, hơn 47 nên không biết chính xác 47 khoá nào. Gán nhãn "có thể đã soát" 72 khoá (dấu * khi đọc); lượt này vẫn đọc lại cả 72.
- Soát mới lượt này: 458 khoá renter_text (trong đó 72 nghi đã soát CB3) + 166 share_text + 4 offtopic + 1 renter_cap = 629 khoá (557 nếu bỏ 72 CB3). Mỗi khoá đọc vi + en.
- Chưa soát: 0 khoá en nào còn chưa đọc, trừ 86 khoá đã soát cũ. Chưa soát nghĩa ru/zh/ko (đúng phạm vi).
- Máy kiểm ru/ko/zh/vi: chỗ trống {x} và [[you]] khớp en ở cả 544 khoá renter_text (0 lệch) và 166 khoá share_text (1 lệch có chủ ý: ru market_based_on dùng {noun} để chia số nhiều). Số cố định (3 yêu cầu/7 ngày, 30 phút, 500 ký tự, 2 phút...) khớp giữa các ngôn ngữ (zh viết bằng chữ số Hán, ko dính chữ, kiểm tay thấy khớp).
- Số nhiều ru: các khoá ghép đếm đều đã qua "объектов: {n}" hoặc hàm riêng (offer_block_meta, notice_proposals_text, pick_title_text); prep_evening_many dùng "просмотра(-ов)" (chấp nhận được). Không thấy ru sai số nhiều. zh/ko không có số nhiều, dùng lượng từ đúng.

## 3. Bảng LỆCH (en)
Nhãn: NẶNG = thiếu ý/sai nghĩa; VỪA = số nhiều, từ sai; NHẸ = giọng.

| Khoá | vi | en hiện | en đề xuất | Lý do |
|---|---|---|---|---|
| contacts_empty_body (NẶNG) | Môi giới chỉ thấy liên hệ sau khi chốt giờ xem nhà với bạn. Khi có, tên và thời điểm hiện ở đây. | A broker sees it only after confirming a viewing time with you. | A broker sees your contact only after confirming a viewing time with you. Once that happens, their name and the time will show here. | Thiếu cả câu 2; "it" không có danh từ đứng trước (đứng sau tiêu đề "Nobody has your number yet"). |
| hub_today_keep_sub (NẶNG) | Chọn căn muốn giữ sau khi đóng yêu cầu | Choose what to keep after your request | Choose which homes to keep after your request closes | Câu cụt, thiếu động từ "closes". |
| debrief_hint_autoclose (NẶNG) | Tự đóng sau 2 phút nếu bạn không chạm. Ghi chú của bạn không gửi cho môi giới. | Closes by itself in 2 minutes. Your note is not sent to the broker. | Closes automatically after 2 minutes if you don't tap anything. Your note is not sent to the broker. | Thiếu điều kiện "nếu không chạm"; ko đã có, en/vi lệch nhau. |
| Họ khoá có {n} + danh từ số nhiều (NẶNG, cả họ): contacts_homes_n, hub_today_viewing_sub, booked_waiting_line, schedule_send_count, offer_filter_apply, offer_skipped_count, btn_schedule_n, offer_block_meta, schedule_summary, pick_available_count, debrief_done_count, notice_proposals, edit_edits_left, edit_days_left, my_request, profile_viewings_sub | {n} căn / ... | "{n} homes", "View {n} homes", "Send {n} free hours", "{left} edits left", "{days} days left", "Skipped {n} homes", "{n} times available", "Answered all {n} homes" | Cần dạng số ít khi n=1 ("1 home", "1 edit left", "1 day left"...). Cách an toàn không cần thêm khoá: viết lại thành dạng không kèm số nhiều ("Homes: {n}", "Edits left: {left}", "Days left: {days}", "Skipped: {n}", "Times available: {n}") hoặc thêm khoá _one như kho_btn_ask_one | Đo trong code: chỉ kho_btn_ask (pages-kho.js:179 chọn kho_btn_ask_one khi n===1), offer_block_meta/pick_title/notice_proposals (chỉ ru) có chia số; pages-offers.js:46,110,221, pages-booked.js:98, pages-contacts.js:49, pages-debrief.js:168 đổ thẳng {n} vào câu en. Đã từng sửa kho_sort vì cùng lỗi ("1 homes"). |
| booked_waiting_line / schedule_send_count / booked_empty_body / booked_go_schedule (VỪA) | {homes} căn · đã gửi {n} khung rảnh / Gửi {n} khung rảnh / Chọn giờ rảnh để môi giới chốt một giờ. / Chọn giờ rảnh | {homes} homes · {n} free hours sent / Send {n} free hours / Choose free hours so a broker can fix a time. / Choose free hours | {homes} homes · {n} time slots sent / Send {n} time slots / Pick the times you're free so a broker can confirm one. / Choose your free times | "free hours" nghe như giờ miễn phí; "fix a time" không tự nhiên với người bản ngữ; "khung" là slot, không phải "hour". |
| contacts_phone_note (VỪA) | Số điện thoại {phone} · mở khi môi giới chốt giờ | Contact {phone} · revealed when a broker confirms a time | Phone {phone} · shared when a broker confirms a time | vi nói số điện thoại, en nói "Contact" chung chung; "revealed" lạnh. |
| debrief_verdict_may_close (VỪA) | Có thể chốt | Could close | Might take it | "Could close" mơ hồ (đóng cái gì?), không ai nói vậy khi nhận xét căn thuê. |
| share_text.move_in (VỪA) | Ngày vào ở | Available from | Move-in date | "Available from" là ngày trống của căn, không phải ngày khách vào ở. Cùng trang đã có availability_dated = "Available from {date}", nên 2 nhãn trùng nghĩa. |
| offer_cheaper (NHẸ) | Có môi giới đang đăng giá thấp hơn {gap}; bạn có thể thương lượng. | Another broker has a price {gap} lower; you can negotiate. | Another broker lists it {gap} cheaper; you can negotiate. | Tự nhiên hơn. |
| offer_cheaper_short (NHẸ) | Thương lượng giảm {gap} | Negotiate by {gap} | Negotiate {gap} off | "Negotiate by" mơ hồ. |
| offer_row_negotiate (NHẸ) | Thương lượng | Negotiation | Negotiable | Nhãn hàng của bảng, ý "có thương lượng được". |
| edit_property_commercial (NHẸ) | Mặt bằng | Commercial | Commercial space | Một từ tính từ đứng một mình. |
| debrief_tag_damp (NHẸ) | Mùi/ẩm | Damp/smell | Damp or musty smell | Tự nhiên hơn. |
| offer_intent_saved (NHẸ) | ...xác nhận số điện thoại để mở liên hệ; môi giới chưa nhận được thông báo nào. | ...confirm a phone number to open contact; brokers have not been notified. | ...confirm your phone number to share your contact; no broker has been notified yet. | "open contact" gượng. |
| schedule_telegram_account (NHẸ) | Sẽ dùng liên hệ {name} từ tài khoản Telegram. | The Telegram account contact {name} will be used. | We'll use {name} from your Telegram account. | Gượng, dạng bị động dài. |
| notice_slots_gone (NHẸ) | Các giờ rảnh đã quá gần; vui lòng chọn giờ mới. | Your available times are now too close; please choose new times. | Your selected times are now too soon to book; please pick new ones. | "too close" thiếu nghĩa thời gian. |
| prep_evening_item (NHẸ) | môi giới {broker} | agent {broker} | broker {broker} | Cả bot dùng "broker", chỗ này đổi thành "agent" (prep_questions_head cũng "landlord or agent"). Chọn một từ. Trang /s/ cũng dùng "agent": cần thống nhất toàn bộ. |
| profile_pets (NHẸ) | Có thú cưng | Pets | Has pets | Mất nghĩa "có", nếu là nhãn trạng thái. Xem lại chỗ dùng. |
| contacts_session_body (NHẸ) | Đóng rồi mở lại từ bot để xem danh sách. | Close and reopen from the bot. | Close this page and reopen it from the bot to see the list. | Thiếu mục đích, thiếu tân ngữ. |
| renter_cap (NHẸ) | Tới 0:00 mình dùng bộ đọc tiêu chuẩn | Until 0:00 (Vietnam time) | Until midnight (Vietnam time) | "0:00" với người nước ngoài; nên ghi "midnight". |
| (thuật ngữ) hub_row_kho "TrueNest stock", hub_today_kho_sub "Browse the TrueNest stock" (NẰM NGOÀI nghĩa) | Kho TrueNest | TrueNest stock | TrueNest homes / More homes | "stock" nghĩa kho hàng/cổ phiếu, người thuê nhà ít hiểu; cần quyết thuật ngữ (cả kho_* đã soát vòng trước nhưng giữ "stock"). Là đề xuất, chủ dự án quyết. |
| (thuật ngữ) offer_* "proposals" và "offers" lẫn nhau | đề xuất | "Compare proposals", "Filter offers", "Best match first" | chọn một từ ("proposals") cho mọi chỗ | offer_filter_title/offer_filter_* dùng "offers", còn lại "proposals". |

## 4. Lỗi vi, tình cờ thấy (không thuộc phạm vi, chỉ ghi)
- debrief_note_or_request_ask vi: "...yêu cầu thuê mới. bạn muốn lưu..." viết thường sau dấu chấm. Sửa "Bạn".

## 5. Chưa kiểm
- Chưa chạy thật màn hình có nơi nào dùng cụm "free hours"/"stock" ngoài chuỗi; chưa kiểm xem nút nào thực sự hiện với n=1 (cần ca thử).
- Chưa soát nghĩa ru/zh/ko (đúng giao ước), chỉ placeholders và số nhiều.
- 72 khoá CB3 chỉ đoán là đã soát, nên đã đọc lại nhưng không gắn riêng.
