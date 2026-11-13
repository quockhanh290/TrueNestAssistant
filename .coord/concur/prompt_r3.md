TIẾP TỤC lượt CONCUR (lần 3). Cây đã có thay đổi chưa commit (git diff). Điều phối yêu cầu ĐƠN GIẢN HOÁ trước khi làm tiếp:
- BỎ mọi mẹo hard-link / chép tệp DB sang thư mục tạm / đổi đường mở SQLite theo os.name. Kết nối luôn mở đúng đường dẫn DB thật.
- Vấn đề Windows "test xoá DB khi kết nối cache còn giữ" xử lý ở tầng TEST HẠ TẦNG, không ở sản phẩm: thêm hàm công khai db.core.close_cached_connections() (đóng mọi kết nối cache của mọi luồng an toàn) và gọi nó trong tests/conftest.py (fixture autouse, trước khi test xoá/tạo DB) + ở các helper xoá DB dùng chung. Không sửa file test_*.py của acceptance.
- Phát hiện đổi tệp (inode/stat) giữ ở mức tối thiểu; nếu cần, so os.stat(...).st_ino như hiện có.
- Mục tiêu là diff db/core.py ngắn, đọc được; ghi trong báo cáo số dòng thêm/bớt db/core.py trước và sau đơn giản hoá.
Sau đó hoàn tất đề bài gốc dưới đây, gồm bước đo 4 cấu hình.

Đọc D:\TrueNest\codex_rules.md trước và tuân thủ. Cây làm việc: D:\TrueNest\TrueNestCC (tách từ main 2b8a6c3). Không commit.

Lượt CONCUR: bot chậm khi nhiều môi giới gửi cùng lúc. Đo (D:\TrueNest\TrueNestAssistant\.coord\concur\table_v5.txt): vòng sự kiện đứng 46–67% thời gian, 65–74% là SQLite, chủ yếu do db/core.py connect() mở kết nối mới mỗi lần (~5 ms; giữ kết nối 0,01 ms); regex locations._whole_phrase/buildings.find_building 7–12%; tick send_queue.send_due → renter.migrate chạy trên vòng lặp.

Test chấp nhận (KHÔNG sửa): tests/acceptance/concur/test_concur.py + baseline.json — hợp đồng nằm trong docstring đầu tệp; hiện 8 đỏ / 6 xanh, phải 14/14 xanh. Tóm tắt hợp đồng:
- db/core.py connect(path=None): cache theo (luồng, path or config.DB_PATH đọc lúc gọi); close() no-op nhưng rollback giao dịch còn mở; row_factory sqlite3.Row; gọi qua db.core.sqlite3.connect. Không để giao dịch mở qua await.
- Tệp mới concurrency.py ở gốc: update_key(update) (effective_user.id, không có thì effective_chat.id); class PerUserUpdateProcessor(telegram.ext.BaseUpdateProcessor) __init__(max_concurrent_updates): cùng khoá tuần tự đúng thứ tự đến (FIFO), khác khoá chồng lấn. bot.main() dùng .concurrent_updates(PerUserUpdateProcessor(n)).
- send_due: renter.migrate không chạy trên luồng vòng lặp (to_thread hoặc chỉ chạy một lần lúc khởi động — chọn cách giữ đúng hành vi), vòng lặp không khựng > 0,25 s.
- locations._whole_phrase: cache pattern đã biên dịch; buildings.find_building nếu làm nhanh được mà kết quả y baseline thì làm.
Lưu ý an toàn: trạng thái RAM dùng chung giữa các update (utils._buffers, _media_groups, user_data, các dict cấp module trong feat_*.py) nay có thể bị truy cập chồng lấn giữa NGƯỜI KHÁC NHAU — rà các chỗ có await giữa đọc và ghi trạng thái dùng chung không theo người; liệt kê trong báo cáo những gì đã kiểm. Job nền (JobQueue) không qua update processor — kiểm chúng không giẫm lên khoá theo người.

Trước khi nộp (R26), chạy và ghi số:
1. python -m pytest tests/acceptance/concur -q
2. python -m pytest tests -q -x --ignore=tests/acceptance/concur (bộ đầy đủ; trước đây 9.696 đạt / 2 đỏ có sẵn: decide25 test_viewing_reminders_go_out_on_a_busy_day, fwdfix_r5 N2) — ghi số đạt/đỏ, đỏ mới thì sửa.
3. bộ sim scripts/e2e/runner.py (trước đây 153/153).
4. Đo: dùng D:\TrueNest\TrueNestAssistant\.coord\concur\mb_harness_wd.py với MB_TREE='D:\TrueNest\TrueNestCC', KHÔNG đặt MB_CONCURRENT (để dùng processor của bot.main — kiểm harness không ghi đè; nếu có thì thêm cờ tắt ghi đè), MB_WD_OUT và --out ghi vào D:\TrueNest\TrueNestAssistant\.coord\concur\gate\. Chạy --mode burst --n 20 và --n 50, --ai off và on (4 lần), kèm CPU máy. Ghi T1 p50/p95, số tin T1<5 s / tổng, loop_lag max, stall_s/wall_s. Mức đạt: T1<5 s ≥ 95% ở cả 4; nếu chưa đạt, ghi số thật, đừng nới mức.
Báo cáo ngắn tiếng Việt: tệp đã sửa, cơ chế, số đo từng bước.
