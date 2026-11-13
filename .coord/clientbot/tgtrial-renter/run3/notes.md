# Thử Telegram thật lượt 3 — 20:07 đến 20:40 Calgary (10:07–10:40 05/11 giờ VN)
Công cụ thêm: web2.py (web.py + tự thử lại 502 từng tệp tĩnh + accept dialog). Tunnel: curl lẻ 10/10 đều 200, nhưng trình duyệt nạp ~20 tệp cùng lúc thì 502 gần như mọi lần (web.py cũ 4/4 lần trắng) — nặng hơn "2%".

## PHẦN 1 — S9
1. Tin hỏi: ĐẠT. Tới 10:00:08 VN (đúng hạn). "Buổi xem lúc 09:00 05/11 với Kevin xong chưa bạn? Cho mình biết cảm nhận từng căn nhé, mỗi căn một chạm. / 🏠 Căn hộ 2PN Sơn Trà · 12 triệu" + 4 nút Ưng / Không ưng / Có thể chốt / Không xem được. Khớp bản nháp (giá "12 triệu" thay "12 tr").
2. Bấm "Ưng": LỖI CHẶN. Tin không đổi, không có "Đã ghi". Nhật ký renter_bot.log: IndexError ở renter_debrief.py:192 (_broker_summary): `str(request.get("name") or "").strip().split()[0]`. Nhu cầu này có name rỗng (đo: length=0) nên split() ra danh sách rỗng. renter_debrief rỗng (không ghi gì: giao dịch lùi). Mọi khách không có tên sẽ kẹt ở căn cuối cùng (khi gửi tóm tắt cho môi giới). Cây làm việc đang sửa dòng 193 nhưng KHÔNG sửa dòng 192.
   "Không xem được" bấm được: ra "Vì sao chưa xem được căn này?" + 4 lý do (huỷ/đổi giờ, căn đã cho thuê, mình bận, lý do khác) — ĐẠT câu chữ; chưa bấm lý do (sẽ lỗi như trên).
3. Tin kết khách: KHÔNG THỬ ĐƯỢC (bị lỗi ở bước 2).
4. Tóm tắt môi giới: KHÔNG THỬ ĐƯỢC (cùng lỗi; hàng send_queue không tạo).
5. Trang /v2/debrief: nút "Phản hồi buổi xem" có trong /my. Mở bằng web.py: trang trắng (502 tunnel, 4/4). Chưa mở lại bằng web2 trước khi đóng nhu cầu => KHÔNG THỬ ĐƯỢC.
Lưu ý: tin 209 còn nút "Vì sao..." sau khi nhu cầu đã đóng (nút tồn đọng, chưa bấm thử).

## PHẦN 2
- Đóng nhu cầu (rr:640641c4072a): ĐẠT. "Bạn có muốn đóng nhu cầu thuê này không?" [Đồng ý đóng][Giữ lại] -> "Nhu cầu thuê đã được đóng." Môi giới không nhận tin nào về việc đóng (lịch 09:00 đang chờ vẫn nằm đó) — hỏi có chủ ý không.
- Nhu cầu mới bằng chữ (rr:a4845b10e8ef): ĐẠT, nhưng "dọn vào ngày 20/11" vẫn ra "ngày vào —" (lỗi 6 cũ, còn). Lead tới môi giới sau ~40 giây (lần 2: 5 phút, 03:24 -> 03:29).
- /language không có (không trả lời); đổi ngôn ngữ nằm ở /start: ĐẠT, bấm "한국어" tin đổi sang tiếng Hàn tại chỗ, bấm "Tiếng Việt" về lại. Lời chào tiếng Anh có câu thừa "Please finalise it now. You can edit it later in the mini app." (vi cũng "Bạn nên chốt nội dung ngay...").
- Trả lời bằng nút (rr:a6b3a0577abb): ĐẠT: ngân sách (5/8/10/15/20/30 triệu) -> phòng ngủ -> khu vực -> xác nhận "ngân sách 15 triệu; phòng ngủ 2; khu vực Sơn Trà; ngày vào —". Nút chọn (phòng ngủ "2", khu "Sơn Trà") KHÔNG hiện dấu đã chọn (lỗi 5 cũ, còn). Bước hỏi ngày vào không có.
- Sửa nhu cầu 3 lần: Trang ghi "Còn 3 lượt sửa (đã dùng 0)". Lưu 4 lần liên tiếp (12->13->14->15->16 triệu): cả 4 "Đã lưu thay đổi", sau đó trang ghi "Còn 2 lượt sửa (đã dùng 1)". Đọc DB: change_count=1, pending_sync=1; db/match.py:364 chỉ tăng đếm khi chưa pending_sync => lưu liên tiếp khi môi giới chưa đồng bộ gộp thành 1 lần (thiết kế gộp). Lần 4 bị chặn: KHÔNG THỬ ĐƯỢC (cần mỗi lần sửa được đồng bộ cho môi giới, tức chờ nhiều phút giữa các lần). Môi giới vẫn thấy lead cũ "dưới 12tr", chưa nhận tin sửa trong 15 phút.
- Môi giới từ chối lịch: ĐẠT. Tài khoản thử làm được cả hai vai. /xbroker gửi đề xuất, khách đặt lịch (Fri 06/11, SĐT), môi giới nhận "Khách đã chọn 1 căn của anh", bấm Decline -> trang "This viewing request is closed." (tiếng Anh); khách nhận "Một môi giới đã từ chối lịch xem." + nút So sánh đề xuất. Lưu ý: hộp xác nhận "Decline this viewing?" dùng Telegram showConfirm; ngoài Telegram thật phải giả lập (tôi gán showConfirm tự đồng ý).
- Khách huỷ lịch: KHÔNG THỬ ĐƯỢC trong hạn mức lượt (cần đặt lịch lại + môi giới chốt rồi khách huỷ).

## Lỗi mới
A. (chặn S9, nghiêm trọng) Bấm "Ưng"/mọi nút căn cuối trên nhu cầu không có tên -> IndexError renter_debrief.py:192, khách không thấy phản hồi, không ghi gì. Tái hiện: nhu cầu có name rỗng + lịch đã chốt, đợi tin hỏi, bấm bất kỳ verdict.
B. Tin hỏi 209 / nút lý do còn hoạt động sau khi nhu cầu đóng (chưa thử bấm).
C. Môi giới không được báo khi khách đóng nhu cầu có lịch chờ / sửa nhu cầu (chỉ nhận lead cũ). Xác nhận ý định.
Dọn: nhu cầu rr:a6b3a0577abb đang mở (đề xuất đã bị từ chối); rr:640641c4072a, rr:a4845b10e8ef đã đóng; căn tg:9bfa8e4636f0.
