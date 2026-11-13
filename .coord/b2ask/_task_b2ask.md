# B2ASK — câu hỏi trường thiếu luôn nêu căn + giá (quyết 26/10 L2, đo sim L2 29/10)

Đọc trước: D:\TrueNest\codex_rules.md (R1–R26).

## Đo
feat_intake._ask_missing chỉ thêm "Căn <tên> <giá>: " khi còn đúng một trường (dòng ~1716).
Thiếu cọc + thú cưng → câu đầu "Cọc bao nhiêu tháng ạ?" không nêu căn nào; câu sau mới có.

## Làm
- Mọi tin hỏi trường thiếu (một trường, nhiều trường gộp một tin, nhóm thứ nhất và nhóm sau, cả
  khi sửa lại tin cũ bằng edit_message_text) mở đầu bằng "Căn <listing_display_name> <giá>: ".
  Tên lấy từ db.listing_rules.listing_display_name (không tự ghép); thiếu giá thì chỉ tên.
- Không đổi luật gộp nhóm, số tin, nút, hay đẩy sang mini app.

## Cổng
- tests/acceptance/b2ask/test_b2ask.py do điều phối viết; KHÔNG sửa (R21); phải xanh hết.
- R26: mọi test nhắc feat_intake, _ask_missing, missing; tests/acceptance/listname, guessask,
  e2efix3, groupb. Bài cũ đỏ vì câu hỏi có thêm tiền tố → G2/G10 (kiểm ý), liệt kê.
- pregate.py --base <MAIN> PASS. Không commit. Báo ≤ 12 dòng tiếng Việt.
