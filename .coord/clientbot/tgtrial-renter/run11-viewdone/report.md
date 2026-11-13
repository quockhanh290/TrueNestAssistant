# Run11 VIEWDONE + S9ONE (07/11/2026 ~09:22-09:45 Calgary = 23:22-23:45 VN), prod f66b985, tài khoản 9119079238
Công cụ: tg.py, run10-data/web10.py (SWAP đổi đường dẫn), DB chỉ đọc. Ảnh 390px: run11-viewdone/a_*.png. Không ghi DB, không đụng cổng/cloudflared/bot.

## A. VIEWDONE trên dữ liệu có sẵn (4 buổi; không có buổi nào "qua giờ + chưa trả lời")
| buổi | nhãn đúng | thẻ khách web | thẻ khách bot | /viewings bot | /viewings web | Hôm nay bot+web | trang liên hệ (rr) |
|---|---|---|---|---|---|---|---|
| vw:6012ee70df05 (Ưng) | Đã xem | Đã xem, Căn đã xem 1: ĐẠT | không hiện lịch, "Đã gửi/xem 1 tin" khớp web: ĐẠT | "Đã xem": ĐẠT | **LỆCH** (dưới) | không có: ĐẠT | rr:9860 "Đã xem": ĐẠT |
| vw:aaf9ece4ed16 (trả lời Không xem được) | Đã qua giờ hẹn | Đã qua giờ hẹn: ĐẠT | không hiện lịch: ĐẠT | "Đã qua giờ hẹn": ĐẠT | "đã qua giờ hẹn" + nhóm "Chưa ghi kết quả": ĐẠT (xem ghi chú) | không thuộc ngày hôm nay | rr:640641 "Nhu cầu đã đóng" (nhu cầu đã đóng, đúng luật 2): ĐẠT |
| vw:2bc338ea37e8 (huỷ, nhu cầu đóng trước giờ) | Đã huỷ / liên hệ: Nhu cầu đã đóng | Đã huỷ: ĐẠT | không hiện: ĐẠT | không liệt kê (đã huỷ) | nhóm Đã qua, "Đã huỷ": ĐẠT | không có | rr:968301 "Nhu cầu đã đóng": ĐẠT |
| vw:9461f55f608d (huỷ, khách tự huỷ rồi đóng) | Đã huỷ / liên hệ: Nhu cầu đã đóng | Đã huỷ: ĐẠT | - | - | nhóm Đã qua "Đã huỷ": ĐẠT | - | rr:85c4 "Nhu cầu đã đóng": ĐẠT |
Kết quả A: TRƯỢT một chỗ, còn lại ĐẠT.

### Chỗ lệch spec
1. Nơi: mini app /v2/viewings (a_viewings.png). Buổi vw:6012 (đã xem vì khách trả lời Ưng) nằm trong nhóm "Chưa ghi kết quả", dòng "07/11 09:00 · đã qua giờ hẹn", pill "Chưa có kết quả", còn hai nút "Đã xem" / "Khách không đến". Nhãn đúng: "Đã xem" (spec 2.3, 2.5), không còn nút ghi kết quả. Nguyên nhân đọc từ mã: db/viewings.py viewings_overview chia nhóm awaiting_feedback theo status='scheduled' + chưa có feedback, không dùng state; pages-lists.js vẽ 'await' cứng chữ "đã qua giờ hẹn"/"Chưa có kết quả". Bot /viewings cùng nguồn nhưng hiện "Đã xem" đúng, nên bot và web đang lệch nhau (nhãn: đã xác minh bằng đọc mã + ảnh; chưa thử bấm nút).
2. Ghi chú nhỏ: cả hai /viewings chữ "Khách" / "?" vì client_name rỗng (dữ liệu thử), không phải lỗi VIEWDONE.
Không thử được: buổi "qua giờ + chưa trả lời" (dữ liệu có sẵn không có; xem B).

## B. S9ONE: KHÔNG THỬ ĐƯỢC tối nay
- Lý do: lịch chỉ đặt được ô 9,10,11,13,14,15,16,18,19 giờ VN và phải cách bây giờ >= 4 giờ (renter_schedule MIN_NOTICE); tin hỏi S9 chỉ gửi lúc giờ hẹn + 1 giờ, và buổi môi giới tự đặt không có nhu cầu khách nên không có S9. Dữ liệu sẵn có: 2 nhu cầu booked đều đã đóng, câu trả lời đã chốt, renter_debrief_closed chỉ có vw:6012 (đóng "auto") và nhu cầu đã đóng nên không bấm được.
- Giờ sớm nhất: đặt ô 09:00 VN ngày 08/11 (= 19:00 Calgary 07/11); tin hỏi tới lúc 10:00 VN 08/11 = 20:00 Calgary 07/11 (= 03:00 UTC 08/11). Phải đặt xong (khách chọn giờ, Kevin chốt) trước 05:00 VN 08/11 = 15:00 Calgary 07/11; giờ yên lặng 22:00-07:00 VN chỉ chặn tin ngoài ngày (tin sau bấm "Xong" bỏ qua giờ yên lặng, tin đóng sau 2 giờ chờ 07:00 VN).
- Bước cho phiên sau: (1) khách tạo nhu cầu trên @Truenest_sales_bot, Kevin gửi 1 căn đề xuất (mở /v2/xbroker/mr:... nếu không có tin lead); (2) khách chọn ô 09:00 08/11, Kevin chốt; (3) sau 10:00 VN nhận tin hỏi: thử với 2 căn để thấy "Căn tiếp ›" ở căn đầu và "Xong" ở căn cuối; (4) bấm Xong: khách nhận tin kết, Kevin nhận tin có nhãn; (5) một buổi khác để nguyên 120 giây xem tự đóng; chú ý mỗi tin gửi một lần/buổi (renter_debrief_closed).

## C. Quay lại /me bằng BackButton Telegram: KHÔNG THỬ ĐƯỢC
Telethon chỉ mở được WebView qua trình duyệt giả lập, không bấm được BackButton của app Telegram. Cần người cầm iPhone/Android: mở /me có "Đề xuất mới" -> Đề xuất -> Back -> xem chấm "mới" và dòng Hôm nay.

## Dữ liệu tạo (để dọn)
Không tạo dòng DB. Chỉ gửi vào @truenest_bot: "/viewings" (1 lần bị Git Bash sửa thành đường dẫn nên bot trả "chưa đủ dấu hiệu bất động sản", tin #3572-3573, vô hại), "/start", "/clients" (x3) và mở thẻ khách (đọc). Không lỗi "database is locked".
