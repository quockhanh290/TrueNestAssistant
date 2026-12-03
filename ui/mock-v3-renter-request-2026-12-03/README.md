# Mẫu v3: màn "Sửa nhu cầu thuê" thêm Thời hạn thuê + Nội thất (03/12/2026)

Mục đích: Khanh chọn phương án A ngày 03/12: màn sửa nhu cầu của khách thêm 2 ô, Thời hạn thuê và Nội thất. Chưa code app. Chép từ `../mock-v3-renter-2026-11-28/`, chỉ đổi hàm `request()` trong `r3.js` (màn 05a, nay dịch đủ vi/en) và `tools/shoot.py` (chỉ chụp 05a).

Thứ tự ô nhóm "Chỉnh sửa": Ngân sách, Phòng ngủ, Khu vực, Ngày dọn vào, **Thời hạn thuê**, **Nội thất**, Thú cưng. Thẻ tóm tắt đầu màn thêm 2 chip: icon đồng hồ "12 tháng+" và icon nhà "Đủ nội thất".

## Ảnh (png/, 390x844 @2x)
- `05a-nhu-cau-sua-sang.png`, `05a-nhu-cau-sua-toi.png` (tiếng Việt)
- `05a-nhu-cau-sua-tieng-anh-sang.png`
- `05a-nhu-cau-sua-cuon-sang.png` (cuộn tới ô Thời hạn thuê, thấy cả 2 ô mới)

## Câu chữ nguyên văn (vi / en)
- Thời hạn thuê / Lease length: Dưới 6 tháng / Under 6 months; 6–11 tháng / 6–11 months; Từ 12 tháng / 12 months or more (chọn sẵn "Từ 12 tháng")
- Nội thất / Furnishing: Đủ nội thất / Fully furnished; Cơ bản / Basic; Không cần / Unfurnished is fine (chọn sẵn "Đủ nội thất")
- Chip tóm tắt: 12 tháng+ / 12+ months; Đủ nội thất / Furnished

## Kết quả phép kiểm (python tools/shoot.py)
4 ảnh, 0 lỗi: không mã hex, không URL ngoài, khối data-q=main nằm trong khung đầu (đáy 278 < 844 - nút đáy), 1 nút đáy, không tab/FAB, không tràn ngang, phông nạp, không lỗi JS.
Lưu ý: ở khung đầu 2 ô mới nằm dưới nếp gấp (cuộn mới thấy); câu hỏi chính của màn vẫn trả lời được không cần cuộn.

## Khanh DUYỆT 03/12/2026 (popup): mẫu này + câu chữ dưới đây, nguyên văn
Mẫu 390px: UI/mock-v3-renter-request-2026-12-03/png/ (4 ảnh, kiểm 0 lỗi). Thêm hai ô Thời hạn thuê và Nội thất.
Chưa kiểm: phần đệm đáy của ô cuối cùng. Ảnh cuộn chỉ cho thấy ô Thú cưng nằm dưới nút đáy khi trang chưa cuộn hết.

Câu chữ mới (bản nháp, chờ Khanh duyệt; ru/zh/ko dịch sau và kiểm bằng dịch ngược mù):
1. Câu "tự viết" (ask_text):
   vi: «[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn. Càng chi tiết, căn gửi tới càng sát. Ví dụ: "Căn hộ 2PN ở Sơn Trà, tối đa 15 triệu, đủ nội thất, vào ở đầu tháng 1, thuê 12 tháng, có nuôi chó nhỏ, gần biển, yên tĩnh."»
   en: «Write your full rental request in one message. The more detail, the closer the homes we send. For example: "2-bedroom apartment in Son Tra, up to 15 million, fully furnished, move in early January, 12-month lease, I have a small dog, near the beach, quiet."»
2. Bước mới "ngày vào" trên đường nút, đặt sau bước khu vực:
   vi: «[[You]] muốn vào ở khi nào?» với 4 nút [Trong tháng này] [Tháng sau] [Sau nữa] [Chưa rõ]
   en: «When would you like to move in?» với 4 nút [This month] [Next month] [Later] [Not sure]
   Cách quy ra ngày: Trong tháng này = hôm nay; Tháng sau = ngày 1 tháng sau; Sau nữa = ngày 1 của tháng thứ hai sau đó; Chưa rõ = để trống.
3. Dòng "Đã ghi thêm" trên thẻ xác nhận nay thêm các mục sau:
   - nội thất: «đủ nội thất / nội thất cơ bản / nhà trống» (en: «fully furnished / basic furniture / unfurnished»);
   - loại nhà: dùng nhãn sẵn có;
   - ngân sách tối thiểu: «từ {X}»;
   - 9 ý "Khách cần thêm": dùng nhãn đã duyệt.
   Sửa luôn lỗi thiếu dấu cách trong câu tiếng Việt «Đã ghi thêm:{extras}».
4. Màn sửa: nhãn «Thời hạn thuê» với 3 chip [Dưới 6 tháng] [6–11 tháng] [Từ 12 tháng]; nhãn «Nội thất» với 3 chip [Đủ nội thất] [Cơ bản] [Không cần].
   Bản en: Lease length (Under 6 months / 6–11 months / 12 months or more); Furnishing (Fully furnished / Basic / Unfurnished is fine).
   Bản tiếng Anh của các chữ cũ trên màn này do agent dựng mẫu tự đặt, cũng cần duyệt.

9 ý "Khách cần thêm": AI đọc ở cả 5 thứ tiếng, lưu vào yêu cầu, hiện trên thẻ xác nhận; màn sửa chưa có chip (chờ đo sau phương án A).

## Thêm 03/12 (Khanh chốt qua điều phối): nhóm chip 9 ý «Khách cần thêm» trên màn sửa, ngay trong A
- Ô mới nằm sau Thú cưng. 9 chip chọn nhiều, nhãn vi/en theo bộ đã duyệt 30/11 (`db/softreq.py:28-39`).
- Ảnh: `05a-nhu-cau-sua-mong-muon-sang/-toi/-tieng-anh-sang.png`, `05a-nhu-cau-sua-cuoi-trang-sang.png`.
- Kiểm 8 ảnh, 0 lỗi. Ô cuối cách đỉnh nút đáy 27px.
- **Khanh DUYỆT nguyên văn 03/12 (popup qua điều phối)** tiêu đề nhóm + dòng phụ bản chặt:
  - vi «Mong muốn thêm» · «Khi có căn hợp, môi giới sẽ được hỏi căn có đáp ứng không. Chạm để thêm hoặc bỏ.»
  - en «Also important to you» · «When a home fits, its agent is asked whether it meets these. Tap to add or remove.»
  - Bản nháp ru/zh/ko của tiêu đề và 9 nhãn nằm trong báo cáo ở thư mục ghi chú. Kiểm bằng dịch ngược mù.
