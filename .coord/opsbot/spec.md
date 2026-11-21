# OPSBOT — một bot ops cho Khanh (đặc tả lượt trước prod, 21/11/2026)

Nguồn quyết định: Khanh 21/11 (đã chốt). Test chấp nhận: `tests/acceptance/opsbot/` (người code KHÔNG sửa,
không skip/xfail; làm cho xanh bằng code sản phẩm). Số dòng trích dưới đây đo trên main `17351c39`.

## 0. Phạm vi

Lượt này gồm 4 việc: (1) kênh gửi tin admin dùng chung, (2) tin báo an toàn mới, (3) nút mở mini app Quản trị
từ bot ops, (4) dọn kiểm admin + bỏ API pilot-mode. KHÔNG làm: lệnh /radar, watchdog/deadman của Radar
(chỉ để chỗ nối ở mục 6, "chờ phiên Radar"); chuyển nút duyệt bill/Premium sang bot ops (mục 1.4, lượt sau);
phần bot ops duyệt bill/Premium (mục 8, Lượt 2 trước prod). Giao diện Quản trị khi mở từ bot ops (mục 3.3) LÀM
lượt này.

Token bot ops: Khanh tự tạo ở BotFather và tự dán vào `/etc/truenest/*.env`. Không ai khác nhập token, không
test nào cần token thật.

## 1. Kênh gửi tin admin dùng chung: `tgkit/admin_notify.py`

### 1.1 Hàm (tên cố định, test gọi đúng tên)

| Tên | Việc |
|---|---|
| `admin_id() -> int` | `config.ADMIN_TELEGRAM_ID` nếu > 0; không thì đọc `os.environ["ADMIN_TELEGRAM_ID"]` (cho CLI); sai/thiếu → 0. |
| `async send(text, *, parse_mode=None, reply_markup=None, bot=None, via="ops") -> bool` | Cho code chạy trong bot (có `ctx.bot`). |
| `send_sync(text, *, parse_mode=None, via="ops") -> bool` | Cho code đồng bộ / luồng phụ / webapp / CLI. |
| `incident(key, text) -> bool`, `resolve(key, text) -> bool` | Chống gửi lặp (mục 2.1). |
| `_post(token, method, payload) -> dict` | Chỗ DUY NHẤT gọi HTTP Bot API (urllib, timeout 10 s), trả JSON Telegram. Test thay hàm này. |
| `main(argv) -> int` | CLI `python -m tgkit.admin_notify ...` (mục 2.2). |

`admin_notify` không import `db` (CLI chạy được khi không có DB).

### 1.2 Chọn đường gửi

1. `admin_id() == 0` → không gửi gì, trả False, ghi log cảnh báo.
2. `via="ops"` và có `OPS_BOT_TOKEN` (đọc `os.environ` lúc gọi, bỏ khoảng trắng) → `_post(OPS_BOT_TOKEN,
   "sendMessage", {"chat_id": admin, "text": ..., ["parse_mode"], ["reply_markup"]})`. Khoá chỉ có khi giá trị khác None.
   Với `send` (async) thì `_post` chạy qua `asyncio.to_thread`, không chặn vòng sự kiện.
3. Đường lùi (thiếu `OPS_BOT_TOKEN`, hoặc bot ops trả `ok != true`, hoặc ném lỗi — ví dụ Khanh chưa bấm Start
   bot ops nên Telegram trả 403): gửi đúng MỘT lần qua bot môi giới:
   - `send(..., bot=ctx.bot)`: `await bot.send_message(admin, text, **kw)` với `kw` chỉ gồm các tham số khác None
     (giữ y hệt lời gọi hiện nay; test cũ `tests/test_bot_health.py` dùng bot giả nhận đúng 2 tham số).
   - không có `bot`: `_post(<TELEGRAM_BOT_TOKEN | BOT_TOKEN | config.BOT_TOKEN>, "sendMessage", ...)`.
   - Ops lỗi rồi lùi được thì ghi log `admin_notify: ops failed (<TênLỗi>), fell back to broker bot`.
4. `via="broker"` → đi thẳng đường lùi (không thử ops). Dùng cho tin có nút/lệnh chỉ bot môi giới xử lý (1.4).
5. Lưới an toàn: `via="ops"` mà `reply_markup` có nút `callback_data` → tự chuyển `via="broker"` (bot ops không có
   handler cho callback của bot môi giới; gửi qua ops thì nút chết).
6. Không bao giờ ném lỗi ra người gọi. Không bao giờ ghi token vào log (log chỉ tên lớp lỗi, không `str(exc)`
   của lỗi mạng vì URL có token).
7. Nhãn môi trường: `TRUENEST_ENV=staging` → thêm `"[Bản thử] "` trước chữ; env khác `prod` và khác rỗng →
   `"[<env>] "`; `prod` hoặc không đặt (bot Windows) → không thêm. Một bot ops nhận tin của cả prod và staging,
   Khanh cần biết tin từ đâu.

### 1.3 Bảng tin nào đi đâu (kiểm kê đo trên main 17351c39)

| # | Tin | Chỗ gửi hiện nay | Có nút / lệnh trả lời? | Lượt này đi qua | Chống lặp |
|---|---|---|---|---|---|
| 1 | Yêu cầu Premium (bot) | `account/feat_premium.py:247` | Lệnh `/approve` gõ ở bot môi giới | `send(via="broker")` | 1 tin / yêu cầu (sẵn có) |
| 2 | Yêu cầu Premium (web, outbox) | `broker_clients/feat_match.py:1053` | như trên | `send(via="broker")` | 1 tin / dòng outbox (sẵn có) |
| 3 | Đổi hoa hồng / xoá deal (bot) | `broker_clients/feat_deals.py:248` (gọi ở :274, :311) | Không | `send(via="ops")` | 1 tin / dòng audit (sẵn có) |
| 4 | Đổi/xoá deal (web, outbox) | `broker_clients/feat_match.py:1102` | Không | `send(via="ops")` | như trên |
| 5 | Chưa cấu hình địa chỉ công khai | `broker_clients/feat_match.py:947` | Không | `send(via="ops")` | 1 tin / ngày VN (sẵn có lúc xếp hàng, `db/send_rules.py:402`) |
| 6 | Chi phí AI 80% | `ai/ai_budget.py:378` → `_deliver` (urllib, token bot môi giới) | Không | `send_sync(via="ops")` | 1 tin / ngày (sẵn có, `_claim`) |
| 7 | AI chạm trần | `ai/ai_budget.py:312` → `_deliver` | Không | `send_sync(via="ops")` | 1 tin / ngày (sẵn có) |
| 8 | Bill chuyển khoản | `account/feat_payment.py:198` `send_photo` + nút `pay:confirm/pay:reject` (:255, :282) | Có, callback ở bot môi giới | GIỮ `ctx.bot.send_photo` (xem 1.4) | 1 tin / lần up bill (sẵn có) |
| 9 | Bot môi giới / bot khách im > 5 phút, hồi phục | `tgkit/bot_health_monitor.py:32,42` | Không | `send(via="ops", bot=context.bot)` | sẵn có (`claim_down` / `claim_recovery`) |
| 10 | Cả hai bot cùng im | chỉ ghi log `bot_health_monitor.py:19` | Không | MỚI: CLI `check` (mục 2.3) | `incident("bots-down:<env>")` + báo hồi |
| 11 | Sao lưu R2 lỗi | không có | Không | MỚI: `OnFailure=` → CLI | `incident("unit:truenest-backup.service")` + báo hồi |
| 12 | Thử khôi phục lỗi | không có | Không | MỚI: như trên | `incident("unit:truenest-restore-test.service")` + báo hồi |
| 13 | Ổ đĩa vượt ngưỡng (disk_guard CANH BAO) | chỉ in ra / tệp báo cáo | Không | MỚI: `disk_guard.sh` gọi CLI | `incident("disk")` + báo hồi |
| 14 | Lâu không có bản sao lưu mới | không có | Không | MỚI: CLI `check` | `incident("backup-stale:<env>")` + báo hồi |

Lệnh admin Khanh tự gõ (`/approve`, `/baocao` và nút `rpt:*`, `/deallog`, `/pilotmode`, `/metrics`, `/testtier`)
là lệnh kéo, không phải tin đẩy: lượt này vẫn ở bot môi giới, không đổi.

### 1.4 Nút bấm trả lời — đo và cách giữ chạy

Đo: chỉ tin số 8 (bill) có nút callback (`pay:confirm:<deal>`, `pay:reject:<deal>`, xử lý ở
`feat_payment.pay_confirm_cb/pay_reject_cb`, đăng ký trong bot.py). Tin 1–2 không có nút nhưng chỉ dẫn lệnh
`/approve` — lệnh này chỉ bot môi giới hiểu. Thêm một ràng buộc kỹ thuật: ảnh bill là `file_id` của bot môi
giới; `file_id` gắn với bot nhận ảnh, bot ops không gửi lại được `file_id` đó (phải tải về rồi tải lên lại).

Cách làm lượt này: tin 1, 2, 8 VẪN qua bot môi giới (`via="broker"` hoặc giữ `send_photo` như cũ), ghi rõ là
ngoại lệ có chủ đích. Mọi tin khác qua bot ops. Khanh quyết 21/11 (Q1): chuyển ở Lượt 2, trước prod — xem mục 8. Phác: bot ops có nút "Đã nhận tiền / Chưa thấy /
Duyệt Premium" gọi một API nội bộ của webapp (`/api/admin/...`, ký bằng initData của bot ops hoặc khoá nội bộ),
bot ops vẫn không đụng DB; ảnh bill tải lên lại qua bot ops.

### 1.5 Hành vi không đổi (test xanh ngay trên main, phải giữ xanh)
- Thiếu `OPS_BOT_TOKEN`: mọi tin đi y như hiện nay (cùng bot, cùng người nhận, cùng chữ, cùng `parse_mode`).
- Bill: `send_photo` qua bot môi giới kèm 2 nút, kể cả khi đã có `OPS_BOT_TOKEN`.
- Premium (bot và web): qua bot môi giới kể cả khi đã có `OPS_BOT_TOKEN`, chữ chứa `/approve <id> premium`.
- Tin AI cho người dùng (môi giới/khách chạm trần riêng) vẫn qua `_deliver` của bot tương ứng.

## 2. Tin báo an toàn mới

### 2.1 Chống gửi lặp: `incident` / `resolve`
- Thư mục trạng thái: `OPS_ALERT_DIR` nếu có; không thì `<thư mục của BOT_DB_PATH>/alerts` (giống
  `bot_health.health_dir`). Trên VPS các unit đặt `OPS_ALERT_DIR=/var/lib/truenest/ops/alerts` (một chỗ chung cho
  prod, staging và disk-guard).
- `key` hợp lệ: `^[a-z0-9][a-z0-9:._@-]{0,80}$`; sai → trả False, không gửi.
- `incident(key, text)`: tạo tệp đánh dấu bằng `O_CREAT|O_EXCL` TRƯỚC khi gửi; tệp đã có → không gửi, trả True
  (đã báo rồi). Gửi thất bại ở cả hai đường → xoá đánh dấu (lần sau báo lại), trả False.
- `resolve(key, text)`: chỉ gửi khi có đánh dấu; gửi được → xoá đánh dấu; không có đánh dấu → không gửi.
- Nghĩa là: mỗi sự cố đúng 1 tin, hồi phục đúng 1 tin, sự cố lần sau lại báo.

### 2.2 CLI `python -m tgkit.admin_notify`
```
[--env-file PATH]...            đọc KEY=VALUE (bỏ dòng trống/#), KHÔNG đè biến đã có trong môi trường
send --text T [--html]
incident KEY --text T           resolve KEY --text T
unit-failed UNIT                unit-ok UNIT        (chữ theo bảng 2.4; UNIT lạ → câu chung)
check --env ENV [--health-dir D] [--backup-ok F] [--backup-max-hours 30] [--backup-enabled-if PATH]...
```
Mã thoát: 0 = đã gửi hoặc đã báo trước đó (chống lặp); 1 = không gửi được; 2 = sai cú pháp. Script shell chỉ gọi
CLI này, không tự gọi `curl` tới Telegram.

### 2.3 "Cả hai bot cùng im" và "lâu không có sao lưu" — tiến trình ngoài hai bot

Đề xuất: timer systemd `truenest-alert-check@<env>.timer` (mỗi 2 phút) chạy
`check --env <env> --health-dir /var/lib/truenest/<env>/data --backup-ok /var/lib/truenest/<env>/logs/backup_r2.last_ok
--backup-enabled-if /etc/truenest/r2.env --backup-enabled-if /etc/truenest/backup.key`.
Lý do chọn timer thay vì đặt trong bot ops: timer không phụ thuộc bot ops còn sống (bot ops cũng có thể sập; timer
vẫn gửi được qua token ops hoặc lùi token môi giới), không cần tiến trình chạy thường trực, và dùng lại đúng
`tgkit.bot_health.status` mà hai bot đang ghi. (Khanh/điều phối chốt 21/11: timer riêng.)

`check`:
- `bot_health.status(kind, directory=health_dir)` cho `broker` và `renter`. Cả hai `known` và `delayed` →
  `incident("bots-down:<env>", ...)`. Ít nhất một không còn `delayed` → `resolve("bots-down:<env>", ...)`. Chỉ một
  bot im → `check` không gửi (bot còn sống đã tự báo qua `bot_health_monitor`). Tệp nhịp tim không có (`known`
  False) → không coi là im.
- `--backup-ok F`: tệp có và tuổi (mtime) > `--backup-max-hours` (mặc định 30 giờ; sao lưu chạy 03:30 VN mỗi ngày)
  → `incident("backup-stale:<env>")`; tuổi trong ngưỡng → `resolve`.
- Tệp `last_ok` KHÔNG có (chốt 21/11, Q3): chỉ theo dõi khi sao lưu "đã bật" = mọi đường dẫn `--backup-enabled-if PATH`
  (lặp được; unit truyền `/etc/truenest/r2.env` và `/etc/truenest/backup.key`) đều tồn tại. Thiếu tham số này hoặc
  thiếu một tệp → không báo, xoá dấu theo dõi. Đã bật mà chưa có `last_ok`: lần `check` đầu ghi
  `<OPS_ALERT_DIR>/backup-watch-<env>.since` (một số epoch giây); khi `now - since > --backup-max-hours` →
  `incident("backup-stale:<env>", <câu "chưa có bản nào">)` đúng một lần. Khi `last_ok` xuất hiện và còn mới →
  `resolve` + xoá tệp `.since`.

### 2.4 Câu chữ (tiếng Việt, đúng nguyên văn; `{env}` là tên môi trường)

| Khoá | Báo sự cố | Báo hồi phục |
|---|---|---|
| `unit:truenest-backup.service` | `⚠️ Sao lưu lên R2 thất bại ({env}). Hôm nay chưa có bản sao ngoài VPS. Xem /status trong bot ops.` | `✅ Sao lưu lên R2 đã chạy lại được ({env}).` |
| `unit:truenest-restore-test.service` | `⚠️ Thử khôi phục bản sao lưu thất bại ({env}): bản trên R2 có thể không dùng được, cần kiểm tay.` | `✅ Thử khôi phục bản sao lưu đã đạt lại ({env}).` |
| `unit:<khác>` | `⚠️ Dịch vụ <unit> chạy lỗi. Xem /logs trong bot ops.` | `✅ Dịch vụ <unit> đã chạy lại được.` |
| `disk` | `⚠️ Ổ đĩa VPS vượt ngưỡng:<danh sách>. Dọn: sudo /usr/local/sbin/truenest-disk-guard clean` | `✅ Ổ đĩa VPS đã về trong ngưỡng.` |
| `bots-down:<env>` | `🚨 Cả bot môi giới và bot khách đều im hơn 5 phút ({env}). Không bot nào tự báo được; xem /status trong bot ops.` | `✅ Ít nhất một bot đã chạy lại ({env}); bot nào còn im sẽ được báo riêng.` |
| `backup-stale:<env>` (chưa có bản nào) | `⚠️ Đã bật sao lưu hơn {giờ} giờ mà chưa có bản sao lưu R2 nào ({env}).` | `✅ Sao lưu R2 đã có bản mới ({env}).` |
| `backup-stale:<env>` | `⚠️ Chưa có bản sao lưu R2 mới trong {giờ} giờ qua ({env}): lịch sao lưu có thể không chạy.` | `✅ Sao lưu R2 đã có bản mới ({env}).` |

`{env}` lấy từ `--env` nếu có, không thì `TRUENEST_ENV` (unit đặt sẵn), thiếu thì `prod`. `{giờ}` là ngưỡng
`--backup-max-hours` (không phải tuổi thật của tệp). Tin từ CLI cũng nhận nhãn `[Bản thử] ` theo 1.2.7.

### 2.5 Nối vào VPS (tệp trong `deploy/vps/`)
- `truenest-alert@.service` (MỚI, template): `Type=oneshot`, `User=truenest`,
  `EnvironmentFile=-/etc/truenest/ops.env`, `EnvironmentFile=-/etc/truenest/prod.env`,
  `ExecStart=/opt/truenest/venv/bin/python -m tgkit.admin_notify unit-failed %i`,
  `WorkingDirectory=/opt/truenest/app/current/prod`, `ReadWritePaths=/var/lib/truenest/ops`.
  `install.sh` đã chép mọi `truenest*.service` nên không phải sửa install.
- `truenest-backup.service` và `truenest-restore-test.service`: thêm `OnFailure=truenest-alert@%n.service`
  (bắt cả lỗi giữa chừng, hết giờ, bị kill) và `ExecStartPost=-... -m tgkit.admin_notify unit-ok %n` (chỉ chạy khi
  ExecStart đạt); thêm `EnvironmentFile=-/etc/truenest/ops.env` và `ReadWritePaths=/var/lib/truenest/ops`.
- `disk_guard.sh` (cả `clean` lẫn `report`): có CANH BAO → `admin_notify incident disk --text ...`; trong ngưỡng →
  `admin_notify resolve disk --text ...`; gọi với `--env-file /etc/truenest/ops.env --env-file /etc/truenest/prod.env`,
  lỗi gửi không làm hỏng việc dọn (`|| true`).
- `truenest-alert-check@.service` + `.timer` (MỚI) theo 2.3.
- `env.example` / README: thêm `OPS_BOT_TOKEN` (để trống tới khi Khanh dán), `OPS_ALERT_DIR`, `OPS_ADMIN_URL`,
  `OPS_ADMIN_URL_STAGING`. `OPS_BOT_TOKEN` phải có trong CẢ `prod.env` và `staging.env` (bot/webapp đọc để gửi và
  kiểm initData), cùng một giá trị với `ops.env`.

## 3. Mở mini app Quản trị từ bot ops

### 3.1 Bot ops (`deploy/vps/ops_bot/ops_bot.py`, vẫn không import ứng dụng TrueNest)
- `Config` thêm `admin_urls: tuple = ()` gồm cặp (nhãn, url). `load_config`: `OPS_ADMIN_URL` → `("Quản trị", url)`,
  `OPS_ADMIN_URL_STAGING` → `("Quản trị bản thử", url)`; url không bắt đầu bằng `https://` → bỏ (Telegram chỉ nhận
  https cho web_app).
- Lệnh `/admin` (`cmd_admin`, chỉ admin): trả `Mở trang Quản trị:` kèm mỗi url một nút `web_app` một hàng.
  Chưa có url → `Chưa cấu hình địa chỉ trang Quản trị (OPS_ADMIN_URL).`, không có nút. Người lạ → im lặng như
  các lệnh khác.
- `/start` và `/help` thêm `/admin` vào danh sách; `build_app` đăng ký `("admin", cmd_admin)`.

### 3.2 Máy chủ (`webapp/server.py`)
- `GET /api/profile` thêm cờ `ops_session`: `true` khi phiên này ký bằng token bot ops, `false` khi ký bằng bot môi
  giới. Máy chủ là nơi duy nhất quyết cờ này (không dùng `start_param`/`initDataUnsafe`).
- Đọc `OPS_BOT_TOKEN` như `BOT_TOKEN` (biến mô-đun `server.OPS_BOT_TOKEN`, test thay được).
- initData ký bằng token bot ops CHỈ được nhận khi: (a) route có `pattern` bắt đầu `/api/admin/` (mọi method) hoặc
  đúng `GET /api/profile`; (b) chữ ký + `auth_date` hợp lệ theo cùng `validate_init_data`; (c)
  `config.is_admin(user.id)`. Thiếu một điều kiện → coi như chưa đăng nhập (401), không phải 403, để không tiết lộ
  route admin cho chữ ký ops của người lạ.
- Thứ tự: thử token bot môi giới trước như hiện nay; chỉ khi thất bại và route thuộc (a) mới thử token ops.
- Chữ ký ops KHÔNG gọi `db.gate.note_bot_use` (mở trang quản trị không phải lượt dùng bot môi giới).
- Route môi giới, route khách, route công khai: không đổi; initData ops → 401.
- `OPS_BOT_TOKEN` rỗng hoặc trùng `BOT_TOKEN` → bỏ qua nhánh ops.

### 3.3 Giao diện Quản trị khi mở từ bot ops (Khanh quyết 21/11, Q4: "Phải có lối ra chứ?")
- `webapp/static/v2/router.js`: lúc `start`, router đã gọi `TrueNestAPI.profile()`; nếu trả `ops_session === true` thì
  bật CHẾ ĐỘ OPS cho cả phiên:
  - `/admin` là trang gốc: BackButton ẩn (`PF.setBack(null)`) khi `/admin` là trang duy nhất trên chồng. Lối ra
    là nút Đóng của Telegram, về lại chat bot ops.
  - Màn con `/admin/...`: BackButton hiện; mở thẳng (chồng chỉ có một trang) thì Back thay bằng `/admin`
    (`PF.replace('/admin', ...)`), không về `/` như trang môi giới.
  - Nút Cài đặt (SettingsButton) tắt: `PF.setSettings(null)`.
  - `App.go`/`App.replace` tới đường dẫn không bắt đầu bằng `/admin` bị bỏ qua (không mount, không push URL):
    không có đường nào dẫn sang trang môi giới, nên không bao giờ gặp 401.
  - Hồ sơ trả về sau khi trang đầu đã dựng: router vẽ lại nút gốc (`chrome()`) ngay khi bật chế độ ops.
- Không có `ops_session` (mở từ bot môi giới): hành vi router giữ nguyên.
- `pages-admin.js`: mọi `data-go`/`href` nội bộ chỉ trỏ tới `/admin...` (hiện chỉ có `/admin/reviews`).
- Bản đồ trang `docs/design/`: thêm lối vào "bot ops › /admin" (0 chạm từ bot ops).

## 4. Dọn

### 4.1 Một hàm kiểm admin: `core.config.is_admin(uid) -> bool`
- True khi và chỉ khi `uid` là `int` (không phải `bool`), `ADMIN_TELEGRAM_ID > 0` và `uid == ADMIN_TELEGRAM_ID`
  (đọc biến mô-đun lúc gọi, để `monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ...)` vẫn có tác dụng).
- `db.gate.is_admin` giữ tên (đang được gọi) nhưng chỉ gọi lại `config.is_admin`.
- Thay mọi so sánh trực tiếp với `ADMIN_TELEGRAM_ID` bằng hàm này. Danh sách đo được (13 chỗ, 11 tệp):
  `account/feat_metrics.py:40,135`, `account/feat_payment.py:248`, `account/feat_premium.py:271,368`,
  `db/brokers.py:237`, `db/gate.py:253,292`, `db/settings.py:421`, `renter/broker_review.py:263`,
  `webapp/api.py:1883`, `webapp/api_admin.py:16`, `webapp/api_clients_deals.py:1003`.
  Sau khi dọn, chỉ `core/config.py` còn biểu thức `== ADMIN_TELEGRAM_ID` / `!= ADMIN_TELEGRAM_ID`
  (`deploy/vps/ops_bot/` có kiểm riêng, không import ứng dụng — ngoài phạm vi).

### 4.2 Bỏ `PUT /api/admin/pilot-mode`
- Đo: route `webapp/server.py:714`, hàm `set_pilot_mode_api` (`webapp/api_clients_deals.py:1019`), hàm JS
  `setPilotMode` (`webapp/static/v2/api2.js:239`) — không trang nào gọi `setPilotMode` (chỉ định nghĩa).
  PILOT_MODE đã nằm ở Cài đặt › Hệ thống (`/api/admin/settings`).
- Bỏ cả ba. Giữ `db.gate.set_pilot_mode` và lệnh bot `/pilotmode`.
- Test CŨ phải gỡ/sửa cùng lượt (người code làm, ghi trong commit): `tests/acceptance/admincfg/test_admincfg_pilot.py`
  (hai test route cũ), tham số `pilot-mode` trong `tests/acceptance/admincfg/test_admincfg_decided.py:162`,
  `tests/test_pilot_mode.py:85,107,168`, kịch bản `scripts/e2e/scenarios/p.py:196-249`. Đây là thay đổi có chủ đích
  theo quyết định của Khanh, không phải test bị làm yếu.

### 4.3 Bot "TrueNest Web"
Đo: không có trong code (grep "TrueNest Web" chỉ ra 0 dòng ngoài .coord). Khanh xoá ở BotFather; không việc code.

## 5. Bảo mật / lưu ý
- Token chỉ đọc từ môi trường; không in, không ghi log, không đưa vào URL log.
- Bot ops và webapp kiểm admin ở máy chủ; `start_param`/`initDataUnsafe` không dùng để phân quyền.
- Q5 (Khanh quyết 21/11): bot ops chạy SỚM từ bản thử, ngay khi Khanh dán token. Một tiến trình ops duy nhất nhận
  tin của cả staging và prod (tin bản thử gắn `[Bản thử] `, Q6). Cách cài:
  - `truenest-ops.service`: `WorkingDirectory`, `ExecStart` và `ConditionPathExists` trỏ
    `/opt/truenest/app/current/staging/...` (thay `current/prod`); khi cắt chuyển prod đổi lại một lần (ghi README).
    `EnvironmentFile=/etc/truenest/ops.env` (giữ `ConditionPathExists=/etc/truenest/ops.env`: chưa có tệp thì unit
    bỏ qua, không failed). Deploy bản thử không tự khởi động lại bot ops; `/restart ops` hoặc
    `systemctl restart truenest-ops` khi cần code mới.
  - `deploy/vps/ops.env.example` (MỚI) gồm: `OPS_BOT_TOKEN=` (trống, Khanh dán), `ADMIN_TELEGRAM_ID=`,
    `OPS_ALERT_DIR=/var/lib/truenest/ops/alerts`, `OPS_ADMIN_URL=` (prod, để trống tới khi có),
    `OPS_ADMIN_URL_STAGING=https://<tên miền bản thử>/v2/admin`.
  - Cùng giá trị `OPS_BOT_TOKEN` dán vào `staging.env` và `prod.env` (bot + webapp dùng để gửi và kiểm initData).
  - `mkdir -p /var/lib/truenest/ops/alerts` chủ `truenest` (install.sh).

## 6. Chỗ nối Radar — CHỜ PHIÊN RADAR (không làm lượt này)
Đầu vào dự kiến cho watchdog/deadman của Radar: `python -m tgkit.admin_notify --env-file /etc/truenest/ops.env
incident radar:<tên> --text ...` / `resolve radar:<tên>`. Tiền tố khoá `radar:` để dành; TrueNest không tự tạo khoá
này. Phiên Radar phải đồng ý: ai gọi, chữ, có được đọc `ops.env` không. Màn Hôm nay sau này chỉ số đếm + sức khoẻ
Radar (ngoài lượt này).

## 7. Quyết định 21/11 (thay cho các câu hỏi mở)
- Q1: duyệt bill + Premium sang bot ops ở Lượt 2, trước prod (mục 8). Lượt này giữ ngoại lệ 1.4.
- Q2: timer riêng (mục 2.3).
- Q3: đã bật sao lưu quá 30 giờ mà chưa có bản nào → báo một lần (mục 2.3).
- Q4: Quản trị là trang gốc khi mở từ bot ops, Back ẩn ở gốc, màn con Back về /admin, không lối sang trang môi
  giới; cờ `ops_session` do máy chủ quyết (mục 3.2, 3.3). Làm lượt này.
- Q5: bot ops chạy sớm từ bản thử, một tiến trình cho cả hai môi trường (mục 5).
- Q6: tin bản thử về bot ops, gắn `[Bản thử] ` (mục 1.2.7).

## 8. Lượt 2 (trước prod) — PHÁC, chưa viết test
- Bot ops nhận tin bill: máy chủ webapp có `GET /api/admin/bills/<deal>/photo` (chỉ admin, chữ ký bot ops) trả ảnh
  đã lưu khi môi giới up bill (lưu ảnh vào kho ảnh như PHOTOINV, không giữ `file_id`); bot ops không đọc DB — hoặc
  webapp tự gửi ảnh qua token ops (`sendPhoto` multipart trong `admin_notify`) kèm nút.
- Nút trong tin bot ops: `Duyệt` / `Từ chối` (bill), `Duyệt Premium` (một chạm). Callback ở bot ops gọi API nội bộ
  `POST /api/admin/bills/<deal>/confirm|reject`, `POST /api/admin/premium/<request>/approve` trên localhost, xác
  thực bằng khoá nội bộ chung `OPS_INTERNAL_KEY` (trong `ops.env` + `<env>.env`) và chỉ nghe 127.0.0.1; máy chủ
  vẫn kiểm `config.is_admin(actor)`. Kết quả sửa lại chú thích tin (đã duyệt/từ chối), báo môi giới qua bot môi
  giới như hiện nay. Chạm lặp/ hai lần → idempotent (deal đã paid thì trả "đã xử lý").
- Môi trường: tin mang nhãn env; callback mang env để gọi đúng webapp (staging vs prod).
- Sau Lượt 2 bỏ ngoại lệ 1.4 và lưới `callback_data → broker` chỉ còn cho nút chưa chuyển.
