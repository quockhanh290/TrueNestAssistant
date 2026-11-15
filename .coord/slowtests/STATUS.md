# Test chậm 15/11 — bàn giao (nhánh slowtests, chưa gộp main)

Số đo máy tải nặng (nhiều phiên khác chạy pytest cùng lúc), so cùng điều kiện trước/sau.

| Mục | Trước | Sau | Số đạt trước = sau |
|---|---|---|---|
| uirow (8 biến thể header + cả tệp) | 699 s | 243 s | 67 = 67 |
| cb2b: 3 test pacing 500 tin | 73-82 s mỗi test | 11-12 s mỗi test | 155 = 155 (tệp 422 s -> 179 s) |
| readfix4 | 159 s | ~50 s | 79 = 79 |
| intake_matrix (1153 ô) | không xong trong 20 phút (518 ô / 1176 s, ước ~44 phút) | 393 s | 1149 đạt + 4 skip |
| cb3_gate_r4 | 1160 s | 527 s | 180 = 180 |

Nguyên nhân thật: (1) uirow = 8 lần quét 30 trang, chủ yếu chờ tải, chạy nối tiếp; (2) cb2b/cb3/matrix = hàng nghìn kết nối SQLite mở-đóng + fsync mỗi commit trên Windows;
(3) matrix còn bị asyncio debug mode của IsolatedAsyncioTestCase (linecache.checkcache ~25%); (4) readfix4 = `_is_generic_osm` gọi 1,2 triệu lần.

Đột biến (trong tiến trình, không sửa tệp đĩa): xem báo cáo cuối. Tệp thêm: scripts/dev/nightly_full.ps1, register_nightly.ps1.
Task Scheduler `TrueNest-nightly-full-tests` đã đăng ký 11:00 hằng ngày; phiên này đã TẠM TẮT lúc đo, bật lại bằng `Enable-ScheduledTask -TaskName TrueNest-nightly-full-tests`.

Đột biến matrix: cắt _keep_and_tell (plugin trong tiến trình) trên 122 ô đại diện -> sau 7 đỏ / 112 đạt / 3 skip; số 'trước' xem báo cáo cuối.
