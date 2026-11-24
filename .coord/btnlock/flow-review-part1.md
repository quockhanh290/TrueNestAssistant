# Rà luồng MG phần 1: nhận tin → thẻ → bổ sung → sửa (chỉ đọc mã, 24/11)
Nhãn: [X] đã xác minh (đọc mã) / [S] suy ra. Số điện thoại không in. Dòng = tệp:dòng trong cây btnlock-b7bb49.
Lưu ý tên: `enrich:*` = bổ sung ĐIỂM NỔI BẬT hàng loạt (broker_clients/feat_clients.py), `write:*` = viết bài FB (feat_write), `hint:*` = gợi ý tính năng (bot.py:1489). Không phải bổ sung thông tin căn.

## 1. Đếm ca thường (forward album+chú thích, thiếu 4 trường)
- Tin bot: thẻ(1) + [Q nhóm1 + "Đã nhận…" + Q nhóm2 + "Đã nhận…"](4) + "Đã lưu ✅…"(1) = 6; dán tay chữ+ảnh thêm "Em nhận text rồi! Đang đợi ảnh"(+1) = 7. Bấm: 1 (Đúng rồi) + 4 (mỗi trường 1 chạm) = 5. [S, từ bot.py:2073, feat_intake.py:3359-3390, 4964-5110, 6306+; brokersim: gần như mọi bài giả lập thiếu 4-7 trường và bị hỏi]
- Bấm lưu: thẻ bị SỬA thành "Em lưu nháp rồi nhé. Còn thiếu chút thông tin:" (không thêm tin, nhưng MG mất nội dung thẻ). [X] feat_intake.py:3376-3380

## 2. Điểm theo luồng
### Luồng 1 thẻ tóm tắt
1. NGÕ CỤT "📍 Đổi khu vực": cfm:area sửa tin thành câu hỏi trơn, MẤT mọi nút (kể cả Lưu); gõ "đúng rồi" hay gõ sai đều bị nhánh awaiting_area bắt, lặp "Em chưa nhận ra…", chỉ /huy thoát. [X] feat_intake.py:3439-3450, 4760-4770 (chạy trước _CONFIRM_WORDS). Sửa: kèm nút quận phổ biến + "↩ Giữ nguyên". TRƯỚC: "Anh muốn đổi sang quận/khu vực nào ạ? (VD: Hải Châu)" (0 nút). SAU: cùng câu + [Hải Châu][Sơn Trà][Ngũ Hành Sơn][↩ Giữ nguyên].
2. NGÕ CỤT "✏️ Sửa": bảng chọn 5 nút (giá, "Đánh dấu đã cho thuê", Ảnh, ngày trống, liên hệ) + app, KHÔNG có Quay lại; "đã cho thuê" và "Ảnh" (gửi album, bắt gõ số) vô nghĩa với nháp; không sửa PN/nội thất/địa chỉ bằng nút. [X] feat_listings.py:92-97, 980-1008. Sửa: khi đang cfm dùng bảng riêng Giá / Số PN / Địa chỉ / Nội thất / Liên hệ + [↩ Về thẻ].
3. Thẻ không nói MG có thể GÕ chữa dù mã nhận được; chỉ nhánh thiếu giá có gợi ý. [X] core/utils.py:951-956 vs feat_intake.py:4795-4815. TRƯỚC: "Đúng hết chưa anh?" SAU: "Đúng hết chưa anh? Chỗ nào chưa đúng anh gõ lại luôn (vd: 2PN, giá 13tr), em sửa liền."
4. "✨ Thêm điểm nổi bật": chỉ còn 1 nút "➡️ Bỏ qua, tiếp tục" (sai nhãn khi đã thêm) và NÚT LƯU biến mất → thêm 1 chạm mới thấy lại Lưu; mỗi lần gõ gửi thẻ mới. [X] core/utils.py:938-947, feat_intake.py:4683-4698. SAU: "Đã thêm 2 điểm nổi bật ✨" + [✅ Lưu tin][✨ Thêm nữa].
5. Mỗi lần chữa bằng chữ/ảnh gửi MỘT THẺ MỚI đủ nút; thẻ cũ giữ nút sống (chủ ý 19/11 cho swipe-reply) nên MG thấy 3-4 nút "Đúng rồi, lưu tin". [X] feat_intake.py:425-452, 4811-4819, 4944-4950. Sửa: sau thẻ mới gỡ bàn phím thẻ cũ (clear_summary_card_keyboards:3520 có sẵn), giữ link để swipe-reply chạy.
6. Thẻ của tin đã xử lý có chặn "Tin này đã xử lý rồi ạ": ổn. [X] feat_intake.py:3500-3517
7. b70 nhiều loại nhà: 1 chạm, tin hỏi thành kết quả rồi thẻ mới: ổn. [X] feat_intake.py:291-326

### Luồng 2 bổ sung
8. NẶNG: tin "Gợi ý bổ sung sau: giá điện, đơn vị điện, giá nước, đơn vị nước, phí quản lý." KHÔNG HỎI: bot đặt awaiting=giá điện ngầm; MG gõ "3500" được nhận ("Đã nhận thông tin bổ sung ✓"), gõ tiếp bị hiểu là "đơn vị điện" mà MG không biết; câu khác bị coi là TIN MỚI. [X] feat_intake.py:3256-3278, 6460-6490. "Đơn vị" tách riêng là thừa. TRƯỚC: "Gợi ý bổ sung sau (không ảnh hưởng việc đã lưu): giá điện, đơn vị điện, …" SAU: "Anh bổ sung nhanh nhé: điện bao nhiêu một số? (vd 3k5)" + [3k][3k5][4k][Để sau]; gộp giá+đơn vị.
9. Nút "Bỏ qua" ở tin "Đã lưu ✅" im lặng: edit_cancel_cb xóa trạng thái rồi return, tin và nút giữ nguyên; bấm lần 2 thay tin lưu bằng chi tiết căn. [X] feat_listings.py:1547-1556. SAU: tin còn "Đã lưu ✅ …" + "Em bỏ qua phần điện nước nhé", gỡ nút Bỏ qua.
10. Câu hỏi thiếu giữ nút sống sau khi đã trả lời (không đâu gỡ bàn phím); bấm lại chỉ toast "Trường này đã được trả lời rồi ạ". Mỗi trường bấm nút = tin hỏi còn nguyên + 1 tin "Đã nhận…" riêng + 1 tin hỏi mới (chỉ gộp edit khi nhóm con). [X] feat_listings.py:1510-1530, feat_intake.py:5090-5110, 6312, 6507-6527. Sửa: bấm xong sửa tin hỏi thành "✓ 2PN" (bỏ tin "Đã nhận" riêng), câu tiếp theo hiện ngay trong tin đó hoặc tin kế.
11. Ack mơ hồ: "Đã nhận thông tin ✓" cho cả PN lẫn WC. [X] feat_intake.py:6417. SAU: "✓ 2 phòng ngủ" / "✓ 2 phòng tắm" (như _edit_confirm_text feat_listings.py:1298).
12. `await asyncio.sleep(1)` cố định trước mỗi câu hỏi (REPLY_DELAY=0) = bot im 1 s sau mỗi chạm. [X] feat_intake.py:5086; core/config.py:35. Bỏ.
13. >2 nhóm câu hỏi → form web "Căn còn thiếu: …" + [Mở form bổ sung]; câu "Còn thiếu chút thông tin:" rồi lại "Căn còn thiếu:" lặp ý. [X] feat_intake.py:5028-5050.
14. Ảnh gửi lúc thẻ chờ: "Đã thêm ảnh ✓ (tổng N ảnh)" + thẻ mới: ổn [X] 4930-4947. "➕ Thêm ảnh" ở chi tiết chỉ có "Gõ /huy để hủy", không nút Hủy [X] feat_listings.py:777-797.

### Luồng 3 sửa căn
15. Sửa từ chi tiết: Sửa tin → trường → gõ/bấm = 2 chạm + 1 lần gõ, 1 tin kết quả mới (kèm nút chi tiết, không kèm thẻ). Chỉ giá hiện "A → B", trường khác không hiện giá trị cũ. [X] feat_listings.py:1298-1396. Sửa: mọi trường "cũ → mới".
16. "✏️ Bổ sung <trường thiếu>" ở chi tiết chỉ cho trường thiếu ĐẦU TIÊN. [X] feat_listings.py:447-452.
17. Xem ảnh: gửi album rồi bắt gõ số để xóa, không nút. [X] feat_listings.py:690-695. Sửa: [Xóa ảnh…][Xong].
18. Xóa tin có hỏi lại: đúng chuẩn. [X] feat_listings.py:577-621

## 3. Nhóm 4 – chỗ nhiều nút bổ sung/sửa (hiện trạng)
HIỆN KHÔNG chỗ nào có ✓Xong/↩Hoàn tác/➕Bổ sung thêm. Mẫu tái dùng: `_undo_recent_attach` (feat_intake.py:1744, nút "Không phải bài này") và `paste:conflict-change/keep` (feat_intake.py:905-930: tin hỏi thành "Em đã đổi … ✓" + thẻ mới). Mọi sửa trường ghi trước/sau vào tg_events (db/listings.py `_log_field_edit`) nên hoàn tác 1 trường dựng được.
| # | Chỗ (callback) | Tệp:dòng | Sau khi cập nhật 1 mục, nay làm gì | Hoàn tác |
|---|---|---|---|---|
| A | Thẻ cfm:save/add_hl/edit/area | core/utils.py:938-966 | chữa bằng chữ: thẻ MỚI đủ nút, thẻ cũ giữ nút; qua bảng sửa: "Em cập nhật… ✓" + thẻ đủ nút | dễ (nháp, 1 trường); SĐT ghi cả hồ sơ MG |
| B | Câu hỏi thiếu editval:…:i (≤2 nhóm, ≤6 nút) | feat_intake.py:4947, 5060-5110 | nút gốc VẪN SỐNG + tin "Đã nhận…" + tin hỏi mới | PN↔loại nhà ghép đôi (studio⇒PN 0, 6416-6429), pet_policy⇒pet_friendly, SĐT⇒hồ sơ MG (6385): hoàn tác theo cụm |
| C | Bảng sửa cfm:edit / edit: / editpick: (5 nút) | feat_listings.py:980-1008 | chọn nút → câu hỏi (sửa tin) → kết quả tin mới; không Quay lại | dễ giá/ngày/SĐT; edit_listing_field còn đồng bộ bài đăng (post_sync, db/listing_rules.py:1167+) → hoàn tác phải đồng bộ lại |
| D | editval chọn giá trị (PN/loại/nội thất/pet) | feat_listings.py:1080-1130 | _finish_edit: tin kết quả + nút chi tiết/thẻ | như C |
| E | Chi tiết căn (setstatus, edit, photos, addphoto, delete) | feat_listings.py:447-495 | mỗi nút một màn | status đảo được; xóa có hỏi |
| F | Tin "Đã lưu ✅" + Nhập tiếp/Xong/Bỏ qua (điện, nước, phí QL) | feat_intake.py:3256-3300 | trả lời bằng chữ, không nút, không hiện mục đang hỏi (mục 8-9) | dễ (5 trường rời) |
| G | b70:<id>:<key> tách tin nhiều loại nhà | feat_intake.py:265-326 | tin hỏi thành kết quả + thẻ mới | KHÓ: bundle70.apply tách 1 nháp thành nhiều căn (nhiều bảng) |
| H | guided:set/bset/sset/wset/amen/skip (19 bước, ~15 chạm) | feat_intake.py:6644-7290 | sửa trong CÙNG tin, có Quay lại từng bước | tốt: chưa ghi DB đến _guided_finish (7632) |
| I | enrich:t/next/skip/more/done (điểm nổi bật hàng loạt) | broker_clients/feat_clients.py:2030-2240 | bật/tắt ☐/✓ cả trang; nút lưu "✅ Xong tin này →" NẰM SAU "➕ Thêm thao tác" (ẩn 2 chạm) | dễ (highlights) |
| J | paste:conflict-change/keep (Đổi/Giữ) | feat_intake.py:432-445, 905-930 | tin hỏi thành "Em đã đổi … ✓" + thẻ | có sẵn kiểu đích |
| K | ldef:set/no/pick (mặc định MG) | feat_intake.py:6586-6660 | 1 đề nghị mỗi lượt [S, chưa đọc kỹ] | ghi bảng mặc định riêng |
| L | Ảnh: addphoto (/huy), photos (gõ số), paste:pick/new | feat_listings.py:777-900; feat_intake.py:1845-1890 | thêm ảnh: tin xác nhận mới; R2 + dò trùng chạy nền | KHÓ: R2, photo_store, dò trùng bất đồng bộ (feat_intake.py:3195-3210) |
Chưa đọc: client:edit/editfield (sửa khách), vw:* (đặt lịch).

## 4. Làm hành vi đích thế nào
- Một hàm dùng chung cho A-D,F: sau khi lưu 1 mục, sửa CHÍNH tin chứa nút gốc thành "✓ <mục>: cũ → mới" + [✓ Xong][↩ Hoàn tác][➕ Bổ sung thêm]. "Bổ sung thêm" dựng bàn phím chỉ từ trường chưa làm (có sẵn intake_answered_fields feat_intake.py:6522 + write_core._critical_missing); hết mục → chỉ [✓ Xong] (+ Hoàn tác 10 phút theo mốc giờ trong callback); Xong → tin còn "Đã bổ sung: giá, 2PN, nội thất".
- Hoàn tác: giữ ảnh chụp parsed cũ của các trường chạm (ctx hoặc bảng nhỏ theo tin), khôi phục bằng db.update_listing_field. Dễ: giá, ngày, mô tả, điểm nổi bật, điện/nước. Theo cụm: PN↔loại nhà, pet, SĐT. Khó, đừng làm 10 phút đầu: b70, ảnh, căn đã có bài đăng sinh ra (post_sync).
- Dọn kèm: bỏ tin "Đã nhận" riêng (mục 10), gỡ bàn phím thẻ cũ (5), nút Quay lại bảng sửa (2), ngõ cụt khu vực (1).
