# Thử máy thật luồng khách thuê, run6 (06/11 08:33-08:56 Calgary = 22:33-22:56 VN), main 4ab7fc4 (có f416ddf)
Tài khoản thử 9119079238 hai vai. Công cụ: tg.py, run6/web3.py (web2 + mở thẳng http://127.0.0.1:8080 + đổi đường dẫn bằng biến SWAP), run6/r.sh (thử lại khi phiên telethon bị khoá).
Dữ liệu tạo: nhu cầu rr:85c4db72815d (2PN Sơn Trà <=16tr, vào ở 20/11), match mr:89d80bbaf21a, căn dùng lại tg:9bfa8e4636f0 (cũ), phản hồi mresp:84d226de73c6 (renter_asked=1), lịch vw:9461f55f608d (13:00 07/11, đã huỷ khi đóng nhu cầu), client cli:316fa6cf8ec5 (dùng chung với run5).

## Tách riêng: lỗi hạ tầng
- Tunnel trycloudflare cũ (electronic-vault-effort-october) KHÔNG còn: DNS NXDOMAIN, không có tiến trình cloudflared. Nút web_app trong tin Telegram trỏ vào tên đó nên người dùng thật không mở được mini app. Không tính lỗi app. Tôi mở thẳng webapp 8080 với initData thật.
- Phiên telethon bị khoá "database is locked" vài lần do phiên khác chạy cùng tài khoản (RID50 gửi bài vào @truenest_bot suốt); đã thêm thử lại.

## 1. SALEFIX B+C (lỗi run5 A-E và B1-B9, C2-C4)
- B7 ngày "20/11": ĐẠT. Tin xác nhận ghi "ngày vào 2026-11-20" (chữ ISO, hơi thô), form sửa hiện "20/11/2026" (run6/req.png, tin #1513).
- B9 dòng buổi đã chốt có ngày và tên căn: CHƯA THỬ riêng (trang /contacts, /schedule sau chốt không mở lại); trang /pick môi giới hiện tên căn "Căn hộ 2PN Sơn Trà · 2 PN · 70 m² · 12tr" (pick1.png): ĐẠT.
- B2 đóng nhu cầu còn lịch hỏi trước: ĐẠT. #1617 "Lịch xem đã chốt sau đây cũng sẽ bị hủy: 13:00 07/11 · Kevin" + [Đồng ý đóng][Giữ lại]; đồng ý -> "Nhu cầu thuê đã được đóng".
- B1 /my nhu cầu mở có nút Đóng + So sánh + "Ai đã nhận liên hệ": ĐẠT (#1617, #1618).
- C2 trang khách không gọi /api/profile: LỖI. Còn 401 /api/profile trên /kho, /schedule, /offers (console, mọi lần chạy). Không ảnh hưởng nhìn thấy.
- A "database is locked" ở hàng gửi tin: renter_tick 30 giây chạy "executed successfully" lúc 15:39 UTC; không thấy lỗi mới trong đoạn đo, nhưng KHÔNG đo kỹ log. Tin "Lịch xem đã được chốt" cho khách chưa thấy trong #1513.. sau ~3 phút khi tôi dump (CHƯA XÁC MINH, có thể do hàng chờ).
- B3, B4, B5, B6, B8, C3, C4: CHƯA THỬ (hết lượt công cụ).

## 2. S5/S12
- Khách được hỏi giữ căn nào sau buổi xem (/v2/kept, tin hỏi sau xem): CHƯA THỬ. Cần buổi xem đã qua giờ; buổi duy nhất của tôi ở 07/11. Căn không ưng ngoài danh sách giữ: CHƯA THỬ.
- Đóng nhu cầu, môi giới mất số: CHƯA CHỨNG MINH được. Sau đóng rr:85c4: intent -> cancelled (cancelled_by renter, slot_at NULL), vw:9461f55f608d cancelled, nhu cầu closed (ended_at có), nhưng client cli:316fa6cf8ec5 VẪN giữ phone 0900000000. Nguyên nhân theo mã (db/renter_ended.py _card_still_backed): thẻ còn được lịch booked của rr:9860e276b299 (run5) đỡ, nên không gỡ số. Đây là đúng luật nhưng phép thử bị lẫn vì tôi dùng cùng số 0900000000 -> cùng thẻ. Cần thử lại với số khác. Không có tin "renter_request_ended" (đúng: chưa có buổi đã diễn ra).
- vw:6012ee70df05 và rr:9860e276b299 còn nguyên (scheduled / chosen).

## 3. Trang kho
- Mở kho hợp nhu cầu: ĐẠT. /v2/kho/rr:85c4db72815d: "1 căn · giá thấp trước, giá thấp nhất mỗi căn", Căn hộ 2PN Sơn Trà 2PN · 70 m² · từ 12 triệu/tháng (kho1.png).
- Đổi danh sách/lưới: ĐẠT (nút data-kho-view-toggle; kho_grid.png đổi bố cục).
- "Xin xem": ĐẠT. Tích căn, nút đáy "Xin xem 1 căn" -> tạo mresp:84d226de73c6 (renter_asked=1, slot_expires_at NULL), chuyển sang /offers (kho3.png). Chưa đặt lịch thì môi giới chưa nhận gì (đúng thiết kế: ask chỉ tạo phản hồi + shortlist). Sau khi khách gửi lịch rảnh (sch3.png) môi giới nhận #1605 "Khách đã chọn 1 căn của anh..." + nút Chọn giờ xem -> ĐẠT. Môi giới chốt 13:00 qua /pick -> intent booked, contact_released_at có.
- Không chiếm 5 chỗ môi giới: ĐẠT một phần. Bằng chứng: hàng renter_asked=1 và không có slot_expires_at; không có hàng match_notifications/slot cho mr này. Chưa thử 6 lần xin trên 6 môi giới (kho chỉ có 1 căn).
- Dòng giá khu vực: ĐẠT ở bot và trang offers: "Chưa đủ dữ liệu giá khu này." (#1513 xác nhận + lưu; thẻ trang offers "12 triệu · i Chưa đủ dữ liệu giá khu này"). LỆCH: thẻ trang kho không có dòng giá khu vực (chỉ trong tin bot 2 giờ); commit ghi "trên thẻ" — xét lại nếu chủ ý hiện trên kho.

## Lỗi/điểm lệch mới
1. Không dùng được mini app vì tunnel chết (ngoài app).
2. 401 /api/profile còn trên trang khách (C2 chưa hết).
3. Chữ "ngày vào 2026-11-20" kiểu ISO trong tin xác nhận.
4. Lead từ nhu cầu mới không tới môi giới sau 8+ phút (match_notifications trống); BOARD_CHANNEL_ID chưa cấu hình ghi log nhưng đây là bảng kênh; tôi đi đường kho + lịch nên không chặn.
## Dọn sau
rr:85c4db72815d (đã đóng), mr:89d80bbaf21a (open), mresp:84d226de73c6, renter_shortlist của rr:85c4, vw:9461f55f608d (cancelled), tin nháp RID50 của phiên khác không phải của tôi. Số lượt công cụ: ~52/60.
