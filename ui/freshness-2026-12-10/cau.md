# BẢNG CHỐT vòng 7 — độ tươi của căn (10/12/2026). Tất cả CHƯA DUYỆT; xưng hô mặc định «bạn».
Chỉ gồm câu thật sự có trong ảnh 48–55. Câu các vòng trước không còn dùng đã bỏ (đồng hồ, «· còn n ngày», «hết ưu tiên hôm nay», «Cần nhắc», chú giải chấm màu…).
Placeholder (chỉnh được trong Quản trị): {p} = số ngày ưu tiên (mặc định 7) · {z} = số ngày tới khi ẩn (mặc định 21) · {w} = báo trước (mặc định 2) · {n} = số ngày kể từ lần xác nhận. Ảnh hiện số mặc định.
Màu chữ dòng «xác nhận…» theo tuổi: xanh 0 ≤ n ≤ {p}−{w}−1 (0–4) · vàng {p}−{w} ≤ n ≤ {p} (5–7) · đỏ {p}+1 ≤ n ≤ {z} (8–21).

| mã | vi | en | màn |
|---|---|---|---|
| fresh.ago | xác nhận {n} ngày trước | confirmed {n}d ago | Hàng 4 mỗi dòng căn (48–54), tô màu theo tuổi |
| fresh.agotoday | xác nhận hôm nay | confirmed today | Hàng 4 căn vừa xác nhận (n = 0), màu xanh |
| fresh.fall | {n} căn sắp hết ưu tiên | {n} listings losing priority soon | Trang chính H1, trong nhóm Hôm nay (55); n ở đây là số căn |
| fresh.btitle | Căn sắp hết ưu tiên | Listings losing priority | Tiêu đề màn xác nhận (52–54) |
| fresh.explain | Căn xác nhận còn trống trong {p} ngày được ưu tiên khi gợi ý cho khách. Quá {p} ngày, căn bị xếp sau căn mới xác nhận. Quá {z} ngày, căn không còn hiện cho khách. Bấm «Còn trống» để làm mới. | Listings confirmed as available within {p} days get priority when suggested to clients. After {p} days, a listing ranks behind newly confirmed ones. After {z} days, it's no longer shown to clients. Tap “Available” to refresh. | Khối giải thích đầu màn xác nhận |
| fresh.lgtxt | xanh: ưu tiên · vàng: sắp hết ưu tiên · đỏ: xếp sau · ẩn sau {z} ngày | green: priority · yellow: priority ending soon · red: ranked lower · hidden after {z} days | Chú giải dưới khối giải thích; các chữ xanh/vàng/đỏ tô đúng màu |
| fresh.faq | Xem thêm trong Hỏi đáp › | More in FAQ › | Cuối khối giải thích, mở trang Hỏi đáp |
| fresh.allavail | Còn trống cả {n} | All {n} still available | Nút đáy chính màn xác nhận (n = số căn) |
| admin.fresh.p | Số ngày ưu tiên sau khi xác nhận còn trống | Priority days after confirming availability | Quản trị, ô nhập {p} |
| admin.fresh.w | Báo sắp hết ưu tiên trước | Warn before priority ends | Quản trị, ô nhập {w} (ngày) |

Dùng lại nguyên văn từ broker_text.py: Còn trống/Available · Đã thuê/Rented · Quản lý căn/Listings · Quay lại/Back · Tất cả/All · Sắp trống/Available soon · và các nhãn trang chính hiện có.
Hai biến thể dòng hàng 4: V1 = chấm tròn đầu dòng cùng màu chữ (ảnh 48, 49, 52–54); V2 = bỏ chấm, chỉ tô màu chữ (ảnh 50, 51).