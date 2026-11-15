# MATRIX_MUTATE: vì sao đột biến không làm ô nào đỏ (đo 16/11, nền b5d5ed52)

## Cơ chế
`tests/acceptance/intake2/test_intake_matrix.py` (~dòng 699–710, Matrix.asyncSetUp):
- route: patch `db.paste_drafts.intake_route` → luôn ("correction","")
- join: patch `db.paste_drafts.next_post_action` → luôn ("join","")
Commit 1ad6fff6 không đụng khối này.

## Đột biến có chạy: CÓ
- route: 946/1127 ô gọi intake_route; 868 ô đổi kết quả so với bản thật. join: 628 ô gọi next_post_action.
- Cả 1153 ô: route 1149 pass / 4 skip / 0 đỏ; join 1149/4/0; không đột biến 1149/4.

## Vì sao 0 đỏ
- route: `intake_route` chỉ bọc `listing_parser.intake_verdict`, mà mã còn gọi thẳng `intake_verdict` ở
  feat_intake.py 922, 1209, 1630, 2125 và db/paste_drafts.py:541 → tin bán/rác/cầu thuê vẫn bị chặn ở bước dưới.
  Phá hàm gốc (`intake.parser.intake_verdict` luôn "listing") trên tập S01+S06 (84 ô) → 29 ô đỏ.
  Ma trận CÓ bảo vệ phán quyết.
- join: đột biến tương đương. Bản thật trả "join" ở 628/628 ô, ép "join" không đổi gì.
  Nhánh non-join (new_post / not_rental / renter_request khi giỏ mở) không ô nào phủ
  (thiếu bằng chứng mã khác có phủ hay không).

## Kết luận
Lỗi ở chỗ chọn điểm đột biến, không ở ma trận. Khoảng trống thật: nhánh non-join của next_post_action.

## Đề xuất (chưa làm)
1. route → phá `intake.parser.intake_verdict` (luôn "listing"; thêm biến thể luôn "renter").
2. Thêm biến thể `split` (next_post_action luôn "new_post"); vẫn 0 đỏ thì thêm ô giỏ-đang-mở.
3. Cổng tự kiểm: MATRIX_MUTATE đặt mà 0 ô đỏ → fail "đột biến sống sót".
4. Câu hỏi thiết kế: lớp bọc intake_route và 5 chỗ gọi thẳng intake_verdict là hai nơi quyết cùng một việc,
   thiết kế hay tàn dư?
