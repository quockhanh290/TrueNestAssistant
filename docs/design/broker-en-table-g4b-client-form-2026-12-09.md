# Bảng Việt → Anh: form Thêm khách / Sửa khách (09/12/2026)

**Khanh duyệt nguyên văn 09/12/2026.** Khanh quyết 09/12: đưa form khách vào lượt 1 (giống form căn). Các màn ngoài 6 nhóm (Cài đặt con, Hồ sơ, Hỗ trợ, Trợ giúp, Mẫu tin, Tiếp thị, Đã chia sẻ, Thanh toán, Dùng thử) để lượt sau.

Đo trên main bc2c4690: ảnh 390px bản Anh cho thấy form khách vẫn toàn tiếng Việt, vì form chưa đưa chữ qua T(). Đã thu 120 chữ hiện trên form (chữ, ô mờ, nhãn đọc màn hình). **64 chữ đã có bản Anh** trong `broker_text.py`, dùng lại nguyên (Loại nhà = Property type, Số phòng ngủ = Bedrooms, Ngày dọn vào = Move-in date, Dài hạn = Long term, Gấp = Urgent, 17 tiện ích, 7 trạng thái khách...). Dưới đây là các chữ còn thiếu.

Tên quận, phường, xã (Hải Châu, P. An Hải, X. Hòa Vang...) giữ nguyên tiếng Việt, như form căn.

| # | Chỗ hiện | Tiếng Việt | English |
|---|---|---|---|
| 1 | Tiêu đề form sửa | Sửa khách | Edit client |
| 2 | Khối dán tin: nhãn | Dán tin khách | Paste client message |
| 3 | Khối dán tin: chữ mờ | Dán tin của khách | Paste the client's message |
| 4 | Nút đọc tin | Đọc tin | Read message |
| 5 | Ô tên: chữ mờ | Tên gọi | Name |
| 6 | Nhãn | Giới tính | Gender |
| 7 | Chip giới tính | Nam | Male |
| 8 | Chip giới tính | Nữ | Female |
| 9 | Dưới ô Liên hệ khác | Mỗi dòng một kênh. | One channel per line. |
| 10 | Tiêu đề khối | Nhu cầu | Requirements |
| 11 | Nhãn | Ngân sách tối thiểu | Minimum budget |
| 12 | Nhãn | Ngân sách tối đa | Maximum budget |
| 13 | Nhãn | Khu vực (quận) | Area (district) |
| 14 | Nhãn | Loại thuê | Rental term |
| 15 | Nhãn | Thuê bao lâu (tháng) | Lease length (months) |
| 16 | Chip phòng ngủ ≥4 | 4PN+ | 4+ beds |
| 17 | Nhãn | Tiện ích cần có | Required amenities |
| 18 | Nhãn | View cần có | Required view |
| 19 | Ô thú cưng: chữ mờ | 1 mèo / không nuôi | 1 cat / no pets |
| 20 | Nhãn | Yêu cầu khác | Other requirements |
| 21 | Ô yêu cầu khác: chữ mờ | Gần biển, chỗ đậu ô tô | Near the beach, car parking |
| 22 | Nhãn | Không nhận tòa | Excluded buildings |
| 23 | Dưới ô Không nhận tòa | Căn trong các tòa này không được gợi ý cho khách. | Listings in these buildings won't be suggested to this client. |
| 24 | Dưới ô tòa | Mỗi dòng một tòa. | One building per line. |
| 25 | Nhãn | Mức khẩn | Urgency |
| 26 | Nhãn đọc màn hình của hàng chip | Mức độ ưu tiên | Priority |
| 27 | Chip mức khẩn | Bình thường | Normal |
| 28 | Chip mức khẩn | Thấp | Low |
| 29 | Tiêu đề khối (form sửa) | Trạng thái | Status |
| 30 | Nhãn (form sửa) | Trạng thái khách | Client status |
| 31 | Nút đáy | Lưu khách | Save client |
| 32 | Dòng tóm tắt nhu cầu (form sửa) | Sơn Trà, 2 PN, apartment, tối đa 18.000.000 | Sơn Trà, 2 beds, apartment, up to 18M |

Ghi chú:
- #7: chữ «Nam» trong từ điển đang là hướng South, nên chip giới tính dùng khoá riêng.
- #16: bản tự động hiện «4 beds+»; đề xuất «4+ beds». Tiêu đề và câu giải thích của hàng phụ 4/5/6/7+ đã duyệt cùng BEDS4: «At least how many bedrooms?», «Choosing {n} means the client accepts homes with {n} or more bedrooms.»
- #32: dòng ghép từ dữ liệu, dịch bằng khuôn có sẵn (số phòng, giá kiểu 18M).
- Câu báo lỗi, đang lưu, đã lưu của form: lúc code sẽ lộ thêm (test báo). Câu nào chưa có ở các bảng cũ sẽ đưa Khanh duyệt bổ sung như các nhóm trước.

## Bổ sung lúc code (Khanh duyệt cả 23 câu, 09/12/2026)

| # | Chỗ hiện | Tiếng Việt | English đề xuất |
|---|---|---|---|
| 1 | Dưới ô dán tin, sau khi đọc | Khu đọc được: {areas}. Chọn quận ở ô Khu vực để thay. | Areas found: {areas}. Choose a district in the Area field to replace them. |
| 2 | Nút Đọc tin lúc đang chạy | Đang đọc… | Reading… |
| 3 | Bấm Đọc tin khi ô trống | Chưa có tin để đọc. Dán tin nhắn của khách vào ô trên. | No message to read yet. Paste the client's message in the box above. |
| 4 | Sau câu lỗi mạng | Bấm Đọc tin để thử lại. | Tap Read message to try again. |
| 5 | Tin không đọc ra gì | Không đọc được khu, ngân sách hay số phòng từ tin này. Điền tay các ô dưới. | Couldn't find an area, budget or bedroom count in this message. Fill in the fields below. |
| 6 | Đọc xong | Đã điền sẵn từ tin nhắn. Kiểm tra lại rồi bấm Lưu khách. | Filled in from the message. Check it, then tap Save client. |
| 7 | Màn xong form thêm: tiêu đề | Đã lưu khách | Client saved |
| 8 | Màn xong form thêm: câu | {name} đã nằm trong danh sách khách. | {name} is now in your clients list. |
| 9 | Tên dự phòng khi chưa có tên | Khách mới | New client |
| 10 | Nút đáy màn xong | Xem khách | View client |
| 11 | Nút đáy màn xong | Thêm khách khác | Add another client |
| 12 | Băng báo trùng | Có thể trùng khách | Possible duplicate client |
| 13 | Dưới băng báo trùng | Bấm vào một khách để mở khách đó. | Tap a client to open them. |
| 14 | Nút dưới băng báo trùng | Vẫn tạo khách mới | Create new client anyway |
| 15 | Form sửa, ô ghi chú trống | Chưa có ghi chú. | No notes yet. |
| 16 | Màn xong form sửa | Đã cập nhật {n} mục của khách. | Updated {n} items. (1 mục: Updated 1 item.) |
| 17 | Lời mời ghi giao dịch khi đổi trạng thái | {name} vừa chuyển sang {status}. | {name} just moved to {status}. |
| 18 | Dự phòng của câu 17 | trạng thái đã chốt | a closed status |
| 19 | Trạng thái cũ trong ô chọn | {status} (cũ) | {status} (old) |
| 20 | Khách đã hủy | Đã hủy. Dùng Mở lại khách ở trang khách | Cancelled. Use Reopen client on the client page |
| 21 | Dưới ô Khu vực (form sửa) | Đang nhận các khu: {areas}. Chọn một quận ở đây sẽ thay cả danh sách; không chọn thì giữ nguyên. | Currently accepting: {areas}. Choosing a district here replaces the whole list; leave it empty to keep it. |
| 22 | Chữ ẩn trong câu lỗi/hết phiên | form thêm khách | client form |
| 23 | Trang chính, Hôm nay (số ít) | 1 tin chờ bạn xem | 1 item waiting for your review |

Ghi chú:
- Ô chữ mờ mẫu tên riêng giữ nguyên, không dịch: «Sun Ponte / The Filmore», «Hiyori», «Telegram @ten / Zalo 0905…», «09xx xxx xxx».
- Mục 32 của bảng chính («Sơn Trà, 2 PN, apartment, tối đa 18.000.000»): đây là tin gốc của khách trong dữ liệu mẫu, không phải chữ giao diện, nên không dịch.
- Sheet «Thêm ghi chú» dùng chung với màn khác, để lượt sau cùng các màn ngoài 6 nhóm.
