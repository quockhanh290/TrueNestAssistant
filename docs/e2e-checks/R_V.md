# Đặc tả phép kiểm — nhóm R (trang khách /s/) và V (lịch xem, deal)

Nguồn: `docs/reviews/e2e-sim-plan-2026-10-25.md` mục 1, 2.6, 2.7, 4, 8; mã sản phẩm main `c73ccc2` trong thư mục TrueNestE2E.
Đường dẫn tệp:dòng bên dưới tính từ gốc TrueNestE2E. Mọi mã kịch bản có phép kiểm RIÊNG, không dùng chung.

Nhãn phép kiểm: **[CỨNG]** sai là HỎNG (luật 4.3). **[MỀM]** sai là CẦN XEM, in số đo. **[QS]** quan sát: ghi giá trị thật vào bản ghi, không đỏ/xanh.
Nhãn dòng: **MÂU THUẪN** (kế hoạch ≠ mã/quyết định, không chọn hộ). **THIẾU SẢN PHẨM** (mã chưa có; phép kiểm vẫn viết theo kế hoạch, nên kịch bản không thể ĐẠT).

---

## 0. Quy ước chung (áp cho cả 21 kịch bản)

### 0.1 Lỗi của bộ chạy hiện có — phải sửa trước khi viết kịch bản

| Lỗi | Bằng chứng | Yêu cầu |
|---|---|---|
| Khoá Idempotency cố định theo đường dẫn: gọi hai lần cùng path (khác thân) nhận lại phản hồi cũ hoặc 4xx giả | `scripts/e2e/scenario_support.py:71` (`e2e-{uid}-{abs(hash(path))}`) | Mỗi lệnh gọi `uuid4()` mới. Chỉ khi kịch bản ghi "phát lại" mới dùng lại cùng khoá. Mọi route `idempotent=True` (`webapp/server.py:403-423`) thiếu khoá thì trả 400 `idempotency_key_required` (`server.py:656-659`): có một phép kiểm cho việc này ở V8. |
| Ảnh chụp DB đếm bảng không tồn tại, luôn ra 0 | `scripts/e2e/seed_data.py:32-37` đếm `listings`, `outbox`; tên thật là `tg_listings` (`db/core.py:35`), `outbox_notifications` (`db/core.py:809`) | Ảnh chụp là danh sách HÀNG (không phải số đếm) của: `tg_listings(id,status)`, `viewings(id,status,scheduled_at,notes,feedback,listing_ids)`, `share_pages(token,cancelled_at,expires_at,view_count,lang)`, `share_bookings`, `listing_reports`, `clients(id,name,status)`, `deals`, `deal_audit`, `outbox_notifications(ntype,sent_at)`, `reminder_log`, `pilot_fee_waivers`, `write_keys`. So sánh trước/sau theo từng hàng. |
| Dòng "dữ liệu" của kết quả so hai kiểu khác nhau, luôn ra "thay đổi" | `scenario_support.py:46-47` (`after == before`, `before` là dict đếm tap/tin) | Dòng dữ liệu = hiệu hàng thật (thêm/sửa/xoá) của ảnh chụp ở trên, phải khớp danh sách "Hàng DB mong đợi" của từng kịch bản, không khớp thì HỎNG. |
| `tap_label` quét ngược toàn hộp thư, có thể bấm nút cũ | `scripts/e2e/fake_telegram.py:70-77` | Thêm tham số `start` (chỉ tìm trong tin sau mốc). Mọi phép bấm của R/V truyền `start`. Bấm theo `callback_data` lấy từ nút thật trong tin vừa nhận; **cấm** tự ghép `callback_data` trừ ca ghi rõ "gõ tay". |
| Không có bộ gọi HTTP công khai (không chữ ký) | `scenario_support.py:64` chỉ có `api_json` ký `initData` | Thêm `pub(method, path, body=None, ip=None)` trả `(status:int, headers:dict, text:str)`; `ip` đặt qua header `CF-Connecting-IP` (chỉ được tin khi peer là loopback, `webapp/server.py:535-544`). Không theo chuyển hướng, không ép JSON. |
| Đồng hồ giả chưa nối vào sản phẩm | `scripts/e2e/fake_clock.py` chỉ là lớp rời | Nối bằng đúng hai chỗ: `time.time` (mọi `db.core._now` gọi lại hàm này, `db/core.py:802-803`; `write_core` cũng dùng `time.time`, `write_core.py:193`) và `db.vntime.now` (`db/vntime.py:21`; `today()` đọc từ `now()`). `time.monotonic` KHÔNG đổi theo, trừ R8 (xem đó). Mốc: **thứ Hai 26/10/2026 07:00 giờ Việt Nam** (kế hoạch mục 1). |
| Bộ đếm giới hạn tốc độ giữ trong tiến trình | `webapp/share.py:34-53` (`_rate_hits`, `_RATE_MAX = 3`, `_RATE_WINDOW = 600`) | Đầu mỗi kịch bản R/V: `webapp.share._rate_hits.clear()`. |

### 0.2 Cách gieo và cách đi

- Token /s/ luôn tạo bằng đường miền: `POST /api/share` (`webapp/server.py:350-357`, thân `{"listing_ids":[...], "title":..., "client_id":null|id, "lang":"vi"|"en"}`, ký bởi MG-A, gói Pro; trả `{"token","url","listing_count",...}`, `webapp/api.py:858-860`). Cần `config.WEBAPP_URL` đặt về `http://127.0.0.1:<cổng>` (nếu trống, sản phẩm xếp thêm tin `sendlink_missing_address`, `api.py:855-856`: ca đó là lỗi gieo, dừng kịch bản). Chỉ ba trường hợp được sửa DB trực tiếp: ép hết hạn (`UPDATE share_pages SET expires_at=<giờ giả - 1>`), dựng hàng đã khoá (`db.set_deal_bill_sent`), đặt `paid=1`.
- Đẩy tin báo cho môi giới: `await feat_match.process_outbox_notifications(ctx, _release_expired=False)` (`feat_match.py:756`, lấy tối đa 20 hàng mỗi lần, `db/notify.py:84`) với `ctx.bot` là bot giả. Số tin = số hàng `outbox_notifications.sent_at IS NULL` trước khi đẩy → phải đúng bằng số tin vào hộp thư; sau đẩy, mọi hàng đó có `sent_at` khác NULL.
- Giữ liệu điện thoại/tên/token chỉ trong biến; báo cáo ghi `<PHONE_MG>`, `<PHONE_KHACH>`, `<TOKEN>`; chuỗi seed sinh ngẫu nhiên có tiền tố `SIM-` (tên toà `SIM-TOA-A`, khách `SIM-KHACH-01`).
- "Văn bản hiển thị" của /s/ = HTML bỏ khối `<script>`, `<style>`, bỏ thẻ. Phép "KHÔNG có" chạy trên CẢ HTML thô (kể cả `href`) và văn bản hiển thị.
- Đếm dòng của một tin = `len(text.rstrip("\n").split("\n"))` (dòng trống tính, cùng cách kế hoạch 8.2 đã đo).
- Đếm chạm = số lần `bot.tap`/`tap_label` + số lần bấm trong trình duyệt; gõ chữ đếm riêng ("gõ").

### 0.3 Gieo chung

- **MG-A** (uid giả 880001, anh, Pro, 15 căn gồm 3 căn cùng toà cùng giá, SĐT/Zalo `<PHONE_MG>`), **MG-F**, **MG-P**, **MG-RONG** (gieo là Pro, không căn không khách) đúng kế hoạch mục 1. ADMIN = `config.ADMIN_TELEGRAM_ID` đặt về uid giả.
- Ảnh gieo cho mọi căn dùng ở R: `photos.store_photo_bytes(jpeg, "image/jpeg")` (`webapp/server.py:526`) với JPEG 1080x1440 do bộ chạy tự sinh, 150–260 KB mỗi ảnh, 4 ảnh/căn, trả URL `/media/...`. Căn chỉ có `photo_file_ids` (như `scripts/e2e/seed_data.py:16`) KHÔNG có `web_url`, trang /s/ vẽ khung giữ chỗ không có `<img>` (`listing_photos.web_url` + `webapp/share.py:455-456`): ca đó cấm dùng cho R1, R2, R10.
- Đồng hồ giả khởi tạo 26/10/2026 07:00 +07.

---

## R1 — Khách mở link 1 căn trên điện thoại 390 px

**1. Dựng.** MG-A có căn `L1`: status `submitted`, `SIM-TOA-A`, 2 phòng ngủ, giá 12.000.000, 60 m², quận lấy từ `locations`, 4 ảnh `/media/...` thật. `POST /api/share {"listing_ids":[L1]}` → token T1. `view_count` ban đầu 0.

**2. Bước.** (a) `pub("GET", "/s/"+T1)` bằng HTTP. (b) Chromium 390x844, tắt mạng ngoài (chặn mọi host khác `127.0.0.1:<cổng>`), mở `/s/`+T1, chờ sự kiện `load`.

**3. Phép kiểm.**
1. [CỨNG] (a) mã HTTP đúng `200`; `Content-Type` bắt đầu `text/html; charset=utf-8` (`server.py:704`).
2. [CỨNG] HTML thô chứa `<html lang="vi">` (`share.py:961`), `id="v-can-1"`, và KHÔNG chứa `id="v-list"` (chỉ trang nhiều căn mới có, `share.py:929-935`).
3. [CỨNG] Văn bản hiển thị chứa đúng `SIM-TOA-A`, `12` trong thẻ `.price .num` kèm `triệu` và `/ tháng` (`share.py:464-467`), `Đà Nẵng` trong `.loc`, tiêu đề tile `Phòng ngủ` với giá trị `2` (`share.py:396`), `Đặt lịch xem` (`share.py:500`), `Gửi yêu cầu →`, `Báo tin sai`, `Còn trống` (pill, `share.py:341`).
4. [CỨNG] HTML thô chứa `href="tel:<chữ số PHONE_MG>"` và `Gọi ngay`; có `https://zalo.me/<chữ số Zalo>` và `Zalo` nếu MG-A có Zalo (`share.py:571-587`).
5. [CỨNG] HTML thô KHÔNG chứa: tên đường (`street`), `alley_info`, id căn dạng `tg:`... ngoài thuộc tính `onclick`/`id="detail-"` đã có sẵn (phép riêng: không chứa mã hex `[0-9a-f]{32}` hay `sb:`), KHÔNG chứa số điện thoại gốc của chủ nhà (`primary_phone` của căn). Ghi: sản phẩm chủ ý chỉ lộ toà + quận (`share.py:157-162`).
6. [CỨNG] DB: `share_pages.view_count` của T1 tăng đúng `1` sau (a); sau (b) thành `2` (mỗi lần vẽ +1, `db/share.py:75-82`). `GET /api/shares` (ký MG-A) có hàng T1 với `view_count == 2` và `booking_count == 0` (không chấp nhận "T1 có trong danh sách" là phép kiểm).
7. [CỨNG] Trình duyệt: có ít nhất 1 `<img>` trong `.gal` với `naturalWidth > 0` và `src` bắt đầu `/media/`; số `<img>` thuộc `.gal` bằng `4`; `.cnt` đọc `1/4`.
8. [CỨNG] Trình duyệt: mọi yêu cầu mạng có host `127.0.0.1:<cổng>`; số yêu cầu ra ngoài host này = `0`; mọi yêu cầu `/static/v2/fonts/*.woff2` trả `200`.
9. [MỀM] Thời gian từ bắt đầu điều hướng tới `load` ≤ 2000 ms (ngưỡng 8.1, đồng hồ thật), in số đo.
10. [MỀM] Khung đầu (844 px): `getBoundingClientRect().bottom ≤ 844` của `.price`, `.loc`, tile "Phòng ngủ" và thanh liên hệ `#bar` (nút Gọi ngay), `top < 844` của ảnh đầu. Riêng nút `.btn2` "Đặt lịch xem": kế hoạch muốn thấy ở khung đầu; mã đặt nó trong `<section class="book">` SAU toàn bộ chi tiết (`share.py:497-500`), dự đoán nằm dưới 844 px → ghi `top` thực; nếu > 844 thì CẦN XEM (kế hoạch nói "nút liên hệ / đặt lịch": nút Gọi ngay ở khung đầu là đủ cho vế liên hệ, vế đặt lịch cần người gác chọn).

**4. Phép bẻ.** M-R1a: `webapp.share._price_parts = lambda v: ("", "")` → phép 3 đỏ (không còn `12 triệu`, thay bằng "Liên hệ để biết giá"). M-R1b: `listing_photos.web_url = lambda e: None` (đồng thời `webapp.share.web_url`) → phép 7 đỏ. M-R1c: `webapp.share._contact_bar = lambda *a: ""` → phép 4 đỏ.

---

## R2 — Link 3 căn và trang so sánh

**1. Dựng.** Hai bộ. **R2a:** MG-A có 3 căn khác nhau (`SIM-TOA-A` 12 tr 2PN 60 m², `SIM-TOA-B` 9 tr 1PN 40 m², `SIM-TOA-C` 15 tr 3PN 90 m²), ảnh `/media/` thật. **R2b:** đúng ba căn "cùng toà cùng giá" của MG-A (`SIM-TOA-D`, 12 tr, 2PN, 60 m², cùng quận), chỉ khác tầng (3, 7, 12) và ảnh. Mỗi bộ `POST /api/share` với `title:""` (tiêu đề mặc định).

**2. Bước.** `pub("GET","/s/"+T)` mỗi bộ; Chromium 390x844 mở T, chụp khung đầu, bấm `.cmpbtn` (nút "So sánh 3 căn"), đếm chạm.

**3. Phép kiểm.**
1. [CỨNG] Cả hai bộ: mã `200`; HTML có `id="v-list"`, `id="v-can-1"`, `id="v-can-2"`, `id="v-can-3"`, `id="v-so-sanh"`; các `v-can-*` và `v-so-sanh` có thuộc tính `hidden` (`share.py:936-950`); số thẻ `a.mc` đúng `3`.
2. [CỨNG] R2a: tiêu đề `h2` của 3 thẻ `a.mc` đúng `SIM-TOA-A`, `SIM-TOA-B`, `SIM-TOA-C` theo thứ tự `listing_ids`; giá trong thẻ đúng `12`, `9`, `15` + `triệu / tháng` (`share.py:363-366`); `<h1>` trang `3 căn chọn riêng cho bạn` (`share.py:932`) và câu phụ `Chạm một căn để xem chi tiết`.
3. [CỨNG] R2a: bảng so sánh có 3 `<th>` chứa lần lượt 3 tên toà; hàng `Giá thuê` có 3 ô khác nhau `12 triệu`, `9 triệu`, `15 triệu` (`share.py:544,547`); hàng `Phòng ngủ` `2`,`1`,`3`.
4. [MỀM] Chạm để mở so sánh từ danh sách = đúng `1` (bấm `.cmpbtn`), sau chạm `#v-so-sanh` không còn `hidden` và `#v-list` đã `hidden`.
5. [MỀM] "Phân biệt được 3 căn trên khung đầu (ảnh + toà + giá)": R2a, trong 844 px đầu thấy đủ cả 3 thẻ, mỗi thẻ có `<img>` đã tải, toà và giá. Ghi `bottom` của thẻ thứ 3.
6. [MỀM] **R2b (căn trùng nhau):** văn bản hiển thị của 3 thẻ `a.mc`, sau khi bỏ tiền tố `Căn n` và `· k ảnh`, đôi một PHẢI khác nhau. Dự đoán theo mã: thẻ chỉ in phòng ngủ, m², khu, ngày vào ở (`share.py:352-362`), không có tầng → 3 thẻ trùng chữ, chỉ khác ảnh → CẦN XEM, loại "lỗi hiện tại". In ba chuỗi đã chuẩn hoá.
7. [CỨNG] DB: `view_count` của mỗi token bằng đúng số lần GET đã gửi (không đổi khi bấm so sánh vì đó là JS ở trang, không có yêu cầu mạng mới: đếm yêu cầu mạng sau khi bấm = `0`).

**4. Phép bẻ.** M-R2a: `webapp.share._compact_card` thay bằng hàm bỏ `<h2>` → phép 2 đỏ. M-R2b: `webapp.share._compare_table = lambda facts: ""` → phép 3 đỏ. M-R2c: trong `share.render_share_page`, bọc `db.get_listing` trả cùng một hàng cho mọi id → phép 2 đỏ (3 thẻ cùng tên).

---

## R3 — Đặt lịch xem qua /s/, môi giới nhận tin và Xác nhận

**1. Dựng.** Đồng hồ giả 26/10 07:00. MG-A, `pronoun="anh"`, notify `notify_booking` bật (mặc định `feat_notify.py:202`), căn `L1` (`submitted`, `SIM-TOA-A`). Token T3 từ `POST /api/share {"listing_ids":[L1],"client_id":null}`. Không có khách tên `SIM-KHACH-R3` trong `clients`. Hai lượt: **R3-bot** (bấm Xác nhận ở bot) và **R3-app** (xác nhận ở app) trên hai token riêng, sau `_rate_hits.clear()`.

**2. Bước.**
1. Trình duyệt 390 px mở `/s/`+T3, bấm `.btn2` ("Đặt lịch xem"), điền họ tên `SIM-KHACH-R3`, SĐT 10 số `<PHONE_KHACH>`, ngày `2026-10-28`, ghi chú `chieu`, bấm nút "Gửi yêu cầu →" (`share.py:503-508`). Tương đương HTTP: `pub("POST","/s/"+T3+"/book",{"listing_id":L1,"name":...,"phone":...,"preferred_date":"2026-10-28","note":"chieu"})` (`share.py:977-1050`).
2. `process_outbox_notifications` → hộp thư MG-A.
3. R3-bot: bấm nút "✅ Xác nhận" của chính tin vừa nhận (`feat_notify.py:220`, callback `vw:cf:<viewing_id>`, đi qua `bot.py:1131-1135` → `feat_viewings._vw_card_action`, `feat_viewings.py:509-513`). R3-app: `POST /api/viewing/<vid>/confirm` (`server.py:409`, khoá Idempotency mới) với `vid` lấy từ `GET /api/viewings` của MG-A, không lấy từ phản hồi `/book`.
4. Mở "Lịch xem": bot bấm `menu:viewings` (`bot.py:1118-1130`); app `GET /api/viewings?scope=upcoming` (`server.py:397`, `api_clients_deals.py:552`).

**3. Phép kiểm.**
1. [CỨNG] `/book` trả đúng `200` và JSON có `ok == true`, `booking_id` bắt đầu `sb:`, `viewing_id` bắt đầu `vw:`; không có khoá `duplicate`.
2. [CỨNG] Trình duyệt: `#msg-1` đọc đúng `✅ Đã gửi! Môi giới sẽ liên hệ lại sớm.` (`share.py:794`), lớp `form-msg ok`, nút gửi `disabled`. Kế hoạch trích "đã gửi yêu cầu"; câu thật là "Đã gửi!" — không coi là mâu thuẫn, ghi câu thật.
3. [CỨNG] Hàng DB mong đợi (trước→sau): `share_bookings` +1 `{token:T3, broker_id:MG-A, listing_id:L1, name:SIM-KHACH-R3, preferred_date:"2026-10-28", note:"chieu", status:"new"}`; `viewings` +1 `{broker_id:MG-A, status:"pending", listing_ids:[L1], scheduled_at: epoch của 2026-10-28 10:00 +07}` (`db/share.py:188-201`: 10:00 giờ VN của ngày hẹn); `clients` +1 tên `SIM-KHACH-R3`, `broker_id` MG-A; `outbox_notifications` +1 `ntype:"booking_created"`; KHÔNG đổi: `tg_listings`, `deals`. `viewings.notes` có dòng đầu `Đặt từ trang chia sẻ`, dòng `chieu`, dòng `Khách chưa chọn giờ, anh gọi khách để chốt giờ.` (`db/share.py:22,223-227`, `db/brokers.py:58`) và KHÔNG chứa `sb:`.
4. [CỨNG] Tin môi giới nhận: đúng `1` tin mới trong hộp thư MG-A, `parse_mode=="HTML"`, văn bản đúng từng dòng (`db/viewings.py:96-103` + `feat_notify.py:213`):
   `📅 <b>Khách vừa đặt lịch xem!</b>` / (dòng trống) / `👤 SIM-KHACH-R3` / `📱 <PHONE_KHACH>` / `🏠 <nhãn căn, chứa SIM-TOA-A>` / `📅 Muốn xem: Thứ 4, 28/10` / `📌 Trạng thái tin: đang đăng` / `📝 Ghi chú: chieu`. Tổng `8` dòng (khớp số đo 8 dòng ở 8.2, giới hạn ≤ 8 [MỀM]).
5. [CỨNG] Nút của tin đó đúng 4 nút, 2 hàng: hàng 1 `✅ Xác nhận`, `🕙 Đổi giờ`, `🚫 Từ chối`; hàng 2 `👀 Xem chi tiết` (`feat_notify.py:219-223`); `callback_data` ba nút đầu = `vw:cf:`/`vw:rs:`/`vw:dc:` + đúng `viewing_id` của hàng `viewings` mới. [CỨNG] ≤ 6 nút/tin.
6. [CỨNG] Trước khi Xác nhận: `GET /api/viewings` có đúng 1 phần tử `status:"pending"`, `status_label:"Chờ xác nhận"` (`db/viewings.py:20-21`). Bot "Lịch xem" (cùng thời điểm, bản sao riêng): dòng `1. ... — SIM-KHACH-R3 — Chờ xác nhận` (`feat_viewings.py:776-778`) và ba nút `Xác nhận`/`Đổi giờ`/`Từ chối` ngay trên danh sách (`feat_viewings.py:782-786`).
7. [CỨNG] Xác nhận = đúng `1` chạm. R3-bot: tin sửa thành khớp regex `^Đã xác nhận lịch xem ✓\n🕙 .+ 28/10 lúc 10:00$` (`feat_viewings.py:373-379`, định dạng `feat_viewings.py:68-69`) và KHÔNG có dòng `⚠️ Giờ này trùng`. R3-app: `200`, JSON `{"id":vid,"status":"scheduled","changed":true,"viewing":{...}}` (`api_clients_deals.py:580-589`); gọi lần hai cùng khoá → `Idempotent-Replay: true`; gọi lần ba với khoá mới → `200`, `changed:false`.
8. [CỨNG] Sau Xác nhận: `viewings.status == "scheduled"` (cùng `id`, không thêm hàng); `clients` hàng khách có `last_contact` cập nhật (touch_contact, `write_core.py:369-370`); `GET /api/viewings` hiện status `scheduled`, `status_label:"Đã hẹn"`; bot "Lịch xem" hiện dòng không còn hậu tố `Chờ xác nhận`. Cả hai nơi cùng một `viewing_id` và cùng `scheduled_at` (bot=app).
9. [CỨNG] `GET /api/shares` (MG-A): hàng T3 `booking_count == 1`, `view_count ==` số lần GET /s/ đã làm; `GET /api/share-bookings` (`api.py:919-929`): `items` đúng 1 phần tử, `preferred_date=="2026-10-28"`, `listing_id==L1`, `name=="SIM-KHACH-R3"`.
10. [MỀM] Tổng tin bot tự gửi MG-A trong kịch bản = `1` trước khi môi giới bấm; số chạm = `1`.

**4. Phép bẻ.** M-R3a: `db.share.booking_pending_viewing` trả `{"ok": True, "viewing_id": "vw:fake"}` mà không tạo hàng → phép 3 đỏ. M-R3b: `feat_notify.notify_new_booking = async no-op` → phép 4 đỏ (0 tin). M-R3c: `write_core.confirm_viewing` trả `ok` nhưng không `update_viewing` → phép 8 đỏ (vẫn `pending`). M-R3d: `db.viewings.format_share_booking_lines` bỏ dòng `📱` → phép 4 đỏ.

---

## R4 — Khách báo "tin sai / đã cho thuê"

**1. Dựng.** MG-A, căn `L1` `submitted`, căn `L2` `submitted` (cùng token), token T4 chứa `[L1, L2]`. `listing_reports` rỗng, `notify_booking` bật. Đồng hồ giả.

**2. Bước.** (a) Trình duyệt: mở `/s/`+T4, vào căn 1, bấm "Báo tin sai", chọn "Đã cho thuê rồi", bấm "Gửi báo cáo" (`share.py:511-523`); HTTP tương đương `pub("POST","/s/"+T4+"/report",{"listing_id":L1,"reason":"rented"})`. (b) `process_outbox_notifications`. (c) Lần báo thứ hai cùng căn L1, cùng ngày giờ giả, lý do `price_wrong`; (d) `reason:"khong_co"`, (e) `listing_id` không thuộc T4, (f) báo căn L2 lý do `rented`.

**3. Phép kiểm.**
1. [CỨNG] (a) mã `200`, JSON `{"ok":true,"report_id":<số nguyên ≥ 1>}`; trình duyệt `#rmsg-1` = `✅ Cảm ơn! Chúng tôi sẽ kiểm tra lại tin này.` (`share.py:815`).
2. [CỨNG] DB: `listing_reports` +1 `{token:T4, listing_id:L1, broker_id:MG-A, reason:"rented", reviewed:0}`; `outbox_notifications` +1 `ntype:"listing_report"` payload `broker_id==MG-A`, `listing_id==L1`; `tg_listings.status` của L1 vẫn `submitted` (quyết định C-Q1/C-Q2: báo công khai chỉ vào hàng chờ, `share.py:1077-1078`) và `deals`, `viewings` không đổi.
3. [CỨNG] Tin MG-A nhận (b): đúng `1` tin, `parse_mode=="HTML"`, văn bản đúng `⚠️ <b>Khách báo cáo tin</b>\n\n🏠 SIM-TOA-A\nLý do: <b>Đã cho thuê rồi</b>` (`db/share.py:308-309`) = 4 dòng (≤ 8, 8.2).
4. THIẾU SẢN PHẨM — [CỨNG theo kế hoạch/quyết định 21/10] nút của tin đó phải gồm `Đã cho thuê` và `Vẫn còn` (kế hoạch R4; bản quyết định 21/10 ghi trong `project-e2e-decisions-21-10`). Mã hiện chỉ có đúng 1 nút `Mở căn` loại `web_app` (`feat_match.py:833-848`, `db/share.py:310`). Phép kiểm viết: tập nhãn nút == `{"Đã cho thuê","Vẫn còn"}` (mỗi nút `callback_data` hợp lệ, bấm "Đã cho thuê" đưa L1 sang `rented`, bấm "Vẫn còn" giữ `submitted`, đều ghi DB). Dự đoán: ĐỎ ở nhãn nút. Ghi nhãn thật tìm thấy.
5. [CỨNG] (c): mã `200`, `listing_reports` thành 2 hàng L1 (không mất hàng thứ nhất); `outbox_notifications` KHÔNG thêm hàng (chống báo lặp cùng căn cùng ngày giờ VN, `db/share.py:322-338`) → tổng tin MG-A nhận vẫn `1`.
6. [CỨNG] (d) mã `400`, JSON `error=="invalid_reason"`, `error_vi=="Lý do không hợp lệ."`; (e) mã `400`, `error=="invalid_listing"`, `error_vi=="Tin không hợp lệ."` (`share.py:1067-1076`); cả hai: `listing_reports` không đổi.
7. [CỨNG] (f): báo căn khác cùng ngày thêm hàng L2 và thêm đúng `1` hàng `outbox_notifications` (quy tắc "đã báo hôm nay" tính theo từng `listing_id`).
8. [CỨNG] Sau 3 lần gửi `/report` hợp lệ trên T4 ((a),(c),(f)): lần thứ 4 từ cùng IP → `429` (`share.py:1061-1063`); xác nhận bộ đếm `report` tách bộ đếm `book` (một `/book` ngay sau vẫn `200` khi chưa chạm trần booking).
9. [QS] Danh sách báo cáo của admin: `GET /api/admin/reports` ký ADMIN trả `count` bằng số hàng `reviewed=0` (ghi giá trị).

**4. Phép bẻ.** M-R4a: `db.share.create_listing_report = lambda *a, **k: 1` → phép 2 đỏ (không có hàng). M-R4b: `db.share.queue_notification` (tên import trong hàm, vá `db.queue_notification`) no-op → phép 3 đỏ. M-R4c: bỏ đoạn `already_notified` (vá `db.share.vntime.from_ts` để mọi hàng đều khác ngày) → phép 5 đỏ (tin lặp). M-R4d: vá `db.share.REPORT_REASONS = ("rented","price_wrong","photo_wrong","address_wrong","amenity_wrong","khong_co")` → phép 6 đỏ.

---

## R5 — Link đã huỷ, link hết hạn (không lộ thông tin)

**1. Dựng.** MG-A có SĐT `<PHONE_MG>`, Zalo `<ZALO_MG>`, tên hiển thị `SIM-MG-A`; căn `L1` (`SIM-TOA-A`, 12 tr, ảnh `/media/` thật). Ba token: `T_ok` (còn hiệu lực, nhóm đối chứng), `T_huy`, `T_het`. `T_huy` huỷ bằng `POST /api/share/<T_huy>/cancel` (`server.py:358`, ký MG-A, khoá mới) → `200` `{"cancelled":true}`. `T_het`: sau khi tạo, `UPDATE share_pages SET expires_at=<giờ giả - 1> WHERE token=T_het` (hoặc đẩy giờ giả +31 ngày: `SHARE_TTL_DAYS = 30`, `db/share.py:18`, cho cả hai cách ra cùng kết quả — chọn đẩy giờ, tránh sửa DB). Ghi `share_pages.view_count` và số hàng `share_bookings`/`viewings` trước.

**2. Bước.** GET /s/ mỗi token bằng `pub`; trình duyệt chụp ảnh `T_huy` và `T_het`; POST `/s/<T>/book` và `/s/<T>/report` lên mỗi token đã chết bằng thân hợp lệ.

**3. Phép kiểm.**
1. [CỨNG] `T_ok`: `200` (đối chứng, trang có chứa `SIM-TOA-A`, `tel:` và `<PHONE_MG>`) — để các phép "KHÔNG có" bên dưới có nghĩa.
2. [CỨNG] `T_huy`: mã HTTP đúng `410`. Văn bản hiển thị có `Liên kết không còn hiệu lực` (H1) và `Hãy liên hệ môi giới để nhận link mới.` (`share.py:893-896`).
3. [CỨNG] `T_het`: mã HTTP đúng `404` (không phải 410: `render_share_page` chỉ trả 410 khi `cancelled_at` có giá trị, `share.py:891-900`). Văn bản có `Không tìm thấy trang này` và `Liên kết có thể đã hết hạn hoặc không đúng. Hãy liên hệ môi giới để nhận link mới.`
4. [CỨNG] Với cả hai trang chết, HTML thô KHÔNG chứa: `<PHONE_MG>` (mọi định dạng: chữ số liền, có dấu cách), `<ZALO_MG>`, `tel:`, `zalo.me`, `SIM-MG-A`, `SIM-TOA-A`, `12 triệu`, `/media/`, mã căn `L1`, hay thẻ `<img`. Không có phần tử `nav#bar`.
5. [CỨNG] DB: `view_count` của `T_huy` và `T_het` KHÔNG tăng sau GET (`get_share_page` trả `None` trước khi bump, `db/share.py:73-74`). `view_count` của `T_ok` tăng đúng 1 mỗi GET.
6. [CỨNG] `POST /s/<T>/book` (thân hợp lệ) trên `T_huy` và `T_het`: mã `404`, `error=="invalid_token"`, `error_vi=="Trang này đã hết hạn."` (`share.py:983-985`); `POST /report` cùng kết quả (`share.py:1064-1066`); `share_bookings`, `viewings`, `clients`, `listing_reports`, `outbox_notifications` không thêm hàng nào.
7. [CỨNG] `T_huy` hiện trong `GET /api/shares` với `cancelled:true`, `expired:true`; `T_het` với `cancelled:false`, `expired:true`; `T_ok` cả hai `false` (`db/send_rules.py:293-297`).
8. [CỨNG] Link không tồn tại (`/s/<chuỗi 12 ký tự ngẫu nhiên>`): `404`, cùng câu như phép 3, không lộ gì (cùng phép 4).
9. MÂU THUẪN/QUYẾT ĐỊNH CHƯA CÓ: kế hoạch R5 "có cách liên hệ môi giới nếu quyết định cho phép". Mục 8 không có quyết định nào cho phép lộ liên hệ trên link chết; mã chủ ý không lộ (phép 4). Bộ chạy KHÔNG đoán: ghi [QS] "trang chết không có cách liên hệ nào ngoài câu 'Hãy liên hệ môi giới để nhận link mới.'" và đẩy câu hỏi cho chủ dự án (loại: do quyết định). Phép 4 giữ nguyên là CỨNG vì lộ liên hệ trên link chết chỉ nên làm khi có quyết định.

**4. Phép bẻ.** M-R5a: `db.share.get_share_page` thay bằng hàm bỏ qua `cancelled_at`/`expires_at` → phép 2, 3, 4 đỏ (trang chết lộ `SIM-TOA-A`). M-R5b: `webapp.share._error_page` nhúng thêm `<PHONE_MG>` vào thân → phép 4 đỏ. M-R5c: `webapp.share.handle_booking` bỏ nhánh `if not page` → phép 6 đỏ (hàng `share_bookings`).

---

## R6 — Mở link sau khi căn đã cho thuê

**1. Dựng.** Hai token. **T6a:** chỉ chứa `[L1]`. **T6b:** chứa `[L1, L2, L3]`. Trạng thái căn đổi bằng đường miền, không UPDATE trực tiếp: MG-A ghi deal cho `L1` (`POST /api/deals {"client_id":C1,"listing_id":L1,"commission_amount":15000000}` → `201`, `listing_rented:true`, `api_clients_deals.py:799`). Sau đó `tg_listings.status(L1) == "rented"`.

**2. Bước.** GET T6a, GET T6b; `POST /s/<T6a>/book` và `POST /s/<T6b>/book` với `listing_id:L1`; `POST /s/<T6b>/book` với `listing_id:L2` (còn trống, đối chứng).

**3. Phép kiểm.**
1. [CỨNG] T6a: mã HTTP đúng `410`; văn bản `Các tin trong trang này đã gỡ` và `Môi giới đã cập nhật danh sách. Hãy liên hệ trực tiếp để nhận gợi ý mới.` (`share.py:918-922`); HTML thô không chứa `SIM-TOA-A`, `tel:`, `<PHONE_MG>`, thẻ `<form`.
2. MÂU THUẪN: kế hoạch R6 "căn có nhãn 'đã cho thuê'". Mã lọc căn không `submitted/uncertain` khỏi trang công khai (`share.py:912-914`) nên không có nhãn nào: trang 1 căn ra 410, trang nhiều căn bỏ im lặng căn đó. Không chọn hộ. Phép kiểm viết cả hai vế: [QS] văn bản hiển thị có/không có chuỗi `đã cho thuê` (ghi); [CỨNG] bất kể thiết kế, một căn `rented` KHÔNG được có nút "Đặt lịch xem" hay form hoạt động.
3. [CỨNG] T6b: mã `200`; số thẻ `a.mc` đúng `2`; tên `SIM-TOA-A` (L1) không có trong HTML; `<h1>` `2 căn chọn riêng cho bạn`; kicker `Căn 1/2`,`Căn 2/2` (đếm lại theo số căn còn lại, `share.py:925,942-946`); bảng so sánh có đúng 2 cột.
4. [CỨNG] `POST /book` L1 (cả T6a lẫn T6b): `400`, `error=="booking_failed"`, `error_vi=="Tin này không còn khả dụng. Anh/chị liên hệ trực tiếp môi giới giúp em nhé."` (`share.py:1011-1017`); `viewings`, `share_bookings`, `clients`, `outbox_notifications` không đổi (MG-A nhận 0 tin).
5. [CỨNG] `POST /book` L2 trên T6b: `200`, `ok:true` (đối chứng: phép chặn là đúng vì trạng thái, không phải vì token).
6. [QS] Căn `negotiating`/`deposited`: trang công khai bỏ căn (chỉ `submitted/uncertain` hiện) nhưng `/book` vẫn nhận (`allowed_statuses` thêm `negotiating`,`deposited`, `share.py:1013-1014`) → ghi nhận lệch hai nơi (đưa lên người gác, không đỏ).
7. [CỨNG] `GET /api/deals?month=2026-10`: `closed`+`negotiating` chứa deal vừa ghi (tổng 15.000.000 = `month_total` khi không có deal khác) — liên kết kịch bản với V8 để khẳng định `rented` đến từ deal thật.

**4. Phép bẻ.** M-R6a: vá `db.get_listing` (hàm mà `share.py:909` gọi) trả hàng với `status` ép `"submitted"` → phép 1 đỏ (trang vẫn 200 và lộ căn) và phép 4 đỏ (booking được nhận). M-R6b: `db.listing_rules.AVAILABLE_LISTING_STATUSES = AVAILABLE_LISTING_STATUSES + ("rented",)` → phép 4 đỏ. M-R6c: `db.deals.create_deal` bỏ gọi `change_listing_status` → phép 1 đỏ (vì L1 vẫn `submitted`: trang 200 thay vì 410).

---

## R7 — Đặt lịch với ngày đã qua, SĐT 5 số, bỏ trống tên

**1. Dựng.** MG-A, căn `L1`, token T7 (mới, `_rate_hits` sạch). Giờ giả 26/10 07:00. Chỉ ba POST xấu, rồi POST hợp lệ thứ tư.

**2. Bước.** Bằng HTTP (ghi hộp thư và DB trước/sau mỗi bước) và đồng thời bằng trình duyệt cho phần chữ trên màn: (1) ngày đã qua `2026-10-25`, tên và SĐT đúng; (2) SĐT `12345`, tên đúng; (3) tên `""` (hoặc toàn dấu cách), SĐT đúng; (4) thân hợp lệ.

**3. Phép kiểm.**
1. [CỨNG] (1) mã `400`, `error=="booking_failed"`, `error_vi=="Ngày hẹn đã qua rồi ạ. Anh/chị chọn ngày khác giúp em nhé."` (`share.py:1008-1010`).
2. [CỨNG] (2) mã `400`, `error=="invalid_phone"`, `field=="phone"`, `error_vi=="Vui lòng nhập số điện thoại đúng."` (`share.py:1150-1152`). (3) mã `400`, `error=="invalid_name"`, `field=="name"`, `error_vi=="Vui lòng nhập họ tên."` (`share.py:1147-1149`).
3. [CỨNG] Mỗi lỗi một câu: câu của (1), (2), (3) khác nhau đôi một và mỗi thân có `field` (kế hoạch "mỗi lỗi một câu tại đúng ô"). Trình duyệt: để trống tên thì trình duyệt chặn bằng thuộc tính `required` (không gửi), ghi nhận riêng.
4. [CỨNG] Dữ liệu đã gõ còn nguyên sau mỗi lỗi (trình duyệt): giá trị `input[name=name]`, `phone`, `date`, `textarea[name=note]` đúng bằng đã gõ, và nút gửi KHÔNG `disabled` sau lỗi (chỉ bị khoá sau thành công, `share.py:794-795`).
5. [CỨNG] Sau (1)–(3): `share_bookings`, `viewings`, `clients`, `outbox_notifications` đều không đổi; MG-A nhận 0 tin.
6. [CỨNG] Quyết định chủ dự án 26/10 "R7 chỉ đếm lần hợp lệ": lần bị từ chối (400) KHÔNG tính vào hạn mức 3 lần/10 phút (đếm riêng, ngưỡng rộng hơn, `share.py:76-77,1143,1179`). Sau ba lần bị từ chối, ba lần hợp lệ liên tiếp cùng IP/link trả `200, 200, 200`; lần hợp lệ thứ tư trả `429`.
7. [CỨNG] Biên ngày: `preferred_date == "2026-10-26"` (hôm nay giả) với `_rate_hits` sạch → `200` (không bị coi là đã qua; `requested_day < vntime.today()` false); `"2026-10-25"` → `400`. Ngày sai định dạng (`"26/10/2026"`) → `200` và `share_bookings.preferred_date == ""` (định dạng sai bị bỏ, `share.py:999-1000`) — ghi [QS].

**4. Phép bẻ.** M-R7a: `webapp.share.vntime` thay bằng đối tượng có `today()` trả `date(2000,1,1)` → phép 1 đỏ. M-R7b: `webapp.share.re.sub` giữ nguyên nhưng vá ngưỡng bằng `webapp.share.handle_booking` sao chép với `len(digits) < 3` (vá bằng cách thay hàm) → phép 2 đỏ (SĐT 5 số được nhận). M-R7c: `webapp.share._rate_limited = lambda *a: False` → phép 6 đỏ (không còn 429).

---

## R8 — Đặt lịch 6 lần liên tục (429, không 6 tin cho môi giới)

**1. Dựng.** MG-A, căn `L1`, token T8, IP khách `203.0.113.7` qua header `CF-Connecting-IP`; token phụ T8b (cùng căn); `_rate_hits` sạch; giờ giả 26/10 07:00; `time.monotonic` bọc để dịch được.

**2. Bước.** Sáu `POST /s/<T8>/book` liên tiếp, mỗi lần `name`/`phone` hợp lệ khác nhau và `preferred_date` khác nhau (`2026-10-27` ... `2026-11-01`, tránh khoá trùng 60 giây của `create_share_booking`, `db/share.py:167-173`), IP như trên. Sau đó `POST /s/<T8>/report`; rồi `POST /s/<T8b>/book` từ cùng IP; rồi từ IP khác `198.51.100.9`; rồi dịch `time.monotonic` +601 giây và POST lại. Cuối cùng `process_outbox_notifications`.

**3. Phép kiểm.**
1. [CỨNG] Chuỗi mã trả về của sáu POST đúng là `[200, 200, 200, 429, 429, 429]` (so cả danh sách, `_RATE_MAX = 3`, `share.py:35,49-50`). Cấm kiểm "có 429".
2. [CỨNG] Thân của mỗi `429` đúng `{"error":"rate_limited","error_vi":"Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}` (`share.py:981-982`).
3. [CỨNG] DB sau sáu lần: `share_bookings` +3, `viewings` +3 (cả ba `pending`), `clients` +3, `outbox_notifications` +3 (`booking_created`). Ba lần `429` không để lại hàng nào. Tin bot MG-A sau `process_outbox`: đúng `3` (không phải 6).
4. [CỨNG] Báo cáo cùng token vẫn qua (bộ đếm `report` riêng): `POST /report` `{listing_id:L1,reason:"rented"}` → `200` (vì `("report","link",T8)` chưa chạm trần, `share.py:1061`).
5. [CỨNG] Giới hạn theo IP xuyên token: `/book` lên T8b từ IP `203.0.113.7` → `429` (khoá `("booking","ip",ip)` đã đầy); từ `198.51.100.9` → `200`.
6. [CỨNG] Cửa sổ: sau khi `time.monotonic` dịch +601 s, `/book` lên T8 từ IP đầu → `200`; trước khi dịch +599 s → vẫn `429` (biên 600 s, `share.py:34,47`).
7. [CỨNG] Thân trùng hệt (cùng tên/SĐT/ngày/căn) gửi hai lần trong 60 giây: lần hai `200` với `{"ok":true,"duplicate":true}` và KHÔNG thêm hàng nào (`share.py:1026-1027`), nhưng VẪN tính vào hạn mức 3.
8. [MỀM] Môi giới nhận tối đa `3` tin tự gửi/ngày từ nguồn này (8.1): đạt đúng bằng ngưỡng; ghi cảnh báo nếu một nguồn khác cùng ngày đã gửi.

**4. Phép bẻ.** M-R8a: `webapp.share._RATE_MAX = 100` → phép 1 đỏ (sáu 200). M-R8b: `webapp.share._rate_limited = lambda *a, **k: False` → phép 1, 3 đỏ. M-R8c: sửa khoá IP thành hằng `"x"` trong bản vá của `_rate_limited` (thay hàm bằng bản chỉ đếm theo link) → phép 5 đỏ (IP thứ hai không còn tách). M-R8d: `webapp.share._RATE_WINDOW = 1` → phép 1 đỏ khi giữa các POST có `sleep`/dịch monotonic nhỏ; (nếu không dịch được, bỏ M-R8d).

---

## R9 — Link tiếng Anh, đổi sang tiếng Việt

THIẾU SẢN PHẨM (toàn bộ). Bằng chứng: trang /s/ không đọc ngôn ngữ — `webapp/share.py:961` cố định `<html lang="vi">`, `share.py:916` gọi `translate.listing_for_public_render(row, "vi")` với "vi" cứng, không có nút đổi ngôn ngữ trong `PAGE_JS` (`share.py:766-883`); cột `share_pages.lang` có ghi (`db/send_rules.py:146`, `POST /api/share` nhận `lang`, `server.py:354`) nhưng không có chỗ nào đọc lại khi vẽ.

**1. Dựng.** MG-A, căn `L1` có mô tả tiếng Việt và bản dịch đã lưu (`db.translations`, trạng thái không `stale`), token T9 bằng `POST /api/share {"listing_ids":[L1],"lang":"en"}`.

**2. Bước.** `pub("GET","/s/"+T9)` rồi trình duyệt mở T9, bấm phần tử đổi sang tiếng Việt, tải lại trang.

**3. Phép kiểm (viết theo kỳ vọng kế hoạch; dự đoán ĐỎ từ phép 2).**
1. [CỨNG] DB: `share_pages.lang == "en"` cho T9 (phép này đạt: bằng chứng lang được ghi).
2. [CỨNG] Trang tiếng Anh: `<html lang="en">`; văn bản hiển thị KHÔNG chứa các chuỗi UI tiếng Việt `Đặt lịch xem`, `Báo tin sai`, `Gửi yêu cầu`, `Gọi ngay`, `Còn trống`; chứa chuỗi UI tiếng Anh (bộ chạy ghi lại tập chuỗi do sản phẩm chọn, không tự chế).
3. [CỨNG] Có đúng một phần tử đổi ngôn ngữ nhìn thấy được, có chữ tiếng Việt (`Tiếng Việt` hoặc `VI`).
4. [CỨNG] Sau khi bấm: toàn trang đổi sang tiếng Việt (`<html lang="vi">`, và phép "không còn chuỗi UI tiếng Anh").
5. [CỨNG] Sau tải lại: ngôn ngữ vẫn là lựa chọn mới (đọc từ lưu trữ nào sản phẩm chọn; bộ chạy xác nhận bằng một lần GET mới mở bằng trình duyệt sạch cùng bối cảnh).
6. [CỨNG] Văn bản mô tả căn lấy đúng bản dịch đã lưu cho `en` (so với `db.translations.get_translation(L1,"en")["text"]`), không rơi về nhãn dự phòng `translations.FALLBACK_LABEL`.

Kết luận kịch bản hiện tại: CẦN XEM, loại **do quyết định** (đa ngôn ngữ 19/10: "/s/ theo ngôn ngữ lúc gửi + nút đổi" ghi trong bộ nhớ dự án) / **chưa có lượt**; không bao giờ ĐẠT khi thiếu tính năng.

**4. Phép bẻ.** Chưa bẻ được vì chưa có hàm đọc ngôn ngữ. Khi sản phẩm có hàm đó (dự kiến trong `webapp/share.py:render_share_page`), M-R9a: vá hàm ấy luôn trả `"vi"` → phép 2 đỏ. Hiện chỉ yêu cầu bộ chạy in `THIẾU SẢN PHẨM` và không chạy bẻ.

---

## R10 — Đo kích thước trang và ảnh

**1. Dựng.** MG-A, ba căn: `L1` (1 căn token T10a), và token T10b ba căn. Mỗi căn 4 ảnh `/media/` JPEG 1080x1440, 150–260 KB (mục 0.3), kích thước từng ảnh ghi lại từ byte đã sinh (`S_i`). Trình duyệt Chromium 390x844, bộ nhớ đệm trống, không nén (hoặc đo `encodedDataLength`/`Content-Length`).

**2. Bước.** Mở T10a rồi T10b, chờ `load` + 1 giây yên mạng, KHÔNG cuộn. Đo qua giao thức DevTools (`Network.loadingFinished.encodedDataLength`) từng yêu cầu.

**3. Phép kiểm.**
1. [CỨNG] Có ảnh thật: ít nhất một yêu cầu `/media/...` trả `200`, `Content-Type` ảnh, kích thước ≥ 150000 byte; nếu không có thì kịch bản HỎNG "dữ liệu gieo không có ảnh thật" (kế hoạch 2.6 R10, 8.2 dòng cuối).
2. [CỨNG] Tính chéo: `tổng_byte == Σ byte từng yêu cầu`; `byte_html == len(thân GET /s/)` đo bằng `pub`; `byte_ảnh` mỗi tệp khớp với `S_i` đã sinh (sai lệch ≤ 1 byte header? không: bằng đúng `Content-Length` của `/media`).
3. [MỀM] T10a: tổng byte lần tải đầu ≤ 1.500.000 (ngưỡng đã chốt 25/10); in tổng, và phần: HTML, phông, ảnh. Vượt thì CẦN XEM, loại "lỗi hiện tại"/"do quyết định" tuỳ người gác.
4. [MỀM] T10b: cùng ngưỡng; in thêm số ảnh tải được (ảnh đầu mỗi thẻ danh sách đặt `loading="lazy"`, `share.py:347`).
5. [CỨNG] Chỉ ảnh đầu của trang 1 căn không lazy (`share.py:447`); các ảnh còn lại `loading="lazy"` (đếm thuộc tính trong HTML thô: 1 không lazy, 3 lazy với T10a).
6. [CỨNG] Không có yêu cầu nào tới host ngoài `127.0.0.1:<cổng>` (cùng R1 phép 8).

**4. Phép bẻ.** M-R10a: vá `listing_photos.web_url` trả `data:image/png;base64,<1x1>` → phép 1 đỏ (không còn ảnh ≥ 150 KB, đúng cảnh báo "ảnh mã giả làm số đo vô nghĩa"). M-R10b: vá `webapp.share._detail` bỏ thuộc tính `loading="lazy"` → phép 5 đỏ.

---

## V1 — Bot: thẻ khách → Đặt lịch xem → chọn → giờ

**1. Dựng.** Giờ giả 26/10 07:00. MG-A (anh, Pro). Khách `C1` tên `SIM-KHACH-V01`: nhu cầu 2 phòng ngủ, quận X, ≤ 13.000.000, `status:new`, `viewed_listings` trống. Ba căn `submitted`, tạo THEO THỨ TỰ: `LA` (2PN, quận X, 12 tr: khớp nhất, tạo ĐẦU), `LB` (3PN, quận Y, 20 tr), `LC` (1PN, quận Z, 8 tr: tạo CUỐI). Mục đích: nếu bộ chọn xếp theo mới nhất thì khớp nhất xuống cuối.

**2. Bước (ghi chạm).** Mở thẻ khách: `bot.tap(uid,"clients:list:0:a:a")` rồi bấm nút có chữ `SIM-KHACH-V01` (callback `client:<id>:0:a:a`, `feat_clients.py:1173`); trên thẻ bấm `📅 Đặt lịch xem` (`feat_clients.py:1157`, `vw:c:<id>`) = chạm 1; bấm nút ngày có chữ `Ngày mai 27/10` (`feat_viewings.py:709,181-189`) = chạm 2; bấm nút `10:00` (`feat_viewings.py:730`, `vw:time:1000`) = chạm 3; trong bộ chọn căn bấm `⬜ Căn 1` (`feat_viewings.py:270`) = chạm 4; `✅ Xong, tiếp tục` (`feat_viewings.py:273`) = chạm 5; `✅ Xác nhận` (`feat_viewings.py:347`) = chạm 6.

**3. Phép kiểm.**
1. [CỨNG] Chuỗi nút ngày có đúng nhãn `Hôm nay 26/10`, `Ngày mai 27/10`, ... (4 ngày/trang, thêm `➡️ Xem thêm`); nút giờ đúng 4/trang trong tập `{08:00,09:00,10:00,11:00,14:00,15:00,16:00,17:00}` (`feat_viewings.py:40-41`). Không bước nào yêu cầu gõ định dạng (số lần gõ = 0).
2. [CỨNG] Tin bộ chọn căn: tiêu đề `Đặt lịch cho <b>SIM-KHACH-V01</b> — Chọn căn sẽ dẫn xem (tích tối đa 3 căn, có thể bỏ trống; đã chọn 0/3):`; đúng 3 dòng căn + nút `Căn 1..3`; tổng nút ≤ 6 (`feat_viewings.py:277-278`).
3. THIẾU SẢN PHẨM — [MỀM theo kế hoạch] "căn hợp nhất đứng đầu": căn đứng Căn 1 PHẢI là `LA`. Mã không xếp theo độ hợp: `_picker_candidates` dùng `viewed_listings` của khách, nếu trống thì `search_listings(status active, limit 12)` (`feat_viewings.py:220-233`). Dự đoán: Căn 1 là căn mới nhất (`LC`) → CẦN XEM, loại "lỗi hiện tại"/"chưa có lượt". Ghi `Căn 1 = ?`.
4. MÂU THUẪN thứ tự: kế hoạch "chọn căn → giờ"; mã đi ngày → giờ → căn → xác nhận (`feat_viewings.py:165-217,309-351`). Ghi thứ tự thật, không chọn hộ.
5. [MỀM] Số chạm từ thẻ khách tới lúc lưu = ngưỡng kế hoạch ≤ 4. Đo hiện tại `6` (nếu chọn một căn) hoặc `5` (bỏ qua căn) → CẦN XEM, loại "lỗi hiện tại". Ghi từng chạm.
6. [CỨNG] Tin xác nhận cuối: `Đã đặt lịch xem 1 căn ✓` (`feat_viewings.py:431-436`), không có dòng `⚠️ Giờ này trùng` (không có lịch khác).
7. [CỨNG] Hàng DB mong đợi: `viewings` +1 `{broker_id:MG-A, client_id:C1, client_name:"SIM-KHACH-V01", listing_ids:[<căn đã chọn>], status:"scheduled", scheduled_at: epoch 2026-10-27 10:00 +07, notes:""}`; không có hàng `pending`; `clients.C1.last_contact` cập nhật. KHÔNG đổi `tg_listings`, `deals`. Chỉ đúng 1 hàng `viewings` thêm sau chạm 6 (không thêm sau chạm 5).
8. [CỨNG] Chọn 4 căn: chạm `Căn` thứ 4 không có (bộ chọn tối đa 3 nút); chọn ba rồi bỏ một = `đã chọn 2/3`. Kiểm bằng thử `vw:lpick:toggle:` căn thứ 4 gõ tay (ca ghi rõ "gõ tay") → `q.answer("Tối đa 3 căn thôi ạ!", show_alert=True)` (`feat_viewings.py:302`) và `listing_ids` không đổi.
9. [CỨNG] Chống người khác: MG-X bấm `vw:c:<C1>` của MG-A → không mở bộ chọn, không thêm hàng (`require_owned_client`).

**4. Phép bẻ.** M-V1a: `feat_viewings._picker_candidates = lambda uid, sched: list(reversed(real(uid, sched)))` → phép 3 đổi kết quả (ghi: chỉ có ý nghĩa khi sản phẩm đã có xếp hạng; hiện dùng để chứng minh phép 3 nhạy). M-V1b: `write_core.schedule_viewing` bỏ `listing_ids` (gọi `db.create_viewing` với `[]`) → phép 7 đỏ. M-V1c: `db.vntime.to_ts` trả epoch theo múi giờ máy (không +07) → phép 7 đỏ (sai giờ).

---

## V2 — Mini app: Đặt lịch xem (form)

**1. Dựng.** Như V1 (khách `C1`, ba căn), MG-A ký `initData`. Giờ giả.

**2. Bước.** (a) Đo đường đi bằng trình duyệt 390 px (lớp Telegram giả) từ `/v2/` tới form `/v2/viewings/new`, đếm chạm. (b) Form: chọn khách C1 (hộp chọn hồ sơ, `forms.js:612`), chọn căn, ngày `2026-10-27`, giờ `10:00`, bấm nút đáy `Đặt lịch` (`pages-forms.js:595`). (c) HTTP tương đương: `POST /api/viewings` (`server.py:399`) thân `{"client_id":C1,"listing_ids":[LA],"date":"2026-10-27","time":"10:00","notes":""}` khoá mới. (d) Nút đáy sau thành công.

**3. Phép kiểm.**
1. MÂU THUẪN số chạm: kế hoạch "1 chạm tới form". Trang chính không có lối tắt Đặt lịch (5 dòng cố định theo `CLAUDE.md`; dòng "Lịch xem" nằm trong `/clients`, `pages-lists.js:35`, và ô "Lịch xem" ở Dashboard `pages-hub.js:46`); đường ngắn nhất theo mã: trang chính → Quản lý khách → Lịch xem → liên kết `Đặt lịch` (`pages-lists.js:374`) = `3` chạm tới form, hoặc từ thẻ khách/thẻ căn nút `Đặt lịch xem` (`pages-lists.js:217`, `pages-listings.js:597`). Phép kiểm [MỀM] đo số chạm tối thiểu thật bằng cách thử đường ngắn nhất (BFS qua các liên kết `data-go`) và in số; quy tắc dự án CLAUDE.md ≤ 2 chạm: 3 → CẦN XEM, loại "lỗi hiện tại" (hoặc "do quyết định" nếu người gác nói vậy). Không chọn hộ.
2. [CỨNG] (c) mã đúng `201`, JSON: `id` bắt đầu `vw:`, `scheduled_at == epoch(2026-10-27T10:00+07:00)` (bằng số tính độc lập trong bộ chạy: `datetime(2026,10,27,3,0,tzinfo=utc).timestamp()` = 10:00 +07), `warnings == []`, không có `warning_vi`.
3. [CỨNG] DB sau (c): đúng 1 hàng `viewings` mới cùng trường như V1 phép 7 (`status:"scheduled"`); `GET /api/viewings?scope=upcoming` chứa nó với `status_label:"Đã hẹn"`, `listing_titles` chứa `SIM-TOA`....
4. [CỨNG] bot = app: chạy V1 (bot, `C1`, `LA`, 27/10 10:00) và V2 (app, `C2` khác, `LA`, 27/10 10:00) rồi so hai hàng `viewings` bỏ `id`/`client_id`/`created_at`: bằng nhau ở `broker_id`, `listing_ids`, `scheduled_at`, `status`, `notes`.
5. [CỨNG] Biên: thiếu `time` → `400` `error=="bad_field"`, `field=="scheduled_at"`, `reason=="required"`; ngày quá khứ (`2026-10-25`) → `400` với `error_vi` `Giờ hẹn đã qua rồi ạ. Anh chọn giờ khác giúp em nhé.` (`write_core.py:177`, xưng "Anh" vì MG-A là anh); 4 căn → `400` `Mỗi lịch xem tối đa 3 căn thôi ạ. Anh bỏ bớt căn giúp em nhé.` (`write_core.py:179`); khoá thừa (`{"x":1}`) → `400` `unknown_field`; mỗi lỗi không tạo hàng.
6. [CỨNG] Không khoá Idempotency → `400` `idempotency_key_required`; cùng khoá + cùng thân gọi hai lần → lần hai có header `Idempotent-Replay: true` và chỉ đúng 1 hàng `viewings` mới.
7. [CỨNG] Nút đáy (trình duyệt) sau thành công: nút chính `Xem lịch xem` (`pages-forms.js:664`) và phụ `Đặt lịch khác`; tổng số nút đáy ≤ 2. Bấm `Xem lịch xem` đưa tới `/v2/viewings`.
8. [CỨNG] Chống người khác: MG-X gọi `POST /api/viewings` với `client_id` của MG-A → không `201`; ghi mã thật (dự đoán `404`/`400` theo `_ownership_ok`, `server.py:653-654`) và xác nhận không có hàng mới.

**4. Phép bẻ.** M-V2a: vá `webapp.api_clients_deals._viewing_time_from_body` dùng `datetime.fromisoformat(...).timestamp()` (múi giờ máy) → phép 2 đỏ. M-V2b: `write_core.viewing_time_refusal = lambda *a, **k: None` → phép 5 đỏ (quá khứ được nhận). M-V2c: vá `write_core.VIEWING_MAX_LISTINGS = 99` → phép 5 đỏ.

---

## V3 — Đặt lịch trùng giờ (cảnh báo nguyên văn, vẫn lưu)

**1. Dựng.** MG-A (anh). Hai khách `C1`, `C2`. Lịch có sẵn: `E1` `scheduled` 2026-10-27 10:00 +07; `E2` `pending` 10:00 cùng ngày (từ /s/); `E3` `cancelled` 10:00; `E4` `scheduled` ngày khác. Mỗi lần đặt mới ở cuộc gọi riêng, trạng thái sạch.

**2. Bước.** (a) App: `POST /api/viewings` cho `C2`, 27/10 **10:30**. (b) Bot: luồng V1 cho `C2` 27/10 `10:00`. (c) App: 27/10 **11:00** (đúng biên). (d) App: 27/10 **12:00**. (e) App: 27/10 **08:00** (cách 2 giờ). Với (c)(d) dùng MG-A có đúng `E1` (không `E2`/`E3`).

**3. Phép kiểm.**
1. [CỨNG] (a) mã `201`, `warnings == [{"code":"time_overlap","viewing_id":E1}]` (`api_clients_deals.py:488-494`), `warning_vi == "⚠️ Giờ này trùng với 1 lịch khác trong vòng 1 tiếng."` (`write_core.py:168`, đúng nguyên văn từng ký tự, kể cả emoji).
2. [CỨNG] (a) vẫn lưu: `viewings` tăng đúng 1 hàng `scheduled` 10:30 (nên có 2 lịch trong khoảng 10:00–10:30 — kết quả "hai lịch trùng giờ" là có thật trong DB).
3. [CỨNG] (b) bot: tin cuối chính xác `Đã đặt lịch xem 1 căn ✓\n⚠️ Giờ này trùng với 1 lịch khác trong vòng 1 tiếng.` (`feat_viewings.py:432-435`; nếu không gắn căn thì `Đã đặt lịch xem (không gắn căn) ✓` + cùng dòng cảnh báo). Đồng thời hàng DB được ghi.
4. [CỨNG] Đếm trùng chỉ tính lịch `scheduled`: ca có `E2` (`pending`) và `E3` (`cancelled`) cùng giờ chỉ cho `n == 1` (đúng E1), không phải 3 (`db/viewings.py:324-337`). Khi cả `E2`,`E3` có mà không có `E1`: không cảnh báo (`warnings == []`, không có `warning_vi`).
5. [CỨNG] Biên: (c) 11:00 → có cảnh báo (khoảng `[t-3600, t+3600)` gồm 10:00); (d) 12:00 → `warnings == []`; (e) 08:00 → `warnings == []`.
6. [CỨNG] bot=app: cùng nội dung cảnh báo `n` cho cùng cấu hình (so số `1` trong cả hai).
7. [CỨNG] Khi một lịch đặt trùng được xác nhận từ pending (R3): `POST /api/viewing/<vid>/confirm` trả `warnings` có phần tử `time_overlap` (`api_clients_deals.py:587-588`); bot tin `Đã xác nhận lịch xem ✓\n🕙 ...\n⚠️ Giờ này trùng với 1 lịch khác trong vòng 1 tiếng.` (`feat_viewings.py:373-382`).

**4. Phép bẻ.** M-V3a: `write_core._viewing_overlap = lambda *a, **k: []` → phép 1, 3, 5 đỏ. M-V3b: `db.viewings.overlapping_viewings` thay bằng bản bỏ điều kiện `status = 'scheduled'` → phép 4 đỏ. M-V3c: `write_core.VIEWING_OVERLAP_WINDOW_S = 1800` → phép 5 đỏ ((c) 11:00 không cảnh báo nữa). M-V3d: `write_core.VIEWING_OVERLAP_TEXT = "Trùng lịch"` → phép 1 và 3 đỏ.

---

## V4 — Nhắc trước giờ xem (đúng một tin)

**1. Dựng.** MG-A (anh, `notify_viewing` bật). Khách `SIM-KHACH-V04`, căn `SIM-TOA-A`. Lịch `V` `scheduled` 2026-10-26 **15:00 +07**, `created_at` = 2026-10-25 09:00 (đủ ≥ 1200 s trước giờ xem, `db/remind_viewings.py:25`). Lịch `Vq` `scheduled` 15:05, `created_at` = 14:50 (chỉ trước 15 phút). Lịch `Vp` `pending` 15:00 (từ /s/). Không lịch khác.

**2. Bước.** Gọi `feat_reminders.reminder_tick(ctx, now)` (`feat_reminders.py:100-107`) với `now` lần lượt: 13:50, 13:55, 14:00, 14:05, 14:30, 14:50, 15:10 (+07), mỗi lần ghi tin MỚI vào hộp thư MG-A và các hàng `reminder_log`. Chỉ tính tin do `viewing_pre` sinh (lọc theo `reminder_log.kind`), bỏ tin bản tin/backlog khác; ghi riêng tổng tin tự gửi trong ngày.

**3. Phép kiểm.**
1. [CỨNG] Cửa sổ: tin `viewing_pre` cho `V` KHÔNG có ở 13:50 (sớm hơn cửa sổ `(now+600, now+3900]`, nên 15:00 đòi `now ≥ 13:55`; kiểm 13:50 = 0); xuất hiện lần đầu ở một mốc trong `[13:55, 14:50)`; tổng tin `viewing_pre` cho `V` qua cả chuỗi mốc = đúng `1`.
2. [CỨNG] `reminder_log`: đúng 1 hàng `{kind:"viewing_pre", ref_id:V, window_key:"<epoch 15:00>", broker_id:MG-A, status:"sent"}`; chạy lại `reminder_tick` ở 14:05, 14:30 không thêm hàng và không thêm tin (đã `claim`, `feat_reminders.py:53-57`).
3. [CỨNG] Văn bản tin, khi gọi ở 14:00: `⏰ Anh ơi, còn khoảng 1 tiếng nữa là lịch xem nhà.\n\nKhách: SIM-KHACH-V04\nThời gian: 15:00, 26/10/2026\nCăn xem:\n• <mô tả ngắn của căn, chứa SIM-TOA-A>` (`feat_remind_viewings.py:25-41`); 6 dòng (≤ 6, 8.2 loại "nhắc một việc"). Gọi ở 14:30 (30 phút còn lại) thì dòng đầu là `còn 30 phút`. Hậu tố xưng hô: chị với MG-C → `Chị ơi,`.
4. MÂU THUẪN: kế hoạch "có nút gọi khách / mở căn". Mã chỉ có `📅 Xem lịch` (`menu:viewings`) và `Tắt loại này` (`notify:off:notify_viewing`) (`feat_remind_viewings.py:69-71`, `feat_reminders.py:92-93`). Không có nút gọi khách, không có nút mở căn. Phép kiểm viết theo kế hoạch: [MỀM] ít nhất 1 nút "làm ngay" đúng nghĩa (gọi khách hoặc mở căn); hiện chỉ có `Xem lịch` → ghi nhãn thật, CẦN XEM, loại "chưa có lượt"/"do quyết định" (người gác xác nhận). Phép [CỨNG] riêng: nút `📅 Xem lịch` bấm được (callback `menu:viewings` mở danh sách Lịch xem chứa `V`).
5. [CỨNG] `Vq` (tạo 15 phút trước giờ): 0 tin ở mọi mốc (cổng `scheduled_at - created_at >= 1200`, `remind_viewings.py:25`). `Vp` (`pending`): 0 tin cho tới khi xác nhận; sau Xác nhận (R3) nó trở thành `scheduled` và nhận đúng 1 tin ở cửa sổ của nó.
6. [CỨNG] Chống tắt: đặt `notify_viewing` tắt (bấm nút `Tắt loại này` của chính tin, callback `notify:off:notify_viewing`) → mốc sau cho lịch khác trả `skipped_pref` trong `reminder_log`, 0 tin.
7. [MỀM] Độ ồn: tổng tin tự gửi MG-A trong ngày giả 26/10 (mọi loại, 07:00–21:00 ở mỗi bước 5 phút) ≤ 3 (8.1). Ghi con số.

**4. Phép bẻ.** M-V4a: `db.remind_viewings.pre_viewings = lambda now_ts, path=None: <mọi lịch scheduled>` → phép 1 đỏ (tin ở 13:50). M-V4b: `db.remindlog.claim = lambda *a, **k: True` → phép 2 đỏ (nhiều tin / nhiều hàng). M-V4c: `feat_remind_viewings._pre_text` trả chuỗi cố định → phép 3 đỏ. M-V4d: `db.remind_viewings.pre_viewings` bỏ điều kiện `status='scheduled'` → phép 5 đỏ (`Vp` được nhắc).

---

## V5 — Sau giờ xem: hỏi kết quả → "Đã xem"

**1. Dựng.** MG-A (Pro), khách `C5` (`status:"viewing"`), căn `LA`. Lịch `V` `scheduled` 26/10 15:00, `feedback` rỗng, khách `C5` đang `scheduled/viewing` (một trạng thái "đầu đường ống"). Không lịch khác.

**2. Bước.** `reminder_tick` ở 16:55 (chưa đủ 2 giờ), 17:05, 17:10, 18:00, 20:30 (+07). Rồi bấm `✅ Đã xem` của tin nhắc (`vw:seen:<vid>`, `feat_remind_viewings.py:76`); gõ phản hồi `Khach thich, hen dat coc`.

**3. Phép kiểm.**
1. [CỨNG] 16:55: 0 tin `viewing_feedback`. 17:05: đúng 1 tin. 17:10, 18:00, 20:30: 0 tin mới (`max_attempts=1`, `feat_remind_viewings.py:112`). Tổng = `1`: "không hỏi lại tối đó".
2. [CỨNG] Văn bản tin: `💬 Chiều nay anh dẫn SIM-KHACH-V05 đi xem:\n• <mô tả căn>\n\nKhách phản ứng thế nào ạ?` (`feat_remind_viewings.py:60-66,44-52`); 4–6 dòng (≤ 6, 8.2).
3. [CỨNG] Nút: `✅ Đã xem`, `🚫 Khách không đến` (hàng 1); `❌ Huỷ lịch` (hàng 2); `Tắt loại này` (hàng 3): 4 nút, ≤ 6.
4. MÂU THUẪN nhãn và chạm: kế hoạch "Đã xem, khách thích — 1 chạm ghi kết quả". Mã chỉ có nút `✅ Đã xem`; bấm nó KHÔNG ghi kết quả mà mở luồng nhập chữ (`feat_viewings.py:551-557,582-625`): 1 chạm + 1 lần gõ mới ghi (`close_viewing_with_feedback`, `feat_viewings.py:677`). Không có nút "khách thích". Phép [MỀM]: số chạm để ghi `done` = 1 và số gõ = 0 (kế hoạch). Đo hiện tại: chạm 1, gõ 1 → CẦN XEM, loại "lỗi hiện tại"/"do quyết định".
5. [CỨNG] Tin sau khi bấm `✅ Đã xem` khi buổi xem là HÔM NAY chiều: KHÔNG được chứa `Hôm qua`. Mã in cứng `Hôm qua {anh} dẫn ... xem 1 căn.` (`feat_viewings.py:619`) dù lịch hôm nay: dự đoán ĐỎ (lỗi hiện tại, nội dung sai). Ghi nguyên văn.
6. [CỨNG] Sau khi gõ phản hồi: `viewings.V.status == "done"`, `feedback` là JSON `{"<LA>": "Khach thich, hen dat coc"}`; tin bot kết thúc `Cảm ơn anh! Em đã lưu feedback buổi xem với SIM-KHACH-V05 ✓` (`feat_viewings.py:686-687`); `clients.C5.status == "viewed"` (chuyển tiếp tự động, chỉ Pro, `write_core.py:311-313`) và `last_contact` cập nhật.
7. [CỨNG] Sau `done`, các mốc tick sau 17:10 không sinh tin nữa; `GET /api/viewings?scope=past` có `V` với `status_label:"Đã xem"`; `awaiting_feedback` không còn `V`.
8. [CỨNG] Gõ `Hủy`/bấm `❌ Hủy` giữa chừng (ca riêng): `viewings.V.status` giữ `scheduled`, `feedback` rỗng, tin `Ok, để sau nhập cũng được ạ 😊`; lịch vẫn nằm trong `awaiting_feedback`.
9. [CỨNG] Chống người khác: MG-X bấm `vw:seen:<V>` → `Lịch xem này không còn nữa.`, `viewings.V` không đổi.

**4. Phép bẻ.** M-V5a: `write_core.close_viewing_with_feedback` trả `{"ok":True,"kind":"done"}` không ghi DB → phép 6 đỏ. M-V5b: `db.remind_viewings.feedback_viewings` bỏ điều kiện `scheduled_at <= now-7200` → phép 1 đỏ (tin ở 16:55). M-V5c: `db.remindlog.claim = lambda *a, **k: True` → phép 1 đỏ (tin lặp 17:10...). M-V5d: `feat_viewings._begin_feedback` đổi chữ `Hôm qua` bằng hàm tính ngày thật không có tác dụng vá cho phép 5; dùng vá ngược: ép `Chiều nay` thành `Hôm qua` trong `_day_part` → kiểm tra phép 2 đỏ.

---

## V6 — "Khách không đến"

**1. Dựng.** Như V5 (khách `C6` `status:"viewing"`, lịch `V` `scheduled` 15:00, tới 17:05 đã có tin hỏi kết quả).

**2. Bước.** Bấm `🚫 Khách không đến` của tin (`vw:noshow:<vid>`, `feat_remind_viewings.py:77`). App: lịch `V2` riêng, `POST /api/viewing/<V2>/cancel` thân `{"no_show": true}` (`server.py:403-406`). Sau đó `reminder_tick` tiếp và mở danh sách theo dõi của khách.

**3. Phép kiểm.**
1. [CỨNG] Bot: chạm `vw:noshow:<vid>` chỉ mở màn xác nhận (lịch vẫn `scheduled`, `feat_viewings.py:665-667`); chạm tiếp nút `vw:noshow:y:<vid>` mới đóng: tin `Đã ghi khách không đến ạ.` (`feat_viewings.py:566`); `viewings.V.status == "cancelled"`, `notes` chứa đúng dòng `Khách không đến` (`write_core.py:164,291`).
2. [CỨNG] App: `200`, `{"id":V2,"status":"cancelled","changed":true,...}`; hàng DB giống bot (so `status`, `notes`; bot=app). Gọi lần hai: `changed:false`, `notes` không lặp dòng.
3. THIẾU SẢN PHẨM — [CỨNG theo kế hoạch] "hỏi lại một lần": sau bấm nút phải có một tin hỏi xác nhận/lý do (đúng một lần, không lặp). Mã đóng lịch ngay, không hỏi (`feat_viewings.py:560-568`). Phép: số tin mới sau bấm == 1 là tin kết quả (`Đã ghi khách không đến ạ.`) VÀ có đúng 1 tin hỏi lại với nút trả lời; hiện chỉ có tin kết quả → ĐỎ, loại "chưa có lượt"/"do quyết định".
4. THIẾU SẢN PHẨM — [CỨNG theo kế hoạch] "khách vào danh sách theo dõi": sau `no_show` khách `C6` phải xuất hiện trong danh sách Hôm nay/theo dõi (`GET /api/today` mục follow-up, `server.py:372`, và tin bot Hôm nay). Tìm trong mã: không có chỗ nào đọc `Khách không đến` ngoài đóng lịch (`write_core.py:164,291`; `db/today.py` loại các lịch hủy/no-show ra khỏi bảng, `tests/test_remind1_core.py:118-190`). Ghi thật: `C6` có/không trong `followups`; dự đoán không → ĐỎ.
5. [CỨNG] Idempotent/an toàn: gọi `vw:noshow` hai lần: lần hai trả `unchanged` (không đổi `notes`); `vw:noshow` lên lịch đã `done` → `Lịch xem này đã đóng rồi ạ.` (`write_core.py:167`) và `status` giữ `done`.
6. [CỨNG] Tin nhắc: sau `no_show`, `reminder_tick` ở mốc kế KHÔNG gửi lại tin hỏi kết quả cho `V` (status không còn `scheduled`).

**4. Phép bẻ.** M-V6a: vá `write_core.close_viewing` để `no_show` → `outcome="done"` → phép 1 đỏ (status `done`, không có ghi chú). M-V6b: `write_core.NO_SHOW_NOTE = ""` → phép 1 đỏ. M-V6c: `feat_viewings.vw_noshow` thay bằng no-op → phép 1 đỏ.

---

## V7 — Đổi giờ (bot và app)

**1. Dựng.** MG-A. Lịch `Vs` `scheduled` 2026-10-27 10:00; lịch `Vp` `pending` 2026-10-27 10:00 (từ /s/); khách có tên; lịch tạo từ 25/10 09:00 để đủ điều kiện nhắc. Giờ giả 26/10 07:00.

**2. Bước.**
- Bot: trên danh sách Lịch xem (hoặc thẻ lịch), bấm `Đổi giờ` của `Vp` (`vw:del:rs:<vid>` ở danh sách `feat_viewings.py:785`, hoặc `vw:rs:<vid>` ở tin R3 `feat_notify.py:221`), chọn nút ngày `T4 28/10`/`Ngày ... 28/10` rồi nút `14:00` (`feat_viewings.py:192-214`).
- App: `POST /api/viewing/<Vs>/reschedule` thân `{"date":"2026-10-28","time":"14:00"}` khoá mới (`server.py:411`).
- Sau mỗi đổi: `reminder_tick` ở 10:00–11:00 ngày 27/10 (giờ cũ 10:00 → cửa sổ nhắc `[09:05,09:50)`) và ở 28/10 13:00–13:50 (giờ mới 14:00 → `[12:55,13:50)`).

**3. Phép kiểm.**
1. [CỨNG] App: `200`, `{"status":"scheduled","changed":true,"viewing":{"scheduled_at": epoch(2026-10-28T14:00+07:00), ...}}`; epoch phải khớp số tính độc lập `datetime(2026,10,28,7,0,tzinfo=utc).timestamp()` (không phụ thuộc múi giờ máy).
2. [CỨNG] Bot: tin `Đã đổi giờ xem ✓\n🕙 <Thứ>, 28/10 lúc 14:00` (`feat_viewings.py:373-379`, regex `^Đã đổi giờ xem ✓\n🕙 .+ 28/10 lúc 14:00$`); hàng DB giống app.
3. [CỨNG] `Vp` (pending) sau Đổi giờ: `status` thành `scheduled` (người môi giới chọn giờ nên được xác nhận, `write_core.py:391`); không còn `pending`; `Vs` giữ `scheduled`.
4. [CỨNG] Nhắc theo giờ mới, không giờ cũ: tick ở cửa sổ giờ cũ (27/10 09:05–09:50) → 0 tin `viewing_pre` cho cả `Vs` và `Vp`; ở cửa sổ giờ mới (28/10 12:55–13:50) → đúng 1 tin cho mỗi lịch, văn bản có `Thời gian: 14:00, 28/10/2026`.
5. [CỨNG] Nếu tin nhắc giờ cũ đã gửi trước khi đổi (đổi lúc 09:30 sau tin 09:10): `reminder_log` giữ hàng cũ khoá giờ cũ và tạo hàng mới khoá giờ mới → đúng 1 tin mới ở giờ mới (không bị chặn bởi khoá cũ, `window_key` là epoch giờ xem, `feat_remind_viewings.py:98`).
6. [CỨNG] Đổi sang giờ quá khứ (`2026-10-25`,`10:00`) → `400`/từ chối với câu `Giờ hẹn đã qua rồi ạ. Anh chọn giờ khác giúp em nhé.`; DB không đổi; đổi lịch đã `done`/`cancelled` → `200` với lỗi hoặc `409`? Ghi mã thật; DB giữ nguyên (`write_core.py:383-384`, `Lịch xem này đã đóng rồi ạ.`).
7. [CỨNG] Đổi sang đúng giờ hiện có của lịch `scheduled` → `changed:false` / `Lịch đã ở đúng giờ này rồi ạ.` (`feat_viewings.py:388-389,377`); `reminder_log` không đổi.
8. [CỨNG] Hộp chọn ngày giờ: trình duyệt `/v2/viewings` bấm `Đổi giờ` mở sheet `Đổi giờ xem` (`pages-lists.js:319-324`), nhập ngày giờ VN, bấm `Đổi giờ` → cùng `scheduled_at` như phép 1; đồng hồ đọc theo giờ VN, không theo múi giờ máy (so chuỗi hiển thị `14:00`).
9. [CỨNG] Chống người khác: MG-X gọi `POST /api/viewing/<Vs>/reschedule` → không `200`; `Vs` không đổi.

**4. Phép bẻ.** M-V7a: `write_core.reschedule_viewing` bỏ `update_viewing(scheduled_at=...)` (chỉ đặt `status`) → phép 1, 2 đỏ. M-V7b: vá `db.vntime.to_ts` dùng múi giờ máy → phép 1 đỏ. M-V7c: `feat_remind_viewings.run` dùng `window_key` hằng số `"x"` thay vì epoch → phép 5 đỏ (không có tin ở giờ mới). M-V7d: `db.remind_viewings.pre_viewings` đọc cột `created_at` thay `scheduled_at` → phép 4 đỏ.

---

## V8 — Ghi deal sau khi khách ký (bot và app)

**1. Dựng.** MG-A (Pro, anh), đợt thử TẮT (`pilot_mode.enabled=0`). Hai cặp (khách, căn): `(CB, LB)` cho bot, `(CW, LW)` cho app; khách `status:"negotiating"`, căn `submitted`. Đã có 1 deal cũ `Dold` 10.000.000, `closed_at` 2026-10-20, `paid=0`, `bill_sent_at` NULL. `PLATFORM_FEE_RATE = 0.20` (`config.py:55`), `PAYMENT_BANK`/`PAYMENT_MOMO` giá trị giả không rỗng. `GET /api/deals?month=2026-10` trước: `month_total == 10000000`.

**2. Bước.**
- Bot: `menu:deals` → `cms:more:` → `Ghi deal mới` (`deal:new`, `feat_deals.py:104,345`) → bấm cặp gợi ý `deal:pick:CB:LB` (`feat_deals.py:385-387`) → gõ `15tr` (`feat_deals.py:536`).
- App: `POST /api/deals` thân `{"client_id":CW,"listing_id":LW,"commission_amount":15000000}` khoá mới (`server.py:418`) → `201`. Sau đó `GET /api/deals?month=2026-10`. Ngoài ra `process_outbox_notifications`.

**3. Phép kiểm.**
1. [CỨNG] Bot — tin theo thứ tự đúng 3 tin: (1) `Đã lưu deal ✓ Hoa hồng 15tr 🎉`-dạng (khớp `^Đã lưu deal ✓ Hoa hồng .*15.* 🎉$`, giá định dạng bởi `fmt_price`, `feat_deals.py:581-583`), (2) `Đã chuyển căn sang Đã cho thuê.` (`feat_deals.py:585`), (3) tin hướng dẫn phí chứa `chuyển phí platform (20% hoa hồng)`, `Số tiền: ` ứng với 3.000.000 (=20% của 15.000.000), `Nội dung: ` + 6 ký tự cuối id deal (`feat_payment.py:100-117`). Số tin = 3 (khớp mục 4.7 bản 24/10; ghi để so với ngưỡng "tin trung gian").
2. [CỨNG] Bot — hàng DB mong đợi: `deals` +1 `{broker_id:MG-A, client_id:CB, listing_id:LB, commission_vnd:15000000, closed_at ≥ giờ giả, paid:0, bill_sent_at:NULL}`; `tg_listings.LB.status == "rented"`; `clients.CB.status == "rented"`; `pilot_fee_waivers` không có hàng cho deal này.
3. [CỨNG] App — `201` JSON: `id` bắt đầu `deal:`, `commission_vnd==15000000`, `fee == {"platform_fee_vnd":3000000,"paid":false,"bank":<giá trị>,"momo":<giá trị>,"transfer_note":<6 ký tự cuối id>}`, `listing_rented==true`, `client_status=="rented"` (`api_clients_deals.py:795-800`).
4. [CỨNG] App — hàng DB giống bot về `commission_vnd`, trạng thái căn (`rented`), trạng thái khách (`rented`); `outbox_notifications` +1 `deal_fee_instructions` → sau `process_outbox` MG-A nhận đúng 1 tin cùng nội dung tin (3) của bot (bot=app).
5. [CỨNG] "Số hoa hồng tháng tăng đúng": `GET /api/deals?month=2026-10` sau bot: `month_total == 25000000`; sau app: `40000000`; `negotiating` (chưa đóng phí) chứa 3 deal gồm id mới, `closed` rỗng; `fee_owed_vnd == 8000000` (= 20% × 40.000.000 - nhớ trừ nếu `Dold` đã đóng; `Dold` chưa trả nên tổng chưa trả là 20% × 40.000.000 = 8.000.000); `fee_paid_vnd == 0`. Đối chiếu chéo: `month_total == Σ commission_vnd` các hàng `deals` của tháng (tính trực tiếp từ DB, không từ API).
6. [CỨNG] Tháng khác: `?month=2026-09` cho `month_total == 0`; `?month=abc` → `400` `{"error":"bad_month"}`.
7. [CỨNG] Idempotency: gửi lại đúng `POST /api/deals` với CÙNG khoá và CÙNG thân → phản hồi giống hệt, header `Idempotent-Replay: true`, `deals` không tăng; không khoá → `400` `idempotency_key_required`; cùng khách+căn với khoá MỚI → không tạo deal thứ hai (kết quả `409 duplicate_deal` hoặc `404` vì căn đã `rented`; ghi mã thật) và `deals` không tăng (cửa sổ chống trùng 30 ngày, `db/deals.py:88,125-137`).
8. [CỨNG] Biên số tiền: `commission_amount` 0 → `400` (`must_be_positive`), 50.000 → `400` (`out_of_range` dưới 100 nghìn), 6.000.000.000 → `400`; `15` (số nhỏ) bot gõ `15` → bot hỏi `Ý anh là 15 triệu?` (`feat_deals.py:557-559`). Mọi ca lỗi không thêm hàng `deals`, không đổi trạng thái căn/khách.
9. [CỨNG] Chống người khác: MG-X ghi deal với `client_id` của MG-A → `404`/lỗi, DB không đổi.

**4. Phép bẻ.** M-V8a: vá `db.listing_rules.change_listing_status = lambda *a, **k: {"ok": True, "kind": "unchanged"}` → phép 2 và 3 đỏ (`listing_rented:false`, căn vẫn `submitted`). M-V8b: `db.deals.month_summary` tính `total` chỉ deal đầu tiên (hoặc bọc `deal_rules.list_deals` trả `[:1]`) → phép 5 đỏ. M-V8c: `feat_payment.platform_fee_for = lambda c: round(c * 0.1)` → phép 1, 3 đỏ. M-V8d: `write_core.record_deal` bỏ `db.update_client(..., status="rented")` → phép 2 đỏ.

---

## V9 — Sửa rồi xoá deal; khoá khi bill chờ

**1. Dựng.** MG-A (anh), đợt thử TẮT, ADMIN riêng. Ba deal: `D1` (mở khoá: `paid=0`, `bill_sent_at` NULL, 15.000.000, khách `CD1` đang `rented`, căn `rented`), `D2` (khoá bill: tạo như D1 rồi `db.set_deal_bill_sent(D2)`), `D3` (đã trả: `paid=1` bằng hàm miền đặt `paid`, `db/deals.py:~426-435`). Khách `CD1` chỉ có một deal (`D1`).

**2. Bước.**
- App: `PUT /api/deal/D1` thân `{"commission_amount":20000000}` (`server.py:420`) → `POST /api/deal/D1/cancel` (`server.py:422`).
- Bot (deal khác `D1b` cùng điều kiện): `deal:ed:<id>` → `💵 Sửa số tiền` (`deal:amt:<id>`) → gõ `20tr` → `✅ Lưu` (`deal:save`); rồi `🗑 Xoá deal` (`deal:del:<id>`) → `🗑 Xoá` (`deal:delok:<id>`).
- Khoá: lặp cả `PUT`, `cancel` lẫn các nút bot trên `D2`, `D3`. Sau cùng `process_outbox_notifications` (ADMIN).

**3. Phép kiểm.**
1. [CỨNG] `PUT D1`: `200`, JSON `{"id":D1,"commission_vnd":20000000,"changed":["commission_vnd"],"can_edit":true,"bill_pending":false,"platform_fee_vnd":4000000,...}` (`api_clients_deals.py:803-813,860`); DB `deals.D1.commission_vnd == 20000000`; `deal_audit` +1 `{deal_id:D1, action:"edit", field:"commission_vnd", source:"web", fee_old:3000000, fee_new:4000000}` (`db/deals.py:341-351`).
2. [CỨNG] `PUT` cùng giá trị 20.000.000 lần nữa: `200`, `changed:[]`, `deal_audit` không thêm hàng.
3. [CỨNG] `cancel D1`: `200`, JSON `{"id":D1,"deleted":true,"client_status":"rented","client_has_other_deals":false,"ask_client_status":true,...}` (`api_clients_deals.py:869-873`); DB: hàng `deals.D1` biến mất (xoá hẳn); `deal_audit` +1 `action:"delete"` với `snapshot` chứa `commission_vnd` 20000000 (nhật ký giữ lại); `clients.CD1.status` vẫn `rented` (chưa tự đổi); `tg_listings` căn giữ `rented` — [QS→MỀM] ghi và đẩy người gác: xoá deal không trả căn về `submitted`.
4. [CỨNG] Thông báo admin sau `process_outbox`: đúng 2 tin (một `deal_changed` cho sửa, một cho xoá), nội dung `💵 <b>Đổi hoa hồng</b>\nBroker: <tên>\nKhách: <tên khách>\n<cũ> → <mới>\nPhí sàn: <cũ> → <mới> ...` và `🗑 <b>ĐÃ XOÁ deal</b>\nBroker: <tên>\nKhách: <tên khách>` (`write_core.py:537-550`); MG-A KHÔNG nhận tin nào từ hai việc này.
5. [CỨNG] Bot sửa: sau `Lưu` tin `Đã sửa ✓` kèm nút `💰 Hoa hồng` (`feat_deals.py:272-273`); DB như phép 1 với `source:"bot"`; admin nhận tin đổi hoa hồng.
6. [CỨNG] Bot xoá: bước hỏi có câu `Xoá deal <tên khách> — <căn>, hoa hồng <số>?` kèm `Phí sàn <số> sẽ không còn phải trả, admin sẽ được báo.` (`feat_deals.py:289-292`); sau `🗑 Xoá` tin `Đã xoá ✓\n\nKhách <tên> đang là Đã thuê. Đổi lại thành:` với ba nút `Đang đàm phán`, `Đã cọc`, `Giữ nguyên` (`feat_deals.py:309-314`); bấm `Đang đàm phán` → `clients.CD1.status == "negotiating"`.
7. [CỨNG] Khoá bill (`D2`): `PUT` → `409` `{"error":"bill_pending"}`; `cancel` → `409` `{"error":"bill_pending"}` (`server.py:589-590`, `db/deals.py:277-291`); `deals.D2` giữ nguyên mọi cột; `deal_audit` không đổi. Bot: `deal:ed:<D2>` → `Bill của deal này đang chờ admin duyệt, chờ admin xong hoặc nhắn admin ạ.` (`feat_deals.py:134`) và không có nút sửa/xoá.
8. [CỨNG] Khoá đã trả (`D3`): `PUT`/`cancel` → `409` `{"error":"deal_paid"}`; bot `deal:ed:<D3>` → `Deal này đã trả phí sàn nên không sửa được. Cần chỉnh thì nhắn admin ạ.` (`feat_deals.py:133`); DB không đổi.
9. [CỨNG] Deal của người khác: MG-X `PUT`/`cancel` vào `D1` → `404`, DB không đổi (không phân biệt "không tồn tại" và "của người khác").
10. [CỨNG] Biên giá trị sửa: `commission_amount` âm / không phải số → `400` `bad_field`; ngày `closed_date` tương lai (`2026-10-27`) → `400` `reason:"too_far"`; hai khoá `closed_date`+`closed_at` → `400` `duplicate_field` (`api_clients_deals.py:836-837`); thân `{}` → `400` `nothing_to_change`; khoá thừa → `400` `unknown_field`. Mọi ca lỗi: DB và `deal_audit` không đổi.

**4. Phép bẻ.** M-V9a: `db.deals._EDIT_GUARDS = "1=1"` → phép 7 và 8 đỏ (khoá bill/đã trả không còn chặn: `PUT` trả `200`). M-V9b: `db.deals.cancel_deal` thay `DELETE` bằng `UPDATE deals SET commission_vnd=0` (bọc hàm) → phép 3 đỏ (hàng còn). M-V9c: `db.deals._audit = lambda *a, **k: None` → phép 1 và 3 đỏ (không nhật ký). M-V9d: `write_core.cancel_deal_with_client_status` luôn `ask_client_status=False` → phép 3 và 6 đỏ.

---

## V10 — Ghi deal trong đợt thử (miễn phí sàn)

**1. Dựng.** MG-P (Free thật, đợt thử BẬT bằng `db.gate.set_pilot_mode(ADMIN, True)`), khách `CP` `negotiating`, căn `LP` `submitted`; `PAYMENT_BANK`, `PAYMENT_MOMO` giá trị giả không rỗng (để chứng minh "không in" không phải vì trống). Đối chứng: MG-A (Pro) ở đợt thử TẮT ghi deal tương đương (V8).

**2. Bước.** Bot: `deal:new` → `deal:pick:CP:LP` → `15tr`. App (khách/căn khác): `POST /api/deals` `{"client_id":CP2,"listing_id":LP2,"commission_amount":15000000}`; `GET /api/deals?month=2026-10`; sau cùng `process_outbox_notifications`. Rồi `set_pilot_mode(ADMIN, False)` và `GET /api/deals` lại.

**3. Phép kiểm.**
1. [CỨNG] Bot: đúng 2 tin sau khi gõ số: `Đã lưu deal ✓ Hoa hồng ... 🎉` và `Đã chuyển căn sang Đã cho thuê.`; KHÔNG có tin thứ ba (`feat_deals.py:590-593`: không gửi hướng dẫn khi `fee_is_shown_for_deal` sai). Trong cả hộp thư MG-P KHÔNG có chuỗi: `chuyển phí platform`, `MoMo`, giá trị `PAYMENT_BANK`, `PAYMENT_MOMO`, `up ảnh bill`, `Phí sàn`, `Nội dung:`.
2. [CỨNG] App: `201`, `fee == null` (`api_clients_deals.py:796-798`, `show_fee` sai), `listing_rented==true`; `outbox_notifications` KHÔNG có hàng `deal_fee_instructions` cho deal này (`api_clients_deals.py:792-793`); sau `process_outbox`, MG-P nhận 0 tin về phí.
3. [CỨNG] DB: `pilot_fee_waivers` +1 hàng `{deal_id:<deal>, round_no ≥ 1}` cho mỗi deal ghi trong đợt thử (`db/gate.py:146-154`, `write_core.py:456-457`); `deals.paid == 0`.
4. [CỨNG] `GET /api/deals?month=2026-10` (MG-P, đợt thử bật): `fee_paid_vnd == null` và `fee_owed_vnd == null` (`api_clients_deals.py:727-729`); mỗi mục có `platform_fee_vnd: null`, `fee_paid: null`; deal nằm trong `closed` (được coi đã giải quyết vì miễn phí, `gate.deal_counts_as_settled`), `negotiating` rỗng; `month_total` đúng tổng hoa hồng.
5. [CỨNG] Tắt đợt thử: deal ghi trong đợt thử VẪN miễn phí vĩnh viễn: `fee_owed_vnd == 0` (số, không `null`), `closed` vẫn chứa deal, `pilot_fee_waivers` còn hàng; một deal MỚI ghi sau khi tắt thì `fee_owed_vnd` tăng đúng `3000000` và có tin hướng dẫn phí (đối chứng, bằng V8).
6. [CỨNG] Tin "kết thúc đợt thử" (nếu sản phẩm gửi): đúng một tin khi tắt, nội dung chứa `các deal ... trong thời gian dùng thử vẫn được miễn phí sàn` (`feat_payment.py:91-97`); ghi số tin.
7. [CỨNG] Đối chứng đợt thử TẮT với MG-A: có tin phí và `fee` khác null, chứng minh phép 1–2 không đạt do dữ liệu rỗng.

**4. Phép bẻ.** M-V10a: `db.gate.fee_is_shown = lambda *a, **k: True` → phép 1, 2, 4 đỏ (tin phí xuất hiện). M-V10b: `db.gate.mark_deal_fee_waived = lambda *a, **k: None` → phép 3 và 5 đỏ. M-V10c: `feat_payment.payment_instructions_text` luôn trả bản đầy đủ và `feat_payment.fee_is_shown_for_deal = lambda d: True` → phép 1 đỏ.

---

## V11 — Lịch xem rỗng

**1. Dựng.** MG-RONG gieo **Pro**, không khách, không căn, không lịch (ghi rõ giả thiết gói; kế hoạch mục 1 không nêu gói). Đối chứng: MG-F (Free, đợt thử tắt, chưa từng dùng thử), MG-A (có lịch).

**2. Bước.** Bot: `menu:viewings` (`bot.py:1118-1130`) cho MG-RONG và MG-F. App: `GET /api/viewings?scope=upcoming` và `scope=all` cho MG-RONG, MG-F; trình duyệt `/v2/viewings` cho MG-RONG.

**3. Phép kiểm.**
1. [CỨNG] Bot MG-RONG: văn bản đúng `Chưa có lịch xem nào sắp tới.` (`feat_viewings.py:767`).
2. THIẾU SẢN PHẨM (kiểm lại mục 4.7 bản 24/10: dòng "Lịch xem trống: chỉ có nút Menu, không có nút thêm lịch") — [CỨNG theo cổng 4.7] tin rỗng PHẢI có nút thêm lịch (ví dụ `Đặt lịch mới` → `vw:c:new`). Mã trả `menu_button_keyboard()` thôi (`feat_viewings.py:767`); nút `Đặt lịch mới` chỉ có sau `Thêm thao tác` (`feat_viewings.py:827-829`) và chỉ khi có lịch. Phép: tập nhãn nút có ít nhất một nút dẫn tới đặt lịch. Dự đoán ĐỎ → in `còn` theo cổng 4.7 ("còn" = chưa sửa).
3. [CỨNG] App `GET /api/viewings` (MG-RONG, Pro): mã `200`, `{"viewings":[],"awaiting_feedback":[]}` đúng (không có khoá khác bắt buộc), cho cả `scope=upcoming`, `past`, `all`; `scope=khong` → `400` `{"error":"bad_scope","field":"scope"}`.
4. [CỨNG] Trình duyệt `/v2/viewings`: có chữ `Chưa có lịch xem sắp tới` và `Đặt lịch xem cho khách, hoặc đặt từ thẻ căn.`, có liên kết `Đặt lịch xem` tới `/v2/viewings/new` (`pages-lists.js:395-396`); ô `Chờ xác nhận` hiện `0` và gợi ý `không có lịch chờ` (`pages-lists.js:371`); không lỗi JS (0 `pageerror`); bốn trạng thái của màn (đang tải, rỗng, lỗi mạng khi chặn `/api/viewings`, hết phiên khi `initData` hỏng → `401`) đều đạt.
5. [CỨNG] Cổng gói: MG-F gọi `GET /api/viewings` → mã đúng `403`, `{"error":"tier_required","feature":"viewings","required_tier":"pro","error_vi":"Lịch xem nhà cần gói Pro."}` (`api_clients_deals.py:560-563`, `db/gate.py:277-282`, `FEATURE_TIER`). Bot MG-F `menu:viewings` → màn khoá gói (`feat_premium.send_gate`), không có hàng DB nào đổi.
6. [CỨNG] Sau khi đặt 1 lịch (V1), tin rỗng biến mất: danh sách có dòng `1. ... — <khách>` và không còn `Chưa có lịch xem nào sắp tới.`
7. [QS] Số chạm từ trang chính tới nút thêm lịch trong app (dự kiến ≥ 3, xem V2 phép 1).

**4. Phép bẻ.** M-V11a: vá `db.viewings.viewings_overview` trả danh sách giả có 1 lịch → phép 1 đỏ (không còn câu rỗng). M-V11b: `db.gate.feature_refusal = lambda *a, **k: None` → phép 5 đỏ (MG-F không còn bị chặn, trả 200). M-V11c: `webapp.api_clients_deals.list_viewings_api` thay mã trả về 404 khi rỗng → phép 3 đỏ.

---

## Bảng đối chiếu: MÂU THUẪN và THIẾU SẢN PHẨM (gửi người gác, không chọn hộ)

| Mã | Loại | Kế hoạch nói | Mã sản phẩm làm | Bằng chứng |
|---|---|---|---|---|
| R4 | THIẾU | tin báo sai có nút "Đã cho thuê" / "Vẫn còn" (quyết định 21/10) | chỉ nút `Mở căn` (web_app) | `feat_match.py:833-848`, `db/share.py:310` |
| R5 | quyết định chưa có | có cách liên hệ môi giới trên link chết "nếu cho phép" | không lộ gì; mục 8 không nêu quyết định | `webapp/share.py:891-900,969-974` |
| R6 | MÂU THUẪN | căn đã thuê hiện nhãn "đã cho thuê" | căn bị ẩn; 1 căn → 410 "Các tin trong trang này đã gỡ" | `share.py:912-922` |
| R7 | MÂU THUẪN | mỗi lỗi một câu đúng ô | tên và SĐT cùng một câu; lỗi hiện ở dòng chung; ba POST lỗi chiếm hết hạn mức 3 | `share.py:989-991,788,980` |
| R9 | THIẾU | đổi ngôn ngữ cả trang, giữ khi tải lại | luôn tiếng Việt, không nút, `lang` chỉ ghi | `share.py:916,961` |
| V1 | MÂU THUẪN + THIẾU | chọn căn → giờ; ≤ 4 chạm; căn hợp nhất đứng đầu | ngày → giờ → căn → xác nhận (6 chạm); không xếp hạng | `feat_viewings.py:165-351,220-242` |
| V2 | MÂU THUẪN | 1 chạm tới form từ lối tắt | 3 chạm từ trang chính (Khách → Lịch xem → Đặt lịch) | `pages-lists.js:35,374`, `CLAUDE.md` ≤ 2 chạm |
| V4 | MÂU THUẪN | nhắc có nút gọi khách / mở căn | chỉ `Xem lịch` và `Tắt loại này` | `feat_remind_viewings.py:69-71` |
| V5 | MÂU THUẪN + lỗi | "Đã xem, khách thích" 1 chạm | nút `Đã xem` mở luồng gõ (1 chạm + 1 gõ); chữ cứng "Hôm qua" | `feat_viewings.py:551-557,619` |
| V6 | THIẾU | hỏi lại một lần; khách vào danh sách theo dõi | đóng lịch ngay, không hỏi, không theo dõi | `feat_viewings.py:560-568`, `write_core.py:277-315` |
| V11 | THIẾU (lỗi 4.7 còn) | Lịch xem rỗng có nút thêm lịch | chỉ nút Menu | `feat_viewings.py:767` |
## SIMFIX overrides (26/10/2026)

- R6: token một căn đã `rented` phải trả HTTP 200 và vẫn giữ thẻ căn; chỉ cấm form/đặt lịch và giữ kiểm `/book` 400. Kỳ vọng cũ 410 đã hết hiệu lực.
- R10: ảnh gieo phải là JPEG thật từ 150 KB trở lên; ngưỡng tổng 1.500.000 byte vẫn giữ nguyên.
