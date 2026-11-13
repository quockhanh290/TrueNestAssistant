# Cổng chốt COMPARE vòng 3: phán quyết (1/11/2026, 03:55 giờ máy Calgary)

**KHÔNG ĐẠT, vì 3 lỗi nhỏ về số dòng nhưng thấy được.** Mười hai mục vòng trước đã xong thật. Phần máy chủ, quyền, ghi ý muốn, x/5 và lý do x/5 đúng. Còn ba lỗi tôi dựng lại được trên trình duyệt thật: báo lỗi sau khi đã lưu thành công, số điện thoại lọt qua tên môi giới, và trang trắng khi mất mạng lúc mở. Cả ba sửa gọn trong hai tệp; đây là vòng 4, vòng cuối theo luật tối đa 4 vòng.

Cây: D:\TrueNest\TrueNestCB1, nền main 30cbdaa, chưa commit. Tôi không sửa code, không sửa test. Phép thử viết ngoài cây, chạy trên DB tạm: 10 phép, 9 chạy trọn, 1 dừng giữa vì lỗi kịch bản của tôi (mở trình duyệt thứ hai), đã tách ra chạy lại và có số. `git status` không đổi: 19 dòng ngoài `_task_`.

## Lỗi chặn (đã xác minh, có ca tái hiện)

### 1. Lưu lại thành công mà màn vẫn báo lỗi mạng
Chỗ: webapp/static/v2/pages-offers.js:163. `saveError` chỉ được gán, không nơi nào xoá.
Ca: chọn Linh, bấm Liên hệ, xác nhận, mạng rớt lần đầu. Bấm Thử lại, xác nhận, lần này lưu được.
Đo: DB có 1 dòng ý muốn, dải xanh "Đã ghi lại" hiện, ngay dưới là dải đỏ "Mạng đang gián đoạn. Vui lòng thử lại." kèm nút Thử lại. Tích tiếp một môi giới khác: dải xanh biến mất, dải đỏ vẫn còn. Nút Thử lại lúc chưa tích ai thì bấm không có gì xảy ra.
Hậu quả: đúng hành động ghi duy nhất của màn. Mạng yếu là chuyện thường trên điện thoại, và khách sẽ tin rằng lựa chọn chưa được lưu. Ảnh: `a_stale.png` trong thư mục phép thử.
Sửa: đặt `saveError = null` khi lưu thành công, khi tích hoặc bỏ tích, và khi mở lại tờ xác nhận.

### 2. Số điện thoại và tài khoản vẫn lọt qua tên môi giới
Chỗ: renter_offers.py:202-207. Lọc theo danh sách từ, rồi `mask_contacts`. Đầu vào không có kiểm ký tự: db/brokers.py:417-422 chỉ giới hạn 50 ký tự, bot.py:476 và tên Telegram cũng là chữ tự do.
Đo trên chính hàm `public_broker_name`:
| Tên môi giới gõ | Khách thấy |
|---|---|
| `Linh (0905) 123456` | nguyên văn, đủ số |
| `Linh ０９０５１２３４５６` (số toàn khổ) | nguyên văn, đủ số |
| `Linh Zalo: linhtran` | `Linh linhtran` |
| `Linh fb:linhtran` | nguyên văn |
| `Linh ig:linh` | nguyên văn |
Vi phạm mục 5 và Must not happen 4, cùng họ với lỗi 3 của vòng trước. Môi giới chỉ cần đổi tên hiển thị là số tới tay khách.
Sửa, không đụng `mask_contacts`: bỏ mọi từ chứa chữ số (`\d` của Python bắt cả số toàn khổ) hoặc dấu `:`, và bỏ cả từ liền sau `zalo`, `fb`, `ig`, `tele`, `telegram`, `facebook`, `instagram`.
Phần còn lại phải chấp nhận, nói rõ để chủ dự án biết: `Linh chín không năm`, `Linh linh_tran90` (không phân biệt được với tên thật) vẫn qua. Lọc bằng danh sách cấm không bao giờ kín; muốn kín thì phải kiểm lúc môi giới đặt tên, ngoài lượt này.

### 3. Mất mạng lúc mở trang: trang trắng và nút không chữ
Chỗ: pages-offers.js:15, 21-26, 210-215 (màn chính); 229-234, 272 (chi tiết). Chữ của trạng thái lỗi nằm ở chính cuộc gọi vừa hỏng.
Ca: cắt mọi `/api/renter/` rồi mở trang.
Đo: `data-offers-state="network"` nhưng chữ là chuỗi rỗng, nút Thử lại có nhãn rỗng, ở cả màn chính lẫn chi tiết. Ảnh `c_blank.png`: nền trống và một viên trắng nhỏ.
Máy không bắt được vì test và ảnh `network-*.png` chỉ cắt tuyến `/offers`, còn tuyến chữ vẫn sống. Đây đúng là lỗi 5 của vòng trước (luật B13), còn ở ca mất hẳn mạng.
Sửa: REQEDIT đã có cách, pages-request.js:17-22 dùng `storedTexts` đã lưu và luôn hiện nút khi không có chữ. Làm theo cách đó; khi chưa từng có chữ thì dùng một câu dự phòng tiếng Anh trong JS (đặc tả chỉ cấm tiếng Việt).

## Sửa cùng vòng, không tự chặn (đã xác minh)
4. **Tích ở cột xa thì bảng nhảy về cột đầu.** `paint()` dựng lại toàn trang. Đo: `scrollLeft` 600 về 0 sau một lần tích ở cột 6. Sửa: giữ `scrollLeft` qua `paint()`.
5. **Hết phiên lúc lưu mà nút đáy vẫn còn.** Đo: trạng thái `session`, nút "Liên hệ 1 môi giới" vẫn hiện trên màn hết phiên. Sửa: `buttons()` trả rỗng khi không ở trạng thái ready.

## Lỗi nhỏ, không chặn, không cần vòng riêng
- `offer_block_meta` tiếng Nga in "2 объектов", "1 объектов": sai số nhiều, hiểu được.
- Thiếu dữ liệu thì chữ xấu: "2 PN · — WC", "Khớp 5/5 · —", "— · Linh Trần" ở tờ ngắn. Nội thất in "nội thất đầy đủ" lặp nhãn.
- Điện, nước in số trần, không đơn vị: "3500", "20000". `/s/` có "/kWh", "/m³"; tệp cũng có `electricity_unit`, `water_unit` mà trang không dùng.
- `fee_text` chia thẳng: dòng cũ có `management_fee` kiểu chữ thì trang chi tiết lỗi 500 (đo "2tr": TypeError). Cổng ghi hiện đổi "2tr" thành 2000000 nên chỉ dính dòng ghi trước cổng; chưa đo có dòng nào như vậy. Giá 0.8 cũng qua cổng ghi và in "0,000001 triệu".
- Gặp 404 khi lưu (môi giới vừa bị khoá) màn báo "mạng gián đoạn": sai lý do nhưng đúng là không lộ gì.
- Sau 409 `broker_unavailable` trang không tải lại, người hết căn vẫn được tích.
- Câu "Đã ghi lại" mất ngay sau lần tích hoặc đổi kiểu xem kế tiếp; nhãn "Đã chọn liên hệ" vẫn còn nên không mất thông tin.
- `text-wrap:nowrap` trong offers.css không chạy trên WebView cũ; `white-space:nowrap` an toàn hơn.
- MUTATIONS.md: hàng 13 ghi tên test cũ, đúng là `test_compare_gate_new.py::the_reader_itself_leaves_out_a_broker_who_only_holds_a_slot`; dòng 3 "Chưa chạy lần nào" đã cũ; dòng 55 đường dẫn mất chữ ("clientbotun_mutations"). Sửa khi commit.

**Lệch mẫu, để chủ dự án nhìn ảnh, tôi không chặn.** Mẫu D là dòng ngang ảnh nhỏ 52px, tiêu đề, khu + diện tích + khớp, mũi tên `›`. Bản dựng là lưới 2 cột ảnh 96px, không có `›`, không có khu trên thẻ. Đặc tả 3.1 tính chỗ cho dòng 52px, và đây là lý do lý do x/5 phải xuống 3 dòng. Lưới vẫn đọc được và thấy ảnh rõ hơn; câu hỏi chính vẫn trả lời ở khung đầu. Vòng trước cũng không chê bố cục này. Có nên đổi về mẫu hay không là việc của chủ dự án.

## Sáu câu kiểm

**1. Mười hai mục vòng trước: đã xác minh, đọc code.**
1 ảnh: thẻ, đầu cột, tờ ngắn, chi tiết (dòng 40, 83, 134, 245), tờ ngắn có cọc, chi tiết đủ tiện ích, tầng, hướng, phí, điện, nước. 2 bảng: `--offer-count` đặt theo số căn (dòng 78), ảnh 6 căn và 2 căn đúng. 3 tên: link đã chặn, nhưng xem lỗi 2. 4 lưu thất bại: có báo, nhưng xem lỗi 1. 5 bốn trạng thái chi tiết: có, nhưng xem lỗi 3. 6 "Căn hộ 2PN Sơn Trà": đủ 5 ngôn ngữ. 7 không lặp studio. 8 đóng trước hết hạn (dòng 318). 9 dòng khối có "Khớp x/5", chú thích hiện, nút Xác nhận đặc màu. 10 khoá đúng tập 12 khoá. 11 chữ "rẻ hơn" ru, zh, ko đã có nghĩa giảm. 12 không còn SQL trong renter_offers.py, đã chuyển db/renter.py.

**2. Lý do x/5: đã xác minh.** Một lần tính: `_fit_result` lấy số và lý do từ cùng một danh sách `rows`, `fit_score` gọi lại chính hàm đó, `_public_home` gọi đúng một lần, nên không thể lệch. Hiện ở thẻ (52), bảng (89), tờ ngắn (136), chi tiết (250). Tối đa 2 ở 390px: hợp lý, đo: không cuộn ngang ở vi và ru; thẻ cao 204px (vi), 218px (ru), chữ xuống 3 dòng; hàng Khớp của bảng 71px (vi), 89px (ru). Thêm lý do thứ ba sẽ quá chật.
Sáng và tối: xem bằng mắt six-photos, two-photos, reason-cards, reason-table, detail-full bản sáng; six-photos, reason-cards bản tối. Đúng palette.
Phí: nhãn "Phí quản lý", giá trị "0,8 triệu", khớp. Trong cửa sổ ảnh chi tiết, dòng Nước nằm dưới khung nên phép đếm chữ của máy mới có, mắt chưa thấy.

**3. Tám chữ mới: đã xác minh.** Đọc từng khoá ru, zh, ko. Đúng nghĩa; `offer_crit_area` là khu vực (Район, 区域, 지역), không phải diện tích. Ghép "tiêu chí: trạng thái" không mất nghĩa. "Питомцы: не подходит" lệch số ít nhiều nhưng là dạng nhãn, không tính lỗi.

**4. Quyền và riêng tư.**
- Đã xác minh: JSON dựng theo danh sách cho phép, phần mới `fit_gaps` chỉ chứa khoá và nhãn. Khoá tài khoản ẩn ở GET, chi tiết, POST. Thứ tự kiểm POST đúng 2.5.
- Đã xác minh, đóng mục treo vòng trước: `ward`, `district`. Ghi qua `_check_parsed_value` từ chối chữ ngoài danh mục, đo "Kiệt 12 Lê Duẩn", "12 Lê Duẩn" đều `not_in_catalog`. Bộ đọc bot, AI, luồng gõ phường đều lấy từ danh mục.
- Không đạt: tên môi giới, lỗi 2.
- Chưa ai kiểm: EXIF trên ảnh R2 (có sẵn ở main, xem vòng trước); dòng ghi trước khi có cổng.

**5. Tệp và R21.**
- Đã xác minh: danh sách tệp khớp danh sách đóng, thêm ba tệp reqedit do cổng vá trước khi giao Codex (Điều phối số 1, mục 10). Không đụng bot.py, feat_match.py, feat_intake.py, renter_rules.py; db/match.py chỉ thêm một hàm.
- R21: đã xác minh theo thời gian tệp, không có bản băm. Không tệp acceptance nào đổi sau lúc giao vòng 3 (02:31), trừ MUTATIONS.md lúc 03:15, sau khi Codex xong 03:12. `test_compare_cheaper.py` 23:08 trùng lúc Codex dừng xin cổng sửa, đúng lời Codex báo. Không có skip, xfail.
- Không commit: `_task_*`, `_norm/`, `__pycache__` (đã ignore).

**6. Chuẩn repo: đã xác minh.** 0 mã hex, `rgb(`, `white`, `black`; 0 `window.Telegram`, `location.`, `fetch(`, `initData`; 0 ký tự ngoài ASCII trong pages-offers.js (chỉ dùng `\u`). Mọi token trong offers.css đều có định nghĩa. Không tự vẽ nút Quay lại; nút đáy qua `.actionbar`, chừa chỗ bằng `--actionbar-h`. Bốn trạng thái: có, trừ lỗi 3. Ngoại lệ 3 chạm đã ghi bản đồ trang.

## Số máy: đã đối chiếu tệp
- Acceptance 288 test (đếm lại: 288; 250 trong các tệp đột biến + 38 text_bot). Số đạt 288/288 là lời Codex, chưa chạy lại.
- Bộ đầy đủ: 6602 đạt, 5 đỏ, 48 lỗi, 40 xfail, khớp. 48 lỗi đều ở 4 tệp fwdfix (mỗi tệp 12), FileNotFoundError. 5 đỏ đúng năm tên đã nêu. Nguyên nhân từng cái không đo lại, giữ theo báo cáo.
- reqedit gate 40/40. Sim: danh mục 149 ca khớp; số 148/149 và Q30 đỏ ở main giữ theo báo cáo, chưa đếm lại.
- Đột biến: 38 bắt + 10 chạy lại đều bắt = 48/48, khớp (lượt đầu 38 bắt, 9 không áp được, 1 sống). Ngẫu nhiên 3 hàng 1, 19, 38: chuỗi sửa giữ đúng ý (bỏ trần 4; bỏ che số trong tên; coi mọi môi giới là không khoá).

## Chưa kiểm được
Telegram thật, máy iPhone/Android, bàn phím, cuộn ngang đụng cử chỉ vuốt cạnh: chưa ai kiểm. Ràng buộc deploy giữ nguyên: không phát hành `btn_offers` cho khách thật trước CB3.

## Vòng 4 (gọn)
Codex sửa lỗi 1, 2, 3, kèm 4, 5. Tệp được sửa: webapp/static/v2/pages-offers.js, renter_offers.py. Lỗi nhỏ sửa nếu tiện, không bắt buộc.
Cần test chấp nhận mới (cổng hoặc Opus viết trước, không để Codex viết): lưu lại thành công thì hết dải lỗi; 5 tên trong bảng; cắt mọi `/api/renter/` ở cả hai trang thì có chữ và nút có nhãn; `scrollLeft` giữ sau tích; hết phiên không có nút đáy. Phép thử của tôi dùng được làm khung: C:\Users\quock\AppData\Local\Temp\claude\d--TrueNest-TrueNestAssistant\4ea3d895-d912-47dc-a9ef-46b435b5c1bc\scratchpad\probe\test_probe_r3.py
Kiểm vòng 4: các test mới + test_compare_ui.py + test_compare_privacy.py + test_compare_gate_new.py, đột biến cho 5 test mới. Không cần bộ đầy đủ hay sim lại trừ khi sửa ngoài hai tệp trên, vì hai tệp đó chỉ phục vụ màn này. Chụp lại ảnh network và reason-cards.

## Tệp để commit khi đạt (đúng tên, tường minh)
Sửa: db/match.py, db/renter.py, docs/design/navigation-2026-10-17.md, feat_renter.py, renter_text.py, tests/acceptance/reqedit/test_reqedit_bot_web.py, tests/acceptance/reqedit/test_reqedit_extra.py, tests/acceptance/reqedit/test_reqedit_gate.py, tests/test_backend_hardening.py, webapp/api_renter.py, webapp/server.py, webapp/static/v2/api2.js, webapp/static/v2/index.html, webapp/static/v2/router.js
Mới: renter_offers.py, webapp/static/v2/offers.css, webapp/static/v2/pages-offers.js, và trong tests/acceptance/compare/: MUTATIONS.md, compare_harness.py, test_compare_api.py, test_compare_auth.py, test_compare_cheaper.py, test_compare_contact.py, test_compare_fit.py, test_compare_fit_reason.py, test_compare_gate_new.py, test_compare_more.py, test_compare_privacy.py, test_compare_text_bot.py, test_compare_ui.py, cộng tệp test mới của vòng 4.
Không kèm: _task_*, _norm/, __pycache__.
Commit phải ghi: ngoại lệ 3 chạm, và lý do tờ xác nhận tự vẽ thay `showConfirm` (phải liệt kê tên, luật B12).
Chưa ĐẠT nên chưa viết nội dung commit.
