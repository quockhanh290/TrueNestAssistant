# ADMINCFG — đặc tả (07/11/2026)

Khanh duyệt 07/11: trang `/v2/admin` trong mini app, chỉ `ADMIN_TELEGRAM_ID` mở được, quyền kiểm ở máy chủ.
Giá trị cấu hình lưu bảng cài đặt trong DB; bot + web đọc mới không cần restart; `.env` chỉ còn làm mặc định.
Mỗi lần đổi ghi nhật ký (ai, lúc nào, cũ → mới). Lối vào: một dòng trong Cài đặt, chỉ admin thấy.

Kiểm kê: `.coord/admincfg/inventory.md`. Mẫu: `UI/mock-admin-2026-11-07/admin.html`. Test chấp nhận:
`tests/acceptance/admincfg/` (tệp chấp nhận: người code không sửa, không skip, không xfail).

## 1. Bảng (thêm vào `schema.py`, tạo bằng `CREATE TABLE IF NOT EXISTS`)

```sql
CREATE TABLE IF NOT EXISTS settings (
    key         TEXT PRIMARY KEY,       -- tên khoá đăng ký trong db/settings.py (trùng tên biến .env nếu có)
    value       TEXT NOT NULL,          -- JSON: 5, 0.3, true, "22:00", "Vietcombank 0123..."
    updated_at  REAL NOT NULL,
    updated_by  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS settings_audit (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    key         TEXT NOT NULL,
    old_value   TEXT,                   -- JSON của giá trị ĐANG CÓ HIỆU LỰC trước khi đổi (kể cả khi lấy từ .env/mặc định)
    new_value   TEXT,                   -- JSON; NULL = "về mặc định" (xoá dòng settings)
    old_source  TEXT NOT NULL,          -- 'db' | 'env' | 'code'
    actor_id    INTEGER NOT NULL,
    source      TEXT NOT NULL,          -- 'webapp' | 'bot' | 'script'
    at          REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_settings_audit_at ON settings_audit(at);
```

Không có cột nào cho khoá bí mật; bảng chỉ nhận khoá có trong sổ đăng ký (mục 2.1).

## 2. Module `db/settings.py`

Tên công khai đã báo cho DEAL30, **phải giữ**: `get(key, path=None)` và `set(key, value, actor, source="webapp", path=None)`.

### 2.1 Sổ đăng ký
`REGISTRY: dict[str, Spec]`, mỗi `Spec` có: `type` (`bool|int|float|text|time`), `default` (giá trị mã),
`min`/`max` (số, gồm cả hai đầu), `max_len` (chữ, mặc định 200), `group` (`broker|renter|money|system`),
`label_vi`, `help_vi`, `unit_vi` (ví dụ "lượt/ngày", "%"), `money` (True = giao diện hỏi lại trước khi lưu),
`storage` (`"settings"` mặc định; `"pilot_mode"` cho `PILOT_MODE`).
Lượt code đầu đăng ký đúng các dòng ✔ của kiểm kê (31 khoá), với khoảng:

| Khoá | Kiểu | Mặc định | Khoảng |
|---|---|---|---|
| TRUENEST_FEE_ENABLED | bool | False | — |
| TRUENEST_FEE_RATE | float | 0.30 | 0 – 0.5 |
| PAYMENT_BANK, PAYMENT_MOMO | text | "" | ≤ 200 ký tự |
| PILOT_MODE | bool (storage pilot_mode) | bảng cũ | — |
| PREMIUM_PRICE_VND | int | 149000 | 10 000 – 5 000 000 |
| PERSONAL_TRIAL_DAYS | int | 14 | 0 – 90 |
| FREE_SENDS_PER_MONTH | int | 10 | 0 – 1000 |
| BROADCAST_DAILY_LIMIT / WEEKLY / COOLDOWN_HOURS | int | 3 / 10 / 6 | 0–100 / 0–500 / 0–168 |
| TRANSLATION_ENABLED, LISTING_AI, REPLY_AI | bool | True / True / False | — |
| REPLY_AI_DAILY_CAP / REPLY_AI_GLOBAL_DAILY_CAP | int | 30 / 1500 | 0–1000 / 0–100000 |
| LISTING_RATE_FREE_PER_HOUR / _PREMIUM_ | int | 10 / 30 | 1 – 500 |
| SEND_MAX_LISTINGS | int | 5 | 1 – 20 |
| REMIND_DAILY_CAP | int | 3 | 0 – 20 |
| RENTER_QUIET_START / RENTER_QUIET_END | time | "22:00" / "07:00" | HH:MM 00:00–23:59 |
| RENTER_FIRST_NOTICE_MINUTES / NOTICE_GAP / NO_OFFER_INVITE | int | 15 / 180 / 120 | 0–1440 / 10–1440 / 10–10080 |
| RENTER_REQUEST_DAYS / REQUESTS_PER_WEEK / EDITS_MAX | int | 7 / 3 / 3 | 1–60 / 1–20 / 0–20 |
| LEAD_BROKERS_PER_ROUND / PRIORITY_MIN_QUALITY / PRIORITY_WINDOW_MINUTES | int | 5 / 50 / 30 | 1–20 / 0–100 / 0–240 |

`SECRET_KEYS` = mọi khoá ở mục 2 của kiểm kê (token, khoá API, ID chat, ADMIN/UNLIMITED ID, đường dẫn, cổng,
`WEBAPP_DEV`, `INIT_DATA_MAX_AGE`, `BOT_USERNAME`) **và `PLATFORM_FEE_RATE`** (khoá cũ, chỉ để đọc deal cũ — Khanh 07/11;
API trả `not_editable`). Không bao giờ nằm trong `REGISTRY`.

Luật phí (Khanh chốt 07/11, DEAL30 làm): deal khách riêng của môi giới 0%; deal khách TrueNest trong 90 ngày thu
`TRUENEST_FEE_RATE` khi `TRUENEST_FEE_ENABLED`; đang dùng thử thì miễn; đổi công tắc/tỷ lệ chỉ áp cho deal mới.
DEAL30 dùng đúng tên/kiểu: `TRUENEST_FEE_ENABLED` (bool), `TRUENEST_FEE_RATE` (float), `PAYMENT_BANK`, `PAYMENT_MOMO` (text).

### 2.2 Đọc: `get(key, path=None)`
1. Khoá trong `SECRET_KEYS` → `SettingError("not_editable")`. Khoá không đăng ký → `SettingError("unknown_key")`.
2. `storage == "pilot_mode"` → `gate.pilot_mode_status(path)["enabled"]` (bảng cũ vẫn là nguồn thật).
3. Có dòng `settings` hợp lệ → giá trị đó (`source="db"`). Dòng hỏng (JSON sai, sai kiểu, ngoài khoảng) → ghi
   log cảnh báo một lần và rơi xuống bước 4, không ném lỗi vào luồng bot.
4. Biến môi trường cùng tên có và parse được → giá trị đó (`source="env"`; bool nhận "1"/"0"/"true"/"false").
   Đọc `os.environ` ở mỗi lần làm mới bộ đệm, không đóng băng lúc import.
5. Còn lại → `Spec.default` (`source="code"`).

`describe(path=None)` trả danh sách `{key, value, source, default, type, min, max, group, label_vi, help_vi,
unit_vi, money}` cho mọi khoá đăng ký (dùng cho API). `history(limit=50, key=None, path=None)` trả các dòng
nhật ký mới nhất trước, mỗi dòng `{id, key, old_value, new_value, old_source, actor_id, source, at}`,
`old_value`/`new_value` đã giải JSON.

### 2.3 Bộ đệm: **đệm ngắn 2 giây theo tiến trình**, chọn thay vì đọc thẳng
- Đo trên máy này: mở SQLite + đọc bảng 60 dòng = **~1,3 ms/lần**; tra dict = 0,07 µs. Bot khách thuê có
  `send_tick` chạy mỗi 1 giây và `quiet_until` gọi theo từng tin, `translate` gọi theo từng căn: đọc thẳng
  nhân 1,3 ms cho mỗi lần gọi, trong khi thứ được đọc gần như không bao giờ đổi.
- Bot và webapp là hai tiến trình: không có kênh báo đổi, nên đệm có hạn là cách đơn giản nhất chắc đúng.
- Luật: `CACHE_SECONDS = 2.0`; bộ đệm theo đường dẫn DB (`path or config.DB_PATH`), giữ trọn bảng + ảnh
  chụp env; hết hạn khi `_clock() - loaded_at >= CACHE_SECONDS`, `_clock = time.monotonic` (test thay được).
- `set`/`reset` trong cùng tiến trình xoá bộ đệm của đường dẫn đó → thấy ngay. Tiến trình kia thấy trong
  ≤ 2 giây. Trang admin ghi câu "Bot dùng giá trị mới trong vòng vài giây".
- `PILOT_MODE` không qua bộ đệm (giữ nguyên hành vi đọc bảng cũ mỗi lần gọi).

### 2.4 Ghi: `set(key, value, actor, source="webapp", path=None)` và `reset(key, actor, source, path)`
- `actor` phải bằng `config.ADMIN_TELEGRAM_ID` (khác 0), nếu không → `SettingError("not_admin")`. Kiểm ở tầng
  DB như `gate.set_pilot_mode` đang làm, để lệnh bot hay script cũng không vượt được.
- Kiểm kiểu nghiêm: bool chỉ nhận `True/False` (không nhận "1", "yes", 1); int nhận số nguyên, không nhận bool,
  không nhận chuỗi "5", nhận `5.0`; float nhận int/float, không nhận bool; time nhận đúng `^([01]\d|2[0-3]):[0-5]\d$`;
  text nhận chuỗi đã `strip()`, ≤ `max_len`. Sai kiểu (kể cả số có phần lẻ như 2.5 cho khoá int) →
  `SettingError("bad_type")`; ngoài khoảng hoặc chữ dài quá `max_len` → `SettingError("out_of_range")`. Lỗi không ghi gì (kể cả nhật ký).
- Cùng giá trị đang có hiệu lực → trả `{"changed": False}`, không ghi nhật ký.
- Ghi `settings` + `settings_audit` trong **một** giao dịch. `old_value` = giá trị đang có hiệu lực (kể cả từ
  env/mặc định) + `old_source`.
- `PILOT_MODE`: gọi `gate.set_pilot_mode(actor, value)` (giữ bảng `pilot_mode`, `pilot_mode_audit`, miễn phí deal,
  vòng thử) rồi ghi một dòng `settings_audit`. Ngược lại, `gate.set_pilot_mode` (lệnh `/pilotmode`, route cũ) cũng
  ghi dòng `settings_audit` key `PILOT_MODE` — nhật ký đủ dù đổi từ đâu, không ghi hai lần cho một lần đổi.
- Trả `{"key", "old", "new", "changed": True, "source": "db"}`.
- `reset`: xoá dòng `settings`, nhật ký `new_value = NULL`; giá trị quay về env/mặc định.
- `SettingError(code, key)` có `.code`, `.key`, `.text_vi`.

## 3. API (module mới `webapp/api_admin.py`; route trong `webapp/server.py`)

| Route | Kết quả |
|---|---|
| `GET /api/admin/settings` | 200 `{"groups":[{"id","label_vi","items":[describe…]}], "audit":[history(20)], "cache_seconds":2}` |
| `PUT /api/admin/settings` body `{"key","value"}` hoặc `{"key","reset":true}` | 200 `{"key","old","new","changed"}` |

- Xác thực như mọi route: `initData` qua `X-Telegram-Init-Data`, máy chủ kiểm chữ ký + `auth_date` (đã có ở
  `Handler._auth`). Thiếu/sai → 401 (đã có). Người dùng hợp lệ mà không phải `config.ADMIN_TELEGRAM_ID` →
  **403** `{"error":"not_admin"}` cho cả GET và PUT, không lộ danh sách khoá. Không có đường demo vào trang này.
- Lỗi PUT → 400 `{"error": code, "key", "error_vi"}` với `code ∈ unknown_key | not_editable | bad_type |
  out_of_range | bad_request` (body không phải object / thiếu key).
- Hàm: `api_admin.get_settings_api(broker_id)` và `api_admin.put_setting_api(broker_id, body)` trả `(data, status)`.
- Không trả khoá bí mật, không trả giá trị env của khoá bí mật dưới bất kỳ tên nào.
- `GET /api/profile` giữ `is_admin` và `pilot_mode_enabled` như cũ.

## 4. Hai công tắc cũ — giữ tương thích
- `PUT /api/admin/pilot-mode` và lệnh `/pilotmode`: giữ nguyên route, câu trả lời, bước xác nhận khi tắt; bên dưới
  vẫn là `gate.set_pilot_mode`, nay ghi thêm dòng nhật ký (mục 2.4). `GET /api/admin/settings` thấy giá trị mới ngay.
- `PUT /api/admin/test-tier` và `/testtier`: gói test là của **một người** (cột `brokers.tier`), không phải cấu
  hình chung, nên **không** vào bảng `settings`. Trang admin hiện nó ở nhóm Tiền & gói như một dòng mở bảng chọn
  cũ (`API.setTestTier`).
- Khối "Quản trị" trong Cài đặt (`pages-more.js:475`) thay bằng một dòng `Cấu hình hệ thống ›` → `/admin`; dòng
  "Gói test" và "Chế độ dùng thử" chuyển vào trang admin.

## 5. Thay chỗ đọc (lượt đầu, chỉ các khoá ✔)

| Khoá | Chỗ sửa |
|---|---|
| BROADCAST_* | db/match.py:710-721 `config.X` → `settings.get("X")` |
| TRANSLATION_ENABLED | translate.py:258, :305, :337 |
| LISTING_AI | feat_intake.py:1509, :2047; listing_ai.py:66 |
| REPLY_AI | reply_ai.py:28 |
| REPLY_AI_*_CAP | db/listing_supplements.py:232, :236 |
| PLATFORM_FEE_RATE | **không đổi**: vẫn đọc `config` cho deal cũ; deal mới tính phí theo DEAL30 |
| PAYMENT_BANK / MOMO | db/brokers.py:452-455; feat_payment.py:44-45; webapp/api_clients_deals.py:824 |
| PREMIUM_PRICE_VND | db/brokers.py:184 thành hàm `tier_price_vnd(tier)`; **feat_premium.py:18 bỏ hằng lúc import**, dựng nhãn lúc gọi |
| PERSONAL_TRIAL_DAYS | db/gate.py:158; chữ "14 ngày" ở feat_premium.py:143, :212 lấy từ cài đặt |
| FREE_SENDS_PER_MONTH | db/gate.py:186, :191, :194 |
| LISTING_RATE_* | db/listing_rules.py:595 |
| SEND_MAX_LISTINGS | db/send_rules.py + feat_sendclient.py:256, :327, :330 qua một hàm `send_rules.max_listings()` |
| REMIND_DAILY_CAP | db/remind_budget.py:26 |
| RENTER_QUIET_* | renter_notify.py:19-22 và db/renter.py:584 (cùng một hàm, hai chỗ đang viết riêng) |
| RENTER_*_MINUTES | renter_notify.py:177, :194, :195 |
| RENTER_REQUEST_DAYS / PER_WEEK / EDITS_MAX | db/renter.py:355, :368, :758; renter_rules.py:200, :435, :437 |
| LEAD_* | db/lead_priority.py:75, :117, :135, :163, :204, :239; db/renter_owner.py:64-65 |

Hằng cũ ở cấp module giữ tên làm mặc định trong `REGISTRY` để test cũ còn chạy; chỗ nào test cũ vá hằng
(monkeypatch `config.BROADCAST_DAILY_LIMIT`…) thì `settings.get` phải tôn trọng: **giá trị `config.X` khác mặc định
của Spec được coi như env** (bước 4) — để không làm đỏ test cũ. Ghi rõ trong code.
Bot = mini app: mọi luật đọc từ một hàm dùng chung, không đọc riêng ở bot và ở web.

## 6. Trang `/v2/admin` (mẫu `UI/mock-admin-2026-11-07/admin.html`, chờ Khanh duyệt)
- Tệp mới `webapp/static/v2/pages-admin.js` (`App.route('/admin', 'Cấu hình', …)`), thêm `<script>` vào
  `index.html`. Gọi API chỉ qua `api2.js`: thêm `API.adminSettings()` và `API.putAdminSetting(key, value)` /
  `API.resetAdminSetting(key)`. Không `fetch` ở tệp trang, không mã hex ngoài `tokens.css`, không đọc
  `window.Telegram`/`location`.
- **router.js**: chỉ thêm mã `startapp` `admin` → `/admin` vào bản đồ ở router.js:393. **Phiên KBBAR đang sửa
  router.js: phần này làm sau khi KBBAR merge**; trước đó trang vẫn mở được qua dòng trong Cài đặt vì route đăng ký
  ở `pages-admin.js`.
- Khung BotFather: danh sách gom nhóm bo góc theo 4 nhóm (Môi giới, Khách thuê, Tiền & gói, Hệ thống), mỗi dòng
  icon nét đơn sắc + nhãn tiếng Việt + giá trị bên phải + `›`. Giá trị đã đổi khỏi mặc định (nguồn DB) có chữ nhỏ
  "đã đổi" màu nhấn dưới giá trị; giá trị mặc định không ghi gì. Đầu trang một ô tóm tắt: "Đổi lần cuối: <khoá> · <giờ VN> · <người>".
- Chạm dòng → bottom sheet: nhãn, câu giải thích, ô nhập theo kiểu (bật-tắt = hai nút chọn; số = ô số
  `inputmode="decimal"` kèm đơn vị và khoảng "từ 0 đến 50"; giờ = `type="time"`; chữ = ô chữ), dòng "Mặc định: …",
  nút "Lưu" (một hành động chính) và nút chữ "Về mặc định". Kiểm khoảng ở client chỉ để báo sớm; máy chủ là nơi quyết.
- Khoá `money` (phí, giá Premium, ngân hàng, MoMo, chế độ dùng thử): trước khi PUT gọi `PF.confirm` (showConfirm)
  "Đổi Phí TrueNest từ 30% thành 25%? Áp dụng cho deal ghi từ bây giờ."
- Sau khi lưu: `notificationOccurred('success')`, dòng cập nhật, toast "Đã lưu. Bot dùng giá trị mới trong vài giây."
  Lỗi 400 → hiện `error_vi` dưới ô nhập, rung lỗi.
- Nhóm cuối "Nhật ký": 3 thay đổi gần nhất (khoá · cũ → mới · giờ), dòng "Xem tất cả ›" mở sheet 20 dòng.
- Bốn trạng thái: đang tải (khung xương 4 nhóm), rỗng ("Chưa có cài đặt nào được đăng ký" — chỉ xảy ra khi máy chủ
  trả danh sách rỗng), lỗi mạng (khối lỗi + "Thử lại"), 401 (màn hết phiên chung). 403 → khối "Trang này chỉ dành
  cho quản trị", không có nút sửa.
- Không nút đáy (trang danh sách tra cứu); nút "Lưu" nằm trong sheet.
- Bản đồ trang `docs/design/`: thêm Cài đặt → Cấu hình hệ thống (1 chạm từ Cài đặt, 2 chạm từ trang chính).

## 7. Danh sách tệp sẽ sửa (lượt code)
Mới: `db/settings.py`, `webapp/api_admin.py`, `webapp/static/v2/pages-admin.js`.
Sửa: `schema.py`, `db/__init__.py` (xuất `settings`), `db/gate.py`, `db/match.py`, `db/deals.py`, `db/brokers.py`,
`db/listing_rules.py`, `db/send_rules.py`, `db/remind_budget.py`, `db/renter.py`, `db/lead_priority.py`,
`db/renter_owner.py`, `db/listing_supplements.py`, `translate.py`, `listing_ai.py`, `reply_ai.py`, `feat_intake.py`
(2 dòng LISTING_AI), `feat_payment.py`, `feat_premium.py`, `feat_sendclient.py`, `renter_notify.py`, `renter_rules.py`,
`webapp/server.py` (2 route), `webapp/api_clients_deals.py` (:824), `webapp/static/v2/api2.js`,
`webapp/static/v2/pages-more.js` (khối Quản trị), `webapp/static/v2/index.html`, `docs/design/` (bản đồ trang).
Sau KBBAR: `webapp/static/v2/router.js` (một mục bản đồ startapp).
Không đụng: `config.py` (vẫn là nơi đọc `.env`), `bot.py`, lịch job.

## 8. Cổng kiểm
- `python -m pytest tests/acceptance/admincfg -q` xanh hết; mỗi tệp tự đặt DB tạm (`conftest.py`).
- Đột biến (monkeypatch trong tiến trình): bỏ kiểm admin ở PUT → test 403 đỏ; `CACHE_SECONDS = 3600` → test
  hai tiến trình đỏ; bỏ ghi nhật ký → test nhật ký đỏ; đưa `ANTHROPIC_API_KEY` vào `REGISTRY` → test bí mật đỏ;
  `db/match.py` đọc lại `config.BROADCAST_DAILY_LIMIT` → test hành vi đỏ.
- Bộ test liên quan cũ: `tests/acceptance/*pilot*`, test phí/thanh toán, test broadcast, test dịch.
- Cổng giao diện của CLAUDE.md: ảnh 390px sáng/tối cả bốn trạng thái + sheet sửa + 403; grep hex/fetch/window.Telegram.

## 9. Câu hỏi cho Khanh
1. **Hạn 90 ngày của khách TrueNest có đưa lên dashboard không?** Khuyến nghị: có, khoá mới
   `TRUENEST_FEE_WINDOW_DAYS` (số, 30–365, mặc định 90), đọc ở cùng hàm tính phí của DEAL30; chưa đăng ký trong lượt này.
2. **Đổi giá Premium áp cho ai?** Khuyến nghị: chỉ lượt mua/gia hạn mới; người đang có Premium giữ hạn đã trả;
   trang ghi rõ câu đó cạnh ô giá.
3. **Trần an toàn cho phí và giá** (máy chủ từ chối ngoài khoảng): khuyến nghị phí 0–50%, giá Premium
   10 000 – 5 000 000 ₫, giới hạn broadcast 0–100/ngày. Muốn khoảng khác thì nói số.
4. **Chế độ dùng thử và Gói test chuyển hẳn vào trang admin** (Cài đặt chỉ còn một dòng "Cấu hình hệ thống")?
   Khuyến nghị: có — một chỗ cho mọi công tắc admin; lệnh bot `/pilotmode`, `/testtier` vẫn giữ.

## 10. Trạng thái test chấp nhận trên code hiện tại (đo 07/11, main 0ab7a90)
`BOT_DB_PATH=<tạm> LISTING_AI=0 python -m pytest tests/acceptance/admincfg -q` → **59 đỏ, 3 xanh** (15 giây).
- 39 đỏ: `db.settings chưa có` (store, behavior, một phần pilot).
- 20 đỏ: route `/api/admin/settings` chưa có (19 ca máy chủ trả 404 thay vì 403/200/400; 1 ca route chưa khai báo).
- 3 xanh, cố ý: thiếu initData → 401 (máy chủ đã chặn trước khi tìm route); route pilot-mode cũ vẫn 200 cho admin
  và 403 cho người khác; giờ yên lặng mặc định giữ tin 22:30 tới 07:00 (mốc nền cho test hành vi).
- Mốc nền của test hành vi đã chạy riêng và xanh (broadcast 3/3 → daily_limit; dịch gọi AI; profile is_admin).
Tệp: `admincfg_harness.py` (DB tạm mỗi test, máy chủ thật, ký initData thật), `_child.py` (tiến trình thứ hai),
`test_admincfg_store.py`, `test_admincfg_api.py`, `test_admincfg_pilot.py`, `test_admincfg_behavior.py`.

## 11. Đã chốt 07/11 (Khanh duyệt mẫu, có sửa; thay mục 9 và các chỗ mâu thuẫn ở mục 6)
1. **Chia nhiều trang, không gộp một trang.** `/v2/admin` là trang chính admin: ô "Đổi lần cuối", 4 dòng nhóm (Môi giới,
   Khách thuê, Tiền & gói, Hệ thống) mỗi dòng icon + `›`, và dòng "Nhật ký thay đổi" (`/v2/admin/log`, 20 dòng). Mỗi nhóm một trang
   con `/v2/admin/<broker|renter|money|system>` có BackButton, dòng giữ kiểu dòng của mẫu. Chạm dòng mở khung sửa (admin_sheet).
   Đổi khoá `money` thì hỏi lại bằng showConfirm. Đếm chạm: Cài đặt → Admin → nhóm → dòng (thao tác trong khung sửa không tính).
   Bản đồ trang đã cập nhật trong `docs/design/navigation-2026-10-17.md`; mã `startapp` `admin` → `/admin` (router.js).
2. **Khoá mới `TRUENEST_FEE_WINDOW_DAYS`** (int, mặc định 90, khoảng 1–365, nhóm Tiền & gói, `money`). Chỉ áp cho deal mới;
   DEAL30 đọc bằng `settings.get("TRUENEST_FEE_WINDOW_DAYS")`.
3. **Giá Premium chỉ áp cho lượt mua/gia hạn mới.** `db/brokers.py: tier_price_vnd(tier)` đọc cài đặt lúc gọi; `feat_premium.py` bỏ
   hai hằng dựng lúc nạp module (`TIER_PRICE_K`, `TIER_PRICE`), thay bằng hàm `tier_price_k()`, `tier_price()`; chữ "14 ngày" (nút
   dùng thử và câu trả lời) lấy từ `PERSONAL_TRIAL_DAYS` qua `trial_days()`.
4. **Chế độ dùng thử và Gói test chuyển vào trang admin** (nhóm Tiền & gói). Cài đặt chỉ còn một dòng "Quản trị" (chỉ admin thấy).
   Lệnh bot `/pilotmode`, `/testtier` giữ nguyên. Gói test vẫn là của một người (`brokers.tier`), không vào bảng `settings`.
- Khoảng an toàn: phí 0–50%, giá Premium 10.000–5.000.000 ₫, gửi nhóm 0–100/ngày; còn lại theo bảng mục 2.1.
- Tên khoá và chữ ký đã chốt với DEAL30, không đổi: `get(key, path=None)`, `set(key, value, actor, source="webapp", path=None)`;
  `TRUENEST_FEE_ENABLED` bool, `TRUENEST_FEE_RATE` float, `PAYMENT_BANK`, `PAYMENT_MOMO`. `PLATFORM_FEE_RATE` là khoá cũ, không lên dashboard.
- Chi tiết cài đặt thực tế (lệch/bổ sung so với mục 2-6): môi trường đọc trực tiếp mỗi lần (bộ đệm 2 giây chỉ cho bảng `settings`);
  `ADMIN` kiểm ở cả `api_admin` và `db.settings.set`; `?demo=1` trả 401 cho cả hai route; `gate.set_pilot_mode(..., source=)` ghi
  dòng `settings_audit` khi có thay đổi thật, `settings.set("PILOT_MODE")` không ghi thêm.
- Chưa có test chấp nhận cho 1-4 (điều phối giao người khác viết).
