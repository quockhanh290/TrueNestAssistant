# Đề bài thử S9ONE trên Telegram thật (Sonnet, 2 lượt)

Lượt X giao lúc 20:03 Calgary, lượt Y giao lúc 21:03 Calgary (giờ tin hỏi của mỗi buổi + 3 phút).
Hai lượt dùng chung phần CHUNG, chỉ khác phần VIỆC.

## CHUNG (đầu mỗi đề bài)

Model: sonnet (thử máy thật theo kịch bản có sẵn, không phán thiết kế). Tối đa 60 lượt công cụ. Báo cáo tiếng Việt ≤ 40 dòng.

Thư mục làm việc: D:\TrueNest\TrueNestAssistant\.coord\clientbot\tgtrial-renter\
- Đọc trước: run12-s9one/setup.md (dữ liệu đã dựng), .coord/s9one/spec.md mục 2, 3, 5 (luật Xong / tự đóng; đọc theo đoạn).
- Công cụ: python tg.py <bot> dump [n] | click <id> <nhãn> | shot <id> <nhãn> <png>. Bot khách: @Truenest_sales_bot. Bot môi giới: @truenest_bot. Một tài khoản (9119079238) đóng cả khách lẫn môi giới Kevin.
- Bấm nút theo nhãn hiển thị, đọc tin bằng dump, không gõ chữ vào bot trừ khi đề bài ghi.

Cấm:
- Không ghi vào D:\TrueNest\TrueNestAssistant\broker_bot.db (kể cả TrueNestProd). Chỉ đọc kiểu sqlite3 "file:...?mode=ro" để đối chiếu renter_debrief / bảng đóng buổi / hàng tin.
- Không chạy start-all, không đụng cổng 8080/8765, cloudflared, không sửa code hay test.
- Không chờ bằng sleep/vòng lặp chạy trước. Cần chờ thì một lệnh chạy nền có #allow-wait, ngắn nhất có thể.
- Không đóng nhu cầu, không bấm gì trên buổi kia (X và Y dùng chung căn tg:9bfa8e4636f0).

Ghi kết quả nối vào run12-s9one/report.md (mỗi bước: giờ Calgary + giờ VN, tin/nút thấy được, ĐẠT / LỆCH so với đặc tả, ảnh nếu có). Ba nhãn: đã xác minh / thiếu bằng chứng / chưa ai kiểm. Thấy lỗi thì ghi, không tự sửa, không thử lại quá 1 lần.

## VIỆC — lượt X (vw:ab0f78f2b504, 2 căn, tin hỏi dự kiến 20:00 Calgary)

1. dump @Truenest_sales_bot: có tin hỏi sau buổi xem cho buổi 09:00 VN 08/11 chưa. Chưa có thì ghi "chưa tới" kèm giờ, chờ tối đa 5 phút (một lệnh nền), vẫn chưa thì dừng và báo.
2. Căn 1 (tg:9bfa8e4636f0, 12tr): bấm Ưng. Kiểm: bước tuỳ chọn có nút tag, [Gõ thêm ghi chú], [Căn tiếp ›]; KHÔNG có [Xong]. Bấm một tag (ví dụ "Đúng như ảnh"). Kiểm @truenest_bot: chưa có tin tóm tắt nào cho môi giới.
3. Bấm [Căn tiếp ›] → căn 2 (tg:e52083e745aa, 14tr): bấm Không ưng (hoặc lý do bất kỳ). Kiểm: căn cuối có [Xong] đúng chỗ [Căn tiếp ›], không có [Căn tiếp ›]. Chạm thêm một tag.
4. Bấm [Xong] trong vòng 2 phút sau lần chạm cuối. Kiểm: tin hỏi sửa thành lời cảm ơn, hết nút; khách nhận đúng 1 tin kết; @truenest_bot nhận đúng 1 tin tóm tắt, 2 dòng căn, có đủ tag đã chạm ở cả hai căn; ghi chú tự do (nếu có) không xuất hiện.
5. Sau đó: bấm lại [Xong] trên tin cũ nếu còn (không được có tin mới); chạm một tag trên tin cũ nếu còn nút → không có tin mới ở cả hai bot. Chờ thêm 3 phút (một lệnh nền) rồi dump cả hai bot: vẫn đúng 1 tin kết + 1 tin môi giới.
6. Chụp: ảnh tin hỏi căn cuối có [Xong], tin môi giới (shot hoặc mô tả dump). Lưu run12-s9one/x_*.png.

## VIỆC — lượt Y (vw:95d14f8f21ed, 1 căn, tin hỏi dự kiến 21:00 Calgary)

1. dump @Truenest_sales_bot: có tin hỏi cho buổi 10:00 VN 08/11. Chưa có thì xử lý như X bước 1.
2. Căn duy nhất: bấm Ưng. Kiểm: có [Xong], không có [Căn tiếp ›]. Ghi giờ chạm (giờ hệ thống + message.date).
3. Chạm một tag ở giây ~60 (dời mốc). Không bấm Xong.
4. Không chạm gì nữa. Một lệnh nền chờ tới mốc lần chạm cuối + 120 s + 60 s (tick 30 s). Rồi dump hai bot: khách đúng 1 tin kết, môi giới đúng 1 tin tóm tắt có tag ở bước 3; ghi độ trễ thực tế từ lần chạm cuối tới tin môi giới (theo message.date). Trễ < 120 s hoặc > 180 s là LỆCH.
5. Bấm [Xong] trên tin cũ nếu còn: tin sửa thành lời cảm ơn, không có tin mới.
6. Ghi rõ: luật đóng một phần sau 2 giờ KHÔNG thử ở run12 (Y chỉ 1 căn, X đã đóng bằng Xong) → nhãn "chưa ai kiểm trên máy thật", chỉ có 4 test tự động.

Xong lượt Y: ghi một dòng cuối report.md "Run12 xong <giờ Calgary>; dữ liệu để dọn: xem setup.md".
