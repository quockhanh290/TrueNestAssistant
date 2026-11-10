# Đặc tả: dán bài chữ không kèm ảnh thì không được mất bài (PASTE-NOPHOTO)

Ngày 21/10/2026. Tài liệu chỉ đọc code, chưa sửa gì. Dành cho Codex làm sau.
Nhãn dùng trong tài liệu: **đã đọc** (có tệp:dòng) / **chưa kiểm** (chưa đọc hoặc chưa chạy) / **cần chủ dự án quyết**.

Ràng buộc nền: chủ dự án quyết 19/10 là không ảnh thì không lưu căn. Đặc tả này giữ nguyên điều đó (không tạo căn khi chưa có ảnh) và chỉ sửa chỗ bot vứt bài chữ đã dán.

## 1. Cơ chế mất bài (tóm tắt)

Bài dán chỉ nằm trong bộ nhớ RAM của tiến trình bot (`_buffers`, `utils.py:421`). Khi môi giới bấm "Đủ rồi" mà chưa có ảnh, bộ đệm bị lấy ra khỏi RAM (`feat_intake.py:189`), rồi `_process_buffer` thấy 0 ảnh, gửi câu "Cần có ít nhất 1 ảnh để lưu tin." và `return` (`feat_intake.py:346-351`) — chữ không được ghi ở đâu cả, nên môi giới phải dán lại. Khởi động lại bot cũng xoá sạch bộ đệm (không có persistence trong `bot.py`, chưa thấy `Persistence` ở `bot.py:1460-1500`).

## 2. Đường code thật (đã đọc)

Tin chữ thường (không chuyển tiếp):

1. Đăng ký handler: `bot.py:1499` `MessageHandler(filters.TEXT & ~filters.COMMAND, on_text)`; ảnh: `bot.py:1500` `MessageHandler(filters.PHOTO, feat_intake.on_photo)`.
2. `bot.on_text` (`bot.py:617`) đi qua các bước trạng thái (onboarding, confirming `689`, awaiting `695`, ... guided `774`). Nếu không trạng thái nào nhận thì tới bước 2 ở `bot.py:793`.
3. Nếu đã có bộ đệm của người này (`bot.py:804-808`): chữ được nối vào `buf["texts"]`, dời hạn, gọi `_wake_flush`. Nếu chưa: qua kiểm tra truy vấn (`811`), kiểm tra spam/liên quan thuê (`821-837`), trùng văn bản (`839-853`), hạn mức giờ (`855-866`), rồi tạo bộ đệm mới `_buffers[uid] = {texts, photos: [], deadline: +5s, chat_id}` (`867-870`).
4. Bot trả câu: "Em nhận text rồi! Đang đợi ảnh... (anh gửi ảnh trong 5s nhé, **không có ảnh cũng được**)" (`bot.py:876-878`). Câu này đã sai so với quyết định 19/10 (hứa không ảnh cũng được, nhưng sau đó từ chối).
5. `feat_intake._flush_after` (`feat_intake.py:125-174`) chờ hết 5 giây (`COLLECT_WINDOW`, `utils.py:423`), rồi gửi "Em nhận được N đoạn text rồi. Anh gửi đủ chưa ạ?" kèm hai nút `buf:done` / `buf:more` (`165-170`), và **thoát vòng chờ**: từ lúc này không còn hẹn giờ nào chạy cho bộ đệm đó.
6. Nút "Đủ rồi" → `buf_confirm_done` (`184-202`): `buf = _buffers.pop(uid)` (`189`), rồi `_process_buffer(uid, buf, ctx)` (`202`).
7. `_process_buffer` (`341-358`): `photo_rules.can_save(photos)` (`348`; `photo_rules.py:29-36` trả `no_photo` khi 0 ảnh) → gửi `REASON_MESSAGES["no_photo"]` (`350`) → `return` (`351`). **Chỗ bài bị bỏ.** `parse_listing` (`354`) và `db.create_listing` (`393`) nằm sau đó nên không chạy. `parser.py` và `listing_photos.py` không tham gia vào việc mất bài (chưa đọc nội dung `parser.py`; chỉ biết nó được gọi sau cổng ảnh).
8. Nút "Đợi em gửi thêm" → `buf_confirm_more` (`205-217`): dời hạn 30 giây và chạy lại `_flush_after`.

Tin chuyển tiếp (forward): `bot.py:652-660` → `handle_forward_text` (`feat_intake.py:318-338`) → `_process_buffer` ngay lập tức với `photos=[]` → cùng điểm mất ở `feat_intake.py:348-351`. Không có bộ đệm, không có nút nào để gửi ảnh bổ sung.

Ảnh:
- Ảnh đơn: `on_photo` (`feat_intake.py:1461`) → `_handle_single_photo` (`1604`). Có bộ đệm thì nối vào (`1627-1632`); không có thì thử "ảnh lạc" cho căn gần nhất trong 2 giờ (`1636-1664`), nếu không có thì tạo bộ đệm chỉ có ảnh và hứa "Đang đợi text mô tả" (`1665-1677`).
- Album: `_handle_album_photo` (`1576`) gom 2 giây (`MEDIA_GROUP_WINDOW`, `utils.py:546`) rồi `_flush_media_group` (`1300-1371`) nối vào bộ đệm có sẵn (`1342-1350`) hoặc tạo mới (`1351-1371`). Album chuyển tiếp xử lý ngay (`1316-1327`).
- Nơi dọn: `utils.clear_pending_steps` (`utils.py:587-617`) xoá bộ đệm khi /start, /huy, bấm menu: chữ đã dán mất, không báo.

Cơ chế "bản nháp" sẵn có (đã đọc), dùng lại được ý tưởng:
- `status="draft"` / `"pending_info"` trong `tg_listings` (`db/listings.py:20`). `_process_buffer` tạo `draft` có ảnh rồi `confirming` (`feat_intake.py:393-434`). `_unsaved_drafts` (7 ngày, tối đa 10, `466-477`), `release_pending_steps` (`480-501`) và nút `drafts:resume` (`504-523`, đăng ký `bot.py:1347`) mở lại nháp từ DB — nhưng chỉ cho nháp **đã có ảnh** (vì chỉ được tạo sau cổng ảnh). Sau khi bot restart không có gì chủ động nhắc.
- `web_photo_target` (`feat_intake.py:247-295`): đặt mục tiêu 600 giây để nhận ảnh cho một căn `pending_info` mở từ web qua `/start photos_<id>` (`bot.py:179-186`). Nằm trong `user_data` (RAM), nên cũng mất khi restart.
- Web: `webapp/api.py:495-498` trả 400 `no_photo` nếu thiếu ảnh khi tạo căn, nên web không có đường dán chữ rồi mất; web không tạo căn không ảnh (nhánh `pending_info` thiếu ảnh ở `write_core.py:78-91` chỉ còn cho căn cũ/bot). Form web có lưu nháp phía máy chủ hay không: chưa kiểm.

Điểm phụ thuộc quan trọng nếu lưu bài chữ thành một dòng `tg_listings` (đã đọc):
- `count_recent_listings` đếm mọi dòng, không loại nháp (`db/listings.py:694-701`) → mỗi bài chờ ảnh ăn một suất "đủ N tin trong giờ" (`db/listing_rules.py:67-77`).
- `count_recent_identical_texts` đếm cả nháp (`db/spam.py:186-207`) → dán lại cùng bài sau khi có ảnh có thể bị tính trùng và phạt lần thứ 3.
- `create_listing` tăng `brokers.listings_count` (`db/listings.py:107-110`).
- Test hiện hành khẳng định 0 ảnh thì **không gọi `db.create_listing`**: `tests/test_photo_rules_wired_bot.py:63-75`.
Vì vậy đề xuất dùng bảng riêng (mục 5), không dùng dòng `tg_listings`.

## 3. Các kịch bản (hiện nay / nên xảy ra)

| # | Kịch bản | Hiện nay (theo code) | Nên xảy ra |
|---|---|---|---|
| K1 | Dán chữ, không gửi ảnh, bấm "Đủ rồi" | Bài mất (`feat_intake.py:189,350-351`). Câu đầu còn hứa "không có ảnh cũng được" (`bot.py:877`). | Giữ bản nháp chữ, nói rõ đã giữ và cần ảnh, ảnh tới sau thì ghép. Không tạo căn. |
| K2 | Dán chữ, không bấm gì cả | Sau 5 giây bot hỏi "đủ chưa"; bộ đệm nằm RAM không hạn (không thấy chỗ xoá, chưa kiểm job dọn). Gửi ảnh sau đó được nối vào bộ đệm nhưng không có hẹn giờ mới (`1627-1632`, `_flush_after` đã thoát), nên bot im; chỉ chạy khi bấm nút cũ. | Sau 5 giây chuyển thẳng thành bản nháp bền chờ ảnh, không cần bấm "đủ chưa" khi chưa có ảnh. |
| K3 | Dán chữ, X phút sau mới gửi ảnh (bộ đệm còn) | Nối vào bộ đệm, im lặng như K2. Nếu đã bấm "Đủ rồi" trước đó thì chữ đã mất; ảnh tới sẽ vào nhánh ảnh lạc: có căn trong 2 giờ thì hỏi "ảnh này cho tin X?" (có thể gắn nhầm căn cũ), không thì tạo bộ đệm chỉ có ảnh, đòi chữ lại (`1636-1677`). | Ảnh tới thì ghép với bản nháp chờ ảnh (trong hạn), rồi chạy đường cũ (phân tích, tóm tắt xác nhận). Không hỏi gắn vào căn cũ khi có nháp chờ ảnh (hoặc hỏi, xem câu hỏi 4). |
| K4 | Dán chữ rồi dán bài thứ hai | Cùng bộ đệm: hai bài được nối thành một `raw` (`bot.py:804-808`, `feat_intake.py:344`) và có thể ra một căn lẫn hai bài; không cảnh báo. Nếu bài thứ nhất đã bị bỏ ở K1 thì chỉ còn bài thứ hai. | Hai bài là hai nháp riêng, hoặc hỏi (câu hỏi 5). Không bao giờ âm thầm trộn. |
| K5 | Khởi động lại bot giữa chừng | `_buffers`, `_media_groups`, `user_data` đều ở RAM (`utils.py:421,544`): mất sạch, không báo. Nháp trong DB (đã có ảnh) còn nhưng không ai nhắc. | Nháp chờ ảnh nằm trong DB, sống qua restart. Sau restart, ảnh tới vẫn ghép được; có nhắc (câu hỏi 2). |
| K6 | Gửi ảnh trước, chữ sau | Ảnh đơn: tạo bộ đệm chỉ ảnh, "Đang đợi text" (`1665-1677`); chữ tới trong 5 giây thì nối được. Quá 5 giây và đã hỏi "đủ chưa" thì chữ vẫn nối vào bộ đệm nhưng bot im (như K2). Nếu có căn trong 2 giờ thì ảnh bị coi là ảnh lạc hỏi gắn nhầm (`1639-1664`). Ảnh chỉ có trong RAM, mất khi restart. | Ảnh chờ chữ cũng giữ bền (file_id Telegram), nhắc gửi chữ; chữ tới thì ghép. Nằm trong phạm vi hay không: câu hỏi 12. |
| K7 | Album nhiều ảnh | Có chú thích: vào bộ đệm cùng chữ, ổn. Không chú thích: "Anh gửi thêm text mô tả giúp em nhé" (`1363-1368`), chữ tới sau 5 giây thì như K6. Album chuyển tiếp: xử lý ngay (`1316-1327`). | Album không chú thích thì giữ ảnh bền chờ chữ; album đủ chữ + ảnh thì như hiện nay. |
| K8 | Tin chuyển tiếp (forward) chữ không ảnh | Xử lý ngay, 0 ảnh nên mất (`feat_intake.py:318-351`), không có nút gửi thêm ảnh. | Giữ nháp chờ ảnh như K1, trả lời đúng tin được forward. |
| K9 | Bấm /start, /huy, menu khi đang có bài chờ | `clear_pending_steps` xoá bộ đệm không báo (`utils.py:607-610`). | /huy xoá nháp chờ ảnh sau khi hỏi lại hoặc báo rõ; menu/ điều hướng thường thì giữ nháp (xem câu hỏi 8). |

## 4. Hành vi đúng đề xuất

Nguyên tắc: bài chữ đã dán hợp lệ (qua kiểm tra liên quan thuê và spam như cũ) thì luôn được giữ lại bền cho tới khi có ảnh, hết hạn, hoặc môi giới huỷ. Không tạo `tg_listings` khi chưa có ảnh.

1. **Giữ bền**: ghi bài chữ vào bảng riêng `paste_drafts` trong cùng DB (không bắt buộc, xem mục 5). Không lệ thuộc `user_data` hay `_buffers`.
2. **Khi nào giữ**: (a) bấm "Đủ rồi" mà 0 ảnh; (b) hết thời gian gom mà 0 ảnh (đề xuất bỏ bước hỏi "đủ chưa" khi chưa có ảnh); (c) forward chữ không ảnh; (d) /start, /menu, restart khi bộ đệm có chữ mà chưa xử lý.
3. **Câu nhắc** (xưng "em", gọi "anh/chị" theo `get_pronoun`), bản đề xuất cho Codex, chủ dự án có thể sửa chữ:
   "Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, em sẽ ghép vào và lưu tin ngay. Bài được giữ trong <N> ngày. Nếu không đăng nữa anh bấm Huỷ bài này nhé."
   Kèm nút: "Huỷ bài này". Thay cho câu "Cần có ít nhất 1 ảnh để lưu tin." ở đường bot chỗ `feat_intake.py:350`.
4. **Sửa câu hứa sai** ở `bot.py:877-878`: bỏ "không có ảnh cũng được", thay bằng nói rõ cần ảnh.
5. **Ảnh tới**: nếu có đúng một nháp chờ ảnh còn hạn thì ghép (ảnh vào bộ đệm cùng chữ nháp, đi tiếp `_process_buffer` như hiện nay, ra tóm tắt xác nhận). Nhiều nháp: hỏi (câu hỏi 4). Ưu tiên nháp chờ ảnh hơn nhánh "ảnh lạc" 2 giờ (`feat_intake.py:1636-1664`) để không gắn nhầm căn cũ.
6. **Hạn giữ và dọn**: có `expires_at`; quá hạn thì xoá và, nếu quyết ở câu hỏi 2, báo một câu. Việc dọn chạy trong tick sẵn có hoặc kiểm khi truy cập (chưa kiểm job nền nào dùng lại được).
7. **Huỷ**: nút "Huỷ bài này", và `/huy` (câu hỏi 8). Huỷ xoá dòng nháp, không đụng căn nào khác.
8. **Dùng lại, không viết lại**: ý tưởng `_unsaved_drafts` / `drafts:resume` (hiện cho nháp có ảnh) mở rộng liệt kê cả nháp chờ ảnh; khung 600 giây của `web_photo_target` là mẫu cho hạn nhưng nó ở RAM nên không dùng nguyên.
9. **Hạn mức/spam**: nháp chờ ảnh không tính vào `count_recent_listings` và `count_recent_identical_texts` và `listings_count` (vì nằm bảng riêng). Khi ghép đủ ảnh và tạo căn thật, các đếm tăng như hôm nay.
10. **Bot = web**: web không có đường dán chữ (từ chối thiếu ảnh ở `webapp/api.py:495-498`) nên quy tắc dùng chung là: cùng mã lý do `no_photo`, cùng không tạo căn; cổng ảnh vẫn một nguồn (`photo_rules.can_save`). Có hiện nháp chờ ảnh trên web hay không: câu hỏi 7.

## 5. Tệp phải sửa (dự kiến, Codex xác nhận khi làm)

- `db/core.py` (khai báo bảng, cùng chỗ với `CREATE TABLE IF NOT EXISTS ...` `db/core.py:197`) và một mô-đun `db/` mới cho `paste_drafts`: cột đề xuất `id, broker_id, chat_id, raw_text, source (text|forward), forward_source, reply_to_message_id, created_at, expires_at`; hàm tạo / lấy nháp còn hạn của một người / ghép / xoá / dọn quá hạn. Cập nhật `db/__init__.py` nếu đó là cách module xuất hàm.
- `feat_intake.py`: `_process_buffer` (`341-358`, thay `return` ở `351` bằng lưu nháp + câu nhắc), `handle_forward_text` (`318-338`), `buf_confirm_done` (`184-202`), `_flush_after` (`125-174`, nhánh 0 ảnh), `_handle_single_photo` (`1604-1677`) và `_flush_media_group` (`1300-1371`) để ghép ảnh với nháp trước nhánh ảnh lạc, thêm callback huỷ.
- `bot.py`: câu ở `877-878`; đăng ký callback huỷ cạnh `bot.py:1347`; chỗ `/huy` nếu quyết xoá nháp bền; (tuỳ chọn) nhắc sau restart ở `cmd_start` `bot.py:170-186`.
- `utils.py`: `clear_pending_steps` (`587-617`) — quyết rõ nháp bền có bị xoá không (đề xuất: không, trừ /huy).
- `photo_rules.py`: chỉ thêm câu nhắc dùng chung nếu muốn bot và web cùng chữ (`REASON_MESSAGES`, `photo_rules.py:10-13`); không đổi `can_save`. Test `tests/test_photo_rules.py:31` kiểm tập khoá `REASON_MESSAGES` = `{no_photo, too_many}` nên thêm khoá mới sẽ làm test đỏ; nếu thêm câu thì đặt ở mô-đun khác.
- `tests/test_photo_rules_wired_bot.py:63-75`: giữ khẳng định "không `create_listing`", bỏ/đổi khẳng định "tin cuối là `no_photo`" (bây giờ là câu nhắc mới).
- Mini app: chỉ nếu câu hỏi 7 chọn có (khi đó sửa `webapp/api.py` cùng API đọc nháp); mặc định không đụng.
- Tài liệu: cập nhật `docs/flows/` nếu có mô tả luồng dán; ghi quyết định vào commit.

## 6. Ca test (mỗi ca có điều kiện "không được xảy ra")

Dùng khung có sẵn chạy `bot.on_text` thật: `tests/test_flows.py:119` (MockUpdate), `:231` (`bot.on_text`), `:237` (`feat_intake.on_photo`). Cổng chạy giờ phải rút ngắn: đặt `COLLECT_WINDOW`/`MEDIA_GROUP_WINDOW` nhỏ bằng monkeypatch, không `sleep` thật. Không dùng bài đăng thật hay số điện thoại thật, dùng chuỗi giả.

Đi qua router thật (`bot.on_text` / `feat_intake.on_photo` / `callback` qua hàm router của `bot.py`):
- T1 (K1): dán chữ giả → bấm `buf:done` khi 0 ảnh. Phải có đúng 1 dòng `paste_drafts` của người đó, câu nhắc mới được gửi. **Không được**: mất chữ; có dòng nào mới trong `tg_listings`; câu cũ "Cần có ít nhất 1 ảnh để lưu tin." là câu cuối.
- T2 (K3): sau T1, gửi ảnh qua `on_photo`. Phải ra bản tóm tắt xác nhận có chữ cũ, `paste_drafts` còn 0 dòng của nháp đó. **Không được**: hỏi "ảnh này cho tin X" gắn vào căn cũ; yêu cầu dán lại chữ; tạo hai căn.
- T3 (K2): dán chữ, đợi hết gom (patch giờ), không bấm; gửi ảnh sau hạn gom. **Không được**: im lặng (phải có phản hồi); mất chữ.
- T4 (K4): dán bài A rồi bài B. **Không được**: `raw_text` của một căn chứa cả hai bài mà môi giới không được hỏi; bài nào mất.
- T5 (K8): forward chữ không ảnh. **Không được**: 0 dòng nháp; trả lời sai tin được forward (`reply_to_message_id`).
- T6 (K7): album không chú thích, rồi chữ sau; và album có chú thích. **Không được**: ảnh bị bỏ; căn tạo khi chưa có ảnh.
- T7 (K9): /huy với nháp chờ ảnh theo quyết định câu hỏi 8; bấm "Huỷ bài này". **Không được**: xoá nháp của người khác; xoá căn đã lưu.
- T8: nháp hết hạn (đặt `expires_at` quá khứ). **Không được**: ghép ảnh vào nháp hết hạn; nháp quá hạn còn trong DB sau dọn.
- T9: hạn mức và spam: 3 nháp chờ ảnh cùng giờ. **Không được**: bị tính vào `count_recent_listings`/phạt "gửi trùng" do `count_recent_identical_texts`; bài hợp lệ thứ 3 bị phạt chỉ vì có nháp giữ.
- T10: chống lẫn người: hai môi giới, nháp của A, ảnh của B. **Không được**: ảnh của B ghép vào nháp của A.

Sau restart (user_data rỗng, `_buffers` và `_media_groups` rỗng):
- T11 (K5): tạo nháp, sau đó `_buffers.clear()`, `_media_groups.clear()`, `ctx.user_data = {}` (hoặc dựng `ctx` mới), rồi gửi ảnh. Phải ghép với nháp trong DB và ra tóm tắt xác nhận. **Không được**: coi ảnh là "ảnh lạc" hay đòi chữ lại; lỗi KeyError vì thiếu `user_data`.
- T12: sau restart, bấm nút "Huỷ bài này" của tin cũ. **Không được**: lỗi; xoá nháp khác. (Nút bấm theo `id` trong callback, không theo `user_data`).
- T13: nháp ở trạng thái đã có `confirming` mất sau restart (hiện tượng đã có, `feat_intake.py:466-523`): chỉ kiểm không vỡ thêm.

Bot = web (chỉ phần có đường tương ứng):
- T14: cùng một bộ dữ liệu giả không ảnh, đi qua bot (`_process_buffer`) và qua web (`webapp/api.create_listing`, `api.py:481`). Phải cùng không tạo dòng `tg_listings`, cùng mã lý do `no_photo` (bot qua `photo_rules.can_save`, web trả 400 `no_photo`). **Không được**: một bên tạo căn khi bên kia từ chối.
- T15: nếu quyết cho web thấy nháp (câu hỏi 7): web đọc đúng dòng bot đã giữ, và huỷ từ web biến mất ở bot. **Không được**: hai nơi hai số khác nhau.

Hồi quy: chạy `tests/test_photo_rules_wired_bot.py`, `tests/test_photo_rules.py`, `tests/test_flows.py`, `tests/test_listing_create_parity.py`, `tests/test_web_photo_upload.py`, `tests/test_web_wiring_19_10.py` (đã thấy các tệp này nhắc tới `no_photo`/photo_rules); chạy cả bộ test, không có ca đỏ mới. Chưa thử trên Telegram thật: bắt buộc ghi rõ khi báo xong.

## 7. Câu hỏi cho chủ dự án (đừng tự quyết)

1. Giữ bản nháp bao lâu: 24 giờ, 3 ngày hay 7 ngày (hiện nháp có ảnh mở lại trong 7 ngày, `feat_intake.py:468`)? Hết hạn thì xoá im lặng hay báo một câu?
2. Nhắc gửi ảnh mấy lần và lúc nào: chỉ một lần ngay lúc giữ bài, hay thêm một lần sau vài giờ, và/hoặc khi mở menu / sau khi bot khởi động lại? (Nhắc chủ động cần job nền: chưa kiểm job nào dùng lại được.)
3. Tối đa mấy bài chờ ảnh cùng lúc cho một môi giới (đề xuất để tránh đầy: 5–10)? Quá số này thì từ chối bài mới hay xoá bài cũ nhất?
4. Có nhiều bài chờ ảnh mà ảnh tới: ghép vào bài mới nhất, hay hỏi chọn bài bằng nút?
5. Dán bài thứ hai khi đã có bài chờ ảnh (hoặc trong lúc đang gom): coi là bài riêng (khuyến nghị) hay hỏi "bài này nối vào bài trước hay là căn mới"? Hiện đang nối âm thầm.
6. Nháp chờ ảnh có tính vào hạn mức "N tin mỗi giờ" của gói và vào mức giới hạn gói Free không? (Đề xuất: không, vì chưa là tin.)
7. Có hiện nháp chờ ảnh ở mini app (Hôm nay / danh sách căn, nhãn "thiếu ảnh") và cho huỷ từ web không, hay chỉ ở bot?
8. `/huy` và nút Huỷ: `/huy` có xoá cả nháp bền không, hay chỉ nút "Huỷ bài này" mới xoá? Bấm menu/điều hướng thường có giữ nháp không (đề xuất giữ)?
9. Câu nhắc: duyệt chữ của câu ở mục 4.3 (xưng "em", gọi "anh/chị"), có thêm nút "Gửi ảnh ngay" hướng dẫn gì không?
10. Bài forward chữ không ảnh có giữ nháp như bài dán (đề xuất có) hay từ chối ngay vì đã có nguồn gốc rõ?
11. Bài bị bộ lọc spam/liên quan thuê loại (`bot.py:821-837`) vẫn không giữ (giữ nguyên hành vi) — đúng ý chưa?
12. Ảnh gửi trước, chữ sau (K6) và album không chú thích: có làm bền luôn trong lượt này không, hay để lượt sau?
13. Sau restart, bước nhập từng bước (guided) và bản tóm tắt xác nhận `confirming` cũng mất hết vì ở RAM: có đưa vào phạm vi này hay làm lượt khác?

Số câu hỏi: 13.

## 8. Chưa kiểm (ghi rõ)

- Không chạy bot, không mở DB thật, nên chưa đo bao nhiêu bài thật đã mất; chỉ suy từ code.
- Chưa đọc nội dung `parser.py`/`listing_photos.py` (không nằm trên đường mất bài).
- Chưa kiểm có job nền nào xoá `_buffers` quá hạn (chỉ thấy `clear_pending_steps`); chưa kiểm job nền nào dùng lại để dọn/nhắc nháp.
- Chưa kiểm mini app có lưu nháp form phía máy chủ không.
- Chưa thử trên Telegram thật (hành vi nhận ảnh sau restart, thứ tự album).

## 9. Quyết định chủ dự án 21/10 (popup)
- Câu 1: giữ bài chờ ảnh 3 ngày, bền qua restart; hết hạn thì báo một câu rồi xoá.
- Câu 3, 5: bài dán thứ hai là căn riêng (không nối); tối đa 5 bài chờ ảnh cùng lúc (mặc định điều phối).
- Câu 4: chỉ 1 bài chờ thì ảnh tự ghép; nhiều bài thì hỏi chọn bằng nút.
- Câu 12, 13: lượt này gồm bài dán chờ ảnh + ảnh trước chữ sau; bước nhập từng bước và bản xác nhận để lượt sau.
- Câu còn lại chưa hỏi, dùng mặc định đề xuất của tài liệu, ghi rõ trong commit: không tính hạn mức (6), chỉ ở bot (7), /huy xoá cả nháp (8), forward giữ như dán (10), bài bị lọc spam không giữ (11), nhắc một lần lúc giữ bài (2).