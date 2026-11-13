# S9 — hỏi khách sau buổi xem: đặc tả (04/11/2026)

Nguồn quyết định: memory project-s9-debrief-decisions-04-11; câu chữ duyệt .coord/clientbot/s9-wording-draft.md;
mẫu duyệt ui/mock-s9-2026-11-04 (ask, detail, missed, summary, reminder, chatask, broker, empty, error, expired, loading).
Luật repo: CLAUDE.md (A1–A7, B8–B16), bot = web một hàm chung, D:\TrueNest\codex_rules.md.

## 0. Ý tưởng
Sau mỗi buổi xem đã chốt, khách được hỏi từng căn bằng một chạm. Câu trả lời lưu theo căn, gửi tóm tắt cho môi giới
(chỉ căn của họ), và khi đủ mọi căn thì khách thấy bảng tóm tắt với hai nút.

## 1. Buổi xem nào được hỏi
- Một "buổi" = một dòng renter_contact_intents có status 'booked', slot_at, viewing_id.
- Các căn của buổi = renter_shortlist cùng request_id + broker_id (thứ tự listing_id tăng dần, cố định).
- Lịch bị huỷ (status khác 'booked' hoặc viewing_id đổi) trước giờ gửi → không gửi tin hỏi, không gửi nhắc.

## 2. Dữ liệu (một nơi, migration trong db/renter.py)
Bảng renter_debrief: request_id, viewing_id, broker_id, listing_id, verdict, tags (JSON danh sách mã), reason, note,
created_at, updated_at; khoá chính (viewing_id, listing_id).
- verdict ∈ liked | disliked | may_close | not_viewed.
- tags ⊂ as_photos, bright, quiet, broker_helpful (điểm cộng) và noisy, damp, overpriced (điểm trừ). Mã lạ → 400.
- reason chỉ khi verdict = not_viewed: broker_moved | already_rented | renter_busy | other. Ngoài ra → 400.
- note: chữ tự do ≤ 500 ký tự, KHÔNG BAO GIỜ rời khỏi bảng này (không vào send_queue, không vào tin môi giới, không
  vào API của môi giới).
- Đổi ý: khách chạm lại thì ghi đè verdict/tags/reason/note của chính căn đó; updated_at đổi.
- Không trừ điểm môi giới, không đổi bảng nào khác của môi giới (lý do huỷ chỉ lưu).

## 3. Hàm chung (module mới renter_debrief.py; bot và web chỉ gọi các hàm này)
- page(tg_id, request_id, now) → None nếu không phải chủ yêu cầu; ngược lại {viewings:[{key, broker_name, slot_at,
  homes:[{key, title, price_text, meta_text, thumb, verdict, tags, reason}]}], next:{viewing,key}|None,
  done: bool, summary:[...], texts}. Chỉ gồm buổi có slot_at + 3600 ≤ now (đã tới giờ hỏi) và còn booked.
  key căn là mã mờ, không lộ listing_id thô của căn môi giới khác.
- record(tg_id, request_id, home_key, verdict, tags=(), reason=None, note=None, now) → (body, status). Ghi một căn.
  Kiểm chủ (403/404 như CONTACTLOG), kiểm buổi đã tới giờ hỏi (chưa tới → 409 "too_early").
- summary_lines(...): dòng tóm tắt dùng chung cho bot và web: may_close trước, rồi liked, disliked, not_viewed; trong
  cùng nhóm theo giờ xem rồi thứ tự căn. Mỗi dòng: biểu tượng + nhãn verdict + tên căn + giá + các điểm trừ (chỉ
  noisy/damp/overpriced); not_viewed thì kèm lý do trong ngoặc. Không dòng giá thị trường.
- done = mọi căn của mọi buổi đã tới giờ hỏi đều có verdict VÀ không còn buổi booked nào có slot_at > now.

## 4. Tin cho khách (renter_message_queue, kind 'notice:...', drain sẵn có renter_notify.outbox_batch)
- notice:debrief_ask — một tin mỗi buổi, xếp lúc confirm (hoặc khi bot tick thấy đủ điều kiện) với next_try_at =
  slot_at + 3600. Giờ yên lặng VN (22:00–07:00) do outbox_batch dời như các notice khác. Chống trùng bằng
  renter_notice_log (kind notice:debrief_ask, ref = viewing_id; nhắc: kind notice:debrief_remind, ref = viewing_id).
- _still_due: tin hỏi chỉ đi khi buổi còn booked với đúng viewing_id đó.
- Nội dung bot = câu §1 bản duyệt (giờ VN dạng HH:MM DD/MM, tên môi giới), hiện căn ĐẦU TIÊN chưa có verdict với 4 nút
  [Ưng] [Không ưng] [Có thể chốt] [Không xem được]. Chạm → lưu bằng record → sửa tại chỗ thành bước tuỳ chọn §2
  (nút tag bật/tắt, [Gõ thêm ghi chú] mở mini app trang S9 vì bot không nhận chữ ở bước này, [Căn tiếp ›]).
  [Không xem được] → 4 nút lý do §3. Hết căn của buổi → sửa thành câu cảm ơn ngắn; nếu done thì tin kết §5.
- notice:debrief_remind — đúng một lần, không sớm hơn 24 giờ sau khi tin hỏi của buổi đó đã gửi (sent_at), chỉ khi
  buổi đó chưa có căn nào có verdict. Câu §4, nút [Trả lời ngay] = web_app mở trang S9. Không có lần nhắc thứ hai.
- notice:debrief_done — tin kết §5 khi done chuyển từ False sang True (một lần mỗi yêu cầu, ref = request_id),
  hai nút: [Xem thêm căn khác] = web_app /offers/<rid> (trang đề xuất hiện có), [Dừng ở đây] = rb:… chỉ sửa tin bỏ
  nút; yêu cầu thuê vẫn mở (renter_requests.status không đổi).
- callback_data mọi nút ≤ 64 byte; nút của người khác bấm → _stale như các nút rb: hiện có.

## 5. Tin cho môi giới (send_queue, kind 'renter_debrief_summary')
- Xếp khi mọi căn của buổi của môi giới đó đều có verdict (lần đầu đủ). Một lần mỗi (request, broker).
- Nội dung câu §6: nhãn khách như tin renter_viewing_ask đang dùng, số căn, giờ xem; mỗi căn một dòng: tên căn,
  nhãn verdict, các tag (cộng và trừ) bằng chữ. Không ghi chú tự do, không căn/môi giới khác, không SĐT khách.
- Gửi qua send_tick sẵn có (feat_renter_dispatch.sender thêm nhánh kind này).

## 6. Mini app
- Trang /v2/debrief/<rid>; mã startapp db_<12 hex> (cùng kiểu ct_); router.js thêm như ct_.
- API: GET /api/renter/debrief/{request} → page(); POST /api/renter/debrief/{request} body {home, verdict, tags,
  reason, note} → record(). Thêm route vào allowlist tests/test_backend_hardening.py. Kiểm chủ ở máy chủ.
- Màn theo mẫu: ask (CĂN n · n/N, thẻ căn có ảnh, 4 nút cùng kiểu, danh sách "Tiếp theo"), detail (dải "Đã ghi: …",
  chip tag, ô ghi chú, nút đáy [Căn tiếp ›]), missed (4 lý do), summary (dòng §3, nút đáy [Xem thêm căn khác] chính +
  [Dừng ở đây] phụ; Dừng = đóng mini app qua lớp bọc nền tảng). Bốn trạng thái: loading, empty ("Chưa có căn cần
  phản hồi"), error có Thử lại, 401 phiên hết hạn.
- Luật CLAUDE.md: màu chỉ token, không fetch ngoài api.js, không window.Telegram ngoài lớp bọc, BackButton, rung qua
  PF.haptic, 390px không cuộn ngang.

## 7. Lối vào
- /my: nút "Phản hồi buổi xem" (web_app /debrief/<rid>) khi yêu cầu có ít nhất một buổi đã tới giờ hỏi; ẩn khi không có.
- Tin hỏi, tin nhắc (bot) và nút /my cùng mở một trang.

## 8. Câu chữ
- Mọi khoá mới có đủ vi/en/ru/zh/ko; vi đúng nguyên văn bản duyệt; tin môi giới chỉ tiếng Việt như BROKER_VIEWING_TEXT.

## 9. Ngoài phạm vi
Phạt độ tin cậy (chờ 4B), nút đàm phán (S10), giá thị trường (MKT30 gác), báo lạm dụng, nhắc lần 2.

## 10. Mốc cho test (bắt buộc)
- Trang: data-debrief-page; data-debrief-state = loading|ready|empty|error|session; 4 nút data-verdict="<mã>";
  chip data-tag="<mã>"; ô data-note; lý do data-reason="<mã>"; dòng tóm tắt data-summary-line; nút data-retry.
- Nút đáy dùng .actionbar[data-chrome] như các màn khác; màn tóm tắt đúng 2 nút theo thứ tự [Xem thêm căn khác]
  [Dừng ở đây]; màn ask không có nút đáy, màn detail có đúng 1 nút đáy [Căn tiếp ›] (lưu tag + ghi chú rồi sang căn).
- Câu chữ: khoá bắt đầu bằng debrief_ trong renter_text.KINDS, đủ 5 ngôn ngữ, cùng chỗ trống {…}.
- Tin bot: tin hỏi chứa "Buổi xem" + tên môi giới + giờ HH:MM; tin nhắc chứa "còn nhớ buổi xem"; tin kết bắt đầu
  "Tóm tắt các căn bạn đã xem", có 1 nút web_app /offers/<rid> và 1 nút callback [Dừng ở đây].
- Tin môi giới chứa "Khách" và "căn của"; nhãn verdict + tag bằng chữ tiếng Việt.

## 11. Test chấp nhận (coordinator viết 04/11, Codex không sửa)
tests/acceptance/s9/ (s9_harness.py, test_s9_data.py, test_s9_messages.py, test_s9_ui.py). Trước khi có code: tất cả
đỏ, trừ 2 test phủ định (không hỏi trước giờ; lịch huỷ không hỏi) — sẽ kiểm bằng đột biến sau khi code xong.
