# REASKFIX — môi giới đã chọn "căn khác" thì bot/web không hỏi lại cặp đó (đặc tả, 16/11/2026)

Khanh duyệt 16/11 ("Làm luôn"). Đọc `D:\TrueNest\codex_rules.md` (R1–R26) trước khi làm.

## Lỗi (đã đo bằng `.coord/dupharness/probe_reask/test_probe_reask.py`)
Đường đúng: `intake/review_queue.py` `notice_duplicate` (:902, lọc bằng `_asked_before` / `_answered_old_ids` :911-934) và `draft_match` (:887/:893) — KHÔNG hỏi lại.
Ba đường SAI vẫn hỏi lại cặp đã trả lời "căn khác" (`dup_new` :741 → `claim_duplicate_hold` → `db/listing_dupupdate.py:225`):
1. `listings/write_core.py` `submit_listing(duplicate_action="ask")` :115-123 trả `possible_duplicate` cho cặp đã trả lời.
2. `listings/write_core.py` `attach_photos` :168-169 → bot `bot/handlers/feat_intake.py:4642` hỏi lại ở :4660-4668 (và `feat_listings.py:832`).
3. `feat_intake.py:2646` gọi thẳng `find_duplicate_listing`; chỉ né được nhờ `context.user_data['dup_confirmed']` (đặt :3399) — mất khi bot khởi động lại. `_ask_duplicate_confirm` (:2963) dùng `create_duplicate_hold`, không phải `create_duplicate_hold_once`.
(Số dòng là lúc đo; tự tìm lại theo tên hàm.)

## Việc
- Một hàm dùng chung (đặt cạnh `_answered_old_ids`, không viết luật thứ hai) trả các id căn cũ môi giới đã trả lời "căn khác" cho tin này; ba đường trên lọc ứng viên qua nó TRƯỚC khi hỏi, đọc từ DB (`listing_duplicate_holds`), không từ `user_data`.
- `_ask_duplicate_confirm` dùng `create_duplicate_hold_once` (hoặc tương đương) để không đẻ hold trùng.
- Nếu sau lọc vẫn còn ứng viên khác (căn cũ chưa từng hỏi) thì vẫn hỏi căn đó — chỉ bỏ cặp đã trả lời.
- Bot = web: cùng hàm cho bot và `webapp/api_canxem.py` / đường web gọi `write_core`.
- Không đổi luật khớp (`_DupContext.judge_pair`), không đổi schema.

## Cổng (tự chạy trước khi nộp, dán số)
1. Sửa bài thử `probe_reask` thành test hồi quy trong `tests/test_reaskfix.py`: 3 tình huống (gửi tin web/write_core, thêm ảnh vào tin nháp, bot khởi động lại = `user_data` rỗng) → 0 lần hỏi lại; cộng 1 ca: căn cũ KHÁC chưa trả lời vẫn được hỏi. Đột biến: gỡ bộ lọc (monkeypatch) → test đỏ.
2. `python -m pytest tests/acceptance/dupfix -q` và các test hold của photofix2 (`grep -l duplicate_hold tests`) vẫn xanh.
3. Tầng nhanh: `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })`.
4. Sửa tệp chung (db/, feat_intake.py) → thêm `python -m pytest tests --ignore=tests/acceptance -n 4`.

## Ràng buộc
- Worktree + nhánh `reaskfix` từ origin/main; KHÔNG commit, KHÔNG merge, KHÔNG deploy — điều phối commit sau khi kiểm.
- Không chạy code app ngoài pytest (import có thể xoá broker_bot.db). Không đụng `.coord/dupharness/`, `.coord/leadharness/`.
- Báo cáo ≤ 40 dòng tiếng Việt: đường dẫn worktree, danh sách tệp sửa, số test mỗi cổng, kết quả đột biến.
