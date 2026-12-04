# Câu hỏi đang chờ môi giới trả lời: hỏi lại một lần, cho «Để sau», đưa vào Cần xem

Đặc tả viết 04/12/2026 trên origin/main `5c7cf2d5`; **Khanh đã quyết K1–K4 ngày 04/12** (mục 0.1, thay mọi chỗ
để ngỏ bên dưới). Câu chữ ở `docs/spec/pending-question-skip-copy-2026-12-04.md`, **đã duyệt nguyên văn 04/12**.

## 0. Khanh quyết 04/12 (nguyên văn)

> «Nếu có tin nhắn nào chưa trả lời, thì bot/cầu cần phải hỏi rõ và cho bỏ qua, nếu chọn bỏ qua thì đưa vào
> phần cần xem? Nếu quote dc tin nhắn của môi giới lúc hỏi thì tốt»

### 0.1 Khanh quyết 04/12 (thay mục 5 cũ và mọi chỗ «đề xuất» bên dưới)

- **K1 — 30 phút.** Câu hỏi chờ chưa trả lời thì hỏi lại sau 30 phút. Cách hiểu dùng để code (ghi rõ để điều phối
  xác nhận lại nếu khác ý): hẹn giờ 30 phút tính từ câu hỏi gốc; tới mốc đó mà câu chưa được hỏi lại (chưa có bài
  mới nào) thì hỏi lại **một lần** bằng C1/C2, không cần chờ bài mới; nếu câu đã được hỏi lại rồi và 30 phút sau
  lần hỏi lại vẫn chưa trả lời thì tự để sau (`auto_timeout`) với dòng C11. Mỗi câu vẫn chỉ hỏi lại một lần.
- **K2 — bài mới khi còn câu chờ đã hỏi lại.** Tự để sau câu chờ (vào Cần xem, `auto_second_post`), báo môi giới
  bằng dòng C10 ở cuối thẻ của bài mới, và xử lý bài mới bình thường (theo đề xuất ở 3.2-2).
- **K3 — «Để sau» là bỏ qua hẳn.** Không nhắc lại nữa; câu gắn căn chỉ còn ở Cần xem. Câu không gắn căn (SĐT, xưng
  hô, sửa liên hệ) không vào Cần xem; Hồ sơ vẫn báo thiếu SĐT như hiện nay.
- **K4 — trích thẻ tóm tắt.** Khi hỏi lại thì trích (reply) thẻ tóm tắt của bài, cộng dòng tên căn trong thân câu;
  không trích nguyên văn tin của môi giới trên Telegram. Qua cầu, trích thẻ tự đổi thành trích tin gốc (mục 2).
- **Câu chữ:** 17 câu C1, C3, C3a–d, C4–C11, C13–C15 (vi + en; tên tiếng Anh của Cần xem = «To review») duyệt
  **nguyên văn**: code dùng đúng chữ trong tệp copy, không tự sửa. Cần câu mới thì dừng và báo câu nháp.
- **Khanh xác nhận 04/12 (sau lượt 1, qua điều phối):** (1) K1 đúng như cách hiểu trên: 30 phút sau câu gốc hỏi
  lại một lần, thêm 30 phút vẫn im thì tự để sau + C11. (2) Câu không gắn căn (SĐT, xưng hô, sửa liên hệ) tự để
  sau ở bài thứ hai: im, không báo. (3) Luật «câu hỏi ≥ 60 giây mới hỏi lại» chỉ áp cho câu gắn căn. (4) «Để sau»
  ở câu sửa liên hệ dùng C12.
- **Khanh duyệt 04/12 (popup sau lượt 2, làm ở lượt 3):** (1) dòng C14 «còn hỏi: …» dùng tên ngắn, bảng 12 trường
  nguyên văn (vi / en): giá / price, SĐT / phone, quận / district, ảnh / photos, phòng ngủ / bedrooms, phòng tắm /
  bathrooms, loại nhà / type, nội thất / furnishing, ngày trống / move-in date, thời hạn thuê / lease term, tiền cọc /
  deposit, thú cưng / pets (`pending_ask.SHORT_FIELD_NAMES`); trường ngoài bảng giữ nhãn dài. (2) Trả lời gõ cho câu
  hỏi lại C1 của trường thiếu: chữ gõ **ngay sau** C1 (tin gõ kế tiếp, đọc được thành giá trị của trường đang hỏi,
  không phải cả bài) hoặc **trích dẫn tin C1** → vào **căn cũ**, không vào thẻ bài mới, kể cả khi đã lưu thẻ bài
  mới và bài mới đang hỏi câu của nó (câu đó vẫn chờ; gợi ý điện nước của căn cũ không chiếm chỗ). Telegram và cầu
  Zalo/WA cùng đường (`bot.on_text` → `pending_ask.answer_typed`, trước đường chuyển tiếp của cầu). Test:
  `tests/test_pending_skip3_04_12.py`.
- **Bỏ câu** «Em tạm gác bước nhập giá…» (`feat_intake.price_step_shelved_text`): câu hỏi giá được hỏi lại bằng C1.

Sự cố gốc (02–03/12, staging, cầu Zalo): môi giới gửi một album 6 ảnh kèm bài đăng trong lúc bot đang chờ
câu trả lời SĐT. Bot trả 6 lần «Anh trả lời tin nhắn trên giúp em trước nhé? 😊» và bỏ luôn bài.
ZALO-GATEFIX (`a998b87f`, đã lên main) sửa phần cấp bách:
- album bị chặn hợp lệ (khoá, hết hạn mức ảnh) chỉ trả 1 câu;
- cờ chờ onboarding / sửa liên hệ không chặn bài nữa;
- câu đang chờ được hỏi lại sau thẻ tin;
- tin ngắn qua cầu trả 1 câu cố định, 10 phút một lần.

GATEFIX chỉ phủ **hai** loại câu hỏi (onboarding, sửa liên hệ). Đặc tả này mở rộng thành một luật chung cho
mọi câu hỏi bot đang chờ môi giới trả lời.

Nhãn bằng chứng dùng trong tài liệu: **[đã xác minh]** = đọc code, có file:dòng; **[thiếu bằng chứng]** =
suy ra, chưa đọc đủ đường code; **[chưa kiểm]** = chưa ai đọc.

## 1. Kiểm kê các loại câu hỏi đang chờ

Dòng code tính trên `5c7cf2d5`. «Bài mới» = môi giới gửi một bài đăng khác trong lúc câu hỏi còn mở.
«Lưu qua khởi động lại» = khoá nằm trong `core/state_persistence.py:23-38` (KEPT_KEYS) hoặc trong DB.

| # | Loại câu hỏi | Nơi đặt cờ | Khi có bài mới, hiện nay | Hết hạn | Lối bỏ qua có sẵn | Có trong Cần xem | Lưu qua khởi động lại |
|---|---|---|---|---|---|---|---|
| Q1 | Onboarding: SĐT / xưng hô / tên gọi | `bot.py:485-488`, `:739-741`, `:791`, `:828`, `:843`, `:861`; cờ `onboarding` | Không chặn. Bài chữ dài: `bot.py:1116-1119` giữ bước + `mark_pending_reask`; ảnh: `feat_intake.py:7848-7849`. Hỏi lại 1 lần sau thẻ (`feat_intake.py:189` → `_send_pending_reask` 145-161) | Không có | Có cho bước SĐT: nút «Bỏ qua» `onboard:skip_phone` (`feat_intake.py:5265`), gõ «bỏ qua» (`bot.py:759`) | Không (không gắn căn) | **Không**: `onboarding`, `pending_question`, `pending_reask` không nằm trong KEPT_KEYS |
| Q1b | Onboarding rút gọn (onboarding2) bước SĐT | cờ `onboarding2` | Bài chữ dài: `bot.py:1127-1129` **xoá bước im lặng, không hỏi lại** (GATEFIX bỏ sót) | Không | «⏭️ Bỏ qua» `onboard2:skip_phone` (`bot.py:470`, `:531`) | Không | Không |
| Q2 | Sửa liên hệ (/phone, nút sửa SĐT/Zalo/tên/FB) | `bot.py:934-941`, `:952-957`; cờ `editing_contact` | Không chặn; bài dài: `bot.py:1136-1138` hỏi lại sau thẻ như Q1 | Không | Không có nút; chỉ có cách gõ lệnh khác | Không | Không |
| Q3 | Trường bắt buộc còn thiếu (quận, phòng tắm, giá…) | `feat_intake.py:7139-7144` (hỏi từng nhóm), `:7120` (đưa form), `:5231`; cờ `awaiting` | Bài mới: `bot.py:1440-1447` **xoá cờ im lặng**; riêng câu giá có 1 câu «Em tạm gác bước nhập giá…» (`feat_intake.py:8466-8468`). Bài nháp vẫn nằm trong DB | Không có hẹn giờ | **Không có nút bỏ qua** (`_missing_keyboard_for_fields` 7051-7065 chỉ có nút giá trị) | **Có**: bài nháp hiện ở nhóm «Căn nháp», dòng phụ «thiếu N mục» (`review_queue.py:253-271`); 7 ngày nhắc 1 lần, 30 ngày sang «Nháp cũ» (`:42-43`) | Có (`awaiting` trong KEPT_KEYS) |
| Q4 | Trường tuỳ chọn sau khi lưu (điện nước…) | `feat_intake.py:5230-5234`; cờ `optional_followup` + `awaiting` | Bài mới: xoá im lặng (`bot.py:1445-1446`) | Không | **Có** nút «Bỏ qua» `savedskip:` (`feat_intake.py:5234`) | Không cần (căn đã lưu) | Một phần |
| Q5 | Tin trùng / cùng bài (`dup:`) | `feat_intake.py:5835-5861`, hold trong DB `create_duplicate_hold`; cờ `dup_check` | Không chặn (câu hỏi gắn vào hold trong DB). Nhắc **1 lần sau 10 phút** (`DUP_REMIND_SECONDS` `:5607`, `:5904-5917`) | **3 ngày** (`db/listing_dupupdate.py:252`) → bài vào Nháp, câu cũ gắn dòng «Câu hỏi đã hết hạn…» (`feat_intake.py:6063-6064`) | Không có «Để sau»; có các lựa chọn Cập nhật / Giữ tin mới / Xem tin cũ / Bỏ | **Có, ngay từ lúc hỏi**: nhóm «Tin trùng» (`review_queue.py:193-212`) | Có (DB + KEPT_KEYS) |
| Q5b | «Căn mới này số mấy / tầng mấy?» (sau `dup:sibling`) | `feat_intake.py:6218-6226`; cờ `same_post_sibling` | **Còn nuốt bài**: `bot.py:1170-1174` đưa mọi chữ gõ trên Telegram vào `handle_same_post_sibling_answer` (`feat_intake.py:5718`), không có lối thoát «đây là bài» như Q1/Q2 | Không; đọc trượt 2 lần thì bỏ cờ (`:5724-5733`) | Không | Hold trùng vẫn mở → còn ở «Tin trùng» | **Không** |
| Q6 | Ảnh trùng ảnh căn cũ (`imgdup:`) | `feat_intake.py:6474`, `:6564`; cờ `imgdup_check` | Không chặn; căn đã đăng, im lặng = giữ tin mới (docstring `:6555-6558`) | Không | «✅ Vẫn giữ tin mới» chính là bỏ qua | Không (không cần) | Có |
| Q7 | Ghép ảnh vào bài nào (ảnh lẻ / ảnh chờ chọn bài) | `feat_intake.py:2729`, `:3762`; hold `paste_photo_holds`; cờ `photo_ask` | Không chặn. Chữ gõ **trả lời vào** câu hỏi này → câu nhắc «bấm chọn bài ở các nút phía trên» (`bot.py:1241-1244`, `feat_intake.py:2434-2437`) | Nút tự gỡ sau **30 phút**, ảnh nằm chờ trong Cần xem (`PHOTO_QUESTION_WAIT` `:3524`, `_photo_question_timed_out` `:3589-3604`); hold sống **5 ngày** (`db/paste_drafts.py:1325`, `PASTE_DRAFT_TTL` `:10`) | Có nút «Không phải bài này» / «Căn mới» tuỳ ca | **Có**: nhóm «Ảnh chờ chọn bài» / «Ảnh thêm cho căn đã lưu» (`review_queue.py:237-252`) | Có (DB, hẹn giờ phục hồi qua `question_due`) |
| Q7b | «Ảnh này cho tin X phải không?» qua cầu (NOCROSSJOIN) | `intake/feat_bridge.py` + hold ảnh | Như Q7 | Như Q7 | Như Q7 | Như Q7 | Có |
| Q8 | Bài nhiều loại căn (SPLIT70, b70) | `intake/bundle70.py:271` `pending_question` (đọc từ DB) | [chưa kiểm] đường bài mới | Không | [chưa kiểm] | **Có**: nhóm «Bài nhiều loại căn» (`review_queue.py:255-265`) | Có (DB) |
| Q9 | Hỏi thay ảnh vượt trần (cap) | `db/paste_drafts.py:13-15` | [chưa kiểm] | **10 phút** (`CAP_PENDING_TTL`) | Có lựa chọn bỏ ảnh cũ | **Có**: nhóm «Chờ trả lời» (`review_queue.py:281-286`) | Có (DB) |
| Q10 | Câu hỏi gõ số qua cầu Zalo/WA (mọi nút ở trên khi đi qua cầu) | bảng `bridge_relay_out` (`db/bridge.py:45-54`) | Tin không phải số, không trích dẫn → đi như bài mới (`bridge_save.py:193-243`, `zalo_bridge/core.js:349-366`). Gõ số mơ hồ khi có ≥2 câu mở → câu nhắc «Câu này đang chờ … trả lời» (`bridge_save.py:99-101`) | Câu mở **24 giờ** (`RELAY_OPEN_SECONDS` `db/bridge.py:14`); phiên hỏi đáp 30 phút (`:12`) | Không có số «Bỏ qua» | Theo loại gốc | Có (DB) |

Các khoá khác có câu hỏi nhưng chặn đúng chủ đích, không thuộc phạm vi: đang thêm khách / ghi chú / deal
(`bot.py:1198-1222`, cờ `active_text_flow`), nhập feedback xem nhà (cầu có lối thoát bài đầy đủ `bot.py:1158-1162`),
chọn món sửa 10 phút (`bot.py:1190-1193`, bài dài tự tắt). **[chưa kiểm]**: một bài dán khi đang ở luồng khách
(`adding_client`…) có bị nuốt không — chưa đọc `feat_clients`.

### 1.1 Những chỗ còn chặn bài hoặc im lặng sau GATEFIX [đã xác minh]

1. **Q5b nuốt bài**: đang chờ «số mấy / tầng mấy», môi giới dán bài trên Telegram → bài bị đọc như số căn,
   trượt 2 lần thì bỏ cờ. Bài không vào nháp. (`bot.py:1170-1174`, `feat_intake.py:5718-5734`.)
2. **Q1b xoá bước im lặng**: onboarding rút gọn, bài dán lúc chờ SĐT → bước SĐT mất, không hỏi lại
   (`bot.py:1127-1129`). Khác hẳn đường Q1 đã sửa.
3. **Q3 xoá câu hỏi im lặng**: bài mới tới khi đang hỏi quận/phòng tắm → câu hỏi biến mất, không một chữ
   (`bot.py:1445`). Chỉ câu giá có thông báo. Trái luật «không bao giờ im lặng» (01/12).
4. **Q1/Q2 mất khi bot khởi động lại**: `pending_question`, `pending_reask`, `onboarding`, `editing_contact`
   chỉ nằm trong bộ nhớ (`core/state_persistence.py:23-38`). Khởi động lại giữa lúc bài đang xử lý → không hỏi lại.
5. **Q7 tự gỡ nút im lặng** sau 30 phút (`feat_intake.py:3600-3604`). Chấp nhận được (môi giới vắng mặt,
   không có tương tác nào bị bỏ lơ), nhưng câu hỏi cũ không ghi gì → nhìn lại chat không biết ảnh đi đâu.
6. Không còn câu «trả lời tin nhắn trên»: grep cả `.py` và `.js` ngoài thư mục test không ra kết quả.

## 2. Trích tin của môi giới khi hỏi lại

| Kênh | Trích được gì | Bằng chứng |
|---|---|---|
| Telegram | **Trích thẻ tóm tắt** của căn (tin của bot): đã có sẵn, câu hỏi trường thiếu đang dùng | [đã xác minh] `_summary_reply_kwargs` `feat_intake.py:685-690`, `_quote_kwargs` `:656-671` (có `allow_sending_without_reply` nên tin gốc bị xoá vẫn gửi được); dùng ở `:7172-7175` |
| Telegram | **Trích tin gốc của môi giới** (bài/ảnh họ gửi) | Bot API cho phép trả lời mọi tin trong cùng chat (kiến thức API, không phải code). **Thiếu liên kết căn ↔ message_id tin gốc**: `intake_events` có `message_id` + `batch_id` nhưng không có `listing_id` (`db/core.py:84-112`). Câu ghép ảnh đã trích tin gốc khi có sẵn id trong bộ nhớ (`feat_intake.py:2726-2728`). → [thiếu bằng chứng] cho trường hợp tổng quát; cần thêm cột |
| Cầu Zalo | **Trích tin gốc của môi giới**: có | [đã xác minh] `zalo_bridge/bridge.js:184-188` gắn `payload.quote`; `core.js:478-488` lấy `quote_ref`; id tin gốc lưu trong `bridge_source` (`db/bridge.py:57-64`, ghi ở `intake/feat_bridge.py:190-194`). Chữ ký API của zca-js 2.2.0: [thiếu bằng chứng] (không có `node_modules` trên đĩa) |
| Cầu Zalo | Trích tin của chính bot (câu hỏi cũ) | [thiếu bằng chứng, có dấu hiệu là không được]: `bridge_save.py:161-163` đặt `quote = "self_unavailable"` và gửi câu thay thế «trích dẫn đúng câu hỏi rồi gõ số» |
| Cầu WhatsApp | **Trích tin gốc**: có, `context.message_id` | [đã xác minh] `whatsapp_bridge/bridge.py:259-260`, `:281-282`, `:315-316`; wamid tin đến lưu `bridge.py:871-885` → `bridge_source.src_ref` |
| Cả hai cầu | Tin bot trên Telegram có `reply_to_message_id` trỏ vào bản sao bài gốc → cầu tự đổi thành trích tin gốc | [đã xác minh] `intake/bridge_relay.py:498-500`, `:542-556`. Câu hỏi trường thiếu (`ask_field`) kế thừa trích dẫn của thẻ nó trả lời (`:550-551`). Nếu bot không trỏ đúng bài, cầu lùi về «tin gõ gần nhất» (`:552-556`) → có thể trích **sai bài** |

Hệ quả cho luật: trên cả ba kênh, cách rẻ nhất và chắc nhất là **câu hỏi lại trả lời vào (reply) đúng tin mà
câu hỏi gốc đã trả lời vào**: trên Telegram là thẻ tóm tắt; trên cầu, cùng tin đó tự thành trích tin gốc của
môi giới. Thêm một dòng chữ trích tên căn trong thân câu (trường hợp không trích được, hoặc Telegram xoá tin).

Đoạn trích chữ trong thân câu: dùng tên căn dựng từ trường (`listing_rules.listing_display_name`, như câu trùng
`feat_intake.py:5830`) + giá, cắt 40 ký tự như câu ghép ảnh (`feat_intake.py:2980`, `:3002`). Bài chưa đọc được
trường (chưa có tên) → 40 ký tự đầu của chữ thô, bỏ xuống dòng, thêm «…». Chưa tìm thấy hàm nào dựng chuỗi
«Ka / LUXURY 2-BEDROOM…» như đề bài nhắc [thiếu bằng chứng]; có thể đó là `label` của bài nháp.

## 3. Luật mới

### 3.1 Một sổ câu hỏi đang chờ (nền cho mọi luật dưới)

Mỗi câu hỏi đang chờ là một dòng trong bảng DB mới `pending_asks` (thay cho `pending_question` /
`pending_reask` chỉ nằm trong bộ nhớ):

| cột | nghĩa |
|---|---|
| `id`, `broker_id`, `channel` (telegram / zalo / whatsapp) | |
| `kind` | `onboarding`, `contact`, `field`, `dup`, `sibling`, `photo`, `bundle`, `cap` |
| `ref_id` | căn / hold / token mà câu hỏi nói về; rỗng với `onboarding`, `contact` |
| `question_text`, `asked_msg_id`, `quote_msg_id` | nguyên văn câu hỏi; id tin câu hỏi; id tin mà câu hỏi trả lời vào (thẻ hoặc tin gốc) |
| `asked_at`, `reasked_at`, `skipped_at`, `closed_at`, `skip_how` (`button` / `auto_second_post` / `auto_timeout`) | |

Các luồng hiện có vẫn giữ cờ riêng của mình; sổ này chỉ để hỏi lại, bỏ qua và báo Cần xem. Đóng dòng ở mọi
chỗ hiện đang xoá cờ tương ứng (ví dụ `bot.py:810-812`, `:966-968`, `:986-988` cho Q1/Q2).

### 3.2 Khi nào hỏi lại

1. Môi giới gửi một bài mới (chữ, ảnh, album, qua Telegram hay cầu) trong lúc có câu hỏi đang chờ:
   - **không chặn** bài mới, không trả câu «trả lời tin trên» (giữ GATEFIX G1, G2);
   - bài mới đi hết đường bình thường tới thẻ tóm tắt;
   - **ngay sau thẻ**, hỏi lại **một** câu: câu đang chờ cũ nhất còn mở của kênh đó (gom: xem điểm 4).
2. Mỗi câu hỏi **chỉ được hỏi lại một lần** (`reasked_at`). Bài mới thứ hai tới mà câu đó vẫn chưa trả lời
   → coi như môi giới chọn để sau (`skip_how = auto_second_post`): đưa vào Cần xem như mục 3.4, và **thêm một
   dòng ngắn vào cuối thẻ của bài thứ hai** (không gửi tin riêng). Như vậy không bao giờ im lặng mà cũng không
   thêm tin nhắn.
3. Câu hỏi lại luôn nói rõ bài nào (mục 3.3) và luôn có lựa chọn «Để sau» (mục 3.4).
4. Có nhiều câu hỏi cùng chờ: hỏi lại **một** câu gộp «Còn N câu em hỏi trước đó chưa trả lời» liệt kê tối đa
   3 dòng tên căn, mỗi dòng một nút mở lại câu đó, cộng một nút «Để sau tất cả». Không gửi N câu.
5. Không hỏi lại khi: câu hỏi thuộc chính bài vừa gửi; câu hỏi mở chưa tới 60 giây (môi giới còn đang gửi
   album/bài liền nhau, tránh hỏi giữa đợt); loại `imgdup` (im lặng = giữ, Q6); loại `cap` (tự hết sau 10 phút).
6. Chữ ngắn không phải bài (≤ 300 ký tự, không xếp loại được) không kích hoạt hỏi lại: đường đó đã có câu cố
   định 10 phút của GATEFIX G4.

### 3.3 Nói rõ đang hỏi về bài nào

- Câu hỏi lại **trả lời vào** `quote_msg_id` của câu gốc (thẻ tóm tắt của bài cũ trên Telegram). Qua cầu,
  `bridge_relay.py:542-551` tự đổi thành trích tin gốc của môi giới trên Zalo/WA [đã xác minh cơ chế; chưa có
  test cho câu hỏi lại].
- Thân câu luôn có dòng trích ngắn: «Bài «{tên căn, giá}»» hoặc 40 ký tự đầu chữ thô (mục 2). Lý do: trích dẫn
  có thể hỏng (tin bị xoá, Zalo không trích được tin của bot, cầu lùi về tin gõ gần nhất).
- Loại không gắn căn (`onboarding`, `contact`) không trích; câu đã tự đủ nghĩa («SĐT của anh là gì ạ?»).
- Lượt sau (không bắt buộc lượt đầu): lưu `message_id` tin gốc của môi giới vào `pending_asks.quote_msg_id`
  khi bài chưa có thẻ, để trích đúng tin gốc trên Telegram.

### 3.4 Lựa chọn «Để sau»

Đặt tên «Để sau» thay «Bỏ qua» cho câu hỏi về căn, vì việc chưa mất, chỉ chuyển sang Cần xem; «Bỏ qua»
vẫn giữ nguyên ở những chỗ đã duyệt (onboarding SĐT, trường tuỳ chọn) — xem quyết định K3.

- **Telegram**: thêm một nút «⏭ Để sau» ở hàng cuối của câu hỏi lại (không thêm vào câu hỏi gốc, để câu gốc
  không dài thêm). Bấm → đóng câu hỏi (`skipped_at`, `skip_how = button`), khoá nút theo BTNLOCK
  («✓ Để sau» + «↩ Chọn lại» trong 10 phút), gửi câu xác nhận một dòng kèm nút mở Cần xem.
- **Cầu Zalo/WA**: «Để sau» là một lựa chọn gõ số, đứng **cuối** danh sách số của câu hỏi lại.
  Số phải **nối tiếp** các số đang mở trong cùng đợt hiển thị: thẻ tin mới vừa gửi + câu hỏi lại (xem 3.7 về
  DUPQNUM). Ví dụ thẻ mới có 1–3, câu hỏi lại về bài cũ có 4–6, «Để sau» là 7. Gõ chữ «để sau» / «de sau» /
  «bỏ qua» / «skip» khi chỉ có một câu hỏi lại đang mở cũng được nhận.
- **Câu hỏi gốc trên Telegram cũng nhận chữ «để sau»** khi đang ở bước gõ (Q1–Q3), giống «bỏ qua» đã có ở
  `bot.py:759`.

### 3.5 Bỏ qua thì vào Cần xem thế nào

Không thêm loại mục mới cho câu hỏi gắn căn: mỗi loại đã có chỗ trong Cần xem (bảng mục 1). Chỉ thêm **dấu
«đã để sau»** để trang và bot biết đừng hỏi lại nữa, và để mục nổi lên đầu nhóm.

| Loại | Mục Cần xem dùng | Hiện ra sao | Hết hạn |
|---|---|---|---|
| `field` (Q3) | mục «Căn nháp» sẵn có | dòng phụ đổi từ «thiếu N mục» thành «còn hỏi: quận, phòng tắm» (tên trường thật, tối đa 2 tên + «…») | như nháp hiện nay: 7 ngày nhắc 1 lần, 30 ngày sang «Nháp cũ», không xoá |
| `dup`, `sibling` (Q5, Q5b) | mục «Tin trùng» sẵn có | như hiện nay; `sibling` thêm chữ «còn hỏi số căn / tầng» | 3 ngày → Nháp (giữ nguyên DUPEXP) |
| `photo` (Q7, Q7b) | «Ảnh chờ chọn bài» / «Ảnh thêm cho căn đã lưu» | như hiện nay | 5 ngày (giữ nguyên) |
| `bundle` (Q8) | «Bài nhiều loại căn» | như hiện nay | không đổi |
| `onboarding`, `contact` (Q1, Q1b, Q2) | **không vào Cần xem** (không phải căn) — xem K3 | Hồ sơ hiện dòng «Chưa có SĐT» như hiện nay | không |

Dấu «đã để sau» trên trang Cần xem v3 (`webapp/static/v3/pages-canxem.js`): một nhãn nhỏ «Để sau lúc HH:MM»
ở cột phải của dòng, màu trạng thái trung tính; sắp các mục có dấu lên đầu nhóm. Đếm số trên huy hiệu Cần xem
không đổi (mục đã có sẵn trong danh sách).

### 3.6 Không trả lời, không bấm «Để sau» (K1 đã quyết: 30 phút)

- 30 phút sau câu hỏi gốc mà chưa có bài mới nào (câu chưa được hỏi lại): **hỏi lại một lần** bằng C1/C2.
- 30 phút sau lần hỏi lại mà vẫn chưa trả lời: tự đánh dấu để sau (`skip_how = auto_timeout`), gỡ nút của câu hỏi
  lại, thêm dòng C11 vào câu hỏi cũ. Không gửi tin mới (môi giới đang vắng, gửi thêm chỉ thành tin rác).

Lý do chọn 30 phút:
- trùng mốc đã duyệt của câu ghép ảnh (`PHOTO_QUESTION_WAIT = 30 * 60`, `feat_intake.py:3524`);
- trùng phiên hỏi đáp qua cầu (`SESSION_SECONDS = 30 * 60`, `db/bridge.py:12`): quá 30 phút môi giới gõ số
  trên Zalo/WA đã nhận câu «hết hạn trả lời ở đây» (`zalo_bridge/core.js:31`), nên giữ câu hỏi lâu hơn trên
  cầu cũng không trả lời được;
- 10 phút (mốc nhắc câu trùng) quá ngắn cho người đang dẫn khách đi xem nhà.

Riêng `dup` giữ nhắc 1 lần sau 10 phút như hiện nay; không thêm mốc 30 phút vì mục đã ở Cần xem từ đầu.

### 3.7 Ảnh hưởng tới luật đã duyệt

| Luật | Ảnh hưởng | Phải đổi? |
|---|---|---|
| ZALO-GATEFIX G1–G4 (03/12) | Mở rộng G3 từ 2 loại câu hỏi ra mọi loại; giữ G1, G2, G4 | Không đổi luật; đổi chỗ lưu (`pending_asks` thay bộ nhớ) và câu dẫn |
| Ảnh vào bài mới nhất (01/12) | Ảnh không chữ ≤ 10 phút sau bài mới nhất vẫn ghép ngay vào bài đó; **không** coi là «bài mới» nên không kích hoạt hỏi lại, không tính là bài thứ hai ở 3.2-2 | Không đổi; ghi rõ trong code: ảnh ghép vào bài đang có không phải bài mới |
| FIX5b (29/11) | Thẻ chờ + chữ sau ảnh: chữ có giá + đường khác = bài mới → được tính là bài mới cho 3.2; chữ sửa thẻ thì không | Không đổi; dùng chung `listing_rules.photo_first_text_is_post` làm điều kiện «bài mới» |
| BTNLOCK (24/11) | Nút «Để sau» là câu đảo được: «✓ Để sau» + «↩ Chọn lại» 10 phút. Qua cầu phải đánh dấu hàng relay đã trả lời (luật BTNLOCK phần cầu) | Không đổi luật; thêm nút mới vào danh sách 62 câu |
| DUPQNUM / R14.3 (03/12) | **Phải đổi phạm vi**: hiện số chỉ nối tiếp giữa các tin **của cùng bài** (`additive_offset`, `intake/bridge_relay.py:185-206`); tin khác bài đánh lại từ 1 (`db/bridge.py:372-376`). Câu hỏi lại nói về bài **cũ** nhưng đứng ngay sau thẻ bài **mới**; môi giới gõ số không trích dẫn thì bot thử câu **mới nhất** trước (`bridge_save.py:276-291`) → số «1» định chọn trên thẻ mới sẽ rơi vào câu hỏi lại | **Có**: số không trùng trong **cùng đợt hiển thị** (thẻ mới + câu hỏi lại gửi liền nhau), không chỉ cùng bài |
| Câu trùng qua cầu có số (03/12) | Câu trùng hỏi lại qua cầu kèm số + số «Để sau» cuối cùng | Không đổi |
| Không bao giờ im lặng (01/12) | Bỏ 3 chỗ im lặng ở 1.1 (Q3 xoá câu, Q1b xoá bước, Q5b nuốt bài) | Có, sửa code |
| Ít thao tác nhất (28/11) | Hỏi lại 1 lần, bài thứ hai tự để sau, không bắt bấm | Phù hợp |
| DUPEXP 3 ngày → Nháp | Không đổi | Không |

## 4. Test chấp nhận dự kiến và chia lượt code

Một tệp `tests/test_pending_skip_04_12.py` (python) + `zalo_bridge/test_pending_skip_04_12.js` (node, gọi qua
pytest như GATEFIX). Mỗi test ≤ 30 giây, có `--timeout`.

**Lượt 1 — sổ câu hỏi + hỏi lại chung (Telegram)** — tệp: `db/` (bảng mới), `intake/feat_intake.py`, `bot.py`,
`core/state_persistence.py`.
- P1 `test_field_question_reasked_after_new_card`: đang hỏi quận bài A, dán bài B → thẻ B, rồi đúng 1 câu hỏi
  lại trả lời vào thẻ A, có tên A trong thân câu, có nút «Để sau». Cổng: 0 tin nào giữa thẻ B và câu hỏi lại.
- P2 `test_reask_only_once_second_post_skips`: dán thêm bài C → không hỏi lại lần 2; thẻ C có dòng «để ở Cần
  xem»; `pending_asks.skip_how = auto_second_post`; `review_queue.list_items` có A với dấu để sau.
- P3 `test_sibling_question_does_not_eat_post`: đang chờ «số mấy / tầng mấy», dán bài → bài thành nháp, câu
  số căn được hỏi lại (sửa Q5b).
- P4 `test_onboarding2_phone_reasked`: Q1b như Q1 (sửa `bot.py:1127-1129`).
- P5 `test_pending_survives_restart`: hỏi SĐT, giả lập khởi động lại (xoá `user_data`), dán bài → vẫn hỏi lại.
- P6 `test_album_counts_as_one_post`: album 6 ảnh khi đang chờ → 1 câu hỏi lại, không tính là 6 bài.
- P7 `test_photo_to_latest_post_is_not_new_post`: ảnh không chữ ≤ 10 phút sau bài mới nhất → không hỏi lại.
- P8 `test_no_reask_within_60s`: bài mới tới < 60 giây sau câu hỏi → không hỏi lại ở bài này.

**Lượt 2 — «Để sau» + Cần xem** — tệp: `intake/feat_intake.py`, `intake/review_queue.py`,
`webapp/static/v3/pages-canxem.js`, `webapp/api*.py` nếu cần trường mới.
- P9 `test_skip_button_moves_to_canxem`: bấm «Để sau» → câu xác nhận 1 dòng + nút mở Cần xem; nút khoá
  «✓ Để sau» + «↩ Chọn lại»; bấm lại sau 10 phút → «Đã chọn rồi».
- P10 `test_skip_word_on_typed_step`: gõ «để sau» khi đang hỏi quận → như bấm nút.
- P11 `test_auto_timeout_30min`: 30 phút không trả lời → gỡ nút, câu cũ có dòng «để ở Cần xem», không tin mới;
  hẹn giờ phục hồi sau khởi động lại.
- P12 `test_canxem_shows_skipped_label`: mục có nhãn «Để sau lúc HH:MM», nằm đầu nhóm; dòng phụ nháp «còn hỏi:
  quận, phòng tắm».
- P13 `test_multi_pending_one_grouped_reask`: 3 câu chờ → 1 câu gộp, tối đa 3 dòng, nút «Để sau tất cả».
- Ảnh 390px Cần xem v3 có nhãn mới (cổng giao diện theo CLAUDE.md).

**Lượt 3 — cầu Zalo/WA** — tệp: `intake/bridge_relay.py`, `db/bridge.py`, `bridge_save.py`,
`zalo_bridge/core.js`, `whatsapp_bridge/bridge.py`.
- P14 `test_bridge_reask_quotes_original_post` (Zalo + WA): câu hỏi lại có `quote_ref` = `src_ref` của bài cũ,
  không phải bài mới.
- P15 `test_bridge_numbers_unique_across_card_and_reask`: thẻ mới 1–3, câu hỏi lại 4–6, «Để sau» 7; gõ «2»
  không trích dẫn → chọn trên thẻ mới.
- P16 `test_bridge_skip_number_and_word`: gõ số «Để sau» hoặc chữ «để sau» → hàng relay đánh dấu đã trả lời
  (BTNLOCK cầu), câu xác nhận đi về đúng kênh.
- P17 `test_bridge_album_one_reask` (node): album qua Zalo khi đang chờ → 1 câu hỏi lại.

**Lượt 4 — câu chữ + tiếng Anh**: dán câu đã duyệt, test so nguyên văn vi + en.

Mỗi lượt chạy tầng nhanh + `tests/acceptance/intake2` (luật «sửa feat_intake phải chạy intake2», 01/12).

**Lượt 1 đã làm (nhánh `claude/pending-skip-spec`, test `tests/test_pending_skip_04_12.py`, 14 test):**
- Sổ `pending_asks` (`db/pending_asks.py`), ghi câu trường thiếu (`_ask_missing`, chưa ghi nhánh form web) và câu
  sibling; câu onboarding/SĐT/sửa liên hệ đồng bộ từ cờ trong bộ nhớ (`intake/pending_ask.sync_state`, giờ hỏi
  không rõ nên luật «hỏi ≥ 60 giây» chỉ áp cho câu gắn căn).
- Hỏi lại một lần sau thẻ bài mới bằng C1 (trích thẻ bài cũ, K4) hoặc C2; bài mới tới khi câu đã hỏi lại → tự để
  sau, dòng C10 cuối thẻ (câu trạng thái tự để sau thì im, chưa có câu duyệt cho trường hợp này).
- Nút C4 «⏭ Để sau» + C8 + nút C7 mở `/canxem`, khoá nút BTNLOCK; câu trạng thái để sau dùng C12.
- Cần xem: `review_queue.list_items` gắn `skipped_at` (chưa có nhãn/thứ tự trên giao diện, để lượt 2).
- Bỏ câu «tạm gác bước nhập giá» (bot.py early router + `_handle_answer`); e2e F6a đổi thành kiểm câu đó vắng.
- Persistence: `onboarding`, `onboarding2`, `editing_contact`, `pending_question`, `same_post_sibling` qua restart.
- Còn lại: hẹn giờ 30 phút + C11 (K1), C3/C5/C9 gộp, gõ chữ «để sau», nhãn C13–C15 (lượt 2); cầu P14–P17 và
  đánh số qua cầu (lượt 3); tiếng Anh (lượt 4).

**Lượt 2 đã làm (cùng nhánh, test `tests/test_pending_skip2_04_12.py`, 15 test, P9–P13):**
- Hẹn giờ K1 `pending_ask.timer_tick` mỗi 60 giây (`bot.register_jobs`, tên `pending_ask_timer`), đọc sổ trong DB nên
  khởi động lại không mất: 30 phút → hỏi lại một lần (C1/C2, gộp C3 nếu ≥ 2 câu gắn căn); thêm 30 phút →
  `auto_timeout`, câu hỏi lại gỡ nút + dòng C11 (câu không gắn căn: chỉ gỡ nút, im; bỏ cờ bước gõ theo K3).
  Giờ yên lặng của môi giới: hoãn hỏi lại tới khi hết giờ yên lặng.
- Câu gộp C3 (tối đa 3 dòng, C3a/C3d) + nút từng bài (mở lại câu C1 của bài đó) + C5 → C9 + C7. Câu không gắn căn
  không vào câu gộp (không có câu duyệt cho dòng đó); khi có ≥ 2 câu gắn căn, câu không gắn căn chờ hẹn giờ.
- Gõ «để sau» / «de sau» (Telegram, cả khi qua cầu vì đi chung `bot.on_text`) khi đang ở bước gõ của câu hỏi hoặc
  trong 30 phút sau câu hỏi lại = bấm nút. «bỏ qua» giữ nghĩa cũ ở bước SĐT onboarding.
- BTNLOCK: «⏭ Để sau» / «⏭ Để sau tất cả» đổi sang kiểu A: «✓ Để sau» + «↩ Chọn lại» 10 phút; «Chọn lại» mở lại
  câu hỏi (bỏ dấu để sau, trả cờ bước gõ). Lượt 1 dùng kiểu M nên chưa có «Chọn lại».
- Cần xem: `skipped_label` C13 (giờ Việt Nam, máy chủ ghép chữ), dòng phụ C14 cho nháp, C15 thêm cho tin trùng chờ
  số căn; mục để sau lên đầu nhóm. Trang v3 vẽ nhãn ở cột phải dòng 3 (thay «giữ đến khi xử lý»), lớp `.cx-later`.
  Ảnh 390px: `ui/pendskip-canxem-2026-12-04/png/` (script `shoot.py`, máy chủ thật + DB tạm).

## 5. Quyết định

Đã quyết hết ngày 04/12: xem mục 0.1 (K1 30 phút, K2 tự để sau + dòng C10, K3 bỏ qua hẳn, K4 trích thẻ tóm tắt).

## 6. Lượt 3 cầu + lượt 4: thiết kế để code (điều phối giao 04/12, trên `ed27a9e1`)

Đọc code trước khi viết (đã xác minh): câu hỏi lại gửi qua `pending_ask._send` với `relay_as(relay_kind)`; câu
trường thiếu dùng kind `ask_field` nên trích dẫn kế thừa `quote_ref` của thẻ cũ (`bridge_relay.py` nhánh
`kind == "ask_field" and replied_relay`), còn câu `sibling` dùng kind `card` nên lùi về `latest_source` = **bài mới**
(sai bài). Nút `pask:*` chưa nằm trong danh sách tiền tố được đánh số qua cầu, nên câu hỏi lại qua Zalo/WA không có
số «Để sau». Số của câu hỏi lại đánh lại từ 1 (chỉ nối tiếp khi cùng bài, `additive_offset`), và
`bridge_save.answer_to_bot` với ≥ 2 câu mở chỉ thử câu mới nhất rồi nhắc trích dẫn.

- **D1 — số «Để sau» qua cầu.** `pask:skip:` và `pask:skipall:` được đánh số qua cầu, nhãn = C6 bỏ phần số:
  «Để sau (em để ở Cần xem)» / en «Later (kept in To review)» (en khi nút là C4/C5 tiếng Anh). `pask:open:`
  (nút từng bài dưới C3) cũng được đánh số, giữ nhãn «{post}». Số «Để sau» luôn là số **cuối** của câu hỏi lại.
- **D2 — trích dẫn (P14).** `pending_ask._send` gửi mọi câu hỏi lại bằng kind mới `reask`. Với `reask`:
  `quote_ref` = `quote_ref` của bản relay mà câu hỏi lại trả lời vào (thẻ bài cũ → `src_ref` bài cũ); không có
  relay đó thì `None`. **Không bao giờ** lùi về `latest_source` (đó là bài mới). Câu không gắn căn (onboarding,
  liên hệ) không trích (mục 3.3).
- **D3 — số nối tiếp trong một đợt hiển thị (P15).** Với kind `reask`, số bắt đầu sau số lớn nhất của các câu mở
  cùng kênh được ghi trong `REASK_BATCH_SECONDS = 120` giây trước đó (thẻ bài mới vừa gửi), trừ chính tin đó.
  Không có câu nào trong khoảng đó (hẹn giờ 30 phút) → bắt đầu từ 1.
- **D4 — đọc số không trích dẫn (P15).** Trong `answer_to_bot`, ≥ 2 câu mở, số gõ không có trong câu mới nhất:
  nếu câu mới nhất có lựa chọn `pask:` thì tìm trong các câu mở ghi trong 120 giây trước nó; đúng **một** câu có
  số đó → chọn câu đó. Ngoài trường hợp này giữ nguyên luật cũ (nhắc trích dẫn).
- **D5 — gõ chữ «Để sau» qua cầu (P16).** Tin không trích dẫn (hoặc trích đúng câu hỏi lại) mà chữ chuẩn hoá là
  một trong «để sau», «de sau», «bỏ qua», «skip» (spec 3.4), và có **đúng một** câu mở mang lựa chọn
  `pask:skip:`/`pask:skipall:` → xử lý như gõ số của lựa chọn đó (callback + đánh dấu hàng relay đã trả lời).
  Khác đi thì giữ đường cũ (chữ vào bot; bot tự xử «để sau» như Telegram).
- **D6 — album (P17).** Album qua cầu khi có câu chờ = một bài: đúng một câu hỏi lại sau thẻ.
- **D7 — tiếng Anh (lượt 4).** Mọi câu C1–C15 lấy nguyên văn từ tệp copy (vi + en). Khoá BTNLOCK của nút `pask:`
  khi câu hỏi tiếng Anh: «✓ Later», «↩ Change», toast «Already chosen» (bảng copy mục 4). Ngôn ngữ = ngôn ngữ của
  câu hỏi trong sổ (`pending_ask._lang`), vì bot môi giới không truyền `lang_of` cho khoá.
- **Câu thiếu trong bảng duyệt (không tự viết, gửi điều phối):** dòng «Gõ số để chọn:» của cầu khi câu hỏi tiếng
  Anh; câu báo «Câu hỏi này đã được trả lời rồi ạ ✓» (nút cũ) bản tiếng Anh; «Đã quá 10 phút, không thể chọn lại.»
  bản tiếng Anh.

**Lượt 3 cầu + lượt 4 đã làm (nhánh `claude/pendskip-bridge-en`, test `tests/test_pending_skip_bridge_04_12.py` 15 test
P14–P17, `tests/test_pending_skip_copy_04_12.py` 43 test so nguyên văn vi + en):** D1–D5, D7 như trên; D6 không cần
sửa (album qua cầu đã ra đúng 1 câu hỏi lại). Ngôn ngữ khoá BTNLOCK của nút `pask:` đi qua `lang_of` của
`ChoiceLockUI` (`bot._pask_lock_lang`), không giữ trạng thái giữa hai lần bấm.
