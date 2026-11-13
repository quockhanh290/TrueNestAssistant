# Bàn giao luồng môi giới — 06/11 ~22:20 Calgary

## Trạng thái
- Prod = main = 51a218d CONCUR (deploy 23:28 Calgary), 1 bot + 1 renter bot + 1 webapp.
- CONCUR xong: concurrency.PerUserUpdateProcessor (khoá theo người). Harness 3 lần/mức: 10 người trả lời đầu p95 0,53–0,78 s (trước 14,9 s), thẻ 9,3–10,1 s (trước 24 s; phần vượt là 5 s gom + AI giả trần 5,9 s, chờ hàng ~0,2 s). Kết quả C:	mp\multibroker\cc\.
- Đỏ có sẵn thêm: test_bot_menu openclients:0 (đỏ trên main từ R2b-2 a0285b4), compare_privacy detail chạy riêng xanh (lệch thứ tự khi -n 8).
- Commit hôm nay (tối): STALECARD 20d6395, TGTRIAL tools 6dbb32f, ALBUMDUP 58f2cdb, WAITSTATE 1eb8e9a.
- Nút Telegram thật btn7: 9/9 ĐẠT, 0 "trục trặc" (.coord/tgtrial/btn7.jsonl). Dữ liệu thử đã dọn tới since8.
- Đã xoá 21 câu hỏi trùng mồ côi (sao lưu _db_backups/orphan-dupholds-20261106-204614.db).
- 2 nháp An Thượng ngày 5/11 của Kevin (tg:92217a31f00c, tg:860aeaf90bbc) để nguyên, chờ Khanh nói có xoá không.
- notify_match của Kevin vẫn TẮT.

## Việc kế (theo thứ tự)
1. Khanh thử 3 phút trên điện thoại; đọc .coord/tgtrial/cau-chu-bot-06-11.md.
2. Bật lại notify_match Kevin (cleanup_trial.py --notify-match on) rồi mời ≤5 môi giới (quyết định CONCUR 6/11).
3. ~~CONCUR~~ ĐÃ XONG 51a218d (còn chạy btn8 kiểm lại, since9). Ghi chú cũ: làm lại PTB concurrent_updates + khoá theo từng môi giới trên main.
   - Tham khảo bản cũ ở D:/TrueNest/TrueNestCC (concurrency.py, bot.py, db/core.py, db/send_queue.py); cây đó lẫn code main cũ, chỉ lấy ý.
   - Lưu ý: _buffers, _media_groups, ctx.user_data đều theo người; khoá theo người giữ thứ tự tin của từng người. Job/callback cũng phải lấy khoá.
   - Cổng: harness C:\tmp\multibroker\mb_harness_main.py (cần worktree + chép .coord/fwdfix/sim/corpus.json), 3 lần mỗi mức n=5,10 lúc máy rảnh, 10 người p95 trả lời ≤5 s và thẻ ≤10 s; bộ hồi quy intake đầy đủ; chạy lại btn (run_trial --all) 9/9.
4. Ghi sự kiện vào/ra trạng thái chờ để đo cổng inbox (≥15% bài vào chỗ chờ VÀ ≥30% trong đó để quá 1 giờ, 2 môi giới × 7 ngày). Bảng gợi ý: thời điểm tạo/xong của paste_drafts, listing_duplicate_holds (đã có created_at/updated_at/status), cộng ghi cho thẻ chờ/hàng chờ/ảnh lạc (giờ đã lưu ở bot_user_state nhưng chưa có lịch sử).
5. Video lẻ (không trong album) bot vẫn nói "Em hiểu chữ và ảnh ạ". VIDEO >20 MB chỉ làm nếu Khanh muốn.

## Lệnh
- Hồi quy intake: xem commit message dfa7c7e/1eb8e9a (danh sách thư mục), thêm tests/test_intake_state_persistence.py. Đỏ đã biết: fwdfix_r5 N2 (dữ liệu lead thật).
- Đỏ có sẵn trên main, không do lượt này: tests/acceptance/c1/test_c1a_event_log.py (record_intake_event chưa có), tests/test_high_fixes.py TestGuidedPhotoStepText.
- Thử nút: `python scripts/dev/tgtrial/run_trial.py --all --log .coord/tgtrial/btnN.jsonl`, ghi since trước (`date +%s > .coord/tgtrial/real/sinceN.txt`), dọn: `cleanup_trial.py --since $(cat ...) --broker 9119079238 --db broker_bot.db --apply`.

## Cập nhật 07/11 ~00:00 Calgary (sau CONCUR)
- btn8 (Telegram thật, bản 51a218d): 7/9 ĐẠT, 0 trục trặc. Kịch bản 3, 4 trượt vì bot (đúng) hỏi trùng với nháp thử 5/11 còn sót; đã xoá 12 nháp thử 5/11 của Kevin + 46 ảnh R2 (Khanh duyệt, sao lưu _db_backups/tgtrial-20261106-234418.db). Đã dọn since9. Kịch bản 4 trả lời đầu 6–7 s (btn7: 5 s), chưa rõ do kiểm trùng ALBUMDUP hay song song → chạy lại btn9 để đo.
- Đo 100 người (C:\tmp\multibroker\c100\, cây C:\tmp\mbtree-c100 = 51a218d, script c100/run.sh): rải đều 0,5 và 1,5 tin/s đạt (trả lời p95 0,49/0,80 s). Dồn 3 s: 25 người 1,7 s, 50 người 6,2 s, 100 người 24 s + 25/33 forward bị giữ chờ ảnh (ghép hỏng).
- Nút thắt (watchdog wd_*.json): việc đồng bộ chặn vòng sự kiện tới 4,9 s: db/core.py connect, locations._whole_phrase, buildings.find_building, db/brokers.get_broker, spam.get_spam_status, state_persistence.update_user_data.

## VIỆC PHIÊN MỚI: CONCUR2 (Khanh popup 07/11: làm ngay)
1. Đẩy việc nặng đồng bộ ra khỏi vòng sự kiện (asyncio.to_thread hoặc tối ưu: cache kết nối/regex đã biên dịch, cache find_building). Đo lại watchdog trước/sau.
2. Ghép chữ-ảnh forward theo giờ gửi tin (message.date / thời điểm nhận), không theo giờ xử lý, để quá tải không làm hỏng ghép. Tìm nguyên nhân thật trước khi sửa (per_send 'kept' trong n100_s7.json).
3. Cổng: 100 người dồn 3 s trả lời đầu p95 ≤5 s, 0 bài giữ sai; rải 1,5 tin/s không xấu hơn; hồi quy đầy đủ (lệnh ở trên + tests/test_concurrency.py); btn9 9/9 trên Telegram thật.

## Cập nhật 07/11 ~03:10 Calgary (CONCUR2 + AIEARLY + đo 3 thứ)
- Prod = 6389b32 AIEARLY (sau 2a41029 CONCUR2, 99da65c TEXTFIX2 của phiên khách). btn9 (2a41029): 9/9 ĐẠT, 0 trục trặc; kịch bản 3 trả lời đầu 6 s (thiết kế gom forward 5 s, không do tải). Đã dọn since10. btn10 đang chạy (since11) → chấm + dọn.
- AIEARLY harness thẻ p95: 10 người 8,9→6,9 s; 1,5 tin/s 10,1→7,1 s; dồn 100 người 11,2/11,0→10,7/10,5 s (trả lời đầu 2,5/2,9 s). Chưa đo: số lần đọc lại khi chữ chia nhiều tin (RID50).
- Đo ảnh thật (72 file_id thật, script scratchpad measure_photos.py, kết quả C:\tmp\photo_measure.json): 1 ảnh ~5,9 s = getFile 0,9 + tải 1,25 + băm 0,05 + R2 3,5 (2 PUT gốc+thumb qua REST Cloudflare). 60 ảnh song song p50 6,3 s, p95 8 s, 1 getFile 15 s. getFile lỗi 8/24 và 10/60 khi song song (chưa rõ: id hỏng hay giới hạn). 1 khoá R2 measure- chưa xoá được.
  - _duplicate_photo_hashes (feat_intake ~2796) gọi upload_photo đủ đường (lưu máy + R2) chỉ để lấy mã băm, bỏ URL → trên đường ra thẻ khi nghi trùng (forward đủ bài có ứng viên trùng / cập nhật): +~6 s mỗi đợt 6 ảnh, và để lại ảnh R2 + local mồ côi. Hướng sửa: hàm chỉ băm (getFile+tải+băm ~2,3 s).
  - upload_listing_photos tải tuần tự từng ảnh (10 ảnh ~60 s), mỗi ảnh giữ 1 luồng của pool 64 → dồn 100 bài thì tải ảnh chiếm luồng, AI đọc phải xếp hàng (chưa đo).
- Anthropic (header thật): 13.000 lệnh/phút, 10 tr token vào/phút, 2 tr ra/phút. 1 bài ~1.220 vào/~550 ra → trần ~3.600 bài/phút, không phải nút thắt. Trần chi tiêu tháng xem console.
- Telegram: harness đếm 4,4 tin/bài (3,4 gửi + 1 sửa) + 2,8 reaction. 1,5 bài/s đỉnh 19 tin/s; dồn 100 người đỉnh 80–82 tin/s, 5–6 giây vượt 30/s. Code không có AIORateLimiter, intake gửi thẳng ctx.bot → bị 429 thì handler hỏng giữa chừng (thẻ có thể mất) + on_error gửi "trục trặc". Chưa đo giới hạn thật (cần nhiều chat thật).
- reply_ai: trần là số lần gọi (REPLY_AI_DAILY_CAP 30/môi giới, GLOBAL 1500/ngày), không theo tiền; tiền thật ~0,00007 USD/lần → trần toàn cục ~0,1 USD/ngày. Kevin hôm nay 27/30 lần do thử nút; code chưa miễn trần cho 2 tài khoản không giới hạn (quyết định 4/11).
