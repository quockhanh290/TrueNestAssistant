# OPSACT lượt 2c: hỏi bill cho khoản nào (22/11/2026)

Gốc: nhánh 2b `ff6f1543`. Nhãn: **[Khanh]** = Khanh duyệt qua popup, không sửa một ký tự. **[mặc định]** = phiên 2c tự
đặt, Khanh chưa xem; đổi được mà không trái quyết định nào.

## Gốc lỗi (đã đo trên DB tạm)

`receipt_yes_cb` luôn lấy `unpaid_deals()[0]`. Nợ hai khoản, gửi hai bill: cả hai ảnh ghi khoản 1, khoản 2 không bao
giờ được gắn bill. Xác nhận một khoản khi còn nợ vẫn nhắn "Công nợ đã được xóa.".

## Khanh đã quyết

### K0. Câu hỏi khi nợ từ 2 khoản [Khanh]
```
{Pn} ơi, bill này cho khoản nào ạ?

1. Anh Tuấn - 2PN An Thượng: 1.200.000đ (đang chờ duyệt bill)
2. Chị Mai - Studio Mỹ An: 2.700.000đ

[ 1 · 1.200.000đ ]
[ 2 · 2.700.000đ ]
[ Tất cả · 3.900.000đ ]
```
"Chọn một khoản hoặc tất cả. Chọn tất cả thì bạn nhận một ảnh ghi tổng tiền, bấm một lần chốt đủ các khoản đó. Khoản
đang có bill chờ được ghi rõ; chọn lại khoản đó là thay bill cũ." ("bạn" = admin.) Nợ 1 khoản giữ hành vi cũ.

### D1. Ảnh "Tất cả" cho admin: "Tổng + từng khoản" [Khanh]
```
💰 Broker Lan Anh vừa up bill chuyển khoản!

💵 Số tiền: 3.900.000đ
📝 Deal: Anh Tuấn - 2PN An Thượng: 1.200.000đ
📝 Deal: Chị Mai - Studio Mỹ An: 2.700.000đ

{Pn} check tài khoản giúp em nhé 👇

[ ✅ Đã nhận tiền ]
[ ❌ Chưa thấy ]
```
Quá 1.024 ký tự: cắt danh sách bằng "…", dòng tổng luôn còn.

### D2. Từ 6 khoản: "Chia trang + nút dashboard" [Khanh]
```
[ 1 · 1.200.000đ ]
[ 2 · 2.700.000đ ]
[ 3 · 800.000đ ]
[ Xem thêm ]
[ Mở dashboard ]
[ Tất cả · 9.350.000đ ]
```
3 khoản một trang, "Xem thêm" hết thì quay về đầu. Dashboard chỉ để xem. Chữ vẫn liệt kê các khoản. Từ 2 đến 5 khoản
theo K0.

### D3. Thay một khoản trong bill gộp: "Hủy cả bill gộp cũ" [Khanh]
"A chờ theo bill mới. B về "chưa gửi bill", chọn lại được. Bấm ảnh cũ báo "Bill này đã thay đổi.", không ghi gì.
Nhược: nếu thật sự đã chuyển cho B thì môi giới phải gửi lại bill B."

### D4. Xác nhận khi còn nợ: "Bỏ câu sai" [Khanh]
```
✅ Đã xác nhận thanh toán, cảm ơn {pn}!
{Pn} tiếp tục nhé 🎉
```
Hết nợ giữ nguyên câu cũ.

### D5. Dùng thử (ẩn phí): "Vẫn hỏi, bỏ số tiền" [Khanh]
```
{Pn} ơi, bill này cho khoản nào ạ?

1. Anh Tuấn - 2PN An Thượng (đang chờ duyệt bill)
2. Chị Mai - Studio Mỹ An

[ 1 ]
[ 2 ]
[ Tất cả ]
```
Ảnh cho admin vẫn có số tiền và tổng.

## Luật

### A. Câu hỏi
- A1. `receipt_yes_cb`: 0 khoản giữ câu cũ, 1 khoản giữ hành vi cũ, từ 2 khoản sửa tin thành K0/D2/D5 và chưa gửi gì.
- A2. [mặc định] Thứ tự `closed_at`, rồi `id` (thêm vào `unpaid_deals`). Số tiền = `deal_fee_vnd`, in bằng
  `format_vnd_full`. Tổng = tổng các số nguyên đã in. "(đang chờ duyệt bill)" = `bill_sent_at` khác NULL.
- A3. Mỗi nút một hàng. Không dùng `cap_rows`. Nhãn nút khoản giữ số thứ tự toàn danh sách (trang 2 bắt đầu "4 · …").
  "Mở dashboard" = WebApp `webapp_url("/dashboard")`. Tối đa 6 nút.
- A4. [mặc định] Chữ thuần, không parse_mode. Khoảng trắng và xuống dòng trong nhãn gộp thành một dấu cách, nhãn cắt
  còn 120 ký tự kèm "…". Cả tin quá 4.096 đơn vị UTF-16 thì chỉ liệt kê các khoản của trang đang xem.
- A5. [mặc định] Nút là `pay:pick:{mã}:{chỉ số|all|p<trang>}`, mã ngẫu nhiên theo từng câu hỏi. `user_data["bill_picks"]`
  giữ file_id và ảnh chụp (id, phí, bill_sent_at) của đúng lúc hỏi; giữ 5 câu hỏi mới nhất. Không nhận deal id từ nút.
  Khoá này vào `PENDING_STEP_KEYS` như `receipt_pending`. Hai câu hỏi mở cùng lúc không lẫn ảnh.

### B. Bấm chọn
- B1. Luôn answer đúng một lần. Đọc lại nợ của chính người bấm.
- B2. [mặc định] Chọn một: khoản đó còn nợ, cùng phí, cùng bill_sent_at thì gửi. "Tất cả": cả danh sách phải y nguyên.
  Không đạt thì KHÔNG gửi: còn từ 2 khoản vẽ lại câu hỏi với mã mới, còn 1 "Hết hạn rồi, {pn} up lại ảnh giúp em nhé.",
  còn 0 dùng câu không còn công nợ.
- B3. Đánh dấu đã dùng TRƯỚC await gửi đầu tiên. Bấm lại nút đã dùng: chỉ answer, không sửa tin, không gửi. Mã không
  biết (khởi động lại, /menu, người khác): câu "Hết hạn rồi…", không gửi, không ghi.
- B4. Gửi được dùng câu cũ "Em đã gửi bill cho admin kiểm tra rồi nhé ⏳". Chọn một đi `forward_receipt_to_admin` như cũ.
  Lỗi gửi và thiếu admin dùng hai câu cũ.

### C. Bill gộp
- C1. [mặc định] `db/bill_groups.py`, bảng tạo lười: `bill_groups(id, broker_id, sent_at, status, created_at)` và
  `bill_group_deals(group_id, deal_id)`. status: open, confirmed, rejected, replaced. id = `many:` + 12 hex (17 ký tự,
  như deal id), nên ops bot và regex CLI không đổi.
- C2. Chỉ ghi sau khi ảnh gửi xong, một transaction: mọi khoản còn của môi giới, chưa trả, bill_sent_at đúng ảnh chụp;
  đặt `bill_sent_at = sent_at`, huỷ các nhóm open có chứa khoản đó, tạo nhóm open. [mặc định] Có khoản đổi trong lúc gửi:
  không đổi deal hay nhóm nào khác, ghi nhóm này là replaced (ảnh đã tới admin báo "Bill này đã thay đổi."), môi giới
  nhận câu "Em chưa gửi được bill…".
- C3. `set_deal_bill_sent` huỷ trong CÙNG transaction các nhóm open chứa deal: nhóm thành replaced, khoản khác của
  nhóm về bill_sent_at NULL (D3). Gửi lỗi thì nhóm cũ còn nguyên.
- C4. `decide_bill` nhận id nhóm: sai dấu "Bill này đã thay đổi."; confirmed dùng hai câu already_paid; rejected
  "Bill này đã xử lý rồi."; replaced "Bill này đã thay đổi."; không có "Deal này không còn nữa.".
- C5. Chốt/từ chối nhóm là một transaction, đủ hoặc không gì cả: mọi khoản phải chưa trả và cùng sent_at, không thì
  changed. Đúng một notice, câu như bill đơn.
- C6. Không đường đơn lẻ nào tách được nhóm open: `confirm_bill`, `reject_bill`, nút đơn trên khoản trong nhóm trả
  changed, không ghi. Điều kiện nằm trong transaction hoặc chính câu UPDATE.
- C7. `bill_wait`: một việc một nhóm, key `bill_wait:{nhóm}:{int(sent_at)}`, target và `data.deal_id` = id nhóm,
  fee = tổng; quyết cả nhóm. Bill đơn giữ key và hành vi.

### D. Chữ và giới hạn
- D-a. Chú thích D1 là HTML: tên và tổng in đậm như bill đơn, mọi giá trị escape. [mặc định] Không quá 960 đơn vị
  UTF-16 tính trên HTML, chừa chỗ cho nhãn môi trường và dòng kết quả ghi thêm sau khi bấm. Cắt: một dòng "…".
  Tên cắt còn 100 ký tự, nhãn như A4.
- D-b. `_bill_decision_cb` escape chú thích thuần trước khi sửa với parse_mode HTML. Lỗi sẵn có: nhãn có "<" làm sửa
  chú thích hỏng sau khi đã ghi, trước khi nhắn môi giới.
- D-c. D4 tính sau khi ghi: `unpaid_deals` còn khoản (kể cả đang chờ bill) thì bỏ "Công nợ đã được xóa. ".
- D-d. callback ≤ 64 byte với env 21 ký tự và dấu 10 ký tự.

## Triển khai

Phụ thuộc 2b, merge sau hoặc cùng 2b. Không migration tay, không đổi ops bot. Lùi code khi còn nhóm open: opsreport
cũ trả not_found cho nút nhóm và không ghi gì, các khoản vẫn mang bill_sent_at, cảnh báo cũ hiện từng khoản.

## Không làm trong 2c

Bill đơn vẫn in số làm tròn bằng `fmt_price` (3.950.000 thành "4tr"). Lượt 3 đến 5.
