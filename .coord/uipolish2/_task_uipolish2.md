# UIPOLISH2: bốn lỗi giao diện từ bản rà soát 30/10 (mục 1, 2, 3, 4)

Nguồn: .coord/uireview/report.md (mục 1 đến 4). Chỉ làm đúng bốn mục này. Không sửa mục khác của bản rà soát.
Khối luật Codex: D:\TrueNest\codex_rules.md. Test chấp nhận: tests/acceptance/uipolish2/test_uipolish2.py (Claude viết, không sửa). 17 ca, trên main 14 đỏ và 3 xanh sẵn.
Tuân thủ CLAUDE.md của repo: màu chỉ qua token (không mã hex), không gọi fetch/window.Telegram/location ngoài lớp nền tảng và api2.js.

## Tệp được sửa
- webapp/static/v2/pages-lists.js (màn Sửa hoa hồng, trang /deals/:id)
- webapp/static/v2/pages-more.js (màn Bài đăng hiện gì, trang /settings/post)
- webapp/static/v2/ui2.js (câu hết phiên: errorText, errorState, blockError)
- webapp/static/v2/api2.js (chỉ để chuyển cờ chế độ dev từ phản hồi 401 lên lớp giao diện, nếu cần)
- webapp/static/v2/app2.css (kiểu ô nhập, ô chọn vuông)
- webapp/server.py (chỉ thêm một cờ vào thân phản hồi 401, xem mục 4)
Không sửa tệp khác. Không đụng tokens.css (dùng biến sẵn có: --c-bad, --c-primary, --c-field, --c-muted).

## Mục 1. Nút Xoá deal ở Sửa hoa hồng
Hiện trạng: nút Xoá deal dùng lớp tn-btn--soft (xanh nhạt). Lớp tn-btn--danger đã có trong app2.css (dòng 608) và Huỷ trang đã dùng nó. Hộp hỏi lại bằng PF.confirm (showConfirm của Telegram) đã có sẵn và đang đúng.
Việc làm: đổi lớp của nút Xoá deal sang tn-btn--danger. Giữ nguyên hộp hỏi lại và thứ tự: hỏi trước, gọi máy chủ sau; bấm Huỷ trong hộp thì không gọi máy chủ.
Tiêu chí đo được:
- Màu chữ tính toán của nút bằng màu của var(--c-bad); nền khác nền của nút tn-btn--soft (test_delete_is_danger_style).
- Có đúng một lời gọi showConfirm trước lời gọi huỷ deal; trả lời không thì không có yêu cầu nào tới máy chủ và deal còn nguyên (test_delete_asks_before_any_request, test_delete_cancel_keeps_deal: hai ca này xanh sẵn, giữ nguyên xanh).

## Mục 2. Ô nhập ở Sửa hoa hồng dùng chung bộ form
Nguyên nhân gốc đã đo: app2.css dòng 210 chỉ tạo kiểu cho input có type text, number, datetime-local, select, textarea. Ô Hoa hồng nhận được không khai báo type, ô Ngày chốt là type date không có kiểu, nên cả hai rơi về kiểu thô của trình duyệt (viền 2px, nền trắng, chữ 13px). Textarea Ghi chú nằm ngoài luật nền vì trang này không dùng bộ dựng form của forms.js.
Việc làm: ưu tiên dựng lại ba ô bằng cùng bộ dựng trường của forms.js như màn Ghi nhận hoa hồng (loại money, date, textarea, nhãn và gợi ý cùng kiểu). Nếu không dựng chung được thì gán đúng lớp và thuộc tính để kiểu tính toán giống hệt (đặc tả cho phép cả hai đường, test chỉ đo kết quả). Giữ nguyên name của ba ô (commission_amount, closed_date, notes), giữ logic lưu từng thay đổi (bodyForChanges) và nút đáy Lưu thay đổi.
Tiêu chí đo được, trên khung 390px: với mỗi ô trong ba ô, so sánh Sửa hoa hồng với Ghi nhận hoa hồng, phải giống nhau ở: màu nền, độ dày viền trên, bo góc, chiều cao, cỡ chữ, màu chữ, lề trái trong, và nhãn (cỡ chữ, màu, độ đậm). Ba ca test_form_inputs_match_record_form.
Ghi chú: giá trị cũ vẫn điền sẵn đúng (5000000, ngày chốt, ghi chú); ô Hoa hồng vẫn nhận gõ kiểu 14tr nếu bộ money làm vậy thì phải tới máy chủ đúng như trước (đặc tả tự quyết: không đổi hợp đồng API, chỉ kiểu hiển thị).

## Mục 3. Bài đăng hiện gì: một kiểu chọn thống nhất
Đã đọc code (pages-more.js dòng 496 đến 520). Thực tế:
- Nhóm Địa chỉ (location_level: Chỉ quận, Quận + phường, Thêm tên đường, Đầy đủ) là CHỌN MỘT: giá trị là một trong bốn mức.
- Nhóm Hiển thị (show_deposit, show_costs, show_terms, show_phone) là CHỌN NHIỀU: bốn công tắc độc lập.
Hiện nay cả hai dùng emoji chữ (dấu tích xanh, chấm tím, ô trắng) nên đọc nhầm. Dùng vòng tròn cho một và ô vuông cho nhiều là quy ước quen thuộc.
Việc làm (đặc tả tự quyết, ghi ở cuối):
- Mỗi dòng là một nút tn-row có role và aria-checked. Nhóm Địa chỉ: role radio. Nhóm Hiển thị: role checkbox. aria-checked luôn là true hoặc false (chuỗi). Giữ data-post-key và data-post-value như cũ.
- Mỗi dòng chứa phần tử dấu chọn dùng lớp tn-chk đã có sẵn (app2.css dòng 668 đến 671, forms.js dòng 405 đã dùng) với biểu tượng tick. Radio: giữ hình tròn. Checkbox: thêm biến thể vuông bo nhẹ (ví dụ lớp tn-chk--sq, bo góc không quá 0,4 lần cạnh), chỉ đổi border-radius.
- Chưa chọn: vòng hoặc ô rỗng có viền nhìn thấy (viền từ 1px), nền trong suốt. Đã chọn: nền đặc màu chính, tick hiện. Không dùng emoji hay ký tự thay dấu chọn trong chữ của dòng.
- Hành vi giữ nguyên: bấm một dòng gọi API.setPostSettings, thành công thì vẽ lại, lỗi thì toast; nhóm Địa chỉ chỉ một dòng true; nhóm Hiển thị bấm là đảo.
Tiêu chí đo được: mỗi nhóm có đủ 4 dòng đúng role; đúng 1 dòng radio true; mọi dòng có phần tử tn-chk; chữ dòng không chứa emoji; bán kính radio từ nửa cạnh trở lên, checkbox từ 0,4 cạnh trở xuống; chưa chọn nền trong suốt có viền, đã chọn nền đặc; bấm radio ward thì chỉ dòng đó true; bấm checkbox thì đảo; và dữ liệu vẫn lưu (test_post_*, 8 ca, một ca xanh sẵn là test_post_settings_still_persist).

## Mục 4. Hết phiên: một câu chung, câu ?demo=1 chỉ khi bật dev
Đã đọc mọi nơi hiện câu hết phiên (webapp/static/v2):
- ui2.js errorState (dòng 429 đến 435): dùng cho danh sách căn, khách, hoa hồng, mẫu, công cụ, form. Ngoài Telegram (authMode là none) hiện câu kỹ thuật có ?demo=1&broker_id; trong Telegram hiện câu "Đóng ứng dụng bằng nút X ở góc trên, rồi mở lại từ bot @truenest_bot".
- ui2.js blockError (dòng 738 đến 739): trang chính, biểu đồ, quản trị, cài đặt: câu "Đóng ứng dụng bằng nút X rồi mở lại từ bot @truenest_bot" (khác chữ với câu ở errorState, đã đo).
- ui2.js errorText (dòng 277): câu ngắn "Phiên đã hết hạn, anh/chị đóng ứng dụng rồi mở lại từ bot nhé" dùng cho toast và thông báo.
- pages-more.js dòng 516: toast riêng "Phiên đăng nhập đã hết hạn." (không nói cách mở lại).
- forms.js đi qua errorState (dòng 332, 426); pages-tools.js và pages-listings.js đi qua errorState.
- api2.js dòng 6 và platform.js: chỉ là chú thích và đọc ?demo, không hiện cho người dùng.
Việc làm:
- Một hàm duy nhất (đặt tên tuỳ Codex) trả về câu chung về cách mở lại; errorState, blockError, errorText và toast ở pages-more.js đều dùng nó. Câu chung phải chứa ý "đóng ứng dụng rồi mở lại từ bot @truenest_bot". Câu này giống hệt nhau trên mọi màn, trong và ngoài Telegram.
- Câu kỹ thuật về ?demo=1&broker_id chỉ hiện thêm (dòng riêng, sau câu chung) khi chạy ngoài Telegram VÀ máy chủ báo đang bật chế độ dev. Máy chủ không bật dev thì không có chữ demo hay broker_id ở bất kỳ màn nào.
- Cách client biết chế độ dev (đặc tả tự quyết): máy chủ thêm trường dev: true vào thân JSON 401 chỉ khi DEV_MODE bật (webapp/server.py, ba chỗ trả 401 ở dòng 532, 665, 736; bỏ trường khi không dev). api2.js đưa trường đó lên lỗi (ví dụ e.data.dev). Không thêm lời gọi mạng mới, không đọc window.Telegram hay location ngoài lớp nền tảng.
Tiêu chí đo được (cả bốn màn Trang chính, Căn, Khách, Hoa hồng):
- Dev tắt, ngoài Telegram: không có chữ demo hay broker_id; cả bốn màn cùng một câu có ý mở lại (test_session_dev_off_one_sentence_no_technical_hint).
- Dev bật, ngoài Telegram: danh sách căn vẫn có câu chung và còn dòng ?demo=1; trang chính cùng câu chung (test_session_dev_on_keeps_common_sentence_and_adds_hint).
- Trong Telegram (initData có, bị máy chủ từ chối): bốn màn cùng một câu, không có demo (test_session_telegram_mode_same_sentence_everywhere).
- Câu chung ngoài và trong Telegram giống nhau (test_session_same_sentence_in_both_modes).

## Chỗ đặc tả tự quyết (Khanh chưa duyệt, có thể đổi)
1. Mục 3: chọn một dùng vòng tròn, chọn nhiều dùng ô vuông bo nhẹ (báo cáo gốc ghi "một kiểu vòng rỗng/đặc"; đã đọc code thấy hai nhóm khác bản chất nên tách hai hình nhưng cùng một thành phần tn-chk, cùng màu, cùng cách nhìn rỗng/đặc). Không dùng công tắc trượt vì trang Thông báo đã dùng công tắc cho bật/tắt thông báo, để tránh lẫn.
2. Mục 3: không đổi biểu tượng chọn nhiều ở bộ chọn căn của forms.js (vẫn vòng tròn), ngoài phạm vi lượt này.
3. Mục 4: cờ dev đi qua thân 401 của máy chủ (không thêm đường dẫn mới). Câu chung dùng chữ "Đóng ứng dụng rồi mở lại từ bot @truenest_bot", kể cả ngoài Telegram.
4. Mục 2: cho phép hai đường (dựng bằng bộ form chung, hoặc gán lớp tương đương); test chỉ đo kiểu tính toán.

## Cổng kiểm chung
Chạy tests/acceptance/uipolish2 xanh 17/17; chạy test của uipolish1 và mọi test nhắc tới tệp đã sửa; app2.css không có mã hex; không dùng fetch hay window.Telegram ngoài lớp nền tảng.
