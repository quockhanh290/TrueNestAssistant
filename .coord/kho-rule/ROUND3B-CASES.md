# Lượt 3B: soát 214 ca từng chờ giá chính

Thay cho `PRICE-HOLD.md` (còn trong lịch sử ở `5aee5fe0`).

**Kết quả: giữ 214, sửa kỳ vọng 0, bỏ 0.** Mọi ca trở lại cổng.

Căn cứ:
- Đọc: các thế giới của 214 ca không có 5 căn để so cho căn đang xét, nên 54 cho đúng giá thấp nhất mà ca đang chờ.
- Đo: chạy 214 ca trên bản tham chiếu tạm của 54, rồi chạy lại khi ép luật chọn về luôn thấp nhất. Hai lần cùng tập ca đỏ
  (61 đỏ, 153 xanh), tức không ca nào đổi kết quả theo luật chọn. Ở 61 ca đỏ, khẳng định đầu có thể che khẳng định sau.
- Dò: gắn phép dò vào hàm trung vị khi chạy 214 ca. 0 ca có căn nhiều giá mà đủ căn để so. Đối chứng của phép dò ghi nhận đúng ca bốn/năm căn.
- 55–57: đọc các hàm có giá mời, không thấy ca nào trái (`ROUND3C-TODO.md`). Chưa chạy trên bản tham chiếu có 55.

Cột **tham chiếu 54**: `xanh` = đã chứng minh xanh được; `chưa` = đỏ trên bản tham chiếu tối thiểu (bản này chỉ dựng luật 54),
**chưa chứng minh xanh được**, không có nghĩa là ca sai.

| Nhóm | Ca | Giữ | Xanh trên tham chiếu 54 | Chưa chứng minh |
|---|--:|--:|--:|--:|
| ab_price | 12 | 12 | 6 | 6 |
| c_incomplete | 9 | 9 | 9 | 0 |
| efh_card | 23 | 23 | 19 | 4 |
| g_sources | 5 | 5 | 0 | 5 |
| j_links | 8 | 8 | 5 | 3 |
| mock_fields | 1 | 1 | 1 | 0 |
| photos | 9 | 9 | 5 | 4 |
| schema | 9 | 9 | 5 | 4 |
| updated | 2 | 2 | 0 | 2 |
| i_market | 15 | 15 | 3 | 12 |
| i_renter | 11 | 11 | 7 | 4 |
| j_renter | 4 | 4 | 3 | 1 |
| one_gate | 4 | 4 | 4 | 0 |
| n_consent | 40 | 40 | 34 | 6 |
| n_quote | 41 | 41 | 39 | 2 |
| n_message | 12 | 12 | 10 | 2 |
| n_pick | 9 | 9 | 3 | 6 |
| **Cộng** | **214** | **214** | **153** | **61** |

## ab_price: 12 ca

Lý do giữ: không có 5 căn để so, nên giá chính là giá thấp nhất (54 bước 1).

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_b_one_card_at_the_lowest_price[prices0]` | giữ | xanh | xanh |
| `test_b_one_card_at_the_lowest_price[prices1]` | giữ | xanh | xanh |
| `test_b_one_card_at_the_lowest_price[prices2]` | giữ | xanh | xanh |
| `test_b_a_lower_price_takes_the_card_at_once` | giữ | xanh | xanh |
| `test_b_pair_screen_refuses_a_hand_picked_copy` | giữ | đỏ | chưa |
| `test_b_preview_and_publish_refuse_a_hand_picked_copy[/api/admin/khoreview/preview]` | giữ | đỏ | chưa |
| `test_b_preview_and_publish_refuse_a_hand_picked_copy[/api/admin/khoreview/publish]` | giữ | đỏ | chưa |
| `test_b_publish_without_a_pick_shows_the_lowest_price` | giữ | xanh | xanh |
| `test_b_an_old_shown_flag_in_the_database_is_ignored` | giữ | đỏ | chưa |
| `test_b_publishing_a_dearer_pair_never_hides_a_cheaper_third_copy` | giữ | xanh | xanh |
| `test_b_the_rules_do_not_depend_on_who_recognised_the_home[rule]` | giữ | đỏ | chưa |
| `test_b_the_rules_do_not_depend_on_who_recognised_the_home[admin_label]` | giữ | đỏ | chưa |

## c_incomplete: 9 ca

Lý do giữ: dưới 5 căn để so; bản thiếu được làm giá chính (2.C).

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_c_incomplete_cheaper_copy_is_the_price_and_the_contact[no_furnishing]` | giữ | đỏ | xanh |
| `test_c_incomplete_cheaper_copy_is_the_price_and_the_contact[low_score]` | giữ | đỏ | xanh |
| `test_c_incomplete_cheaper_copy_is_the_price_and_the_contact[no_date]` | giữ | đỏ | xanh |
| `test_c_incomplete_cheaper_copy_is_the_price_and_the_contact[no_district]` | giữ | đỏ | xanh |
| `test_c_incomplete_cheaper_copy_is_the_price_and_the_contact[no_phone]` | giữ | đỏ | xanh |
| `test_c_quality_exactly_65_still_rides_on_a_complete_copy` | giữ | đỏ | xanh |
| `test_c_the_complete_copy_may_be_in_the_middle_of_a_chain` | giữ | đỏ | xanh |
| `test_c_two_complete_copies_join_through_an_incomplete_middle` | giữ | đỏ | xanh |
| `test_c_age_asks_reminds_and_hides_the_incomplete_copy` | giữ | đỏ | xanh |

## efh_card: 23 ca

Lý do giữ: dưới 5 căn để so; ô, ngày, giá khác theo bản chính, ở đây là bản thấp nhất.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_e_other_levels_are_sorted_distinct_and_without_the_main_one` | giữ | đỏ | xanh |
| `test_e_incomplete_copies_prices_are_kept` | giữ | đỏ | xanh |
| `test_e_list_and_detail_carry_the_other_prices` | giữ | đỏ | xanh |
| `test_e_public_api_never_tells_who_asks_the_other_prices` | giữ | đỏ | xanh |
| `test_f_lists_are_a_union_main_copy_first` | giữ | đỏ | xanh |
| `test_f_union_drops_case_and_space_repeats_and_keeps_the_main_spelling` | giữ | đỏ | chưa |
| `test_f_union_takes_every_copy_of_the_home` | giữ | đỏ | xanh |
| `test_f_union_never_leaks_a_phone_from_another_copy` | giữ | đỏ | xanh |
| `test_f_empty_fields_including_money_terms_are_filled[deposit_months-2]` | giữ | đỏ | xanh |
| `test_f_empty_fields_including_money_terms_are_filled[management_fee-500000]` | giữ | xanh | xanh |
| `test_f_empty_fields_including_money_terms_are_filled[electricity_price-4000]` | giữ | xanh | xanh |
| `test_f_empty_fields_including_money_terms_are_filled[water_price-25000]` | giữ | xanh | xanh |
| `test_f_empty_fields_including_money_terms_are_filled[balcony_direction-west]` | giữ | xanh | xanh |
| `test_f_empty_fields_including_money_terms_are_filled[furnishing-full]` | giữ | đỏ | xanh |
| `test_f_a_filled_field_of_the_main_copy_is_not_overwritten` | giữ | xanh | xanh |
| `test_f_locked_date_is_not_taken_from_another_copy` | giữ | đỏ | xanh |
| `test_f_photos_are_merged_once_main_copy_first` | giữ | đỏ | xanh |
| `test_f_confirmed_description_of_another_copy_fills` | giữ | đỏ | xanh |
| `test_f_admin_choice_survives_a_new_cheaper_copy` | giữ | xanh | xanh |
| `test_f_preview_is_the_published_card` | giữ | đỏ | xanh |
| `test_h_card_date_is_the_newest_effective_copy[complete]` | giữ | đỏ | chưa |
| `test_h_card_date_is_the_newest_effective_copy[incomplete]` | giữ | đỏ | chưa |
| `test_h_sort_new_uses_the_card_date` | giữ | đỏ | chưa |

## g_sources: 5 ca

Lý do giữ: dưới 5 căn để so; nguồn theo bản chính.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_g_every_scalar_field_names_its_source` | giữ | đỏ | chưa |
| `test_g_every_list_item_names_its_source` | giữ | đỏ | chưa |
| `test_g_any_copy_id_opens_the_sources_of_the_card` | giữ | đỏ | chưa |
| `test_g_the_history_outlives_a_deleted_source_and_is_found_from_the_old_id` | giữ | đỏ | chưa |
| `test_g_admin_route_is_closed_to_others` | giữ | đỏ | chưa |

## j_links: 8 ca

Lý do giữ: dưới 5 căn để so; link trỏ về thẻ của căn.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_j_cheaper_copy_takes_over_an_auto_merged_home` | giữ | đỏ | xanh |
| `test_j_an_incomplete_copy_takes_over` | giữ | đỏ | xanh |
| `test_j_a_price_change_moves_the_representative` | giữ | đỏ | xanh |
| `test_j_the_old_representative_left_before_any_tick[rented]` | giữ | đỏ | chưa |
| `test_j_the_old_representative_left_before_any_tick[banned]` | giữ | đỏ | chưa |
| `test_j_the_old_representative_left_before_any_tick[hidden]` | giữ | đỏ | chưa |
| `test_j_links_follow_a_label_only_home` | giữ | đỏ | xanh |
| `test_j_the_exact_id_is_not_a_move` | giữ | xanh | xanh |

## mock_fields: 1 ca

Lý do giữ: dưới 5 căn để so; khoá của thẻ không đổi theo 54.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_mock_each_price_level_says_how_many_posts` | giữ | đỏ | xanh |

## photos: 9 ca

Lý do giữ: ảnh đếm trên thẻ gộp, không phụ thuộc cách chọn giá.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_l_the_merged_card_is_counted_and_shared_photos_count_once[2-1-True]` | giữ | xanh | xanh |
| `test_l_the_merged_card_is_counted_and_shared_photos_count_once[3-0-True]` | giữ | xanh | xanh |
| `test_l_the_merged_card_is_counted_and_shared_photos_count_once[0-3-True]` | giữ | xanh | xanh |
| `test_l_photos_of_a_bare_copy_count_on_the_card[incomplete]` | giữ | đỏ | xanh |
| `test_l_photos_of_a_bare_copy_count_on_the_card[low_score]` | giữ | đỏ | xanh |
| `test_l_photos_of_a_copy_that_left_do_not_count[rented]` | giữ | đỏ | chưa |
| `test_l_photos_of_a_copy_that_left_do_not_count[uncertain]` | giữ | đỏ | chưa |
| `test_l_photos_of_a_copy_that_left_do_not_count[banned]` | giữ | đỏ | chưa |
| `test_l_photos_of_a_copy_that_left_do_not_count[hidden]` | giữ | đỏ | chưa |

## schema: 9 ca

Lý do giữ: dưới 5 căn để so; giá và đơn vị theo bản chính.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_schema_legacy_pet_of_the_main_copy_is_a_filled_value[absent]` | giữ | đỏ | chưa |
| `test_schema_legacy_pet_of_the_main_copy_is_a_filled_value[null]` | giữ | đỏ | chưa |
| `test_schema_a_pair_is_filled_from_one_copy[water]` | giữ | đỏ | chưa |
| `test_schema_a_pair_is_filled_from_one_copy[electricity]` | giữ | đỏ | chưa |
| `test_schema_a_unit_is_never_lent_to_another_copys_price[water]` | giữ | xanh | xanh |
| `test_schema_a_unit_is_never_lent_to_another_copys_price[electricity]` | giữ | xanh | xanh |
| `test_removed_required_field_with_a_complete_twin_still_sets_the_price[furnishing]` | giữ | đỏ | xanh |
| `test_removed_required_field_with_a_complete_twin_still_sets_the_price[deposit_months]` | giữ | đỏ | xanh |
| `test_removed_required_field_with_a_complete_twin_still_sets_the_price[available_from]` | giữ | đỏ | xanh |

## updated: 2 ca

Lý do giữ: ngày của thẻ theo cả căn, không phụ thuộc cách chọn giá.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_h_an_edit_of_another_copy_dates_the_home[complete]` | giữ | đỏ | chưa |
| `test_h_an_edit_of_another_copy_dates_the_home[incomplete]` | giữ | đỏ | chưa |

## i_market: 15 ca

Lý do giữ: bảng giá khu lấy giá thấp nhất mỗi căn (2.I, điều phối quyết kỹ thuật); căn đang xét bị loại khỏi trung vị của nó.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_i_same_label_across_two_cells_counts_once_in_the_card_cell` | giữ | đỏ | chưa |
| `test_i_rule_home_across_two_cells_counts_once` | giữ | đỏ | chưa |
| `test_i_same_label_in_one_cell_counts_once` | giữ | đỏ | chưa |
| `test_i_human_labels_bridge_a_middle_that_is_filtered_out[None]` | giữ | đỏ | chưa |
| `test_i_human_labels_bridge_a_middle_that_is_filtered_out[rented]` | giữ | đỏ | chưa |
| `test_i_human_labels_bridge_a_middle_that_is_filtered_out[draft]` | giữ | đỏ | chưa |
| `test_i_human_labels_bridge_a_middle_that_is_filtered_out[banned]` | giữ | xanh | xanh |
| `test_i_human_labels_bridge_a_middle_that_is_filtered_out[hidden]` | giữ | đỏ | chưa |
| `test_i_human_labels_bridge_a_middle_that_is_filtered_out[incomplete]` | giữ | đỏ | chưa |
| `test_i_rule_bridge_through_another_cell_counts_once` | giữ | đỏ | chưa |
| `test_i_incomplete_main_without_a_district_counts_in_the_filled_cell` | giữ | đỏ | chưa |
| `test_i_decision_17_such_a_twin_counts_once_at_the_lower_price[uncertain]` | giữ | xanh | xanh |
| `test_i_decision_17_such_a_twin_counts_once_at_the_lower_price[hidden]` | giữ | xanh | xanh |
| `test_i_decision_17_such_a_twin_counts_once_at_the_lower_price[never_asked]` | giữ | đỏ | chưa |
| `test_i_market_route_agrees_with_the_kho` | giữ | đỏ | chưa |

## i_renter: 11 ca

Lý do giữ: dưới 5 căn để so; bot = /kho.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_i_three_places_one_home_one_price[both_complete]` | giữ | xanh | xanh |
| `test_i_three_places_one_home_one_price[cheap_incomplete]` | giữ | đỏ | xanh |
| `test_i_three_places_one_home_one_price[cheap_fails_the_filter]` | giữ | đỏ | chưa |
| `test_i_stock_follows_a_same_label` | giữ | đỏ | xanh |
| `test_i_stock_labels_bridge_a_filtered_middle[rented]` | giữ | đỏ | xanh |
| `test_i_stock_labels_bridge_a_filtered_middle[over_budget]` | giữ | đỏ | xanh |
| `test_i_stock_rule_bridges_a_live_middle_over_budget` | giữ | đỏ | xanh |
| `test_i_stock_card_is_filled_like_the_kho` | giữ | đỏ | chưa |
| `test_i_stock_carries_the_other_prices_and_no_broker` | giữ | đỏ | xanh |
| `test_i_offers_follow_a_same_label` | giữ | đỏ | chưa |
| `test_i_offers_labels_bridge_a_middle_that_was_not_proposed` | giữ | đỏ | chưa |

## j_renter: 4 ca

Lý do giữ: dưới 5 căn để so; mã cũ trỏ về căn.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_j_old_code_attaches_the_home_at_its_current_price` | giữ | đỏ | xanh |
| `test_j_code_of_an_incomplete_main_copy_attaches` | giữ | đỏ | chưa |
| `test_j_a_pin_follows_a_cheaper_copy_that_came_later` | giữ | đỏ | xanh |
| `test_j_ask_reaches_the_broker_of_the_shown_price` | giữ | xanh | xanh |

## one_gate: 4 ca

Lý do giữ: cửa kho không chọn giá.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_k_a_bare_copy_with_a_complete_twin_sets_the_price_in_both[incomplete]` | giữ | đỏ | xanh |
| `test_k_a_bare_copy_with_a_complete_twin_sets_the_price_in_both[low_score]` | giữ | đỏ | xanh |
| `test_k_no_incomplete_group_and_the_price_alone_orders_the_rows` | giữ | xanh | xanh |
| `test_l_the_merged_card_is_counted_in_both[2-True]` | giữ | xanh | xanh |

## n_consent: 40 ca

Lý do giữ: giá khách xin = 11 = giá chính (dưới 5 căn); người rao 12 nhận ở min(11, 12) = 11, hợp 55.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_n_the_dearer_broker_sees_his_price_and_the_price_to_agree` | giữ | đỏ | xanh |
| `test_n_the_lowest_broker_is_asked_for_no_agreement` | giữ | xanh | xanh |
| `test_n_three_brokers_agree_to_the_lowest_one` | giữ | đỏ | xanh |
| `test_n_the_screen_never_tells_who_asks_less` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[no_field]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[empty]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[wrong_listing]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[own_price]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[lower]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[higher]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[never_seen]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[text]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[bool]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[list]` | giữ | đỏ | xanh |
| `test_n_no_confirm_without_the_exact_agreement[null]` | giữ | đỏ | xanh |
| `test_n_an_agreement_of_the_wrong_shape_is_refused_not_a_crash[true]` | giữ | đỏ | chưa |
| `test_n_an_agreement_of_the_wrong_shape_is_refused_not_a_crash[number]` | giữ | đỏ | chưa |
| `test_n_an_agreement_of_the_wrong_shape_is_refused_not_a_crash[text]` | giữ | đỏ | chưa |
| `test_n_an_agreement_of_the_wrong_shape_is_refused_not_a_crash[list]` | giữ | đỏ | chưa |
| `test_n_the_missing_agreement_has_its_own_error` | giữ | đỏ | chưa |
| `test_n_the_rule_is_in_the_shared_function_not_in_the_route` | giữ | đỏ | xanh |
| `test_n_offering_the_home_himself_after_the_ask_is_no_way_round` | giữ | đỏ | xanh |
| `test_n_sending_the_times_again_is_no_way_round` | giữ | đỏ | xanh |
| `test_n_saving_the_offers_is_no_way_round` | giữ | đỏ | chưa |
| `test_n_the_other_broker_confirming_does_not_agree_for_him` | giữ | đỏ | xanh |
| `test_n_the_low_broker_declining_does_not_agree_for_the_others` | giữ | đỏ | xanh |
| `test_n_declining_gives_no_renter_and_no_contact` | giữ | đỏ | xanh |
| `test_n_agreeing_takes_the_renter_and_stores_the_price` | giữ | đỏ | xanh |
| `test_n_agreeing_does_not_change_his_listing_or_the_kho` | giữ | đỏ | xanh |
| `test_n_the_agreement_is_for_this_renter_only` | giữ | đỏ | xanh |
| `test_n_a_taken_hour_writes_no_agreement` | giữ | đỏ | xanh |
| `test_n_a_second_tap_changes_nothing` | giữ | đỏ | xanh |
| `test_n_two_taps_at_once_book_once` | giữ | đỏ | xanh |
| `test_n_the_low_price_moves_between_the_question_and_the_tap[lower]` | giữ | đỏ | xanh |
| `test_n_the_low_price_moves_between_the_question_and_the_tap[rise]` | giữ | đỏ | xanh |
| `test_n_the_low_price_moves_between_the_question_and_the_tap[rented]` | giữ | đỏ | xanh |
| `test_n_the_low_price_moves_between_the_question_and_the_tap[deleted]` | giữ | đỏ | xanh |
| `test_n_a_moved_price_still_needs_an_agreement[lower]` | giữ | đỏ | xanh |
| `test_n_a_moved_price_still_needs_an_agreement[rise]` | giữ | đỏ | xanh |
| `test_n_the_migration_runs_again_without_losing_an_agreement` | giữ | đỏ | xanh |

## n_quote: 41 ca

Lý do giữ: giá khách xin giữ 11; người rao 12 hoặc tự nâng 12,5 nhận ở min = 11, hợp 22/27/31/55.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[lower-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[lower-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[rise-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[rise-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[rise_above_b-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[rise_above_b-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[far_below-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[far_below-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[b_raised_his_own-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[b_raised_his_own-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[a_cheaper_third-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[a_cheaper_third-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[rented-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[rented-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[deleted-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[deleted-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[banned-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[banned-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[hidden-before_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw[hidden-after_the_times]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[lower]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[rise]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[rise_above_b]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[far_below]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[b_raised_his_own]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[a_cheaper_third]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[rented]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[deleted]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[banned]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_of_now_is_not_an_agreement[hidden]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_price_is_written_at_the_press` | giữ | đỏ | xanh |
| `test_n_decision_22_b_is_asked_once[lower]` | giữ | đỏ | xanh |
| `test_n_decision_22_b_is_asked_once[rise]` | giữ | đỏ | xanh |
| `test_n_decision_22_b_is_asked_once[rented]` | giữ | đỏ | xanh |
| `test_n_decision_22_pressing_again_does_not_ask_b_again[lower]` | giữ | đỏ | xanh |
| `test_n_decision_22_pressing_again_does_not_ask_b_again[rise]` | giữ | đỏ | xanh |
| `test_n_decision_22_saving_again_does_not_reprice[lower-times]` | giữ | đỏ | xanh |
| `test_n_decision_22_saving_again_does_not_reprice[lower-offers]` | giữ | đỏ | chưa |
| `test_n_decision_22_saving_again_does_not_reprice[rise-times]` | giữ | đỏ | xanh |
| `test_n_decision_22_saving_again_does_not_reprice[rise-offers]` | giữ | đỏ | chưa |
| `test_n_decision_22_the_next_renter_gets_the_price_he_saw` | giữ | đỏ | xanh |

## n_message: 12 ca

Lý do giữ: tin cho người rao cao hơn hoặc bằng giá chính; không đòi người rao thấp hơn thấy giá chính.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_n_the_bot_tells_the_dearer_broker_the_lower_price_and_not_who[ask]` | giữ | đỏ | xanh |
| `test_n_the_bot_tells_the_dearer_broker_the_lower_price_and_not_who[nudge]` | giữ | đỏ | xanh |
| `test_n_the_lowest_broker_is_not_shown_a_price_question[ask]` | giữ | xanh | xanh |
| `test_n_the_lowest_broker_is_not_shown_a_price_question[nudge]` | giữ | xanh | xanh |
| `test_n_decision_22_the_bot_still_says_the_price_the_renter_saw[lower-ask]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_bot_still_says_the_price_the_renter_saw[lower-nudge]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_bot_still_says_the_price_the_renter_saw[rise-ask]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_bot_still_says_the_price_the_renter_saw[rise-nudge]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_bot_still_says_the_price_the_renter_saw[rented-ask]` | giữ | đỏ | xanh |
| `test_n_decision_22_the_bot_still_says_the_price_the_renter_saw[rented-nudge]` | giữ | đỏ | xanh |
| `test_n_decision_23_the_message_has_a_button_to_choose_the_homes[ask]` | giữ | đỏ | chưa |
| `test_n_decision_23_the_message_has_a_button_to_choose_the_homes[nudge]` | giữ | đỏ | chưa |

## n_pick: 9 ca

Lý do giữ: mỗi căn một giá khách xin; chỉ người rao cao hơn phải đồng ý, hợp 55.

| Ca | Kết luận | HEAD | Tham chiếu 54 |
|---|---|---|---|
| `test_n_decision_23_the_screen_lists_each_home_to_choose` | giữ | đỏ | xanh |
| `test_n_decision_23_x_alone_at_the_low_price` | giữ | đỏ | chưa |
| `test_n_decision_23_both_homes[no_field]` | giữ | đỏ | xanh |
| `test_n_decision_23_both_homes[both_named]` | giữ | đỏ | xanh |
| `test_n_decision_23_each_home_has_its_own_price` | giữ | đỏ | chưa |
| `test_n_decision_23_choosing_x_still_needs_its_price` | giữ | đỏ | chưa |
| `test_n_decision_23_two_different_taps_at_once_write_one_choice` | giữ | đỏ | chưa |
| `test_n_decision_23_a_taken_hour_drops_no_home` | giữ | đỏ | chưa |
| `test_n_decision_23_a_still_has_x` | giữ | đỏ | chưa |
