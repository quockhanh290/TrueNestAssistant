TIẾP TỤC lượt dở: lần chạy trước bị ngắt vì hết hạn mức. Cây đã có thay đổi chưa commit của lần trước (xem git diff) — đọc lại, giữ phần đúng, hoàn tất đề bài dưới đây và chạy đủ các bước kiểm trước khi nộp.

Đọc D:\TrueNest\codex_rules.md trước và tuân thủ. Cây làm việc: D:\TrueNest\TrueNestTF (tách từ main 2b8a6c3). Không commit.

Lượt TEXTFIRST. Quyết định chủ dự án 3/11:
- Môi giới forward ĐOẠN CHỮ một bài từ NGƯỜI (forward_origin user hoặc hidden_user), rồi forward ALBUM ảnh của CÙNG người đó (user: cùng sender_user.id; hidden_user: cùng sender_user_name) → bot hỏi ghép giống hệt luật đang có cho channel/chat ("Bài 1" / "Căn mới"). Bấm Bài 1 → 1 căn đủ ảnh + giá từ chữ, không còn nháp mồ côi. Bấm Căn mới → tách, không mất/nhân đôi ảnh.
- Album của NGƯỜI KHÁC → tách thẳng thành nháp ảnh mới, không hỏi (như hiện nay).
- Giữ nguyên: album trước rồi chữ sau (Q37) tự ghép 0 chạm; FWDSPLIT 88fd56c (album forward không bị hỏi "Ảnh này cho tin… phải không" về căn cũ); REPLYJOIN 2b8a6c3; channel/chat không đổi.

Test chấp nhận (KHÔNG được sửa): tests/acceptance/textfirst/test_textfirst.py — phải xanh hết.

Chỗ đã khoanh (người viết test đo): db/paste_drafts.py:50 và :60 forward_photo_action trả "start" khi is_album and album_starts_new trước mọi nhánh; feat_intake.py:900-907 _route_forward_loose truyền album_starts_new=forwarded_by_person nên feat_intake.py:957-961 (text_rows → _ask_forward_text_choice) không chạy với album từ người. Hướng: còn nháp chữ chưa có ảnh của CÙNG người → đi đường hỏi như channel; không có → "start". Lưu ý đã quan sát: trễ 1 giây vẫn tách 2 nháp dù state "text" còn trong cửa sổ 5 giây — tự kiểm thời điểm album flush. Luật đặt trong hàm dùng chung (bot = web), không rẽ nhánh riêng trong handler.

Trước khi nộp (R26), chạy và ghi số đạt/đỏ:
- python -m pytest tests/acceptance/textfirst -q
- python -m pytest tests/acceptance/fwdfix tests/acceptance/intake2 tests/acceptance/intake2gap -q (corpus đã chép ở .coord/fwdfix/sim)
- mọi test trong tests/ có nhắc paste_drafts hoặc _route_forward_loose (grep)
- bộ sim đầy đủ scripts/e2e/runner.py (trước đây 153/153)
Báo cáo ngắn tiếng Việt: tệp đã sửa, cơ chế, số đo.
