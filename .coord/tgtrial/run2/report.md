# Thử Telegram thật lần 2 — 04/11, bot 56d1b51, tài khoản thử (tóm tắt của điều phối từ báo cáo Sonnet)
Bằng chứng: trial.jsonl (147 dòng), shots/ (15 ảnh). Giờ UTC.
- 1 ĐẠT (AI đọc 2PN 12tr trống 15/11); phường Mỹ An mất, ward="Ngũ Hành Sơn" (lỗi a).
- 2 ĐẠT bước 2; bước 3 = lỗi c; bước 4 gõ thường áp vào thẻ mở (đúng thiết kế, kỳ vọng danh sách sai).
- 3, 4, 5 ĐẠT. Mục 4 đối chứng: ảnh đơn vào thẻ đang mở của căn cũ, bỏ qua căn mới xếp hàng (ý định thiết kế: thiếu bằng chứng).
- 6 (1) ĐẠT, (2) một phần (nút "Gộp" không thử), (3) ĐẠT.
- 7 DB available_from 2026-12-15 đúng; THẺ không hiện dòng "Trống từ" (lỗi dựng thẻ, đã xác minh).
- 8 mini app ĐẠT; bot: "12tr cọc 1 tháng" gõ thường ghi đè giá 7,5tr→12tr thẻ đang mở (đã xác minh) → thuộc quyết định c2 (hỏi lại khi mâu thuẫn).
- 9 ĐẠT. 10 một phần: L1 bản EN dịch lại ghi "12.000.000d/thang" thay vì "12,000,000 VND/month" (nghi translate.py:162-168).
Lỗi mới: N1 thẻ xếp hàng không bao giờ hiện sau "Đúng rồi" ở thẻ trước nếu còn trường thiếu (nghi _promote_next_confirming chỉ chạy ở nhánh lưu xong, feat_intake ~1920/1962; đã xác minh 2 lần). N2 hạn mức 10 tin/giờ: chữ+ảnh một thao tác tính 2 vi phạm, nháp tính vào hạn mức, "cảnh báo 1/3" ghi "gửi lại sau 1 giờ" dù chưa khoá (db/listing_rules.py:456-495). N3 câu "ghép ảnh vào bài nào" liệt kê duplicate_hold cũ, không nêu bài. N4 mỗi bài chữ nhận hai tin mâu thuẫn cùng giây ("gửi ảnh trong 5s" rồi "giữ 3 ngày"). N6 form sửa căn: nút × đè chữ ô "Ảnh Telegram chưa có URL web" (shots/23); gợi ý phí quản lý luôn ghi "theo triệu".
N5 (tunnel không phân giải) BÁC: điều phối kiểm lại, host phân giải + /v2/ 200 — lỗi đo của agent.
Sự cố: một URL có initData tài khoản thử in ra màn hình phiên (không vào tệp), auth_date 1793791731, đã hết hạn.
Dọn sau (sao lưu trước): tg_listings tg:8ccff370f497 145683624cf5 1627d9931ffa b97dfa0861d4 c5d8ce1b0927 a14ef922496c 90215f729b45 fa5819c7ef71 dc82e8945f62 02173475e1a3 9634f6b6458d + run1; 2 duplicate_hold run1; spam_strikes 9119079238=2.
