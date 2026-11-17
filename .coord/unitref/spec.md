# UNITREF — mã căn / tầng ghi trong chữ khác nhau thì không hỏi trùng (đặc tả, 16/11/2026)

Khanh duyệt 16/11 (popup "Hiện tại + chốt mã căn"). Đọc `D:\TrueNest\codex_rules.md` trước khi làm.
Số đo nền (`.coord/dupharness/report.md`, biến thể T+UNIT): bộ A 160 cặp T 50/6/65/39 → T+UNIT 50/5/65/40 (độ đúng 89,3% → 90,9%),
không mất cặp trùng thật nào; bộ B 77 cặp DUPFIX không mất TP. Lợi nhỏ (chặn 1 câu hỏi sai) nhưng không có giá.

## Việc
Trong `_DupContext.judge_pair` (`db/listings.py`, luật trùng cùng môi giới), sau khi luật hiện tại nói "trùng", trả "không trùng" nếu hai tin
ghi tường minh mã khác nhau ở cùng một loại (cả hai bên đều có loại đó và hai tập không giao nhau):
- mã đầu tin: số 2–6 chữ số đứng đầu tin, ngay trước "cho thuê / căn hộ / nhà / villa";
- mã căn: sau "mã căn / căn số / unit / apartment", dạng `[chữ]?số{2,6}[chữ]?`;
- tầng: sau "tầng (thứ) / floor", 1–2 chữ số.
Chép đúng ý của `raw_refs` / `refs_conflict` trong `.coord/dupharness/harness.py:171-188` (regex chạy trên chữ đã bỏ dấu, chữ thường —
dùng hàm bỏ dấu sẵn có trong repo, không viết hàm thứ hai). Một bên thiếu thông tin → không chặn.
Áp cho mọi lý do khớp (ảnh, chữ, trường). Không đổi schema, không đổi đường hold/hỏi.

## Cổng (tự chạy, dán số)
1. Test mới `tests/test_unitref.py`: ca mã đầu khác (074 vs 265) → không hỏi; mã căn A1205 vs A1206 → không hỏi; tầng 5 vs 12 → không hỏi;
   một bên không có mã → vẫn hỏi như cũ; cùng mã → vẫn hỏi; chữ có dấu ("Tầng 5", "Mã căn") được bắt. Đột biến: gỡ chốt (monkeypatch) → đỏ.
2. Chạy lại bộ đo trên code mới: `python -B .coord/dupharness/harness.py` (chép thư mục `.coord/dupharness/` từ
   `D:\TrueNest\TrueNestAssistant\.claude\worktrees\goofy-zhukovsky-6b674c\.coord\dupharness\` vào worktree, không sửa harness):
   dòng T bộ A phải ra 50/5/65/40; bộ B TP không giảm (13); SC1–SC4 PASS. Không ra đúng → báo, không tự chỉnh regex cho khớp số.
3. `python -m pytest tests/acceptance/dupfix tests/test_dupfix_gate.py -q` xanh.
4. Tầng nhanh (`.coord/test-timing-2026-11-15/fast_tier_files.txt`) + `python -m pytest tests --ignore=tests/acceptance -n 4` (sửa db/).

## Ràng buộc
- Worktree `D:\TrueNest\TrueNestAssistant\.claude\worktrees\unitref`, nhánh `unitref` ĐÃ TẠO SẴN; không chạy lệnh git ghi, không commit/merge/deploy.
- Không đụng tệp của lượt REASKFIX (intake/review_queue.py, listings/write_core.py, bot/handlers/feat_intake.py, feat_listings.py).
- Không chạy code app ngoài pytest. Báo cáo ≤ 40 dòng tiếng Việt: tệp sửa, số từng cổng, đột biến.
