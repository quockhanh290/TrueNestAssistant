# Danh sách thử trên Telegram thật — luồng môi giới (4/11/2026)

Thử trên điện thoại, khoảng 15–20 phút. Các mục sắp theo thứ tự thử liền mạch: mục trước tạo dữ liệu cho mục sau.
Tất cả đã deploy nhưng CHƯA ai thử máy thật (commit nào cũng ghi "Not opened in real Telegram").
Bài mẫu bên dưới là chữ tự bịa, không có số điện thoại thật. Nếu bot hỏi số điện thoại, gõ 0900000000.

## Bảng tóm tắt

| # | Việc thử | Mã lượt | Bằng chứng hành vi |
|---|----------|---------|--------------------|
| 1 | Dán một bài, AI đọc loại nhà, số phòng ngủ, ngày trống | AIFIELDS, PARSEFIX | Có (số đo); "bot thật có gọi AI không" chưa chứng minh |
| 2 | Vuốt-trả lời thẻ tóm tắt để bổ sung giá/trường thiếu | REPLYJOIN | Có |
| 3 | Forward album ảnh không chữ rồi forward chữ ngay sau | FWDSPLIT, FWDALBUM | Có |
| 4 | Forward album khi đang có căn đăng chưa tới 2 giờ | FWDSPLIT | Có |
| 5 | Ảnh trễ tới sau album | INTAKE2 | Có (còn một khe hở đã ghi) |
| 6 | Dán hai bài liên tiếp / bài trùng / tin cần thuê | INTAKE2 | Có |
| 7 | Câu "đang thuê đến 15/12" cho ngày trống | BF2 | Có |
| 8 | Ô tiền mini app: nút "tr", "k"; phí quản lý gõ số nhỏ | MONEY2 | Có |
| 9 | Chi tiết căn mini app: dòng "+ Chưa có", thanh ngôn ngữ | UIPOLISH7 | Có |
| 10 | Bài đăng ngoại ngữ: dịch lỗi thì không lưu | POSTLANG, FWDFIX | Một phần (thiếu) |

## Bài mẫu dùng chung (dán nguyên văn)

BÀI A (đủ thông tin):
```
Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, phường Mỹ An, quận Ngũ Hành Sơn.
Giá 12tr/tháng, đã gồm phí quản lý. Full nội thất, có ban công, thang máy, cho nuôi thú cưng.
Trống từ 15/11. Liên hệ: 0900000000
```
BÀI B (thiếu giá, để thử bổ sung):
```
Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công. Trống ngay.
```
BÀI C (để thử album, xếp hàng, trùng):
```
Cho thuê nhà nguyên căn 3 phòng ngủ đường Nguyễn Văn Thoại, giá 18tr/tháng, sân đậu ô tô, trống từ 1/12. Liên hệ 0900000000
```

## Chuẩn bị chung
- Bot đang chạy bản commit mới nhất (nhờ Claude xác nhận trước khi bắt đầu).
- Dùng tài khoản môi giới của Khanh. Mở sẵn một nhóm Telegram nhỏ (chỉ Khanh) để forward từ nhóm.
- Chuẩn bị 4–5 ảnh bất kỳ trong điện thoại. Trong nhóm, đăng sẵn album 3 ảnh không chú thích, và BÀI C làm tin chữ riêng.

---

## 1. Dán một bài, AI đọc loại nhà / phòng ngủ / ngày trống (AIFIELDS, PARSEFIX)
**Chuẩn bị:** không cần.
**Các bước:**
1. Dán BÀI A vào bot (không ảnh).
2. Gửi 1 ảnh khi bot nhắn chờ ảnh.
3. Xem thẻ tóm tắt bot gửi lại ("Em tóm tắt lại tin này nhé").
**Mong đợi:** thẻ có loại nhà là căn hộ, 2 phòng ngủ, ngày trống 15/11 (đúng năm), giá 12tr, đường Võ Nguyên Giáp. Cuối cùng một tin "Đã lưu ✅ (...)".
**Nếu sai:** chụp thẻ tóm tắt và chụp bài đã dán (để biết trường nào đọc sai).
**Log Claude tìm:** `listing_ai call seconds=… input_tokens=… cost_usd=…` ngay sau lúc dán, và `intake text uid=…`. Không có dòng `listing_ai call` nghĩa là bot đang đọc bằng bộ luật dự phòng, không phải AI.

## 2. Vuốt-trả lời thẻ tóm tắt để bổ sung (REPLYJOIN)
**Chuẩn bị:** dùng BÀI B (thiếu giá).
**Các bước:**
1. Dán BÀI B, gửi 1 ảnh. Bot gửi thẻ "Em tóm tắt lại tin này nhé" có dòng giá còn thiếu.
2. Vuốt ngang (swipe-reply) đúng thẻ tóm tắt đó, gõ: `Giá 5,9tr`
3. Vuốt-trả lời thẻ lần nữa bằng: `2 phòng ngủ đường Hồ Nghinh`
4. Đối chứng: gửi `Giá 5,9tr` KHÔNG vuốt-trả lời thẻ nào.
5. (Tuỳ chọn, thử "sau khi khởi động lại": nhờ Claude khởi động lại bot rồi vuốt-trả lời thẻ cũ bằng `Giá 6tr`.)
**Mong đợi:** bước 2, 3, 5: bot trả "Em cập nhật rồi nhé ✓" kèm thẻ mới có giá. KHÔNG ra "Em nhận bài mới rồi…", không tạo nháp riêng, không báo "quá ngắn". Trường đã có giá trị không bị ghi đè (bước 5 sau bước 2: giá vẫn là 5,9tr). Bước 4: đi đường cũ (bài mới hoặc báo quá ngắn), đó là đúng. Thẻ chỉ nhớ 7 ngày.
**Nếu sai:** chụp đoạn chat từ thẻ tóm tắt tới câu trả lời của bot.
**Log:** `intake text uid=… <shape>` có dấu hiệu reply; không có dòng tạo nháp mới. Nếu AI đọc thì thêm `listing_ai call`.

## 3. Forward album không chữ rồi forward chữ (FWDSPLIT, FWDALBUM)
**Chuẩn bị:** chưa có căn nào đăng trong 2 giờ gần nhất (nếu có, làm mục 4 thay). Đây là đúng ca thật của Khanh ngày 3/11 (album 10 ảnh, chữ tới 4,5 giây sau).
**Các bước:**
1. Trong nhóm thử, chọn album 3 ảnh rồi forward tới bot.
2. Trong 2–5 giây sau, forward tiếp BÀI C (tin chữ riêng).
3. Đợi khoảng 10 giây.
**Mong đợi:** MỘT căn duy nhất: BÀI C có đủ 3 ảnh, thẻ tóm tắt ghi số ảnh. Bot KHÔNG hỏi "Ảnh này cho tin … phải không?". Bot không nhắn ngay "Nhận 3 ảnh! … gửi thêm text mô tả" (dòng này đã bỏ vì từng gây hiểu nhầm); nếu 5 giây không có chữ thì mới giữ ảnh và xin chữ.
**Nếu sai:** chụp toàn bộ tin bot trả từ lúc forward.
**Log:** ba dòng `intake photo uid=…` cùng media_group_id, forward_origin khác none; một dòng `intake text uid=…`. Không thấy hai nháp tách riêng.

## 4. Forward album khi đang có căn đăng chưa tới 2 giờ (FWDSPLIT)
**Chuẩn bị:** căn vừa lưu ở mục 1 hoặc 3.
**Các bước:** forward một album 3 ảnh khác (không chữ), rồi forward một tin chữ khác (đổi giá hoặc đường của BÀI A để phân biệt).
**Mong đợi:** ra căn MỚI; ảnh không dính vào căn cũ; bot KHÔNG hỏi "Ảnh này cho tin … phải không". Đối chứng: gửi 1 ảnh đơn, không phải album, không forward, thì bot vẫn có thể hỏi "Ảnh này cho tin … phải không?", đó là đúng.
**Nếu sai:** chụp câu hỏi của bot và danh sách căn trong mini app để thấy ảnh nằm ở căn nào.
**Log:** `intake photo uid=…` nhiều dòng; Claude đếm số căn mới tạo trong DB.

## 5. Ảnh trễ sau album (INTAKE2, INTAKE2GAP)
**Chuẩn bị:** nối từ mục 3 hoặc 4.
**Các bước:** ngay sau khi bot lưu căn (thẻ đã hiện), gửi thêm 1 ảnh đơn trong 1–2 phút.
**Mong đợi:** ảnh trễ vào đúng căn vừa tạo (số ảnh cộng 1), không vào căn cũ hơn. Nếu căn đó đã bị xoá, bot nói một câu và không thêm ảnh vào đâu.
**Ghi chú:** commit INTAKE2 ghi một khe hở còn lại: bot khởi động lại đúng giữa lúc bài thành căn và ảnh trễ tới. Đừng thử khởi động lại ở bước này; chỉ báo nếu gặp.
**Nếu sai:** chụp thẻ và màn chi tiết căn (số ảnh).
**Log:** `intake photo uid=…`; Claude tìm dòng retarget album.

## 6. Hai bài liên tiếp, bài trùng, tin cần thuê (INTAKE2)
**Các bước:**
1. Dán BÀI A rồi dán ngay BÀI C, không đợi bot trả lời.
2. Sau khi căn đã lưu, dán lại BÀI A.
3. Dán tin cần thuê: `Cần thuê căn hộ 2 phòng ngủ khu Mỹ Khê, ngân sách 10tr, dọn vào đầu tháng 12`
**Mong đợi:** (1) bài thứ hai xếp hàng sau bài đầu, không bị nuốt, không bị coi là bổ sung của bài một; ra hai căn đúng thứ tự. (2) bot báo "Tin này có vẻ giống tin …" và cho chọn lưu dạng trùng hoặc gộp; chọn lưu trùng thấy "Ok ạ, em đã lưu tin này dạng trùng để tham khảo 🔗". (3) bot đề nghị thêm khách thay vì tạo căn.
**Nếu sai:** chụp từng tin của bot theo thứ tự.
**Log:** hai dòng `intake text uid=…` gần nhau; Claude đối chiếu thứ tự hàng đợi.

## 7. "Đang thuê đến 15/12" cho ngày trống (BF2)
**Chuẩn bị:** một căn còn thiếu ngày trống (BÀI B, không ghi ngày).
**Các bước:** khi bot hỏi ngày trống (hoặc vuốt-trả lời thẻ như mục 2), trả lời `khách đang thuê tới 15/12`. Ở một căn khác thử `hết hợp đồng tháng 12`.
**Mong đợi:** ngày trống 15/12; "tháng 12" một mình thành ngày 1/12. Câu ngắn kiểu này đi vào căn đang chờ; còn dán nguyên bài mới có cụm đó thì vẫn là bài mới. Khi căn không còn chỗ cho ảnh đang giữ, bot giữ ảnh và hỏi để đâu, không còn "Đã thêm 0 ảnh".
**Nếu sai:** chụp thẻ tóm tắt và câu bot hỏi.
**Log:** không có dòng riêng; Claude đối chiếu ngày lưu trong DB.

## 8. Ô tiền mini app: nút "tr", "k" (MONEY2)
**Chuẩn bị:** mini app → Quản lý căn → một căn → sửa giá (giao diện tiếng Việt).
**Các bước:**
1. Dưới mỗi ô tiền có hai nút nhỏ "tr" và "k". Gõ `12` rồi chạm "tr"; gõ `500` rồi chạm "k".
2. Ở ô phí quản lý: gõ `5` rồi lưu; sau đó gõ `500` rồi lưu.
3. Trong bot, khi bot hỏi giá, trả lời `12tr cọc 1 tháng`.
**Mong đợi:** nút nối đơn vị giống gõ tay ("12tr", "500k"). Phí `5` được hỏi lại theo triệu; phí `500` hỏi lại theo nghìn (dạng "… chưa rõ: ý anh là 500 nghìn/tháng phải không?"). Câu `12tr cọc 1 tháng` bị hỏi lại, không bị đọc bừa thành một con số. Số đã lưu không bao giờ bị hỏi lại.
**Nếu sai:** chụp ô tiền khi bàn phím số đang mở (xem nút có bị che không) và câu bot hỏi lại.
**Log:** không có cho mini app; Claude kiểm giá lưu trong DB.

## 9. Chi tiết căn mini app: "+ Chưa có" và thanh ngôn ngữ (UIPOLISH7)
**Các bước:**
1. Mở chi tiết một căn thiếu dữ liệu (căn từ BÀI B).
2. Chạm dòng ghi "+ Chưa có".
3. Vào Công cụ → Bài đăng sẵn → một căn → thanh chọn ngôn ngữ bài đăng.
**Mong đợi:** không còn chữ "Không xác định"; dòng "+ Chưa có" mở đúng form sửa của chính trường đó; thanh ngôn ngữ xuống hai hàng, không tràn ngang ở khổ 390px; các khối không dính nhau; nút đáy không che nội dung cuối.
**Nếu sai:** chụp toàn màn hình.
**Log:** không (giao diện).

## 10. Bài đăng ngoại ngữ, dịch lỗi thì không lưu (POSTLANG, FWDFIX)
**Chuẩn bị:** căn có đủ mô tả (mục 1).
**Các bước:** Bài đăng sẵn → chọn căn → tạo bài tiếng Anh (hoặc Hàn). Sửa mô tả tiếng Việt rồi xem lại bài tiếng Anh. Nếu sửa tay bản tiếng Anh, sửa tiếp bản tiếng Việt.
**Mong đợi (suy từ test, chưa có câu bot cụ thể):** bài ngoại ngữ do Claude dịch, không dùng nơi dịch khác; dịch lỗi thì KHÔNG lưu gì và báo lỗi; bản tiếng Anh đã sửa tay không bị lần sửa tiếng Việt ghi đè (được đánh dấu "cũ" cho tới khi tạo lại); địa danh bỏ dấu.
**Nếu sai:** chụp bài đăng và dòng báo lỗi.
**Log:** Claude tìm dòng gọi dịch và lỗi trong bot.log.

---

## Việc Claude làm sau khi Khanh thử
1. `grep "intake " bot.log` theo giờ: đối chiếu số dòng `intake photo` / `intake text` với số lần gửi. Log chỉ ghi hình dạng tin (loại, media_group_id, forward_origin, reply, độ dài, kích cỡ ảnh), không ghi nội dung.
2. `grep "listing_ai call" bot.log`: có hay không, chi phí. Không có dòng nào sau mục 1 thì AIFIELDS chưa chạy trên bot thật.
3. Đếm căn mới trong DB so với kỳ vọng: mục 3 một căn, mục 4 một căn mới, mục 6 hai căn cộng một bản trùng.

## Ghi chú thiếu bằng chứng
- AIFIELDS: bot.log ngày 3/11 chưa có lần dán nào, nên việc bot thật có gọi AI chưa kiểm chứng; mục 1 chính là phép kiểm đó.
- POSTLANG / FWDFIX (mục 10): hành vi suy từ tên test và mô tả commit; không tìm được câu bot cụ thể để trích. FWDFIX phần lớn đã được FWDALBUM/FWDSPLIT thay thế nên không có mục riêng; câu hỏi "nguồn forward" (sim Q30) còn đỏ, cần quyết định của chủ dự án.
- Mục 6 và 7: câu bot chính xác của nhánh "gộp" và của câu giữ ảnh chưa đối chiếu từng chữ.
- Tên các thẻ trong phần hình dạng log (ví dụ dấu reply) chưa đối chiếu từng chữ với msg_shape.py; dòng gốc là `intake photo uid=… <shape>` và `intake text uid=… <shape>`.
- Mục 9: chưa tìm được đường bấm tới màn /send/clients rỗng nên bỏ khỏi danh sách.
