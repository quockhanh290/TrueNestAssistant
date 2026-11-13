# Đặc tả họ kịch bản F (luồng trọn) — e2e môi giới

Viết 10/11/2026 trên main 35c8855, theo mục b) của `.coord/testplan/coverage-2026-11-10.md`
(chỗ trống mức Cao số 1, 2, 3, 8). Người viết: Opus (chỉ đọc code). Người code: Sonnet.
Mọi dẫn chứng `tệp:dòng` là của main 35c8855.

Sonnet KHÔNG tự đặt luật nghiệp vụ. Chỗ nào đặc tả này ghi "chưa có quyết định" thì chỉ ghi
hiện trạng (`c.qs(...)`), không `hard`. Chỗ ghi "Nghi lỗi" (mục 9) thì dùng `c.soft(...)`
(ra CẦN XEM), không `hard`, cho tới khi chủ dự án quyết.

---------------------------------------------------------------------------------------------
## 0. Khung chung (bắt buộc)

### 0.1 Đăng ký họ F
- Tệp mới `scripts/e2e/scenarios/f.py`, có `RUNNERS = {"F1": F1, ..., "F6": F6}` và
  `run_one(sim, code)` như `s.py:375-379`.
- `scripts/e2e/runner.py`: thêm `"F"` vào `CODE_FAMILIES` (dòng 12) và `"F":6` vào
  `SCENARIO_COUNTS` (dòng 13). Không sửa họ khác. `lint_checks.py` tự quét `[a-z].py`
  (dòng 13) nên không cần sửa.
- Chạy: `python -m scripts.e2e.runner --scenario F1` (một mã) và `python scripts/e2e/lint_checks.py`.
  Không chạy ngoài runner/pytest, không `import bot` ngoài đường runner (memory "Test không chạy
  ngoài pytest 7/11": import sớm có thể xoá DB thật). DB của runner nằm ở `C:\tmp\e2e_run`
  (`runner.py:6,28-35`).

### 0.2 Kiểu kết quả
- Dùng `Checks` của `r.py:79-107` (`hard` / `soft` / `missing` / `qs` / `finish`), như V và Q.
- Luật lint (`lint_checks.py:100-150`): mỗi `F<n>` có thân riêng, có phép kiểm dữ liệu (không chỉ
  so mã HTTP), không phép kiểm luôn đúng. Hàm phụ chỉ DỰNG trạng thái hoặc GỌI cửa vào; phép kiểm
  nằm trong thân `F<n>`.
- Mỗi kịch bản bọc `with r.bot.session():` (giữ một vòng sự kiện để tác vụ nền chạy xong;
  `fake_telegram.py:180-200`) và ghi lỗi tác vụ nền như `q.py` `Rig.watch_loop` (`q.py:65-68`);
  cuối kịch bản `c.hard(not bg_errors, ...)`.
- F1–F3 mở `Env(sim)` của `r.py:136-165` (máy chủ local sống suốt chuỗi, số MG = `PHONE_MG`,
  `WEBAPP_URL` giả). Gọi API bằng `e.api(...)`, trang công khai bằng `e.pub(...)` / `e.pubj(...)`,
  chữ hiện trên trang bằng `visible(raw)` (`r.py:52`), ảnh gallery bằng `_gallery_imgs` (`r.py:287`).

### 0.3 Giả ranh Telegram cho ảnh (F1–F3)
Sim không tải được ảnh Telegram (token giả, không mạng), nên căn forward chỉ có `telegram_file_id`,
không có `web_url`, và trang /s/ không có ảnh (`webapp/share.py:237` chỉ lấy `web_url`).
Giả ĐÚNG MỘT ranh: `photos._get_file_path(file_id, bot_token, ...)` trả `f"photos/{file_id}.jpg"`
và `photos._download_file(file_path, bot_token, ...)` trả JPEG hợp lệ, **khác nhau theo file_id**
(dùng `r._jpeg_flat(seed=file_id)`, `r.py:110`). Ảnh trùng byte sẽ kích hoạt báo trùng ảnh
(`feat_intake.py:2900-2922`) — không được dùng chung byte. Lưu, băm, gắn URL giữ nguyên code thật
(`photos.py:514-556, 575-600`; tác vụ nền tạo ở `feat_intake.py:2523-2534`). Sau khi lưu căn gọi
`r.bot.drain()` rồi kiểm tiền điều kiện "mọi ảnh có web_url". Nếu `photos.R2_ENABLED` đúng thì
patch False trong kịch bản. Cách giả tương tự đã có ở `tests/acceptance/photoinv/pi_harness.py:12-20`.

### 0.4 Dữ liệu
- Môi giới: seed 880001 (gói pro, `seed_data.py:20-28`) — cần Pro cho `auto_match`
  (`webapp/api.py:373-377`). Đầu mỗi kịch bản `clear_seed(sim)` (`e.py:45-47`) để kịch bản tự sở
  hữu kho căn. Quận = `sim.seed["district"]` (= "Hải Châu", `locations.OLD_DISTRICTS[0]`).
- Bài forward tổng hợp (không dùng chữ RID; `seed_data.py:1`). Bài phải có đủ 12 trường bắt buộc
  (`db/listing_rules.py:393-397`). Mẫu (Sonnet được chỉnh câu chữ để bộ đọc đọc đúng, KHÔNG đổi
  kỳ vọng):
  `POST_F = f"Cho thuê căn hộ 2 phòng ngủ 2 WC tại {district}, giá 9.500.000đ/tháng, 65m2, full nội thất. Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 0905111222."`
  Gửi như `q.py` `Rig.album` (`q.py:131-137`): 3 ảnh `f1-a0..a2`, cùng `media_group_id`,
  `origin_channel`, rồi `advance(3.0)`, bấm "✅ Đúng rồi, lưu tin" (`q.py:27`).
  Tiền điều kiện `hard`: đúng 1 căn mới, `status == "submitted"` (= "đang đăng"),
  `parsed.price_vnd == 9_500_000`, `parsed.district == district`, 3 `telegram_file_id`, 3 `web_url`.
- Khách dán (bot): `clients:addmode:paste` → gõ chữ → `clients:pasteok`
  (đường thật, như `tests/acceptance/matchcode/mc_harness.py:116-126`).
  `REQ_VI = f"Khách Lan cần thuê căn hộ 2 phòng ngủ ở {district}, dưới 13 triệu, dọn vào 2026-12-01, thuê 12 tháng, có nuôi 1 con mèo"`
  Tiền điều kiện `hard`: khách mới có `language == "vi"`, `bedrooms 2`, quận đúng,
  `move_in_date == "2026-12-01"`, `lease_months == 12` (MATCHCODE đọc ISO: `test_mc_reader_fixes.py:23`).
- Căn so sánh `L2` (dựng bằng `mk`, `e.py:50-60`): cùng giá 9.500.000, cùng 2PN, cùng quận,
  `pet_policy="allowed"`, **4 ảnh**, `available_from="2027-01-15"` (muộn hơn ngày dọn).
  Lý do 4 ảnh: điểm ảnh ≥3 là một bậc cứng (`test_mc_rank.py:189-195`); cùng bậc thì ảnh chỉ
  phá hoà, còn ngày dọn đúng hạn thắng (`test_mc_rank.py:68-73`, `91-96`). Vậy L1 (3 ảnh,
  trống ngay) phải đứng trước L2 (4 ảnh, dọn muộn) — nếu luật mềm hỏng thì L2 lên đầu.

### 0.5 Đồng hồ
FakeClock bắt đầu 2026-10-26 07:00 giờ VN (`fake_clock.py:9`). Ngày đặt lịch = 2026-10-27, buổi
`afternoon` (13–16 giờ, `db/viewing_bands.py:14`); cách ≥4 giờ nên hợp lệ (`viewing_bands.py:13`).

---------------------------------------------------------------------------------------------
## 1. F1 — Chuỗi trọn qua cửa BOT, khách tiếng Việt

Luật lấy từ: coverage mục b.1; S1 (`s.py:87-109`); R3 (`r.py:425-490`, tin báo đặt lịch);
MATCHCODE (`af1896b`, `tests/acceptance/matchcode/test_mc_rank.py:68-96`,
`test_mc_pets_surfaces.py:65-82` "bot và web cùng thứ tự"); DEAL30 (`v.py:460-502`, khách tự có
phí 0); memory "Bot = mini app" (luật trong hàm dùng chung).

Tiền điều kiện: 0.4 (L1 forward, L2 mk, khách Lan dán qua bot). Bật `TRUENEST_FEE_ENABLED`
như `v.py:411-420` (`fee_switch_on`).

Bước và kỳ vọng (`hard` trừ khi ghi khác):
1. Bot "Gợi ý tin": `tap client:match:{cid}` (`bot.py:1798`, `feat_clients.py:2192`). Web
   `GET /api/client/{cid}/matches` (`server.py:480-482`). Kỳ vọng: cả hai có L1 và L2; L1 đứng
   trước L2 ở cả hai (vị trí trong chữ bot: tìm `"9,5tr"`/tên căn theo cách
   `test_mc_pets_surfaces.py:78-80`, hoặc so id qua nút); thứ tự id web == thứ tự bot.
2. Web `GET /api/send/listings?client_id={cid}` (`server.py:429`): L1 có `matched == True` và
   nằm trong `suggested_ids` (`s.py:122-125`).
3. Đối chiếu bot = web trước khi gửi: chạy bot tới màn soạn (`send2client:start` → `toggle:L1`
   → `done`; khách đã có `vi` nên KHÔNG có màn chọn ngôn ngữ, `feat_sendclient.py:388`), lấy chữ
   soạn; gọi `POST /api/send/preview` `{listing_ids:[L1], client_id:cid}` (`server.py:431`).
   Bỏ mọi URL ở cả hai (`https?://\S+`). `hard`: cùng dòng giá của L1 và cùng lời chào tiếng Việt.
   `soft`: hai chữ trùng khớp từng ký tự (cùng đi qua `send_rules.prepare_send` /
   `preview_send`, `feat_sendclient.py:443`, `webapp/api.py:1046-1072`).
4. Bấm `send2client:sent` (`s.py:68`). `hard`: `sent_listings` của khách +1 và phần tử cuối = L1;
   tin soạn có `/s/<token>`; `share_pages.listing_ids == [L1]`, `client_id == cid`.
5. `GET /s/<token>` (công khai). `hard`: 200; chữ hiện có `9,5` và `triệu` (vi:
   `webapp/share_text.py:400-403`); có `href="tel:{số PHONE_MG chỉ chữ số}"` (`share.py:592-600`);
   gallery có 3 `<img>` với `src` trỏ đúng 3 `web_url` của L1 (ảnh của căn vừa forward, không
   phải ảnh khác).
6. Khách đặt lịch: `POST /s/<token>/book` `{listing_id:L1, name:"SIM-RENTER-F1", phone:"0911222333",
   preferred_date:"2026-10-27", band:"afternoon", note:""}` (`share.py:1154-1240`). `hard`: 200,
   `ok`, có `booking_id` (`sb:`), `viewing_id` (`vw:`); bảng `clients` KHÔNG thêm dòng (trang có
   `client_id` nên dùng lại khách Lan: `db/share.py:279-286`); `viewings` +1, `status ==
   "pending"`, `client_id == cid`, `listing_ids == [L1]`; `outbox_notifications` +1
   `booking_created`.
7. Đẩy outbox: `e.drain()` (`r.py:265-271`). `hard`: đúng 1 tin tới 880001, dòng đầu
   `📅 <b>Khách vừa đặt lịch xem!</b>`, có `SIM-RENTER-F1`, có ngày `27/10` và chữ `chiều`
   (`db/viewings.py:199-206`), có 3 nút `✅ Xác nhận / 🕙 Đổi giờ / 🚫 Từ chối`
   (`feat_notify.py:235-239`).
8. MG bấm `✅ Xác nhận` (tap_label với `start` = vị trí tin báo, như `r.py:476-478`). `hard`:
   viewing `status == "scheduled"` (`write_core.py:480`), ngày của `scheduled_at` (giờ VN) =
   2026-10-27. `soft` (Nghi lỗi 9.2): giờ thuộc buổi khách chọn (13–16). `qs`: giờ thực tế.
9. Chốt deal qua bot: `tap deal:pick:{cid}:{L1}` rồi gõ `12000000` (`v.py:490-491`). `hard`:
   `deals` +1 với `listing_id == L1`, `client_id == cid`, `commission_vnd == 12_000_000`,
   `fee_vnd == 0`, `fee_reason == "own_client"` (khách tự có, `v.py:499-501`); L1
   `status == "rented"`; khách `status == "rented"` (`v.py:470-471`).
10. Sau khi thuê: `GET /api/send/listings` (không client) và bot `send2client:start` cho khách
    seed K1 → L1 KHÔNG còn trong danh sách gửi (`db/matching.py:50,396-407`).

Đột biến gợi ý: patch `photos._download_file` trả `None` (ảnh không bao giờ lưu) → bước 5 đỏ
(gallery 0 ảnh) hoặc tiền điều kiện web_url đỏ. Đột biến phụ: `write_core.confirm_viewing` trả
`{"ok": True}` mà không `update_viewing` → bước 8 đỏ.

---------------------------------------------------------------------------------------------
## 2. F2 — Chuỗi trọn qua cửa WEB, khách tiếng Việt (đối xứng F1)

Luật như F1. Mục đích: cùng đầu vào, cùng kết quả DB như F1 (bot = web).

Khác F1:
- Khách thêm bằng web: `POST /api/clients/parse {text: REQ_VI}` (`server.py:478`) rồi
  `POST /api/clients` với `fields` nhận được (`server.py:476`). Tiền điều kiện như 0.4.
- Bước 1: chỉ dùng web `/api/client/{cid}/matches`; NHƯNG vẫn mở bot `client:match:{cid}` để
  `hard` cùng thứ tự id (đối chiếu bot = web cho khách tạo từ web).
- Bước 3–4: `POST /api/share {listing_ids:[L1], client_id:cid}` (`server.py:443-451`).
  `hard`: 200; `message` có `/s/<token>`, lời chào tiếng Việt, dòng giá của L1; `sent_listings`
  +1 = L1; share page đúng 1 căn L1, đúng khách.
- Bước 9: deal qua web `POST /api/deals {client_id, listing_id:L1, commission_amount:12_000_000}`
  (`server.py:524`, như `v.py:466-472`): 201, `fee` phí 0/own_client như F1, L1 rented.
- Bước 5–8 và 10 y F1 (mỗi phép kiểm viết lại trong thân F2 — lint cấm thân trùng; được dùng
  chung hàm phụ DỰNG/GỌI).
- "Kết quả như nhau": cuối F2 `hard` một bảng hình dạng giống F1: `sent_listings` +1, `share_pages`
  +1, `share_bookings` +1, `viewings` +1 (scheduled), `deals` +1, `clients` +1 (chỉ khách Lan),
  `tg_listings` +1 (L1, L2 là mk). Bảng số này viết cứng trong cả F1 và F2.

Đột biến gợi ý: patch `db.share.create_share_booking_with_pending` bỏ `client_id` của trang
(gọi bản gốc với `page={**page, "client_id": None}`) → booking tạo khách mới → bước 6 đỏ
(`clients` +1).

---------------------------------------------------------------------------------------------
## 3. F3 — Biến thể: khách tiếng Anh + căn đã thuê + căn cũ

Luật lấy từ: S5 (`s.py:174-196`, tin en "Hi ", "Which one"); `send_rules._effective_send_language`
(`db/send_rules.py:111-118`, khách có ngôn ngữ thì không hỏi, mặc định theo khách); SLANG2
(memory 9/11: giá kiểu bản địa, `share_text.py:384-414`); OLDTOGGLE `9301b2a` + BOTSTALE
`4161eea` (công tắc "Hiện cả căn cũ" ở hai màn chọn gửi, bot và web cùng tập);
`db/matching.py:36,50,396-431` (căn cũ = quá 60 ngày từ lần xác nhận; rented không gửi được).

Tiền điều kiện:
- L1 forward như 0.4. Ba căn mk cùng quận/giá/2PN, mỗi căn 3 ảnh:
  `Lr` `status="rented"`; `Ls` submitted rồi `UPDATE tg_listings SET confirmed_at = <now − 61 ngày>`
  (`db/listings.py:83-93` đọc `confirmed_at` trước); `Lt` submitted, mới.
- Khách dán qua bot, tiếng Anh:
  `REQ_EN = f"Looking for a 2 bedroom apartment in {district}, budget under 13 million, move in 2026-12-01, 12 months lease"`
  Tiền điều kiện `hard`: `language == "en"` (`db/client_rules.py:65-81`). Nếu bộ đọc không ra quận
  từ chữ không dấu thì đổi chữ quận thành có dấu, không đổi kỳ vọng.

Bước và kỳ vọng:
1. Web `GET /api/send/listings?client_id={cid}&include_stale=0`: tập id = {L1, Lt}; không Lr,
   không Ls. `include_stale=1`: tập = {L1, Lt, Ls}, mục Ls có `stale == True`; không bao giờ Lr.
   `stale_count == 1`.
2. Bot `send2client:start:{cid}`: tập nút `send2client:toggle:*` khi bật căn cũ == tập web
   `include_stale=1`; bấm nút công tắc (`send2client:page:{cid}:s0|s1`, `feat_sendclient.py:283-320`)
   sang ẩn → tập nút == tập web `include_stale=0`. Ticks giữ nguyên qua công tắc.
3. Mặc định (không tham số / mới mở bot): **chưa thống nhất** — xem Nghi lỗi 9.1. Chỉ `qs` tập
   mặc định web và bot, và `hard` duy nhất: mặc định web == mặc định bot.
4. Bot gửi L1 cho khách en: KHÔNG có màn chọn ngôn ngữ; chữ soạn có `Hi ` và `Which one`, không
   có `Chào`. `hard`: share page `lang == "en"`.
5. `GET /s/<token>`: `hard` `<html lang="en"`, chữ hiện có `9.5M ₫` và `/ month`, có `Book a viewing`,
   có `tel:` số MG; tên quận viết không dấu (`share.py:226-228`).
6. `POST /s/<token>/book {..., "lang":"en"}` thiếu SĐT (`phone:"12"`): 400, `error ==
   "invalid_phone"`, câu lỗi tiếng Anh (`share.py:1278-1280` `handle_booking` → `_localized_reply` `share.py:42`); gửi lại đúng
   SĐT: 200. Tin báo MG (sau `e.drain()`) vẫn tiếng Việt `Khách vừa đặt lịch xem!`.

Đột biến gợi ý: patch `db.matching.is_sendable` trả True cho mọi trạng thái → Lr lọt vào bước 1
→ đỏ. Phụ: `db.matching.freshness` luôn `stale=False` → Ls lọt `include_stale=0` → đỏ.

---------------------------------------------------------------------------------------------
## 4. F4 — Khởi động lại khi album đang gom

Luật lấy từ: ALBUMRESTART `tests/acceptance/albumrestart/test_albumrestart.py` (đã duyệt, R21):
A (3 ảnh → 1 bài đủ 3 ảnh, có báo MG), B (2 trước + 3 sau khởi lại → 1 bài 5 ảnh), C (giữ chú
thích), E (bản ghi album quá 24 giờ thì bỏ, không tạo bài ma). SOFTSTOP: `graceful_stop.py:58-82`,
`tests/test_probe_softstop_album.py:79-104` (tắt mềm chờ album gom xong rồi mới dừng).

"Khởi lại cứng" (crash) trong sim — một hàm phụ GỌI, giống `test_albumrestart.py:50-61`:
huỷ tác vụ (`r.bot.cancel_pending()`), xoá `utils._media_groups`, `utils._buffers`
(như `scenario_support.reset_product_state`, `scenario_support.py:162-172`), lưu user_data qua
`state_persistence.IntakeStatePersistence().update_user_data`, đọc lại bằng bản mới
`get_user_data()`, thay `r.bot.contexts[uid]` bằng `FakeCtx` mới mang dữ liệu đọc lại, rồi gọi
`feat_intake.restore_pending_albums(r.bot.ctx(0).bot, r.bot.ctx)` (`feat_intake.py:6435-6457`;
cùng cách `bot.py:1960-1966` gọi lúc khởi động), `advance(5)` và `drain()`.

Phần a (crash giữa album): forward 2 ảnh `f4-b1,b2` có chú thích POST_F, chưa hết cửa sổ gom
(không `advance`). Tiền điều kiện: 0 căn, 0 nháp. Khởi lại cứng. Gửi tiếp 3 ảnh `f4-b3..b5` cùng
`media_group_id`, `advance(3)`. `hard`: tổng "đơn vị" (căn chưa xoá + bài giữ) == 1; tập ảnh của
MG == {b1..b5} không trùng; `raw_text` chứa "9.500.000"; có ≥1 tin báo MG sau khởi lại; bảng
`pending_album_photos` của MG rỗng sau khi gom xong (`test_albumrestart.py:83-86, 194-195`).
Phần b (bản ghi cũ): album 2 ảnh, crash, `clock.advance(hours=25)`, khởi lại: 0 đơn vị mới, khởi
lại lần hai vẫn 0.
Phần c (tắt mềm, chỉ ghi hiện trạng phần sau): album 2 ảnh, gọi
`graceful_stop.stop_gracefully(FakeApp)` (FakeApp như `test_probe_softstop_album.py:23-41`;
patch `feat_intake.MEDIA_GROUP_WINDOW=0.6`, `graceful_stop.STOP_WAIT=5`). `hard`: thứ tự
`updater.stop` rồi `stop_running`; lúc `stop_running` album đã thành 1 đơn vị 2 ảnh. Sau đó khởi lại
và gửi 2 ảnh cùng MG: **chưa có quyết định** 2+2 tách hay gộp (`test_probe_softstop_album.py:104`
"Documented outcome, not asserted") → chỉ `qs` số đơn vị; `hard` duy nhất: không mất ảnh nào
(4 ảnh nằm đâu đó trong căn/bài giữ/ảnh lạc — cách đếm `test_albumrestart.py:63-81`).

Đột biến gợi ý: patch `feat_intake.restore_pending_albums` thành coroutine rỗng → phần a đỏ (mất
b1,b2 hoặc 2 đơn vị).

---------------------------------------------------------------------------------------------
## 5. F5 — Khởi động lại khi thẻ tóm tắt chưa bấm / đang chờ trả lời giá / câu hỏi trùng

Luật lấy từ: CONFIRMRESEND `tests/acceptance/confirmresend/test_confirm_resend.py` (popup chủ dự
án 07/11); WAITSTATE `1eb8e9a` + `state_persistence.py:21-32,73-96` (giữ `confirming`,
`confirming_queue`, `dup_questions`, `awaiting`...; KHÔNG giữ `editing`:
`tests/test_intake_state_persistence.py:49-54`).

"Khởi lại mềm" = chỉ vòng lưu/đọc user_data + ctx mới (như `test_probe_restart_mid_confirm.py:32-51`),
không cần xoá album.

Phần a (thẻ chưa bấm): forward POST_F + 1 ảnh → có thẻ (nút `cfm:save:<L1>`), KHÔNG bấm.
Khởi lại. Forward bài thứ hai (bài khác, 3PN, 1 ảnh). `hard`: thẻ cũ được gửi lại ĐÚNG 1 lần với
cùng bộ nút (`test_confirm_resend.py:59-89`); có câu nhắc chứa `/huy`; `confirming_queue` dài 1.
Bấm `cfm:save:<L1>` trên tin gửi lại: L1 lưu đúng 1 lần, thẻ của bài thứ hai thành `confirming`,
hàng chờ rỗng, tổng căn của MG == 2 (`test_confirm_resend.py:107-118`). Bấm lại nút cũ lần nữa:
vẫn 2 căn.
Phần b (đang chờ giá — câu hỏi nhập): forward POST_F đã bỏ câu giá + 1 ảnh, bấm lưu → bot hỏi thiếu
giá (`feat_intake.py:2626-2635`). Tiền điều kiện `hard`: `user_data["awaiting"]["field"] ==
"price_vnd"`. Khởi lại. Gõ `12tr`. `hard`: giá căn == 12_000_000; không thêm căn mới; `awaiting`
không còn trỏ `price_vnd`.
Phần c (đang SỬA giá): căn mk giá 9_000_000, mở sửa giá `editfield:{lid}:price_vnd:0:s:a`
(`tests/acceptance/e2efix3/e3_harness.py:251-255`), khởi lại, gõ `12tr`. Trạng thái sửa không được
giữ theo thiết kế WAITSTATE → **chưa có quyết định** bot phải làm gì: `qs` giá sau cùng và câu trả
lời; `hard` duy nhất: không tạo căn/nháp mới từ chữ `12tr`; `soft`: bot có trả lời (không im).
Phần d (câu hỏi trùng): forward POST_F + ảnh, lưu; forward lại đúng bài đó (ảnh khác id) → bot hỏi
trùng (nút chứa "Vẫn tạo tin mới", như `q.py:208`). Khởi lại. Bấm nút đó trên tin cũ. `hard`:
đúng 1 căn mới (tổng 2), không lỗi tác vụ nền.

Đột biến gợi ý: patch `state_persistence.KEPT_KEYS` bỏ `"confirming"` và `"awaiting"` → phần a
(không gửi lại thẻ) và phần b (giá không nhận) đỏ.

---------------------------------------------------------------------------------------------
## 6. F6 — Dán bài mới lúc đang hỏi giá / đang sửa giá (REDFIX2 qua on_text thật)

Luật lấy từ: REDFIX2 `00fcb5e`, `tests/test_redfix2_new_post_while_price.py`; mã
`feat_intake.py:5180-5185, 5210-5215`, `feat_listings.py:1369-1376`,
`db/listing_rules.py:289-293` (bài đủ = ≥40 ký tự + trường bài mới, hoặc ≥120 ký tự).
Test REDFIX2 gọi `_handle_answer` trực tiếp cho nhánh hỏi giá và ghi rõ "bot.on_text có bộ định
tuyến sớm hơn cũng nhả bài mới" — F6 là lần đầu kiểm qua `on_text` thật (`r.bot.text`).

Bài dán: `POST_NEW` tổng hợp ≥120 ký tự, quận khác, giá 15tr. Tiền điều kiện `hard`:
`listing_rules.post_is_full_post(POST_NEW) is True`.

Phần a (đang hỏi giá ở bước nhập): dựng như F5 phần b tới khi `awaiting.field == "price_vnd"`
(căn L, chưa có giá). `r.bot.text(uid, POST_NEW)` rồi `flush_buffers`. `hard`: có câu chứa
`vừa dán bài mới`; `price_vnd` của L vẫn `None`; `awaiting` không còn trỏ `price_vnd`; số đơn vị
(căn + bài giữ) tăng đúng 1 và đơn vị mới có chữ của POST_NEW.
Phần b (đang sửa giá): căn mk giá 9_000_000, mở sửa giá như F5c, `r.bot.text(uid, POST_NEW)`.
`hard`: câu chứa `vừa dán bài mới`; giá vẫn 9_000_000; `"editing"` không còn trong user_data;
đơn vị +1 như phần a.
Phần c (canh: câu giá ngắn vẫn là giá — test `short_price_answers`): lặp hai trạng thái với
`12 triệu/tháng` → giá 12_000_000, không có `vừa dán bài mới`; với `giá 12tr cọc 1 tháng` ở bước
nhập → giá vẫn None và câu hỏi còn mở (`awaiting.field == "price_vnd"`).

Đột biến gợi ý: patch `db.listing_rules.post_is_full_post` luôn False → phần a/b đỏ (giá bị đọc
từ bài mới thành 15tr, hoặc không có đơn vị mới).

---------------------------------------------------------------------------------------------
## 7. Không làm trong họ F
Mô tả AI (sim chạy LISTING_AI=0, `pi_harness.py:46`), chia sẻ thật Telegram (shareMessage),
màn web vẽ bằng trình duyệt, Hôm nay/nhắc việc (họ T), bot khách thuê. Không sửa code sản phẩm:
F đỏ vì sản phẩm thì để đỏ và ghi rõ.

## 8. Kỳ vọng số lượt Sonnet
F1–F3 một lượt (~70 lượt máy, f.py ~450 dòng); F4–F6 một lượt (~50 lượt, ~300 dòng).
Mỗi lượt: chạy từng mã, chạy lint, chạy đột biến gợi ý cho từng mã (tạm, không commit) và báo
bảng mã → ĐẠT/CHƯA ĐẠT/CẦN XEM → đột biến làm đỏ được hay không.

---------------------------------------------------------------------------------------------
## 9. Nghi lỗi / quyết định mâu thuẫn (không tự chọn bên — chủ dự án quyết)

9.1 **Mặc định "Hiện cả căn cũ" mâu thuẫn giữa tài liệu và giữa các màn.**
- `docs/flows/flows-2026-10-18.md:431-433`: căn quá 60 ngày "Ẩn mặc định", có nút "Hiện cả căn cũ".
- OLDTOGGLE `9301b2a` ("default unchanged (old listings shown)") và
  `docs/design/navigation-2026-10-17.md:154` ("mặc định bật như trước"): hai màn chọn gửi HIỆN căn
  cũ mặc định. Code: `webapp/server.py:429` (`include_stale != "0"`), `feat_sendclient.py:246,283`
  (True), `webapp/static/v2/pages-more.js:192` (`includeStale = true`).
- Trong khi đó "Gợi ý tin" bot (`feat_clients.py:1757,1826,2192`) và `GET /api/client/{id}/matches`
  (`server.py:481`, `== "1"`) ẨN mặc định.
- Đề bài điều phối ghi "căn cũ không vào danh sách gửi mặc định" — trái với OLDTOGGLE đang chạy.
  F3 vì vậy chỉ `qs` tập mặc định và kiểm bot = web.

9.2 **Khách chọn buổi trên /s/ nhưng lịch chờ luôn 10:00, một chạm Xác nhận chốt luôn 10:00.**
- `db/share.py:252-265` `pending_viewing_time` đặt 10:00 của ngày chọn, bỏ qua buổi;
  `db/share.py:299-306` không truyền buổi vào lịch chờ; `write_core.py:467-487` `confirm_viewing`
  giữ nguyên giờ đó.
- Quyết định đã ghi: RENTERUI-CODE 08/11 "đặt lịch ngày+buổi … môi giới chốt giờ như cũ", popup 2
  "tin MG ghi giờ sớm nhất"; `db/viewing_bands.py:1-6` "The broker still picks the exact hour".
  Khách chọn "tối (từ 18:00)" → MG bấm Xác nhận → lịch 10:00 sáng, nhắc 1 giờ trước theo 10:00.
  Chưa đo trên máy thật; F1 bước 8 để `soft`.

9.3 **Chưa có quyết định (không phải lỗi):** (a) sửa giá dở khi bot khởi lại — `editing` không
được giữ theo thiết kế WAITSTATE; (b) tắt mềm giữa album rồi ảnh còn lại tới sau — tách 2+2 hay
gộp, probe chỉ ghi hiện trạng. F4c/F5c chỉ ghi `qs`.
