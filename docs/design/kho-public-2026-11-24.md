# Trang kho công khai `/kho` — mẫu duyệt 24/11/2026

**Quyết định:** Khanh nhắn "Duyệt ảnh kho công khai" (24/11/2026) = duyệt 11 ảnh mẫu `ui/mock-kho-public-2026-11-24/shots/01–11`
(nhánh `claude/kho-web-review-1769d0`, commit 88c10a0b). Review + bảng so sánh: `.coord/kho-web-review-24-11/review.md`.
Mẫu này thay phần **bố cục** của mẫu KHO-V3 (`ui/mock-kho-v3-2026-11-23`) cho trang danh sách và chi tiết; trang chủ `/kho`
và màn So sánh giữ như KHO-V3. Câu chữ và luật đã duyệt trước vẫn giữ (decision 78 "nhiều giá", nút "Xin xem" gửi mọi môi giới,
nút xám khi chưa nhận yêu cầu, bản đồ mức phường D13/D34, không hiện số điện thoại).

## Bản đồ trang (khách web, không cần Telegram)
| Trang | Đường dẫn | Mẫu | Chạm từ `/kho` |
|---|---|---|---|
| Trang chủ kho | `/kho` | KHO-V3 (giữ) | 0 |
| Danh sách | `/kho?view=list&district=&beds=&price=&type=&sort=` | ảnh 01, 02, 06 | 1 |
| 4 trạng thái danh sách | cùng đường dẫn | ảnh 08 đang tải, 09 rỗng, 10 lỗi mạng, 11 bị chặn 429 | 1 |
| Chi tiết căn | `/kho/<id>` | ảnh 03, 04, 05, 07 | 2 (Danh sách › thẻ căn) |
| So sánh | `/kho?view=compare` | KHO-V3 (giữ) | 2 |
| Xin xem (mở bot khách) | `t.me/<bot khách>?start=<mã căn>` | nút đáy chi tiết | 3 = 2 tới màn bắt đầu + chạm nút |
| Nhờ bot báo khi có căn | `t.me/<bot khách>?start=kn_...` | nút ở trạng thái rỗng (ảnh 09) | 2 |

## Điểm chốt của mẫu
- Điện thoại: giá + nút trong khung đầu 390×844; thanh ghim đáy = giá + "Xin xem". Desktop ≥ 960px: ảnh 1 lớn + 2 nhỏ (ô cuối "+N"),
  cột phải ghim (giá, cần có khi nhận nhà, ngày trống, môi giới, nút).
- Dưới giá: hàng nhãn (loại nhà, nội thất, trống từ) + hàng Lưu / So sánh / Chia sẻ + 4 ô số (PN, WC, m², nội thất).
- Khối mới "Chi phí vào ở" = giá × tháng trả trước + giá × tháng cọc (chỉ hiện khi biết số tháng cọc).
- Danh sách: thẻ ảnh lớn (giá trên ảnh), desktop cột lọc trái + lưới 3 cột; trạng thái không phải "có kết quả/rỗng" thì không hiện số đếm.
- Trạng thái rỗng có 2 nút: "Bỏ bớt lọc" và "Nhờ bot báo khi có căn" (Khanh duyệt 24/11): mở bot khách, lưu nhu cầu theo bộ lọc đang chọn.
- Chưa có dữ liệu nên chưa làm: căn tương tự, điểm gần nhà, quy đổi USD, ảnh/số năm của môi giới, lọc theo ngày trống.
