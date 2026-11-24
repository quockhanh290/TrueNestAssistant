# Zalo Intake Bridge v2

> **23/11/2026 (Khanh): luồng đã đổi, các mục bên dưới về lưu nháp / GỘP-MỚI / HUY / thẻ "Gửi duyệt" không còn đúng.** Cầu chỉ gom đợt tin rồi giao cho bot (`bridge_save.forward_to_bot` → hàng outbox `bridge_forward`). Bot đăng lại tin gốc vào chat của môi giới và cho nó đi đúng luồng nhận tin forward sẵn có (`intake/feat_bridge.py`): đọc tin, hỏi trùng, tách căn, thẻ tóm tắt. Căn chỉ vào kho khi môi giới bấm lưu trên thẻ trong Telegram. Test: `tests/test_bridges_draft_23_11.py`.

> **BRIDGEQA 23/11:** phiên hỏi-đáp sống 30 phút; chữ và lựa chọn của bot được gửi lại dưới dạng danh sách đánh số ngay trong Zalo. Số hoặc câu trả lời ngắn quay về bot qua một worker Python JSON-lines chạy lâu dài (tự khởi động lại), không mở tiến trình cho từng câu.

Tài khoản Zalo **phụ** (không dùng tài khoản chính của Khanh) nhận tin
forward 1:1 từ broker. Khác v1 (chuyển tiếp về Telegram), v2 **tự lưu
thẳng vào kho**: tin được gom thành đợt bởi batching engine, đợt đóng
là lưu ngay dạng nháp — broker tự review/xoá/sửa trong kho của họ.
Spec: `BRIDGE_V2.md`.

## Flow

```
broker forward (text/ảnh rời nhau, mọi thứ tự)
  -> zca-js -> normalize -> Batcher JS (batch.js) -> đợt đóng
  -> AUTO-SAVE qua save_cli.py -> bridge_save.py -> listing "draft"
  -> tin báo (quote tin gốc): "✅ Đã lưu vào kho: 2PN Sơn Trà 15tr + 3 ảnh"
Đợt chỉ-ảnh <=5 phút sau lần lưu trước -> hỏi GỘP / MỚI (quote)
  GỘP = thêm ảnh vào căn vừa rồi | MỚI = lưu căn riêng
  10 phút không trả lời -> lưu riêng.
HUY (<=10 phút) = huỷ lần lưu gần nhất. HUY LINK = huỷ liên kết.
```

- Mọi tin báo đều quote tin gốc của broker.
- Lưu lỗi: retry outbox 60s/300s/900s, chỉ báo "đã lưu" khi lưu thật.
- State (đợt đang mở, pending, outbox) persist ở `data/bridge-state.json`.
- Chỉ lưu ẢNH; video/file được đếm và báo "bỏ qua" trong tin báo.
- Trùng căn: vẫn tạo mới; nghi trùng theo hash ảnh thì ghi chú trong
  tin báo để broker review.

## Files

| File | Vai trò |
|---|---|
| `bridge.js` | bootstrap zca-js (QR/credentials), normalize message, tick 1s |
| `core.js` | bộ não: auto-save, hỏi bổ sung, HUY, outbox — test độc lập được |
| `batch.js` | batching engine, port 1:1 từ `../whatsapp_bridge/batch.py` |
| `simulate.js` | bộ 46 case hành vi cho engine JS (`node simulate.js`) |
| `test_core.js` | unit test core với deps giả (`node test_core.js`) |
| `save_cli.py` | one-shot gọi `bridge_save.py` (lưu/append/undo) |
| `db_cli.py` | one-shot pairing (redeem/lookup/unlink) |
| `../bridge_save.py` | đường lưu backend dùng chung (gốc repo) |

## Run

```bash
npm ci --omit=dev --ignore-scripts
node bridge.js
```

Lần đầu chưa có `data/zalo-credentials.json`, cầu **không thoát**: nó chờ ở trạng thái chưa ghép. Admin mở mini app
**Quản trị › Cầu Zalo › Tạo mã QR**; mã QR chỉ nằm trong bộ nhớ cầu (nghe `127.0.0.1:ZALO_BRIDGE_PORT`, mặc định 8797,
cần header `X-Bridge-Key`), không ghi đĩa, không in log. Mở Zalo trên điện thoại bằng tài khoản **phụ**, vào Zalo >
trình quét QR và quét trong 60 giây. Mỗi lần bấm có tối đa 3 mã QR; hết lượt thì bấm Tạo mã QR lại. Khi quét thành
công, phiên được lưu với quyền `0600` và cầu bắt đầu nghe tin, không cần khởi động lại.

Tài khoản phụ phải xác thực xong (số điện thoại, giấy tờ nếu Zalo đòi) trước khi quét QR; Zalo đòi xác thực giữa chừng sẽ đá phiên web.

Nếu phiên đã lưu hết hiệu lực, cầu xoá tệp phiên hỏng, về trạng thái chưa ghép và bot ops nhắn admin (chữ, không ảnh):
"Cầu Zalo mất phiên đăng nhập. Mở Quản trị › Cầu Zalo để quét mã mới." Chưa xác minh việc quét QR từ ảnh trong thư
viện trên cùng một điện thoại; cần thử bằng máy thật.

## One-time bot wiring (Khanh, trong bot.py)

```python
import feat_zalo
app.add_handler(CommandHandler("linkzalo", feat_zalo.cmd_linkzalo))
app.add_handler(CommandHandler("unlinkzalo", feat_zalo.cmd_unlinkzalo))
```

Broker chạy `/linkzalo` trong bot rồi gửi mã `ZN-XXXXXX` cho tài khoản
Zalo nhận tin 1 lần duy nhất.
