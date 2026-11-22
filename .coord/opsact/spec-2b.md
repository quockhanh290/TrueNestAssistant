# OPSACT 2b: nút bill cũ phải quyết đúng bill đã hiện (Khanh duyệt sửa 22/11)

## Gốc lỗi
- `forward_receipt_to_admin` dựng nút chỉ có mã deal; `bill_sent_at` ghi sau khi gửi nên nút không biết lần gửi.
- `pay:` (bot môi giới) và `bill:` (bot ops) gọi `confirm_bill`/`reject_bill` không kèm `expected_sent_at`.
  Nút trên ảnh bill 1 vì vậy xác nhận hoặc từ chối bill 2; bill đã từ chối vẫn bấm Đã nhận tiền được.
- `_bill_decision_cb` gọi `q.answer()` trước, nên câu từ chối ở lần answer thứ hai không hiện.

## Luật
1. Trước khi gửi: `sent_at = admin_billing.bill_sent_now()` (= `int(db.core._now() * 1000) / 1000`; tầng feat không tự đọc giờ, luật S3), một giá trị cho cả bot ops lẫn đường lùi.
   Gửi được mới `set_deal_bill_sent(id, sent_at)`. Gửi lỗi thì không ghi.
2. Dấu = `round(sent_at * 1000)` viết cơ số 36 chữ thường. Nối vào mã deal bằng dấu chấm:
   `bill:<env>:confirm|reject:<deal>.<dấu>`, `pay:confirm|reject:<deal>.<dấu>`. Luôn ≤ 64 byte.
3. Hai hàm mới trong `account/admin_billing.py`:
   - `bill_token(sent_at) -> str`
   - `decide_bill(action, deal_id, token=None, path=None)`: MỘT luật cho cả hai bot.
     - không có deal: `not_found`; deal đã trả: `already_paid` với câu sẵn có của action;
     - chưa trả, không còn bill chờ (`bill_sent_at` NULL): `already_rejected`, "Bill này đã xử lý rồi." (Khanh quyết 21/11);
     - thiếu dấu, dấu hỏng, hoặc khác lần gửi: `changed`, "Bill này đã thay đổi.";
     - khớp: gọi `confirm_bill`/`reject_bill` kèm `expected_sent_at`, điều kiện nằm trong chính UPDATE.
       Thua ghi đồng thời cũng trả theo ba dòng trên.
   - Nút không dấu không bao giờ ghi gì.
4. `opsreport <env> bill-confirm|bill-reject DEAL [DẤU]` gọi `decide_bill`. Dấu chỉ `[0-9a-z]{1,10}`, sai thì exit 2.
5. Bot ops tách dấu, chuyển thành đối số riêng; nút không dấu thì chuyển như cũ để CLI từ chối. Không mở DB.
6. Bot môi giới answer đúng MỘT lần: người lạ và lỗi là hộp báo, thành công answer trống.
7. Không câu chữ mới. `confirm_bill`, `reject_bill`, `ops_act` giữ nguyên hành vi.

## Triển khai
Deploy xong restart `truenest-ops` ngay: bot ops cũ từ chối nút có dấu ("Nút không hợp lệ."), không ghi gì.
Đo 22/11 19:15 VN: staging và Windows đều 0 deal, không có bill chờ mang nút cũ.
