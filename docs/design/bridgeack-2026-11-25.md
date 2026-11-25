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
- Đột biến: báo mọi tin (A2 đỏ), bỏ try quanh gửi (A7 đỏ).
  Đo 25/11 trên 93b0ef7b: bỏ cả hai chốt (kiểm lô vừa mở + dấu `S.acks`) -> A2, A3, A6, A7 đỏ; bỏ một chốt -> 10/10 xanh
  vì chốt kia vẫn chặn. Bỏ dấu lưu state KHÔNG làm A6 đỏ: lô đang gom đã lưu qua storeState nên sau khởi động lại
  tin kế tiếp không mở lô mới. Dấu `S.acks` là lớp phòng thừa, giữ lại; A6 vẫn giữ hành vi "không báo lần hai".

## Lượt 2 (25/11 tối, điều phối giao từ thử Zalo thật) — test tests/test_bridgeack_fix_25_11.py
- Q1 thẻ mới vào hàng chờ khi cầu mở: câu báo hàng chờ đi qua cầu + gửi lại thẻ đang chờ (đủ nút), trừ khi nhánh khôi phục sau khởi động vừa gửi.
- Q2 tin từ cầu mang mã giả (≥ 2^31, `feat_bridge._update_ids`): trả lời trích câu hỏi môi giới đã trích, không trích mã giả.
  Tin gõ thật trên Telegram giữ trích như cũ. MockBot (tests/test_flows.py) từ chối reply_to mã không tồn tại như Telegram.
- Q3 câu hỏi trường thiếu không lặp "Căn" khi tên căn đã bắt đầu bằng "Căn".
- Q4 câu hỏi `ask_field` trả lời vào một tin bot đã chuyển qua cầu thì trích quote_ref của tin đó, trước khi lùi về nguồn mới nhất.
- Đột biến: đảo từng sửa -> đúng test đó đỏ (4/4).
- Sau deploy staging: dòng báo tới Zalo ≤ 3 giây kể từ tin đầu tiên (đo bằng `bridge ack ms=` + giờ tin Zalo).
