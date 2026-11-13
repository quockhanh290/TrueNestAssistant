# Trang kho + số giá thị trường — câu chữ (bản nháp 05/11)

> **CHỜ CHỦ DỰ ÁN DUYỆT.** Tiếng Anh làm chuẩn, kèm tiếng Việt (xưng hô [[You]] / [[you]] theo renter_text, không viết cứng "bạn"). Mẫu giao diện: `UI/mock-kho-2026-11-05/`. Số trong ví dụ là giả, dữ liệu giá chưa có.

## 1. Tin "chưa có đề xuất" lúc 2 giờ (đã gộp S3b, không còn tin riêng)
Gồm: câu chính, một dòng giá khu (bỏ hẳn dòng này khi ô dưới 10 tin hoặc chưa có bảng, không ghi "chưa đủ dữ liệu" trong tin), nút.
- EN: "No agent has sent a proposal yet. The TrueNest stock already has homes that match [[your]] request.
Typical price in this area: {beds}-bed in {area} is usually {p25}–{p75}/month, around {median} ({n} listings, last 30 days to {date}).
Want to browse them?" Button: **Browse matching homes**
- VI: "Chưa có môi giới nào gửi đề xuất. Kho TrueNest đã có sẵn các căn khớp yêu cầu của [[you]].
Giá phổ biến của khu: căn {beds}PN ở {khu} thường {p25}–{p75}/tháng, quanh mức {median} ({n} tin, 30 ngày tới {date}).
[[You]] muốn xem thử không?" Nút: **Xem căn trong kho**
- Không có dòng giá: bỏ dòng thứ hai, phần còn lại giữ nguyên.

## 2. Trang kho
| Chỗ | EN | VI |
|---|---|---|
| Tiêu đề màn | Homes that match your request | Căn khớp yêu cầu của [[you]] |
| Hướng dẫn | Tick the homes you want to view. The agents who list them will get your request. | Tích căn muốn xem. Môi giới có căn đó sẽ nhận yêu cầu. |
| Dòng sắp xếp | {n} homes · lowest price first, lowest price per home | {n} căn · giá thấp trước, giá thấp nhất mỗi căn |
| Giá trên dòng | from 10.5M/month | từ 10,5 tr/tháng |
| Đầu mục cuối | Listings with less detail | Tin chưa đầy đủ thông tin |
| Đang tải | Looking through the TrueNest stock… | Đang tìm trong kho TrueNest… |
| Rỗng | Title: No matching homes yet. Body: The stock has no home that fits [[your]] budget, area and bedrooms. Raising the budget or adding an area usually helps. Buttons: Edit request / Back to chat | Chưa có căn nào khớp. Kho chưa có căn hợp ngân sách, khu vực và số phòng ngủ của [[you]]. Nới ngân sách hoặc thêm khu vực thường cho nhiều căn hơn. Nút: Sửa yêu cầu / Quay lại tin nhắn |
| Lỗi mạng | Couldn't load the stock. The connection is unstable. [[Your]] request is safe. Button: Try again | Không tải được kho. Kết nối đang chập chờn. Yêu cầu của [[you]] vẫn còn nguyên. Nút: Thử lại |
| Hết phiên | Session expired. Close this page and reopen it from the bot's message. Button: Reopen | Phiên đã hết hạn. Hãy đóng rồi mở lại trang này từ tin nhắn của bot. Nút: Mở lại |

## 3. Nút đáy
- Chưa chọn: EN "Select homes to view" / VI "Chọn căn để xin xem" (nút xám)
- Đã chọn: EN "Ask to view {n} homes" (n=1: "Ask to view 1 home") / VI "Xin xem {n} căn"

## 4. S2 — dòng trên thẻ xác nhận nhu cầu
- EN: "Typical price in this area: {area}, {beds}-bed — around {median}/month, most {p25}–{p75} ({n} listings, last 30 days to {date})."
- VI: "Giá phổ biến của khu: {khu}, {beds}PN — quanh {median}/tháng, phần lớn {p25}–{p75} ({n} tin, 30 ngày tới {date})."

## 5. S6 — dòng vị thế giá trên thẻ căn (trang đề xuất)
Đề xuất ngưỡng: chênh = (giá căn − trung vị khu/số phòng) / trung vị (mốc gọi cho khách là "giá phổ biến của khu"). Dưới −5%: thấp hơn. Từ −5% đến +5%: gần bằng (chủ dự án duyệt 5/11). Trên +5%: cao hơn. Làm tròn số nguyên %. Cần ô dữ liệu ≥ 10 tin, không thì dùng mục 6.
| Dạng | EN | VI |
|---|---|---|
| Thấp hơn | {x}% below the typical price in this area | Thấp hơn giá phổ biến của khu {x}% |
| Gần bằng | About the typical price in this area | Gần bằng giá phổ biến của khu |
| Cao hơn | {x}% above the typical price in this area | Cao hơn giá phổ biến của khu {x}% |

## 6. Chưa đủ dữ liệu (ô dưới 10 tin hoặc chưa có bảng; dùng cho S2 và S6; tin 2 giờ thì bỏ dòng)
- EN: "Not enough price data for this area yet."
- VI: "Chưa đủ dữ liệu giá khu này."

## Còn mở
Chưa có.
