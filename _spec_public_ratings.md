# PUBRATE — sao khách chấm công khai (Khanh giao 11/12/2026)

Nguyên văn Khanh: «Giao làm, công khai sao khách chấm, nhưng chỉ cho khách đã chốt và ghi nhận giao dịch với môi giới.»
Mẫu duyệt: `ui/mock-ratings-2026-12-11/` (ảnh 1–4), câu chữ duyệt: `ui/mock-ratings-2026-12-11/cau-chu.md`.
Nền: B8 (`_spec_b8_review.md`, `renter/broker_review.py`). Test chấp nhận: `tests/acceptance/brokerkho/test_bk_ratings.py`
(Opus viết; người code KHÔNG sửa tệp test đó, chỉ được sửa test cũ nêu ở mục 6).

## 1. Đánh giá nào được công khai (một hàm duy nhất)
`broker_review.public_summary(broker_id, path=None)` → `None` hoặc
`{"avg": float, "avg_text": {"vi": "4,8", "en": "4.8"}, "n": int, "dist": [n5, n4, n3, n2, n1], "good": [{"tag", "n"}], "bad": [...]}`.

Một hàng `renter_broker_review` được tính khi ĐỦ:
1. `stars IS NOT NULL` (Bỏ qua không tính).
2. `public_ok = 1` (mục 2).
3. Có deal `deals.source='truenest'` với `deals.broker_id = review.broker_id` và `deals.renter_request_id = review.request_id`.
   Tính động lúc đọc, không lưu cờ: MG xoá deal → đánh giá tự ẩn.
4. Mỗi cặp (request_id, broker_id) chỉ 1 hàng: hàng có `created_at` lớn nhất (bằng nhau: `viewing_id` lớn nhất).

`n` = số hàng sau bước 4. `n < 3` → `None` (không hiện gì ở mọi nơi).
`avg` = trung bình sao, làm tròn 1 chữ số kiểu nửa lên (Decimal ROUND_HALF_UP, 4,25 → 4,3; không dùng `round()`).
`avg_text`: vi/ru dấu phẩy, en/ko/zh dấu chấm.
`good` / `bad`: đếm thẻ của các hàng được tính, mỗi nhóm tối đa 3 thẻ có n>0, sắp n giảm dần, bằng nhau theo thứ tự
`GOOD_TAGS` / `BAD_TAGS`. Hàng đã xoá thẻ do khách xoá hồ sơ (tags='[]') vẫn tính sao.

## 2. Đánh giá cũ không công khai (lời hứa riêng tư cũ)
- Thêm cột `renter_broker_review.public_ok INTEGER NOT NULL DEFAULT 0` (migration trong `db/renter.py`, chạy lại không lỗi).
- Bảng `renter_review_meta(key TEXT PRIMARY KEY, value REAL NOT NULL)`; migration `INSERT OR IGNORE` khoá `public_since` = giờ
  migration chạy lần đầu (không đổi ở lần sau). Mọi hàng có sẵn lúc thêm cột giữ `public_ok = 0`.
- `record_stars` ghi `public_ok = 1` khi `now >= public_since` VÀ không có dòng `renter_notice_log` kind `notice:review_ask`,
  ref = viewing_id, `created_at < public_since` (khách đã nhận câu hỏi cũ «chỉ TrueNest xem» thì giữ 0). Ngược lại 0.
- Luật này nằm trong một hàm `broker_review.public_ok_for(conn, viewing_id, now) -> 0|1`; `record_stars` gọi nó khi INSERT.
- `db/renter.py` có `_schema_current`: phải cập nhật để migration mới chạy trên DB đã có (staging).
- Admin vẫn thấy mọi hàng như B8 (không lọc theo public_ok).

## 3. Câu hỏi gửi khách (DUYỆT NGUYÊN VĂN 11/12) — `renter/renter_text.py`, khoá B8
| khoá | vi | en | ru |
|---|---|---|---|
| review_ask | {broker} hỗ trợ buổi xem lúc {at} thế nào? Nếu [[you]] thuê căn qua môi giới này, số sao [[you]] chấm sẽ được gộp ẩn danh vào điểm công khai của họ. | How was {broker} at your {at} viewing? If you rent through this agent, your stars are added anonymously to their public score. | Как {broker} провёл(а) просмотр в {at}? Если вы снимете жильё через этого риелтора, ваша оценка анонимно войдёт в его публичный рейтинг. |
| review_thanks | Cảm ơn [[you]] — TrueNest đã ghi nhận. | Thanks — noted. | Спасибо — записано. |
| zh | review_ask: {broker}在{at}的看房怎么样？如果您通过这位经纪人租房，您的评分将匿名计入其公开评分。 · review_thanks: 谢谢——TrueNest 已记录。 |
| ko | review_ask: {at} 방문에서 {broker} 중개인은 어땠나요? 이 중개인을 통해 임대하시면 별점이 익명으로 공개 평점에 반영됩니다. · review_thanks: 감사합니다 — 기록되었습니다. |
(zh, ko DUYỆT NGUYÊN VĂN 11/12.) Ngoài 5 ngôn ngữ này nếu còn ngôn ngữ nào thì dừng, báo điều phối.

## 4. Trang /m/<tên> (ảnh 1, 2, 4)
- Khi `public_summary` khác None: ngay sau `<p class="mf-stats">` trong đầu trang, một nút
  `<button type="button" class="mf-rate" data-rate-open aria-haspopup="dialog" aria-expanded="false" aria-controls="mf-rate">`
  gồm icon sao, chữ `R1` và icon `›`. Không có summary: không có nút, không có bảng (ảnh 4, trang như cũ).
- Bảng trượt `<div class="m-sheet mf-sh" id="mf-rate" data-rate-sheet hidden role="dialog" aria-modal="true" aria-labelledby="mf-rate-t">`,
  cùng cơ chế mở/đóng với bảng Liên hệ trong `m.js` (chạm nền, vuốt xuống, Esc, aria-expanded). Nội dung theo ảnh 2:
  h2 `R2`; điểm lớn (`avg_text`), 5 sao (sao đặc = avg làm tròn nửa lên ra số nguyên, còn lại sao nhạt), `R3`;
  5 thanh phân bố 5→1 (`data-dist="5"`… mỗi thanh ghi số); nhóm `R4` (thẻ good) và nhóm `R5` (thẻ bad), mỗi thẻ ghi tên thẻ
  + số; nhóm 0 thẻ thì không có trong HTML. KHÔNG có câu chú thích cuối (Khanh bỏ 11/12).
- Tên thẻ: dùng đúng câu `review_tag_*` vi/en đã có trong `renter_text`.
- Câu mới thêm vào `webapp/broker_page_copy.py` (vi, en):
  - R1: «{avg} · {n} đánh giá» / «{avg} · {n} reviews»
  - R2: «Đánh giá của khách đã thuê» / «Reviews from renters who rented through TrueNest platform»
  - R3: «{n} đánh giá» / «{n} reviews»
  - R4: «Tốt» / «Good»
  - R5: «Cần cải thiện» / «Needs improvement»
- Màu chỉ qua token: sao + thanh đầy `var(--b-primary)`, nền thanh `var(--b-line)`, chữ phụ `var(--b-ink-2)`. 0 mã hex mới.
  Số dùng `var(--f-num)` + `tabular-nums`.

## 5. Thẻ môi giới /s/ (ảnh 3) — `webapp/share.py::_broker_card`
- Khi summary của MG chủ thẻ khác None: ngay sau `<b>tên</b>` một `<div class="broker-b__rate" data-rate>` gồm icon sao + chữ
  theo ngôn ngữ trang (DUYỆT NGUYÊN VĂN): vi «4,8 · 5 đánh giá», en «4.8 · 5 reviews», ko «4.8 · 리뷰 5개», zh «4.8 · 5 条评价»,
  ru «4,8 · 5 отзывов» (luật số nhiều: n%10==1 và n%100!=11 → «отзыв»; n%10 in 2..4 và n%100 không trong 12..14 → «отзыва»;
  còn lại «отзывов»). Câu đặt trong `webapp/share_text.py`, hàm `share_text.rating_line(lang, avg_text, n) -> str` (không gồm icon sao).
- Áp cho mọi chỗ dùng `_broker_card` (/s/ và chi tiết /m/<tên>/<căn>). Không chạm thẻ og, không chạm tin bot.
- Không bấm được, không mở bảng.

## 6. Ranh giới module
- `tests/acceptance/b8/b8_harness.py` `ALLOWED_IMPORTERS`/`ALLOWED_TABLE`: thêm `webapp/broker_page.py`, `webapp/share.py`
  (và `db/renter.py` cho migration đã có). Chỉ đọc qua `broker_review.public_summary`, không SQL bảng ở tệp khác.
- Sửa docstring đầu `renter/broker_review.py`: môi giới và khách thấy số gộp công khai theo PUBRATE; xếp hạng/ghép/gói/phí
  vẫn không đọc.
- Test cũ phải cập nhật vì câu cũ «chỉ TrueNest xem, môi giới không thấy» đổi: `tests/acceptance/b8/*` chỗ nào ghim
  `PRIVATE_WORDS` hoặc câu cũ → ghim câu mới mục 3. Không đổi luật khác của B8.

## 7. Không làm
- MG không trả lời đánh giá; không hiện từng đánh giá; không tên khách, không ngày, không căn ở chỗ công khai.
- Không thêm sao vào xếp hạng, ghép khách, gói, phí.
