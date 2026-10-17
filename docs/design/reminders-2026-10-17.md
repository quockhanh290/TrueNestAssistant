# Đặc tả: nhắc việc và việc định kỳ của bot (17/10/2026)

Mục đích: chủ dự án duyệt trước khi giao code. Tài liệu này chỉ mô tả, không có dòng code nào được sửa.
Mọi khẳng định về code kèm `tệp:dòng` đã đọc. Ba nhãn dùng xuyên suốt: **[đã xác minh]** (đọc code hoặc đo),
**[chưa đọc]**, **[chưa đo]**.

Ghi chú về số dòng: một tác nhân khác đang sửa bảy script nhắc (lúc tôi đọc xong, `git status` đã hiện
`viewing_reminder.py`, `followup_reminder.py`, `pending_nudges.py`, `morning_brief.py`, `midday_summary.py`,
`nudge.py`, `refresh.py` ở trạng thái `M`, tổng khoảng 20 dòng đổi). Số dòng của các script dưới đây là của bản
tôi đọc trước khi họ sửa; có thể lệch vài dòng. Hành vi mô tả (không gửi tin, không ghi "đã nhắc") không bị
những thay đổi đó đụng tới, vì diff chỉ đổi cách tính giờ/ngày.

---

## 0. Kiểm lại hiện trạng (những điều điều phối đã nói)

| Điều đã nói | Kết quả kiểm | Bằng chứng |
|---|---|---|
| Bảy script nhắc + `evening_summary.py` không được bot gọi | **Đúng.** Grep tên module trong `*.py`, `*.ps1`, `*.bat` chỉ ra chính các tệp đó, và `tests/test_reminder_scripts.py:25-31` (tệp mới, chưa commit) | grep toàn repo; `bot.py` không import chúng |
| Chỉ có `run_repeating` cho hộp thư đi | **Đúng, và có thêm một job dọn dữ liệu chia sẻ** | `bot.py:1409-1416`: `_outbox_poller` mỗi 30 giây (`bot.py:1414`) và `run_daily(purge_expired_share_bookings_job, time=retention_job_time())` (`bot.py:1415-1416`). `feat_shares.py` còn **chưa commit** (`??` trong git status) |
| Windows Task Scheduler không có lịch nào | **Đúng.** Liệt kê 423 dòng `schtasks /query /fo csv`, lọc "reminder/nudge/brief/summary/TrueNest/broker": chỉ trúng một tác vụ hệ thống `BrokerInfrastructure` của Windows, không liên quan. `start-all.ps1` chỉ khởi động bot và webapp | đo lúc viết |
| Bảy script "có thể chưa từng chạy" | **Kể cả có chạy cũng vô ích:** không script nào gọi `send_message`, tất cả chỉ `print` ra màn hình (ví dụ `viewing_reminder.py:49-54`, `morning_brief.py:49-79`). Nút trong script là chữ in như `[Còn trống ✓]` (`nudge.py:39`), không phải nút Telegram thật | đọc code |
| Câu hứa "nhắc trước 1 tiếng" đã bị gỡ ở 3af4a1e | **Đúng một phần.** Cụm "nhắc trước 1 tiếng" và "2 ngày nữa em sẽ nhắc" đã hết khỏi mã ở thư mục gốc (grep không còn). **Nhưng còn năm chỗ khác vẫn hứa một việc không có** (xem mục 1) | grep `nhắc` |
| Một tác nhân đang sửa script để in giờ VN và đếm ngày từ `confirmed_at` | **Đúng.** `git diff` cho thấy `viewing_reminder.py` đổi sang `vntime.from_ts`, `nudge.py` đổi sang `confirmed_at` | `git diff` lúc viết |

Phát hiện thêm khi kiểm:

1. **Cờ `--dry-run` của cả bảy script là cờ giả.** Mọi script khai báo cờ rồi vứt kết quả `parse_args()`
   (ví dụ `followup_reminder.py:130-134`, `morning_brief.py:82-86`). Riêng `evening_summary.py` còn **ghi vào DB** dù
   gọi dry-run: `db.add_checklist_item(...)` ở dòng 78-79 chạy vô điều kiện, và `morning_brief.py:40` gọi
   `db.clear_old_checklist(days=2)` (xoá dòng của mọi môi giới) cũng vô điều kiện. Chạy thử trên DB thật sẽ làm bẩn bảng
   `pending_checklist`. Điều này quyết định cách chạy thử ở mục 9.
2. **Không có cột nào ghi "đã nhắc".** Tìm `reminded|reminder` trong `db/core.py` và `schema.py`: không có cột nào
   (grep chỉ trúng một comment ở `db/core.py:807`). Các hàm chọn bản ghi chỉ lọc theo thời gian
   (`db/viewings.py:125-139`, `:141-157`, `:159-173`), nên nếu chạy lặp, cùng một bản ghi được chọn lại mãi.
3. **Nút `send2client:followup` của việc "đã gửi tin 2 ngày chưa biết khách chọn" nằm sau cổng trả phí.**
   `bot.py:1159-1165` chặn mọi `send2client:*` bằng `feat_premium.requires_tier(..., "send2client")`. Môi giới gói Free
   bấm vào nút nhắc đó sẽ gặp màn đòi nâng cấp. Xử lý ở mục 7.
4. **Bộ dựng tin sẵn có cho tin cũ.** `feat_stale.py:64-100` (`build_stale_batch`) đã trả về cả chữ lẫn bàn phím thật
   (nút `stale:ok/rented/unsure/more`). Job nhắc tin cũ chỉ cần gọi hàm này, không phải viết lại. Phần xử lý nút
   `stale_action_cb` (`feat_stale.py:103`) tôi **chưa đọc**.
5. **Dữ liệu đo trên `broker_bot.db` (chỉ đọc) là dữ liệu mẫu nhỏ, không đại diện.** 12 môi giới, mọi `notify_*` bằng 1
   (cả bốn cột, 12/12); lịch xem chỉ của 2 môi giới; 166 khách trong đó 130 trạng thái `new` mà **không có khách nào
   tạo trước 2 ngày** (đếm khách "bị bỏ quên" = 0). Số lịch xem đo hai lần ra 22 rồi 38 (DB đang được phiên khác ghi),
   nên tôi không dùng số này làm căn cứ khối lượng. Con số có giá trị duy nhất: **mọi lịch xem đều ở trạng thái
   `scheduled`, không lịch nào từng thành `done`** (22/22 lúc đo đầu) — nghĩa là điều kiện `status='scheduled'` của
   việc nhắc feedback (mục 4) không tự loại được buổi đã xong; xem câu hỏi Q4.

---

## 1. Những câu bot đang hứa mà chưa có việc nào thực hiện (cần sửa kèm hoặc bỏ)

Đây là nợ thật: người dùng đọc thấy mà không có gì xảy ra. Mỗi dòng phải được xử lý trong lượt code (hoặc bật việc
tương ứng, hoặc sửa chữ).

| Chỗ | Câu | Việc tương ứng trong tài liệu này |
|---|---|---|
| `hints.py:33` | "Em sẽ nhắc trước giờ hẹn để anh không quên." (hiện khi mở menu lịch xem) | R1 |
| `bot.py:85` | "Em tự nhắc khi 3+ ngày chưa liên lạc với khách" | R6 |
| `bot.py:106` | "Sáng 8h: nhắc việc hôm nay \| Trưa 12h: tổng kết buổi sáng" | R3, R4 |
| `bot.py:107` | "Tối 21h: tổng kết ngày + checklist mai" | R5 |
| `bot.py:108` | "Nhắc feedback sau buổi xem, nhắc tin cũ cần cập nhật" | R2, R7 |
| `feat_evening.py:67`, `:79` | "mai 8h em nhắc lại nhé" / "Mai 8h em nhắc tiếp" (khi bấm Để mai / Xong) | R3 |
| `feat_refresh.py:41` | "Ok ạ, em sẽ nhắc lại sau" (khi bấm Bỏ qua ở nút làm mới tin) | R7 |

Cổng kiểm: không có job nào được bật thì câu tương ứng phải bị gỡ hoặc đổi sang chữ không hứa (xem mục 9, test
"lời hứa").

---

## 2. Cơ chế dùng chung cho mọi việc nhắc

### 2.1 Nơi chạy: trong bot, một bộ kiểm tra mỗi 5 phút (khuyến nghị)

Có ba chỗ chạy khả dĩ:

| Phương án | Ưu | Nhược |
|---|---|---|
| **A. Trong bot, `run_repeating` mỗi 5 phút ("tick"), mỗi loại nhắc tự kiểm cửa sổ giờ và sổ nhật ký** | Gửi được tin (đã có `ctx.bot`). Lỡ giờ thì tick kế tiếp tự bù trong cửa sổ cho phép. Dùng cùng nơi với `_outbox_poller` (`bot.py:1409-1414`) | Bot chết thì không nhắc |
| B. Trong bot, mỗi bản tin một `run_daily` | Ngắn gọn | **Đo: JobQueue của PTB 21.6 đặt `misfire_grace_time=1` giây**, nên nếu bot tắt đúng 08:00 hoặc vòng lặp bị trễ quá 1 giây thì lượt đó mất hẳn, không bù. Lại không áp dụng được cho nhắc theo giờ hẹn (giờ khác nhau mỗi lịch) |
| C. Ngoài bot (Task Scheduler gọi script) | Độc lập với bot | Script ngoài không có `bot`, phải tự gọi API Telegram bằng token; thêm một tiến trình phải chống trùng (đã có tiền lệ đau: `project-deploy-duplicates`, đo 16 bot + 16 webapp chạy trùng); khó test |

**Khuyến nghị A.** Lý do: (1) duy nhất A bù được khi lỡ giờ, mà không cần nhớ "đã gửi chưa" ở đâu ngoài sổ nhật ký;
(2) giờ hẹn mỗi lịch một khác nên B không dùng được cho R1; (3) C thêm một thứ cần canh chạy trùng/chạy sót.
Cái giá của A (bot chết thì mất nhắc) là cái giá chung của cả hộp thư đi hiện tại, và bù được khi bot bật lại (mục 2.4).

Mô tả A: một hàm `reminder_tick(ctx)` đăng ký `run_repeating(interval=300, first=20)`. Bên trong gọi lần lượt từng
loại nhắc, **mỗi loại bọc `try/except` riêng** (một loại lỗi không được chặn các loại khác — cùng bài học với
hộp thư đi, `feat_match.py:792-796`: dòng hỏng không được kẹt đầu hàng). Mỗi loại tự đọc giờ VN từ `db/vntime.py`
(`vntime.now()` ở `db/vntime.py:21-23`), không bao giờ gọi `datetime.now()` trần.

Hai chi tiết về JobQueue cần cho người viết code (đã đo bằng cách tạo `JobQueue()` thật): múi giờ mặc định của bộ lập
lịch là UTC, `coalesce=True`, `max_instances=1` — tức là nếu một tick chạy lâu hơn 5 phút, tick kế tiếp không chồng lên.
Thời gian nên tính trong code bằng `vntime`, không dựa vào múi giờ của bộ lập lịch. Có thể gọi
`job_kwargs={"misfire_grace_time": 120}` để tick không bị bỏ khi vòng lặp nghẽn ngắn.

### 2.2 Sổ nhật ký chung `reminder_log` (chống trùng) — khuyến nghị thay cho thêm cột vào từng bảng

Chọn một bảng mới thay vì thêm cột `reminded_at` vào `viewings`, `clients`, `tg_listings`, `match_requests`, vì:

- Bốn bảng khác nhau cần bốn cột và bốn lần migrate; một bảng thì một lần.
- Khoá duy nhất cho phép **chiếm chỗ nguyên tử** trước khi gửi (`INSERT OR IGNORE`, nếu 0 dòng được chèn nghĩa là đã
  có người nhắc rồi). Điều này chống trùng cả khi **hai tiến trình bot chạy chồng** (đã xảy ra thật, theo ghi nhớ dự án
  `project-deploy-duplicates`). Cột đơn lẻ kiểu "đọc rồi cập nhật" thì không nguyên tử.
- Đã có tiền lệ cùng mẫu trong repo: `match_notifications` với khoá chính `(request_id, broker_id)`
  (`db/core.py:640-650`, `db/notify.py:11-33`).
- Đổi giờ hẹn tự được nhắc lại mà không cần ai nhớ "xoá cờ khi sửa": khoá có chứa giờ hẹn (mục R1).

Cột:

| Cột | Ý nghĩa |
|---|---|
| `kind` | tên loại nhắc: `viewing_pre`, `viewing_feedback`, `digest_morning`, `digest_midday`, `digest_evening`, `client_backlog`, `stale_listings` |
| `ref_id` | đối tượng được nhắc: id lịch xem, id môi giới (bản tin), id khách... |
| `window_key` | "đợt" nhắc: một chuỗi cố định cho cùng một đối tượng, ví dụ giờ hẹn, hoặc ngày VN `2026-10-17` |
| `broker_id` | người nhận |
| `status` | `claimed` (đã chiếm chỗ, đang gửi) / `sent` / `failed` / `skipped_pref` (người nhận tắt loại này) / `skipped_blocked` (người nhận đã chặn bot) |
| `attempts`, `error`, `created_at`, `sent_at` | để điều tra |
| **khoá duy nhất** | `(kind, ref_id, window_key)` |

Quy trình mỗi lần nhắc, cho mọi loại: (1) chọn bản ghi ứng viên; (2) kiểm tuỳ chọn thông báo (mục 2.5) → nếu tắt thì
ghi `skipped_pref` rồi bỏ qua, **vẫn ghi** để lần sau không kiểm lại vô ích; (3) `INSERT OR IGNORE` chiếm chỗ — chèn
được mới gửi; (4) gửi; (5) đổi `status` thành `sent` hoặc `failed`/`skipped_blocked`.

Hệ quả cần chủ dự án biết: đây là **gửi tối đa một lần** (at-most-once). Nếu tiến trình chết đúng giữa bước (3) và (4),
lượt đó mất, không gửi bù. Với nhắc thông tin thì chấp nhận được (mất một tin nhắc hơn là gửi trùng). Riêng R1 cho
phép thử lại tối đa 3 lần khi lỗi mạng (`status='failed'`, `attempts<3`) vì tin sai giờ không có giá trị về sau — xem R1.

Dọn: xoá dòng cũ hơn 90 ngày mỗi đêm, gắn vào giờ 03:20 VN (ngay sau job dọn chia sẻ 03:15, `feat_shares.py:54-56`).

### 2.3 Giờ yên lặng

Các loại nhắc không gắn giờ hẹn (R2, R6, R7) **chỉ gửi trong khung 08:00-21:00 giờ VN**. Ngoài khung: để nguyên, tick
kế tiếp trong khung sẽ chọn lại (điều kiện vẫn đúng) — không cần nhớ gì thêm. R1 (nhắc trước giờ hẹn) **không bị chặn**
bởi giờ yên lặng vì gắn với giờ hẹn thật (xem Q5). Bản tin sáng/trưa/tối có cửa sổ riêng ở từng mục.

### 2.4 Bot tắt rồi bật lại, hoặc lỡ giờ

Quy tắc chung: mỗi loại có một **cửa sổ còn hợp lý**. Trong cửa sổ thì nhắc bù (tick đầu tiên sau khi bot lên sẽ
chọn lại ứng viên chưa có trong sổ). Hết cửa sổ thì bỏ, ghi một dòng log, không gửi tin cũ rích. Từng loại ở dưới.
Không có "danh sách việc chờ" riêng: sổ nhật ký chính là bộ nhớ, nên không có chỗ nào để lệch.

### 2.5 Tôn trọng cài đặt thông báo của môi giới

Hiện có (đã đọc): bốn cột trên bảng `brokers`: `notify_match`, `notify_quality`, `notify_trial`, `notify_booking`
(`db/core.py:652`), mặc định 1, thêm cột tự động theo danh sách (`db/core.py:663-669`). Đọc bằng
`db.get_notify_prefs(uid)` (`db/notify.py:36-47`; môi giới không có dòng thì trả tất cả True). Màn `/thongbao` sinh
nút từ `NOTIFY_PREF_LABELS` nên tự thêm được loại mới (`feat_notify.py:17-35`). Nút tắt nhanh một chạm đã có sẵn:
`callback_data="notify:off:<pref>"` (`feat_match.py:776`, xử lý ở `feat_notify.py:46-57`).

**Không có tuỳ chọn nào hợp cho việc nhắc.** Bốn cái hiện có là: lead phù hợp, chất lượng tin, lượt dùng thử,
khách đặt lịch — không cái nào nói về lịch xem, bản tin, hay nhắc tồn. Khuyến nghị thêm **ba** tuỳ chọn (mặc định bật):

| Tuỳ chọn mới | Nhãn hiển thị | Gồm |
|---|---|---|
| `notify_viewing` | "Nhắc lịch xem" | R1, R2 |
| `notify_digest` | "Bản tin sáng/trưa/tối" | R3, R4, R5 |
| `notify_followup` | "Nhắc việc tồn (khách, tin cũ)" | R6, R7 |

Cách thêm: thêm vào tuple `NOTIFY_PREFS` và `NOTIFY_PREF_LABELS` ở `db/core.py:652-659`; `_migrate_broker_notify_prefs`
tự thêm cột. **Hai chỗ khác phải sửa kèm**, nếu không sẽ lệch: `webapp/api_clients_deals.py:440-448` có danh sách nhãn
viết cứng riêng (khoá lạ rơi về hiển thị chính khoá `labels.get(k, k)`, tức người dùng web sẽ thấy chữ `notify_viewing`
trần), và mỗi tin nhắc cần nút "Tắt loại này" gọi `notify:off:<pref>`.

Quy tắc kèm: môi giới tắt `notify_digest` thì bản tin sáng không sinh ra, **nhưng** `evening_summary` hiện ghi dòng vào
`pending_checklist` ngay khi tạo (`evening_summary.py:78-79`). Trong bản chuyển vào bot, việc ghi checklist chỉ xảy ra
khi tin thật sự được gửi (xem R5), để nút "Để mai" không hứa mà bản tin sáng không có.

---

## 3. Bảng tổng

Giờ VN cố định (Việt Nam không có giờ mùa hè). Giờ Calgary: **MDT = UTC-6 tới hết thứ Bảy 31/10/2026; MST = UTC-7 từ
Chủ nhật 1/11/2026** (kiểm bằng lịch: hôm nay thứ Bảy 17/10, nên Chủ nhật đầu tháng 11 là ngày 1). Vì vậy chênh lệch VN-Calgary là
13 giờ mùa hè, 14 giờ mùa đông. Cột Calgary ghi "hôm trước" khi ngày Calgary đứng trước ngày VN.

| Mã | Tên việc | Giờ VN | Calgary mùa hè (MDT) | Calgary mùa đông (MST) | Nơi chạy | Khoá chống trùng (`kind`, `ref_id`, `window_key`) | Trạng thái hiện tại |
|---|---|---|---|---|---|---|---|
| R1 | Nhắc trước giờ xem 1 tiếng | 60 phút trước mỗi lịch (kiểm mỗi 5 phút) | theo lịch | theo lịch | bot, tick 5 phút | `viewing_pre`, id lịch, giờ hẹn | Script `viewing_reminder.py`: **không chạy, không gửi, không chống trùng** |
| R2 | Nhắc nhập feedback sau buổi xem | 2 tiếng sau giờ hẹn, trong 08:00-21:00 | theo lịch | theo lịch | bot, tick 5 phút | `viewing_feedback`, id lịch, giờ hẹn | Hai script (`followup_reminder.py` mục A, `pending_nudges.py` 6a): **không chạy** |
| R3 | Bản tin sáng | 08:00 (bù tới 10:00) | 19:00 hôm trước (bù tới 21:00) | 18:00 hôm trước (bù tới 20:00) | bot, tick 5 phút | `digest_morning`, id môi giới, ngày VN | `morning_brief.py`: **không chạy** |
| R4 | Tóm tắt trưa | 12:00 (bù tới 13:30) | 23:00 hôm trước | 22:00 hôm trước | bot, tick 5 phút | `digest_midday`, id môi giới, ngày VN | `midday_summary.py`: **không chạy**; giữ (Q2 đã quyết) |
| R5 | Tổng kết tối + checklist | 21:00 (bù tới 22:30) | 08:00 cùng ngày | 07:00 cùng ngày | bot, tick 5 phút | `digest_evening`, id môi giới, ngày VN | `evening_summary.py` + `feat_evening.py` (phần nút đã có, phần gửi **chưa có**) |
| R6 | Nhắc tồn về khách | 09:30 (bù tới 12:00) | 20:30 hôm trước | 19:30 hôm trước | bot, tick 5 phút | `client_backlog`, id khách + loại, mốc 3 ngày | `followup_reminder.py` mục B + `pending_nudges.py` 6b, 6c, 6d: **không chạy** |
| R7 | Hỏi tin cũ còn trống không | 10:00 (bù tới 12:00) | 21:00 hôm trước | 20:00 hôm trước | bot, tick 5 phút | `stale_listings`, id môi giới, ngày VN, tối đa 1 lần / 3 ngày | `nudge.py`, `refresh.py`, `pending_nudges.py` 6e, mục "refresh" của evening: **bốn nơi làm cùng việc, không chạy** |
| R8 | Hộp thư đi (thông báo từ web) | mỗi 30 giây | mỗi 30 giây | mỗi 30 giây | bot, `run_repeating` | cột `outbox_notifications.sent_at` (đánh dấu xong trong `finally`) | **Có code, đang chạy** (`bot.py:1414`, `feat_match.py:786-797`); đo: 72 dòng, 0 dòng chưa gửi |
| R9 | Dọn dữ liệu đặt lịch trên trang chia sẻ | 03:15 hằng ngày | 14:15 hôm trước | 13:15 hôm trước | bot, `run_daily` | không cần (xoá theo hạn, chạy lại vô hại) | **Có code, chưa commit** (`feat_shares.py:50-56`, `bot.py:1415-1416`) |
| R10 | Dọn sổ nhật ký nhắc | 03:20 hằng ngày | 14:20 hôm trước | 13:20 hôm trước | bot, `run_daily` | không cần | **Chưa có** |

Điểm cần để ý: R3 gửi lúc 19:00 hôm trước theo giờ Calgary, R5 lúc 08:00 sáng Calgary — máy chạy bot không cần ai ngồi
trước, nhưng **máy phải bật suốt đêm Calgary** thì VN mới nhận được bản tin sáng. Máy ngủ/sleep = mất R1 và R3.
Đây là rủi ro vận hành, không phải của đặc tả, nhưng bản tin sáng là việc đầu tiên dễ lộ.

---

## 4. R1 — Nhắc trước giờ xem 1 tiếng

1. **Mục đích:** nhắc môi giới trước 1 tiếng để kịp đi dẫn khách. **Người nhận:** môi giới sở hữu lịch xem.
   **Nội dung** (giữ ý của script cũ `viewing_reminder.py:50-53`, đổi giờ sang VN, thêm nút thật):

   ```
   ⏰ Sắp đến giờ dẫn khách rồi anh ơi! (còn ~55 phút)
   👤 Chị Lan
   🕙 15:00 ngày 18/10
   🏠 2PN An Thượng, 12tr/tháng
   📍 Võ Nguyên Giáp
   [Xem lịch]   [Tắt nhắc lịch xem]
   ```
   Xưng hô theo `get_pronoun(uid)` (`utils.py:293`), không viết cứng "anh". Nhiều căn trong một lịch: liệt kê tối đa 3
   căn rồi "và N căn nữa". Script cũ chỉ tra **một** `listing_id` (`viewing_reminder.py:35-47`) trong khi lịch thật
   có `listing_ids` (nhiều căn, `db/viewings.py:15-45`); bản mới đọc `listing_ids`.

2. **Giờ chạy:** tick 5 phút; chọn lịch có `scheduled_at` trong khoảng **(bây giờ + 10 phút, bây giờ + 65 phút]** và
   `status='scheduled'`. Cửa sổ 65 phút (không phải 60) để tick 5 phút không bỏ sót; số phút "còn ~N" tính từ giờ thật,
   không viết cứng 60. Dưới 10 phút thì bỏ (nhắc lúc đó vô nghĩa). Nếu môi giới vừa đặt lịch cách giờ hẹn dưới
   20 phút (`scheduled_at - created_at < 20 phút`) thì **không nhắc** — người ta vừa tự đặt. Giờ hiển thị luôn qua
   `vntime.fmt` (`db/vntime.py:45-47`). Chạy trong bot (mục 2.1).

3. **Chống trùng:** khoá `(viewing_pre, <id lịch>, <giờ hẹn dạng số nguyên>)`. Vì giờ hẹn nằm trong khoá, **đổi giờ hẹn
   tự thành một lần nhắc mới**, còn tick lặp 12 lần trong cửa sổ chỉ gửi đúng 1. Đo trên script cũ (có sẵn trong báo cáo
   client-flow mục A8): chạy mỗi 15 phút với cửa sổ 1 giờ sẽ nhắc 4 lần một lịch — đây là lỗi mà khoá này sinh ra để chặn.

4. **Lỡ giờ:** bot tắt rồi bật lại trong cửa sổ (còn ≥10 phút tới giờ hẹn) → nhắc bù, câu chữ vẫn đúng vì số phút
   tính từ giờ thật. Còn <10 phút hoặc đã qua → bỏ, không gửi gì. Lỗi mạng khi gửi → `failed`, thử lại ở tick sau, tối đa
   3 lần, chỉ trong cửa sổ.

5. **Tuỳ chọn thông báo:** `notify_viewing` (mới, mục 2.5). Tắt thì ghi `skipped_pref`.

6. **Cổng kiểm:** mục 9, nhóm R1.

---

## 5. R2 — Nhắc nhập feedback sau buổi xem

1. **Mục đích:** để môi giới ghi lại khách nói gì về từng căn (dữ liệu này nuôi kết quả xem nhà). **Người nhận:** môi giới
   sở hữu lịch. **Nội dung** (từ `followup_reminder.py:95-98`, nút thật thay chữ in):

   ```
   Chiều nay anh dẫn chị Lan xem 2 căn. Khách feedback sao ạ?
   • 2PN An Thượng, 12tr/tháng
   • Studio Mỹ Khê, 8tr/tháng
   [Nhập feedback]   [Tắt nhắc lịch xem]
   ```
   Nút gọi `vw:fb:<id lịch>` (đã có xử lý, `bot.py:1049-1076`, nhánh `fb` ở khoảng dòng `1075`; phần bên trong
   `feat_viewings` tôi **chưa đọc**). Câu "Hôm qua" cứng trong script cũ (`followup_reminder.py:95`) sai nếu nhắc cùng
   ngày; bản mới dùng "Chiều nay/Sáng nay/Hôm qua" tính theo ngày VN.

2. **Giờ chạy:** script cũ có **ba** bản trùng ý cho cùng một việc: mục A của `followup_reminder.py` (0-24 giờ sau,
   `:85`), mục 6a của `pending_nudges.py` (24-72 giờ sau, `:26-27`), và mục "feedback" của `evening_summary.py`
   (1-72 giờ sau, `:62`). Nếu bật cả ba, một buổi xem bị nhắc ba lần. Khuyến nghị: **R2 nhắc đúng một lần**, khi buổi
   xem đã qua **2 tiếng** (trong khung 08:00-21:00 VN; buổi xem 20:00 thì nhắc vào 08:00 sáng hôm sau).
   Các lần sau không có tin riêng: việc chưa nhập feedback tự hiện trong checklist tối (R5) và bản tin sáng (R3) như
   dòng, vì hai nơi đó đã đọc cùng danh sách. Chọn lịch có `scheduled_at` trong khoảng [72 giờ trước, 2 giờ trước],
   `feedback` rỗng, `status='scheduled'` (cùng điều kiện với `db/viewings.py:159-173`).

3. **Chống trùng:** khoá `(viewing_feedback, <id lịch>, <giờ hẹn>)`.

4. **Lỡ giờ:** cửa sổ là 72 giờ sau giờ hẹn. Bot tắt cả ngày rồi bật lại → nhắc bù cho các buổi trong 72 giờ; quá 72 giờ thì
   bỏ (trùng với ngưỡng `max_hours=72` sẵn có). Có thể tới một cụm nhiều lịch cùng lúc sau khi bật lại: gộp tối đa 5 lịch
   vào một tin (xem Q của cụm gộp ở mục 8).

5. **Tuỳ chọn thông báo:** `notify_viewing`.

6. **Vấn đề dữ liệu cần chủ dự án biết (Q4):** điều kiện lấy lịch là `status='scheduled'`. Đo: 22/22 lịch đều ở trạng thái
   `scheduled`, không lịch nào từng thành `done` hoặc `cancelled`. Nếu trong thực tế môi giới không bao giờ đóng lịch, thì
   mọi buổi xem trong 72 giờ qua đều bị nhắc feedback dù khách đã huỷ miệng. Cần một cách nhận biết buổi nào "thật sự diễn ra".
   Chưa đọc: nơi nào trong bot/web đổi trạng thái lịch.

---

## 6. R3, R4, R5 — Ba bản tin trong ngày

Ba script này đều là tóm tắt theo môi giới. **Điểm chung về dữ liệu:** `db.list_brokers()` (`db/brokers.py:333-338`)
trả mọi môi giới, kể cả môi giới chưa từng dùng hoặc đã ngừng. Bản tin chỉ gửi cho môi giới có ít nhất một dấu hiệu hoạt
động (có tin hoặc có khách hoặc có lịch) — nếu không, 12 môi giới mẫu ở DB đo (mọi `notify_*`=1) đều nhận tin trống mỗi
sáng. Điều kiện cụ thể do code quyết; cổng kiểm có test "môi giới không có gì thì không nhận tin" (mục 9).

### R3. Bản tin sáng

1. **Mục đích:** cho môi giới biết hôm nay có gì. **Nội dung** (`morning_brief.py:49-79`):

   ```
   ☀️ Chào buổi sáng anh!

   📅 Hôm nay:
   • 15h: Dẫn chị Lan xem 2 căn (An Thượng, Mỹ Khê)
   • 2 khách cần follow-up (3-5 ngày chưa liên lạc)
   • 1 tin >14 ngày chưa cập nhật

   📌 Việc để lại từ hôm qua:
   [1. Feedback chị Lan]  [2. Gọi lại anh Nam]
   [Tắt bản tin]
   ```
   Các nút "Việc để lại" dùng `eve:go:<kind>:<ref>` (đã có xử lý `bot.py:1199`, `feat_evening.py:83-111`).
   Dòng "tin >14 ngày" dùng `confirmed_at` (`db/listings.py:23`, `:817-835`) chứ không `updated_at` — tác nhân kia đang sửa
   đúng chỗ này.
2. **Giờ chạy:** 08:00 VN, cửa sổ 08:00-10:00 (mục 3). Trong bot.
3. **Chống trùng:** `(digest_morning, <id môi giới>, <ngày VN>)`. Ngày VN lấy từ `vntime.today()` (`db/vntime.py:26-28`), không
   dùng `date.today()` (sẽ trôi theo Calgary).
4. **Lỡ giờ:** bù nếu bot lên trước 10:00 VN; sau 10:00 bỏ (bản tin "chào buổi sáng" lúc 14:00 là lạc). Chưa gửi hôm nay
   thì tick sau 10:00 không gửi.
5. **Tuỳ chọn thông báo:** `notify_digest`.
6. **Lưu ý:** `morning_brief.py:40` xoá mọi dòng checklist cũ hơn 2 ngày của **tất cả** môi giới mỗi lần chạy cho một môi
   giới (gọi lại cho từng người trong vòng lặp). Chuyển vào bot: gọi một lần, ở đầu đợt R3, không phải mỗi môi giới.

### R4. Tóm tắt trưa

1. **Mục đích:** tổng kết buổi sáng, liệt kê lịch chiều. **Nội dung** (`midday_summary.py:54-87`):
   "🍱 Nghỉ trưa thôi anh! ✅ Sáng nay: Đăng N tin mới; Dẫn N khách xem N căn; ⏳ Chiều còn: ...".
2. **Giờ chạy:** 12:00 VN, bù tới 13:30. Trong bot.
3. **Chống trùng:** `(digest_midday, <id môi giới>, <ngày VN>)`.
4. **Lỡ giờ:** bù tới 13:30, sau đó bỏ.
5. **Tuỳ chọn thông báo:** `notify_digest`.
6. **Giữ R4 (Q2 đã quyết):** nội dung giao nhiều với R3 (lịch chiều đã có trong bản tin sáng) và
   R5 (đã làm trong ngày), tức là một ngày ba tin trùng ý. **Chưa đo** nhu cầu thật; đây là ý kiến, không phải số đo.

### R5. Tổng kết tối + checklist "Làm luôn / Để mai"

1. **Mục đích:** tổng kết ngày và gom việc tồn thành checklist. **Nội dung** (`evening_summary.py:81-96`):

   ```
   🌙 Tổng kết hôm nay:

   ✅ Đã làm:
   • 2 tin mới | 3 buổi xem (5 căn) | 1 deal chốt (4tr)

   ⏳ Chưa xong:
   1. Feedback chị Lan
   2. Cập nhật giá: 2PN An Thượng 12tr
   3. Gọi lại anh Nam

   Anh muốn xử lý ngay hay để mai?
   [🔨 Làm luôn]  [😴 Để mai]
   ```
   Hai nút `eve:now`, `eve:later` đã có xử lý (`feat_evening.py:36-69`, `bot.py:1199`).
2. **Giờ chạy:** 21:00 VN, bù tới 22:30. Trong bot.
3. **Chống trùng:** `(digest_evening, <id môi giới>, <ngày VN>)`. Và `add_checklist_item` đã idempotent
   (`INSERT OR IGNORE`, `db/brokers.py:341-354`) — nhưng chỉ nếu bảng `pending_checklist` có ràng buộc duy nhất cho
   `(broker_id, kind, ref_id)`; **tôi chưa đọc định nghĩa bảng**, cần xác nhận ở lượt code, vì docstring nói idempotent
   mà `id` sinh ngẫu nhiên mỗi lần (`db/brokers.py:343`) nên nếu không có UNIQUE thì `OR IGNORE` không chặn gì.
4. **Lỡ giờ:** bù tới 22:30; sau đó bỏ **và không ghi checklist** (nếu không ghi mà không gửi thì sáng mai bản tin sáng lại
   hiện "việc để lại từ hôm qua" cho một tối không ai nhắc).
5. **Tuỳ chọn thông báo:** `notify_digest`. Tắt thì không gửi và **không ghi checklist** (xem 2.5).
6. **Sửa kèm:** việc ghi checklist chuyển sang sau khi gửi thành công. `evening_summary.py` chỉ lấy tối đa 5 feedback, 3 tin
   cũ, 3 khách (`:62-66`); giữ nguyên.

---

## 7. R6 — Nhắc tồn về khách

1. **Mục đích:** bốn kiểu khách bị bỏ quên, gộp thành một tin mỗi môi giới. **Nội dung** (từ `pending_nudges.py` và
   `followup_reminder.py:112-124`):

   ```
   📌 Việc tồn về khách
   • Chị Lan thêm từ 14/10 mà anh chưa gửi tin nào.          [Gửi ngay]
   • Đã gửi 3 tin cho anh Nam được 2 ngày, chưa biết ưng căn nào. [Hỏi lại khách]
   • Yêu cầu tìm nhà cho chị Hoa có 2 phản hồi từ 15/10 mà anh chưa xem. [Xem ngay]
   • Anh Tuấn 5 ngày chưa liên lạc (💰 2PN <12tr).             [Mở khách]
   [Tắt nhắc việc tồn]
   ```
   Bốn loại, nút và hàm chọn đã có:

   | Loại | Điều kiện | Hàm chọn | Nút |
   |---|---|---|---|
   | Khách mới bị bỏ quên (6b) | tạo ≥2 ngày, chưa gửi tin nào, chưa thuê/huỷ | `db.idle_new_clients` (`db/clients.py:165-182`) | `client:match:<id>` (`bot.py:1239`) |
   | Chờ khách chọn căn (6d) | đã gửi tin ≥2 ngày, `client_choice` rỗng | `db.clients_awaiting_choice` (`db/clients.py:364-392`) | `send2client:followup:<id>` (`bot.py:1159-1181`) |
   | Phản hồi broadcast chưa xem (6c) | có phản hồi, chưa xem ≥24 giờ | `db.unseen_match_responses` (`db/match.py:431-451`) | `mresp:view:<id>` (`bot.py:1197`) |
   | Khách im >3 ngày | `COALESCE(last_contact_at, created_at)` < 3 ngày trước | `db.stale_clients` (`db/clients.py:144-162`) | `client:<id>:0:a:a` (`feat_clients.py:210`) |

2. **Giờ chạy:** 09:30 VN, bù tới 12:00. Trong bot. Gửi sau bản tin sáng 90 phút để hai tin không dồn.
3. **Chống trùng:** mỗi dòng trong tin là một khoá riêng: `(client_backlog, "<loại>:<id khách hoặc id yêu cầu>", <số hiệu đợt 3 ngày>)`,
   số hiệu đợt = số nguyên ngày VN kể từ mốc cố định chia cho 3. Hiệu quả: mỗi khách chỉ xuất hiện trong tin nhắc **một lần
   mỗi 3 ngày** dù điều kiện vẫn đúng hằng ngày, thay vì bị nhắc mỗi sáng đến khi xử lý. Không có dòng nào đủ điều kiện mới →
   không gửi tin.
   Lý do cần: các hàm chọn không có trí nhớ (`db/clients.py:144-182`), một khách im 10 ngày sẽ nằm trong tin **mỗi ngày**
   vô hạn. Khoảng 3 ngày là số tôi đề xuất, **chưa đo** hành vi môi giới; đưa vào Q3.
4. **Lỡ giờ:** bù tới 12:00; sau đó đợi hôm sau (điều kiện vẫn đúng nên không mất gì).
5. **Tuỳ chọn thông báo:** `notify_followup`.
6. **Hai vấn đề đã xác minh phải xử lý khi code:**
   - Nút "Hỏi lại khách" (6d) nằm sau cổng trả phí `send2client` (`bot.py:1159-1165`). Môi giới gói Free thấy cổng nâng cấp.
     Cách xử lý: bỏ dòng 6d cho môi giới chưa đạt tầng đó, hoặc dùng nút `client:<id>:0:a:a` (mở thẻ khách) thay cho nút
     `send2client:followup`.
   - Script cũ gọi `db.get_client(r["client_id"])` không truyền chủ (`pending_nudges.py:70`). Các bản sửa chống đọc chéo
     khách giữa môi giới (commit 3af4a1e) yêu cầu `get_client` kèm `broker_id`; bản mới phải truyền. Chưa kiểm hàm hiện tại
     có chấp nhận gọi thiếu hay không.

---

## 8. R7 — Hỏi tin cũ còn trống không

1. **Mục đích:** giữ tin không "chết" — hỏi môi giới tin nào quá hạn còn trống không. **Nội dung:** dùng đúng bộ dựng đã có
   `feat_stale.build_stale_batch(uid, page=0)` (`feat_stale.py:64-100`):

   ```
   📋 Anh có 4 tin cũ cần cập nhật (đang hiện 1-4):

   1. 🏠 2PN An Thượng, 12tr — 9 ngày chưa update
   ...
   Mỗi tin chọn 1 nhé 👇
   ✅ Còn trống · ❌ Đã cho thuê · ❓ Ko chắc
   [1 ✅] [1 ❌] [1 ❓]
   ```
2. **Hợp nhất bốn nơi làm cùng việc:** `nudge.py` (7 ngày, một tin mỗi căn, `:17,:35-39`), `pending_nudges.py` 6e (7 ngày,
   gộp, `:109-146`, chính là thứ `feat_stale.py` sinh nút cho), `refresh.py` (14 ngày, nút `rf:*`, `:15,:46-49`) và mục
   "refresh" trong `evening_summary.py:63-65`. Khuyến nghị: **chỉ giữ 6e (gộp)**; nút `rf:*` vẫn còn trong
   `feat_refresh.py`/`bot.py:1096` để dùng từ chỗ khác; dòng "tin >14 ngày" của R3 và R5 giữ nguyên làm lời nhắc nhẹ.
   Tránh môi giới nhận ba kiểu tin cho cùng một căn.
3. **Giờ chạy:** 10:00 VN, bù tới 12:00. Trong bot.
4. **Chống trùng:** `(stale_listings, <id môi giới>, <ngày VN>)` **và** điều kiện "chưa gửi tin cũ cho môi giới này trong 3
   ngày qua" (truy vấn sổ nhật ký). Nghĩa là tối đa một lần mỗi 3 ngày cho mỗi môi giới. Nếu môi giới trả lời xong hết, lần
   sau danh sách rỗng nên không gửi.
5. **Lỡ giờ:** bù tới 12:00 rồi đợi tới hôm sau.
6. **Tuỳ chọn thông báo:** `notify_followup`.
7. **Khối lượng đo:** lúc đo, 2 tin quá 7 ngày (cả hai `submitted`) và 0 tin quá 14 ngày — dữ liệu mẫu nhỏ, **không dùng
   làm căn cứ** cho khối lượng thật.

---

## 9. Cổng kiểm cho lượt code

### 9.1 Chạy thử an toàn

- Dựng **bản sao DB** bằng API sao lưu của sqlite từ kết nối chỉ đọc:
  `src = sqlite3.connect("file:broker_bot.db?mode=ro", uri=True)`, `dst = sqlite3.connect(<tệp tạm>)`, `src.backup(dst)`.
  Trỏ bot tới bản sao bằng biến môi trường `BOT_DB_PATH` (`config.py:11` đọc đúng biến này; `start-all.ps1` cũng đặt nó)
  hoặc tham số `path=` có sẵn ở mọi hàm `db.*`.
- **Không chạy bảy script cũ trên DB thật** để "thử" (xem phát hiện 1 ở mục 0: chúng ghi `pending_checklist`).
- Đồng hồ giả: các hàm nhắc nhận `now` làm tham số (mặc định `vntime.now()`), test truyền giờ cố định, không `sleep`.
- Bot giả: một đối tượng có `async send_message(chat_id, text, reply_markup=None, **kw)` ghi lại mọi lời gọi. Không có test
  nào gọi Telegram thật.
- Trước khi bật trên bot thật: chạy tick thủ công trên bản sao với bot giả và in ra mọi tin sẽ gửi (chế độ "diễn tập"
  thật sự — cờ `--dry-run` đã không làm gì ở bảy script cũ, bản mới phải thật sự không ghi sổ khi diễn tập).
- Sau khi bật trên bot thật, theo dõi `reminder_log` một ngày: đếm theo `kind`, `status`; không có `claimed` treo >10 phút.

### 9.2 Test cần có (viết **đỏ trước**: gọi hàm chưa tồn tại / hành vi chưa có thì test phải hỏng; xanh sau khi code xong)

Đặt tên theo hành vi, không theo số thứ tự (quy tắc nhiều phiên song song).

**Nhóm chung**
1. Chiếm chỗ nguyên tử: gọi chiếm cùng `(kind, ref_id, window_key)` hai lần liên tiếp → chỉ lần đầu thành công; gọi từ hai
   thread cùng lúc → đúng một thành công.
2. `test_a_reminder_is_sent_once_when_the_tick_runs_twice`: chạy tick hai lần liên tiếp cùng giờ → `send_message` đúng 1 lần
   cho mỗi ứng viên.
3. `test_a_failed_send_to_one_broker_does_not_stop_the_others`: bot giả ném lỗi với môi giới thứ nhất → môi giới thứ hai vẫn
   nhận, dòng thứ nhất `failed`.
4. `test_a_broker_who_blocked_the_bot_is_marked_and_not_retried`: bot giả ném `Forbidden` → `skipped_blocked`, tick sau không gửi lại.
5. `test_a_pref_that_is_off_sends_nothing_and_logs_skipped_pref` cho mỗi trong ba tuỳ chọn mới; thêm
   `test_a_broker_with_no_row_gets_default_on` (khớp `db/notify.py:44-45`).
6. `test_new_prefs_appear_in_thongbao_and_in_the_web_prefs_list`: ba khoá mới có trong `/thongbao` và trong
   `webapp/api_clients_deals.py` GET prefs (không hiển thị khoá trần).
7. `test_no_hardcoded_host_clock`: quét mã nguồn module nhắc mới, không có `datetime.now()`, `date.today()`,
   `fromtimestamp(` không kèm múi giờ (quét AST, **kèm assert danh sách tệp không rỗng** để test không xanh rỗng).
8. `test_reminder_text_uses_the_brokers_pronoun`: môi giới có `pronoun='chị'` thì tin không còn "anh".
9. Mỗi nút trong tin nhắc có `callback_data` ≤64 byte và trùng một tiền tố có xử lý trong `bot.py` (quét danh sách tiền tố).
   Đo: id dài nhất 16 ký tự nên chuỗi như `eve:go:feedback:vw:<12 hex>` còn xa giới hạn, nhưng test vẫn phải có.
10. `test_a_job_with_no_one_to_tell_sends_nothing`: môi giới không có lịch/khách/tin không nhận tin nào.

**R1**
11. `test_viewing_reminder_goes_out_once_in_the_hour_before` — dựng lịch 15:00 VN; đồng hồ giả chạy tick mỗi 5 phút từ 13:30
    tới 15:30 → đúng 1 lời gọi, nằm trong 60 ± 5 phút trước giờ hẹn.
12. `test_viewing_reminder_shows_vietnam_time_not_host_time` — đặt `TZ` máy giả là `America/Edmonton`, lịch 15:00 VN → tin ghi `15:00`.
    (Test này là ca đã đo: máy 05:01 mà VN 18:01.)
13. `test_moving_a_viewing_re_arms_its_reminder` — nhắc xong, đổi `scheduled_at` sang giờ khác trong tương lai → tick sau nhắc lại đúng 1 lần.
14. `test_cancelled_or_done_viewings_are_not_reminded`; `test_a_viewing_booked_less_than_20_minutes_ahead_is_not_reminded`.
15. `test_bot_restart_inside_the_window_sends_a_late_reminder_with_the_real_minutes_left` và
    `test_bot_restart_after_the_viewing_started_sends_nothing`.
16. `test_viewing_with_three_listings_shows_all_three` (script cũ chỉ đọc một căn, `viewing_reminder.py:35`).

**R2**
17. `test_feedback_nudge_goes_out_once_two_hours_after_and_not_before`.
18. `test_feedback_nudge_waits_for_morning_when_the_viewing_ended_at_night` (buổi 20:00 VN → nhắc vào 08:00, không 22:00).
19. `test_a_viewing_with_feedback_is_not_nudged`; `test_viewings_older_than_72h_are_not_nudged`.
20. `test_one_viewing_gets_one_feedback_nudge_not_three` (chặn việc ba script cũ cùng sống).

**R3, R4, R5**
21. `test_morning_brief_goes_out_once_per_vietnam_day_even_if_the_bot_restarts_at_0830`.
22. `test_morning_brief_is_dropped_after_10_00_vietnam_time`.
23. `test_the_vietnam_date_flips_at_vietnam_midnight_not_calgary_midnight` — đồng hồ giả ở 11:30 Calgary (= 00:30 VN hôm sau):
    ngày của khoá phải là ngày VN.
24. `test_evening_checklist_rows_exist_only_if_the_summary_was_sent` — tắt `notify_digest` hoặc bot giả lỗi → `pending_checklist` không có dòng mới.
25. `test_evening_checklist_is_idempotent` — chạy hai lần → không nhân đôi dòng (kiểm ràng buộc UNIQUE, mục 6 R5 điểm 3).
26. `test_clearing_old_checklist_runs_once_per_batch_not_once_per_broker`.
27. Nếu R4 giữ: `test_midday_summary_once_per_day_and_dropped_after_13_30`.

**R6, R7**
28. `test_a_client_idle_for_ten_days_is_listed_every_third_day_not_every_day` (đo bằng đồng hồ giả qua 9 ngày: đúng 3 lần).
29. `test_free_tier_broker_does_not_get_a_button_into_the_send2client_paywall`.
30. `test_backlog_never_shows_another_brokers_client` (hai môi giới giả, khách chéo).
31. `test_stale_listing_message_is_sent_at_most_once_every_three_days` và `test_stale_listing_uses_confirmed_at_not_updated_at`
    (sửa giá không làm tin "mới" lại).
32. `test_listings_edited_but_not_confirmed_are_still_stale` (khớp ý của `db/listings.py:817-819`).

**Lời hứa (mục 1)**
33. `test_no_user_facing_text_promises_a_reminder_that_has_no_job`: với mỗi chuỗi ở bảng mục 1, hoặc job tương ứng được đăng
    ký trong `bot.py`, hoặc chuỗi không còn. Test này đặt ở dạng danh sách `(chuỗi, tên job)` để lần sau thêm lời hứa là phải thêm job.

**Đăng ký job**
34. `test_main_registers_the_expected_jobs`: sau khi dựng `Application` thử (không `run_polling`), `job_queue.jobs()` chứa
    `reminder_tick`, `_outbox_poller`, `purge_share_bookings`, `purge_reminder_log` với đúng chu kỳ/giờ VN.
    (Chưa đọc cách `main()` dựng `app`; có thể cần tách phần đăng ký ra hàm riêng để test được.)

### 9.3 Mutation (làm trước khi báo xong)

Gỡ từng cơ chế, đúng test tương ứng phải đỏ, rồi khôi phục (phá bằng monkeypatch trong tiến trình, không sửa tệp):
bỏ `INSERT OR IGNORE` chiếm chỗ → test 1, 2, 11 đỏ; bỏ giờ hẹn khỏi khoá R1 → test 13 đỏ; thay `vntime.now()` bằng
`datetime.now()` → test 12, 23 đỏ; bỏ kiểm tuỳ chọn → test 5 đỏ.

Điều kiện hoàn thành: toàn bộ `tests/` xanh, kể cả `tests/test_reminder_scripts.py` do tác nhân khác viết (tệp mới, 162 dòng,
**chưa đọc nội dung chi tiết**; nếu lượt code gỡ bảy script cũ thì test này phải được cập nhật cùng lúc).

---

## 10. Câu hỏi cần chủ dự án quyết

| # | Câu hỏi | Lựa chọn | Khuyến nghị |
|---|---|---|---|
| Q1 | Nhắc việc chạy ở đâu? | **A.** Trong bot, một bộ kiểm mỗi 5 phút có sổ nhật ký (mục 2.1). **B.** Trong bot, mỗi bản tin một `run_daily` (đo: không bù khi lỡ giờ, vì `misfire_grace_time=1` giây). **C.** Ngoài bot, qua Task Scheduler | **A.** Lý do: duy nhất A nhắc bù được và làm được nhắc theo giờ hẹn; C thêm tiến trình cần chống trùng |
| Q2 | Có giữ cả ba bản tin sáng/trưa/tối không? (Bản trưa trùng ý hai bản kia; chưa đo nhu cầu thật.) | **A.** Giữ cả ba như `bot.py:106-107` đang hứa. **B.** Giữ sáng + tối, bỏ trưa, sửa chữ hứa. **C.** Chỉ sáng | **B**, vì mỗi lần thêm một tin chủ động là thêm một lý do để môi giới tắt hết thông báo; có thể bật lại trưa sau khi có số đo mở tin |
| Q3 | Nhắc tồn lặp lại thế nào? (Hàm chọn không có trí nhớ; không giới hạn thì một khách im 10 ngày bị nhắc mỗi sáng.) | **A.** Mỗi mục tối đa 1 lần / 3 ngày. **B.** 1 lần rồi lặp sau 7 ngày. **C.** Hằng ngày tới khi xử lý | **A**; 3 ngày là số đề xuất, chưa đo hành vi thật |
| Q4 | Buổi xem nào được coi là "đã diễn ra" để nhắc feedback? (Đo: 22/22 lịch vẫn là `scheduled`, không lịch nào từng được đóng.) | **A.** Mọi lịch `scheduled` đã qua 2 giờ. **B.** Thêm một nút "Đã xem / Khách không đến / Huỷ" ngay trong tin nhắc R2, bấm mới đóng lịch. **C.** Chỉ nhắc khi môi giới đã xác nhận lịch | **B**: tin nhắc vừa hỏi vừa dọn trạng thái; **A** làm tạm cho lượt đầu nếu cần ra nhanh |
| Q5 | Nhắc lịch xem lúc rạng sáng (lịch 06:30 VN nhắc lúc 05:25)? | **A.** Vẫn nhắc đúng 1 tiếng trước. **B.** Không nhắc trước 06:30, gộp vào bản tin sáng 08:00 nếu còn kịp. **C.** Cho môi giới đặt "giờ yên lặng" riêng | **A**; nhắc theo giờ hẹn là lý do tồn tại của R1 và lịch sớm là lịch dễ quên |
| Q6 | Cài đặt thông báo: thêm bao nhiêu tuỳ chọn mới? | **A.** Ba (`notify_viewing`, `notify_digest`, `notify_followup`). **B.** Một (`notify_reminder`) cho mọi nhắc. **C.** Không thêm, dùng chung các cái đang có | **A**: môi giới ghét bản tin nhưng cần nhắc lịch xem là ca thật; **C** không khả thi vì không cái nào đang có hợp nghĩa (mục 2.5) |
| Q7 | Gộp hay tách tin nhắc tồn (R6) và tin cũ (R7) và bản tin sáng? | **A.** Ba tin riêng (08:00, 09:30, 10:00). **B.** Gộp R6 vào bản tin sáng, giữ R7 riêng. **C.** Gộp cả ba vào một tin sáng | **A** cho lượt đầu vì mã nút và bộ dựng tin cũ đã có sẵn tách rời (`feat_stale.py:64`); theo dõi số tin mỗi ngày mỗi môi giới rồi quyết gộp |
| Q8 | Bảy script cũ xử lý ra sao khi job mới chạy? | **A.** Xoá hẳn sau khi job mới qua cổng kiểm. **B.** Giữ làm công cụ xem thử nhưng sửa để thật sự không ghi DB. **C.** Giữ nguyên | **A**: giữ hai bản logic là cách sinh lệch ngày/giờ; bản đã bị đo là lệch giờ máy. Phải cập nhật `tests/test_reminder_scripts.py` và dòng nhắc tới `pending_nudges.py` ở docstring `feat_stale.py:3` |
| Q9 | Chữ hứa còn lại (mục 1) xử lý lúc nào? | **A.** Cùng lượt code, gỡ/giữ theo job nào được bật. **B.** Gỡ hết ngay bây giờ (một lượt sửa chữ nhỏ), nhắc việc làm sau | **B** nếu lượt code nhắc việc còn lâu; **A** nếu bắt đầu ngay. Hiện hứa 7 chỗ không có gì thực hiện |
| Q10 | Bản tin cho môi giới ngừng hoạt động? | **A.** Chỉ gửi cho môi giới có hoạt động trong 30 ngày qua. **B.** Gửi cho mọi môi giới. **C.** Chỉ cho môi giới `status` còn kích hoạt (cột `brokers.status`, giá trị hợp lệ **chưa đọc**) | **A** (tránh gửi bản tin trống cho tài khoản chết), cần chủ dự án xác nhận "hoạt động" nghĩa là gì |

### 10.1 Chủ dự án đã quyết (17/10/2026)
- Q1: A — trong bot, bộ kiểm mỗi 5 phút có sổ nhật ký.
- Q2: A — giữ cả ba bản tin sáng, trưa, tối (giữ đúng lời hứa ở bot.py; khác khuyến nghị B).
- Q3: A — mỗi mục tối đa 1 lần / 3 ngày.
- Q4: B — tin nhắc feedback có nút "Đã xem / Khách không đến / Huỷ", bấm mới đóng lịch.
- Q5: A — nhắc đúng 1 tiếng trước, kể cả lịch sáng sớm.
- Q6: A — thêm ba tuỳ chọn notify_viewing, notify_digest, notify_followup.
- Q7: A — ba tin riêng 08:00, 09:30, 10:00.
- Q8: A — xoá hẳn bảy script cũ sau khi job mới qua cổng kiểm.
- Q9: B — gỡ ngay các câu hứa chưa có thật; lượt code nhắc việc thêm lại câu nào đã chạy.
- Q10: A — chỉ gửi cho môi giới có hoạt động trong 30 ngày; "hoạt động" = có nhắn bot, hoặc thêm/sửa căn, khách, lịch xem hay deal trong 30 ngày qua.

---

## 11. Đã đọc, chưa đọc

**Đã đọc:** `viewing_reminder.py`, `followup_reminder.py`, `pending_nudges.py`, `morning_brief.py`, `midday_summary.py`,
`nudge.py`, `refresh.py`, `evening_summary.py` (toàn tệp, bản trước khi tác nhân kia sửa); `feat_evening.py`;
`feat_notify.py:1-70` và các chỗ dùng tuỳ chọn; `db/notify.py`; `db/vntime.py`; `db/core.py:640-700, 800-830`;
`db/viewings.py:1-215` (các hàm chọn); `db/clients.py:140-185, 360-395`; `db/match.py:425-455`; `db/listings.py:405,
817-850`; `db/brokers.py:330-410`; `bot.py:80-110, 893-900, 1040-1260 (định tuyến nút), 1395-1426`; `feat_match.py:725-740,
786-860`; `feat_shares.py:50-56`; `feat_stale.py:1-102`; `webapp/api_clients_deals.py:440-475`; `start-all.ps1:1-40`; mục
4 của `docs/reviews/flow-review-2026-10-17.md`; mục A8 và phần "Quyết định của chủ dự án" của
`docs/reviews/client-flow-review-2026-10-17.md`; cấu hình JobQueue của PTB 21.6 (đo bằng cách tạo đối tượng thật).

**Chưa đọc:** phần thân của `feat_viewings` (nhánh `fb`), `feat_stale.stale_action_cb`, `feat_sendclient.s2c_followup`,
`feat_refresh.rf_action` ngoài dòng 41, định nghĩa bảng `pending_checklist` (ràng buộc UNIQUE), `db.get_client` có yêu cầu
`broker_id` hay không, nơi nào đổi trạng thái lịch xem, nội dung chi tiết `tests/test_reminder_scripts.py`, ý nghĩa
cột `brokers.status`, cách `main()` dựng `Application`, thư mục `TrueNestAssistant/TrueNestAssistant/` (một bản sao cũ có
kho git riêng; trong đó vẫn còn chữ "nhắc trước 1 tiếng" ở `feat_sendclient.py:664`, `bot.py:80` — bản sao này không
chạy, tôi không đọc thêm).

**Chưa đo:** hành vi thật của môi giới (tần suất mở tin, tỉ lệ tắt thông báo), khối lượng tin mỗi ngày trên dữ liệu thật
(DB hiện là dữ liệu mẫu), thời gian một tick khi có nhiều môi giới.
