# DUPEXP — bài bị giữ vì nghi trùng, môi giới không trả lời 3 ngày (đặc tả, 21/11/2026)

Nguồn: quyết định Khanh 21/11 (popup), probe `cb586e39` (`.coord/dup-expiry/RESULT.md`).
Test chấp nhận: `tests/acceptance/dupexp/test_dupexp.py` (cổng viết, coder không sửa — R21).
Đột biến từng test: `tests/acceptance/dupexp/MUTATIONS.md`.

## 0. Quyết định chủ dự án (R10) và test mã hoá
| # | Quyết định | Test |
|---|---|---|
| Q1 | Hết hạn 3 ngày: bài KHÔNG mất, thành căn nháp (status `draft`) gắn nhãn "có thể trùng căn …" (căn cũ trong câu hỏi), hiện ở Nháp + Cần xem, mở ra quyết được; nhắc nháp 7 ngày như nháp thường | a1, a2, a3, b1 |
| Q2 | Câu báo: ý "em để vào Nháp", nêu tên bài, không còn "đã bỏ"; xưng hô theo `get_pronoun` | a1, b1 |
| Q3 | Gửi lại đúng bài (câu hỏi còn mở, sau hết hạn, khi đã là nháp, khi đã đăng) KHÔNG BAO GIỜ tạo thêm căn: hỏi hoặc trỏ về căn đã có | c1, c2, c3, c4 |
| Q4 | Đã trả lời "Căn khác" ("Vẫn tạo mới") cho cặp (bài, X) thì gửi lại không hỏi lại cặp đó (ca đối chứng) | d1, d2 |
Quyết định cũ còn hiệu lực: REFWD 21/11 (cùng bài → câu "đã đăng thành căn N"), DUPFIX2/"không hỏi lại" 20/11,
CANXEM2 nhắc nháp 7 ngày một lần, CXDRAFT (hỏi sau khi lưu là một hàng `listing_duplicate_holds`).

## 1. Nguyên nhân gốc lỗi (c): một bài thành 2 căn — ĐÃ XÁC MINH bằng đo
**Cái kích hoạt:** hai lần DÁN TAY (không forward) cùng một bài cách nhau **hơn 10 phút**. Không phải job hết hạn:
c2 (câu hỏi vẫn mở, chỉ +11 phút) và c3 (căn đã đăng) đỏ y hệt c1 (sau hết hạn). Probe trông như do hết hạn vì nó
chỉ gửi lại sau 3 ngày.

**Cơ chế:**
1. `db/paste_drafts.py:615-628` `recent_same_intake`: chỉ nhận ra bài lặp trong 600 giây.
2. `db/paste_drafts.py:763` `route_intake`: ngoài cửa sổ đó, kiểm cùng bài (`find_same_post`) và trùng
   (`find_duplicate_listing`) chỉ chạy khi `forwarded` là True. Bài dán tay (`forwarded=False`) bỏ qua → `new_post`.
   (Thêm: `intake/feat_intake.py:1380-1394` chỉ băm ảnh cho bài forward hoặc trong cửa sổ, nên kể cả có kiểm
   thì `find_same_post` cũng thiếu mã ảnh.)
3. `intake/feat_intake.py:2681` `_process_buffer` → `review_queue.create_draft_listing` tạo căn nháp L2 NGAY lúc
   hiện thẻ tóm tắt, trước mọi câu hỏi. Chốt kiểm lại ở `feat_intake.py:2745` (`_queued_duplicate`, 2778-2781) cũng
   chỉ chạy khi có `fwd_source`.
4. Chỉ khi bấm Lưu, `intake/feat_intake.py:3067` `_try_final_submit` mới thấy `find_same_post` → L1 và hỏi
   (Còn trống / Đã thuê / Bỏ / Căn khác cùng toà) — nhưng L2 đã nằm trong DB. Không bấm Lưu thì L2 ở lại mà
   không có câu hỏi nào (đo: sau khi dán, trước Lưu: 3 căn, 0 câu hỏi). Không trả lời thì 3 ngày sau câu hỏi
   hết hạn, L2 ở lại vĩnh viễn.
**Ghi chú phụ (chưa ai kiểm nguồn):** ở c1–c3, sau Lưu bot gửi HAI tin giống hệt "Bài này bạn đã đăng thành căn …".

## 2. Hành vi đích
### 2.1 Loại (a): câu hỏi giữ trên bài dán tạm (`held_kind='paste_draft'`)
- Lúc hết hạn (3 ngày, `expire_due`): tạo căn nháp từ bài qua lõi tạo chung (`review_queue.create_draft_listing`
  với `paste_draft_id`): status `draft`, đủ chữ gốc + ảnh của bài. Hàng `paste_drafts` bị tiêu thụ (xoá), không
  giữ bản sao song song.
- Câu hỏi đóng với trạng thái mới, ví dụ `parked` (không `open`, không tạo câu hỏi mới, không lặp): các lần chạy
  job sau không báo lại, không đổi căn.
- Tin câu hỏi cũ mất nút như nay; ghi chú `DUP_EXPIRED_NOTE` (`feat_intake.py:3870`) cho ca này đổi thành
  "Em đã để tin này vào Nháp".
### 2.2 Loại (b): câu hỏi giữ trên căn nháp (`held_kind='listing'`)
- Căn giữ nguyên status nháp, có nhãn (2.3). Câu báo như loại (a).
- Căn đã đăng (`submitted`) mà câu hỏi hết hạn: giữ đăng, có nhãn, KHÔNG hạ về nháp. **Chưa ai quyết** — hỏi Khanh;
  không có test.
### 2.3 Nhãn "có thể trùng căn …" (luật ở một hàm chung, R24)
- Hàm mới trong `intake/review_queue.py`, ví dụ `possible_duplicate(broker_id, row)` →
  `{"old_id", "old_title", "label_vi"}` hoặc None. Căn cũ = id đầu `old_ids` của câu hỏi đã `parked`/hết hạn trên căn
  này nếu còn tồn tại và chưa xoá; không có thì kết quả `draft_match` (`review_queue.py:1164`).
- `label_vi` = `"Có thể trùng căn " + listing_display_name(căn cũ)`. Hệ thống không có mã số căn kiểu "N12", nên
  "N<số>" trong quyết định hiểu là tên hiển thị của căn cũ (**cần Khanh xác nhận**).
- Có ở: mỗi dòng `GET /api/listings?status=draft` và `GET /api/listing/<id>` (khoá `possible_duplicate`); dòng
  `draft` của `GET /api/canxem` có `old_id` = căn cũ (đã có sẵn khoá này, `review_queue.py:209`).
- Quyết ở Cần xem bằng hành động có sẵn: `draft/update {old_id}` (Cùng căn → gộp vào căn cũ, nháp biến mất),
  `draft/keep` (Căn khác → bỏ nhãn), `draft/delete`. Đăng trong app (`PUT /api/listing/<id>`, `duplicate_action`)
  đi qua luật hỏi trùng sẵn có (`webapp/api.py:775-794`); đăng xong thì bỏ nhãn.
- Giao diện: chip nhãn ở dòng nháp (`webapp/static/v2/pages-listings.js`), một dòng ở chi tiết căn mở mục Cần xem
  tương ứng. Màu chỉ qua token (bộ trạng thái), theo CLAUDE.md repo.
### 2.4 Nhắc nháp 7 ngày
Căn nháp này là nháp thường: `draft_nudges_due` (`review_queue.py:1338`) tính từ `updated_at/created_at` của căn,
tức từ lúc thành nháp (loại a) — nhắc một lần sau ≥ 7 ngày. (Mốc tính là lựa chọn của đặc tả; test a3 chỉ đòi có
nhắc ở +10 ngày 1 giờ.)
### 2.5 Gửi lại đúng bài (Q3)
- `route_intake`: kiểm `find_same_post` cho cả bài dán tay đầy đủ (không chỉ forward) sau cửa sổ 10 phút; với album
  dán tay thì băm ảnh trước khi kiểm (mở rộng điều kiện `should_hash` ở `feat_intake.py:1380-1394` khi chữ bài khớp
  chữ của một căn đã có). Kết quả `same_post` / `same_post_waiting` đi đường REFWD sẵn có (`hold_duplicate_intake`,
  không tạo căn). `find_duplicate_listing` cho bài dán tay giữ như cũ (ngoài phạm vi).
- Áp cho mọi trạng thái căn cũ: nháp có câu hỏi mở, nháp sau hết hạn, đã đăng.
- Bài loại (a) sau hết hạn là nháp D: gửi lại (forward hay dán tay) trỏ về D.
### 2.6 Q4 giữ nguyên (đối chứng).

## 3. Câu chữ (xưng hô: `Pn` = `get_pronoun(uid).capitalize()`, `pn` = `get_pronoun(uid)`)
- Hết hạn, chỉ tin trùng, 1 tin:
  `"{Pn} ơi, tin {tên} chờ trả lời quá 3 ngày, em để vào Nháp rồi ạ. Khi rảnh {pn} mở Cần xem để quyết nhé."`
- n ≥ 2 tin (nêu tối đa 3 tên, theo lượt 0db01692):
  `"{Pn} ơi, {n} tin chờ trả lời quá 3 ngày, em để vào Nháp rồi ạ: {a}; {b}; {c}[; và {k} tin khác]. Khi rảnh {pn} mở Cần xem để quyết nhé."`
- `{tên}` = `review_queue._label(...)` (= `paste_drafts.photo_target_label`: tên hiển thị · giá).
- Có cả ảnh lẻ hết hạn (vẫn bị bỏ, ngoài phạm vi): cùng MỘT tin, câu ảnh lẻ là câu thứ hai theo chữ của lượt 0db01692
  (`"… đã hết hạn, em đã bỏ rồi ạ: …"`), chỉ cho phần ảnh lẻ.
- Nhãn: `"Có thể trùng căn {tên căn cũ}"`.
- Ghép với lượt 0db01692 (đổi chữ ký `expire_due`/`expiry_notice`): ai gộp sau thì chỉnh theo; test không gọi chữ ký.

## 4. Tệp được sửa ở lượt code
`intake/review_queue.py`, `db/listing_dupupdate.py`, `db/paste_drafts.py` (chỉ `route_intake`),
`intake/feat_intake.py` (chỉ `should_hash` của bài dán tay, `DUP_EXPIRED_NOTE` cho ca để vào Nháp),
`bot.py` (chỉ `_expire_duplicate_holds_job`), `webapp/api.py` (`listing_summary`, chi tiết căn),
`webapp/static/v2/pages-listings.js`. Không sửa `tests/acceptance/**`. Không đổi schema nếu `status` giữ TEXT.

## 5. Cổng kiểm
- `python -m pytest tests/acceptance/dupexp/test_dupexp.py -q` xanh (10 test).
- Không đỏ thêm: `tests/acceptance/refwd`, `tests/acceptance/dupupdate`, `tests/acceptance/dupupdate2`,
  `tests/acceptance/intake2`, `tests/test_flows.py`, tầng nhanh; sửa db/ + feat_intake thì thêm
  `python -m pytest tests --ignore=tests/acceptance -n 4`.
- Mỗi đột biến trong MUTATIONS.md làm đỏ đúng test ghi ở đó (R5).
