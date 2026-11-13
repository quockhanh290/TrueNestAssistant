# Thử máy thật luồng khách thuê, run5 (06/11 07:42-08:00 VN = 05/11 17:42-18:00 Calgary), main 7c1f014 (giữa chừng main đã sang c84da1b, bot khách khởi động lại 07:56 VN)
Tài khoản thử 9119079238 (thuộc danh sách không giới hạn). Nhu cầu mới: rr:9860e276b299 (2PN Sơn Trà ≤15tr), rr:ed4703d9d47d (studio Hải Châu ≤8tr). Lịch vw:6012ee70df05 07/11 09:00 VN.

| # | Mục | Kết quả | Bằng chứng |
|---|-----|---------|-----------|
| 1 | SALEFIX A | ĐẠT | /offers, /contacts, /schedule, /pick (môi giới) đều tiếng Việt dù tài khoản Telegram là en; tên căn "Căn hộ 2PN Sơn Trà"; ảnh căn hiện (offers.png); không trang trắng. Trang hỏi sau xem: CHƯA THỬ ĐƯỢC (chưa tới giờ) |
| 2 | S9 | LỆCH một phần | Chỉ thử nhánh "Không xem được" trên tin #209 (cũ): bấm "Mình bận" -> "Cảm ơn bạn, mình đã ghi lại buổi xem này", renter_debrief ghi not_viewed/renter_busy, môi giới nhận #345 "Khách — đã xem 1 căn của anh lúc 09:00 05/11: Căn hộ 2PN Sơn Trà: Không xem được". Nhánh "Ưng" -> tin kết: CHƯA THỬ ĐƯỢC (cần buổi xem mới qua giờ, hỏi lúc 10:00 VN 07/11). Lệch chữ: tóm tắt ghi "đã xem" cho căn không xem được; tên "Khách —" khi khách không tên |
| 3 | UNLIMITED | ĐẠT | Nhu cầu 1 còn mở, gửi nhu cầu 2 -> xác nhận -> lưu; /my (#338, #339) liệt kê cả hai |
| 4 | S8 | LỆCH một phần | Dòng "Câu nên hỏi & lưu ý trước khi xem ›" có ở /schedule; mở ra 7 câu đánh số + 4 dòng ✅ (s8_questions.png). Tin 20:00 và 30 phút: CHƯA THỬ ĐƯỢC, chưa xếp trong renter_notice_log: plan chỉ tạo khi tới hạn: prep_evening hạn 06/11 20:00 VN (= 06:00 Calgary 06/11), prep_soon hạn 07/11 08:30 VN (= 18:30 Calgary 06/11) |

## Lỗi mới đã xác minh
A. (nghiêm trọng) Hàng gửi tin khách (renter_tick, 30 giây/lần) lỗi "database is locked" ở db/renter.py:192 (migrate UPDATE unlimited_exempt) từ 00:44 UTC (07:44 VN) tới lúc đo 00:59 UTC: 31 lần trong logs/renter_bot.log, không dừng sau khi bot khởi động lại. Hậu quả đo được: tin notice:booked rmq:11ef352c2a78 tạo 07:52:42 VN, sau 7+ phút sent_at vẫn rỗng (lần 04/11 chỉ ~1 phút). Mọi tin S8/S9 sẽ kẹt nếu lỗi còn. Nguyên nhân chưa xác minh; trùng thời điểm hai lượt pytest -n 12 và -n 8 của phiên khác chạy trong cùng cây (bắt đầu 17:46 và 17:52 Calgary), chưa chứng minh chúng khoá DB thật. Cần điều tra: tiến trình nào giữ khoá ghi, và vì sao migrate chạy UPDATE ghi mỗi 30 giây.
B. Ngày "20/11" vẫn không được đọc: cả hai nhu cầu ra "ngày vào —" (lỗi 6 cũ còn).
C. Trang /schedule dòng buổi đã chốt chỉ ghi Kevin / SĐT / 09:00, không có ngày và tên căn (chưa chắc là lỗi, ghi để xét).
D. Console có 401 /api/profile ở mọi trang khách (không ảnh hưởng nhìn thấy).
E. Một phiên khác đang dùng cùng tài khoản thử với bot môi giới cùng lúc (tin 00:44-00:45 UTC: dán tin + ảnh + tóm tắt tg:4ec2822b961a); không phải của tôi, không đụng.

## Dữ liệu thử cần dọn
rr:9860e276b299 (mở, có lịch chốt vw:6012ee70df05 07/11 09:00 VN: giữ nếu muốn thử S8/S9 tự nhiên, sẽ sinh tin 20:00, 08:30 và hỏi sau xem 10:00 VN 07/11), rr:ed4703d9d47d (mở), match mr:cb7f0433eee3, renter_availability của rr:9860, căn tg:9bfa8e4636f0 (cũ), debrief rr:640641c4072a/vw:aaf9ece4ed16. Chưa dọn gì (không ghi DB).
Tệp: run5/*.png, run5/web2s.py (bản web2 mở thẳng /schedule).
