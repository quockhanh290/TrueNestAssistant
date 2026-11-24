# Đặc tả chuẩn hoá luồng khách thuê ↔ môi giới (24/11/2026)

Nguồn: kiểm kê `inventory.md` (cùng thư mục, đo trên main ee901628), quyết định Q1–Q4 của Khanh (popup 24/11/2026),
đặc tả UX-FIX `docs/specs/ux-fix-2026-11-23.md` (mục 1.3, 1.6, 7, 8) và UX-FIX2 `docs/specs/ux-fix2-2026-11-24.md`
trên nhánh `ux-fix-2026-11-23` (worktree `.claude/worktrees/ux-fix-2026-11-23`, commit f734d09b, CHƯA gộp main:
11 commit trước main f4149e9e, đo 24/11), luật giao diện CLAUDE.md mục v3/A/B, bản đồ `docs/design/v3-page-map-2026-11-23.md`,
đặc tả PENDVIEW `docs/design/v3-pending-viewings-spec-2026-11-23.md`.

Chỉ đọc code, không chạy app. Nhãn: **[ĐX]** đã đọc code (tệp:dòng) · **[TB]** thiếu bằng chứng · **[CTMT]** chưa thử máy thật.
Số dòng: theo inventory (ee901628) trừ chỗ ghi "main f4149e9e" hoặc "nhánh UX-FIX".

---

## 0. Bức tranh một đoạn

Hôm nay khách vào môi giới (MG) bằng 3 cửa thật — **link /s/ MG gửi**, **bot khách** (mini app khách v2, luồng CB3),
**kho /kho** (chuyển sang bot khách) — và mỗi cửa có luật số điện thoại, chỗ MG xử lý, chỗ khách xem kết quả riêng.
Chuẩn mới gom về **một bộ luật trong một tệp** (`db/contact_rules.py`, mới), **một màn "Cần chốt"** cho MG, **một thẻ
liên hệ MG** cho khách, **một bộ nút liên hệ khách** (Gọi + kênh khách chọn) cho MG. Bot và mini app gọi cùng hàm.

Ví dụ để hình dung (dùng xuyên tài liệu): chị Lan muốn thuê căn 2PN Toà A của anh Minh (MG).
- Cách 1: anh Minh gửi chị link /s/ qua Zalo → chị mở là thấy ngay số + Zalo của anh Minh.
- Cách 2: chị tìm trên bot khách, shortlist căn Toà A, gửi giờ rảnh → anh Minh chưa lộ số; anh Minh chốt 14:00 thứ 4 →
  chị nhận tin kèm thẻ liên hệ (số + Zalo) của anh Minh; anh Minh thấy số chị Lan + nút "Nhắn Zalo" (chị chọn Zalo).
- Cách 3: chị thấy căn trên /kho, bấm "Xin xem" → sang bot khách, đi tiếp như cách 2; dòng ở màn Cần chốt của anh
  Minh ghi nguồn "Kho".

---

## 1. Bảng luật chuẩn theo nguồn khách

Mỗi ô: **Chuẩn** rồi *(khác hiện trạng)*. "Chốt" = MG bấm Xác nhận hoặc Đổi giờ được chấp nhận (mục 3.4).

| Nguồn khách | Số MG hiện cho khách khi nào | Số khách mở cho MG khi nào | Thu hồi số khách khi nào | MG được báo qua đâu | Khách thấy trạng thái ở đâu |
|---|---|---|---|---|---|
| **N1. Link /s/ chung, khách lạ** | **Ngay khi mở link**, thẻ liên hệ chung (số + nút Gọi + nút Zalo). *(Giữ như nay `webapp/share.py:679-698`; đổi: dựng thẻ bằng hàm chung `broker_card`, cùng thẻ với N4/N5.)* | **Khi MG chốt** (UX-FIX Q1-B: tin bot che `•••••••256`, mở ở `confirm_viewing`/`reschedule_viewing`). *(Main hôm nay: hiện ngay trong tin bot `db/viewings.py:196,204`; nhánh UX-FIX đã sửa, chưa gộp.)* | **Chỉ khi khách tự huỷ trước giờ xem** (Q2). MG huỷ, MG từ chối sau khi chốt, lịch qua giờ: MG giữ. *(Nay /s/ không bao giờ thu hồi `write_core.py:277`; khách /s/ không có nút huỷ → câu hỏi 2.)* | Tin bot (qua `send_queue`, UX-FIX Q4) + màn **Cần chốt** + nhắc 6 giờ (Q5) + tin hết hạn (UX-FIX2). *(Nay: tin trực tiếp, tắt `notify_booking` là không báo gì `feat_notify.py:217-219` → câu hỏi 5.)* | Thẻ trạng thái trên chính trang /s/ (UX-FIX2: chờ / đã xác nhận / không nhận / hết hạn / đã bị huỷ) + nút "Chưa thấy liên hệ? Gọi MG" sau 1 giờ kể từ khi MG xác nhận, không tính 22:00–06:00 giờ VN. *(Nay: không gì, ngõ cụt — inventory §3 ý 1.)* |
| **N2. Link /s/ gắn sẵn khách của chính MG** (`page.client_id`, UX-FIX ca a) | Ngay, như N1. | **Ngay khi đặt** (`contact_released_at = created_at`), tin bot hiện đủ số + nút kênh (Khanh 24/11). *(Main: hiện ngay nhưng không có nút kênh; nhánh UX-FIX đã làm `db/share.py:361-365,424-430` nhánh UX-FIX.)* | Như N1. | Như N1. | Như N1. |
| **N3. Link /s/ chung, số khớp khách quen ĐÃ MỞ của chính MG** (UX-FIX ca b) | Ngay, như N1. | **Ngay khi đặt**. "Khách quen" = hồ sơ của chính MG có `phone_hidden=0` (MG tự nhập, hoặc từ lịch đã chốt); hồ sơ đã thuê/đã huỷ vẫn tính; khớp theo số chuẩn hoá (mục 8 UX-FIX), số nước ngoài theo E.164, **không** rơi sang khớp tên. *(Main: khớp SĐT trong 1000 khách đầu, bỏ khách đã thuê/huỷ, rơi về khớp tên `client_rules.py:842-856` → khách đặt 2 lần thành "khách quen" và lộ số; nhánh UX-FIX đã có `find_open_share_client_by_phone` `db/client_rules.py:94-109` nhánh UX-FIX.)* | Như N1. | Như N1. | Như N1. |
| **N4. Bot khách (CB3)** | **Ẩn tới khi MG chốt**, rồi thẻ liên hệ chung: **số + Zalo** (Q1). *(Nay: ẩn tới chốt `renter_schedule.py:66-71` rồi chỉ SĐT, không Zalo `pages-booked.js:90`, tin `notice:booked` chỉ kèm SĐT.)* | **Khi MG chốt** (`renter_schedule.confirm` ghi `contact_released_at` `renter_schedule.py:684-687` main f4149e9e). Kênh khách chọn đi kèm (mục 4). *(Giữ thời điểm; đổi: khớp hồ sơ khách bằng hàm chung thay `_find_client_by_phone` so chuỗi thô `renter_schedule.py:607-613`; kênh được lưu vào hồ sơ.)* | **Chỉ khi khách tự huỷ trước giờ xem** (`cancel_booking`, hoặc khách đóng yêu cầu khi buổi xem còn ở phía trước). MG huỷ: **giữ** (Q2). *(Nay: ai huỷ cũng thu hồi `write_core.py:284-288` main f4149e9e; yêu cầu đóng/hết hạn thu hồi của MỌI MG kể cả MG đã xem xong `db/renter_ended.py:119-154` → câu hỏi 1.)* | Tin bot "khách gửi giờ xem" + màn **Cần chốt** (cùng danh sách với N1–N3). *(Nay: PENDVIEW đã gộp vào `/viewings?tab=pending` nhưng dòng bot chỉ mở `/pick`, không có Đổi giờ; nút `/pick`, `/xbroker` ép v2 `feat_renter_dispatch.py:73,81`.)* | Tin bot khách (`notice:booked/declined/viewing_changed…`) + mini app khách `/booked`, `/schedule`, `/contacts`. *(Giữ; thêm tin "MG đề xuất giờ khác" — mục 3.4.)* |
| **N5. Kho /kho → bot khách** | Như N4 (kho không bao giờ hiện số MG, `db/public_stock.py:9`). | Như N4. | Như N4. | Như N4, dòng ghi nguồn **"Kho"**. *(Nay: không phân biệt được — nguồn kho chỉ lưu ở `renter_drafts.kho_entry` `db/renter.py:343-344,855-859`, không đi vào yêu cầu/intent [ĐX grep]. Đề xuất cột `renter_contact_intents.origin`.)* | Như N4. *(Nay nút "Request" có thể là `null` khi thiếu biến môi trường — mục 5.5.)* |
| **N6. MG tự nhập khách** (tay / bot / form) — đối chiếu | Ngoài hệ thống (MG tự liên hệ). | Luôn hiện (`phone_hidden=0`). | Không bao giờ thu hồi. | — | — |

Ghi chú bảng:
1. **Q2 thay luật S5 (04/11 + 05/11) phần "MG huỷ thì mất số"** và đóng câu còn chờ của UX-FIX "huỷ sau xác nhận có thu hồi
   số không" (= không, MG giữ). Câu chữ phía khách hiện hứa ngược lại (test `tests/acceptance/s5s12/test_s5.py:156,167`
   ghim câu mới của S5) → phải sửa câu 5 ngôn ngữ trong `renter/renter_text.py` (mục 6, lượt 3).
2. **Không khôi phục số đã thu hồi trước ngày triển khai** (MG đã mất số theo luật cũ thì không tự có lại). Luật mới chỉ áp cho
   lần huỷ sau khi triển khai.
3. **"Khách quen" chỉ áp cho /s/ (N2, N3)**. Khách đến từ bot/kho có số trùng khách quen của MG: chưa có quyết định → câu hỏi 4
   (đề xuất: vẫn chờ chốt).
4. **Hết hạn lịch chờ** (UX-FIX2) xảy ra khi số chưa mở → không có gì để thu hồi.

---

## 2. Hàm luật dùng chung (đề xuất) — `db/contact_rules.py` (tệp mới)

Lý do tệp mới: `db/client_rules.py` và `db/share.py` đang bị nhánh UX-FIX sửa (chưa gộp); tệp mới không đụng độ.
`contact_rules` chỉ gọi lại `client_rules.canonical_phone` / `client_rules.mask_phone` (có trên nhánh UX-FIX), không chép luật.
Mọi nơi dưới đây PHẢI gọi hàm này thay vì tự viết điều kiện — bot (`renter/*`, `broker_clients/feat_viewings.py`,
`reminders/feat_notify.py`) và web (`webapp/share.py`, `webapp/api*.py`) như nhau (luật "bot = mini app").

### 2.1 Nguồn
```
SOURCES = ("share_link", "share_client", "renter_bot", "kho", "broker")
SOURCE_LABELS_VI = {"share_link": "Link của bạn", "share_client": "Link của bạn",
                    "renter_bot": "Bot khách", "kho": "Kho"}           # nhãn dòng Cần chốt; câu chữ chốt ở lượt UI
```
`source_of_booking(booking_row, page_row) -> str` — `share_client` khi trang gắn `client_id`, ngược lại `share_link`.
`source_of_intent(intent_row) -> str` — `kho` khi `origin='kho'`, ngược lại `renter_bot`.

### 2.2 Nhận diện khách
- `find_known_client(broker_id, phone, *, page_client_id=None, path=None) -> dict | None`
  Luật **hiện số ngay** (N2/N3): (a) `page_client_id` là khách của chính `broker_id` → trả hồ sơ đó (kể cả đã huỷ);
  (b) `canonical_phone(phone)` khớp `canonical_phone` của một hồ sơ **của chính MG** có `phone_hidden=0`, mọi trạng thái;
  không khớp tên; số không chuẩn hoá được → None. (Thay thế/bọc `find_open_share_client_by_phone` của UX-FIX.)
- `find_client_to_attach(broker_id, phone, name=None, *, path=None) -> client_id | None`
  Luật **gắn lịch vào hồ sơ nào** (không quyết hiện/che): khớp số chuẩn hoá với MỌI hồ sơ của chính MG (cả `phone_hidden=1`),
  rồi mới tới tên (như `find_duplicate_clients`). Dùng cho /s/ và CB3 → bỏ `_find_client_by_phone` so chuỗi thô.
  Tách hai hàm vì "gắn vào hồ sơ" khác "được thấy số" (UX-FIX 1.6: khách lạ đặt lần 2 vẫn gắn hồ sơ cũ nhưng vẫn che).

### 2.3 Quyết định hiện/che
```
contact_decision(source, *, broker_id, phone=None, page_client_id=None, path=None) -> {
    "source": str,
    "known_client_id": str | None,
    "broker_number_to_renter": "now" | "on_confirm",   # share_* -> now ; renter_bot, kho -> on_confirm
    "renter_number_to_broker": "now" | "on_confirm",   # share_* có known_client -> now ; còn lại -> on_confirm
    "reason": "page_client" | "known_phone" | "stranger" | "system_source",
}
```
`renter_number_visible(row) -> bool` — đọc mốc mở đã lưu (`share_bookings.contact_released_at`,
`renter_contact_intents.contact_released_at`) VÀ chưa bị thu hồi; thay `contact_view` tự tính ở từng nơi.

### 2.4 Thu hồi
```
should_revoke(*, actor, event, slot_at, now) -> bool
    True  chỉ khi actor == "renter" và event in ("cancel", "request_closed") và slot_at is not None và slot_at > now
    False mọi ca khác: actor "broker" | "system"; event "decline" | "expire" | "request_expired" | "done" | "no_show";
          slot_at đã qua; slot_at None (lịch chưa từng chốt -> số chưa mở).
```
Nơi gọi: `listings/write_core._renter_viewing_changed` (thay điều kiện dòng 284), `db/renter_ended.settle/_cancel_future_visits`
(theo câu hỏi 1), đường huỷ /s/ của khách (nếu câu hỏi 2 chọn A). Việc xoá số khỏi hồ sơ vẫn dùng `renter_ended._strip_card`
(giữ luật "còn buổi xem khác đã chốt với cùng hồ sơ thì giữ").

### 2.5 Thẻ liên hệ và nút liên hệ
- `broker_card(broker_row, lang) -> {"name", "phone", "tel_url", "zalo_url"}` — thẻ MG chung cho khách (N1–N5): /s/, mini
  app khách `/booked`, tin bot `notice:booked`. `zalo_url` lấy `brokers.zalo` nếu có, không thì số MG (mục 4.3).
- `renter_contact_actions(client_row, *, surface) -> [{"kind", "label", "url"}]` — nút cho MG ở mọi nơi thấy khách.
  `surface="webapp"`: luôn có Gọi (`tel:`) khi có số + nút kênh khách chọn. `surface="bot"`: KHÔNG có `tel:` (Bot API
  không nhận `tel:` cho nút URL — UX-FIX 1.3 ý 6), chỉ nút kênh; số nằm trong chữ để Telegram tự biến thành liên kết gọi.
  Số còn che → danh sách rỗng.

---

## 3. Màn "Cần chốt" gộp (Q3)

### 3.1 Route
Giữ route PENDVIEW: **`/viewings?tab=pending`** (v3), đổi nhãn tab "Chờ chốt" → **"Cần chốt"** và nhãn dòng hub
"N chờ chốt" → "N cần chốt" (`webapp/static/v3/pages-hub.js:85`). Không mở route mới (đã có trong bản đồ trang, dòng 30).
Mã `startapp` đề xuất: `vp` → `/viewings?tab=pending` (thêm vào bảng map `router.js:440`; [TB] router v3 có đọc query từ map
hay không — người code kiểm). Một danh sách, một lần gọi `GET /api/viewings` (PENDVIEW 2.1), sắp theo **hạn chốt gần nhất trước**.

### 3.2 Dòng hiển thị gì (kiểu dòng chung v3, không có hàng nút — luật "dòng không có hàng nút")
| Phần | N1–N3 (/s/) | N4–N5 (bot / kho) |
|---|---|---|
| Cột giờ | ngày + buổi khách chọn ("T4 11/11 · Chiều") | giờ rảnh sớm nhất + "+N giờ" khác |
| Hàng 1 | tên khách + nhãn nguồn ("Link của bạn") | tên ngắn (chữ đầu, `renter_ended.short_name`) + nhãn "Bot khách" / "Kho" |
| Hàng 2 | căn (tiêu đề) | căn hoặc "N căn" |
| Hàng 3 | số khách: che `•••••••256` + biểu tượng kênh, hoặc số đủ (N2/N3) | "Số mở khi chốt" + biểu tượng kênh |
| Cột phải | nhãn hạn: "Hết hạn 16:00" (UX-FIX2 `band_deadline_ts`) | nhãn hạn: giờ rảnh cuối cùng còn chốt được |
Chạm cả dòng → màn chi tiết có 3 nút (mục 3.3). Đếm chạm: trang chính › Lịch xem (mở sẵn tab Cần chốt khi N > 0) = 1 chạm;
› dòng = **2 chạm tới màn có Xác nhận / Đổi giờ / Từ chối**. Tin bot mở thẳng màn chi tiết (0 chạm từ tin).

### 3.3 Ba nút, làm gì với từng nguồn
Cùng tên, cùng thứ tự, cùng biểu tượng (khối nút trong nội dung `v3-vw__act` của `pages-viewings.js:46-57`); Từ chối hỏi lại
bằng `showConfirm` (không hoàn tác được).

| Nút | N1–N3 (/s/, màn `/viewings/:id`) | N4–N5 (bot/kho, màn `/pick/:id`) |
|---|---|---|
| **Xác nhận** | Mở hàng giờ trong buổi khách chọn (đã có `band_hours`); chọn giờ → `confirm_viewing` → mở số (N1) + nút kênh; khách thấy "Đã xác nhận HH:MM" trên /s/. | Danh sách giờ rảnh của khách là nội dung màn; chọn giờ + (nếu có) khoá giá → nút đáy "Chốt 14:00 T4" → `renter_schedule.confirm` → mở số hai phía, khách nhận `notice:booked` kèm thẻ liên hệ MG. *(Giữ luồng /pick; chỉ thêm Đổi giờ.)* |
| **Đổi giờ** | Chọn ngày + giờ khác → `reschedule_viewing` → lịch chốt luôn, mở số (như UX-FIX 1.3 ý 4); trạng thái /s/ hiện giờ mới. | **Mới** — mục 3.4. Đặt trong nội dung dưới danh sách giờ ("Không giờ nào hợp? Đổi giờ"), vì /pick đã có 2 nút đáy (Chốt / Từ chối) và luật tối đa 2 nút đáy. |
| **Từ chối** | `decline_viewing`; số không bao giờ mở (N1); /s/ hiện "Môi giới không nhận được lịch này". | `renter_schedule.decline`; khách nhận `notice:declined` (MG ẩn danh). |

### 3.4 Đổi giờ cho yêu cầu bot khách (N4–N5) — đề xuất, chờ câu hỏi 3
Khác /s/: khách bot CÓ kênh nhận tin, nên giờ mới cần khách đồng ý trước khi lộ số.
1. MG chọn **một** giờ mới (lưới 30 phút, ≥ `MIN_NOTICE` như `confirm`, không trùng buổi đã chốt của khách) → hàm mới
   `renter_schedule.propose_time(broker_id, request_id, slot_at)`: intent `status='proposed'`, `proposed_at=slot_at`
   (cột mới), không tạo `viewings`, **không mở số**.
2. Khách nhận tin `notice:proposed` (5 ngôn ngữ): "Anh Minh đề xuất xem lúc 15:30 T5 12/11" + 2 nút **Đồng ý** / **Chọn giờ khác**.
   Đồng ý = gọi đúng `confirm` với `slot_at` đề xuất (một đường chốt duy nhất → mở số hai phía, `notice:booked`).
   Chọn giờ khác = mở `/schedule/<id>` để gửi lại giờ rảnh (intent về `pending`).
3. Khách im: giờ đề xuất trôi qua → intent về `pending` nếu còn giờ rảnh, không thì như `slots_gone` hiện có.
4. Dòng Cần chốt khi `proposed`: nhãn "Chờ khách đồng ý 15:30 T5", không có nút Xác nhận (chỉ Từ chối).

### 3.5 Bốn trạng thái
- **Đang tải**: khung 3 dòng xám theo kiểu dòng v3.
- **Rỗng**: "Không có yêu cầu nào cần chốt" + liên kết "Xem lịch sắp tới" (tab Sắp tới).
- **Lỗi mạng**: băng báo + nút "Thử lại" trong nội dung; giữ danh sách cũ nếu đã có.
- **Hết phiên (401)**: màn hết phiên chung của v3.
- Thêm (không tính vào bốn): bấm nút trên yêu cầu đã bị xử lý/hết hạn/khách huỷ → 409 → toast "Yêu cầu này đã thay đổi"
  + tải lại (đã có ở `pages-viewings.js:79`; áp cho `/pick`).

### 3.6 Tin bot MG — cùng ba nút
Tin /s/ đã có hàng giờ + Giờ khác + Từ chối (UX-FIX2 2.2 ý 5). Tin bot khách (`feat_renter_dispatch.py:58-76`): nút chính
"Chốt giờ" mở `/pick/<id>` ở **giao diện mặc định của MG** (bỏ ép v2), thêm nút "Đổi giờ" mở `/pick/<id>?step=propose`
và "Từ chối" (callback, hỏi lại 1 lần). Không đặt nút chọn giờ trực tiếp trong tin bot khách vì `confirm` có thể cần khoá giá
(quyết định 22) — phải qua màn.

---

## 4. Kênh liên hệ khách (Q4)

### 4.1 Từ vựng chung
Hai nơi đang dùng hai bộ tên: /s/ `call|zalo|telegram|whatsapp` (UX-FIX 1.3 ý 1), bot khách `phone|zalo|whatsapp|telegram`
(`renter_rules.py:83-100`, Telegram lưu `@username`). Chuẩn: **`call|zalo|whatsapp|telegram`**; `phone` của bot đọc là `call`
(ánh xạ trong `contact_rules`, không đổi dữ liệu cũ của `renter_requests`).

### 4.2 Lưu ở đâu (ĐỀ XUẤT, chưa có trong code)
- `clients.contact_channel TEXT` — một trong 4 giá trị, NULL đọc là `call`.
- `clients.contact_handle TEXT` — chỉ dùng khi kênh không phải số: Telegram `@username` từ bot khách. NULL khi kênh dựa trên số.
- **Ghi khi số mở** (một chỗ: hàm `contact_rules.write_contact(conn, client_id, phone, channel, handle)`), gọi từ
  `db/share.release_share_contact` và từ `renter_schedule.confirm`. MG sửa được trong form khách (lượt UI).
- **Xoá khi thu hồi**: `_strip_card` xoá thêm `contact_handle` (hiện handle Telegram nằm trong `notes` `renter_schedule.py:704-706`
  → chuyển sang cột, giữ việc dọn `notes` cho dữ liệu cũ).
- Lý do lưu ở hồ sơ: `renter_requests.phone` và `contact_channel` bị xoá NULL khi yêu cầu hết hạn/đóng
  (`db/renter.py:550,579`), còn `share_bookings` là theo từng lần đặt; hồ sơ khách là chỗ bền duy nhất MG mở lại.
- Backfill một lần: hồ sơ có `share_bookings` đã mở → kênh của booking mới nhất (UX-FIX đã có `client_contact_channel`);
  hồ sơ gắn intent `booked` còn yêu cầu mở → kênh của yêu cầu; còn lại NULL (= Gọi).
- API trả thêm `contact_actions` (từ `renter_contact_actions(..., surface="webapp")`) ở `/api/clients`, `/api/client/<id>`,
  `/api/viewings`, `/api/pick/<id>` (sau khi chốt); giao diện chỉ vẽ, không tự dựng URL.

### 4.3 URL các nút
| Kênh | URL | Nguồn / trạng thái thử |
|---|---|---|
| Gọi (mini app) | `tel:<số như lưu>` | Đang dùng `platform.js:342`; `tel:` trong WebView Telegram: **[CTMT]** (CLAUDE.md mục C) |
| Gọi (tin bot) | không có nút; số trong chữ | Bot API không nhận `tel:` cho nút URL (UX-FIX 1.3 ý 6) |
| Zalo | `https://zalo.me/<số VN dạng 0…>` | Theo UX-FIX 1.3 ý 6, test ghim `zalo.me/0938471256`; mở được app Zalo từ WebView: **[CTMT]** |
| WhatsApp | `https://wa.me/<mã nước + số, không +, không 0 đầu>` (VN: `84…`) | Dạng link chính thức của WhatsApp (click-to-chat); **[CTMT]** trong WebView |
| Telegram (khách /s/ chọn Telegram, chỉ có số) | `https://t.me/+<mã nước><số>` | Link theo số điện thoại; chỉ mở được khi khách cho phép tìm theo số: **[CTMT]**, không kiểm trước được (UX-FIX 1.6) |
| Telegram (khách bot, có `@username`) | `https://t.me/<username>` | Dạng link công khai chuẩn; **[CTMT]** |
Số nước ngoài (`+…`): không có nút Zalo; WhatsApp/Telegram giữ nguyên mã nước (UX-FIX 1.3 ý 6). Không có số (Telegram không
số): không có nút Gọi, chỉ nút Telegram.

### 4.4 Mọi nơi MG thấy khách phải có nút Gọi + nút kênh
| Nơi | Nay | Chuẩn |
|---|---|---|
| Chi tiết khách v3 `/clients/:id` | chỉ "Gọi" `pages-clients.js:117-119` | Gọi + kênh |
| Dòng/chi tiết lịch xem `/viewings/:id` | không có | Gọi + kênh khi số đã mở |
| `/pick/:id` sau khi chốt | chuỗi trơn, không bấm được `pages-pick.js:54` | thẻ khách: tên, số, Gọi + kênh |
| Tin bot sau xác nhận /s/ | nhánh UX-FIX: nút kênh | giữ, dựng bằng `renter_contact_actions(surface="bot")` |
| Tin bot CB3 sau chốt / nhắc trước giờ xem | không có nút | nút kênh |
Danh sách khách (dòng) KHÔNG thêm nút (luật dòng không có hàng nút); nút nằm ở màn chi tiết (1 chạm từ dòng).

---

## 5. Lỗi điều hướng sửa luôn

| # | Lỗi | Bằng chứng | Sửa | Tệp |
|---|---|---|---|---|
| 5.1 | `/deal/:id/:home` của khách, Back ở độ sâu 1 về hub MÔI GIỚI `/` | `router.js:16,213-214` (main f4149e9e): `/deal/` không có trong `RENTER_PAGES` | Thêm `'/deal/'` vào `RENTER_PAGES`. Ca biên: `/deals`, `/deals/new`, `/deals/:id` (của MG) KHÔNG được khớp — tiền tố có dấu `/` cuối đã tránh được, phải có test | `webapp/static/v2/router.js` |
| 5.2 | SettingsButton màn khách mở `/settings` của MG | `router.js:383`: đăng ký vô điều kiện (trừ ops); `router.js:360-366` chỉ tắt cho ops | `PF.setSettings(opsMode || renterPath ? null : …)`; mở thẳng màn khách thì không có nút Cài đặt. Hành vi thật trên máy: [TB] | `webapp/static/v2/router.js` |
| 5.3 | Tin CB3 gửi MG trộn v2/v3 | `feat_renter_dispatch.py:69` mặc định, `:73,:81` ép `ui="v2"` | Mọi nút trong tin GỬI MG dùng giao diện mặc định của MG (bỏ `ui="v2"`; `/pick`, `/xbroker` đã có v3 — bản đồ trang dòng 40). Nút trong tin GỬI KHÁCH giữ v2 tới khi mini app khách v3 gộp | `renter/feat_renter_dispatch.py` |
| 5.4 | /s/ sau khi đặt lịch là ngõ cụt | inventory §3 ý 1 | Sau khi gửi: thẻ trạng thái (UX-FIX2) + thẻ liên hệ MG chung (Gọi/Zalo) + "Xem các căn khác trong link" (cuộn về danh sách). Nối bot khách: câu hỏi 6 | `webapp/share.py`, `webapp/share_text.py` |
| 5.5 | Nút "Request" ở /kho là `null` khi thiếu `RENTER_BOT_USERNAME` | `kho/kho-data.js:294-298`, `kho_public.py:232` | Máy chủ: thiếu biến → `/kho` trả cờ `request_unavailable` + ghi lỗi một lần khi khởi động (bot ops nhận như sự cố cấu hình). Trang: không vẽ thẻ `<a>` không đích; vẽ nút xám "Tạm chưa nhận yêu cầu" (không bấm được). Giá trị trên prod/VPS: [TB], cần đọc `/etc/truenest/*.env` (việc của điều phối, không phải lượt code) | `webapp/kho_public.py`, `webapp/static/kho/kho-data.js` |

---

## 6. Chia lượt code theo tệp

Ký hiệu: **⚠ share.py** = `webapp/share.py`; **⚠ db/share.py**; **⚠ client_rules** = `db/client_rules.py` — đang có phiên
khác sửa (UX-FIX + UX-FIX2 nhánh `ux-fix-2026-11-23`; mini app khách v3 nhánh `claude/elastic-elgamal-e4baa7` sửa
`webapp/share.py`, `share_text.py`, `share3.css`; `codex/renter-share` có thay đổi CHƯA commit ở `db/renter.py`,
`renter/renter_text.py`, `webapp/api_renter.py`, `webapp/server.py`, `webapp/api_admin.py` — đo `git status` 24/11).

| Lượt | Nội dung | Tệp đụng | Phụ thuộc | Đụng tệp đang bị sửa? |
|---|---|---|---|---|
| **L0** (làm ngay, song song) | Điều hướng 5.1, 5.2, 5.5 | `webapp/static/v2/router.js`, `webapp/static/kho/kho-data.js`, `webapp/kho_public.py` + test | không | Không |
| **L1** | Hàm luật `db/contact_rules.py` (mục 2) + test đơn vị; CHƯA nối vào nơi gọi | `db/contact_rules.py` (mới), test mới | Cần `canonical_phone`/`mask_phone` → cắt nhánh **sau khi UX-FIX gộp main**. Test chấp nhận viết được ngay | Không (chỉ import `client_rules`) |
| **L2** | Q2 thu hồi: nối `should_revoke` vào CB3 | `listings/write_core.py` (`_renter_viewing_changed`), `db/renter_ended.py` (`settle`, `_cancel_future_visits` — theo câu hỏi 1), sửa test cũ S5 có ghi lý do | L1; UX-FIX + UX-FIX2 đã gộp (cả hai sửa `write_core.py`) | Không trực tiếp; `write_core.py` cùng tệp với UX-FIX2 |
| **L3** | Kênh liên hệ (mục 4): cột `clients.contact_channel/contact_handle`, `write_contact`, backfill; CB3 dùng `find_client_to_attach`; câu chữ phía khách về thu hồi (Q2) 5 ngôn ngữ | `db/core.py`, `db/contact_rules.py`, `db/renter_ended.py`, `renter/renter_schedule.py`, **⚠ db/share.py** (`release_share_contact`, `booking_pending_viewing` gọi hàm chung), `renter/renter_text.py`, `webapp/api_clients_deals.py` | L1, L2; `codex/renter-share` đã commit/gộp (`renter_text.py`) | **Có: ⚠ db/share.py**, **⚠ client_rules** (bỏ/bọc `find_open_share_client_by_phone`) |
| **L4** | Giao diện MG v3: tab "Cần chốt", dòng mục 3.2, nút Gọi + kênh (4.4), `/pick` thêm Đổi giờ + thẻ khách | `webapp/static/v3/pages-viewings.js`, `pages-pick.js`, `pages-clients.js`, `pages-hub.js`, `pages-forms-client.js`, `webapp/static/v3/api.js`(nếu thêm lời gọi) | L3 (API `contact_actions`); hỏi phiên v3 môi giới trước khi đụng | Không (tệp v3 MG — báo điều phối) |
| **L5** | Đổi giờ CB3 (mục 3.4) + nguồn Kho | `renter/renter_schedule.py` (`propose_time`), `db/renter.py` (cột `origin`, `proposed_at`, trạng thái `proposed`), `renter/feat_renter_outbox.py`, `renter/renter_text.py`, `renter/feat_renter.py` (đường `k_` ghi `origin='kho'`), `webapp/api_renter.py`, `webapp/server.py` (route), `webapp/api_clients_deals.py` (`source`=kho), tin MG `renter/feat_renter_dispatch.py` (3.6) | Câu hỏi 3; L4; `codex/renter-share` gộp xong | **Có** với `codex/renter-share` (db/renter.py, renter_text.py, api_renter.py, server.py) |
| **L6** | Thẻ liên hệ MG chung cho khách (Q1) + /s/ hết ngõ cụt (5.4) + nút Huỷ trên /s/ nếu câu hỏi 2 = A | **⚠ webapp/share.py**, `webapp/share_text.py`, `webapp/static/v3/share3.css`, `renter/renter_schedule.py` (`booked_page` trả `broker_card`), `webapp/static/v2/pages-booked.js`, `renter/feat_renter_outbox.py` (`notice:booked`), **⚠ db/share.py** (huỷ của khách) | L1; UX-FIX2 + nhánh v3 khách (`elastic-elgamal`) gộp xong | **Có: ⚠ share.py, ⚠ db/share.py** |
| **L7** | Tin bot MG 5.3 + 3.6 (bỏ ép v2, nút Đổi giờ/Từ chối) + nhắc theo `notify_booking` (câu hỏi 5) | `renter/feat_renter_dispatch.py`, `reminders/feat_notify.py` | UX-FIX + UX-FIX2 gộp (cả hai sửa 2 tệp này); L5 cho nút Đổi giờ | Không trực tiếp; cùng tệp với UX-FIX2 |

Thứ tự: **L0 ngay** ‖ viết test L1+L2 ngay → (UX-FIX, UX-FIX2 gộp) → L1 → L2 → (renter-share gộp) → L3 → L4 ‖ L7 → L5 → (v3 khách /s/ gộp) → L6.
Mỗi lượt một commit chủ đề, danh sách tệp tường minh. Lượt sửa `db/core.py`, `db/share.py`, `webapp/api*.py`, `server.py` chạy
thêm `python -m pytest tests --ignore=tests/acceptance -n 4` trước khi gộp (CLAUDE.md "Chạy test").

---

## 7. Test chấp nhận cho 2 lượt đầu (L1, L2) — chưa viết code test

Đặt ở `tests/acceptance/flow_standard_2026_11_24/`. Số giả dạng `0900000001`, tên giả. Mỗi test < 30 giây. Mỗi test phải đỏ
khi gỡ đúng luật nó ghim (đột biến qua pytest, monkeypatch trong tiến trình).

### 7.1 L1 — `test_fs1_contact_rules.py` (hàm luật, gọi thẳng `db.contact_rules`)
| Tên test | Ca | Mong đợi |
|---|---|---|
| `test_share_link_stranger_hides_renter_number_until_confirm` | MG A, link chung, số `0900000001` chưa có hồ sơ | `renter_number_to_broker="on_confirm"`, `broker_number_to_renter="now"`, `reason="stranger"` |
| `test_share_page_bound_to_own_client_opens_now` | trang gắn hồ sơ của chính A, khách gõ số KHÁC số hồ sơ | `now`, `reason="page_client"`, `known_client_id` = hồ sơ đó |
| `test_page_bound_to_other_brokers_client_is_stranger` | `page_client_id` là hồ sơ của MG B | `on_confirm`, `known_client_id=None` |
| `test_known_phone_matches_after_normalising` | hồ sơ A `phone_hidden=0` số `0900000002`, khách gõ `+84 900 000 002` | `now`, `reason="known_phone"` |
| `test_profile_made_by_unconfirmed_booking_is_not_known` | hồ sơ A `phone_hidden=1` (sinh từ booking chưa chốt), cùng số | `on_confirm` |
| `test_rented_or_cancelled_profile_still_counts_as_known` | hồ sơ `status` `rented` / `cancelled`, `phone_hidden=0` | `now` (cả 2 ca, tham số hoá) |
| `test_same_number_of_another_broker_is_stranger` | chỉ MG B có hồ sơ số đó | A nhận `on_confirm` |
| `test_known_phone_never_falls_back_to_name` | số lạ, tên trùng hồ sơ A | `on_confirm` |
| `test_foreign_number_matches_by_e164` | hồ sơ `+821000000001`, khách gõ `0082 10-0000-0001` | `now` |
| `test_unparsable_phone_is_stranger` | số `0900abc001` | `on_confirm`, không ngoại lệ |
| `test_renter_bot_and_kho_hide_both_numbers_until_confirm` | nguồn `renter_bot`, `kho`; kể cả số khớp khách quen của A | `broker_number_to_renter="on_confirm"`, `renter_number_to_broker="on_confirm"`, `reason="system_source"` (canh giữ câu hỏi 4 phương án A; đổi nếu Khanh chọn B) |
| `test_attach_uses_hidden_profiles_but_visibility_does_not` | hồ sơ `phone_hidden=1` cùng số | `find_client_to_attach` trả hồ sơ đó; `find_known_client` trả None |
| `test_should_revoke_only_renter_cancel_before_visit` | bảng: (renter, cancel, slot tương lai)=True; (renter, request_closed, tương lai)=True; (broker, cancel, tương lai)=False; (system, expire, tương lai)=False; (renter, cancel, slot đã qua)=False; (renter, cancel, slot = now)=False; (renter, cancel, None)=False; (broker, decline, tương lai)=False | đúng từng dòng |
| `test_bot_actions_never_contain_tel` | khách kênh `call`, `zalo`, `whatsapp`, `telegram` | `surface="bot"`: không URL nào bắt đầu `tel:`; kênh `call` → danh sách rỗng |
| `test_webapp_actions_call_plus_channel` | `zalo` số `0938471256` | `[call tel:0938471256, zalo https://zalo.me/0938471256]` |
| `test_channel_urls` | `whatsapp` → `https://wa.me/84938471256`; `telegram` số → `https://t.me/+84938471256`; `telegram` handle `@lan_thue` → `https://t.me/lan_thue`; số `+14155550100` kênh `zalo` → không có nút Zalo | đúng URL |
| `test_hidden_number_gives_no_actions` | hồ sơ `phone_hidden=1` | cả hai surface trả rỗng |
| `test_bot_vocabulary_phone_reads_as_call` | kênh `phone` từ `renter_requests` | coi như `call` |
| `test_broker_card_has_phone_and_zalo` | MG có `zalo` riêng / không có | `zalo_url` dùng `brokers.zalo`, thiếu thì dùng số MG; số nước ngoài không có Zalo |
| `test_rules_live_in_one_module` | quét mã nguồn | `renter/renter_schedule.py`, `webapp/share.py` không còn tự so `phone_hidden`/`contact_released_at` để quyết hiện số ngoài lời gọi `contact_rules` (canh giữ "bot = web"; bật khi L3/L6 xong, đánh dấu GUARD) |

### 7.2 L2 — `test_fs2_revoke.py` (qua đường thật: API mini app khách + `write_core` + `renter_ended.settle`, dùng harness S5 `tests/acceptance/s5s12`)
| Tên test | Ca | Mong đợi |
|---|---|---|
| `test_renter_cancel_before_visit_takes_the_number` | khách huỷ `cancel_booking` 21 giờ trước giờ xem | hồ sơ MG không còn số, kể cả `notes` (giữ hành vi S5) |
| `test_broker_cancel_before_visit_keeps_the_number` | MG huỷ lịch đã chốt còn ở phía trước | hồ sơ MG **còn** số; khách vẫn nhận `notice:viewing_changed` (thay `test_s5.py:197`) |
| `test_broker_cancel_keeps_telegram_handle` | khách kênh Telegram `@hoa_thue`, MG huỷ | handle còn trên hồ sơ |
| `test_renter_cancel_after_visit_time_keeps_the_number` | khách bấm huỷ khi giờ xem đã qua (nếu đường huỷ còn cho) | giữ số |
| `test_renter_cancel_keeps_number_when_another_visit_stands` | cùng hồ sơ có buổi xem đã chốt khác của yêu cầu còn mở | giữ số (luật `_card_still_backed`) |
| `test_renter_closes_request_with_visit_ahead_takes_that_brokers_number` | khách đóng yêu cầu, MG A có buổi ngày mai | A mất số, buổi xem bị huỷ, A nhận 1 tin "khách đã đóng yêu cầu" |
| `test_request_close_after_visit_keeps_the_number` *(theo câu hỏi 1 = A)* | đã xem xong, khách đóng yêu cầu | MG giữ số (thay `test_s5.py:96`) |
| `test_request_expiry_keeps_every_number` *(theo câu hỏi 1 = A)* | yêu cầu hết hạn | mọi MG giữ (thay `test_s5.py:115`, `:123`) |
| `test_mixed_brokers_on_close` *(câu hỏi 1 = A)* | MG A đã xem, MG B có buổi sắp tới, khách đóng | A giữ, B mất |
| `test_decline_never_opens_so_nothing_to_revoke` | MG từ chối khi còn `pending` | hồ sơ không được tạo / không có số |
| `test_share_booking_broker_cancel_keeps_number` | /s/ N1 đã xác nhận, MG huỷ | `contact_released_at` giữ, số còn (canh giữ, xanh sẵn) |
| `test_share_known_client_cancel_keeps_number` | /s/ N3, MG huỷ | giữ (canh giữ) |
| `test_old_revocations_are_not_restored` | hồ sơ đã bị xoá số theo luật cũ trước khi triển khai | sau triển khai vẫn không có số |
| `test_second_cancel_call_is_idempotent` | gọi đường huỷ của khách 2 lần | lần 2 không đổi gì, không lỗi, không tin thứ hai |
| `test_revoke_decision_comes_from_contact_rules` | monkeypatch `contact_rules.should_revoke` trả False | khách huỷ không còn thu hồi → chứng minh `write_core` gọi hàm chung (đột biến) |
Test cũ phải sửa trong L2 (người code báo điều phối, ghi lý do Q2): `tests/acceptance/s5s12/test_s5.py:197` (MG huỷ mất số),
`:205` (đổi kỳ vọng), và theo câu hỏi 1: `:96`, `:115`, `:123`.

### 7.3 L0 (làm ngay) — `test_fs0_nav.py` (kiểm mã nguồn JS + route máy chủ, không trình duyệt)
`test_deal_page_is_a_renter_page` (`/deal/x/y` khớp, `/deals`, `/deals/new`, `/deals/5` không khớp) ·
`test_settings_button_not_set_on_renter_start` · `test_settings_button_still_set_for_broker_start` (canh giữ) ·
`test_kho_meta_flags_missing_bot` (thiếu biến → `request_unavailable: true`, `renter_bot` rỗng) ·
`test_kho_never_renders_href_null` (JS không dựng `<a>` khi `botUrl` null) · `test_kho_bot_set_keeps_start_code` (canh giữ `?start=k_…`).

---

## 8. Câu hỏi còn mở cho Khanh

1. **Khách đóng yêu cầu / yêu cầu tự hết hạn có thu hồi số không?** Ví dụ: chị Lan xem căn với anh Minh thứ 3 (đã xem xong),
   thứ 6 chị đóng yêu cầu trên bot. Hôm nay anh Minh mất số chị (`renter_ended.settle` thu hồi của mọi MG, `db/renter_ended.py:119-154`),
   trái với Q2 "chỉ thu hồi khi khách tự huỷ trước giờ xem".
   - **(A, đề xuất)** Đóng yêu cầu = khách tự huỷ các buổi CÒN Ở PHÍA TRƯỚC → chỉ MG có buổi sắp tới mất số; MG đã xem xong giữ. Yêu cầu tự hết hạn: mọi MG giữ.
   - (B) Giữ luật S5: đóng hoặc hết hạn → mọi MG mất số.
   - (C) Đóng → mọi MG mất số; hết hạn → mọi MG giữ.
2. **Khách /s/ có được tự huỷ lịch không?** Ví dụ: chị Lan đặt qua link, anh Minh xác nhận 14:00, sáng hôm đó chị bận. Hôm nay
   /s/ không có nút huỷ, nên theo Q2 số chị không bao giờ bị thu hồi và anh Minh không được báo.
   - **(A, đề xuất)** Thẻ trạng thái /s/ (UX-FIX2, dùng mã đặt lịch đã lưu trên máy khách) có nút "Huỷ lịch"; huỷ trước giờ xem → thu hồi số + 1 tin báo MG.
   - (B) Không thêm; khách /s/ gọi MG để huỷ, MG giữ số.
3. **"Đổi giờ" với yêu cầu từ bot khách.** Ví dụ: chị Lan rảnh 9:00 và 10:00 thứ 5, anh Minh chỉ đi được 15:30.
   - **(A, đề xuất)** Anh Minh đề xuất 15:30 → chị nhận tin Đồng ý / Chọn giờ khác; số hai bên mở khi chị Đồng ý (mục 3.4).
   - (B) Anh Minh đặt 15:30 là chốt luôn như /s/, số mở ngay; chị không hợp thì huỷ (→ anh Minh mất số theo Q2).
4. **Khách bot/kho có số trùng khách quen của MG: mở số sớm không?** Ví dụ: chị Lan đã là khách anh Minh từ tháng trước, nay
   tự tìm trên bot và xin xem căn anh Minh.
   - **(A, đề xuất)** Vẫn chờ chốt: khách đến từ hệ thống chọn ẩn danh; luật khách quen chỉ áp cho /s/.
   - (B) Mở ngay như /s/ ca (b).
5. **MG tắt "Khách đặt lịch" (notify_booking).** Ví dụ: anh Minh tắt vì nhiều tin; chị Lan đặt qua link lúc 8:00.
   Hôm nay: không ai được báo, lịch chờ tới hết hạn 11:00 mà anh không biết (`feat_notify.py:217-219`).
   - **(A, đề xuất)** Tắt chỉ tin báo tức thời; yêu cầu vẫn ở Cần chốt, nhắc 6 giờ và tin hết hạn vẫn gửi.
   - (B) Giữ như nay: tắt là tắt hết.
6. **/s/ sau khi đặt: nối sang bot khách để nhận tin?** Ví dụ: chị Lan đặt xong, muốn được báo khi anh Minh xác nhận mà không
   phải mở lại link.
   - **(A, đề xuất)** Lượt này chỉ thẻ trạng thái + thẻ liên hệ MG + "Xem căn khác trong link"; nối bot để lượt sau (cần đặc tả bot riêng).
   - (B) Thêm nút "Nhận tin qua Telegram" mở bot khách kèm mã đặt lịch, bot gửi tin trạng thái.

Đã có quyết định, không hỏi lại: Q1–Q4 (24/11), luật khách quen + siết ca (b) (24/11), UX-FIX2 (trạng thái /s/, bắt chọn
buổi, hạn 11:00/16:00/19:00, lịch cũ >48 giờ không báo, "Lịch đã bị huỷ", nút gọi sau 1 giờ trừ 22:00–06:00), kiểm số mục 8.

---

## 9. Chưa kiểm / thiếu bằng chứng
- [TB] `RENTER_BOT_USERNAME`, `WEBAPP_UI` trên prod/VPS.
- [TB] Router v3 có đọc query (`?tab=pending`) từ mã `startapp` hay không.
- [TB] SettingsButton ở màn khách thực sự mở gì trên máy.
- [CTMT] mọi URL ở mục 4.3 trong WebView Telegram (iOS/Android).
- Số đo dữ liệu thật (bao nhiêu hồ sơ sẽ đổi khi áp Q2, bao nhiêu intent `booked` đang mở) CHƯA đo — cần một phép đếm chỉ đọc trên
  DB thử trước L2.

## Quyết định của Khanh (popup 24/11, sau khi đặc tả viết xong)
1. Khách đóng yêu cầu hoặc yêu cầu hết hạn (bot khách): MG đã xác nhận lịch thì GIỮ số. Chỉ khi khách tự huỷ hoặc tự đóng mới thu hồi. Thay luật S12/S5.
2. /s/ có nút "Huỷ lịch": nhận diện khách bằng mã đặt lịch UX-FIX2, bấm thì hỏi lại; huỷ trước giờ xem thì che số, MG nhận 1 tin "Khách đã huỷ lịch, số khách đã được ẩn." Khách không nhận tin riêng.
3. Đổi giờ cho yêu cầu từ bot khách: A. MG đề xuất giờ, khách bấm Đồng ý mới chốt và mở số.
4. Khách từ bot khách hoặc kho có số trùng khách quen của MG: A. Vẫn chờ MG chốt; dòng Cần chốt có nhãn "Khách quen của bạn".
5. MG tắt thông báo "Khách đặt lịch": A. Chỉ tắt tin báo tức thời; yêu cầu vẫn vào Cần chốt, tin nhắc 6 giờ vẫn chạy.
6. /s/ nối sang bot khách: B. THÊM NGAY lượt này nút "Nhận tin qua Telegram", để khách nhận tin xác nhận và đổi giờ qua bot khách.
