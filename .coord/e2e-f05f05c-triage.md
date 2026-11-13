# Phân loại 18 ca e2e CHƯA ĐẠT — cây TrueNestSIM, main f05f05c (09/11/2026)

Tổng: 154 ca, 136 đạt, 18 chưa đạt. Nhãn: BK = lỗi bộ kiểm, SP = lỗi sản phẩm, MT = môi trường, KR = không rõ.
Kết quả: BK 17, SP 1, MT 0, KR 0. Đã chạy lại từng ca / dựng lại trang bằng DB tạm trong cây SIM, không đụng broker_bot.db.
Ghi chú môi trường: dòng "getFile failed ... HTTPError" trong log là tiếng ồn của bot giả (ảnh giả không có thật), có ở cả ca đạt, không phải nguyên nhân.

| Ca | Nhãn | Thông điệp lỗi thật (rút gọn) | Nguyên nhân / bằng chứng |
|---|---|---|---|
| R1 | BK | thiếu giá "12 triệu / tháng", `.loc`, tile PN, `.cnt`, phông | Trang /s/ đổi sang mẫu B ở RENTERUI1 (6186e29, 08/11): giá nay `price__per`, bộ đếm `hero__count`, phông nằm trong renter.css (không còn `url(...woff2)` trong HTML). Dựng lại trang: 200, đủ nội dung, 1/4, PN=2 |
| R2 | BK | số thẻ `a.mc` = 0 | Danh sách nay là `a.lrow` (RENTERUI1). Ba căn trùng (R2b) nay có dòng 3 "Tầng: 3/7/12" nên chữ đã khác nhau, đúng ý ca |
| R3 | BK | thiếu câu "Đã gửi!" | RENTERUI1 đổi trạng thái gửi thành "Đã gửi yêu cầu" + "Chưa có lịch nào được giữ..." (share_text.py `r_sent_*`); phần đặt lịch/tin cho môi giới đều chạy (log: tin "Khách vừa đặt lịch xem!") |
| R5 | BK | link hết hạn trả 410, cần 404 | webapp/share.py:1022-1023 "huỷ hoặc quá 30 ngày: cùng màn, cùng 410 (Q12)". Kịch bản cũ còn đòi 404 |
| R6 | BK | T6a/T6b: không còn `a.mc`, `rented-book`, `pill-rented`, và `tel:` | Danh sách nay `a.lrow data-rented="1"` (có 1 hàng mờ + chip "Đã cho thuê", đúng). Trang 1 căn đã thuê nay có thẻ môi giới có `tel:`/Zalo (số MÔI GIỚI, không phải số chủ; RENTERUI1 "hiện đủ số môi giới", owner 08/11) nên điều kiện "không có tel:" cũ lỗi thời. Nên chốt lại với chủ dự án có muốn giữ số môi giới trên trang căn đã thuê không (hiện đang hiện, câu mời "Môi giới có thể giới thiệu căn khác") |
| R9 | BK | nguồn dịch là `''` | DESCSRC (7bc3d9c, 08/11): mô tả chỉ tới khách khi `description_source='broker'`; kịch bản chỉ nhét `description` nên nguồn rỗng. Sản phẩm đã đọc đúng: `/s/` lang=en ra `<html lang="en">`, không còn chuỗi UI tiếng Việt, có đúng 1 nút "Tiếng Việt" (SLANG 8cd99c7). Các dòng "THIẾU SẢN PHẨM" của ca này đã được làm xong |
| R10 | BK | T10b: 0 ảnh thẻ | Regex `<img src="/media/` không khớp: thẻ nay `<img src="..thumb.jpg" data-full=... alt loading="lazy">` |
| V8 | BK | `fee.platform_fee_vnd` None, fee_owed 0 | DEAL30 (5fa8616, 07/11): chỉ thu 30% khi khách đến từ TrueNest (db/deal_source.py `fee_terms`: khách tự có = `own_client`, phí 0). Ca vẫn kỳ vọng 20% cho khách tự có. Cần dựng deal có khách TrueNest để phủ phí 30% |
| V9 | BK | sửa tiền trả `platform_fee_vnd: 0` | Cùng DEAL30; kỳ vọng 4.000.000 (20%). Phần sửa, `changed`, `can_edit` đều đúng |
| V10 | BK | deal sau pilot phải có phí 2.000.000 | Cùng DEAL30 (khách tự có thì phí 0 dù ngoài pilot) |
| Z13 | BK | thanh nút đáy còn hiện khi focus 6 ô | KBBAR (7306aa7, 07/11): thanh chỉ ẩn khi focus VÀ bàn phím làm visual viewport co >120px. Kịch bản chỉ thu chiều cao cửa sổ (height=400), không mô phỏng visualViewport. b183050 đã sửa mô phỏng bàn phím ở bộ test chính nhưng không ở e2e |
| L4 | BK | form lưu HTTP 409 duplicate_listing | Kịch bản forward tin rồi POST /api/listings cùng căn; web hỏi căn trùng (INTAKE2, cec17f3). Phải gửi `duplicate_action:"new"` như L14 đã làm |
| L8 | BK | nút = [..., "🔄 Cập nhật căn cũ", "✅ Vẫn giữ tin mới"] | Nút "🔗 Gộp vào tin cũ" không còn ở code nào; DUPUPDATE (04/11) thay bằng "🔄 Cập nhật căn cũ" (feat_intake.py:2756, 3333, 3365) |
| Q7 | BK | thiếu nút gộp; nút = Xem tin cũ / Vẫn tạo tin mới / Cập nhật căn cũ | Cùng lý do L8; các lỗi sau (mất căn, duplicate_of=None) là hệ quả không bấm được nút |
| L10 | BK (độ tin vừa) | "Căn còn thiếu: số phòng ngủ, ..." | MISSFIX (91ef1b2, 08/11): một luật "Thiếu N" theo 12 trường bắt buộc, `bedrooms` nằm trong đó (db/listing_rules.py:393). Tin "studio hoặc 1PN" vẫn để trống PN (đúng nửa sau của ca) nên bot liệt kê PN là thiếu. Nếu chủ dự án muốn tin nhiều loại phòng khỏi bị hỏi PN thì thành yêu cầu sản phẩm mới |
| L14 | BK | forms.js không có "hỏi lại theo triệu" | MONEY2 (3dfbf14): câu hỏi nay do máy chủ trả ("ý anh là ... phải không?"); forms.js chỉ giữ cờ `price_maybe_millions`. Các kiểm tra API (14,5 / 14.500.000 / 145 bị 400) đã qua |
| Q6 | BK (suy ra, độ tin khá) | 30 forward lưu 25; căn 31 không bị chặn | Kho mẫu chỉ có 24 bài <600 ký tự, nên forward thứ 25-30 là bài lặp (chỉ thêm "Mã tin i") và bị lớp kiểm trùng chặn, số căn dừng ở 25 (đã đo: đếm 24→25 rồi đứng). Trần 30 tin/giờ của Premium (config.py:20) không bao giờ chạm tới. Cần 30 bài khác nhau |
| Q27 | SP (vừa) | giá sau "13tr" vẫn 22.000.000 | Xem bên dưới |

## Lỗi sản phẩm

**Q27 — sửa giá bằng nút Sửa → Giá thuê không nhận câu trả lời (vừa).** Môi giới bấm ✏️ Sửa → 💰 Giá thuê, bot hỏi "Anh muốn đổi thành bao nhiêu?", nhưng chữ gõ tiếp bị bot hiểu như đang ở trạng thái khác:
- Căn vừa lưu nháp còn thiếu trường (bot đang chờ form): gõ "13tr" nhận "Tin này đang chờ bổ sung trên form. Anh mở lại form giúp em nhé." Giá vẫn 22tr.
- Thẻ tóm tắt chưa lưu: "abc" nhận "Em chưa hiểu chỗ này lắm" (không phải câu hỏi giá), "13tr" nhận "Giá thuê đang khác thông tin trên thẻ. Anh muốn Đổi hay Giữ ạ?" — thêm một chạm thừa dù người dùng vừa chủ động đổi giá.
Nguyên nhân: `_prompt_edit_field` (feat_listings.py:1062) chỉ đặt `user_data["editing"]` mà không xoá `awaiting` / `confirming`; bot.py định tuyến tin nhắn theo thứ tự `confirming` (bot.py:996-998), `awaiting` (bot.py:1002-1005) rồi mới đến `editing` (bot.py:1010-1014), nên `editing` không bao giờ được hỏi. Môi giới không mất dữ liệu nhưng giá không đổi và câu trả lời sai chỗ.

## Nhóm lỗi bộ kiểm chung nguyên nhân
1. Trang khách /s/ làm lại (RENTERUI1 + SLANG + DESCSRC): R1 R2 R3 R5 R6 R9 R10 (7 ca). Sửa một lần ở các hàm tiện ích của r.py (bộ chọn `a.lrow`, `price__per`, `hero__count`, chữ "Đã gửi yêu cầu", 410 cho hết hạn, nguồn mô tả `description_source='broker'`, tìm phông trong renter.css).
2. Nút trùng đổi tên (DUPUPDATE): L8 Q7 (2 ca): đổi nhãn "Cập nhật căn cũ" và sửa kỳ vọng "mất căn/duplicate_of" theo hành vi cập nhật.
3. Phí 30% theo nguồn khách (DEAL30): V8 V9 V10 (3 ca): dựng khách có yêu cầu TrueNest (renter_request) để deal tính phí.
4. Quy tắc mới khác: Z13 (KBBAR, cần mô phỏng visualViewport), L14 (MONEY2), L4 (cần `duplicate_action:"new"`), L10 (MISSFIX), Q6 (cần 30 bài khác nhau).

So với mốc 29/10 (105/114, 9 đỏ: L2 L9 S10 X3 X6 C2 V6 V1 R6): 8 trong 9 đỏ cũ nay đã xanh; R6 vẫn đỏ nhưng nay rõ nguyên nhân là bộ kiểm. 18 đỏ mới/cũ gồm 17 lỗi bộ kiểm + 1 lỗi sản phẩm (Q27).
