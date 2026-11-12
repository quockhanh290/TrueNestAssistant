# TAILFIX — hai việc cuối trước khi đóng băng luồng môi giới (vòng 0, Opus, gốc main 4a24dc0, 11/11/2026)

Nguồn: Khanh 11/11 — đóng băng luồng môi giới sau hai việc này. Phạm vi hẹp: chỉ A và B. Điều gì phát hiện thêm ghi ở
mục "Ngoài phạm vi", không có test.

Test chấp nhận: `tests/acceptance/tailfix/test_tailfix.py` (người code không sửa, R21).

    LISTING_AI=0 python -m pytest tests/acceptance/tailfix -q -n 2

---

## A. Nút "Đánh dấu đã cho thuê" ở kết quả tìm kiếm (`qrented`) phải cho cùng kết quả với nút ở danh sách (`rented`)

### A.1 Đã xác minh trên main 4a24dc0 (đọc code + đo bằng test)

| | Nút ở danh sách căn | Nút ở chi tiết từ kết quả tìm kiếm |
|---|---|---|
| Nút tạo ở | `_detail_content` (danh sách) | `feat_listings.py:192-194` `show_query_detail` |
| Định tuyến | `bot.py:1890` `rented:` | `bot.py:1896` `qrented:` |
| Hàm | `feat_listings.py:529` `mark_rented` | `feat_listings.py:200` `mark_query_rented` |
| Đổi trạng thái | `listing_rules.change_listing_status` | cùng hàm |
| Mời "Ghi deal" (`deals.offer_deal_after_status`) | có, khi đổi thật (`changed`) | **không** |
| Hỏi D7 "có phải khách {tên}?" (`feat_rented_by.ask_after_rented`) | có | **không** |
| Căn của môi giới khác (`not_found`) | "Tin này không còn nữa." | **vẫn nói "Đã đánh dấu cho thuê 🔑 Chúc mừng…"** dù không đổi gì (`mark_query_rented` bỏ qua kết quả) |

Mini app (`webapp/api.py:816` `set_status`) đã trả `offer_deal` + `ask_renter` theo cùng luật — chỉ nút `qrented` lệch.
Gói: `commission` là tính năng gói Free (`db/gate.py:47`) nên mọi môi giới đều được mời Ghi deal.

### A.2 Luật

1. Hai nút gọi **một hàm dùng chung** cho phần "đánh dấu đã thuê + theo sau" (đổi trạng thái, câu báo, nút Ghi deal,
   câu hỏi D7, câu từ chối khi không đổi được). Mỗi nút chỉ khác **nút quay lại** (danh sách → `menu:list:…`, kết quả
   tìm kiếm → trang chính hoặc nơi hợp lý; người code chọn).
2. Mời Ghi deal và hỏi D7 **chỉ khi trạng thái đổi thật** (`changed`), đúng như `mark_rented` hôm nay: căn đã thuê rồi
   bấm lại → không mời lại, không hỏi D7 lại.
3. Căn của môi giới khác / không còn → không đổi gì, trả cùng câu từ chối như nút danh sách; không nói "đã đánh dấu".
4. Không đổi `change_listing_status`, `offer_deal_after_status`, `ask_after_rented` (đường mini app và RENTEDMSG dùng chung).

### A.3 Test (so trực tiếp hai đường, không ghim câu — G10)

| Test | Trên main | Kiểm |
|---|---|---|
| `test_qrented_runs_the_same_follow_up_as_rented` | đỏ | hai căn cùng môi giới, một bấm `rented`, một bấm `qrented`: cùng bộ nút theo sau (trừ nút `menu:`), cùng câu, D7 chạy một lần mỗi căn |
| `test_button_on_the_search_detail_screen_runs_the_follow_up` | đỏ | lối vào thật: `qdetail` → nút duy nhất mang id căn → cùng nút theo sau + D7 |
| `test_second_tap_does_not_repeat_the_invitation` | đỏ | bấm lần 2: không mời lại, D7 chỉ một lần |
| `test_other_brokers_home_is_not_reported_as_marked` | đỏ | căn người khác: `qrented` trả cùng câu với `rented` (câu từ chối) |
| `test_control_other_brokers_home_never_changes` | xanh | căn người khác không đổi, không mời |
| `test_guard_already_rented_home_gets_no_invitation` | xanh | căn đã thuê: không nút `deal:`, không D7 |

---

## A3. Màn chi tiết từ kết quả tìm kiếm (`qdetail`) phải kiểm chủ như màn chi tiết ở danh sách (`detail`)

Nguồn: điều phối 11/11 — lỗi lộ thông tin, tính là lỗi chặn của đợt đóng băng. Test:
`tests/acceptance/tailfix/test_tailfix_owner.py` (người code không sửa, R21).

### A3.1 Đã xác minh trên main 3bb4d1c (đọc code + đo bằng test, bản sạch tách riêng)

- `feat_listings.py:170-175` `show_query_detail` đọc căn bằng `db.get_listing(listing_id)` — **không kiểm chủ, không loại
  căn đã xoá**. Màn chi tiết ở danh sách (`feat_listings.py:471` `show_detail`) dùng `gate.usable_listing(uid, id)`
  (`db/gate.py:386`: đúng chủ và chưa xoá), sai thì trả "Tin này không còn nữa."
- Đo: môi giới A bấm giả `qdetail:<id căn của B>:0`. Bot **hiện cho A** (nguyên văn đo được):
  `🏠 2PN · Zephyr Hidden Tower, 23,4tr/tháng 🟢 mới` / `📐 87.5m² | 🛋️ Full NT | 👀 0 | ✅ đang trống` /
  `📸 1 ảnh | 👀 0 lượt xem` / `📅 Đăng vừa xong` / `Trạng thái: ✅ submitted` / `Diện tích` / `Nội thất`.
  Tức là **lộ**: loại căn + số phòng ngủ, **tên tòa nhà**, **giá**, độ mới, diện tích, nội thất, thú cưng (khi có), lượt
  xem, số ảnh, ngày đăng, trạng thái. Lộ ở mọi trạng thái đo (nháp, thiếu thông tin, đang thương lượng, đã cọc, đã thuê,
  hết hạn) và cả căn đã xoá.
- Theo code (chưa đo riêng): căn **không có tên tòa** thì tên hiển thị là **đường + quận** (`db/listing_rules.py:134`
  `listing_display_name`), nên lộ cả địa chỉ đường (gồm số nhà nếu môi giới ghi trong trường đường).
- **Không lộ** (đo): SĐT chủ nhà / SĐT môi giới (`primary_phone` có trong căn thử, không có trong câu trả lời), mô tả.
- Màn này dựng **một nút mang id**: `qrented:<id>` — bấm thì vẫn bị chặn ở máy chủ (`change_listing_status` →
  `usable_listing`, đã có test ở `test_tailfix.py`), nhưng câu trả lời hiện nay nói "đã đánh dấu" (việc A). Ngoài nút đó
  chỉ có `menu:back`. **Không có callback `qedit`** hay nút nào khác dựng từ `show_query_detail` (tìm `callback_data=f"q`
  trong `feat_listings.py`: chỉ `qdetail` ở dòng 164 và `qrented` ở dòng 195).
- Điều kiện khai thác: người bấm giả phải biết id căn (`tg:` + 12 ký tự hex). Chưa ai kiểm id có lộ qua đường nào khác
  (tin chia sẻ, link mini app…) — thiếu bằng chứng, không suy ra "khó khai thác".

### A3.2 Luật

1. `show_query_detail` đọc căn qua **cùng cổng** với `show_detail` (`gate.usable_listing(q.from_user.id, id)`); không có
   căn thì trả **cùng câu từ chối và cùng bàn phím** như `show_detail`.
2. Căn của chính môi giới (chưa xoá) mở như hôm nay, vẫn có nút đánh dấu đã thuê (việc A quyết phần theo sau).
3. Không đổi `usable_listing`, `show_detail`.

### A3.3 Test (so với đường `detail`, không ghim câu — G10)

| Test | Trên main | Kiểm |
|---|---|---|
| `test_query_detail_refuses_like_the_list_detail` | đỏ | căn người khác: `qdetail` trả cùng câu với `detail` |
| `test_no_field_of_the_other_home_reaches_the_reply` | đỏ | tên tòa, diện tích, giá của căn người khác không có trong câu trả lời |
| `test_no_button_carries_the_other_home_id` | đỏ | không nút nào mang id căn người khác |
| `test_other_home_stays_hidden_in_every_state` | đỏ (6 subtest) | nháp, thiếu thông tin, thương lượng, đã cọc, đã thuê, hết hạn: cùng câu với `detail` |
| `test_deleted_own_home_is_refused_like_the_list_detail` | đỏ | căn mình đã xoá: cùng câu với `detail` |
| `test_guard_own_home_detail_still_shows_and_offers_the_mark` | xanh | căn mình: hiện tên, có nút mang id |
| `test_guard_own_home_mark_from_query_detail_still_works` | xanh | căn mình: nút trên màn đánh dấu được đã thuê |

Số đo trên main 3bb4d1c (bản sạch tách riêng, vì cây TAIL đang có code dở của Sonnet):
`LISTING_AI=0 python -m pytest tests/acceptance/tailfix/test_tailfix_owner.py -q` → **5 test đỏ, 2 test xanh**. Pytest in "10 failed, 3 passed" vì đếm riêng 6 subtest đỏ và tính test cha của
subtest là passed. Mọi đỏ là AssertionError đúng chỗ, không lỗi import.

---

## B. "Căn Monarchy tầng 12 của mình cho thuê rồi nhé" đọc thành giá 12 triệu

### B.1 Nguyên nhân (đọc code + đo) — **không phải luật về tầng**

`parser.py:306-307`, trong `_parse_price` (bộ đọc giá của `parse_listing`):

    unit_re = (r"(\d+(?:[.,]\d+)?)[ \t]*"
               r"(tỷ|ty|" + _MILLION_UNIT_WORDS + r"|cu|tr(?![^\W\d_])|m\b)" ...

`_MILLION_UNIT_WORDS = "triệu|trieu|trieuj|million|mil|củ"` (`parser.py:2181`). Chỉ `tr` và `m` có chặn chữ cái theo
sau; `củ`, `cu`, `mil`, `ty`, `tỷ`, `triệu`… thì không. Nên "12 **củ**a" → "12 củ" = 12 triệu; "12 **cu**a", "12
**cu**ối", "3 **mil**es" cũng vậy. Đo trên main:

| Câu | price_vnd |
|---|---|
| Căn Monarchy tầng 12 cho thuê rồi nhé (bỏ chữ "của") | None |
| Căn Monarchy tầng 12 **của** mình cho thuê rồi nhé | 12 000 000 |
| Cho thuê căn hộ 2PN, 12 **của** chủ nhà gửi (không có tầng) | 12 000 000 |
| Cho thuê căn hộ tầng 12 **cuối** hành lang | 12 000 000 |
| Cho thuê căn 2PN tầng 7, 3 **miles** from beach | 3 000 000 |

Tức là chữ "tầng" không gây lỗi; chữ đứng **sau** số mới gây. Một luật "số sau tầng/lầu/tòa không thành giá" sẽ vá
triệu chứng và để lọt "12 của chủ nhà". Chú thích ở `parser.py:2180` ("củ chỉ là đơn vị khi có dấu; không dấu chỉ tính
'N cu/thang'") cho thấy ý định thiết kế đúng là đơn vị phải đứng riêng — `unit_re` lệch ý định đó (tàn dư cách viết).

### B.2 Luật (đã chốt sau khi đo B.3)

Trong `unit_re`, ngay trước nhóm đơn vị thêm một chặn nhìn trước: **không nhận đơn vị khi chữ sau số là `củ`/`cu` dính
tiếp một chữ cái** ("của", "cua", "cuối", "cuoi"…) **hoặc là chữ `mile`/`miles`**. Mọi thứ khác giữ nguyên, kể cả các
cách viết sai của million ("15 mill", "9milion", "7 mili" — là giá thật, xem B.3). Dòng đề xuất cho `parser.py:307`:

    r"(?!(?:củ|cu)[^\W\d_]|miles?(?![^\W\d_]))(tỷ|ty|" + _MILLION_UNIT_WORDS + r"|cu|tr(?![^\W\d_])|m\b)"

Không đổi gì khác trong bộ đọc giá, không thêm luật về tầng. `parser.py` là tệp chung: điều phối kiểm MULTICITY2 có đang
sửa `parser.py` không trước khi giao (RENTEDMSG 1.4 ghi "MULTICITY2 sắp giữ").

### B.3 Đo trên bộ tin thật trước khi chốt

Cách đo: `.coord/tailfix/measure_b.py` — chạy `parser._parse_listing_uncached` bản main 4a24dc0 và bản thay đúng dòng
`unit_re` (nạp nguồn đã thay vào module riêng, không sửa tệp) trên **8.106 tin**: 8.076 tin Nhà Tốt
(`C:\tmp\geo\audit\posts.json`, bộ đã dùng ở GEOSEG/GEOLITE) + 30 tin `.coord/fwdfix/sim/corpus.json`; đếm tin đổi
`price_vnd`. 1 tin làm parser **văng lỗi** ở cả hai bản (không tính, xem Ngoài phạm vi).

    python .coord/tailfix/measure_b.py <cây> <đầu ra.json> C:/tmp/geo/audit/posts.json .coord/fwdfix/sim/corpus.json

| Luật thử | Tin đổi giá | Đúng chiều | Sai chiều |
|---|---|---|---|
| Lần 1: mọi đơn vị chữ (kể cả `mil`, `triệu`, `tỷ`) cấm chữ cái theo sau | 5 / 8.106 | 2 | **3**: "15 mill/month" 15tr → trống; "Price: 9milion" 9tr → trống; "tầng 3 giá 7 mili … tầng cao giá 11tr5" 7tr → 11,5tr |
| **Lần 2 (chốt, B.2)**: chỉ `củ`/`cu` + chữ cái, và `mile(s)` | **2 / 8.106** | **2** | **0** |

Hai tin đổi ở luật chốt, cả hai giá cũ đến từ số đứng trước "của/cuối":
1. "Căn hộ nằm tại **tầng 2 của** biệt thự … 💰 16.000.000đ/tháng": 2 000 000 → **16 000 000** (đúng giá của bài).
2. "Cho thuê nhà nguyên căn 140 **m2 cuối** đường Tôn Đản": 2 000 000 (đọc "2 cu") → **trống** (bài không ghi giá).

Cả ba ca sai chiều của lần 1 đã thành test canh (`KEEP`), hai ca đúng chiều thành test đỏ.

### B.4 Golden MULTICITY1

`tests/acceptance/multicity1/golden_multicity1.json` chỉ ghim bộ đọc khu vực (`guess_area`, `guess_client_area`,
`find_street_in_text`, `find_ward`, `areas_match`) và danh mục — **không** ghim `price_vnd` (đọc `golden_common.py`).
Test duy nhất của MULTICITY1 gọi `parse_listing` (`test_city_is_a_row_value_never_a_parsed_field`) dùng câu "giá 10
triệu/tháng" và chỉ kiểm quận/thành phố. Luật B.2 không đổi golden. Người code vẫn chạy `tests/acceptance/multicity1`
và `tests/acceptance/pricefix` trước khi nộp (R26).

### B.5 Test

| Test | Trên main | Kiểm |
|---|---|---|
| `test_number_before_a_word_starting_with_a_unit_is_not_a_price` | đỏ | 10 câu: số trước "của/cua/cuối/cuoi/miles" (sau tầng, lầu, tòa, block, căn số, và một câu không có tầng) không thành N triệu |
| `test_owner_sentence_has_no_price` | đỏ | câu của Khanh không có giá |
| `test_real_post_floor_number_does_not_hide_the_real_price` | đỏ | tin thật "tầng 2 của … 16.000.000đ/tháng" → 16tr |
| `test_real_post_area_before_cuoi_is_not_a_price` | đỏ | tin thật "140 m2 cuối đường" không thành 2tr |
| `test_guard_real_prices_next_to_a_floor_stay` | xanh | 14 câu giá thật giữ nguyên (gồm 3 tin thật "15 mill", "9milion", "7 mili"): "tầng 12, 12tr/tháng" → 12tr; "tầng 5 giá 8 triệu" → 8tr; "12tr tầng 3" → 12tr; "giá 12 củ", "12 củ/tháng", "9 củ.", "12 cu/thang", "Price: 9 mil", "7 million/month", "tầng 12 của chủ nhà, giá 14tr" → 14tr |

---

## Số đo trên main 4a24dc0

`LISTING_AI=0 python -m pytest tests/acceptance/tailfix -q`: **8 đỏ, 3 xanh** (+4 subtest xanh). Cả 8 đỏ là
AssertionError đúng chỗ (A: thiếu nút theo sau / câu "đã đánh dấu" cho căn người khác; B: giá 12 000 000 / 2 000 000),
không có lỗi import. Đã thử luật B.2 trên các câu của test B (nạp nguồn thay dòng, ngoài pytest, chỉ import `parser`):
cả 4 test B xanh.

## Ngoài phạm vi (ghi lại, không test, không làm ở lượt này)

1. **Parser văng lỗi** trên 1/8.076 tin Nhà Tốt: "Dt 45...m2" → `parser.py:516` `parse_area` → `_parse_number("45...")`
   `ValueError`. Môi giới dán bài có "45...m2" thì bộ đọc luật gãy (chưa đo đường bot xử lý lỗi này ra sao).
2. ~~Chi tiết từ kết quả tìm kiếm không kiểm chủ~~ → đưa vào phạm vi thành **mục A3** (điều phối 11/11: lỗi lộ
   thông tin, chặn đóng băng).
3. **Tầng không đọc được** ở "lầu 12" và "tang 12" không dấu (`floor_number` trống) — đo ở B.1, không ảnh hưởng giá.
4. Nút `qrented` vẫn đổi được căn đang `negotiating`/`deposited` khi bấm giả (nút chỉ ẩn ở màn), giống nút `rented` —
   cùng một hàm `change_listing_status`, không lệch giữa hai nút nên không làm ở đây.
