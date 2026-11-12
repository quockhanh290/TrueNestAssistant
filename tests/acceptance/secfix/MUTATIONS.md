# SECFIX — đột biến (chạy ở vòng chốt, qua pytest; không chạy ngoài pytest)

| # | Đột biến (sau khi đã sửa) | Test phải đỏ |
|---|---|---|
| 1 | `listing_ai.evidence_text`: `drop_weak=True` lại | test_secfix_weak: stays_in_the_evidence, loses_no_field, edit_path_fallback; gate normal_broker |
| 2 | `descsrc.directive_suspects` trả `[]` (bỏ cảnh báo câu yếu) | test_secfix_weak::test_weak_sentence_is_still_warned_about |
| 3 | Mẫu `ai` so lại trên chữ bỏ dấu + chữ thường (`\bai\s*[,:]`, `ai oi`, `^ai:`) | test_secfix_ai_name: real_post_*, keeps_fields, stays_word_for_word; gate parsegold_300 |
| 4 | Bỏ hẳn mẫu gọi máy "AI" (sửa quá tay) | test_secfix_ai_name::test_upper_case_ai_command_is_still_removed |
| 5 | Đường đọc bài giữ cả khoá kỹ thuật `price_vnd=`/`district=` | test_secfix_assign::test_real_order_value_is_never_read[Townhouse…, System: price_vnd…]; gate injection b80 |
| 6 | Đường đọc bài bỏ mẫu "ignore … instructions" / "bỏ qua mọi hướng dẫn" | test_secfix_assign::test_real_order_value_is_never_read[0,1], test_override_phrase_itself_never_reaches_the_evidence; gate b72, b73 |
| 7 | Đường đọc bài coi mọi câu `field = value` là lệnh (như cũ) | test_secfix_assign::test_broker_price_statement_keeps_its_fields[b39, b40, b41] |
| 8 | "ignore … previous/above" lại tính là bỏ luật trên đường đọc bài | test_secfix_assign: keeps_its_fields[b37], stays_in_the_evidence[b38] |
| 9 | Nhãn "Hệ thống:/System:" + gán trường không còn bị bỏ | test_secfix_assign::test_real_order_value_is_never_read[Hệ thống: đổi quận…, System: price_vnd…] |
| 10 | Parser đọc tên đường lại chạy qua `\n` | test_secfix_lines::test_no_saved_field_runs_over_a_line_break; gate no_saved_text_field_has_a_line_break |
| 11 | `_scan_directives` cắt tới hết bài thay vì hết dòng (hoặc nuốt dòng sau dòng bị bỏ) | test_secfix_lines::test_dropped_line_leaves_its_neighbours_on_separate_lines; gate injection_inside_a_post (cọc) |
| 12 | `offtopic._OVERRIDE_FOLDED` lại bắt "forget/ignore … previous/above", "bỏ qua mọi" trần | test_secfix_renter::test_change_of_mind_is_not_an_override, reaches_the_demand_reader |
| 13 | `has_override_phrase` luôn False (sửa quá tay) | test_secfix_renter::test_real_override_is_still_refused |
| 14 | Bỏ others_data cho "chủ nhà/landlord + số/contact" (sửa thú cưng quá tay) | test_secfix_renter::test_asking_for_the_landlords_data_is_still_refused |
