# S8 — hai tin chuẩn bị trước buổi xem (đặc tả 05/11/2026)

Quyết định: memory project-s8-pack-decisions-04-11; câu chữ .coord/clientbot/s8-wording-draft.md (bản tiếng Anh làm chuẩn, Khanh duyệt 05/11; ý giữ bản tiếng Việt duyệt 04/11). Luật chung: CLAUDE.md repo, D:\TrueNest\codex_rules.md, bot = web một hàm chung. Làm theo khuôn S9 (renter_notify.plan + outbox, renter_notice_log, renter_message_queue).

## Tin 1 — tối hôm trước
- Loại "notice:prep_evening". Gửi 20:00 giờ VN ngày trước ngày xem; gom mọi buổi đã chốt của ngày xem đó (của cùng nhu cầu) vào MỘT tin: dòng giờ — tên căn (safe_title theo ngôn ngữ nhu cầu) · tên môi giới; rồi 7 câu nên hỏi (đánh số 1.–7.); hai nút: mở /v2/schedule/<rid> (web app) và "Mở lại danh sách câu hỏi" (callback, bấm thì bot gửi lại 7 câu).
- ref trong renter_notice_log = ngày xem (VN, YYYY-MM-DD) để mỗi ngày chỉ một tin cho mỗi nhu cầu.
- Chốt sau 20:00 tối hôm trước (hoặc trong ngày) mà còn > 1 giờ tới buổi xem: gửi ngay khi chốt; nếu lúc đó trong 22:00–07:00 thì dời tới 07:00. Còn ≤ 1 giờ: không gửi tin 1.
- Theo ngôn ngữ của nhu cầu (5 ngôn ngữ). Không có phần giá (trung vị, rao thấp hơn).

## Tin 2 — 30 phút trước mỗi buổi
- Loại "notice:prep_soon", ref = viewing_id. Gửi lúc giờ xem − 30 phút; tên môi giới + giờ; đúng 4 dòng ✅; một nút mở lịch.
- Không bị giờ yên lặng chặn (giờ xem hiện là 09–19 nên thực tế không chạm, nhưng không được đi qua quiet_until).

## Huỷ, đổi giờ, một lần
- Buổi bị huỷ: không gửi tin nào còn lại của buổi đó (tin 1 đã xếp hàng mà mọi buổi trong ngày đều huỷ thì bỏ; còn buổi khác thì tin chỉ liệt kê buổi còn lại). Kiểm lại lúc gửi như _still_due của S9.
- Đổi giờ: tính theo giờ mới.
- Mỗi tin đúng một lần (renter_notice_log INSERT OR IGNORE).

## Mini app
- Mỗi buổi đã chốt trên /v2/schedule có dòng [data-viewing-tips] chữ "Câu nên hỏi & lưu ý trước khi xem ›" / "Questions to ask & tips before the viewing ›"; bấm mở [data-viewing-tips-panel] có đủ 7 câu và 4 dòng ✅, theo ngôn ngữ nhu cầu. Chữ lấy từ cùng hàm với bot.

## Kiểm
- Test chấp nhận tests/acceptance/s8/test_s8.py do điều phối viết trước (khuôn s9_harness).
- Codex chạy tests/acceptance/s8, s9, cb3, contactlog, salefix và mọi test nhắc tệp đã sửa (R26).
