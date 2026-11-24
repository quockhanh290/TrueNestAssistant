# UX-BROKER-REST — 10 mục còn lại của bản rà luồng bot môi giới (24/11/2026)

Nguồn: `.coord/btnlock/flow-review.md` (+ `flow-review-part2.md` cho câu SAU đầy đủ), worktree btnlock-b7bb49.
Nền: main `01afd585`. Test chấp nhận: `tests/acceptance/ux_broker_rest/` (luật R21: Codex KHÔNG sửa test).
Codex đọc `D:\TrueNest\codex_rules.md` trước.

Không làm ở đây: mục 1, 3, 5, 6, 7, 13 (phiên ux-broker-flow); 2, 9, 10, 11, 15 + hàm khoá nút chung (BTNLOCK lượt 2).
Không sửa `feat_bridge.py`, `db/bridge.py`.

## Hai đợt giao Codex
- **Đợt 1** (không xung đột tệp): mục 4, 8a (xoá `client:broadcast` + bước xem trước của `client:xpost`), 16, 17, 18, 19, 20, 21, 22b (đóng yêu cầu liên MG).
  Tệp: `broker_clients/feat_match.py`, `reminders/feat_remind_viewings.py`, `broker_clients/feat_sendclient.py` (chỉ `s2c_sent`),
  `core/utils.py` (chỉ dòng "Đúng hết chưa"), `bot.py` (chỉ route `client:broadcast`, `client:xpostok`, `mreq:closeyes`, `noop:`).
- **Đợt 2** (sau khi điều phối báo ux-broker-flow đã gộp lượt A/B): mục 8b (nút đăng liên MG ở màn có tin khớp,
  `feat_clients._match_hits_content`), 12, 14, 22a (huỷ lịch xem). Tệp: `feat_viewings.py`, `feat_deals.py`, `feat_clients.py`, `db/xbroker.py` (`entry_state`),
  `db/send_rules.py` (chỉ chỗ gọi `entry_state`), `webapp/static/v3/pages-matches.js`, `webapp/static/v3/pages-clients.js`.

Quy ước dưới đây: `{pn}` = xưng hô MG (`get_pronoun`), `{Pn}` = viết hoa chữ đầu. Chữ trong ngoặc kép là câu chính xác
(test so từng chữ sau khi bỏ thẻ HTML).

## Mục 4 — danh sách phản hồi liên MG không bị biến thành một dòng
Màn danh sách phản hồi = tin do `_responses_text_kb` dựng (`mresp:view:<rid>`, tin tổng phản hồi).
1. Bấm `🤝 Kết nối (Môi giới N)` (`mresp:connect:<rid>:<mg>`) lần đầu: vẫn gửi lời mời như cũ, nhưng tin danh sách
   **giữ nguyên chữ và các nút của MG khác**; nút Kết nối của MG vừa bấm đổi nhãn thành **"⏳ Đã gửi lời mời"**.
   - Luật nằm trong `_responses_text_kb`: phản hồi nào `requester_consent = 1` mà chưa lộ liên hệ thì nút Kết nối mang nhãn
     "⏳ Đã gửi lời mời" (mở lại `mresp:view` cũng thấy). Callback giữ `mresp:connect:...`.
   - Bấm lại nút đó: chỉ `q.answer(..., show_alert=True)` "{Pn} đã gửi rồi, đang chờ bên kia phản hồi ạ.";
     **không** sửa tin danh sách, không gửi gì cho MG kia (giữ đảm bảo P3 của BTNLOCK lượt 1).
2. Bấm `💬 Nhắn tin (Môi giới N)` (`mresp:msg:...`): câu hỏi "… muốn nhắn gì tới …" gửi thành **tin mới**
   (reply/send), không sửa tin danh sách. `❌ Hủy` (`mresp:cancel`) chỉ sửa tin hỏi đó.
3. Màn "Yêu cầu đang mở" (`menu:match` → `_all_requests_overview`, và `client:reqs:<cid>`): mỗi yêu cầu có thêm nút
   **"👀 Xem phản hồi"** (có thể đánh số "N. 👀 Xem phản hồi"), callback `mresp:view:<rid>`, cùng hàng với nút Đóng.
   Vẫn ≤ 6 nút (`cap_rows` như cũ).

## Mục 8 — bỏ `client:broadcast`, đăng liên MG có bước xem trước
8a (đợt 1):
- Xoá `feat_match.match_broadcast_send` và route `client:broadcast:` trong `bot.py`. Nút cũ còn trong chat mà bấm vào thì
  không đăng gì (không tạo `match_requests`, không gửi tin vào nhóm). Giữ `_broadcast_text` (dùng khi đóng yêu cầu/outbox).
- Sửa/xoá các test cũ gọi `client:broadcast` (việc của gác cổng, không phải Codex): `tests/acceptance/xbcommit`,
  `planrules`, `matchfix_b2/test_mf2_reasons.py`, `groupe/test_ge_s7_no_match_next_steps.py`,
  `tests/test_client_flow_fixes.py`, `tests/test_xbroker_one_source.py`, `scripts/e2e/scenarios/x.py`, `z.py`.
- `client:xpost:<cid>` **không đăng ngay**; sửa tin thành màn xem trước:
  ```
  📣 Đăng tìm liên môi giới cho <b>{tên khách}</b>?
  Em sẽ gửi nhu cầu này tới các môi giới có căn khớp:
  💰 {db.match.request_summary_line({"client_id": cid})}
  Chỉ hiện nhu cầu, không lộ tên và SĐT khách.
  ```
  Nút: `[📣 Đăng tìm]` = `client:xpostok:<cid>`, `[⬅️ Quay lại]` = `client:<cid>:0:a:a`.
- `client:xpostok:<cid>`: gọi `db.post_xbroker_request(uid, cid, "bot")` (một hàm với mini app), chữ `xpost_message` như cũ.
  Thành công: câu loại G của BTNLOCK lượt 2 (đặc tả `docs/specs/btnlock-r2-2026-11-24.md`, nhánh btnlock d8c74bc3):
  tin giữ chữ `xpost_message`, bàn phím chỉ còn **một** nút `✓ Đã gửi HH:MM` (giờ Việt Nam lúc đăng, callback `noop:done`
  tới khi hàm khoá chung gộp). Từ chối (thiếu tiêu chí, đã có yêu cầu mở...) thì không có `✓`, giữ chữ từ chối như cũ.
  Bấm lại lần hai: không tạo yêu cầu thứ hai, không gửi tin cho MG nào lần hai.
  (Sửa 24/11 theo điều phối: BTNLOCK đăng ký nhầm `client:xpost`; câu gửi thật giờ là `client:xpostok`.)
8b (đợt 2): màn có tin khớp của gói tự khớp (`_match_hits_content`) có nút `📣 Đăng tìm liên môi giới` (`client:xpost:<cid>`)
như màn không khớp, nằm trước nút điều hướng cuối, vẫn ≤ 6 nút. Màn chọn tay của gói Free giữ nguyên
(`test_xb2_r1.py:366` vẫn đúng).
Thứ tự nhường chỗ khi quá 6 nút (gác cổng 24/11, đo từ `tests/test_match_parity.py::test_1`): bot vẫn hiện đủ **3** nút gửi đầu
(luật BTN6 cũ) + `Xem thêm` (mở app) + `📣 Đăng tìm liên môi giới` + `👀 Xem khách`; nút `☰ Trang chính` nhường chỗ trước,
giống nhánh chia trang đã làm. Không được bớt nút gửi để chừa chỗ cho nút liên MG.
8b phía mini app (đợt 2, điều phối 24/11: bot = web, luật trong hàm chung): `db/xbroker.entry_state` và chỗ gọi trong
`db/send_rules.send_listing_options` trả `{"open_request_id": id hoặc None}` cho **mọi** khách còn mở, có hay không có
căn khớp (hiện chỉ trả khi `empty_state` là `no_match`/`no_sendable`). Khách đã huỷ vẫn `None`. `entry_for_client` tự theo.
Test: `test_ubr_wave2.py::test_i8b_web_entry_matches_the_bot_when_a_listing_fits`; hai assert cũ đổi theo luật mới
(`test_xb2_r1.py::test_the_web_entrance_shows_only_when_the_client_has_no_matching_stock`,
`test_xb2_r2a.py::test_detail_flag_present_only_when_no_matching_stock`).
Giao diện v3 (điều phối 24/11: làm luôn ở đợt 2, cùng một commit với máy chủ; chỉ hai tệp
`webapp/static/v3/pages-matches.js`, `webapp/static/v3/pages-clients.js`, không đụng tệp v3 khác):
- Căn hợp: hiện nút `[data-xpost]` "Đăng tìm liên môi giới" (hoặc "Đang tìm liên môi giới · Xem đề xuất" khi có yêu cầu mở)
  mỗi khi máy chủ trả `d.xbroker`, kể cả khi có căn khớp. Có căn khớp: đặt dưới danh sách căn hợp, kèm câu nhỏ
  "Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách."; không có căn khớp: giữ như cũ trong trạng thái rỗng.
- Chi tiết khách: bỏ câu cứng "Chưa có căn khớp." cạnh nút; giữ câu "Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.".
- Cổng: không mã hex ngoài tokens.css; không `fetch`/`window.Telegram`/`location` ngoài lớp bọc; không nút đáy mới.
Test: `tests/acceptance/ux_broker_rest/test_ubr_v3_8b.py` (2 đỏ + 2 gác). Ảnh 390px: chạy test đó với
`UBR_SHOTS_DIR` (4 ảnh: Căn hợp có/không căn khớp, chi tiết khách có/không căn khớp).
- `client:xpostok:` phải được route trước nhánh bắt-mọi `client:<id>:...` của `bot.py` (hiện trả "Khách này không còn nữa.").

Kiểu nút lối vào liên MG (Khanh quyết 24/11 qua popup): khách **có** căn khớp (Căn hợp + chi tiết khách) → nút viền nhẹ `tn-btn tn-btn--line tn-btn--wide` (nền trong suốt, viền 1px `--b-line`, chữ màu nhấn qua token), để "Gửi căn" là nút nổi duy nhất; **không** có căn khớp → giữ cam đặc `tn-btn tn-btn--wide`. Lớp `.tn-btn--line` thêm vào `webapp/static/v3/v3.css`, màu chỉ qua token. Test: `test_ubr_v3_8b.py` (`_assert_outline` / `_assert_solid`).

## Mục 12 — đặt lịch từ căn 4 chạm, tin kết quả có giờ + nút (đợt 2)
- `vw:lc:<lid>` (từ căn) đặt `single_listing=True`: chọn khách → ngày → giờ → **lưu luôn** qua `_save_scheduling`
  (không dựng lại màn chọn căn, không màn Xác nhận). Đếm: Đặt lịch, khách, ngày, giờ = 4 chạm.
- Tin kết quả của `_save_scheduling` (cả từ khách lẫn từ căn) và của `vw_confirm`:
  - có căn: "Đã đặt lịch xem ✓ {Thứ} {HH:MM}, {tên khách}, căn {listing_rules.listing_display_name(căn đầu)}"
    (nhiều căn: "…, {n} căn"); không căn: "Đã đặt lịch xem ✓ {Thứ} {HH:MM}, {tên khách}".
    `{Thứ}` = `VN_WD_FULL` ("Thứ 2" … "Thứ 7", "Chủ nhật"). Cảnh báo trùng giờ vẫn nối dòng sau như cũ.
  - Nút hàng 1: `[🕙 Đổi giờ]` = `vw:del:rs:<vid>`, `[❌ Hủy lịch]` = `vw:del:<vid>`; hàng 2 `[☰ Trang chính]`.

## Mục 14 — lưu deal: một tin + tin phí riêng (đợt 2)
Sau khi gõ hoa hồng và `record_deal` thành công, thay hai tin "Đã lưu deal ✓ …" + "Đã chuyển căn sang Đã cho thuê." bằng **một**:
"Đã lưu deal {tên khách}: hoa hồng {fmt_price(val)} 🎉" + (nếu `listing_rented`) " Căn {listing_display_name} đã chuyển sang Đã cho thuê."
Nút menu như cũ. Tin hướng dẫn phí (`payment_instructions_text`) giữ riêng, chỉ khi `fee_is_shown_for_deal`.

## Mục 16 — tin nhắc sau xem: 2 hàng 2 nút
`feat_remind_viewings._feedback_markup(vid)`: hàng 1 `[✅ Đã xem][👍 Khách thích]`, hàng 2 `[🚫 Không đến][❌ Hủy lịch]`,
hàng 3 nút tắt nhắc. Callback giữ nguyên (`vw:seen:`, `vw:liked:`, `vw:noshow:`, `vw:cancelrem:`). Mọi nhãn ≤
`ROW_LABEL_LIMIT[số nút trong hàng]`.

## Mục 17 — lời mời kết nối (gửi MG kia)
"🤝 Môi giới đang tìm căn [{tóm tắt yêu cầu}] muốn kết nối trực tiếp với {pn}. Liên hệ chỉ hiện khi cả hai bên đồng ý. {Pn} đồng ý không ạ?"
(`{pn}` của MG nhận; tóm tắt escape HTML, cắt 80 ký tự như cũ; dấu ngoặc vuông là chữ thật.) Nút giữ nguyên.

## Mục 18 — câu báo từ chối (gửi MG yêu cầu)
"Môi giới bên kia chưa muốn kết nối lúc này ạ."

## Mục 19 — sau khi gửi căn cho khách (`s2c_sent`)
"Em đã ghi gửi {n} căn cho <b>{tên khách}</b> ✓. Khi {client_pronoun(khách)} ấy trả lời, {pn} bấm [Khách đã chọn căn]. Em sẽ nhắc lại sau 2 ngày."
(`db.send_message.client_pronoun`: chị/anh/anh/chị.) Dòng link và dòng nhắc địa chỉ nối sau như cũ.
Nút `📝 Cập nhật ngay` đổi nhãn thành **"Khách đã chọn căn"**, callback giữ `send2client:followup:<cid>`; giữ `☰ Trang chính`.
(Câu "nhắc lại sau 2 ngày" có cơ sở: `reminders/feat_remind_backlog.py` nhóm "choice", `clients_awaiting_choice` 2 ngày.)

## Mục 20 — thẻ tóm tắt cho biết gõ được để chữa
Nhánh có giá của `core/utils` (thẻ xác nhận tin): "Đúng hết chưa {pn}? Chỗ nào chưa đúng {pn} gõ lại luôn (vd: 2PN, giá 13tr)."
Chỉ đổi dòng này (BTNLOCK lượt 2 đang sửa phần nút cùng hàm).

## Mục 21 — hướng dẫn không nhắc nút không có thật
`_all_requests_overview` khi chưa có yêu cầu: bỏ "📢 Nhờ broker khác tìm" và "lên nhóm môi giới"; câu mới:
"{Pn} chưa có yêu cầu nào đang mở.\nMở 👥 Khách hàng → chọn khách → 🏠 Gợi ý tin → 📣 Đăng tìm liên môi giới để nhờ môi giới khác tìm căn nhé."
(tiêu đề "🤝 Liên kết broker" giữ). Mọi nút được nhắc phải có thật: "🏠 Gợi ý tin" ở thẻ khách, "📣 Đăng tìm liên môi giới" ở màn gợi ý.

## Mục 22 — hỏi lại Có/Không trước việc không đảo được, rồi khoá nút
Câu loại K của BTNLOCK lượt 2: bàn phím khoá **thay hẳn** bàn phím của handler, nên sau khi làm, tin chỉ còn **đúng một**
nút `✓ …` (không có nút điều hướng). Khoá tạm (chưa có hàm chung trên main): nút đó mang callback `noop:done`
(bot trả `q.answer("Đã xong rồi ạ.")`, không làm gì). Khi BTNLOCK lượt 2 gộp, đăng ký câu vào bảng của hàm chung
(`mreq:closeyes`, `vw:del:ok`, `vw:cancelrem:y` loại K nhãn `✓ Đã đóng`/`✓ Đã hủy`; `client:xpostok` loại G).
Test kiểm theo hành vi (nhãn nút, bấm lại không làm gì), không theo callback hay tên bảng.
22b (đợt 1) — đóng yêu cầu liên MG:
- `mreq:close:<rid>` chỉ hỏi: n = số MG đã phản hồi. n > 0: "Đóng yêu cầu này? Có {n} môi giới đã đề xuất, em sẽ báo họ."; n = 0: "Đóng yêu cầu này?".
  Nút `[Đóng]` = `mreq:closeyes:<rid>`, `[Giữ lại]` = `client:reqs:<cid>` (khách còn) hoặc `menu:match`. Chưa đóng, chưa báo ai.
- `mreq:closeyes:<rid>`: làm đúng việc cũ của `match_request_close` (đóng, báo MG đã đề xuất, sửa tin nhóm);
  tin: "Em đã đóng yêu cầu rồi nhé ✓" + chỉ một nút `[✓ Đã đóng]`.
  Bấm lại: không báo MG lần hai, không sửa tin nhóm lần hai.
- Nút "🔁 Đóng và mở yêu cầu mới" của outbox (callback `mreq:close:`) cũng đi qua bước hỏi.
22a (đợt 2) — huỷ lịch xem (`vw:del:<vid>` ở tin lưu lịch, danh sách lịch, thẻ lịch):
- chỉ hỏi: "Hủy lịch xem {tên khách} {HH:MM} {thứ viết thường}?" (vd "Hủy lịch xem chị Lan 14:00 thứ 7?", CN: "chủ nhật").
  Nút `[Hủy lịch]` = `vw:del:ok:<vid>`, `[Giữ lại]` = `vw:card:<vid>`. Lịch vẫn mở.
- `vw:del:ok:<vid>`: `write_core.close_viewing(uid, vid, "cancelled")`; tin "Đã hủy lịch xem ạ." + chỉ một nút `[✓ Đã hủy]`.
  Bấm lại: không ghi gì thêm, không hiện lại "Đã hủy lịch xem ạ.".
- `vw:cancelrem:y:<vid>` (tin nhắc, đã có câu hỏi) cũng khoá bằng `[✓ Đã hủy]` sau khi huỷ.

## Tên căn trong câu chữ
`listing_rules.listing_display_name(parsed)` — hàm tên căn dùng chung (LISTNAME), ra dạng "2PN · Sơn Trà"; câu SAU của bản rà
viết "2PN An Thượng" chỉ là ví dụ. Tên khách in đúng như đã lưu ("chị Lan").

## Test đỏ trên main 01afd585 (đo 24/11)
- Đợt 1 `test_ubr_wave1.py`: 17 đỏ đúng lý do, 1 GUARD xanh (`test_i21_named_buttons_exist`).
- Đợt 2 `test_ubr_wave2.py`: 7 đỏ đúng lý do, 1 GUARD xanh (`test_i22a_keep_leaves_the_viewing_open`).
- Test cũ gác cổng chuyển sang `client:xpostok` (đỏ tới khi có route): 8 ca `test_xb2_r1.py`
  (`test_bot_and_web_call_the_same_function_with_the_same_outcome[*]` ×6, `test_xpost_refusal_text_is_the_same_sentence_on_bot_and_web`,
  `test_the_bot_entrance_sends_the_same_dms`) + `test_mf2_reasons.py::test_no_criteria_client_broadcast_blocked_before_posting`.
- Đã xoá/sửa vì `client:broadcast` bị xoá: `tests/acceptance/xbcommit/test_xbcommit.py` (xoá), `planrules` (b4, b5, f8 bỏ dòng;
  e2, k4b xoá), `groupe/test_ge_s7` (xpost thay broadcast), `tests/test_client_flow_fixes.py` (bỏ một callback),
  `tests/test_xbroker_one_source.py` (đọc `request_summary_line` thay vì gọi handler đã xoá).
- Chưa sửa (ngoài pytest, việc sau): `scripts/e2e/scenarios/x.py` kịch bản X1 đăng nhóm.

## Cổng kiểm
- Test lượt: `python -m pytest tests/acceptance/ux_broker_rest -q` xanh (đợt 1: các test đánh dấu `wave1`).
- Tầng nhanh: 1182 passed, 5 skipped (mức nền) — không giảm.
- Test cũ của `client:broadcast` đã được gác cổng sửa/xoá trong commit đặc tả.
- 2 đột biến (gác cổng chạy): gỡ bước hỏi lại của `mreq:close` (22b) và gỡ nhãn "⏳ Đã gửi lời mời" (4) → đúng test tương ứng đỏ.

## Việc lượt sau (điều phối ghi 24/11, sau hash 880e22cf)
1. **Nhãn khoá K theo tiền tố.** `CHOICE_LOCK_REGISTRY` (bot.py) đang in chung một nhãn "✓ Đã xoá" cho mọi khoá K. Cần cho mỗi tiền tố một nhãn riêng, rồi đăng ký ba khoá `mreq:closeyes` ("✓ Đã đóng"), `vw:del:ok` và `vw:cancelrem:y` ("✓ Đã hủy") vào bảng. Sau đó bỏ cách tự khoá bằng nút `noop:done`. Các test i22a phải giữ xanh.
2. **Xoá nhánh `noop:done` chết** trong `_dispatch_callback` của bot.py (khoảng dòng 2004). Nhánh này không bao giờ chạy tới, vì BTNLOCK đã bắt `noop:done` từ trước đó và trả "Đã xử lý rồi".
3. **Test e2e X1 còn gọi `client:broadcast`.** Đổi sang lối vào liên môi giới mới (`client:xpost…`) hoặc bỏ bước đó.
