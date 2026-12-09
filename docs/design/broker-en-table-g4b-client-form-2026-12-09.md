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
