# Thiết kế lại 05/11/2026: một hướng cho 6 màn (chỉ mẫu HTML tĩnh)

Chủ dự án giao toàn quyền thiết kế (05/11). Đây là bản làm lại từ đầu, không vá tiếp `mock-final-2026-11-04/`.
Dựng lại: `python build.py`, rồi `PYTHONIOENCODING=utf-8 python check.py` (cần máy chủ tĩnh cổng 8792).
Ảnh nằm trong `shots/`:
- `board-light.png`, `board-dark.png`: cả 6 màn cạnh nhau.
- `vs-<màn>.png`: bản cũ đặt cạnh bản mới.
- `<màn>-<sáng|tối>-<first|full>.png`: từng màn, khung đầu và toàn trang.

## Ý tưởng
**Mọi danh sách trong app viết giống danh sách chat của Telegram. Mỗi màn có đúng một chỗ để hành động.**

Môi giới mở Telegram hàng trăm lần mỗi ngày, nên đã quen đọc một dòng chat: ảnh hoặc avatar bên trái, tên, phần bên phải ghi giờ và huy hiệu. Bản cũ chồng thêm các thẻ to, mỗi thẻ có một hàng 3 nút. Hai thứ không cùng một ngôn ngữ, nên app nhìn nặng và rời rạc.

Bản mới chỉ dùng một kiểu dòng cho cả khách lẫn căn. Mỗi dòng có 3 hàng chữ, hàng nào cũng có phần trái và phần phải:

| | Phần trái | Phần phải |
|---|---|---|
| Hàng 1 | Tên | Giá, hoặc số ngày chưa liên hệ |
| Hàng 2 | Thông số | Trạng thái, hoặc huy hiệu "N căn hợp" |
| Hàng 3 | Địa chỉ hoặc ghi chú | Nhãn cảnh báo ("Thiếu 3", "Hợp 92") |

Mắt chỉ cần đọc dọc cột phải là thấy giá và tình trạng của cả danh sách.

## Quyết định chính và lý do
1. **Danh sách căn không còn hàng nút trên từng thẻ.**
   - Dòng cao 84px (thẻ cũ 153px). Khung đầu thấy trọn 7 căn, bản cũ chỉ 3.
   - Muốn gọi hoặc hẹn xem thì chạm dòng để mở chi tiết, các nút nằm ở đó.
   - Nút trên thẻ là chỗ bạn chê "nút to quá" và "dòng trống cạnh nút". Mình bỏ cả cụm thay vì thu nhỏ nút.
2. **Trang chính: dòng khách là lối vào việc gửi căn.**
   - Chạm dòng khách mở thẳng "Căn hợp với Chị Lan".
   - Bên phải dòng có số ngày chưa liên hệ (đổi màu cam khi từ 4 ngày) và huy hiệu "6 căn hợp", giống ô đếm tin chưa đọc của Telegram.
   - Không còn nút "Gửi căn" trên từng dòng. Trang chính vừa một màn, không phải cuộn.
3. **Căn hợp: chọn bằng ô tròn bên trái, gửi bằng nút đáy.**
   - Ô tròn giống chế độ chọn tin nhắn của Telegram.
   - Khi đã chọn, nút đáy "Gửi 2 căn cho Chị Lan" hiện ra. Chạm vào phần còn lại của dòng thì mở chi tiết căn.
   - Bỏ nút "Chọn nhiều", nút "Huỷ" và thanh dính ở đỉnh.
4. **Chi tiết căn xếp theo thứ tự câu hỏi của môi giới.**
   - Thứ tự: giá kèm trạng thái và điều khoản → tên, địa chỉ, so với giá thị trường → 4 thông số chính → hai số điện thoại → nhóm việc của căn (khách hợp, sửa, bài đăng).
   - Khối khách hợp gọn lại còn một dòng "7 khách ›" (bản cũ: 2 khách cộng 2 nút). Như vậy bỏ được giới hạn "chỉ 2 khách".
   - Biểu ngữ "Thiếu 3 mục" chuyển thành chữ cam ở dòng "Sửa thông tin".
   - Phần tra cứu (Hoạt động, Thông tin thêm) cách phía trên 40px, nên không có chữ nào lấp ló trên nút đáy.
5. **Nút đáy chi tiết có 2 nút bằng nhau: "Hẹn xem" (nền nhạt) và "Gửi cho khách" (nền đặc).** Free và Premium giống nhau trên màn này: theo quyết định gói 30/10, Free xem được khách hợp. Bản khoá cũ (mẫu 4/11 và pages-listings.js:635 `if (tier !== 'free')`) là sai so với quyết định đó; sửa ở R1.
6. **"Trang chia sẻ" và "Bài đăng" thành thanh phân đoạn ở đầu Quản lý căn**, thay cho hai nút to riêng.
7. **Nút nhỏ lại.**
   - Nút gọi nhìn thấy 36px, vùng bấm vẫn 44px. Ô chọn nhìn thấy 24px, vùng bấm 44px.
   - Nút đáy cao 46px. Nút chữ trong nội dung ("Chọn để gửi", "+ Thêm", "Xem cả 7") không có nền.

## ĐỀ XUẤT PHÁ LUẬT / đổi quyết định đã duyệt (cần chủ dự án duyệt)
| # | Luật hoặc quyết định cũ | Bản mới | Lý do | Bằng chứng |
|---|---|---|---|---|
| P1 | ≤2 chạm cho Gọi / Hẹn xem tính từ danh sách | Gọi và Hẹn xem nằm ở chi tiết: Quản lý căn → dòng → Gọi = 3 chạm đếm thô, hoặc 2 chạm nếu đếm "tới màn bắt đầu hành động" (cách đếm bạn quyết 5/11) | Thấy 7 căn thay vì 3; bỏ 18 nút lặp trong khung đầu | **Thiếu bằng chứng** về tần suất gọi từ danh sách so với từ chi tiết. Cổng đề xuất: đếm trong nhật ký liên hệ CONTACTLOG ở đợt thử |
| P2 | Trang danh sách không có nút đáy (CLAUDE.md A3) | Màn Căn hợp có nút đáy khi đã chọn | Màn này là màn chọn để gửi, giống một form chọn, không phải danh sách tra cứu | Telegram dùng cùng mẫu khi chọn tin để chuyển tiếp |
| P3 | Chi tiết chỉ một nút "Đặt lịch xem" (quyết 5/11) | Hai nút "Hẹn xem" và "Gửi cho khách" | Gửi là bước chạy vòng việc; khối khách hợp đã gọn thành một dòng nên cần lối gửi rõ | CLAUDE.md cho phép 2 nút chia đều |
| P4 | Khối khách hợp hiện tên khách và nút Gửi ngay trên chi tiết (4/11) | Một dòng "7 khách ›" | Gọn, không giới hạn 2 khách | Gửi cho Chị Lan từ chi tiết thêm 1 chạm |
| P5 | Trang chính: nút "Gửi căn" trên dòng khách | Chạm cả dòng | Bớt nút; vùng bấm to hơn | — |

## Số đo (390×844, tối; do `check.py` đo)
| Màn | Số đo |
|---|---|
| Danh sách | Dòng 84px, trọn 7 căn trong khung đầu (bản cũ: thẻ 153px, 3 căn) |
| Căn hợp | Trọn 6 căn và đầu trang khách (bản cũ: 4 căn) |
| Trang chính | Cao 844px, không phải cuộn |
| Chi tiết | Đáy thẻ liên hệ y = 579; đáy nhóm việc y = 751; nút đáy từ y = 775, cách 24px |

Cổng kiểm của `check.py`: **0 lỗi** trên 6 màn × sáng/tối × khổ 390 và 320. Các phép kiểm:
- **Màu:** không có mã hex hay rgb; mọi biến màu đều có định nghĩa trong token.
- **Chữ:** không chữ nào nhỏ hơn 12px; chữ trong nút không xuống dòng hay tràn; phần bên phải của dòng (giá, trạng thái) không bị cắt.
- **Bấm:** vùng bấm ≥ 44px và không chồng nhau. Chip lọc 36px là ngoại lệ có sẵn trong luật.
- **Bố cục:** không tràn ngang; nút đáy chỉ có ở chi tiết và ở Căn hợp khi đã chọn; hai nút đáy chia đều.
- **Phông:** giá dùng Be Vietnam Pro; JetBrains Mono chỉ dùng cho số điện thoại.
- **Sáng/tối:** ảnh sáng khác ảnh tối.

Phần cổng chưa làm:
- Chưa thử trên máy thật.
- Chưa chụp màn có bàn phím mở.
- Chưa có 4 trạng thái của từng màn (đang tải, rỗng, lỗi mạng, hết phiên).

## Dữ liệu
Trường có sẵn:
- `followups`: name, summary, days_since_update.
- `/api/client/<id>/matches`: match_score, warning_label, sent_label_vi.
- `get_listing_clients`: total.
- `market.insight_badge_text`.

Trường **còn thiếu**:
- Số căn hợp của mỗi khách trong `followups`, cho huy hiệu "6 căn hợp" ở trang chính.
- `landlord_phone` và cờ "số trong tin là số của chính mình".
- Số liệu thị trường trong API chi tiết căn.
- Số đếm theo từng chip lọc (hiện là số mẫu).
- Ngôn ngữ của bài đăng ("Tiếng Việt, English"; số mẫu).
