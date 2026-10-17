# Đề giao việc cho Codex: nhắc việc và việc định kỳ (17/10/2026)

Nguồn: `docs/design/reminders-2026-10-17.md` (đặc tả đã duyệt, mục 10.1 là quyết định của chủ dự án và ghi đè khuyến nghị). Tài liệu này chỉ gồm đề giao việc và cổng kiểm; không có dòng code nào được sửa khi viết nó.

Cách dùng: mỗi lượt có một khối giữa hai dòng `===== PROMPT LUOT x: BAT DAU =====` và `===== PROMPT LUOT x: KET THUC =====`. Chỉ sao chép phần nằm giữa hai dòng đó cho Codex. Mỗi khối viết bằng tiếng Anh thường, tự đủ ý (Codex không đọc tài liệu này), không chứa ký tự backtick (đã kiểm bằng lệnh đếm, xem mục 6). Phần giải thích ngoài khối là tiếng Việt cho người điều phối.

Ba nhãn: **đã xác minh** (đọc code/đo), **thiếu bằng chứng**, **chưa ai kiểm**.

---

## 1. Thứ tự và phân tuyến tệp

```
Lượt 0 (chữ, nhỏ) -> Lượt 1 (nền) -> +-- Lượt 2  (lịch xem: R1, R2)
                                      +-- Lượt 3A (ba bản tin: R3, R4, R5)     chạy song song
                                      +-- Lượt 3B (tồn khách + tin cũ: R6, R7)
                                                      -> cổng kiểm -> Lượt 4 (xoá 8 script + tệp test, trả câu hứa)
```

Lý do thứ tự: lượt 0 và lượt 1 cùng sửa `bot.py`, nên chạy nối tiếp. Lượt 2, 3A, 3B song song được vì lượt 1 tạo sẵn ba tệp "chỗ trống" (mỗi tệp một lượt) và bộ tick tự gọi cả ba; không lượt nào phải sửa `bot.py` đăng ký thêm trừ ba dòng `elif` của lượt 2 trong nhánh `vw:` (lượt 3A, 3B bị cấm sửa `bot.py`). Lượt 4 phải sau cổng kiểm của lượt 2, 3A, 3B (quyết định Q8: xoá script cũ chỉ sau khi job mới qua cổng).

Tất cả lượt giả định các thay đổi chưa commit hiện nay của `bot.py`, `db/*`, `feat_*.py`, `webapp/*` đã được commit trước khi giao. Đề dựa vào mã trên đĩa lúc viết (17/10/2026); số dòng có thể lệch vài dòng, đề luôn nêu cách tìm bằng chữ.

| Lượt | Tệp được sửa/tạo (và chỉ những tệp này) | Chạy song song với |
|---|---|---|
| 0 | `hints.py`, `bot.py` (chỉ chuỗi chữ), `feat_evening.py` (chỉ chuỗi), `feat_refresh.py` (chỉ chuỗi), `tests/test_reminder_promises.py` (mới) | không |
| 1 | `db/core.py`, `db/remindlog.py` (mới), `db/__init__.py` (chỉ export), `feat_reminders.py` (mới), `feat_remind_viewings.py` / `feat_remind_digests.py` / `feat_remind_backlog.py` (mới, rỗng), `bot.py` (hàm `register_jobs` + bộ ghi "thấy lần cuối"), `webapp/api_clients_deals.py` (chỉ bảng nhãn), `webapp/static/v2/pages-more.js` (chỉ bảng mô tả), `tests/reminder_helpers.py`, `tests/test_reminder_foundation.py`, `tests/test_reminder_prefs.py` (mới) | không |
| 2 | `feat_remind_viewings.py`, `db/remind_viewings.py` (mới), `feat_viewings.py` (chỉ thêm hàm mới), `bot.py` (chỉ 3 dòng `elif` trong nhánh `vw:`), `tests/test_remind_viewings.py` (mới) | 3A, 3B |
| 3A | `feat_remind_digests.py`, `db/remind_digests.py` (mới), `tests/test_remind_digests.py` (mới) | 2, 3B |
| 3B | `feat_remind_backlog.py`, `db/remind_backlog.py` (mới), `tests/test_remind_backlog.py` (mới) | 2, 3A |
| 4 | xoá 8 script cũ + `tests/test_reminder_scripts.py`; sửa chữ ở `hints.py`, `bot.py` (chuỗi), `feat_evening.py` (chuỗi), `feat_refresh.py` (chuỗi), `feat_stale.py` (docstring); sửa `tests/test_reminder_promises.py` | không |

Kiểm không giao nhau (đã đối chiếu bảng trên): lượt 2, 3A, 3B không có tệp chung; `bot.py` chỉ lượt 2 được sửa trong nhóm song song. Điều phối nên chạy `git status` sau mỗi lượt song song và so với cột tệp; tệp lạ = dừng và điều tra.

---

## 2. Chỗ đặc tả lệch code (đã xác minh bằng đọc code lúc viết đề)

| # | Đặc tả nói | Code thực tế | Cách đề xử lý |
|---|---|---|---|
| 1 | Mục 2.5: hai chỗ phải sửa kèm khi thêm tuỳ chọn (`NOTIFY_PREFS`, nhãn web) | Có **chỗ thứ ba**: `webapp/static/v2/pages-more.js` dòng 202-205 là bảng mô tả riêng; khoá lạ sẽ không có mô tả | Lượt 1 sửa cả ba, có test quét tệp |
| 2 | Q10: "hoạt động" gồm "có nhắn bot" | **Không có cột nào ghi lần cuối nhắn bot** (`brokers` chỉ có `updated_at` đổi khi sửa hồ sơ/đếm) | Lượt 1 thêm `brokers.last_seen_at` + bộ ghi giới hạn 1 lần/10 phút/người. **Cần chủ dự án biết**: thêm một lần ghi DB nhẹ cho mỗi tin nhắn đến |
| 3 | Q4 B: nút "Khách không đến" | `VIEWING_STATUSES = (scheduled, done, cancelled)` (`db/viewings.py:12`), web và bộ kiểm dựa vào ba giá trị này | Lượt 2: "Khách không đến" = `cancelled` + ghi chú "Khách không đến". **Cần chủ dự án quyết** nếu muốn trạng thái riêng (sửa web + validator, lượt riêng) |
| 4 | Mục 5.4: "gộp tối đa 5 lịch vào một tin (xem Q của cụm gộp ở mục 8)" | Mục 8 **không có câu hỏi nào như vậy**; quy tắc gộp không được định nghĩa | Lượt 2 không gộp: mỗi buổi một tin, tối đa 5 tin/môi giới/lượt tick. Đã ghi vào đề là đơn giản hoá có chủ ý |
| 5 | Mục 6 R5 điểm 3 và mục 11: "chưa đọc ràng buộc UNIQUE của `pending_checklist`" | **Có**: `db/core.py:188-189` tạo `idx_pcl_unique` trên `(broker_id, kind, ref_id)`; `INSERT OR IGNORE` chặn trùng dù `id` ngẫu nhiên | Lượt 3A chỉ cần test chứng minh, không phải sửa |
| 6 | Mục 11: "chưa đọc `db.get_client` có yêu cầu `broker_id` không" | `db/clients.py:74`: `broker_id` là tham số **tuỳ chọn** (thiếu thì không lọc chủ) | Lượt 3B bắt truyền `broker_id` và có test chéo môi giới |
| 7 | Mục 1: 7 chỗ hứa chưa có thật | Grep thấy thêm **3 chỗ** trong `bot.py`: dòng 96 "Sau buổi xem em hỏi feedback từng căn", dòng 145 và 176 "nhắc follow-up". Số dòng cũng đã dịch (87, 108, 109, 110 thay vì 85, 106, 107, 108) | Lượt 0 xử lý cả 10 chỗ; lượt 4 trả lại |
| 8 | Test 34 của mục 9.2: "có thể cần tách phần đăng ký ra hàm riêng" | `main()` (`bot.py:1375`) đăng ký job trực tiếp, không có hàm riêng | Lượt 1 tách `register_jobs(app)` |
| 9 | Mục 0 nói `tests/test_reminder_scripts.py` chưa commit | Nay đã được theo dõi trong git (`git ls-files` có) | Lượt 4 xoá tệp này cùng 8 script |
| 10 | Q10 chỉ nói "bản tin" | Đề áp bộ lọc "hoạt động 30 ngày" cho R3-R7 (mọi tin chủ động theo lô), **không** cho R1/R2 (gắn với một lịch xem cụ thể) | Ý đề, không phải lệnh của đặc tả; cần chủ dự án xác nhận |
| 11 | Mục 2.1: "ghi `window_key` của R1 là giờ hẹn" | Nhắc lỗi mạng tối đa 3 lần (R1) cần thao tác "chiếm lại" hàng `failed` | Lượt 1 có `claim(..., max_attempts)` dùng một lệnh `UPDATE ... WHERE status='failed' AND attempts<?` để vẫn nguyên tử |

Số đo nền (đã đo lúc viết, **cây làm việc đang có thay đổi của luồng khác, không phải trạng thái đã commit**): `pytest tests -q` với `BOT_DB_PATH` tạm cho **268 xanh, 7 đỏ**: `tests/test_flows.py::TestGuidedIntake::test_full_walkthrough` (lỗi `FileNotFound`) và 6 test trong `tests/test_parser_misreads.py` (tệp của luồng khác). Đo lại sau khi các luồng kia commit; cổng bên dưới so "tập test đỏ" với tập nền đo lại, không so với con số này.

---

## 3. Chung cho mọi cổng kiểm của điều phối

Điều phối chạy lại tất cả lệnh sau tự mình, không tin báo cáo của Codex. Mọi lệnh pytest đặt `BOT_DB_PATH` ngay trong lệnh (PowerShell):

```
$env:BOT_DB_PATH = "$env:TEMP\gate_<luot>.db"; python -m pytest tests -q -p no:cacheprovider
```

Cổng chung:
1. `git status --short`: chỉ có tệp thuộc cột "được sửa" của lượt (mục 1). Có tệp khác = dừng, điều tra.
2. `git diff --stat` khớp mô tả trong báo cáo (số dòng, tên tệp).
3. Toàn bộ `tests/`: tập test đỏ **bằng** tập nền (không thêm test đỏ nào); số test xanh tăng đúng bằng số test mới Codex báo. Số test mới Codex báo phải khớp `pytest --collect-only -q <tệp mới>` (đếm lại; "kết quả quá tròn" thì nghi công cụ).
4. Không tệp nào của lượt chứa ký tự mã màu hex hay `window.Telegram` ngoài chỗ cho phép: `rg -n "#[0-9a-fA-F]{3,6}\b" <tệp js đã sửa>` không ra dòng mới.
5. Không có `broker_bot.db` bị đổi: so `git status` và thời điểm sửa tệp (`ls -l broker_bot.db`) trước/sau.
6. Đối chiếu số học chéo: số dòng `reminder_log` theo `kind`/`status` trên bản sao DB sau diễn tập = số tin trong danh sách `planned` mà lệnh diễn tập in ra (diễn tập thì 0 dòng; chạy thật trên bản sao với bot giả thì bằng số tin).
7. Phá thử (mục từng lượt): điều phối tự làm 1 trong các phá thử bằng cách sửa tạm tệp nguồn trong một bản sao thư mục (không sửa cây thật), chạy đúng test đã nêu, phải đỏ.

Cách dựng bản sao DB an toàn (đặc tả mục 9.1), dùng cho các cổng cần dữ liệu thật:

```
python -c "import sqlite3,os; s=sqlite3.connect('file:broker_bot.db?mode=ro',uri=True); d=sqlite3.connect(os.environ['TEMP']+'/gate_copy.db'); s.backup(d); d.close(); s.close()"
```

Chạy từ gốc repo; mở DB thật ở chế độ chỉ đọc là việc **của điều phối**, không phải của Codex. Sau đó mọi lệnh khác trỏ `BOT_DB_PATH` tới `gate_copy.db`.

---

## 4. Cổng kiểm riêng từng lượt

### Lượt 0
- Lệnh: `$env:BOT_DB_PATH = "$env:TEMP\gate_0.db"; python -m pytest tests/test_reminder_promises.py -q -p no:cacheprovider` rồi cả `tests/`.
- Mong đợi: test mới xanh (số test = số cặp trong danh sách + 2 test bảo vệ); `git diff --stat` chỉ 4 tệp nguồn + tệp test, mỗi tệp nguồn chỉ đổi dòng chuỗi (điều phối đọc `git diff`: không dòng logic nào đổi); grep `nhắc trước giờ hẹn|Sáng 8h|Tối 21h|em nhắc|em sẽ nhắc|nhắc follow-up|em hỏi feedback` trong `*.py` gốc (trừ 8 script cũ) = 0 dòng.
- Phá thử: khôi phục một câu bị gỡ trong bản sao (ví dụ `hints.py`) rồi chạy test mới: phải đỏ.
- Cần chủ dự án đọc: bản chữ mới của 10 chỗ (Codex phải liệt kê trong báo cáo).

### Lượt 1
- Lệnh: hai tệp test mới rồi cả `tests/`. Diễn tập trên bản sao: `$env:BOT_DB_PATH = "$env:TEMP\gate_copy.db"; python -m feat_reminders --dry-run --now 2026-10-18T08:05:00+07:00`.
- Mong đợi:
  - Test mới xanh; số test >= 25 (danh sách trong đề liệt kê khoảng 20 hành vi, nhiều hành vi có 2-3 test).
  - Di cư hai lần trên bản sao: chạy `python -m db.migrate` hai lần liên tiếp trên `gate_copy.db`; sau lần hai, `SELECT sql FROM sqlite_master` giống hệt sau lần một; `reminder_log` có 0 dòng; `brokers` có đủ cột `notify_viewing`, `notify_digest`, `notify_followup`, `last_seen_at`; số môi giới có ba cột mới bằng 1 là 12/12 (số đã đo ở DB mẫu; nếu DB đổi thì bằng tổng môi giới).
  - Lệnh diễn tập in 0 tin (các handler còn rỗng) và `SELECT COUNT(*) FROM reminder_log` vẫn 0.
  - `python -m feat_reminders` không có `--dry-run` thoát với lỗi, không chạy gì.
  - Đăng ký job: test dựng `Application` thật thấy `reminder_tick` chu kỳ 300 giây, `_outbox_poller` 30 giây, `purge_share_bookings`, `purge_reminder_log` 03:20 giờ VN.
  - Trên web: `GET /api/notify/prefs` trả 7 mục, mỗi mục có nhãn tiếng Việt (không có nhãn trùng với khoá trần); điều phối mở `webapp/static/v2/pages-more.js` đếm 7 khoá trong bảng mô tả.
- Phá thử: đổi `INSERT OR IGNORE` thành kiểm-rồi-chèn: test chiếm chỗ nguyên tử đỏ; bỏ một khoá khỏi bảng nhãn web: test danh sách tuỳ chọn đỏ.
- Chạy thật (sau khi gộp và khởi động lại bằng `.\start-all.ps1`): đếm tiến trình đúng 1 bot + 1 webapp; sau 10 phút `reminder_log` vẫn 0 dòng (chỉ có handler rỗng); nhật ký bot không có chữ `Traceback`.
- Cần chủ dự án biết: bộ ghi "thấy lần cuối" ghi DB tối đa 1 lần/10 phút/người.

### Lượt 2
- Lệnh: `tests/test_remind_viewings.py` rồi cả `tests/`; diễn tập trên bản sao với `--now` đặt 60 phút trước một lịch xem `scheduled` thật trong bản sao (điều phối tìm lịch bằng truy vấn chỉ đọc trên bản sao).
- Mong đợi:
  - Test xanh; test kịch bản "đồng hồ giả chạy mỗi 5 phút từ 13:30 đến 15:30": **đúng 1 lần gửi**, nằm trong 55-65 phút trước giờ hẹn.
  - Diễn tập: số tin R1 trong danh sách `planned` = số lịch `scheduled` có giờ hẹn trong (now+10p, now+65p] của bản sao (đếm độc lập bằng một truy vấn SQL của điều phối). Hai số phải bằng nhau.
  - Chạy lặp tick hai lần với bot giả trên bản sao: số dòng `reminder_log` kind `viewing_pre` sau lần hai bằng sau lần một.
  - Nút mới `vw:seen`, `vw:noshow`, `vw:cancelrem`: điều phối bấm thử bằng test (hoặc đọc test) cho môi giới khác: lịch không đổi.
  - `callback_data` mọi nút <= 64 byte (đề yêu cầu test; điều phối tự tính bằng một dòng Python trên tin diễn tập).
- Phá thử: bỏ giờ hẹn khỏi khoá `viewing_pre`: test dời lịch đỏ; thay `vntime` bằng giờ máy trong chữ: test giờ VN đỏ (chỉ có ý nghĩa khi `TZ` đổi được; trên Windows test này dựa vào so chuỗi 15:00, nên điều phối phá thử bằng cách đổi `vntime.VN_TZ` sang UTC trong bản sao và thấy test đỏ).
- Cần chủ dự án quyết: "Khách không đến" = `cancelled` + ghi chú (mục 2 dòng 3); không gộp tin feedback (mục 2 dòng 4).

### Lượt 3A
- Lệnh: `tests/test_remind_digests.py` rồi cả `tests/`; diễn tập trên bản sao ở ba mốc `--now 2026-10-18T08:05+07:00`, `T12:05+07:00`, `T21:05+07:00`, và hai mốc ngoài cửa sổ `T10:30` và `T14:00`.
- Mong đợi:
  - Ba mốc trong cửa sổ in số tin <= số môi giới "hoạt động 30 ngày và có nội dung" của bản sao (điều phối đếm bằng truy vấn riêng); hai mốc ngoài cửa sổ in **0 tin**.
  - Diễn tập không đổi `pending_checklist`: so `SELECT COUNT(*)` trước/sau = bằng nhau (đây là lỗi thật của `evening_summary.py` cũ, nên đây là phép đo quan trọng).
  - Chạy thật trên bản sao với bot giả ở 21:05 rồi 21:10: `pending_checklist` tăng sau lần một, **không tăng** sau lần hai.
  - Với bản sao: DB mẫu có 12 môi giới và dữ liệu nhỏ, nên con số thật có thể là 0 tin; khi đó điều phối dựng thêm một môi giới + lịch xem trong bản sao để cổng không xanh rỗng. Kết quả "0 tin" mà không giải thích được = nghi công cụ.
- Phá thử: dùng ngày máy thay ngày VN trong khoá: test lật ngày đỏ; ghi checklist trước khi gửi: test "dòng checklist chỉ có khi tin đã gửi" đỏ; gọi dọn checklist trong vòng lặp môi giới: test "dọn một lần mỗi ngày" đỏ.

### Lượt 3B
- Lệnh: `tests/test_remind_backlog.py` rồi cả `tests/`; diễn tập trên bản sao ở `--now 2026-10-18T09:35+07:00` và `T10:05+07:00`, ngoài cửa sổ `T08:30`, `T12:30`.
- Mong đợi:
  - Mô phỏng 9 ngày bằng đồng hồ giả (test đã có): một khách im 10 ngày xuất hiện **đúng 3 lần** (không phải 9).
  - Ngoài cửa sổ: 0 tin.
  - Trong bản sao mẫu "không có khách nào tạo trước 2 ngày" (số đã đo 0), nên điều phối thêm khách nhân tạo vào bản sao để cổng không xanh rỗng; thấy đúng 1 dòng cho 1 khách thêm.
  - Môi giới gói Free: không có nút `send2client:followup` trong `planned`; môi giới có gói: có.
  - Tin R7 chỉ ra khi có tin cũ theo `confirmed_at`: điều phối sửa giá một tin trong bản sao (không đổi `confirmed_at`) rồi diễn tập: tin vẫn nằm trong danh sách.
- Phá thử: bỏ số hiệu đợt 3 ngày khỏi khoá: test "mỗi ba ngày" đỏ; gọi `get_client` không truyền môi giới: test chéo môi giới đỏ.

### Lượt 4 (chỉ sau khi 2, 3A, 3B qua cổng và đã commit)
- Lệnh: `rg -n "viewing_reminder|followup_reminder|pending_nudges|morning_brief|midday_summary|evening_summary|import nudge|import refresh" --glob "*.py" --glob "*.ps1" --glob "*.bat"`; cả `tests/`.
- Mong đợi: 9 tệp biến mất khỏi đĩa (`ls` từng tệp báo không tồn tại); tìm kiếm trên ra 0 dòng ngoài `docs/`; `followup.py` còn nguyên; cả `tests/` có tập đỏ bằng tập nền, số test giảm đúng bằng số test trong `tests/test_reminder_scripts.py` (điều phối đếm bằng `--collect-only` trước khi xoá) cộng số test mới của lượt 4.
- Test lời hứa xanh với `LIVE_KINDS` đầy đủ; điều phối đọc văn bản mới của các câu được trả lại: từng câu có việc thật phía sau.
- Phá thử: thêm lại một câu hứa của loại chưa có thật: test lời hứa đỏ.
- Chạy thật sau khởi động lại: 1 bot + 1 webapp; theo dõi `reminder_log` một ngày, đếm theo `kind` và `status`: không có `claimed` treo quá 10 phút.

---

## 5. Các khối prompt

Mỗi khối đã gồm: tệp được sửa, tệp KHÔNG được sửa, bộ quy tắc chung (không git add/commit, không mở `broker_bot.db`, `BOT_DB_PATH` trong từng lệnh pytest, đỏ trước xanh sau, đồng hồ giả và bot giả, di cư qua `db/core.py` chạy hai lần không đổi, nói ra khi đặc tả mâu thuẫn code, báo cáo bằng tiếng Việt), và danh sách phá thử.

### Lượt 0: gỡ câu hứa chưa có thật

===== PROMPT LUOT 0: BAT DAU =====
TASK: Remove the user-facing promises of reminders that do not exist yet (owner decision Q9 = B, spec section 1). Today the bot tells brokers it will remind them of things, but nothing sends those reminders. Change the Vietnamese text so that it no longer promises anything, and add a test that keeps it that way. Later rounds put the promises back one by one when the real job exists, so keep the change small and text-only: do not touch any logic.

Places to change (line numbers are from the working tree on 17/10/2026 and may drift by a few lines; find them by the text):
- hints.py near line 33: the sentence saying the bot will remind before the appointment time.
- bot.py near lines 87, 96, 108, 109, 110, 145, 176: help and menu text saying the bot reminds about clients not contacted for 3+ days, asks for feedback after a viewing, sends a morning 8h / midday 12h / evening 21h message, reminds about feedback and old listings, and the two lines saying the client menu has follow-up reminders.
- feat_evening.py near lines 67 and 79: the two sentences saying the bot will remind again tomorrow at 8h. Keep the behavior (the checklist items are still saved), change only the wording to something true, for example that the items are left for tomorrow.
- feat_refresh.py near line 41: the sentence saying the bot will remind later.
Also search the other user-facing strings for Vietnamese sentences that promise a future reminder or a proactive question (words like nhắc, em sẽ hỏi, em tự). The spec table lists 7 places; bot.py lines 96, 145 and 176 are extra places found after the spec was written. Report every extra hit you change and every hit you decide to leave (a message about real trial-expiry notifications is real and must stay).

New test file tests/test_reminder_promises.py: a list PROMISES of pairs (text snippet, reminder kind that would make it true), and a constant LIVE_KINDS = frozenset() (empty for now). For every pair whose kind is not in LIVE_KINDS, the snippet must not appear in any user-facing source file. Scan all top-level .py files of the repo except the eight old scripts, and nothing under tests. The test must assert that the list of scanned files is not empty and that PROMISES covers every snippet you removed. A later round fills LIVE_KINDS and puts the texts back.

Existing tests may assert the old wording. If one does, make the smallest edit to that test and name it in the report.

FILES YOU MAY CHANGE (and nothing else):
hints.py
bot.py (string literals only, no logic)
feat_evening.py (string literals only)
feat_refresh.py (string literals only)
tests/test_reminder_promises.py (new)
any existing tests/test_*.py ONLY to change a hard-coded old sentence, named in the report

FILES YOU MUST NOT CHANGE:
All files not listed above. Explicitly: broker_bot.db and every other database file; docs/ (including the spec); CLAUDE.md; start-all.ps1; db/migrate.py; the eight old scripts (viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py) and tests/test_reminder_scripts.py; feat_stale.py, feat_evening.py, feat_refresh.py, feat_premium.py, feat_notify.py, feat_match.py, feat_clients.py, feat_shares.py; the directory TrueNestAssistant/TrueNestAssistant (an old copy). Files listed as allowed in this brief are the only exception.

RULES THAT APPLY TO THE WHOLE TASK

1. Spec. Read docs/design/reminders-2026-10-17.md completely before you start, especially section 10.1 (owner decisions). The owner decisions override the recommendations in the spec. In particular all three digests (morning, midday, evening) are kept, each item is reminded at most once per 3 days, and the old scripts are deleted only in the last round.

2. Files. You may create or edit ONLY the files listed under FILES YOU MAY CHANGE. Every other file is forbidden, even if it looks related. If you think a forbidden file must change, do not change it: describe the exact change in your report. Other people are editing other files in the same working tree at the same time; if git status shows changes in files you did not touch, ignore them and say so in the report.

3. Git. Never run git add, git commit, git stash, git checkout, git reset, git restore or anything else that changes git state or the index. You may read with git status and git diff. The coordinator commits.

4. Database. Never open, read, copy or write the file broker_bot.db in the repo root. Never start the bot or the webapp. Never call the network or the Telegram API. All tests use a temporary database outside the repo.

5. Every pytest command must set BOT_DB_PATH inline, in the same command line, to a temp file outside the repo. PowerShell form: $env:BOT_DB_PATH = $env:TEMP + [char]92 + 'codex_run.db'; python -m pytest tests/some_test.py -q -p no:cacheprovider . A pytest run without this variable set in that same command is a violation, even though conftest also picks a temp database.

6. Time. In new code never use datetime.now(), date.today(), time.time() for a wall-clock decision, or fromtimestamp without a time zone. Use db.vntime (now, today, from_ts, to_ts, fmt). Every function that decides by time takes now as a parameter (an aware datetime in Vietnam time, default vntime.now()). Tests pass a fixed now and never sleep. The bot host runs in Calgary, so tests must also prove that Vietnam time is used, not host time.

7. Tests are named after the behavior they prove (for example test_a_reminder_is_sent_once_when_the_tick_runs_twice), never test_1. Red first, then green:
   a. Write the test for a behavior before the code.
   b. Run it against the unchanged code and confirm it fails for the right reason (a wrong result, or a missing function that the test calls on purpose; not a typo in the test). Keep the one-line failure reason of each test in your report.
   c. Implement. Run again until green.
   d. Run the MUTATIONS listed at the end: break the mechanism in memory with monkeypatch inside a scratch pytest run (never leave a source edit behind), confirm the named tests turn red, restore. Report each mutation and which tests turned red.
   e. Any test that scans source files must also assert that the list of scanned files is not empty, so it cannot be green by scanning nothing.
   f. Use a fake clock (you pass now) and a fake bot (an object with async send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw) that records every call and can be told to raise telegram.error.Forbidden or a network error for a chosen chat_id). No test may call the real Telegram API.

8. Schema changes. A new column or table goes through db/core.py migration functions called from init_db, written like _migrate_listings_confirmed_at (check the table info first, ALTER only when missing, never fail if it already exists). Running init_db twice on the same file must change nothing: write a test that runs it twice and compares the full sqlite_master contents and the row counts before and after. db/migrate.py calls core.init_db, so it picks the change up; do not edit db/migrate.py.

9. Contradictions. If this brief, the spec, and the real code disagree, STOP on that point. Do not bend a test to make it green and do not silently pick one. Do the smallest safe thing that keeps the disagreement visible, and list it in the report with file and line.

10. Style. Code, comments and test names in English. Text shown to Telegram users in Vietnamese with full diacritics, addressing the broker with get_pronoun(uid) from utils.py (never a hard-coded anh). Match the surrounding code style. Do not add features that are not in the brief. Do not write the backtick character in any file you create or edit.

11. Final report in Vietnamese, in this order: (1) files changed with line counts; (2) for each new test: the red reason, then green; (3) the exact pytest commands you ran (with the BOT_DB_PATH part) and the pass/fail counts, for the new tests and for the whole tests directory; (4) mutation results; (5) contradictions and open questions; (6) anything in the brief you did not do and why. Do not claim a result you did not run.

MUTATIONS TO RUN BEFORE REPORTING:
- Put one removed snippet back in memory (monkeypatch the scanned file content): the promises test must turn red.
- Make the scanned file list empty (monkeypatch the glob): the test must turn red because of the non-empty assertion.
===== PROMPT LUOT 0: KET THUC =====

### Lượt 1: nền

===== PROMPT LUOT 1: BAT DAU =====
TASK: Build the foundation of the reminder system inside the bot (spec sections 2.1 to 2.5 and 9). In this round NOTHING is sent to anyone: you build the ledger table, the three new notification preferences, the 5-minute tick with empty handlers, the activity filter, the sending helper, a safe dry-run mode, and the shared test helpers. Later rounds fill the handlers in parallel, each in its own files, so the interfaces below must be exactly as described.

A. Ledger table reminder_log (migration in db/core.py, functions in a new module db/remindlog.py exported from db/__init__.py in the same style as the other modules). Columns: kind TEXT, ref_id TEXT, window_key TEXT, broker_id INTEGER, status TEXT (claimed, sent, failed, skipped_pref, skipped_blocked), attempts INTEGER default 0, error TEXT default empty, created_at REAL, sent_at REAL. Unique key on (kind, ref_id, window_key). Index on (broker_id, kind, sent_at). Check how the type-check triggers (typed_columns in db/core.py) treat new REAL columns and keep that working. Functions in db/remindlog.py, all taking an optional path like the other db modules:
 - claim(kind, ref_id, window_key, broker_id, now_ts, max_attempts=1) -> bool. Uses INSERT OR IGNORE so it is atomic. Returns True only when this caller now owns the send. If a row already exists with status failed and attempts < max_attempts, re-claim it atomically with a single UPDATE ... WHERE status = 'failed' AND attempts < ? and return True only if rowcount is 1. A row in any other state returns False.
 - claim_many(entries, broker_id, now_ts) -> bool where entries is a list of (kind, ref_id, window_key). All-or-nothing in one transaction: if any entry already exists, roll back and return False.
 - mark_sent, mark_failed (increments attempts, stores the error text), mark_skipped(status), all taking the same key.
 - record_skip(kind, ref_id, window_key, broker_id, status, now_ts): insert a row directly in a skipped status (used for skipped_pref), insert-or-ignore.
 - exists(kind, ref_id, window_key) -> bool.
 - sent_since(kind, ref_id, since_ts) -> bool (any row with status sent for that kind and ref_id with sent_at >= since_ts).
 - purge_older_than(days, now_ts) -> number of rows deleted.
 - active_broker_ids(now_ts, days=30) -> set of broker user ids active in the last 30 days (owner decision Q10 = A). Active means: the broker sent the bot a message (new column brokers.last_seen_at, see C), or added or changed a listing, client, viewing or deal in that period (use the updated_at columns of tg_listings, clients, viewings, deals; check that each column exists and report if one does not).

B. Three new notification preferences notify_viewing, notify_digest, notify_followup, default on. Add them to NOTIFY_PREFS and NOTIFY_PREF_LABELS in db/core.py (Vietnamese labels: Nhắc lịch xem; Bản tin sáng, trưa, tối; Nhắc việc tồn (khách, tin cũ)). The existing _migrate_broker_notify_prefs adds the columns. Two more places hard-code the preference list and MUST be updated together, otherwise the web shows the raw key name: the label dictionary inside get_notify_prefs_api in webapp/api_clients_deals.py (same emoji style as the existing four labels), and the description dictionary near lines 202 to 205 of webapp/static/v2/pages-more.js (the spec missed this one: add three entries with a one-line Vietnamese description each; reuse icon names that already exist in that file; no new colors, no hex codes, no window.Telegram, no fetch). The Telegram screen /thongbao is built from NOTIFY_PREF_LABELS and needs no change. Tests: a broker with no row gets all new prefs on (db/notify.py get_notify_prefs); the three keys are in the dictionary returned by the web preferences function; the three keys are present in the pages-more.js text (a plain source scan with a non-empty assertion).

C. Last-seen column: add brokers.last_seen_at REAL (nullable) through a migration, and in bot.py register one very cheap handler in a handler group that runs before the others (for example group -1, a TypeHandler for Update) that records last_seen_at for update.effective_user, at most once per 10 minutes per user (keep the throttle in memory; the database write is skipped when throttled). It must never raise and must never stop other handlers. This exists because spec Q10 defines active as having messaged the bot and no such timestamp exists today. Test the throttle with a fake clock.

D. The tick, in a new module feat_reminders.py:
 - A class ReminderSender holding bot, a dry_run flag and a list planned. Its async method send(kind, broker_id, keys, text, markup=None, pref=None, max_attempts=1, parse_mode='HTML', on_sent=None, now=None) returns a status string. keys is a list of (ref_id, window_key) pairs that all belong to kind. Flow, in exactly this order: (1) if pref is given and db.get_notify_prefs(broker_id)[pref] is False: record_skip for each key as skipped_pref and return 'skipped_pref'; (2) claim (one key, using max_attempts) or claim_many (several keys) and return 'duplicate' if it fails; (3) await bot.send_message; (4) on success mark every key sent, then call on_sent() if given (plain function or coroutine) and return 'sent'; on telegram.error.Forbidden mark skipped_blocked and return that; on any other exception mark failed with the error text and return 'failed'. A failure for one broker must never raise out of send. In dry_run mode: read the preference (no write), do not claim, do not send, do not call on_sent, append a dict (kind, broker_id, keys, text, button labels and callback_data) to planned, and return 'planned'. Also a method once(kind, ref_id, window_key, now=None) -> bool that claims a key with broker_id 0 and marks it sent, for work that must run once per day such as clearing old rows (in dry_run it only reads exists and writes nothing).
 - Helpers: in_quiet_hours(now) true when the Vietnam local time is outside 08:00 to 21:00; off_button(pref) returning an InlineKeyboardButton with callback_data notify:off:<pref> and a Vietnamese label (Tắt loại này); three_day_bucket(date) returning (date - date(2026, 1, 1)).days // 3.
 - HANDLERS: an ordered list of (name, coroutine function run(rs, now)). Create three stub modules, each with an async run(rs, now) that does nothing yet and a docstring saying which round fills it: feat_remind_viewings.py (reminders R1 and R2), feat_remind_digests.py (R3, R4, R5), feat_remind_backlog.py (R6, R7). HANDLERS lists these three.
 - async reminder_tick(ctx, now=None): builds a ReminderSender from ctx.bot, then calls each handler inside its own try/except that logs the exception with the handler name and continues, so one failing handler never blocks the others.
 - async purge_reminder_log_job(ctx): deletes ledger rows older than 90 days.
 - A command line: python -m feat_reminders --dry-run [--now ISO_DATETIME] runs the handlers with a ReminderSender in dry_run mode and a bot that is None, prints every planned message, and writes NOTHING to the database. It reads the database path from the same config as everything else (BOT_DB_PATH), so the coordinator can point it at a copy. It must refuse to run without --dry-run.

E. Registration in bot.py: move the job registration out of main() into a function register_jobs(app) (the existing outbox poller and the share purge job move into it unchanged) and add run_repeating(reminder_tick, interval=300, first=20, name='reminder_tick', job_kwargs={'misfire_grace_time': 120}) and run_daily(purge_reminder_log_job, time=datetime.time(3, 20, tzinfo=vntime.VN_TZ), name='purge_reminder_log') (see feat_shares.retention_job_time for the existing pattern; you may not edit feat_shares.py). Test: build a real Application with a dummy token, call register_jobs, and assert the job queue contains reminder_tick (300 seconds), the outbox poller (30 seconds), purge_share_bookings and purge_reminder_log (03:20 Vietnam time). Do not call main() and do not call run_polling.

F. Shared test helpers in a new file tests/reminder_helpers.py that the next rounds import and must not edit: FakeBot (as described in the rules, with failure injection per chat id), functions to create a broker, client, listing and viewing in a temp database with explicit timestamps (reuse the db functions; set epochs with vntime.to_ts), a function make_now(year, month, day, hour, minute) returning an aware Vietnam datetime, and a context manager that sets the process time zone to America/Edmonton where the platform supports time.tzset (on Windows it is a no-op; document that).

Tests to write (keep the behavior, names are suggestions): claiming the same key twice returns True then False; claiming from two threads at once gives exactly one True; a failed row is re-claimable only below max_attempts; claim_many is all-or-nothing; the tick run twice at the same now sends once for a fake handler that sends one message; a failed send to broker A does not stop broker B and leaves A as failed; Forbidden marks skipped_blocked and a second tick does not resend; a pref that is off sends nothing and records skipped_pref, for each of the three new prefs; dry run writes zero rows (compare the ledger row count) and sends nothing; a raising handler does not stop the next handler; init_db twice changes nothing; the migration adds the three pref columns with value 1 for existing brokers; active_broker_ids includes a broker active only by a viewing change and excludes one idle for 31 days; test_no_hardcoded_host_clock scans feat_reminders.py, feat_remind_viewings.py, feat_remind_digests.py, feat_remind_backlog.py and db/remindlog.py with ast and finds no datetime.now, date.today, time.time or fromtimestamp without a zone (non-empty file list asserted); every callback_data produced by off_button is at most 64 bytes and its prefix notify: is handled in bot.py (scan the bot.py text).

FILES YOU MAY CHANGE (and nothing else):
db/core.py (ledger table, brokers.last_seen_at, the three prefs, migrations)
db/remindlog.py (new)
db/__init__.py (exports only)
feat_reminders.py (new)
feat_remind_viewings.py (new, stub)
feat_remind_digests.py (new, stub)
feat_remind_backlog.py (new, stub)
bot.py (register_jobs, the last-seen handler, imports; nothing else)
webapp/api_clients_deals.py (only the labels dictionary of get_notify_prefs_api)
webapp/static/v2/pages-more.js (only the notification description dictionary)
tests/reminder_helpers.py (new)
tests/test_reminder_foundation.py (new)
tests/test_reminder_prefs.py (new)
an existing tests/test_*.py ONLY if it hard-codes the old four preference names; make the smallest edit and name it in the report

FILES YOU MUST NOT CHANGE:
All files not listed above. Explicitly: broker_bot.db and every other database file; docs/ (including the spec); CLAUDE.md; start-all.ps1; db/migrate.py; the eight old scripts (viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py) and tests/test_reminder_scripts.py; feat_stale.py, feat_evening.py, feat_refresh.py, feat_premium.py, feat_notify.py, feat_match.py, feat_clients.py, feat_shares.py; the directory TrueNestAssistant/TrueNestAssistant (an old copy). Files listed as allowed in this brief are the only exception.

RULES THAT APPLY TO THE WHOLE TASK

1. Spec. Read docs/design/reminders-2026-10-17.md completely before you start, especially section 10.1 (owner decisions). The owner decisions override the recommendations in the spec. In particular all three digests (morning, midday, evening) are kept, each item is reminded at most once per 3 days, and the old scripts are deleted only in the last round.

2. Files. You may create or edit ONLY the files listed under FILES YOU MAY CHANGE. Every other file is forbidden, even if it looks related. If you think a forbidden file must change, do not change it: describe the exact change in your report. Other people are editing other files in the same working tree at the same time; if git status shows changes in files you did not touch, ignore them and say so in the report.

3. Git. Never run git add, git commit, git stash, git checkout, git reset, git restore or anything else that changes git state or the index. You may read with git status and git diff. The coordinator commits.

4. Database. Never open, read, copy or write the file broker_bot.db in the repo root. Never start the bot or the webapp. Never call the network or the Telegram API. All tests use a temporary database outside the repo.

5. Every pytest command must set BOT_DB_PATH inline, in the same command line, to a temp file outside the repo. PowerShell form: $env:BOT_DB_PATH = $env:TEMP + [char]92 + 'codex_run.db'; python -m pytest tests/some_test.py -q -p no:cacheprovider . A pytest run without this variable set in that same command is a violation, even though conftest also picks a temp database.

6. Time. In new code never use datetime.now(), date.today(), time.time() for a wall-clock decision, or fromtimestamp without a time zone. Use db.vntime (now, today, from_ts, to_ts, fmt). Every function that decides by time takes now as a parameter (an aware datetime in Vietnam time, default vntime.now()). Tests pass a fixed now and never sleep. The bot host runs in Calgary, so tests must also prove that Vietnam time is used, not host time.

7. Tests are named after the behavior they prove (for example test_a_reminder_is_sent_once_when_the_tick_runs_twice), never test_1. Red first, then green:
   a. Write the test for a behavior before the code.
   b. Run it against the unchanged code and confirm it fails for the right reason (a wrong result, or a missing function that the test calls on purpose; not a typo in the test). Keep the one-line failure reason of each test in your report.
   c. Implement. Run again until green.
   d. Run the MUTATIONS listed at the end: break the mechanism in memory with monkeypatch inside a scratch pytest run (never leave a source edit behind), confirm the named tests turn red, restore. Report each mutation and which tests turned red.
   e. Any test that scans source files must also assert that the list of scanned files is not empty, so it cannot be green by scanning nothing.
   f. Use a fake clock (you pass now) and a fake bot (an object with async send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw) that records every call and can be told to raise telegram.error.Forbidden or a network error for a chosen chat_id). No test may call the real Telegram API.

8. Schema changes. A new column or table goes through db/core.py migration functions called from init_db, written like _migrate_listings_confirmed_at (check the table info first, ALTER only when missing, never fail if it already exists). Running init_db twice on the same file must change nothing: write a test that runs it twice and compares the full sqlite_master contents and the row counts before and after. db/migrate.py calls core.init_db, so it picks the change up; do not edit db/migrate.py.

9. Contradictions. If this brief, the spec, and the real code disagree, STOP on that point. Do not bend a test to make it green and do not silently pick one. Do the smallest safe thing that keeps the disagreement visible, and list it in the report with file and line.

10. Style. Code, comments and test names in English. Text shown to Telegram users in Vietnamese with full diacritics, addressing the broker with get_pronoun(uid) from utils.py (never a hard-coded anh). Match the surrounding code style. Do not add features that are not in the brief. Do not write the backtick character in any file you create or edit.

11. Final report in Vietnamese, in this order: (1) files changed with line counts; (2) for each new test: the red reason, then green; (3) the exact pytest commands you ran (with the BOT_DB_PATH part) and the pass/fail counts, for the new tests and for the whole tests directory; (4) mutation results; (5) contradictions and open questions; (6) anything in the brief you did not do and why. Do not claim a result you did not run.

MUTATIONS TO RUN BEFORE REPORTING:
- In claim, replace INSERT OR IGNORE by a plain check-then-insert: the atomic claim tests and the tick-twice test must turn red.
- Remove the preference check in send: the three skipped_pref tests must turn red.
- Make send re-raise the exception of a failed broker: the one-broker-fails test must turn red.
- Remove one of the three keys from the web label dictionary: the web preferences test must turn red.
- Replace vntime.now() by a host-time call in in_quiet_hours: the Vietnam-time test must turn red.
- Make dry run write a row: the dry-run test must turn red.
===== PROMPT LUOT 1: KET THUC =====

### Lượt 2: nhắc lịch xem và feedback có nút

===== PROMPT LUOT 2: BAT DAU =====
TASK: Implement the two viewing reminders, R1 (one hour before a viewing) and R2 (ask for feedback after a viewing), as a handler inside the tick built in round 1. Read spec sections 4 and 5 and the owner decisions Q4 = B and Q5 = A. Round 1 already exists in the working tree: feat_reminders.py (ReminderSender.send, once, in_quiet_hours, off_button), db/remindlog.py, tests/reminder_helpers.py (do not edit it), and the stub feat_remind_viewings.py that you now fill in. Read those first.

R1, reminder before the viewing:
- Handler run(rs, now) in feat_remind_viewings.py. Select viewings with status scheduled whose scheduled_at is in (now + 10 minutes, now + 65 minutes]. Skip a viewing booked less than 20 minutes before its time (scheduled_at minus created_at under 20 minutes). Quiet hours do NOT apply (owner decision Q5 = A: remind exactly one hour before, also for early morning viewings).
- Ledger key: kind viewing_pre, ref_id the viewing id, window_key the viewing time as an integer epoch, so moving a viewing to another time creates a new reminder and repeated ticks send exactly one. max_attempts = 3 (a network failure is retried at later ticks, only while the window is open).
- Preference: notify_viewing. Recipient: the broker who owns the viewing.
- Text in Vietnamese, in the spirit of the old script viewing_reminder.py, but with the time from vntime (never host time), the minutes left computed from the real clock (do not write 60), the client name, the time and date, and the listings. Read listing_ids (a viewing can have several listings; the old script read only listing_id). Show at most 3 listings then a line saying and N more. Address the broker with get_pronoun. Buttons: one that opens the viewings list (use an existing callback that already has a handler; find it) and off_button('notify_viewing').
- Data access in a new module db/remind_viewings.py (queries only; do not use db.due_viewings because it uses the host clock through _now; write the query with explicit epoch bounds computed from now).

R2, ask for feedback after the viewing:
- Select viewings with status scheduled, empty feedback, scheduled_at between now minus 72 hours and now minus 2 hours. Only inside the window 08:00 to 21:00 Vietnam time (a 20:00 viewing is asked about at 08:00 the next morning). After 72 hours drop it.
- Ledger key: kind viewing_feedback, ref_id the viewing id, window_key the viewing epoch. One reminder per viewing in total (the three old scripts that overlapped are being removed). max_attempts 1.
- Preference: notify_viewing.
- Send at most 5 messages per broker per tick (if more are due, the rest go at the next tick five minutes later). The spec mentions merging up to 5 viewings into one message but never defines the merge rule (section 8 has no such question), so do NOT merge; this is a deliberate simplification and you must mention it in the report.
- Text: day part (Chiều nay, Sáng nay, Hôm qua, computed from the Vietnam date), client name, the listings, and the question how the client reacted. Buttons (owner decision Q4 = B): Nhập feedback (existing callback vw:fb:<viewing id>), Đã xem, Khách không đến, Huỷ lịch, and off_button('notify_viewing'). New callbacks, handled in feat_viewings.py and routed from the vw: branch of bot.py: vw:seen:<id> sets the viewing to done and then opens the same feedback flow as vw:fb (reuse the existing function that starts it); vw:noshow:<id> and vw:cancelrem:<id> close the viewing. Every one of these handlers must check that the viewing belongs to the user who pressed the button (compare broker_id with the callback user; look at how vw_feedback_start does it) and must answer politely and change nothing otherwise. Handlers must be safe to press twice.
- KNOWN MISMATCH, decide and report: the spec asks for a No-show outcome but VIEWING_STATUSES in db/viewings.py allows only scheduled, done, cancelled, and the web app and validators rely on those three. Do NOT add a new status. Implement No-show as status cancelled with the text Khách không đến appended to the notes field, and say so in the report so the owner can decide whether a real status is wanted.
- Check the existing feedback save path in feat_viewings.py (it sets status done after the last answer) so that a viewing handled through these buttons is never reminded again.

Tests (behavior names): the viewing reminder goes out once in the hour before (viewing 15:00 Vietnam time, fake clock ticking every 5 minutes from 13:30 to 15:30, exactly one send, between 55 and 65 minutes before); it shows Vietnam time not host time (run with the host zone set to America/Edmonton when possible, the text contains 15:00); moving a viewing re-arms the reminder exactly once; cancelled or done viewings are not reminded; a viewing booked less than 20 minutes ahead is not reminded; restart inside the window sends a late reminder with the real minutes left; restart after the viewing started sends nothing; a viewing with three listings shows all three and one with five shows three plus and 2 more; an early-morning viewing (06:30) is still reminded at about 05:30; a network failure is retried up to 3 times then stops; the pronoun is the broker's (a broker with pronoun chị gets no anh in the text); notify_viewing off sends nothing and records skipped_pref; the feedback nudge goes out once, two hours after and not before; it waits for morning when the viewing ended at night; a viewing with feedback is not nudged; viewings older than 72 hours are not nudged; one viewing gets one feedback nudge in total even across 3 days of ticks; at most 5 feedback nudges per broker per tick; the three new buttons change the viewing for the owner and are refused for another broker; pressing a button twice is harmless; every callback_data is at most 64 bytes and every prefix is routed in bot.py (scan, non-empty list asserted); a viewing of broker A never reaches broker B.

FILES YOU MAY CHANGE (and nothing else):
feat_remind_viewings.py (fill the stub from round 1)
db/remind_viewings.py (new)
feat_viewings.py (add the three new callback functions only; do not change existing ones)
bot.py (only the three new elif lines inside the existing vw: branch)
tests/test_remind_viewings.py (new)

FILES YOU MUST NOT CHANGE:
All files not listed above. Explicitly: broker_bot.db and every other database file; docs/ (including the spec); CLAUDE.md; start-all.ps1; db/migrate.py; the eight old scripts (viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py) and tests/test_reminder_scripts.py; feat_stale.py, feat_evening.py, feat_refresh.py, feat_premium.py, feat_notify.py, feat_match.py, feat_clients.py, feat_shares.py; the directory TrueNestAssistant/TrueNestAssistant (an old copy). Files listed as allowed in this brief are the only exception.
Also forbidden in this round: feat_reminders.py, db/remindlog.py, db/core.py, tests/reminder_helpers.py, feat_remind_digests.py, feat_remind_backlog.py, db/remind_digests.py, db/remind_backlog.py. If the round 1 interface is missing something you need, report it instead of editing it.

RULES THAT APPLY TO THE WHOLE TASK

1. Spec. Read docs/design/reminders-2026-10-17.md completely before you start, especially section 10.1 (owner decisions). The owner decisions override the recommendations in the spec. In particular all three digests (morning, midday, evening) are kept, each item is reminded at most once per 3 days, and the old scripts are deleted only in the last round.

2. Files. You may create or edit ONLY the files listed under FILES YOU MAY CHANGE. Every other file is forbidden, even if it looks related. If you think a forbidden file must change, do not change it: describe the exact change in your report. Other people are editing other files in the same working tree at the same time; if git status shows changes in files you did not touch, ignore them and say so in the report.

3. Git. Never run git add, git commit, git stash, git checkout, git reset, git restore or anything else that changes git state or the index. You may read with git status and git diff. The coordinator commits.

4. Database. Never open, read, copy or write the file broker_bot.db in the repo root. Never start the bot or the webapp. Never call the network or the Telegram API. All tests use a temporary database outside the repo.

5. Every pytest command must set BOT_DB_PATH inline, in the same command line, to a temp file outside the repo. PowerShell form: $env:BOT_DB_PATH = $env:TEMP + [char]92 + 'codex_run.db'; python -m pytest tests/some_test.py -q -p no:cacheprovider . A pytest run without this variable set in that same command is a violation, even though conftest also picks a temp database.

6. Time. In new code never use datetime.now(), date.today(), time.time() for a wall-clock decision, or fromtimestamp without a time zone. Use db.vntime (now, today, from_ts, to_ts, fmt). Every function that decides by time takes now as a parameter (an aware datetime in Vietnam time, default vntime.now()). Tests pass a fixed now and never sleep. The bot host runs in Calgary, so tests must also prove that Vietnam time is used, not host time.

7. Tests are named after the behavior they prove (for example test_a_reminder_is_sent_once_when_the_tick_runs_twice), never test_1. Red first, then green:
   a. Write the test for a behavior before the code.
   b. Run it against the unchanged code and confirm it fails for the right reason (a wrong result, or a missing function that the test calls on purpose; not a typo in the test). Keep the one-line failure reason of each test in your report.
   c. Implement. Run again until green.
   d. Run the MUTATIONS listed at the end: break the mechanism in memory with monkeypatch inside a scratch pytest run (never leave a source edit behind), confirm the named tests turn red, restore. Report each mutation and which tests turned red.
   e. Any test that scans source files must also assert that the list of scanned files is not empty, so it cannot be green by scanning nothing.
   f. Use a fake clock (you pass now) and a fake bot (an object with async send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw) that records every call and can be told to raise telegram.error.Forbidden or a network error for a chosen chat_id). No test may call the real Telegram API.

8. Schema changes. A new column or table goes through db/core.py migration functions called from init_db, written like _migrate_listings_confirmed_at (check the table info first, ALTER only when missing, never fail if it already exists). Running init_db twice on the same file must change nothing: write a test that runs it twice and compares the full sqlite_master contents and the row counts before and after. db/migrate.py calls core.init_db, so it picks the change up; do not edit db/migrate.py.

9. Contradictions. If this brief, the spec, and the real code disagree, STOP on that point. Do not bend a test to make it green and do not silently pick one. Do the smallest safe thing that keeps the disagreement visible, and list it in the report with file and line.

10. Style. Code, comments and test names in English. Text shown to Telegram users in Vietnamese with full diacritics, addressing the broker with get_pronoun(uid) from utils.py (never a hard-coded anh). Match the surrounding code style. Do not add features that are not in the brief. Do not write the backtick character in any file you create or edit.

11. Final report in Vietnamese, in this order: (1) files changed with line counts; (2) for each new test: the red reason, then green; (3) the exact pytest commands you ran (with the BOT_DB_PATH part) and the pass/fail counts, for the new tests and for the whole tests directory; (4) mutation results; (5) contradictions and open questions; (6) anything in the brief you did not do and why. Do not claim a result you did not run.

MUTATIONS TO RUN BEFORE REPORTING:
- Remove the viewing time from the viewing_pre key: the moving-a-viewing test must turn red.
- Replace vntime in the text by a host-time call: the Vietnam-time test must turn red.
- Remove the status scheduled filter: the cancelled-or-done test must turn red.
- Remove the broker ownership check from vw:seen: the another-broker test must turn red.
- Remove the 08:00 to 21:00 rule from R2: the wait-for-morning test must turn red.
===== PROMPT LUOT 2: KET THUC =====

### Lượt 3A: ba bản tin sáng, trưa, tối

===== PROMPT LUOT 3A: BAT DAU =====
TASK: Implement the three daily digests R3 (morning 08:00), R4 (midday 12:00) and R5 (evening 21:00) as the handler in feat_remind_digests.py. Read spec section 6 and owner decisions Q2 = A (keep all three), Q7 = A (separate messages) and Q10 = A. Round 1 already exists in the working tree: feat_reminders.py (ReminderSender.send, once, off_button), db/remindlog.py (including active_broker_ids), tests/reminder_helpers.py (do not edit). The old scripts morning_brief.py, midday_summary.py and evening_summary.py contain the content logic; PORT that logic into the new files (copy the queries and wording you need). Do NOT import those scripts: they are deleted in the last round.

Rules per digest (windows in Vietnam time, based on now):
- R3 morning: send when 08:00 <= now < 10:00. Ledger kind digest_morning, ref_id the broker id, window_key the Vietnam date string from now (not the host date). Once per day, before the first morning message of the day, clear old checklist rows for everyone with rs.once('digest_morning_cleanup', 'all', date) (the old script cleared per broker inside a loop). Content: today's viewings, clients needing follow-up, listings not confirmed for over 14 days using confirmed_at (db.confirmed_ts), and the checklist items left from yesterday as buttons eve:go:<kind>:<ref>. Also off_button('notify_digest').
- R4 midday: 12:00 <= now < 13:30. Kind digest_midday. Content from midday_summary.py (what was done this morning, the afternoon viewings).
- R5 evening: 21:00 <= now < 22:30. Kind digest_evening. Content from evening_summary.py with buttons eve:now and eve:later (existing handlers in feat_evening.py). The checklist rows must be written ONLY after the message was really sent: pass the writing as the on_sent callback of rs.send. If the broker turned notify_digest off, or the send failed, or the bot restarted after 22:30, no checklist row may be written. Keep the old limits (at most 5 feedback items, 3 old listings, 3 clients).
- Recipients: broker ids from db.remindlog.active_broker_ids(now_ts, 30) only, AND only when the digest has real content. A broker with nothing to report receives nothing.
- Preference: notify_digest.
- Outside its window nothing is sent and nothing is written (no late morning message at 14:00).
- The checklist table has a unique index on (broker_id, kind, ref_id) (db/core.py, index idx_pcl_unique), so add_checklist_item with INSERT OR IGNORE is idempotent even though the row id is random; the spec said this was unread: prove it with a test.
- Data queries go in a new module db/remind_digests.py (read-only queries with explicit epoch bounds; no host clock).

Tests (behavior names): the morning digest goes out once per Vietnam day even if the bot restarts at 08:30; it is dropped after 10:00; the Vietnam date flips at Vietnam midnight not Calgary midnight (fake now at 11:30 Calgary = 00:30 Vietnam next day: the key uses the new Vietnam date); midday is sent once and dropped after 13:30; evening is sent once and dropped after 22:30; evening checklist rows exist only if the summary was sent (case notify_digest off, case fake bot raising, case outside the window: no rows); the evening checklist is idempotent (two runs, no duplicate rows); clearing old checklist rows runs once per day, not once per broker (count calls with a spy over 3 brokers and several ticks); a broker with nothing to say gets nothing; an inactive broker (idle 31 days) gets nothing and one with only a viewing change 5 days ago does get a digest; listing age uses confirmed_at not updated_at (a price edit does not make an old listing fresh); the three digests for one broker are three separate messages; the pronoun is the broker's; notify_digest off records skipped_pref and sends nothing; callback_data at most 64 bytes and routed in bot.py (scan, non-empty list asserted); no digest ever includes another broker's client, viewing or listing (two brokers, crossed data).

FILES YOU MAY CHANGE (and nothing else):
feat_remind_digests.py (fill the stub from round 1)
db/remind_digests.py (new)
tests/test_remind_digests.py (new)

FILES YOU MUST NOT CHANGE:
All files not listed above. Explicitly: broker_bot.db and every other database file; docs/ (including the spec); CLAUDE.md; start-all.ps1; db/migrate.py; the eight old scripts (viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py) and tests/test_reminder_scripts.py; feat_stale.py, feat_evening.py, feat_refresh.py, feat_premium.py, feat_notify.py, feat_match.py, feat_clients.py, feat_shares.py; the directory TrueNestAssistant/TrueNestAssistant (an old copy). Files listed as allowed in this brief are the only exception.
Also forbidden in this round: bot.py, feat_reminders.py, db/remindlog.py, db/core.py, tests/reminder_helpers.py, feat_remind_viewings.py, feat_remind_backlog.py, feat_viewings.py, db/remind_viewings.py, db/remind_backlog.py. Other rounds are editing some of those at the same time. If you need a change there, report it.

RULES THAT APPLY TO THE WHOLE TASK

1. Spec. Read docs/design/reminders-2026-10-17.md completely before you start, especially section 10.1 (owner decisions). The owner decisions override the recommendations in the spec. In particular all three digests (morning, midday, evening) are kept, each item is reminded at most once per 3 days, and the old scripts are deleted only in the last round.

2. Files. You may create or edit ONLY the files listed under FILES YOU MAY CHANGE. Every other file is forbidden, even if it looks related. If you think a forbidden file must change, do not change it: describe the exact change in your report. Other people are editing other files in the same working tree at the same time; if git status shows changes in files you did not touch, ignore them and say so in the report.

3. Git. Never run git add, git commit, git stash, git checkout, git reset, git restore or anything else that changes git state or the index. You may read with git status and git diff. The coordinator commits.

4. Database. Never open, read, copy or write the file broker_bot.db in the repo root. Never start the bot or the webapp. Never call the network or the Telegram API. All tests use a temporary database outside the repo.

5. Every pytest command must set BOT_DB_PATH inline, in the same command line, to a temp file outside the repo. PowerShell form: $env:BOT_DB_PATH = $env:TEMP + [char]92 + 'codex_run.db'; python -m pytest tests/some_test.py -q -p no:cacheprovider . A pytest run without this variable set in that same command is a violation, even though conftest also picks a temp database.

6. Time. In new code never use datetime.now(), date.today(), time.time() for a wall-clock decision, or fromtimestamp without a time zone. Use db.vntime (now, today, from_ts, to_ts, fmt). Every function that decides by time takes now as a parameter (an aware datetime in Vietnam time, default vntime.now()). Tests pass a fixed now and never sleep. The bot host runs in Calgary, so tests must also prove that Vietnam time is used, not host time.

7. Tests are named after the behavior they prove (for example test_a_reminder_is_sent_once_when_the_tick_runs_twice), never test_1. Red first, then green:
   a. Write the test for a behavior before the code.
   b. Run it against the unchanged code and confirm it fails for the right reason (a wrong result, or a missing function that the test calls on purpose; not a typo in the test). Keep the one-line failure reason of each test in your report.
   c. Implement. Run again until green.
   d. Run the MUTATIONS listed at the end: break the mechanism in memory with monkeypatch inside a scratch pytest run (never leave a source edit behind), confirm the named tests turn red, restore. Report each mutation and which tests turned red.
   e. Any test that scans source files must also assert that the list of scanned files is not empty, so it cannot be green by scanning nothing.
   f. Use a fake clock (you pass now) and a fake bot (an object with async send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw) that records every call and can be told to raise telegram.error.Forbidden or a network error for a chosen chat_id). No test may call the real Telegram API.

8. Schema changes. A new column or table goes through db/core.py migration functions called from init_db, written like _migrate_listings_confirmed_at (check the table info first, ALTER only when missing, never fail if it already exists). Running init_db twice on the same file must change nothing: write a test that runs it twice and compares the full sqlite_master contents and the row counts before and after. db/migrate.py calls core.init_db, so it picks the change up; do not edit db/migrate.py.

9. Contradictions. If this brief, the spec, and the real code disagree, STOP on that point. Do not bend a test to make it green and do not silently pick one. Do the smallest safe thing that keeps the disagreement visible, and list it in the report with file and line.

10. Style. Code, comments and test names in English. Text shown to Telegram users in Vietnamese with full diacritics, addressing the broker with get_pronoun(uid) from utils.py (never a hard-coded anh). Match the surrounding code style. Do not add features that are not in the brief. Do not write the backtick character in any file you create or edit.

11. Final report in Vietnamese, in this order: (1) files changed with line counts; (2) for each new test: the red reason, then green; (3) the exact pytest commands you ran (with the BOT_DB_PATH part) and the pass/fail counts, for the new tests and for the whole tests directory; (4) mutation results; (5) contradictions and open questions; (6) anything in the brief you did not do and why. Do not claim a result you did not run.

MUTATIONS TO RUN BEFORE REPORTING:
- Replace the Vietnam date in the window key with the host date: the date-flip test must turn red.
- Write the checklist rows before sending: the rows-only-if-sent test must turn red.
- Call the cleanup inside the per-broker loop: the once-per-day cleanup test must turn red.
- Remove the active-broker filter: the inactive-broker test must turn red.
- Remove the has-content check: the nothing-to-say test must turn red.
===== PROMPT LUOT 3A: KET THUC =====

### Lượt 3B: nhắc tồn về khách và tin cũ

===== PROMPT LUOT 3B: BAT DAU =====
TASK: Implement the two follow-up reminders R6 (client backlog, 09:30) and R7 (old listings still available?, 10:00) as the handler in feat_remind_backlog.py. Read spec sections 7 and 8 and owner decisions Q3 = A (each item at most once per 3 days), Q7 = A (separate messages) and Q10 = A. Round 1 already exists in the working tree: feat_reminders.py (ReminderSender.send with a list of keys, three_day_bucket, in_quiet_hours, off_button), db/remindlog.py (exists, sent_since, active_broker_ids), tests/reminder_helpers.py (do not edit). The old scripts pending_nudges.py and followup_reminder.py hold the original wording; port what you need, do not import them (they are deleted in the last round).

R6 client backlog:
- Window: 09:30 <= now < 12:00 Vietnam time. Preference notify_followup. Recipients only from active_broker_ids(now_ts, 30).
- Four kinds of rows, selected with the existing functions: idle new clients (db.idle_new_clients), clients waiting for the client's choice (db.clients_awaiting_choice), unseen match responses (db.unseen_match_responses), clients not contacted for over 3 days (db.stale_clients). Check each function's signature and whether it uses the host clock; if it does, compute the bounds yourself in db/remind_backlog.py instead of editing db/clients.py or db/match.py.
- Each line is its own ledger key: kind client_backlog, ref_id '<type>:<client or request id>', window_key str(three_day_bucket(vn date)). So a client idle for 10 days appears at most once per 3 days. Lines whose key is already in the ledger (exists) are dropped before building the message; if no line is left, send nothing. All new keys are claimed together (rs.send accepts the list) and one message per broker is sent.
- One message per broker with one button per line: client:match:<id> for new clients, client:<id>:0:a:a (opens a client card) for idle clients, mresp:view:<id> for responses, and for the waiting-for-choice line send2client:followup:<id> ONLY if the broker's tier allows the feature (feat_premium.requires_tier(uid, 'send2client') is the gate bot.py uses); otherwise use the open-client-card button. Never show a button into the paywall to a free broker. Plus off_button('notify_followup').
- Every client lookup must pass the broker id: db.get_client(client_id, broker_id=...). Never show another broker's client.

R7 old listings:
- Window: 10:00 <= now < 12:00. Preference notify_followup. Active brokers only. Build the message with feat_stale.build_stale_batch(uid) (read it first; it returns text, an InlineKeyboardMarkup and a total; None when nothing is stale). Append a row with off_button('notify_followup') by building a new markup from the old rows (do not edit feat_stale.py). Do not send when the total is 0.
- Ledger key: kind stale_listings, ref_id the broker id, window_key the Vietnam date. Also skip a broker if db.remindlog.sent_since('stale_listings', broker id, now_ts minus 3 days) is true (at most one message per 3 days).
- Staleness must use confirmed_at (db.confirmed_ts, as feat_stale already does): a listing whose price was edited but never confirmed is still stale. Prove it with tests; do not change feat_stale.py. If the stale selection in feat_stale.py uses the host clock (time.time) and gives no way to pass now, report it as a contradiction and in the tests control that clock with monkeypatch.

Tests (behavior names): a client idle for ten days is listed every third day, not every day (fake clock across 9 days gives exactly 3 messages); no message when every line is already in the ledger; one message per broker even with four kinds of lines; a free-tier broker gets no button into the send2client paywall and a paid one does; the backlog never shows another broker's client (two brokers, crossed data); the 09:30 to 12:00 window is respected (nothing at 09:00 or 12:30); an inactive broker gets nothing; notify_followup off records skipped_pref and sends nothing; the stale listing message is sent at most once every three days; stale listing uses confirmed_at not updated_at; listings edited but not confirmed are still stale; nothing is sent when no listing is stale; the pronoun is the broker's; callback_data at most 64 bytes and every prefix routed in bot.py (scan, non-empty list asserted); a failed send for one broker does not stop the next.

FILES YOU MAY CHANGE (and nothing else):
feat_remind_backlog.py (fill the stub from round 1)
db/remind_backlog.py (new)
tests/test_remind_backlog.py (new)

FILES YOU MUST NOT CHANGE:
All files not listed above. Explicitly: broker_bot.db and every other database file; docs/ (including the spec); CLAUDE.md; start-all.ps1; db/migrate.py; the eight old scripts (viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py) and tests/test_reminder_scripts.py; feat_stale.py, feat_evening.py, feat_refresh.py, feat_premium.py, feat_notify.py, feat_match.py, feat_clients.py, feat_shares.py; the directory TrueNestAssistant/TrueNestAssistant (an old copy). Files listed as allowed in this brief are the only exception.
Also forbidden in this round: bot.py, feat_reminders.py, db/remindlog.py, db/core.py, db/clients.py, db/match.py, tests/reminder_helpers.py, feat_remind_viewings.py, feat_remind_digests.py, feat_viewings.py, db/remind_viewings.py, db/remind_digests.py. Other rounds are editing some of those at the same time. If you need a change there, report it.

RULES THAT APPLY TO THE WHOLE TASK

1. Spec. Read docs/design/reminders-2026-10-17.md completely before you start, especially section 10.1 (owner decisions). The owner decisions override the recommendations in the spec. In particular all three digests (morning, midday, evening) are kept, each item is reminded at most once per 3 days, and the old scripts are deleted only in the last round.

2. Files. You may create or edit ONLY the files listed under FILES YOU MAY CHANGE. Every other file is forbidden, even if it looks related. If you think a forbidden file must change, do not change it: describe the exact change in your report. Other people are editing other files in the same working tree at the same time; if git status shows changes in files you did not touch, ignore them and say so in the report.

3. Git. Never run git add, git commit, git stash, git checkout, git reset, git restore or anything else that changes git state or the index. You may read with git status and git diff. The coordinator commits.

4. Database. Never open, read, copy or write the file broker_bot.db in the repo root. Never start the bot or the webapp. Never call the network or the Telegram API. All tests use a temporary database outside the repo.

5. Every pytest command must set BOT_DB_PATH inline, in the same command line, to a temp file outside the repo. PowerShell form: $env:BOT_DB_PATH = $env:TEMP + [char]92 + 'codex_run.db'; python -m pytest tests/some_test.py -q -p no:cacheprovider . A pytest run without this variable set in that same command is a violation, even though conftest also picks a temp database.

6. Time. In new code never use datetime.now(), date.today(), time.time() for a wall-clock decision, or fromtimestamp without a time zone. Use db.vntime (now, today, from_ts, to_ts, fmt). Every function that decides by time takes now as a parameter (an aware datetime in Vietnam time, default vntime.now()). Tests pass a fixed now and never sleep. The bot host runs in Calgary, so tests must also prove that Vietnam time is used, not host time.

7. Tests are named after the behavior they prove (for example test_a_reminder_is_sent_once_when_the_tick_runs_twice), never test_1. Red first, then green:
   a. Write the test for a behavior before the code.
   b. Run it against the unchanged code and confirm it fails for the right reason (a wrong result, or a missing function that the test calls on purpose; not a typo in the test). Keep the one-line failure reason of each test in your report.
   c. Implement. Run again until green.
   d. Run the MUTATIONS listed at the end: break the mechanism in memory with monkeypatch inside a scratch pytest run (never leave a source edit behind), confirm the named tests turn red, restore. Report each mutation and which tests turned red.
   e. Any test that scans source files must also assert that the list of scanned files is not empty, so it cannot be green by scanning nothing.
   f. Use a fake clock (you pass now) and a fake bot (an object with async send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw) that records every call and can be told to raise telegram.error.Forbidden or a network error for a chosen chat_id). No test may call the real Telegram API.

8. Schema changes. A new column or table goes through db/core.py migration functions called from init_db, written like _migrate_listings_confirmed_at (check the table info first, ALTER only when missing, never fail if it already exists). Running init_db twice on the same file must change nothing: write a test that runs it twice and compares the full sqlite_master contents and the row counts before and after. db/migrate.py calls core.init_db, so it picks the change up; do not edit db/migrate.py.

9. Contradictions. If this brief, the spec, and the real code disagree, STOP on that point. Do not bend a test to make it green and do not silently pick one. Do the smallest safe thing that keeps the disagreement visible, and list it in the report with file and line.

10. Style. Code, comments and test names in English. Text shown to Telegram users in Vietnamese with full diacritics, addressing the broker with get_pronoun(uid) from utils.py (never a hard-coded anh). Match the surrounding code style. Do not add features that are not in the brief. Do not write the backtick character in any file you create or edit.

11. Final report in Vietnamese, in this order: (1) files changed with line counts; (2) for each new test: the red reason, then green; (3) the exact pytest commands you ran (with the BOT_DB_PATH part) and the pass/fail counts, for the new tests and for the whole tests directory; (4) mutation results; (5) contradictions and open questions; (6) anything in the brief you did not do and why. Do not claim a result you did not run.

MUTATIONS TO RUN BEFORE REPORTING:
- Remove the bucket from the window key: the every-third-day test must turn red.
- Call db.get_client without the broker id: the another-broker test must turn red.
- Always use the send2client button: the free-tier test must turn red.
- Remove the 3-day sent_since check in R7: the at-most-once-every-three-days test must turn red.
- Select stale listings by updated_at instead of confirmed_at (monkeypatch the key function): the confirmed_at tests must turn red.
===== PROMPT LUOT 3B: KET THUC =====

### Lượt 4: xoá script cũ và trả câu hứa

===== PROMPT LUOT 4: BAT DAU =====
TASK: Final round. The new reminder jobs from rounds 1 to 3 have passed the coordinator's gate, so now (owner decisions Q8 = A and Q9 = B) delete the old scripts and put back the promises that are now true. Do all of this in one pass.

1. Delete these nine files from disk (a plain delete; do not use git): viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py, tests/test_reminder_scripts.py. Before deleting, grep the whole repo (python, ps1 and bat files; docs is read only) for imports or mentions of each module name and list what you found. If anything outside the files named in this brief still imports one of them, STOP, do not delete that module, and report it. The file followup.py (without the word reminder) is a different, unrelated module: do not delete it.
2. In feat_stale.py change only the module docstring line that mentions pending_nudges.py (near line 3) so that it says the batch is sent by the reminder job in feat_remind_backlog.py.
3. Put back the promise texts removed in round 0, but only those whose reminder kind now exists: before the viewing (hints.py), feedback after a viewing (the bot.py lines about feedback after a viewing), the morning 8h, midday 12h and evening 21h messages and the evening checklist (bot.py help text, and the two feat_evening.py sentences saying tomorrow 8h the bot reminds), clients not contacted for 3+ days and follow-up (bot.py), old listings (the bot.py help line and the feat_refresh.py sentence). Use the wording round 0 removed (read tests/test_reminder_promises.py for the list; use git diff against the commit before round 0 if you need the exact old sentences). Make the wording true: the 3-day rule means each item is mentioned at most once per 3 days, so do not write that the bot reminds every day.
4. Update tests/test_reminder_promises.py: set LIVE_KINDS to the kinds that now exist, and add a check that every kind in LIVE_KINDS is really produced by one of the three handler modules (scan feat_remind_viewings.py, feat_remind_digests.py, feat_remind_backlog.py for the kind string; non-empty file list asserted) and that bot.register_jobs registers reminder_tick (use the function built in round 1). A promise snippet whose kind is not live must still be absent from all user-facing files.
5. Run a repo-wide search for the nine deleted module names and report the result.

Keep the change mechanical. Do not change any reminder logic.

FILES YOU MAY CHANGE (and nothing else):
viewing_reminder.py, followup_reminder.py, pending_nudges.py, morning_brief.py, midday_summary.py, nudge.py, refresh.py, evening_summary.py (delete)
tests/test_reminder_scripts.py (delete)
hints.py (promise text)
bot.py (help and menu string literals only)
feat_evening.py (string literals only)
feat_refresh.py (string literals only)
feat_stale.py (module docstring only)
tests/test_reminder_promises.py

FILES YOU MUST NOT CHANGE:
All files not listed above, and explicitly: followup.py (a different module), every feat_remind_*.py, feat_reminders.py, db/*, webapp/*, docs/*, CLAUDE.md, start-all.ps1, broker_bot.db and any other database file.

RULES THAT APPLY TO THE WHOLE TASK

1. Spec. Read docs/design/reminders-2026-10-17.md completely before you start, especially section 10.1 (owner decisions). The owner decisions override the recommendations in the spec. In particular all three digests (morning, midday, evening) are kept, each item is reminded at most once per 3 days, and the old scripts are deleted only in the last round.

2. Files. You may create or edit ONLY the files listed under FILES YOU MAY CHANGE. Every other file is forbidden, even if it looks related. If you think a forbidden file must change, do not change it: describe the exact change in your report. Other people are editing other files in the same working tree at the same time; if git status shows changes in files you did not touch, ignore them and say so in the report.

3. Git. Never run git add, git commit, git stash, git checkout, git reset, git restore or anything else that changes git state or the index. You may read with git status and git diff. The coordinator commits.

4. Database. Never open, read, copy or write the file broker_bot.db in the repo root. Never start the bot or the webapp. Never call the network or the Telegram API. All tests use a temporary database outside the repo.

5. Every pytest command must set BOT_DB_PATH inline, in the same command line, to a temp file outside the repo. PowerShell form: $env:BOT_DB_PATH = $env:TEMP + [char]92 + 'codex_run.db'; python -m pytest tests/some_test.py -q -p no:cacheprovider . A pytest run without this variable set in that same command is a violation, even though conftest also picks a temp database.

6. Time. In new code never use datetime.now(), date.today(), time.time() for a wall-clock decision, or fromtimestamp without a time zone. Use db.vntime (now, today, from_ts, to_ts, fmt). Every function that decides by time takes now as a parameter (an aware datetime in Vietnam time, default vntime.now()). Tests pass a fixed now and never sleep. The bot host runs in Calgary, so tests must also prove that Vietnam time is used, not host time.

7. Tests are named after the behavior they prove (for example test_a_reminder_is_sent_once_when_the_tick_runs_twice), never test_1. Red first, then green:
   a. Write the test for a behavior before the code.
   b. Run it against the unchanged code and confirm it fails for the right reason (a wrong result, or a missing function that the test calls on purpose; not a typo in the test). Keep the one-line failure reason of each test in your report.
   c. Implement. Run again until green.
   d. Run the MUTATIONS listed at the end: break the mechanism in memory with monkeypatch inside a scratch pytest run (never leave a source edit behind), confirm the named tests turn red, restore. Report each mutation and which tests turned red.
   e. Any test that scans source files must also assert that the list of scanned files is not empty, so it cannot be green by scanning nothing.
   f. Use a fake clock (you pass now) and a fake bot (an object with async send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw) that records every call and can be told to raise telegram.error.Forbidden or a network error for a chosen chat_id). No test may call the real Telegram API.

8. Schema changes. A new column or table goes through db/core.py migration functions called from init_db, written like _migrate_listings_confirmed_at (check the table info first, ALTER only when missing, never fail if it already exists). Running init_db twice on the same file must change nothing: write a test that runs it twice and compares the full sqlite_master contents and the row counts before and after. db/migrate.py calls core.init_db, so it picks the change up; do not edit db/migrate.py.

9. Contradictions. If this brief, the spec, and the real code disagree, STOP on that point. Do not bend a test to make it green and do not silently pick one. Do the smallest safe thing that keeps the disagreement visible, and list it in the report with file and line.

10. Style. Code, comments and test names in English. Text shown to Telegram users in Vietnamese with full diacritics, addressing the broker with get_pronoun(uid) from utils.py (never a hard-coded anh). Match the surrounding code style. Do not add features that are not in the brief. Do not write the backtick character in any file you create or edit.

11. Final report in Vietnamese, in this order: (1) files changed with line counts; (2) for each new test: the red reason, then green; (3) the exact pytest commands you ran (with the BOT_DB_PATH part) and the pass/fail counts, for the new tests and for the whole tests directory; (4) mutation results; (5) contradictions and open questions; (6) anything in the brief you did not do and why. Do not claim a result you did not run.

MUTATIONS TO RUN BEFORE REPORTING:
- Add one promise snippet back for a kind that is not in LIVE_KINDS (in memory): the promises test must turn red.
- Remove the kind string from a handler module in memory: the every-live-kind-is-produced test must turn red.
- Make the scanned file list empty: the test must turn red.
===== PROMPT LUOT 4: KET THUC =====

---

## 6. Việc người điều phối cần quyết hoặc biết trước khi giao

1. **Cần quyết** (mục 2 dòng 3): "Khách không đến" có cần trạng thái riêng không. Mặc định trong đề: không, dùng `cancelled` + ghi chú.
2. **Cần xác nhận** (mục 2 dòng 2 và 10): bộ ghi "thấy lần cuối" và việc áp lọc hoạt động cho R3-R7.
3. **Hiệu ứng nhìn thấy được:** sau lượt 2, một lô lịch xem cũ trong 72 giờ qua có thể nhận tin feedback ngay lúc bật (đặc tả mục 5.4 cho phép nhắc bù). Điều phối nên quyết có bật lượt 2 vào buổi tối ít người dùng; đề không chặn việc này.
4. **Rủi ro vận hành đã có trong đặc tả (mục 3):** máy chạy bot phải bật suốt đêm Calgary thì bản tin sáng 08:00 giờ VN mới tới.
5. **Chưa ai kiểm:** hành vi thật trên Telegram thật (nút, định dạng HTML, giới hạn 4096 ký tự của tin dài). Cổng của CLAUDE.md yêu cầu mở thử trên Telegram thật trước khi báo xong, mà bộ test chỉ dùng bot giả; điều phối cần một lần thử tay trên tài khoản thử sau lượt 2, 3A, 3B.
6. **Kiểm đề:** `grep -c` ký tự backtick trong từng khối prompt = 0 (điều phối chạy lệnh đếm ở cuối mục này trước khi giao); mỗi khối chứa đủ chữ "BOT_DB_PATH", "git add", "broker_bot.db".

Lệnh kiểm đề (bash, từ gốc repo): tách khối bằng `sed -n '/PROMPT LUOT 1: BAT DAU/,/PROMPT LUOT 1: KET THUC/p' docs/design/reminders-codex-rounds-2026-10-17.md | grep -c "\`"` phải in 0 cho cả sáu lượt (thay số lượt).
