# DUPEXP — đột biến làm đỏ từng test (R5, R19)

Trên main `ecea1db1` (chưa có bản sửa): 8 đỏ, 2 xanh (đo 21/11, `python -m pytest tests/acceptance/dupexp/test_dupexp.py -q`).
Với test đang đỏ trên main, "đột biến" là main (hành vi cũ); cột phải là đột biến lượt code phải tự chạy sau khi
sửa xong để chứng minh test vẫn bắt được.

| Test | Trên main | Lý do đỏ trên main (đo) | Đột biến sau khi sửa làm đỏ lại |
|---|---|---|---|
| a1 expiry_makes_a_labelled_draft_and_says_so | ĐỎ | bài hết hạn không thành căn nào: chỉ còn X | `expire_due` không tạo nháp từ bài dán tạm (bỏ lời gọi tạo nháp) → "did not become ONE home"; `expiry_notice` trả câu cũ "đã bỏ" → Q2; bỏ khoá `possible_duplicate` khỏi `listing_summary` → nhãn; để hàng `paste_drafts` lại → "copy is still kept" |
| a2 decide_same_home_from_can_xem | ĐỎ | không có nháp để quyết | `review_queue.draft_update` không gộp (trả ok mà không xoá nháp) → nháp còn |
| a3 seven_day_draft_reminder_applies | ĐỎ | không có nháp → không nhắc | tạo nháp với status khác `draft/pending_info` (ví dụ `parked`) → `draft_nudges_due` bỏ qua |
| b1 expiry_keeps_the_draft_labelled_and_says_nhap | ĐỎ | tin báo "1 tin chờ đã hết hạn, em đã bỏ rồi ạ." | `expiry_notice` trả câu cũ; hoặc `possible_duplicate` trả None cho câu hỏi đã hết hạn |
| c1 hand_resend_after_expiry_kind_b | ĐỎ | dán tay lại tạo căn nháp mới L2 (`feat_intake.py:2681`) | khôi phục điều kiện `forwarded` ở `paste_drafts.route_intake` (`db/paste_drafts.py:763`) cho `find_same_post` |
| c2 hand_resend_while_question_open_past_ten_minutes | ĐỎ | như c1, không cần hết hạn (+11 phút) | như c1; hoặc không băm ảnh album dán tay trước khi định tuyến (`should_hash` cũ) |
| c3 held_draft_published_then_hand_resend | ĐỎ | như c1 với L1 đã đăng | như c1 |
| c4 resend_after_expiry_kind_a_points_at_the_draft | ĐỎ | không có nháp D sau hết hạn (Q1) | như a1 (không tạo nháp) hoặc như c1 (nhánh dán tay) |
| d1 forwarded_resend_does_not_reask_x | XANH — ĐỐI CHỨNG | | **Chưa tìm được đột biến làm đỏ** khẳng định "không hỏi lại X": đã thử `answered_old_ids`/`drop_answered` → rỗng, `db.find_same_post` → None, xếp ứng viên cũ nhất trước: vẫn xanh. Trong ca này X không lọt vào ứng viên khi gửi lại; cơ chế chặn chưa truy (thiếu bằng chứng). Khẳng định thứ hai (có tin trỏ N1) cũng chưa có đột biến cho nhánh forward. |
| d2 hand_resend_does_not_reask_x | XANH — ĐỐI CHỨNG | | `db.find_same_post` → None: đỏ ở khẳng định "resend is not tied to N1" (đã chạy). Khẳng định "không hỏi lại X": như d1, chưa có đột biến. |

Cách chạy đột biến: monkeypatch hàm sản phẩm trong `asyncSetUp` của một lớp con tạm (không commit), chạy qua pytest;
không bao giờ import app ngoài pytest.
