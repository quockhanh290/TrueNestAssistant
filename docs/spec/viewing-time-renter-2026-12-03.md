# Đặc tả VIEWINGTIME — lịch xem từ trang /s/: căn + giờ cho cả hai phía (03/12/2026)

Người viết: agent Opus (đặc tả + test chấp nhận). Đo trên main `a4eead1b`.
Câu chữ mới: `docs/spec/viewing-time-copy-2026-12-03.md` (CHỜ DUYỆT — chưa duyệt thì code dùng khoá câu, không tự viết câu).
Test chấp nhận (Codex không sửa): lượt 1a `tests/acceptance/viewingtime/test_viewingtime_broker.py` + `test_channel_required.py`; lượt 1b `test_client_source.py`.

## 0. Hiện trạng đã đọc (số dòng trên `a4eead1b`)

| Chỗ | Tệp:dòng | Ghi chú |
|---|---|---|
| Form đặt lịch /s/ (ngày + buổi + kênh) | `webapp/share.py:749-827` (`_booking_form`); chip kênh `:806-810`, chọn sẵn `call` | khách không chọn giờ, chỉ buổi |
| Câu "môi giới sẽ chốt giờ" | `webapp/share_text.py:326` (`r_band_hint`), `:333` (`r_sent_body`) | 5 thứ tiếng `vi en ko zh ru` (`share_text.py:9`) |
| Nhận đặt lịch, xếp tin cho MG | `webapp/share.py:1638-1733` (`_handle_booking_raw`); `queue_notification("booking_created")` `:1716-1727` | |
| Tạo viewing chờ (một căn) | `db/share.py:498-537` (`booking_pending_viewing`) | `listing_ids=[listing_id]` |
| Bảng `share_bookings` | `db/core.py:437-448`; cột `renter_telegram_id` thêm ở `db/core.py:1378-1380` | |
| MG chốt giờ | `listings/write_core.py:588-624` `confirm_viewing(hour=)`; `release_share_contact` `:614`; `share_guest.enqueue` `:617` | |
| MG dời giờ | `listings/write_core.py:627-655` `reschedule_viewing`; enqueue `moved`/`confirmed` `:649` | |
| MG từ chối / huỷ | `write_core.py:658-671` (`declined`), huỷ `:454-459` (`cancelled`) | |
| Tin bot MG khi có đặt lịch | dòng chữ `db/viewings.py:185-225` (`format_share_booking_lines`); bàn phím `reminders/feat_notify.py:200-253` (`build_booking_message`) | **gửi đi ở `renter/feat_renter_dispatch.py:116-133` (`send_tick`)** — tệp trong `renter/` |
| Tin bot MG sau khi bấm giờ | `broker_clients/feat_viewings.py:722-737` (`_vw_card_action`), chữ `:434-449`, liên hệ `:410-431` | `edit_message_text` (tin chữ) |
| API lịch v3 | `webapp/api_clients_deals.py:683-750` (`_viewing_item` `:683-713`, `listing_titles` `:701`, `address` `:702-703`) | `address` có trả nhưng JS không dùng; `db.listing_titles` (`db/webreads.py:49-67`) chỉ đọc `parsed,status`, không có ảnh |
| Màn v3 lịch | `webapp/static/v3/pages-viewings.js`: `vwTitleLine` `:19-22`, dòng `row` `:209-217`, chi tiết `detail` `:311-322` (dòng "Căn xem" `:319`) | không có chữ `contact_channel` nào |
| Khách nghe giờ (A) qua Ember | `db/share_guest.py:25-42` (`chat_started`), `:56-87` (`enqueue`, mã chống trùng `:72-73`); chữ `renter/feat_share_guest.py:16-95` | cần `renter_telegram_id` + đã có chat với Ember |
| Khách nghe giờ (B) mở lại /s/ | localStorage `webapp/share.py:1065-1070`; `_status_reply` `:1772-1783`; `booking_status` `db/share.py:902-915` | chỉ ghi giờ, không ghi căn |
| Deep link mẫu | `webapp/static/kho/kho-data.js:299-303` (`t.me/<bot>?start=<code>`), mã `[a-z0-9_]{1,64}`; tên bot `webapp/kho_public.py:54` (`RENTER_BOT_USERNAME`) | |
| `/start k_<code>` | `renter/feat_renter.py:885-899` (`on_start`), `:849-870` (`_start_from_home`) | |
| Nhắc trước giờ | `db/remind_viewings.py:19-28` chỉ cho MG (5–30 phút trước) | khách không có |
| Kênh liên hệ | `db/share.py:301-302` (`CONTACT_CHANNELS`, nhãn), `channel_link` `:951-971`, `released_contact_for_viewing` `:974-981`, `contact_view` `:675-687` | |

Đính chính so với bối cảnh giao: `kho-data.js` deep link ở `:299-303` (không phải 303-329, đoạn đó là `needUrl`); `share_guest` dòng mã chống trùng là `:72-73`.

**Phát hiện chặn phạm vi lượt 1:** tin bot báo MG có đặt lịch được *gửi* trong `renter/feat_renter_dispatch.py:131` (`send_message(... parse_mode="HTML", reply_markup=...)`). Chữ (giá, địa chỉ) thêm được không đụng `renter/` (qua `format_share_booking_lines`), nhưng **ảnh nhỏ** cần thêm `link_preview_options` vào chính lời gọi đó. → Ảnh nhỏ trong *tin báo đặt lịch* dời sang lượt 2 (xem §1.3). Ảnh nhỏ trong mini app và trong tin sau khi MG bấm giờ (`broker_clients/`) vẫn ở lượt 1.

## 1. Lượt 1 — phía MG (việc 1, 3, 6). KHÔNG sửa gì trong `renter/`

### 1.1 Một nguồn dữ liệu "căn sẽ xem" (dùng chung bot + web)
- Hàm mới `db/viewings.py: viewing_homes(broker_id, listing_ids, *, photo_token=None)` → danh sách `{id, title, price, address_short, thumb}` theo thứ tự `listing_ids`:
  - `title` = `listing_rules.listing_display_name(parsed)` (như hiện nay).
  - `price` = `money.price_text(parsed)` (ví dụ `9,5tr`, `10–12tr`); không có giá → `""`.
  - `address_short` = `"<đường>, <phường hoặc quận>"` từ `parsed.street` + (`ward` nếu có, không thì `district`); thiếu đường → chỉ quận; cắt 60 ký tự.
  - `thumb` = ảnh nhỏ đầu tiên: dùng `listing_rules.listing_summary_fields(row, photo_token=, viewer_id=broker_id)["photos"]` — ảnh đầu tiên có `web_url`, lấy `thumbnail`, không có thì `web_url` (đúng đường ảnh của danh sách căn v3); không ảnh → `None`.
  - Căn không thuộc MG hoặc đã xoá → bỏ qua (giữ luật `listing_titles` lọc theo `broker_id`).
- Luật R24: hàm logic, không Telegram, không HTTP.

### 1.2 Việc 1 — lịch MG hiện căn đầy đủ
**API** `GET /api/viewings` (`webapp/api_clients_deals.py:_viewing_item`): thêm khoá `homes` = `viewing_homes(...)`. Giữ `listing_titles` + `address` cũ (màn v2 còn đọc). `webapp/server.py:730` truyền `photo_token=BOT_TOKEN` như route danh sách căn (`server.py:400`) — **server.py là tệp dùng chung → chạy tầng 2 trước khi gộp**.
**Màn v3** `pages-viewings.js`:
- Dòng lịch (`row`): ảnh nhỏ 40×40 bên trái ô giờ (không ảnh → icon nhà, không ô màu), hàng phụ = `title · price`, hàng phụ hai = `address_short` (một dòng, cắt `…`). Nhiều căn: ảnh căn đầu + `+N`.
- Chi tiết (`detail`): ô "Căn xem" đổi thành danh sách căn, mỗi căn một dòng kiểu chat: ảnh, tên, giá, địa chỉ ngắn, chạm mở `/listings/:id`.
- Màu chỉ qua `tokens.css`; không hex mới trong `v3/`.
**Bot** (`db/viewings.py:format_share_booking_lines`): dòng 🏠 thành `🏠 <title> · <price>` và thêm `📍 <address_short>` (bỏ dòng nếu rỗng). Tin sau khi MG bấm giờ (`feat_viewings._viewing_result_text` + `_vw_card_action`) thêm cùng hai dòng và `link_preview_options=LinkPreviewOptions(url=<thumb công khai>, prefer_small_media=True, show_above_text=False)` khi có ảnh công khai (đường `/media/...` đổi bằng `webapp.api._public_photo_url`); không có thì không xem trước. PTB 22.8 có `LinkPreviewOptions`.

### 1.3 Ảnh nhỏ trong tin *báo đặt lịch* (dời lượt 2)
Lượt 2 đổi `build_booking_message` trả `(text, rows, preview_url)` và sửa cùng lúc hai nơi gửi: `renter/feat_renter_dispatch.py:128-133` và `reminders/feat_notify.py:279-285` (thêm `link_preview_options` như §1.2). Lượt 1 chỉ thêm giá + địa chỉ vào chữ, không đổi chữ ký hàm.

### 1.4 Việc 3 — nút «Chép tin báo giờ»
- Hàm logic `db/viewings.py: time_notice_text(viewing, homes, *, lang="vi")` → tin ngắn (mẫu `M3` trong bảng câu chữ): giờ `HH:MM`, thứ + `dd/mm` theo **giờ Việt Nam** (`vntime.VN_TZ`), tên căn, giá, địa chỉ ngắn, tên MG + số MG. ≤ 256 ký tự (giới hạn `copy_text` của Telegram); quá thì bỏ giá rồi cắt địa chỉ.
  - Ngôn ngữ: theo `share_pages.lang` của trang khách đặt: `vi` → bản vi; `en`, `ko`, `zh`, `ru` → bản en (Khanh quyết 03/12).
  - Chỉ có khi viewing `scheduled` (đã chốt giờ). `pending`/`cancelled`/`done` → `None`.
- **Bot:** sau khi MG chốt giờ hoặc dời giờ (`_vw_card_action` nhánh `cf/cfh`, và nhánh lưu giờ mới của `rs`), bàn phím có thêm nút `InlineKeyboardButton(<nhãn B3>, copy_text=CopyTextButton(text))`. Không tự gửi gì cho khách.
- **API:** `_viewing_item` thêm `time_notice_text` (chuỗi hoặc `null`); phản hồi `POST /api/viewing/<id>/confirm` và `/reschedule` đã trả `viewing` nên tự có.
- **Màn v3 chi tiết:** nút phụ «Chép tin báo giờ» trong nội dung (không phải nút đáy), chỉ hiện khi `time_notice_text`; chép bằng `navigator.clipboard.writeText` như `pages-shares.js:9-12`, lỗi → hiện tin trong toast để chọn tay; rung `haptic.success` qua lớp bọc. Toast thành công ghi kênh (việc 6c).
- Dời giờ ⇒ tin chép mới tự đổi theo giờ mới (tính lúc đọc, không lưu).

### 1.5 Việc 6 — MG thấy khách muốn liên hệ kênh nào
(a) **Màn lịch + chi tiết:** `_viewing_item` thêm `contact_channel` (`call|zalo|telegram|whatsapp`, từ `share_bookings` mới nhất của viewing; viewing không từ /s/ → `null`) và `contact_link` = `released_contact_for_viewing(vid)["link"]` — **chỉ có sau khi số được mở** (`contact_released_at`), trước đó `null`; số điện thoại vẫn theo `contact_view` (ẩn tới khi MG xác nhận). Dòng lịch: nhãn kênh nhỏ cạnh tên khách (`Khách chọn Zalo`). Chi tiết: dòng "Liên hệ" + nút `Nhắn Zalo/WhatsApp/Telegram` mở `contact_link` qua `PF.openLink` (lớp bọc); kênh `call` không có nút (Telegram không mở `tel:`; mục C của CLAUDE.md — chưa thử máy thật).
(b) **Bỏ chọn sẵn «Gọi» — Khanh quyết 03/12.** Hiện `webapp/share.py:806-810` chọn sẵn `call` và `db/share.py:305-309` (`clean_contact_channel`) đổi giá trị thiếu thành `call`, nên "chọn Gọi" và "bỏ qua" giống nhau. Làm:
  - Form: 4 chip không chip nào `chip--sel`/`aria-checked="true"`; bấm Gửi khi chưa chọn → lỗi `C1` dưới nhóm chip (`data-error="contact_channel"`), không gửi.
  - Máy chủ: `clean_contact_channel` thiếu/rỗng → trả mã `channel_required`; `_handle_booking_raw` trả `400 {"error":"channel_required","field":"contact_channel"}`, không tạo gì. Giá trị lạ vẫn `invalid_channel` như cũ.
  - Hàng cũ trong DB giữ nguyên `call` (không đoán lại).
  - Trang /s/ đang mở từ trước khi deploy vẫn gửi `call` (chip chọn sẵn trong HTML cũ) → không vỡ.
  - Số khách từng bỏ qua: DB bot Windows (`broker_bot.db`, chỉ đọc) có **0** dòng `share_bookings`; DB staging chưa đọc (thiếu bằng chứng).
  - Test: `tests/acceptance/viewingtime/test_channel_required.py`.
  - **Ảnh hưởng test cũ:** 31 tệp trong `tests/` + `scripts/` gửi `/book`, **19 tệp** trong đó không gửi `contact_channel` → sẽ nhận 400. Cách sửa: thêm `"contact_channel": "call"` vào thân yêu cầu ở bộ dựng chung (không đổi ý nghĩa test). Tệp acceptance có luật R21 (Codex không sửa) → Codex liệt kê, điều phối/Opus duyệt từng tệp trước khi sửa.
(c) Nút chép: nhãn và toast nhắc đúng kênh (`Chép tin gửi Zalo`; `call` → `Chép tin gửi SMS`). Nếu có `contact_link`, bot đặt nút `Nhắn <kênh>` ngay cạnh nút chép.

### 1.6 Bốn trạng thái (CLAUDE.md mục 13) — màn v3 đổi
| Màn | Đang tải | Rỗng | Lỗi mạng | 401 |
|---|---|---|---|---|
| `/viewings` | skeleton có ô ảnh 40×40 | giữ `emptyState` hiện có | `U3.loadError` hiện có | `UI.load` xử lý như hiện có |
| `/viewings/:id` | skeleton hiện có | "Không tìm thấy buổi xem" hiện có | như trên | như trên |
| Thành phần mới | ảnh lỗi tải → icon nhà; căn bị xoá → không hiện dòng căn, ô "Số căn" giữ số cũ | `homes` rỗng → "Chưa gắn căn" | chép lỗi → toast hiện nguyên tin | — |

### 1.7 Tệp đổi lượt 1
`db/viewings.py`, `webapp/api_clients_deals.py`, `webapp/server.py` (1 dòng), `broker_clients/feat_viewings.py`, `webapp/static/v3/pages-viewings.js`, `webapp/static/v3/*.css` nếu cần lớp mới, `docs/design/v3-page-map-2026-11-23.md` (nút mới, đếm chạm: Trang chính → Lịch xem → dòng = 2 chạm tới nút chép). Riêng §1.5(b) bỏ chọn sẵn kênh: `webapp/share.py` (form + JS kiểm + mã lỗi), `webapp/share_text.py` (câu `C1`, 5 thứ tiếng), `db/share.py:305-309`. Không đụng `renter/`.
Việc 7 (§6) cũng là phía MG, không đụng `renter/` → **lượt 1b** (sau lượt 1a = việc 1, 3, 6), để mỗi lượt vừa một phiên Codex.
Test: tầng nhanh + `tests/acceptance/viewingtime` + `tests/acceptance/bandhour` + `tests/acceptance/confirmresend`; vì sửa `server.py` → tầng 2 trước khi gộp.

## 2. Lượt 2 — phía khách (việc 2, 4, 5) + ảnh trong tin báo đặt lịch. Chờ phiên đang sửa `renter/` gộp xong

### 2.1 Việc 5 — nút dắt khách sang Ember (làm trước, việc 2/4 dựa vào nó)
- Bảng mới `share_tg_links(code_hash TEXT PK, booking_id TEXT NOT NULL, created_at REAL, expires_at REAL, used_at REAL, used_by INTEGER)`.
- Tạo mã khi `POST /s/<token>/book` thành công và chỉ khi có `RENTER_BOT_USERNAME`: `code = "bk_" + secrets.token_hex(12)` (27 ký tự, khớp `[a-z0-9_]{1,64}`), lưu **băm** SHA-256; hết hạn = `min(tạo + 72 giờ, giờ xem dự kiến)`. Trả `tg_link = https://t.me/<bot>?start=<code>`. Đã có `renter_telegram_id` (đặt từ trong Ember) → không trả nút.
- Đường mở lại /s/ (localStorage + `/booking-status`) cấp mã mới nếu chưa liên kết (mã cũ hết hiệu lực).
- `renter/feat_renter.py:on_start`: nhánh `bk_` trước nhánh `k_`. Máy chủ kiểm: mã tồn tại, chưa dùng, chưa hết hạn, booking chưa huỷ/hết hạn. Đạt → ghi `share_bookings.renter_telegram_id = update.effective_user.id` (id do Telegram gửi trong update của bot, không phải `start_param` của web app), `used_at/used_by`, cột mới `share_bookings.renter_linked_at`; trả lời tin `E1` (kèm trạng thái hiện tại: chờ / đã chốt giờ). Không đạt → `E2` (một câu, không lộ lý do nào khác).
- `share_guest.chat_started` coi `renter_linked_at` là đã có chat (vì /start không được ghi ở đâu — `share_guest.py:28-29`).
- Booking đã gắn id khác → từ chối (mã một lần nên chỉ xảy ra khi đặt từ Ember rồi lại bấm link: giữ id cũ).

### 2.2 Việc 2 — khách thấy căn + giờ
- `booking_status` trả thêm `listing_title` (tiêu đề công khai của thẻ căn trên /s/, cùng hàm `_facts` như `feat_share_guest._area`) và `area_label`; `_status_reply` dùng câu mới `r_bk_confirmed_home` (`{at}` + `{home}`).
- Thẻ "Đã gửi yêu cầu" trên /s/ ghi tên căn; sau khi chốt ghi giờ + căn.
- Tin Ember (`feat_share_guest.content`): dòng đầu thêm tên căn; vẫn không gửi chữ của MG, không số điện thoại; **chỉ ghi khu vực, không địa chỉ chính xác** (Khanh quyết 03/12, giữ luật hiện nay). Thẻ /s/ sau khi chốt cũng vậy.
- Bốn trạng thái phần /s/ mới: đang tải `r_bk_loading`, rỗng `r_bk_not_found`, lỗi mạng `r_bk_net` (có sẵn); trang /s/ không có 401 (trang công khai) → trang hết hạn dùng câu `invalid_token` sẵn có.

### 2.3 Việc 4 — nhắc khách trước giờ xem
- Sự kiện mới `remind` trong `share_guest.EVENTS`, cùng hàng đợi `renter_message_queue`, kind `sharenotice:booking`.
- Bộ chọn `share_guest.due_reminders(now)`: viewing `scheduled`, có booking đã gắn `renter_telegram_id` và `chat_started`, `scheduled_at - LEAD <= now < scheduled_at - 30 phút`, và **chốt giờ trước giờ nhắc** (`confirmed_at <= scheduled_at - LEAD`; chốt sát giờ thì tin xác nhận đã đủ, không nhắc). `LEAD` = **2 giờ, nhắc đúng một lần, không nhắc tối hôm trước** (Khanh quyết 03/12).
- Chống trùng: mã `rmq:gn:` = băm `booking_id|remind|slot_at` (`INSERT OR IGNORE`, như `share_guest.py:72-73`) → mỗi giờ hẹn nhắc đúng một lần; MG dời giờ → giờ mới có mã mới, tin cũ bị `_still_true` loại vì `slot_at` lệch.
- Khách huỷ (`renter_cancelled_at`), MG huỷ/từ chối → `_still_true` loại, không gửi.
- Giờ yên lặng: `quiet_until(now)` > `scheduled_at - 30 phút` → bỏ nhắc (không gửi muộn).
- Múi giờ: mọi so sánh bằng epoch; hiển thị qua `vntime.VN_TZ` (máy Calgary không được ảnh hưởng — test đặt TZ máy khác VN).
- Chạy trong job `share_guest_tick` hiện có (mỗi phút), không thêm job.

### 2.4 Tệp đổi lượt 2
`db/core.py` (bảng + cột), `db/share.py`, `db/share_guest.py`, `webapp/share.py`, `webapp/share_text.py`, `renter/feat_renter.py`, `renter/feat_share_guest.py`, `renter/feat_renter_dispatch.py` (ảnh nhỏ §1.3), `reminders/feat_notify.py`. Test chấp nhận lượt 2 viết sau khi lượt 1 gộp (luật "viết test cho 2–3 lượt kế, không cả hàng chờ"); chạy kèm `tests/acceptance/renterui*`, `cb3`.

## 3. Thứ tự
1. Khanh duyệt câu chữ (bảng copy). Các điểm đã quyết 03/12 ghi ở §4.
2. **Lượt 1a** (việc 1, 3, 6 + bỏ chọn sẵn kênh): §1.1 → §1.2 → §1.4 → §1.5 → màn v3 → ảnh 390px (lịch, chi tiết có/không ảnh, sáng/tối, 4 trạng thái; form /s/ chưa chọn kênh + lỗi `C1`) → Khanh duyệt ảnh. Test: `test_viewingtime_broker.py`, `test_channel_required.py`.
3. **Lượt 1b** (việc 7, §6): nguồn khách → ẩn nút đăng tìm + điền sẵn → căn tương tự → màn v3 → ảnh 390px. Test: `test_client_source.py`. Sửa `db/core.py` (tệp dùng chung) → tầng 2 trước khi gộp.
4. **Lượt 2** (sau khi phiên `renter/` gộp): §2.1 → §2.2 → §2.3 → §1.3.
5. **Lượt 3** (việc 8, §7): sau lượt 1b vì dùng chung hàm căn tương tự; không đụng `renter/`, chạy song song lượt 2 được. Ảnh mẫu duyệt trước khi code.
6. Thử máy thật: nút `copy_text` (Bot API 7.11) trên iOS/Android/Desktop; preview ảnh nhỏ; deep link `start=bk_...` khi khách chưa từng mở Ember.

## 4. Quyết định
Khanh quyết 03/12:
1. Nhắc khách **đúng một lần, trước giờ xem 2 giờ**; không nhắc tối hôm trước (§2.3).
2. **Bỏ chọn sẵn «Gọi»**, khách phải chọn kênh; kiểm ở form và máy chủ (§1.5b, lượt 1a).
3. Thẻ /s/ và tin Ember sau khi chốt **chỉ ghi khu vực** (§2.2).
4. Tin chép cho trang /s/ tiếng ko/zh/ru **dùng tiếng Anh** (§1.4).

Điều phối quyết 03/12:
5. Ảnh nhỏ trong tin báo đặt lịch **dời sang lượt 2** (§1.3).

Khanh quyết thêm 03/12 (lần 2):
6. **Không điền sẵn nhu cầu** từ căn đã đặt (bác §6.3 bản cũ). «Thêm nhu cầu» mở form trống. Test `test_add_needs_prefill_comes_from_booked_home_and_is_not_saved` (`tests/acceptance/viewingtime/test_client_source.py`) **lỗi thời**, phải xoá trước khi giao lượt 1b.
7. Số căn tương tự: **5** ở chi tiết khách (MG), **3** trên /s/ (khách).
8. Mục «Căn tương tự» trên /s/ **bật sẵn**, MG tắt được trong Cài đặt.
9. /s/ **loại** căn MG đã gửi khách này qua trang khác.
10. **Căn tương tự (§6.4, §7) chỉ lấy từ kho của chính MG.** Không lấy kho TrueNest, căn liên MG hay /kho công khai. Căn của MG khác chỉ tới khách qua luồng nhập nhu cầu (`docs/spec/s-page-fallback-flow-2026-12-03.md` bước c).
11. Bắt chọn kênh (lượt 1a): duyệt sửa 19 tệp test/script thiếu `contact_channel` trong lượt 1a; tệp `tests/acceptance/` do Opus sửa (R21).

12. Luồng khách không ưng căn → kho MG → nhu cầu TrueNest: **Khanh quyết 03/12 theo cả 4 đề xuất** (`docs/spec/s-page-fallback-flow-2026-12-03.md` §3). Tóm tắt:
    - MG gốc giữ khách, được miễn phí 90 ngày;
    - premium được xem cả kho trên /s/;
    - mọi gói có 3 căn tương tự;
    - không Telegram thì hiện dòng mời liên hệ MG;
    - các điểm còn lại theo mặc định.
    Xếp lượt 4. Test `test_add_needs_prefill…` đã xoá.

Bảng duyệt câu chữ lượt 1a + 1b: `docs/spec/approve-copy-luot1-2026-12-03.md`.

## 5. Chưa kiểm được
- Số khách bỏ qua ô kênh: DB Windows 0 booking; DB staging chưa đọc.
- `copy_text` trên máy Telegram cũ (nút không hỗ trợ hiển thị ra sao) — mục C.
- Ảnh `/media/...` có tới được Telegram để làm preview không (cần `public_base_url` đúng trên staging).
- Ảnh chỉ có `telegram_file_id` (không URL web) khi không có `photo_token` → `thumb` rỗng; route `/api/viewings` phải truyền `BOT_TOKEN`.
- Các nơi tạo khách ngoài /s/ và bot/web (bot khách, cầu Zalo/WA, nhóm): chưa đếm hết nơi gọi `create_client`; lượt 1b phải grep và gán nguồn, nơi chưa rõ ghi `unknown` và liệt kê trong báo cáo.
- Thời gian tải /s/ khi thêm mục căn tương tự: chưa đo (cổng đo §7.6).

## 6. Việc 7 — nguồn khách, «Thêm nhu cầu», căn tương tự (phía MG, lượt 1b, không đụng `renter/`)

### 6.0 Hiện trạng (đã đọc trên `a4eead1b`)
- `db/share.py:517` (trong `booking_pending_viewing`) tạo khách chỉ có tên + số, rồi đặt `phone_hidden=1` (`:518-520`). Bảng `clients` không có cột nguồn (`db/clients.py:21-45` `create_client`).
- Khách đặt lịch có số trùng khách sẵn có thì gắn vào khách cũ (`_resolve_booking_client`), không tạo mới.
- Nút «Đăng tìm liên môi giới» (`webapp/static/v3/pages-clients.js:136-138`) hiện theo `c.xbroker` từ `webapp/api_clients_deals.py:294-299` → `db/xbroker.py:295-304` `entry_state`, hàm này chỉ nhìn `match_count`. Khách không tiêu chí có `match_count=0` nên **nút vẫn hiện** (test đo: `xbroker = {"open_request_id": None}`).
- Máy chủ **đã** từ chối đăng yêu cầu rỗng: `post_xbroker_request` (`db/xbroker.py:226-228`) → `client_matchability_reason` (`db/matching.py:126-132`) trả `not_matchable` khi khách không có khu/ngân sách/số phòng (`client_is_matchable` `:114-123`). MG bấm nút → bị từ chối sau một chạm vô ích. Test `test_server_refuses_empty_xbroker_post` giữ luật này (đang xanh).
- Chưa có hàm "căn tương tự một căn": `grep similar` trong `db/` chỉ ra `photo_similarity.pair_score` (ảnh trùng, không phải gợi ý). Bộ khớp dùng lại được: `db/matching.py:748` `client_matches(broker_id, client, ...)` nhận một **dict khách**, xếp hạng căn gửi được của chính MG.

### 6.1 Nguồn khách (7a)
- Cột mới `clients.source TEXT` + `clients.source_listing_id TEXT` (migration trong `db/core.py`, chạy lại không sao).
- Giá trị: `share_booking` (đặt lịch qua /s/, kèm `source_listing_id` = căn đã đặt), `manual` (MG tự nhập ở bot/mini app; mặc định tham số `create_client(source="manual")`), `renter_bot`, `bridge`, `group`, `unknown`.
- Luật: **nguồn ghi một lần lúc tạo, không ghi đè**. Khách cũ đặt thêm lịch qua /s/ giữ nguồn cũ.
- Khách cũ (cột NULL): migration suy ngược `share_booking` khi có `share_bookings.viewing_id` → `viewings.client_id` trỏ tới khách (booking sớm nhất cho `source_listing_id`); không suy được → `unknown`. Không đoán `manual`.
- API: `_client_summary` (danh sách) và `get_client_api` (chi tiết) thêm `source`, `source_listing_id`, `source_listing_title` (căn bị xoá → `""`).
- Màn v3: dòng khách thêm hàng phụ: `share_booking` → `S1`; có tiêu chí → `S2`; không tiêu chí và không phải share_booking → `S3`. Chi tiết khách: cùng dòng dưới tên.

### 6.2 Khách chưa có nhu cầu (7b)
- `get_client_api` thêm `needs_requirements = not matching.client_is_matchable(client)`; khách đã huỷ giữ luật cũ (`xbroker=None`).
- `needs_requirements=True` → `xbroker = None` và màn hiện nút `S4` «Thêm nhu cầu» thay chỗ thẻ đăng tìm.
- Máy chủ giữ từ chối `not_matchable` (không cần code mới; test giữ).
- Bot = web: nơi bot đưa lối đăng tìm (grep `entry_for_client`, `entry_and_match_count`, `post_xbroker_request`) dùng cùng cờ.

### 6.3 «Thêm nhu cầu» điền sẵn (7c) — **KHANH BÁC 03/12, KHÔNG LÀM**
«Thêm nhu cầu» mở form trống. Các gạch đầu dòng dưới chỉ giữ để tra lịch sử. Riêng `requirement_from_listing`, nếu cần, chỉ là tiêu chí nội bộ của `similar_listings` (§6.4), không trả về màn, không điền form.
- (bỏ) Hàm logic `db/matching.py: requirement_from_listing(listing)` → `{district, ward, property_type, bedrooms, budget_min, budget_max}`: khu, loại, số phòng chép từ `parsed`; `budget_min = giá × 0,8`, `budget_max = giá × 1,2`, làm tròn 500.000đ (chờ §4.6). Giá dạng khoảng → giữa khoảng. Không có giá → bỏ hai trường giá.
- `get_client_api` thêm `requirement_prefill` = hàm trên với căn `source_listing_id` (nguồn khác: căn của lịch xem gần nhất), chỉ khi `needs_requirements`. **Không lưu**.
- Nút «Thêm nhu cầu» mở form sửa khách có sẵn (`/clients/:id/edit`, `pages-forms-client.js` F5) với các ô điền sẵn + dòng `S5`. MG bấm Lưu mới ghi (PUT `/api/client/{id}` có sẵn).

### 6.4 Căn tương tự trong kho của MG (7d)
- **Chỉ kho của chính MG (Khanh 03/12):** `client_matches(broker_id, ...)` đã chỉ xét căn của `broker_id`. Không thêm kho TrueNest, căn liên MG hay /kho. Test phải giữ: căn của MG khác giống hệt không bao giờ xuất hiện.
- Hàm `db/matching.py: similar_listings(broker_id, listing_id, *, limit=5, exclude_ids=())` = `client_matches(broker_id, {**requirement_from_listing(seed), "broker_id": broker_id, "status": "new"}, include_stale=False, ...)`, bỏ căn gốc + `exclude_ids`. **Không viết bộ khớp mới**: luật gửi được, độ mới, điểm khớp là của `client_matches`.
- `get_client_api` thêm `similar_listings` (≤ 5, chờ §4.7) chỉ khi `needs_requirements` và có căn gốc; mỗi mục cùng dạng dòng căn của màn Căn hợp. Có tiêu chí → rỗng (màn Căn hợp thường lo).
- Chi tiết khách: mục `S6` (≤ 5 dòng kiểu chat), nút `S7` mở **màn Chọn để gửi có sẵn** (`/clients/:id/matches`) với `?like=<listing_id>`; `GET /api/client/{id}/matches?like=` dùng `similar_listings` khi khách chưa có tiêu chí. Gửi qua đường gửi căn có sẵn.
- Đếm chạm: Trang chính → Quản lý khách → dòng khách = 2 chạm; bản đồ trang cập nhật.

### 6.5 Bốn trạng thái phần mới
Đang tải: skeleton hiện có + 3 dòng giả cho mục căn tương tự. Rỗng: không căn tương tự → ẩn mục, còn nút «Thêm nhu cầu». Lỗi mạng / 401: theo `UI.load` của màn chi tiết khách. Căn gốc đã xoá → form trống như cũ, không dòng `S5`.

### 6.6 Tệp đổi lượt 1b
`db/core.py` (migration), `db/clients.py`, `db/share.py` (truyền nguồn), `db/matching.py`, `webapp/api_clients_deals.py`, `webapp/static/v3/pages-clients.js`, `webapp/static/v3/pages-forms-client.js`, nơi bot đưa lối đăng tìm (grep), `docs/design/v3-page-map-2026-11-23.md`. Test: `tests/acceptance/viewingtime/test_client_source.py` + tầng nhanh + tầng 2.

## 7. Việc 8 — «Căn tương tự» trên trang /s/ (phía khách, lượt 3; đụng `webapp/share.py` + `share_text.py`, không đụng `renter/`)

### 7.1 Nguồn căn
- Chỉ căn của **chính MG sở hữu trang** (`page.broker_id`), qua `similar_listings` (§6.4): gửi được, chưa cũ, không phải đã thuê/xoá, không thuộc kho chung hay MG khác.
- Hạt giống: căn đầu của trang (trang một căn: chính căn đó). Loại mọi căn đã có trong `page.listing_ids`; trang gắn khách loại thêm căn đã gửi khách này (chờ §4.9).
- Tối đa **3 căn** (Khanh duyệt 03/12); 0 căn → không có mục.
- Khanh 03/12: **chỉ kho của MG**. Căn của MG khác chỉ tới khách qua bước (c) của `docs/spec/s-page-fallback-flow-2026-12-03.md`, khi khách đã nhập nhu cầu.

### 7.2 Luật lộ thông tin
Dùng đúng `_facts(row, n, lang)` của thẻ căn /s/ hiện có: giá kiểu bản địa, ảnh, khu vực công khai, thông số; không địa chỉ chính xác, không số chủ nhà, không mô tả MG chưa xác nhận (luật DESCSRC). Không thêm trường nào thẻ /s/ đang không hiện.

### 7.3 Danh sách gợi ý "đóng băng" theo trang
- Cột mới `share_pages.suggested_ids TEXT` (JSON) + `suggested_at REAL`. Tính lúc mở trang nếu rỗng hoặc cũ hơn 24 giờ; căn hết gửi được thì lọc khi hiện.
- Máy chủ chỉ nhận đặt lịch/báo sai cho `listing_ids ∪ suggested_ids` (đã lọc). Hiện `webapp/share.py:1667` (đặt lịch) và `:1750` (báo sai) chỉ nhận `listing_ids`. Không tin `listing_id` gửi lên ngoài hai tập này.

### 7.4 Giao diện
- Mục `R1` đặt dưới các căn MG chọn (trang nhiều căn: sau mục `more_homes`, `webapp/share.py:1487-1490`; trang một căn: cuối khung chi tiết, dưới form đặt lịch). Thẻ `_compact_card`, ảnh nhỏ `loading="lazy"`. Dòng phụ `R2`.
- Chạm thẻ → mở **chi tiết trên cùng trang** (thêm `view` như các căn hiện có), quay lại như chi tiết hiện có; không mở trang mới (giữ token, ngôn ngữ, localStorage đặt lịch).
- Đặt lịch căn gợi ý dùng lại `_booking_form` (§7.3 cho phép `listing_id`). Tin báo MG thêm dòng `B12` để MG biết khách chọn từ gợi ý.
- Nút so sánh (`cmpbtn`) không gồm căn gợi ý.

### 7.5 Bốn trạng thái
Trang render ở máy chủ: lỗi tính gợi ý → bỏ mục (ghi log), trang vẫn hiện; rỗng → không có mục; trang hết hạn → trang `invalid_token` hiện có; ảnh lỗi → khung ảnh dự phòng hiện có. Trang công khai không có 401.

### 7.6 Cổng đo hiệu năng (bắt buộc trước khi báo xong)
- Đo thời gian render `GET /s/<token>` ở máy chủ trên DB có một MG 200 căn, 20 lần, trước/sau: **p95 tăng ≤ 50 ms**; lần mở có `suggested_ids` còn hạn không gọi `client_matches`.
- Thêm ≤ 3 ảnh nhỏ, tải lười; khung đầu tiên 390px không đổi.
- Ghi số đo vào báo cáo lượt 3.

### 7.7 Tệp đổi lượt 3
`db/core.py` (cột `share_pages`), `db/share.py`, `webapp/share.py`, `webapp/share_text.py` (`R1`, `R2`, 5 thứ tiếng), `db/viewings.py` (`B12`). Test chấp nhận viết khi bắt đầu lượt 3.
