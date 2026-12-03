# Bảng duyệt câu chữ lượt 1a + 1b (VIEWINGTIME, 03/12/2026) — CHỜ DUYỆT

Câu dưới đây đều lấy từ `docs/spec/viewing-time-copy-2026-12-03.md`.
- Chỉ gồm câu của lượt 1a (lịch MG hiện căn, nút chép tin, kênh khách chọn, bắt chọn kênh) và lượt 1b (nguồn khách, «Thêm nhu cầu», căn tương tự phía MG).
- Không có câu của lượt 2 (Ember, /s/ sau đặt), lượt 3 (căn tương tự trên /s/), lượt 4 (luồng khách không ưng căn).
- Đã bỏ S5 (điền sẵn nhu cầu, Khanh bác 03/12).

Cách đọc biến:
- `{you}` là cách xưng hô MG đã chọn.
- `{ch}` là tên kênh: Zalo / WhatsApp / Telegram.
- `{at}` là giờ theo giờ Việt Nam.

| Mã | Chỗ hiện | vi | en |
|---|---|---|---|
| B1 | Tin bot báo đặt lịch / sau chốt, dòng căn | `🏠 {home} · {price}` | `🏠 {home} · {price}` |
| B2 | Tin bot + mini app, dòng địa chỉ | `📍 {addr}` | `📍 {addr}` |
| B3 | Nút chép tin (bot + mini app), khách chọn Zalo/WhatsApp/Telegram | `📋 Chép tin gửi {ch}` | `📋 Copy message for {ch}` |
| B3b | Nút chép tin, khách chọn Gọi | `📋 Chép tin gửi SMS` | `📋 Copy message for SMS` |
| B4 | Thông báo nhỏ khi chép xong (mini app) | `Đã chép. Dán vào {ch} gửi khách nhé.` | `Copied. Paste it into {ch} for the client.` |
| B5 | Thông báo nhỏ khi chép lỗi (mini app, hiện kèm tin để chọn tay) | `Chưa chép được, {you} giữ và chọn tin bên dưới.` | `Could not copy. Press and hold to select the text below.` |
| B6 | Dòng lịch xem v3, nhãn kênh khách chọn | `Khách chọn {ch}` (khách chọn Gọi: `Gọi`) | `Prefers {ch}` (Call: `Call`) |
| B7 | Chi tiết lịch xem v3, nhãn ô liên hệ | `Liên hệ` | `Contact` |
| B8 | Chi tiết lịch xem v3, nút mở kênh | `Nhắn {ch}` | `Message on {ch}` |
| B9 | Chi tiết lịch xem v3, khi số khách chưa mở | `Số hiện sau khi {you} xác nhận giờ` | `Number shows after you confirm the time` |
| B10 | Chi tiết lịch xem v3, buổi xem không gắn căn | `Chưa gắn căn` | `No home attached` |
| B11 | Chi tiết lịch xem v3, nhãn danh sách căn | `Căn sẽ xem` | `Homes to view` |
| M3 | Tin MG chép gửi khách sau khi chốt giờ (trang /s/ tiếng ko/zh/ru dùng bản en) | `Chào {name}, em chốt lịch xem nhà {at}.`<br>`🏠 {home} · {price}`<br>`📍 {addr}`<br>`Có gì {name} gọi em: {broker} {phone}.` | `Hi {name}, your viewing is confirmed for {at}.`<br>`🏠 {home} · {price}`<br>`📍 {addr}`<br>`Questions? Call me: {broker} {phone}.` |
| C1 | Trang /s/, lỗi dưới nhóm chọn kênh khi khách chưa chọn (cả lỗi máy chủ trả về) | `Chọn cách môi giới liên lạc với bạn.` | `Choose how the agent should contact you.` |
| S1 | Dòng khách + chi tiết khách v3, khách đến từ đặt lịch /s/ | `Đặt lịch qua trang chia sẻ · {home}` | `Booked via share page · {home}` |
| S2 | Dòng khách + chi tiết khách v3, khách có tiêu chí | `Có nhu cầu riêng` | `Has own requirements` |
| S3 | Dòng khách + chi tiết khách v3, khách không tiêu chí, không từ /s/ | `Chưa có nhu cầu` | `No requirements yet` |
| S4 | Chi tiết khách v3, nút thay «Đăng tìm liên môi giới» (mở form trống) | `Thêm nhu cầu` | `Add requirements` |
| S4b | Chi tiết khách v3, dòng gợi ý trên nút S4 | `Khách mới đặt lịch xem, chưa có nhu cầu. Thêm nhu cầu để tìm căn hợp và đăng tìm liên môi giới.` | `This client only booked a viewing. Add requirements to match homes and post to other agents.` |
| S6 | Chi tiết khách v3, tiêu đề mục căn tương tự (chỉ kho của chính MG) | `Căn tương tự căn khách đã đặt` | `Similar to the booked home` |
| S7 | Chi tiết khách v3, nút mở màn Chọn để gửi | `Chọn để gửi thêm` | `Pick more to send` |

Tổng: 21 câu. Bản ko/zh/ru của C1 có sẵn trong bảng copy gốc (mục C1).
