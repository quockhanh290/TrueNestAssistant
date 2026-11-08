# ADMINCFG — kiểm kê cấu hình (07/11/2026)

Cây: `D:\TrueNest\TrueNestADMIN`, nhánh admincfg, từ main `0ab7a90`. Mọi dòng "nơi đọc" đã mở ra xem
(một phần qua bản quét chỉ đọc, các dòng chính đã đối chiếu lại bằng `sed -n`). Giá trị "hiện tại" = mặc
định trong code; máy đang chạy chỉ đặt thêm `REPLY_AI=1`, `R2_PHOTOS_ENABLED=1`, `WEBAPP_URL`,
`ADMIN_TELEGRAM_ID`, `UNLIMITED_TELEGRAM_IDS`, `BOT_DB_PATH`, `TRUENEST_LOG_DIR`, `ANTHROPIC_WORKSPACE_ID`,
`R2_ACCOUNT_ID` (đọc tên biến trong `start-all.ps1` và `.env` của cây chính, không đọc giá trị bí mật).

Cột:
- **Nhóm**: MG = Môi giới, KT = Khách thuê, TG = Tiền & gói, HT = Hệ thống.
- **Loại**: bật-tắt / số / chữ / giờ (HH:MM).
- **Đổi lúc chạy**: "mỗi lần gọi" = code đọc giá trị ở lần gọi hàm, đổi sang `settings.get` là có hiệu lực
  ngay. "lúc import" = giá trị bị đóng băng khi tiến trình nạp module, phải sửa chỗ đọc chứ không chỉ đổi
  nguồn. "lịch job" = nằm trong `run_repeating`/`run_daily` lúc khởi động, đổi cần khởi động lại.
- **Lượt 1**: ✔ = khuyến nghị đưa lên dashboard ngay lượt code đầu; ◻ = để lượt sau (vẫn thiết kế được);
  ✘ = không đưa lên.

Ghi chú quan trọng đã đo:
1. 12 khoá của `config.py` đều được dùng dạng `config.X` (không có `from config import X`), nên đổi
   nguồn đọc sang `settings.get` ở từng chỗ là đủ. Ngoại lệ: `UNLIMITED_TELEGRAM_IDS` tính một lần ở
   `config.py:59` lúc import.
2. `feat_premium.py:18` dựng nhãn giá `TIER_PRICE_K` lúc import: đổi giá Premium mà không sửa chỗ này thì
   bot vẫn in "149k" tới lần khởi động sau.
3. `feat_premium.py:143` và `:212` viết cứng chữ "14 ngày" trong nút và câu trả lời, tách rời
   `PERSONAL_TRIAL_DAYS`. Đổi số ngày thử mà không sửa chữ thì bot nói sai.
4. `PLATFORM_FEE_RATE` hiện là **0,20** (`config.py:67`). Khanh chốt 07/11: deal khách riêng của môi giới không thu phí
   (0%); chỉ deal khách TrueNest trong 90 ngày thu `TRUENEST_FEE_RATE` 30%; đang dùng thử thì miễn; công tắc chỉ áp
   cho deal mới. Vì vậy `PLATFORM_FEE_RATE` thành khoá cũ, chỉ còn để đọc deal cũ, không lên dashboard. Phí 30% thu khách TrueNest (DEAL30)
   **chưa có trong code**: không tìm thấy công tắc hay tỷ lệ nào. Hai khoá mới dưới đây là thiết kế, không phải
   kiểm kê.
5. `MIN_PHOTOS`, `NUDGE_DAYS`, `QUALIFY_APPROVED_COUNT`, `RATE_LIMIT_PER_HOUR` có trong `config.py` nhưng
   **không nơi nào đọc** (grep chỉ ra chính `config.py`). Không đưa lên: công tắc không nối vào đâu là nói dối.
6. Không tìm thấy trong code: "lead RID Free trễ 1 giờ" (quyết định 30/10 chưa code). Không đưa lên.
7. Số 7200 (2 giờ) "căn vừa tạo gần đây" lặp **7 chỗ** trong `feat_intake.py` (1433, 3930, 4012, 4562, 4759,
   4790, 4884). Muốn đưa lên phải gom về một hằng trước.

## 1. Đưa lên dashboard

| # | Khoá | Hiện tại | Nơi đọc | Nhóm | Loại | Đổi lúc chạy | Lượt 1 |
|---|---|---|---|---|---|---|---|
| 1 | `TRUENEST_FEE_ENABLED` (mới, DEAL30) | tắt | chưa có; DEAL30 sẽ đọc `settings.get` | TG | bật-tắt | mỗi lần gọi | ✔ |
| 2 | `TRUENEST_FEE_RATE` (mới, DEAL30) | 0,30 | chưa có | TG | số 0–1 | mỗi lần gọi | ✔ |
| 3 | `PLATFORM_FEE_RATE` phí sàn môi giới (khoá cũ) | 0,20 | db/deals.py:64 (ghi vào nhật ký deal), feat_payment.py:10, :42 | TG | số 0–1 | mỗi lần gọi | ✘ chỉ còn để đọc deal cũ (Khanh 07/11) |
| 4 | `PAYMENT_BANK` | rỗng | db/brokers.py:452-453, feat_payment.py:44, webapp/api_clients_deals.py:824 | TG | chữ | mỗi lần gọi | ✔ |
| 5 | `PAYMENT_MOMO` | rỗng | db/brokers.py:454-455, feat_payment.py:45, webapp/api_clients_deals.py:824 | TG | chữ | mỗi lần gọi | ✔ |
| 6 | `PILOT_MODE` chế độ dùng thử | bảng `pilot_mode` | db/gate.py:68, :105-127, :266 (ẩn phí khi bật) | TG | bật-tắt | mỗi lần gọi (đã ở DB) | ✔ (chuyển vào, giữ bảng cũ) |
| 7 | `PREMIUM_PRICE_VND` | 149 000 | db/brokers.py:184 `TIER_PRICE_VND`; **feat_premium.py:18 lúc import** | TG | số | lúc import (phải sửa :18) | ✔ |
| 8 | `PERSONAL_TRIAL_DAYS` | 14 | db/gate.py:17, :158; chữ cứng feat_premium.py:143, :212 | TG | số | mỗi lần gọi; chữ phải sửa | ✔ |
| 9 | `FREE_SENDS_PER_MONTH` | 10 | db/gate.py:16, :186, :191, :194 | TG | số | mỗi lần gọi | ✔ |
| 10 | `PREMIUM_EXPIRY_NOTICE_DAYS` | 2 | db/premium.py:8 | TG | số | mỗi lần gọi | ◻ |
| 11 | `XBROKER_TRIAL_MATCHES` | 3 | db/trial.py:7 `TRIAL_LIMITS` | TG | số | mỗi lần gọi | ◻ |
| 12 | `REFERRAL_REWARD_DAYS` | 30 | db/referral.py:19-22 | TG | số | mỗi lần gọi | ◻ |
| 13 | `BROADCAST_DAILY_LIMIT` | 3 | db/match.py:710, :712 | MG | số | mỗi lần gọi | ✔ |
| 14 | `BROADCAST_WEEKLY_LIMIT` | 10 | db/match.py:713, :715 | MG | số | mỗi lần gọi | ✔ |
| 15 | `BROADCAST_COOLDOWN_HOURS` | 6 | db/match.py:718, :721 | MG | số | mỗi lần gọi | ✔ |
| 16 | `BROADCAST_MIN_LISTINGS` | 10 (cứng) | db/match.py:694-696 | MG | số | mỗi lần gọi | ◻ |
| 17 | `BROADCAST_EXPIRE_DAYS` | 7 | db/match.py:628, :634 (tham số mặc định) | MG | số | **mặc định tham số = lúc import**, phải đọc trong thân hàm | ◻ |
| 18 | `MAX_RESPONDERS` | 3 | db/match.py:631; db/renter_owner.py:57 | MG | số | mỗi lần gọi | ◻ |
| 19 | `TRANSLATION_ENABLED` dịch AI | bật | translate.py:258, :305, :337 | HT | bật-tắt | mỗi lần gọi | ✔ |
| 20 | `LISTING_AI` AI đọc bài | bật | feat_intake.py:1509, :2047; listing_ai.py:66 | HT | bật-tắt | mỗi lần gọi | ✔ |
| 21 | `REPLY_AI` AI hiểu câu trả lời ngắn | bật (máy chạy đặt 1; mặc định tắt) | reply_ai.py:28 | HT | bật-tắt | mỗi lần gọi | ✔ |
| 22 | `REPLY_AI_DAILY_CAP` | 30 | db/listing_supplements.py:232 | HT | số | mỗi lần gọi | ✔ |
| 23 | `REPLY_AI_GLOBAL_DAILY_CAP` | 1 500 | db/listing_supplements.py:236 | HT | số | mỗi lần gọi | ✔ |
| 24 | `LISTING_RATE_FREE_PER_HOUR` | 10 | config.py:17-20 → db/listing_rules.py:595 | MG | số | mỗi lần gọi | ✔ |
| 25 | `LISTING_RATE_PREMIUM_PER_HOUR` | 30 | như trên | MG | số | mỗi lần gọi | ✔ |
| 26 | `LISTING_CAP` trần tin đang đăng | 300 | db/brokers.py:187 → db/listing_rules.py:682 | MG | số | mỗi lần gọi | ◻ |
| 27 | `MAX_PHOTOS` ảnh mỗi tin | 20 | photo_rules.py:8 → **db/listing_dupupdate.py:8 `from … import`** | MG | số | lúc import (phải sửa chỗ nhập) | ◻ |
| 28 | `SEND_MAX_LISTINGS` căn mỗi lần gửi khách | 5 | db/send_rules.py:10; feat_sendclient.py:256, :327, :330 | MG | số | mỗi lần gọi | ✔ |
| 29 | `REFRESH_AFTER_DAYS` nhắc làm mới tin | 14 | db/today.py:15; **feat_stale.py:40 gán lúc import**; webapp/api.py:1603 | MG | số | lúc import ở feat_stale | ◻ |
| 30 | `STALE_AFTER_DAYS` tin coi là cũ | 60 | db/matching.py:36 | MG | số | mỗi lần gọi | ◻ |
| 31 | `FOLLOWUP_QUIET_DAYS` | 3 | db/today.py:14 | MG | số | mỗi lần gọi | ◻ |
| 32 | `REMIND_DAILY_CAP` nhắc/ngày/môi giới | 3 | db/remind_budget.py:8, :26 | MG | số | mỗi lần gọi | ✔ |
| 33 | `LATE_PHOTO_AUTO_MINUTES` | 10 | db/paste_drafts.py:18 | MG | số | mỗi lần gọi | ◻ |
| 34 | `PHOTO_COLLECT_SECONDS` gom ảnh | 5 | utils.py:424 → **from-import ở bot.py:72, feat_clients.py:28, feat_deals.py:33** | MG | số | lúc import | ✘ (đụng luồng nhận tin, xương sống) |
| 35 | `RECENT_LISTING_MINUTES` "căn vừa tạo" | 120 | feat_intake.py 7 chỗ (ghi chú 7) | MG | số | mỗi lần gọi, nhưng 7 literal | ✘ tới khi gom |
| 36 | `MATCH_INVENTORY_MIN` | 40 | db/match.py:1105, :1231 | MG | số | mỗi lần gọi | ◻ |
| 37 | `PROPOSE_TIMEOUT_MINUTES` giữ chỗ nộp căn | 60 | db/match.py:886 (tham số mặc định), :1103 | MG | số | lúc import (mặc định tham số) | ◻ |
| 38 | `RENTER_QUIET_START` | 22:00 | renter_notify.py:19-22 (`quiet_until`); db/renter.py:584 (nhắc MG, cùng khung) | KT | giờ | mỗi lần gọi | ✔ |
| 39 | `RENTER_QUIET_END` | 07:00 | như trên | KT | giờ | mỗi lần gọi | ✔ |
| 40 | `RENTER_FIRST_NOTICE_MINUTES` tin đầu sau | 15 | renter_notify.py:194 (`+ 900`) | KT | số | mỗi lần gọi | ✔ |
| 41 | `RENTER_NOTICE_GAP_MINUTES` 1 tin / 3 giờ | 180 | renter_notify.py:195 (`+ 10800`) | KT | số | mỗi lần gọi | ✔ |
| 42 | `RENTER_NO_OFFER_INVITE_MINUTES` mời xem kho | 120 | renter_notify.py:177 (`+ 7200`) | KT | số | mỗi lần gọi | ✔ |
| 43 | `RENTER_REQUEST_DAYS` hạn yêu cầu | 7 | db/renter.py:355 | KT | số | mỗi lần gọi | ✔ |
| 44 | `RENTER_REQUESTS_PER_WEEK` | 3 | db/renter.py:368, :758; renter_rules.py:200 | KT | số | mỗi lần gọi (3 chỗ) | ✔ |
| 45 | `RENTER_EDITS_MAX` lần sửa yêu cầu | 3 | renter_rules.py:435, :437 | KT | số | mỗi lần gọi | ✔ |
| 46 | `LEAD_BROKERS_PER_ROUND` trần môi giới mời | 5 | db/lead_priority.py:13, :117; db/renter_owner.py:64-65 | KT | số | mỗi lần gọi | ✔ |
| 47 | `LEAD_PRIORITY_MIN_QUALITY` | 50 | db/lead_priority.py:11, :75, :239 | KT | số | mỗi lần gọi | ✔ |
| 48 | `LEAD_PRIORITY_WINDOW_MINUTES` | 30 | db/lead_priority.py:12, :135, :163, :204 | KT | số | mỗi lần gọi | ✔ |
| 49 | `VIEWING_MIN_NOTICE_HOURS` đặt lịch trước | 4 | renter_schedule.py:18, :41, :198, :348 | KT | số | mỗi lần gọi | ◻ |
| 50 | `PREP_EVENING_TIME` tin tối trước | 20:00 | renter_prep.py:37 | KT | giờ | mỗi lần gọi | ◻ |
| 51 | `PREP_BEFORE_MINUTES` tin trước buổi xem | 30 | renter_notify.py:124 (`- 1800`) | KT | số | mỗi lần gọi | ◻ |
| 52 | `DEBRIEF_AUTO_CLOSE_SECONDS` (S9ONE) | 120 | renter_debrief.py:301 | KT | số | mỗi lần gọi | ◻ |
| 53 | `DEBRIEF_AFTER_MINUTES` hỏi sau giờ xem | 60 | renter_debrief.py:69, :154, :287, :331 (4 literal 3600) | KT | số | mỗi lần gọi | ◻ |
| 54 | `DEBRIEF_PARTIAL_MINUTES` / nhắc lại | 120 | renter_debrief.py:143, :303 | KT | số | mỗi lần gọi | ◻ |
| 55 | `RENTER_KEPT_DAYS` danh sách giữ lại | 30 | renter_kept.py:18; renter_hub.py:35 | KT | số | mỗi lần gọi | ◻ |
| 56 | `RENTER_STOCK_QUALITY_MIN` | 50 | renter_stock.py:23 | KT | số | mỗi lần gọi | ◻ |
| 57 | `RENTER_BUDGET_MIN` / `_MAX` | 1 tr / 200 tr | client_request.py:14-15 | KT | số | mỗi lần gọi | ◻ |
| 58 | `SHARE_TTL_DAYS` hạn link /s/ | 30 | db/share.py:18 | MG | số | mỗi lần gọi | ◻ |

Đếm: **58 dòng đưa lên được** (2 khoá DEAL30 là mới), trong đó **31 dòng ✔ lượt đầu**, 24 dòng ◻ lượt sau,
3 dòng ✘ (phí sàn cũ, gom ảnh, "căn vừa tạo").

## 2. Giữ ở .env (không lên dashboard, API không đọc/ghi được)

| Khoá | Nơi đọc | Lý do |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` / `BOT_TOKEN` | config.py:4; webapp/server.py:77-78; webapp/api.py:1056 | bí mật |
| `RENTER_BOT_TOKEN` | webapp/server.py:79 | bí mật |
| `ANTHROPIC_API_KEY` | translate.py:157, listing_ai.py:68, reply_ai.py:55, demand_ai.py:86, feat_renter.py:323, db/listing_supplements.py:229 | bí mật |
| `ANTHROPIC_WORKSPACE_ID` | translate.py:177, listing_ai.py:82, reply_ai.py:75, demand_ai.py:116 | định danh tài khoản trả tiền |
| `R2_ACCOUNT_ID`, `R2_TOKEN_FILE`, `R2_BUCKET`, `R2_PUBLIC_BASE` | photos.py:31-36, :203-256 | bí mật / hạ tầng |
| `R2_PHOTOS_ENABLED` | photos.py:42 **lúc import** | hạ tầng, đổi cần restart |
| `ADMIN_TELEGRAM_ID` | config.py:46 | chính là khoá quyền của trang này; đổi qua trang = tự mở cửa |
| `UNLIMITED_TELEGRAM_IDS` | config.py:52-59 lúc import; db/gate.py:24 | ID người dùng, quyền |
| `BROKER_GROUP_ID`, `BOARD_CHANNEL_ID` | config.py:37-38 | ID chat |
| `BOT_DB_PATH` | config.py:11; photo_store.py:24; translate.py:308, :351, :418 | đường dẫn DB |
| `MARKET_CELLS_PATH`, `PHOTO_DIR`, `TRUENEST_LOG_DIR` | market_cells.py:371; photos.py:416; db/logsetup.py:53 | đường dẫn |
| `BOT_LOCK_PORT`, `WEBAPP_PORT`, `WEBAPP_HOST`, `WEBAPP_URL` | bot.py:1806; webapp/server.py:73-74; config.py:76-77 | hạ tầng, đọc lúc khởi động |
| `WEBAPP_DEV` | webapp/server.py:80 | bật demo bỏ qua xác thực: không bao giờ bật từ giao diện |
| `INIT_DATA_MAX_AGE` | webapp/server.py:81 lúc import | luật xác thực |
| `BOT_USERNAME` | config.py:8; webapp/api_clients_deals.py:86 | định danh bot |

**16 dòng giữ ở .env** (gom theo nhóm như bảng; tính riêng từng biến là 25 biến).

## 3. Không đưa lên (hằng kỹ thuật, không phải chính sách)

Lịch job (bot.py:125-146, feat_renter.py:664, graceful_stop.py:27): toàn số viết thẳng, đổi cần restart.
`MAX_CONCURRENT_UPDATES`/`IO_THREADS` (concurrency.py:16, :21, lúc khởi động), giới hạn gửi Telegram
(tg_rate_limit.py:26-28), `MAX_TOKENS`/`TIMEOUT` của REPLY_AI (reply_ai.py:18-19), giới hạn ảnh byte/cạnh
(photos.py:45-46), TTL album/video/ảnh (feat_intake.py:133, :136, :1863, :4292; renter_offers.py:26;
photo_store.py:15), chống refresh giả (db/refresh.py:24-56), chống spam (db/spam.py:8, :11), giới hạn
danh sách API (webapp/api.py:1347, :1507; webapp/api_posts.py:17; db/listing_rules.py:568, :571), giới hạn
tốc độ link share (webapp/share.py:77-79), bản đồ (map_service.py:12-13), sao lưu (feat_backup.py:11),
`PLATFORM_BROKER_ID` (db/renter.py:17), `TIER_ORDER` (db/brokers.py:178), hạn gói test 365 ngày
(db/brokers.py:238). Chưa liệt kê từng dòng hằng số nhỏ trong thân hàm ngoài các mục trên: có thể còn sót.
