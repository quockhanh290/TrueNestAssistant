# Mẫu /kho K3c (18/11/2026): thêm trang chủ

Bản sao của `UI/mock-kho-2026-11-17/` (K3b đã duyệt, không sửa) kèm màn mới `screen=home` (mặc định khi mở).
Mở: `index.html?scheme=light|dark&lang=vi|en|ko|zh|ru&screen=home|list|detail|compare|login&state=data|loading|empty|error|429`.
Tham số riêng của home: `ht=apt|house|studio|villa` (loại nhà ở bảng giá), `safe=1` (mở khối an toàn), `scroll=price|method|policy|safety|end`.
Thanh điều khiển trên cùng chỉ để xem mẫu, không thuộc trang thật. Dữ liệu bịa; không gọi mạng.

Thứ tự home: hero (số căn, cập nhật hôm nay) > chip lọc nhanh + 3 căn mới nhất + nút "Xem tất cả" > Giá theo quận (chip loại nhà, bảng quận x PN, ô n<5 "chưa đủ dữ liệu", không dự phòng ô rộng hơn) > Cách TrueNest tính giá > Vì sao thấy giá thấp nhất > An toàn khi thuê (mở/thu gọn) > chân trang ngôn ngữ + ghi chú noindex.

Ngôn ngữ: vi và en viết đủ. ko/zh/ru chỉ dịch mẫu tiêu đề, nhãn khối, tên loại nhà, câu nguồn, nhãn trạng thái; các đoạn dài (mô tả hero, Cách tính giá, Vì sao giá thấp nhất, 5 gạch đầu dòng an toàn, câu "ô dưới 5 căn") rơi về tiếng Anh. Bản dịch chưa soát.

Chụp ảnh: Playwright (Chromium), viewport 390x844, scale 2, mở `index.html?bare=1&...` qua `python -m http.server` ở gốc repo (tokens.css và phông dùng đường dẫn tương đối tới webapp/static/v2).
