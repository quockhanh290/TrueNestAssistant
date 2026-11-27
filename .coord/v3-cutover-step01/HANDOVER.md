# Bàn giao V3CUT Bước 0 + 1 (27/11/2026, phiên hết hạn mức giữa chừng)

Cây: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0`, nhánh `claude/v3-cutover-step01` (từ origin/main 55562600). CHƯA commit gì.

Xong (chưa commit):
- Cổng nút công tắc (Opus): 5 tệp test sửa (test_bot_menu, test_button_cap, test_listing_manage_parity, test_miniapp_cleanup, test_morning_brief);
  9 tệp đo 180 xanh/0 đỏ ở cả WEBAPP_UI=v2 và v3; đột biến bắt được. Test chấp nhận mới tests/test_v3_cutover_step0.py: 2 xanh, 5 đỏ đúng lý do (chờ code).
- Máy quét Bước 1 (Sonnet): .coord/v3-cutover-step01/sweep/ (test_sweep.py, aggregate.py, summary.md/json, routes.json); ảnh ui/v3-cutover-sweep-2026-11-27/
  (95 ảnh, chua-co-mau/ 15 ảnh + index.md). Lượt nền: 59 route, 0 trắng, 0 cờ V2, 10 route lỗi console do id bịa, /welcome Back ẩn (chưa rõ cố ý).

Đang chạy lúc hết hạn mức (kiểm kết quả trong cây, đừng tin là đã xong):
- Sonnet code Bước 0 theo .coord/v3-cutover-step01/brief-sonnet-code.md (kho_review/kho_age/ops_signals_data theo công tắc, bỏ v2 pages-tools.js khỏi v3, /tools → /listings, bản đồ trang).
- Sonnet máy quét: gieo dữ liệu thật cho 10 route lỗi console, đối chiếu /welcome, lọc lại chua-co-mau.

Còn lại:
1. Kiểm diff code Sonnet (chỉ các tệp trong brief-sonnet-code.md), chạy tests/test_v3_cutover_step0.py (7/7), 9 tệp ở v2+v3, tests/test_v3_*.py -n 4, tầng nhanh, tests/acceptance/khoreview (đỏ không tăng).
2. 28 tệp acceptance (.coord/v3-cutover-step01/acc_files.txt) chạy -n 4 theo nhóm ở WEBAPP_UI=v2 và v3, ghi số đỏ thật.
3. Chạy lại máy quét trên code cuối; gửi thư mục chua-co-mau cho điều phối.
4. Commit tệp tường minh (không gồm ui/**/*.png — bị gitignore), nộp điều phối hash + số đo.
