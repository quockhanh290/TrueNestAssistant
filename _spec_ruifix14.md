# RUIFIX14 — hai luật ngân sách bot khách thuê (đặc tả, vòng 0 Opus, 11/11/2026)

Nguồn: chủ dự án quyết bằng popup 11/11/2026 (chuyển từ phiên bảo mật).
Test chấp nhận: `tests/acceptance/ruifix14/test_ruifix14.py` (R21: không sửa, không skip, không xfail).
Làm sau khi RUIFIX12 lên main (RUIFIX12 sửa `client_request._budgets`; test này không dựa vào chi tiết đó).

## 1. Hiện trạng đo trên main 91181d6 (pytest tạm ngoài repo, gọi handler thật, AI tắt và AI giả)

| Ca | Hiện ra | Đúng luật? |
|---|---|---|
| Nhân dân tệ, AI tắt (`4000元`, `每月人民币四千元左右`, `4000 RMB/month`, `CNY 4000`, `¥4000`, `4000 tệ`) | không lưu số (bộ đọc luật và `offtopic.budget_amounts` đều trả rỗng); nhưng không có câu "ngân sách có vẻ không đúng"; tin chỉ có chữ Hán rơi về bước `mode` thay vì hỏi ngân sách | thiếu một nửa |
| Nhân dân tệ, AI bật (AI giả đổi 4000 tệ ra 14 triệu như câu lệnh hiện bảo "convert foreign money") | **lưu 14.000.000, sang bước xác nhận** — cả ở bước hỏi ngân sách | SAI |
| `预算1万元` AI tắt | `budget_amounts` đọc 10.000 → lớp chặn SEC2 hỏi lại (đúng tình cờ, vì số nhỏ) | tình cờ |
| Số trần ở bước hỏi ngân sách (`renter_rules.answer_typed`) | `20`→20tr, `1`→1tr, `200`→200tr, `20.5`/`20,5`→20,5tr, `020`→20tr; không gọi AI | ĐÃ ĐÚNG |
| `0`, `201`, `1000`, `0.5`, `200.5` ở bước ngân sách | không lưu, ở lại bước ngân sách có nút; **không có câu báo** | thiếu câu báo |
| `20tr`, `15 triệu` ở bước ngân sách | 20tr, 15tr | đúng |
| `20`, `20 người`, `2 phòng` ngoài bước ngân sách, AI tắt | không đổi ngân sách (giữ 15tr) | đúng |
| `20` ngoài bước ngân sách, AI bật và AI đọc 20 triệu | **thay 15tr bằng 20tr** | SAI |
| Ngoài lề (không thuộc lượt này): `ngân sách 12.000.000đ` bộ đọc luật trả None; `20m` ở bước ngân sách trả None | RUIFIX12 / để sau | không test |
| Web `PUT /api/renter/request/{id}` | `max_price` phải là số nguyên VND 1–200 triệu; chuỗi `4000元` hay số `20` bị 400; không có trường chữ tự do nào | đúng sẵn |

## 2. Luật 1 — ngân sách bằng nhân dân tệ

2.1 **Một hàm chung** `offtopic.has_cny_money(text) -> bool` (thuần, không mạng). Trả True khi tin có
một khoản tiền viết bằng nhân dân tệ:
- `人民币` / `RMB` / `CNY` / `yuan` / `nhân dân tệ` / `tệ` (sau số) / `юан*` / `위안` đi với số;
- `元` hoặc `块`/`块钱` ngay sau số (chữ số hoặc số Hán, kể cả `4千元`, `1万元`); **không** tính `单元`, `元旦`;
- `¥`/`￥` đi với số **khi ngữ cảnh là Trung Quốc**: mặc định = tin có chữ Hán và không có kana Nhật,
  không có `円`/`JPY`/`yen`. `¥` cạnh `円`/`JPY`/`yen` = yên Nhật, không thuộc luật này (hành vi giữ như cũ).
  `¥` đứng một mình trong tin không có chữ Hán (vd `¥4000` tin tiếng Anh): chưa ràng buộc, test không kiểm.
- Trả False cho `万`/`만` không kèm dấu hiệu trên (`1500万`, `1500万越南盾`, `两千万`, `1,400만동`) — giữ READFIX3:
  `万` không kèm tiền tệ là VND.

2.2 Bot (`feat_renter._consume_text`, cả nhánh AI lẫn nhánh luật, cả khi đang ở bước ngân sách): nếu
`has_cny_money(raw)` thì **không lấy `max_price` của tin đó** (kể cả số AI đã đổi ra VND), giữ ngân sách
cũ nếu có, chuyển bước `budget`, kèm câu `budget_check` và các nút `rb:bud:` — đúng như ngân sách bất thường
SEC2. Các trường khác của cùng tin (số phòng, khu, ngày) vẫn giữ. Bấm nút thì lưu ngân sách như thường.

2.3 Mặc định đã chọn: tin có **cả** khoản VND lẫn khoản nhân dân tệ → vẫn hỏi lại (một chạm nút), không đoán khoản nào.

2.4 Không cần câu chữ mới: dùng lại `budget_check` 5 ngôn ngữ.

## 3. Luật 2 — số trần ở bước hỏi ngân sách

3.1 Đang ở bước `budget` mà khách trả đúng một số trần 1–200 (cho phép thập phân `.`/`,`, khoảng trắng hai
đầu) → số đó × 1 triệu VND/tháng; không gọi AI. **Đã đúng trên 91181d6** (`renter_rules.answer_typed`) — test canh.

3.2 Mặc định đã chọn: số trần ở bước `budget` nhưng ngoài 1–200 (`0`, `201`, `1000`, `0.5`, `15000000`)
→ không lưu, ở lại bước `budget`, có nút **và câu `budget_check`** (hiện chỉ có nút).

3.3 Ngoài bước `budget` (không có nháp, hoặc nháp đang hỏi bước khác): tin chỉ gồm một số trần (có thể kèm
đơn vị không phải tiền như `người`, `phòng`) **không bao giờ thành ngân sách**, kể cả khi AI đọc ra số tiền.
Đề xuất cách làm: khi tin không có đơn vị tiền (`offtopic.budget_amounts(raw)` rỗng và không có USD/$/₫/VND)
và không ở bước `budget`, bỏ `max_price` AI trả về. Phạm vi: chỉ ca số trần; tin có chữ ngân sách thật
("ngân sách 20", "budget 20") ngoài phạm vi lượt này.

## 4. Bot = web

- Luật 1 nằm trong `offtopic.has_cny_money` dùng chung. Web hiện **không có đường nhập chữ** cho ngân sách:
  `PUT /api/renter/request/{id}` chỉ nhận `max_price` là số nguyên VND 1–200 triệu (ô số riêng của mini app),
  từ chối chuỗi `4000元` và số `20`, từ chối mọi trường lạ. Test canh điều đó; nếu sau này web có ô chữ tự do
  cho ngân sách thì phải gọi cùng hàm.
- Luật 2 chỉ áp ở bot bước hỏi ngân sách; web có ô số riêng tính bằng VND nên không có "số trần".

## 5. Không làm
Không sửa câu lệnh AI, không đổi tỷ giá USD, không đụng `client_request._budgets` (RUIFIX12), không đổi
luồng môi giới.


## Khanh popup 11/11 (thay một phần 3.2)
- Ở bước `budget`, số trần đủ chữ số VND từ 1.000.000 đến 200.000.000 (có hoặc không dấu chấm nhóm nghìn) = ngân sách VND (15000000 → 15 triệu). Số trần khác ngoài 1–200 (0, 201, 1000, 0.5, 999999, 250000000) vẫn không lưu + nút + câu budget_check.
