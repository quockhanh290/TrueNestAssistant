# BRIDGEOPEN — dọn câu hỏi treo trên cầu Zalo/WA (Khanh chọn 26/11/2026)

## Vì sao
Staging 26/11 07:09 VN: môi giới gõ số trơn -> "Đang có các câu hỏi chờ" liệt kê 8 câu từ lượt thử 25/11 21:27–21:41.
Cơ chế (db/bridge.py `_open_rows`): câu mở = có nút, chưa trả lời, không có bản mới hơn cùng tin Telegram, ≤ 24 giờ.
Câu chỉ đóng khi gõ số trên cầu hoặc bấm nút trong Telegram; trả lời bằng chữ, gửi ảnh, bot hỏi tiếp bằng tin KHÁC đều để câu cũ treo 24 giờ.

## Số đo staging (chỉ đọc, 26/11)
- Khoá "cùng bài" có sẵn trong callback data của nút, không cần cột mới: căn `tg:<12 hex>` (`cfm:save:tg:…`,
  `editval:tg:…:field:…`), nháp `pd:<16 hex>` (`paste:cancel:pd:…`, `paste:pick:pd:…:ph:…`), ảnh chờ ghép `ph:<16 hex>`.
- 8 câu dùng 6 khoá: nhiều giá + quận + mấy PN cùng một căn; giữ bài (lần 1) + ghép ảnh cùng một nháp.
- Sau 4 luật còn 4 câu: ghép ảnh, giữ bài (lần 2), mấy PN, tóm tắt. Cả 4 vẫn đang chờ thật: nháp còn ~96 giờ, căn còn `draft`.
  Vậy danh sách nhắc giảm từ 8 xuống 4, không về 0; luật 3 giúp gõ số ngay sau câu mới nhất không bị nhắc.

## Luật
1. Câu hỏi mới (có nút) chung ít nhất một khoá bài với câu mở cũ hơn cùng môi giới + kênh -> câu cũ không còn mở
   (kể cả khi câu mới đã được trả lời). Nút không có khoá bài (`menu:…`) giữ hành vi cũ.
2. Tin là câu báo mất/hết hạn mà bot sửa vào tin (mọi literal `edit_message_text("…không còn nữa…" / "…hết hạn…")`
   trong intake/feat_intake.py) không bao giờ là câu mở, kể cả còn nút. Câu hỏi thật có chữ "hết hạn" vẫn mở.
3. Số trơn không trích, ≥ 2 câu mở: câu mở mới nhất hỏi trong 10 phút và có số đó -> trả lời câu đó; ngược lại nhắc như cũ.
4. Trả lời bằng chữ trích đúng một câu mở -> đóng câu đó. Chữ không trích không đóng gì. Tự kiểm hồi quy:
   trả lời sai -> bot hỏi lại bằng tin mới (ask_field) -> câu mới mở, gõ số trả lời được.

## Test đổi theo luật 3
Ba test cũ "2 câu mở + số trơn -> nhắc trích" tạo câu mới ngay lúc test; nay đặt câu mới nhất cũ 15 phút để giữ đúng ý:
`test_bridgefix_25_11.py` (f3 whatsapp, f3 zalo), `test_bridgereply_24_11.py` (answered_question_closes…).

## Cổng
- `tests/test_bridgeopen_26_11.py` xanh hết (trên 4771f7f1: 11 đỏ).
- `tests/test_bridge*` không đỏ thêm (nền: `test_bridge_qa2_23_11.py` 1 đỏ có sẵn); tầng nhanh xanh.
- Đột biến: bỏ từng luật -> test của luật đó đỏ.

## Bổ sung 26/11 (Khanh, qua điều phối) — test tests/test_bridgeopen_remind_26_11.py
Nguyên văn: "Nếu có căn nào chưa xử lý xong thì bot báo là có các căn đang chờ hoàn tất, mở miniapp để coi";
"Nếu chỉ có 1 căn thì gởi link vào mini app luôn".
- Zalo, số trơn không chọn được câu nào, từ 2 bài: một tin duy nhất
  "Đang có N căn chờ hoàn tất. {Anh} mở mini app TrueNest, mục Cần xem, để xem và làm tiếp nhé.\nHoặc trích dẫn đúng câu hỏi rồi gõ số."
  thay danh sách "Đang có các câu hỏi chờ: • …". N đếm theo bài (khoá tg:/pd:/ph:, câu chung khoá là một bài; câu không khoá = một bài).
  Sau luật 1 hai câu mở không còn chung khoá, nên N thực tế = số câu mở; staging 26/11: N = 4. Không link.
- WhatsApp giữ nhắc từng câu có trích (trích được tin gốc, không cần danh sách).
- Đúng 1 bài và số không thuộc câu đó (có trích hay không, cả Zalo và WA): giữ "Số n không thuộc câu hỏi này." + lựa chọn,
  thêm dòng cuối "{Anh} mở mini app để làm tiếp căn này: https://t.me/<BOT_USERNAME>?startapp=cx".
  BOT_USERNAME rỗng -> câu chữ không URL. Quyền vẫn kiểm ở máy chủ khi mở; link không mang mã căn/nháp.
- Chưa có mã startapp mở thẳng /canxem/:kind/:id (router.js `fromStartParam` chỉ có `cx` -> /canxem), nên link mở Cần xem.
  Việc sau: thêm mã `cx_<kind>_<id>` (đụng router v2/v3 + máy chủ kiểm quyền), ngoài phạm vi lượt này.
- /canxem hiện đủ 4 loại câu treo đo được: nháp chờ ảnh (hold), ảnh chờ ghép (stray), căn nháp đang hỏi/tóm tắt (draft).
- Ngoại lệ luật BRIDGEFIX "không link, không chữ 'mini app' trên cầu" (bridgefix-2026-11-25.md F8): chỉ cho hai câu nhắc trên,
  do cầu tự soạn (không qua `build_bridge_text`, nên không bị lọc dòng).
- Câu cầu chỉ tiếng Việt (môi giới), đại từ theo broker_pronoun; không có bộ 5 ngôn ngữ.
- Test cũ đổi theo: test_bridgereply_24_11 (stray_number…), test_bridgeopen_26_11 (3 chỗ "Đang có các câu hỏi chờ").
