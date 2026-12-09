# Lượt 2 — Mẫu tin nhắn (templates, template-new)

**Số câu cần duyệt: 28. Dòng dữ liệu bỏ qua: 23.**

| # | Chỗ hiện | Tiếng Việt | English | Nguồn |
|---|---|---|---|---|
| 1 | Mẫu tin, khung chọn khách | Chưa chọn khách | No client selected | app |
| 2 | Mẫu tin, khung chọn khách, mô tả | Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. | Blanks stay as [ ]. Tap to pick a client or a listing. | app |
| 3 | Mẫu tin, đầu mục | Mẫu có sẵn | Ready-made templates | app |
| 4 | Mẫu tin, dòng thêm | + Thêm mẫu › | + Add template › | app |
| 5 | Tên mẫu có sẵn 1 | Chào khách mới | Greet a new client | máy chủ (listings/templates_core.py) |
| 6 | Tên mẫu có sẵn 2 | Báo giá | Quote the price | máy chủ |
| 7 | Tên mẫu có sẵn 3 | Hẹn xem nhà | Schedule a viewing | máy chủ |
| 8 | Tên mẫu có sẵn 4 | Thương lượng | Negotiate the price | máy chủ |
| 9 | Tên mẫu có sẵn 5 | Hỏi sau khi xem | Follow up after a viewing | máy chủ |
| 10 | Tên mẫu có sẵn 6 | Chốt / giữ chỗ | Confirm / reserve | máy chủ |
| 11 | Tên mẫu có sẵn 7 | Căn đã có người thuê | Listing already rented | máy chủ |
| 12 | Tên mẫu có sẵn 8 | Nhắn lại khách im lặng | Re-engage a silent client | máy chủ |
| 13 | Nhãn trạng thái mẫu | Sẵn sàng gửi | Ready to send | app |
| 14 | Nhãn trạng thái mẫu | Còn {n} chỗ cần điền (n = 1 đến 4) | {n} blanks to fill in (một: 1 blank to fill in) | app (đang nối chuỗi) |
| 15 | Mẫu tin, đầu mục | Mẫu của bạn | Your templates | app |
| 16 | Mẫu tin, trạng thái rỗng | __ADDRESS__ chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu __ADDRESS__ hay dùng. | No custom templates yet. A custom template lets you send your favorite messages quickly. | app |
| 17 | Mẫu tin, nút chép, nhãn đọc màn hình (8 mẫu) | Sao chép mẫu {tên mẫu} | Copy template {name} | app (đang nối chuỗi; tên mẫu theo hàng 5 đến 12 hoặc tên tự đặt) |
| 18 | Thêm mẫu, tiêu đề | Thêm mẫu | Add template | app |
| 19 | Thêm mẫu, ô nhập | Tên mẫu | Template name | app |
| 20 | Thêm mẫu, đầu mục | Chèn chỗ cần điền | Insert a blank | app |
| 21 | Thêm mẫu, nhãn chèn (và aria) | Tên __ADDRESS__ | Your name | app (đang nối chuỗi) |
| 22 | Thêm mẫu, ghi chú | Bấm nhãn để chèn vào vị trí con trỏ. Khi dùng, nhãn được thay bằng thông tin thật của khách và căn. | Tap a label to insert it at the cursor. When the template is used, each label is replaced with the real client and listing details. | app |
| 23 | Thêm mẫu, xem trước rỗng | Nội dung mẫu sẽ hiện ở đây. | The template text will appear here. | app |
| 24 | Thêm mẫu, xem trước, ghi chú | Chỉ tô màu các chỗ cần điền. Câu điền thật xem ở trang chi tiết sau khi lưu. | Only the blanks are highlighted. See the filled-in message on the detail page after saving. | app |
| 25 | Thêm mẫu, nút đáy | Lưu mẫu | Save template | app |
| 26 | Thêm mẫu, ô chữ mờ (tên) | Ví dụ: Nhắc lịch xem nhà | e.g. Viewing reminder | app |
| 27 | Thêm mẫu, ô chữ mờ (nội dung) | Viết câu __ADDRESS__ hay gửi. Bấm nhãn bên dưới để chèn chỗ cần điền như tên khách, giá, giờ hẹn. | Write the message you usually send. Tap a label below to insert a blank such as the client's name, price or viewing time. | app |
| 28 | Thêm mẫu, nút chèn, nhãn đọc màn hình (7 nút) | Chèn {nhãn} (Tên khách, Tên bạn, Số phòng, Khu vực, Giá, Giờ, Ngày) | Insert {label} (Client name, Your name, Rooms, Area, Price, Time, Date) | app (nhãn đã có khoá, trừ «Tên bạn» ở hàng 21) |

## Dòng dữ liệu bỏ qua (23 dòng)
Nội dung 8 mẫu có sẵn, cắt thành từng đoạn quanh các chỗ cần điền: «Chào anh/chị! Em là …», «Dạ căn [số phòng] ở [khu vực] [giá]/tháng ạ…», «Dạ em dẫn anh/chị đi xem căn ở … vào [giờ] ngày [ngày]…», «Dạ giá chủ nhà đang đưa ra là…», «Dạ anh/chị thấy căn … hôm trước thế nào ạ?…», «Dạ để giữ căn … đặt cọc [tiền cọc]…», «… vừa có người thuê rồi ạ…», «Dạ em chào anh/chị, anh/chị còn đang tìm căn không ạ?…». Các dấu [số phòng], [khu vực], [giá], [giờ], [ngày], [tiền cọc] là chỗ trống trong mẫu. Đây là lời nhắn tiếng Việt môi giới gửi khách, không phải chữ giao diện. Tên môi giới (Nguyễn Hải Yến) là dữ liệu.

## Cần chủ dự án quyết
1. Nội dung 8 mẫu có sẵn: máy chủ ĐÃ có sẵn bản tiếng Anh cho từng mẫu (trường `content_en`). Mẫu gửi theo ngôn ngữ của khách. Ở màn danh sách mẫu, đề xuất tiếp tục hiện bản tiếng Việt (mặc định khi chưa chọn khách) và KHÔNG dịch trong bảng này; chủ dự án quyết có muốn khi giao diện là tiếng Anh thì danh sách hiện bản tiếng Anh không.
2. Tên 8 mẫu có sẵn (hàng 5 đến 12): hiện chỉ có tên Việt ở máy chủ; cần thêm trường tên tiếng Anh. Tên mẫu do môi giới tự đặt thì giữ nguyên.
3. «Chỗ cần điền» đề xuất dịch «blank». Phương án khác: «placeholder» (đúng kỹ thuật nhưng nặng chữ) hoặc «field». Chọn một và dùng thống nhất ở cả 8 chỗ.
4. «Tên bạn» (hàng 21) đề xuất hiện «Your name»; chưa có khoá, cần thêm khoá riêng.
