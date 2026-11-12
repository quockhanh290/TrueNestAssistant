# OFFERDEDUP — trang đề xuất phía khách gộp cùng một căn (vòng 0, Opus, 12/11/2026)

Gốc: main c942794, nhánh `offerdedup`, cây `D:\TrueNest\TrueNestODD`.
Test chấp nhận: `tests/acceptance/offerdedup/` (người code KHÔNG sửa, R21).

## 0. Quyết định đang áp
- Khanh 12/11 (popup, qua phiên môi giới): trang đề xuất của khách gộp cùng một căn do nhiều môi giới đăng, **giống kho**:
  luật F/H `db/same_unit.py` (`same_unit_groups`, dòng 162), mỗi căn hiện một lần, lấy bản của môi giới giá thấp nhất.
- Khanh 5/11 (`project-kho-market-decisions-05-11`): kho một dòng/căn, giá thấp nhất; "Xin xem" ở kho → mọi môi giới có
  căn đó đều nhận; luật cùng căn = luật F, một hàm dùng chung.
- Bot = web (`feedback-bot-web-parity`): luật nằm trong một hàm dùng chung; bot đếm qua cùng hàm.
- photofix2 spec mục "Giao phiên khách thuê" (K1, K2/Q3).

## 1. K1 — kho hiện tại, đo trên ảnh RID thật (đã xác minh bằng test, xanh trên gốc)
Ảnh: lấy từ `scripts/e2e/fixtures/rid_photo_manifest.json` + thư mục `E2E_RID_PHOTOS`; băm bằng hàm sản phẩm
`photos.compute_dhash` (photos.py:66), ghi bằng `db.add_photo_hash` (db/listings.py:777). Bản của môi giới thứ hai là cùng
ảnh nén lại (85% cỡ, JPEG 70) — ảnh gần, không phải bản sao byte. Mỗi ảnh lấy từ một tin RID khác nhau, hai căn khác nhau
cách nhau > 10 bit.
- `renter_stock.stock_units` (renter_stock.py:67-80): gộp bằng `same_unit_groups` (dòng 73), bản hiện = min(giá, id).
  Hai môi giới cùng căn 11,0tr / 10,5tr → 1 dòng 10,5tr. **Xanh.**
- "Xin xem" (`renter_stock.ask`, renter_stock.py:194-232): **gửi tới CẢ HAI môi giới**, mỗi người bản của mình
  (match_responses + renter_shortlist, dòng 211-230). Khớp quyết định 5/11. **Xanh.**
- Ca canh xanh: hai căn khác ảnh không gộp; một môi giới hai tin cùng ảnh vẫn hai dòng (same_unit.py:135); môi giới bị
  phạt 7 ngày (`match._broker_refusal`, renter_stock.py:49) không bao giờ là dòng hiện và không nhận "Xin xem".
- **MỚI, đỏ (strict xfail):** môi giới bị **khoá tài khoản** (`spam_strikes.banned=1`) vẫn hiện ở kho: bản rẻ hơn của họ
  thành dòng hiện (10,5tr thay vì 11,0tr) và họ nhận "Xin xem". Kho chỉ đọc `_broker_refusal` (nợ phí, phạt 7 ngày);
  trang đề xuất thì giấu môi giới bị khoá (renter_offers.py:567 `visible`, db/renter.py:618 `offer_broker`). Hai trang
  dùng hai định nghĩa "bị khoá". Sửa ở lượt này (xem 3.1), vì luật chung phải loại bản của môi giới bị khoá.

## 2. K2 — trang đề xuất hôm nay (đã xác minh bằng test, đỏ trên gốc)
`renter_offers._broker_rows` (renter_offers.py:386-447) lấy mọi `match_responses`, nhóm theo môi giới, không gộp căn.
Mọi đường đọc đều đi qua nó: `offers_page` (538), `offer_stats` (492), `_skip_target` (620), `home_page` (674),
`save_shortlist` (711). Hai môi giới cùng căn → 2 dòng, đếm 2, "mới" 2. Bot: `renter_notify._visible_count`
(renter_notify.py:69) đếm riêng — OFFERNEW2 đang đổi sang `offer_stats`; bot không liệt kê căn đề xuất (chỉ đếm), nên
không có danh sách bot nào phải gộp.

## 3. Đặc tả
### 3.1 Một hàm dùng chung (R24, tầng domain)
Tệp mới `db/unit_pick.py` (không đụng `db/same_unit.py`):
`lowest_price_units(copies, pinned=())` — `copies` = `[(broker_id, listing dict)]`; trả `[{"copies": [...], "rep": (broker_id, listing)}]`.
- Gom bằng `same_unit.same_unit_groups([listing id ...])` (một lần đọc ảnh).
- Bỏ khỏi việc chọn bản hiện mọi bản của môi giới bị khoá (`spam_strikes.banned=1`, đọc như `db.renter.offer_broker`).
  Nhóm chỉ còn bản bị khoá → nhóm không hiện.
- Bản hiện: ưu tiên bản còn sống (status trong `LIVE_STATUSES`) → bản trong `pinned` (D5) → giá thấp nhất → `str(id)` nhỏ
  nhất (giống renter_stock.py:75). Giá None xếp cuối.
- `renter_stock.stock_units` gọi hàm này thay cho dòng 73-76; đầu ra cho mọi ca hiện có phải giữ y hệt (R25), trừ ca
  môi giới bị khoá (K1 mới). `renter_stock.ask` vẫn gửi tới mọi bản trong nhóm **trừ** bản của môi giới bị khoá.

### 3.2 Trang đề xuất
Trong `renter_offers.py` thêm một bước sau `_broker_rows`: lấy mọi bản (môi giới, căn) chưa gạch, gọi
`unit_pick.lowest_price_units`, đánh dấu mỗi home là `hidden_copy` khi không phải bản hiện của nhóm. Mọi đường đọc
(`offers_page`, `offer_stats`, `_skip_target`, `home_page`, `save_shortlist`) bỏ qua `hidden_copy`.
- **D1** Hai môi giới cùng đề xuất một căn → một dòng, bản giá thấp nhất. `summary.homes`, khối môi giới
  (`home_keys`, `count`, `from_price_vnd`, `meta_text`) chỉ tính bản hiện; môi giới chỉ còn bản ẩn thì khối đó không hiện
  (trừ khi đã có lịch/ý muốn liên hệ — giữ khối để không mất trạng thái, xem D5). Bản rẻ đã cho thuê/xoá + bản khác còn
  sống → hiện bản sống, không có dòng "đã cho thuê" thứ hai của cùng căn. Mọi bản đều đã hết → một dòng "đã cho thuê".
- **D2** `offer_stats`: `count` và `new` đếm theo căn đã gộp. Căn là "mới" khi thời điểm **sớm nhất** một bản của căn
  vào trang (`joined_at`) ≥ `seen_at` — khách đã thấy căn rồi thì môi giới khác gửi lại (kể cả rẻ hơn) không tính mới.
  Lý do: "mới" = căn khách chưa thấy; tin đếm của bot (OFFERNEW2) dùng cùng hàm nên tự theo.
- **D3** Bỏ qua: căn bị ẩn khi **bất kỳ** bản nào của nhóm có dòng trong `renter_offer_skips`. Khách bỏ qua bản của MG A
  → bản của MG B cùng căn không hiện, kể cả khi B gửi sau và rẻ hơn. Lý do: cùng một căn. `summary.skipped` đếm theo căn.
  `unskip` trên khoá của căn xoá mọi dòng skip của nhóm.
- **D4** Đánh dấu/"Xin xem"/đặt lịch trên trang đề xuất đi tới **môi giới của bản đang hiện** (giá thấp nhất); MG kia
  không nhận shortlist. Khác kho (kho gửi tất cả) — xem câu hỏi Q2.
- **D5** Bản đã nằm trong shortlist hoặc lịch `booked` của khách được **ghim** làm bản hiện của nhóm (không đổi môi giới
  dưới tay khách khi MG khác gửi rẻ hơn sau). Test: shortlisted_copy_stays_shown.
- **D6** Khoá căn của bản ẩn (link cũ trong tin bot) mở `home_page` của **bản hiện** cùng nhóm; không 404. Test: old_link_to_a_hidden_copy.
- Không đổi khoá căn (`_opaque_code(rid,'home',listing_id)`) của bản hiện; không lộ trường môi giới mới nào.

### 3.3 Thứ tự làm và phối hợp
- Phần code OFFERDEDUP làm **SAU khi OFFERNEW2 (nhánh offernew2) lên main**: OFFERNEW2 đổi `renter_notify.py` sang
  `renter_offers.offer_stats`; khi `offer_stats` đếm theo căn gộp, đếm "mới" của bot tự theo. Lượt này **không** sửa
  `renter_notify.py` và test cb3.
- Không sửa `db/same_unit.py` (phiên môi giới giữ). Không cần sửa nó: `same_unit_groups` đủ dùng.

## 4. Tệp người code được sửa
`db/unit_pick.py` (mới), `renter_offers.py`, `renter_stock.py` (dòng 67-80 + `ask` loại MG bị khoá). Chỉ đọc:
`renter_hub.py` (đọc `offer_stats`/`offers_page`, không cần sửa), `db/same_unit.py`, `renter_notify.py`, `webapp/*`.
R26: chạy `tests/acceptance/{kho,compare,cb3,cb2b,c2,contactlog,offerdedup}` và mọi test nhắc renter_offers/renter_stock.

## 5. Test chấp nhận (gốc c942794: 8 xanh / 12 đỏ strict xfail, đỏ đúng AssertionError)
| Test | Mục | Gốc |
|---|---|---|
| test_kho_real_photos: one_real_home…, xin_xem_reaches_both…, two_different…, one_broker…, cooled_down… | K1 | xanh |
| test_kho_real_photos::test_cheaper_copy_of_a_banned_broker_is_never_the_row | K1 MỚI, 3.1 | đỏ |
| test_offers_dedup: one_home_two_brokers…, broker_blocks…, gone_cheaper_copy… | D1 | đỏ |
| …offers_page_and_the_stock_show_the_same_price | D1 = kho | đỏ |
| …hub_count_and_new_count…, …seen_home_sent_again…not_new | D2 | đỏ |
| …skipping_the_shown_copy…, …skipped_from_one_broker_stays_hidden… | D3 | đỏ |
| …shortlisting_the_home_goes_to_the_lowest_price_broker_only | D4 | đỏ |
| …shortlisted_copy_stays_shown… (Q3), …old_link_to_a_hidden_copy… (D6) | D5, D6 | đỏ |
| edge_two_different_homes…, edge_one_broker…, edge_a_banned_brokers_cheaper_copy… | canh | xanh |
Lệnh: TEMP/TMP/BOT_DB_PATH vào thư mục mới, `python -m pytest tests/acceptance/offerdedup -q -p no:cacheprovider`
(E2E_RID_PHOTOS nếu ảnh không ở `D:\TrueNest\TrueNestAssistant\photos`).

## 6. Đột biến cố định (cổng chạy)
- M1 `unit_pick.lowest_price_units`: chọn giá CAO nhất → đỏ one_home_two_brokers, offers_page_and_the_stock, shortlisting.
- M2 bỏ loại MG bị khoá → đỏ test_cheaper_copy_of_a_banned_broker, edge_a_banned_brokers.
- M3 `offer_stats` đếm theo bản, không theo căn → đỏ hub_count_and_new_count.
- M4 "mới" lấy `joined_at` muộn nhất → đỏ seen_home_sent_again_not_new.
- M5 skip chỉ ẩn đúng bản bị skip → đỏ skipped_from_one_broker_stays_hidden.
- M6 bỏ ưu tiên bản sống → đỏ gone_cheaper_copy.
- M8 bỏ ghim bản đã đánh dấu → đỏ shortlisted_copy_stays_shown.
- M9 home_page trả 404 cho khoá bản ẩn → đỏ old_link_to_a_hidden_copy.
- M7 gộp cả hai tin của cùng một MG → đỏ edge_one_broker (offers) và one_broker_two_listings (kho).

## 7. Không được xảy ra
- Hai căn khác ảnh bị gộp; một môi giới duy nhất thấy trang đổi; bản của MG bị khoá là bản hiện hoặc nhận "Xin xem".
- Đổi khoá căn đang hiện; lộ tên/SĐT/id môi giới bản ẩn; kho đổi kết quả cho ca không có MG bị khoá.

## 8. Đã quyết (Khanh, popup 12/11 — đúng các mặc định)
- Q1 (D3): khách Bỏ qua bản MG A → bản MG B cùng căn cũng ẩn, kể cả B gửi sau và rẻ hơn.
- Q2 (D4): trên trang đề xuất, "Xin xem"/đánh dấu chỉ tới MG đang hiện (giá thấp nhất); kho vẫn gửi mọi MG (5/11).
- Q3 (D5): khách đã đánh dấu/đặt lịch với A → giữ bản A là bản hiện khi B gửi rẻ hơn sau.
  Test: `test_a_shortlisted_copy_stays_shown_when_a_cheaper_copy_arrives`.
- Q4 (D2): MG khác gửi lại căn khách đã xem (kể cả rẻ hơn) không tính "mới".
- Q5 (3.1): sửa luôn MG bị khoá ở kho, cùng định nghĩa với trang đề xuất (`spam_strikes.banned`, db/renter.py:618).
- D6: khoá cũ của bản bị ẩn mở bản đang hiện, không 404. Test: `test_old_link_to_a_hidden_copy_opens_the_shown_copy`.
