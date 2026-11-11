# CHATFIX — đặc tả vòng 0 (11/11/2026)

Nguồn: hội thoại thật bot ↔ môi giới `.coord/chatfix/c01..c13.json` (bộ e2e `BotLayer`, DB tạm).
Khanh chọn sửa 4 nhóm (11/11). Test chấp nhận: `tests/acceptance/chatfix/` (R21: Codex không
sửa/bỏ/skip). Chạy: `PYTHONUTF8=1 python -m pytest tests/acceptance/chatfix -q -p no:cacheprovider`.

Harness: `cf_harness.py` chạy mọi kịch bản trong MỘT tiến trình con qua `runner.Simulation`
(handler thật, DB tạm dưới thư mục e2e, `safety_check` chặn `broker_bot.db`). Kịch bản không dựng
được → `RuntimeError` (ERROR), nên test đỏ luôn là `AssertionError` về hành vi.

Luật chung: không đổi câu chữ ngoài mục cần sửa; câu mới chưa duyệt nên test kiểm Ý, không kiểm
nguyên câu. Luật nằm trong hàm dùng chung khi mini app cũng đi qua (memory: bot = mini app).

---

## A. Giá

### A1 — giá âm bị nhận thành giá dương (c13)
- Hiện trạng (đo trên main 7cafdec): trả lời thẻ tóm tắt bằng `-5 triệu` hoặc `giá -5tr` →
  `price_vnd = 5 000 000`, bot báo "Em cập nhật rồi nhé ✓" + tóm tắt "Giá: 5tr/tháng".
- Nguyên nhân: `feat_intake.py:3681` gọi `db.understand_reply` →
  `db/listing_supplements.py:46` `_rule_candidates` dùng `parser.parse_listing` →
  `parser.py:86` `parse_price` bỏ dấu trừ. Cùng lỗi ở nhánh giai đoạn điểm nổi bật
  `feat_intake.py:3528` (`parse_listing(txt)` trực tiếp).
- Luật đã có cho mini app: `db/money.py:70-74` `parse_price_answer` coi dấu trừ đầu là giá bị
  từ chối; `db/validate.py:246-260` ném `FieldError` (đo: "-5 triệu" → not_a_number,
  "-5000000" → out_of_range). Đường trả lời thẻ của bot không đi qua luật này.
- Yêu cầu: một câu trả lời mà số tiền mang dấu âm (`-5 triệu`, `giá -5tr`, `-5000000`) thì
  KHÔNG ghi giá; giá giữ như cũ; bot nói không nhận giá âm và hỏi lại giá (một câu, có chữ "giá").
  Đặt luật ở hàm dùng chung (đề xuất: `_rule_candidates`/`understand_reply` loại `price_vnd` khi
  văn bản có số tiền âm, dùng lại `money.parse_price_answer`), không vá riêng câu chữ bot.
- Không được phá: `13tr` vẫn ghi 13 000 000; dải giá kiểu `10-12tr`, SĐT `0901-234-567`,
  "giá 12tr - full nội thất" KHÔNG bị coi là giá âm (dấu trừ phải đứng ngay trước số tiền và
  không có số ngay trước nó).
- Test: `test_cf_a_price.py::test_a1_*` (3 đỏ, 2 bảo vệ).
- Đột biến dự kiến: (m1) chỉ chặn chuỗi bắt đầu bằng "-" → `giá -5tr` vẫn lọt, test
  `..._with_label_also_rejected` bắt; (m2) chặn giá nhưng vẫn báo "Em cập nhật rồi nhé ✓" kèm 5tr
  cũ → `..._is_asked_again` bắt; (m3) coi mọi dấu "-" là âm → `13tr` vẫn xanh nhưng nên thêm ca
  dải giá ở vòng code (Codex tự chạy bộ parser hiện có).

### A2 — tin thiếu giá không có câu hỏi giá (c02)
- Hiện trạng: forward bài không giá → tóm tắt có dòng "💰 Giá: còn thiếu" và kết bằng
  "Đúng hết chưa anh?" (`utils.py:845`). Bấm "Đúng rồi, lưu tin" → `feat_intake.py:2611`
  `_finalize_after_confirm` → `write_core.submit_listing(check_missing_only)` trả 4 trường
  thiếu (giá thuê, thời hạn tối thiểu, cọc, thú cưng) → `_ask_missing` (`feat_intake.py:3841`):
  tổng số nút > 6 và chia hai nhóm vẫn vượt `config.MAX_MISSING_QUESTIONS = 2`
  (`feat_intake.py:3871`) → rơi về câu "Căn còn thiếu: giá thuê, ..." + nút "Mở form bổ sung"
  (`feat_intake.py:3891`). Vì thế đường hỏi từng trường KHÔNG chạy cho giá ở ca này: giá bị gộp
  chung với các trường phụ. (c02 gốc: môi giới tự gõ 13tr trước khi bấm lưu nên không thấy bước này.)
- Yêu cầu (theo đề xuất Q-A2): (a) lúc hiện tóm tắt mà thiếu giá, bot hỏi giá thành câu riêng
  (ví dụ dòng cuối thẻ thành câu hỏi giá thay "Đúng hết chưa anh?"); (b) bấm lưu mà còn thiếu giá
  thì giá được hỏi riêng trước (câu hỏi, môi giới gõ số), các trường phụ còn lại giữ cách hiện tại
  (danh sách + form). Bài thiếu giá vẫn là nháp, không tự gán giá.
- Bot = web: mini app tạo căn đã bắt nhập giá trong form; luật "giá là trường bắt buộc hỏi riêng"
  nên đặt cạnh `listing_rules.has_exactly_one_required_missing` (hàm dùng chung), không đặt cứng
  trong `_ask_missing`.
- Test: `test_a2_missing_price_asked_when_summary_shown` [Q-A2a],
  `test_a2_missing_price_asked_after_save` [Q-A2b] (đỏ); 2 bảo vệ (bài có giá không bị hỏi giá;
  bài thiếu giá vẫn nháp, giá trống).
- Câu hỏi giá được nhận khi: một dòng (không phải dòng nhãn "💰 Giá:") có chữ "giá" và là câu hỏi
  ("?" hoặc "bao nhiêu").
- Đột biến dự kiến: (m1) chỉ thêm "?" vào dòng "💰 Giá: còn thiếu?" → không đạt (dòng nhãn bị loại);
  (m2) hỏi giá cả khi bài đã có giá → `guard_price_known_no_price_question` bắt; (m3) tự gán giá 0
  để qua bước lưu → `guard_missing_price_keeps_listing_unpriced_and_draft` bắt.

## B. Tin thừa

### B1 — chọn quận ra hai tin (c03)
- Hiện trạng: trường thiếu duy nhất là quận, chạm "Sơn Trà" → tin mới "Đã lưu khu vực Sơn Trà ✓"
  (`feat_intake.py:5271`) + sửa tin câu hỏi thành "Đã lưu ✅" (`feat_intake.py:2548`, nhánh
  `fast_single_required`). Hai thay đổi cho một chạm.
- Yêu cầu: đúng MỘT tin/sửa tin sau chạm; vẫn báo đã lưu; căn được lưu (không còn nháp), quận đúng.
  Đề xuất: sửa tin câu hỏi thành một câu gộp "Đã lưu khu vực Sơn Trà, căn đã lưu ✅" (câu chữ: Q-B1).
- Test: `test_b1_district_button_gives_one_reply` (đỏ), 1 bảo vệ.
- Đột biến: bỏ cả hai câu → bảo vệ bắt (không còn chữ "lưu"); bỏ nhánh lưu → bảo vệ bắt (vẫn nháp).

### B2 — sau "Cập nhật căn cũ" còn nút lưu tin (c06)
- Hiện trạng: `feat_intake.py:2944-2949` `_send_duplicate_update_result` gửi "Em đã cập nhật căn cũ
  rồi nhé ✓" + `_confirm_summary(...)` của căn cũ, kèm nút `cfm:save:<căn cũ>` "Đúng rồi, lưu tin",
  dù căn cũ đã lưu (status submitted). Trước đó còn một tin sửa "Em đã nhận lựa chọn cập nhật căn
  cũ ✓".
- Yêu cầu: sau khi cập nhật xong không còn nút lưu tin (`cfm:save:`) nào; căn cũ có thêm ảnh, không
  sinh căn mới. Có hiện tóm tắt căn sau cập nhật hay không: Q-B2 (đề xuất: hiện dạng chỉ đọc + nút
  "Xem căn"/"Sửa", không nút lưu).
- Test: `test_b2_no_save_button_after_duplicate_update` (đỏ), 2 bảo vệ (một căn, 2 ảnh, đã lưu;
  bài mới không trùng vẫn có nút lưu).
- Đột biến: bỏ nút lưu ở `_confirm_summary` cho mọi bài → `guard_new_post_still_has_save_button` bắt.

## C. Chữ tiếng Anh trong câu tiếng Việt

- C1 "Em nhận text rồi!" — `bot.py:1241` (cùng `fwd_note` `bot.py:1230`).
- C2 "(forward từ Kênh ...)" — `utils.py:809` (tóm tắt), `bot.py:1230`, `feat_intake.py:4363`.
  Yêu cầu: không còn từ "text"/"forward" trong câu bot; vẫn ghi tên kênh nguồn trong tóm tắt
  (đề xuất "chuyển tiếp từ Kênh ..."), câu chờ ảnh vẫn đòi ảnh.
- C3 hai nút cùng chữ Menu: đo trên main có BA nhãn cho cùng một đích trang chính:
  "☰ Menu" (`utils.py:38` `menu:home`; `feat_viewings.py:975` `menu:back`), "⬅️ Menu"
  (`menu:back`, ~20 chỗ: `bot.py:196/310/394/439/614`, `feat_premium.py:156`, `feat_notify.py:62`,
  `feat_sendclient.py:639/703`, ...), "Menu" (`feat_clients` "Thêm thao tác", `menu:back`).
  `menu:home` (`bot.py:1382`) và `menu:back` (`bot.py:1438`) cùng gọi `show_menu`.
  Yêu cầu: mọi nút về trang chính mang MỘT nhãn. Nhãn là gì: Q-C1/Q-C2.
- Test: `test_cf_c_words.py` (3 đỏ: text, forward, một nhãn; 3 bảo vệ).
- Đột biến: xoá dòng nguồn khỏi tóm tắt để qua C2 → `guard_source_channel_still_shown` bắt;
  xoá nút menu khỏi câu từ chối → `guard_menu_button_still_offered` bắt.

## D

### D1 — tin tuyển dụng chung câu với chuyện phiếm (c07)
- Hiện trạng: `parser.intake_verdict` → `is_rental_relevant` (`parser.py:2315`) trả
  "chưa đủ dấu hiệu bất động sản" (`parser.py:2432`) cho cả "Hôm nay trời đẹp..." lẫn
  "Tuyển nhân viên sale ... lương 15tr ... Gửi CV". Từ khoá spam chỉ có "tuyển dụng"/"việc làm"
  (`parser.py:2140`), không bắt "tuyển nhân viên", "cần tuyển", "gửi CV", "lương", "thu nhập".
  Câu bot: `feat_intake.py:880` (forward), `feat_intake.py:1131`, `bot.py:1206` (gõ).
- Yêu cầu: tin tuyển dụng có lý do riêng trong `intake_verdict` (hàm dùng chung; mini app
  `webapp/api_clients_deals.py:37` cũng gọi) và câu từ chối riêng; không tính là bài bán; bài cho
  thuê nhắc "người đi làm" vẫn nhận. Câu chữ: Q-D1.
- Lưu ý: nếu đặt lý do tuyển dụng thành "spam" thì `maybe_strike_for_repeated_event` có thể phạt;
  đề xuất KHÔNG tính strike cho tin tuyển dụng (như tin bán) — Q-D1.
- Test: `test_cf_d_misc.py::test_d1_*` (2 đỏ, 2 bảo vệ).
- Đột biến: bắt mọi tin có "lương"/"tuyển" kể cả bài cho thuê → `guard_rental_posts_still_accepted`
  chỉ bắt được ca "người đi làm"; vòng code nên thêm ca bộ parser hiện có.

### D2 — màn chọn căn lần đầu thiếu "(đã chọn 1/5)" (c09) — CHƯA TÁI HIỆN
- `c09.json`, ảnh `c09.png` và lần chạy lại trên main đều cho "Chọn tin gửi cho Khách Lan
  (đã chọn 1/5):" ngay lần đầu (`feat_sendclient.py:269-270`, `_render_picker` là nơi duy nhất dựng
  màn này và luôn ghi số). Không viết test đỏ; chỉ test bảo vệ `test_d2_guard_first_pick_shows_selected_count`.
- Quan sát phụ (chưa ai kiểm là lỗi hay thiết kế): từ "1. Gửi cho khách" màn chọn chỉ liệt kê đúng
  1 căn đã tick, không có 2 căn còn lại của kết quả tìm — Q-D2.

---

## Câu hỏi cho Khanh
- **Q-A2** Hỏi giá thiếu ở đâu? Đề xuất: cả (a) ngay trên thẻ tóm tắt (dòng cuối thành câu hỏi giá)
  và (b) bấm lưu mà còn thiếu giá thì hỏi riêng giá trước, các trường phụ vẫn vào form. Test A2 đặt
  theo đề xuất này; chọn chỉ một chỗ thì bỏ test tương ứng.
- **Q-B1** Câu gộp sau chạm quận. Đề xuất: sửa tin câu hỏi thành "Đã lưu khu vực Sơn Trà, căn đã lưu ✅".
- **Q-B2** Sau "Cập nhật căn cũ" hiện gì? Đề xuất: một tin "Đã cập nhật căn cũ (thêm 1 ảnh) ✓" +
  nút "Xem căn", không tóm tắt có nút lưu, bỏ tin "Em đã nhận lựa chọn..." đi trước.
- **Q-C1** "Menu" và "Dashboard" là tiếng Anh nhưng là tên đã duyệt (lệnh /menu; dòng Dashboard
  trang chính 05/11). Đề xuất: giữ "Dashboard" (tên màn trong mini app), đổi nhãn nút về trang chính
  thành "☰ Trang chính" và giữ lệnh /menu. Không test tên cho tới khi Khanh quyết.
- **Q-C2** Một nhãn cho nút về trang chính: đề xuất "☰ Trang chính" (nếu giữ chữ Menu thì "☰ Menu").
  Test C3 chỉ đòi một nhãn, không đòi nhãn nào.
- **Q-C3** Chữ thay "forward"/"text": đề xuất "chuyển tiếp từ Kênh ..." và "Em nhận bài rồi! Đang đợi ảnh...".
- **Q-D1** Câu từ chối tin tuyển dụng và có tính strike không. Đề xuất: "Tin này em thấy là tin tuyển
  dụng, nên chưa thể nhận 😅", không tính strike.
- **Q-D2** Không tái hiện được "(đã chọn 1/5)" thiếu ở lần đầu. Khanh thấy ở màn/máy nào? Kèm: màn
  chọn từ "1. Gửi cho khách" chỉ hiện 1 căn — có muốn hiện cả 3 căn tìm được không?
