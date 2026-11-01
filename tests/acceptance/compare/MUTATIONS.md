# Đột biến cố định của lượt COMPARE

Chạy ở vòng định cho ĐẠT, sau khi cả thư mục xanh. Mỗi dòng: sửa đúng một chỗ trong code sản phẩm, chạy test ghi bên phải, test đó phải đỏ, rồi hoàn lại. Đã chạy lại trọn bộ ở vòng 4, kết quả ở cuối tệp. Tên test bỏ tiền tố `test_`.

| # | Đột biến | Tệp sản phẩm | Test phải đỏ |
|---|---|---|---|
| 1 | Bỏ trần "có tiêu chí dưới 1 thì tối đa 4" | `renter_offers.py` | `test_compare_fit.py::fit_table[type asked, listing silent...]`, `[pet ask the owner...]` |
| 2 | Làm tròn bằng `round()` | `renter_offers.py` | `test_compare_fit.py::half_rounds_up_not_to_even` |
| 3 | Biên giá dùng `> max` thay cho `> max × 1,10` | `renter_offers.py` | `test_compare_fit.py::fit_table[price at the 10 percent edge...]` |
| 4 | Thiếu giá tính đủ điểm thay vì một nửa | `renter_offers.py` | `test_compare_fit.py::fit_table[no price on the listing...]` |
| 5 | Tiêu chí khách không nêu vẫn tính điểm đủ | `renter_offers.py` | `test_compare_fit.py::a_criterion_the_renter_did_not_state...`, `::a_request_that_stated_nothing_gives_no_number` |
| 6 | `fit_score` trả `matching.raw_score` quy về 5 | `renter_offers.py` | `test_compare_fit.py::the_broker_score_is_never_called`, `::the_source_has_no_way_to_reach_the_score` |
| 7 | Cộng 1 điểm khi có từ 3 ảnh trở lên | `renter_offers.py` | `test_compare_fit.py::quality_of_the_post_changes_nothing` |
| 8 | Đọc khớp từ `match_scores` đã lưu | `renter_offers.py` | `test_compare_api.py::stored_broker_scores_are_not_read`, `::fit_follows_the_edit_at_once_not_the_stored_score` |
| 9 | Khối môi giới giữ thứ tự đến | `renter_offers.py` | `test_compare_api.py::blocks_go_by_best_fit_then_lowest_price...` |
| 10 | Hoà khớp và giá thì xếp theo mã ngẫu nhiên | `renter_offers.py` | `test_compare_api.py::columns_go_by_fit_then_price_and_ties...`, `::two_equal_homes_keep_their_order_on_every_read` |
| 11 | Căn đã cho thuê vẫn tính vào "từ giá" và `best` | `renter_offers.py` | `test_compare_api.py::a_rented_home_stays_dim_at_the_end...` |
| 12 | Không loại `struck_listing_ids` | `renter_offers.py` hoặc `db/match.py` | `test_compare_api.py::a_home_struck_after_an_edit_disappears` |
| 13 | Coi dòng `listing_ids='[]'` là đề xuất | `db/match.py` | `test_compare_gate_new.py::the_reader_itself_leaves_out_a_broker_who_only_holds_a_slot` |
| 14 | `best` lấy cả khi mọi căn bằng nhau | `renter_offers.py` | `test_compare_api.py::when_every_home_ties_nothing_is_marked`, `::one_broker_still_gives_both_views` |
| 15 | Mã con dùng `broker_id` hoặc id căn thật | `renter_offers.py`, `db/renter.py` | `test_compare_api.py::keys_are_opaque...`, `test_compare_contact.py::a_real_broker_id_is_not_a_key` |
| 16 | Mã con không gắn với yêu cầu (mọi yêu cầu cùng mã) | `db/renter.py` | `test_compare_api.py::keys_are_opaque...`, `test_compare_auth.py::a_home_key_of_another_request_is_unknown` |
| 17 | Chi tiết căn trả thêm `description` | `renter_offers.py` | `test_compare_privacy.py::detail_answer_is_clean` |
| 18 | Thẻ căn trả `street` | `renter_offers.py` | `test_compare_privacy.py::list_answer_is_clean` |
| 19 | Tên môi giới không che số | `renter_offers.py` | `test_compare_privacy.py::a_contact_typed_into_the_broker_name_is_masked` |
| 20 | Tiện ích lạ in nguyên chữ | `renter_offers.py` | `test_compare_privacy.py::a_free_text_amenity_is_dropped_not_printed` |
| 21 | `save_contact` gọi `choose_broker` cho người đầu | `renter_offers.py` | `test_compare_contact.py::the_old_one_broker_functions_are_never_called`, `::the_request_itself_does_not_move` |
| 22 | Ghi lựa chọn rồi đặt `status='chosen'` | `renter_offers.py` | `test_compare_contact.py::the_request_itself_does_not_move`, `::a_second_request_can_still_be_made_after_a_choice` |
| 23 | Ghi lựa chọn rồi xếp tin vào `renter_message_queue` | `renter_offers.py` | `test_compare_contact.py::nobody_is_told_anything` |
| 24 | Ghi từng mã, gặp mã lạ mới dừng | `renter_offers.py` | `test_compare_contact.py::one_unknown_key_refuses_the_whole_list` |
| 25 | Gửi lại ghi đè `created_at` | `db/renter.py` | `test_compare_contact.py::sending_twice_changes_nothing` |
| 26 | Bỏ kiểm `expires_at`, chỉ xem cột trạng thái | `renter_offers.py` | `test_compare_api.py::request_past_its_seven_days_is_view_only...` |
| 27 | Tuyến thiếu `role="renter"` | `webapp/server.py` | `test_compare_auth.py::the_three_routes_exist_with_role_renter`, `::broker_ticket_is_refused...` |
| 28 | Người lạ trả 403 thay vì 404 | `webapp/api_renter.py` | `test_compare_auth.py::a_stranger_and_a_missing_request_get_the_same_answer` |
| 29 | `cheaper_by_vnd` so giá theo tên toà nhà | `renter_offers.py` | `test_compare_cheaper.py::the_function_answers_none_in_this_lane...`, `::there_is_one_function...` |
| 30 | `offer_cheaper` hoặc `offer_row_negotiate` luôn nằm trong `texts` | `renter_offers.py` | `test_compare_cheaper.py::when_none_not_one_word_of_the_sentence_gets_out` |
| 31 | Chỉ `rented` và `deleted` coi là mờ, các trạng thái khác của bảng 1.4 vẫn còn hàng | `renter_offers.py` | `test_compare_more.py::every_other_status_is_dim[...]` |
| 32 | `uncertain` hoặc `active` có giá bị coi là mờ | `renter_offers.py` | `test_compare_more.py::uncertain_and_active_with_a_price_are_still_live[...]` |
| 33 | Căn đã xoá khỏi DB hiện lên (hoặc làm trang lỗi) thay vì ẩn | `renter_offers.py`, `db/match.py` | `test_compare_more.py::a_home_whose_row_is_gone_from_the_database_is_hidden` |
| 34 | `count` của khối đếm cả căn mờ | `renter_offers.py` | `test_compare_more.py::a_gone_home_is_not_in_the_count_of_its_block` |
| 35 | Tiêu đề in `building_name` gốc khi không có trong danh mục ("A1502", "B12") | `renter_offers.py` | `test_compare_more.py::a_name_outside_the_catalogue_is_never_printed[...]` |
| 36 | Khớp danh mục thì in chữ gốc thay vì tên chuẩn ("Monarchy A1502") | `renter_offers.py` | `test_compare_more.py::junk_next_to_a_catalogue_name_is_dropped` |
| 37 | Tên rỗng cho tiêu đề rỗng | `renter_offers.py` | `test_compare_more.py::an_empty_name_gives_type_and_area[...]` |
| 38 | Môi giới khoá tài khoản vẫn hiện hoặc vẫn tính vào `summary`, `best` | `renter_offers.py`, `db/match.py` | `test_compare_more.py::a_locked_account_disappears_with_no_reason_given` |
| 39 | POST nhận mã của môi giới khoá tài khoản, hoặc trả lý do khác mã lạ | `renter_offers.py` | `test_compare_more.py::choosing_a_locked_account_is_refused_like_an_unknown_key` |
| 40 | Phạt 7 ngày làm môi giới biến mất hoặc không chọn được | `renter_offers.py` | `test_compare_more.py::the_seven_day_penalty_does_not_hide_the_broker` |

| R1 | Bỏ giới hạn 2 lý do (`[:2]`) | `renter_offers.py` | `test_compare_fit_reason.py::at_most_two_reasons_even_when_four_criteria_fail` |
| R2 | Đảo thứ tự lý do: tiêu chí "phải hỏi" (0,5) xếp trước "chưa khớp" (0) | `renter_offers.py` | `test_compare_fit_reason.py::gaps_equal_the_unmet_criteria_of_fit_criteria_for_every_home`, `::at_most_two_reasons_even_when_four_criteria_fail` |
| R3 | Hiện lý do cả khi 5/5 (bỏ trần 4 và bỏ nhánh `score == 5`); chồng lấn với #1 nên không tính là bắt độc lập | `renter_offers.py` | `test_compare_fit_reason.py::a_full_five_shows_no_reason`, `::a_full_five_home_shows_no_reason_on_the_page` |
| R4 | Lấy nhầm tiêu chí `fit == 1` (đã đạt) làm lý do (`<= 1`) | `renter_offers.py` | `test_compare_fit_reason.py::gaps_equal_the_unmet_criteria_of_fit_criteria_for_every_home`, `::a_full_five_shows_no_reason` |
| R5 | Trạng thái "phải hỏi" đổi thành "chưa khớp" (`state = "miss"` cho mọi dòng) | `renter_offers.py` | `test_compare_fit_reason.py::missing_data_reads_as_ask` |
| R6 | Biểu thức `blocked` trong `public_broker_name` chỉ còn `@`: từ có `.`, `/`, `http`, `www` không bị bỏ nữa. Ba lớp lọc khác vẫn chạy (từ có chữ số, từ có `:`, tên mạng), nên chỉ link không có `:` và không chứa tên mạng mới lọt | `renter_offers.py` | `test_compare_gate_new.py::a_broker_name_cannot_carry_a_contact_link` |
| R7 | Không xoá `saveError` khi lưu thành công | `webapp/static/v2/pages-offers.js` | `test_compare_round4.py::test_a_retry_that_saves_removes_the_error_strip` |
| R8 | Bỏ lọc từ chứa chữ số (hoặc từ sau `zalo`/`fb`/`ig`/`tele`) trong tên môi giới | `renter_offers.py` | `test_compare_round4.py::test_no_digit_reaches_the_renter_from_a_broker_name`, `::test_no_account_name_reaches_the_renter_from_a_broker_name` |
| R9 | Trạng thái mạng lỗi lấy chữ từ cuộc gọi vừa hỏng (không có chữ dự phòng) | `webapp/static/v2/pages-offers.js` | `test_compare_round4.py::test_main_screen_with_no_network_has_words_and_a_labelled_button`, `::test_detail_screen_with_no_network_has_words_and_a_labelled_button` |

Chạy: `python D:\TrueNest\TrueNestAssistant\.coord\clientbot\run_mutations_compare.py --only R1,R2,R3,R4,R5,R6` (baseline chỉ chạy cho bộ test của đột biến được chọn).

Đột biến giao diện (nếu còn thời gian ở vòng chốt, tính thêm ngoài 40): bỏ chừa chỗ nút đáy thì đỏ `test_compare_ui.py::the_bottom_button_never_covers_the_last_content`; bỏ `sticky` thì đỏ `::the_table_scrolls_inside_its_own_box_with_the_label_column_pinned`.

Kết quả đo vòng 4 (51 đột biến): 49 bị bắt, 2 sống.
- **19 là đột biến tương đương.** `public_broker_name` bỏ mọi từ có chữ số (`isdigit`, gồm số toàn khổ, số Ả Rập, số mũ), mọi từ có `:`, `@`, `.`, `/` rồi mới tới `redact_phones`. Đã thử 17 đầu vào gồm số tách rời, có dấu chấm, toàn khổ, dính chữ, chèn ký tự rộng 0: kết quả có và không có `redact_phones` giống hệt. Lưu ý riêng: số đọc bằng chữ ("không chín không một...", "zero nine zero...") vẫn lọt qua cả hai, vì `redact_phones` cũng không che.
- **R7 sống, không phải tương đương trọn vẹn.** `confirmContact` đã đặt `saveError = null` khi mở tờ xác nhận và tích đã xoá lỗi, nên ở mọi luồng bấm thường, bỏ dòng này không đổi gì. Chỉ khác khi chạm đúp nút Xác nhận mà lần đầu hỏng, lần hai lưu được: cổng đo trên Chromium, có dòng thì không còn dải lỗi, bỏ dòng thì dải đỏ nằm cạnh dải xanh. Sản phẩm đúng; thiếu một test chạm đúp.
- **R9 bị bắt sau khi siết test** (10 đỏ của 45): hai test giờ đo riêng thẻ `<p>` trong `.offers-state`, nhãn nút không còn được tính. Trước khi siết nó sống vì nhãn "Thử lại" đủ làm đạt dù đoạn chữ lỗi rỗng.
