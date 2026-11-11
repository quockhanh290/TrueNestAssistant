# RUIFIX12 — câu hỏi ghi chú có hạn, ngân sách viết đủ chữ số, ghi chú trên web (Opus vòng 0, 11/11/2026)

Nguồn: `.coord/renter-backlog-2026-11-11.md` mục B1, B2, B4, B6, M1, M2. Chủ dự án vắng: mọi lựa chọn dưới đây là
**Mặc định (Opus)**. Mốc đo: main eb8c9ee (nhánh ruifix12).

Tệp được sửa: `feat_renter.py` (mục 1, 2), `client_request.py` (mục 4), `renter_debrief.py` (mục 6, chỉ `page()`),
`webapp/static/v2/pages-me.js` + `me.css` (mục 5), `webapp/static/v2/pages-debrief.js` (mục 6).
Không đụng: `renter_debrief.note_is_meant` / `looks_like_new_request` / `record`, `_consume_text`, `demand_ai`,
`renter_text`, `parser.py` (phía môi giới đổi theo vì `parser.parse_query(read_budget=True)` gọi
`client_request.read_budget`, parser.py:2548).

## 1. B1 — câu hỏi "Lưu ghi chú / Tạo yêu cầu mới" có hạn 10 phút
Hiện trạng: `feat_renter.on_text` (feat_renter.py:539-544) giữ `{"text", "waiting", "code"}` ở
`user_data["debrief_note_or_request"]`, không có giờ; nhánh `nq` (feat_renter.py:605-620) chỉ so mã.
- Mặc định (Opus): lúc hỏi lưu thêm hạn = giờ hỏi + 600 giây (`vntime.now()`), **tính từ lúc hỏi**, không dùng
  `waiting["until"]` (câu hỏi đặt ở phút thứ 5 của lúc chờ ghi chú vẫn sống đủ 10 phút).
- Bấm sau hạn → `stale` ("Nút này không còn hiệu lực."), không lưu ghi chú, không gọi `_consume_text`, xoá văn bản giữ.
- Còn hạn → y như RUIFIX10/11. Mất khi bot khởi động lại (user_data) giữ nguyên như cũ — không chuyển sang DB.

## 2. B2 — khách gõ tin chữ khác thì câu hỏi hết hiệu lực
Hiện trạng: `on_text` (feat_renter.py:534) chỉ `pop("debrief_note")`; văn bản giữ còn nguyên, nút vẫn bấm được.
- Mặc định (Opus): **mọi** tin chữ khách gửi (trong hay ngoài lúc chờ ghi chú) bỏ văn bản giữ trước, rồi xử lý tin như
  hôm nay: ngoài lúc chờ → đường thường (`_consume_text`); trong lúc chờ mới → lưu ghi chú, hoặc một câu hỏi MỚI nếu
  giống yêu cầu (RUIFIX11 mục 2 vẫn đúng).
- Bấm nút câu hỏi cũ sau đó → `stale`, không ghi đè ghi chú vừa lưu.
- Tin không phải chữ (ảnh, liên hệ) không tính — ngoài phạm vi.

## 3. B4 — ask_id None khi gửi câu hỏi ghi chú thất bại: **đã kiểm, không lỗi**
Đường code: feat_renter.py:713 đặt `debrief_note = {rid, home, until}` TRƯỚC khi gửi; :715 `_reply`; :716 thêm
`ask_id`. Gửi lỗi → ngoại lệ thoát handler, `ask_id` không có (`getattr(..., None)` chỉ chạy khi gửi được).
`renter_debrief.note_is_meant` (renter_debrief.py:332-336): tin không trả lời ai → là ghi chú (như khi câu hỏi gửi
được — khách vừa bấm "Gõ thêm ghi chú"); tin trả lời một tin khác → `reply_to_id` luôn khác None nên ≠ `None` →
không phải ghi chú → đường thường. Không có nhánh nào ném lỗi hay đi sai. Chỉ thêm test canh (xanh), không sửa code.

## 4. B6 — ngân sách viết đủ chữ số (dùng chung môi giới + khách)
Đo thật (pytest, cả `renter_rules.read_request` lẫn `parser.parse_query(read_budget=True)`, kết quả giống nhau):

| Dạng | "…, ngân sách X" | "…, dưới X" | "…, X" (trơn) | "… giá X" / "X / tháng" |
|---|---|---|---|---|
| 12.000.000 | không ra | không ra | không ra | 12tr |
| 12,000,000 | không ra | không ra | không ra | 12tr |
| 12.000.000đ | không ra | không ra | không ra | 12tr |
| 12.000.000 đồng | không ra | không ra | không ra | 12tr |
| 12.000.000 VND | 12tr | 12tr | 12tr | 12tr |
| 12tr / 12 triệu | 12tr | 12tr | 12tr | 12tr |

Cơ chế: vòng số đủ chữ số `client_request._budgets` (client_request.py:296) chỉ nhận khi `_money_context`
(client_request.py:162-164) thấy một từ trong danh sách cố định (budget, gia, vnd, thang, khoang, toi da...) trong
khoảng 35 ký tự trước / 25 sau. "ngan sach", "duoi", đuôi "d"/"dong" không có trong danh sách. "VND" qua được vì có chữ
`vnd`; "tr/triệu" đi vòng đơn vị khác.

Mặc định (Opus), sửa một chỗ trong `client_request` (hai phía đổi cùng nhau):
- Số đủ chữ số (nhóm nghìn `12.000.000` / `12,000,000`, hoặc ≥7 chữ số liền) là tiền thuê khi: (a) ngay sau có đơn vị
  `đ`/`d`/`đồng`/`dong`/`₫`/`vnd`; hoặc (b) trước có "ngân sách", "dưới", "tầm", "không quá"; hoặc (c) dạng nhóm nghìn có
  ≥2 nhóm (x.xxx.xxx) đứng trơn trong câu yêu cầu.
- Giữ nguyên: số điện thoại đã bị lọc trước (`_strip_phone_numbers`), tiền cọc/phí (`_deposit_or_fee_before`), trần
  tháng `MAX_MONTHLY_BUDGET` (2.500.000.000 không thành ngân sách), "120m2" không phải tiền.
- Ca chưa đo ngoài phạm vi: "cọc 2 tháng 24.000.000" (có chữ "tháng" nên hôm nay đã là ngân sách) — ghi lại, không sửa.

## 5. M1 — màn Lịch sử web hiện ghi chú nhiều dòng
Hiện trạng: pages-me.js:213-215 vẽ ghi chú trong `<small>` của `.history-row`; me.css:22
`.history-row strong,.history-row small { … text-wrap:nowrap }` → một dòng, mất xuống dòng RUIFIX10 vừa giữ.
- Phần tử ghi chú mang `data-history-note`; CSS thắng cho nó: `white-space: pre-line` (hoặc pre-wrap), xuống dòng chữ dài
  (`overflow-wrap:anywhere`), **cắt sau 2 dòng** (`-webkit-line-clamp:2`). Mặc định (Opus): 2 dòng như dòng xem trước
  tin nhắn của danh sách chat Telegram (CLAUDE.md: mọi danh sách dùng kiểu dòng chat). Tên căn và ngày vẫn một dòng.
- Màu chỉ qua token, không hex. Xem đủ ghi chú dài hơn 2 dòng: chưa có lối — ghi để Khanh quyết (không chặn lượt này).

## 6. M2 — màn hỏi sau xem nạp ghi chú đã lưu
Hiện trạng: `renter_debrief.page()` (renter_debrief.py:202-205) trả verdict/tags/reason, không có note;
pages-debrief.js:78 `choose()` tạo `draft = {…, note: ''}` → ô ghi chú trống dù đã có ghi chú (bot hoặc web).
Lưu `''` không xoá (record: `_clean_note('')` = None, `COALESCE`, renter_debrief.py:388).
- `page()` trả `note` của từng căn (chỉ chủ yêu cầu, như trang đã kiểm), giữ xuống dòng; căn chưa có ghi chú → None.
- `choose()` khởi tạo `draft.note` từ ghi chú đã lưu của căn đang hỏi; ô ghi chú hiện sẵn; gửi lại không xoá.
- `summary_lines` vẫn không có ghi chú (không đổi).

## 7. M3 — /me khi chưa có yêu cầu (Khanh duyệt popup 11/11)
Hiện trạng: pages-me.js:43-56 `paintState('empty')` vẽ `hubStateBlock` (`.renter-state`) + nhóm 2 dòng "My request"
(`hub_row_request`, renter_text.py:1345, nút mở bot — lặp nút chính) và "Privacy". Chiều cao thật đến từ
**renter.css:220** `[data-renter] .renter-state{min-height:55vh;justify-content:center}` (đo 390×844: khối cao 464px);
me.css:12 `.me-state` là khối trạng thái của các trang con, không phải khối này.
- Khối trống nằm ngay dưới thanh đầu, cao vừa nội dung trên /me (không 55vh); nút mở bot thấy ở khung đầu.
- Không vẽ dòng "My request" ở trạng thái trống (bỏ ở JS); khoá `hub_row_request` giữ nguyên trong renter_text.py
  (chỉ thêm dòng). Dòng Privacy giữ. Các trang khác dùng `.renter-state` (lỗi/hết phiên) giữ như cũ nếu được.

## 8. S1 — chip "Điểm nổi bật" ở /s/ theo ngôn ngữ (Khanh duyệt popup 11/11)
Hiện trạng: webapp/share.py:585 vẽ `f["highlights"]`; translate.py:547-560 `listing_for_public_render` chỉ thay
highlights khi có bản dịch dùng được, còn lại giữ chữ Việt của môi giới → trang en/ko/zh/ru hiện "Gần biển".
- lang ≠ vi và không có bản dịch highlights dùng được → ẩn cả khối (cả tiêu đề). Có bản dịch → hiện bản dịch. vi như cũ.
- Ca canh: trang en/ko/zh/ru không còn chữ Việt nào ngoài mô tả dự phòng có nhãn "chưa dịch" (nhóm D của SLANG).

## 9. M5 — Back về /me cập nhật số và chấm "mới"
Test cũ test_memulti_ui.py:101 chỉ kiểm mã yêu cầu sau Back. Test mới: đang ở Privacy thì môi giới gửi thêm căn
(API: Offers 5 → 6, new 6), bấm Back → dòng Offers phải hiện 6 và chấm "mới" (pages-me.js:24) theo API.
**Đo trên main: ĐỎ** — sau Back trang vẫn hiện 5 (đã chờ thêm 3 giây). Cơ chế chưa truy tới đáy (chưa rõ trang có gọi lại
/api/renter/me sau Back hay vẽ lại từ dữ liệu cũ) — người code truy trước khi sửa. Trang phải vẽ lại từ máy chủ khi quay lại.

Tệp code tăng thêm: `webapp/share.py` và/hoặc `translate.py` (mục 8), `renter.css` + `pages-me.js` (mục 7, 9).

## Test — `tests/acceptance/ruifix12/` (harness `rf12_harness.py`, mượn thế giới RUIFIX11/10)
- `test_rf12_1_question_expiry.py`: bấm lưu/tạo ở 10 phút 1 giây → stale (3 ca); canh: hỏi ở phút 5, bấm 9 phút 50 → lưu/tạo chạy.
- `test_rf12_2_text_drops_question.py`: gõ tin khác → nút lưu/tạo stale (2 ca); ghi chú mới trong lượt chờ mới → nút cũ
  không ghi đè; canh: tin khác được trả lời bình thường, không lưu ghi chú.
- `test_rf12_4_note_wait_without_ask_id.py`: canh B4 (2 ca xanh).
- `test_rf12_6_budget_digits.py`: 7 dạng × 3 ngữ cảnh × 2 phía; canh SĐT / cọc / 120m2 / 2,5 tỷ; ngân sách cạnh SĐT/cọc/m2.
- `test_rf12_m1_history_note_lines.py`: tìm luật me.css chạm phần tử ghi chú (thẻ, lớp, thuộc tính, tổ tiên có thể) và
  áp cascade cho white-space/text-wrap; canh tên căn một dòng, API Lịch sử giữ xuống dòng.
- `test_rf12_s1_highlights_lang.py` (harness SLANG, AI giả): ẩn khi chưa dịch ×4, không lọt chữ Việt ×4; canh bản dịch
  hiện ×4, vi giữ.
- `test_rf12_m3_m5_me_phone.py` (Playwright 390px, harness ME-MULTI): M3 khối ở đầu và ≤40% màn, không dòng My request;
  canh nút mở bot trong khung đầu + Privacy; M5 Back hiện số/chấm theo API.
- `test_rf12_m2_debrief_note_prefill.py`: API trang trả note (2 ca), `choose()` lấy note của căn; canh căn khác không có
  note, gửi `''` không xoá, ô ghi chú vẽ `draft.note`.
Kiểm ý (G10): ghi chú đọc từ `renter_debrief`/API, nút theo nhãn `renter_text`, giờ qua `rw.clock.t`, ngân sách qua bộ
đọc công khai của từng phía. Đã thử bản sửa giả cho M1/M2 JS-CSS: test chuyển xanh, rồi `git checkout --`.

## Đỏ / xanh trên eb8c9ee (vòng 0)
Lệnh: `pytest tests/acceptance/ruifix12 tests/acceptance/ruifix11` → **54 đỏ / 73 xanh**, mọi đỏ ở ruifix12, ruifix11 xanh hết.
Đỏ đúng lý do: B1 ×3 (bấm sau 10 phút vẫn lưu / vẫn chạy luồng yêu cầu); B2 ×3 (nút cũ vẫn lưu văn bản giữ, ghi đè
ghi chú mới); B6 ×30 (không ra ngân sách); M1 ×4 (không có phần tử ghi chú riêng, nowrap); M2 ×3 (API không có note,
choose() note ''); M3 ×2 (khối cao 464px, có dòng My request); M5 ×1 (sau Back hiện 5, API 6); S1 ×8 (chữ Việt lọt).
Canh xanh: B1 ×2, B2 ×1, B4 ×2, B6 ×16, M1 ×2, M2 ×3, M3 ×1, S1 ×5.
