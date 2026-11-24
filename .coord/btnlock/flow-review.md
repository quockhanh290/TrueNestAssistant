# Rà luồng bot môi giới (24/11/2026), đầu vào cho BTNLOCK lượt 2
Nguồn: hai bản rà chỉ đọc mã do Sonnet làm (`flow-review-part1.md`, `flow-review-part2.md`; 47 điểm, đủ tệp:dòng). Opus chấm lại: chọn điểm, gộp, kiểm lại 4 điểm nặng bằng cách đọc mã (đánh dấu ✔).
Chưa chạy trên Telegram thật. Số tin/chạm đếm từ mã, chưa đo.

## 0. Đếm ca thường (từ mã)
| Luồng | Tin bot | Chạm của MG |
|---|---|---|
| Chuyển tiếp tin thiếu 4 trường → lưu | 6 (dán chữ rồi ảnh riêng: 7) | 5 (1 Đúng rồi + mỗi trường 1) |
| Gửi căn từ kết quả khớp | 2 | 5 sau thẻ khách |
| Đặt lịch xem: từ thẻ khách / từ căn | 1 / 1 | 4 / 6 |
| Ghi deal từ menu | 3 | 4 + gõ tiền |
| Sửa 1 trường deal / khách | 2 / 2 | 3 / 4-5 + gõ |

## 1. Nặng: ngõ cụt, bot im, ghi sai
1. **Đổi khu vực trên thẻ tóm tắt là ngõ cụt** (feat_intake.py:3439, 4760). Tin mất hết nút, kể cả Lưu. Gõ gì cũng lặp "Em chưa nhận ra…", chỉ `/huy` thoát được.
   Sửa: TRƯỚC "Anh muốn đổi sang quận/khu vực nào ạ?" (0 nút). SAU giữ câu đó, thêm [Hải Châu][Sơn Trà][Ngũ Hành Sơn][↩ Giữ nguyên].
2. **Gợi ý điện nước sau khi lưu mà không hỏi** (feat_intake.py:3256-3278 ✔, 6460-6490). Bot ngầm chờ trả lời: số gõ thứ hai rơi vào "đơn vị điện", câu khác bị coi là tin mới.
   SAU "Anh bổ sung nhanh: điện bao nhiêu một số?" + [3k][3k5][4k][Để sau]. Gộp giá và đơn vị làm một câu.
3. **Nút Bỏ qua ở tin "Đã lưu ✅" không làm gì** (feat_listings.py:1547-1556). Bấm lần hai thì tin lưu bị thay bằng chi tiết căn.
   SAU "Đã lưu ✅ … Em bỏ qua phần điện nước nhé", gỡ nút.
4. **Danh sách phản hồi liên MG biến thành một dòng chữ** sau khi bấm Kết nối, Nhắn tin hoặc Hủy (feat_match.py:1405-1417, 1537). MG mất nút của các MG khác. Màn "Yêu cầu đang mở" không có [Xem phản hồi].
   SAU giữ danh sách, đổi nút MG vừa bấm thành "⏳ Đã gửi lời mời", thêm [👀 Xem phản hồi].
5. **Bấm "Khách chọn căn" là ghi luôn, trước khi có giờ** (feat_sendclient.py:822-844). Khách đã sang "Chờ chốt xem", và nút Hủy không hoàn lại.
   TRƯỚC "Khách chốt căn này ạ? … Chốt đi xem ngày giờ nào ạ?". SAU "Chị Lan chọn căn 2PN An Thượng đúng không ạ? Anh gõ giờ đi xem (vd: mai 9h)." + [Chưa có giờ, lưu căn đã chọn][Hủy]. Chỉ ghi khi bấm hoặc gõ xong.
6. **Sửa deal hai lần liền thì nút Lưu ở bản xem trước CŨ lưu giá trị MỚI** (feat_deals.py:230 ✔, chỉ có một khoá `editing_deal`). Lưu xong không quay về thẻ deal.
7. **Kết quả khớp có 5 căn nhưng chỉ 3 nút Gửi** vì trần 6 nút (feat_clients.py:1947-1951 ✔). Căn 4-5 chỉ gửi được qua app.
   SAU "Em tìm được 5 tin (1-3). Anh bấm số để gửi cho chị Lan." [Gửi 1][Gửi 2][Gửi 3][➡️ Thêm 2 tin].
8. **Nút `client:broadcast` không còn được tạo ở đâu** (✔ grep: chỉ bot.py:1985 và test). Nhánh này đã chết. Lượt 1 vẫn vá nhưng nên xoá. Đăng liên MG (`client:xpost`, feat_match.py:482) đi một chạm, không xem trước, và chỉ có ở màn "không có tin khớp".

## 2. Thừa tin, thừa câu hỏi, nút cũ còn sống
9. **Câu hỏi trường thiếu giữ nút sống sau khi đã trả lời.** Mỗi chạm sinh thêm tin "Đã nhận thông tin ✓" (nói chung chung cho cả PN lẫn WC), bot chờ cố định 1 giây (feat_intake.py:5086, 6417, 6507-6527).
   SAU sửa chính tin hỏi thành "✓ 2 phòng ngủ", câu kế hiện ngay, bỏ tin "Đã nhận" riêng và bỏ khoảng chờ 1 giây.
10. **Mỗi lần chữa thẻ bằng chữ lại sinh thẻ mới đủ nút, thẻ cũ vẫn còn nút** (feat_intake.py:425-452). MG thấy 3-4 nút "Đúng rồi, lưu tin". Sửa: gỡ nút thẻ cũ bằng `clear_summary_card_keyboards`, giữ trả lời vuốt.
11. **"✨ Thêm điểm nổi bật" làm mất nút Lưu** (core/utils.py:938-947). Nút còn lại "Bỏ qua, tiếp tục" sai nhãn khi đã thêm. SAU "Đã thêm 2 điểm nổi bật ✨" [✅ Lưu tin][✨ Thêm nữa].
12. **Đặt lịch từ căn dựng lại màn chọn căn** (feat_viewings.py:349-391), mất 6 chạm. Tin kết quả "Đã đặt lịch xem 1 căn ✓" không có giờ, không có nút.
    SAU "Đã đặt lịch xem ✓ Thứ 7 14:00, chị Lan, căn 2PN An Thượng" [🕙 Đổi giờ][❌ Hủy lịch].
13. **Khách TrueNest: hỏi "Buổi xem có diễn ra không?" rồi mới gửi N tin hỏi từng căn** (feat_viewings.py:1046). 1 căn tốn 2 tin + 2 chạm. SAU một tin: [Chốt][Sắp chốt][Cân nhắc][Loại][Khách không đến].
14. **Lưu deal sinh 3 tin** (feat_deals.py:617-629). Gộp 2 tin đầu: "Đã lưu deal chị Lan: hoa hồng 15tr 🎉 Căn … đã chuyển sang Đã cho thuê." Tin phí giữ riêng.
15. **Wizard thêm khách mỗi bước một tin, nút cũ (Bỏ qua SĐT, số PN, mức gấp) vẫn bấm được** (feat_clients.py:541, 660, 680). Câu "đã có thông tin viết sẵn chưa?" là hỏi thừa.
16. **Tin nhắc sau xem có nút 22 ký tự trên hàng 3 nút** (feat_remind_viewings.py:143-150), bị cắt trên máy hẹp. Tách 2 hàng.

## 3. Câu chữ cứng hoặc khó hiểu
17. Lời mời kết nối (feat_match.py:1525). TRƯỚC "🤝 🔍 Cần tìm listing muốn kết nối với anh!…". SAU "🤝 Môi giới đang tìm căn [2PN Sơn Trà dưới 15tr] muốn kết nối trực tiếp với anh. Liên hệ chỉ hiện khi cả hai bên đồng ý. Anh đồng ý không ạ?"
18. Câu báo từ chối (1593). TRƯỚC "🏠 Có listing đã từ chối kết nối." SAU "Môi giới bên kia chưa muốn kết nối lúc này ạ."
19. Nút "📝 Cập nhật ngay" ngay sau khi gửi (feat_sendclient.py:713): khách chưa kịp trả lời. SAU [Khách đã chọn căn] + "Em sẽ nhắc lại sau 2 ngày."
20. Thẻ tóm tắt không cho biết MG gõ được để chữa. SAU "Đúng hết chưa anh? Chỗ nào chưa đúng anh gõ lại luôn (vd: 2PN, giá 13tr)."
21. Hướng dẫn nhắc tới nút "📢 Nhờ broker khác tìm" không có thật (feat_match.py:551).

## 4. Không hỏi lại ở việc khó đảo
22. Hủy lịch xem đi một chạm ở 3 chỗ (feat_viewings.py:595, 1001, 455), trong khi tin nhắc có hỏi lại. Đóng yêu cầu liên MG đi một chạm và báo mọi MG đã đề xuất (feat_match.py:576).

## 5. Nhóm 4: nút bổ sung/sửa nhiều bước (22 chỗ, bảng ở hai tệp phần)
- Hiện chưa chỗ nào có ✓ Xong / ↩ Hoàn tác / ➕ Bổ sung thêm. Mọi lần sửa một trường của căn đã ghi giá trị trước và sau vào `tg_events`, nên hoàn tác dựng được.
- **Dễ hoàn tác:** giá, ngày trống, mô tả, điểm nổi bật, điện nước, trường deal, trường khách.
- **Phải hoàn tác theo cụm:** số PN với loại nhà (studio đặt PN về 0), thú cưng, SĐT (ghi cả hồ sơ MG).
- **Khó, đề xuất không cho hoàn tác:** tách tin nhiều loại nhà (`b70`), ảnh (R2 + dò trùng chạy nền), căn đã sinh bài đăng (`post_sync`).
- Chỗ áp đầu tiên: câu hỏi trường thiếu khi đăng (mục 9), bảng sửa căn, sửa deal (mục 6), sửa khách.

## 6. Cần Khanh quyết (gửi popup)
- Q1: Nhóm 4 với ảnh và `b70`: không cho Hoàn tác (đề xuất), hay làm Hoàn tác đủ?
- Q2: Mục 13 gộp "đã xem" và kết quả từng căn vào một tin: làm trong BTNLOCK, hay tách việc riêng?
- Q3: Xoá nhánh chết `client:broadcast` (mục 8) và đưa "Đăng tìm liên MG" vào màn có tin khớp?
- Q4: Phạm vi lượt 2: chỉ khoá nút + nhóm 4 (mục 2, 9, 10, 11, 15 thuộc phạm vi này), còn mục 1, 4-7, 12-14, 17-22 làm việc UX riêng?
