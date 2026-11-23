# BRIDGEQA lượt 1 — hỏi-đáp của bot ngay trong Zalo/WhatsApp (Khanh quyết 23/11/2026)

## Bối cảnh
Bản v1 (commit 681f4744, branch feat-bridges-telegram): cầu Zalo/WhatsApp gom tin forward,
bridge_save.forward_to_bot ghi hàng outbox "bridge_forward", intake/feat_bridge.py đăng lại tin
gốc vào chat Telegram của môi giới rồi đưa update dạng forward vào update_queue; luồng nhận tin
sẵn có của bot đọc, hỏi, chờ bấm lưu. Vấn đề Khanh nêu: môi giới phải sang Telegram trả lời
(đo 50 tin RID: mỗi tin thiếu 2–8 trường). Quyết định: hỏi-đáp diễn ra ngay trong Zalo/WhatsApp,
bot giữ nguyên toàn bộ logic, cầu chỉ chuyển lời. Telegram vẫn nhận bản sao như cũ.

## Luật (mỗi luật có test chấp nhận trong tests/test_bridge_qa_23_11.py)
Q1 Phiên cầu. Khi handle_bridge_forward xử lý một hàng, mở (hoặc làm mới) phiên cầu cho môi giới:
   bảng bridge_sessions(broker_id PRIMARY KEY, channel, last_at). Phiên hết hạn 30 phút sau
   last_at. Mỗi câu trả lời qua cầu làm mới last_at. Không có phiên còn hạn thì không chép gì.
Q2 Chép lời bot. Trong lúc phiên còn hạn, MỌI tin bot gửi tới chat của môi giới đó có chữ
   (sendMessage, editMessageText, editMessageCaption, reply_text, caption của sendPhoto) được ghi
   thêm một dòng vào bảng bridge_relay_out(id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id,
   channel, text, options_json, tg_message_id, created_at, sent_at NULL).
   - text: chữ thuần, bỏ thẻ HTML (giữ nội dung trong thẻ).
   - options_json: danh sách {"n": 1.., "label": chữ nút, "data": callback_data} theo thứ tự nút
     inline của tin đó; nút url / web_app (mở mini app) KHÔNG đánh số mà nối vào text dạng
     "label: <url>" (nút web_app dùng url của web_app).
   - Tin không có chữ (album ảnh bot đăng lại tin gốc) không ghi. Dòng tiêu đề
     "📥 Tin chuyển từ ..." và bản đăng lại tin gốc không ghi (môi giới đã có tin đó).
   - Chỉ có MỘT chỗ chặn trong mã (lớp gửi tin của bot), không rải lời gọi ở từng handler.
Q3 Trả lời. Hàm mới bridge_save.answer_to_bot(telegram_id, text, channel) -> dict:
   - {"ok": False, "error": "no_broker"} nếu chưa có môi giới; "source" nếu channel lạ;
     "empty" nếu text rỗng sau strip; "no_session" nếu không có phiên còn hạn.
   - text chỉ gồm một số nguyên n (cho phép khoảng trắng, dấu chấm cuối) và n khớp một
     option của dòng bridge_relay_out MỚI NHẤT có options của môi giới đó -> kind "callback"
     với data của option đó và tg_message_id của dòng đó.
   - còn lại (kể cả số ngoài khoảng) -> kind "text", text giữ nguyên.
   - ghi hàng outbox ntype "bridge_answer" payload {"broker_id","channel","kind","data"|"text",
     "tg_message_id"}; trả {"ok": True, "kind": ...}.
Q4 Bot nhận trả lời. intake/feat_bridge.py thêm handle_bridge_answer: kind callback -> đưa vào
   update_queue một update callback_query (from = môi giới, data, message = tin có
   message_id = tg_message_id trong chat môi giới); kind text -> update message chữ thường
   (KHÔNG có forward_origin), như môi giới gõ trong Telegram. Đi qua update_queue (khoá theo
   người của core.concurrency áp dụng).
Q5 Nhanh. Hàng bridge_forward và bridge_answer được bot nhặt trong <= 0,5 s (job riêng hoặc
   rút ngắn chu kỳ cho hai loại này; các loại outbox khác giữ 2 s). Đo trong bộ chạy thử: từ lúc
   answer_to_bot trả về tới lúc có dòng bridge_relay_out mới <= 2,0 s (mạng giả).
Q6 Cầu WhatsApp (whatsapp_bridge/bridge.py). _tick_once gửi các dòng bridge_relay_out chưa gửi
   của channel "whatsapp" theo thứ tự id rồi đặt sent_at:
   - 1..3 option và mọi label <= 20 ký tự -> tin interactive "button" của Cloud API (reply id =
     "n:<n>"), body = text cắt <= 1024 ký tự;
   - còn lại -> wa_send_text với text + các dòng "<n>. <label>".
   Tin đến: interactive button_reply id "n:<n>" -> answer_to_bot(..., "<n>", "whatsapp"). Tin chữ
   từ số đã liên kết khi phiên còn hạn: nếu chỉ là một số -> answer_to_bot; nếu là chữ ngắn
   (<= 300 ký tự, không kèm ảnh trong đợt) -> answer_to_bot; tin có ảnh hoặc chữ dài -> gom đợt
   như cũ (tin forward mới).
Q7 Cầu Zalo (zalo_bridge/core.js + pyio.js + save_cli.py). Cùng luật Q6 nhưng chỉ dạng chữ
   đánh số. Không mở tiến trình Python mới cho mỗi câu trả lời và mỗi lần lấy tin ra: dùng một
   tiến trình Python chạy sẵn nói chuyện bằng dòng JSON qua stdin/stdout (tự khởi động lại khi
   chết), lấy tin ra mỗi <= 1 s.
Q8 Không đổi: mọi test hiện có xanh; tin forward vẫn đi đúng đường v1; không gì vào kho khi
   chưa có lượt bấm lưu (qua Telegram hoặc qua số trả lời trong Zalo/WA).

Q9 Lưu trữ. Hai bảng tạo trong db.init_db() (idempotent). last_at, created_at, sent_at là
   epoch giây kiểu REAL (time.time()). Bảng chỉ giữ dữ liệu giao tiếp, xoá dòng đã gửi > 7 ngày.

## Không làm ở lượt này
Mức mặc định của môi giới, ghép phần đến muộn, hạ chờ 15 s -> 5 s (lượt 2).

## Tệp được sửa
bridge_save.py, intake/feat_bridge.py, broker_clients/feat_match.py (chỉ nhánh outbox),
bot.py (chỉ đăng ký job / lớp gửi tin), một tệp mới cho lớp chép lời (ví dụ intake/bridge_relay.py),
db: bảng mới trong db/zalo.py hoặc tệp db mới, whatsapp_bridge/bridge.py, zalo_bridge/core.js,
zalo_bridge/pyio.js, zalo_bridge/save_cli.py, zalo_bridge/bridge.js, zalo_bridge/test_core.js,
whatsapp_bridge/simulate.py, zalo_bridge/simulate.js (chỉ thêm ca), README/BRIDGE_V2 của hai cầu.
KHÔNG sửa: tests/test_bridge_qa_23_11.py, tests/bridge_bot_driver.py, tests/test_bridges_draft_23_11.py
(test chấp nhận, do người khác viết).
