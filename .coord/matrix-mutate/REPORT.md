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

## Đã làm (16/11, nhánh testfix)
- route/renter phá `intake.parser.intake_verdict`; thêm `split` (next_post_action luôn "new_post").
- Ô mới NB_S04__t_rid / NB_S04__p_rid: giỏ A mở + bài RID thật căn khác (rid:grp:28694532490200286, đọc từ
  tests/acceptance/secfix/data/parsegold_posts.json) phải thành bài riêng.
- conftest.py cạnh ma trận: MATRIX_MUTATE đặt mà 0 ô đỏ -> phiên chạy thất bại, in "ĐỘT BIẾN SỐNG SÓT".
- Cả bộ 1155 ô (-n 4): gốc 1151 xanh/4 bỏ; route 392 đỏ; renter 929 đỏ (có NB); split 24 đỏ; join 0 đỏ -> cổng báo sống sót.

## Vì sao join vẫn sống (đo bằng bộ ghi lời gọi trên ma trận gốc)
next_post_action được gọi 753 lần ở 643 ô, 753/753 trả "join". Mọi đường tới nó đi sau route_intake:
tin cầu thuê (paste_drafts.py:561), tin bán (563), rác đầy đủ (580), bài đầy đủ (650) đều đã tách trước dòng 653;
đường ảnh (feat_intake.py:5275, 4468) chỉ tới khi route_photo_intake đã trả "context". Nên nhánh non-join gần như
không tới được từ đầu vào thật; ô NB phủ hành vi tách ở route_intake, không phủ nhánh non-join của next_post_action.
Chỗ còn tới được (chưa dựng ô): căn đang chờ + chú thích có ngày "ở tới" (paste_drafts.py:546 trả context trước
dòng 561) + giỏ đầy đủ -> next_post_action trả renter_request/not_rental.

## Quyết định 16/11 (điều phối, Khanh giao)
- BỎ biến thể join: đột biến tương đương (next_post_action trả "join" 753/753 lần ở 643 ô trên bản thật);
  giữ thì cổng "đột biến sống sót" đỏ mãi và người ta học cách bỏ qua.
- Ô cho đường còn lại (căn chờ + giỏ đầy đủ + chú thích có ngày "ở tới") CHƯA dựng: cần tin RID thật mà
  listing_rules.occupied_until_date bắt được ("đang thuê tới/đến", "hết hợp đồng", "trống từ tháng N").
  Đếm 16/11 trên 1.557 tin thật trong repo (readfix4 floor_posts, secfix parsegold_posts, sec8 gold_units,
  dupfix fixture_rid302): 0 tin bắt được ngày "ở tới" (các tin viết "Trống từ 31/10", hàm chỉ nhận "trống từ tháng N").
  Quyết 16/11: không ghép tay, không tìm kho lớn hơn. Đường này hiện KHÔNG có ô vì 0/1.557 tin thật dùng cụm
  mà code nhận ra.
- Phát hiện kèm: "Trống từ 31/10" (ngày cụ thể) không được occupied_until_date nhận ra; điều phối chuyển vào
  danh sách luồng môi giới (đang đóng băng), chưa sửa.
