# Lượt 3D: ca thêm, sửa, bỏ (22/11/2026)

Nguồn: câu 49, 54, 64, 66–68, 71–74, `ROUND3D-BRIEF.md` và năm lần sửa đề của điều phối. Tiền tố tệp: `tests/acceptance/kho_rule/test_kr_`.

## Số đo (bản sạch HEAD `7459bf0c`, cả thư mục)

| Phép cộng với 3C | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| Nền 3C | 1.003 | 823 | 180 |
| Bỏ, đổi tên | -6 | -6 | 0 |
| Thêm (600 ở chín tệp mới, 7 ở tệp cũ) | +607 | +347 | +260 |
| Đổi kỳ vọng theo 68 | 0 | -2 | +2 |
| **Nay** | **1.604** | **1.162** | **442** |

0 lỗi. Hai ca đổi màu: `test_i_rule_home_across_two_cells_counts_once`, `test_i_human_labels_bridge_a_middle_that_is_filtered_out[None]`.

| Tệp mới | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| `a72_bedrooms` | 80 | 42 | 38 |
| `a73_copies` | 56 | 46 | 10 |
| `a73_doors` | 15 | 10 | 5 |
| `a74_ask` | 6 | 6 | 0 |
| `a74_bedrooms` | 211 | 19 | 192 |
| `b68_doors` | 18 | 18 | 0 |
| `b68_rules` | 146 | 138 | 8 |
| `n64_gone` | 65 | 63 | 2 |
| `refwd_control` | 3 | 0 | 3 |

Sau lượt đo: thêm chữ CONTROL vào docstring của 16 hàm xanh hôm nay ở `a72_bedrooms`, `a73_copies`, `a74_bedrooms`, `b68_rules`,
`i_market` (script so cây cú pháp: chỉ docstring đổi). Chạy lại năm tệp: 519 ca = 258 đỏ + 261 xanh, bằng tổng trước khi thêm chữ.
Chưa so từng ca, chưa chạy lại cả thư mục.

Ca bỏ: 6. Ca chờ câu 11 ô: 14 (13 đỏ, 1 xanh hôm nay). Fixture đổi theo lần sửa 3–4: 3.

Chưa chứng minh xanh được: 74 ca cũ trong 23 tệp chạy trên bản tham chiếu tạm (phần bản đó không dựng: `efh` ngày và gộp danh sách,
`k_read` tuổi và admin, `o_conflict` 45/46, `n_changed` chữ 26–44, `i_renter` đề xuất, `j` ghim, xoá ô, nhắc của `c`), gồm
`test_i_decision_17_such_a_twin_counts_once_at_the_lower_price`, `test_i_decision_17_the_market_counts_what_the_kho_does_not_show`
(mỗi hàm một tham số, đỏ ở khẳng định fixture trên bản đó).

## Phiên chính soát sau khi agent nộp

- Chạy lại cả thư mục trên bản sạch HEAD `7459bf0c`: khớp bảng trên. Spec mục 6 và 12 đã ghi.
- `test_a73_rid_one_card_on_the_kho` (5 ca), `test_n64_gone_one_home_of_two_is_still_in_the_invitation` (1 ca): đỏ do thiếu luật (hơn một thẻ; dòng căn của /pick trên HEAD chưa có `listing_id`), đổi sang đỏ bằng assert.
- TypeError thiếu `agreed_prices`: thiếu tham số của hợp đồng 4.5, giữ.
- **Chưa phá riêng:** hold đóng theo trạng thái còn sống. Các số phá có chủ đích là của agent, phiên chính chưa chạy lại.

## Tệp mới

| Tệp | Ghim |
|---|---|
| `a74_bedrooms` | bản trống số phòng không làm cầu (ảnh, nhãn, link cũ), không góp giá, ảnh, điểm nổi bật, giá khu, không vào hàng chấm; studio ghi 0 là có; bản Đã thuê trống phòng vẫn gây tranh chấp; bot hỏi trùng không đổi |
| `a74_ask` | bản trống phòng không được hỏi Xin xem, không là giá thấp nhất của môi giới |
| `a72_bedrooms` | hai bên ghi phòng khác nhau: không cạnh, không hàng chấm; studio là 0 khi so; nhãn Cùng căn thắng; cạnh bị nhãn Khác căn chặn thì vào hàng `conflict` |
| `a73_copies`, `a73_doors` | 2–6 bản cùng môi giới một thẻ, một giá khu; các chốt còn giữ; điểm là chiều thấp hơn; đúng 1 ảnh theo chốt đếm cũ; tin và ảnh RID thật |
| `b68_rules`, `b68_doors` | mỗi tin so với m của khu nó; nhãn theo mức; neo; hoán vị; /kho, kho bot khách, giá xin; tin RID thật |
| `n64_gone` | gỡ hết hoặc bị xoá số phòng sau khi được hỏi vẫn nhận ở giá khoá; màn cũ (i); mời lại (k); 49 |
| `refwd_control` | ba đối chứng gửi lại sau khi sửa số phòng, xanh trước và sau |

Thêm trong tệp cũ:

- `o_conflict`: `test_o_a_hold_survives_what_the_broker_really_can_edit_away` (một ca, đi bằng hàm sửa và xoá ảnh thật; chỗ đi tắt: ảnh trả lại bằng mã tệp Telegram giả, không tải).
- `n_changed`: `test_n_decision_64_who_only_removed_takes_at_the_locked_price`.
- `n64_price`: `test_n64_lowered_then_raised_again_is_the_locked_price`.

## Bỏ hoặc đổi tên (đúng tên hàm cũ)

| Tên cũ | Vì sao | Thay bằng |
|---|---|---|
| `test_i_same_label_across_two_cells_counts_once_in_the_card_cell` | 68: mỗi khu tính riêng | `test_i_same_label_across_two_cells_counts_once_in_each_cell` |
| `test_i_incomplete_main_without_a_district_counts_in_the_filled_cell` | 68: tin không ghi quận không ở khu nào | `test_i_a_listing_without_a_district_is_in_no_cell` |
| `test_i_grouping_a_filtered_set_still_follows_the_labels` | lần sửa 4: `same_unit` chỉ nối trong id được đưa vào | ba ca cửa kho ở bảng dưới |
| `test_a66_a_photo_of_quite_other_homes_is_no_evidence` | 73: bỏ chốt đếm khi chung từ 2 ảnh | `test_a73_photos_of_quite_other_homes_still_join_the_two_alike` |
| `test_n_decision_49_who_reported_it_rented_cannot_take_the_time` (chỉ ca `[deleted]`) | 64: chỉ gỡ thì vẫn nhận | `test_n_decision_64_who_only_removed_takes_at_the_locked_price` |
| `test_n_decision_49_the_shared_function_refuses` (chỉ ca `[deleted]`) | như trên | như trên |

## Ca cửa kho phủ a–b–c có nhãn mà b bị lọc

Đã chạy trên bản tham chiếu tạm, tắt việc đọc nhãn: mọi ca dưới đây chuyển từ xanh sang đỏ, tức chỉ nối bằng nhãn.

| Ca | Đỏ khi tắt nhãn |
|---|--:|
| `test_kr_k_read.py::test_k_a_label_bridges_through_a_rented_middle` | 1/1 |
| `test_kr_i_market.py::test_i_human_labels_bridge_a_middle_that_is_filtered_out` (gồm rented, draft, banned, hidden) | 6/6 |
| `test_kr_i_renter.py::test_i_stock_labels_bridge_a_filtered_middle` | 2/2 |

## Fixture đã đổi

Ba ca của lần sửa 3–4, nay có khẳng định "tự nó không khớp yêu cầu" và "hai bản vẫn một căn":

| Ca | Ô thay cho số phòng trống |
|---|---|
| `test_kr_i_renter.py::test_i_three_places_one_home_one_price[cheap_fails_the_filter]` | tin cấm thú cưng, khách có thú cưng. Không đổi quận hay loại nhà: theo 68 sẽ tách khu, mất ý "một giá ở ba chỗ" |
| `test_kr_j_renter.py::test_j_ask_reaches_a_main_copy_that_fails_the_filter` | quận Sơn Trà, bỏ phường (phường Hải Châu còn ghi thì bộ lọc vẫn khớp) |
| `test_kr_n_consent.py::test_n_a_dearer_copy_that_does_not_match_by_itself_is_asked[fails_the_filter]` | như trên |

Đổi nhỏ khác:

- `test_kr_efh_card.py`: chuỗi dạng số điện thoại thành `0900000000`.
- `test_kr_a66_merge.py::test_a66_a_guard_keeps_two_cards` `[bedrooms]`: hai tin khác chữ, vì lượt kho không đụng bước so chữ.
- `test_kr_i_market.py::test_i_market_route_agrees_with_the_kho`: dồn về một khu.

## Sửa kỳ vọng

- `i_market`, mỗi khu lấy giá thấp nhất của tin ghi khu đó: `test_i_rule_home_across_two_cells_counts_once`, `test_i_human_labels_bridge_a_middle_that_is_filtered_out`, `test_i_rule_bridge_through_another_cell_counts_once`.
- `n_changed`: hai ca 49 chỉ còn `rented`, `rented_then_deleted`.
- `test_kr_o_conflict.py::test_o_a_hold_survives_a_drop_under_the_gate`: giữ; `[incomplete]` có chú thích là phòng thủ, không phải đường môi giới bấm được.

## Theo 75 (cổng 12 ô và trên 65 điểm trên thẻ đã gộp; Khanh 23/11)

Mười bốn ca trước đây chờ câu 11 ô. Màu là trên bản sạch HEAD `2c6618cc`.

| Ca | Theo 75 | Vì sao |
|---|---|---|
| `c_incomplete::test_c_age_asks_reminds_and_hides_the_incomplete_copy` | giữ | 75: kho_age đọc tập ứng viên, bản thiếu ô khác vẫn được hỏi, nhắc, ẩn |
| `c_incomplete::test_c_age_dashboard_counts_the_incomplete_copy` | giữ | thẻ A đủ + B thiếu nội thất qua cổng; bảng tuổi đếm bản thiếu |
| `c_incomplete::test_c_age_asks_an_incomplete_home_that_cannot_be_on_the_kho` | sửa fixture | cũ: A thiếu nội thất + B điểm thấp, gộp lại ĐỦ nên căn lên được, tên ca nói sai. Nay B thiếu cả nội thất, thêm khẳng định thẻ không lên |
| `c_incomplete::test_c_a_hidden_incomplete_copy_is_not_washed_fresh_when_the_home_leaves_and_returns` | giữ | bản thiếu được hỏi và ẩn theo tuổi, đúng 75 |
| `o_conflict::test_o_the_conflict_does_not_wait_for_the_gate[incomplete]` | giữ | lúc kiểm, bản Đã thuê đã rời; thẻ chỉ còn một bản thiếu nên không qua cổng, tranh chấp vẫn xét |
| `o_conflict::test_o_the_conflict_does_not_wait_for_the_gate[low_score]` | giữ | như trên, thẻ một bản ≤65 |
| `k_read::test_k_every_live_listing_is_asked[incomplete]` | giữ | một tin lẻ thiếu ô: không lên kho, vẫn được hỏi |
| `k_read::test_k_every_live_listing_is_asked[low_score]` | giữ | như trên, điểm thấp |
| `k_read::test_k_a_confirmation_closes_the_old_question_at_once[True]` | giữ | tin lẻ thiếu ô: xác nhận đóng câu hỏi, không lên kho |
| `c_incomplete::test_c_two_complete_copies_join_through_an_incomplete_middle` | giữ | 75: bản giữa có số phòng thiếu ô khác là cầu và góp giá chính |
| `i_market::test_i_human_labels_bridge_a_middle_that_is_filtered_out[incomplete]` | giữ | như trên, qua nhãn |
| `i_market::test_i_different_label_survives_a_bridge[True]` | giữ | nhãn Khác căn vẫn tách khi bản giữa thiếu ô |
| `k_read::test_k_the_grouping_comes_before_the_filter[incomplete_and_old]` | giữ | bản giữa ẩn vì tuổi: không là ứng viên, vẫn là cầu |
| `efh_card::test_e_public_api_never_tells_who_asks_the_other_prices` | giữ | bản giữa thiếu nội thất là giá chính của thẻ đủ ô |

Không ca nào bỏ. Nhóm khác (`ab_price`, `a66_merge`, `b54_rules`, `d_label`, `efh_card`, `i_renter`, `j_links`, `j_renter`,
`mock_fields`, `n_consent`, `one_gate`, `photos`, `schema`, `updated`) đều có một bản đủ ô trong căn, nên thẻ gộp đủ: đúng 75, để nguyên.

Ca cũ trái 75, đã sửa (`test_kr_c_incomplete.py`):

- `test_c_no_complete_copy_means_not_on_the_kho` bỏ, thay bằng `test_c_a_card_still_missing_a_field_after_merging_is_not_on_the_kho`:
  ca cũ cho A thiếu nội thất, B điểm thấp và đòi không lên kho, trong khi gộp lại đủ ô. Nay cả hai thiếu nội thất (thẻ vẫn thiếu).
- `test_c_quality_exactly_65_still_rides_on_a_complete_copy`: giả lập điểm theo id của bản rẻ sẽ chấm luôn thẻ (thẻ có thể mang
  id bản chính). Nay chỉ chấm 65 cho chính bản đó (đếm ảnh của một bản), thẻ 90.
- Docstring đầu tệp theo 75.

Theo 76 (`test_kr_i_market.py`): `test_i_human_labels_bridge_a_middle_that_is_filtered_out[banned]` bỏ dòng `return` đang chờ.
Kỳ vọng nay: bản bị cấm ở Sơn Trà không góp giá, ô Sơn Trà không có; a và c vẫn một căn.

Chưa rõ trong đặc tả, KHÔNG sửa ca nào theo hướng nào (chờ điều phối):

- Ô khoá (`LOCKED_FIELDS`: ngày vào ở, số điện thoại) không lấy chéo (2.F). Nếu "thẻ gộp" dùng đúng phép hợp của builder thì bản
  chính trống ngày vào ở làm thẻ thiếu ô và căn không lên. Ba ca cũ đang đòi căn vẫn lên:
  `c_incomplete::test_c_incomplete_cheaper_copy_is_the_price_and_the_contact[no_date]`, `[no_phone]`,
  `efh_card::test_f_locked_date_is_not_taken_from_another_copy`. Ca mới không đặt bản chính trống ô khoá.
- Số điện thoại không nằm trong `KHO_FIELDS` của builder: không rõ thẻ lấy số của bản nào để kiểm cổng.
- 76 nói "bảng giá khu"; `get_market_insight` (dòng thị trường của trang chia sẻ, chi tiết /kho) cũng đếm tin bị cấm. Ca mới chỉ ghim
  `market_table` và nhãn "giá có thể sai", không ghim `get_market_insight`.

## Tệp mới lượt 75, 76

| Tệp | Ca | Đỏ trên HEAD | Xanh (đối chứng) | Ghim |
|---|--:|--:|--:|---|
| `a75_card_gate` | 30 | 25 | 5 | ví dụ của Khanh (hai giá 5 và 7, giá chính theo 54, mã start của hai bản); hai bản mỗi bản thiếu một ô khác nhau thì lên (3 cặp ô); ba bản không bản nào đủ; thẻ vẫn thiếu ô thì không lên (đối chứng); điểm thẻ 65 hay 40 thì không lên dù từng bản 90, thẻ 66 thì lên dù từng bản 60; bản rời làm thẻ thiếu ô thì cả căn rời (5 cách), rời mà thẻ còn đủ thì căn ở lại; bản trống số phòng không góp, không làm cầu (đối chứng 74); bản giữa thiếu cọc là cầu; kho_age hỏi bản thiếu cọc khi thẻ qua hay không qua cổng; hai cửa /kho và kho bot khách cùng thẻ; khách Xin xem ở giá chính, hai môi giới được hỏi |
| `b76_banned_market` | 8 | 5 | 3 | tin bị cấm không vào trung vị ô; nhãn "giá có thể sai" của tin khác như khi không có tin bị cấm; tin bị cấm vẫn nối hai bản (ảnh, nhãn) mà không góp giá; tin bị cấm một mình không tạo ô; đối chứng: môi giới không bị cấm vẫn tính; /kho nối qua bản bị cấm |

Ca xanh trên HEAD là đối chứng có chủ ý: thẻ vẫn thiếu ô (3 ca, HEAD cũng không có bản nào đủ), bản trống số phòng (2 ca, 74 đã đúng
trên HEAD), môi giới không bị cấm vẫn tính (1), /kho nối qua bản bị cấm (2, `unit_pick` đã bỏ bản bị khoá sau khi gom).
`test_a75_both_doors_show_the_same_card[both_miss_the_deposit]` đỏ trên HEAD vì luật K (kho bot khách còn hiện tin dưới cổng), không vì 75.
Cách chấm điểm thẻ trong ca giả lập: đếm ảnh, một bản có `PHOTOS_EACH` ảnh, thẻ hai bản có nhiều hơn (đúng mặc định "ảnh khác nhau của thẻ").

Số đo cả thư mục, bản sạch HEAD `2c6618cc` + test lượt này (so với 1.658 = 1.212 đỏ + 446 xanh):
**1.696 = 1.243 đỏ + 453 xanh**, 0 lỗi ngoài assert. Thêm 39 (38 ca mới: 30 đỏ + 8 xanh; 1 ca đổi tên, xanh), bỏ 1 (ca đổi tên, xanh).
Đổi màu đúng 1 ca, là ca đã sửa: `i_market::...filtered_out[banned]` xanh → đỏ (HEAD còn tính giá tin bị cấm ở ô Sơn Trà).

## Không ghim

- 11 ô còn lại, gồm "không có m vì thiếu ô" của 68.
- Bước so chữ, `_strict_fields_match`, trang đề xuất theo 74.
- Câu 70, late fusion và `offer_pairs`, chữ A2b, giao diện /pick, bản dịch.
- Buổi xem ghi gì cho tin đã gỡ: chỉ ghim nhận được, không lỗi, giá khoá.

## Bổ sung câu r sau khi nộp

`n64_gone` thêm 54 ca `test_n64_book_*` (50 đỏ + 4 đối chứng xanh), thành 119. Cả thư mục: **1.658 = 1.212 đỏ + 446 xanh**.

- Lịch lưu đúng id đã nhận, hai tin trước giờ xem, nút căn của khách khi môi giới huỷ.
- id đã gỡ ngoài lời mời, qua `listing_ids` và qua khoá `agreed_prices`: từ chối, không ghi.
- Đối chứng: `schedule_viewing` mặc định, đặt lịch mới và từ chối vẫn chặn tin đã gỡ.

## Câu s, t của điều phối (23/11)

- s: `test_kr_efh_card.py::test_f_locked_date_is_not_taken_from_another_copy` đổi thành `test_f_an_empty_date_of_the_main_copy_is_taken_from_another_copy` (bản chính trống ngày thì lấy ngày của bản khác; số điện thoại vẫn không lấy). Đỏ trên HEAD (cũ cũng đỏ). Dấu nguồn không ghim ở đây: thẻ công khai không có `marks`. `[no_date]`, `[no_phone]` giữ nguyên.
- t: `b76_banned_market` thêm 2 ca dòng thị trường `get_market_insight`: không đếm tin bị cấm (đỏ, HEAD đếm 11 căn), đối chứng không bị cấm vẫn đếm (xanh). Cả tệp: 10 = 6 đỏ + 4 xanh.
- Cả thư mục: **1.698 = 1.244 đỏ + 454 xanh** (tính từ lần chạy đủ 1.696 + hai ca mới chạy riêng; chưa chạy lại cả thư mục).
