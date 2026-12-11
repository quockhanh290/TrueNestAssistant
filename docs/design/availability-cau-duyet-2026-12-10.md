# Câu chữ cần duyệt — «căn còn trống» (10/12/2026)

Nguồn: `docs/design/availability-spec-2026-12-10.md`, mục 9 «Câu mới cần Khanh duyệt nguyên văn». Chép nguyên văn, không sửa chữ, không dịch lại. Các câu «đã bỏ» (A1, A1b, A6, A14, A15, A24, A25, mẫu Q… trong `ui/availability-ask-2026-12-10/`) không đưa vào bảng.

`{ban}` = xưng hô MG theo luật chung (mặc định «bạn»). `{can}` = tên ngắn công khai của căn (không số nhà). Cầu Zalo/WA dùng cùng câu, nút đổi thành số để gõ (1 = Còn trống, 2 = Đã thuê).

| Mã | Hiện ở đâu (bot / mini app / Quản trị, màn nào) | Tiếng Việt | English |
|---|---|---|---|
| A1c | Bot, gửi cho MG chủ căn khi khách nói đã thuê (debrief, báo trên /s/); không đổi, không ẩn | Có khách vừa nói căn {can} đã có người thuê. Căn còn trống không ạ? | A client just said {can} has already been rented. Is it still available? |
| A2 | Bot / mini app, nút (câu hỏi sau khi chia sẻ, A13) | Đã thuê | Rented |
| A3 | Bot / mini app, nút (câu hỏi sau khi chia sẻ, A13) | Còn trống | Available |
| A4 (sửa) | Bot / mini app, sau khi MG bấm A3 | Đã ghi căn {can} còn trống ạ. | Saved: {can} is available. |
| A5 | Bot / mini app, sau khi MG bấm A2 | Đã chuyển căn {can} sang Đã thuê ạ. | {can} is now marked as rented. |
| A7 (sửa) | Bot / mini app, tin hỏi trước khi gửi (/send, link, /m/, Thư ký) | Trước khi gửi: {n} căn này còn trống cả chứ ạ? | Before sending: are all {n} listings still available? |
| A8 | Bot, nút; mini app, nút đáy chính của tấm hỏi khi chia sẻ | Còn trống cả {n} căn — gửi | All {n} available — send |
| A9 | Bot / mini app, nút cho mỗi căn trong tin hỏi khi chia sẻ | {can}: đã thuê | {can}: rented |
| A10 | Bot / mini app, sau khi MG bỏ các căn đã thuê | Đã bỏ {k} căn đã thuê, đang gửi {m} căn còn lại. | Removed {k} rented listings, sending the other {m}. |
| A11 | Bot / mini app, khi mọi căn đều đã thuê (không còn gì để gửi) | Cả {n} căn đã thuê nên không còn căn nào để gửi ạ. | All {n} listings are rented, so there's nothing left to send. |
| A12 | Bot / mini app, trạng thái đang xử lý sau khi bấm A8 | Đang xác nhận và gửi… | Confirming and sending… |
| A13 (sửa) | Bot, nhắn riêng MG sau khi gửi kiểu inline, kèm A3 / A2 | {ban} vừa gửi căn {can}. Căn còn trống không ạ? | You just sent {can}. Is it still available? |
| A16 | Bot, khi MG bấm nút của câu hỏi đã đóng | Câu hỏi này đã xong rồi ạ. | This question is already settled. |
| A17 | Quản trị, nhãn nhóm cài đặt | Căn còn trống | Listing availability |
| A18 (sửa) | Quản trị, gợi ý của tuỳ chọn lan trạng thái | Lan trạng thái giữa các tin cùng căn của môi giới khác lên kho TrueNest (≥ ảnh chung, giá gần nhau). Không đổi tin riêng của môi giới. | Share availability between matching listings of different brokers on the TrueNest catalogue (shared photos, close prices). Brokers' own listings are not changed. |
| A19 | Bot, mô tả kết quả Inline (dấu ⏳) | Cần xác nhận còn trống | Needs availability check |
| A20 | Quản trị, công tắc | Bật lan trạng thái căn | Turn on availability sharing |
| A21 (sửa) | Quản trị, ô thời hạn thẻ kho | Bài mới làm tươi thẻ kho trong | New posts refresh the catalogue card within |
| A22 | Quản trị, ngưỡng | Số ảnh chung tối thiểu | Minimum shared photos |
| A23 | Quản trị, ngưỡng | Giá lệch tối đa | Maximum price gap |
| A26 | Quản trị, ngưỡng | Gắn «chưa chắc» sau | Mark "uncertain" after |
| A27 | Quản trị, ngưỡng | Ẩn khỏi khách sau | Hide from clients after |
| A28 (mới) | Quản trị, ngưỡng / tuỳ chọn tự hiện lại thẻ kho | Tự hiện lại thẻ kho đã ẩn vì báo thuê khi có tin còn trống sau | Show a catalogue card hidden for a rental report again when it is confirmed available after |
| A29 (mới) | Quản trị, trang tuổi kho, lý do ẩn | Ẩn vì một môi giới báo đã thuê / đã cọc | Hidden: a broker reported it rented / deposited |
| A30 (mới) | Quản trị, trang tuổi kho, số đo | Thẻ kho ẩn vì báo thuê rồi hiện lại trong 7 ngày | Catalogue cards hidden for a rental report and shown again within 7 days |
| S1 (mới) | Mini app, Cài đặt, tên mục | Khi chia sẻ căn cho khách | When sharing listings with clients |
| S2 (mới) | Mini app, Cài đặt, lựa chọn mặc định | Hỏi còn trống | Ask if still available |
| S3 (mới) | Mini app, Cài đặt, lựa chọn | Luôn coi là còn trống | Always treat as available |
| S4 (mới) | Bot / mini app, nút trong câu hỏi A7 | Lần sau không hỏi nữa | Don't ask again |
| S5 (mới) | Bot, sau khi MG bấm S4 | Đã lưu: lần sau em không hỏi nữa. {ban} đổi lại trong Cài đặt nhé. | Saved: I won't ask again. You can change this in Settings. |
| S6 (mới) | Mini app, Cài đặt, dòng giải thích dưới S3 | Mỗi lần chia sẻ được tính là {ban} xác nhận căn còn trống. | Each share counts as you confirming the listing is available. |

---

## Tổng số

- **Tổng: 31 câu** (A1c, A2, A3, A4, A5, A7, A8, A9, A10, A11, A12, A13, A16, A17, A18, A19, A20, A21, A22, A23, A26, A27, A28, A29, A30, S1, S2, S3, S4, S5, S6).
- Ghi chú của đặc tả: A2/A3 có thể trùng khoá nút đã có; nếu trùng thì còn 29 câu. Điều này chưa kiểm.

## Mã đã bỏ (không đưa vào bảng)

- A1, A1b (câu hỏi B khi MG khác báo thuê / khách nói đã cọc)
- A6 (tự chuyển Đã thuê sau 3 ngày im)
- A14 (nhãn «Tạm ẩn — chờ xác nhận»)
- A15 (tuổi «từ tin cùng căn» trên căn riêng)
- A24 (Quản trị: coi là đã thuê sau khi im), A25 (Quản trị: hỏi trước khi gửi nếu quá N ngày)
- Mọi câu Q… trong `ui/availability-ask-2026-12-10/`
