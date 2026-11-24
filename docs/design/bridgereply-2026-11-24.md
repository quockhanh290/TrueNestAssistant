# BRIDGEREPLY — trả lời qua Zalo/WhatsApp ghép đúng câu hỏi (Khanh duyệt 24/11/2026)

## Lỗi thật (staging 24/11)
Hai câu hỏi cùng mở trong `bridge_relay_out`: relay 6 = thẻ tóm tắt căn 2PN (nút 1–3), relay 7 = câu
hỏi trùng căn 1PN (nút 1–4). Môi giới gõ một số định trả lời thẻ 2PN; số bị ghép vào relay 7
(`dup:keepold … :a`) → "em bỏ tin mới, giữ căn cũ". Nguyên nhân: `bridge_save.answer_to_bot` luôn lấy
`latest_relay(with_options=True)`; cầu Zalo bỏ qua `data.quote`; cầu WA không đọc `context.id`;
không cầu nào lưu mã tin đã gửi.

## Đo trước (đọc mã zca-js 2.2.0, chưa thử máy thật)
- Tin đến: `msg.data.quote` kiểu `TQuote` (`dist/models/Message.d.ts:49,54-64`): `globalMsgId:number`,
  `cliMsgId:number`, `ownerId`, `msg`, `ts`…
- `api.sendMessage` trả `{message: {msgId:number}|null, attachment: [...]}` (`apis/sendMessage.d.ts:3-6`).
- Suy luận (CHƯA chứng minh): `message.msgId` lúc gửi = `quote.globalMsgId` khi môi giới trích dẫn tin
  đó (`deleteMessage.js:31` dùng `globalMsgId: data.msgId`). Vì chưa chắc, cầu gửi CẢ HAI mã
  (`globalMsgId`, `cliMsgId`) xuống, khớp mã nào cũng được, và log "trích dẫn khớp / không khớp"
  (không in mã) để đo trên staging.
- WA Graph: gửi tin trả `{"messages":[{"id":"wamid…"}]}`; tin trả lời có trích dẫn (kể cả bấm nút)
  mang `context.id` = mã tin được trích.

## R1. Lưu mã tin ngoài của mỗi câu hỏi (db/bridge.py)
- `bridge_relay_out` thêm hai cột (migrate tự `ALTER TABLE … ADD COLUMN` nếu thiếu, chịu được chạy
  song song — lỗi "duplicate column" bỏ qua): `ext_msg_id TEXT`, `answered_at REAL`.
- `mark_relay_sent(row_id, *, ext_msg_id=None, now=None, path=None)`: ghi `sent_at` như cũ; có
  `ext_msg_id` thì ghi (ép `str`).
- Zalo: `bridge.js` `send` **trả về** kết quả `api.sendMessage`; `core.js tick()` lấy
  `res?.message?.msgId` (ép String, thiếu thì `null`) và gọi `deps.markRelaySent(row.id, extId)`;
  `pyio.markRelaySent(rowId, extId)` gửi `{"row_id", "ext_id"}`; `save_cli` worker `relay_sent`
  chuyển `ext_msg_id=req.get("ext_id")`.
- WA: `_graph_post(payload)` trả **mã tin** (`messages[0].id`, chuỗi) khi thành công, `""` khi lỗi
  (giữ được kiểu dùng như bool). `wa_send_text` trả đúng giá trị đó. `_tick_once` ghi mã đó vào
  `mark_relay_sent(..., ext_msg_id=…)` (giá trị không phải chuỗi khác rỗng — vd `True` của bản giả
  trong test — thì không ghi mã).

## R2. Câu đang mở
Một hàng `bridge_relay_out` là **câu đang mở** của (môi giới, kênh) khi đủ cả bốn:
1. có lựa chọn (`options_json` khác rỗng/`[]`);
2. `answered_at IS NULL` (chưa được trả lời — qua cầu hoặc bấm nút trong Telegram);
3. chưa bị thay: không có hàng nào **mới hơn** cùng môi giới, cùng kênh, cùng `tg_message_id`
   (khác NULL) — bot sửa tin (editMessageText, kể cả sửa bỏ nút) là thay câu cũ;
4. chưa hết hạn: `now − created_at ≤ RELAY_OPEN_SECONDS = 24 giờ`.
Hàm công khai `open_relays(broker_id, channel, *, now=None, path=None) -> list[dict]` (mới nhất trước,
mỗi dict có thêm `options` đã giải mã).

## R3. Đánh số nối tiếp (lúc ghi câu hỏi, `add_relay`)
- Số in ra cho môi giới là `n` trong `options_json` của hàng. `add_relay` **dời** số khi ghi:
  `base` = số lớn nhất đang dùng bởi các câu đang mở khác (0 nếu không có); lựa chọn thứ i (i từ 1)
  được `n = base + i`. Ví dụ: thẻ 2PN mở 1–3 thì câu trùng 1PN tới sau thành 4–7.
- Bot sửa một câu đang mở (cùng `tg_message_id`): hàng mới **giữ base của hàng bị thay** nếu dải
  mới không đè dải của câu đang mở khác; đè thì dùng luật `base` ở trên (không tính hàng bị thay).
- Số đã ghi không bao giờ đổi. Một câu đóng lại không làm số của câu khác đổi nghĩa. Khi không còn
  câu nào mở, câu mới bắt đầu lại từ 1.
- `data` của lựa chọn giữ nguyên (callback_data của Telegram); chỉ `n` dời. Cầu in `n` như cũ
  (`\n{n}. {label}`), nút WA vẫn `n:{n}`.

## R4. Ghép câu trả lời (`bridge_save.answer_to_bot(telegram_id, text, channel, quote_ids=None)`)
Các bước kiểm cũ giữ nguyên (`no_broker`, `source`, `empty`, `no_session`). Sau đó:
1. **Có trích dẫn**: `quote_ids` (danh sách chuỗi, bỏ rỗng) khớp `ext_msg_id` của một hàng cùng môi
   giới + kênh → hàng đó là "câu được trích".
   - Tin là một số (`^\s*\d+\.?\s*$`) và câu được trích **đang mở** và có lựa chọn số đó → callback
     cho câu đó.
   - Tin là một số nhưng câu được trích đã đóng, hoặc số không thuộc câu đó → **nhắc** (bước 4).
   - Tin là chữ → `text` như cũ, `tg_message_id` = của câu được trích.
   - Không khớp hàng nào → coi như không trích dẫn.
2. **Không trích dẫn, tin là một số**: câu đang mở có lựa chọn số đó (nhiều câu cùng có — chỉ xảy
   ra với hàng cũ trước bản này — thì lấy câu mới nhất) → callback cho câu đó.
   Không câu mở nào có số đó mà vẫn còn câu mở → **nhắc**. Không còn câu mở nào → `text` như cũ.
3. Tin là chữ, không trích dẫn → `text` như cũ (`tg_message_id` của hàng mới nhất).
4. **Nhắc**: không gửi gì cho bot; ghi một hàng `bridge_relay_out` không lựa chọn,
   `tg_message_id NULL`, để cầu gửi cho môi giới:
   `Số {n} không khớp câu hỏi nào đang chờ. Các câu đang chờ:` rồi mỗi câu đang mở một dòng
   `• {dòng đầu của câu, tối đa 60 ký tự}: {n đầu}–{n cuối}` (một lựa chọn thì chỉ `{n}`), mới nhất
   cuối cùng. Không còn câu mở (trích câu đã đóng): `Câu hỏi đó đã xong, hiện không còn câu nào chờ
   trả lời.` Trả `{"ok": True, "kind": "remind"}`.
5. Callback thành công → đặt `answered_at` cho câu đó ngay (câu đóng, số của nó không còn dùng).
6. Kết quả thêm khoá `quote`: `"matched"` / `"unmatched"` / `"none"`. Cầu ghi log một dòng
   `bridge answer kind=<kind> quote=<quote>` — không in mã, số điện thoại hay nội dung.

## R5. Nhận trích dẫn ở cầu
- Zalo `bridge.js normalize`: tin chữ có `data.quote` → `raw.replyTo = [globalMsgId, cliMsgId]`
  (lọc rỗng, ép String). `core.js` gọi `deps.answerToBot(tgId, body, raw.replyTo || [])`;
  `pyio.answerToBot(tgId, text, quoteIds)` gửi `{"tg_id","text","quote_ids"}`; `save_cli` chuyển
  `quote_ids=req.get("quote_ids") or []`.
- WA `_extract`: đọc `msg["context"]["id"]` (nếu có) cho tin chữ (đặt vào `Event.meta["quote_id"]`)
  và cho nút bấm (`buttons` thành bộ ba `(sender, bid, quote_id)`). `route_event` / `handle_button`
  gọi `answer_to_bot(..., quote_ids=[quote_id] if quote_id else [])`.

## R6. Hàm cho BTNLOCK
`db.bridge.mark_relay_answered(broker_id: int, tg_message_id: int, *, now=None, path=None) -> int`:
đặt `answered_at` cho mọi hàng của môi giới có `tg_message_id` đó và `answered_at IS NULL`; trả số hàng
đổi; tự migrate; gọi lặp vô hại. BTNLOCK móc vào đường callback của bot (bấm nút trong Telegram).

## R7. Log job `bridge_outbox_send`
Đo: nhịp 0,25 s là thiết kế (BRIDGEQA, `docs/design/bridge-qa-spec-2026-11-23.md:35`), giữ nguyên.
`max_instances=1` nên khi một lượt chạy lâu (vd `handle_bridge_forward` gửi ảnh gốc lên Telegram
mất vài giây) APScheduler ghi cảnh báo "skipped: maximum number of running instances reached" mỗi
0,25 s. Không phải lỗi, chỉ là log ồn.
- `intake/feat_bridge.py`: `install_skip_log_filter(clock=time.monotonic)` gắn một `logging.Filter`
  vào logger `apscheduler.scheduler` và trả về bộ lọc đó (gọi lặp không gắn trùng, trả bộ lọc đã
  gắn): bản ghi (đã ghép `getMessage()`) chứa "maximum number of running instances" **và**
  `bridge_outbox_send` bị chặn và đếm; job khác đi qua nguyên vẹn. Khi một bản ghi bị chặn tới lúc
  cửa sổ đếm đã ≥ 600 s (theo `clock`), ghi một dòng INFO ở logger `intake.feat_bridge`:
  `bridge_outbox_send: bỏ {N} lượt trong 10 phút (lượt dài nhất {ms} ms)` — N là số bản ghi bị chặn
  trong cửa sổ cũ — rồi mở cửa sổ mới tính từ bản ghi này. Bộ lọc có `note_duration(ms)` để nhớ
  lượt dài nhất trong cửa sổ.
- `broker_clients/feat_match.send_bridge_outbox`: đo thời lượng mỗi hàng bằng `_clock()` (biến mức
  module, mặc định `time.monotonic`, để test thay được mà không đụng đồng hồ của asyncio); > 1 000 ms
  thì log INFO `bridge outbox {ntype} chạy {ms} ms` (không in payload) và gọi `note_duration` của
  bộ lọc nếu đã gắn.
- `bot.py` gọi `install_skip_log_filter()` ngay trước khi đăng ký job.

## Ngoài phạm vi
Không đổi nhịp 0,25 s; không đổi luồng tin forward; không đổi cách bot vẽ nút Telegram.

## Cổng
- `tests/test_bridgereply_24_11.py` (mới) + `zalo_bridge/test_bridgereply.js` (mới) xanh.
- Test cũ phải sửa theo luật mới (Khanh đổi hành vi): `test_bridge_qa_23_11.py::
  test_answer_number_maps_to_latest_options_and_text_stays_text` — "7" khi còn câu mở giờ là
  `remind`, không còn là `text`.
- Tầng nhanh + `tests/ -n 4` không thêm đỏ so với main.
- Sau deploy staging: đọc log `bridge answer … quote=` để xác nhận Zalo trích dẫn khớp (điểm chưa
  chứng minh ở trên).
