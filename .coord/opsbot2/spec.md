# OPSBOT lượt 2 — báo cáo sáng, /metrics + /baocao, sức khoẻ web, kiểm kê bill/Premium (đặc tả 21/11/2026)

Nguồn quyết định: Khanh 21/11 (popup, 4 ý — mục 0). Lượt 1 đã gộp (`50354c7a`, đặc tả `.coord/opsbot/spec.md`):
`tgkit/admin_notify.py`, `deploy/vps/ops_bot/ops_bot.py`, `truenest-alert-check@`, `truenest-ops`. Mọi luật lượt 1
vẫn áp dụng (bot ops không import ứng dụng; token không vào log; `incident`/`resolve` chống lặp; nhãn `[Bản thử] `).
Test chấp nhận: `tests/acceptance/opsbot2/` (người code KHÔNG sửa/skip/xfail — R21). Số dòng trích đo trên main
`32c23c58`.

## 0. Quyết định Khanh 21/11 và chỗ đặc tả này xử lý

| # | Quyết định | Mục | Lượt |
|---|---|---|---|
| 1 | Báo cáo vận hành 8:00 sáng giờ VN mỗi ngày + tổng tuần thứ Hai; 4 nhóm Vận hành / Chi phí AI / Kinh doanh / Kho + Radar (Radar chỉ để chỗ, mặc định tắt) | 2, 3, 4 | 2a |
| 2 | Chuyển `/metrics`, `/baocao` (+ nút gỡ phạt `rpt:unpen`) sang bot ops; bot môi giới bỏ hay giữ → đề xuất | 5, 9 | 2a |
| 3 | Theo dõi sức khoẻ web (`/api/health`), báo sự cố + hết sự cố qua `admin_notify` | 6 | 2a |
| 4 | Bill + Premium qua bot ops: kiểm kê hiện trạng, chỉ ra cái nào chuyển | 8 | 2b (chỉ đặc tả phác, chưa test) |

Quyết định cũ cùng tính năng vẫn giữ: luật 1.3–1.5 lượt 1 (tin có nút callback của bot môi giới vẫn đi bot môi giới);
trần AI 5 USD/ngày (`AI_DAILY_BUDGET_USD`, quyết 10/11); kho "cũ 14 ngày" (quyết 21/11, gộp kho + tuổi tin);
kho chưa ghi lượt xem (đo 21/11) → "chưa đủ dữ liệu"; Radar cần phiên Radar đồng ý.

## 1. Kiến trúc (vì sao chọn như vậy)

Bot ops KHÔNG import ứng dụng và không mở DB (luật lượt 1, test `test_ops_bot_still_does_not_import_the_truenest_app`).
Số liệu nằm trong DB của từng môi trường. Hai cách lấy: (a) API nội bộ trên webapp, (b) chạy một CLI của ứng dụng
như đã làm với `opsctl`. Chọn (b):
- (a) bắt sửa `webapp/server.py` + `webapp/api_admin.py` — đúng hai tệp lượt kho L1 đang sửa. (b) không đụng tệp nào
  của L1.
- (b) cùng khuôn đã duyệt: bot ops chạy một lệnh cố định bằng danh sách tham số, không shell; quyền admin vẫn kiểm ở
  bot ops (chỉ `ADMIN_TELEGRAM_ID`).
- Báo cáo sáng do timer systemd chạy CLI (không phụ thuộc bot ops còn sống), gửi qua `admin_notify.send_sync`
  (đường ops, lùi bot môi giới như lượt 1).

```
timer 08:00 VN ─► python -m tgkit.ops_report --env E report ─► db.ops_stats (DB E) + đọc hệ thống ─► admin_notify
bot ops /metrics, /baocao, nút rpt:… ─► /opt/truenest/bin/opsreport E <lệnh> ─► python -m tgkit.ops_report … ─► stdout
```

## 2. Hàm dùng chung `db/ops_stats.py` (MỚI; không import telegram, không import webapp)

Mọi hàm nhận `path=None` (mặc định `config.DB_PATH`), chỉ đọc, trừ `report_action`. Bảng/cột thiếu → giá trị an toàn
(0 / rỗng), không ném lỗi (R14).

| Hàm | Trả về | Nguồn (bảng.cột) |
|---|---|---|
| `ai_days(days, path=None)` | list dict theo thứ tự `days` (chuỗi `YYYY-MM-DD` ngày VN): `day, calls, failed, cost_usd, budget_usd, system_cap, users_capped` | `ai_calls.vn_day` (đếm dòng), `ai_calls.ok=0` (failed), `SUM(ai_calls.cost_usd)`; `budget_usd` = `db.settings.get("AI_DAILY_BUDGET_USD")` hoặc 5.0; `system_cap` = có dòng `ai_budget_notices(kind='admin_cap', vn_day=day)`; `users_capped` = số `target_id` khác nhau của `ai_budget_notices(kind='user', vn_day=day)` |
| `business(since, path=None)` | dict của `db.core.get_metrics_summary(since, path)` (gọi lại, KHÔNG viết lại truy vấn — R15) + `debt_brokers`, `debt_total` | như `/metrics` hiện nay: `brokers`, `tg_listings.status`, `match_requests`, `match_responses`, `deals.commission_vnd/paid/closed_at`, `pilot_fee_waivers`, `spam_strikes` (`db/core.py:1583`) |
| `kho_summary(now, path=None)` | `{"cards", "stale", "views"}` | `cards` = `len(public_stock.public_stock(path))` — gọi qua tên mô-đun (`from db import public_stock`), không `from db.public_stock import public_stock`, để test thay được; không sửa `public_stock.py`; `stale` = số thẻ có `updated_at` (= `tg_listings.confirmed_at` hoặc `updated_at`) `< now - KHO_STALE_DAYS*86400`, `KHO_STALE_DAYS = 14`; `views` = `None` khi chưa có bảng `kho_metrics` (lượt số liệu kho sẽ tạo bảng và tự nối hàm đếm vào đây) |
| `report_page(page, path=None)` | `{"text": str, "buttons": [[{"text","action","id"}]]}` | `db.share.list_recent_reports(20)` (`db/share.py:641`), 5 báo cáo / trang |
| `report_action(action, report_id, path=None)` | `{"ok": bool, "text": str}` | `pen` → `approve_listing_report_penalty`, `dismiss` → `dismiss_listing_report` (CHỈ khi `listing_reports.reviewed=0`), `unpen` → `revoke_report_penalty` (`db/share.py:552,557,671`) |

`report_page` (chữ thường, không HTML): rỗng → `📭 Chưa có báo cáo nào từ trang chia sẻ.`, `buttons=[]`. Có báo cáo →
dòng đầu `🚩 {N} báo cáo gần nhất — trang {p+1}/{số trang}`, mỗi báo cáo một khối
`#{id} · {HH:MM dd/mm giờ VN} · {tên căn} · môi giới {tên} ({broker_id}) · Lý do: {lý do} · {trạng thái}`
(tên căn: `listing_rules.listing_display_name`, lý do: `db.REPORT_REASON_VI`, trạng thái như `feat_metrics.py:183-187`:
`⚠️ đã phạt` / `↩️ đã gỡ phạt` / `⏳ chờ áp phạt` / `không phạt`). Nút: báo cáo chưa xét → hàng
`[{"text":"⚠️ Phạt #id","action":"pen"}, {"text":"✅ Bỏ qua #id","action":"dismiss"}]`; đã phạt → `↩️ Gỡ phạt #id`
(`unpen`); điều hướng `⬅️` / `➡️ Xem thêm` (`action:"page"`, `id` = số trang). Trang ngoài khoảng → kẹp về khoảng.

`report_action` chữ (giữ nguyên câu của bot môi giới `feat_metrics.py:258-268,286-290`, bỏ HTML):
- `unpen` được: `↩️ Đã gỡ phạt báo cáo #{id} cho môi giới {broker_id}: còn {n} lượt phạt.` (+ ` Đã mở khoá đề xuất.` khi
  `unlocked`); không được: `Báo cáo này không còn lượt phạt để gỡ.`
- `pen` được: `Đã phạt môi giới.`; không được: `Báo cáo đã xử lý hoặc không thể phạt.`
- `dismiss` được: `Đã bỏ qua báo cáo.`; đã xét rồi hoặc không có: `Báo cáo đã xử lý.`
- hành động khác: `{"ok": false, "text": "Lệnh không hợp lệ."}`.
Bấm hai lần → lần hai `ok=false` (DB quyết, không nhớ trong RAM).

## 3. CLI `python -m tgkit.ops_report` (MỚI `tgkit/ops_report.py`; không import telegram)

```
[--env-file P]... --env ENV <lệnh>
  report [--kind auto|daily|weekly] [--force] [--registry P] [--var D]   gửi báo cáo qua admin_notify
  metrics                                                                 in chữ /metrics (7 ngày) ra stdout
  reports [--page N]                                                      in JSON report_page ra stdout
  report-action ACTION ID                                                 in JSON report_action ra stdout
```
- `--env` bắt buộc, `^[a-z][a-z0-9]{0,20}$`; sai → mã 2. `--registry` mặc định `/etc/truenest/registry.toml`, `--var`
  mặc định `/var/lib/truenest`. `--env-file` như `admin_notify` (không đè biến đã có).
- Mã thoát: 0 = xong (hoặc đã gửi hôm nay; `report-action` cho báo cáo không có/đã xử lý vẫn 0 với `ok:false`);
  1 = không gửi được; 2 = sai cú pháp (thiếu/sai `--env`, `ID` không phải số nguyên, lệnh lạ).
- Ba lệnh `metrics`, `reports`, `report-action` KHÔNG gửi Telegram; chỉ in ra stdout (UTF-8).
- Chỗ DUY NHẤT gọi tiến trình con: `_run(argv, timeout=10) -> (rc, out)`; đồng hồ: `_now() -> float` (epoch);
  ổ đĩa: `_disk(path) -> (free_bytes, total_bytes)`. Test thay ba hàm này. Ngày giờ VN qua `db.vntime` (R12).
- `--kind auto` (mặc định): luôn gửi bản ngày; gửi thêm bản tuần khi NGÀY VN của `_now()` là thứ Hai
  (`vntime.from_ts(now).weekday() == 0`), không theo ngày của máy (Calgary chậm 14 giờ: 08:00 thứ Hai VN = 18:00 Chủ
  nhật Calgary).
- Chống gửi lặp: trước khi gửi tạo `<OPS_ALERT_DIR>/report-daily-{env}-{YYYY-MM-DD VN}` (hoặc `report-weekly-…`) bằng
  `O_CREAT|O_EXCL`; đã có → không gửi, mã 0. Gửi không được → xoá dấu, mã 1 (lần sau gửi lại). `--force` bỏ qua dấu.
  Thư mục: `OPS_ALERT_DIR` như `admin_notify._alert_dir`.
- Chữ gửi là chữ thường (không `parse_mode`), qua `admin_notify.send_sync(text)` (đường ops, lùi bot môi giới,
  nhãn `[Bản thử] ` theo `TRUENEST_ENV` — wrapper và unit đặt biến này).

## 4. Nội dung báo cáo (nguyên văn; `•` = U+2022)

### 4.1 Bản ngày (cửa sổ 24 giờ kết thúc lúc chạy)
```
📋 Báo cáo sáng {dd/mm/yyyy} — 24 giờ tới {HH:MM} giờ VN

⚙️ Vận hành
• Dịch vụ: {đang chạy}/{tổng} đang chạy[; không chạy: {tên, tên}]
• Tự khởi động lại sau lỗi: {n}            | • Tự khởi động lại sau lỗi: chưa có mốc (lần đầu đo)
• Dòng lỗi trong log: bot.log {a} · renter_bot.log {b} · webapp.log {c}      (tệp thiếu → "{tên} không có tệp")
• Sao lưu R2: {dòng 1 của last_ok} ({h} giờ trước)                         | • Sao lưu R2: chưa có bản nào
• Thử khôi phục: {dòng 1 của restore last_ok}                               | • Thử khôi phục: chưa chạy
• Ổ đĩa: còn {free} GB / {total} GB[ — dưới ngưỡng 15 GB]
• Sự cố đang mở: không có                                                    | • Sự cố đang mở: {nhãn, nhãn}

💸 Chi phí AI hôm qua ({dd/mm})
• {calls} lượt gọi, {failed} lỗi, {cost:.2f} USD / trần {budget:.2f} USD
• Chạm trần hệ thống: có|không · tài khoản chạm trần riêng: {n}

💼 Kinh doanh 24 giờ
• Môi giới hoạt động: {brokers_active} · mới: {brokers_new}
• Căn (chưa xoá): {listings_total}
• Ghép khách: {match_broadcast} yêu cầu MG · {renter_requests} yêu cầu khách · {match_reserve} giữ chỗ · {match_submit} gửi căn · {match_chosen} khách chọn
• Hoa hồng: {deals_count} deal · {tiền}
• Công nợ: {debt_brokers} môi giới · {tiền} chưa thanh toán                 | • Công nợ: không có

🏠 Kho
• Thẻ trên /kho: {cards} · tin cũ hơn 14 ngày: {stale}
• Lượt xem /kho: chưa đủ dữ liệu                                             | • Lượt xem /kho: {views}
```
Nguồn từng dòng Vận hành (môi trường `{env}`, dịch vụ = khối `[[service]]` của registry có `env={env}`, `kind != ops`):
- Dịch vụ: `_run(["systemctl", "is-active", unit])` ra `active` (bỏ khoảng trắng) là đang chạy; liệt kê `name` không chạy.
- Tự khởi động lại: tổng `_run(["systemctl", "show", "-p", "NRestarts", "--value", unit])` (systemd chỉ đếm lần tự khởi
  động lại theo `Restart=on-failure`) trừ tổng lần báo trước, lưu ở `<OPS_ALERT_DIR>/report-restarts-{env}.json`.
  Chưa có tệp → "chưa có mốc". Hiệu âm (đếm bị đặt lại khi deploy/khởi động tay) → lấy tổng hiện tại.
- Dòng lỗi: tệp `{var}/{env}/logs/{bot.log,renter_bot.log,webapp.log}`; đếm dòng khớp `error|traceback` (không phân
  biệt hoa thường — cùng luật `staging_check.sh:23`) có giờ trong cửa sổ. Giờ đọc ở đầu dòng `YYYY-MM-DD HH:MM:SS`
  (`db/logsetup.py:23` `%(asctime)s`, giờ máy) so với `_now()` theo giờ máy; dòng không có giờ (dòng traceback) theo giờ
  của dòng có giờ gần nhất phía trên.
- Sao lưu: `{var}/{env}/logs/backup_r2.last_ok` (dòng 1 = ngày VN, `backup_r2.sh:89`), giờ trước = `(now - mtime)//3600`.
  Thử khôi phục: `{var}/{env}/logs/restore_r2.last_ok` (`restore_r2.sh:67`).
- Ổ đĩa: `_disk(var)`, GB = bytes // 2**30; ngưỡng 15 GB = `WARN_FREE_GB` của `disk_guard.sh:14`.
- Sự cố đang mở: kiểm các khoá đã biết bằng `admin_notify._marker(key).exists()` (KHÔNG liệt kê thư mục: khoá có
  `:`, trên Windows thành luồng phụ NTFS, `listdir` không thấy), theo thứ tự và nhãn:
  `bots-down:{env}` → `cả hai bot im`, `web-down:{env}` → `web không phản hồi`, `backup-stale:{env}` → `sao lưu cũ`,
  `disk` → `ổ đĩa đầy`, `unit:truenest-backup.service` → `sao lưu R2 lỗi`,
  `unit:truenest-restore-test.service` → `thử khôi phục lỗi`. Nối bằng `, `.
- Tệp do `ops_report` tự tạo KHÔNG có dấu `:` trong tên: `report-daily-{env}-{YYYY-MM-DD}`,
  `report-weekly-{env}-{YYYY-MM-DD}`, `report-restarts-{env}.json`.
- Tiền: `db.money.format_vnd(x) or "0đ"` (hàm có sẵn, R15).
- AI: `ai_days([hôm qua VN])`. Kinh doanh: `business(now - 86400)`. Kho: `kho_summary(now)`.

### 4.2 Bản tuần (thứ Hai, cửa sổ 7 ngày)
```
📊 Tổng tuần {dd/mm}–{dd/mm/yyyy} (7 ngày tới {HH:MM} giờ VN)

⚙️ Vận hành
(Dịch vụ, Sao lưu R2, Thử khôi phục, Ổ đĩa, Sự cố đang mở — như bản ngày; KHÔNG có dòng khởi động lại / dòng lỗi)

💸 Chi phí AI 7 ngày
• {dd/mm}: {calls} lượt, {cost:.2f} USD[ — chạm trần]        (7 dòng, ngày cũ trước, 7 ngày VN trước hôm nay)
• Cộng: {calls} lượt, {cost:.2f} USD

💼 Kinh doanh 7 ngày
(cùng 5 dòng bản ngày, `business(now - 7*86400)`)

🏠 Kho
(như bản ngày)
```

### 4.3 Radar — để chỗ, mặc định tắt
Không có dòng Radar nào trừ khi `OPS_REPORT_RADAR=1`; khi bật chỉ thêm `📡 Radar: chưa nối (chờ phiên Radar đồng ý)`.
`tgkit/ops_report.py` không đọc tệp, unit hay DB nào của Radar (không có chữ `radar-` / `gap-fwd` trong đường dẫn).

### 4.4 `metrics` (thay `/metrics`, 7 ngày)
```
📊 Số liệu kinh doanh 7 ngày ({env})
(5 dòng Kinh doanh như 4.1, cửa sổ 7 ngày)
  └ {tên}: {tiền} ({deals} deal, quá hạn {d} ngày)          (tối đa 10 môi giới nợ, theo get_metrics_summary)
• Deal cần xác nhận (30 ngày): {n}                          | • Không có deal nào cần xác nhận
• Môi giới vi phạm: {tên} (BAN|mute|{n} strike), …           | • Không có môi giới vi phạm
```

## 5. Bot ops: `/metrics`, `/baocao`, nút `rpt:` (`deploy/vps/ops_bot/ops_bot.py`)

- `Config` thêm `opsreport: list` (= `[f"{bindir}/opsreport"]`, ghi đè được bằng `OPSREPORT_PATH`) và
  `default_env: str` (`OPS_DEFAULT_ENV`, mặc định `prod`; `ops.env.example` đặt `staging` tới khi cắt chuyển prod).
- `cmd_metrics` (chỉ admin): đối số đầu (nếu có) là env, không thì `default_env`. Env không khớp `ENV_RE` hoặc bằng
  `ops` → trả `Môi trường không hợp lệ: {env}` và KHÔNG chạy gì. Chạy `run_cmd(opsreport + [env, "metrics"])`;
  mã 0 → trả nguyên đầu ra; khác 0 → `Không lấy được số liệu ({env}), mã {rc}.` + xuống dòng + đầu ra.
- `cmd_baocao` (chỉ admin): như trên với `[env, "reports", "--page", "0"]`; đầu ra là JSON → trả `text` kèm bàn phím:
  mỗi nút `InlineKeyboardButton(text, callback_data=f"rpt:{env}:{action}:{id}")`, giữ đúng hàng. Không có nút →
  không gửi bàn phím. JSON hỏng / mã khác 0 → `Không lấy được báo cáo ({env}), mã {rc}.`
- `on_report_callback` (chỉ admin; người lạ: không chạy gì, không trả lời): `data` phải khớp
  `^rpt:([a-z][a-z0-9]{0,20}):(pen|dismiss|unpen|page):(\d{1,9})$` và env khác `ops`; sai →
  `q.answer("Nút không hợp lệ.")`, không chạy gì.
  - `page` → `run_cmd(opsreport + [env, "reports", "--page", id])`, `q.answer()`, `edit_message_text(text, reply_markup)`.
  - `pen|dismiss|unpen` → `run_cmd(opsreport + [env, "report-action", action, id])` → JSON `{ok,text}` →
    `q.answer(text, show_alert=not ok)`; rồi làm mới tin bằng `reports --page 0` (`edit_message_text`).
  - Không giữ trạng thái trong RAM: bấm hai lần, bấm tin cũ, bấm sau khi bot khởi động lại đều do CLI/DB quyết.
  - Mọi lệnh gọi qua `run_cmd` của mô-đun (tra tên lúc chạy, ví dụ `await asyncio.to_thread(run_cmd, argv)`); test thay
    `ops_bot.run_cmd`.
- `build_app`: đăng ký `("metrics", cmd_metrics)`, `("baocao", cmd_baocao)`; thêm
  `CallbackQueryHandler(on_report_callback, pattern=r"^rpt:")` TRƯỚC `CallbackQueryHandler(on_callback)` (cái sau
  không có pattern, nếu đứng trước sẽ nuốt mọi nút). `/help` liệt kê `/metrics [env]` và `/baocao [env]`.
- Wrapper `deploy/vps/opsreport` (MỚI, bash, 0755, `install.sh` chép vào `/opt/truenest/bin` cùng vòng với `opsctl`):
  kiểm env `^[a-z][a-z0-9]{0,20}$` và có `/etc/truenest/$env.env` (sai → mã 2), `export TRUENEST_ENV="$env"`,
  `cd /opt/truenest/app/current/$env`, `exec /opt/truenest/venv/bin/python -m tgkit.ops_report --env-file
  /etc/truenest/ops.env --env-file "/etc/truenest/$env.env" --env "$env" "$@"`. Không shell khác, không `eval`.

## 6. Sức khoẻ web trong `admin_notify check`

- `check` thêm `--registry PATH`. Có tham số này → đọc registry (tomllib), lấy `health` của mọi `[[service]]` có
  `kind = "web"` và `env = {env}`; chỉ nhận URL bắt đầu `http://127.0.0.1:` hoặc `http://localhost:` (không gọi ra
  ngoài). Không có `--registry` → hành vi lượt 1 giữ nguyên (không gọi HTTP).
- Chỗ DUY NHẤT gọi HTTP: `_http_status(url, timeout=5) -> int` (urllib, trả mã HTTP; lỗi HTTP 4xx/5xx trả mã;
  hết giờ ném `TimeoutError`/`socket.timeout`; lỗi khác ném `OSError`). Test thay hàm này.
- Đạt = mã 200. Không đạt → tăng bộ đếm `<OPS_ALERT_DIR>/web-fail-{env}.count`; đủ **2 lần liền** (timer 2 phút ≈ 4
  phút; một lần lỗi lúc deploy khởi động lại web không báo) → `incident("web-down:{env}", …)`. Đạt → xoá bộ đếm +
  `resolve("web-down:{env}", …)`.
- Chữ: sự cố `🚨 Web/mini app không phản hồi ({env}) 2 lần kiểm liền (khoảng 4 phút): {lý do}. Xem /status trong bot ops.`
  với lý do `mã HTTP {code}` | `hết giờ chờ 5 giây` | `không kết nối được`; hồi phục
  `✅ Web/mini app đã phản hồi lại ({env}).`
- `/api/health` giữ nguyên (`webapp/server.py:445`, trả `{"ok": true}` không đụng DB) — không sửa `server.py` (tệp của L1).
  Health kiểm sâu hơn (DB mở được) là câu hỏi mở 9.3.
- `truenest-alert-check@.service`: thêm `--registry /etc/truenest/registry.toml` vào `ExecStart`.

## 7. Unit systemd (MỚI)

`truenest-ops-report@.service`:
```
[Unit]
Description=TrueNest morning ops report (%i)
ConditionPathExists=/etc/truenest/%i.env
[Service]
Type=oneshot
User=truenest
Group=truenest
WorkingDirectory=/opt/truenest/app/current/%i
EnvironmentFile=-/etc/truenest/ops.env
EnvironmentFile=/etc/truenest/%i.env
Environment=TRUENEST_ENV=%i OPS_ALERT_DIR=/var/lib/truenest/ops/alerts PYTHONDONTWRITEBYTECODE=1
ExecStart=/opt/truenest/venv/bin/python -m tgkit.ops_report --env %i report --registry /etc/truenest/registry.toml
ReadWritePaths=/var/lib/truenest/ops /var/lib/truenest/%i
ProtectSystem=strict
ProtectHome=yes
TimeoutStartSec=300
```
(`ReadWritePaths` có DB của env vì SQLite cần ghi `-wal`/`-shm` kể cả khi chỉ đọc.)

`truenest-ops-report@.timer`:
```
[Timer]
OnCalendar=*-*-* 08:00:00 Asia/Ho_Chi_Minh
Persistent=true
Unit=truenest-ops-report@%i.service
[Install]
WantedBy=timers.target
```
Múi giờ ghi trong `OnCalendar` (máy chủ có thể không chạy giờ VN; máy Windows chạy giờ Calgary). Không có timer tuần
riêng: bản tuần đi cùng lần chạy 08:00 thứ Hai (mục 3). README: bật bằng
`systemctl enable --now truenest-ops-report@staging.timer` (prod bật lúc cắt chuyển).

## 8. Bill + Premium (ý 4) — kiểm kê và đề xuất chuyển (Lượt 2b, CHƯA viết test)

| Việc | Ở đâu hôm nay (main 32c23c58) | Loại | Đề xuất |
|---|---|---|---|
| Tin "MG xin Premium" (bot) | `account/feat_premium.py:243-250` → `admin_notify.send(via="broker")` | tin đẩy, chỉ dẫn `/approve` | CHUYỂN: tin qua ops kèm nút `Duyệt Premium` |
| Tin "MG xin Premium" (web, outbox) | `broker_clients/feat_match.py:1063` | như trên | CHUYỂN cùng lượt |
| `/approve <id> premium` (+ liệt kê chờ) | `account/feat_premium.py:268-343`: `db.decide_premium_request` / `db.set_tier`, rồi bot môi giới nhắn MG | lệnh kéo + ghi DB + nhắn MG | CHUYỂN: CLI `ops_report premium-list` / `premium-approve ID`; nhắn MG qua outbox kiểu mới do bot môi giới gửi |
| Ảnh bill + nút `pay:confirm/pay:reject` | `account/feat_payment.py:198-235` (`send_photo`, `file_id` của bot môi giới), xử lý `:251-300`, nối `bot.py:1855-1857` | tin đẩy có ảnh + callback | CHUYỂN: CLI tải ảnh qua `getFile` bằng token môi giới rồi bot ops `sendPhoto` lại (file_id không dùng chéo bot); nút `pay:{env}:confirm:{deal}` gọi CLI `bill-confirm` / `bill-reject` |
| Nút `rpt:pen/dismiss/unpen/page` | chỉ có trong tin `/baocao` (`feat_metrics.py:197-223`), xử lý `bot.py:1795-1800`. Outbox `listing_report` (`db/share.py:480-486`) gửi cho MÔI GIỚI, không cho admin | lệnh kéo + callback | ĐÃ CHUYỂN ở 2a (mục 5) |
| `/testtier` | `account/feat_premium.py:359` | đổi gói của chính tài khoản thử trong bot môi giới | GIỮ ở bot môi giới (thử trải nghiệm MG) |
| `/pilotmode` | `account/feat_premium.py:60` | cài đặt | GIỮ (đã có ở Quản trị › Hệ thống); bỏ ở lượt dọn sau |
| `/deallog` | `account/feat_metrics.py:138` | lệnh kéo chỉ đọc | ĐỀ XUẤT chuyển cùng 2b (CLI `deallog`, cùng khuôn `metrics`) |
| `/commission` | `broker_clients/feat_deals.py:78` | lệnh của MG (không phải admin) | GIỮ |

Lỗi đo được cần sửa ở 2b: `pay_confirm_cb` (`feat_payment.py:251-275`) không chống bấm hai lần — `db.mark_deal_paid`
chạy lại và MG nhận hai tin "Đã xác nhận thanh toán". 2b phải trả "đã xử lý" ở lần bấm thứ hai (R11).
2b đụng `account/feat_premium.py`, `account/feat_payment.py`, `broker_clients/feat_match.py` (bộ gửi outbox — R14: thêm
bộ gửi trước khi xếp kiểu mới), `db/brokers.py`, `db/deals.py`, `tgkit/ops_report.py`, `ops_bot.py`. Không cần
`webapp/server.py`. Viết test 2b sau khi 2a gộp.

## 9. Câu hỏi mở (cần Khanh)

1. **Bot môi giới giữ hay bỏ `/metrics`, `/baocao`?** Đề xuất mặc định: lượt này GIỮ NGUYÊN, không đổi một chữ (lùi
   khi bot ops chưa có token — Khanh chưa dán token; test cũ `tests/` của hai lệnh giữ xanh). Bỏ ở lượt dọn sau khi
   Khanh dùng bot ops ≥ 1 tuần trên prod. Hệ quả: một tuần có hai chỗ cùng số; số giống nhau vì cùng
   `get_metrics_summary`.
2. **Môi trường mặc định của `/metrics` khi không gõ env:** đề xuất `OPS_DEFAULT_ENV=staging` tới khi cắt chuyển prod.
3. **Health web kiểm sâu** (mở DB, trả 503 khi DB khoá): cần sửa `webapp/server.py` → xếp sau lượt kho L1.
4. **Báo cáo bản thử:** đề xuất bật timer cho `staging` ngay (số là dữ liệu thử, gắn `[Bản thử] `); Khanh có muốn tắt
   bản thử khi prod chạy không?
5. Dòng "Căn (chưa xoá)" tính cả nháp (`tg_listings.status != 'deleted'`, cùng định nghĩa `/metrics`): đo bản sao DB
   Windows 21/11: 324 = 320 `submitted` + 4 `draft`. Muốn chỉ đếm căn đang đăng thì đổi ở `get_metrics_summary` (ảnh
   hưởng cả `/metrics` bot môi giới).

## 10. Số đo trên bản sao chỉ đọc (DB Windows 21/11, `C:/tmp/opsbot2/broker_bot_ro.db`)

| Số | Giá trị | Nguồn |
|---|---|---|
| ai_calls | 9 dòng, 3 ngày (12/11, 14/11, 18/11), tổng 0,0013 USD | `ai_calls.vn_day/cost_usd` |
| ai_budget_notices | 0 dòng (chưa ngày nào chạm trần) | `ai_budget_notices.kind` |
| reply_ai_calls | 47 dòng 06–07/11, 0,0459 USD — TRƯỚC khi có sổ `ai_calls` (12/11); từ đó `reply_ai` ghi cả `ai_calls` qua `ai_budget.reserve("reply_ai")` (`ai/reply_ai.py:80`) → báo cáo chỉ đọc `ai_calls`, không cộng sổ phụ (tránh đếm hai lần) | |
| /metrics 7 ngày | MG hoạt động 1, mới 0, căn 324, ghép khách 0, deal 0, công nợ 0, vi phạm 1 | `get_metrics_summary` |
| /kho | 30 thẻ, 2 thẻ cũ hơn 14 ngày, `public_stock` 0,8 giây | `public_stock()` |
| Bảng `kho_metrics` | không có | `sqlite_master` |
| listing_reports | 0 dòng | |
DB Windows là dữ liệu thử (5 MG); số thật của bản thử VPS đo ở cổng sau deploy.

## 11. Tệp

Tạo: `db/ops_stats.py`, `tgkit/ops_report.py`, `deploy/vps/opsreport`, `deploy/vps/truenest-ops-report@.service`,
`deploy/vps/truenest-ops-report@.timer`.
Sửa: `tgkit/admin_notify.py` (chỉ `check --registry` + `_http_status`), `deploy/vps/truenest-alert-check@.service`,
`deploy/vps/ops_bot/ops_bot.py`, `deploy/vps/install.sh` (thêm `opsreport` vào vòng chép bin), `deploy/vps/ops.env.example`
(`OPS_DEFAULT_ENV=staging`, `OPS_REPORT_RADAR=0`), `deploy/vps/README.md`, `docs/design/` không đổi (không có màn mới).
KHÔNG đụng: `account/feat_metrics.py`, `bot.py`, `webapp/*` (gồm `server.py`, `api_admin.py`, `kho_public.py`),
`db/public_stock.py`, `db/kho_review.py`, `db/share.py`, `db/core.py`, `ai/ai_budget.py`, `tests/acceptance/opsbot/*`.
Không đụng tệp nào lượt kho L1 đang sửa.

## 12. Cổng kiểm
1. `tests/acceptance/opsbot2/` xanh, mỗi tệp chạy riêng với `BOT_DB_PATH` mới (R3); `tests/acceptance/opsbot/` +
   `deploy/vps/ops_bot/tests/` + `tests/test_bot_health.py` giữ xanh; tầng nhanh.
2. `grep -n "import telegram\|from telegram" db/ops_stats.py tgkit/ops_report.py` → 0 dòng; ops_bot.py vẫn không import
   ứng dụng.
3. Trên VPS bản thử: `sudo -u truenest /opt/truenest/bin/opsreport staging metrics` in số khớp `/metrics` bot môi giới
   cùng lúc (cùng cửa sổ 7 ngày); đo RAM đỉnh của lệnh (`/usr/bin/time -v`) — `truenest-ops.service` có `MemoryMax=200M`
   tính cả tiến trình con; vượt 150 MB thì báo điều phối trước khi nâng.
4. `systemctl list-timers truenest-ops-report@staging.timer` cho lần chạy kế tiếp 08:00 giờ VN; chạy tay
   `systemctl start truenest-ops-report@staging.service` hai lần → một tin (chống lặp).
5. Dừng tay web bản thử 5 phút → một tin `🚨 Web/mini app…`, bật lại → một tin `✅`.

## 13. Chia lượt
- **2a (lượt này, có test):** mục 2–7. Một lượt Codex (khoảng 5 tệp tạo + 6 tệp sửa, không tệp dùng chung lớn).
- **2b (sau 2a, chưa test):** mục 8.

## 14. Test chấp nhận (đo trên main 32c23c58, mỗi tệp chạy riêng, `BOT_DB_PATH` riêng dưới C:/tmp)

| Tệp | Test | Đỏ | Xanh trên main | Lý do đỏ |
|---|---|---|---|---|
| `test_opsbot2_stats.py` (mục 2) | 15 | 15 | 0 | chưa có `db.ops_stats` |
| `test_opsbot2_report.py` (mục 3–4) | 22 | 22 | 0 | chưa có `tgkit.ops_report` |
| `test_opsbot2_cli.py` (mục 3, 4.4) | 6 | 6 | 0 | chưa có `tgkit.ops_report` |
| `test_opsbot2_webhealth.py` (mục 6) | 9 | 8 | 1 | `check` chưa có `--registry` (thoát 2), chưa có `_http_status`; unit chưa truyền `--registry` |
| `test_opsbot2_opsbot.py` (mục 5) | 28 | 27 | 1 | chưa có `cmd_metrics`/`cmd_baocao`/`on_report_callback`/`Config.opsreport`/`default_env` |
| `test_opsbot2_units.py` (mục 5, 7) | 5 | 5 | 0 | chưa có unit/timer/wrapper; install.sh, ops.env.example chưa có mục mới |
| **Cộng** | **85** | **83** | **2** | |

Hai test xanh trên main là test giữ hành vi (đúng ý): `check` không `--registry` thì không gọi HTTP; bot ops vẫn không
import ứng dụng. Dữ liệu mẫu (báo cáo, phạt/gỡ phạt, deal nợ, ai_calls, settings) đã chạy thử trong pytest trên main:
tạo được, `approve_listing_report_penalty` → trạng thái `applied`, `revoke` → `false_count 0`.
