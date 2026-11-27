# NOCROSSJOIN: không ghép chéo kênh (Khanh quyết 27/11/2026)

Câu gốc của Khanh: "Ko ghép chéo kênh, cần thì log lại tin nào từ kênh nào và chỉ gợi ý ghép đúng tin từ kênh đó".

## Luật
1. Ảnh và chữ chỉ được ghép (tự động "sure" hoặc hỏi "suggest") khi **cùng kênh**: Zalo với Zalo, WhatsApp với
   WhatsApp, Telegram (forward/dán thẳng) với Telegram.
2. Ứng viên khác kênh bị loại hẳn, không hạ xuống "suggest".
3. Mỗi dòng log `bridge join` ghi thêm kênh của ảnh, kênh của đích và id đích, ví dụ
   `bridge join gap_s=36 level=suggest photo_ch=whatsapp target_ch=whatsapp target=tg:7b8e316a8936`.

## Hiện trạng code (đã đọc, nhánh claude/bridge-wa-50f015 = main cee5c32e)
- Ảnh tới sau chữ: `intake/feat_intake.py` `_route_bridge_photos` (~dòng 2113) lấy
  `review_queue.bridge_join_candidates(uid, now)` (`intake/review_queue.py:124`). Hàm này trả **mọi** paste_draft có chữ
  và **mọi** tg_listings draft/submitted/pending_info của môi giới, không lọc kênh. Đây là đường gây ca 15:30:50.
  Cùng hàm còn được `bridge_suggestion` (review_queue.py:148) và màn Cần xem (review_queue.py:492) dùng.
- Chữ tới sau ảnh: `handle_forward_text` (~dòng 2831) lọc ảnh chờ `forward_source in ("Zalo","WhatsApp")`: chấp nhận
  ảnh của **kênh kia**. Sửa: `== fwd_source`.
- paste_drafts có cột `forward_source` (Zalo/WhatsApp/None). **tg_listings không có cột kênh nào**, nên căn đã tạo
  không biết mình từ kênh nào. Đường lấy kênh khả dĩ: `bridge_source` (broker, channel, tg_message_id) trong
  `db/bridge.py`, nhưng tg_listings cũng không giữ message id nguồn.

## Cần quyết trước khi code (điều phối)
- Cách gắn kênh cho tg_listings: (a) thêm cột `source_channel` ghi lúc tạo căn từ paste_draft.forward_source
  (đổi schema, cần Opus duyệt); hay (b) không thêm cột: căn không rõ kênh thì coi là "telegram" và chỉ ghép với ảnh
  Telegram. (b) làm hỏng ca cùng kênh sau khi chữ đã thành căn (ca 15:29:25 Zalo gap 2 s ghép vào căn vừa tạo).
- Tệp đụng: `intake/feat_intake.py`, `intake/review_queue.py` (vùng BRIDGEFIX2), có thể `db/core.py`.

## Test chấp nhận cần có
- Ảnh WA sau chữ Zalo 10 s: không sure, không suggest, vào Cần xem; log ghi photo_ch=whatsapp.
- Chữ WA sau ảnh Zalo chờ: tạo căn chữ riêng, ảnh Zalo không bị nhận.
- Ảnh Zalo sau chữ Zalo 2 s: vẫn sure như cũ (không hồi quy).
- Cần xem chỉ liệt kê đích cùng kênh với ảnh.
