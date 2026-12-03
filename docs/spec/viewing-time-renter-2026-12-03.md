# Đặc tả VIEWINGTIME — lịch xem từ trang /s/: căn + giờ cho cả hai phía (03/12/2026)

Người viết: agent Opus (đặc tả + test chấp nhận). Đo trên main `a4eead1b`.
Câu chữ mới: `docs/spec/viewing-time-copy-2026-12-03.md` (CHỜ DUYỆT — chưa duyệt thì code dùng khoá câu, không tự viết câu).
Test chấp nhận lượt 1: `tests/acceptance/viewingtime/test_viewingtime_broker.py` (Codex không sửa tệp này).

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
  - Ngôn ngữ: theo `share_pages.lang` của trang khách đặt (`vi`/`en`; ko/zh/ru → `en`, chờ Khanh quyết có dịch thêm không).
  - Chỉ có khi viewing `scheduled` (đã chốt giờ). `pending`/`cancelled`/`done` → `None`.
- **Bot:** sau khi MG chốt giờ hoặc dời giờ (`_vw_card_action` nhánh `cf/cfh`, và nhánh lưu giờ mới của `rs`), bàn phím có thêm nút `InlineKeyboardButton(<nhãn B3>, copy_text=CopyTextButton(text))`. Không tự gửi gì cho khách.
- **API:** `_viewing_item` thêm `time_notice_text` (chuỗi hoặc `null`); phản hồi `POST /api/viewing/<id>/confirm` và `/reschedule` đã trả `viewing` nên tự có.
- **Màn v3 chi tiết:** nút phụ «Chép tin báo giờ» trong nội dung (không phải nút đáy), chỉ hiện khi `time_notice_text`; chép bằng `navigator.clipboard.writeText` như `pages-shares.js:9-12`, lỗi → hiện tin trong toast để chọn tay; rung `haptic.success` qua lớp bọc. Toast thành công ghi kênh (việc 6c).
- Dời giờ ⇒ tin chép mới tự đổi theo giờ mới (tính lúc đọc, không lưu).

### 1.5 Việc 6 — MG thấy khách muốn liên hệ kênh nào
(a) **Màn lịch + chi tiết:** `_viewing_item` thêm `contact_channel` (`call|zalo|telegram|whatsapp`, từ `share_bookings` mới nhất của viewing; viewing không từ /s/ → `null`) và `contact_link` = `released_contact_for_viewing(vid)["link"]` — **chỉ có sau khi số được mở** (`contact_released_at`), trước đó `null`; số điện thoại vẫn theo `contact_view` (ẩn tới khi MG xác nhận). Dòng lịch: nhãn kênh nhỏ cạnh tên khách (`Khách chọn Zalo`). Chi tiết: dòng "Liên hệ" + nút `Nhắn Zalo/WhatsApp/Telegram` mở `contact_link` qua `PF.openLink` (lớp bọc); kênh `call` không có nút (Telegram không mở `tel:`; mục C của CLAUDE.md — chưa thử máy thật).
(b) **Chọn sẵn «Gọi»** (`webapp/share.py:806-810`, `db/share.py:contact_channel` mặc định `call`): dữ liệu "call" lẫn giữa khách chọn thật và khách bỏ qua. **Điểm Khanh quyết** (§4). Số đo: DB bot Windows (`broker_bot.db`, chỉ đọc) có **0** dòng `share_bookings` → không đếm được tại máy này; DB staging chưa đọc (thiếu bằng chứng, không phải "không sao").
(c) Nút chép: nhãn và toast nhắc đúng kênh (`Chép tin gửi Zalo`; `call` → `Chép tin gửi SMS`). Nếu có `contact_link`, bot đặt nút `Nhắn <kênh>` ngay cạnh nút chép.

### 1.6 Bốn trạng thái (CLAUDE.md mục 13) — màn v3 đổi
| Màn | Đang tải | Rỗng | Lỗi mạng | 401 |
|---|---|---|---|---|
| `/viewings` | skeleton có ô ảnh 40×40 | giữ `emptyState` hiện có | `U3.loadError` hiện có | `UI.load` xử lý như hiện có |
| `/viewings/:id` | skeleton hiện có | "Không tìm thấy buổi xem" hiện có | như trên | như trên |
| Thành phần mới | ảnh lỗi tải → icon nhà; căn bị xoá → không hiện dòng căn, ô "Số căn" giữ số cũ | `homes` rỗng → "Chưa gắn căn" | chép lỗi → toast hiện nguyên tin | — |

### 1.7 Tệp đổi lượt 1
`db/viewings.py`, `webapp/api_clients_deals.py`, `webapp/server.py` (1 dòng), `broker_clients/feat_viewings.py`, `webapp/static/v3/pages-viewings.js`, `webapp/static/v3/*.css` nếu cần lớp mới, `docs/design/v3-page-map-2026-11-23.md` (nút mới, đếm chạm: Trang chính → Lịch xem → dòng = 2 chạm tới nút chép). Không đụng `renter/`, `webapp/share.py`, `share_text.py`.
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
- Tin Ember (`feat_share_guest.content`): dòng đầu thêm tên căn; vẫn không gửi chữ của MG, không số điện thoại; **địa chỉ chính xác chờ Khanh quyết** (§4).
- Bốn trạng thái phần /s/ mới: đang tải `r_bk_loading`, rỗng `r_bk_not_found`, lỗi mạng `r_bk_net` (có sẵn); trang /s/ không có 401 (trang công khai) → trang hết hạn dùng câu `invalid_token` sẵn có.

### 2.3 Việc 4 — nhắc khách trước giờ xem
- Sự kiện mới `remind` trong `share_guest.EVENTS`, cùng hàng đợi `renter_message_queue`, kind `sharenotice:booking`.
- Bộ chọn `share_guest.due_reminders(now)`: viewing `scheduled`, có booking đã gắn `renter_telegram_id` và `chat_started`, `scheduled_at - LEAD <= now < scheduled_at - 30 phút`, và **chốt giờ trước giờ nhắc** (`confirmed_at <= scheduled_at - LEAD`; chốt sát giờ thì tin xác nhận đã đủ, không nhắc). `LEAD` mặc định 2 giờ (§4).
- Chống trùng: mã `rmq:gn:` = băm `booking_id|remind|slot_at` (`INSERT OR IGNORE`, như `share_guest.py:72-73`) → mỗi giờ hẹn nhắc đúng một lần; MG dời giờ → giờ mới có mã mới, tin cũ bị `_still_true` loại vì `slot_at` lệch.
- Khách huỷ (`renter_cancelled_at`), MG huỷ/từ chối → `_still_true` loại, không gửi.
- Giờ yên lặng: `quiet_until(now)` > `scheduled_at - 30 phút` → bỏ nhắc (không gửi muộn).
- Múi giờ: mọi so sánh bằng epoch; hiển thị qua `vntime.VN_TZ` (máy Calgary không được ảnh hưởng — test đặt TZ máy khác VN).
- Chạy trong job `share_guest_tick` hiện có (mỗi phút), không thêm job.

### 2.4 Tệp đổi lượt 2
`db/core.py` (bảng + cột), `db/share.py`, `db/share_guest.py`, `webapp/share.py`, `webapp/share_text.py`, `renter/feat_renter.py`, `renter/feat_share_guest.py`, `renter/feat_renter_dispatch.py` (ảnh nhỏ §1.3), `reminders/feat_notify.py`. Test chấp nhận lượt 2 viết sau khi lượt 1 gộp (luật "viết test cho 2–3 lượt kế, không cả hàng chờ"); chạy kèm `tests/acceptance/renterui*`, `cb3`.

## 3. Thứ tự
1. Khanh duyệt câu chữ (bảng copy) + 5 điểm §4.
2. Lượt 1: §1.1 → §1.2 → §1.4 → §1.5 → màn v3 → ảnh 390px (lịch, chi tiết có/không ảnh, sáng/tối, 4 trạng thái) → Khanh duyệt ảnh.
3. Lượt 2 (sau khi phiên `renter/` gộp): §2.1 → §2.2 → §2.3 → §1.3.
4. Thử máy thật: nút `copy_text` (Bot API 7.11) trên iOS/Android/Desktop; preview ảnh nhỏ; deep link `start=bk_...` khi khách chưa từng mở Ember.

## 4. Điểm cần Khanh quyết
1. Nhắc khách trước **2 giờ** (đề xuất) hay 1 giờ? Có nhắc thêm tối hôm trước không?
2. Bỏ chọn sẵn «Gọi» trên form /s/ và bắt khách chọn kênh (đề xuất: bỏ — dữ liệu kênh hiện không phân biệt được "chọn" với "bỏ qua")? Thêm một bước chạm cho khách.
3. Tin Ember + thẻ /s/ sau khi chốt có ghi **địa chỉ chính xác** không, hay chỉ khu vực (như luật hiện nay R13: chỉ khu vực)? Tin chép của MG luôn có địa chỉ vì MG tự gửi.
4. Tin chép sẵn cho trang /s/ tiếng ko/zh/ru: dùng tiếng Anh (đề xuất) hay dịch đủ 5 thứ tiếng?
5. Ảnh nhỏ trong *tin báo đặt lịch* chấp nhận dời sang lượt 2 (vì tệp gửi nằm trong `renter/`)?

## 5. Chưa kiểm được
- Số khách bỏ qua ô kênh: DB Windows 0 booking; DB staging chưa đọc.
- `copy_text` trên máy Telegram cũ (nút không hỗ trợ hiển thị ra sao) — mục C.
- Ảnh `/media/...` có tới được Telegram để làm preview không (cần `public_base_url` đúng trên staging).
- Ảnh chỉ có `telegram_file_id` (không URL web) khi không có `photo_token` → `thumb` rỗng; route `/api/viewings` phải truyền `BOT_TOKEN`.
