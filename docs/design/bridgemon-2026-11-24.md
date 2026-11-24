# BRIDGEMON — canh cầu Zalo/WhatsApp qua bot ops (24/11/2026)

Khanh chọn "đủ cả 3 phần" và phương án **A**: cầu chỉ ghi trạng thái ra tệp; mọi tin báo, kể cả tin
đường hầm WA đổi địa chỉ, đi qua OPSACT (`account/ops_act.py`). Cầu không còn tự nhắn bot ops.
Nền: main sau khi gộp ZALOLISTEN (1f05533e) và DEPLOYFIX (1d411c88). DEPLOYFIX cho registry tên
`zalo-<env>` và `wa-<env>`, nên `valid_unit` của bot ops nhận được hai đơn vị này.

## Đã đo trước khi viết (đọc code)
- OPSACT chạy mỗi 5 phút (`truenest-ops-act@.timer`), dưới user `truenest`, được đọc/ghi
  `/var/lib/truenest/<env>`.
  - Một dấu hiệu = một khoá, `INSERT OR IGNORE`. Khoá đã có thì không báo lại.
  - Khoá biến mất khỏi bộ đọc thì dòng thành `stale`, và hiện **không có tin "đã ổn"**.
  - Bộ đọc ném lỗi thì không làm `stale` gì cả (không đo được ≠ đã hết).
- Nút khởi động lại đi đúng một đường:
  - `ACTIONS` trả `{"run": {"op", "target"}}`;
  - `ops_bot.on_act_callback` kiểm `RUN_TARGETS`, rồi kiểm `.ok` (xác nhận 60 s);
  - rồi `valid_unit(f"{target}-{env}")` (phải có trong registry), rồi `opsctl restart <unit>`.
  - `act()` chỉ nhận admin (`config.is_admin`).
- Cầu Zalo hiện tự nhắn bot ops ở 5 chỗ (ZALOLISTEN): bị đá 3000/3003, quá 2 phút không kết nối,
  đòi xác thực, mất phiên, thử lại phiên lưu 3 lần. Đường hầm WA tự nhắn khi đổi địa chỉ
  (`whatsapp_bridge/tunnel_notify.py`).
- `truenest-wa@staging` đang tắt (chưa có khoá WA). Đường hầm `truenest-tunnel-wa@staging` đang chạy.

## Lượt 1 — phía cầu (Node + `tunnel_notify.py`)

### M1 `zalo_bridge/status.js` (mới, thuần, CommonJS)
`createStatus({ path, now, fs })` → `{ set(state, extra), beat(), snapshot() }`.
- **Tệp JSON** (ghi nguyên tử: `.tmp` rồi `rename`, chmod 0600):
  `{"v":1,"state":S,"since":<giây>,"updated_at":<giây>,"code":<chuỗi|null>,"tag":<chuỗi|null>}`.
  - Giây là `Math.floor(now()/1000)`.
  - `code` là mã đóng websocket dạng chuỗi.
  - `tag` là `errorTag` (đã qua `scrub`).
  - Không có khoá nào khác: không id, số điện thoại, cookie hay nội dung tin.
- **`S`** là một trong `connecting`, `connected`, `retrying`, `unpaired`, `lost`, `verify`, `kicked`.
  Trạng thái khác thì ném lỗi.
- **`since`:**
  - `set` cùng trạng thái đang có thì giữ `since`, chỉ đổi `code`/`tag`/`updated_at`.
  - Lúc tạo, `createStatus` đọc tệp cũ. Lần `set` đầu tiên trùng trạng thái cũ thì giữ `since` cũ,
    để khởi động lại tiến trình không đẻ ra cảnh báo mới.
- **`beat()`** chỉ đổi `updated_at`; chưa từng `set` thì không ghi gì.
- **Lỗi ghi** (đĩa, quyền) bị nuốt. `status.js` không in gì ra console.

### M2 `session.js`
- `watchListener` thay `deps.notifyOps` bằng `deps.onState(state, code)`:
  - `start` → `onState("connecting", null)`;
  - `connected` → `onState("connected", null)`;
  - `disconnected` → `onState("connecting", code)`;
  - `closed` có reason đòi xác thực → `onState("verify", code)`, không nối lại;
  - `closed` mã 3000/3003 → `onState("kicked", code)`, không nối lại;
  - `closed` mã khác → `onState("connecting", code)` rồi nối lại có lùi thời gian như cũ.
- Bỏ canh 2 phút trong cầu (`setIntervalFn`/`clearIntervalFn`, tin "quá 2 phút"): OPSACT tự tính
  từ `since`. `stop()` vẫn còn, không làm gì hại.
- Log giữ nguyên như ZALOLISTEN. `errorTag`, `scrub`, `classifyLoginError`, `loginSaved`,
  `backoffMs`, `VERIFY_NOTICE` giữ nguyên.

### M3 `bridge.js`
- Tạo `status = createStatus({ path: DATA + "/status.json", now: Date.now, fs })`.
- Gọi `status.beat()` mỗi 30 s từ lúc khởi động, cả khi chưa ghép.
- Không có tệp phiên lúc khởi động → `set("unpaired")`.
- Vòng phiên lưu:
  - mỗi lần thử lại → `set("retrying", { tag })`;
  - `rejected` có `verify` → `set("verify", { tag })`;
  - `rejected` thường → `set("lost", { tag })`.
- QR ghép xong hoặc login ok → `startListening`; từ đó `watchListener` đẩy trạng thái qua `onState`.
  Ghép QR thất bại → `set("unpaired")`.
- **Không còn nhắn bot ops:**
  - bỏ `notifyOps`, `OPS_BOT_TOKEN` và mọi `sendText(OPS_BOT_TOKEN, …)`;
  - `tgSend` (bot môi giới) giữ nguyên.

### M4 `whatsapp_bridge/tunnel_notify.py`
- `handle_line(line, state_path)`: gặp địa chỉ mới thì chỉ ghi tệp `tunnel_url` (0600), không nhắn.
- Ghi hỏng (`OSError`) thì giữ trong bộ nhớ như DEPLOYFIX và in cảnh báo ra stderr.
- Bỏ `notify_ops` và mọi gọi `admin_notify`.

## Lượt 2 — phía bot ops (Python)

### M5 `account/ops_signals_bridge.py` (mới; thêm vào `ops_act.MODULES`)
- **Đường dẫn:** thư mục cầu là `os.environ["OPS_BRIDGE_DIR"]` nếu có, không thì
  `/var/lib/truenest/<env>/bridge`. Zalo đọc `zalo/status.json`; WA đọc `wa/tunnel_url`.
- **Đơn vị lấy từ registry của env:** tệp `os.environ.get("OPS_REGISTRY", "/etc/truenest/registry.toml")`,
  khối `[[service]]` có `env` đúng và `name` là `zalo-<env>` / `wa-<env>` (cùng cách `ops_report._services`).
  Cầu không có trong registry của env thì không có dấu hiệu và không có dòng.
- **Đọc systemd:** `systemctl show -p UnitFileState -p ActiveState -p SubState -p NRestarts
  -p StateChangeTimestampMonotonic <unit>`, đọc dạng `Khoá=Giá trị` theo tên khoá, không theo thứ tự
  dòng. Gọi qua `_run` (danh sách đối số, không shell) để test giả được.
- **Đơn vị không `enabled`** thì không có dấu hiệu nào cho cầu đó (WA đang tắt thì im).
- **Bốn bộ đọc trong `READERS`:**

| Bộ đọc | Khi nào có dấu hiệu | Khoá (ổn định trong một lần sự cố) |
|---|---|---|
| `bridge_conn` | Zalo: `state` ∈ {`connecting`, `retrying`} và `now − since > 120` | `bridge_conn:zalo:<since>` |
| `bridge_session` | Zalo: `state` ∈ {`lost`, `verify`, `kicked`, `unpaired`} | `bridge_session:zalo:<state>:<since>` |
| `bridge_service` | (a) `ActiveState` ∈ {`failed`, `inactive`}; (b) Zalo đang `active` mà `now − updated_at > 180` (treo); (c) khởi động lại liên tục: `NRestarts` tăng ≥ 3 trong 15 phút | (a) `…:<cầu>:dead:<StateChangeTimestampMonotonic>`; (b) `…:zalo:hung:<updated_at>`; (c) `…:<cầu>:loop:<loop_since>` |
| `bridge_tunnel` | tệp `wa/tunnel_url` có địa chỉ | `bridge_tunnel:wa:<12 ký tự đầu sha256 của địa chỉ>` |

- **Đếm khởi động lại (c):**
  - mẫu `(giờ, NRestarts)` lưu ở `admin_notify._alert_dir()/bridge-restarts-<env>.json`, giữ 30 phút;
  - ngưỡng: `NRestarts` hiện tại − `NRestarts` nhỏ nhất trong các mẫu có tuổi ≤ 900 s (tính cả mẫu đúng
    900 s) ≥ 3;
  - `loop_since` = giờ của mẫu nhỏ nhất đó lúc lần đầu đạt ngưỡng; giữ nguyên (khoá không trượt theo cửa
    sổ) tới khi 15 phút không tăng thì xoá.
  - `NRestarts` giảm (deploy/khởi động tay đặt lại) thì bắt đầu lại từ mẫu mới.
- **Tệp trạng thái thiếu hoặc hỏng:** `bridge_conn` và `bridge_session` ném lỗi; `bridge_service` chỉ bỏ
  phần kiểm treo (b), vẫn báo (a) và (c). OPSACT coi là "không đo được", không
  tạo và không đóng dấu hiệu; `/cau` ghi "chưa có trạng thái".
- **`data`** chỉ gồm `bridge`, `env`, `state`, `since`, `min`, `code`, `tag`, `n` (số lần khởi động lại);
  riêng `bridge_tunnel` có `url`. Không id, số hay nội dung tin.

**Chữ tin** (khung `_parts` 3 đoạn như các dấu hiệu khác):
- `bridge_conn`: "🔌 Cầu Zalo mất kết nối tới Zalo {min} phút ở {env} (mã {code|none})."
- `bridge_session`:
  - `lost`: "Cầu Zalo mất phiên đăng nhập ({tag}) ở {env}." Nên làm: quét mã mới.
  - `verify`: `VERIFY_NOTICE` nguyên văn của ZALOLISTEN.
  - `kicked`: "Cầu Zalo bị ngắt (đăng nhập Zalo Web ở nơi khác?) — mã {code}."
  - `unpaired`: "Cầu Zalo chưa ghép tài khoản ở {env}."
- `bridge_service`:
  - `dead`: "Cầu {Zalo|WhatsApp} ở {env} đã dừng."
  - `hung`: "Cầu Zalo ở {env} không ghi trạng thái {min} phút (treo?)."
  - `loop`: "Cầu {…} ở {env} khởi động lại {n} lần trong 15 phút."
- `bridge_tunnel` (chữ cũ của `tunnel_notify.py`, chuyển sang đây):
  "Đường hầm WhatsApp bản thử đổi địa chỉ: {url}/wa-webhook" + xuống dòng + "Vào Meta › WhatsApp ›
  Configuration › Webhook, sửa Callback URL thành địa chỉ trên rồi bấm Verify and save."

**Nút (`LABELS`):**
- `bridge_conn`, `bridge_session`, `bridge_service`: `("Khởi động lại cầu", "restart")`,
  `("Xem log", "logs")`. Thêm nút web_app `("Mở Quản trị › Cầu Zalo", {"web_app": {"url":
  WEBAPP_URL + "/v3/admin/zalo"}})` khi cầu là Zalo và `WEBAPP_URL` bắt đầu bằng `https://`.
- `bridge_tunnel`: `("Đã sửa trên Meta", "done")`, đóng tin.
- `restart` có xác nhận (`_action(..., True)`); `logs` thì không.
- `_target`: lấy `bridge` trong `data` qua bảng cố định `{"zalo": "zalo", "wa": "wa"}`; giá trị lạ thì
  `None` → "Chưa làm được".

**Tin "đã nối lại" (luật mới chung cho OPSACT):**
- Một module có thể khai `RESOLVED = {signal: fn(data, now, path) -> str | None}`.
- Trong `scan`, dòng chuyển `open → stale` **ở chính lượt quét này** mà đã báo
  (`notified_at > 0`) thì gọi `fn`. Có chữ thì gửi đúng một tin không nút; `None` thì im.
- Cầu dùng luật này cho `bridge_conn`, `bridge_session`, `bridge_service`:
  - chỉ trả "✅ Cầu {…} ở {env} đã nối lại (gián đoạn {phút} phút)." khi đọc lại thấy cầu đang tốt:
    Zalo `state == "connected"` và đơn vị `active`; WA thì đơn vị `active`;
  - còn lại trả `None`, vì dấu hiệu này mất có thể do đổi sang dấu hiệu khác, chưa phải đã nối.
- `bridge_tunnel` không có tin "đã nối lại".
- Dòng thành `stale` trong `act()` không gửi gì.

### M6 `deploy/vps/ops_bot/ops_bot.py`
- `RUN_TARGETS["restart"]` và `RUN_TARGETS["logs"]` thêm `"zalo"`, `"wa"`. Mọi kiểm khác giữ nguyên
  (`.ok`, `valid_unit`, chỉ admin). Không thêm lời gọi `systemctl` nào khác trong bot ops.
- Lệnh `/cau [env]`, `@admin_only`:
  - chạy `opsreport <env> bridges` và trả lời nguyên văn;
  - env mặc định như `/baocao`;
  - có trong `build_app` và `/help`.

### M7 `tgkit/ops_report.py`
- Lệnh con `bridges`: in `bridge_lines(env, now)` của M5, mỗi cầu một dòng, rồi thoát 0.
- Mẫu dòng:
  - "Zalo (staging): đã nối từ 09:12";
  - "Zalo (staging): mất kết nối 7 phút (mã 1006)";
  - "Zalo (staging): mất phiên, cần quét QR";
  - "Zalo (staging): Zalo đòi xác thực";
  - "Zalo (staging): dịch vụ dừng";
  - "Zalo (staging): chưa có trạng thái";
  - "WhatsApp (staging): chưa bật" hoặc "đang chạy".
- Cầu nào không có trong registry của env thì không có dòng; env không có cầu nào thì in
  "Không có cầu nào ở <env>.".
- `_ops_block` thêm đúng một dòng "• Cầu: " + các mô tả ngắn nối bằng "; ", sau dòng dịch vụ.
  Env không có cầu thì không thêm dòng.

## Thứ tự gộp
Lượt 1 bỏ tin trực tiếp của cầu. Gộp lượt 1 mà chưa có lượt 2 thì không còn tin nào về cầu.
Vì vậy **deploy hai lượt cùng lúc** (hoặc lượt 2 trước).

## Không làm
- Không đổi `pairing.js`, `qrserver.js`, `qrlogin.js`, trang Quản trị.
- Không nâng zca-js.
- Không chạm VPS.
- Không thêm đường `systemctl` mới trong bot ops ngoài `opsctl` qua `RUN_TARGETS`.
