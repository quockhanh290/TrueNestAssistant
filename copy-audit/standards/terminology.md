# Thuật ngữ — TrueNest

Nguyên văn bảng thuật ngữ trong `legacy/TrueNest-bot-standard-copy.md`. Thuật ngữ mới cần chủ dự án quyết (xem `reports/PRODUCT_DECISIONS.md`).

## Thuật ngữ đã có căn cứ từ bản duyệt

| Thuật ngữ/nhãn | Mã duyệt | Ghi chú |
|---|---|---|
| Quản lý căn | D02.1.1 | Quản lý danh mục căn |
| Quản lý khách hàng | D02.1.2 | Quản lý hồ sơ khách |
| Tạo tin đăng | D02.1.3 | Tạo tin đăng; không lẫn tạo bài quảng cáo |
| Danh sách căn | D02.1.4 | Danh mục căn |
| Thêm khách hàng | D02.1.6 | Thêm khách |
| Danh sách khách hàng | D02.1.7 | Danh sách khách |
| Khách đang tìm nhà | D02.1.8 | Khách đang tìm nhà |
| ✍️ Tạo bài đăng | D02.1.12 | Viết bài từ căn đã lưu |
| 📅 Lịch xem nhà | D02.1.13 | Lịch xem nhà |
| 🤝 Kết nối môi giới | D02.1.14 | Kết nối môi giới |
| 💰 Hoa hồng | D02.1.15 | Hoa hồng; không đồng nhất phí giới thiệu |
| 💎 Premium | D02.1.17 | Tên gói |
| Tin nháp, còn thiếu thông tin | D04.7.31 | Tin nháp; không lẫn căn đã lưu |
| Đã cho thuê | D04.7.32 | Trạng thái căn |
| Đang thương lượng | D04.7.33 | Trạng thái căn |
| 💰 Đã đặt cọc | D05.3.18 | Nhãn nút trạng thái |
| ✅ Xác nhận còn trống | D05.3.19 | Nhãn xác nhận tình trạng |
| Có thể vào ở: {labels['availability']['label']} | D05.3.8 | Thời điểm có thể vào ở; không đồng nhất trạng thái |
| 📊 Mức độ hoàn thiện tin đăng: {score}% | D05.3.10 | Độ đầy đủ thông tin; không phải điểm uy tín |
| ❌ Xóa bộ lọc | D05.2.8 | Xóa toàn bộ bộ lọc |
| ❌ Bỏ điều kiện lọc này | D05.2.17 | Bỏ một tiêu chí |
| ⬅️ Về danh sách căn | D05.3.28 | Chỉ dùng khi đích là danh sách căn |

## Ghi chú kỹ thuật đã xác minh trong code (commit 18cb10ce)

- «Đã thuê» (mini app, bot khách) và «Đã cho thuê» (bảng thuật ngữ, D04.7.32) là CÙNG trạng thái `rented` trong cơ sở dữ liệu. Thống nhất hay không là câu hỏi PD-1, chưa quyết.
