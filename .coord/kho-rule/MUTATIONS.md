# Đột biến cho luật kho căn trùng

Chạy sau khi code xanh cả `tests/acceptance/kho_rule`. Phá bằng monkeypatch trong pytest, không sửa tệp trên đĩa. Mỗi đột biến phải làm đỏ **đúng** test nêu tên, sau đó bỏ phá và test phải xanh lại.

**Chưa chạy đột biến nào trên code thật**, vì tính năng chưa có. Đột biến của câu 54 đã thử trên bản tham chiếu tạm (cuối tệp).

| Luật | Phá thế nào | Test phải đỏ (tiền tố `test_`) |
|---|---|---|
| A cùng môi giới | gộp mọi tin cùng môi giới giống ảnh | `a_same_broker_new_listing_is_its_own_card` |
| B bản chính | đọc lại `shown_set` | `b_an_old_shown_flag_in_the_database_is_ignored` |
| 54 log | so bằng log số thực thay so chính xác | `b_decision_54_the_kho_card[9-16_area12_of5]` |
| 54 hiệu | gần theo hiệu thay tỉ lệ | `b_decision_54_edges` |
| 54 ok rỗng | bỏ nhánh ok rỗng | `b_decision_54_the_kho_card[1.2-2_area12_of5]` |
| 54 4/5 | `5p >= 4*mốc` thành `>` | `b_decision_54_the_kho_card[8-10_area10_of5]` |
| 54 hoà | bỏ hoà lấy thấp hơn | `b_decision_54_the_kho_card[4-9_area6_of5]` |
| 54 vùng | 20% tính từ trung vị thay từ mốc | `b_decision_54_edges` |
| 54 ngoài ok | giá bị ghi được làm giá chính | `b_decision_54_edges` |
| 54 trung vị | trung bình, hoặc một trong hai giá giữa | `b_decision_54_edges` |
| 54 một đường khác | một đường vẫn lấy giá thấp nhất | bốn hàm của `b54_table`, mỗi đường một hàm |
| 54 khoá cũ | khoá căn theo tin đại diện hiện tại | `n_decision_26_under_54_the_median_moved_before_the_press` |
| Luật 8 | môi giới bị khoá góp giá | `b_rule_8_a_locked_middle_still_bridges_and_gives_no_price` |
| B hoà | hoà giá chỉ theo id | `b_tie_the_newer_copy_wins_over_id`, `b_tie_the_fuller_copy_wins_over_newer_and_over_id` |
| B không phụ thuộc nguồn | chỉ áp luật khi nhóm đến từ luật F | `b_the_rules_do_not_depend_on_who_recognised_the_home` |
| C bản thiếu | lọc bản thiếu trước khi gom | `c_incomplete_cheaper_copy_is_the_price_and_the_contact` |
| C cửa | cho căn toàn bản thiếu lên | `c_no_complete_copy_means_not_on_the_kho` |
| C bị khoá | không lọc khoá ở bản thiếu | `c_a_copy_that_left_never_sets_the_price` |
| C tuổi | tick chỉ duyệt bản đủ chuẩn | `c_age_asks_reminds_and_hides_the_incomplete_copy` |
| E giá khác | thêm giá chính vào danh sách | `e_other_levels_are_sorted_distinct_and_without_the_main_one` |
| E lộ người | gắn `broker_id` vào mức giá | `e_public_api_never_tells_who_asks_the_other_prices` |
| F hợp | chỉ điền danh sách khi trống | `f_lists_are_a_union_main_copy_first` |
| F khoá | điền cả trường khoá | `f_locked_date_is_not_taken_from_another_copy` |
| F admin | bỏ lựa chọn khi bản chính đổi | `f_admin_choice_survives_a_new_cheaper_copy` |
| G nguồn | ghi nguồn mọi trường = bản chính | `g_every_scalar_field_names_its_source` |
| G lưu | `history` suy lại từ tin hiện tại | `g_the_old_value_is_still_traceable_after_the_source_changes` |
| H ngày | lấy `updated_at` | `h_a_private_edit_does_not_date_a_row_without_a_confirmation` |
| H cả căn | chỉ lấy ngày bản chính | `h_an_edit_of_another_copy_dates_the_home` |
| H tuổi | sửa công khai làm tươi tuổi | `h_an_edit_never_answers_the_age_question` |
| I thị trường | lọc ô trước khi gom | `i_same_label_across_two_cells_counts_once_in_the_card_cell` |
| I bắc cầu | lọc bản giữa trước khi gom | `i_human_labels_bridge_a_middle_that_is_filtered_out` |
| I khác căn | bỏ cannot-link | `i_different_label_survives_a_bridge` |
| J link | giữ `if own:` khi lập chỉ mục | `j_cheaper_copy_takes_over_an_auto_merged_home` |
| J xin xem | gửi các bản tự khớp bộ lọc | `j_ask_reaches_a_main_copy_that_fails_the_filter` |
| K một cửa | trả bot về cửa rộng | `k_what_the_kho_refuses_is_not_in_the_bot_stock` |
| K không lan | áp cửa kho vào đề xuất | `k_unchanged_a_broker_may_still_propose_outside_the_gate` |
| K nhắc hỏng | chỉ ẩn khi có `reminded_at` | `c_age_hides_at_day_19_without_a_reminder` |
| K job chết | chỉ ẩn khi có dòng hỏi, `hidden_at`, hoặc tính hạn từ `asked_at` | `k_never_asked_is_hidden_from_day_19_in_both`, `k_asked_late_gets_no_extra_time_in_both` |
| L ngưỡng | 5 thành 4 | `l_five_photos_is_the_bar`, `l_five_photos_is_the_bar_in_both` |
| L trùng trong tin | đếm số entry | `l_a_repeated_photo_inside_one_listing_counts_once` |
| L sau gộp | kiểm 5 ảnh ở từng bản | `l_the_merged_card_is_counted_and_shared_photos_count_once` |
| L bản rời | đếm ảnh của bản đã rời | `l_photos_of_a_copy_that_left_do_not_count` |
| L bot | bỏ kiểm ảnh ở đường bot | `l_the_merged_card_is_counted_in_both` |
| L không thay cửa | 5 ảnh thì bỏ 65 điểm | `l_five_photos_do_not_replace_the_other_two_bars` |
| Schema thú cưng | đọc `parsed` thô | `schema_legacy_pet_flag_shows_as_a_policy` |
| Schema đơn vị | điền giá và đơn vị độc lập | `schema_a_price_is_never_lent_to_another_copys_unit`, `schema_a_unit_is_never_lent_to_another_copys_price` |
| Schema cửa | tin `missing_fields` | `gate_does_not_trust_an_empty_missing_fields` |
| Schema xoá ô | cửa đọc một lần lúc đăng | `removed_required_field_alone_leaves_the_kho_at_once` |
| 17 rộng | áp cửa kho vào bảng giá | `i_decision_17_the_market_counts_what_the_kho_does_not_show` |
| 14 ai | chỉ hỏi bản tự khớp | `n_a_dearer_copy_that_does_not_match_by_itself_is_asked` |
| 14 lưu | `save_shortlist` giữ như cũ | `n_saving_again_after_the_times_does_not_cancel_the_dearer_broker` |
| 14 lộ | gắn tên người rao thấp | `n_the_screen_never_tells_who_asks_less` |
| 18 cửa | kiểm ở route, bỏ trong hàm | `n_the_rule_is_in_the_shared_function_not_in_the_route` |
| 18 cửa | bỏ kiểm đồng ý | `n_no_confirm_without_the_exact_agreement` |
| 18 riêng | đồng ý theo môi giới, bỏ yêu cầu | `n_the_agreement_is_for_this_renter_only` |
| 18 tin | đổi giá tin khi đồng ý | `n_agreeing_does_not_change_his_listing_or_the_kho` |
| 18 nguyên tử | ghi đồng ý trước khi kiểm giờ | `n_a_taken_hour_writes_no_agreement` |
| 18 xoá | quên bảng khi xoá hồ sơ | `n_erasing_the_renter_erases_the_asked_prices` |
| 18 tin bot | tin không có giá thấp | `n_the_bot_tells_the_dearer_broker_the_lower_price_and_not_who` |
| 22 nguồn | tính giá mời từ giá hiện tại | `n_decision_22_the_invited_price_stays_the_one_the_renter_saw`, `n_decision_22_the_price_of_now_is_not_an_agreement` |
| 22 ghi đè | bấm lại thì ghi đè giá đã hỏi | `n_decision_22_pressing_again_does_not_ask_b_again` |
| 22 thời điểm | ghi giá lúc khách gửi giờ thay vì lúc bấm | `n_decision_22_the_price_is_written_at_the_press`, `n_decision_22_the_invited_price_stays_the_one_the_renter_saw` |
| 22 một lần | giá đổi thì gửi tin hỏi lại | `n_decision_22_b_is_asked_once` |
| 22 tin bot | tin hoặc tin nhắc lấy giá hiện tại | `n_decision_22_the_bot_still_says_the_price_the_renter_saw` |
| 23 chọn | nhận mọi căn, bỏ qua `listing_ids` | `n_decision_23_leaving_x_still_takes_the_renter_to_y`, `n_decision_23_the_notice_to_the_renter_holds_the_homes_taken` |
| 23 rỗng | `[]` được coi là nhận hết hoặc vẫn mở liên hệ | `n_decision_23_no_home_chosen_takes_no_renter`, `n_decision_23_the_shared_function_refuses_a_wrong_choice` |
| 23 sở hữu | chỉ dựa kiểm sở hữu của máy chủ | `n_decision_23_a_wrong_choice_writes_nothing`, `n_decision_23_the_shared_function_refuses_a_wrong_choice` |
| 23 route | kiểm ở route, bỏ trong hàm | `n_decision_23_the_rule_is_in_the_shared_function` |
| 23 nguyên tử | bỏ căn trước khi kiểm giờ | `n_decision_23_a_taken_hour_drops_no_home` |
| 23 đồng ý | ghi giá của căn không chọn | `n_decision_23_a_price_for_a_home_left_out_is_no_agreement` |
| 23 lặp | cho bấm lần hai thêm căn | `n_decision_23_a_second_choice_does_not_add_the_home_he_left`, `n_decision_23_two_different_taps_at_once_write_one_choice` |
| 23 lan | bỏ X của B thì huỷ luôn lời mời của A | `n_decision_23_a_still_has_x` |
| 23 lưu lại | lưu đề xuất trả X lại cho B | `n_decision_23_saving_again_does_not_bring_x_back` |
| 23 nút | tin chỉ có nút Chọn giờ | `n_decision_23_the_message_has_a_button_to_choose_the_homes` |
| 23 + lỗi lưu | `save_shortlist` giữ như cũ | `n_resave_keeps_both_homes_of_b`, `n_decision_22_saving_again_does_not_reprice` |
| Ảnh thấy được | đếm cả ảnh chỉ có file id | `l_only_a_photo_with_a_web_url_counts`, `l_only_a_photo_with_a_web_url_counts_in_both` |
| 47 ngưỡng | `>` thành `>=`, hoặc lệch theo phần trăm | `d_label_boundaries` |
| 47 năm căn | đủ 4 căn đã dán nhãn | `d_label_four_homes_are_too_few_five_are_enough` |
| 47 một căn một giá | trung vị đếm theo tin | `d_label_a_twin_is_one_comparable` |
| 47 trừ căn | để căn đang xét trong trung vị, hoặc chỉ trừ một tin | `d_label_the_whole_home_is_left_out_of_its_median` |
| 47 ô | thiếu 5 thì lùi về ô rộng hơn | `d_label_never_falls_back_to_a_wider_cell` |
| 17 rộng | trung vị chỉ lấy tin trên kho | `d_label_compares_with_the_broad_area` |
| 51 không giữ | bỏ giá bị dán nhãn khỏi thẻ, hoặc báo admin | `d_every_price_is_shown_and_the_admin_hears_nothing` |
| 53 không loại | tin bị dán nhãn không góp ô, ảnh, cửa | `d_a_flagged_copy_still_gives_its_fields` |
| 47 bot = web | không chuyển nhãn sang kho bot khách | `d_the_bot_stock_carries_the_flag_of_the_kho` |
| 45 mốc | so confirmed_at của R | `o_decision_45_the_window_is_report_against_confirmation` |
| 46 không lọc | lọc người báo hoặc tin quá mới | `o_decision_46_a_copy_five_minutes_old_counts` |
| 46 cả căn | chỉ ẩn hai tin trái nhau | `o_decision_46_hides_the_whole_home` |
| 46 ngoài cửa | chỉ xét tin qua cửa | `o_the_conflict_does_not_wait_for_the_gate` |
| 46 khoá | tính tin của môi giới bị khoá | `o_a_banned_broker_makes_no_conflict` |
| 46 đóng ca | tự đóng khi căn rớt cửa | `o_a_hold_survives_a_drop_under_the_gate` |
| 46 ca mới | khoá ca theo nhóm căn | `o_after_show_a_new_report_is_a_new_case` |
| 46 người mới | thêm người vào nhóm thì mở lại ca | `o_after_show_a_person_joining_does_not_reopen_it` |
| 46 báo | không có địa chỉ web thì không báo | `o_the_owner_is_told_without_a_web_address` |
| K bảng hỏng | lỗi bảng tuổi thì trả tập rỗng | `k_an_unreadable_age_table_shows_no_overdue_listing` |
| K hidden_at | đường đọc dùng hidden_at | `k_an_old_hidden_question_does_not_hide_a_confirmed_listing` |
| K đóng câu hỏi | chờ tick mới đóng | `k_a_confirmation_closes_the_old_question_at_once` |
| K gom trước | lọc rồi mới gom | `k_the_grouping_comes_before_the_filter` |
| 4.4 đồng hồ | gọi `_now(now)` ở đường đọc | `k_control_every_read_runs_under_a_clock_without_an_argument` |
| H web_url | mọi thay đổi `photos` đặt public_updated_at | `h_control_the_machine_filling_web_url_does_not_date_the_card` |
| H lùi | thiếu confirmed_at thì lấy updated_at | `h_web_url_does_not_move_the_date_of_a_row_without_a_confirmation` |
| Đếm admin | đếm cả môi giới bị khoá | `admin_counts_the_real_cards` |
| 48 | refresh không đổi status | `p_decision_48_still_available_on_the_reminder_after_unsure` |
| 50 | giữ câu cũ | `p_decision_50_the_answer_to_unsure` |
| 26 | gửi theo giá mới không hỏi | `n_decision_26_a_changed_price_is_not_sent_and_is_asked_again` |
| 41 | bấm Có thì bỏ kiểm giá | `n_decision_41_changed_again_is_asked_again_in_the_bot` |
| 44 | một căn đổi giá thì chặn cả lượt | `n_decision_44_the_other_home_is_sent_whatever_the_answer` |
| 27 | chỉ đòi đồng ý khi có người rao khác | `n_decision_27_no_contact_without_the_agreement` |
| 39 | tin đã đặt không nêu căn bỏ | `n_decision_39_the_booked_message_names_the_home_not_taken` |
| 33 | thay "Anh" rồi mới thay "anh/chị" | `n_decision_33_the_capital_pronoun_is_not_half_replaced` |
| 49 | cho người đã báo thuê nhận giờ | `n_decision_49_who_reported_it_rented_cannot_take_the_time` |

## Đã đo ở lượt 3A (22/11/2026)

Chạy ca mới trên bản chép sạch HEAD chồng 7 tệp nháp của Codex (trong thư mục tạm):

| Lỗi có thật ở bản nháp | Ca bắt | HEAD sạch | Bản nháp |
|---|---|--:|--:|
| đường đọc gọi `_now(now)` | `k_control_every_read_runs_under_a_clock_without_an_argument` | 6/6 xanh | 4/6 đỏ |
| máy điền `web_url` làm đổi ngày | `h_control_the_machine_filling_web_url_does_not_date_the_card` | 2/2 xanh | 2/2 đỏ |

Các số đột biến của lượt 2 (bản tham chiếu tạm, kho rỗng trên bộ 335 ca) đo cho luật cũ, đã bỏ khỏi tệp này. Xem lịch sử ở `2a064e8a`.
Sau khi code xanh phải chạy lại đột biến "kho rỗng": mọi ca dương đi qua kho phải đỏ.

## Đã đo ở lượt 3B (22/11/2026), trên bản tham chiếu tạm của 54

Chưa đo trên code sản phẩm. Cột "70 ca" = `b54_rules` (58) + thẻ /kho của `b54_table` (12). Không phá gì: 70/70 xanh.

| Phá | Đỏ trong 70 ca | Ca đích đã chạy riêng |
|---|--:|---|
| luôn thấp nhất trong mọi giá | 28 | `b54_table`: cả bốn đường, mỗi đường 4 dòng đỏ |
| thấp nhất trong ok | 21 | |
| chỉ lấy gần trung vị nhất | 5 | |
| log số thực, hai cách viết | 4, 4 | dòng 9 và 16: đỏ |
| gần theo hiệu | 2 | `edges`: 2 đỏ |
| bỏ hoà lấy thấp hơn | 4 | dòng 4 và 9: đỏ |
| 4/5 thành `>` | 1 | dòng 8 và 10: đỏ |
| 20% tính từ trung vị | 6 | |
| giá bị ghi được làm giá chính | 3 | `edges`: 2 đỏ |
| bỏ nhánh ok rỗng | 1 | dòng 1,2 và 2: đỏ |
| môi giới bị khoá góp giá | 26 | |
| trung bình / giữa dưới / giữa trên | chỉ chạy `edges` | 4 / 2 / 2 đỏ |

Chưa phá riêng từng đường đọc (chỉ một đường lấy giá thấp nhất) và chưa chạy lại đột biến khoá cũ.
Khoá cũ đã thấy đỏ khi bản tham chiếu còn khoá theo tin đại diện, xanh sau khi sửa.

## Đã đo ở lượt 3C (22/11/2026), trên bản tham chiếu tạm của 55–67

Chưa đo trên code sản phẩm. Khi có code: chạy lại từng dòng, test nêu tên phải đỏ. Không phá gì: các tệp dưới xanh hết.

| Luật | Phá thế nào | Test phải đỏ (tiền tố `test_kr_`) | Đỏ đã đo |
|---|---|---|--:|
| 64 khoá | giá nhận bỏ giá lúc xin | `n64_price`, `n67_rid` | 27/81 |
| 64 hạ | giá nhận bỏ giá hiện tại | `n64_price` | 14/81 |
| 64 trần | giá nhận bỏ giá khách xin | `n64_price`: `who_was_at_or_over_the_price_asked...[was_dearer]` | 1/81 |
| 64 ghi một lần | xin lại thì ghi đè | `n64_price`: `both_prices_are_written_once[ask]` | 1/60 |
| 64 giao dịch | tính giá trước `BEGIN IMMEDIATE` | `n64_price`: `the_price_is_computed_inside_the_transaction` | 1/60 |
| 57 | nói cả khi giá nhận bằng giá xin | `n65_words`: `n57_only_when_the_price_taken_is_lower` | 2/51 |
| 62 | tin nhắc có giá | `n65_words`, `n67_rid` | 18/72 |
| chống lộ, API | chèn giá xin vào /pick, confirm, decline | `n64_silence`, `n67_rid` | 55/93 |
| chống lộ, tin | nối giá xin vào chữ tin | `n64_silence`, `n67_rid` | 28/93 |
| chống lộ, nút | gắn giá xin vào link nút | `n64_silence`, `n67_rid` | 28/93 |
| chống lộ, API môi giới | chèn cùng lúc vào viewings, clients, today, listings (ca dừng ở viewings, ba đường sau chưa phá riêng) | `n64_silence`: `...all_after_it_are_silent` | 8/8 |
| 66 | không gộp cùng môi giới | `a66_merge`, `a66_doors` | 38/53 |
| 67 một ảnh | 1 ảnh cũng tự gộp | `a66_merge` | 5/53 |
| 66 chốt mã căn | bỏ chốt mã căn | `a66_merge`: `a_guard_keeps_two_cards[*-unit_code]` | 2/53 |

71 ca chống lộ của `n64_silence` và 6 ca của `n67_rid` đều đã đỏ ở ít nhất một phép chèn. Ca thứ 72 là đối chứng của máy dò.
Phép "một chiều đạt 2 ảnh là gộp" sống 47/47: đúng ý, chiều so đang chờ chủ dự án nên không ghim.
Sáu phép 64 khoá, hạ, trần và 66, 67 đã đo lại trên đúng bản test trong cây; cùng lúc 257 ca mới xanh hết khi không phá.
Chưa phá riêng các chốt số PN, tên toà, ảnh một màu, ảnh chung; đường gửi lại và mời lại chưa phá riêng theo luật giá.

## Đã đo ở lượt 3D (22/11/2026), trên bản tham chiếu tạm của 68, 71–74

Chưa đo trên code sản phẩm. Nền không phá: 23 tệp, 1.050 ca, 74 đỏ là ca cũ của phần bản tham chiếu không dựng; chín tệp mới xanh hết.

| Luật | Phá thế nào | Test phải đỏ (tiền tố `test_kr_`) | Đỏ đã đo / xanh trước khi phá |
|---|---|---|--:|
| 73 điểm | so một chiều | `a73_copies`: `the_score_is_the_lower_of_the_two_directions` | 4/103 |
| 73 chốt đếm | giữ chốt đếm khi chung từ 2 ảnh | `a73_copies` thẻ 12, giá khu 6; `a73_doors` RID 6 | 24/71 |
| 72 | bỏ điều kiện số phòng | `a72_bedrooms`: không cạnh 30, conflict 1, cặp chờ rời hàng 1 | 32/127 |
| 68 | m của bản chính thay m từng tin | `b68_rules` 87, `b68_doors` 3 | 90/164 |
| 64 gỡ hết | bỏ nhận tin đã gỡ | `n64_gone` 23, `n_changed`: `who_only_removed...` 2 | 25/81 |
| 74 cầu | bản trống phòng làm cầu trở lại | `a74_bedrooms` A–B–C 144, ca khác 27 | 171/217 |
| nhãn làm cầu | tắt đọc nhãn Cùng căn | `k_read`, `i_market`, `i_renter`: ba ca cầu qua bản bị lọc đỏ hết | 18/42 |

Chưa phá riêng: hold đóng theo trạng thái còn sống (`o_conflict`: `a_hold_survives_what_the_broker_really_can_edit_away`
đỏ trên HEAD đúng câu của luật, xanh trên bản tham chiếu, nhưng bản đó nới cả cửa điểm nên không cô lập được).

## Bổ sung câu r: lịch xem tin đã gỡ (22/11, phiên chính chạy)

Bản giả lập vá trong pytest trên bản sạch `9d619f06`, không phải code sản phẩm: 54/54 xanh khi đúng.

| Phá thế nào | Đỏ / 54 |
|---|--:|
| lưu lịch với danh sách rỗng | 39 |
| bỏ id đã gỡ khỏi lịch | 39 |
| lưu cả lời mời thay vì căn đã chọn | 2 |
| từ chối mọi tin đã gỡ | 44 |
| không kiểm `listing_ids` thuộc lời mời | 5 |
| không kiểm khoá `agreed_prices` | 6 |
| không kiểm cả hai | 21 |
| tham số write_core mặc định bật | 8 |
| nhận tin đã gỡ của người khác | 2 |
| cờ gắn mọi route | 1 |
| route confirm không có cờ | 27 |

Danh sách rỗng: tin nhắc trước giờ xem vẫn xanh (tự lấy shortlist), bắt bằng dòng `viewings` và nút căn.
Cờ gắn mọi route: đối chứng chỉ thử hai route (đặt lịch mới, từ chối), 1 ca bắt. Chưa phủ các route còn lại.
