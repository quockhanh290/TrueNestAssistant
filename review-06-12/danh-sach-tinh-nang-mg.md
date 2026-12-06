# Danh sách đủ tính năng một môi giới (MG) có thể dùng — để chọn thêm việc thử ngoài T1–T8 (06/12/2026)

Câu hỏi của Khanh: «sao chỉ có 8 việc cần thử?». Trả lời ngắn: 8 việc là nhóm giá trị cao + máy đo được ngay. Còn khoảng 60 tính năng khác mà MG có thể chạm vào; bảng dưới liệt kê hết, kèm đề xuất.

**Phạm vi quét (chỉ đọc, không chạy gì):**

| Nguồn | Đã quét hết? |
|---|---|
| 1. Bản đồ trang `docs/design/v3-page-map-2026-11-23.md` (128 dòng, mọi route MG /v3/..., đã đọc hết). Không có bản đồ trang mới hơn trong `docs/design/` (63 tệp; tệp mới nhất theo tên là `feetoggle-spec-2026-12-04.md`, `consent-gate-spec-2026-12-04.md`, không phải bản đồ) | Hết |
| 2. Lệnh bot MG: `bot.py:2853-2893` (CommandHandler) + `account/help_commands.py` (bảng lệnh) + `account/feat_menu.py:100` (set_my_commands) | Hết (30 lệnh, trừ admin) |
| 3. Trang Trợ giúp: nguồn chữ là `account/help_commands.py:25-313` (GROUPS, MODES, CATEGORIES) | Hết |
| 4. Nút callback: chỉ có 1 bộ điều phối `bot.py:1895-2550` (`_dispatch_callback`), có ~100 tiền tố. Gom theo nhóm, không liệt kê từng nút | Gom nhóm, chưa đọc thân từng nhánh |
| 5. Tin bot chủ động gửi MG: `db/core.py:1490-1501` (7 loại thông báo), `reminders/feat_notify.py`, `reminders/feat_remind_digests.py`, `reminders/feat_remind_viewings.py` | Đọc tên loại + hàm, chưa đọc nội dung câu |
| 6. Landing: `webapp/landing_template.html` (1 dòng, đã đọc hết); `docs/brand/` chỉ có hướng dẫn BotFather + ảnh bot, không có slide tính năng | Hết |

**Ba nhãn ở cột đo:** `đã xác minh` = tôi đọc dòng định nghĩa bảng/route trong code (tệp:dòng ghi kèm); `thiếu bằng chứng` = bảng có nhưng tôi chưa thấy chỗ ghi đúng sự kiện của tính năng đó; `chưa kiểm` = chưa mở code hoặc chưa xem dữ liệu staging. **Không dòng nào được kiểm bằng dữ liệu thật trên staging** (không ssh theo đề bài); «đã xác minh» chỉ nghĩa là có chỗ để đo trong schema, chưa nghĩa là đã có số.

**Ghi chú nền:**
- Có một cổng chung chạy TRƯỚC T1 cho mọi MG: đồng ý Điều khoản (`/v3/terms`, `consent_gate`) và cổng nhóm thử nghiệm (`/v3/groupgate`, GROUPGATE 05/12). Hai cổng này không nằm trong T1–T8 nhưng ai cũng đi qua.
- Trang Trợ giúp ghi 3 chế độ là «Sắp có»: `@bot` gõ trong mọi chat, Gọi `@bot` trả lời khách, Thư ký trong chat riêng (`help_commands.py:78`). Landing cũng ghi «sắp có». Code của chúng có đăng ký trong bot (`bot.py:2888`, `feat_secretary.register`) nhưng nhãn đang «chưa lên chính thức» → không đưa vào thử.
- Gói: `s_stock` (trang /m/), `templates`, `fb_multilang`, `broadcast` (liên MG), `match_notice` là Premium theo `db/gate.py:47-61`; `bridge` đã chuyển Miễn phí (05/12). Trong PILOT_MODE MG có được dùng các tính năng Premium hay không là **chưa kiểm** (chưa đọc `pilot_mode`).

## Bảng tính năng

Cột «Landing»: có / không / «sắp có». Cột «Đo»: bảng hoặc dấu vết + nhãn. Viết tắt đường vào: BM = bot MG, App = mini app /v3.

### Nhập căn (14)

| # | Tính năng | Lối vào | Trong T? | Landing hứa? | Máy tự đo được? (bảng / dấu vết) | Đề xuất đợt 1 |
|---|---|---|---|---|---|---|
| 1 | Chuyển tiếp / dán bài đăng (chữ + ảnh) vào bot, bot tóm thẻ căn | BM chat | T1 | Có (b1) | Có: `intake_events` (kind, door, received_at) `db/core.py:84`. đã xác minh (schema) · chưa kiểm (có hàng thật chưa) | Có (đã trong T1) |
| 2 | Xác nhận «Đúng rồi» / sửa thẻ căn; trả lời ≤2 câu hỏi thiếu | BM nút `cfm:`, `guided:`, `ed:` (`bot.py:2041-2060, 2415-2459`) | T2 | Có (b1, «1–2 chạm») | Một phần: `intake_events.callback_data` + `tg_listings` `core.py:48`. đã xác minh (schema) · thiếu bằng chứng (số lần sửa/thẻ chưa có cột riêng) | Có (đã trong T2) |
| 3 | Gửi ảnh lẻ / album, ghép ảnh vào đúng căn | BM chat ảnh; nút `photos:`, `addphoto:` | không (T1 có ảnh nhưng không đo riêng) | Không | `intake_events` kind=photo; `pending_album_photos` `db/pending_albums.py:13`; `photo_upload_retries`. đã xác minh (schema) | Không riêng: gộp vào T1 |
| 4 | Forward lại căn cũ: bot nhận ra căn trùng, chỉ rõ đổi gì, MG chọn cập nhật tất cả / giữ riêng / từng trường | BM nút `dup:`; App `/dupupdate/:id` | không | Có (m3) | `listing_duplicate_holds` `db/core.py:181`, `db/listing_dupupdate.py:16`. đã xác minh (schema) · chưa kiểm (log) | **Có**: MG nào cũng forward lại căn cũ; landing hứa |
| 5 | Sửa tin đã đăng (giá, ảnh, trường) | BM `/edit`, App `/listings/:id/edit` | T2 một phần | Không | `tg_events` `core.py:74`, `listing_refresh_log` `core.py:1576`. thiếu bằng chứng | Không riêng |
| 6 | Mặc định khi đăng căn (cọc, thuê tối thiểu, thú cưng, ngày trống) | BM `/macdinh`; App `/settings/defaults` | không | Không | `broker_listing_defaults` `db/listing_defaults.py:27`. đã xác minh (schema) | **Có**: một lần cấu hình, bot bớt hỏi → MG thấy ngay |
| 7 | Điểm chất lượng 0–100 + chỉ ra mục thiếu, nhắc khi điểm tụt | App chi tiết căn; thông báo `notify_quality` | không | Có (m4) | Điểm lưu trong `tg_listings` (chưa xác nhận cột); `notify_quality` `core.py:1490`. thiếu bằng chứng | Có (rẻ, MG tự thấy) |
| 8 | Bài đăng đa ngôn ngữ Việt/Anh/Trung/Hàn/Nga: chọn kênh, xem trước, sao chép | App `/listings/:id/post`; BM nút `write:` (`bot.py:1983-1987`) | không | Có (f4) | `listing_translations` `db/translations.py:21`, `desc_drafts` `rawdesc.py:1254`. đã xác minh (schema). Trung/Hàn/Nga là Premium (`fb_multilang`) | **Có** (Việt/Anh miễn phí); Trung/Hàn/Nga chỉ nếu pilot mở Premium |
| 9 | Tin cũ: nhắc >7 ngày xác nhận «còn trống / đã thuê»; >60 ngày ẩn khỏi danh sách gửi; công tắc «Hiện cả căn cũ» | BM tin nhắc `stale:`, `rented:`, `refresh:`; App | không | Có (b4) | `stale_review_rounds` `db/stale_review.py:14`, `tg_events`. đã xác minh (schema). Cần căn cũ >7 ngày nên **không đo được trong tuần 1** | Không đợt 1 (chưa đủ tuổi); để đợt 2 |
| 10 | Đổi trạng thái / xóa / ẩn căn | BM nút `setstatus:`, `delete:`; App chi tiết căn | không | Không | `tg_events` `core.py:74`. đã xác minh (schema) | Không riêng |
| 11 | Nhập căn bằng form web (thay vì chat) | App `/listings/new` | không | Không | `tg_listings.door`/nguồn (chưa kiểm cột) | Không: trùng ý T1 |
| 12 | «Cần xem»: hộp việc chờ (ảnh chờ chọn bài, bài chưa xác nhận) | App `/canxem` | không | Không | `pending_asks` `db/pending_asks.py:26`, `quiet_photo_holds`. đã xác minh (schema) | Không riêng (MG gặp tự nhiên trong T1) |
| 13 | Báo tin xấu / phạt tin sai | BM `rpt:` (`bot.py:2157-2162`) | không | Không | `listing_reports` `core.py:1607`, `report_penalties` | Không: chủ yếu admin xử lý |
| 14 | Thêm ảnh sau, xóa ảnh | BM `/skip`, `/huy`, `photos:` | không | Không | chưa kiểm | Không |

### Khách (8)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 15 | Nhập khách mới (dán/gõ nhu cầu hoặc form) | BM `clients:addmode:`; App `/clients/new` | T3 | Có (m2) | `clients` `db/core.py:223`. đã xác minh (schema) | Có (đã trong T3) |
| 16 | Sửa khách, đổi trạng thái, ghi chú, xóa | BM `client:*`; App `/clients/:id/edit` | T3 một phần | Không | `clients` (status). đã xác minh (schema) | Không riêng |
| 17 | Lưu khách → báo căn khớp; lưu căn → báo khách khớp (hai chiều) | tự động; thông báo `notify_match` | T3 (một phần) | Có (m1, m2) | `match_notifications` `core.py:1451`, `match_requests` `core.py:322`. đã xác minh (schema). `match_notice` là Premium | **Có**: đây là phần giá trị lớn nhất, nên tách thành dòng đo riêng (T3 chỉ đếm khách nhập) |
| 18 | Danh sách khách, lọc, «Yêu cầu đang tìm» | BM `/clients`; App `/clients` | không | Không | không có sự kiện riêng. thiếu bằng chứng | Không |
| 19 | Căn tương tự cho khách chưa có nhu cầu (VIEWINGTIME 1b) | App `/clients/:id` → `/clients/:id/matches?like=` | không | Không | chưa kiểm | Không |
| 20 | Nút «Không có căn hợp» (từ chối khách nhận được) | BM `nofit:` (`bot.py:2871`) | không | Không | `lead_declines` `db/lead_decline.py:24`. đã xác minh (schema) | Không: cần khách thật |
| 21 | Thống kê ghép căn `/matchstats` | BM | không | Không | chưa kiểm | Không |
| 22 | Dashboard (ô số liệu + vành trạng thái) | App `/dashboard` | không | Không | chưa kiểm | Không |

### Gửi khách (8)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 23 | Chọn nhiều căn rồi gửi cho một khách (màn Chọn để gửi) | App `/send/clients`, `/send/review`, `/matches` | T4 (gộp) | Có (m1) | `share_pages` `db/core.py:419`. đã xác minh (schema) | Có (đã trong T4) |
| 24 | Trang /s/ cho khách: ảnh, giá, bản đồ, liên hệ MG, form đặt lịch; khách tự đổi ngôn ngữ | link `/s/<token>` | T4 | Có (f3) | `share_pages`, `share_contact_clicks` `db/broker_contacts.py:250`, `kho_events`. đã xác minh (schema) · thiếu bằng chứng (lượt mở) | Có (đã trong T4) |
| 25 | «Căn đã gửi»: xem/hủy/mở trang đã gửi, 5 trang gần nhất | BM `/shares`; App `/shares` | không | Không | `share_pages`. đã xác minh (schema) | Không riêng |
| 26 | Mẫu tin nhắn gửi khách (có sẵn + tự thêm) | BM `/templates`; App `/tools/templates` | không | Không | `templates` `core.py:312`. đã xác minh (schema). Premium | Không (Premium, MG ít dùng trong tuần 1) |
| 27 | Chép tin soạn sẵn theo ngôn ngữ của khách | App chi tiết căn | không | Có (m1) | chưa kiểm | Không riêng: gộp T4 |
| 28 | Gõ `@bot` ở mọi chat ra căn dạng dòng | inline | không | «Sắp có» | chưa kiểm | **Không**: chưa lên chính thức |
| 29 | Gọi `@bot` trả lời khách trong chat | Guest | không | «Sắp có» | chưa kiểm | **Không** |
| 30 | Thư ký trong chat riêng (Business) | Secretary | không | «Sắp có» | `business_connections` `db/secretary.py:73`. đã xác minh (schema) | **Không** |

### Lịch xem (6)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 31 | Tạo lịch xem tay (khách, căn, ngày giờ) | BM nút `vw:`; App `/viewings/new` | T5 | Có (v1) | `viewings` `db/core.py:264`. đã xác minh (schema) | Có (đã trong T5) |
| 32 | Khách đặt lịch trên trang /s/ → MG xác nhận / đổi giờ / từ chối | thông báo `notify_booking`; App `/viewings/:id` | T5 | Có (f3) | `share_bookings` `core.py:437`. đã xác minh (schema) | Có (đã trong T5) |
| 33 | Khách thuê (bot Ember) gửi giờ rảnh, MG chốt giờ | App `/viewings` tab «Chờ chốt» | T5 một phần | Có (v1) | `pair_events` kind `times_sent`, `viewing_confirmed` `db/pair_events.py:20,33,39`. đã xác minh. **Cần khách thuê thật** | Không (cần khách thật) |
| 34 | Nhắc lịch xem trước giờ + tin báo giờ chép cho khách | tự động `notify_viewing`; nút «Chép tin báo giờ» | T5 (tin nhắc) | Có (v2) | `reminder_log` `core.py:458`. đã xác minh (schema) | Có (đo bằng `reminder_log`, MG chỉ cần nhận) |
| 35 | Ghi kết quả buổi xem từng căn (Chốt / Sắp chốt / Cân nhắc / Loại); «Khách không đến» | BM tin hỏi sau buổi xem; App `/viewings/:id/outcome` | không | Có (v2) | `deal_outcomes` `core.py:1145`, `deal_outcome_messages` `db/deal_outcome.py:276`. đã xác minh (schema) | **Có**, ngay sau T5 (nối tiếp, MG thấy bot hỏi) |
| 36 | Lịch hôm nay trên trang chính; lịch sắp tới | App `/`, `/viewings`; BM `/viewings` | không | Không | không sự kiện riêng. thiếu bằng chứng | Không |

### Chốt / deal (5)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 37 | Ghi giao dịch (khách, căn, giá, ngày dọn vào) | App `/deals/new` (từ buổi xem đã xong) | không | Có (v2) | `deals` `db/core.py:286`, `deal_audit` `core.py:1103`. đã xác minh (schema) | **Có** nếu MG có thật deal; giá trị cao, nhưng chưa chắc tuần 1 có |
| 38 | Hoa hồng theo tháng | BM `/commission`; App `/deals` | không | Không | `deals`. đã xác minh (schema) | Không |
| 39 | Nhắc ghi giao dịch bị sót (khách báo đã cọc, 3 ngày MG chưa ghi) | tin bot ops → MG | không | Không | `pair_events` kind `deal_check_answered`; `dealgap-spec-2026-12-01.md`. chưa kiểm (đã bật chưa) | Không (cần deal thật) |
| 40 | Phí quá hạn / gửi bill / chặn đăng tin (DEBTGATE) | App `/pay` | không | Không | `debt_held_drafts` `db/debtgate.py:13`, `feeblock_debt_state`. đã xác minh (schema) | **Không**: giai đoạn thử miễn phí, chưa có nợ |
| 41 | Điều khoản nhận khách TrueNest (đồng ý khi cần) | App `/terms`; nút bot «Xem điều khoản» | không (nhưng MG nào cũng gặp) | Không | `broker_terms_acceptance` `db/broker_terms.py:24`, `broker_consent` `db/consent.py:18`. đã xác minh (schema) | Đã nằm trên đường đi; **nên đo tỉ lệ MG kẹt ở bước này** |

### Liên MG (4)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 42 | Đăng tìm liên MG (ẩn tên + số khách) | BM `client:xpost:`; App `/clients/:id` | T6 | Có (m5) | `xbroker_posts` `db/xbroker.py:34`. đã xác minh (schema) | Có (đã trong T6) |
| 43 | Nhận yêu cầu từ MG khác, đề xuất căn | BM `mresp:`, `xnudge:`; App `/xbroker` (tab «Gửi tới tôi») | T6 một phần | Có (m5) | `match_responses` `core.py:342`. đã xác minh. **Cần ≥2 MG cùng thử** | Không đợt 1 (cần nhiều MG) |
| 44 | Bảng đề xuất, thả tim, Xác nhận → mở liên hệ hai bên | App `/xbroker/board/:id` | T6 một phần | Có (m5) | `xbroker_shortlist` `db/xbroker_confirm.py:33`, `match_contact_events` `:41`. đã xác minh. Cần nhiều MG | Không đợt 1 |
| 45 | Xin coi căn của MG khác | BM/App (XBROKER2) | không | Không | chưa kiểm | Không |

### Cầu Zalo / WhatsApp (5)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 46 | Lấy mã + nối Zalo (QR trên máy tính, «Mở Zalo» trên điện thoại) | BM `/linkzalo`; App `/settings/bridges` | T7 | Không (b1 chỉ nói «chuyển tiếp từ Zalo») | `zalo_links` `db/zalo.py:14`, `zalo_pairing_codes`. đã xác minh (schema) | Có (đã trong T7) |
| 47 | Nối WhatsApp | BM `/linkwhatsapp` | T7 | Không | `wa_links` `db/whatsapp.py:33`. đã xác minh. Số WA thử của Meta chỉ nhắn 5 số (kế hoạch) | Có (đã trong T7) |
| 48 | Chuyển tiếp bài trên Zalo/WA vào bot; gõ `LUU` lưu ngay, `BO` bỏ; trả lời bằng số | Zalo/WA | T7 | Không | `bridge_sessions` `db/bridge.py:40`, `bridge_relay_out`, `bridge_source`. đã xác minh (schema) | Có (đã trong T7) |
| 49 | Hủy liên kết (`/unlinkzalo`, `HUY LINK`) | BM + Zalo/WA | không | Không | `zalo_links`. đã xác minh | Không |
| 50 | Hỏi-đáp bot chuyển về Zalo/WA; nhắc nối cầu | tự động | T7 một phần | Không | `bridge_link_reminders` `db/bridge_links.py:172`. đã xác minh | Không riêng |

### Trang cá nhân /m/ và kho công khai (4)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 51 | Trang kho riêng của MG `/m/<tên>`: trust line, ẩn căn, nhóm căn, xác minh SĐT | App `pages-broker-page.js`; `/m/<tên>` | không | **Không** (landing không nhắc /m/) | `broker_pages` `db/broker_page.py:44`, `broker_page_views` `:89`, `broker_page_share` `:96`. đã xác minh (schema). Premium (`s_stock`) | Không đợt 1: Premium, landing chưa hứa; để khi pilot bật gói |
| 52 | Ẩn/hiện từng căn trên /m/ | App `/listings` (nút ẩn) | không | Không | `broker_page_hidden` `:64`. đã xác minh | Không (phụ thuộc #51) |
| 53 | Khách lưu căn từ /m/ → bot khách | `/m/<tên>/shortlist` | không | Không | `renter_shortlist` `db/renter.py:150`. chưa kiểm | Không |
| 54 | Kho tin công khai `/kho`: căn của MG đã duyệt vào kho chung | link `/kho` | không | Có (nút CTA «Xem kho tin») nhưng hướng người thuê | `kho_events` `db/kho_metrics.py:40` | Không: hướng người thuê |

### Nhóm Telegram của MG (3)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 55 | Thêm bot vào nhóm môi giới có sẵn: ai đăng, thẻ về chat riêng người đó; bot im trong nhóm | thêm bot vào nhóm | không (T1 chỉ nói chuyển tiếp) | Có (b1 «hoặc thêm Daisy vào nhóm») | `group_memberships` `db/core.py:154`, `group_post_seen` `:161`, `group_listing_origin` `:170`. đã xác minh (schema) | **Có**: MG ở nhóm Telegram đăng nhiều nhất; không cần làm gì thêm sau khi thêm bot. Chỉ MG đã bấm Start mới nhập được (`help_commands.py:106`) |
| 56 | Mời MG khác (`/moi`) + xem tiến độ mời | BM `/moi` | không | Không | `referrals` `db/core.py:1653`. đã xác minh (schema) | Không: dễ lệch mục tiêu thử |
| 57 | Cổng nhóm thử nghiệm (chỉ MG trong nhóm mới dùng được) | tự động | cổng nền | Không | `broker_group_status` `db/group_status.py:9`. đã xác minh | Không (hạ tầng) |

### Cài đặt / Premium / thông báo (10)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 58 | Chọn 1 trong 4 bộ màu + 4 kiểu danh sách căn | App `/settings` | không | Không | Lưu CloudStorage/localStorage, **máy chủ không thấy**. thiếu bằng chứng | Không đo; hỏi miệng trong 3 câu |
| 59 | Thông tin liên lạc (Telegram/Zalo/WhatsApp, bật hiện trên trang /s/) | BM `/contacts`, `/phone`; App `/settings/contacts` | không (T4 phụ thuộc) | Không | `share_contact_clicks` `broker_contacts.py:250`. đã xác minh | **Có**: nếu thiếu thì trang /s/ không có nút liên hệ; nên nhắc trong T4 |
| 60 | Hồ sơ, xưng hô (anh/chị/bạn), tên hiển thị | App `/profile/edit`; onboarding `onboard:` | không (đường vào) | Không | `brokers` `core.py:28`. đã xác minh | Không riêng |
| 61 | Bật/tắt 7 loại thông báo + giờ yên lặng | BM `/thongbao`; App `/profile/notifications` | không | Không | `brokers.notify_*` `db/core.py:1490`. đã xác minh | Không riêng |
| 62 | Bản tin sáng / trưa / tối (việc hôm nay, khách, tin cũ, số cầu) | tự động `notify_digest` | không | Không | `reminder_log` `core.py:458`, `reminders/feat_remind_digests.py`. đã xác minh | **Có** (MG chỉ cần đọc): hỏi «tin sáng có ích không» |
| 63 | Nhắc việc tồn (khách chưa xử lý, tin cũ) | tự động `notify_followup` | không | Không | `reminder_log`; `reminders/feat_remind_backlog.py`. đã xác minh | Không đợt 1 (cần ngày trôi) |
| 64 | Gói / nâng cấp Premium | BM `/premium`; App `/profile/upgrade` | không | Không | `premium_requests` `core.py:373`. đã xác minh | **Không**: đang «miễn giai đoạn thử» |
| 65 | Trợ giúp (4 danh mục, tất cả lệnh) | BM `/help`; App `/help` | không | Không | không có sự kiện. thiếu bằng chứng | Không riêng (nên xem MG có tự mở không) |
| 66 | Đổi ngôn ngữ app sang English | App Cài đặt (BROKEREN, 03/12) | không | Không | chưa kiểm (chưa mở code) | Chưa quyết: hỏi phiên BROKEREN còn hoạt động không |
| 67 | Thông báo «Tin từ TrueNest» (mặc định tắt) | App `/profile/notifications` | không | Không | `notify_news` `core.py:1516`. đã xác minh | Không |

### Khác (3)

| # | Tính năng | Lối vào | Trong T? | Landing? | Đo | Đề xuất |
|---|---|---|---|---|---|---|
| 68 | Hạn mức AI cho tài khoản mới; chống gửi dồn (>60 tin/phút) | tự động | nền | Không | `ai_budget_overrides` `db/ai_budget_overrides.py:17`; flood `bot.py:2630`. đã xác minh | Không (nhưng đang chặn T1: kế hoạch ghi phải nâng trần trước giờ mời) |
| 69 | Ba câu phản hồi cuối tuần | khảo sát | T8 | Không | tay | Có (đã trong T8) |
| 70 | Lệnh admin/thử (`/approve`, `/testtier`, `/pilotmode`, `/metrics`, `/deallog`, `/baocao`) và cả nhóm `/admin*` | App `/admin*`; BM | không | Không | các bảng `ops_*`, `settings_audit`, `kho_review_*` | **Không**: chỉ admin |

## Tổng số tính năng theo nhóm (70 dòng)

| Nhóm | Số |
|---|---|
| Nhập căn | 14 |
| Khách | 8 |
| Gửi khách | 8 |
| Lịch xem | 6 |
| Chốt / deal | 5 |
| Liên MG | 4 |
| Cầu Zalo / WhatsApp | 5 |
| Trang /m/ và kho công khai | 4 |
| Nhóm Telegram của MG | 3 |
| Cài đặt / Premium / thông báo | 10 |
| Khác | 3 |
| **Tổng** | **70** (trong đó 17 dòng đã thuộc T1–T8 hoặc một phần, 3 là «sắp có», 1 là chỉ admin) |

Lưu ý đếm: đây là đếm theo «việc người dùng nhận ra», không phải theo số route (bản đồ trang có ~60 route MG + 20 route admin) hay số callback (~100).

## Đề xuất thêm vào đợt 1 (tối đa 8, xếp ưu tiên)

| Ưu tiên | Việc thêm | Vì sao | Cách đo | Điều kiện / rủi ro |
|---|---|---|---|---|
| 1 | **Thêm bot vào nhóm Telegram của MG** (#55) | Cách nhập căn nhiều nhất mà MG không phải làm gì; landing hứa; MG đã ở nhóm sẵn | `group_post_seen`, `group_listing_origin` `db/core.py:161,170` | Chỉ MG đã bấm Start; cổng nhóm (GROUPGATE) phải cho phép |
| 2 | **Forward lại căn cũ → cập nhật, không tạo bản sao** (#4) | Landing hứa; MG forward lại bài là thường; thử cả luật trùng | `listing_duplicate_holds` `core.py:181` | Cần MG có 1 căn đã lưu rồi forward lại |
| 3 | **Ghi kết quả buổi xem** (#35) và, nếu có deal, **ghi giao dịch** (#37) | Landing hứa chuỗi «xem → hỏi kết quả → ghi giao dịch»; là cuối chuỗi mà T1–T8 chưa chạm | `deal_outcomes` `core.py:1145`, `deals` `core.py:286` | Phụ thuộc T5; MG thử lịch tự đóng vai khách thì chỉ thử được nút, không được số thật |
| 4 | **Khớp khách ↔ căn hai chiều** tách riêng khỏi T3 (#17) | Kế hoạch gọi đây là «giá trị lớn nhất» nhưng T3 chỉ đo «nhập khách» | `match_notifications` `core.py:1451` | Cần ≥1 căn + ≥1 khách trong cùng khu/giá |
| 5 | **Bản tin sáng + nhắc lịch xem** (#62, #34) | MG chỉ nhận và đọc; hỏi «có ích không» | `reminder_log` `core.py:458` | Bản tin sáng chỉ gửi vào giờ đặt; cần chờ 1 ngày |
| 6 | **Mặc định khi đăng căn `/macdinh`** (#6) | Một lần cấu hình, MG thấy bot bớt hỏi ở T1 | `broker_listing_defaults` `db/listing_defaults.py:27` | Chạy trước T1 sẽ giảm câu hỏi lại |
| 7 | **Bài đăng đa ngôn ngữ** (#8, chỉ Việt/Anh) | Landing hứa; một chạm; MG tự kiểm câu chữ | `desc_drafts` `db/rawdesc.py:1254`, `listing_translations` | Trung/Hàn/Nga là Premium: chưa kiểm pilot có mở |
| 8 | **Điểm chất lượng tin + mục thiếu** (#7) | Landing hứa; gần như miễn phí để thử | cột điểm ở `tg_listings` (chưa xác nhận) | Đo yếu; chủ yếu để hỏi cảm nhận |

Không đưa thêm vào: **đo tỉ lệ MG kẹt ở Điều khoản / cổng nhóm** (#41, #57) — đây là việc để máy theo dõi, không bắt MG làm gì.

## Tính năng KHÔNG nên đưa vào đợt 1

| Tính năng | Lý do |
|---|---|
| `@bot` inline, Guest, Secretary (#28–30) | Chính trang Trợ giúp và landing ghi «Sắp có»; mời thử là hứa chưa giao |
| Phí quá hạn / bill / `/pay` (#40), Gói Premium (#64) | Giai đoạn thử miễn phí, không có nợ để thử |
| Trang /m/, ẩn căn, chia sẻ /m/ (#51–53) | Premium (`s_stock`), landing không hứa; chưa kiểm pilot mở Premium chưa |
| Mẫu tin nhắn, bài đăng Trung/Hàn/Nga (#26, #8 phần Premium) | Premium |
| Liên MG phía nhận + bảng đề xuất (#43–44) | Chỉ có nghĩa khi ≥2 MG cùng thử cùng lúc, cùng khu |
| Tin cũ >7/60 ngày (#9), nhắc việc tồn (#63) | Cần tuổi dữ liệu, tuần đầu chưa có |
| Lệnh/trang admin (#70), cổng nhóm, hạn mức AI | Chỉ Khanh dùng; hạn mức AI là việc phải làm trước giờ mời |
| Chọn bộ màu / kiểu danh sách (#58) | Máy chủ không thấy; hỏi miệng nếu cần |
| Đổi ngôn ngữ English (#66) | Chưa kiểm còn hoạt động; không bắt MG Việt thử |

## Việc còn thiếu bằng chứng, nên kiểm trước khi chốt (chưa làm vì đề bài chỉ đọc code)
- Có hàng thật trong các bảng ở cột «Đo» trên staging hay không (tôi chỉ xác minh schema, không ssh).
- `pilot_mode` có mở tính năng Premium cho MG thử hay không (quyết định #8, #26, #51).
- Trang Quản trị theo dõi T1–T8 (agent đang làm, kế hoạch 5.3) đo được bao nhiêu trong bảng trên; nếu nó chỉ đọc `intake_events`, `clients`, `share_pages`, `viewings`, `xbroker_posts`, `zalo_links`/`wa_links` thì các đề xuất 1–8 cần thêm: `group_post_seen`, `listing_duplicate_holds`, `deal_outcomes`, `match_notifications`.
- Điểm chất lượng tin nằm ở cột nào của `tg_listings`.
