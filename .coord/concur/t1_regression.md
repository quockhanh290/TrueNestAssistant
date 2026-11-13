# T1 sau CONCUR "tệ hơn" khi bật AI: nguyên nhân (chỉ đọc, 4/11)

KẾT LUẬN: không phải bot chậm đi. T1 là thước đo sai chỗ; T2 (thẻ xác nhận thật) tốt lên.

1. Bộ đo (đã xác minh bằng đọc mã)
- Cùng harness mb_harness_wd.py, cùng burst, cùng kịch bản (paste = text + 0,5 s + 1 ảnh; fwd = text + 0,5 s + ảnh; album 4 ảnh), cùng uid riêng/lần gửi, cùng định nghĩa T1 (phản hồi ĐẦU TIÊN có t >= t_last, dòng 553-557, 593), cùng AI giả gamma(4;0,725) chặn luồng ~2,7-3,0 s.
- Khác: (a) trước: cây 2b8 + MB_CONCURRENT=256 (processor mặc định), run_all.sh chạy off và on SONG SONG trên cùng máy; sau: cây CC, không MB_CONCURRENT (PerUserUpdateProcessor(32)), chạy tuần tự, cpu_sys 20% thay vì 65-99%. (b) trước run 53-65 s, sau 11-17 s.
2. Khoá theo người (đã xác minh, concurrency.py 43 dòng)
- Mỗi uid một asyncio.Lock; chỉ chờ tin TRƯỚC CỦA CHÍNH uid đó, không chờ cửa sổ gom hay AI của người khác. Cửa sổ gom (COLLECT_WINDOW=5, MEDIA_GROUP_WINDOW=2, utils.py 424/561) là timer, không giữ khoá. Bộ đo gửi 2 update/uid (paste, fwd) hoặc 4 (album). Hàng đợi: queue_wait p95 0,09 s, max 0,36 s, depth max 6 (r26_burst50_on.json) => khoá không gây chờ đáng kể.
3. Cơ chế (đã xác minh bằng dòng thời gian sent.jsonl)
- Với paste, bot trả lời text ngay ("Em nhận text rồi") ~0,5 s TRƯỚC khi harness đặt t_last (sau ảnh). Khi vòng lặp không đứng, lời đáp này có t < t_last nên KHÔNG tính T1; T1 thành lần phản hồi kế = thẻ sau cửa sổ 5-7 s (+ AI). Mẫu: uid 30018 ack 1,61 < t_last 1,67 => T1 8,95; uid 30026 ack 1,73 >= t_last 1,73 => T1 0,0.
- Trước CONCUR vòng lặp đứng 16-31% => ack trễ qua t_last => T1~0 với nhiều ca: b20_on_r1 8/20 ca T1<=0,05 (p50 0,09), b20_off_r1 7/20; sau: 0/20, 0/20, 0/50, 3/50. Bot nhanh lên làm lời đáp sớm rơi ra khỏi cửa sổ đo của T1, nên T1 trông tệ đi.
- Sàn cố định sau CONCUR (off): fwd 1,3-1,5 s, album 3,4-3,6 s, paste 7,0 s (khớp cửa sổ gom). Bật AI cộng thêm ~AI trung bình: paste 7,03 -> 8,95-9,14 (+1,9-2,1; AI trung bình 2,7-3,0 s, một phần chồng cửa sổ), fwd +2-2,8, album +2,2-2,3. Đây là AI giả chặn luồng thật, không phải khoá.
- Con số: T2 (thẻ thật) trước -> sau. b50_on p50 10,1-12,2 -> 6,6; p95 16,1-16,3 -> 11,6. b50_off p50 8,8 -> 3,6; p95 11,7 -> 7,3. b20_on p50 7,8 -> 7,8 (không đổi; bị cửa sổ+AI chi phối), p95 11,8 -> 11,5. run_seconds 65 -> 17 (b50_on).
- Mức "T1<5s" sau CONCUR thấp (b50_on 18/50) vì sàn paste 7 s + AI ~ 9 s > 5 s ở mọi lần chạy; đó là cửa sổ gom, không phải nghẽn.
4. Nhãn
- Đã xác minh: định nghĩa T1, khoá theo uid không chờ timer/AI, ack-trước-t_last, T2 tốt lên, khác biệt môi trường (song song vs tuần tự, MB_CONCURRENT, cây).
- Thiếu bằng chứng: phần nhiễu máy trước CONCUR (cpu_sys 65-99%) đóng góp bao nhiêu cho T2 cũ; chưa tách cải thiện do CONCUR khỏi do chạy tuần tự.
- Chưa ai kiểm: bản thật có AI thật (độ trễ API có thể dài hơn 2,7 s) và có phải ack "Em nhận text rồi" là điều môi giới thật thấy ngay (có, theo sent.jsonl).
5. Đề xuất (không chạy)
- Đổi thước: báo T_ack (phản hồi đầu tiên của uid, kể cả trước t_last) và T2; bỏ "T1<5s" làm cổng, hoặc đặt sàn theo cửa sổ gom.
- Chứng minh tách biệt: chạy cây 2b8 với cùng lệnh tuần tự: `MB_CONCURRENT=256 MB_TREE='C:\tmp\mbtree-2b8' python mb_harness_wd.py --mode burst --n 50 --ai on --out X.json` (một lần, máy rảnh) rồi so T2 và số ca T1<=0,05 với r26_burst50_on.json.

## Quyết định chủ dự án 04/11
Cổng mới (thay "95% T1<5s"): sửa bộ đo — T_ack tính từ lúc gửi PHẦN ĐẦU của tin, p95 < 2 s; T2 (thẻ xác nhận) trừ cửa sổ gom cố ý (paste 5–7 s / album 2 s), p95 < 5 s. Chạy A/B xen kẽ bản cũ (C:\tmp\mbtree-2b8, MB_CONCURRENT=256) và CONCUR (TrueNestCC) cùng tải máy, mỗi cấu hình ≥2 lần; CONCUR không được tệ hơn bản cũ ở cấu hình nào.
