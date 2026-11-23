# OPSACT lượt 3 — hợp đồng cho Codex (AI + Lạm dụng, S01–S06)

Gốc: `.coord/opsact/spec.md` mục 0, 2, 4. Tệp này chỉ chốt chỗ mục 4 để ngỏ. Nhãn: **[mặc định]** = của spec.md,
**[mặc định lượt 3]** = người viết test chọn, Khanh chưa quyết. Test chấp nhận: `tests/acceptance/opsact/test_opsact_r3_*.py`
(cùng thư mục, cùng fixture `w` với lượt 2; không sửa, không bỏ qua test nào trong thư mục này).

## 1. Sổ đăng ký trong `account/ops_act.py`

- `MODULES = ("account.ops_signals_money", "account.ops_signals_ai", "account.ops_signals_system", "account.ops_signals_data")`.
  Nạp bằng `importlib.import_module`; mô-đun chưa có (ImportError) thì bỏ qua im lặng. Lượt 4/5 không sửa `ops_act.py`.
  `READERS`/`TEXTS`/`LABELS`/`ACTIONS` đọc từ mô-đun **mỗi lần** `scan`/`act` (không chép lúc nạp); một reader lỗi chỉ mất tín hiệu của reader đó (2.2-1).
- Mỗi mô-đun khai:
  - `READERS`: tuple hàm `reader(now, path=None) -> list[{key, signal, target, data}]`, `reader.__name__ == signal`.
  - `TEXTS = {signal: fn(data) -> str}` (tin bốn phần, không có nút).
  - `LABELS = {signal: fn(data) -> [(chữ nút, mã)]}` — nút phụ thuộc `data` được (S04 không token, S05 đã ban, S01/S02 đã nâng trần). `Bỏ qua` do `ops_act` tự thêm hàng cuối như lượt 2.
  - `ACTIONS = {(signal, mã): {"run": fn(data, actor, now, path) -> {"ok", "kind", "text"}, "confirm": bool, "undo": mã|None, "undo_label": str|None}}`; mã hoàn tác cũng có một mục `{"run": ..., "undo_of": mã gốc}`.
- `ops_signals_money` chuyển sang khai đủ bốn bảng; **hành vi, câu chữ, nút, thứ tự nút của lượt 2 giữ nguyên** (bộ `test_opsact_r2_*` phải xanh không sửa).
- `act` dùng chung luật 2.4 cho mọi tín hiệu: `not_admin` → `not_found` → `already` → `dismiss`/`back` → `bad_action` → hỏi lại (nếu `confirm`) → kiểm lại điều kiện (đọc lại `reader`, cùng `key`) → giành `acting` → `run` → `done`.
- Hàm `run` báo `ok=False`: `kind` thuộc `_GONE` → `stale`; `kind="already"` → trả `already`, dòng vẫn `open`, nút = `LABELS(data hiện tại)`; khác → `failed`, dòng `open`, nút gốc.

## 2. Nút hoàn tác trên dòng `done`

- Thêm cột `ops_alerts.undone_at REAL` (`db/ops_act.py`, ALTER như `acting_at`).
- Xong việc có `undo`: tin = nội dung cũ + `✓ <kết quả> · HH:MM dd/mm`, nút = `[[(undo_label, act:{env}:{id}:{mã hoàn tác})]]` (không có `Bỏ qua`).
- Bấm mã hoàn tác: chỉ nhận khi `status='done'`, `action` = mã gốc, `undone_at IS NULL`; giành bằng `UPDATE … SET undone_at=? WHERE … AND undone_at IS NULL`, thua → `already`. Không hỏi lại, không kiểm lại điều kiện tín hiệu. Xong → `ok=True, kind="undone"`, tin = nội dung cũ + `✓ <kết quả hoàn tác> · HH:MM dd/mm`, nút `[]`. Mỗi lần bấm (kể cả bị từ chối) ghi `ops_action_log`.
- Mã hoàn tác trên dòng `open` → `bad_action`.

## 3. Tín hiệu (mô-đun mới `account/ops_signals_ai.py`)

| Mã | `signal` | `key` (một dòng mãi mãi) | Điều kiện đúng | Hết đúng → `stale` |
|---|---|---|---|---|
| S01 | `ai_spend` | `ai_spend:{ngày VN}` | tổng `cost_usd` hôm nay cộng dồn theo `called_at` **vượt 60% trần hiệu lực trước 12:00 VN** (lúc vượt < 12:00; quét lúc 12:03 vẫn báo nếu vượt lúc 11:59) **[mặc định lượt 3]** | sang ngày mới; hoặc trần được nâng làm mốc vượt không còn trước 12:00 |
| S02 | `ai_cap` | `ai_cap:{ngày VN}` | tổng hôm nay ≥ trần hiệu lực (không cần lời gọi bị chặn) | sang ngày mới; trần nâng lên trên số đã chi |
| S03 | `ai_new_broker` | `ai_new_broker:{broker_id}:{ngày VN}` | người có lượt `pool='new'` hôm nay, `brokers.created_at > now-3 ngày`, và (số lượt hôm nay ≥ `AI_NEW_BROKER_DAILY_CAP` **hoặc** tổng pool `new` hôm nay ≥ `AI_NEW_BROKER_DAILY_USD`). Pool chạm trần: chỉ báo **một** người nhiều lượt nhất pool **[mặc định lượt 3]** | sang ngày mới |
| S04 | `ai_share` | `ai_share:{ngày VN}` | tổng `role='share'` hôm nay ≥ `AI_SHARE_DAILY_USD` | sang ngày mới |
| S05 | `spam_lock` | `spam_lock:{broker_id}:{int(last_strike_at)}` | `spam_strikes`: `banned=1` hoặc `muted_until > now`, `last_strike_at` không rỗng, và không phải khoá do admin (không có `spam_events` `admin_lock` mới hơn `last_strike_at`) | hết mute, được gỡ |
| S06 | `report_fake` | `report_fake:{report_id}` | `report_penalties` của report đó đang `applied` (chưa `revoked_at`) **[mặc định lượt 3: báo cáo chờ duyệt mà chưa phạt thì chưa có việc để làm ở lượt 3 (Ẩn căn ở lượt 5) → chưa báo, luật 0.4]** | phạt bị hủy ở nơi khác |

Người dùng nhiều nhất (S01): `actor_id` không rỗng, không phải admin/không giới hạn, đếm lượt hôm nay; bằng nhau thì chi nhiều hơn, rồi `actor_id` nhỏ hơn. `{name}` = display_name → username → ID (như lượt 2). Link dùng nhiều nhất (S04): `share_token` không rỗng có tổng `cost_usd` hôm nay lớn nhất. Tiền USD in 2 chữ số thập phân, dấu chấm (`3.15`). `{time}` = HH:MM giờ VN lúc vượt mốc.

## 4. Câu chữ tin admin (chữ thuần, bốn đoạn nối bằng `\n\n`)

| Mã | Đoạn 1 | Đoạn 2 | Đoạn 3 |
|---|---|---|---|
| S01 | `🤖 AI đã dùng {spent}/{budget} USD lúc {time}.` | `Nếu bỏ mặc: có thể chạm trần trong ngày, bot lùi về bộ đọc luật.` | `Nên làm: xem ai dùng nhiều nhất ({top}: {n} lượt).` (không có ai: `Nên làm: xem ai dùng nhiều nhất.`) |
| S02 | `⛔ AI chạm trần {budget} USD lúc {time}.` | `Nếu bỏ mặc: mọi người dùng bộ đọc luật tới 0:00.` | `Nên làm: nâng trần riêng hôm nay nếu là dùng thật.` |
| S03 | `🆕 Tài khoản mới {name} tạo {age} ngày trước dùng {n} lượt AI.` (`age` = phần nguyên ngày) | `Nếu bỏ mặc: tài khoản rác ăn ngân sách AI.` | `Nên làm: khoá AI nếu không phải môi giới thật.` |
| S04 | `🌐 Dịch trang khách dùng {spent}/{cap} USD hôm nay.` | `Nếu bỏ mặc: khách nước ngoài thấy bản tiếng Việt.` | `Nên làm: tắt dịch link dùng nhiều nhất.` |
| S05 | `🚫 {name} bị khoá tự động ({strikes} lần).` | `Nếu bỏ mặc: khoá nhầm thì môi giới thật không làm việc được.` | `Nên làm: xem rồi gỡ nếu nhầm.` |
| S06 | `🏚️ Căn {code} của {name} bị báo ảo ({reason}).` (`code` = building_name → district → `Tin đăng`, như `format_listing_report_notification`; `reason` = `REPORT_REASON_VI`) | `Nếu bỏ mặc: khách gặp căn ảo, hoặc môi giới bị phạt oan.` | `Nên làm: xem rồi hủy phạt hoặc ẩn căn.` |

Không có câu mới nào tới môi giới hay khách ở lượt 3 (`texts-3-5.md` không cần mục mới).

## 5. Nút

| Tín hiệu | Chữ nút | Mã | Hỏi lại | Hoàn tác (chữ / mã) | Lý do |
|---|---|---|---|---|---|
| S01 | `Khoá AI {top} tới 0:00` | `ai_lock` | không | `Gỡ khoá AI` / `ai_unlock` | gỡ được, hết 0:00, không tin tới ai (spec 4) |
| S01, S02 | `Nâng trần hôm nay` | `cap_up` | **có** | — | spec 4; một lần/ngày, không gỡ |
| S03 | `Khoá AI tới 0:00` | `ai_lock` | không | `Gỡ khoá AI` / `ai_unlock` | như trên |
| S04 | `Tắt dịch link {4 ký tự đầu}…` | `share_off` | không | `Bật lại dịch link` / `share_on` | gỡ được, hết 0:00 |
| S05 | `Gỡ khoá` | `unlock` | **có** | — | xoá cả số lần vi phạm, không lấy lại được từ tin này **[mặc định lượt 3]** |
| S05 | `Khoá tài khoản` | `lock` | **có** | `Gỡ khoá` / `unlock` | spec 4: khoá hỏi lại; người bị khoá thấy câu chặn |
| S06 | `Hủy phạt` | `revoke` | **có** | — | không áp lại được phạt (`report_penalties.token` là khoá chính) |

- Ai_lock của S01 khoá đúng người có tên trên nút (`data.top_id` lúc gửi), không tính lại **[mặc định lượt 3]**.
- S01/S02 khi trần hôm nay đã nâng: không vẽ `cap_up`. S04 không có `share_token`: chỉ `Bỏ qua`. S05 đã `banned=1`: không vẽ `lock`. S06 **không có** `Ẩn căn` ở lượt 3.
- Nút hỏi lại theo đúng 2.4-5: `Xác nhận «<chữ nút>»? Không hoàn tác được.`; mã hoàn tác không bao giờ hỏi lại.
- Kết quả trên dòng `✓` **[mặc định lượt 3]**: `Đã khoá AI {name} tới 0:00` · `Đã gỡ khoá AI {name}` · `Đã nâng trần hôm nay lên {budget} USD` · `Đã tắt dịch link {ngắn}…` · `Đã bật lại dịch link {ngắn}…` · `Đã khoá tài khoản {name}` · `Đã gỡ khoá {name}` · `Đã hủy phạt`. Test không so nguyên văn dòng này.
- Token link đầy đủ chỉ nằm trong `ops_alerts.data`; không in vào tin, nút, `ops_action_log`, `ops_admin_audit` (luật 0.10).

## 6. `db/ai_budget_overrides.py` (mới) — ghi đè chỉ trong ngày VN, hết lúc 0:00 VN kế tiếp

| Hàm | Trả | `kind` |
|---|---|---|
| `lock_ai(broker_id, actor, now=None, path=None)` | `{"ok","kind","until"}` | `ok` · `not_admin` · `already` |
| `unlock_ai(broker_id, actor, now=None, path=None)` | `{"ok","kind"}` | `ok` · `not_admin` · `not_locked` |
| `ai_locked(broker_id, now=None, path=None)` | bool | khoá theo telegram id, mọi vai **[mặc định lượt 3]** |
| `raise_cap(actor, now=None, path=None)` | `{"ok","kind","budget"}` | `ok` · `not_admin` · `already` (lần 2 trong ngày) |
| `cap_raised(now=None, path=None)` | bool | |
| `disable_share(token, actor, now=None, path=None)` / `enable_share(...)` | `{"ok","kind"}` | `ok` · `not_admin` · `already`/`not_disabled` |
| `share_disabled(token, now=None, path=None)` | bool | |

- Mỗi hàm ghi kiểm `config.is_admin(actor)` **trong hàm**, trước mọi ghi. Mọi lần gọi ghi (kể cả bị từ chối) một dòng
  `ops_admin_audit(id INTEGER PRIMARY KEY, action TEXT, target TEXT, actor_id INTEGER, at REAL, ok INTEGER, result TEXT)`
  qua `db.ops_act.audit(conn, action, target, actor_id, at, ok, result)` (`action` ∈ `ai_lock, ai_unlock, cap_up, share_off, share_on, lock, unlock`; `result` = `kind`; target của link không phải token đầy đủ).
- Nâng trần: trần hiệu lực = `AI_DAILY_BUDGET_USD` × 1,5 trong ngày đã nâng, tính theo setting lúc đọc **[mặc định lượt 3]**; không ghi `settings`, không ghi `settings_audit`.

## 7. `ai/ai_budget.py`

- `daily_budget_usd(now=None) -> float`: trần hiệu lực của ngày VN chứa `now`. Dùng ở `_check` (system), mốc 80% trong `settle`, `admin_cap` trong `_block_notices`, và `db/ops_stats.ai_days` (`budget_usd`) — **tệp `db/ops_stats.py` nằm ngoài danh sách lượt 3, cần điều phối cho phép** (test `test_opsact_r3_overrides.py::test_the_report_shows_the_raised_budget`).
- `_check`: người (`tid` > 0, không miễn) bị `ai_locked` → lý do `locked`; `_block_notices` với `locked` không xếp tin, không `_claim`, không đặt `_MUTED_HIT` (im lặng như `new`). `blocked_reason` trả `locked`.
- `share_context(token=None)`: nhớ token trong contextvar. `_check` với vai `share` và `share_disabled(token)` → lý do `share_off` (im lặng). `reserve` ghi `ai_calls.share_token` (cột mới, `_migrate` ALTER) = token khi vai `share`, NULL khi khác.

## 8. Các tệp khác

- `ai/translate.py`: `public_visitor(client_ip, token=None)` → `share_context(token=token)`.
- `webapp/share.py`: `render_share_page` gọi `translate.public_visitor(client_ip, token=token)` (một dòng).
- `db/spam.py`: `admin_lock(broker_id, actor, now=None, path=None)` (ban: `banned=1, muted_until=0`, giữ `last_strike_at`, `strikes`; chưa có dòng thì tạo với `last_strike_at` NULL) · `admin_unlock(...)` (`banned=0, muted_until=0, strikes=0`). Kiểm admin trong hàm; ghi `spam_events` (`admin_lock`/`admin_unlock`) và `ops_admin_audit`. `kind`: `ok` · `not_admin` · `already` · `not_locked`. Người bị khoá thấy câu chặn có sẵn của `is_muted_or_banned`.
- `db/settings.py` REGISTRY: `AI_SHARE_DAILY_USD` (float 1.0), `AI_NEW_BROKER_DAILY_USD` (float 1.0), `AI_NEW_BROKER_DAILY_CAP` (int 30), nhóm `system`.

## 9. Chỗ spec.md chưa khớp code / còn ngỏ (báo điều phối)

1. Mục 4 "báo cáo dùng trần hiệu lực" chạm `db/ops_stats.py` (không có trong danh sách tệp lượt 3).
2. S06 "báo cáo chờ duyệt" chưa có nút nào ở lượt 3 → hoãn tới lượt 5 (Ẩn căn), theo luật 0.4.
3. S04 tắt dịch một link không mở lại dịch cho link khác trong ngày (trần /s/ đã chạm); chỉ chặn link đó tiêu tiếp.
