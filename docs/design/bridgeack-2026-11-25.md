# BRIDGEACK — cầu Zalo báo "đã nhận" ngay (Khanh quyết 25/11/2026 tối)

## Vì sao
Thử thật 25/11 21:19 VN: môi giới gửi chữ + 8 ảnh qua Zalo, 37 giây sau mới có thẻ tóm tắt, suốt quãng đó Zalo im.
Mốc đo (log + DB staging): 21:19:05 gửi → 21:19:26–30 bot nhận đủ (chuyển 3,6 s) → AI 4,4 s → 21:19:42 thẻ ra Zalo.
Đọc code: lô đóng khi im 15 s (`Batcher.silence`) hoặc 3 s sau ảnh cuối khi đã có giá (`quickClose`), rồi tải ảnh tuần tự.
Chưa tách được bao nhiêu giây là chờ gom, bao nhiêu là tải ảnh, nên thêm log mốc (mục L).
Quyết định sáng 25/11 (bỏ câu "Đã chuyển sang Telegram…") giữ nguyên; Khanh chọn thêm MỘT dòng ngắn khi nhận.

## Yêu cầu (zalo_bridge/core.js)
- A. Khi một tin làm MỞ lô mới (`Batcher._open`), gửi ngay `ACK_TEXT` (xuất từ core.js) qua
  `deps.send(sender, ACK_TEXT, quote)`, quote = quoteData của chính tin đó (raw.quoteData) hoặc null.
  Gửi trong cùng `handleMessage`, không chờ tick.
- `ACK_TEXT = "⏳ Em đã nhận, đang đọc tin…"`: không xưng hô (cầu không biết môi giới chọn anh/chị/bạn), ≤ 60 ký tự.
  Không có số ảnh vì lúc mở lô chưa biết.
- Mỗi lô đúng một lần, kể cả khi cầu khởi động lại giữa lô (đánh dấu lưu trong state qua storeState).
- Không báo khi không mở lô: câu trả lời qua cầu (answerToBot ok), chuyện phiếm ngắn (ignore_chat), mã liên kết,
  chưa liên kết, từ khoá LUU/BO/HUY LINK.
- Gửi lỗi: ghi log, không ném lỗi ra ngoài, không thử lại; lô vẫn gom/chuyển bình thường.
- L. Log mốc (không mã tin, không id Zalo, không nội dung, không URL):
  - `bridge gather start batch=<seq>`
  - `bridge ack batch=<seq> ms=<từ lúc vào handleMessage tới lúc gửi xong> ok=<1|0>`
  - `bridge gather end batch=<seq> reason=<silence|complete|hardcap|split|save_kw> photos=<n> waited_ms=<(now()-started_at)*1000>`
  - mỗi ảnh khi tải: `bridge photo <i>/<n> ms=<thời gian tải> ok=<1|0>`
- Không đổi luật gom (silence/quickClose), không đổi Python, không đổi WhatsApp (ngoài phạm vi lượt này).

## Cổng
- `node tests/test_bridgeack_zalo_25_11.js` 10/10 (đo trên 57d8bde0: 9/10 đỏ, A4 là chốt chặn).
- Test cầu cũ (`node zalo_bridge/test_core.js`, `node tests/test_bridgefix_zalo_25_11.js`, `tests/test_zalo*`,
  `tests/test_bridge*`) không đỏ thêm; tầng nhanh xanh.
- Đột biến: báo mọi tin (A2/A4 đỏ), bỏ đánh dấu lưu state (A6 đỏ), bỏ try quanh gửi (A7 đỏ).
- Sau deploy staging: dòng báo tới Zalo ≤ 3 giây kể từ tin đầu tiên (đo bằng `bridge ack ms=` + giờ tin Zalo).
