# FEETOGGLE — đột biến và test bắt

Chạy: `python -m pytest tests/acceptance/feetoggle -q --timeout=120 -p no:cacheprovider`.
Mỗi đột biến làm trên bản code đã xong (mọi test xanh), chạy lại thư mục, phải có ít nhất một test đỏ, rồi hoàn lại.

| # | Đột biến | Test bắt (tệp::tên) |
|---|---|---|
| M1 | G1: bỏ kiểm `fee_enforced()` trong `write_core.submit_listing` (luôn giữ nháp khi nợ) | debt::test_switch_off_an_overdue_fee_does_not_block_or_remind, debt::test_switch_off_then_on_again_blocks_again |
| M2 | G1: kiểm ngược (chỉ giữ nháp khi công tắc TẮT) | debt::test_switch_on_an_overdue_fee_blocks_and_reminds, debt::test_switch_off_… |
| M3 | G2: `debt_refusal` bỏ kiểm công tắc | debt::test_switch_off_an_overdue_fee_does_not_block_or_remind |
| M4 | G3: `broker_terms.fee_overdue` bỏ kiểm công tắc | debt::test_switch_off_… (can_receive_truenest_clients, terms_payload.fee_overdue) |
| M5 | G3 sửa nhầm chỗ: đặt kiểm công tắc vào `db.deals.overdue_fees` thay vì `broker_terms.fee_overdue` | debt::test_switch_off_the_debt_still_shows_in_overdue_fees_and_unpaid_deals, debt::test_api_pay_says_whether_the_fee_is_enforced[False] (count phải còn 1) |
| M6 | G4: `ops_signals_money.fee_overdue` bỏ kiểm công tắc | debt::test_switch_off_an_overdue_fee_does_not_block_or_remind |
| M7 | G5: `get_pay` trả `"enforced": True` cố định | debt::test_api_pay_says_whether_the_fee_is_enforced[False] |
| M8 | pages-pay.js: bỏ điều kiện `enforced` ở một trong hai mệnh đề «giữ ở nháp» | debt::test_pay_page_shows_the_held_draft_clause_only_when_enforced (KIỂM NGUỒN) |
| M9 | `plan_note_vi` luôn có câu phí | status::test_switch_off_plan_note_has_no_fee_promise_but_keeps_the_premium_sentence, status::test_trial_mode_with_switch_on_… |
| M10 | `plan_note_vi` dùng `fee_enforced()` thay `fee_charging_now()` (quên dùng thử) | status::test_trial_mode_with_switch_on_is_not_charging_and_hides_the_fee_sentence |
| M11 | `fee_enforced()` = `fee_charging_now()` (xét cả dùng thử) | status::test_fee_enforced_follows_only_the_switch |
| M12 | `fee_started_at` lấy dòng bật ĐẦU TIÊN thay vì mới nhất / không trả None khi tắt | status::test_fee_started_at_is_the_newest_audit_row_that_turned_the_switch_on |
| M13 | Gửi tin báo cả khi bật→bật (bỏ điều kiện giá trị cũ false) | switch::test_switching_on_when_already_on_or_switching_off_sends_nothing |
| M14 | Gửi tin báo cả khi tắt (bỏ điều kiện giá trị mới true) | switch::test_switching_on_when_already_on_or_switching_off_sends_nothing, switch::test_reset_to_default_off_sends_nothing |
| M15 | Tin báo gửi mọi broker (bỏ lọc `broker_terms_acceptance`) hoặc không DISTINCT | switch::test_switching_on_queues_one_notice_per_agreed_broker_with_the_rate_and_a_button, switch::test_non_agreed_broker_gets_no_notice |
| M16 | `fee_on_text` viết cứng «30%» / sai đại từ / sai định dạng ngày | switch::test_switching_on_queues_… (25), switch::test_c3_notice_text_and_button_are_verbatim, switch::test_c3_fee_on_text_function_fills_the_blanks |
| M17 | Thiếu `reply_markup` (nút /v3/terms) trong payload | switch::test_switching_on_queues_…, switch::test_c3_notice_text_and_button_are_verbatim |
| M18 | `fee_enforced` có cache riêng trong tiến trình (không qua `settings.get`) | switch::test_fee_enforced_sees_another_process_write_after_the_cache_window |

Ghi chú: các test «khoá hành vi có sẵn» (đã xanh trước khi có code) chủ yếu bắt M5 và các đột biến làm hỏng
DEBTGATE/DEAL30/ADMINCFG trong lúc sửa (vd bật lên truy thu deal `switch_off`, mất dòng nhật ký).
