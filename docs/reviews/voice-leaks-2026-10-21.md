# Rà soát câu chữ gửi môi giới: xưng hô sai chuẩn và lọt tiếng Anh (21/10/2026)

Phạm vi: chỉ đọc mã, không chạy bot hay webapp, không mở cơ sở dữ liệu, không sửa tệp nào ngoài tài liệu này. Quét bằng cây cú pháp Python (mọi chuỗi trong `*.py` gốc, `db/*.py`, `webapp/*.py`) và quét chuỗi trong `webapp/static/v2/*.js|*.html`, rồi đọc tay các chỗ nghi vấn.

Chuẩn dùng để chấm: bot xưng "em", gọi môi giới "anh/chị". Sai chuẩn: "bạn", "tôi", "mình", "you", "anh" hoặc "chị" đứng một mình khi không biết giới tính, trộn nhiều kiểu trong một câu. Lọt tiếng Anh: từ hoặc câu Anh hiện cho môi giới, trừ tên riêng, đơn vị và nội dung chủ ý đa ngôn ngữ.

Nhãn độ chắc: **đã xác minh** = chuỗi nằm ngay trong lời gọi gửi (reply_text, send_message, edit_message_text, answer, nút) hoặc là chuỗi tĩnh của mini app; **nghi ngờ** = chuỗi nằm trong hằng số hoặc hàm trả về, chưa lần hết người gọi.

## 0. Phát hiện chính (đọc phần này trước)

1. **Bot có cơ chế xưng hô theo từng môi giới nhưng chỉ dùng ở vài chỗ.** Lúc làm quen bot hỏi môi giới muốn được gọi "anh" hay "chị" và lưu vào trường `pronoun` (bot.py:219-245, 395-445; db/brokers.py:402; hàm đọc `get_pronoun` ở utils.py:298). Chỉ `hints.py` (hàm `_with_pronoun`, hints.py:88) và vài đoạn dùng `{pn}` (feat_intake.py:680-786, feat_sendclient.py:368, feat_remind_digests.py, utils.profile_score_text) thật sự đổi theo giới tính. Không có lớp nào tự thay chữ "anh" trên mọi tin gửi đi (đã tìm: không có bọc reply_text/send_message, không có hàm thay hàng loạt). Hệ quả đã xác minh bằng đọc mã: **303 chuỗi cứng chữ "anh"** (bảng dưới) gửi nguyên văn cho cả môi giới đã chọn "chị". Nếu theo chuẩn "anh/chị" thì cùng 303 chỗ đó là lỗi "anh đứng một mình". Hai hướng sửa, cần chủ dự án chọn: (a) đổi hết sang "anh/chị" (đơn giản, không cần tra DB); (b) gom về một hàm `with_pronoun(text, pn)` như `hints._with_pronoun` rồi bọc ở một cửa gửi duy nhất (bot) và ở `error_vi` (web).

2. **Mini app lẫn hai kiểu.** Câu báo lỗi do máy chủ dùng chung với bot nói "anh" (forms.js:281-288 "những gì anh đã nhập", pages-forms.js, pages-lists.js), còn chữ tĩnh của app nói "bạn" (ui2.js:278-279 "của bạn", pages-tools.js, pages-more.js, pages-hub.js:64). Cùng một tình huống "không tìm thấy mục" có hai câu: forms.js:288 nói "tài khoản của anh", ui2.js:278 nói "tài khoản của bạn". Bot nói "anh", app nói "bạn": cùng hành vi, hai giọng khác nhau.

3. **Mã lỗi tiếng Anh thô có đường hiện ra trên mini app.** `api2.js:16` đặt `e.message = error_vi || mã lỗi || "HTTP <status>"`. Khoảng 69 chỗ trả lỗi của máy chủ không kèm `error_vi` (danh sách ở mục 4). Khi gặp 400/403/409/413/415/422/500/503 loại đó, 15 chỗ trong app rơi về `e.message` và hiện chữ như `server_error`, `too_large`, `invalid_image` hoặc `HTTP 500` (mục 3). Riêng 401 và 404 các màn đã có câu tiếng Việt riêng nên không lọt. Nhãn: đã xác minh đường code; chưa tái hiện bằng lỗi thật (không chạy webapp).

4. **Tiếng Anh trong chữ của bot** chủ yếu là từ mượn quen miệng của nghề. Tách hai bậc: bậc A (từ Anh rõ, nên đổi: `listing`, `landmark`, `platform`, `lead`, `slot`, `up`, `reply`, `forward`, `paste`, `check`, `follow-up`, `broker`, `Dashboard`) liệt kê từng dòng; bậc B (`deal`, `bill`, `pet`, `link`, `match`, `admin`) rất phổ biến trong tiếng nói của môi giới, chỉ đếm theo tệp để chủ dự án quyết có giữ không (mục 5). Không tìm thấy câu tiếng Anh nguyên cả câu gửi cho môi giới; các câu tiếng Anh có thật (feat_sendclient.py:379-386) là tin gửi cho khách theo ngôn ngữ khách, chủ ý.

5. **Không tính** (đã loại có chủ đích): trang `/s/` cho khách (webapp/share.py dùng "bạn" với khách, đúng đối tượng); tin gửi khách bằng en/ko/zh/ru (feat_sendclient.py, translate.py); chuỗi dành riêng admin (feat_metrics.py, lệnh `/approve`, tin yêu cầu premium gửi admin, bill gửi admin); nút chọn xưng hô ("Anh"/"Chị") và câu hỏi chọn xưng hô; tên mẫu như "Anh <tên mẫu>", "Chị Lan"; docstring, comment, log; `hints.py` (đã đổi theo giới tính bằng `_with_pronoun`).

## 1. Bảng đếm

### 1.1 Theo loại

| Loại | Tiểu loại | Số mục |
|---|---|---|
| tiếng Anh | mã lỗi thô | 15 |
| tiếng Anh | từ Anh rõ | 64 |
| xưng hô | anh cứng | 303 |
| xưng hô | bạn | 16 |
| xưng hô | bạn/tôi/mình | 8 |
| xưng hô | trộn kiểu | 5 |
| **Tổng xưng hô** | | **332** |
| **Tổng tiếng Anh (A + mã lỗi thô)** | | **79** |
| Bậc B (từ mượn quen, chờ chủ dự án quyết) | deal, bill, pet, link, match, admin | 93 |

### 1.2 Theo tệp (xưng hô + tiếng Anh, chưa tính bậc B)

| Tệp | Xưng hô | Tiếng Anh | Tổng | Bậc B |
|---|---:|---:|---:|---:|
| `feat_intake.py` | 61 | 12 | 73 | 4 |
| `feat_listings.py` | 47 | 0 | 47 | 8 |
| `feat_match.py` | 18 | 17 | 35 | 3 |
| `bot.py` | 23 | 3 | 26 | 1 |
| `feat_clients.py` | 15 | 0 | 15 | 4 |
| `feat_payment.py` | 9 | 5 | 14 | 4 |
| `webapp/static/v2/pages-lists.js` | 5 | 9 | 14 | 16 |
| `feat_referral.py` | 13 | 0 | 13 | 4 |
| `write_core.py` | 10 | 2 | 12 | 1 |
| `db/brokers.py` | 10 | 1 | 11 | 4 |
| `db/listing_rules.py` | 11 | 0 | 11 | 0 |
| `feat_sendclient.py` | 11 | 0 | 11 | 0 |
| `webapp/static/v2/pages-more.js` | 4 | 7 | 11 | 0 |
| `db/spam.py` | 10 | 0 | 10 | 2 |
| `feat_deals.py` | 9 | 0 | 9 | 24 |
| `webapp/static/v2/pages-forms.js` | 9 | 0 | 9 | 0 |
| `webapp/static/v2/pages-tools.js` | 9 | 0 | 9 | 0 |
| `db/client_rules.py` | 8 | 0 | 8 | 0 |
| `db/match.py` | 5 | 3 | 8 | 0 |
| `feat_notify.py` | 7 | 1 | 8 | 0 |
| `feat_write.py` | 8 | 0 | 8 | 0 |
| `feat_viewings.py` | 6 | 0 | 6 | 0 |
| `followup.py` | 6 | 0 | 6 | 3 |
| `webapp/static/v2/forms.js` | 4 | 2 | 6 | 0 |
| `utils.py` | 3 | 2 | 5 | 4 |
| `webapp/static/v2/pages-listings.js` | 0 | 4 | 4 | 1 |
| `webapp/static/v2/ui2.js` | 2 | 2 | 4 | 0 |
| `parser.py` | 3 | 0 | 3 | 1 |
| `feat_premium.py` | 2 | 0 | 2 | 0 |
| `feat_remind_digests.py` | 0 | 2 | 2 | 1 |
| `hints.py` | 0 | 2 | 2 | 0 |
| `db/core.py` | 0 | 1 | 1 | 0 |
| `db/gate.py` | 0 | 1 | 1 | 0 |
| `db/share.py` | 1 | 0 | 1 | 0 |
| `feat_refresh.py` | 1 | 0 | 1 | 0 |
| `feat_templates.py` | 0 | 1 | 1 | 0 |
| `webapp/api.py` | 0 | 1 | 1 | 0 |
| `webapp/static/v2/api2.js` | 0 | 1 | 1 | 0 |
| `webapp/static/v2/pages-hub.js` | 1 | 0 | 1 | 0 |
| `webapp/static/v2/﻿forms.js` | 1 | 0 | 1 | 0 |
| `feat_shares.py` | 0 | 0 | 0 | 6 |
| `schema.py` | 0 | 0 | 0 | 2 |

## 2. Danh sách mục, nhóm theo tệp (để giao sửa theo tệp)

Cột "đề xuất" của mục "anh cứng" đã thay máy móc "anh" thành "anh/chị"; nếu chọn hướng (b) ở mục 0 thì giữ "anh" trong mã và để hàm xưng hô đổi theo giới tính.

### `feat_intake.py` (73 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 80 | xưng hô: anh cứng | chưa hợp lệ. Anh nhập lại giúp em nhé. | chưa hợp lệ. Anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 115 | xưng hô: anh cứng | Anh muốn nhập căn mới kiểu nào ạ? | Anh/chị muốn nhập căn mới kiểu nào ạ? | đã xác minh |  |
| 119 | tiếng Anh: từ Anh rõ (forward, paste) | 📋 Nhập từ tin có sẵn (forward/paste bài FB) | 📋 Nhập từ tin có sẵn (chuyển tiếp/dán bài FB) | đã xác minh |  |
| 164 | xưng hô: anh cứng | rồi. Anh gửi đủ chưa ạ? 🤔 | rồi. Anh/chị gửi đủ chưa ạ? 🤔 | đã xác minh |  |
| 191 | xưng hô: anh cứng | Hết hạn rồi, anh gửi lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gửi lại giúp em nhé 😅 | đã xác minh |  |
| 212 | xưng hô: anh cứng | Hết hạn rồi, anh gửi lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gửi lại giúp em nhé 😅 | đã xác minh |  |
| 216 | xưng hô: anh cứng | Ok anh cứ gửi tiếp nhé, em chờ thêm 30s 📥 | Ok anh/chị cứ gửi tiếp nhé, em chờ thêm 30s 📥 | đã xác minh |  |
| 227 | xưng hô: anh cứng | Hết hạn rồi, anh gửi lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gửi lại giúp em nhé 😅 | đã xác minh |  |
| 244 | xưng hô: anh cứng | Đã thêm ảnh vào tin rồi anh ✓ 📸 (tổng | Đã thêm ảnh vào tin rồi anh/chị ✓ 📸 (tổng | đã xác minh |  |
| 252 | xưng hô: anh cứng | Không tìm thấy tin này hoặc tin không thuộc về anh. | Không tìm thấy tin này hoặc tin không thuộc về anh/chị. | đã xác minh |  |
| 262 | xưng hô: anh cứng | </b>. Anh gửi ảnh ngay nhé 📸 | </b>. Anh/chị gửi ảnh ngay nhé 📸 | đã xác minh |  |
| 304 | xưng hô: anh cứng | Hết hạn rồi, anh gửi lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gửi lại giúp em nhé 😅 | đã xác minh |  |
| 312 | xưng hô: anh cứng | Ok, tin mới nhé! Anh gửi thêm text/ảnh giúp em 📥 (em chờ 5s) | Ok, tin mới nhé! Anh/chị gửi thêm text/ảnh giúp em 📥 (em chờ 5s) | đã xác minh |  |
| 327 | xưng hô: anh cứng | Tin forward này trống, anh kiểm tra lại giúp em nhé 😅 | Tin forward này trống, anh/chị kiểm tra lại giúp em nhé 😅 | đã xác minh |  |
| 327 | tiếng Anh: từ Anh rõ (forward) | Tin forward này trống, anh kiểm tra lại giúp em nhé 😅 | Tin chuyển tiếp này trống, anh/chị kiểm tra lại giúp em nhé 😅 | đã xác minh |  |
| 421 | xưng hô: anh cứng | Em đã lưu nháp tin này rồi 📝 Anh xác nhận tin trước xong, em hiện tin này tiếp nhé! | Em đã lưu nháp tin này rồi 📝 Anh/chị xác nhận tin trước xong, em hiện tin này tiếp nhé! | đã xác minh |  |
| 495 | xưng hô: anh cứng | tin nháp chưa lưu. Khi nào rảnh anh bấm nút dưới để xác nhận tiếp nhé. | tin nháp chưa lưu. Khi nào rảnh anh/chị bấm nút dưới để xác nhận tiếp nhé. | đã xác minh |  |
| 696 | xưng hô: anh cứng | Ok! Anh forward hoặc paste tin tiếp theo nhé 📋 | Ok! Anh/chị forward hoặc paste tin tiếp theo nhé 📋 | đã xác minh |  |
| 696 | tiếng Anh: từ Anh rõ (forward, paste) | Ok! Anh forward hoặc paste tin tiếp theo nhé 📋 | Ok! Anh/chị chuyển tiếp hoặc dán tin tiếp theo nhé 📋 | đã xác minh |  |
| 710 | xưng hô: anh cứng | Xong! Hẹn gặp lại anh nhé 👋 | Xong! Hẹn gặp lại anh/chị nhé 👋 | đã xác minh |  |
| 750 | xưng hô: anh cứng | Anh xác nhận tin đang hiện trước nhé 🙏 | Anh/chị xác nhận tin đang hiện trước nhé 🙏 | đã xác minh |  |
| 824 | xưng hô: anh cứng | ⏰ Anh không chọn nên em tạo tin mới bình thường nhé ✓ | ⏰ Anh/chị không chọn nên em tạo tin mới bình thường nhé ✓ | đã xác minh |  |
| 866 | xưng hô: anh cứng | Hết hạn rồi, anh gửi lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gửi lại giúp em nhé 😅 | đã xác minh |  |
| 894 | xưng hô: anh cứng | Anh chọn giúp em nhé 👆 | Anh/chị chọn giúp em nhé 👆 | đã xác minh |  |
| 967 | tiếng Anh: từ Anh rõ (up) | ❌ Up ảnh thất bại, thử lại sau nhé. | ❌ Gửi ảnh thất bại, thử lại sau nhé. | đã xác minh |  |
| 979 | tiếng Anh: từ Anh rõ (up) | ✅ Đã up xong | ✅ Đã tải lên xong | đã xác minh |  |
| 986 | tiếng Anh: từ Anh rõ (up) | ✅ Đã up | ✅ Đã tải lên | đã xác minh |  |
| 1287 | xưng hô: anh cứng | Còn thiếu SĐT để khách liên hệ, anh cho em nhé? | Còn thiếu SĐT để khách liên hệ, anh/chị cho em nhé? | nghi ngờ |  |
| 1288 | xưng hô: anh cứng | Anh gửi thêm ảnh của căn này giúp em nhé? (càng nhiều càng tốt) | Anh/chị gửi thêm ảnh của căn này giúp em nhé? (càng nhiều càng tốt) | nghi ngờ |  |
| 1360 | tiếng Anh: từ Anh rõ (forward) | (forward từ | (chuyển tiếp từ | đã xác minh |  |
| 1366 | xưng hô: anh cứng | Anh gửi thêm ảnh nếu có nhé 📥 | Anh/chị gửi thêm ảnh nếu có nhé 📥 | đã xác minh |  |
| 1368 | xưng hô: anh cứng | Anh gửi thêm text mô tả giúp em nhé 📝 | Anh/chị gửi thêm text mô tả giúp em nhé 📝 | đã xác minh |  |
| 1474 | xưng hô: anh cứng | Anh trả lời tin nhắn trên giúp em trước nhé? 😊 | Anh/chị trả lời tin nhắn trên giúp em trước nhé? 😊 | đã xác minh |  |
| 1549 | xưng hô: bạn/tôi/mình | Mình đang trả lời câu hỏi của em, ảnh để gửi ở bước sau nhé 📸\n(gõ /huy để hủy) | Em đang hỏi anh/chị dở câu trên, anh/chị gửi ảnh ở bước sau nhé 📸\n(gõ /huy để hủy) | đã xác minh | "Mình" gọi môi giới, trong cùng câu lại "em" |
| 1656 | xưng hô: anh cứng | </b> phải không anh? 🤔 | </b> phải không anh/chị? 🤔 | đã xác minh |  |
| 1671 | xưng hô: anh cứng | Em nhận ảnh + text rồi! Anh gửi thêm ảnh nếu có nhé 📥\n(em chờ 5s) | Em nhận ảnh + text rồi! Anh/chị gửi thêm ảnh nếu có nhé 📥\n(em chờ 5s) | đã xác minh |  |
| 1675 | xưng hô: anh cứng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝\n(anh gửi trong 5s nhé, em chờ) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝\n(anh/chị gửi trong 5s nhé, em chờ) | đã xác minh |  |
| 1699 | xưng hô: anh cứng | Em chưa hiểu giá này lắm, anh ghi lại giúp em VD: 12tr ạ? | Em chưa hiểu giá này lắm, anh/chị ghi lại giúp em VD: 12tr ạ? | đã xác minh |  |
| 1712 | xưng hô: anh cứng | Số này em chưa nhận ra, anh ghi lại 10 số giúp em nhé? | Số này em chưa nhận ra, anh/chị ghi lại 10 số giúp em nhé? | đã xác minh |  |
| 1718 | xưng hô: anh cứng | Em chưa nhận ra quận/khu vực này, anh ghi lại giúp em VD: Sơn Trà ạ? | Em chưa nhận ra quận/khu vực này, anh/chị ghi lại giúp em VD: Sơn Trà ạ? | đã xác minh |  |
| 1898 | tiếng Anh: từ Anh rõ (landmark) | Gần landmark nào? (tòa nhà, chợ, trường...) | Gần địa điểm gần đó nào? (tòa nhà, chợ, trường...) | đã xác minh |  |
| 1900 | xưng hô: anh cứng | Gần landmark nào không anh? | Gần landmark nào không anh/chị? | nghi ngờ |  |
| 1900 | tiếng Anh: từ Anh rõ (landmark) | Gần landmark nào không anh? | Gần địa điểm gần đó nào không anh/chị? | đã xác minh |  |
| 2000 | xưng hô: anh cứng | Anh gửi ít nhất 1 ảnh nhé 📸 (gửi tối đa 20 ảnh — 5s không gửi thêm thì em hỏi) | Anh/chị gửi ít nhất 1 ảnh nhé 📸 (gửi tối đa 20 ảnh — 5s không gửi thêm thì em hỏi) | nghi ngờ |  |
| 2041 | xưng hô: anh cứng | Anh forward tin nhắn hoặc paste bài đăng FB vào đây nhé 📋\n\nEm sẽ tự bóc tách: giá, diện tích, địa chỉ, tiện … | Anh/chị forward tin nhắn hoặc paste bài đăng FB vào đây nhé 📋\n\nEm sẽ tự bóc tách: giá, diện tích, địa chỉ, t… | đã xác minh |  |
| 2041 | tiếng Anh: từ Anh rõ (forward, paste) | Anh forward tin nhắn hoặc paste bài đăng FB vào đây nhé 📋\n\nEm sẽ tự bóc tách: giá, diện tích, địa chỉ, tiện … | Anh/chị chuyển tiếp tin nhắn hoặc dán bài đăng FB vào đây nhé 📋\n\nEm sẽ tự bóc tách: giá, diện tích, địa chỉ,… | đã xác minh |  |
| 2061 | xưng hô: anh cứng | 💡 <b>Mẹo tăng điểm tin:</b>\n\nAnh càng nhập nhiều thông tin <b>chính xác</b> (địa chỉ chi tiết, tiện ích, điể… | 💡 <b>Mẹo tăng điểm tin:</b>\n\nAnh/chị càng nhập nhiều thông tin <b>chính xác</b> (địa chỉ chi tiết, tiện ích,… | đã xác minh |  |
| 2061 | tiếng Anh: từ Anh rõ (lead) | 💡 <b>Mẹo tăng điểm tin:</b>\n\nAnh càng nhập nhiều thông tin <b>chính xác</b> (địa chỉ chi tiết, tiện ích, điể… | 💡 <b>Mẹo tăng điểm tin:</b>\n\nAnh/chị càng nhập nhiều thông tin <b>chính xác</b> (địa chỉ chi tiết, tiện ích,… | đã xác minh |  |
| 2105 | xưng hô: anh cứng | Anh gõ tên xã/phường giúp em (vd: hòa tiến) 🔍 | Anh/chị gõ tên xã/phường giúp em (vd: hòa tiến) 🔍 | đã xác minh |  |
| 2121 | xưng hô: anh cứng | Gõ tên tòa nhà (3 chữ trở lên), em tìm trong danh sách giúp anh 🔍 | Gõ tên tòa nhà (3 chữ trở lên), em tìm trong danh sách giúp anh/chị 🔍 | đã xác minh |  |
| 2175 | xưng hô: anh cứng | Hết hạn rồi, anh gõ lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gõ lại giúp em nhé 😅 | đã xác minh |  |
| 2207 | xưng hô: anh cứng | Hết hạn rồi, anh gõ lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gõ lại giúp em nhé 😅 | đã xác minh |  |
| 2224 | xưng hô: anh cứng | Hết hạn rồi, anh gõ lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gõ lại giúp em nhé 😅 | đã xác minh |  |
| 2254 | xưng hô: anh cứng | Hết hạn rồi, anh gõ lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gõ lại giúp em nhé 😅 | đã xác minh |  |
| 2284 | xưng hô: anh cứng | Hết hạn rồi, anh gõ lại giúp em nhé 😅 | Hết hạn rồi, anh/chị gõ lại giúp em nhé 😅 | đã xác minh |  |
| 2292 | xưng hô: anh cứng | Em chưa lưu được, anh thử lại giúp em nhé 😅 | Em chưa lưu được, anh/chị thử lại giúp em nhé 😅 | đã xác minh |  |
| 2333 | xưng hô: anh cứng | Anh muốn nhập căn mới kiểu nào ạ? | Anh/chị muốn nhập căn mới kiểu nào ạ? | đã xác minh |  |
| 2337 | tiếng Anh: từ Anh rõ (forward, paste) | 📋 Nhập từ tin có sẵn (forward/paste bài FB) | 📋 Nhập từ tin có sẵn (chuyển tiếp/dán bài FB) | đã xác minh |  |
| 2451 | xưng hô: anh cứng | Anh gõ số | Anh/chị gõ số | đã xác minh |  |
| 2473 | xưng hô: anh cứng | Anh gõ lại giúp em nhé 🤔 | Anh/chị gõ lại giúp em nhé 🤔 | đã xác minh |  |
| 2478 | xưng hô: anh cứng | Anh gõ thêm vài chữ nữa giúp em nhé (tối thiểu 3 chữ) 🔍 | Anh/chị gõ thêm vài chữ nữa giúp em nhé (tối thiểu 3 chữ) 🔍 | đã xác minh |  |
| 2494 | xưng hô: anh cứng | tòa, phải cái này không anh? | tòa, phải cái này không anh/chị? | nghi ngờ |  |
| 2496 | xưng hô: anh cứng | " trong danh sách 😅\nAnh thêm mới nhé? | " trong danh sách 😅\nAnh/chị thêm mới nhé? | nghi ngờ |  |
| 2505 | xưng hô: anh cứng | Anh gõ lại giúp em nhé 🤔 | Anh/chị gõ lại giúp em nhé 🤔 | đã xác minh |  |
| 2510 | xưng hô: anh cứng | Anh gõ thêm vài chữ nữa giúp em nhé (tối thiểu 2 chữ) 🔍 | Anh/chị gõ thêm vài chữ nữa giúp em nhé (tối thiểu 2 chữ) 🔍 | đã xác minh |  |
| 2525 | xưng hô: anh cứng | đường, phải cái này không anh? | đường, phải cái này không anh/chị? | nghi ngờ |  |
| 2527 | xưng hô: anh cứng | " trong danh sách 😅\nAnh dùng đúng chữ đã gõ nhé? | " trong danh sách 😅\nAnh/chị dùng đúng chữ đã gõ nhé? | nghi ngờ |  |
| 2537 | xưng hô: anh cứng | Anh gõ lại giúp em nhé 🤔 | Anh/chị gõ lại giúp em nhé 🤔 | đã xác minh |  |
| 2553 | xưng hô: anh cứng | , phải cái này không anh? | , phải cái này không anh/chị? | nghi ngờ |  |
| 2555 | xưng hô: anh cứng | " 😅\nAnh gõ lại hoặc bấm Quay lại chọn từ danh sách nhé. | " 😅\nAnh/chị gõ lại hoặc bấm Quay lại chọn từ danh sách nhé. | nghi ngờ |  |
| 2564 | xưng hô: anh cứng | Anh bấm nút giúp em nhé 👆 | Anh/chị bấm nút giúp em nhé 👆 | đã xác minh |  |
| 2582 | xưng hô: anh cứng | Anh bấm nút giúp em nhé 👆 | Anh/chị bấm nút giúp em nhé 👆 | đã xác minh |  |
| 2589 | xưng hô: anh cứng | Em chưa hiểu giá, anh gõ lại giúp em nhé (vd: 12tr) 🤔 | Em chưa hiểu giá, anh/chị gõ lại giúp em nhé (vd: 12tr) 🤔 | đã xác minh |  |

### `feat_listings.py` (47 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 132 | xưng hô: anh cứng | Em chưa hiểu anh muốn lọc kiểu gì 😅 Anh thử kiểu 'cho xem căn 2PN dưới 15tr' hoặc bấm 🏠 Quản lý căn nhé. | Em chưa hiểu anh/chị muốn lọc kiểu gì 😅 Anh/chị thử kiểu 'cho xem căn 2PN dưới 15tr' hoặc bấm 🏠 Quản lý căn nh… | đã xác minh |  |
| 143 | xưng hô: anh cứng | ) anh ơi. Thử nới điều kiện ra nhé? | ) anh/chị ơi. Thử nới điều kiện ra nhé? | đã xác minh |  |
| 204 | xưng hô: anh cứng | Đã đánh dấu cho thuê 🔑 Chúc mừng anh! | Đã đánh dấu cho thuê 🔑 Chúc mừng anh/chị! | đã xác minh |  |
| 233 | xưng hô: anh cứng | Anh chưa có tin nào. Bấm 📝 Gửi tin mới để bắt đầu nhé! | Anh/chị chưa có tin nào. Bấm 📝 Gửi tin mới để bắt đầu nhé! | nghi ngờ |  |
| 235 | xưng hô: anh cứng | ) anh ơi. Thử nới điều kiện ra nhé? | ) anh/chị ơi. Thử nới điều kiện ra nhé? | nghi ngờ |  |
| 245 | xưng hô: anh cứng | <b>📋 Tin của anh ( | <b>📋 Tin của anh/chị ( | nghi ngờ |  |
| 395 | xưng hô: anh cứng | 💡 Để tin nổi bật hơn, anh bổ sung giúp em: | 💡 Để tin nổi bật hơn, anh/chị bổ sung giúp em: | nghi ngờ |  |
| 405 | xưng hô: anh cứng | ngày rồi, anh có muốn làm mới không? | ngày rồi, anh/chị có muốn làm mới không? | nghi ngờ |  |
| 522 | xưng hô: anh cứng | Đã đánh dấu cho thuê 🔑 Chúc mừng anh! | Đã đánh dấu cho thuê 🔑 Chúc mừng anh/chị! | đã xác minh |  |
| 540 | xưng hô: anh cứng | Anh chắc chắn muốn xoá tin này không? Hành động này không thể hoàn tác.\n\n🏠 | Anh/chị chắc chắn muốn xoá tin này không? Hành động này không thể hoàn tác.\n\n🏠 | nghi ngờ |  |
| 618 | xưng hô: anh cứng | Tin này chưa có ảnh. Anh gửi ảnh cho em nhé? 😊 | Tin này chưa có ảnh. Anh/chị gửi ảnh cho em nhé? 😊 | đã xác minh |  |
| 634 | xưng hô: anh cứng | Em gửi ảnh bị lỗi, anh thử lại giúp em nhé 😅 | Em gửi ảnh bị lỗi, anh/chị thử lại giúp em nhé 😅 | đã xác minh |  |
| 643 | xưng hô: anh cứng | Anh muốn xóa ảnh nào không? Gửi số thứ tự ảnh muốn xóa (vd: 1, 3 — tổng | Anh/chị muốn xóa ảnh nào không? Gửi số thứ tự ảnh muốn xóa (vd: 1, 3 — tổng | đã xác minh |  |
| 673 | xưng hô: anh cứng | Anh gửi số từ 1 đến | Anh/chị gửi số từ 1 đến | đã xác minh |  |
| 721 | xưng hô: anh cứng | Anh gửi ảnh muốn thêm vào tin này nhé (gửi nhiều ảnh cùng lúc được ạ) 📥\nGõ /huy để hủy bỏ. | Anh/chị gửi ảnh muốn thêm vào tin này nhé (gửi nhiều ảnh cùng lúc được ạ) 📥\nGõ /huy để hủy bỏ. | đã xác minh |  |
| 907 | xưng hô: anh cứng | Anh muốn sửa gì? | Anh/chị muốn sửa gì? | đã xác minh |  |
| 957 | xưng hô: anh cứng | Anh muốn đổi thành bao nhiêu? | Anh/chị muốn đổi thành bao nhiêu? | nghi ngờ |  |
| 958 | xưng hô: anh cứng | Anh muốn đổi thành số nào? | Anh/chị muốn đổi thành số nào? | nghi ngờ |  |
| 959 | xưng hô: anh cứng | Anh gửi mô tả mới cho em nhé? | Anh/chị gửi mô tả mới cho em nhé? | nghi ngờ |  |
| 960 | xưng hô: anh cứng | Anh muốn đổi thành mấy PN? (ghi 0 nếu là studio) | Anh/chị muốn đổi thành mấy PN? (ghi 0 nếu là studio) | nghi ngờ |  |
| 961 | xưng hô: anh cứng | Anh muốn đổi thành bao nhiêu m²? | Anh/chị muốn đổi thành bao nhiêu m²? | nghi ngờ |  |
| 962 | xưng hô: anh cứng | Anh muốn đổi địa chỉ thành gì? (VD: The Monarchy, Sơn Trà) | Anh/chị muốn đổi địa chỉ thành gì? (VD: The Monarchy, Sơn Trà) | nghi ngờ |  |
| 963 | xưng hô: anh cứng | Anh muốn đổi nội thất? (Full / Cơ bản / Trống) | Anh/chị muốn đổi nội thất? (Full / Cơ bản / Trống) | nghi ngờ |  |
| 964 | xưng hô: anh cứng | Anh muốn đổi chính sách pet? | Anh/chị muốn đổi chính sách pet? | nghi ngờ |  |
| 965 | xưng hô: anh cứng | Anh muốn đổi loại nhà thành gì? | Anh/chị muốn đổi loại nhà thành gì? | nghi ngờ |  |
| 966 | xưng hô: anh cứng | Anh muốn đổi thành mấy phòng tắm? | Anh/chị muốn đổi thành mấy phòng tắm? | nghi ngờ |  |
| 967 | xưng hô: anh cứng | Anh muốn đổi số tháng cọc thành bao nhiêu? | Anh/chị muốn đổi số tháng cọc thành bao nhiêu? | nghi ngờ |  |
| 968 | xưng hô: anh cứng | Anh muốn đổi ngày trống thành ngày nào? | Anh/chị muốn đổi ngày trống thành ngày nào? | nghi ngờ |  |
| 969 | xưng hô: anh cứng | Anh chọn chính sách nuôi thú cưng giúp em nhé? | Anh/chị chọn chính sách nuôi thú cưng giúp em nhé? | nghi ngờ |  |
| 970 | xưng hô: anh cứng | Anh chọn loại hợp đồng giúp em nhé? | Anh/chị chọn loại hợp đồng giúp em nhé? | nghi ngờ |  |
| 971 | xưng hô: anh cứng | Anh chọn cách tính tiền điện giúp em nhé? | Anh/chị chọn cách tính tiền điện giúp em nhé? | nghi ngờ |  |
| 972 | xưng hô: anh cứng | Anh chọn cách tính tiền nước giúp em nhé? | Anh/chị chọn cách tính tiền nước giúp em nhé? | nghi ngờ |  |
| 973 | xưng hô: anh cứng | Anh chọn chính sách khách nước ngoài giúp em nhé? | Anh/chị chọn chính sách khách nước ngoài giúp em nhé? | nghi ngờ |  |
| 974 | xưng hô: anh cứng | Anh chọn chính sách xe điện giúp em nhé? | Anh/chị chọn chính sách xe điện giúp em nhé? | nghi ngờ |  |
| 1031 | xưng hô: anh cứng | Giá này em chưa hiểu, anh ghi lại giúp em VD: 13tr ạ? | Giá này em chưa hiểu, anh/chị ghi lại giúp em VD: 13tr ạ? | nghi ngờ |  |
| 1036 | xưng hô: anh cứng | Số này em chưa nhận ra, anh ghi lại 10 số giúp em nhé? | Số này em chưa nhận ra, anh/chị ghi lại 10 số giúp em nhé? | nghi ngờ |  |
| 1043 | xưng hô: anh cứng | Anh ghi số phòng ngủ giúp em VD: 2 (ghi 0 nếu là studio) ạ? | Anh/chị ghi số phòng ngủ giúp em VD: 2 (ghi 0 nếu là studio) ạ? | nghi ngờ |  |
| 1053 | xưng hô: anh cứng | Diện tích này em chưa hiểu, anh ghi lại VD: 52m2 ạ? | Diện tích này em chưa hiểu, anh/chị ghi lại VD: 52m2 ạ? | nghi ngờ |  |
| 1067 | xưng hô: anh cứng | Em chưa nhận ra địa chỉ này, anh ghi rõ hơn giúp em VD: The Monarchy, Sơn Trà ạ? | Em chưa nhận ra địa chỉ này, anh/chị ghi rõ hơn giúp em VD: The Monarchy, Sơn Trà ạ? | nghi ngờ |  |
| 1073 | xưng hô: anh cứng | Anh chọn giúp em: Full / Cơ bản / Trống ạ? | Anh/chị chọn giúp em: Full / Cơ bản / Trống ạ? | nghi ngờ |  |
| 1078 | xưng hô: anh cứng | Anh ghi “cho pet” hoặc “không pet” giúp em ạ? | Anh/chị ghi “cho pet” hoặc “không pet” giúp em ạ? | nghi ngờ |  |
| 1082 | xưng hô: anh cứng | Anh gửi mô tả mới cho em nhé? | Anh/chị gửi mô tả mới cho em nhé? | nghi ngờ |  |
| 1090 | xưng hô: anh cứng | Anh nhập một số hợp lệ giúp em nhé? | Anh/chị nhập một số hợp lệ giúp em nhé? | nghi ngờ |  |
| 1094 | xưng hô: anh cứng | Anh chọn loại nhà giúp em nhé? | Anh/chị chọn loại nhà giúp em nhé? | nghi ngờ |  |
| 1098 | xưng hô: anh cứng | Anh gửi ngày trống giúp em nhé? | Anh/chị gửi ngày trống giúp em nhé? | nghi ngờ |  |
| 1261 | xưng hô: anh cứng | Anh chưa có tin nào để sửa. Bấm 📝 Gửi tin mới nhé! | Anh/chị chưa có tin nào để sửa. Bấm 📝 Gửi tin mới nhé! | đã xác minh |  |
| 1270 | xưng hô: anh cứng | Anh muốn sửa tin nào? | Anh/chị muốn sửa tin nào? | đã xác minh |  |

### `feat_match.py` (35 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 234 | tiếng Anh: từ Anh rõ (reply) | Ai có căn phù hợp thì reply tin này nhé! 🤝 | Ai có căn phù hợp thì trả lời tin này nhé! 🤝 | đã xác minh |  |
| 269 | xưng hô: anh cứng | Chưa đăng được lúc này, anh thử lại sau nhé. | Chưa đăng được lúc này, anh/chị thử lại sau nhé. | nghi ngờ |  |
| 438 | xưng hô: anh cứng | </b> lên nhóm rồi nhé ✓\nCó anh em nào reply là em báo | </b> lên nhóm rồi nhé ✓\nCó anh em nào reply là em báo | đã xác minh |  |
| 438 | tiếng Anh: từ Anh rõ (reply) | </b> lên nhóm rồi nhé ✓\nCó anh em nào reply là em báo | </b> lên nhóm rồi nhé ✓\nCó anh em nào trả lời là em báo | đã xác minh |  |
| 501 | tiếng Anh: từ Anh rõ (broker) | 🤝 <b>Liên kết broker</b> | 🤝 <b>Liên kết môi giới</b> | đã xác minh |  |
| 501 | tiếng Anh: từ Anh rõ (broker) | chưa có yêu cầu nào đang mở.\nMở 👥 Khách hàng → chọn khách → 📢 Nhờ broker khác tìm để đăng yêu cầu lên nhóm mô… | chưa có yêu cầu nào đang mở.\nMở 👥 Khách hàng → chọn khách → 📢 Nhờ môi giới khác tìm để đăng yêu cầu lên nhóm … | đã xác minh |  |
| 572 | xưng hô: anh cứng | ✅ Anh đã giữ slot! Em mở web app để chọn tin nhé.\n\nYêu cầu: [ | ✅ Anh/chị đã giữ slot! Em mở web app để chọn tin nhé.\n\nYêu cầu: [ | đã xác minh |  |
| 572 | tiếng Anh: từ Anh rõ (slot) | ✅ Anh đã giữ slot! Em mở web app để chọn tin nhé.\n\nYêu cầu: [ | ✅ Anh/chị đã giữ suất! Em mở web app để chọn tin nhé.\n\nYêu cầu: [ | đã xác minh |  |
| 670 | xưng hô: anh cứng | 🎯 Có lead mới phù hợp với tin của anh!\n\nCần: | 🎯 Có lead mới phù hợp với tin của anh/chị!\n\nCần: | đã xác minh |  |
| 670 | tiếng Anh: từ Anh rõ (lead) | 🎯 Có lead mới phù hợp với tin của anh!\n\nCần: | 🎯 Có khách tiềm năng mới phù hợp với tin của anh/chị!\n\nCần: | đã xác minh |  |
| 694 | xưng hô: anh cứng | 🎁 Anh còn {n} lượt dùng thử Match liên broker. | 🎁 Anh/chị còn {n} lượt dùng thử Match liên broker. | nghi ngờ |  |
| 694 | tiếng Anh: từ Anh rõ (broker) | 🎁 Anh còn {n} lượt dùng thử Match liên broker. | 🎁 Anh/chị còn {n} lượt dùng thử Ghép với môi giới khác. | đã xác minh |  |
| 696 | xưng hô: anh cứng | ⏰ Hết 60 phút mà anh chưa gửi đề xuất, slot đã mở lại cho người khác.\n\nYêu cầu: {summary} | ⏰ Hết 60 phút mà anh/chị chưa gửi đề xuất, slot đã mở lại cho người khác.\n\nYêu cầu: {summary} | nghi ngờ |  |
| 696 | tiếng Anh: từ Anh rõ (slot) | ⏰ Hết 60 phút mà anh chưa gửi đề xuất, slot đã mở lại cho người khác.\n\nYêu cầu: {summary} | ⏰ Hết 60 phút mà anh/chị chưa gửi đề xuất, suất đã mở lại cho người khác.\n\nYêu cầu: {summary} | đã xác minh |  |
| 699 | xưng hô: anh cứng | 📢 Slot mở lại rồi ạ!\n\nYêu cầu: {summary}\n\nAnh reply lại tin gốc trong nhóm để giữ slot nhé 🤝 | 📢 Slot mở lại rồi ạ!\n\nYêu cầu: {summary}\n\nAnh/chị reply lại tin gốc trong nhóm để giữ slot nhé 🤝 | nghi ngờ |  |
| 699 | tiếng Anh: từ Anh rõ (reply, slot) | 📢 Slot mở lại rồi ạ!\n\nYêu cầu: {summary}\n\nAnh reply lại tin gốc trong nhóm để giữ slot nhé 🤝 | 📢 Suất mở lại rồi ạ!\n\nYêu cầu: {summary}\n\nAnh/chị trả lời lại tin gốc trong nhóm để giữ suất nhé 🤝 | đã xác minh |  |
| 769 | tiếng Anh: từ Anh rõ (slot) | 📢 Slot vừa mở lại!\n\nYêu cầu: | 📢 Suất vừa mở lại!\n\nYêu cầu: | đã xác minh |  |
| 769 | tiếng Anh: từ Anh rõ (reply) | Ai có tin phù hợp thì reply tin gốc ngay nhé! 🤝 | Ai có tin phù hợp thì trả lời tin gốc ngay nhé! 🤝 | đã xác minh |  |
| 972 | xưng hô: anh cứng | Anh đang chọn tin rồi, check tin nhắn riêng với em nhé! 📩 | Anh/chị đang chọn tin rồi, check tin nhắn riêng với em nhé! 📩 | đã xác minh |  |
| 972 | tiếng Anh: từ Anh rõ (check) | Anh đang chọn tin rồi, check tin nhắn riêng với em nhé! 📩 | Anh/chị đang chọn tin rồi, xem tin nhắn riêng với em nhé! 📩 | đã xác minh |  |
| 981 | tiếng Anh: từ Anh rõ (broker) | 🔗 Mở match liên broker | 🔗 Mở ghép với môi giới khác | đã xác minh |  |
| 984 | tiếng Anh: từ Anh rõ (broker, slot) | Đã hết slot cho yêu cầu này rồi ạ 😔\n\n💡 Nhưng đừng bỏ cuộc! Có 2 cách vẫn còn cơ hội:\n• Theo dõi kênh này — … | Đã hết suất cho yêu cầu này rồi ạ 😔\n\n💡 Nhưng đừng bỏ cuộc! Có 2 cách vẫn còn cơ hội:\n• Theo dõi kênh này — … | đã xác minh |  |
| 1009 | xưng hô: anh cứng | Em không nhắn riêng được cho anh. Anh mở chat riêng với em và bấm /start trước nhé! | Em không nhắn riêng được cho anh/chị. Anh/chị mở chat riêng với em và bấm /start trước nhé! | đã xác minh |  |
| 1013 | xưng hô: anh cứng | Em đã gửi danh sách tin phù hợp vào tin nhắn riêng, anh check nhé! 📩 | Em đã gửi danh sách tin phù hợp vào tin nhắn riêng, anh/chị check nhé! 📩 | đã xác minh |  |
| 1013 | tiếng Anh: từ Anh rõ (check) | Em đã gửi danh sách tin phù hợp vào tin nhắn riêng, anh check nhé! 📩 | Em đã gửi danh sách tin phù hợp vào tin nhắn riêng, anh/chị xem nhé! 📩 | đã xác minh |  |
| 1117 | xưng hô: anh cứng | Em chưa chuyển được tin này, anh thử lại sau nhé. | Em chưa chuyển được tin này, anh/chị thử lại sau nhé. | đã xác minh |  |
| 1175 | xưng hô: anh cứng | 🤝 <b>🔍 Cần tìm listing</b> muốn kết nối với anh!\nYêu cầu: | 🤝 <b>🔍 Cần tìm listing</b> muốn kết nối với anh/chị!\nYêu cầu: | đã xác minh |  |
| 1175 | xưng hô: anh cứng | Anh đồng ý chia sẻ thông tin liên hệ không? | Anh/chị đồng ý chia sẻ thông tin liên hệ không? | đã xác minh |  |
| 1175 | tiếng Anh: từ Anh rõ (listing) | 🤝 <b>🔍 Cần tìm listing</b> muốn kết nối với anh!\nYêu cầu: | 🤝 <b>🔍 Cần tìm tin</b> muốn kết nối với anh/chị!\nYêu cầu: | đã xác minh |  |
| 1188 | xưng hô: anh cứng | Đã gửi yêu cầu kết nối! Em báo anh khi bên kia phản hồi nhé ⏳ | Đã gửi yêu cầu kết nối! Em báo anh/chị khi bên kia phản hồi nhé ⏳ | đã xác minh |  |
| 1212 | xưng hô: anh cứng | Anh đã đồng ý! Đợi bên kia xác nhận nữa là em kết nối 2 anh nhé ⏳ | Anh/chị đã đồng ý! Đợi bên kia xác nhận nữa là em kết nối 2 anh/chị nhé ⏳ | đã xác minh |  |
| 1238 | xưng hô: anh cứng | 🏠 <b>Có listing</b> đã từ chối kết nối. Anh thử với tin khác nhé! | 🏠 <b>Có listing</b> đã từ chối kết nối. Anh/chị thử với tin khác nhé! | đã xác minh |  |
| 1238 | tiếng Anh: từ Anh rõ (listing) | 🏠 <b>Có listing</b> đã từ chối kết nối. Anh thử với tin khác nhé! | 🏠 <b>Có tin</b> đã từ chối kết nối. Anh/chị thử với tin khác nhé! | đã xác minh |  |
| 1258 | xưng hô: anh cứng | 2 anh tự trao đổi tiếp nhé! | 2 anh/chị tự trao đổi tiếp nhé! | đã xác minh |  |
| 1266 | xưng hô: anh cứng | 2 anh tự trao đổi tiếp nhé! | 2 anh/chị tự trao đổi tiếp nhé! | đã xác minh |  |

### `bot.py` (26 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 120 | xưng hô: anh cứng | 📖 <b>HƯỚNG DẪN SỬ DỤNG</b>\n\n📝 <b>Nhập căn cho thuê mới:</b>\n- Thêm căn mới vào kho tin của anh\n- 2 cách: v… | 📖 <b>HƯỚNG DẪN SỬ DỤNG</b>\n\n📝 <b>Nhập căn cho thuê mới:</b>\n- Thêm căn mới vào kho tin của anh/chị\n- 2 các… | nghi ngờ |  |
| 120 | tiếng Anh: từ Anh rõ (broker, forward, paste) | 📖 <b>HƯỚNG DẪN SỬ DỤNG</b>\n\n📝 <b>Nhập căn cho thuê mới:</b>\n- Thêm căn mới vào kho tin của anh\n- 2 cách: v… | 📖 <b>HƯỚNG DẪN SỬ DỤNG</b>\n\n📝 <b>Nhập căn cho thuê mới:</b>\n- Thêm căn mới vào kho tin của anh/chị\n- 2 các… | đã xác minh |  |
| 222 | xưng hô: anh cứng | 👋 Chào anh! Em là Linh, trợ lý quản lý tin cho thuê.\n\nEm giúp anh:\n📝 Lưu tin nhanh (gửi text/ảnh là xong)\n… | 👋 Chào anh/chị! Em là Linh, trợ lý quản lý tin cho thuê.\n\nEm giúp anh/chị:\n📝 Lưu tin nhanh (gửi text/ảnh là… | đã xác minh |  |
| 222 | tiếng Anh: từ Anh rõ (follow-up) | 👋 Chào anh! Em là Linh, trợ lý quản lý tin cho thuê.\n\nEm giúp anh:\n📝 Lưu tin nhanh (gửi text/ảnh là xong)\n… | 👋 Chào anh/chị! Em là Linh, trợ lý quản lý tin cho thuê.\n\nEm giúp anh/chị:\n📝 Lưu tin nhanh (gửi text/ảnh là… | đã xác minh |  |
| 244 | xưng hô: anh cứng | là gì?\n(để khách liên hệ khi cần — anh có thể bỏ qua) | là gì?\n(để khách liên hệ khi cần — anh/chị có thể bỏ qua) | đã xác minh |  |
| 301 | xưng hô: anh cứng | SĐT này chưa đúng định dạng, anh kiểm tra lại giúp em nhé? 📱\n(10 số, VD: <số mẫu>) | SĐT này chưa đúng định dạng, anh/chị kiểm tra lại giúp em nhé? 📱\n(10 số, VD: <số mẫu>) | đã xác minh |  |
| 401 | xưng hô: anh cứng | Anh muốn em gọi là anh hay chị ạ? | Anh/chị muốn em gọi là anh/chị hay chị ạ? | đã xác minh |  |
| 418 | xưng hô: anh cứng | SĐT này chưa đúng định dạng, anh kiểm tra lại giúp em nhé? 📱\n(10 số, VD: <số mẫu>) | SĐT này chưa đúng định dạng, anh/chị kiểm tra lại giúp em nhé? 📱\n(10 số, VD: <số mẫu>) | đã xác minh |  |
| 427 | xưng hô: anh cứng | Em lưu SĐT rồi nhé ✓ Từ giờ tin nào em cũng tự điền SĐT này cho anh. | Em lưu SĐT rồi nhé ✓ Từ giờ tin nào em cũng tự điền SĐT này cho anh/chị. | đã xác minh |  |
| 438 | xưng hô: anh cứng | Anh chọn giúp em một trong hai nút bên dưới nhé 👆 | Anh/chị chọn giúp em một trong hai nút bên dưới nhé 👆 | đã xác minh |  |
| 475 | xưng hô: anh cứng | Dạ ok anh, để sau cũng được ạ 😊\n\nAnh muốn em gọi là anh hay chị ạ? | Dạ ok anh/chị, để sau cũng được ạ 😊\n\nAnh/chị muốn em gọi là anh/chị hay chị ạ? | đã xác minh |  |
| 563 | xưng hô: anh cứng | SĐT hiện tại của anh là | SĐT hiện tại của anh/chị là | đã xác minh |  |
| 563 | xưng hô: anh cứng | . Anh muốn đổi thành số nào ạ? 📱 | . Anh/chị muốn đổi thành số nào ạ? 📱 | đã xác minh |  |
| 565 | xưng hô: anh cứng | Anh chưa có SĐT nào. Anh cho em xin SĐT nhé? 📱 | Anh/chị chưa có SĐT nào. Anh/chị cho em xin SĐT nhé? 📱 | đã xác minh |  |
| 573 | xưng hô: anh cứng | Anh muốn đổi tên thành gì ạ? | Anh/chị muốn đổi tên thành gì ạ? | nghi ngờ |  |
| 574 | xưng hô: anh cứng | SĐT mới của anh là số nào ạ? 📱 | SĐT mới của anh/chị là số nào ạ? 📱 | nghi ngờ |  |
| 575 | xưng hô: anh cứng | Số Zalo mới của anh là gì ạ?\n(Gõ “xóa” để Zalo dùng lại SĐT) | Số Zalo mới của anh/chị là gì ạ?\n(Gõ “xóa” để Zalo dùng lại SĐT) | nghi ngờ |  |
| 576 | xưng hô: anh cứng | Anh gửi link Facebook hoặc tên FB giúp em nhé? 📘 | Anh/chị gửi link Facebook hoặc tên FB giúp em nhé? 📘 | nghi ngờ |  |
| 579 | xưng hô: anh cứng | Anh nhập giá trị mới nhé? | Anh/chị nhập giá trị mới nhé? | đã xác minh |  |
| 782 | xưng hô: anh cứng | Anh gửi ảnh giúp em nhé 📥 (hoặc gõ /huy để hủy) | Anh/chị gửi ảnh giúp em nhé 📥 (hoặc gõ /huy để hủy) | đã xác minh |  |
| 800 | xưng hô: anh cứng | Bước này em chỉ nhận ảnh 📸 Anh gửi ảnh, hoặc bấm “Không có ảnh, tiếp tục”. Nếu muốn nhập một tin khác thì gõ /… | Bước này em chỉ nhận ảnh 📸 Anh/chị gửi ảnh, hoặc bấm “Không có ảnh, tiếp tục”. Nếu muốn nhập một tin khác thì … | đã xác minh |  |
| 833 | xưng hô: anh cứng | , không giống tin cho thuê nhà 😅\nAnh gửi tin cho thuê giúp em nhé! | , không giống tin cho thuê nhà 😅\nAnh/chị gửi tin cho thuê giúp em nhé! | đã xác minh |  |
| 850 | xưng hô: anh cứng | Tin này anh gửi trùng rồi 😅 Em bỏ qua nhé! | Tin này anh/chị gửi trùng rồi 😅 Em bỏ qua nhé! | đã xác minh |  |
| 875 | tiếng Anh: từ Anh rõ (forward) | (forward từ | (chuyển tiếp từ | đã xác minh |  |
| 877 | xưng hô: anh cứng | rồi! Đang đợi ảnh... 📥\n(anh gửi ảnh trong 5s nhé, không có ảnh cũng được) | rồi! Đang đợi ảnh... 📥\n(anh/chị gửi ảnh trong 5s nhé, không có ảnh cũng được) | đã xác minh |  |
| 1398 | xưng hô: anh cứng | Em gặp trục trặc khi xử lý thao tác này 😥 Anh thử lại giúp em, hoặc gõ /menu để quay về menu nhé. | Em gặp trục trặc khi xử lý thao tác này 😥 Anh/chị thử lại giúp em, hoặc gõ /menu để quay về menu nhé. | nghi ngờ |  |

### `feat_clients.py` (15 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 73 | xưng hô: anh cứng | Giá trị này ngoài khoảng cho phép: 1 triệu đến 200 triệu/tháng. Anh nhập lại nhé. | Giá trị này ngoài khoảng cho phép: 1 triệu đến 200 triệu/tháng. Anh/chị nhập lại nhé. | nghi ngờ |  |
| 75 | xưng hô: anh cứng | Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. Anh nhập lại giúp em nhé. | Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. Anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 78 | xưng hô: anh cứng | Ý anh là | Ý anh/chị là | nghi ngờ |  |
| 79 | xưng hô: anh cứng | Thông tin này chưa đúng, anh nhập lại giúp em nhé. | Thông tin này chưa đúng, anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 441 | xưng hô: anh cứng | Anh đã có thông tin khách viết sẵn chưa ạ?\n(vd: copy từ Zalo/chat với khách rồi gửi em) | Anh/chị đã có thông tin khách viết sẵn chưa ạ?\n(vd: copy từ Zalo/chat với khách rồi gửi em) | đã xác minh |  |
| 832 | xưng hô: anh cứng | Em thấy có khách đang mở trùng thông tin. Anh muốn dùng khách cũ hay vẫn tạo mới? | Em thấy có khách đang mở trùng thông tin. Anh/chị muốn dùng khách cũ hay vẫn tạo mới? | đã xác minh |  |
| 1450 | xưng hô: anh cứng | có muốn đăng nhu cầu này lên nhóm môi giới để anh em hỗ trợ không?\n(Chỉ hiện nhu cầu, không lộ SĐT khách) | có muốn đăng nhu cầu này lên nhóm môi giới để anh em hỗ trợ không?\n(Chỉ hiện nhu cầu, không lộ SĐT khách) | nghi ngờ |  |
| 1536 | xưng hô: anh cứng | 📋 Mở tin của anh | 📋 Mở tin của anh/chị | đã xác minh |  |
| 1595 | xưng hô: anh cứng | tin của anh chưa có thông tin này. | tin của anh/chị chưa có thông tin này. | nghi ngờ |  |
| 1597 | xưng hô: anh cứng | Lần sau khi nhập tin, anh nhớ điền thêm nhé! | Lần sau khi nhập tin, anh/chị nhớ điền thêm nhé! | nghi ngờ |  |
| 1630 | xưng hô: trộn kiểu | Anh có muốn cập nhật hàng của mình luôn không?\nĐể lần sau em match chuẩn hơn ạ! 💪 | Anh/chị có muốn cập nhật luôn các tin của anh/chị không?\nĐể lần sau em ghép khách chuẩn hơn ạ! 💪 | nghi ngờ | trộn "anh" và "của mình" trong một câu |
| 1675 | xưng hô: anh cứng | </b> tin. 🎉\nLần sau em match chuẩn hơn cho anh nhé 😊 | </b> tin. 🎉\nLần sau em match chuẩn hơn cho anh/chị nhé 😊 | đã xác minh |  |
| 1761 | xưng hô: anh cứng | Tin của anh đã đầy đủ thông tin rồi! 🎉 | Tin của anh/chị đã đầy đủ thông tin rồi! 🎉 | đã xác minh |  |
| 1893 | xưng hô: anh cứng | Chưa có khách nào của anh hợp với căn này. | Chưa có khách nào của anh/chị hợp với căn này. | nghi ngờ |  |
| 1997 | xưng hô: anh cứng | </b>? Khách chuyển sang Đã huỷ, em vẫn giữ hồ sơ để anh xem lại và có thể mở lại. | </b>? Khách chuyển sang Đã huỷ, em vẫn giữ hồ sơ để anh/chị xem lại và có thể mở lại. | đã xác minh |  |

### `feat_payment.py` (14 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 86 | xưng hô: anh cứng | 💰 Anh chuyển phí platform ( | 💰 Anh/chị chuyển phí platform ( | nghi ngờ |  |
| 86 | xưng hô: anh cứng | </code>\n\nChuyển xong anh <b>up ảnh bill</b> lên đây giúp em 📸 | </code>\n\nChuyển xong anh/chị <b>up ảnh bill</b> lên đây giúp em 📸 | nghi ngờ |  |
| 86 | tiếng Anh: từ Anh rõ (platform) | 💰 Anh chuyển phí platform ( | 💰 Anh/chị chuyển phí sàn ( | đã xác minh |  |
| 86 | tiếng Anh: từ Anh rõ (up) | </code>\n\nChuyển xong anh <b>up ảnh bill</b> lên đây giúp em 📸 | </code>\n\nChuyển xong anh/chị <b>gửi ảnh bill</b> lên đây giúp em 📸 | đã xác minh |  |
| 120 | xưng hô: anh cứng | Anh ơi, anh còn công nợ chưa thanh toán.\nẢnh này có phải bill chuyển khoản không ạ? | Anh/chị ơi, anh/chị còn công nợ chưa thanh toán.\nẢnh này có phải bill chuyển khoản không ạ? | đã xác minh |  |
| 137 | xưng hô: anh cứng | Hết hạn rồi, anh up lại ảnh giúp em nhé. | Hết hạn rồi, anh/chị up lại ảnh giúp em nhé. | đã xác minh |  |
| 137 | tiếng Anh: từ Anh rõ (up) | Hết hạn rồi, anh up lại ảnh giúp em nhé. | Hết hạn rồi, anh/chị gửi lại ảnh giúp em nhé. | đã xác minh |  |
| 142 | xưng hô: anh cứng | Anh không còn công nợ nào. Ảnh này em bỏ qua nhé 😊 | Anh/chị không còn công nợ nào. Ảnh này em bỏ qua nhé 😊 | đã xác minh |  |
| 175 | xưng hô: anh cứng | Em chưa gửi được bill cho admin (chưa cấu hình). Anh liên hệ trực tiếp nhé. | Em chưa gửi được bill cho admin (chưa cấu hình). Anh/chị liên hệ trực tiếp nhé. | đã xác minh |  |
| 210 | xưng hô: anh cứng | Em chưa gửi được bill. Anh thử up lại giúp em nhé. | Em chưa gửi được bill. Anh/chị thử up lại giúp em nhé. | đã xác minh |  |
| 210 | tiếng Anh: từ Anh rõ (up) | Em chưa gửi được bill. Anh thử up lại giúp em nhé. | Em chưa gửi được bill. Anh/chị thử gửi lại giúp em nhé. | đã xác minh |  |
| 240 | xưng hô: anh cứng | !\nCông nợ đã được xóa. Anh tiếp tục nhé 🎉 | !\nCông nợ đã được xóa. Anh/chị tiếp tục nhé 🎉 | đã xác minh |  |
| 267 | xưng hô: anh cứng | kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nAnh up lại bill giúp em 📸 | kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nAnh/chị up lại bill giúp em 📸 | đã xác minh |  |
| 267 | tiếng Anh: từ Anh rõ (up) | kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nAnh up lại bill giúp em 📸 | kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nAnh/chị gửi lại bill giúp em 📸 | đã xác minh |  |

### `webapp/static/v2/pages-lists.js` (14 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 201 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Huỷ khách này? Khách chuyển sang Đã huỷ, em vẫn giữ hồ sơ để anh xem lại. | Huỷ khách này? Khách chuyển sang Đã huỷ, em vẫn giữ hồ sơ để anh/chị xem lại. | đã xác minh (chuỗi tĩnh trong app) |  |
| 236 | tiếng Anh: mã lỗi thô (nguy cơ) | vwErr: … (e && e.message) \|\| 'Chưa làm được…' | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 353 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Từ chối lịch xem này? Lịch chuyển sang Đã huỷ, em vẫn giữ dòng để anh xem lại. | Từ chối lịch xem này? Lịch chuyển sang Đã huỷ, em vẫn giữ dòng để anh/chị xem lại. | đã xác minh (chuỗi tĩnh trong app) |  |
| 354 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Huỷ lịch xem này? Lịch chuyển sang Đã huỷ, em vẫn giữ dòng để anh xem lại. | Huỷ lịch xem này? Lịch chuyển sang Đã huỷ, em vẫn giữ dòng để anh/chị xem lại. | đã xác minh (chuỗi tĩnh trong app) |  |
| 373 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | khách đặt, chờ anh | khách đặt, chờ anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 377 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Chờ anh xác nhận | Chờ anh/chị xác nhận | đã xác minh (chuỗi tĩnh trong app) |  |
| 589 | tiếng Anh: từ Anh rõ (broker) | Liên kết broker | Liên kết môi giới | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 590 | tiếng Anh: từ Anh rõ (broker) | Liên kết broker | Liên kết môi giới | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 598 | tiếng Anh: từ Anh rõ (broker) | từ broker khác | từ môi giới khác | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 613 | tiếng Anh: từ Anh rõ (broker) |  broker đã trả lời |  môi giới đã trả lời | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 621 | tiếng Anh: từ Anh rõ (broker) | yêu cầu từ broker khác | yêu cầu từ môi giới khác | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 622 | tiếng Anh: từ Anh rõ (broker) | Khi broker khác cần tìm căn, yêu cầu sẽ hiện ở đây. | Khi môi giới khác cần tìm căn, yêu cầu sẽ hiện ở đây. | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 632 | tiếng Anh: mã lỗi thô (nguy cơ) | holdError = error_vi \|\| e.message \|\| 'Chưa giữ được chỗ.' | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 670 | tiếng Anh: từ Anh rõ (broker) | Liên kết broker | Liên kết môi giới | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |

### `feat_referral.py` (13 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 37 | xưng hô: bạn/tôi/mình | 🎁 <b>Mời bạn dùng TrueNest</b> |  | nghi ngờ | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 39 | xưng hô: bạn/tôi/mình | Mỗi người bạn mời nhập <b>5 tin đạt chuẩn</b> |  | nghi ngờ | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 41 | xưng hô: anh cứng | người</b>, anh được tặng | người</b>, anh/chị được tặng | nghi ngờ |  |
| 47 | xưng hô: anh cứng | ✅ Anh đã nhận thưởng rồi — mời thêm để tích tháng Pro! | ✅ Anh/chị đã nhận thưởng rồi — mời thêm để tích tháng Pro! | nghi ngờ |  |
| 49 | xưng hô: anh cứng | Link của anh: | Link của anh/chị: | nghi ngờ |  |
| 92 | xưng hô: anh cứng | 📋 <b>Link mời của anh</b> (chạm giữ để copy):\n\n<code> | 📋 <b>Link mời của anh/chị</b> (chạm giữ để copy):\n\n<code> | đã xác minh |  |
| 92 | xưng hô: bạn/tôi/mình | </code>\n\nGửi cho bạn bè môi giới nhé! 🎁 |  | đã xác minh | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 132 | xưng hô: bạn/tôi/mình | 🎉 <b>Có bạn mới tham gia!</b> |  | đã xác minh | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 132 | xưng hô: trộn kiểu | vừa đăng ký qua link mời của anh.\nKhi bạn ấy nhập đủ 5 tin đạt chuẩn, anh được tính 1 lượt nhé! |  | đã xác minh | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 161 | xưng hô: bạn/tôi/mình | ). Lượt này không tính vào tiến độ mời bạn. |  | đã xác minh | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 178 | xưng hô: bạn/tôi/mình | ✅ <b>Bạn mời đã đạt chuẩn!</b>\n\nTiến độ mời bạn: |  | đã xác minh | "bạn" ở đây có thể là danh từ "bạn bè" (người được mời), không phải đại từ gọi môi giới; vẫn nên chốt một cách viết |
| 191 | xưng hô: anh cứng | 🎉 <b>Chúc mừng!</b>\n\nAnh đã mời đủ | 🎉 <b>Chúc mừng!</b>\n\nAnh/chị đã mời đủ | đã xác minh |  |
| 191 | xưng hô: anh cứng | người đạt chuẩn!\nTặng anh <b>1 tháng Pro miễn phí</b> (đến | người đạt chuẩn!\nTặng anh/chị <b>1 tháng Pro miễn phí</b> (đến | đã xác minh |  |

### `write_core.py` (12 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 161 | xưng hô: anh cứng | Lịch xem cần có ngày giờ. Anh chọn giờ giúp em nhé. | Lịch xem cần có ngày giờ. Anh/chị chọn giờ giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 162 | xưng hô: anh cứng | Giờ hẹn đã qua rồi ạ. Anh chọn giờ khác giúp em nhé. | Giờ hẹn đã qua rồi ạ. Anh/chị chọn giờ khác giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 163 | xưng hô: anh cứng | Giờ hẹn xa hơn 1 năm. Anh chọn giờ gần hơn giúp em nhé. | Giờ hẹn xa hơn 1 năm. Anh/chị chọn giờ gần hơn giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 164 | xưng hô: anh cứng | Mỗi lịch xem tối đa 3 căn thôi ạ. Anh bỏ bớt căn giúp em nhé. | Mỗi lịch xem tối đa 3 căn thôi ạ. Anh/chị bỏ bớt căn giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 165 | xưng hô: anh cứng | Có căn trong lịch không còn dùng được (đã xoá hoặc không phải của anh). Anh chọn lại căn giúp em nhé. | Có căn trong lịch không còn dùng được (đã xoá hoặc không phải của anh/chị). Anh/chị chọn lại căn giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 167 | xưng hô: anh cứng | Em tìm thấy hồ sơ khách “{name}”. Anh chọn hồ sơ này để đặt lịch nhé? | Em tìm thấy hồ sơ khách “{name}”. Anh/chị chọn hồ sơ này để đặt lịch nhé? | đã xác minh (web) / nghi ngờ (bot) |  |
| 168 | xưng hô: anh cứng | Chưa có hồ sơ khách này. Anh tạo hồ sơ trước rồi tiếp tục đặt lịch nhé? | Chưa có hồ sơ khách này. Anh/chị tạo hồ sơ trước rồi tiếp tục đặt lịch nhé? | đã xác minh (web) / nghi ngờ (bot) |  |
| 172 | xưng hô: anh cứng | Lịch này không còn chờ xác nhận. Muốn bỏ lịch thì anh dùng nút Huỷ lịch nhé. | Lịch này không còn chờ xác nhận. Muốn bỏ lịch thì anh/chị dùng nút Huỷ lịch nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 415 | xưng hô: anh cứng | ”. Anh chọn hồ sơ này nhé? | ”. Anh/chị chọn hồ sơ này nhé? | đã xác minh (web) / nghi ngờ (bot) |  |
| 418 | xưng hô: anh cứng | Chưa có hồ sơ khách này. Anh tạo hồ sơ trước rồi tiếp tục deal nhé? | Chưa có hồ sơ khách này. Anh/chị tạo hồ sơ trước rồi tiếp tục deal nhé? | đã xác minh (web) / nghi ngờ (bot) |  |
| 524 | tiếng Anh: từ Anh rõ (broker) | 🗑 <b>ĐÃ XOÁ deal</b>\nBroker: | 🗑 <b>ĐÃ XOÁ deal</b>\nMôi giới: | đã xác minh |  |
| 527 | tiếng Anh: từ Anh rõ (broker) | 💵 <b>Đổi hoa hồng</b>\nBroker: | 💵 <b>Đổi hoa hồng</b>\nMôi giới: | đã xác minh |  |

### `db/brokers.py` (11 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 18 | xưng hô: anh cứng | SĐT này chưa đúng định dạng, anh kiểm tra lại giúp em nhé? 📱 | SĐT này chưa đúng định dạng, anh/chị kiểm tra lại giúp em nhé? 📱 | đã xác minh (web) / nghi ngờ (bot) |  |
| 19 | xưng hô: anh cứng | SĐT này chưa đúng định dạng, anh kiểm tra lại giúp em nhé? 📱 | SĐT này chưa đúng định dạng, anh/chị kiểm tra lại giúp em nhé? 📱 | đã xác minh (web) / nghi ngờ (bot) |  |
| 20 | xưng hô: anh cứng | Số Zalo này chưa đúng định dạng, anh kiểm tra lại giúp em nhé? 📱 | Số Zalo này chưa đúng định dạng, anh/chị kiểm tra lại giúp em nhé? 📱 | đã xác minh (web) / nghi ngờ (bot) |  |
| 21 | xưng hô: anh cứng | Số Zalo này chưa đúng định dạng, anh kiểm tra lại giúp em nhé? 📱 | Số Zalo này chưa đúng định dạng, anh/chị kiểm tra lại giúp em nhé? 📱 | đã xác minh (web) / nghi ngờ (bot) |  |
| 22 | xưng hô: anh cứng | Anh nhập tên giúp em nhé? 😊 | Anh/chị nhập tên giúp em nhé? 😊 | đã xác minh (web) / nghi ngờ (bot) |  |
| 23 | xưng hô: anh cứng | Anh nhập tên giúp em nhé? 😊 | Anh/chị nhập tên giúp em nhé? 😊 | đã xác minh (web) / nghi ngờ (bot) |  |
| 24 | xưng hô: anh cứng | Anh nhập tên giúp em nhé? 😊 | Anh/chị nhập tên giúp em nhé? 😊 | đã xác minh (web) / nghi ngờ (bot) |  |
| 25 | xưng hô: anh cứng | Anh gửi link hoặc tên Facebook giúp em nhé? 📘 | Anh/chị gửi link hoặc tên Facebook giúp em nhé? 📘 | đã xác minh (web) / nghi ngờ (bot) |  |
| 26 | xưng hô: anh cứng | Anh gửi link hoặc tên Facebook giúp em nhé? 📘 | Anh/chị gửi link hoặc tên Facebook giúp em nhé? 📘 | đã xác minh (web) / nghi ngờ (bot) |  |
| 27 | xưng hô: anh cứng | Anh gửi link hoặc tên Facebook giúp em nhé? 📘 | Anh/chị gửi link hoặc tên Facebook giúp em nhé? 📘 | đã xác minh (web) / nghi ngờ (bot) |  |
| 449 | tiếng Anh: từ Anh rõ (broker) | Match liên broker | Ghép với môi giới khác | nghi ngờ |  |

### `db/listing_rules.py` (11 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 16 | xưng hô: anh cứng | Anh gửi nội dung bài đăng cho em nhé. | Anh/chị gửi nội dung bài đăng cho em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 25 | xưng hô: anh cứng | Tin còn thiếu thông tin bắt buộc, anh bổ sung giúp em nhé. | Tin còn thiếu thông tin bắt buộc, anh/chị bổ sung giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 62 | xưng hô: anh cứng | Tin đã được lưu ở trạng thái chờ bổ sung ảnh. Anh có thể thêm ảnh sau bằng nút ➕ Thêm ảnh trong chi tiết tin. | Tin đã được lưu ở trạng thái chờ bổ sung ảnh. Anh/chị có thể thêm ảnh sau bằng nút ➕ Thêm ảnh trong chi tiết t… | đã xác minh (web) / nghi ngờ (bot) |  |
| 76 | xưng hô: anh cứng | Anh đã gửi đủ | Anh/chị đã gửi đủ | đã xác minh (web) / nghi ngờ (bot) |  |
| 96 | xưng hô: anh cứng | là thông tin bắt buộc. Anh bổ sung giúp em nhé. | là thông tin bắt buộc. Anh/chị bổ sung giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 99 | xưng hô: anh cứng | chưa rõ: ý anh là | chưa rõ: ý anh/chị là | đã xác minh (web) / nghi ngờ (bot) |  |
| 99 | xưng hô: anh cứng | triệu/tháng phải không? Anh nhập lại giúp em, VD: 8tr nhé. | triệu/tháng phải không? Anh/chị nhập lại giúp em, VD: 8tr nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 102 | xưng hô: anh cứng | phải là danh sách các mục bằng chữ. Anh nhập lại giúp em nhé. | phải là danh sách các mục bằng chữ. Anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 104 | xưng hô: anh cứng | dài tối đa 40 ký tự. Anh nhập lại giúp em nhé. | dài tối đa 40 ký tự. Anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 106 | xưng hô: anh cứng | có tối đa 20 mục. Anh nhập lại giúp em nhé. | có tối đa 20 mục. Anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 107 | xưng hô: anh cứng | chưa hợp lệ. Anh kiểm tra và nhập lại giúp em nhé. | chưa hợp lệ. Anh/chị kiểm tra và nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |

### `feat_sendclient.py` (11 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 254 | xưng hô: anh cứng | Phiên chọn tin hết hạn, anh làm lại nhé. | Phiên chọn tin hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 426 | xưng hô: anh cứng | Anh tích ít nhất 1 căn nhé! | Anh/chị tích ít nhất 1 căn nhé! | đã xác minh |  |
| 464 | xưng hô: anh cứng | Phiên gửi tin hết hạn, anh làm lại nhé. | Phiên gửi tin hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 505 | xưng hô: anh cứng | Tin nhắn hết hạn, anh làm lại nhé. | Tin nhắn hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 524 | xưng hô: anh cứng | Phiên gửi tin hết hạn, anh làm lại nhé. | Phiên gửi tin hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 635 | xưng hô: anh cứng | Thông tin hết hạn, anh làm lại nhé. | Thông tin hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 640 | xưng hô: anh cứng | Thông tin hết hạn, anh làm lại nhé. | Thông tin hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 675 | xưng hô: anh cứng | Phiên hết hạn, anh làm lại nhé. | Phiên hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 681 | xưng hô: anh cứng | Phiên hết hạn, anh làm lại nhé. | Phiên hết hạn, anh/chị làm lại nhé. | đã xác minh |  |
| 687 | xưng hô: anh cứng | Em chưa hiểu ngày giờ này 😅 Anh gõ lại giúp em nhé\n(vd: "mai 9h sáng" / "thứ 7 2h chiều" / "15/11 14:00") | Em chưa hiểu ngày giờ này 😅 Anh/chị gõ lại giúp em nhé\n(vd: "mai 9h sáng" / "thứ 7 2h chiều" / "15/11 14:00") | đã xác minh |  |
| 692 | xưng hô: anh cứng | Giờ này đã qua rồi ạ 😅 Anh chọn giờ khác nhé! | Giờ này đã qua rồi ạ 😅 Anh/chị chọn giờ khác nhé! | đã xác minh |  |

### `webapp/static/v2/pages-more.js` (11 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 122 | tiếng Anh: mã lỗi thô (nguy cơ) | error_vi \|\| e.message \|\| 'Chưa gửi được…' | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 291 | xưng hô: bạn (app); bot nói "anh" | Khi có khách của broker khác khớp căn của bạn | Khi có khách của broker khác khớp căn của anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 291 | tiếng Anh: từ Anh rõ (broker) | Khi có khách của broker khác khớp căn của bạn | Khi có khách của môi giới khác khớp căn của anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 314 | xưng hô: bạn (app); bot nói "anh" | <p class="tn-hint">Chọn gói để thử trên tài khoản của bạn.</p><div class="sheet__actions"><button type="button… | <p class="tn-hint">Chọn gói để thử trên tài khoản của anh/chị.</p><div class="sheet__actions"><button type="bu… | đã xác minh (chuỗi tĩnh trong app) |  |
| 321 | tiếng Anh: mã lỗi thô (nguy cơ) | error_vi \|\| err.message \|\| 'Không đổi được gói test.' | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 378 | tiếng Anh: từ Anh rõ (broker) | Liên kết broker: trả lời yêu cầu không giới hạn | Liên kết môi giới: trả lời yêu cầu không giới hạn | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 423 | xưng hô: bạn (app); bot nói "anh" | Lượt thử của bạn | Lượt thử của anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 487 | tiếng Anh: mã lỗi thô (nguy cơ) | d.error_vi \|\| e.message \|\| 'Không gửi được đề xuất' | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 528 | xưng hô: bạn (app); bot nói "anh" | Bạn chưa có căn nào khớp | Anh/chị chưa có căn nào khớp | đã xác minh (chuỗi tĩnh trong app) |  |
| 567 | tiếng Anh: từ Anh rõ (broker) | Nhả chỗ đã giữ cho broker khác? | Nhả chỗ đã giữ cho môi giới khác? | đã xác minh (chuỗi tĩnh trong app) | bot cũng viết "broker" (bot: feat_match.py, utils.py) |
| 578 | tiếng Anh: mã lỗi thô (nguy cơ) | UI.toast(e.message \|\| 'Không nhả được chỗ đã giữ') | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |

### `db/spam.py` (10 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 16 | xưng hô: anh cứng | 🚫 Tài khoản của anh đã bị khóa do vi phạm nhiều lần.\nAnh liên hệ admin để được hỗ trợ nhé. | 🚫 Tài khoản của anh/chị đã bị khóa do vi phạm nhiều lần.\nAnh/chị liên hệ admin để được hỗ trợ nhé. | nghi ngờ |  |
| 20 | xưng hô: anh cứng | 🔇 Anh đang bị tạm khóa đến {until}.\nHết giờ anh gửi lại bình thường nhé. | 🔇 Anh/chị đang bị tạm khóa đến {until}.\nHết giờ anh/chị gửi lại bình thường nhé. | nghi ngờ |  |
| 225 | xưng hô: anh cứng | ⚠️ Cảnh báo 1/3: Anh gửi quá nhanh! | ⚠️ Cảnh báo 1/3: Anh/chị gửi quá nhanh! | nghi ngờ |  |
| 232 | xưng hô: anh cứng | ...")\nAnh chỉ gửi tin cho thuê nhà giúp em nhé.\nTái phạm em sẽ tạm khóa 1 giờ ạ. | ...")\nAnh/chị chỉ gửi tin cho thuê nhà giúp em nhé.\nTái phạm em sẽ tạm khóa 1 giờ ạ. | nghi ngờ |  |
| 239 | xưng hô: anh cứng | ⚠️ Cảnh báo 1/3: Anh gửi tin này 3 lần rồi!\nEm đã bỏ qua các bản trùng. Đừng gửi lặp lại nhé.\nTái phạm em sẽ… | ⚠️ Cảnh báo 1/3: Anh/chị gửi tin này 3 lần rồi!\nEm đã bỏ qua các bản trùng. Đừng gửi lặp lại nhé.\nTái phạm e… | nghi ngờ |  |
| 246 | xưng hô: anh cứng | .\nHết giờ anh gửi lại bình thường nhé. | .\nHết giờ anh/chị gửi lại bình thường nhé. | nghi ngờ |  |
| 249 | xưng hô: anh cứng | ...")\nHết giờ anh gửi lại bình thường nhé. | ...")\nHết giờ anh/chị gửi lại bình thường nhé. | nghi ngờ |  |
| 250 | xưng hô: anh cứng | Hết giờ anh gửi lại bình thường nhé. | Hết giờ anh/chị gửi lại bình thường nhé. | nghi ngờ |  |
| 263 | xưng hô: anh cứng | 🚫 Tài khoản của anh đã bị khóa vĩnh viễn (vi phạm: | 🚫 Tài khoản của anh/chị đã bị khóa vĩnh viễn (vi phạm: | nghi ngờ |  |
| 263 | xưng hô: anh cứng | ).\nAnh liên hệ admin để được hỗ trợ nhé. | ).\nAnh/chị liên hệ admin để được hỗ trợ nhé. | nghi ngờ |  |

### `feat_deals.py` (9 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 222 | xưng hô: anh cứng | Số hoa hồng chưa đúng, anh nhập lại giúp em nhé. | Số hoa hồng chưa đúng, anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 223 | xưng hô: anh cứng | Ngày chưa đúng hoặc ở tương lai, anh nhập lại dd/mm/yyyy nhé. | Ngày chưa đúng hoặc ở tương lai, anh/chị nhập lại dd/mm/yyyy nhé. | nghi ngờ |  |
| 224 | xưng hô: anh cứng | Ghi chú tối đa 500 ký tự, anh nhập lại giúp em nhé. | Ghi chú tối đa 500 ký tự, anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 525 | xưng hô: anh cứng | Em chưa hiểu số tiền, anh nhập lại giúp em nhé? (vd: 15tr) | Em chưa hiểu số tiền, anh/chị nhập lại giúp em nhé? (vd: 15tr) | đã xác minh |  |
| 540 | xưng hô: anh cứng | Em chưa hiểu số tiền, anh nhập lại giúp em nhé? (vd: 15tr, 15tr5, 500k, 1,5 tỷ) | Em chưa hiểu số tiền, anh/chị nhập lại giúp em nhé? (vd: 15tr, 15tr5, 500k, 1,5 tỷ) | đã xác minh |  |
| 549 | xưng hô: anh cứng | Hoa hồng phải lớn hơn 0, anh nhập lại giúp em nhé. | Hoa hồng phải lớn hơn 0, anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 551 | xưng hô: anh cứng | Hoa hồng chỉ trong khoảng 100 nghìn đến 5 tỷ, anh nhập lại giúp em nhé. | Hoa hồng chỉ trong khoảng 100 nghìn đến 5 tỷ, anh/chị nhập lại giúp em nhé. | nghi ngờ |  |
| 554 | xưng hô: anh cứng | Ý anh là | Ý anh/chị là | nghi ngờ |  |
| 556 | xưng hô: anh cứng | Số hoa hồng chưa đúng, anh nhập lại giúp em nhé. | Số hoa hồng chưa đúng, anh/chị nhập lại giúp em nhé. | nghi ngờ |  |

### `webapp/static/v2/pages-forms.js` (9 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 91 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Ghi chú tối đa 4.000 ký tự, anh rút gọn giúp em nhé. | Ghi chú tối đa 4.000 ký tự, anh/chị rút gọn giúp em nhé. | đã xác minh (chuỗi tĩnh trong app) |  |
| 93 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Ghi chú chưa hợp lệ, anh kiểm tra lại giúp em nhé. | Ghi chú chưa hợp lệ, anh/chị kiểm tra lại giúp em nhé. | đã xác minh (chuỗi tĩnh trong app) |  |
| 115 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Ghi chú tối đa 4.000 ký tự, anh rút gọn giúp em nhé. | Ghi chú tối đa 4.000 ký tự, anh/chị rút gọn giúp em nhé. | đã xác minh (chuỗi tĩnh trong app) |  |
| 308 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Anh vừa thêm nhiều căn trong một giờ nên cần chờ ít phút. | Anh/chị vừa thêm nhiều căn trong một giờ nên cần chờ ít phút. | đã xác minh (chuỗi tĩnh trong app) |  |
| 378 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Những giá trị anh nhập giống bản đang có. | Những giá trị anh/chị nhập giống bản đang có. | đã xác minh (chuỗi tĩnh trong app) |  |
| 444 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Em thấy có khách đang mở trùng thông tin. Anh muốn dùng khách cũ hay vẫn tạo mới? | Em thấy có khách đang mở trùng thông tin. Anh/chị muốn dùng khách cũ hay vẫn tạo mới? | đã xác minh (chuỗi tĩnh trong app) |  |
| 495 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Những giá trị anh nhập giống bản đang có. | Những giá trị anh/chị nhập giống bản đang có. | đã xác minh (chuỗi tĩnh trong app) |  |
| 537 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Em tìm hồ sơ trùng tên. Chưa có hồ sơ thì em hỏi anh có tạo không. | Em tìm hồ sơ trùng tên. Chưa có hồ sơ thì em hỏi anh/chị có tạo không. | đã xác minh (chuỗi tĩnh trong app) |  |
| 620 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Em tìm hồ sơ trùng tên. Chưa có hồ sơ thì em hỏi anh có tạo không. | Em tìm hồ sơ trùng tên. Chưa có hồ sơ thì em hỏi anh/chị có tạo không. | đã xác minh (chuỗi tĩnh trong app) |  |

### `webapp/static/v2/pages-tools.js` (9 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 217 | xưng hô: bạn (app); bot nói "anh" | Bài đăng chỉ có cho các căn đang cho thuê của bạn. Thêm căn, rồi tạo bài đăng cho căn đó. | Bài đăng chỉ có cho các căn đang cho thuê của anh/chị. Thêm căn, rồi tạo bài đăng cho căn đó. | đã xác minh (chuỗi tĩnh trong app) |  |
| 259 | xưng hô: bạn (app); bot nói "anh" | Mẫu của bạn | Mẫu của anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 261 | xưng hô: bạn (app); bot nói "anh" | Bạn chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu bạn hay dùng. | Anh/chị chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu anh/chị hay dùng. | đã xác minh (chuỗi tĩnh trong app) |  |
| 272 | xưng hô: bạn (app); bot nói "anh" | Mẫu có sẵn và mẫu riêng của bạn đều lấy từ máy chủ nên chưa hiện được. Kiểm tra mạng rồi thử lại. | Mẫu có sẵn và mẫu riêng của anh/chị đều lấy từ máy chủ nên chưa hiện được. Kiểm tra mạng rồi thử lại. | đã xác minh (chuỗi tĩnh trong app) |  |
| 308 | xưng hô: bạn (app); bot nói "anh" | Tên bạn | Tên anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 330 | xưng hô: bạn (app); bot nói "anh" | Viết câu bạn hay gửi. Bấm nhãn bên dưới để chèn chỗ trống như tên khách, giá, giờ hẹn. | Viết câu anh/chị hay gửi. Bấm nhãn bên dưới để chèn chỗ trống như tên khách, giá, giờ hẹn. | đã xác minh (chuỗi tĩnh trong app) |  |
| 469 | xưng hô: bạn (app); bot nói "anh" | Mẫu của bạn | Mẫu của anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 480 | xưng hô: bạn (app); bot nói "anh" | Mẫu của bạn | Mẫu của anh/chị | đã xác minh (chuỗi tĩnh trong app) |  |
| 535 | xưng hô: bạn (app); bot nói "anh" | Điền lại sẽ bỏ phần bạn đã sửa trong ô. Tiếp tục? | Điền lại sẽ bỏ phần anh/chị đã sửa trong ô. Tiếp tục? | đã xác minh (chuỗi tĩnh trong app) |  |

### `db/client_rules.py` (8 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 25 | xưng hô: anh cứng | Em thấy có khách đang mở trùng thông tin. Anh muốn dùng khách cũ hay vẫn tạo mới? | Em thấy có khách đang mở trùng thông tin. Anh/chị muốn dùng khách cũ hay vẫn tạo mới? | đã xác minh (web) / nghi ngờ (bot) |  |
| 27 | xưng hô: anh cứng | Anh dùng nút Huỷ khách để xác nhận nhé. | Anh/chị dùng nút Huỷ khách để xác nhận nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 29 | xưng hô: anh cứng | Khách này đã huỷ. Anh mở lại khách trước rồi mới đặt lịch, ghi deal hay gửi căn nhé. | Khách này đã huỷ. Anh/chị mở lại khách trước rồi mới đặt lịch, ghi deal hay gửi căn nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 64 | xưng hô: anh cứng | là bắt buộc, anh nhập lại giúp em nhé. | là bắt buộc, anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 68 | xưng hô: anh cứng | , anh nhập lại giúp em nhé. | , anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 70 | xưng hô: anh cứng | Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. Anh nhập lại giúp em nhé. | Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. Anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |
| 72 | xưng hô: anh cứng | Ý anh là số tiền tính theo triệu phải không ạ? | Ý anh/chị là số tiền tính theo triệu phải không ạ? | đã xác minh (web) / nghi ngờ (bot) |  |
| 73 | xưng hô: anh cứng | chưa đúng định dạng, anh nhập lại giúp em nhé. | chưa đúng định dạng, anh/chị nhập lại giúp em nhé. | đã xác minh (web) / nghi ngờ (bot) |  |

### `db/match.py` (8 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 755 | xưng hô: anh cứng | Anh còn công nợ chưa thanh toán 💰\nAnh up bill chuyển khoản vào chat riêng với em để tiếp tục nhé! | Anh/chị còn công nợ chưa thanh toán 💰\nAnh/chị up bill chuyển khoản vào chat riêng với em để tiếp tục nhé! | đã xác minh (web) / nghi ngờ (bot) |  |
| 755 | tiếng Anh: từ Anh rõ (up) | Anh còn công nợ chưa thanh toán 💰\nAnh up bill chuyển khoản vào chat riêng với em để tiếp tục nhé! | Anh/chị còn công nợ chưa thanh toán 💰\nAnh/chị gửi bill chuyển khoản vào chat riêng với em để tiếp tục nhé! | nghi ngờ |  |
| 758 | xưng hô: anh cứng | Anh đang bị hạn chế đề xuất đến {until} do báo sai trạng thái tin 3 lần. | Anh/chị đang bị hạn chế đề xuất đến {until} do báo sai trạng thái tin 3 lần. | đã xác minh (web) / nghi ngờ (bot) |  |
| 760 | xưng hô: anh cứng | Anh chưa giữ slot cho yêu cầu này. | Anh/chị chưa giữ slot cho yêu cầu này. | đã xác minh (web) / nghi ngờ (bot) |  |
| 760 | tiếng Anh: từ Anh rõ (slot) | Anh chưa giữ slot cho yêu cầu này. | Anh/chị chưa giữ suất cho yêu cầu này. | nghi ngờ |  |
| 761 | tiếng Anh: từ Anh rõ (slot) | Hết giờ rồi ạ, slot đã chuyển cho người tiếp theo. | Hết giờ rồi ạ, suất đã chuyển cho người tiếp theo. | nghi ngờ |  |
| 762 | xưng hô: anh cứng | Anh chưa có tin nào phù hợp với yêu cầu này. Anh gửi tin vào bot trước đã nhé! 📝 | Anh/chị chưa có tin nào phù hợp với yêu cầu này. Anh/chị gửi tin vào bot trước đã nhé! 📝 | đã xác minh (web) / nghi ngờ (bot) |  |
| 764 | xưng hô: anh cứng | Các căn {listing_titles} đã quá 60 ngày chưa xác nhận còn trống. Anh xác nhận còn trống trước rồi đề xuất lại … | Các căn {listing_titles} đã quá 60 ngày chưa xác nhận còn trống. Anh/chị xác nhận còn trống trước rồi đề xuất … | đã xác minh (web) / nghi ngờ (bot) |  |

### `feat_notify.py` (8 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 20 | xưng hô: anh cứng | 🔔 <b>Thông báo của anh:</b> | 🔔 <b>Thông báo của anh/chị:</b> | nghi ngờ |  |
| 93 | xưng hô: anh cứng | </b> của anh đang có điểm | </b> của anh/chị đang có điểm | đã xác minh |  |
| 115 | tiếng Anh: từ Anh rõ (broker) | Match liên broker | Ghép với môi giới khác | đã xác minh |  |
| 122 | xưng hô: anh cứng | 🎁 Anh còn <b>1/3</b> lượt dùng thử <b> | 🎁 Anh/chị còn <b>1/3</b> lượt dùng thử <b> | đã xác minh |  |
| 148 | xưng hô: anh cứng | ⚠️ Anh vừa cập nhật <b> | ⚠️ Anh/chị vừa cập nhật <b> | đã xác minh |  |
| 243 | xưng hô: anh cứng | tin của anh đã cũ (&gt;14 ngày)</b> | tin của anh/chị đã cũ (&gt;14 ngày)</b> | đã xác minh |  |
| 305 | xưng hô: anh cứng | 🚫 Anh đã bị hạn chế quyền đề xuất trong 7 ngày. | 🚫 Anh/chị đã bị hạn chế quyền đề xuất trong 7 ngày. | nghi ngờ |  |
| 313 | xưng hô: anh cứng | " anh báo "còn trống"\nnhưng thực tế đã cho thuê.\n\nĐiểm uy tín: | " anh/chị báo "còn trống"\nnhưng thực tế đã cho thuê.\n\nĐiểm uy tín: | đã xác minh |  |

### `feat_write.py` (8 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 390 | xưng hô: anh cứng | Anh muốn lấy bài đăng của căn nào? Bài tiếng Việt được tự tạo khi anh thêm căn mới: | Anh/chị muốn lấy bài đăng của căn nào? Bài tiếng Việt được tự tạo khi anh/chị thêm căn mới: | nghi ngờ |  |
| 393 | xưng hô: anh cứng | Anh chưa có căn nào có bài đăng. Bài đăng tiếng Việt được tự tạo khi anh thêm căn mới bằng 📝 Nhập căn cho thuê… | Anh/chị chưa có căn nào có bài đăng. Bài đăng tiếng Việt được tự tạo khi anh/chị thêm căn mới bằng 📝 Nhập căn … | nghi ngờ |  |
| 555 | xưng hô: anh cứng | theo nội dung mới. Anh kiểm tra lại giúp em nhé. | theo nội dung mới. Anh/chị kiểm tra lại giúp em nhé. | nghi ngờ |  |
| 660 | xưng hô: anh cứng | Ok anh, anh gửi thông tin căn hộ cho em — text + ảnh, em chờ 30 giây rồi viết tin luôn 📥 | Ok anh/chị, anh/chị gửi thông tin căn hộ cho em — text + ảnh, em chờ 30 giây rồi viết tin luôn 📥 | đã xác minh |  |
| 689 | xưng hô: anh cứng | này viết tiếng nào anh? 😊 | này viết tiếng nào anh/chị? 😊 | đã xác minh |  |
| 731 | xưng hô: anh cứng | Xong rồi anh! Copy đoạn trên để đăng FB nhé. Thấy chỗ nào chưa ưng thì bảo em sửa. | Xong rồi anh/chị! Copy đoạn trên để đăng FB nhé. Thấy chỗ nào chưa ưng thì bảo em sửa. | đã xác minh |  |
| 756 | xưng hô: anh cứng | này viết tiếng nào anh? 😊 | này viết tiếng nào anh/chị? 😊 | đã xác minh |  |
| 759 | xưng hô: anh cứng | Có lỗi rồi, anh thử lại nhé. | Có lỗi rồi, anh/chị thử lại nhé. | đã xác minh |  |

### `feat_viewings.py` (6 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 170 | xưng hô: anh cứng | Phiên đặt lịch hết hạn, anh làm lại giúp em nhé. | Phiên đặt lịch hết hạn, anh/chị làm lại giúp em nhé. | đã xác minh |  |
| 209 | xưng hô: anh cứng | Phiên đặt lịch hết hạn, anh làm lại giúp em nhé. | Phiên đặt lịch hết hạn, anh/chị làm lại giúp em nhé. | đã xác minh |  |
| 297 | xưng hô: anh cứng | Phiên đặt lịch hết hạn, anh làm lại giúp em nhé. | Phiên đặt lịch hết hạn, anh/chị làm lại giúp em nhé. | đã xác minh |  |
| 321 | xưng hô: anh cứng | Phiên đặt lịch hết hạn, anh làm lại giúp em nhé. | Phiên đặt lịch hết hạn, anh/chị làm lại giúp em nhé. | đã xác minh |  |
| 366 | xưng hô: anh cứng | Phiên đặt lịch hết hạn, anh làm lại giúp em nhé. | Phiên đặt lịch hết hạn, anh/chị làm lại giúp em nhé. | đã xác minh |  |
| 398 | xưng hô: anh cứng | Phiên đặt lịch hết hạn, anh làm lại giúp em nhé. | Phiên đặt lịch hết hạn, anh/chị làm lại giúp em nhé. | đã xác minh |  |

### `followup.py` (6 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 135 | xưng hô: trộn kiểu | Anh ơi, khách xem tin {desc} của anh hay hỏi về pet lắm. Tin mình chưa ghi, anh xác nhận giúp em để em trả lời… | Anh/chị ơi, khách xem tin {desc} của anh/chị hay hỏi về pet lắm. Tin này em chưa ghi, anh/chị xác nhận giúp em để em trả lời… | nghi ngờ | trộn "anh" và "mình" trong một câu; câu gốc này còn gửi qua nhiều lần (3 câu hỏi followup) |
| 140 | xưng hô: anh cứng | Anh ơi, khách hay hỏi tin {desc} có full nội thất không. Anh xác nhận giúp em để em báo khách cho chuẩn nhé? | Anh/chị ơi, khách hay hỏi tin {desc} có full nội thất không. Anh/chị xác nhận giúp em để em báo khách cho chuẩ… | nghi ngờ |  |
| 145 | xưng hô: anh cứng | Anh ơi, khách nước ngoài hay hỏi tin {desc} có nhận không. Anh xác nhận giúp em để em trả lời họ ngay nhé? | Anh/chị ơi, khách nước ngoài hay hỏi tin {desc} có nhận không. Anh/chị xác nhận giúp em để em trả lời họ ngay … | nghi ngờ |  |
| 150 | xưng hô: trộn kiểu | Anh ơi, khách hay hỏi về giờ giấc của tin {desc}. Chỗ mình giờ giấc tự do hay có giờ giới nghiêm anh? | Anh/chị ơi, khách hay hỏi về giờ giấc của tin {desc}. Chỗ anh/chị giờ giấc tự do hay có giờ giới nghiêm anh/chị? | nghi ngờ | trộn "anh" và "mình" trong một câu; câu gốc này còn gửi qua nhiều lần (3 câu hỏi followup) |
| 155 | xưng hô: anh cứng | Anh ơi, khách đi xe điện hay hỏi tin {desc} có chỗ sạc không. Anh xác nhận giúp em nhé? | Anh/chị ơi, khách đi xe điện hay hỏi tin {desc} có chỗ sạc không. Anh/chị xác nhận giúp em nhé? | nghi ngờ |  |
| 160 | xưng hô: trộn kiểu | Anh ơi, để em ghi tin {desc} nổi bật hơn cho khách dễ tìm, chỗ mình có những tiện ích nào anh nhỉ? (thang máy,… | Anh/chị ơi, để em ghi tin {desc} nổi bật hơn cho khách dễ tìm, chỗ anh/chị có những tiện ích nào anh/chị nhỉ? (thang máy,… | nghi ngờ | trộn "anh" và "mình" trong một câu; câu gốc này còn gửi qua nhiều lần (3 câu hỏi followup) |

### `webapp/static/v2/forms.js` (6 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 280 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Không kết nối được máy chủ. Những gì anh đã nhập vẫn còn nguyên. Kiểm tra mạng rồi bấm  | Không kết nối được máy chủ. Những gì anh/chị đã nhập vẫn còn nguyên. Kiểm tra mạng rồi bấm  | đã xác minh (chuỗi tĩnh trong app) |  |
| 281 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Anh vừa gửi nhiều lần trong thời gian ngắn nên cần chờ ít phút. | Anh/chị vừa gửi nhiều lần trong thời gian ngắn nên cần chờ ít phút. | đã xác minh (chuỗi tĩnh trong app) |  |
| 283 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Anh dùng nút Huỷ khách để xác nhận nhé. | Anh/chị dùng nút Huỷ khách để xác nhận nhé. | đã xác minh (chuỗi tĩnh trong app) |  |
| 288 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | Mục này không còn hoặc không thuộc tài khoản của anh. | Mục này không còn hoặc không thuộc tài khoản của anh/chị. | đã xác minh (chuỗi tĩnh trong app) |  |
| 291 | tiếng Anh: mã lỗi thô (nguy cơ) | banner('bad','Chưa lưu được',(e.message \|\| 'Có lỗi không rõ') + '. Thử lại sau.') | Dùng câu chung theo status khi không có error_vi | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 320 | tiếng Anh: mã lỗi thô (nguy cơ) | UI.toast(e.message \|\| 'Không tải được…') | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |

### `utils.py` (5 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 48 | tiếng Anh: từ Anh rõ (broker) | 🤝 Liên kết broker | 🤝 Liên kết môi giới | đã xác minh |  |
| 631 | xưng hô: anh cứng | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ | Anh/chị đợi em 1 xíu nhé, em đang xử lý... ⏳ | nghi ngờ |  |
| 634 | xưng hô: anh cứng | Em đang làm đây, anh đợi xíu nhé 💪 | Em đang làm đây, anh/chị đợi xíu nhé 💪 | nghi ngờ |  |
| 734 | tiếng Anh: từ Anh rõ (forward) | ↗️ (forward từ | ↗️ (chuyển tiếp từ | đã xác minh |  |
| 822 | xưng hô: anh cứng | ✨ Anh có muốn thêm điểm nào để thu hút khách không? | ✨ Anh/chị có muốn thêm điểm nào để thu hút khách không? | nghi ngờ |  |

### `webapp/static/v2/pages-listings.js` (4 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 38 | tiếng Anh: mã lỗi thô (nguy cơ) | er.data.error_vi \|\| er.message \|\| 'Không tạo được liên kết chia sẻ' | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 45 | tiếng Anh: mã lỗi thô (nguy cơ) | UI.toast(er.message \|\| 'Không lấy được số chủ nhà') | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 280 | tiếng Anh: mã lỗi thô (nguy cơ) | UI.toast(e.message \|\| …) | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 290 | tiếng Anh: mã lỗi thô (nguy cơ) | UI.toast(e.message \|\| 'Không tải thêm được') | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |

### `webapp/static/v2/ui2.js` (4 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 234 | tiếng Anh: mã lỗi thô (nguy cơ) | toast(e.message \|\| 'Không tải được…') | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |
| 278 | xưng hô: bạn (app); bot nói "anh" | Mục này không còn hoặc không thuộc tài khoản của bạn. | Mục này không còn hoặc không thuộc tài khoản của anh/chị. | đã xác minh (chuỗi tĩnh trong app) |  |
| 279 | xưng hô: bạn (app); bot nói "anh" | Kiểm tra kết nối mạng rồi thử lại. Dữ liệu của bạn không bị mất. | Kiểm tra kết nối mạng rồi thử lại. Dữ liệu của anh/chị không bị mất. | đã xác minh (chuỗi tĩnh trong app) |  |
| 290 | tiếng Anh: mã lỗi thô (nguy cơ) | esc(d.error_vi \|\| e.message \|\| 'Tính năng này cần gói cao hơn.') | như trên | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |

### `parser.py` (3 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 538 | xưng hô: anh cứng | Anh gửi thêm thông tin giúp em nhé? (giá, số phòng ngủ, địa chỉ...) | Anh/chị gửi thêm thông tin giúp em nhé? (giá, số phòng ngủ, địa chỉ...) | nghi ngờ |  |
| 587 | xưng hô: anh cứng | Có vẻ như cho nuôi pet nữa đúng không anh? 🏠 | Có vẻ như cho nuôi pet nữa đúng không anh/chị? 🏠 | nghi ngờ |  |
| 589 | xưng hô: anh cứng | đúng không anh? 🏠 | đúng không anh/chị? 🏠 | nghi ngờ |  |

### `feat_premium.py` (2 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 141 | xưng hô: bạn/tôi/mình | ✅ Tôi đã chuyển khoản | ✅ Đã chuyển khoản | đã xác minh | "Tôi" là giọng môi giới bấm nút, trái với bot xưng "em"; bỏ chủ ngữ |
| 254 | xưng hô: anh cứng | </b> của anh đã được kích hoạt! | </b> của anh/chị đã được kích hoạt! | đã xác minh |  |

### `feat_remind_digests.py` (2 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 129 | tiếng Anh: từ Anh rõ (follow-up) | Tắt nhắc follow-up | Tắt nhắc nhắc lại | đã xác minh |  |
| 132 | tiếng Anh: từ Anh rõ (Dashboard) | nút InlineKeyboardButton("Dashboard") | Tổng quan (hoặc giữ nếu "Dashboard" là tên chính thức của trang trong app, CLAUDE.md gọi là Dashboard) | đã xác minh | tên trang trong app cũng là "Dashboard"; chủ dự án quyết |

### `hints.py` (2 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 38 | tiếng Anh: từ Anh rõ (platform, up) | 💰 <b>Hoa hồng</b>\n\nTheo dõi hoa hồng từ các deal đã chốt.\nEm tính 20% platform tự động, anh chỉ cần up bill… | 💰 <b>Hoa hồng</b>\n\nTheo dõi hoa hồng từ các deal đã chốt.\nEm tính 20% sàn tự động, anh/chị chỉ cần gửi bill… | đã xác minh |  |
| 43 | tiếng Anh: từ Anh rõ (broker) | 🤝 <b>Liên kết broker</b>\n\nKết nối với broker khác để trao đổi tin.\nTìm căn cho khách của nhau, chia hoa hồn… | 🤝 <b>Liên kết môi giới</b>\n\nKết nối với môi giới khác để trao đổi tin.\nTìm căn cho khách của nhau, chia hoa… | đã xác minh |  |

### `db/core.py` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 810 | tiếng Anh: từ Anh rõ (lead) | Lead phù hợp | Khách phù hợp | nghi ngờ |  |

### `db/gate.py` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 35 | tiếng Anh: từ Anh rõ (broker) | Match liên broker | Ghép với môi giới khác | nghi ngờ |  |

### `db/share.py` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 17 | xưng hô: anh cứng | Khách chưa chọn giờ, anh gọi khách để chốt giờ. | Khách chưa chọn giờ, anh/chị gọi khách để chốt giờ. | đã xác minh (web) / nghi ngờ (bot) |  |

### `feat_refresh.py` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 82 | xưng hô: anh cứng | Em chưa hiểu giá, anh nhập lại giúp em nhé? (vd: 11tr) | Em chưa hiểu giá, anh/chị nhập lại giúp em nhé? (vd: 11tr) | đã xác minh |  |

### `feat_templates.py` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 120 | tiếng Anh: từ Anh rõ (follow-up) | Tên mẫu mới là gì? (vd: Follow-up sau khi xem nhà) | Tên mẫu mới là gì? (vd: nhắc lại sau khi xem nhà) | đã xác minh |  |

### `webapp/api.py` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 1014 | tiếng Anh: từ Anh rõ (lead) | Không có tin nào đạt tiêu chí cứng của lead. | Không có tin nào đạt tiêu chí cứng của khách tiềm năng. | nghi ngờ |  |

### `webapp/static/v2/api2.js` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 16 | tiếng Anh: mã lỗi thô (nguy cơ) | ApiError: message = error_vi \|\| mã lỗi \|\| "HTTP <status>" | Khi thiếu error_vi: dùng bảng mã lỗi → câu tiếng Việt chung theo status (400/403/409/413/422/500/503) | đã xác minh đường code; mã thô chỉ hiện khi máy chủ thiếu error_vi |  |

### `webapp/static/v2/pages-hub.js` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 64 | xưng hô: bạn (app); bot nói "anh" | Dữ liệu sẽ hiện khi bạn có căn hoặc lịch xem. | Dữ liệu sẽ hiện khi anh/chị có căn hoặc lịch xem. | đã xác minh (chuỗi tĩnh trong app) |  |

### `webapp/static/v2/﻿forms.js` (1 mục)

| Dòng | Loại | Chuỗi hiện tại | Đề xuất | Độ chắc | Ghi chú |
|---:|---|---|---|---|---|
| 236 | xưng hô: anh cứng (app dùng "anh", chỗ khác dùng "bạn") | <span><b>Ý anh là  | <span><b>Ý anh/chị là  | đã xác minh (chuỗi tĩnh trong app) |  |

## 3. Mã lỗi thô: chi tiết đường đi

Chuỗi đi từ máy chủ (`{"error": "<mã>"}`) qua `ApiError` (api2.js:79, 99) tới `e.message` rồi lên màn. Các chỗ app rơi về `e.message` nằm trong bảng mục 2 ở các dòng loại "mã lỗi thô". Đề xuất chung cho cả nhóm: một hàm duy nhất `viMessage(e)` trong `api2.js` hoặc `ui2.js`: có `error_vi` thì dùng; không thì tra theo `status` (400 "Thông tin chưa hợp lệ, anh/chị kiểm tra lại giúp em nhé.", 403 "Anh/chị chưa có quyền với mục này.", 409 "Việc này vừa được xử lý rồi ạ.", 413 "Tệp hơi lớn, anh/chị chọn tệp nhỏ hơn giúp em nhé.", 422/500/503 "Hệ thống đang trục trặc, anh/chị thử lại sau ít phút ạ."); không bao giờ in `e.code` hay `HTTP n`.

## 4. Chỗ máy chủ trả lỗi không kèm `error_vi` (nguồn của mã thô)

Đếm theo mã. Đọc cửa sổ 4 dòng sau mỗi `"error": "..."` để tìm `error_vi`; nếu `error_vi` được thêm ở nơi khác (ví dụ hàm dựng thân lỗi chung) thì mục đó là nghi ngờ. Nhãn: **nghi ngờ** (chưa lần hết hàm bọc), trừ `server.py` 500/401/404 đã thấy JS xử lý riêng theo status.

| Mã | Số chỗ | Ghi chú |
|---|---:|---|
| `not_found` | 28 | api.py:326, api.py:357, api.py:381, api.py:393, api.py:472, api.py:711, api.py:733, api.py:740, api.py:797, api.py:971, api_clients_deals.py:149, api_clients_deals.py:312, api_clients_deals.py:354, api_clients_deals.py:362, api_clients_deals.py:374, api_clients_deals.py:395, api_clients_deals.py:398 |
| `bad_field` | 4 | api_clients_deals.py:621, api_clients_deals.py:623, api_clients_deals.py:790, api_clients_deals.py:890 |
| `unknown_feature` | 3 | api.py:626, api.py:640, api.py:677 |
| `trial_exhausted` | 3 | api.py:643, api.py:653, api.py:680 |
| `unauthorized` | 3 | server.py:478, server.py:603, server.py:674 |
| `bad_request` | 2 | api.py:973, server.py:266 |
| `no_fields` | 2 | api_clients_deals.py:326, api_clients_deals.py:888 |
| `nothing_to_change` | 2 | api_clients_deals.py:788, api_templates.py:126 |
| `too_large` | 2 | server.py:459, server.py:491 |
| `photo_not_found` | 1 | api.py:476 |
| `forbidden` | 1 | api.py:1035 |
| `bad_text` | 1 | api_clients_deals.py:26 |
| `bad_kind` | 1 | api_clients_deals.py:38 |
| `empty` | 1 | api_clients_deals.py:382 |
| `bad_month` | 1 | api_clients_deals.py:659 |
| `duplicate_deal` | 1 | api_clients_deals.py:745 |
| `unknown_pref` | 1 | api_clients_deals.py:922 |
| `bad_json` | 1 | server.py:464 |
| `body_must_be_object` | 1 | server.py:466 |
| `unsupported_media_type` | 1 | server.py:481 |
| `bad_content_length` | 1 | server.py:485 |
| `empty_photo` | 1 | server.py:487 |
| `incomplete_body` | 1 | server.py:494 |
| `invalid_image` | 1 | server.py:497 |
| `photo_store_failed` | 1 | server.py:500 |
| `server_error` | 1 | server.py:568 |
| `idempotency_key_required` | 1 | server.py:623 |
| `key_reused` | 1 | server.py:640 |
| `in_progress` | 1 | server.py:645 |

## 5. Bậc B: từ mượn quen miệng (không tính vào tổng, chờ quyết)

Các từ `deal`, `bill`, `pet`, `link`, `match`, `admin` xuất hiện dày trong chữ gửi môi giới, ví dụ "Chọn deal để nhập hoa hồng", "up ảnh bill", "Chính sách pet", "Link mời", "match chuẩn hơn". Đây là tiếng nói thường ngày của môi giới Đà Nẵng nên không xếp là lỗi; nếu chủ dự án muốn Việt hoá thì quy ước gợi ý: deal = giao dịch, bill = biên lai chuyển khoản, pet = thú cưng (db đã dùng "thú cưng" ở lưu trữ), link = liên kết, match = ghép/khớp, admin = quản trị viên. Số dòng theo tệp:

| Tệp | Số chuỗi | Dòng |
|---|---:|---|
| `feat_deals.py` | 24 | 97, 104, 109, 113, 141, 142, 143, 194, 291, 359, 368, 373, 413, 457, 461, 475, 514, 566, 573, 577, 644, 661, 671 |
| `webapp/static/v2/pages-lists.js` | 16 | 36, 426, 432, 433, 445, 446, 449, 461, 462, 488, 491, 503, 507, 513 |
| `feat_listings.py` | 8 | 944, 946, 947, 964, 994, 1078, 1121, 1122 |
| `feat_shares.py` | 6 | 28, 29, 37, 40, 50, 52 |
| `feat_clients.py` | 4 | 1591, 1599, 1630, 1675 |
| `feat_intake.py` | 4 | 1927, 2685, 2687, 2689 |
| `feat_payment.py` | 4 | 120, 123, 146, 175 |
| `feat_referral.py` | 4 | 49, 60, 92, 132 |
| `utils.py` | 4 | 155, 285, 786, 789 |
| `db/brokers.py` | 4 | 25, 26, 27, 448 |
| `feat_match.py` | 3 | 392, 1301 |
| `followup.py` | 3 | 135, 137 |
| `schema.py` | 2 | 21, 68 |
| `db/spam.py` | 2 | 16, 263 |
| `bot.py` | 1 | 576 |
| `feat_remind_digests.py` | 1 | 186 |
| `parser.py` | 1 | 587 |
| `write_core.py` | 1 | 418 |
| `webapp/static/v2/pages-listings.js` | 1 | 567 |

Ghi chú nhất quán nội bộ: cùng một khái niệm đang gọi ba tên: "Liên kết broker" (utils.py:48, feat_match.py:501, hints.py:43, app), "Match liên broker" (feat_notify.py:115, db/gate.py:35, db/brokers.py:449) và "Liên kết môi giới" (docs). Nên chốt một tên.

## 6. Chỗ đã đúng (để khỏi rà lại)

- `hints.py`: toàn bộ câu gợi ý lấy qua `get_hint_text(..., pronoun=...)` nên "anh" tự đổi thành "chị" (hints.py:88-107). Chữ "anh" trong HINTS là khuôn, không phải lỗi.
- `feat_sendclient.py:362-372`: tin gửi khách tiếng Việt dùng `pn` đúng giới tính.
- Câu chọn xưng hô lúc làm quen (bot.py:219-245) hỏi bằng "anh" hay "chị", chấp nhận được vì chưa biết giới tính; nên đổi thành "Em xưng hô với anh/chị thế nào ạ?" cho khớp chuẩn (bot.py:227 đã viết kiểu này; bot.py:401 và bot.py:475 còn viết "Anh muốn em gọi là anh hay chị ạ?").

## 7. Hạn chế của lượt rà này

- Quét theo chuỗi hằng; chuỗi ghép từ nhiều mảnh (f-string cắt nhiều đoạn) được tính theo từng mảnh nên một câu có thể xuất hiện hai dòng cùng số dòng.
- Chưa mở Telegram thật để thấy chữ cuối cùng; nhãn "đã xác minh" là xác minh đường code, không phải ảnh chụp.
- Chưa quét `docs/`, `UI/`, mẫu bài đăng trong `data/*.json` gửi cho khách (không tới môi giới), và chữ do AI sinh ra lúc chạy (bài đăng, dịch).
- Từ lẻ tiếng Anh trong tên nút ("Full", "Studio", "Free", "Pro", "Max") là tên gói hoặc thuật ngữ nội thất nên không tính.

## Quyết định chủ dự án 21/10 (popup)
- Xưng hô theo anh/chị môi giới đã chọn lúc làm quen, qua một hàm chung cho bot và web; chưa chọn thì anh/chị.
- Giữ deal, bill, link, admin; đổi các từ mượn còn lại sang tiếng Việt.
- Tên tính năng: Liên kết môi giới.
