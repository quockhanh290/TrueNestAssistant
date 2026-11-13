# INTAKERACE — 5 lỗi thật tìm ra ở RID50 lượt 1 (5/11 22:18–23:15 Calgary)

Nguồn: Opus truy chỉ đọc trên log thử .coord/tgtrial/rid50/run1.jsonl, DB sao lưu _db_backups/tgtrial-20261105-231711.db, logs/bot.log. Đo bằng dhash ảnh, không bằng file_id (ảnh trùng byte làm file_id lẫn).
Code tham chiếu ở commit 44642a9.

1. Đua giỏ chữ / album khi có thẻ chờ xác nhận. Chữ tới khi còn thẻ tóm tắt chưa xác nhận -> giỏ chữ 5 s (feat_intake.py:3016-3023). Album tới giây 3–5, chỉ xử lý sau 2 s im (utils.py:561, feat_intake.py:3371). Giỏ đóng (feat_intake.py:1361-1415) không chờ album đang gom -> giữ chữ thành bài không ảnh ("Em đã giữ bài"); album sau đó thấy thẻ chờ + giỏ đã đóng (3578-3617) -> hỏi chọn bài. Không có thẻ chờ thì vẫn ra căn đúng nhưng kèm câu "giữ bài, gửi ít nhất 1 ảnh" sai.
   Sửa: đóng giỏ chữ mà người đó còn album thủ công đang gom thì chờ album xong rồi mới quyết.
   Test: có thẻ chờ; gửi chữ, 3,5 s sau 6 ảnh (ảnh cuối giây 4,5) -> một căn đủ 6 ảnh, không câu "giữ bài", không hỏi chọn bài.
2. route_text (db/paste_drafts.py:349-355, gọi từ bot.py:1014-1017) ghép chữ với bài chỉ-có-ảnh duy nhất không giới hạn tuổi (sống 72 giờ).
   Chủ dự án quyết 5/11: bài chỉ-có-ảnh <= 10 phút (dùng LATE_PHOTO_AUTO_WINDOW) thì tự ghép; cũ hơn thì HỎI ("Ghép với ảnh anh gửi lúc HH:MM?" nút Ghép / Không).
   Test: bài chỉ-có-ảnh 2 giờ, dán bài chỉ chữ -> không tự ghép, có câu hỏi; chọn Không -> bài chữ thành bài chờ ảnh, ảnh cũ giữ nguyên; chọn Ghép -> ra căn có ảnh cũ. Bài chỉ-có-ảnh 5 phút -> tự ghép như cũ.
3. Tin bị từ chối (xe máy / bán / tìm nhà, bot.py:1040-1055) kèm album không chú thích: ảnh rơi vào route_photo (paste_drafts.py:198-221) và dính vào bài giữ gần nhất.
   Chủ dự án quyết 5/11: ảnh không chú thích tới trong 15 giây sau tin bị từ chối của cùng người coi là ảnh của tin đó: không ghép, không tạo căn, không nhắn thêm.
   Test: giữ bài A; gửi chữ "xe máy"; 3 s sau 4 ảnh -> A vẫn 0 ảnh, không căn mới, không tin bot thêm cho ảnh. Ảnh tới 20 s sau -> đi đường thường.
4. Có thẻ chờ xác nhận + album CÓ chú thích: feat_intake.py:4221-4224 coi là ảnh cho thẻ -> bỏ câu "Đã nhận ảnh" (4230); trả lời sau 7–10 s (2 s chờ album + AI 2,5–4,6 s) rồi vào hàng chờ (1891-1903).
   Sửa: nhánh thẻ chờ ở 4224 chỉ áp cho album KHÔNG chú thích.
   Test: có thẻ chờ, gửi album 5 ảnh có chú thích -> "Đã nhận ảnh…" <= 2 s, sau đó câu xếp hàng; ảnh không vào thẻ cũ.
5. Album trước chữ sau (chữ tới trước khi album xong 2 s im): bot.py:1065-1077 trả "Em nhận text rồi! Đang đợi ảnh…" sai; ảnh vẫn vào đúng nháp (3654-3690).
   Sửa: chữ tới khi người đó còn album đang gom thì không gửi câu "Đang đợi ảnh".
   Test: album 6 ảnh, chữ tới 1,3 s sau ảnh đầu -> không có câu "Đang đợi ảnh"; ra một căn 6 ảnh.

Thêm: một dòng log mỗi album ghi đường đi (attach / attach_recent / ask / confirm / buffer / rejected_window).
Chưa giải thích: 6 ảnh album của RID-fae1ea63de không có dấu trong DB. Chưa ai kiểm: /huy có được thiết kế để xoá bài giữ không.
Thứ tự (chủ dự án 5/11): DUPUPDATE -> INTAKERACE (Codex) -> chạy lại 50 bài.

## Chủ dự án quyết 5/11 (sau approach-review.md)
- Hướng C: C0 (5 bản vá INTAKERACE) rồi NGỪNG vá kiến trúc cũ → C1 (một đồng hồ/môi giới, nhật ký sự kiện DB, khoá theo môi giới, câu báo tách khỏi quyết định) → C2 chạy bóng → C3 bật.
- Thứ tự: DUPUPDATE → C0 → 50 bài đo → C1. Chưa mời môi giới thật tới khi C1 qua cổng.
- Nhật ký tin trong DB lưu nội dung 7 ngày rồi tự xoá.
- Chạy bóng: đủ 3 lượt 50 bài + 0 lô code cũ đúng/code mới sai.
- 4 quyết định hành vi C0: xem cuối .coord/intakerace/spec.md.
- Còn mở (approach-review mục 4.3): cửa sổ 5 s / 2 s giữ hay đo lại; nút bấm nhận tin qua hộp thư hay chỉ khoá theo môi giới — quyết khi viết đặc tả C1.
