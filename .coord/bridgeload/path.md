# BRIDGELOAD — đường đi thật của một bài qua cầu (main a95366f0, đọc 27/11)

## Chiều vào: bài Zalo/WA → thẻ trong bot
1. Cầu gom bài (zalo_bridge/batch.js, whatsapp_bridge/batch.py) rồi gọi `bridge_save.forward_to_bot`
   (bridge_save.py:50). Zalo: mỗi bài một tiến trình `save_cli.py forward` (zalo_bridge/save_cli.py:73);
   WA: trong tiến trình cầu, `do_forward` (whatsapp_bridge/bridge.py:386).
2. `forward_to_bot` ghi ảnh vào thư mục spool cạnh DB rồi `db.queue_notification("bridge_forward")` (bridge_save.py:75).
3. Bot: job `bridge_outbox_send` mỗi 0,25 s, `max_instances=1` (bot.py:299 → bot.py:208) gọi
   `feat_match.send_bridge_outbox` (broker_clients/feat_match.py:878): lấy tối đa 20 dòng, **xử lý từng dòng nối tiếp**,
   mỗi dòng `await handle_bridge_forward` (feat_match.py:866).
4. `handle_bridge_forward` (intake/feat_bridge.py:162): mở phiên cầu `open_session` (:173), đăng lại bản gốc
   vào chat Telegram của môi giới (`_post_original` :126: 1 tin "📥 Tin chuyển từ…" + 1 album; mỗi lần là một lời
   gọi Bot API), rồi đẩy mỗi tin đã đăng thành một Update giả "forward" vào `application.update_queue` (:228).
   Bài chỉ có ảnh đi đường riêng `_route_bridge_photos` (:218 → feat_intake.py:2125).
5. Từ đây chạy y như forward Telegram: `PerUserUpdateProcessor` (core/concurrency.py:35, khoá theo người) →
   `feat_intake.on_photo` → cửa sổ album → AI/parser → thẻ tóm tắt; thẻ gửi trong `relay_as("card")` (feat_intake.py:3181).

## Chiều ra: tin bot → kênh
6. Mọi lời gọi Bot API của bot môi giới đi qua `RelayRequest.do_request` (intake/bridge_relay.py:273), gắn ở
   bot.py:2365. Tin gửi trong `relay_as(kind)` được chép thành một dòng `bridge_relay_out` (db/bridge.py:338).
   Kênh đích chọn ở bridge_relay.py:315: kênh của tin được trả lời → kênh của chính tin → **`active_channel`
   = phiên cầu mở GẦN NHẤT của môi giới** (db/bridge.py:141).
7. Cầu quét `pending_relays(kênh)` mỗi 1 s (WA `_tick_once` whatsapp_bridge/bridge.py:630; Zalo `tick` core.js:299 qua
   worker `save_cli.py worker` — một tiến trình nối tiếp cho mọi môi giới), gửi API, `mark_relay_sent`.

## Trả lời qua cầu
8. Cầu gọi `bridge_save.answer_to_bot` (bridge_save.py:171): số → tìm nút trong các dòng relay đang mở; chữ → gắn
   vào dòng relay mới nhất của kênh. Ghi outbox `bridge_answer` (db/bridge.py:442).
9. Cùng job 0,25 s ở bước 3 → `handle_bridge_answer` (feat_bridge.py:348) dựng callback/tin nhắn giả có
   `reply_to` = tin Telegram của câu hỏi → `update_queue` → handler thật (cfm:save, editval, trả lời giá).

## Công cụ đo giả ở đâu
Bot.main() nguyên văn; giả tầng mạng Telegram, AI, tải ảnh (giống CONC100). Biên cầu: gọi thẳng
`forward_to_bot`/`answer_to_bot`/`pending_relays`/`mark_relay_sent` như cầu thật, không chạy node/zca/WA API,
bỏ cửa sổ gom bài của cầu và lời xác nhận ✅ cầu tự gửi ở biên.
