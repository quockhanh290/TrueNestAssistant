# ZALOLISTEN — cầu Zalo bản thử im lặng không nhận tin, restart làm mất phiên (24/11/2026)

## Đo trên VPS (24/11, chỉ đọc)
- **11:44** ghép QR thành công: "Logged in as", rồi "listening". Sau đó Khanh gửi mã từ tài khoản khác: không có phản hồi, không có dòng log nào; tiến trình có 0 kết nối TCP ra ngoài (`ss`).
- **Cơ chế** (đã xác minh trong zca-js 2.2.0, `dist/apis/listen.js:98-140`):
  - `bridge.js` gọi `api.listener.start()` không có `retryOnClose` và không nghe `connected/disconnected/closed/error`;
  - websocket đóng thì zca-js chỉ phát `closed`, không nối lại. Cầu vẫn sống nhưng điếc, không để lại dấu.
  - Mã đóng trong zca-js: 1000 ManualClosure, 1006 AbnormalClosure, 3000 DuplicateConnection, 3003 KickConnection.
- **11:57** restart:
  - `checkUpdate` có chạy ("new version"), tức là tệp phiên tồn tại và login bằng phiên lưu đã chạy; không có "Logged in" sau đó;
  - `zalo-credentials.json` bị xoá vì nhánh catch trong `main()` nuốt lỗi.
  - Vì sao Zalo từ chối: THIẾU BẰNG CHỨNG, vì lỗi không được ghi.
- Proxy: không có biến `*_PROXY`, unit không chặn mạng.
- zca-js 2.3.0/2.4.0: ghi chú phát hành không nói về listener/login, chỉ có "fix: unhandle 551 cmd in listen" ở 2.3.0. Lượt này không nâng.

## Sửa: module thuần mới `zalo_bridge/session.js` + nối trong `bridge.js`

- **L1 `errorTag(err) -> string`**
  - Gồm tên lỗi, thêm `:<code>` nếu có; với `ZaloApiError` thêm `: <message>` cắt 80 ký tự.
  - Không bao giờ chứa cookie, imei, userAgent, uid, số điện thoại hay nội dung tin: chỉ dùng name/code/message của chính lỗi.
- **L2 `classifyLoginError(err) -> "rejected" | "retry"`**
  - `rejected` chỉ khi từ chối xác thực rõ ràng: `name === "ZaloApiError"` và message là một trong `"Đăng nhập thất bại"`, `"Missing required params"`, `"Khởi tạo ngữ cảnh thất bại."`.
  - Mọi lỗi khác là `retry`: lỗi mạng (`ECONNRESET`, `ETIMEDOUT`, `ENOTFOUND`, `EAI_AGAIN`, `fetch failed`...) và lỗi lạ.
- **L3 `loginSaved(zalo, credPath, deps) -> Promise<{api} | {status, tag}>`**, `deps = { fs, now }`
  - Đọc JSON tệp phiên, gọi `zalo.login(creds)`. Được thì trả `{ api }`.
  - JSON hỏng coi là `rejected`.
  - Lỗi `rejected`:
    - đổi tên tệp thành `zalo-credentials.bad-<YYYYMMDDTHHMMSS>.json` (theo `now()`, giờ UTC), cùng thư mục, chmod 0600;
    - xoá mọi `zalo-credentials.bad-*.json` khác, chỉ giữ 1 bản;
    - trả `{ status: "rejected", tag }`.
  - Lỗi `retry`: không đụng tệp, trả `{ status: "retry", tag }`.
- **L4 `backoffMs(attempt)`** = 5 000 × 2^attempt, trần 300 000: 0 → 5 s, 1 → 10 s, …, từ 6 trở đi → 300 s.
- **L5 `watchListener(api, deps)`**, `deps = { log, notifyOps, now, setTimer, setIntervalFn, clearIntervalFn }`
  - Gắn handler `connected`, `disconnected`, `closed`, `error` lên `api.listener`, rồi gọi `api.listener.start({ retryOnClose: true })`.
  - Log một dòng mỗi sự kiện: `zalo listener connected` / `zalo listener disconnected code=<n>` / `zalo listener closed code=<n>` / `zalo listener error <errorTag>`. Không in reason thô, id hay nội dung.
  - `closed` mã 3000 hoặc 3003: `notifyOps("Cầu Zalo bị ngắt (đăng nhập Zalo Web ở nơi khác?) — mã <code>")`, và KHÔNG tự nối lại (nối lại sẽ đá phiên của người dùng).
  - `closed` mã khác: gọi lại `api.listener.start({ retryOnClose: true })` sau `backoffMs(n)`, với n là số lần closed liên tiếp tính từ 0; `connected` đặt lại n = 0.
  - Canh 2 phút:
    - kiểm mỗi 30 s; nếu từ lúc `start` hoặc lần mất kết nối gần nhất đã quá 120 000 ms mà chưa `connected` thì `notifyOps("Cầu Zalo không có kết nối tới Zalo quá 2 phút — mã <code cuối hoặc none>")`;
    - mỗi lần mất chỉ báo một lần; `connected` đặt lại.
  - Trả `{ stop() }` để dừng hẹn giờ.
- **L6 `bridge.js`**
  - `startListening` dùng `watchListener` thay cho `api.listener.start()`; giữ nguyên handler `message`/`undo`.
  - `main()` dùng `loginSaved`:
    - có `{api}`: paired;
    - `rejected`: trạng thái unpaired, và tin ops `"Cầu Zalo mất phiên đăng nhập (<tag>). Mở Quản trị › Cầu Zalo để quét mã mới."`;
    - `retry`: log `zalo saved login failed <tag>, retry in <s>s`, rồi thử lại theo `backoffMs`. Không nhắn ops mỗi lần; chỉ nhắn một lần khi đã 3 lần liên tiếp `retry`, kèm tag.
  - `bridge.js` không còn chỗ nào xoá tệp phiên (`unlinkSync(CRED_PATH)`).

## Không làm
- Không nâng zca-js.
- Không đổi `pairing.js`, `qrserver.js`, `qrlogin.js`.
- Không chạm VPS.

## L7 — Zalo đòi xác thực tài khoản phụ (điều phối thêm 24/11, theo lời Khanh "Chắc vì zalo bắt xác thực tk")
Đo zca-js 2.2.0: không có mã hoặc sự kiện "checkpoint" riêng. Phiên lưu bị từ chối ra một trong hai dạng:
- `ZaloApiError("Đăng nhập thất bại")`: mã lỗi gốc của Zalo bị bỏ, không phân biệt được với cookie hết hạn;
- `ZaloApiError("Failed to fetch server info: <error_message của Zalo>")`: mang nguyên câu của Zalo.
Websocket đóng kèm `reason`.

Luật:
- **`scrub(text)`**: mọi dãy ≥ 6 chữ số → `<num>`. `errorTag` áp `scrub` lên message trước khi cắt 80 ký tự. Mọi chữ lấy từ Zalo (message, reason) chỉ được vào log hoặc tin ops sau khi qua `scrub`.
- **`needsVerification(text)`**: đúng khi text khớp `/xác thực|xac thuc|verif|checkpoint/i`.
- **`VERIFY_NOTICE`** = `"Zalo yêu cầu xác thực tài khoản phụ: mở app Zalo trên điện thoại hoàn tất xác thực rồi quét QR lại."`
- **`classifyLoginError`**: `ZaloApiError` có message khớp `needsVerification` thì là `rejected`. `loginSaved` trả thêm `verify: true` trong trường hợp này; các trường hợp khác không có khoá `verify`.
- **`bridge.js`**:
  - `rejected` có `verify` → tin ops là `VERIFY_NOTICE + " (" + tag + ")"`;
  - còn lại giữ tin "mất phiên (<tag>)".
- **`watchListener`**:
  - `closed` với `reason` khớp `needsVerification` (mọi mã) → `notifyOps(VERIFY_NOTICE)` và KHÔNG tự nối lại;
  - log vẫn chỉ ghi mã, không ghi reason.
- **Không đăng nhập trùng**: vòng thử lại phiên lưu trong `main()` dừng ngay nếu trong lúc chờ admin đã ghép QR (qrState về `paired`). Không được có hai phiên hay hai listener cùng lúc.
- **README `zalo_bridge/README.md`**, mục Run: thêm câu "Tài khoản phụ phải xác thực xong (số điện thoại, giấy tờ nếu Zalo đòi) trước khi quét QR; Zalo đòi xác thực giữa chừng sẽ đá phiên web."
