# S2CFAST — đặc tả (vòng 0, Opus, 11/11/2026)

Luồng môi giới "gửi căn cho khách" trên bot (`feat_sendclient.py`, nút `send2client:*`, chia việc ở
`bot.py:1723-1755`). Chủ dự án Khanh duyệt 11/11 bằng popup bốn việc: (1) mỗi lần bấm trả lời đúng một
lần, (2) tăng tốc không đổi luồng, (3) bớt một chạm chọn ngôn ngữ, (4) mốc đo mới trong
`scripts/dev/concur_load.py`.

Nhánh `s2cfast`, gốc `main deb167a`. Test chấp nhận: `tests/acceptance/s2cfast/` (luật R21: không sửa,
không đổi tên, không skip/xfail). Người code sửa **mã sản phẩm** cho test xanh.

Không đụng (phiên khách thuê): `webapp/share.py`, route `/s/`, `pages-me|offers|schedule|debrief|contacts|kept.js`,
`renter_*`. Không ghi `broker_bot.db`; test chỉ chạy dưới pytest (`PYTHONUTF8=1`).

---

## 0. Quyết định liên quan (R10)

| Quyết định | Nội dung | Test giữ nó |
|---|---|---|
| Khanh 11/11 (popup) | 4 việc ở trên | cả thư mục `s2cfast` |
| Bot = mini app 18/10 (`feedback-bot-web-parity`) | luật chung một hàm, có test bot = web | `test_s2cfast_parity.py` |
| TPLEN 08/11 | không có khách → vi; mẫu theo ngôn ngữ khách | `test_default_first_send_has_no_language_picker[None-vi]` |
| MULTI 23/10 | ba mẫu chào/ngắn/nhắc xem nhà, một hàm chọn căn chung | `test_once_every_tap_of_a_full_walk` (đi qua Đổi mẫu → Mẫu ngắn) |
| SENDLINK 21/10 | căn bị xoá trước khi soạn → mở lại màn chọn, không trang `/s/` nào chứa nó; khách đã huỷ → câu từ chối, không tạo trang | `test_default_listing_deleted_before_done_*`, `test_default_cancelled_client_before_done_*` |
| COPYLINK 08/11 | Free không giới hạn gửi | không đổi (không đụng `send_refusal`) |
| **GROUPD Q1 đáp án A (cũ)** | "khách chưa biết ngôn ngữ: hỏi một lần rồi nhớ" | **bị thay** bởi quyết định 11/11 mục 3 — xem mục 6 |

---

## 1. Mỗi lần bấm được trả lời đúng một lần

### 1.1 Telegram làm gì
Mỗi lần bấm nút inline sinh một `callback_query` có `id` riêng. Bot phải gọi `answerCallbackQuery` cho id đó
**một lần**. Lần thứ hai cho cùng id: Telegram trả `400 Bad Request: query is too old and response timeout
expired or query id is invalid` → python-telegram-bot ném `telegram.error.BadRequest`. Ngoài ra Telegram
cũng có thể từ chối ngay lần đầu nếu lần bấm đã chờ quá lâu trong hàng đợi.

### 1.2 Các chỗ trả lời hai lần trên main (đã đọc code, đã đo bằng test)
| Nút | Dòng | Chuyện xảy ra |
|---|---|---|
| Xong (`done`) khi khách đã lưu ngôn ngữ | `feat_sendclient.py:390` rồi `:429` (`s2c_done` gọi `s2c_lang`) | lần 2 ném lỗi → **không hiện tin đã soạn**, môi giới thấy câu lỗi chung |
| Xong khi chưa tích căn nào / phiên hết hạn | `:390` rồi `:394` (`show_alert`) | lần 2 ném lỗi → **cảnh báo "tích ít nhất 1 căn" không bao giờ hiện** |
| Tích căn khi đã đủ 5 | `:347` rồi `:368` (`show_alert`) | cảnh báo "tối đa 5 căn" không hiện |
| Tích căn không nằm trong danh sách | `:347` rồi `:360` (`show_alert`) | cảnh báo không hiện |

Đo trên main bằng `test_s2cfast_bot.py` (bot giả = Telegram thật, lần hai ném `BadRequest`): 7/7 test
`test_once_*`/`test_first_answer_*` đỏ, lỗi đúng là `BadRequest('Query is too old ...')` ở nút Xong / tích căn.

### 1.3 Yêu cầu
1. Trên **mọi nhánh** của luồng gửi khách (`start`, `page`, `toggle`, `done`, `lang` kể cả `lang:pick`,
   `tplmenu`, `backtpl`, `tpl`, `copy`, `sent`, `followup`, `chose`, `nochoice` và mọi nhánh lỗi/cảnh báo/
   hết phiên/không phải khách của mình): mỗi lần bấm gọi `answer` **đúng một lần**.
2. Nhánh cảnh báo `show_alert=True`: lần trả lời duy nhất **chính là** cảnh báo (có chữ). Nghĩa là quyết định
   nhánh cảnh báo phải xảy ra **trước** khi trả lời. Các kiểm tra này đều đọc `ctx.user_data` trong bộ nhớ
   (`selected`, `cands`, `max_listings()`), làm được trước khi trả lời.
3. Lỗi của chính lệnh trả lời (`telegram.error.TelegramError`, gồm `BadRequest` "too old") **không được
   chặn** việc đổi màn: ghi log mức info/warning rồi đi tiếp. (`test_first_answer_error_does_not_stop_the_screen`)
4. `s2c_done` không được gọi lại một handler tự trả lời (`s2c_lang`). Tách phần soạn tin thành hàm nội bộ
   không trả lời (ví dụ `_compose(q, ctx, uid, c, lang)`), cả `s2c_done` và `s2c_lang` gọi nó.

Gợi ý cách làm (không bắt buộc): một helper trong `feat_sendclient.py`, ví dụ `async def _ack(q, text=None,
alert=False)` đánh dấu đã trả lời trên chính đối tượng query, bỏ qua nếu đã trả lời, nuốt `TelegramError`.
Luật R24: helper này là lớp vỏ Telegram, không có luật nghiệp vụ.

---

## 2. Tăng tốc không đổi luồng

### 2.1 Trả lời nút chạy song song với sửa tin
Trên main mỗi handler `await q.answer()` (một vòng mạng ~0,15 s ở bộ đo) **rồi** mới làm việc và
`edit_message_text`. Yêu cầu: với lần bấm không phải cảnh báo, lệnh trả lời và lệnh sửa tin **cùng bay**:
lệnh sửa tin bắt đầu trước khi lệnh trả lời xong (ví dụ tạo task trả lời ngay sau các kiểm tra cảnh báo,
làm việc + sửa tin, rồi `await` task ở cuối trong `finally`). Task trả lời phải luôn được chờ xong (không để
task mồ côi), lỗi của nó xử lý như 1.3.3.
Test: `test_answer_runs_alongside_edit[start|toggle|done|sent]` (trả lời giả mất 0,2 s; kiểm lần sửa tin
bắt đầu trước khi lần trả lời kết thúc).

### 2.2 Vào khoá theo người trước khi giữ chỗ xử lý chung
Đo đọc code: `telegram/ext/_baseupdateprocessor.py:152` (PTB 21.6) `process_update` giữ một trong
`max_concurrent_updates` (32) chỗ **rồi** mới gọi `do_process_update`, nơi `concurrency.py:50-56` chờ khoá của
người đó. Nên các lần bấm của **một** người đang xếp hàng chờ khoá của chính họ vẫn chiếm chỗ; đủ nhiều thì
người khác phải chờ. Test `test_waiting_taps_of_one_person_do_not_take_another_persons_slot` (cap 4, người A
6 lần bấm chặn, người B 1 lần bấm): main đỏ — B không chạy được.

Yêu cầu (`concurrency.py`):
1. Thứ tự: khoá theo người → chỗ xử lý (giới hạn số update **đang chạy**) → chạy.
2. Giữ: giới hạn số update chạy cùng lúc = tham số khởi tạo (mặc định `MAX_CONCURRENT_UPDATES = 32`),
   `proc.max_concurrent_updates == 32`; thứ tự mỗi người; 0 mất update; `_locks`/`_waiting` rỗng khi rảnh.
3. `process_update` của lớp gốc có `@final` (chỉ là gợi ý kiểu, không chặn lúc chạy). Cho phép ghi đè
   `process_update` trong `PerUserUpdateProcessor` (ghi lý do trong docstring + commit), hoặc cách khác
   tương đương, miễn qua được các test dưới.
4. Phải xanh: `tests/test_concurrency.py`, `tests/acceptance/concfix/`, `test_s2cfast_concurrency.py`.

---

## 3. Bớt một chạm: lần gửi đầu không hiện màn chọn ngôn ngữ

### 3.1 Hành vi mới
Bấm **"✅ Xong, tạo tin nhắn"** → soạn tin ngay, không qua màn "Chọn ngôn ngữ tin nhắn":
- ngôn ngữ = ngôn ngữ đã lưu của khách (`clients.language` ∈ vi/en/ko/zh/ru);
- chưa có (hoặc giá trị lạ) → **tiếng Việt**.

Đếm chạm từ thẻ khách tới "Đã lưu": Gửi tin (1) → tích căn (2, 3 nếu 2 căn) → Xong (4) → Đã gửi cho khách (5).
Trên main là 6 với khách chưa có ngôn ngữ. (`test_default_tap_count_from_client_card_to_saved_is_five`)

### 3.2 Đổi ngôn ngữ
Tin đã soạn giữ đúng **một** nút có chữ "ngôn ngữ" (hiện là "🌐 Đổi ngôn ngữ" → `send2client:lang:pick`,
`feat_sendclient.py:488-489`). Bấm → màn chọn 5 ngôn ngữ → bấm một ngôn ngữ → soạn lại theo ngôn ngữ đó,
trang `/s/` đổi ngôn ngữ theo (đã có: `prepare_send` dùng lại token và `set_share_page_lang`).
Nút cũ `send2client:lang:<mã>` trên tin cũ vẫn chạy.

### 3.3 Một hàm dùng chung (bot = mini app)
Mini app đã không có bước chọn ngôn ngữ: màn Xem lại (`pages-more.js:130`) gửi `lang = null`, máy chủ chọn
mặc định ở `db/send_rules.py:117-118 _effective_send_language` = ngôn ngữ đã lưu hoặc vi.
Yêu cầu:
1. Thêm hàm công khai `db/send_rules.default_send_language(client) -> str` (ngôn ngữ đã lưu hợp lệ hoặc
   `"vi"`); `_effective_send_language` gọi nó qua tên toàn cục của module (để thay một chỗ là cả hai phía
   theo).
2. Bot ở nút Xong lấy ngôn ngữ qua **chính hàm này** (`send_rules.default_send_language(c)`) hoặc gọi
   `prepare_send(..., lang=None)` rồi đọc `result["lang"]` — không tự viết `or "vi"` riêng.
3. Test đối chiếu: `test_bot_first_send_language_equals_web_review_default[None|vi|en|ko|zh|ru]`
   (bot qua `bot.on_callback`, web qua `POST /api/send/preview`) và
   `test_both_sides_follow_the_one_shared_default_function` (thay hàm chung thành "zh" → cả hai phía ra zh).

### 3.4 Các luật cũ dời sang nút Xong
Trên main, các kiểm tra của `prepare_send` (căn bị xoá/đã thuê bị bỏ → mở lại màn chọn; khách đã huỷ → câu
từ chối; không tạo trang) chạy ở bước bấm ngôn ngữ. Nay chúng chạy ở nút Xong, giữ nguyên kết quả.
(`test_default_listing_deleted_before_done_reopens_the_picker_without_it`,
`test_default_cancelled_client_before_done_gets_refusal_and_no_page`)

### 3.5 Không đổi
Gửi nhiều căn (đủ tên các căn trong tin, `sent_listings` ghi đủ); khách tiếng Anh nhận tin "Hi ..." và trang
`/s/` en; chọn 0 căn bấm Xong → cảnh báo, không soạn, không tạo trang; đổi ngôn ngữ ghi ngôn ngữ mới vào
khách (thời điểm ghi: lúc "Đã gửi", mục 8.5); môi giới khác bấm Xong không dùng được phiên người
khác. (các test `test_guard_*`)

---

## 4. Mốc đo mới trong `scripts/dev/concur_load.py` (Sonnet code)

### 4.1 Hàm thuần (có test chấp nhận)
Tạo `scripts/dev/concur_taps.py`, không import bot/db/telegram, không argparse lúc import:
- `pct(xs, p)` — y luật `concur_load.pct` (thứ hạng gần nhất `round(p/100*(n-1))`, làm tròn 3, rỗng → None).
  `concur_load.py` dùng lại hàm này (bỏ bản riêng hoặc import).
- `pair_taps(tap_times, screen_times) -> list[float|None]` — theo từng người: mỗi lần bấm (theo thứ tự) nhận
  lần đổi màn **sớm nhất chưa bị lần bấm trước nhận** có thời điểm ≥ lúc bấm; không có → None (mất).
- `tap_summary(latencies, limit=2.0) -> dict` với khoá `n, lost, p50, p95, max, limit, PASS`;
  `PASS = có dữ liệu và lost == 0 và p95 <= limit` (≤, gồm bằng).
- `net_chain(t_done, pauses) -> float|None` = `t_done - sum(pauses)`; `t_done` None → None.
Test: `test_s2cfast_tapstats.py` (9 test).

### 4.2 Kịch bản S4 theo luồng 5 chạm mới
`person()` bước S4: `start` → chờ nút toggle → nghỉ → `toggle` ×2 (mỗi lần nghỉ trước) → nghỉ → `done` →
chờ nút `send2client:sent` → nghỉ → `sent` → chờ tin. **Bỏ** nhánh bấm `send2client:lang:vi`
(`concur_load.py:336-338`). Nếu sau Xong thấy nút `send2client:lang:<mã>` mà không thấy `sent` thì ghi
`lang_picker_seen += 1` (phải bằng 0) và coi bước đó mất.
Mỗi lần nghỉ ghi **thời gian thật đã nghỉ** vào `REC[(uid,"S4_sendclient")]["pauses"]` (không ghi cứng 0,4).

### 4.3 Số liệu mỗi lần bấm
- Ghi `REC[...]["taps"] = [(t_bấm, hành_động)]` với hành động ∈ start/toggle/done/sent, `t_bấm = now()`
  ngay trước `put_cb`.
- "Màn đổi" = tin của người đó có `method` ∈ {`editMessageText`, `sendMessage`}, không phải tin định kỳ
  (`_noise`), thời điểm ≥ lần bấm S4 đầu tiên. Ghép bằng `pair_taps`.
- (Thông tin, không phải cổng) ghi thêm thời điểm `answerCallbackQuery` trong `FakeReq` (hiện rơi vào
  nhánh `else`, không ghi) để báo "báo nhận nút" p95.

### 4.4 Đầu ra JSON
- `out["s4_taps"] = tap_summary(mọi độ trễ S4, 2.0)` + `out["s4_taps"]["by_action"] = {start|toggle|done|sent: tap_summary(...)}`.
- `out["steps"]["S4_sendclient"]` thêm `done_net_p50`, `done_net_p95`, `done_net_max` (từ `net_chain`) và
  `pause_sum_p50`.
- `out["lang_picker_seen"]`.
- `out["PASS_TAP"] = out["s4_taps"]["PASS"] and lang_picker_seen == 0`. **Cổng cũ `out["PASS"]` giữ nguyên
  công thức** (`concur_load.py:470-472`).
- Bảng `--all` thêm cột `tap p95` và `PASS_TAP`; dòng in ra ghi cả chuỗi S4 thô và đã trừ nghỉ.

### 4.5 Số nền (trước khi sửa, máy rảnh, main ce69f42, n=100)
S4 done p95 10,7 s / 12,2 s (đã gồm nghỉ 0,4 × 5 = 2,0 s của kịch bản cũ); handler `cb:send2client` p95
1,8 s / 2,5 s; hàng đợi p95 0,78 s / 1,19 s. Luồng mới có 4 lần nghỉ (1,6 s). Ngưỡng đặt trước: **mỗi lần bấm
p95 ≤ 2 s** ở n=100 máy rảnh, 2 lần chạy; cổng cũ vẫn phải ĐẠT.

---

## 5. Ngoài phạm vi
- Mini app (`pages-more.js`) không đổi: đã đúng luật mặc định.
- Không đổi câu chữ hiện có (nút, chân tin "Tin nhắn đã soạn xong (...)"), trừ khi Khanh quyết ở mục 8.
- Không đổi `send_refusal`; `prepare_send` chỉ đổi hai chỗ: tách `default_send_language` (3.3) và thôi ghi `clients.language` (8.5).

---

## 6. Test cũ bị thay (R2: được phép sửa, chỉ những test này, chỉ phần nêu)
Đã đo bằng bản thử (cây tạm, không commit): 6 test cũ đỏ vì giả định có màn chọn ngôn ngữ sau Xong.
Luật chúng bảo vệ vẫn giữ, chuyển sang luồng mới:

| Test | Sửa thế nào |
|---|---|
| `tests/acceptance/groupd/test_gd_s1_bot_send.py::test_unknown_client_is_asked_once_then_remembered` | GROUPD Q1-A bị thay. Đổi thành: khách chưa có ngôn ngữ → Xong ra tin tiếng Việt; đổi sang en qua nút Đổi ngôn ngữ → lần gửi sau ra "Hi ". |
| `tests/acceptance/groupd/test_gd_s1_bot_send.py::test_control_unknown_client_is_asked_with_five_languages` | Đổi thành: nút Đổi ngôn ngữ trên tin đã soạn mở màn có đủ 5 ngôn ngữ. |
| `tests/test_flows.py::TestClientPipelinePro::test_send_track_schedule` (dòng ~793) | Bỏ assert "Chọn ngôn ngữ" sau Xong; bấm `lang:vi` vẫn được (soạn lại), phần còn lại giữ. |
| `tests/test_flows.py::TestSendClientLanguages::test_lang_picker_flow` (dòng ~986) | Xong ra tin vi; mở màn qua `send2client:lang:pick`, chọn ko → "안녕하세요", rồi en. |
| `tests/acceptance/send_share_link/test_send_share_link_bot.py::test_bot_listing_deleted_before_compose_reopens_the_picker` | Luật dời sang Xong — đã có bản mới `test_default_listing_deleted_before_done_*`. Sửa test cũ: kiểm màn chọn mở lại ngay sau Xong. |
| `tests/acceptance/send_share_link/test_send_share_link_gate_r1.py::test_bot_compose_for_cancelled_client_shows_the_refusal_text` | Luật dời sang Xong — bản mới `test_default_cancelled_client_before_done_*`. Sửa test cũ: huỷ khách trước Xong. |

Các harness khác bấm `done` rồi `lang:<mã>` (multi, clientgender, send_share_link `compose`) vẫn xanh trên
bản thử (bấm ngôn ngữ = soạn lại). Bản thử chạy: concurrency + concfix + groupd + send_share_link + multi +
clientgender + test_flows + test_freesend + test_client_flow_fixes + groupe = 558 xanh, đúng 6 đỏ ở trên.

---

## 7. Luật ↔ test (R19)
| Luật | Test đỏ khi bỏ luật |
|---|---|
| 1.3.1 trả lời một lần (Xong có ngôn ngữ) | `test_once_done_with_stored_language_reaches_composed_message`, `test_once_every_tap_of_a_full_walk` |
| 1.3.2 cảnh báo là lần trả lời duy nhất | `test_once_done_with_nothing_ticked_*`, `test_once_toggle_over_the_limit_*`, `test_once_toggle_of_a_listing_not_offered_*`, `test_once_tap_on_an_old_done_button_after_sending` |
| 1.3.3 lỗi trả lời không chặn màn | `test_first_answer_error_does_not_stop_the_screen` |
| 2.1 song song | `test_answer_runs_alongside_edit[4]` |
| 2.2 khoá trước chỗ | `test_waiting_taps_of_one_person_do_not_take_another_persons_slot`; giữ: `test_guard_cap_*`, `test_guard_order_*`, `test_guard_default_cap_still_32` |
| 3.1/3.2 | `test_default_first_send_has_no_language_picker[4]`, `test_default_change_language_*`, `test_default_tap_count_*` |
| 3.3 | `test_s2cfast_parity.py` (7) |
| 3.4 | `test_default_listing_deleted_*`, `test_default_cancelled_client_*` |
| 3.5 | `test_guard_*` (6 trong bot) |
| 4.1 | `test_s2cfast_tapstats.py` (9) |

Đột biến gợi ý cho cổng: bỏ semaphore ở 2.2 → `test_guard_cap_*` đỏ; bỏ khoá → `test_guard_order_*` đỏ;
đổi `<=` thành `<` trong `tap_summary` → `test_gate_limit_is_inclusive_*` đỏ; ghép theo "gần nhất" thay vì
FIFO → `test_first_in_first_out_*` đỏ.

---

## 8. Quyết định của Khanh (popup 11/11, vòng 0b)

1. **Khách chưa có ngôn ngữ: có ghi "vi".** Giữ luật hiện có (ghi ngôn ngữ đã dùng). Thời điểm ghi theo
   8.5 (lúc gửi, không phải lúc soạn). Test: `test_guard_bot_first_send_saves_vietnamese_when_sent`.
2. **Đổi ngôn ngữ thì lưu vào khách** — lưu ở thời điểm chung 8.5. Test:
   `test_guard_change_language_saves_it_on_the_client` (đã sửa: kiểm sau "Đã gửi"),
   `test_bot_language_change_is_saved_only_when_sent`.
3. **Giữ chữ** "🌐 Đổi ngôn ngữ" và chân "👆 Tin nhắn đã soạn xong (<ngôn ngữ>)". Không thêm "(mặc định)".
4. **THÊM nút quay lại ngay lượt này** trên màn chọn ngôn ngữ mở từ tin đã soạn (`send2client:lang:pick`):
   - đúng một nút không phải `send2client:lang:<mã>` trên màn đó; chữ đề xuất "⬅️ Quay lại tin đã soạn"
     (test không kiểm chữ); callback mới tuỳ người code (ví dụ `send2client:back`), thêm nhánh ở `bot.py`
     chia việc;
   - bấm → hiện lại **đúng** tin đã soạn gần nhất (cùng chữ, cùng bàn phím tin đã soạn), lấy từ
     `ctx.user_data["send2client"]["message"]`/`["lang"]`; **không** gọi `prepare_send`, không tạo trang,
     không đổi ngôn ngữ trang hay khách;
   - phiên hết (đã bấm Đã gửi / hết hạn) → câu "Phiên gửi tin hết hạn..." như các nút khác, trả lời đúng
     một lần, không hiện tin cũ;
   - màn chọn ngôn ngữ cũ ở nhánh Xong không còn (mục 3), nên chỉ màn `lang:pick` cần nút này.
   Test: `test_back_from_the_picker_shows_the_same_composed_message`,
   `test_back_after_a_language_change_returns_to_the_latest_message`,
   `test_back_on_an_old_picker_after_sending_is_answered_once`.
5. **SỬA lệch bot/web lúc ghi ngôn ngữ ngay lượt này — thời điểm chung: lúc ghi nhận đã gửi.**
   - Hiện tại: bot ghi lúc soạn (`prepare_send`, `db/send_rules.py:335-336`, gọi ở nút ngôn ngữ/Xong), web
     ghi lúc gửi (cũng `prepare_send`, nhưng web chỉ gọi nó trong `create_share` ngay trước
     `record_sent_to_client`, `webapp/api.py:1065-1077`; màn Xem lại dùng `preview_send`, không ghi).
   - Chọn **lúc gửi** vì: (a) đó là lúc khách thật sự nhận tin ở ngôn ngữ đó — ghi theo việc đã xảy ra, không
     theo việc môi giới xem thử; (b) web đã đúng như vậy, chỉ bot phải đổi → không đổi hành vi mini app;
     (c) môi giới mở thử tiếng Hàn rồi bỏ không làm hỏng ngôn ngữ của khách; (d) ghi ở cùng hàm đã ghi các
     thứ khác của một lần gửi (danh sách căn đã gửi, trạng thái, lần liên hệ).
   - Cách làm: `prepare_send` **thôi ghi** `clients.language`; hàm chung
     `send_rules.record_sent_to_client(broker_id, client_id, listing_ids, *, source, lang=None)` ghi
     `language=normalize_lang(lang)` khi `lang` có giá trị. Bot `s2c_sent` truyền `s2c["lang"]`; web
     `create_share` (cả đường `/api/share/prepare`, vì nó gọi `create_share`) truyền `result["lang"]`.
     Tệp phải sửa: `db/send_rules.py`, `feat_sendclient.py`, `webapp/api.py`, `bot.py` (nút quay lại).
     Không tệp nào thuộc danh sách cấm.
   - Hệ quả cần biết: môi giới soạn rồi bỏ (không bấm "Đã gửi") thì khách chưa có ngôn ngữ vẫn là chưa có;
     lần sau mặc định vẫn tiếng Việt. Nút "📋 Copy" không tính là gửi.
   - Test: `test_bot_compose_alone_does_not_write_the_language`,
     `test_parity_preview_without_send_writes_nothing_on_either_side`,
     `test_guard_parity_send_in_korean_saves_korean_on_both_sides`,
     `test_both_sides_save_through_the_shared_record_function` (gián điệp gọi xuyên qua hàm thật, kiểm cả bot
     và web truyền `lang="ko"`).

Test cũ dự kiến đỏ thêm vì 8.5 (chưa chạy bản thử cho 0b — người code chạy và báo):
`tests/acceptance/groupd/test_gd_s1_bot_send.py::test_change_language_still_opens_the_picker_and_remembers`
(kiểm `language_of(cid) == "ko"` ngay sau bấm ko, chưa gửi) → sửa: bấm "Đã gửi cho khách" trước khi kiểm.
Mọi test cũ khác đỏ vì 8.5 phải báo cổng trước khi sửa.

---

## 9. Chạy
```
PYTHONUTF8=1 python -m pytest tests/acceptance/s2cfast -q -p no:cacheprovider
PYTHONUTF8=1 python -m pytest tests/test_concurrency.py tests/acceptance/concfix tests/acceptance/groupd \
  tests/acceptance/send_share_link tests/acceptance/multi tests/acceptance/clientgender tests/test_flows.py \
  tests/test_freesend.py tests/test_client_flow_fixes.py tests/acceptance/groupe -q -n 6
```
Vòng 0: 45 test, trên main deb167a 36 đỏ / 9 xanh; bản thử (cây tạm, đã xoá) 45/45 xanh.
Vòng 0b: thêm `test_s2cfast_lang_r0b.py` 9 test (7 đỏ / 2 xanh trên main); sửa
`test_guard_change_language_saves_it_on_the_client` theo 8.5 (vẫn xanh trên main).
Tổng thư mục: 54 test — **43 đỏ / 11 xanh** trên main deb167a.
