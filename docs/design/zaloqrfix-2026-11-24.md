# ZALOQRFIX — mã QR Zalo không hiện trên Quản trị (24/11/2026)

Khanh thử bản thử 30dd2f29: bấm Tạo mã QR ở Quản trị › Cầu Zalo, không thấy mã.

## Đo được
- Log VPS: 10:55:56 `Got login version` → 10:57:36 `QR expired!` (đúng 100 s, hằng số của zca-js) → `Zalo pairing stopped:
  login_failed`. Webapp trả 200 cho `GET /api/admin/zalo/qr` mỗi 2 giây, trạng thái `pairing`, không có ảnh.
- zca-js trên VPS là 2.2.0 (`dist/apis/loginQR.js`, đọc chỉ đọc). Nó gọi callback với **một** đối số:
  `callback({ type, data, actions })`, enum `LoginQRCallbackEventType` = `QRCodeGenerated 0, QRCodeExpired 1, QRCodeScanned 2,
  QRCodeDeclined 3, GotLoginInfo 4`. Với `QRCodeGenerated`, ảnh nằm ở `data.image` (base64 đã bỏ tiền tố `data:image/png;base64,`).
  Sau khi quét + xác nhận, `Zalo.loginQR` gọi `callback({ type: GotLoginInfo, data: { cookie, imei, userAgent }, actions: null })`
  rồi trả `API`. Hết 100 s: `callback({ type: QRCodeExpired, data: null, actions: { retry, abort } })`.
- `zalo_bridge/bridge.js` (ZALOQR) viết callback kiểu `(event, data)`, so `event === LoginQRCallbackEventType.QR_GENERATED`
  (khoá không tồn tại → `undefined`) và đọc `data.qrCode` → **không bao giờ** gọi `onQr`, nên `qrState` không có ảnh.
- Lỗi thứ hai đang chờ sẵn: lưu phiên bằng `JSON.stringify(pairedApi.getContext())`, trong khi lần khởi động sau gọi
  `zalo.login(creds)` cần đúng `{ cookie, imei, userAgent }` (zca-js `zalo.js` dòng 41: thiếu một trong ba → lỗi).
- Vì sao test không bắt: `test_qr.js` Q2 chỉ đọc mã nguồn `bridge.js` bằng regex; không có test nào chạy hàm nối với zca-js.

## F1 Mô-đun mới `zalo_bridge/qrlogin.js` (thuần, test được)
`loginWithQr(zalo, EventType, onQr) -> Promise<{ api, creds }>`:
- gọi `zalo.loginQR({}, (event) => ...)` với **một** đối số `event`;
- `event.type === EventType.QRCodeGenerated` và `event.data.image` → `onQr(Buffer.from(image, "base64"))` (bỏ tiền tố
  `data:image/png;base64,` nếu còn); lỗi trong `onQr` không làm vỡ callback;
- `GotLoginInfo` → nhớ `creds = { cookie, imei, userAgent }` từ `event.data`;
- `QRCodeExpired` hoặc `QRCodeDeclined` → `event.actions.abort()` (promise của zca-js reject → `pair()` trả `login_failed`);
- chờ `onQr` xong rồi mới trả `{ api, creds }`; không có `creds` (zca-js không phát GotLoginInfo) → ném lỗi.
- Không ghi tệp, không log ảnh hay cookie.

## F2 `bridge.js` dùng `qrlogin.js`
- `startPairing`: `loginQR` của `pair()` gọi `loginWithQr(zalo, LoginQRCallbackEventType, onQr)` và giữ `creds`;
  `saveCredentials` ghi đúng `creds` (`{cookie, imei, userAgent}`) vào `CRED_PATH` quyền 0600. Bỏ `getContext`.
- Không đổi `pairing.js`, `qrserver.js`, webapp, mini app.

Test chấp nhận (viết trước, Codex không sửa): `zalo_bridge/test_qrlogin.js`.
