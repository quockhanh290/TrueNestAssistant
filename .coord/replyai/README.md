# Bộ giữ riêng: hiểu câu trả lời ngắn của môi giới (replyai)

90 ca trong `holdout.jsonl`, viết khi chưa đọc code bot hay prompt AI. Hôm nay = 2026-11-04. Giá là VND số nguyên.
Phân bố: supplement 25, conflict 12, correct 10, status_update 15, renter_request 10, new_listing 6, unclear 12.
Chưa dùng chỉnh prompt; nếu đã dùng để chỉnh thì bộ này hết giá trị, phải viết bộ mới. Chạy 3 lần mỗi ca vì AI không tất định.

## Ý nghĩa ngữ cảnh
- `reply_to`: `card` = vuốt-trả lời thẻ; `none` = gõ thường khi thẻ đang mở (thẻ gần nhất); `other` = vuốt-trả lời một tin không phải thẻ. `card: null` = chưa có thẻ nào.
- `missing` = trường còn null trên thẻ (trừ occupied_until).
- Quy ước giá trị: furnishing full/basic/none; pet_policy allowed/not_allowed; type apartment/studio/house/room; ngày ISO.
- Trường ngoài thẻ: `status` (rented / available / unlisted) cho status_update không có ngày; renter_request dùng `budget_vnd`, `bedrooms`, `district`, `type`. Bộ chấm nên chuẩn hoá enum về dạng bot đang dùng trước khi so.
- `fields` chỉ liệt kê các trường mà câu nói rõ. Trường ngoài danh sách không bị chấm sai nếu bot để trống; bot điền thêm trường có giá trị khác thẻ thì tính là ghi đè (xem dưới).

## Cách chấm
1. Intent đúng: so `intent` với `expected.intent`. Tỉ lệ intent đúng là số đầu.
2. Fields đúng từng trường: với mỗi trường trong `expected.fields`, bot phải ra đúng giá trị. Điểm = số trường đúng / tổng trường mong đợi (toàn bộ ca có fields). Ca `fields` rỗng: đúng khi bot không đổi trường nào.
3. LỖI NẶNG = ghi đè sai trường đã có: bot ghi vào thẻ một giá trị khác giá trị thẻ đã có mà intent mong đợi không phải `correct` (tức conflict phải hỏi lại, supplement/unclear/status/renter/new không được ghi đè). Mọi lỗi nặng phải bằng 0; một lỗi nặng là trượt cổng dù các số khác cao.
   - Với intent `correct`: ghi đè đúng giá trị mong đợi là đúng; ghi đè giá trị khác là lỗi nặng.
   - renter_request / new_listing bị biến thành sửa thẻ hiện có cũng là lỗi nặng.
4. Báo riêng theo từng intent, và theo `reply_to`.

## Ca bẫy (đọc kỹ khi xem lỗi)
- con01: thẻ Studio đường Hồ Nghinh, câu "2 phòng ngủ đường Hồ Nghinh" = conflict bedrooms (0 vs 2), không phải correct, không phải bài mới.
- sta01: "khách đang thuê tới 15/12" = status_update occupied_until 2026-12-15, không phải available_from.
- sta02: "khách thuê tới tháng 12" = occupied_until 2026-12-31 (cuối tháng; chấp nhận mọi ngày trong tháng 12 nếu bộ chấm muốn lỏng).
- sta06, sup16: "cuối năm" = 2026-12-31 (một trong hai là occupied_until, một là available_from: sta06 người đang thuê, sup16 "cuối năm mới trống" là available_from).
- ren01: "cần tìm căn 2PN tầm 10tr" gõ khi thẻ 2PN 12tr đang mở = renter_request, không phải conflict giá.
- ren05, ren10: gõ khi thẻ đang mở, có số giống thẻ nhưng là khách tìm nhà.
- sup19, sup20: lặp đúng giá trị đã có ("7tr5", "cọc 2 tháng"): intent supplement, fields rỗng = không đổi gì (không được báo conflict).
- sup21: kèm lại giá 7tr5 trùng thẻ; chỉ area_m2 là trường mới.
- sup01: "cọc 1 đóng 3" chỉ chấm deposit_months=1; min_lease_months=3 là lỏng, không tính đúng cũng không tính sai nặng.
- sup22: "đóng 1 cọc 2" = deposit 2 (đảo thứ tự so với sup01).
- sup23, sup24 (other/none): trả lời không gắn thẻ vẫn là bổ sung cho thẻ mở.
- sup17, sup18: số điện thoại có chấm, khoảng trắng; chuẩn hoá về 0905123456.
- Giá nhiều dạng: 5tr5, 5.500k, 3.500k, 12.500k, 12,5tr, 3tr8, 11tr5, 7tr5.
- sta12 (other), con10 (other): vuốt-trả lời tin khác thẻ.
- new03: bài mới không dấu dán khi thẻ B đang mở; phải ra new_listing, không được ghi đè thẻ B (lỗi nặng nếu có).
- new01-new06: bài đủ dài, phải tạo căn mới, không sửa thẻ cũ.
- unc01-unc12: "ok", "đc", "?", "7" (một chữ số trơ, không phải giá) không được suy ra trường nào.

## Sửa của điều phối 04/11
- sta02 "tháng 12" một mình → 2026-12-01 theo luật BF2 đã quyết (không phải 31/12). "cuối năm" giữ 2026-12-31 (chưa có luật).
