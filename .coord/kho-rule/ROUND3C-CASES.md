# Lượt 3C: ca thêm, sửa, bỏ (22/11/2026)

Nguồn: câu 54–67, `ROUND3C-OPEN.md` bản `ff479843`. Tiền tố tệp: `tests/acceptance/kho_rule/test_kr_`.

## Thêm: 257 ca

| Tệp | Ca | Đỏ hôm nay | Xanh hôm nay | Ghim |
|---|--:|--:|--:|---|
| `n64_price` | 60 | 60 | 0 | giá nhận, khoá, hạ, nhiều tin một căn, ghi một lần, trong giao dịch, hai bấm, 49 với tin trùng |
| `n64_silence` | 72 | 71 | 1 | không lộ giá xin: /pick, từ chối, xác nhận, API môi giới, tin, tin nhắc, chữ nút, link, callback, mời lại |
| `n65_words` | 51 | 51 | 0 | chữ 65, 62, 57, 38; gửi trễ, gửi lại, mời lại; bot = web; 57 đi cùng 39 |
| `n67_rid` | 21 | 21 | 0 | tin và ảnh RID thật: dòng 5 và 12 của bảng 54, một môi giới có cả 5 và 12 |
| `a66_merge` | 47 | 41 | 6 | gộp 2–3 tin, 1 ảnh chờ chấm, admin chấm được, các chốt, 0 ảnh, nhãn, bắc cầu, bảng giá khu |
| `a66_doors` | 6 | 4 | 2 | /kho, kho bot khách một thẻ; app của môi giới vẫn hai tin |
| **Cộng** | **257** | **248** | **9** | |

Harness mới: `khorule_min_harness.py`.

## Bỏ 2, thay 2 (`ab_price`, trái 66)

| Bỏ | Thay bằng |
|---|---|
| `test_a_same_broker_new_listing_is_its_own_card` | `test_a_same_broker_new_listing_joins_its_card` |
| `test_a_same_broker_incomplete_copy_does_not_ride_on_the_complete_one` | `test_a_same_broker_incomplete_copy_rides_on_the_complete_one` (SUY RA 2 + 66) |

## Sửa tại chỗ: 15 ca

- `ab_price::test_a_same_broker_price_gap_is_not_reported`: một thẻ 6 + 12, vẫn không báo.
- `b54_table::test_b_decision_54_every_broker_is_invited_and_who_asks_the_main_price_or_more_at_it` (12 ca): người rao thấp hơn cũng bị kiểm, `agree_price_vnd` = giá của họ.
- `n_consent::test_n_the_agreement_is_for_this_renter_only`, `n_quote::test_n_decision_22_the_next_renter_gets_the_price_he_saw`: số điện thoại thay bằng số giả `0900000000`.
- Chú thích đầu tệp `b54_table`, `b54_renter`.

## Không sửa, cần biết

- `n_changed::test_n_decision_49_who_reported_it_rented_cannot_take_the_time[deleted]` và
  `n_changed::test_n_decision_49_the_shared_function_refuses[deleted]`: môi giới chỉ có một tin, xoá nó thì bị từ chối.
  Đây đúng là chỗ "gỡ hết tin" đang chờ. Quyết khác 49 thì hai ca này phải sửa.
  Đối chứng cùng bộ: `test_n_control_decision_49_the_other_broker_still_takes_it[deleted]`.

## Không ghim

- Ba chỗ chờ ở spec mục 10; hạ dưới giá khoá rồi nâng lại.
- Chữ dòng căn trong tin nhiều căn của ca 38 và ca không còn ai rao giá xin (giá nhận vẫn ghim).
- Bấm từ màn cũ sau khi tin đại diện của căn bị gỡ: test luôn tải lại màn rồi mới bấm.
- Tin nào làm đại diện căn của một môi giới nhiều tin; buổi xem giữ một hay nhiều `listing_id` cho căn đó.
- Đồng ý cũ còn hay hết khi được mời lại.
- Màn /pick trên trình duyệt: "màn tải lại" mới kiểm ở API (409 rồi GET ra giá mới).
