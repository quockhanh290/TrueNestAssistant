# SALEFIX — sửa lỗi thử Telegram thật bot khách (04/11/2026)
Nguồn: .coord/clientbot/tgtrial-renter/report-2026-11-04.md + run2/notes.md. Quyết định: memory project-salefix-decisions-04-11.
Luật: CLAUDE.md repo (A1–A7, B8–B16), D:\TrueNest\codex_rules.md, bot = web một hàm chung. Mỗi mục: tìm nguyên nhân gốc trước, ghi tệp:dòng vào báo cáo.

## Nhóm A — nặng
A1. Trang trắng khi tunnel trả 502 cho một tệp tĩnh: lớp nạp v2 thử lại tệp lỗi 2 lần (cách 500 ms, 1500 ms); vẫn lỗi thì hiện màn lỗi mạng có nút Thử lại (tải lại trang). Không bao giờ để trang trắng.
A2. Ngôn ngữ trang: mọi trang của khách (/offers, /schedule, /contacts, /request, /debrief) theo renter_requests.language của yêu cầu, giống tin bot; trang môi giới (/pick, /xbroker) luôn tiếng Việt. Không đọc language_code của Telegram cho các trang này. /cancel và mọi tin bot khách khi không có nháp/yêu cầu: dùng ngôn ngữ khách đã chọn gần nhất (nếu có).
A3. Ảnh Telegram không tới khách: căn có ảnh gửi qua bot môi giới hiện "Chưa có ảnh" ở /offers (và "Ảnh Telegram chưa có URL web" ở form môi giới). Khách phải thấy ảnh. Tìm cách ảnh Telegram được phục vụ cho web (đường proxy có kiểm quyền, hoặc tải về lưu như ảnh web) — nêu phương án trong báo cáo trước khi làm nếu cần đổi lưu trữ.
A4. Tên căn: /pick và /contacts hiện "Căn đã chọn" thay vì tên căn (ví dụ "Căn hộ 2PN Sơn Trà") — dùng cùng hàm tên căn như /offers.

## Nhóm B — vừa
B1. Gõ nhu cầu mới khi đã có nhu cầu mở: bot nói rõ "Bạn đang có một nhu cầu mở; muốn tìm khác thì đóng nhu cầu này trước" kèm nút Đóng nhu cầu, thay vì chỉ lặp tóm tắt.
B2. Xác nhận đóng nhu cầu: nếu có lịch xem đã chốt chưa tới giờ, câu hỏi nêu rõ lịch đó sẽ bị huỷ (giờ + môi giới).
B3. Câu hỏi tự do không phải nhu cầu (ví dụ hỏi giá thị trường): trả một câu ngắn "mình chưa trả lời được câu hỏi này" + nhắc các việc bot làm được; không chỉ lặp tóm tắt. (Không dựng hỏi đáp thị trường — 0.7 ngoài phạm vi.)
B4. Sau khi lịch đã chốt: nút trong tin chốt lịch đổi thành mở xem lịch (không phải "Bạn rảnh lúc nào?"); /offers không hiện "Đặt lịch xem" cho căn đã chốt; /schedule không cho gửi lại giờ cho môi giới đã chốt.
B5. Nút "Dùng số Telegram" ở /schedule không bấm được — tìm nguyên nhân, sửa hoặc ẩn khi không dùng được.
B6. Nút khu vực lúc tạo nhu cầu: khu đã chọn hiện dấu ✓ (sửa tin tại chỗ).
B7. "dọn vào giữa tháng 11" → ngày vào 15/11 (đầu tháng = 1, cuối tháng = ngày cuối) ở bộ đọc nhu cầu khách.

## Nhóm C — nhẹ
C1. Token bot lộ trong logs/renter_bot.log (httpx in URL): hạ log httpx xuống WARNING ở cả renter_bot và bot môi giới; không in token ở đâu.
C2. Trang khách gọi /api/profile (401) — bỏ lời gọi thừa trên trang khách.
C3. "1 homes from 1 brokers" — số ít/số nhiều đúng ở 5 ngôn ngữ.
C4. Form sửa căn của môi giới: hai lần "Lưu thay đổi" trả 400 không rõ lý do (04/11 06:37 và 06:39 Calgary, tg:9bfa8e4636f0) — đọc log/mã tìm lý do; nếu là lỗi kiểm dữ liệu thì form phải hiện lý do, không im lặng.

## Kiểm
Test chấp nhận do Opus viết trước (tests/acceptance/salefix/). Thử lại trên Telegram thật bằng .coord/clientbot/tgtrial-renter/tg.py, web.py.
