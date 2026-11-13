# Bàn giao luồng môi giới — 09/11 ~04:00 Calgary

main = Prod = ee200ac (health ok, /v2/ 200). Phiên này lên 5 commit (mỗi lượt: test + đột biến + soát dòng "-" + ff-merge + start-all):
- b183050 19+8 test cũ về luật mới (chỉ tests/).
- 00a5ee0 golden multicity1 vá có chọn lọc 30 text + 63 RID (59 DOANFIX 3d7a78b, 5 SMALLFIX1 68bc9e1 — có chủ ý, có test). KHÔNG build_golden cả tệp (mất khoá hash_order_*/note); vá digest từng mục, script C:/tmp/gl/*.py.
- dd3ec28 TPLEN2 nút VI|EN mẫu B (templates_core.default_lang chung bot/API; chọn tay chỉ nhớ trong màn; ko/zh/ru "tiếng Hàn → English"; chưa khách "Chưa chọn khách, mặc định tiếng Việt"). Đột biến 2/2 chết.
- 46c88e4 FIXPACK: xưng hô Hôm nay/Cần xem; dup:save kèm token; tin hỏi trùng + tin nhắc + câu báo sau lưu bị gỡ nút + 1 dòng khi đóng (hết hạn / mini app qua outbox dup_question_closed / bấm tin quá hạn); parser bỏ 'Nhà N tầng', đường chữ phòng tiếng Anh. DB: listing_duplicate_holds thêm message_id, msgs (migrate thử trên bản chép DB thật OK). listing_rules.price_answer_is_new_post tính "Nhà N tầng" là 1 trường (giữ 6 tin money2). Đột biến 4/4 chết.
- ee200ac SMALLFIX4: tin Gửi khách mọi ngôn ngữ ngoài vi bỏ dấu địa danh + bỏ "Đường" (Khanh 09/11 cả ko/zh/ru), giá en "VND 12M/month" (db/money.english_price chung); câu từ chối Sao chép link ngắn, toast rộng hết khung; sheet link = textarea; danh mục sửa 9 tên + xoá 4 tên rác, Nguyễn Gia Thiều 2 mục riêng (cách 16 km). Đột biến 2/2 chết.

## Chờ Khanh thử iPhone/Telegram
VI/EN mẫu tin (6 bước đã báo); tin hỏi "giống căn cũ" bị gỡ nút + dòng sau khi xử lý ở Cần xem / hết hạn; dòng Cần xem ở Hôm nay theo xưng hô; Sao chép link căn thiếu giá → toast 1–2 dòng; ô link dự phòng hiện đủ; tin Gửi khách en/ko "Ha Bong, Son Tra: VND 6M/month". Cộng danh sách chờ cũ ở HANDOFF-2026-11-09-broker.md.

## Đang chạy
Bộ test đầy đủ mốc ee200ac ở cây D:/TrueNest/TrueNestBASE0911 → C:/tmp/base_ee200ac.txt (-rf). Phiên mới đọc dòng FAILED, đối chiếu đỏ sẵn đã biết: bf2 test_guard_t1_web_edit..., matchfix_b2 setTimeout, uirow section_title 16/600 (8 ca, đỏ sẵn main — CHƯA AI tìm nguyên nhân), err1_clean pages-forms.js:495 / pages-listings.js:615, pron_inventory python_files (đỏ sẵn).

## Hàng chờ (Khanh chọn 09/11, theo thứ tự)
1. Chấm mù lại AI viết mô tả (RAWDESC4, cờ DESC_AI tắt): 60 tin MỚI chưa dùng (kho gần cạn — cần nguồn), ×3, 0 lộ SĐT, ≥90% giữ đặc điểm; đạt thì popup hỏi bật cờ + điền bù --dry-run.
2. Bật notify_match cho Kevin (kiểm cờ trên DB trước) rồi mời ≤5 môi giới.
3. Dọn: danh sách việc memory (29 KB → <3 KB, chuyển archive), worktree cũ (sao lưu + đếm tệp trước khi xoá), matchfix_b2 + err1_clean + uirow đỏ sẵn, test thiếu của MISSFIX.
4. Parser lấy tên phường làm đường (An Hải Bắc RID-622e2e1461, Hòa Quý RID-1608b219da) + câu hỏi ảnh lạc kiểu cũ (_ask_image_dup_confirm) còn nút sau đóng.
Ngoài lề thấy được: tin Gửi khách bản en còn tiện ích tiếng Việt ("View biển, Hồ bơi") — chưa ai hỏi Khanh.

## Bài học
- Không chạy bộ đầy đủ trong cây chính khi đang ff-merge: kết quả hỏng (phải dùng cây ghim commit).
- Agent code chạy test nền lâu (FIXPACK ~2 giờ); agent kiểm độc lập Sonnet bắt được test lỗi thời mà agent code bỏ sót.
- Worktree phiên này: TrueNestFIX, FIXB, GOLD, SF4, TEN2, BASE0911 (đều đã merge, trừ BASE0911 đang chạy) — gỡ được.
- Phiên khách (truenestassistant-91) nhận lỗi /s/ một căn mất "Xem thêm" trong lượt SLANG.
