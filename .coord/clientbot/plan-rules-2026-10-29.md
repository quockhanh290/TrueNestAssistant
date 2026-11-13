# Luật các gói Free / Pro / Max / đợt dùng thử (đo 29/10/2026, main 9ecab7e)

Nhãn: [XM] đã xác minh trong code (có tệp:dòng) · [QĐ] chỉ có trong quyết định · [CK] chưa kiểm hết.
"Đợt thử" = chế độ dùng thử toàn hệ thống do admin bật: mọi môi giới được đối xử như Pro (db/gate.py:94-111), KHÔNG lên Max.

## A. Bảng chính

| # | Tính năng / giới hạn | Free | Pro | Max | Đợt thử (Free thành Pro) | Nguồn | Nhãn |
|---|---|---|---|---|---|---|---|
| 1 | Giá gói | 0 | 99.000đ/tháng | 199.000đ/tháng | không thu | db/brokers.py:198 (TIER_PRICE_VND) | XM |
| 2 | Nâng Pro lên Max | - | - | ngày Pro còn lại đổi theo giá (x99/199) | - | db/brokers.py:244-262 | XM |
| 3 | Số căn đang đăng | không giới hạn; quá 300 căn phải gói Enterprise (áp mọi gói trừ Enterprise) | như Free | như Free | như Free | webapp/api.py:730, db/brokers.py:311-320; QĐ parity #12 | XM |
| 4 | Số căn đăng mỗi giờ | 10 | 20 | 30 | theo Pro: 20 | config.py:17-22; db/listing_rules.py:297 | XM |
| 5 | Số khách | không giới hạn (không thấy trần trong code) | như Free | như Free | như Free | không có hằng số | CK |
| 6 | Ảnh tối thiểu | 3 ảnh, mọi gói | = | = | = | config.py:15 | XM |
| 7 | Bài đăng tiếng Việt + Anh | có | có | có | có | db/listing_rules.py:581 chỉ chặn ko/zh/ru | XM |
| 8 | Bài Hàn/Trung/Nga (AI dịch) | khoá | mở | mở | mở | gate.py:27 (fb_multilang), listing_rules.py:581,670,715 | XM |
| 9 | Tìm kiếm ngôn ngữ tự nhiên (bot) | khoá | mở | mở | mở | bot.py:834 | XM |
| 10 | Khách hợp với căn / tự ghép căn cho khách (auto_match) | thấy nút, bấm báo cần Pro; bot cho chọn tay | mở | mở | mở | feat_clients.py:1784, 2065; webapp/api.py:386,453; QĐ parity #13, b2 "403 Free" | XM |
| 11 | Báo căn mới khớp khách (tin tự gửi) | không | có (công tắc "Lead phù hợp") | có | có | db/listing_match_notice.py:25; QĐ groupb S8 | XM |
| 12 | Gửi căn cho khách (send2client, tối đa 4 căn) | khoá hẳn (không có lượt thử thật) | mở | mở | mở | gate.py:23; db/send_rules.py:10,149,202,309; QĐ parity #3 | XM |
| 13 | Lịch xem nhà: xem danh sách | khoá; riêng người từng dùng đợt thử vẫn xem được | mở | mở | mở | gate.py:23, 268-270; feat_viewings.py:520-527; api_clients_deals.py:574 | XM |
| 14 | Lịch xem nhà: tạo mới | tạo được (QĐ Q10: chỉ khoá xem danh sách) | có | có | có | QĐ pilot-mode 21/10; code tạo lịch không gọi cổng gói | XM (suy từ việc không thấy cổng) |
| 15 | Hoa hồng / ghi deal | khoá; người từng dùng thử vẫn mở được màn | mở | mở | mở, phí sàn ẩn và miễn vĩnh viễn cho deal ghi trong đợt | gate.py:23,146-188,268-270; write_core.py:499; db/deals.py:34 | XM |
| 16 | Phí sàn trên deal | có (nếu deal không được miễn) | có | có | ẩn, miễn | gate.py:170-188 | XM |
| 17 | Mẫu tin nhắn | khai báo Pro nhưng KHÔNG thấy chỗ kiểm gói | = | = | = | gate.py:27; feat_templates.py, webapp/api_templates.py không có kiểm | CK (xem M1) |
| 18 | Gợi ý cập nhật tin cũ (refresh) | khoá | mở | mở | mở | bot.py:1232, feat_stale.py:377,468 | XM |
| 19 | Nhắc / theo dõi khách (followup) | mở | mở | mở | mở | gate.py:24 | XM |
| 20 | Đăng yêu cầu khách lên nhóm (broadcast) | khoá | khoá | mở | KHÔNG mở (đợt thử chỉ tới Pro) | gate.py:25; bot.py:1366-1371; QĐ pilot-mode + plan-conflicts 26/10 | XM |
| 21 | Điều kiện đăng broadcast | cần >= 10 căn đã nộp; chỉ khách gấp/thường; 1 yêu cầu mở/khách; 3/ngày; 10/tuần; cách nhau 6 giờ | - | như trái (chỉ Max đăng được) | - | db/match.py:594-633; config.py:42-44 | XM |
| 22 | Yêu cầu broadcast sống 7 ngày, tối đa 3 người giữ suất | - | - | - | - | db/match.py:541-544 | XM |
| 23 | Trả lời yêu cầu liên môi giới (giữ suất, đề xuất) | 3 lượt thử, tính ở đề xuất đầu; hết lượt thì chặn ngay lúc giữ suất | không giới hạn | không giới hạn | Free không giới hạn | db/trial.py:7-13,118-135; db/match.py:1145,1226-1245; gate.py:118 | XM |
| 24 | Tin báo lead liên môi giới chủ động | chỉ khi còn lượt thử, tin ghi số lượt còn; hết lượt thì không báo | có, không đếm | có | có, không đếm | db/matching.py:605-620; feat_match.py:647-690 | XM |
| 25 | Điều kiện nhận / giữ suất | không nợ phí, không bị cấm 7 ngày, có căn >= 40 điểm | = | = | = | db/match.py:1068-1096 | XM |
| 26 | Người đăng yêu cầu phải có auto_match (Pro) mới có tin báo chủ động | - | - | - | - | feat_match.py:673 | XM |
| 27 | Thống kê chi tiết (analytics) | khoá | khoá | mở | không mở | gate.py:26 | CK (không thấy chỗ kiểm) |
| 28 | Tin tự gửi mỗi ngày | trần 3 tin/ngày (bản tin sáng, giữa ngày, tối) cho mọi gói; nhắc lịch xem và S8 ngoài trần | = | = | = | db/remind_budget.py:7-8; QĐ e2e-gap 25/10, groupb | XM |
| 29 | AI dịch mô tả / AI đọc bài | không thấy giới hạn theo gói; dịch dùng Claude Haiku, chỉ ko/zh/ru bị khoá theo gói | = | = | = | translate.py:38; listing_rules.py:581 | CK |
| 30 | Xuất dữ liệu | không thấy tính năng xuất trong code | - | - | - | không tìm thấy | CK |
| 31 | Thưởng giới thiệu | - | 30 ngày Pro mỗi lượt đủ điều kiện (không cộng dồn) | - | - | db/referral.py:21,335; db/brokers.py set_tier | XM |
| 32 | Admin: duyệt gói / chuyển gói thử / bật tắt đợt thử | /approve; /pilotmode + trang admin web; test-tier chỉ cho chính admin; tắt đợt thử thì mỗi người dùng thử nhận 1 tin | | | | bot.py:1592-1597; gate.py:191-246; brokers.py set_test_tier; webapp/server.py:446-448 | XM |
| 33 | Hết hạn gói về Free; báo hết hạn Pro chỉ trong 2 ngày gần nhất; tạm ngưng báo khi đang đợt thử | - | - | - | - | gate.py:82-91; db/premium.py:8,26 | XM |

Tổng: 33 dòng luật; 5 dòng chưa kiểm hết (5, 17, 27, 29, 30); dòng 14 suy từ việc không thấy cổng.

## B. Mâu thuẫn / lệch giữa code, thẻ gói và quyết định

M1. Mẫu tin nhắn và Thống kê chi tiết: bảng gói ghi Pro/Max nhưng không thấy chỗ nào chặn. [CK]
 - Code: gate.py:26-27 khai báo; không có lời gọi kiểm trong feat_templates / api_templates / màn thống kê. Thẻ Pro quảng cáo "mẫu tin nhắn", thẻ Max quảng cáo "Thống kê chi tiết".
 - Lựa chọn: (a) thêm cổng thật; (b) bỏ khỏi thẻ gói, để miễn phí; (c) cho Free đọc, chỉ khoá tạo/sửa mẫu.
 - Đề xuất: đo bằng test gọi API với tài khoản Free trước, rồi chọn (c) cho mẫu, (a) cho thống kê.

M2. Gửi căn cho khách: có "3 lượt thử" trên giấy nhưng thực tế khoá cứng.
 - Code: trial.py:7 khai báo send2client 3 lượt; api_clients_deals.py:56 báo cho app còn 3 lượt; feat_notify.py:145 nhắn "còn 1/3 lượt"; nhưng send_rules.py:149,202,309 từ chối Free ngay, và không có lời gọi trừ lượt cho send2client (chỉ xbroker_match được trừ ở match.py:1242).
 - Quyết định: parity #3 "bắt buộc Pro"; app-feedback 18/10 "Free 402, không tạo link".
 - Lựa chọn: (a) bỏ hẳn lượt thử gửi khách khỏi code và tin nhắn; (b) cho Free 3 lượt thật; (c) giữ khoá, chỉ đợt thử mở.
 - Đề xuất: (a), vì quyết định hai lần đều là khoá và lượt thử hiện chỉ là chữ trên màn.

M3. Ai nhận lead liên môi giới: "mọi môi giới đủ điều kiện" hay "Pro hoặc Free còn lượt thử".
 - Code: matching.py:605 cho Pro/Max không đếm, Free chỉ khi còn lượt, hết lượt thì không báo. Quyết định 18/10 (RX) cùng ý. Quyết định bot khách thuê 20/10 (Q2) lại nói mọi môi giới không nợ, không cấm, có căn >= 40 điểm, không trừ lượt.
 - Đo: hai chuyện khác tính năng (liên môi giới giữa môi giới với nhau, so với bot khách thuê gửi lead vào nhóm), nên chưa hẳn trái nhau, nhưng cùng chữ "nhận lead" dễ hiểu nhầm.
 - Lựa chọn: (a) giữ hai luật, ghi rõ tên hai luồng; (b) cả hai: Pro/Max không giới hạn, Free 3 lượt chung; (c) bot khách mở mọi môi giới, liên môi giới giữ luật gói.
 - Đề xuất: (a) nếu bot khách không trừ lượt như đã quyết; cần Khanh xác nhận lại ý "mọi môi giới" trong Q2 chỉ áp cho bot khách.

M4. Đăng broadcast cần Max nhưng đợt thử chỉ mở tới Pro, trong khi đợt thử cũng là lúc cần thử liên môi giới.
 - Code: gate.py:25 + bot.py:1366; đợt thử nâng lên "pro" (gate.py:109). Trong đợt thử không ai (trừ Max thật hoặc admin set test-tier) đăng được yêu cầu, nhưng ai cũng nhận/giữ suất. Quyết định plan-conflicts 26/10 giữ Max; thẻ Pro không nêu liên môi giới dù Pro trả lời không giới hạn; thẻ Max ghi "Match liên broker".
 - Lựa chọn: (a) giữ như hiện tại, sửa chữ thẻ: Pro "trả lời yêu cầu không giới hạn", Max "đăng yêu cầu"; (b) cho đợt thử đăng yêu cầu (giữ trần 3/ngày); (c) hạ đăng yêu cầu xuống Pro.
 - Đề xuất: (a) kèm admin cấp Max thử cho 1-2 người; đúng quyết định 26/10, chỉ sửa chữ trên thẻ.

M5. Sau đợt thử, người Free từng dùng thử vẫn mở được màn lịch xem và hoa hồng, kể cả đề nghị ghi deal.
 - Code: gate.py:268-270 trả "được dùng" cho viewings/commission khi readonly=True và pilot_was_used; db/deals.py:34 (offer_deal_after_status) gọi đúng bản readonly nên Free từng thử vẫn được mời ghi deal khi căn chuyển Đã thuê. Quyết định 21/10: "phần cần Pro chỉ còn xem, không tạo mới".
 - Lựa chọn: (a) tách cổng "xem" và cổng "tạo", đề nghị ghi deal dùng cổng tạo; (b) giữ vì ghi deal là cái môi giới cần để trả phí; (c) khoá cả xem.
 - Đề xuất: (a). [tệp:dòng đã xác minh; hành vi cuối chưa chạy thử]

M6. Thẻ gói Free nói "không giới hạn số tin" nhưng có trần theo giờ và trần 300 căn.
 - Code: config.py:17 (10/20/30/50 căn mỗi giờ), brokers.py:311 (> 300 căn bắt Enterprise, không có giá, không có thẻ). Quyết định parity #12 giữ chữ "không giới hạn" và giữ trần giờ.
 - Lựa chọn: (a) thêm dòng "10 tin/giờ" trên thẻ; (b) giữ nguyên chữ; (c) tăng trần giờ cho Free.
 - Đề xuất: (b), thêm một câu thông báo khi chạm trần; nói riêng Enterprise khi có người gần 300 căn.

M7. Chữ cũ / mã thừa, không đổi hành vi: gate.py:118-121 (Free không giới hạn trong đợt thử) trùng ý effective_tier đã nâng lên Pro; webapp/api.py:1290 ghi "3 free → Max" nhưng đúng là Pro; thư mục lồng TrueNestAssistant/ còn FREE_LISTING_LIMIT=20 mã chết. Đề xuất: dọn khi đụng, không cần quyết định.

Số mâu thuẫn cần quyết: 6 (M1-M6); M7 chỉ là dọn.
