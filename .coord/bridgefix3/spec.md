# BRIDGEFIX3: cầu Zalo/WA, 5 lỗi thử thật 27/11 (Khanh quyết 27/11 bằng popup)

Nhánh `bridgefix3` từ main 4c601ce3. Một người sửa cho cả vùng cầu. Sonnet code, Opus viết test chấp nhận + kiểm.
Test: test lượt + tầng nhanh. KHÔNG `-n 4`, không chạy cả bộ.

Bằng chứng (staging 27/11, giờ VN):
- 15:24 Zalo gửi 1 ảnh có chú thích là bài. Telegram chỉ nhận ảnh, mất chữ, rồi ảnh vào Cần xem.
- 15:30:48 có bài WA chuyển tới, phiên cầu đổi sang whatsapp. 15:31:24 Zalo trả lời "1" cho câu hỏi số phòng tắm thì bị
  nuốt im lặng (answer_to_bot trả `no_session`, core.js thả câu ngắn vào `ignore_chat`), nút trên Telegram còn nguyên.
- 15:30:50 ảnh Zalo lẻ lúc 15:24 bị ghép vào bài WA (log `bridge join gap_s=376 level=sure`).
- Bài chữ 15:06 được câu giữ bài nói "sau đó anh vẫn gửi được, giữ 5 ngày", nhưng 15:16 lại báo "đã đưa vào mục Cần xem".

## 1. Chú thích của ảnh bị mất
- `zalo_bridge/bridge.js` ~dòng 143–154: tin ảnh của Zalo có chữ ở `content.title` (hoặc `description`, theo kiểu
  `TAttachmentContent` của zca-js). Đưa `caption` vào sự kiện ảnh THỨ NHẤT của tin; các ảnh còn lại không có caption.
  `batch.js:263` đã nhận `ev.caption`.
- Log một dòng `bridge caption len=<n>` khi có chú thích. Chỉ ghi độ dài, không ghi nội dung.
- Kiểm `whatsapp_bridge/` có cùng lỗi không (ảnh/video có caption). Có thì sửa cùng lượt, kèm test.
- Test biên:
  - 1 ảnh + chú thích là bài → 1 lô có chữ + ảnh (thẻ đọc được giá).
  - Album 3 ảnh + chú thích → chữ thêm đúng 1 lần.
  - Ảnh không chú thích → như cũ.
  - `title` rỗng, chữ ở `description` → vẫn lấy được.

## 2. Mỗi kênh một phiên (Khanh: "Mỗi kênh một phiên")
- `db/bridge.py`: `bridge_sessions` khoá `(broker_id, channel)`. SQLite không đổi được PK, nên migration dựng lại bảng
  một lần trong transaction: tạo bảng mới, chép dòng cũ, đổi tên. Migration phải chạy song song an toàn như các
  migrate hiện có.
- API:
  - `open_session(b, ch)` chỉ thay dòng của kênh `ch`.
  - `active_channel(b, channel=ch)`: phiên của đúng kênh đó còn hạn thì trả `ch`, ngược lại `None`.
  - `active_channel(b)` (không truyền kênh): kênh có phiên còn hạn với `last_at` mới nhất, không có thì `None`.
  - `refresh_session(b, ch)` chỉ đụng dòng của kênh `ch`.
  - Dọn phiên hết hạn (db/bridge.py ~432) giữ nguyên ý nghĩa.
- Định tuyến tin bot → kênh (`intake/bridge_relay.py` RelayRequest, ~dòng 283–330). Mỗi tin gửi đi phải về ĐÚNG kênh
  của bài nó trả lời, thứ tự ưu tiên:
  1. `reply_to_message_id` / `message_id` (khi sửa tin) khớp `bridge_source.tg_message_id` hoặc
     `bridge_relay_out.tg_message_id` của kênh nào thì dùng kênh đó.
  2. Không khớp gì thì dùng `active_channel(b)` (phiên mới nhất).
  Tương tự cho `editMessageReplyMarkup` (`latest_version` theo đúng kênh của tin).
  Các chỗ `active_channel(uid)` khác trong feat_intake / feat_bridge chỉ dùng để hỏi "có phiên nào không" thì giữ.
  Chỗ nào dùng giá trị kênh (feat_intake ~2995, ~3145; feat_bridge ~305) thì lấy kênh của bài
  (`forward_source` của paste_draft / update) thay vì phiên mới nhất.
- Test biên:
  - Zalo và WA cùng mở phiên. Câu hỏi trường của bài Zalo chỉ đi Zalo, của bài WA chỉ đi WA.
  - Bài WA tới sau, Zalo trả lời "1" trích câu hỏi → nút trên Telegram được bấm, tin Telegram sửa thành
    "✓ <Trường>: <giá trị>" / "Đã xử lý bên Zalo" như BRIDGEFIX2.
  - Một kênh hết hạn, kênh kia còn → kênh kia vẫn hoạt động.
  - Dữ liệu cũ một dòng/môi giới → sau migrate vẫn đọc được.
  - B1 (điều phối 27/11): phiên Zalo và WA cùng mở, mỗi kênh có câu hỏi mở. Trả lời Zalo bấm đúng câu Zalo, trả lời
    WA bấm đúng câu WA, tin Telegram đúng câu đó đổi (câu kia giữ nguyên nút).
  - Đột biến khoá lại về chỉ broker_id → B1 phải đỏ.

## 3. Trả lời không khớp phiên nào thì báo lại, không nuốt
- `bridge_save.answer_to_bot` khi không có phiên cho kênh: trả `{"ok": False, "error": "no_session"}` như cũ.
- `zalo_bridge/core.js` handleMessage: `answerToBot` trả không ok thì log `bridge answer drop why=<error>` (không id,
  không nội dung).
- Nếu tin là câu trả lời ngắn (khớp `^\s*\d+\.?\s*$`, hoặc có trích một tin của cầu) và lỗi là `no_session`, nhắn
  lại môi giới trên kênh đó đúng 1 câu:
  "Câu hỏi này đã hết hạn trả lời ở đây. Anh mở bot TrueNest trên Telegram để trả lời, hoặc gửi lại bài vào đây nhé."
  (Pronoun theo cách cầu đang dùng; câu cố định, đặt ở một hằng.)
- Không chặn tin dài: bài mới vẫn vào lô như cũ.
- WA bridge có đường tương đương thì làm như vậy.
- Test biên:
  - Không phiên + "1" → có log drop + đúng 1 câu báo lại, không lượt bấm nào lên bot.
  - Có phiên → như cũ.
  - Không phiên + bài dài → vào lô, không câu báo lại.

## 4. Không ghép chéo kênh (Khanh: "Chỉ ghép cùng kênh"; "log lại tin nào từ kênh nào và chỉ gợi ý ghép đúng tin từ kênh đó")
- Kênh là `zalo` / `whatsapp` / `telegram`. paste_drafts.forward_source `Zalo`/`WhatsApp`/NULL quy ra như vậy, NULL là
  `telegram`.
- `tg_listings` thêm cột `source_channel TEXT` (migration ALTER ADD COLUMN). Căn MỚI luôn ghi kênh lúc tạo
  (`zalo`/`whatsapp` từ `forward_source`, còn lại `telegram`; tìm mọi đường tạo căn). Căn CŨ NULL = KHÔNG RÕ KÊNH:
  không bao giờ là đích tự ghép hay gợi ý của bất kỳ kênh nào, ảnh đó vào Cần xem (điều phối chốt 27/11). Căn cứ đổi
  schema là câu Khanh ở dưới; ghi câu đó vào commit.
- `intake/review_queue.bridge_join_candidates(broker_id, received_at, now=None, channel=None)`: truyền `channel` thì chỉ
  trả đích cùng kênh. Mọi nơi gọi (feat_intake `_route_bridge_photos` ~2130, `bridge_suggestion` ~148, màn Cần xem
  ~492) truyền kênh của ảnh. Ảnh không rõ kênh thì coi là telegram.
- `feat_intake.handle_forward_text` ~2847: ảnh đang giữ chỉ nhận khi `forward_source == fwd_source`.
- Ứng viên khác kênh bị loại hẳn, không hạ xuống suggest.
- Mỗi dòng log `bridge join ...` thêm `photo_ch=<kênh> target_ch=<kênh>`.
- Test biên:
  - Ảnh WA 10 s sau chữ Zalo → không ghép, không hỏi, vào Cần xem.
  - Chữ WA khi chỉ có ảnh Zalo đang giữ → không nhận ảnh đó.
  - Ảnh Zalo 2 s sau chữ Zalo, kể cả khi chữ đã thành căn → vẫn ghép (hồi quy ca 15:29).
  - Ảnh Telegram thẳng + bài Zalo đang giữ → không ghép.
  - Có cả ảnh Zalo và ảnh WA đang giữ, bài Zalo tới → chỉ lấy ảnh Zalo.
  - Cần xem chỉ gợi ý đích cùng kênh.

## 5. Ảnh muộn > 10 phút và câu 10 phút (Khanh: "Hỏi lại Có/Không", "Đổi lời cho khớp")
- Ảnh cầu tới quá 10 phút, và có ĐÚNG 1 bài chữ đang giữ cùng kênh (paste_draft có chữ, chưa có ảnh, còn hạn 5 ngày):
  bot hỏi "Ghép ảnh này vào bài <nhãn>?" với 2 nút Có / Không. Dùng lại luồng hỏi gợi ý (level=suggest) có sẵn nếu được.
  - Có → ghép như sure.
  - Không → ảnh vào Cần xem như hiện nay.
- Có 0 hoặc ≥ 2 bài như vậy → như hiện nay.
- Câu 10 phút (`feat_bridge.text_wait_review_job` ~413) đổi thành:
  "Quá 10 phút chưa có ảnh, bài vẫn được giữ 5 ngày. Ảnh {pronoun} gửi sau em sẽ hỏi {pronoun} có ghép vào bài này không."
- Câu giữ bài bản cầu (`feat_intake._kept_notice` bridge ~583) đổi vế "sau đó {pronoun} vẫn gửi được" thành
  "ảnh gửi sau em sẽ hỏi {pronoun} ghép". Vẫn đúng một câu có cả "10 phút" và "5 ngày", nút Hủy giữ nguyên.
- Test biên:
  - Ảnh Zalo 15 phút sau bài chữ Zalo duy nhất → câu hỏi Có/Không. Có → ghép, Không → Cần xem.
  - 2 bài chữ đang giữ → không hỏi.
  - Bài duy nhất nhưng khác kênh → không hỏi.
  - Câu 10 phút mới gửi đúng 1 lần.

## Quy ước
- Không in token, id, số điện thoại, nội dung tin trong log.
- Test JS trong `zalo_bridge/test_*.js` (chạy `node --test`). Test Python dùng `tests/bridgefix_driver.py` nếu hợp.
- Tệp test mới: `tests/test_bridgefix3_27_11.py` (+ `zalo_bridge/test_bridgefix3.js`).
