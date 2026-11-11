# RUIFIX8 — việc nhỏ còn lại của luồng khách (Opus vòng 0, 11/11/2026)

Chủ dự án vắng, đã nói "làm luôn": các mặc định dưới đây do cổng chọn theo code thật, có thể đổi sau.
Test chấp nhận: `tests/acceptance/ruifix8/` (R21: người code không sửa test). Luật chung: G10 (kiểm ý,
không kiểm nguyên câu), bot = web (một hàm dùng chung), codex_rules R1–R26.

## 1. Tin hỏi "căn X giờ thế nào?" mở được màn web /v2/deal
- **Hành vi:** tin deal_check của bot giữ 3 nút trả lời một chạm. Thêm một nút mở mini app tới màn của đúng căn đó:
  `/v2/deal/<request_id>/<home_key>`, với `home_key = renter.offer_code(request_id, "home", listing_id)`. Đây đúng là
  màn mà startapp `dc_<tail>_<home>` đã dẫn tới.
- **Tập căn mà màn tìm được** (`renter_deal_screen._find`): hôm nay màn chỉ thấy căn có buổi xem `booked` đã qua
  1 giờ, mượn từ màn hỏi sau buổi xem. Câu hỏi deal_check lại được gửi cho mọi căn trong shortlist của khách, với
  môi giới đã được mở liên hệ (`rented_by_candidates`, `flag_other_card`). Chuyện này xảy ra cả khi môi giới báo
  "đã thuê" trước ngày xem.
  **Mặc định:** màn tìm được căn khi căn đó nằm trong `renter_shortlist` của yêu cầu, và môi giới của căn có
  `contact_released_at` khác rỗng. Không xét trạng thái buổi xem hay giờ xem. Quyền vẫn kiểm như cũ: đúng khách,
  đúng mã căn.

## 2. Màn phản hồi sau buổi xem: tải lại sau lỗi 409 không hỏi lại căn cũ (M22)
- **Hành vi:** `load()` trong `pages-debrief.js` phải xoá căn đang xem (`active = null`). Sau khi tải lại, màn đi
  theo căn kế tiếp mà máy chủ trả về.
- **Ca kiểm:** khách đang ở bước T1 của căn A trên web. Trong lúc đó khách trả lời T1 của A trong bot là "còn đang
  nghĩ", nên chuỗi câu hỏi của A kết thúc. Khách bấm tiếp trên web thì nhận 409 và màn tải lại. Màn phải hỏi
  căn B, không hỏi lại A. Đột biến M22 làm test này đỏ; nếu không đỏ thì không còn đột biến tương đương.

## 3. Tiêu đề màn chọn giờ của môi giới: số nhiều tiếng Nga đúng
- **Mặc định:** thêm một hàm chung `renter_text.pick_title_text(n, lang)`, cùng kiểu với `notice_proposals_text`
  (tiếng Nga dùng `post_template._ru_count_form`; ngôn ngữ khác giữ nguyên câu `pick_title` hiện tại). Máy chủ gửi
  tiêu đề đã điền số trong dữ liệu màn chọn giờ; `pages-schedule.js` vẽ thẳng tiêu đề đó, không tự điền `{n}`.

## 4. Bộ đọc ngân sách (chung cho đường khách thuê và đường môi giới)
- "under 50m walk to the beach", "less than 200m to the beach": "m" đi kèm chữ chỉ khoảng cách (walk, to the
  beach/sea, from) là mét, không phải ngân sách. "under 15m" đứng riêng vẫn là trần giá 15tr.
- Tiếng Anh "fee", "service fee", "management fee" + số tiền được đối xử như "phí" tiếng Việt: không thành ngân sách.
  Giá thuê ghi kèm trong câu vẫn được giữ, ví dụ "service fee 500k, 12m per month" ra 12tr. Chữ có chứa
  "fee" như "coffee" không bị tính là phí. (Đo 11/11: phần "fee" đã đúng trên main, test chỉ làm ca canh.)

## 5. Yêu cầu cũ chưa có mong muốn mềm
- **Mặc định:** `renter.migrate()` (chạy lúc khởi động và ở mọi màn khách) điền một lần cho khách ảo của các yêu
  cầu còn mở những trường đang trống. Gồm `want_amenities`, `want_views`, `want_lease_type`, `needs_foreigner_ok`,
  `needs_ev`, `lease_months`, `move_in_date`, lấy từ `parsed_fields` của chính yêu cầu, qua cùng hàm
  `sync_virtual_client`. Chạy lại nhiều lần thì kết quả như nhau. Yêu cầu không có mong muốn thì vẫn rỗng.
  Khách không cần sửa gì.
- Kiểm trên cả hai đường ghép: tiêu chí lead (`match.request_criteria`) và xếp hạng phía môi giới
  (`matching.responder_candidates`).

## 6. Nút "Gõ thêm ghi chú" trong bot sau khi khách chấm căn
- **Hiện trạng:** nút đang mở `/v2/debrief/<id>`. Màn đó mở vào căn kế tiếp hoặc vào phần tóm tắt, nên không có chỗ
  ghi chú cho căn vừa chấm. Coi như nút chưa có đường xử lý thật.
- **Mặc định:**
  - Nút thành nút bấm trong bot (callback) mang mã căn.
  - Khi khách bấm, bot nhắn mời gõ ghi chú.
  - Tin chữ kế tiếp của khách (giữ trạng thái chờ trong 10 phút) được lưu thành ghi chú của căn đó, qua hàm chung
    `renter_debrief` mà web cũng dùng, giới hạn 500 ký tự như web. Lưu xong bot báo đã ghi.
  - Tin chữ gửi khi chưa bấm nút thì không thành ghi chú.
