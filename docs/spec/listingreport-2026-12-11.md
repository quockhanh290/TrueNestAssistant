# Đặc tả: báo cáo hiệu quả từng căn + báo cáo trang cá nhân `/m/` (LISTINGREPORT, 11/12/2026)

Người viết: Opus (đặc tả có luật nghiệp vụ, phân quyền, bảng dữ liệu). Người code: agent khác, làm theo tài liệu này.
Test chấp nhận: viết riêng theo mục 9 (chưa có), đặt ở `tests/acceptance/listingreport/`. Người code không sửa, đổi tên,
bỏ qua hay đánh dấu xfail test chấp nhận nào; thấy test sai thì dừng lại và báo tệp:dòng kèm lý do.

Nguồn sự thật (Khanh duyệt 11/12/2026):
- `ui/mock-listingreport-2026-12-11/README.md` (quyết định, luật, ngưỡng, câu hỏi đã trả lời).
- `ui/mock-listingreport-2026-12-11/shoot.py` (thẻ trong chi tiết căn + màn báo cáo căn, ảnh 01–16) và `shoot_m.py`
  (báo cáo trang cá nhân, ảnh m01–m13): bố cục và câu chữ đã duyệt. Khi README và script lệch nhau, script là bản mới
  hơn (chụp sau cùng); các chỗ lệch ghi ở mục 11.
- Luật giao diện: `CLAUDE.md` gốc repo (v3, bốn trạng thái, ≤ 2 chạm, màu chỉ qua `tokens.css`, `api2.js`, lớp bọc nền tảng).

Ba nhãn dùng trong tài liệu: **[ĐXM]** đã xác minh trên code (kèm tệp:dòng, đọc ngày 11/12 trên worktree
`friendly-leakey-ec49ba`, commit `4e8bd645`) · **[TBC]** thiếu bằng chứng · **[CK]** chưa kiểm.
Không có con số đo nào trong tài liệu này; mọi số trong ảnh mẫu là số bịa.

---

## 0. Phạm vi

**Làm lần này (4 màn + 1 mục):**

| # | Màn | Route v3 | startapp đề xuất | Ảnh mẫu | Chạm từ trang chính |
|---|---|---|---|---|---|
| A | Thẻ «Hiệu quả của căn» trong chi tiết căn, **thay hẳn** mục «Hoạt động» | `/listings/:id` (có sẵn) | `l_<12 hex>` (có sẵn) | 01–05, 11, 15 | 2 (Quản lý căn › căn) |
| B | Màn «Hiệu quả của căn» (báo cáo từng căn) | `/listings/:id/report` | `lr_<12 hex>` | 06–10; m12–m13 (căn chưa ai xem) | 3 (xem thêm, không phải hành động; README dòng 120) |
| C | Lối vào «Hiệu quả trang» trong màn Trang Môi giới cá nhân + màn «Hiệu quả trang cá nhân» | lối vào trong `/settings/kho`; màn `/settings/kho/report` | `mrep` | m01–m08 | 1 (chip «Trang cá nhân») / 2 («Xem báo cáo trang») |
| D | Màn «Hiệu quả từng căn», lọc Lượt xem / Liên hệ / Chưa ai xem | `/settings/kho/report/listings` và `/settings/kho/report/listings/cold` (lọc sẵn «Chưa ai xem») | `mrl`, `mrl_cold` | m09–m11 | 3 |
| E | Mục «Vì sao chưa ai xem?» trong màn B khi căn không ai mở 14 ngày | trong `/listings/:id/report` | — | m12–m13 | 3–4 |

Đếm chạm: hành động thường dùng (Gọi, Sửa giá, Gửi khách) không đổi số chạm hiện có; các màn báo cáo là màn «xem
thêm». Thêm màn thì cập nhật `docs/design/v3-page-map-2026-11-23.md` (hàng mới cho B, C, D).
[ĐXM] chip «Trang cá nhân» trên trang chính mở `/settings/kho`: `webapp/static/v3/pages-hub.js:193-194`.
[ĐXM] bảng startapp nằm ở `webapp/static/v2/router.js:746-749` (hàm `fromStartParam`); mã `l_` đã có (dòng ~786).
startapp chỉ chữ thường, số, gạch dưới; `lr_` dùng 12 hex của mã căn `tg:` như `le_` (`router.js` dòng ~779).

**Ngoài phạm vi:** Dashboard (giữ nguyên số và luật H7, trừ chỗ mục 2.9 nói rõ), trang `/kho`, bot (không thêm tin
nhắn báo cáo), trang khách `/s/` và `/m/` không đổi giao diện (chỉ thêm ghi sự kiện), bản tiếng Anh câu chữ (lượt sau).

---

## 1. Hiện trạng code (đọc 11/12)

| Chỗ | Hiện trạng | Nhãn |
|---|---|---|
| Mục «Hoạt động» trong chi tiết căn | `activityBlock`: «Đã gửi N lần · N lượt xem trang · N lịch hẹn», ẩn khi cả ba bằng 0; cùng mục có khung `data-bookings` (danh sách đặt lịch) | [ĐXM] `webapp/static/v3/pages-listings.js:817-823, 866-867` |
| Nguồn số «Hoạt động» | `listing_activity`: «Đã gửi» = số LINK chứa căn (không phải số khách); «lượt xem trang» = cộng `share_pages.view_count` của mọi link chứa căn | [ĐXM] `db/listing_rules.py:98-133`; `webapp/api.py:576-585` |
| `view_count` thổi phồng | tăng mỗi lần trang `/s/` được phục vụ, kể cả bot xem trước và môi giới tự mở; link nhiều căn cộng cho mọi căn | [ĐXM] `webapp/share.py:2429-2435` (`bump_view=True`), `db/listing_rules.py:118-123` |
| Bộ đếm phễu H7 | `funnel_opens` (ngày VN, token, căn, nguồn `s`/`m`, số lượt); chống trùng 30 phút theo (token, khách) trong `funnel_recent` | [ĐXM] `db/funnel.py:31, 53-65, 91-120` |
| Khoá khách | `visitor_key` = sha256(muối NGÀY \| IP \| UA)[:16]; muối đổi mỗi ngày VN, muối cũ bị xoá | [ĐXM] `db/funnel.py:75-88` |
| Lượt mở `/s/` | bỏ bot/không UA (`is_crawler`) và `?own=1`; link một căn ghi mã căn, link nhiều căn ghi `listing_id=''` | [ĐXM] `webapp/share.py:2582-2597`; `db/kho_metrics.py:63-65` |
| `own=1` | chỉ màn Link đã gửi gắn `?own=1` | [ĐXM] `webapp/static/v3/pages-shares.js:107` |
| Bấm liên hệ `/s/` | mỗi lượt bấm một dòng `share_contact_clicks` (token, kênh, client_id, listing_id từ 07/12); không chống trùng, không loại môi giới tự bấm | [ĐXM] `db/broker_contacts.py:249-275`; `webapp/share.py:1410-1415, 3304-3324` |
| Chuyển màn trong `/s/` nhiều căn | đổi màn bằng `#can-N` phía trình duyệt, không gọi máy chủ → máy chủ không biết khách mở căn nào | [ĐXM] `webapp/share.py:1650-1676` |
| `/m/<tên>/<căn>` | đếm `broker_page_views` (ngày, căn) và `funnel_opens` nguồn `m`, token `m/<tên>/<căn>`; lọc bot chỉ bằng `BOT_UA.search` (UA rỗng vẫn tính); KHÔNG loại môi giới tự mở | [ĐXM] `webapp/broker_page.py:674-721`; `db/broker_page.py:285-296` |
| Đặt lịch / liên hệ trên `/m/<tên>/<căn>` | đi qua trang `/s/` ẩn riêng của căn (`stock_share_token`, prepared, không bao giờ xác nhận) → có mã căn | [ĐXM] `webapp/broker_page.py:761-790`; `db/broker_page.py:299-318, 341-352` |
| Trang danh sách `/m/<tên>` | không có bộ đếm nào; nút «Liên hệ» ở đầu trang mở bảng chọn kênh, bấm kênh KHÔNG được ghi | [ĐXM] `webapp/broker_page.py:583-663, 274-293`; `webapp/static/m/m.js:15-44` (không có beacon) |
| Hành vi trên `/m/` | tab bản đồ, chip khu, ô tìm, so sánh, lưu căn đều chạy phía trình duyệt, không ghi gì | [ĐXM] `webapp/static/m/m.js:52-56, 109-200, 241-260`; `webapp/static/m/m-save.js` |
| Nút chia sẻ trang cho khách trên `/m/` | KHÔNG có (không có `navigator.share` / `data-share` trong `webapp/static/m/*.js`, `webapp/broker_page.py`) | [ĐXM] grep 11/12 |
| Lớp bọc nền tảng `/m/` | `webapp/static/m/m-data.js` là nơi duy nhất gọi `fetch`/`location`/`localStorage` | [ĐXM] `webapp/static/m/m-data.js:1-2` |
| Phân loại nguồn | `classify_source`: `utm_source` > Referer → facebook/zalo/google/direct/other; không có telegram/whatsapp | [ĐXM] `db/kho_metrics.py:81-95` |
| Đường tạo link `/s/` | gửi khách (`send_rules.prepare_send`), Telegram prepared (`prepared_share`), @bot (`feat_inline`, prepared không xác nhận), «Sao chép link» (`copylink`, không gắn khách), trả lời khách (`guest_reply`, prepared), `/m/` (stock + ask) | [ĐXM] `db/send_rules.py:394`, `db/prepared_share.py:20`, `broker_clients/feat_inline.py:137`, `db/copylink.py:64`, `db/guest_reply.py:109`, `db/broker_page.py:311, 327` |
| Bảng `share_pages` | không có cột ghi đường tạo link | [ĐXM] `db/share.py:104-127` |
| Lịch xem | `viewings` (listing_id + listing_ids, status), `share_bookings` (listing_id, status, `viewing_id` thêm sau) | [ĐXM] `db/core.py:264-276, 437-448, 1420` |
| Deal | `deals.listing_id`, `closed_at` | [ĐXM] `db/core.py:286-300` |
| Khách TrueNest | `clients.source = 'renter_bot'`; luật H7 8.1 giấu dòng từng khách của họ | [ĐXM] `db/funnel.py:14-16, 293-309` |
| Gói | `FEATURE_TIER`; mỗi khoá tự có công tắc quản trị `TIER_PREMIUM_<KHOÁ>`; `feature_refusal` trả payload chung | [ĐXM] `db/gate.py:69-110, 113-124, 403-413` |
| Chế độ thử | `effective_tier` = premium cho mọi MG khi `pilot_mode` bật, hoặc đang dùng thử | [ĐXM] `db/gate.py:164-188` |
| Trang cá nhân là Premium | `s_stock` = premium; MG Miễn phí mở `/settings/kho` nhận 402 và màn khoá; trang `/m/` của họ trả 404 | [ĐXM] `db/gate.py:81`; `db/broker_page.py:230-253`; `webapp/static/v3/pages-broker-page.js:26-36` |
| Gợi ý giá/ảnh | `_hint`: giá ≥ giá giữa +10% khi ≥ 5 căn tương tự → «price»; < 5 ảnh → «photos»; còn lại «send» | [ĐXM] `db/funnel.py:34-36, 186-214` |
| Màu thương hiệu | `--brand-zalo`, `--brand-tg`, `--brand-wa` cố định, không đổi theo sáng/tối | [ĐXM] `webapp/static/v3/tokens.css:9-10` |
| `--b-primary` bộ `clm` | sáng `#141413`, tối `#faf9f5` (gần đen / gần trắng) | [ĐXM] `webapp/static/v3/tokens.css:46, 57` |

---

## 2. Định nghĩa từng con số

### 2.0 Luật chung (mọi số)
- **Khoảng:** `7 ngày` = 7 ngày lịch Việt Nam kết thúc hôm nay (tính cả hôm nay); `30 ngày` tương tự; `Tất cả` = từ
  ngày căn được tạo (báo cáo căn) hoặc từ ngày trang được tạo (báo cáo trang). **Mặc định 30 ngày** (Khanh 11/12).
  Ngày VN dùng `funnel.vn_day` / `funnel._day_start` (UTC+7, không phụ thuộc giờ máy) [ĐXM] `db/funnel.py:48-50, 288-290`.
  Bảng theo ngày (`day TEXT`) lọc theo `day` trong khoảng; bảng theo giờ (`*_at REAL`) lọc `[đầu ngày đầu, đầu ngày sau ngày cuối)`.
- **Chống trùng:** một khách mở cùng một thứ (link, căn, trang) nhiều lần trong 30 phút tính **một lượt**
  (`REPEAT_WINDOW`, [ĐXM] `db/funnel.py:31`). «Khách» = khoá khách mục 3.4.
- **Loại khỏi lượt xem:** bot xem trước link / crawler (`kho_metrics.is_crawler`: UA rỗng hoặc khớp `BOT_UA`) và lượt
  môi giới tự mở (`own`, mục 3.7). Lượt bot xem trước KHÔNG mất: ghi riêng thành «lượt dán» (mục 3.2).
- **Link không gắn khách** («Sao chép link», @bot, trả lời khách, trang ẩn của `/m/`): không cộng vào bất kỳ số
  **khách** nào, nhưng vẫn cộng đủ lượt xem, nguồn, liên hệ theo kênh, lịch xem (Khanh 11/12).
- **Link nhiều căn:** tính cho căn khách thật sự mở (sự kiện mở từng căn, mục 3.1). Lượt mở màn danh sách của link
  nhiều căn không cộng cho căn nào. Không có ghi chú «tính cho mọi căn» (Khanh 11/12).
- **Khách TrueNest** (`clients.source='renter_bot'`): hiện đủ, kể cả dòng từng khách (Khanh 11/12) — **thay luật H7
  8.1 chỉ trong hai màn báo cáo này**; Dashboard giữ luật 8.1 ([ĐXM] `db/funnel.py:299`).
- **Dữ liệu cũ:** lượt bấm trước 07/12 không có mã căn ([ĐXM] `db/broker_contacts.py:254`); sự kiện mới (mục 3) chỉ có
  từ ngày bật. JSON trả `data_since` để màn ghi chú khi khoảng chọn bắt đầu trước ngày đó (câu ghi chú: chờ duyệt).

### 2.1 Báo cáo một căn L (màn A, B)

| Ô (nhãn duyệt) | Định nghĩa | Bảng / cột |
|---|---|---|
| **Đã gửi** — «N» khách, dòng phụ «2 chưa xem» | Số khách KHÁC NHAU của MG đã được gửi link chứa L trong khoảng. Chỉ link gắn khách (`share_pages.client_id` không rỗng) và đã gửi thật (`prepared_at IS NULL OR sent_confirmed_at IS NOT NULL`, như `listing_activity`), không tính link đã huỷ. «chưa xem» = khách đã gửi mà chưa có lượt mở nào chứa L trên link của họ | `share_pages` (token, client_id, listing_ids, created_at, prepared_at, sent_confirmed_at, cancelled_at); `clients.sent_listings` (sent_at từng căn) — xem 2.1.a |
| **Lượt xem** — «N», dòng phụ «X/N khách đã xem» | Tổng lượt mở L sau chống trùng: `funnel_opens.opens` với `listing_id=L` (nguồn `s` gồm cả sự kiện mở từng căn mục 3.1, nguồn `m` = mở từ trang cá nhân). X = số khách đã gửi (cột Đã gửi) có ≥ 1 lượt mở L trên link của mình | `funnel_opens` (day, token, listing_id, source, opens) JOIN `share_pages` (token → client_id) |
| **Liên hệ** — «N» lượt, dòng phụ «từ K khách» | Số lượt bấm liên hệ khi đang mở L (`share_contact_clicks.listing_id = L`), sau loại môi giới tự bấm (mục 3.7). K = số client_id khác nhau (link không gắn khách không cộng K) | `share_contact_clicks` (token, client_id, channel, listing_id, clicked_at) |
| Liên hệ theo kênh | đếm theo `channel` ∈ phone/zalo/telegram/whatsapp (nhãn «Gọi», «Zalo», «Telegram», «WhatsApp»), xếp nhiều xuống ít | như trên |
| **Lịch xem** — «N», dòng phụ «1 buổi sắp tới» | Lịch không huỷ nhắc tới L, tạo trong khoảng: `viewings` (status ≠ 'cancelled', `listing_id=L` hoặc L trong `listing_ids`) + `share_bookings` (`listing_id=L`, chưa nối buổi xem `viewing_id IS NULL`, trạng thái không phải huỷ/hết hạn) — để một yêu cầu đã thành buổi xem không bị đếm hai lần. «sắp tới» = `viewings.scheduled_at` > bây giờ | `viewings`, `share_bookings.viewing_id` [ĐXM] `db/core.py:1420`; danh sách trạng thái huỷ/hết hạn của `share_bookings` [CK] |
| **Chốt thuê** — «N» deal | `deals.listing_id = L`, `closed_at` trong khoảng | `deals` |
| **TrueNest** — «3», dòng phụ «trên 8 khách đã gửi» | Trong số khách cột Đã gửi, số khách có `clients.source='renter_bot'` | `clients.source` |
| Lượt xem theo ngày | `funnel_opens` của L theo `day`; ô số trên biểu đồ: «lượt xem» · «khách xem» (= X) · «lượt liên hệ» | như trên |
| Nguồn lượt xem | Lượt xem của L chia theo nguồn (mục 3.2): Zalo · Facebook · Telegram · WhatsApp · Trang cá nhân · Không rõ; mỗi dòng «N xem · K liên hệ» hoặc «N xem · chưa liên hệ». «Trang cá nhân» = lượt nguồn `m`. Liên hệ theo nguồn = lượt bấm trên cùng token có nguồn đó (mục 3.2 ghi nguồn cả cho lượt bấm) | `funnel_open_src` (mới), `share_contact_clicks.src` (cột mới) |
| Từng khách (N) | mọi khách cột Đã gửi, kể cả khách TrueNest (logo TrueNest 16 px cạnh tên, không chữ). Dòng: «Gửi dd/mm · xem k lần · {kênh đã bấm}»; nhãn: Chưa xem / Đã xem / Đã liên hệ / Xem dd/mm / Đã chốt (ưu tiên: Đã chốt > Xem dd/mm (buổi xem sắp tới) > Đã liên hệ > Đã xem > Chưa xem) | các bảng trên |

**2.1.a Hai nguồn «đã gửi» [TBC].** `share_pages` biết link nào chứa L nhưng `add_listings_to_share_page` thêm căn vào
link cũ ([ĐXM] `db/share.py:130`), nên `share_pages.created_at` không phải giờ gửi L. `clients.sent_listings` có `sent_at`
từng căn ([ĐXM] `db/clients.py:775-795`) nhưng chưa kiểm mọi đường gửi đều ghi vào đó ([ĐXM] chỉ thấy
`send_rules.record_sent_to_client` → `clients.record_sent_listings`, `db/send_rules.py:536-539`; các đường khác [CK]).
Đề xuất: khách = hợp của hai nguồn; giờ gửi = `sent_at` nếu có, nếu không `share_pages.created_at`. Lượt 1 phải đo trên
bản chụp DB staging: bao nhiêu cặp (khách, căn) chỉ có ở một nguồn, ghi số vào báo cáo lượt.

### 2.2 Báo cáo trang cá nhân của MG (màn C)

| Ô (nhãn duyệt) | Định nghĩa | Bảng |
|---|---|---|
| **Mở trang** | lượt mở trang danh sách `/m/<tên>` sau chống trùng 30 phút theo khách, bỏ bot và môi giới tự mở | `mpage_opens` (mới, mục 3.3) |
| **Khách xem** | số khách khác nhau đã mở trang danh sách hoặc một căn của trang trong khoảng | khoá khách — **phụ thuộc câu hỏi Q1 mục 11** |
| **Xem căn** | tổng lượt mở `/m/<tên>/<căn>` (`funnel_opens` nguồn `m`). Không gồm link gửi riêng cho khách (câu chú thích duyệt) | `funnel_opens` |
| **Liên hệ** | lượt bấm kênh trên `/m/`: nút «Liên hệ» đầu trang (mới, mục 3.5) + liên hệ trên chi tiết căn `/m/` (token ẩn `broker_page_share`) | `share_contact_clicks` |
| **Lịch xem** | `share_bookings` trên token `/s/` do `/m/` tạo (`broker_page.is_m_page`: `broker_page_share` hoặc `broker_page_ask`), không huỷ | [ĐXM] `db/broker_page.py:341-352` |
| **Chốt thuê** | deal của khách đến từ lịch xem ở dòng trên — cách nối deal ↔ đặt lịch `/m/` [CK]; xem Q6 | `deals`, `share_bookings.viewing_id` → `viewings` → ? |
| Khách đến từ đâu | lượt «Mở trang» chia theo nguồn: Facebook · Zalo · Google · Telegram · Mở trực tiếp · Không rõ; dòng «N mở · K liên hệ» | `mpage_opens.src` (mới) |
| Căn được xem nhiều nhất | 5 căn đầu theo «Xem căn» + lượt xem từ link gửi khách; dòng «N lượt xem · K liên hệ» (chú thích m09 duyệt: lượt xem gồm cả trang cá nhân và link gửi khách) | `funnel_opens` (s + m) |
| Liên hệ theo kênh | như 2.1, chỉ lượt bấm trên `/m/`; góc phải «17 lượt · 14 khách» (số khách: Q1) | |
| Khách làm gì trên trang | 5 dòng: Mở bản đồ · Lọc hoặc tìm căn · So sánh căn · Lưu căn · Chia sẻ trang | `mpage_events` (mới, mục 3.6) |
| Lượt mở theo ngày | «Mở trang» theo ngày; ô số «lượt mở» · «khách» · «liên hệ» | |

### 2.3 Hiệu quả từng căn (màn D)
Mọi căn **đang hiện trên trang** (`broker_page.shown_listing_ids`, [ĐXM] `db/broker_page.py:263-272`). Mỗi dòng:
lượt xem (s + m, như 2.1) · liên hệ · lịch xem; nhãn «Đã chốt» khi có deal trong khoảng. Ba cách xếp:
- **Lượt xem**: nhiều xuống ít; bằng nhau xếp theo mã căn.
- **Liên hệ**: nhiều xuống ít, rồi lượt xem.
- **Chưa ai xem**: chỉ căn «không ai mở 14 ngày» (2.4), mỗi dòng thêm một lý do (mục 4.2, lý do đầu tiên theo thứ tự).

### 2.4 «Căn không ai mở 14 ngày»
Căn đang hiện trên trang, **0 lượt mở** từ mọi nguồn (`funnel_opens` s + m, cả link gửi khách) trong 14 ngày VN gần nhất
(mốc 14 ngày Khanh duyệt 11/12, README dòng 39). Đề xuất thêm (chưa duyệt): căn tạo cách đây ≥ 14 ngày, để căn mới đăng
hôm qua không bị gọi là «không ai mở». Mốc 14 ngày cố định, không theo khoảng 7/30/Tất cả đang chọn.

### 2.5 Dashboard (ngoài phạm vi, chỉ để không làm hỏng)
Dashboard đọc `SUM(funnel_opens.opens)` và mọi dòng `share_contact_clicks` của MG ([ĐXM] `db/funnel.py:321-327`).
- Sự kiện mở từng căn (3.1) ghi vào `funnel_opens` sẽ **làm tăng** tổng «Khách xem căn» của Dashboard (một khách mở link
  nhiều căn rồi mở 3 căn = 4 lượt thay vì 1). Để Dashboard giữ đúng nghĩa cũ, 3.1 ghi vào bảng riêng `funnel_listing_opens`,
  không vào `funnel_opens`. Báo cáo căn cộng hai bảng.
- Lượt bấm liên hệ ở đầu trang `/m/` (3.5) ghi vào `share_contact_clicks` thì Dashboard «Liên hệ» tăng theo (đúng nghĩa:
  đó là liên hệ thật). Xem Q4.

---

## 3. Dữ liệu phải thêm (mỗi thứ một mục)

Luật chung: migration idempotent (`CREATE TABLE IF NOT EXISTS`, `ALTER TABLE ... ADD COLUMN` bắt lỗi «duplicate column»
như [ĐXM] `db/broker_contacts.py:255-261`); không lưu IP, UA, Referer nguyên văn, số điện thoại hay tên; chỉ lưu nhãn
đã phân loại và số đếm; khoá khách chỉ ở dạng băm có muối, giữ tối đa 30 phút trong bảng chống trùng (như
`funnel_recent`). Bộ ghi không bao giờ làm hỏng trang: lỗi thì ghi log, trả về như thường. Mọi đường ghi công khai có
giới hạn tần suất (dùng lại `_rate_limited` của `/s/` [ĐXM] `webapp/share.py:3312` và `kho_public.rate_hit_plain` của
`/m/` [ĐXM] `webapp/broker_page.py:586`). Giữ dữ liệu: theo bảng hiện có (không xoá); thời hạn lưu cho bảng mới — Q8.

### 3.1 Sự kiện mở từng căn trong `/s/` nhiều căn
- **Trang:** khi màn `v-can-N` hiện (hàm `show()` [ĐXM] `webapp/share.py:1664-1672`), gửi
  `POST /s/<token>/seen {"listing_id": "<mã căn>"}` bằng `sendBeacon` (lùi về `fetch keepalive`), như beacon liên hệ có sẵn
  [ĐXM] `webapp/share.py:1411-1415`. Không gửi khi trang có cờ môi giới tự mở (3.7). Màn danh sách, so sánh, đặt lịch không gửi.
- **Máy chủ** (`handle_listing_seen` mới trong `webapp/share.py`): token còn sống; `listing_id` phải thuộc link
  (`_link_listing_ids`), không thì bỏ im (200); `is_crawler(UA)` → bỏ; link một căn → bỏ (đã đếm lúc phục vụ trang);
  chống trùng 30 phút theo (token, căn, khách) trong `funnel_recent` với khoá `token + "#" + căn`.
- **Bảng mới** `funnel_listing_opens(day TEXT, token TEXT, broker_id INTEGER, listing_id TEXT, opens INTEGER, last_at REAL,
  PRIMARY KEY(day, token, listing_id))`, chỉ mục `(broker_id, listing_id, day)`. Lý do không ghi vào `funnel_opens`: mục 2.5.

### 3.2 Nguồn lượt xem (ba tín hiệu đã duyệt)
Nhãn nguồn chung (`src`): `zalo`, `facebook`, `telegram`, `whatsapp`, `google`, `m` (trang cá nhân), `direct`, `unknown`.
Hàm mới `kho_metrics.classify_visit(user_agent, referer, query, origin)` (mở rộng, KHÔNG đổi `classify_source` vì `/kho`
đang dùng) trả một nhãn theo thứ tự tin cậy:
1. **Mã nguồn gắn lúc tạo link** (tín hiệu 3): tham số `src` trên URL (`/m/`) hoặc cột `share_pages.origin` (`/s/`), khi
   nó chỉ rõ ứng dụng đích (`tg_send`, `inline` → telegram; `m_stock`, `m_ask` → m). `copy` («Sao chép link») và
   `guest` không chỉ đích → xuống bước 2.
2. **Trình duyệt trong ứng dụng** (tín hiệu 2): UA có `FBAN`/`FBAV`/`FB_IAB`/`Instagram` hoặc Referer `l.facebook.com`,
   `lm.facebook.com`, `m.facebook.com` → facebook; UA có dấu Zalo → zalo; `utm_source` → như `classify_source`;
   Referer google → google. Dấu UA của Zalo, và việc WhatsApp/Telegram có để dấu hay không: [CK] (mục C của CLAUDE.md,
   phải thử máy thật).
3. Không có gì: `/m/` → `direct` nếu Referer rỗng hoặc là chính TrueNest (xem Q3), còn lại `unknown`; `/s/` → `unknown`.

**Tín hiệu 1 — bot xem trước link** («lượt dán», không phải lượt xem): khi `is_crawler(UA)` đúng trên `GET /s/<token>` và
`GET /m/<tên>[/<căn>]`, phân loại UA (`facebookexternalhit` → facebook, `WhatsApp` → whatsapp, `TelegramBot` → telegram,
dấu bot Zalo [CK], còn lại bỏ) và đếm vào bảng mới `link_previews(day, kind 's'|'m', token, src, n, PRIMARY KEY(day, kind,
token, src))`. Dùng để gắn nguồn cho lượt xem sau đó của CÙNG token chưa có nguồn: lượt xem `unknown` của một token chỉ có
lượt dán từ đúng một ứng dụng thì quy cho ứng dụng đó. Token có lượt dán từ ≥ 2 ứng dụng giữ `unknown`.

**Ghi:**
- Cột mới `share_pages.origin TEXT` (NULL = cũ/không rõ), đặt ở từng đường tạo link: `send_rules.prepare_send` →
  `client` (link gửi khách; đích thật là ứng dụng MG dán vào nên không chỉ đích, trừ khi gửi qua Telegram prepared:
  `prepared_share` → `tg_send`), `feat_inline` → `inline`, `copylink` → `copy`, `guest_reply` → `guest`,
  `broker_page.stock_share_token` → `m_stock`, `create_ask_page` → `m_ask`. Thêm tham số `origin=None` vào
  `create_share_page` [ĐXM] `db/share.py:104-106`; giá trị lạ → NULL.
- Bảng mới `funnel_open_src(day, token, listing_id, src, opens, PRIMARY KEY(day, token, listing_id, src))`, ghi cùng lúc với
  mỗi lượt được tính ở `funnel_opens`, `funnel_listing_opens`, `mpage_opens` (cùng quyết định chống trùng).
- Cột mới `share_contact_clicks.src TEXT` (nguồn của lượt bấm, tính lại từ UA/Referer/origin lúc bấm).
- Link «Chia sẻ link» của trang cá nhân (`/settings/kho`, nút C5 [ĐXM] `pages-broker-page.js:73`) và bài đăng Facebook
  do app tạo gắn `?src=<mã>` (mã ngắn: `tg`, `fb`, `zl`, `wa`). Nút «Chia sẻ link» mở bảng chia sẻ của Telegram nên chỉ
  biết là Telegram khi đi qua `shareMessage`/`switchInlineQuery`; đường khác không gắn [TBC] — người code đo đường thật
  trong `pages-broker-page.js` trước khi gắn.
- Phần «Không rõ» chưa có số; đo sau khi bật (README dòng 158).

### 3.3 Lượt mở trang danh sách `/m/<tên>`
- Ghi trong `page_for` sau khi trang được phép phục vụ (trả 200) [ĐXM] `webapp/broker_page.py:583-663`: bỏ `is_crawler`
  (ghi lượt dán 3.2), bỏ môi giới tự mở (3.7), chống trùng 30 phút theo (`m/<tên>`, khách).
- Bảng mới `mpage_opens(day, broker_id, src, opens, last_at, PRIMARY KEY(day, broker_id, src))`. Không dùng `funnel_opens`
  vì cột `source` có `CHECK (source IN ('s','m'))` [ĐXM] `db/funnel.py:56` và Dashboard cộng mọi dòng của bảng đó.
- Đồng thời sửa chỗ lọc bot của `detail_for` từ `BOT_UA.search` sang `is_crawler` (UA rỗng không tính), để `/m/` và `/s/`
  cùng một luật [ĐXM] `webapp/broker_page.py:700`. Đây là đổi hành vi bộ đếm cũ (Dashboard nguồn `m` giảm phần UA rỗng).

### 3.4 Khách khác nhau
- Báo cáo căn: «khách» = `client_id` của link (không cần khoá khách). Đủ cho Đã gửi, X/N đã xem, K khách liên hệ.
- Báo cáo trang («Khách xem», «14 khách» liên hệ): khách `/m/` không có client_id. README dòng 30 nói dùng
  `funnel.visitor_key`, nhưng khoá đó đổi mỗi ngày ([ĐXM] `db/funnel.py:75-88`: muối theo ngày, muối cũ bị xoá) → không
  đếm được «khách khác nhau trong 7/30 ngày». **Chờ Khanh chọn (Q1):**
  - (a) Mã ngẫu nhiên lưu trên máy khách (localStorage qua `m-data.js`), sống 30 ngày, gửi kèm sự kiện; máy chủ chỉ lưu
    sha256(muối cố định của MG | mã)[:16] trong bảng `mpage_visitors(day, broker_id, vkey, PRIMARY KEY(day, broker_id,
    vkey))`, xoá dòng quá 90 ngày. Đếm đúng khách khác nhau trên cùng trình duyệt; xoá dữ liệu trình duyệt = khách mới.
    Cần câu báo quyền riêng tư (chưa có).
  - (b) Giữ khoá theo ngày, «Khách xem» = tổng khách khác nhau từng ngày (một người mở 3 ngày = 3). Không thêm lưu trữ
    trên máy khách, nhưng số lệch lên và nhãn «Khách xem» sẽ sai nghĩa.
  - (c) Bỏ ô «Khách xem» khỏi báo cáo trang.

### 3.5 Lượt bấm liên hệ ở đầu trang `/m/`
- Bảng chọn kênh của nút «Liên hệ» có các dòng `.mf-sh__r[data-ch]` [ĐXM] `webapp/broker_page.py:281-285`. Thêm beacon qua
  `m-data.js`: `POST /m/<tên>/contact {"channel": "phone|zalo|telegram|whatsapp"}` (`call` đổi thành `phone`).
- Máy chủ: cùng cổng trang (`resolve_public`, `_gate_closed`), giới hạn tần suất, bỏ `is_crawler`, bỏ môi giới tự mở;
  ghi `share_contact_clicks` với `token = 'm/<tên>'`, `listing_id NULL`, `client_id NULL`, `src` theo 3.2.
  (Đặt lịch/liên hệ trên chi tiết căn `/m/` đã ghi qua token ẩn, giữ nguyên.)

### 3.6 Năm sự kiện hành vi trên `/m/`
- Kinds: `map` (lần đầu bấm tab Bản đồ trong lượt xem, [ĐXM] `m.js:52-56`), `filter` (đổi chip khu, mở bảng lọc rồi áp,
  hoặc gõ tìm — một lần mỗi lượt xem, [ĐXM] `m.js:176-182`), `compare` (mở `/m/<tên>/so-sanh`, ghi phía máy chủ trong
  `compare_for` [ĐXM] `webapp/broker_page.py:724`), `save` (bấm «Lưu căn» chuyển sang đã lưu, [ĐXM] `m-save.js`; và nút lưu
  trong danh sách nếu có [CK]), `share` (**không có nút chia sẻ trang trên `/m/`** [ĐXM] mục 1 → Q2).
- Beacon qua `m-data.js`: `POST /m/<tên>/ev {"kind": ...}`. Máy chủ chống trùng 30 phút theo (trang, kind, khách).
- Bảng mới `mpage_events(day, broker_id, kind CHECK (kind IN ('map','filter','compare','save','share')), n,
  PRIMARY KEY(day, broker_id, kind))`.
- Số trên màn = số lượt (sau chống trùng), không phải số khách. `m.js` không được gọi `fetch` (luật lớp bọc).

### 3.7 Loại môi giới tự mở
- `/s/`: giữ `?own=1` [ĐXM] `webapp/server.py:674`. Khi phục vụ với `own`, trang mang cờ `data-own` để beacon 3.1 và beacon
  liên hệ không gửi (hiện beacon liên hệ vẫn gửi khi MG tự bấm [ĐXM] `webapp/share.py:1411-1415`).
- `/m/`: nút «Xem như khách» mở `/m/<tên>` KHÔNG có `own` [ĐXM] `pages-broker-page.js:147`. Thêm `?own=1`; `m-data.js` nhớ
  cờ trong `sessionStorage` cho cả lượt xem (chi tiết căn, so sánh) và gửi kèm; máy chủ bỏ đếm khi có cờ.
- Giới hạn [TBC]: MG mở link của chính mình từ chỗ khác (bấm link trong chat Telegram, trình duyệt ngoài) vẫn bị đếm; không
  có `initData` ngoài mini app. Chưa có số bao nhiêu lượt như vậy.

### 3.8 Lượt hiện thẻ căn ≥ 1 giây trên `/m/`
- Mục đích: tách «không ai thấy» khỏi «thấy mà không bấm» cho căn không ai mở (README dòng 59-61).
- `m.js` dùng `IntersectionObserver` (≥ 50% thẻ trong màn hình, liên tục ≥ 1 giây), gom mã căn trong lượt xem (không lặp),
  gửi một lần khi trang ẩn (`visibilitychange`/`pagehide`) qua `m-data.js`: `POST /m/<tên>/seen {"ids": [...]}`, tối đa 50
  mã, chỉ mã đang trên trang (`listing_on_page`). Máy chủ chống trùng theo (trang, khách) 30 phút cho cả lô.
- Bảng mới `mpage_impressions(day, broker_id, listing_id, n, PRIMARY KEY(day, broker_id, listing_id))`.
- Trình duyệt không có `IntersectionObserver` → không gửi gì.
- Dùng trong luật 4.2 (lý do «thấy mà không bấm»); **câu chữ cho lý do này chưa có** (Q7).

---

## 4. Luật gợi ý (luật cố định, không dùng AI)

### 4.1 «Gợi ý cho bạn» — báo cáo căn (màn A dòng đầu, màn B tối đa 3)
Ngưỡng đã duyệt (README dòng 102-103, 162): căn có **≥ 10 lượt xem** trong khoảng đang chọn; nguồn có **≥ 5 lượt xem**;
«chưa xem sau **3 ngày**». Chốt trước khi đo, không chỉnh theo kết quả.

| Mã | Điều kiện | Câu (nguyên văn mẫu) |
|---|---|---|
| T1 `unseen` | ≥ 1 khách đã gửi L từ ≥ 3 ngày (giờ gửi 2.1.a) mà chưa mở L lần nào từ lúc gửi. Không cần ngưỡng 10 lượt | «**{N} khách** chưa xem link sau 3 ngày. Nhắc lại họ.» |
| T2 `src_no_contact` | căn ≥ 10 lượt xem; có nguồn ≥ 5 lượt xem và 0 liên hệ (lấy nguồn nhiều lượt nhất) | «**{Nguồn}** mang {N} lượt xem nhưng chưa ai liên hệ. {lý do}» — lý do theo `_hint` (giá > ảnh > ghi rõ giá); câu mẫu duy nhất đã có: «Bài đăng Facebook nên ghi rõ giá và thêm ảnh.» |
| T3 `best_src` | căn ≥ 10 lượt xem; ≥ 2 nguồn có ≥ 5 lượt xem (đề xuất, để «nhiều nhất» có nghĩa); nguồn có tỉ lệ liên hệ/lượt xem cao nhất và ≥ 1 liên hệ; hoà thì nhiều lượt xem hơn | «Khách xem qua **{Nguồn}** liên hệ nhiều nhất: {X} trên {N} lượt xem. Gửi căn này cho khách qua {Nguồn} trước.» |
| T4 giá / T5 ảnh | dùng lại `_hint` [ĐXM] `db/funnel.py:201-214` khi chưa có nguồn (README dòng 169) | câu hiện có của H7 [CK] chỗ câu nằm |

Thứ tự: README ghi T1 → T2 → T3; ảnh mẫu 07/10 và thẻ 01/02 lại đặt T3 đầu, T1 cuối (shoot.py dòng 40-42, 111). Chờ
Khanh (Q5). Nguồn «Không rõ» và «Trang cá nhân» không làm {Nguồn} cho T2/T3 (đề xuất). Không đủ điều kiện nào → ẩn mục.

### 4.2 «Vì sao chưa ai xem?» — căn không ai mở 14 ngày (màn B mục E, màn D dòng lý do)
Chỉ hiện khi căn thoả 2.4. Lấy tối đa 3 theo thứ tự ưu tiên (Khanh duyệt 11/12, README dòng 47-55):

| # | Luật | Dùng lại code | Câu duyệt (m11 dòng / m12 tiêu đề · dòng phụ · nút) |
|---|---|---|---|
| 1 | Giá ≥ giá giữa thị trường +10% khi ≥ 5 căn tương tự (cùng quận, số phòng, loại) | **Có**: `funnel._hint` / `market_median` → `geo.market.get_market_insight` ([ĐXM] `db/funnel.py:186-210`; `geo/market.py:151`) | m11: «Giá cao hơn thị trường {p}%» · m12: «Giá **{giá}** cao hơn thị trường **{p}%**» · «Giá giữa của {n} căn {phòng} tương tự ở {quận} là {giá giữa}.» · «Sửa giá ›» → `/listings/:id/edit` |
| 2 | < 5 ảnh | **Có**: `FEW_PHOTOS`, `_photo_count` ([ĐXM] `db/funnel.py:36, 158-166`) | m11: «Mới có {n} ảnh» · m12: «Mới có **{n} ảnh**» · «Thêm ảnh phòng ngủ, bếp, view để khách thấy rõ căn.» · «Thêm ảnh ›» → `photos_deep_link` nếu có ([ĐXM] `pages-listings.js:863`), không thì `/listings/:id/edit` |
| 3 | Có khách hợp mà chưa gửi khách nào | dữ liệu có (màn `/listings/:id/clients`, [ĐXM] `pages-matches.js:249`; `GET /api/listing/{id}/clients` [ĐXM] `webapp/server.py:741`), **chưa nối**; điều kiện «chưa gửi» = cột Đã gửi (Tất cả) = 0 | m11: «Chưa gửi khách nào · {n} khách hợp» · m12: «**{n} khách** của bạn hợp căn này nhưng chưa được gửi» · «Ngân sách và khu vực khớp với căn.» · «Gửi {n} khách ›» → `/listings/:id/clients` |
| 4 | Thiếu trường thông tin (diện tích, nội thất, ngày trống...) | dữ liệu có (`secretary.missing_fields` [ĐXM] `db/secretary.py:295`; `missing_required` trong chi tiết căn [ĐXM] `pages-listings.js:840`; `guessed_fields` [ĐXM] `db/listings.py:729`), **chưa nối** | m11: «Thiếu {trường}, {trường}» · m12: **chưa có câu** (Q7) · nút: chưa có câu (đề xuất «Sửa thông tin ›» — câu đã có trong app [ĐXM] `pages-listings.js:862`) |
| 5 | Căn đang ẩn khỏi trang cá nhân, hoặc lâu chưa xác nhận còn trống | dữ liệu có (`broker_page_hidden`; độ tươi `availability.own_state` / `kho_age` [ĐXM] `db/availability.py:278-296`), **chưa nối**; ngưỡng «lâu» chưa duyệt | **chưa có câu** (Q7) |
| (6) | Thẻ hiện ≥ 1 giây nhưng không ai bấm (3.8) | mới | **chưa có câu** (Q7) |

Ghi chú: căn đang ẩn không nằm trong màn D (chỉ liệt kê căn đang hiện), nên luật 5 «ẩn» chỉ có tác dụng ở màn B mở từ chi
tiết căn. Câu gợi ý **không khẳng định nhân quả** chưa đo (README dòng 56-58; đã bỏ câu «căn có từ 5 ảnh được mở nhiều
hơn»). Chú thích cuối màn m12 (duyệt): «Gợi ý tính từ giá, ảnh, thông tin của căn và danh sách khách của bạn. Giá thị trường
chỉ so khi có từ 5 căn tương tự.» Đo sau: tỉ lệ mở của căn < 5 ảnh so với căn ≥ 5 ảnh, khi đã có dữ liệu 3.1.

### 4.3 «Gợi ý cho bạn» — báo cáo trang (màn C, tối đa 3)
Ngưỡng dùng lại: nguồn ≥ 5 lượt mở trang; trang ≥ 10 lượt mở trong khoảng (đề xuất áp ngưỡng căn cho trang).

| Mã | Điều kiện (đề xuất, README chưa ghi luật cho P1/P2) | Câu mẫu |
|---|---|---|
| P1 | như T3, trên lượt mở trang theo nguồn | «Khách từ **{Nguồn}** liên hệ nhiều nhất: {X} trên {N} lượt mở trang. Dán link trang vào các nhóm {Nguồn} bạn hay đăng.» (câu đuôi chỉ hợp Zalo/Facebook; nguồn khác chưa có câu — Q7) |
| P2 | nguồn có nhiều lượt mở nhất, ≥ 5 lượt, tỉ lệ liên hệ thấp hơn tỉ lệ chung của trang | «**{Nguồn}** mang nhiều lượt mở nhất ({N}) nhưng chỉ {K} liên hệ. Bài {Nguồn} nên ghi giá và khu vực cụ thể.» |
| P3 | ≥ 1 căn thoả 2.4; có `›` mở màn D lọc «Chưa ai xem» | «**{N} căn** không ai mở 14 ngày qua. Đổi ảnh bìa hoặc cập nhật giá.» |

---

## 5. Phân quyền

- **Khoá gói mới** `listing_report` trong `FEATURE_TIER = "premium"`, tên `FEATURE_NAME_VI["listing_report"] = "Báo cáo hiệu
  quả căn và trang"` (tên chờ duyệt). `settings.register_feature_tiers` tự tạo công tắc quản trị
  `TIER_PREMIUM_LISTING_REPORT` [ĐXM] `db/gate.py:108-110`. Một khoá cho cả báo cáo căn và báo cáo trang.
- **Premium** (`gate.feature_refusal(broker_id, "listing_report") is None`; gồm chế độ thử và dùng thử [ĐXM]
  `db/gate.py:164-188`): thấy đủ.
- **Miễn phí** — máy chủ chỉ trả số được hiện, các số bị che trả `null` (không gửi số thật xuống máy):
  - Báo cáo căn (thẻ A, ảnh 03/04): hiện **Đã gửi, Lượt xem, Liên hệ**; che Lịch xem, Chốt thuê, TrueNest + liên hệ theo
    kênh, nguồn lượt xem, gợi ý, từng khách, biểu đồ ngày (Khanh 11/12 lượt 6, README dòng 70-71). Màn B với MG Miễn phí: mở
    được (chạm thẻ), hiện đúng phần trên + khối khoá; đề xuất thẻ Miễn phí không có «Xem chi tiết», chỉ «Xem gói Premium».
  - Báo cáo trang (lối vào m03): hiện **Mở trang, Khách xem, Xem căn**; che Liên hệ, Lịch xem, Chốt thuê.
    **Mâu thuẫn:** trang cá nhân đã là Premium (`s_stock`), MG Miễn phí mở `/settings/kho` nhận 402 và trang `/m/` của họ
    404 [ĐXM] mục 1 → m03 chỉ xảy ra khi quản trị mở `s_stock` cho Miễn phí. Q9.
- **Quyền sở hữu kiểm ở máy chủ:** báo cáo căn: `tg_listings.broker_id = người gọi` (như `get_listing` [ĐXM]
  `webapp/api.py:578-580`), sai → 404 `not_found` (không lộ căn tồn tại). Báo cáo trang: luôn của chính người gọi (không nhận
  `broker_id` từ app). Dòng từng khách chỉ khách `clients.broker_id = người gọi`. `start_param`/route chỉ chọn màn.
- `?demo=1` chỉ khi `WEBAPP_DEV=1` (luật A.5).

---

## 6. API

Mọi lời gọi qua `api2.js` (thêm `listingReport(id, range)`, `pageReport(range)`, `pageReportListings(range, sort)` cạnh
`brokerPage` [ĐXM] `webapp/static/v2/api2.js:562`). Xác thực `X-Telegram-Init-Data`. `range` ∈ `7d|30d|all`, sai → `30d`.

### 6.1 `GET /api/listing/{id}/report?range=30d`
```json
{
  "listing": {"id": "tg:…", "title": "…", "price_text": "18,5tr", "photo": "https://…", "status": "active"},
  "range": "30d", "first_day": "2026-11-12", "last_day": "2026-12-11",
  "locked": null,
  "tiles": {
    "sent":      {"value": 8, "unseen": 2},
    "views":     {"value": 32, "clients_seen": 6},
    "contacts":  {"value": 5, "clients": 4},
    "viewings":  {"value": 2, "upcoming": 1},
    "deals":     {"value": 1},
    "truenest":  {"value": 3, "of": 8}
  },
  "by_channel": [{"channel": "zalo", "n": 2}, {"channel": "phone", "n": 2}, {"channel": "telegram", "n": 1}, {"channel": "whatsapp", "n": 0}],
  "sources": [{"src": "zalo", "views": 14, "contacts": 3}],
  "daily": [{"day": "2026-11-12", "views": 0}],
  "clients": [{"client_id": "cli:…", "name": "…", "truenest": true, "sent_at": 1765000000, "opens": 3,
               "channels": ["telegram"], "state": "viewing", "viewing_at": 1765700000}],
  "tips": [{"kind": "best_src", "src": "zalo", "contacts": 3, "views": 14}],
  "cold": null,
  "data_since": {"listing_opens": "2026-12-xx", "sources": "2026-12-xx", "taps_listing": "2026-12-07"}
}
```
- Miễn phí: `locked = {"kind":"tier_required","feature":"listing_report","required_tier":"premium","error_vi":…}`
  (cùng dạng `_tier_refusal_body` [ĐXM] `webapp/api.py:417-423`); `tiles.viewings/deals/truenest = null`, các mảng rỗng,
  `tips = []`. HTTP 200 (thẻ vẫn hiện 3 số), giống `dashboard_locked` [ĐXM] `webapp/api.py:2587-2593`.
- `cold` khi căn thoả 2.4: `{"days": 14, "fixes": [{"kind": "price", "price": 18500000, "pct": 19, "median": 15500000,
  "n": 12, "district": "…", "beds": "1PN"}, {"kind": "photos", "count": 2}, {"kind": "send", "n": 3}]}` (tối đa 3).
- Sai chủ / không có căn → 404. Máy chủ trả số, app chỉ ghép câu.
- Thẻ A gọi endpoint này (`range=30d`) sau khi chi tiết căn vẽ xong, để không làm chậm chi tiết căn (đề xuất).
  `get_listing` **giữ** `activity` tới khi bỏ v2: v2 vẫn đọc nó [ĐXM] `webapp/static/v2/pages-listings.js:548, 583`
  (chỗ đọc duy nhất ngoài v3, grep 11/12); v3 thôi đọc.

### 6.2 `GET /api/broker-page/report?range=30d`
```json
{"slug": "…", "shown": 22, "range": "30d", "locked": null,
 "tiles": {"page_opens": 214, "visitors": 96, "listing_views": 388, "contacts": 17, "viewings": 6, "deals": 2},
 "tips": [{"kind": "best_src", …}, {"kind": "cold", "n": 4}],
 "sources": [{"src": "facebook", "opens": 92, "contacts": 3}],
 "top_listings": [{"id": "tg:…", "title": "…", "photo": "…", "views": 54, "contacts": 6}],
 "by_channel": [...], "contact_clients": 14,
 "actions": {"map": 41, "filter": 63, "compare": 12, "save": 19, "share": 8},
 "daily": [{"day": "…", "opens": 3}],
 "data_since": {...}}
```
Trang chưa tạo hoặc `s_stock` bị khoá → cùng 402 như `GET /api/broker-page` [ĐXM] `webapp/broker_page.py:903, 961`.
Miễn phí (khi `s_stock` mở cho Miễn phí): `locked` như 6.1, `contacts/viewings/deals = null`, mảng rỗng.
`visitors`/`contact_clients` = `null` cho tới khi Q1 được chọn.

### 6.3 `GET /api/broker-page/report/listings?range=30d&sort=views|contacts|cold`
`{"total": 22, "range": "30d", "sort": "views", "rows": [{"id", "title", "photo", "views", "contacts", "viewings",
"won": true, "reason": null}]}`; `sort=cold` chỉ trả căn thoả 2.4, `reason = {"kind": "price", "pct": 19}` (lý do đầu
tiên của 4.2). Premium-only (Miễn phí → 403 `_tier_refusal_body`).

### 6.4 Đường ghi công khai (không đăng nhập)
`POST /s/{token}/seen` (3.1) · `POST /m/{slug}/contact` (3.5) · `POST /m/{slug}/ev` (3.6) · `POST /m/{slug}/seen` (3.8).
Trả `{"ok": true}` 200 kể cả khi bỏ không đếm (không lộ lý do); 404 khi trang đóng; 429 khi quá tần suất; 400 khi thân sai.

### 6.5 Bốn trạng thái (luật B.13) cho màn B, C, D và thẻ A
- **Đang tải:** khung xương (`UI.skRows`) đúng bố cục 6 ô + 2 nhóm; thẻ A: khung 6 ô trong khung thẻ.
- **Rỗng:** báo cáo căn chưa gửi khách nào và 0 lượt xem: ảnh 05, «Chưa gửi căn này cho khách nào» / «Gửi căn cho khách
  hợp để xem ai xem link, ai liên hệ bạn.» (+ lối «Gửi khách ›» nếu có khách hợp — câu chưa duyệt). Trang chưa có lượt mở:
  6 ô số 0 + câu rỗng (chưa có câu — Q7). Màn D lọc «Chưa ai xem» không có căn: câu chưa có (Q7).
- **Lỗi mạng:** `U3.failure` với câu có sẵn «Chưa tải được trang. Kiểm tra mạng rồi thử lại.» ([ĐXM] `pages-broker-page.js:22`)
  + nút thử lại; thẻ A lỗi thì chỉ thẻ hiện một dòng lỗi + thử lại, chi tiết căn vẫn dùng được.
- **Hết phiên (401):** màn hết phiên chung của v3 (không tự vẽ riêng).
- Đổi khoảng 7/30/Tất cả: `selectionChanged` (haptics), giữ số cũ mờ đi trong lúc tải, không nháy khung xương cả màn.

---

## 7. Màu

- Ô số: `UI.tile(icon, acc)` dùng bộ 6 màu nhấn (blue, orange, purple, teal, green, red) đúng ảnh mẫu (shoot.py dòng 46-52;
  shoot_m.py dòng 22-28). Trạng thái «Đã chốt» dùng màu trạng thái.
- **Liên hệ theo kênh** = vành (donut) + chú thích mỗi kênh một dòng (tên + số), giữa vành ghi tổng «lượt» (Khanh 11/12).
  Zalo `--brand-zalo`, Telegram `--brand-tg`, WhatsApp `--brand-wa`.
- **Gọi: token cố định mới** `--brand-call` trong `webapp/static/v3/tokens.css` (cạnh dòng 10), có biến thể tối nếu cần.
  KHÔNG dùng `--b-primary` (ảnh mẫu đang dùng, shoot.py dòng 30, 54; shoot_m.py dòng 64): ở bộ `clm` màu chính gần đen/gần
  trắng (sáng `#141413`, tối `#faf9f5` [ĐXM] `tokens.css:46, 57`), độ đậm màu 0,002, trượt bộ kiểm (README dòng 68-69).
  **Khanh chọn 11/12 (popup, qua điều phối): «Xanh lá» trong bộ 6 màu nhấn; ở chế độ tối «Xanh lá đậm hơn» `#1f8a45`.**
  Sáng: `--brand-call:#166a32` (= `--acc-green` sáng). Tối: `--brand-call:#1f8a45` trong khối `:root[data-scheme="dark"]`.
  **Ngoại lệ luật màu** (CLAUDE.md: màu ngoài theme chỉ thuộc bộ trạng thái hoặc bộ 6 màu nhấn): `#1f8a45` nằm ngoài bộ 6
  màu nhấn, Khanh duyệt 11/12, chỉ dùng cho kênh Gọi trong vành «Liên hệ theo kênh». Lý do đo được: `--acc-green` tối `#5ed08a`
  gần như trùng WhatsApp `#25d366` (dataviz `validate_palette --pairs all`, nền tối `#282725` và `#1f1e1d`: mắt thường ΔE 5,9
  dưới sàn cứng 15, mù màu ΔE 3,7 → TRƯỢT). `#1f8a45`: mù màu ĐẠT 14,2 (cặp gần nhất vẫn là Zalo/Telegram), mắt thường ĐẠT
  16,1, tương phản nền ≥ 3:1. `contrast.py` thêm phần kiểm cặp trong vành (mắt thường < 15 hoặc mù màu < 8 → trượt) để lần
  sau bắt được lỗi này. Đã thử và loại: `#166a32` (2,23:1 dưới 3:1), `#3aa860` (mắt thường 12,3), `#2e9e55`
  (tritan 6,6 — được nhưng sát), teal/tím/cam tối (trùng WhatsApp hoặc Telegram khi mù màu).
  `contrast.py` (`ui/mock-v3-hybrid-2026-11-16/`) chạy lại 11/12 cả 4 bộ × sáng/tối: 58 cặp mỗi bảng, 0 trượt, thấp nhất sáng
  4,86 cả 4 bộ; tối `cl` 4,50, `clm`/`clo`/`clb` 4,58 — không đổi. Phần mới «VANH LIEN HE THEO KENH» (11/12): 6 cặp mỗi bảng,
  0 trượt ở cả 19 bộ × sáng/tối; cặp yếu nhất Zalo/Telegram mắt thường 16,1, mù màu 14,2 (khớp `validate_palette`); Gọi/WhatsApp
  sáng 31,0, tối 21,1. Kiểm đột biến: đặt Gọi tối `#5ed08a` → Gọi/WhatsApp 5,9 / deutan 3,7, 19 bảng tối trượt, thoát 1.
- Kết quả bộ kiểm đã ghi (README dòng 65-68, bản dùng `--b-primary` cho Gọi): **sáng** — mù màu ĐẠT (ΔE thấp nhất 14,2), mắt
  thường ĐẠT (16,1); tương phản Telegram 2,89 và WhatsApp 1,9 dưới 3:1 → bắt buộc chú thích có chữ + số (đã có); **tối** —
  Zalo/Gọi/WhatsApp ΔE 8,0 (sát ngưỡng, được vì có chú thích), WhatsApp sáng hơn dải một chút. Số này phải đo lại khi đổi
  màu Gọi.
- Nguồn lượt xem (thanh): Zalo/Telegram/WhatsApp màu thương hiệu; Facebook `--acc-blue`; Google `--acc-orange`; Trang cá
  nhân / Mở trực tiếp `--b-primary` (chỉ là thanh có chữ bên cạnh, không phải biểu đồ cần phân biệt màu — nếu bộ kiểm yêu
  cầu thì đổi sang `--brand-call`); Không rõ `--b-ink-3`.
- Cổng: `#[0-9a-fA-F]{3,6}` không xuất hiện ngoài `tokens.css` trong mọi tệp mới/sửa của `v3/` và `m/`.
- Bề ngang thẻ A = 358 px trong khung 390 (khớp nhóm dòng), không lề kép 326 px (README dòng 114-116).

---

## 8. Câu chữ tới môi giới (nguyên văn)

Nhãn: **D** = đã duyệt (Khanh duyệt mẫu 11/12 và câu có trong script) · **C** = README còn ghi chờ duyệt / chưa có câu.
Theo README dòng 35-39, các câu của báo cáo trang được duyệt cùng mẫu m01–m10; dòng 171-194 (bảng «Câu chữ chờ duyệt»)
là bảng của lượt đầu, một số câu đã bị lượt sau thay (ghi ở cột Ghi chú).

### 8.1 Thẻ trong chi tiết căn (A) và màn báo cáo căn (B)
| Chỗ | Câu | Nhãn | Ghi chú |
|---|---|---|---|
| Tiêu đề mục / màn | Hiệu quả của căn | D | |
| Góc phải thẻ | 30 ngày qua | D | |
| Chân thẻ | Xem chi tiết | D | |
| 6 ô | Đã gửi · Lượt xem · Liên hệ · Lịch xem · Chốt thuê · TrueNest | D | ô 6 hiện «TrueNest» (shoot.py dòng 53) |
| Chip Miễn phí | Premium | D | |
| Khối khoá Miễn phí | Xem lịch xem, chốt thuê, khách TrueNest giới thiệu, liên hệ theo kênh và nguồn lượt xem của căn này. | D | shoot.py dòng 135; thay câu README dòng 186 |
| Nút | Xem gói Premium | D | câu có sẵn trong app |
| Rỗng | Chưa gửi căn này cho khách nào / Gửi căn cho khách hợp để xem ai xem link, ai liên hệ bạn. | D | shoot.py dòng 138-139 («xem link»); README dòng 185 ghi «mở link» |
| Chọn khoảng | 7 ngày · 30 ngày · Tất cả | D | |
| Mục | Liên hệ theo kênh — góc phải «{N} lượt · {K} khách» | D | |
| Kênh | Gọi · Zalo · Telegram · WhatsApp; giữa vành «lượt» | D | |
| Mục | Gợi ý cho bạn · Nguồn lượt xem · Lượt xem theo ngày · Từng khách ({N}) | D | |
| Nguồn | Zalo · Facebook · Telegram · WhatsApp · Trang cá nhân · Không rõ; «{N} xem · {K} liên hệ» / «{N} xem · chưa liên hệ» | D | |
| Biểu đồ ngày | «lượt xem» · «khách xem» · «lượt liên hệ»; trục «dd/mm» · «hôm nay» | D | |
| Từng khách | «Gửi dd/mm · xem {k} lần · {kênh}»; nhãn Chưa xem / Đã xem / Đã liên hệ / Xem dd/mm / Đã chốt; logo TrueNest 16 px, `aria-label` «Khách TrueNest giới thiệu» | D | |
| Gợi ý T1–T3 | ba câu mục 4.1 | D | câu lý do của T2 ngoài «Bài đăng Facebook nên ghi rõ giá và thêm ảnh.»: C |
| Ghi chú cuối màn | «Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào.» | D (nửa sau) | **bỏ** nửa đầu «Link gửi nhiều căn: lượt xem link được tính cho mọi căn trong link.» (trái quyết định Khanh 11/12) |
| Vì sao chưa ai xem? (m12) | tiêu đề; dòng 6 ô số 0; dòng đầu «{giá} /tháng · chưa ai xem 14 ngày» | D | |
| Gợi ý sửa | xem bảng 4.2 cột «Câu duyệt» | D cho luật 1–3; C cho 4 (m12), 5, 6 | |
| Chú thích m12 | Gợi ý tính từ giá, ảnh, thông tin của căn và danh sách khách của bạn. Giá thị trường chỉ so khi có từ 5 căn tương tự. | D | |
| Ghi chú dữ liệu cũ (`data_since`) | — | C | chưa có câu |

### 8.2 Báo cáo trang (C) và Hiệu quả từng căn (D)
| Chỗ | Câu | Nhãn |
|---|---|---|
| Mục lối vào | Hiệu quả trang; góc phải «30 ngày qua» (Miễn phí: chip «Premium») | D |
| Chân lối vào | Xem báo cáo trang (Miễn phí: Xem gói Premium) | D |
| Khoá Miễn phí (m03) | Xem khách đến từ đâu, căn nào được xem nhiều, khách bấm gọi, Zalo, Telegram, WhatsApp từ trang của bạn. | D |
| Tiêu đề màn | Hiệu quả trang cá nhân; dòng phụ «/m/{tên} · {N} căn đang hiện» | D |
| 6 ô | Mở trang · Khách xem · Xem căn · Liên hệ · Lịch xem · Chốt thuê | D |
| Mục | Gợi ý cho bạn · Khách đến từ đâu (góc phải «{N} lượt mở») · Căn được xem nhiều nhất (góc phải «Tất cả {N} căn») · Liên hệ theo kênh («{N} lượt · {K} khách») · Khách làm gì trên trang · Lượt mở theo ngày | D |
| Nguồn | Facebook · Zalo · Google · Telegram · Mở trực tiếp · Không rõ; «{N} mở · {K} liên hệ» / «{N} mở · chưa liên hệ» | D |
| Căn | «{N} lượt xem · {K} liên hệ» / «{N} lượt xem · chưa liên hệ» | D |
| Hành vi | Mở bản đồ · Lọc hoặc tìm căn · So sánh căn · Lưu căn · Chia sẻ trang | D |
| Biểu đồ | «lượt mở» · «khách» · «liên hệ» | D |
| Gợi ý P1–P3 | ba câu mục 4.3 | D |
| Chú thích cuối màn C | Một khách mở trang nhiều lần trong 30 phút tính một lượt. Lượt bạn tự mở và bot xem trước link không tính. «Xem căn» gồm cả căn mở từ trang này, không gồm link gửi riêng cho khách. | D |
| Tiêu đề D | Hiệu quả từng căn; dòng phụ «{N} căn trên trang · 30 ngày qua» | D |
| Lọc D | Lượt xem · Liên hệ · Chưa ai xem | D |
| Dòng D | «{N} xem · {K} liên hệ · {L} lịch xem» / «Chưa ai xem»; nhãn «Đã chốt» | D |
| Chú thích D | Chạm một căn để mở báo cáo của căn đó. Lượt xem gồm cả lượt mở từ trang cá nhân và từ link gửi khách. | D |
| D lọc Chưa ai xem | dòng phụ «{N} căn không ai mở 14 ngày qua»; dòng căn «Chưa ai xem 14 ngày» + lý do; chú thích «Mỗi căn ghi một lý do có thể làm khách không mở. Chạm để xem đủ gợi ý và sửa ngay.» | D |
| Rỗng / lỗi riêng của C, D | — | C |

### 8.3 Tên khoá gói, câu quản trị
`FEATURE_NAME_VI["listing_report"]` — C.

---

## 9. Test chấp nhận cần có (danh sách ca, chưa viết code)

Dùng tệp DB tạm (fixture `path`), giờ giả (`now=`), không gọi mạng. Mỗi ca chạy < 30 giây.

**Số đếm (báo cáo căn)**
1. Link một căn gắn khách A, mở 1 lần → Đã gửi 1, Lượt xem 1, X/N = 1/1.
2. Hai link (khách A, B) chứa L; chỉ A mở → «unseen» = 1, clients_seen = 1.
3. Link gắn khách đã huỷ / prepared chưa xác nhận → không vào Đã gửi.
4. «Sao chép link» và @bot mở 3 lần, bấm Zalo 1 lần → Lượt xem +3, Liên hệ +1, Đã gửi không đổi, K khách không đổi.
5. Lịch xem: 1 `viewings` + 1 `share_bookings` đã nối `viewing_id` của chính buổi đó → 1; booking chưa nối → +1; buổi đã huỷ → 0.
6. Deal `listing_id=L` ngoài khoảng 7 ngày, trong 30 ngày → 7d: 0, 30d: 1.
7. Khách `source='renter_bot'` được gửi L → ô TrueNest 1/N và hiện trong «Từng khách» với cờ `truenest` (khác luật H7 8.1).
8. Biên ngày VN: lượt mở lúc 23:59 và 00:01 giờ VN rơi vào hai ngày khác nhau; khoảng 7 ngày gồm hôm nay.

**Chống trùng, loại bot / tự mở**
9. Cùng khách mở cùng link 2 lần cách 29 phút → 1; cách 31 phút → 2.
10. UA `facebookexternalhit`, `TelegramBot`, `WhatsApp/2…`, UA rỗng → không vào Lượt xem, có vào `link_previews` đúng app.
11. `?own=1` → không đếm; beacon 3.1 và liên hệ từ trang `own` không ghi.
12. `/m/<tên>/<căn>` với UA rỗng → không đếm (đổi hành vi 3.3).
13. «Xem như khách» trên `/m/` mang cờ tự mở cho cả lượt (trang + chi tiết căn) → 0 lượt.

**Link nhiều căn**
14. Link 3 căn: mở danh sách + mở căn 2 → căn 2 có 1 lượt, căn 1 và 3 có 0; Dashboard «Khách xem căn» vẫn = 1.
15. `POST /s/<token>/seen` với căn không thuộc link → 200, không ghi.
16. Bấm Zalo khi đang mở căn 2 → liên hệ của căn 2.

**Nguồn**
17. UA có `FBAN` → facebook; Referer `l.facebook.com` → facebook; `share_pages.origin='inline'` → telegram; `copy` không UA dấu → unknown.
18. Token chỉ có lượt dán từ Zalo, lượt xem sau đó không dấu → zalo; lượt dán từ 2 app → unknown.
19. `/m/?src=fb` → Facebook trong «Khách đến từ đâu».

**Khoá Miễn phí**
20. MG Miễn phí (pilot tắt, không dùng thử): `GET /api/listing/{id}/report` → 200, 3 ô có số, 3 ô `null`, mảng rỗng, `locked` đủ trường.
21. Quản trị tắt `TIER_PREMIUM_LISTING_REPORT` → MG Miễn phí thấy đủ.
22. Chế độ thử bật → MG Miễn phí thấy đủ.
23. Thân JSON Miễn phí không chứa số Lịch xem/Chốt/TrueNest ở bất kỳ khoá nào.

**Quyền sở hữu**
24. MG B gọi báo cáo căn của MG A → 404, không lộ tên/giá.
25. Dòng từng khách không bao giờ chứa khách của MG khác (link `/m/` ask page do khách tạo).
26. `GET /api/broker-page/report` bỏ qua `broker_id` trong query (ngoài demo).

**Luật gợi ý ở biên**
27. Căn 9 lượt xem, nguồn Zalo 9 lượt 0 liên hệ → không T2/T3; 10 lượt → T2.
28. Nguồn 4 lượt 0 liên hệ → không T2; 5 → T2.
29. Khách gửi cách đây 2 ngày 23 giờ chưa xem → không T1; 3 ngày → T1.
30. Tối đa 3 gợi ý; thứ tự theo quyết định Q5.
31. 2.4: 0 lượt mở trong 14 ngày → «Chưa ai xem»; 1 lượt cách 13 ngày → không.
32. Giá +9,9% với 12 căn tương tự → không luật 1; +10% → có; +30% với 4 căn → không.
33. 4 ảnh → luật 2; 5 ảnh → không.
34. Căn thoả cả 5 luật → chỉ 3 lý do đầu theo thứ tự 1 → 5.
35. Màn D `sort=cold`: dòng lý do = lý do đầu tiên.

**Bốn trạng thái và ảnh**
36. Màn B, C, D, thẻ A: đang tải / rỗng / lỗi mạng / 401, mỗi trạng thái một ảnh 390×844 sáng và tối.
37. Ảnh 390 px khung đầu: màn B thấy 6 ô; màn C thấy 6 ô + gợi ý đầu; thẻ A rộng 358 px.
38. Cổng màu: grep mã hex trong tệp giao diện mới = 0; donut dùng `--brand-call` cho Gọi; bộ kiểm màu chạy lại cả 4 bộ × 2 chế độ.
39. Cổng lớp: `fetch(`, `window.Telegram`, `location.` chỉ trong `api2.js`, lớp bọc nền tảng, `m-data.js`.
40. Mở trong Telegram thật (một máy iOS hoặc Android) trước khi báo xong.

---

## 10. Chia lượt code (mỗi lượt một commit)

| Lượt | Việc | Tệp chính | Tệp dùng chung → tầng 2 test |
|---|---|---|---|
| L1 | Ghi dữ liệu `/s/`: `share_pages.origin` + đặt ở 6 đường tạo link; `funnel_listing_opens` + `POST /s/{token}/seen` + beacon trong `show()`; cờ `own` chặn beacon; `funnel_open_src`, `link_previews`, `share_contact_clicks.src`; `classify_visit`. Đo 2.1.a trên DB staging | `db/funnel.py`, `db/kho_metrics.py`, `db/share.py`, `db/broker_contacts.py`, `webapp/share.py`, `db/send_rules.py`, `db/prepared_share.py`, `broker_clients/feat_inline.py`, `db/copylink.py`, `db/guest_reply.py`, `webapp/server.py` | **Có** (`server.py`, `share.py`, `send_rules.py`) |
| L2 | Ghi dữ liệu `/m/`: `mpage_opens`, sửa lọc bot `detail_for`, `?own=1` + cờ trong `m-data.js`, `POST /m/{slug}/contact`, `/ev`, `/seen` (thẻ ≥ 1 giây), `compare` phía máy chủ; khoá khách theo Q1 | `webapp/broker_page.py`, `db/broker_page.py`, `webapp/static/m/m.js`, `m-data.js`, `m-save.js`, `webapp/server.py`, `webapp/static/v3/pages-broker-page.js` (chỉ `own=1`) | **Có** (`server.py`) |
| L3 | Bộ đọc + API: `db/listing_report.py` mới (số mục 2, luật 4, khoá gói); `FEATURE_TIER["listing_report"]`; 3 endpoint mục 6; `get_listing` giữ `activity` cho v2 | `db/listing_report.py` (mới), `db/gate.py`, `webapp/api.py`, `webapp/server.py`, `webapp/static/v2/api2.js` | **Có** (`api.py`, `server.py`, `api2.js`, `gate.py`) |
| L4 | Màn A + B: thẻ thay «Hoạt động» (giữ khung `data-bookings`), route `/listings/:id/report`, mục E, `--brand-call`, startapp `lr_` | `webapp/static/v3/pages-listings.js`, tệp trang mới `pages-report.js`, `tokens.css`, CSS v3, `webapp/static/v2/router.js` | **Có** (`router.js`, `tokens.css`) |
| L5 | Màn C + D: lối vào trong `/settings/kho`, `/settings/kho/report`, `/settings/kho/report/listings[/cold]`, startapp `mrep`, `mrl`, `mrl_cold`; cập nhật bản đồ trang | `pages-broker-page.js`, `pages-report.js`, `router.js`, `docs/design/v3-page-map-2026-11-23.md` | **Có** (`router.js`) |

Mỗi lượt: test của lượt + tầng nhanh (CLAUDE.md «Chạy test»); lượt có cột cuối «Có» chạy thêm tầng 2 trước khi gộp.
Thứ tự: L1, L2 (ghi càng sớm càng có dữ liệu) → L3 → L4 → L5. L4/L5 cần câu C của mục 8 đã duyệt hoặc ẩn phần đó.

---

## 11. Chưa rõ / cần Khanh quyết (không tự quyết)

- **Q1 «Khách xem» trên trang `/m/`:** khoá khách hiện đổi mỗi ngày nên không đếm được khách khác nhau trong 7/30 ngày
  (README dòng 30 giả định dùng được). Chọn (a) mã ngẫu nhiên trên máy khách 30 ngày, (b) cộng khách từng ngày, hay (c) bỏ ô.
  Ảnh hưởng cả «{K} khách» ở Liên hệ theo kênh của trang.
- **Q2 «Chia sẻ trang»:** `/m/` không có nút chia sẻ cho khách → sự kiện không có chỗ gắn. Thêm nút (cần mẫu + câu), hay bỏ
  dòng này khỏi «Khách làm gì trên trang»?
- **Q3 «Mở trực tiếp» khác «Không rõ» thế nào:** không Referer có thể là gõ tay, ứng dụng WhatsApp/Telegram, hay trình duyệt
  chặn Referer. Đề xuất: «Mở trực tiếp» = đến từ trang TrueNest (thẻ «Trang môi giới» trên `/s/`) hoặc `?src=direct`; còn lại
  «Không rõ».
- **Q4 Liên hệ ở đầu trang `/m/`** ghi vào bảng liên hệ chung thì Dashboard «Liên hệ» tăng (đúng nghĩa, nhưng số Dashboard
  đổi). Đồng ý không?
- **Q5 Thứ tự gợi ý căn:** README (T1 chưa xem 3 ngày → T2 → T3) khác ảnh mẫu đã duyệt (T3 đầu, T1 cuối). Thẻ A hiện gợi ý
  nào? Và ngưỡng «căn ≥ 10 lượt xem» có áp cho T1 không (đặc tả đề xuất: không)?
- **Q6 «Chốt thuê» của trang:** chưa có đường nối deal ↔ đặt lịch từ `/m/` [CK]. Định nghĩa đề xuất: deal có `listing_id` là
  căn trên trang VÀ khách của deal có booking qua token `/m/`. Chấp nhận hay tính mọi deal của căn trên trang?
- **Q7 Câu còn thiếu:** lý do 4 (m12), 5, 6 ở mục 4.2; câu P1 cho nguồn không phải Zalo/Facebook; câu lý do T2 ngoài mẫu;
  rỗng và lỗi riêng của C/D; ghi chú `data_since`; tên khoá gói; câu quyền riêng tư nếu chọn Q1(a).
- **Q8 Thời hạn lưu** bảng mới (`funnel_listing_opens`, `funnel_open_src`, `link_previews`, `mpage_*`): đề xuất 400 ngày
  để «Tất cả» có nghĩa trong năm đầu; bảng cũ hiện không xoá.
- **Q9 Miễn phí và trang cá nhân:** `s_stock` là Premium nên MG Miễn phí không có trang `/m/` và không thấy `/settings/kho`
  (402) → lối vào m03 không bao giờ hiện, trừ khi quản trị mở `s_stock`. Giữ m03 cho trường hợp đó, hay bỏ?
- **Q10 Lượt xem từ bot khách thuê:** khách TrueNest xem căn trên trang đề xuất của bot khách thuê (`renter_page_events`
  kind `click_listing` [ĐXM] `db/renter.py:99-104`) không nằm trong `funnel_opens`. Tính vào «Lượt xem» của căn (nguồn
  «TrueNest») hay không? Mẫu không có nguồn «TrueNest».
- **Q11 Liên hệ có chống trùng không:** hiện mỗi lượt bấm một dòng, không chống trùng; README chỉ nói chống trùng lượt mở.
  Đề xuất giữ «lượt bấm» như Dashboard, chỉ loại môi giới tự bấm.
- **Q12 Luật 5 «lâu chưa xác nhận còn trống»:** ngưỡng ngày chưa duyệt; đề xuất dùng đúng mốc của nhãn tuổi xác nhận 11/12 [CK].
- **Q13 Căn mới đăng** (< 14 ngày) có được gọi «không ai mở 14 ngày» không (đặc tả đề xuất: không).

### Chỗ README/mẫu lệch hiện trạng code hoặc lệch nhau
1. README dòng 30: «Khách xem» dùng `funnel.visitor_key` — khoá đổi theo ngày, không đếm được khách khác nhau nhiều ngày.
2. README dòng 24, 81: «lượt mở căn từ `/m/` ... bỏ bot» — `/m/` chỉ lọc `BOT_UA`, UA rỗng vẫn tính; không loại MG tự mở
   (nút «Xem như khách» không gắn `own`).
3. README dòng 82: «bấm liên hệ ... trên căn đó» đã ghi — đúng cho chi tiết căn; nút «Liên hệ» đầu trang `/m/` không ghi gì.
4. README dòng 32 / m06: «chia sẻ trang» — không có nút nào để đo.
5. Mẫu m03 (Miễn phí) — không hiện được khi `s_stock` là Premium.
6. shoot.py dòng 68 vẫn có câu «Link gửi nhiều căn: lượt xem link được tính cho mọi căn» — trái quyết định 11/12; bỏ.
7. README dòng 87 («chỉ ô Đã gửi hiện số») cũ hơn dòng 70 lượt 6 («hiện 3 ô») — shoot.py làm 3 ô; theo 3 ô.
8. README dòng 185-186 (câu rỗng, câu khoá) khác shoot.py dòng 135, 139 — theo shoot.py.
9. Ảnh mẫu dùng `--b-primary` cho Gọi (shoot.py dòng 30, 54; shoot_m.py dòng 64) — phải đổi sang token mới.
10. README dòng 33 ghi mốc 14 ngày «chưa duyệt», dòng 39 ghi Khanh duyệt — theo dòng 39 (đã duyệt).
11. «Đã gửi N lần» hôm nay đếm số link, không phải số khách; số «lượt xem trang» đang cao hơn thực tế (`view_count`).

## 12. Khanh quyết 11/12 (popup, sau khi đọc mục 11)
- **Q1 Khách xem của trang:** mã ngẫu nhiên lưu 30 ngày trên máy khách (không gắn tên, số điện thoại); đếm số khách
  khác nhau trong khoảng 7/30 ngày. «Tất cả» chỉ tính tới 30 ngày gần nhất của mã → ghi chú trên màn hoặc ẩn ô ở «Tất cả»
  (đặc tả lượt code 1 chọn, ghi lý do).
- **Q2 Chia sẻ trang:** THÊM nút chia sẻ cho khách trên `/m/`. Cần vẽ mẫu + câu chữ duyệt nguyên văn trước khi code
  phần này; dòng «Chia sẻ trang» trong báo cáo chỉ bật khi nút đã lên.
- **Q4 Liên hệ ở đầu trang `/m/`:** ghi vào bảng liên hệ chung; số Liên hệ trên Dashboard tăng theo từ ngày lên bản
  (ghi chú đổi định nghĩa trong ghi chú phát hành).
- **Q13 Căn mới:** có xét căn chưa đủ 14 ngày, tính từ lúc đăng; câu hiện «Chưa ai xem N ngày» với N = số ngày từ lúc
  đăng (hoặc 14 nếu đã quá 14 ngày). Câu này thay câu cố định «Chưa ai xem 14 ngày» — chờ duyệt nguyên văn.
- **Q3 Nguồn:** «Mở trực tiếp» = khách bấm từ trang TrueNest (thẻ «Trang môi giới» trên `/s/`...) hoặc link gắn
  `src=direct`; không dấu vết nào thì «Không rõ».
- **Q5 Thứ tự gợi ý căn:** như ảnh mẫu — nguồn khách liên hệ nhiều nhất (T3) → nguồn nhiều lượt xem mà 0 liên hệ (T2) →
  khách chưa xem sau 3 ngày (T1). Ngưỡng «căn ≥ 10 lượt xem» KHÔNG áp cho T1.
- **Q6 Chốt thuê của trang:** chỉ deal có `listing_id` là căn trên trang VÀ khách của deal đã đặt lịch qua token `/m/`.
- **Q8 Thời hạn lưu:** 400 ngày cho mọi bảng mới, quá hạn tự xoá; bảng cũ giữ nguyên.
- **Q9 Ảnh m03:** giữ, chỉ hiện khi quản trị mở `s_stock` cho gói Miễn phí.
- **Q10 Xem từ bot khách thuê:** tính vào Lượt xem của căn, thêm nguồn «TrueNest» vào Nguồn lượt xem (câu «TrueNest» là tên
  nguồn, cần ghi vào bảng câu chữ mục 8).
- **Q11 Liên hệ:** đếm mọi lượt bấm như Dashboard, chỉ loại môi giới tự bấm; vẫn hiện số khách bên cạnh.
- **Q12 Lâu chưa xác nhận:** dùng đúng mốc của nhãn tuổi xác nhận 11/12.
- **Còn mở:** Q7 (các câu chữ còn thiếu — phải soạn và Khanh duyệt nguyên văn trước lượt code giao diện); mẫu + câu cho nút
  chia sẻ trên `/m/` (Q2). Lượt code 1–2 (dữ liệu, không có chữ tới môi giới) không bị chặn bởi hai việc này.
- **Q7 câu chữ:** Khanh duyệt nguyên văn 11/12 toàn bộ bảng «Câu Q7 còn thiếu» và câu nút chia sẻ trong
  `ui/mock-listingreport-2026-12-11/README.md` (ảnh m14–m16, s04–s06). Mục 8 lấy các câu đó, nhãn D.
- **Căn vừa đăng:** chưa đủ 1 ngày không xét «Chưa ai xem»; từ ngày thứ 2 «Chưa ai xem {N} ngày», N tối đa 14.
- **Nút chia sẻ `/m/`:** Khanh chọn A2 11/12 (s07/s08): nút chỉ icon cạnh «Liên hệ», cao và bo góc bằng nút đó, nhãn đọc
  màn hình «Chia sẻ trang»; bấm → `navigator.share` nếu có, không thì bảng s04 (icon thương hiệu thật thay chữ Z/f/W/T).
  **Hết câu hỏi mở chặn code.**
