# Thử cầu WhatsApp trên staging (27/11/2026, giờ VN)

Số thử Meta +1 555 156 7796 → bot @truenest_assistant_stagingbot, môi giới thử Kevin (9119079238),
số WhatsApp người nhận đã xác minh 1403***36. Release staging 85876962.

| # | Ca | Kết quả | Bằng chứng |
|---|---|---|---|
| 1 | Bắt tay webhook GET sai token | ĐẠT: 403 | curl trên VPS |
| 2 | Bắt tay qua đường hầm, đúng token | ĐẠT: trả challenge | curl |
| 3 | POST không chữ ký | ĐẠT: 403 | curl |
| 4 | Webhook thật từ Meta tới cầu | ĐẠT sau khi đăng ký app vào WABA (`subscribed_apps`); trước đó không có POST nào | log cầu |
| 5 | Liên kết bằng mã bot staging | ĐẠT (wa_links 1403***36 → 9119079238) | DB staging |
| 5a | Mã lấy từ bot Windows | TRƯỢT ("Mã chưa đúng"): bot Windows ghi mã vào DB của nó, không cầu nào đọc | sửa ở lượt WAUX: bot không có cầu thì từ chối tạo mã |
| 5b | Mã cũ đã bị `/linkwhatsapp` mới thay | báo "Mã chưa đúng" (gây hiểu nhầm) | sửa ở lượt WAUX: báo "mã đã được thay" |
| 6 | Tin chữ WA 387 ký tự | ĐẠT: 15:30:47 cầu chuyển, 15:30:48 bot nhận (1,1 s) | journal bot |
| 7 | 3 ảnh WA sau chữ 36 s | bot hỏi "Ghép 3 ảnh này vào bài…?" (suggest) | 15:31:26 journal |
| 8 | Ghép chéo kênh | LỖI: ảnh Zalo chờ 376 s bị ghép "sure" vào bài WA | `cross-channel-join.md`; Khanh: chỉ ghép cùng kênh → BRIDGEFIX3 (phiên Zalo) |

Chưa thử (chờ BRIDGEFIX3 gộp + deploy, điều phối báo):
- Có ghép 3 ảnh (số ảnh sẽ lệch 1 do ảnh Zalo lạc ở ca 8).
- Lưu từ WA.
- Câu hỏi trường còn thiếu trả lời bên WA; nút Telegram đổi thành "Đã xử lý bên WhatsApp".
- Trích dẫn 2 chiều.
- Lượt WAUX sau khi deploy: danh sách bấm được khi có 4–10 lựa chọn, câu "⏳ Em đã nhận, đang đọc tin…", xưng hô.
