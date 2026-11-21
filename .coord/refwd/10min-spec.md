# REFWD trong cửa sổ 10 phút (Opus 21/11, bổ sung spec.md mục 1, 2.1, 2.3)

Lỗi: môi giới gửi lại đúng bài N1 trong ≤ 10 phút với bộ file_id khác (dán tay chỉ chữ; chữ rồi ảnh sau;
chuyển tiếp lại album = file_id mới, ảnh cùng băm) → `paste_drafts.recent_same_intake` trả `different_photos`
→ `route_intake` (db/paste_drafts.py:743-746) trả `duplicate_ask` không có `match_by` → bot hỏi câu cũ
"💡 Tin này giống hệt tin …" (feat_intake.py:3688) hoặc, với album, "có vẻ giống" + Vẫn tạo mới.

Hành vi mong đợi (test: tests/acceptance/refwd/test_refwd_10min.py):
- t1/t2 dán tay chỉ chữ +30 s / +9 phút 50 s → đúng một câu `_same_post_prompt` về N1, đủ 5 nút
  (Còn trống / Đã thuê / Bỏ / Căn khác cùng toà / Xem căn), không căn mới, không câu "giống hệt".
- t3 chuyển tiếp lại album, file_id mới cùng ảnh, +2 phút → như trên (spec mục 1 điều 4: so ảnh bằng băm).
- t4 dán chữ rồi ảnh tới sau 20 s → một câu REFWD duy nhất; ảnh không tạo căn, không câu hỏi thứ hai.
- Giữ nguyên: cùng file_id trong 10 phút → `repeat` "đã gửi nội dung này rồi"; web `POST /api/listings`
  có `raw_text` trong 10 phút → 409 `same_post` (web không qua `recent_same_intake`, đã xanh).

Chỗ sửa gợi ý (không bắt buộc cách làm):
1. `route_intake`, nhánh `duplicate["kind"] == "different_photos"` (dòng ~746): trước khi trả `duplicate_ask`,
   gọi `db.find_same_post(broker_id, raw_text=text, photo_hashes=context.get("photo_hashes") or ())` — không
   gắn điều kiện `forwarded` (bài dán tay cũng áp, Q6). Có kết quả → kèm `find_open_same_post_hold` →
   `same_post_waiting` hoặc `same_post` như dòng ~760-764.
2. Giữ luật chờ băm như dòng ~755: bài có ảnh mà chưa có `photo_hashes` thì chưa kết luận. Lưu ý
   `feat_intake.py:1381` chỉ băm khi `match_by in ("fields","text")`; dict 10 phút không có `match_by` nên
   ảnh không bao giờ được băm → cần băm cả ca `different_photos` (hoặc đặt `match_by="text"` cho dict này).
3. Ảnh muộn sau chữ (t4): ảnh phải ghép vào bài đang giữ của câu hỏi same_post (hoặc bị bỏ như tập con),
   không mở `duplicate_ask` thứ hai.
