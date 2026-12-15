# Quyết định sản phẩm

Snapshot `20261215-18cb10ce` (commit `18cb10ce`). Danh sách này chỉ gồm câu hỏi mà code không trả lời được. Câu hỏi về sự kiện kiểm được bằng code thì Claude đã tự kiểm; kết quả nằm trong `config/verified_facts.json`.

## Cần chủ sản phẩm quyết (2)

### PD-1 — «Đã thuê» hay «Đã cho thuê»

Hai nhãn này là cùng một trạng thái căn `rented` trong cơ sở dữ liệu (`db/listing_rules.py:27`). Bảng thuật ngữ đã duyệt dùng «Đã cho thuê» (D04.7.32). Trong code hiện có:
- 81 vị trí trong phạm vi biên tập chứa «Đã thuê»: mini app môi giới 40, Daisy 28, Ops 4, quản trị 4, Ember 2, máy chủ app 2, trang công khai 1.
- 41 vị trí chứa «Đã cho thuê»: Daisy 26, trang công khai 7, mini app môi giới 5, Ember 3.

Hai lựa chọn:
- **A.** Thống nhất «Đã cho thuê» theo thuật ngữ đã duyệt, với môi giới và quản trị. Phía khách thuê có thể giữ «Đã thuê» nếu muốn đứng ở góc nhìn người thuê.
- **B.** Giữ như hiện tại.

Kỹ thuật cần biết nếu đổi:
- Nhãn là KHOÁ bảng dịch EN (`webapp/broker_text.py` → `i18n-en.js`) và bị test khẳng định nguyên văn.
- Đổi nhãn phải đổi cùng commit: bảng EN, sinh lại `i18n-en.js`, sửa test.
- Logic không bị ảnh hưởng, vì so trên giá trị `rented`, không so trên nhãn.

### PD-2 — Nút xem khách hợp với căn: hai câu duyệt khác nhau

Code dùng cùng nhãn «👥 Khách phù hợp với căn này» ở hai chỗ. Đợt duyệt cũ lại duyệt hai câu khác nhau cho hai chỗ đó:
- `intake/feat_intake.py:4917`: thẻ sau khi lưu căn. Duyệt D03.6.3 là «👥 Khách hàng phù hợp».
- `listings/feat_listings.py:510`: chi tiết căn. Duyệt D05.3.21 là «👥 Khách phù hợp với căn này».

Câu hỏi: hai nút có cần cùng một nhãn không, và nếu cần thì là nhãn nào? Nếu giữ hai nhãn khác nhau thì ChatGPT áp đúng câu duyệt cho từng chỗ.

## Đã giải bằng đọc code (không cần chủ sản phẩm)

Bốn câu hỏi trong `legacy/TrueNest-bot-ABC-product-decisions.md`:

| Câu hỏi cũ | Kết quả kiểm code | Mã |
|---|---|---|
| Đăng tiếp tin sau khi thanh toán? | Không. Quản trị duyệt bill, tin hiện lại với nút Lưu, môi giới bấm Lưu. Câu «Thanh toán xong, em đăng tiếp tin này» hứa sai, cần biên tập lại (không cần quyết sản phẩm). | F-DEBT-1, F-DEBT-2 |
| Quyền nhận khách khôi phục khi nào? | Khi quản trị duyệt bill, không phải lúc chuyển khoản. «Thanh toán xong» nên viết là «bill được duyệt». | F-LEAD-1 |
| Tổng kết cập nhật tin cũ có tính tin bỏ qua? | Hai số riêng, tổng bằng số tin của phiên; câu hiện tại khớp code. | F-STALE-1 |
| «Đã thuê» và «Đã cho thuê» | Cùng trạng thái DB; chỉ còn câu hỏi thuật ngữ, thành PD-1. | F-RENTED-1 |

Thêm trong đợt này:

| Vấn đề | Kết quả | Mã |
|---|---|---|
| 121 câu ở cầu Zalo/WhatsApp chưa rõ người nhận | Cầu chỉ nhắn 1:1 với môi giới đã liên kết (`zalo_bridge/core.js:278`): 77 câu là của môi giới. 44 câu là danh sách từ dùng để so khớp (tên khu vực, từ xác nhận ngắn), không hiển thị. Cảnh báo token/tốc độ và đăng nhập tài khoản phụ là của Ops. | F-BRIDGE-BROKER, F-BRIDGE-TECH, F-BRIDGE-OPS |
| Câu Thư ký «Em chưa gửi tin nhắn nào cho khách…» có thêm điều kiện so với baseline | Chỉ hiện khi không bật tự hỏi khách; câu vẫn đúng. | F-SECRETARY-2 |

## Chưa ai kiểm

- 1.197 cờ chính sách/ngữ cảnh của đợt cũ không đồng nghĩa với 1.197 quyết định. Đợt này không rà từng cờ. Biên tập gặp câu đụng chính sách thì trả `NEEDS_PRODUCT_DECISION`; câu đó sẽ được thêm vào đây.
