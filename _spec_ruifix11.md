# RUIFIX11 — câu hỏi "lưu ghi chú hay tạo yêu cầu" không sống quá việc khách làm tiếp (Opus vòng 0, 11/11/2026)

Nguồn: cổng RUIFIX10 ghi nhận hai chỗ còn hở ở mục 4 của `_spec_ruifix10.md`. Chỉ sửa `feat_renter.py`
(không đụng `renter_debrief.looks_like_new_request`, `_consume_text`, `demand_ai`, `renter_text`).

**Hiện trạng (main 9afb7ca):** `feat_renter.on_text` giữ văn bản ở `context.user_data["debrief_note_or_request"]`,
nút là `rb:nq:s` / `rb:nq:n` (cố định, không mã). `on_callback` nhánh `nq` lấy bất cứ văn bản nào đang giữ.
`/start`, `/my`, `/cancel` và luật "nút khác xoá chờ ghi chú" của RUIFIX9 chỉ xoá `debrief_note`, không xoá
`debrief_note_or_request`.

## 1. Rời câu hỏi thì văn bản giữ bị xoá
- `/start`, `/my`, `/cancel` xoá `debrief_note_or_request` cùng chỗ đang xoá `debrief_note`.
- Nút khác: theo đúng luật RUIFIX9 — nút nào làm hết chờ ghi chú thì cũng xoá văn bản giữ (ví dụ "Căn tiếp ›",
  "Xong"). Hai nút của chính câu hỏi `nq` không tính là "nút khác".
- Bấm một trong hai nút của câu hỏi sau đó → `query.answer` câu `stale` ("Nút này không còn hiệu lực."), không
  lưu ghi chú, không gọi `_consume_text`, không nhắn gì thêm.

## 2. Mỗi câu hỏi một mã
- Lúc hỏi, sinh một mã ngắn (người code chọn cách sinh, ví dụ 6 ký tự ngẫu nhiên) lưu cùng văn bản giữ; hai nút
  mang mã đó, ví dụ `rb:nq:s:<mã>` / `rb:nq:n:<mã>`. callback_data ≤ 64 byte UTF-8.
- Bấm nút có mã khác mã đang giữ (câu hỏi cũ hơn), hoặc nút không có mã (tin gửi trước bản này: `rb:nq:s`,
  `rb:nq:n`) → `stale`; **không** lấy và **không** xoá văn bản đang giữ (câu hỏi mới vẫn bấm được).
- Mã khớp → chạy y như RUIFIX10 (lưu ghi chú qua `_save_debrief_note`; tạo yêu cầu qua `_consume_text`), rồi xoá
  văn bản giữ (bấm lần hai → `stale`).

## Test
`tests/acceptance/ruifix11/test_rf11_note_or_request_expiry.py` (harness `rf11_harness.py`, mượn thế giới RUIFIX10):
- 1: `/start`, `/my`, `/cancel` × nút lưu/tạo (6 ca); nút "Căn tiếp/Xong" × lưu/tạo (2 ca).
- 2: nút câu hỏi cũ (lưu, tạo) là `stale` và câu hỏi mới vẫn lưu đúng văn bản mới; hai câu hỏi khác callback_data,
  ≤ 64 byte; nút không mã là `stale`.
- Canh: nút của câu hỏi hiện tại lưu được; "Tạo yêu cầu mới" trả lời y như gõ thường (RUIFIX10 4d);
  bấm cùng nút hai lần → lần hai `stale`.
Kiểm ý (G10): ghi chú đọc từ bảng `renter_debrief`, nút tìm theo nhãn `renter_text`, "hết hạn" là kind `stale`
có sẵn; định dạng mã tự do.

## Ngoài phạm vi
- Khách gõ tin khác khi câu hỏi còn treo (không trong lúc chờ ghi chú): tin đi đường thường, câu hỏi vẫn bấm được.
- Hạn theo thời gian của câu hỏi; mất khi bot khởi động lại (user_data) — như RUIFIX10.

## Đỏ / xanh trên 851598e (vòng 0)
ruifix11: 12 đỏ / 3 xanh. Đỏ đúng lý do: 1 × 8 (sau /start, /my, /cancel, "Căn tiếp" nút lưu vẫn lưu văn bản cũ,
nút tạo vẫn trả câu `open_need_first`); 2 cũ × 2 (nút câu hỏi cũ lưu văn bản MỚI "studio Hải Châu 8tr" / chạy
luồng yêu cầu); 2 mã (hai câu hỏi cùng `rb:nq:s`/`rb:nq:n`); 2 không mã. Canh 3/3 xanh.
Chạy chung với ruifix10 + renterui4 guards + s9 messages: 12 đỏ / 60 xanh (chỉ đỏ ở ruifix11).
