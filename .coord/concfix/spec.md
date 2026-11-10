# CONCFIX — đặc tả vòng 0 (Opus, 10/11/2026)

Mục tiêu: 100 môi giới cùng lúc (kịch bản concur_load) đạt p95 T_ack ≤ 5 s, p95 T_done ≤ 10 s.
Nhánh `concfix` từ main 941d26a. Không đụng `webapp/share.py`, `renter_*`, `broker_bot.db`.

## 1. Đã đo hôm nay (máy rảnh, CPU 10 s trước 20–31%)
Công cụ: bản sao có gắn đo của `scripts/dev/concur_load.py` (đếm lời gọi commit() theo loại update,
số lời gọi API có chat_id mỗi giây, thời gian chờ trong bộ giới hạn 30/s). DB riêng C:\tmp\concfix\, C:\tmp\conc100\.

| lượt 100 người | p95 T_ack | p95 T_done | vòng lặp đứng | tổng commit | PASS |
|---|---|---|---|---|---|
| main như cũ (DELETE, FULL) | 4.75 | 13.72 | 0.85 s | 4702 lời gọi, 4.0 s | không |
| WAL + synchronous=NORMAL | 3.69 | 10.27 | 0 s | 4676, 0.0 s | không (lố 0.27 s) |
| WAL + FULL | 3.41 | 10.94 | 0 s | 4541, 1.3 s | không |
| WAL + NORMAL + switchinterval 1 ms | 3.36 | 9.47 | 0 s | 4568, 0.2 s | có (1 lần) |

10 người hôm nay (main): T_ack p95 0.52, T_done p95 4.61; với WAL+NORMAL: 0.48 / 4.56.

Lời gọi commit() mỗi update (giống nhau ở 10 và 100 người): ảnh 6.7, bấm Lưu (cfm) 9.0, trả lời giá
(text) 5.0, gửi khách (send2client) 1.0; ngoài update (job, persistence, seed) ~2200/lượt 100 người.
Nơi gọi nhiều nhất: `db/listings.update_listing` (ảnh 3/update, cfm 4/update), `record_intake_event`,
`remember_pending_album_photo`, `state_persistence.update_user_data`, `notify.queue_notification`.

PRAGMA hiện tại: `journal_mode=delete`, `synchronous=2 (FULL)`; không chỗ nào trong mã đặt PRAGMA.

Đo riêng chi phí một commit (bản sao DB thật, 300 lần): DELETE/FULL 1.9 ms; WAL/FULL 0.38 ms;
WAL/NORMAL 0.014 ms. Khi có 4 luồng Python bận CPU: mọi commit 32–47 ms, một SELECT 428 ms (p50)
— GIL: sqlite3 nhả GIL quanh mỗi câu lệnh, lấy lại phải chờ luồng khác. Nghĩa là: đĩa chậm hay luồng bận
CPU đều làm vòng lặp đứng vì DB chạy trên luồng vòng lặp.

**Phát hiện chính: sau khi bỏ chỗ đứng của DB, nút thắt còn lại là trần 30 tin/giây.** Lượt WAL+NORMAL+sw:
1596 lời gọi API có chat_id trong 60 s, 42/60 giây chạm ≥ 29/s. Chờ trong bộ giới hạn: editMessageText 900
lần p95 2.8 s, sendMessage 326 lần p95 3.1 s. Trong đó 370 lời gọi trang trí (tim 225, "đang gõ" 145) = 23%
chỗ trống — chúng chỉ đi khi còn chỗ "ngay lúc đó", nhưng chiếm luôn chỗ tin thật cần ngay sau.

**Chưa giải thích được:** báo cáo CONC100 (cùng công cụ, main 1b63b5d, có lượt CPU 22%) đo vòng lặp đứng
30–39 s và commit p50 6.2 ms; hôm nay 0.85 s và commit gần 0. Khả năng: đĩa/CPU bị phiên khác dùng (pytest
-n 8) — chưa kiểm. Cũng chưa kiểm: lời gọi commit() của concur_load phần lớn rỗng vì lỗi rò ở mục 2.2
(kết nối đã sang tự-commit nên chi phí ghi nằm ở execute, không ở commit). Vì vậy số "4720 commit, 22–25 s"
không dùng làm thước đo; cổng dùng T_ack/T_done.

## 2. Hướng chọn: (b) WAL + NORMAL, sửa rò kết nối; (e) chờ quyết
### 2.1 WAL + synchronous=NORMAL cho bot (bắt buộc vòng này)
- Khi bot bật pool (`enable_connection_pool` trong bot.main) : đặt `PRAGMA journal_mode=WAL` một lần trên
  `config.DB_PATH` (bền trong tệp DB); mỗi kết nối pool MỚI tạo đặt `PRAGMA synchronous=NORMAL`.
  Không đặt ở đường test/webapp ngoài pool trừ khi có lý do ghi vào commit. Đặt trong `db/core.py`, một chỗ.
- Lý do: đo được bỏ hết thời gian vòng lặp đứng (0.85 → 0 s), T_done p95 13.7 → 10.3, T_ack 4.75 → 3.7;
  một dòng cấu hình, không đổi thứ tự hay luồng chạy của handler.
- Rủi ro: (1) synchronous=NORMAL: mất điện/OS sập có thể mất vài giao dịch cuối (DB không hỏng); bot sập
  thường không mất gì → CẦN QUYẾT. (2) WAL sinh tệp `-wal`/`-shm` cạnh DB; ai chép tệp .db bằng shutil
  khi bot đang chạy sẽ thiếu phần trong -wal. Đã soát: `scripts/backup_db.py` và `db/migrate.py` dùng API
  backup của sqlite (đúng với WAL); `market_cells` mở `immutable=1` chỉ trên kho RID/Nhà Tốt, không phải DB bot.
  Webapp là tiến trình khác cùng DB: WAL cho đọc không chặn ghi — lợi; cần cùng máy, ổ cục bộ (đúng hiện tại).
### 2.2 Sửa rò chế độ giao dịch của kết nối pool (bắt buộc)
- `db/match._immediate` đặt `conn.isolation_level = None` trên kết nối mượn từ pool; `db/core._release` trả
  về pool mà không đặt lại → người mượn sau chạy tự-commit từng câu: chuỗi "execute A; execute B; commit"
  không còn nguyên khối, `rollback()` vô tác dụng. Sửa: `_release` đặt lại `isolation_level = ""` (mặc định).
### 2.3 (e) Dành chỗ cho tin thật trong bộ giới hạn 30/s — CẦN QUYẾT, vòng sau nếu cổng còn trượt
- Tim/"đang gõ" chỉ gửi khi còn ≥ K chỗ (đề xuất K=10/30) thay vì "còn chỗ ngay lúc này". Đổi hành vi thấy
  được: lúc đông người, ít tim/"đang gõ" hơn. Chưa đo; ước lượng giải phóng tới 23% chỗ.
### 2.4 Không chọn
- (a) chạy phần đồng bộ của handler ngoài vòng lặp: chạy cả handler ở luồng khác thì Bot/httpx gắn với vòng
  lặp chính, job_queue, asyncio.Lock và các dict mô-đun (`_buffers`, `_media_groups`) không an toàn luồng →
  rủi ro cao. Bọc `to_thread` từng lời gọi db: hàng trăm chỗ gọi trong hàm đồng bộ lồng nhau, nhiều luồng ghi
  cùng lúc → "database is locked". Số đo hôm nay: sau (b) vòng lặp đứng 0 s, nên chưa cần. Giữ hai test
  "future-a" làm thước đo nếu production cho thấy luồng bận CPU (bench GIL ở mục 1) làm vòng lặp đứng.
- (c) gom/bớt commit: sau WAL+NORMAL tổng commit 0.0–0.2 s/lượt → lợi không đo được, rủi ro đổi nguyên khối.
- setswitchinterval: một lần đo, chênh 0.8 s, nằm trong nhiễu; không dùng.

## 3. CẦN QUYẾT (chủ dự án)
1. synchronous=NORMAL (khuyến nghị) hay FULL: NORMAL nhanh hơn ~27 lần mỗi commit; mất điện có thể mất vài
   giây ghi cuối, DB không hỏng. FULL trong WAL vẫn hơn hiện tại 5 lần (đo: T_done 10.94, trượt).
2. Có làm (e) nếu cổng 100 người còn trượt sau (b) không (khuyến nghị: có, K=10, đo lại).

## 4. Cổng (đặt trước, không nới)
Máy rảnh: trước mỗi lượt `python -c "import psutil;print(psutil.cpu_percent(interval=10))"` < 30, nếu không chờ.
```
python scripts/dev/concur_load.py --n 100 --rep 1 --prof --out C:\tmp\conc100\cf_100_1.json
python scripts/dev/concur_load.py --n 100 --rep 2 --prof --out C:\tmp\conc100\cf_100_2.json
python scripts/dev/concur_load.py --n 10  --rep 1 --prof --out C:\tmp\conc100\cf_10_1.json
python scripts/dev/concur_load.py --n 50  --rep 1 --prof --out C:\tmp\conc100\cf_50_1.json
python -m pytest tests/acceptance/concfix tests/test_concurrency.py -q
python -m pytest -q            (bộ đầy đủ, xanh)
python -m scripts.e2e.runner --all     (160/160)
```
- 100 người, cả hai lần: p95 T_ack ≤ 5 s, p95 T_done ≤ 10 s, lost 0, sqlite.locked 0, ordering_violations 0
  (trường `PASS` của JSON = true).
- 10 người không chậm hơn hôm nay quá 10%: T_ack p95 ≤ 0.57 s, T_done p95 ≤ 5.07 s.
- 50 người (mốc CONC100 lần máy rảnh 30%: 2.11 / 9.1): T_ack p95 ≤ 2.32 s, T_done p95 ≤ 10.0 s.
- JSON lượt 100 phải cho thấy `stall_s` ≤ 1.0.
- `tests/acceptance/concfix`: hai test PRAGMA + test rò pool chuyển XANH (bỏ xfail); hai test "future-a"
  VẪN xfail (không được lật bằng cách nới ngưỡng); mọi đối chứng xanh.
- Nếu (b)+2.2 không qua cổng 100 người hai lần: dừng, báo số đo; không tự làm (e) khi chưa có quyết định.

## 5. Test chấp nhận — tests/acceptance/concfix/
Đi qua app thật (bot.main(), PerUserUpdateProcessor, handler thật, SQLite thật) trong tiến trình con
`cf_driver.py`; chỉ mạng Telegram là giả. "DB chậm" = mọi câu lệnh SQL của một người ngủ đồng bộ (đặt ở
factory kết nối sqlite3, dưới mọi hàm db/*).
- xfail strict (CONCFIX phải lật): `test_bot_db_runs_wal`, `test_bot_pooled_connection_synchronous_normal`,
  `test_pooled_connection_keeps_default_transaction_mode`.
- xfail strict "future-a" (giữ nguyên vòng này): `test_loop_heartbeat_not_stalled_by_slow_db` (nhịp 5 ms,
  hụt ≤ 50 ms; hiện hụt ~2.2 s), `test_other_person_not_held_by_slow_db` (B xong ≤ 0.5 s; hiện ~1.1 s).
- Đối chứng xanh + đột biến chứng minh đỏ được: `test_one_person_in_order` (đột biến bỏ khoá theo người →
  `..._mutation_goes_red`), `test_no_locked_errors_and_nothing_lost` (đột biến nuốt update →
  `test_nothing_lost_mutation_goes_red`), `test_slow_run_is_really_slow` (slow_ms=0 →
  `test_slow_db_fake_mutation_goes_red`), `test_pool_leak_check_sees_a_reset` (kiểm chính phép kiểm rò).

## 6. Tệp được sửa (Codex)
`db/core.py` (PRAGMA + `_release`), có thể `bot.py` (một dòng gọi nếu cần). Không sửa test chấp nhận.
