# Lịch sử căn — đề xuất hiển thị (LISTINGHIST bước 3, 06/12/2026)

Trạng thái: **đề xuất, chưa có code giao diện.** Điều phối báo đêm 06/12: Khanh duyệt trước hướng này.
**Mọi câu chữ vi + en trong tệp này là câu mới — chờ Khanh duyệt sáng** (chưa được dùng nguyên văn ở đâu).
Dữ liệu đã có từ bước 1–2: mỗi lần căn đổi một trường, máy ghi một dòng gồm giá trị cũ → mới, giờ đổi, nguồn
đổi và người đổi. Màn Quản trị đọc qua `GET /api/admin/listings/{id}/history`.

Nguồn đổi có sáu loại cố định:

| Mã | Tên hiện cho Quản trị (vi) | (en) | Nghĩa |
|---|---|---|---|
| `broker_edit` | Môi giới tự sửa | Broker edit | Môi giới sửa trong app hoặc bot, đổi trạng thái, xác nhận còn trống |
| `dedup_merge` | Gom căn trùng | Duplicate merge | TrueNest gộp tin trùng: cập nhật căn trùng, gắn «trùng với», gộp thẻ kho «Cùng căn» |
| `ai_reparse` | AI đọc lại tin | AI re-read | Máy đọc lại chữ của tin và thêm tiện ích |
| `admin` | Quản trị | Admin | Khanh đổi (ví dụ đổi trạng thái từ bot ops) |
| `system` | Hệ thống tự động | System | Việc máy tự chạy (hết hạn, chuyển dữ liệu) |
| `unknown` | Chưa rõ nguồn | Unknown source | Đường ghi chưa gắn nguồn; máy không đoán |

---

## (a) Màn Quản trị: «Lịch sử căn»

**Lối vào (≤ 2 chạm từ trang chính Quản trị):** màn chi tiết căn trong Quản trị → dòng «Lịch sử thay đổi ›»
(dòng có icon đồng hồ nét đơn sắc, cột phải ghi số lần đổi, ví dụ «12 lần»). Đường dẫn đề xuất
`/v3/admin/listings/:id/history`. Không có nút đáy (màn tra cứu).

**Khung đầu tiên (không cuộn) trả lời câu hỏi chính «giá đã đổi thế nào và ai đổi»:**

1. **Ô giá** (Space Grotesk, số `tabular-nums`): giá hiện tại lớn, dưới là dòng nhỏ «Ban đầu 15.000.000 ₫ ·
   đổi 2 lần». Bên phải là biểu đồ bậc thang nhỏ (sparkline) các mốc giá, màu nhấn từ bộ 6 màu.
2. **Hàng lọc** dạng chip: Tất cả · Giá · Trạng thái · Ảnh · Chữ tin · Gom trùng. Chip «Gom trùng» có số đếm.
3. **Dòng thời gian** (kiểu dòng chung của v3, mới nhất ở trên, gom theo ngày):

```
06/12/2026
  [icon giá]   Giá thuê                                   14:32
               15.000.000 ₫ → 13.000.000 ₫
               Môi giới tự sửa · Nguyễn Văn A

  [icon gộp]   Giá thuê                                   09:10
               13.500.000 ₫ → 13.000.000 ₫
               Gom căn trùng · lấy từ tin tg:ab12… của Trần B   ›
```

- Mỗi dòng: icon theo loại trường (giá, trạng thái, ảnh, chữ tin, địa chỉ, khác), tên trường tiếng Việt
  (dùng nhãn trường sẵn có `listing_field_label`), hàng «cũ → mới», hàng nguồn + người.
- **Gom trùng hiện rõ:** nhãn «Gom căn trùng» màu nhấn riêng (một trong 6 màu nhấn, không thêm màu mới),
  kèm «lấy từ tin <mã> của <tên môi giới>». Chạm dòng mở chi tiết tin nguồn. Dòng gộp thẻ kho «Cùng căn» ghi
  «Gộp thẻ kho với tin <mã> · Khanh chấm» và liệt kê trường lấy từ tin nào (cột `choices`).
- **Chưa rõ nguồn** hiện màu chữ phụ, để Khanh thấy đường ghi nào còn thiếu nguồn.
- Chữ tin dài và danh sách ảnh: hàng «cũ → mới» chỉ ghi tóm tắt («Thêm 3 ảnh», «Tin thêm 2 dòng»); chạm để
  mở so sánh đầy đủ.
- Trường kỹ thuật bên trong `parsed` (ví dụ `amenities_auto`, `guessed_fields`, `ward_written`, cấp hành chính)
  gom dưới chip «Khác», mặc định ẩn.

**Bốn trạng thái:**

| Trạng thái | vi | en |
|---|---|---|
| Đang tải | Đang tải lịch sử… | Loading history… |
| Rỗng | Căn này chưa có thay đổi nào từ ngày bắt đầu ghi lịch sử (06/12/2026). | No changes recorded for this home since history began (06/12/2026). |
| Lỗi mạng | Chưa tải được lịch sử. Thử lại | Couldn't load the history. Try again |
| Hết phiên (401) | Phiên đăng nhập đã hết. Mở lại app từ bot. | Your session has expired. Reopen the app from the bot. |

Câu chữ khác:

| Chỗ | vi | en |
|---|---|---|
| Tiêu đề màn | Lịch sử căn | Home history |
| Dòng lối vào | Lịch sử thay đổi | Change history |
| Dòng tóm giá | Ban đầu {giá} · đổi {n} lần | Started at {price} · changed {n} times |
| Căn tạo trước 06/12 | Giá trước khi bắt đầu ghi: {giá} | Price before history began: {price} |
| Dòng tạo căn | Đăng căn · giá {giá} | Listed · {price} |
| Gom trùng | Gom căn trùng · lấy từ tin {mã} của {tên} | Duplicate merge · from post {code} by {name} |
| Gộp thẻ kho | Gộp thẻ kho với tin {mã} · Quản trị chấm «Cùng căn» | Stock card merged with post {code} · admin marked "Same home" |

---

## (b) Phía khách: trang `/s/<token>` và danh mục `/kho`

**Nguyên tắc:** khách chỉ thấy điều giúp họ quyết định thuê; không bao giờ thấy cách TrueNest vận hành bên
trong. **Không lộ việc gom trùng**: khách không biết căn đã được gộp từ tin khác hay từ môi giới khác; một
lần đổi giá do gom trùng hiện y như mọi lần đổi giá khác, không ghi nguồn.

**Được hiện cho khách (chỉ các trường này):**

| Trường | Cách hiện | Điều kiện |
|---|---|---|
| Giá thuê (`price_vnd`) | Nhãn dưới giá: «Giá giảm từ 15.000.000 ₫ (12/11)» | Chỉ khi giá **giảm** so với mốc cao nhất trong 60 ngày gần nhất, và giảm ≥ 3% |
| Trạng thái còn trống | «Vừa xác nhận còn trống · 2 ngày trước» (đã có dạng tương tự) | Như hiện nay |
| Ngày vào ở (`available_from`) | «Vào ở từ 15/12 (vừa cập nhật)» | Chỉ khi đổi trong 14 ngày |
| Ảnh | «Có ảnh mới · 05/12» | Chỉ khi thêm ảnh trong 14 ngày |

**Tuyệt đối không hiện cho khách:**

- Nguồn đổi (môi giới sửa / gom trùng / AI / quản trị / hệ thống) và mọi mã nguồn.
- Mọi dấu vết gom trùng: tin nguồn, môi giới nguồn, «trùng với», gộp thẻ kho, chọn tin đại diện.
- Ghi chú riêng (`private_note`), số nhà (`house_number`), số chủ nhà (`landlord_phone`), số điện thoại
  (`primary_phone`), chữ tin gốc (`raw_text`), tên kênh nhận tin (`source_channel`).
- Người đổi (`actor_id`), tên hay mã môi giới.
- Giá **tăng** và chuỗi nhiều lần đổi giá (dễ gây nghi ngờ, không giúp khách quyết định).
- Trạng thái nội bộ: nháp, thiếu thông tin, đang thương lượng, đã cọc, đã xoá.
- Trường kỹ thuật trong `parsed` (`amenities_auto`, `guessed_fields`, `defaulted_fields`, `bundle70`, `map`…).

**Bố cục `/s/<token>`:** nhãn nhỏ dạng huy hiệu ngay dưới dòng giá ở khung đầu tiên, màu bộ trạng thái
(xanh lá «tốt cho khách»), không thêm dòng riêng, không có biểu đồ. **`/kho`:** cùng nhãn ngắn ở cột phải
của dòng căn, dưới giá: «↓ 2tr» kèm chú thích khi chạm/giữ.

Câu chữ phía khách:

| Chỗ | vi | en |
|---|---|---|
| Nhãn giảm giá (trang căn) | Giá giảm từ {giá cũ} ({ngày}) | Price dropped from {old price} ({date}) |
| Nhãn giảm giá (dòng kho, ngắn) | ↓ {mức giảm} | ↓ {drop} |
| Chú thích khi chạm nhãn ngắn | Giá trước đây {giá cũ}, giảm ngày {ngày} | Was {old price}, reduced on {date} |
| Ngày vào ở đổi | Vào ở từ {ngày} (vừa cập nhật) | Available from {date} (just updated) |
| Ảnh mới | Có ảnh mới · {ngày} | New photos · {date} |

Định dạng giá và ngày theo luật SLANG2 sẵn có (ví dụ tiếng Anh «12.5M ₫/month», tiếng Hàn «1,250만»).

---

## Câu hỏi cho Khanh (chờ Khanh duyệt sáng)

1. Ngưỡng nhãn giảm giá cho khách: giảm ≥ 3% so với mốc cao nhất 60 ngày — đồng ý hay đổi số?
2. Khách có nên thấy «Có ảnh mới» không, hay chỉ giá?
3. Màn Quản trị: có cần nút «Xem tin nguồn» mở thẳng thẻ kho của môi giới nguồn không (thêm 1 chạm)?
4. **Cập nhật căn trùng (DUPUPDATE) đang ghi là «Gom căn trùng» (`dedup_merge`), không phải «Môi giới tự sửa».**
   Đây là lúc môi giới gửi lại tin của chính căn mình, máy nhận ra trùng rồi môi giới bấm «Cập nhật». Nó vừa
   giống (1) «gửi tin mới cho căn cũ», vừa giống (2) «cập nhật căn trùng». Hiện làm theo (2), kèm mã tin mới và
   môi giới. Khanh xác nhận giữ như vậy hay chuyển sang «Môi giới tự sửa»? (chờ Khanh duyệt sáng)
