# B8 — Khách đánh giá môi giới sau buổi xem (CHỈ NỘI BỘ) — đặc tả nháp

Trạng thái: NHÁP vòng 0 (Opus, 11/11/2026), chưa có test, chưa có code. Gốc mã: main 12ecd0a, nhánh `mgreview`.
Quyết định gốc: Đ12 ngày 07/11 ("review MG mở sau buổi xem, chỉ nội bộ"); S9 ngày 04/11 (luồng hỏi sau xem);
S9b ngày 08/11 (T1–T5); luật bot = web; tiếng Anh làm chuẩn câu chữ (04/11).

## 0. Cái đã có (đã đọc code) — và cái KHÔNG phải B8

| Thứ | Ở đâu | Liên quan B8 thế nào |
|---|---|---|
| Hỏi khách từng căn sau buổi xem (Ưng / Không ưng / Có thể chốt / Không xem được + chip + ghi chú) | `renter_debrief.py` (`record` dòng 363, `finish` dòng 401, `page` dòng 180) | B8 chèn vào CUỐI luồng này, không sửa luật của nó |
| Một buổi xem = một môi giới = một `viewing_id` (`vw:` + 12 hex, `db/viewings.py:223`) | `renter_contact_intents` (status `booked`, `viewing_id`, `slot_at`) | Khoá của đánh giá: mỗi `viewing_id` tối đa một đánh giá |
| Buổi xem "đóng" ghi ở `renter_debrief_closed` với `how` ∈ done / reason / auto / partial / none | `renter_debrief._close` dòng 276, `close_due` dòng 293, bảng ở `db/renter.py:162` | Thời điểm hỏi đánh giá bám vào lúc đóng này |
| Tóm tắt gửi môi giới về căn của họ | `renter_debrief._broker_summary` dòng 247 | Đánh giá B8 TUYỆT ĐỐI không đi vào đây |
| Chip căn `broker_helpful` ("Môi giới nhiệt tình") đã nằm trong chip của CĂN | `renter_debrief.py:16` (`TAGS`) | Trùng ý một phần với B8; giữ nguyên (xem câu hỏi Q5) |
| Lý do "Không xem được": `broker_moved` (MG huỷ/dời), `already_rented`, `renter_busy`, `other` | `renter_debrief.py:18` | Dùng sẵn làm tín hiệu "MG không tới", không hỏi sao trong ca này |
| `review_flags` | `db/deal_outcome.py:242` | VIỆC KHÁC: cờ nghi chốt ngoài (thẻ khác, phí 30%) cho Khanh. Không đọc, không ghi, không trộn với B8 |
| Xoá hồ sơ thuê | `renter_profile.delete` dòng 86–145 | Đang giữ `renter_debrief` dạng ẩn danh (xoá chip/ghi chú, giữ verdict) — B8 làm theo cùng kiểu (Q3) |
| Trang admin trong mini app | `webapp/static/v2/pages-admin.js` (route `/admin` dòng 186), quyền `api_admin._is_admin` dòng 13 + chặn `?demo=1` | Màn tổng hợp B8 là một trang con của `/admin` |

Luồng bot hiện tại (`feat_renter.py`): chọn verdict `rb:dv` (dòng 736) → "Có thể chốt" sang T1 tiến triển (`followup_content` dòng 285,
có T2 ngày vào ở, T3 đóng nhu cầu) hoặc chip tuỳ chọn `_debrief_optional` (dòng 232) → nút "Căn tiếp ›" (`rb:dn`) hoặc "Xong" (`rb:dx`, dòng 718)
→ `renter_debrief.finish` → hiện "Cảm ơn bạn…". Web (`pages-debrief.js`): `saveAndAdvance` gửi `finish:true` ở căn cuối (dòng 122) → `paintSummary` (dòng 167).

## 1. Hỏi lúc nào

**Mốc (bản nháp, Q6 đã thay: hỏi SAU "Cảm ơn" + tóm tắt, xem "Cách hỏi" bên dưới):** sau khi buổi xem của MỘT môi giới đã xong phần hỏi căn (sau T1/T2/T3 nếu có), TRƯỚC câu "Cảm ơn" của buổi đó và trước tóm tắt kết buổi
(`debrief_done` + [Xem thêm căn khác] [Dừng ở đây]). Lý do: khách vừa nhớ rõ buổi xem; hỏi sau tóm tắt thì khách đã đóng tin.

**Điều kiện hỏi** (một hàm chung `broker_review.due(conn, viewing_id, now)`, bot và web cùng gọi):
1. Buổi xem đã đóng ở `renter_debrief_closed` với `how` ∈ {done, auto, partial}.
2. Ít nhất một căn của buổi có verdict ∈ {liked, disliked, may_close} — tức khách đã thật sự gặp môi giới.
3. Chưa có dòng nào trong bảng đánh giá cho `viewing_id` này (kể cả dòng "Bỏ qua").
4. Chưa quá 7 ngày kể từ `slot_at` (đề xuất; quá hạn thì thôi hỏi — trí nhớ đã nhạt).
5. Hồ sơ khách chưa xoá (`renter_requests.renter_telegram_id` ≠ 0).
Nhu cầu đã đóng / hết hạn VẪN hỏi được (đánh giá là về buổi đã qua).

**Cách hỏi theo từng đường đóng:**
- Bot, khách bấm "Xong" (`rb:dx`, how=done) — THEO Q6 (thay bản nháp "sửa tin thành câu hỏi"): tin khách bấm vẫn thành "Cảm ơn" (hoặc tin kết) KHÔNG kèm nút sao, tóm tắt kết buổi S9ONE gửi như cũ; ngay sau đó gửi MỘT tin MỚI (gửi, không sửa tin cũ) gồm câu hỏi `review_ask` (có câu "chỉ TrueNest xem, môi giới không thấy") + [1★]…[5★] + [Bỏ qua]. Cổng gate-1 kiểm thứ tự này trong `b8_harness.bot_done`.
- Web, căn cuối lưu với `finish:true`: `page()` trả thêm `review_due: [{viewing, broker_name, slot_at}]`. MẶC ĐỊNH WEB (gate-1 11/11, cùng tinh thần Q6): tóm tắt hiện trước, thẻ đánh giá nằm DƯỚI tóm tắt, nút Gửi / Bỏ qua nằm trong thẻ (không chiếm nút đáy — nút đáy vẫn một hành động chính của màn).
- Đóng không có chạm của khách (how=auto sau 2 phút / partial sau 2 giờ): xếp MỘT tin `notice:review_ask` (khoá `renter_notice_log` theo `viewing_id`,
  tôn trọng giờ yên lặng như các tin hỏi khác, nằm trong `ENDED_KINDS` để vẫn gửi khi nhu cầu đã đóng). `_still_due` bỏ tin nếu điều kiện 1–5 không còn đúng.
  KHÔNG nhắc lại. (Xem Q2 — có thể bỏ hẳn tin riêng này.)
- how=reason (mọi căn "Không xem được") và how=none (khách im): không hỏi.

**Tối đa một lần / khách / môi giới / buổi xem:** khoá chính `viewing_id`. Hai buổi xem khác nhau với cùng môi giới (khách đặt lại sau huỷ → `viewing_id` mới) là hai đánh giá riêng.
**Bỏ qua được:** nút [Bỏ qua] ở bước đầu; bỏ qua ghi một dòng `stars=NULL` để không bao giờ hỏi lại buổi đó.

## 2. Hỏi gì (câu chữ NHÁP — en là chuẩn, vi đi kèm; ru/zh/ko dịch từ en rồi dịch ngược soát, lượt sau)

Bước 1 — một chạm, bắt buộc chọn sao hoặc bỏ qua (5 nút một hàng + 1 hàng [Bỏ qua]):

| khoá | en | vi |
|---|---|---|
| `review_ask` | How was {broker} at your {at} viewing? This stays with TrueNest — the broker will not see it. | {broker} hỗ trợ buổi xem lúc {at} thế nào? Đánh giá này chỉ TrueNest xem, môi giới không thấy. |
| `review_star_1..5` | 1★ … 5★ | 1★ … 5★ |
| `review_skip` | Skip | Bỏ qua |

Bước 2 — tuỳ chọn, chip bật/tắt (cùng kiểu chip `_debrief_optional`), rồi [Gửi] (bot) / nút Gửi + Bỏ qua trong thẻ đánh giá dưới tóm tắt (web, mặc định gate-1 11/11):

| khoá | en | vi | nhóm |
|---|---|---|---|
| `review_optional` | Thanks! Anything that stood out? (optional) | Cảm ơn! Có điểm nào đáng nói không? (không bắt buộc) | |
| `review_tag_on_time` | On time | Đúng giờ | tốt |
| `review_tag_as_described` | Homes matched the listing | Căn đúng như mô tả | tốt |
| `review_tag_helpful` | Helpful, clear answers | Nhiệt tình, trả lời rõ | tốt |
| `review_tag_no_pressure` | No pressure | Không ép | tốt |
| `review_tag_late` | Late or rushed | Đến muộn / vội | chưa tốt |
| `review_tag_not_as_described` | Homes differed from the listing | Căn khác mô tả | chưa tốt |
| `review_tag_pushy_deposit` | Pushed me to pay a deposit | Ép đặt cọc | chưa tốt |
| `review_tag_extra_fees` | Asked for extra fees | Đòi thêm phí | chưa tốt |
| `review_send` | Send | Gửi | |
| `review_thanks` | Thanks — noted for TrueNest only. | Cảm ơn bạn — TrueNest đã ghi nhận, chỉ nội bộ xem. | |

Không hỏi giá (giữ Đ4). Không ô gõ tự do ở lượt đầu (xem Q4). Chip hiện đủ 8 cho mọi mức sao (khách 4★ vẫn có thể chọn "Ép đặt cọc").
Callback bot: `rb:rv:{tail}:{viewing_id}:{1-5|s}` và `rb:rt:{tail}:{viewing_id}:{mã chip}` và `rb:rx:{tail}:{viewing_id}` (≈ 36 byte, dưới trần 64).

## 3. Lưu ở đâu

Bảng mới trong `db/renter.py` `migrate` (cùng chỗ `renter_debrief`):

```sql
CREATE TABLE IF NOT EXISTS renter_broker_review (
    viewing_id  TEXT PRIMARY KEY,                       -- một buổi xem = một đánh giá
    request_id  TEXT NOT NULL REFERENCES renter_requests(id),
    broker_id   INTEGER NOT NULL,
    stars       INTEGER CHECK(stars IS NULL OR stars BETWEEN 1 AND 5),   -- NULL = khách bấm Bỏ qua
    tags        TEXT NOT NULL DEFAULT '[]',             -- JSON, chỉ mã trong REVIEW_TAGS, không trùng
    source      TEXT NOT NULL CHECK(source IN ('bot','web')),
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL,
    CHECK(stars IS NOT NULL OR tags = '[]')             -- bỏ qua thì không có chip
);
CREATE INDEX IF NOT EXISTS idx_renter_broker_review_broker ON renter_broker_review(broker_id, created_at);
```

Module dùng chung mới `broker_review.py` (luật ở đây, bot và web chỉ vẽ):
`due(conn, viewing_id, now)`, `pending_for(tg_id, request_id, now)`, `record_stars(tg_id, request_id, viewing_id, stars|None, source, now)`,
`toggle_tag(...)` (chỉ khi `stars` không NULL), `admin_summary(since_ts, path)`, `admin_detail(broker_id, since_ts, path)`.
Ghi sao: `INSERT ... ON CONFLICT(viewing_id) DO NOTHING` — lần ghi đầu thắng, lần sau trả `already` (không ghi đè). Chip chỉ sửa được
trong 10 phút sau khi chấm (đủ cho bước 2), sau đó khoá.
Quyền: kiểm khách sở hữu `request_id` (như `renter_debrief._owned`) và `viewing_id` thuộc request đó qua `renter_contact_intents`.
Web: `POST /api/renter/review/{request}` (role renter) thân `{viewing, stars|null, tags}`.

**Ai thấy:** chỉ admin (`api_admin._is_admin` + chữ ký thật). Môi giới không thấy dưới bất kỳ dạng nào: không trong `_broker_summary`,
không trong API phía môi giới, không trong bot môi giới. Không đổi xếp hạng, ghép căn, kho, gói, nợ phí, độ tin cậy cho tới khi Khanh quyết.
Cổng kiểm: `broker_review` chỉ được import từ `feat_renter.py`, `renter_debrief.py`/`webapp/api_renter.py`, `renter_notify.py`, `webapp/api_admin.py`, `renter_profile.py`.

**Xoá hồ sơ khách** (`renter_profile.delete`): thêm `UPDATE renter_broker_review SET tags='[]' WHERE request_id IN (...)` — giữ sao + môi giới + ngày,
bỏ chip; request đã ẩn danh sẵn (`renter_telegram_id=0`, tên rỗng). Theo đề xuất Q3; nếu Khanh chọn xoá hẳn thì `DELETE`.

## 4. Màn admin `/v2/admin/reviews` ("Đánh giá môi giới")

- Lối vào: thêm một dòng "Đánh giá môi giới ›" trong trang `/admin` (`pages-admin.js:186`). Hub → Cài đặt/Admin → dòng này = 2 chạm.
- API: `GET /api/admin/reviews?days=90` → mỗi môi giới một dòng:
  tên, số đánh giá có sao (n), trung bình sao (1 chữ số thập phân), phân bố 1–5, số lần bỏ qua, 3 chip "chưa tốt" hay gặp nhất kèm số lần,
  3 chip "tốt" hay gặp nhất, số buổi khách báo "MG huỷ/dời" (đếm từ `renter_debrief.reason='broker_moved'` theo `viewing_id`, dữ liệu sẵn có), ngày đánh giá gần nhất.
- Sắp xếp: môi giới có n ≥ 3 lên trước, trung bình thấp nhất đầu; n < 3 vào nhóm "Chưa đủ dữ liệu" bên dưới. Bộ lọc 30 / 90 ngày / tất cả.
- Chạm một dòng → `/v2/admin/reviews/{broker}`: danh sách từng đánh giá (ngày giờ xem, sao, chip, số căn xem trong buổi). Không hiện tên/SĐT khách.
- Kiểu dòng theo danh sách chat (avatar chữ cái đầu, ba hàng chữ, cột phải trung bình ★ + n). Không nút đáy. Đủ 4 trạng thái: đang tải, rỗng, lỗi mạng, 401.
  Không phải admin → 403 như `_NOT_ADMIN`; `?demo=1` → `_NO_DEMO`.

## 5. Ca biên

| Ca | Hành vi |
|---|---|
| Khách huỷ buổi xem (`status='cancelled'`, `cancelled_by='renter'`) | Buổi không vào luồng hỏi sau xem (lọc `status='booked'`) → không hỏi đánh giá |
| Môi giới huỷ trước giờ xem | Như trên, không hỏi; admin KHÔNG đếm ở lượt này (Q5 phụ có thể thêm cột từ `cancelled_by`) |
| Môi giới không tới / dời lúc chót | Khách chọn "Không xem được → MG huỷ/dời" cho mọi căn → how=reason → không hỏi sao; admin đếm ở cột "MG huỷ/dời" |
| Một phần căn "Không xem được", phần còn lại đã xem | Vẫn hỏi (điều kiện 2 thoả) |
| Khách chấm trên bot rồi mở web (hoặc ngược lại) | Khoá `viewing_id`: web không hiện bước đánh giá nữa; bấm nút cũ trên bot → "Bạn đã đánh giá buổi này" (sửa tin), không ghi đè |
| Bấm hai lần nhanh / hai thiết bị cùng lúc | `ON CONFLICT DO NOTHING` → đúng một dòng |
| Bấm nút đánh giá của tin cũ sau 7 ngày | Trả "hết hạn", không ghi |
| Khách bỏ qua rồi muốn chấm lại | Không cho (dòng `stars=NULL` đã chốt) |
| Khách xoá hồ sơ trước khi chấm | Tin `notice:review_ask` bị xoá theo `renter_message_queue`; nút cũ bị `_stale` vì request không còn của khách |
| Khách xoá hồ sơ sau khi chấm | Giữ sao, bỏ chip (Q3) |
| Nhu cầu đóng (T3) ngay trong luồng | Vẫn hỏi đánh giá sau "Xong" |
| Tài khoản thử (Kevin, ADMIN) | Vẫn ghi; màn admin đánh dấu "tài khoản thử" để Khanh lọc |

## 6. Ngoài phạm vi lượt này
Dùng đánh giá cho xếp hạng / ghép / phạt; cho môi giới xem; nhắc lại khi khách im; ô gõ tự do; dịch ru/zh/ko (làm sau khi en duyệt).

## 7. CẦN KHANH QUYẾT (điều phối hỏi bằng popup)

Q1. Thang chấm: (a) 1–5 sao, một hàng 5 nút — ĐỀ XUẤT (đủ độ phân giải để tính trung bình); (b) 3 mức Tốt / Bình thường / Không tốt; (c) chỉ 👍/👎.
Q2. Khi khách không bấm "Xong" (buổi tự đóng sau 2 phút / 2 giờ): (a) gửi MỘT tin hỏi đánh giá riêng, không nhắc — ĐỀ XUẤT;
    (b) không gửi tin, chỉ hỏi khi khách bấm Xong hoặc mở trang web; (c) gộp câu hỏi vào tin tóm tắt kết buổi.
Q3. Khi khách xoá hồ sơ: (a) giữ sao + môi giới + ngày, bỏ chip (giống cách đang làm với phản hồi căn) — ĐỀ XUẤT; (b) xoá hẳn đánh giá; (c) giữ nguyên tất cả.
Q4. Ô gõ nhận xét tự do: (a) không có ở lượt đầu, chỉ sao + 8 chip — ĐỀ XUẤT (giữ 1–2 chạm, không lọt SĐT); (b) có ô gõ tuỳ chọn, lọc SĐT như ghi chú căn.
Q5. Chip "Môi giới nhiệt tình" đang nằm trong chip của từng căn (và đi vào tóm tắt gửi môi giới): (a) giữ nguyên, B8 thêm chip riêng — ĐỀ XUẤT (không đụng S9 đã duyệt);
    (b) bỏ chip đó khỏi phần căn, chuyển hẳn sang B8.

## Khanh quyết (popup 11/11/2026)
- Q1: thang 1–5 sao + chip tuỳ chọn.
- Q2: buổi tự đóng (khách không bấm Xong) → gửi MỘT tin hỏi riêng, không nhắc lại.
- Q3: xoá hồ sơ khách → giữ sao + môi giới + ngày, bỏ chip.
- Q4: lượt đầu KHÔNG có ô gõ nhận xét tự do.
- Q5: chip căn "Môi giới nhiệt tình" giữ nguyên; B8 có chip riêng.
- Q6 (popup 11/11): thứ tự sau khi khách bấm Xong — GIỮ "Cảm ơn" + tóm tắt gửi ngay như S9ONE; câu hỏi sao là MỘT tin riêng ngay SAU tóm tắt. Test S9ONE (tests/acceptance/s9one/test_s9one_bot.py:57-63) giữ nguyên, không sửa.
