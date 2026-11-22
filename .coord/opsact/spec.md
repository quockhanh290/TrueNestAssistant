# OPSACT — bot ops báo kèm việc nên làm và nút

Khanh quyết 21/11/2026, bổ sung 22/11/2026. Số đo nền: `.coord/opsact/measure-2026-11-22.md` (hai chỗ đã đổi sau khi đo:
staging chạy `2e30ea48`, `truenest-alert-check@staging.timer` đã bật).

Nhãn trong tài liệu: **[Khanh]** = đã quyết · **[mặc định]** = tôi đề xuất, Khanh chưa quyết · **[chưa kiểm]** = phải đọc/đo trước khi code lượt đó.

## 0. Luật chung

1. **[Khanh]** Tin báo ngay có đúng bốn phần, theo thứ tự, mỗi phần một đoạn: chuyện gì (kèm số) · `Nếu bỏ mặc: …` · `Nên làm: …` · nút một chạm.
2. **[Khanh]** Mọi tin có nút `Bỏ qua`. Mọi lần bấm ghi nhật ký: ai, lúc nào, việc gì, kết quả.
3. **[Khanh]** Thao tác không hoàn tác được thì hỏi lại. Tin nhắn tới môi giới là không hoàn tác được.
4. **[Khanh]** Tín hiệu không có việc để làm chỉ vào báo cáo sáng. Báo cáo sáng kết thúc bằng `Việc hôm nay`, tối đa 3 việc, kèm nút.
5. **[Khanh]** Lệnh đi qua hàm dùng chung với bot và mini app, kiểm quyền ở máy chủ, có nhật ký.
6. Bot ops không mở DB: mỗi lần bấm chạy một tiến trình `opsreport`.
7. Không tự gửi gì tới môi giới. Chỉ có hai câu ở mục 3 và các câu `account/admin_billing.py` đã có. Câu mới phải hỏi Khanh.
8. Tin admin là chữ thuần (không `parse_mode`): tên môi giới là dữ liệu người dùng gõ.
9. Giờ trong tin là giờ Việt Nam, lấy qua `db.vntime`. Tiền trong tin của OPSACT ghi đủ từng đồng qua hàm mới `db.money.format_vnd_full`: `1.234.567đ`; số lẻ làm tròn tới đồng; 0, âm, rỗng, không hữu hạn → `0đ`. Không dùng `format_vnd` (làm tròn 1.234.567 thành `1,2tr`, sai khi đòi tiền hoặc đối chiếu chuyển khoản).
10. Không in token, ID danh sách không giới hạn, IP đầy đủ vào tin hay log.

## 1. Chia lượt theo tệp

| Lượt | Nội dung | Tệp được sửa |
|---|---|---|
| 1 (xong) | Nối dây cảnh báo | `deploy/vps/*` |
| 2 | Khung + Tiền (S07, S08, S09) | mới: `db/ops_act.py`, `account/ops_act.py`, `account/ops_signals_money.py`, `deploy/vps/truenest-ops-act@.{service,timer}`; sửa: `tgkit/admin_notify.py`, `tgkit/ops_report.py`, `deploy/vps/ops_bot/ops_bot.py`, `broker_clients/feat_match.py` (chỉ `_send_admin_action_notice`), `deploy/vps/README.md`, `account/admin_billing.py` + `db/deals.py` (chỉ tham số tuỳ chọn ở 2.7), `db/money.py` (chỉ thêm `format_vnd_full`) |
| 3 | AI + Lạm dụng (S01–S06) và lệnh khoá/nâng trần | mới: `account/ops_signals_ai.py`; sửa: `ai/ai_budget.py`, `ai/translate.py`, `db/spam.py`, `db/ops_act.py`, `account/ops_act.py` |
| 4 | Bảo mật + Tin cậy (S12, S13, S15–S18, S19b) | mới: `account/ops_signals_system.py`; sửa: `tgkit/admin_notify.py`, unit ops-act, ops_bot |
| 5 | Dữ liệu + Chi phí + `Việc hôm nay` + ẩn căn (S20, S22–S24, S28) | mới: `account/ops_signals_data.py`; sửa: `tgkit/ops_report.py`, `db/ops_act.py` |

Không lượt nào sửa: `broker_clients/feat_clients.py`, `db/clients.py`, `renter/*`, `feat_intake.py`, `paste_drafts.py`, `ui2.js`, `pages-lists.js`, JS/CSS màn khách.

## 2. Khung (lượt 2)

### 2.1 DB — `db/ops_act.py`
Tạo bảng khi dùng lần đầu, theo mẫu `db/settings.py:_ensure_tables`.

- `ops_alerts(id INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, signal TEXT, target TEXT, data TEXT /*json*/, created_at REAL, notified_at REAL, status TEXT DEFAULT 'open', tried_at REAL, confirm_text TEXT, confirm_code TEXT, confirm_until REAL, decided_at REAL, actor_id INTEGER, action TEXT)`
  - `status`: `open` · `done` · `dismissed` · `stale`; `acting` chỉ là lúc một lần bấm đang làm, quá 300 giây phải tự hết (2.2-6).
- `ops_action_log(id INTEGER PRIMARY KEY, alert_id INTEGER, signal TEXT, target TEXT, action TEXT, actor_id INTEGER, at REAL, ok INTEGER, result TEXT)`
  - chỉ thêm, không sửa, không xoá. Ghi cả lần bị từ chối (`not_admin`, hết hạn, đã xử lý).

Một `key` chỉ có một dòng mãi mãi: đó là luật chống báo lặp và chống nhắc lặp.

### 2.2 Quét — `account.ops_act.scan(now=None, path=None, send=None) -> dict`
1. Hỏi từng bộ tín hiệu, mỗi bộ trả danh sách `{key, signal, target, data}`. Một bộ lỗi thì ghi log và chạy tiếp bộ khác.
2. `INSERT OR IGNORE` theo `key`. Dòng `stale` mà điều kiện đúng lại (bill bị từ chối nên khoản nợ hiện lại, tắt chế độ dùng thử): mở lại đúng dòng đó (`open`, `notified_at` NULL, xoá xác nhận và `decided_at`, **thay `data` bằng số vừa đọc**), nhưng chỉ khi chưa từng báo hoặc lần báo trước đã đủ 86400 giây; chưa đủ thì giữ `stale`. Mở lại không tính `created`. `done` và `dismissed` không bao giờ mở lại.
3. Dòng `open` mà điều kiện không còn đúng: chuyển `stale`, không gửi.
4. Gửi dòng `open` có `notified_at IS NULL`, theo `COALESCE(tried_at, 0)`, rồi `created_at`, rồi `id` tăng dần (tin gửi lỗi xuống cuối hàng, không chặn tin mới), tối đa 5 lần thử mỗi lần quét. Giành dòng thì ghi luôn `tried_at`. Giành bằng UPDATE có điều kiện trước khi gửi; gửi hỏng thì trả `notified_at` về NULL để lần quét sau gửi lại. Hai tiến trình quét cùng lúc không gửi trùng.
5. Trả `{"created", "sent", "failed", "stale"}`.
6. Tiến trình bị giết giữa chừng không được chôn việc: dòng `acting` quá 300 giây về `open` rồi xét điều kiện như thường (hết đúng → `stale`); dòng đang giành gửi quá 300 giây về chờ gửi. Trong 300 giây thì không cướp. Dòng `open` chưa báo được cập nhật `data` mỗi lần quét, để tin gửi ra mang số của hôm nay.
   Dòng `acting` được lần quét gỡ mà còn đúng thì gửi lại kèm nút (`notified_at` về NULL): lần bấm trong 300 giây đã gỡ nút khỏi tin cũ.

`send` mặc định là `tgkit.admin_notify.send_ops_sync(text, buttons)`, tham số `send` có cùng chữ ký.

### 2.3 Gửi — `tgkit.admin_notify.send_ops_sync(text, buttons) -> bool`
- `buttons` = list các hàng, mỗi nút `(chữ, callback_data)`.
- Chỉ dùng `OPS_BOT_TOKEN`. Thiếu token hoặc gửi lỗi thì trả False, **không lùi về bot môi giới** (nút sẽ chết ở đó).
- Gắn nhãn `[Bản thử]` như `_label`. `send` và `send_sync` giữ nguyên hành vi.

### 2.4 Bấm — `account.ops_act.act(alert_id, code, actor, now=None, path=None) -> dict`
Trả `{"ok": bool, "kind": str, "text": str, "buttons": list}`; `text` và `buttons` là nội dung mới của tin.

1. `not config.is_admin(actor)` → `kind="not_admin"`, không đổi gì.
2. Không có dòng → `not_found`. Đã `done`/`dismissed`/`stale` → `already`, không có nút.
3. `code="dismiss"` → `dismissed` ngay, không hỏi lại.
4. Mã không thuộc tín hiệu → `bad_action`.
5. Việc không hoàn tác được, bấm lần đầu → `confirm`: lưu `confirm_code`, `confirm_until = now + 60` và `confirm_text` (câu môi giới sẽ nhận, với việc `remind`), màn hỏi là tin gốc + dòng trống + `Xác nhận «<chữ trên nút đã bấm>»? Không hoàn tác được.` (việc `remind`: `Sẽ gửi tới môi giới:` + xuống dòng + đúng câu sẽ gửi), trả nút `Xác nhận` (mã `<code>.ok`) và `Hủy` (mã `back`). `back` → `back`, trả lại tin và nút gốc.
6. `<code>.ok` khi quá 60 giây hoặc chưa hỏi → `expired`, trả lại tin và nút gốc. Không dựa vào RAM của bot.
7. Trước khi làm: kiểm lại điều kiện trong DB; **đọc lỗi không phải là hết đúng** → `failed`, dòng vẫn `open`, nút gốc. Hết đúng → `stale`, không gửi gì. Việc `remind` mà câu tính lại khác `confirm_text` → trả `confirm` với câu mới, đặt lại 60 giây, không gửi: chỉ gửi đúng câu admin đã thấy.
8. Làm đúng một lần dù hai tiến trình bấm cùng lúc → người thắng `done`, người thua `already`. Hàm lõi báo thất bại thì dòng không được ghi `done`.
9. `act` tự xếp tin môi giới, kết quả trả về không có `notice`. `remind`: chuyển `done`, ghi nhật ký và thêm outbox trong một giao dịch. Bill và Premium: xếp ngay sau khi hàm lõi thắng, đúng một lần. Hàm lõi đã thắng mà xếp tin lỗi: vẫn `done`, `ok=True` (tiền/gói đã đổi, bấm lại không được làm lần hai), tin admin thêm dòng `⚠ Chưa xếp được tin báo môi giới, cần tự nhắn.`, nhật ký `result='notice_failed'`; không tự gửi lại.
10. Hàm lõi từ chối vì thứ admin thấy không còn (`changed`, `not_found`, `already_paid`, `already_decided`, `no_request`, `no_broker`) → `stale`; riêng thua một lần bấm khác của cùng dòng → `already` (điểm 8). Từ chối vì lý do khác hoặc lỗi DB (kể cả giao dịch của `remind`: không giữ phần ghi nào) → dòng vẫn `open`, trả `ok=False, kind='failed'` và nút gốc.
11. Tin sau khi xong: nội dung cũ + dòng `✓ <kết quả> · HH:MM dd/mm`.

### 2.5 CLI và bot ops
- `python -m tgkit.ops_report --env E act-scan` → in JSON của `scan`; mã thoát 1 nếu `failed > 0`.
- `python -m tgkit.ops_report --env E act <id> <code> --actor <telegram_id>` → chỉ in JSON của `act` ra stdout (cảnh báo và log ra stderr).
- `text` CLI in ra mang nhãn môi trường như tin lúc gửi (`admin_notify._label`): một bot ops dùng chung prod và bản thử, sửa tin không được làm mất `[Bản thử]`.
- `ok=false` → bot trả lời bằng hộp báo (`show_alert`), theo `kind`: `failed` "Chưa làm được, việc vẫn còn. Thử lại sau." · `stale` "Việc này không còn đúng nữa, chưa làm gì." · `already` "Việc này đã hoặc đang được xử lý." · `expired` "Quá 60 giây, chưa làm gì. Bấm lại." · `bad_action` "Nút không hợp lệ." · `not_found` "Việc này không còn nữa." · `not_admin` "Chỉ quản trị mới dùng được nút này.". `ok=true` không có hộp báo. Telegram báo "message is not modified" thì bỏ qua.
- `callback_data = act:{env}:{id}:{code}`, regex `^act:([a-z][a-z0-9]{0,20}):(\d{1,12}):([a-z0-9_.]{1,20})$`, luôn ≤ 64 byte. `env=ops` bị từ chối.
- Handler `act:` đăng ký trước handler chung, `admin_only`, ghi `audit(update, f"act {env} {id} {code}")` như handler `bill:`, truyền `update.effective_user.id` làm `--actor`, dùng argv không shell, sửa chính tin đó bằng `text` + `buttons`. Chạy bằng hàm riêng `run_act(argv) -> (mã, stdout nguyên vẹn)`: không nối stderr, không `clean`/cắt trước khi đọc JSON; `redact` và cắt áp vào `text` sau khi đọc. `run_cmd` và các lệnh cũ giữ nguyên. JSON hỏng hoặc mã khác 0 → báo `Không chạy được ({env}), mã {rc}.` và giữ nút.

### 2.6 Timer
`truenest-ops-act@.service` theo đúng mẫu `truenest-ops-report@.service` (user truenest, cùng EnvironmentFile, `ProtectSystem=strict`, cùng ReadWritePaths), ExecStart `… act-scan`. Timer mỗi 5 phút. README ghi lệnh bật và việc phải làm khi cắt prod. Phiên này không cài.

### 2.7 Quyết đúng thứ admin đã thấy — `account/admin_billing.py`, `db/deals.py`
Hiện trạng: nút trỏ theo môi giới hoặc theo deal, không theo lần gửi. `approve_premium` không còn yêu cầu chờ thì **cấp tay 30 ngày**; `confirm_bill` xác nhận cả bill gửi sau bill admin đã xem. Nút OPSACT không được đi hai đường này.
- `approve_premium(..., request_id=None)`, `reject_premium(..., request_id=None)`: có id thì chỉ quyết đúng request đó, của đúng môi giới, còn pending; ngược lại trả `ok=False, kind="changed"`, không cấp gói, không đụng request khác, không có notice. Có hai request chờ thì quyết đúng request được chỉ.
- `confirm_bill(..., expected_sent_at=None)`, `reject_bill(..., expected_sent_at=None)`, `mark_deal_paid(..., expected_sent_at=None)`: có mốc thì điều kiện `bill_sent_at = mốc` nằm **trong chính câu UPDATE**; không khớp → `ok=False, kind="changed"` (`already_paid` nếu đã trả, `not_found` nếu deal không còn), không đổi gì.
- Không truyền tham số → hành vi và câu chữ y như cũ (lệnh `/approve`, nút cũ, mini app).
- `act` luôn truyền hai mốc này, lấy từ `data` của dòng. `changed` → `stale`.

### 2.8 Các mặc định nhỏ
- `env` trong `callback_data` lấy từ `TRUENEST_ENV`. Số giờ chờ lấy phần nguyên. Một bộ tín hiệu đọc lỗi thì dòng của bộ đó không bị chuyển `stale`. Thiếu xưng hô → `bạn`.
- Câu của `admin_billing` giữ `parse_mode` hàm đó trả về. Hai câu nhắc ở mục 3 là chữ thuần.

## 3. Tiền (lượt 2)

Chữ trong ngoặc nhọn được thay bằng số thật. `{name}` = display_name, rồi username, rồi ID.

### S07a `bill_wait` — bill chờ quá 24 giờ
- Điều kiện: `paid=0 AND bill_sent_at <= now-86400`. Key `bill_wait:{deal}:{int(bill_sent_at)}`.
```
🧾 Bill của {name} đã chờ {hours} giờ, số phí {amount}.

Nếu bỏ mặc: môi giới đã chuyển tiền nhưng vẫn bị tính còn nợ.

Nên làm: đối chiếu tài khoản rồi xác nhận hoặc từ chối bill.
```
- Nút: `Đã nhận tiền` (`confirm`) · `Chưa thấy tiền` (`reject`) · `Bỏ qua`. Cả hai việc đều hỏi lại.
- Gọi `admin_billing.confirm_bill` / `reject_bill`. Bill đã được thay bằng lần gửi khác (khác `bill_sent_at`) → `stale`.

### S07b `premium_wait` — yêu cầu Premium chờ quá 24 giờ
- Điều kiện: `status='pending' AND created_at <= now-86400`. Key `premium_wait:{request id}`.
```
💎 {name} xin Premium đã chờ {hours} giờ.

Nếu bỏ mặc: môi giới đã trả tiền nhưng chưa được dùng gói.

Nên làm: đối chiếu tiền rồi duyệt hoặc từ chối.
```
- Nút: `Duyệt` (`approve`) · `Từ chối` (`reject`) · `Bỏ qua`. Đều hỏi lại.
- Gọi `admin_billing.approve_premium(broker_id, tier_requested)` / `reject_premium(broker_id)`, chỉ khi **chính request đó** còn pending.

### S08 `premium_due` — Premium còn tối đa 3 ngày **[Khanh]**
- Điều kiện: gói trả phí (kể cả tên cũ pro/max), `now < tier_expires_at <= now+3*86400`, và chế độ dùng thử toàn cục đang tắt (`db.premium.premium_expiry_suppressed`).
- Key `premium_due:{broker}:{int(tier_expires_at)}`: mỗi kỳ hạn một lần.
```
⏳ Premium của {name} còn {days} ngày, hết hạn {date}.

Nếu bỏ mặc: tài khoản về gói Free, mất một khoản gia hạn.

Nên làm: nhắc gia hạn.
```
- `days` làm tròn lên. `date` dạng `dd/mm/yyyy`. Nút: `Nhắc gia hạn` (`remind`, hỏi lại, màn hỏi lại hiện nguyên câu sẽ gửi) · `Bỏ qua`.
- Câu tới môi giới, **[Khanh] nguyên văn**, `{pn}` = `db.brokers.broker_pronoun`, `{Pn}` = viết hoa chữ đầu:
```
{Pn} ơi, gói Premium của {pn} hết hạn ngày {date} ạ.
{Pn} gia hạn trước ngày đó để không bị gián đoạn nhé.
```
- Nút kèm: `💎 Xem gói` → `premium:plans`.

### S09 `fee_overdue` — nợ phí TrueNest 7 và 30 ngày **[Khanh]**
- Khoản nợ = đúng `db.deals.unpaid_deals` (đã loại miễn phí thử), bỏ deal đang có bill chờ (`bill_sent_at` khác NULL). Chế độ dùng thử toàn cục đang bật thì không báo, vì phí đang bị ẩn với môi giới.
- `amount` = tổng `deal_fee_vnd` (phí TrueNest, **không phải** `commission_vnd`). `days` = số ngày trọn từ `closed_at` của khoản cũ nhất.
- Mốc = 30 nếu `days >= 30`, 7 nếu `days >= 7`. Lần đầu thấy đã quá 30 thì chỉ báo mốc 30. Dòng mốc 7 còn mở khi tới mốc 30 → `stale`.
- Key `fee_overdue:{broker}:{deal cũ nhất}:{mốc}`.
```
💰 {name} còn nợ {amount} phí TrueNest, khoản cũ nhất {days} ngày ({count} deal).

Nếu bỏ mặc: khoản phí càng cũ càng khó thu.

Nên làm: nhắc gửi bill chuyển khoản.
```
- Nút: `Nhắc trả phí` (`remind`, hỏi lại, hiện nguyên câu sẽ gửi) · `Bỏ qua`.
- Câu tới môi giới, **[Khanh] nguyên văn**, số tính lại lúc bấm, không kèm nút riêng:
```
{Pn} ơi, {pn} còn {amount} phí TrueNest chưa thanh toán, khoản cũ nhất đã {days} ngày ạ.
{Pn} up bill chuyển khoản vào chat riêng với em giúp em nhé.
```

### Đường gửi tới môi giới
- `db.queue_notification("admin_action_notice", payload={broker_id, text, parse_mode, button?})`, `parse_mode` theo 2.8.
- `button` chỉ nhận giá trị `"premium_plans"`. `_send_admin_action_notice` đổi nó thành nút `💎 Xem gói` / `premium:plans`; không có hoặc giá trị lạ → giữ nút menu như hiện nay. Không nhận `callback_data` tuỳ ý từ payload.
- Outbox đánh dấu xong trước khi gửi, nên kết quả trên bot ops chỉ được ghi `Đã xếp gửi`, không được ghi `Đã gửi`.

## 4. AI và Lạm dụng (lượt 3)

| Mã | Ngưỡng | Chuyện gì | Nếu bỏ mặc | Nên làm | Nút |
|---|---|---|---|---|---|
| S01 | **[Khanh]** chi ≥ 60% trần của ngày trước 12:00 VN; 1 lần/ngày | 🤖 AI đã dùng {spent}/{budget} USD lúc {time}. | có thể chạm trần trong ngày, bot lùi về bộ đọc luật | xem ai dùng nhiều nhất ({top}: {n} lượt) | Khoá AI {top} tới 0:00 · Nâng trần hôm nay · Bỏ qua |
| S02 | chi ≥ trần, không đợi có lời gọi bị chặn | ⛔ AI chạm trần {budget} USD lúc {time}. | mọi người dùng bộ đọc luật tới 0:00 | nâng trần riêng hôm nay nếu là dùng thật | Nâng trần hôm nay · Bỏ qua |
| S03 | pool `new` ≥ trần nhóm, hoặc một người ≥ trần riêng | 🆕 Tài khoản mới {name} tạo {age} ngày trước dùng {n} lượt AI. | tài khoản rác ăn ngân sách AI | khoá AI nếu không phải môi giới thật | Khoá AI tới 0:00 · Bỏ qua |
| S04 | `role='share'` ≥ trần /s/ | 🌐 Dịch trang khách dùng {spent}/{cap} USD hôm nay. | khách nước ngoài thấy bản tiếng Việt | tắt dịch link dùng nhiều nhất | Tắt dịch link {token ngắn} · Bỏ qua |
| S05 | khoá/mute mới trong `spam_strikes` | 🚫 {name} bị khoá tự động ({strikes} lần). | khoá nhầm thì môi giới thật không làm việc được | xem rồi gỡ nếu nhầm | Gỡ khoá · Khoá tài khoản · Bỏ qua |
| S06 | phạt đang hiệu lực, hoặc báo cáo chờ duyệt | 🏚️ Căn {code} của {name} bị báo ảo ({reason}). | khách gặp căn ảo, hoặc môi giới bị phạt oan | xem rồi hủy phạt hoặc ẩn căn | Hủy phạt · Ẩn căn · Bỏ qua |

- Khoá AI theo tài khoản: hết hạn 0:00 VN, im lặng (lùi bộ đọc luật), không câu mới tới môi giới. Làm xong tin hiện nút `Gỡ khoá AI`.
- **[mặc định]** Nâng trần hôm nay: +50% trần đang đặt, tối đa một lần/ngày, hỏi lại, tự hết lúc 0:00, không ghi đè setting vĩnh viễn. Mọi nơi đọc trần (reserve, mốc 80%, báo cáo) dùng chung một hàm trần hiệu lực.
- **[mặc định]** S03 = pool `new` hiện có **giao** tài khoản tạo dưới 3 ngày.
- Khoá/gỡ tài khoản: hàm mới trong `db/spam.py`, kiểm admin trong hàm, hỏi lại khi khoá. Người bị khoá thấy câu chặn đã có.
- S04 cần ghi thêm token của link vào dòng `ai_calls` (một cột), làm trong lượt 3; thiếu token thì tin không có nút tắt.
- Đưa ba khoá `AI_SHARE_DAILY_USD`, `AI_NEW_BROKER_DAILY_USD`, `AI_NEW_BROKER_DAILY_CAP` vào REGISTRY, giữ mặc định: S03/S04 cần đọc đúng trần.
- Hủy phạt gọi `db.share.revoke_report_penalty`. Ẩn căn làm ở lượt 5; trước đó tin S06 không vẽ nút này.

## 5. Bảo mật và Tin cậy (lượt 4)

| Mã | Ngưỡng | Chuyện gì | Nếu bỏ mặc | Nên làm | Nút |
|---|---|---|---|---|---|
| S12a | đăng nhập SSH bằng mật khẩu, hoặc khoá lạ | 🔐 Có đăng nhập root bằng {cách} lúc {time}. | người lạ có thể nắm cả máy chủ | kiểm ngay, đổi khoá nếu không phải Khanh | Xem đăng nhập · Đúng là tôi · Bỏ qua |
| S12b | sshd còn cho mật khẩu hoặc root bằng mật khẩu; 1 lần/tuần | 🔓 SSH còn nhận mật khẩu, {n} lần dò trong 24 giờ. | đoán trúng là mất máy chủ | chạy lệnh siết SSH trên máy Khanh | Đã siết, kiểm lại · Bỏ qua |
| S13 | `WEBAPP_DEV=1` trong env hoặc log | 🧪 Chế độ demo đang bị bật ở {env}. | một bản code lỗi có thể mở dữ liệu không cần đăng nhập | đặt về 0 rồi khởi động lại web | Khởi động lại web · Bỏ qua |
| S15 | việc tới hạn chưa gửi quá 10 phút | 📮 {n} tin kẹt, cũ nhất {min} phút ({queue}). | môi giới hoặc khách không nhận tin | khởi động lại bot rồi xem log | Khởi động lại · Xem log · Bỏ qua |
| S16 | **[mặc định]** p95 10 phút > 3 giây, ≥ 20 yêu cầu | 🐢 Web chậm: p95 {ms} ms trên {n} yêu cầu. | mini app treo, người dùng bỏ | xem log, khởi động lại web | Khởi động lại web · Xem log · Bỏ qua |
| S17 | **[mặc định]** ≥ 5 lỗi 5xx trong 10 phút, bỏ HEAD 501 | 💥 Web trả {n} lỗi 5xx trong 10 phút. | người dùng không làm việc được | xem log, lùi bản nếu vừa deploy | Xem log · Lùi bản · Bỏ qua |
| S18 | thử khôi phục trượt, hoặc quá hạn khi timer bật | 💾 Thử khôi phục trượt lúc {time}. | có sao lưu nhưng không chắc khôi phục được | chạy lại rồi xem log | Thử lại · Xem log · Bỏ qua |
| S19b | cảnh báo im hiện có | 🔇 {dịch vụ} im {min} phút ở {env}. | người dùng nhắn không ai trả lời | khởi động lại | Khởi động lại · Xem log · Bỏ qua |

- Khoá SSH quen đọc từ env `OPS_SSH_KNOWN_FP`: gồm `claude-legion` và `hatch` (**[Khanh]** khoá của mình, còn dùng). Kiểm theo dấu vân, không theo IP.
- Bot không bao giờ sửa sshd hay authorized_keys. Đọc journal bằng `SupplementaryGroups=systemd-journal`, không chạy code app bằng root. **[chưa kiểm]** quyền này trên VPS.
- Khởi động lại, lùi bản, thử khôi phục: dùng `opsctl` và lệnh đã có, luôn hỏi lại.
- S16: **[chưa kiểm]** vì sao chỉ 393/2.926 dòng log khớp mẫu thời gian; phải giải thích trước khi tin p95.

## 6. Dữ liệu, Chi phí, báo cáo sáng (lượt 5)

| Mã | Ngưỡng | Vào đâu | Việc / nút |
|---|---|---|---|
| S20 | cặp kho chờ chấm > 3 ngày | báo ngay, 1 lần/ngày | Chấm ngay (mở Quản trị) · Bỏ qua |
| S23 | ảnh lỗi hẳn ≥ 5 trong 1 giờ **[mặc định]** | báo ngay | Xem log · Khởi động lại bot · Bỏ qua |
| S22 | câu hỏi trùng hết hạn trong 24 giờ | chỉ báo cáo sáng | không |
| S24 | tổng AI tuần | chỉ báo cáo tuần | không |
| S28 | **[mặc định]** doanh thu = phí TrueNest đã thu; hoa hồng môi giới là dòng riêng | chỉ báo cáo | không |

`Việc hôm nay`: các dòng `ops_alerts` còn `open`, thứ tự bảo mật → tin cậy → tiền → AI → lạm dụng → dữ liệu, cũ trước, tối đa 3. Không có việc thì ghi `Việc hôm nay: không có việc cần làm.` Gửi bằng `send_ops_sync` vì có nút.

Ẩn căn: đặt `expired` có điều kiện trên trạng thái đã thấy, ghi `changed_by`, có nút `Hiện lại`, trả về trạng thái cũ.

## 7. Tín hiệu còn phải ghi thêm dữ liệu

| Mã | Thiếu gì | Cần ghi ở đâu |
|---|---|---|
| S10 người lạ gọi API Quản trị | 403 không ghi người gọi | `webapp/api_admin.py` nhánh không phải admin: id + path |
| S11 dò đăng nhập theo IP | log không có IP | `webapp/server.py:_unauthorized`: băm IP |
| S14 đổi danh sách không giới hạn | không có mốc cũ | lưu băm danh sách trong `OPS_ALERT_DIR` |
| S19 deploy đạt/trượt | chỉ in ra màn hình | cuối `deploy/vps/deploy.sh`: hash, giờ, kết quả |
| S21 AI lùi về bộ đọc luật | `ai_calls.ok` luôn 1 | các module gọi `settle`: truyền ok và lý do |
| S25 Google Maps | không có bộ đếm | `geo/map_google.py`: đếm URL ký; tiền thật phải lấy từ Google |
| S26 R2 | không có bộ đếm, sao lưu chưa chạy | `r2_tool.py` sau khi có khoá R2 |
| S27 giá VPS | không có giá trong máy | Khanh nhập số tiền mỗi tháng |
| chặn IP Cloudflare | **[Khanh]** để sau | cần tên miền + token |

## 8. Cổng nghiệm thu mỗi lượt

- Test chấp nhận do người khác viết trước, đỏ đúng lý do trên code cũ.
- Đột biến qua pytest: bỏ điều kiện `request_id` / `bill_sent_at`, bỏ kiểm admin, bỏ hỏi lại, bỏ UNIQUE, cho lùi về bot môi giới → test tương ứng phải đỏ.
- Tầng nhanh + test `opsbot2b`; sửa tệp dùng chung thì thêm `tests --ignore=tests/acceptance -n 4`.
- Staging gần như rỗng: test tự dựng dữ liệu. Không gửi tin thử qua bot thật.
- Trước khi nộp: danh sách tệp, hash, bước cài VPS (timer, khởi động lại `truenest-ops`).
