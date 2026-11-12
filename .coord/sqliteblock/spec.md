# SQLITEBLOCK — đặc tả (vòng 0, Opus, 12/11/2026)

Nhánh `sqliteblock`, tách từ main 495656c. Đọc kèm `.coord/sqliteblock/recon-2026-11-11.md` (bản ở cây chính).
Test chấp nhận: `tests/acceptance/sqliteblock/` (bộ chạy con `sb_driver.py`). Script đo: `.coord/sqliteblock/measure_ckpt.py`.

## 1. Số đo (12/11, máy đang chạy test của phiên khác)

Cách đo: DB mới trong thư mục tạm (không đụng broker_bot.db), bật pool đúng như bot
(`enable_connection_pool(wal=True)`), 20 tác vụ asyncio gọi db.* thật (create_listing,
update_listing_field, record_intake_event, create_client, add_note) **trên luồng vòng lặp**,
một tác vụ nhịp 5 ms đo trễ vòng lặp. Sau mỗi lần gọi đọc "salt" ở đầu tệp -wal: salt đổi =
WAL vừa được làm lại = lần gọi trước đó vừa chạy checkpoint tự động. "Đĩa nghẽn" = 2 tiến trình
ghi + fsync liên tục từng khối 16 MB lên cùng ổ. Mỗi kịch bản 40 s. CPU% = trung bình/đỉnh toàn máy.

| Kịch bản | lần gọi/s | Lần gọi có checkpoint: p50 / max, số lần > 100 ms | Lần gọi thường: p50 / max, > 100 ms | Vòng lặp đứng > 100 ms (trùng checkpoint) | -wal lớn nhất | CPU% |
|---|---|---|---|---|---|---|
| Ổ C, không nghẽn | 63 | 13 / 157 ms, 3/16 | 0,5 / 154 ms, 1 | 4 (3) | 4,6 MB | 65 / 86 |
| Ổ C, nghẽn | 62 | **145 / 193 ms, 14/15** | 0,4 / 170 ms, 1 | **16 (15)** | 7,2 MB | 29 / 58 |
| Ổ C, nghẽn, tải cao | 303 | **274 / 682 ms, 70/79** | 0,25 / 119 ms, 1 | **73 (72)** | 7,1 MB | 27 / 47 |
| Ổ D, nghẽn | 63 | 11 / 24 ms, 0/16 | 0,5 / 207 ms, 1 | 1 (0) | 4,3 MB | 90 / 100 |
| Ổ D, nghẽn, tải cao | 460 | 39 / 119 ms, 2/121 | 0,4 / 301 ms, 2 | 12 (5) | 4,0 MB | 97 / 100 |

Checkpoint gọi riêng (PASSIVE, WAL ~1.000 trang): ổ C không nghẽn p50 24 ms; ổ C nghẽn p50 201–240 ms, max 562 ms.
Ổ D: 25–27 ms dù có tiến trình nghẽn (máy 90–100% CPU; tiến trình nghẽn trên D không làm chậm fsync rõ).

Kết luận đo:
- **Đã xác minh:** checkpoint tự động chạy bên trong lần commit trên luồng vòng lặp; khi đĩa chậm, đó là nguồn
  chính làm vòng lặp đứng (ổ C nghẽn: 15/16 và 72/73 lần đứng > 100 ms trùng checkpoint; lần gọi thường p50 < 0,5 ms).
  -wal luôn quanh 4–7 MB (1.000 trang), không phình.
- **Thiếu bằng chứng:** mức 13 s của lần đo 10/11. Lần đứng dài nhất đo được hôm nay 0,7 s. Cơ chế giống, độ lớn
  chưa tái tạo; ổ D (ổ của bot thật) không nghẽn được bằng cách này.
- **Đã xác minh (rủi ro của phương án A làm thô):** tắt checkpoint tự động + checkpoint PASSIVE mỗi 5 s qua
  asyncio.to_thread (tối đa 5 lượt): vòng lặp hết đứng vì checkpoint (0 lần trùng), nhưng **WAL không làm lại được
  khi có ghi liên tục** (ghi xen vào trong lúc checkpoint nên số trang đã chép luôn thiếu vài trang):
  ổ C 62 lần/s → 0 lần làm lại, -wal 63 MB sau 40 s; 580 lần/s → 607 MB; ổ D 481 lần/s → 431 MB; ổ D 62 lần/s → làm lại được
  (17 lần, 16 MB). Một lần gọi trên vòng lặp lên 3,1 s ở kịch bản 607 MB (chưa giải thích được — có thể do tệp -wal
  lớn dần khi đĩa nghẽn). Vì vậy phương án A **phải có trần** (mục 2.3).

Lệnh tái tạo (ví dụ): `python .coord/sqliteblock/measure_ckpt.py --dir <tạm> --seconds 40 --writers 20 --stress 2 --pause 0.2,0.45 --ckpt-probe 5`;
mô phỏng A: thêm `--autockpt 0 --periodic 5 --passes 5`.

## 2. Sửa (phương án A + trần), chỉ `db/core.py` và `bot.py`

### 2.1 Commit trên mọi luồng của bot không tự checkpoint — `db/core.py`
- `connect()` nhánh pool, `db/core.py:568-571`: kết nối pool mới khi `_POOL_SYNC_NORMAL` thì ngoài `synchronous=NORMAL`
  đặt thêm `PRAGMA wal_autocheckpoint=0` và `PRAGMA journal_size_limit=67108864`.
- Không đổi nhánh không-pool (`db/core.py:573`): test và webapp giữ như cũ (webapp là tiến trình riêng, tự checkpoint
  trong tiến trình của nó, không chặn vòng lặp bot).
- Ghi lý do + số đo mục 1 vào docstring `enable_connection_pool` (`db/core.py:463-489`).

### 2.2 Hàm checkpoint chạy ngoài vòng lặp — `db/core.py` + `bot.py`
- Thêm `db.core.checkpoint_wal(path=None, passes=5, cap_bytes=64 MiB)` (đồng bộ, gọi qua thread):
  mở **kết nối riêng** `sqlite3.connect(path)` (không lấy từ pool), chạy `PRAGMA wal_checkpoint(PASSIVE)` tối đa `passes`
  lượt, dừng khi `log == checkpointed`; nghỉ ngắn (~50 ms) giữa các lượt để một lần ghi kịp làm lại WAL. Đóng kết nối.
  Trả dict `{busy, log, checkpointed, passes, ms, wal_bytes, truncated}`.
- `bot.py`: hàm `async def _wal_checkpoint_job(ctx)` gọi `await asyncio.to_thread(db.core.checkpoint_wal)`, bắt mọi lỗi
  và log cảnh báo (job chết thì WAL phình); log cảnh báo khi `ms > 1000` hoặc khi dùng TRUNCATE.
- `register_jobs` (`bot.py:153-174`): `app.job_queue.run_repeating(_wal_checkpoint_job, interval=60, first=30, name="wal_checkpoint")`.
- Dưới trần chỉ dùng PASSIVE. Không dùng FULL/RESTART/TRUNCATE: chúng giữ khoá ghi, lần ghi trên vòng lặp sẽ chờ trong
  busy handler = đúng lỗi đang sửa.

### 2.3 Trần -wal
- Sau các lượt PASSIVE, nếu tệp -wal > `cap_bytes` (64 MiB) thì chạy một lần `PRAGMA wal_checkpoint(TRUNCATE)` trên
  kết nối riêng đó (vẫn trong thread). Lần này có thể làm vòng lặp chờ khoảng một lần fsync (đo: 0,2–0,6 s khi đĩa
  nghẽn) — chấp nhận vì chỉ xảy ra khi đã có ~64 MB ghi chưa chép, hiếm ở tải thật. Ghi log mỗi lần.
- `journal_size_limit` (2.1) cắt tệp -wal về ≤ 64 MiB mỗi khi WAL được làm lại.

### 2.4 Không đổi
Thứ tự ghi, khoá theo người (`concurrency.py`), `feat_*`, webapp, nhánh không-pool, test cũ.

## 3. Test chấp nhận (`tests/acceptance/sqliteblock/test_sqliteblock.py`)
Trên main 495656c: **5 đỏ / 3 xanh / 1 bỏ qua** (93 s).
- Đỏ (phải xanh sau sửa): commit ~2.500 trang trên luồng vòng lặp không đổi tệp DB chính; bot đăng ký job
  checkpoint ≤ 60 s; câu `wal_checkpoint` của job chạy ngoài luồng vòng lặp; dưới trần chỉ PASSIVE; sau job tệp DB chính
  có dữ liệu và lần ghi sau làm lại WAL.
- Xanh (rào, phải giữ): đối chứng tải đủ lớn; 5 chu kỳ ~1.500 trang + job giữ -wal ≤ 16 MiB; sau đợt ~80 MB + job, -wal ≤ 64 MiB.
- Cổng số đo (chỉ chạy khi `SQLB_GATE=1`, ~60 s, ổ tạm C có tiến trình nghẽn): ≤ 5 lần gọi > 100 ms (main: 15),
  không lần nào > 1 s, -wal ≤ 80 MiB, job sản phẩm chạy ≥ 5 lần. Trên main đỏ theo cấu tạo (chưa có `checkpoint_wal`).

## 4. Câu hỏi để chủ dự án (không chặn)
- Chu kỳ 60 s và trần 64 MiB là mặc định đề xuất, chưa đo ở tải thật của bot (tỷ lệ ghi thật chưa ai đo).
- Mức 13 s chưa tái tạo; nếu sau sửa vẫn thấy đứng nhiều giây thì nguyên nhân khác (recon mục B: 210 hàm async gọi DB thẳng).
