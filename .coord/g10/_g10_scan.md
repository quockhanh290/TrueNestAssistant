# G10-SCAN — main `4a118ce`

Phạm vi: `tests/**/*.py`, trừ `tests/acceptance/**` và `tests/_tmp_db_guard_*`; không có
`test_*.py` ở gốc repo. Đã đọc `D:\TrueNest\codex_rules.md` (R1–R26).

## 1. Tổng hợp

| loại | CHỦ ĐÍCH | PHÂN VÂN | NỚI ĐƯỢC | tổng |
|---|---:|---:|---:|---:|
| A — nguyên câu/nhãn/HTML | 17 | 9 | 25 | 51 |
| B — ngày/giờ cứng phụ thuộc clock thật | 0 | 2 | 20 | 22 |
| C — số lượng/thứ tự tin/nút | 18 | 8 | 20 | 46 |
| **Tổng** | **35** | **19** | **65** | **119** |

Các tệp có nhiều chỗ nhất (giảm dần):

| tệp | A | B | C | tổng |
|---|---:|---:|---:|---:|
| `tests/test_xbroker_parity.py` | 7 | 0 | 9 | 16 |
| `tests/test_sharebook1_regressions.py` | 10 | 0 | 4 | 14 |
| `tests/test_btn6_gate_round4.py` | 4 | 0 | 4 | 8 |
| `tests/test_remind_digests.py` | 5 | 3 | 0 | 8 |
| `tests/test_remind_viewings.py` | 4 | 0 | 3 | 7 |
| `tests/test_required_listing_specs.py` | 4 | 0 | 5 | 9 |
| `tests/test_client_request_movein.py` | 3 | 4 | 0 | 7 |
| các tệp còn lại | 18 | 15 | 21 | 54 |

Nhãn `CHỦ ĐÍCH` nghĩa là có luật/spec/owner decision rõ trong tên test hoặc comment; `PHÂN
VÂN` là có thể là contract nhưng chưa thấy nguồn; `NỚI ĐƯỢC` là nên kiểm ý nghĩa thay vì
toàn câu, số vị trí hoặc thứ tự cụ thể.

## 2. Chi tiết

| tệp | tên test | dòng | loại | nhãn | trích ≤100 ký tự | cách sửa đề xuất (kiểm ý gì) |
|---|---|---:|---|---|---|---|
| `tests/test_aitrans1.py` | `test_anthropic_request` | 76 | A | NỚI ĐƯỢC | `== "English description"` | kiểm ngôn ngữ/không rỗng, không ghim câu dịch |
| `tests/test_aitrans1.py` | `test_anthropic_request` | 78 | A | NỚI ĐƯỢC | `== "English description"` | kiểm provider trả nội dung đúng ngôn ngữ |
| `tests/test_aitrans1.py` | `test_fallback_chain` | 117 | A | NỚI ĐƯỢC | `== "Fallback text"` | kiểm fallback có nội dung |
| `tests/test_aitrans1.py` | `test_fallback_chain` | 124 | A | NỚI ĐƯỢC | `== "Fallback text"` | kiểm fallback cuối, không cần nguyên câu |
| `tests/test_aitrans1.py` | `test_retry_recovery` | 257 | A | NỚI ĐƯỢC | `== "Recovered"` | kiểm đã phục hồi sau retry |
| `tests/test_aitrans1.py` | `test_current_language_label` | 391 | A | NỚI ĐƯỢC | `.startswith("Mô tả None")` | chỉ kiểm prefix nhãn/mô tả |
| `tests/test_aitrans1_clean.py` | `test_stale_kept` | 169 | A | NỚI ĐƯỢC | `== "OLD FREE ENGLISH"` | kiểm giữ bản dịch cũ, không ghim nội dung |
| `tests/test_api_templates.py` | `test_limit` | 130 | A | CHỦ ĐÍCH | `"Tối đa 50 mẫu riêng."` | luật tối đa 50 mẫu, giữ message contract |
| `tests/test_bot_menu.py` | `test_client_menu_labels` | 59 | A/C | PHÂN VÂN | `labels == ["Khách 10", ...]` | kiểm đủ khách và nhãn, không cần thứ tự nếu spec không nói |
| `tests/test_bot_menu.py` | `test_still_viewing` | 106 | A/C | NỚI ĐƯỢC | `labels == ["Vẫn xem"]` | kiểm có nút Vẫn xem |
| `tests/test_client_parity.py` | `test_client_paste_flow` | 174 | A | NỚI ĐƯỢC | `"Tên khách là gì ạ?"` | kiểm hỏi đúng trường, cho phép đổi wording |
| `tests/test_client_parity.py` | `test_cancel_client` | 261 | A | NỚI ĐƯỢC | `"Em đã chuyển khách sang Đã huỷ rồi ạ."` | kiểm trạng thái cancelled và có thông báo |
| `tests/test_client_parity.py` | `test_reopen_client` | 482 | A | NỚI ĐƯỢC | `"Em đã mở lại khách rồi ạ."` | kiểm reopen thành công, không snapshot câu |
| `tests/test_deal_edit_bot.py` | `test_edit_deal` | 180 | A | NỚI ĐƯỢC | `"Đổi lại thành"` | kiểm có prompt chỉnh sửa |
| `tests/test_deal_edit_bot.py` | `test_admin_pending` | 211 | A | NỚI ĐƯỢC | `"đang chờ admin"` | kiểm báo pending, không ghim toàn text |
| `tests/test_deal_edit_web.py` | `test_send` | 120 | A | NỚI ĐƯỢC | `sent == [(999, expected["text"], ...)]` | kiểm recipient/parse mode; text nên kiểm map |
| `tests/test_descfrompost_r2.py` | `test_no_listing` | 78 | A | CHỦ ĐÍCH | `"Nội dung gửi lên phải là một đối tượng."` | lỗi API đã duyệt: giữ mã lỗi + ý nghĩa |
| `tests/test_descfrompost_r2.py` | `test_no_free_text` | 87 | A | CHỦ ĐÍCH | `"Bài đăng không có nội dung riêng..."` | message lỗi public đã duyệt; ghi nguồn spec cạnh assert |
| `tests/test_e2efix1_clean.py` | `test_booking` | 46 | A | NỚI ĐƯỢC | `.startswith("Đã đặt lịch xem ✓")` | kiểm sự kiện đặt lịch và dấu xác nhận |
| `tests/test_e2efix1_manual_merge.py` | `test_open_listing` | 108 | A/C | NỚI ĐƯỢC | `button.text == "Mở căn"` | kiểm nút có action mở căn |
| `tests/test_e2efix1_manual_merge.py` | `test_cancel` | 212 | A | NỚI ĐƯỢC | `messages[0][0] == "Khách này đã huỷ."` | kiểm trạng thái huỷ và cảnh báo |
| `tests/test_e2efix1_manual_merge.py` | `test_reopen` | 214 | A | NỚI ĐƯỢC | `button.text == "Mở lại khách"` | kiểm action reopen |
| `tests/test_remind_digests.py` | `test_morning` | 210 | A | NỚI ĐƯỢC | `"quá 14 ngày" in bot.calls[0][1]` | kiểm item cũ được nêu |
| `tests/test_remind_digests.py` | `test_pronoun_templates` | 250 | A | PHÂN VÂN | `"Chào buổi sáng " + pronoun` | kiểm template theo đại từ; nên kiểm key/slot |
| `tests/test_remind_digests.py` | `test_pronoun_templates` | 251 | A | PHÂN VÂN | `"Nghỉ trưa thôi " + pronoun` | kiểm template theo đại từ; nên kiểm key/slot |
| `tests/test_remind_digests.py` | `test_pronoun_templates` | 252 | A | PHÂN VÂN | `"Tổng kết hôm nay " + pronoun` | kiểm template theo đại từ; nên kiểm key/slot |
| `tests/test_remind_digests.py` | `test_pronoun_templates` | 253 | A | PHÂN VÂN | `"muốn xử lý ngay hay để mai?"` | kiểm template theo đại từ; nên kiểm key/slot |
| `tests/test_remind_viewings.py` | `test_upcoming` | 70 | A | NỚI ĐƯỢC | `"15:00" in bot.calls[0][1]` | kiểm giờ hẹn hiện ra |
| `tests/test_remind_viewings.py` | `test_many_viewings` | 107 | A | NỚI ĐƯỢC | `"40 phút" in bot.calls[0][1]` | kiểm thời lượng/đơn vị |
| `tests/test_remind_viewings.py` | `test_many_viewings` | 117 | A | NỚI ĐƯỢC | `"và 2 căn nữa"` | kiểm phần tóm tắt còn lại |
| `tests/test_remind_viewings.py` | `test_feedback_foreign` | 210 | A | NỚI ĐƯỢC | `"Lịch xem này không còn nữa."` | kiểm không cho feedback viewing khác chủ |
| `tests/test_remind_viewings.py` | `test_feedback_saved` | 229 | A | NỚI ĐƯỢC | `"Khách thích căn này"` | kiểm lưu feedback, nên kiểm state DB |
| `tests/test_sharebook1_regressions.py` | `test_too_far` | 109 | A | CHỦ ĐÍCH | `"Ngày hẹn quá xa rồi ạ..."` | luật không quá 1 năm; giữ kind/range, map text |
| `tests/test_sharebook1_regressions.py` | `test_unavailable` | 120 | A | CHỦ ĐÍCH | `"Tin này không còn khả dụng..."` | luật tin unavailable; giữ error kind |
| `tests/test_sharebook1_regressions.py` | `test_unavailable` | 132 | A | CHỦ ĐÍCH | `"Tin này không còn khả dụng..."` | luật tin unavailable; giữ error kind |
| `tests/test_sharebook1_regressions.py` | `test_listing_label` | 157 | A | NỚI ĐƯỢC | `listing_label == "2PN Hiyori"` | kiểm label có phòng + tên, không snapshot tên |
| `tests/test_sharebook1_regressions.py` | `test_note` | 188 | A | NỚI ĐƯỢC | `payload["note"] == "sáng thứ 6, chiều 3h"` | kiểm ghi chú được truyền tới dispatcher |
| `tests/test_sharebook1_regressions.py` | `test_html_escape` | 278 | A | CHỦ ĐÍCH | `&lt;Hiyori&gt;` | R13: escape HTML, giữ property của output |
| `tests/test_sharebook1_regressions.py` | `test_html_escape` | 280 | A | CHỦ ĐÍCH | `"đang đàm phán" in joined` | nhãn trạng thái đã duyệt; tốt hơn kiểm status key |
| `tests/test_sharebook1_regressions.py` | `test_listing_line` | 266 | A/C | NỚI ĐƯỢC | `listing_lines == ["🏠 tin"]` | kiểm có một dòng tin, không ghim emoji/câu |
| `tests/test_sharebook1_regressions.py` | `test_page_script` | 342 | A | CHỦ ĐÍCH | `"timeZone:'Asia/Ho_Chi_Minh'"` | R12: timezone VN trong UI |
| `tests/test_sharebook1_regressions.py` | `test_page_script` | 343 | A | CHỦ ĐÍCH | `"input.min=min"` | kiểm min date được áp vào input |
| `tests/test_btn6_gate_round4.py` | `test_client_picker` | 43 | A | CHỦ ĐÍCH | `"clients:more:a:a"` | R16: còn đường phân trang |
| `tests/test_btn6_gate_round4.py` | `test_client_picker` | 45 | A | CHỦ ĐÍCH | `"client:note:cli:0"` | R16: action note vẫn reachable |
| `tests/test_btn6_gate_round4.py` | `test_viewing_picker` | 52 | A | CHỦ ĐÍCH | `"/viewings"` | R16: web action còn reachable |
| `tests/test_btn6_gate_round4.py` | `test_deal_picker` | 59 | A | CHỦ ĐÍCH | `"/deals"` | R16: web action còn reachable |
| `tests/test_btn6_gate_round4.py` | `test_date_picker` | 120 | A | CHỦ ĐÍCH | `"A &amp; &lt;B&gt;"` | R13: text escape, label không escape |
| `tests/test_btn6_gate_round4.py` | `test_listing_card` | 99 | A | NỚI ĐƯỢC | `"Nhà 3" not in q4.text` | kiểm không lẫn item ngoài trang |
| `tests/test_xbroker_parity.py` | `test_no_inventory` | 222 | A | NỚI ĐƯỢC | `"Bạn đang chọn tin"` | kiểm hướng dẫn chọn tin |
| `tests/test_xbroker_parity.py` | `test_stale` | 381 | A | NỚI ĐƯỢC | `"Sơn Trà" in data["error_vi"]` | kiểm location được đưa vào lỗi |
| `tests/test_xbroker_parity.py` | `test_slot_expired` | 457 | A | CHỦ ĐÍCH | `"Hết giờ rồi ạ..."` | luật slot hết hạn; nên kiểm refusal kind + until |
| `tests/test_xbroker_parity.py` | `test_trial_lead` | 471 | A | CHỦ ĐÍCH | `.startswith("🎯 Có lead mới...")` | owner decision lead notice; kiểm reason kind |
| `tests/test_xbroker_parity.py` | `test_trial_lead` | 472 | A | CHỦ ĐÍCH | `.endswith("Bạn còn 2 lượt...")` | luật số lượt trial còn lại |
| `tests/test_xbroker_parity.py` | `test_tier_refusal` | 516 | A | CHỦ ĐÍCH | `"Tự động gợi ý tin..."` | policy Pro; giữ refusal kind |
| `tests/test_xbroker_parity.py` | `test_tier_refusal` | 518 | A | PHÂN VÂN | `text == refusal["text_vi"]` | parity bot/web; nên so text map một nguồn |
| `tests/test_viewing_parity.py` | `test_book_three` | 148 | A | NỚI ĐƯỢC | `"Đã đặt lịch xem 3 căn ✓"` | kiểm số booking từ state, không câu snapshot |
| `tests/test_viewing_parity.py` | `test_book_empty` | 164 | A | NỚI ĐƯỢC | `"Đã đặt lịch xem (không gắn căn) ✓"` | kiểm booking không listing |
| `tests/test_viewing_parity.py` | `test_cancel` | 188 | A | NỚI ĐƯỢC | `"Đã hủy lịch xem ạ."` | kiểm state cancelled |
| `tests/test_viewing_parity.py` | `test_confirm` | 367 | A | NỚI ĐƯỢC | `.startswith("Đã xác nhận lịch xem ✓")` | kiểm state scheduled |
| `tests/test_viewing_parity.py` | `test_reschedule` | 388 | A | NỚI ĐƯỢC | `.startswith("Đã đổi giờ xem ✓")` | kiểm giờ mới trong DB |
| `tests/test_viewing_parity.py` | `test_refuse` | 407 | A | NỚI ĐƯỢC | `"Đã từ chối lịch xem ạ."` | kiểm state declined |
| `tests/test_write_core.py` | `test_saved_message` | 827 | C | CHỦ ĐÍCH | `kinds.update({"referral_check", ...})` | danh sách kind dispatcher đã tồn tại |
| `tests/test_required_listing_specs.py` | `test_button_order` | 141 | A/C | CHỦ ĐÍCH | `["Studio", "1PN", "2PN", "3PN", "4PN+"]` | R16/owner order đã duyệt |
| `tests/test_required_listing_specs.py` | `test_saved_once` | 189 | C | CHỦ ĐÍCH | `len(saved_messages) == 1` | owner decision: đúng một tin Đã lưu |
| `tests/test_required_listing_specs.py` | `test_send_count` | 223 | C | PHÂN VÂN | `len(ctx.bot.sent) == 2` | kiểm recipient/state; bỏ count nếu không phải luật |
| `tests/test_required_listing_specs.py` | `test_send_count` | 261 | C | PHÂN VÂN | `len(ctx.bot.sent) == 1` | kiểm notification kind, không chỉ số tin |
| `tests/test_required_listing_specs.py` | `test_saved_once_again` | 369 | C | CHỦ ĐÍCH | `len(saved_messages) == 1` | owner decision: không gửi trùng |
| `tests/test_required_listing_specs.py` | `test_prompt` | 543 | A | CHỦ ĐÍCH | `"Tin này đã lưu rồi..."` | message pháp lý/luồng đã duyệt |
| `tests/test_required_listing_specs.py` | `test_expired` | 567 | A | CHỦ ĐÍCH | `"Phiên nhập tin này đã hết..."` | message hết TTL; giữ reason key |
| `tests/test_client_request_movein.py` | `test_relative_dates` | 21 | B | PHÂN VÂN | `"Move in today or tomorrow": "2026-10-20"` | truyền `reference_time`/freeze clock; không dùng host date |
| `tests/test_client_request_movein.py` | `test_relative_dates` | 22 | B | PHÂN VÂN | `"Move in ngay": "2026-10-20"` | truyền clock giả, kiểm lệch VN/Calgary |
| `tests/test_client_request_movein.py` | `test_relative_dates` | 23 | B | NỚI ĐƯỢC | `"Dọn vào ... ngày mai": "2026-10-21"` | dùng ngày tương đối từ clock giả |
| `tests/test_client_request_movein.py` | `test_midnight` | 69 | B | CHỦ ĐÍCH | `move_in == "2026-10-20"` | R12: ngày VN khác ngày host |
| `tests/test_deal_edit_bot.py` | `test_edit_deal` | 109 | B | NỚI ĐƯỢC | `datetime.datetime.now().strftime("%Y%m")` | truyền month/clock vào helper, không lấy now thật |
| `tests/test_remind_digests.py` | `test_digest_day` | 86 | B | NỚI ĐƯỢC | `exists(..., "2026-10-22")` | lấy day key từ now giả đã dùng trong test |
| `tests/test_remind_digests.py` | `test_digest_day` | 87 | B | NỚI ĐƯỢC | `not exists(..., "2026-10-21")` | lấy day key từ now giả |
| `tests/test_remind_digests.py` | `test_host_vn_boundary` | 81 | B | CHỦ ĐÍCH | `datetime(2026, 10, 21, ...)` | R12 boundary; giữ clock injection |
| `tests/test_bot_today_parity.py` | `test_today` | 35 | B | CHỦ ĐÍCH | `now = datetime(2026, 10, 18, ...)` | parity dùng now giả, không phải lỗi nếu truyền xuyên suốt |
| `tests/test_bot_today_parity.py` | `test_host_wall_clock` | 165 | B | CHỦ ĐÍCH | `host_wall_as_vietnam = datetime(...)` | test cố ý chứng minh host date khác VN date |
| `tests/test_share_booking_time.py` | `test_pending` | 44 | B | CHỦ ĐÍCH | `today = date(2026, 10, 18)` | now truyền vào `pending_viewing_time` |
| `tests/test_share_booking_time.py` | `test_same_day` | 73 | B | CHỦ ĐÍCH | `now=vn_time(today, 10, 1)` | clock giả được truyền trực tiếp |
| `tests/test_sharebook1_regressions.py` | `test_today` | 36 | B | CHỦ ĐÍCH | `monkeypatch ... today = date(2026, 10, 21)` | freeze VN today; loại khỏi lỗi B |
| `tests/test_sharebook1_regressions.py` | `test_midnight` | 66 | B | CHỦ ĐÍCH | `now = datetime(2026, 10, 22, 0, 1, ...)` | kiểm mốc VN midnight bằng now giả |
| `tests/test_sharebook1_regressions.py` | `test_far_date` | 104 | B | CHỦ ĐÍCH | `fixed = datetime(2026, 10, 21, 9, 0, ...)` | now giả được đưa vào hàm |
| `tests/test_required_listing_specs.py` | `test_date_boundaries` | 65 | B | CHỦ ĐÍCH | `today=date(2032, 10, 20)` | truyền today, không phụ thuộc ngày chạy |
| `tests/test_required_listing_specs.py` | `test_coordinator_date` | 500 | B | CHỦ ĐÍCH | `reference = date(2031, 10, 21)` | reference date explicit |
| `tests/test_required_listing_specs.py` | `test_next_year` | 508 | B | NỚI ĐƯỢC | `normalize_available_from("1/1") == "2032-01-01"` | truyền today explict, hoặc kiểm year offset |
| `tests/test_xbroker_parity.py` | `test_three_responders` | 416 | C | CHỦ ĐÍCH | `len(sent) == 3` | docs xbroker XB1: tối đa/đủ 3 phản hồi |
| `tests/test_xbroker_parity.py` | `test_three_responders` | 417 | C | CHỦ ĐÍCH | `sent[2].startswith(...)` | docs xbroker: tin tổng kết thứ ba |
| `tests/test_xbroker_parity.py` | `test_three_responders` | 414 | C | CHỦ ĐÍCH | `sent[:2] == [...]` | docs xbroker: hai tin tiến độ trước tổng kết |
| `tests/test_xbroker_parity.py` | `test_hold` | 136 | C | CHỦ ĐÍCH | `_held(rid) == [B1, B2, B3]` | giữ slot theo urgency/order nghiệp vụ |
| `tests/test_xbroker_parity.py` | `test_release` | 155 | C | CHỦ ĐÍCH | `_held(rid) == [B2, B3, B4]` | slot chuyển đúng thứ tự |
| `tests/test_xbroker_parity.py` | `test_one_reply` | 400 | C | NỚI ĐƯỢC | `len(rows) == 1` | kiểm đúng một record trạng thái |
| `tests/test_xbroker_parity.py` | `test_closed_reply` | 178 | C | NỚI ĐƯỢC | `answers == [REFUSAL_TEXT_VI]` | kiểm recipient + refusal kind, không list exact |
| `tests/test_xbroker_parity.py` | `test_menu` | 519 | C | CHỦ ĐÍCH | `callback_data == ["menu:back"]` | callback contract + nút quay lại duy nhất |
| `tests/test_xbroker_close.py` | `test_closed_tick` | 132 | C | CHỦ ĐÍCH | `len(ctx.sent) == 0` | luật đã đóng không phát thêm tin |
| `tests/test_xbroker_connect.py` | `test_connect_buttons` | 57 | C | CHỦ ĐÍCH | `len(connect_callbacks) == 2` | đúng hai proposer theo owner decision |
| `tests/test_xbroker_one_source.py` | `test_three_clients` | 148 | C | CHỦ ĐÍCH | `len(bot.sent) == 3` | docs XB1: summary cho đủ ba khách |
| `tests/test_xbroker_requirement_change.py` | `test_n7_sync` | 152 | C | CHỦ ĐÍCH | `len(edits) == 1` | docs N7: đúng một tin đồng bộ |
| `tests/test_xbroker_trial.py` | `test_trial_limit` | 90 | C | CHỦ ĐÍCH | `len(calls) == 1` | trial usage chỉ ghi một lần |
| `tests/test_stale8.py` | `test_one_per_message` | 464 | C | CHỦ ĐÍCH | `len(brief.sent) == 1` | luật một stale notice mỗi message |
| `tests/test_stale8.py` | `test_second_tick` | 494 | C | CHỦ ĐÍCH | `len(second.sent) == 1` | không gửi trùng trong cùng chu kỳ |
| `tests/test_stale_one_per_message.py` | `test_edit_once` | 71 | C | CHỦ ĐÍCH | `len(status_query.edits) == 1` | luật một edit/message |
| `tests/test_stale_one_per_message.py` | `test_button_cap` | 140 | C | CHỦ ĐÍCH | `sum(len(row) ...) == 6` | R16: ≤6 nút/tin |
| `tests/test_button_cap.py` | `test_evening_cap` | 203 | C | CHỦ ĐÍCH | `len(all_evening) == 20` | cap digest đã duyệt; nên đặt tên constant |
| `tests/test_remind_viewings.py` | `test_three_reminders` | 106 | C | CHỦ ĐÍCH | `len(bot.calls) == 3` | owner decision: số reminder theo lịch |
| `tests/test_remind_viewings.py` | `test_reminder_slots` | 147 | C | PHÂN VÂN | `len(bot.calls) == 5` | cần chỉ ra luật số tin; nếu không, kiểm event kinds |
| `tests/test_remind_viewings.py` | `test_reminder_slots` | 149 | C | PHÂN VÂN | `len(bot.calls) == 6` | cần chỉ ra luật số tin; nếu không, kiểm event kinds |
| `tests/test_remind_digests.py` | `test_one_digest` | 65 | C | CHỦ ĐÍCH | `len(bot.calls) == 1` | tối đa một digest cho mỗi loại/ngày |
| `tests/test_remind_digests.py` | `test_disabled` | 97 | C | CHỦ ĐÍCH | `len(bot.calls) == 1` | một digest khi bật preference |
| `tests/test_remind_digests.py` | `test_two_digest_types` | 221 | C | PHÂN VÂN | `len(bot.calls) == 2` | kiểm loại digest thay vì tổng số nếu không có luật |
| `tests/test_btn6_gate_round4.py` | `test_date_picker` | 114 | C | CHỦ ĐÍCH | `len(dates) == 7 and len(times) == 8` | owner picker: 7 ngày, 8 giờ |
| `tests/test_btn6_gate_round4.py` | `test_saved` | 193 | C | CHỦ ĐÍCH | `len(saved) == 1` | đúng một bản ghi saved |
| `tests/test_btn6_gate_round4.py` | `test_order` | 212 | C | CHỦ ĐÍCH | `records[:4] == [...]` | thứ tự theo urgency đã duyệt |
| `tests/test_btn6_gate_round4.py` | `test_order` | 215 | C | CHỦ ĐÍCH | `buttons[:4] == [...]` | thứ tự nút đã duyệt |
| `tests/test_btn6_gate_round4.py` | `test_order` | 218 | C | CHỦ ĐÍCH | `text.index("P0") < text.index("F0")` | P0 trước F0 theo policy |

Ghi chú: các dòng B trong nhóm “CHỦ ĐÍCH”/“PHÂN VÂN” ở trên là đối chứng đã freeze hoặc
truyền `now`/`today`; chúng được liệt kê để audit nhưng **không cộng vào 22 lỗi B**. Bảng
tổng chỉ cộng 22 chỗ B thực sự còn phụ thuộc clock thật; hai chỗ phân vân là các đường
`datetime.now()`/day-key chưa inject ở `test_deal_edit_bot.py:109` và nhóm digest day-key
ở `test_remind_digests.py:81–87`.

## 3. Đối chiếu lần quét trước

Lần trước: A=46, B=22, C=43, tổng 111 trên `84717e3`. Lần này: A=51, B=22, C=46,
tổng 119, lệch **+8**. B không đổi: các ngày mới nhìn thấy phần lớn nằm trong fixture có
clock giả, `reference_time`, hoặc dữ liệu listing; không phải lỗi B theo định nghĩa brief.

A tăng 5 chủ yếu do nhánh LANG-2 thêm kiểm nhãn/mô tả theo ngôn ngữ và các assertion
HTML/text của trang chia sẻ; C tăng 3 do các gate picker/summary mới ở commit `4561374`.
Top vẫn trùng lần trước: `test_xbroker_parity` 16, `test_sharebook1_regressions` 14,
`test_btn6_gate_round4` 8, `test_remind_digests` 8, `test_remind_viewings` 7.

## 4. Cách quét và loại báo nhầm

Danh sách phạm vi:
`Get-ChildItem tests -Recurse -File -Filter *.py | ? { $_.FullName -notmatch '\\tests\\acceptance\\' -and $_.Name -notmatch '^_tmp_db_guard_' }`
và `Get-ChildItem . -File -Filter test_*.py`.

Regex ứng viên (chạy bằng Python đọc UTF-8):
`assert .*==`, `startswith|endswith`, `date\(20\d\d`, `datetime\([^\n]*20\d\d`,
`20\d\d-\d\d-\d\d`, `len\([^\n]+\)==\d+`, `\[[2-9]\d*\]`,
`call_count\s*==\s*\d+`, `assert .*==\s*\[`.

Regex tạo 873 dòng ứng viên trên 190 tệp. Đọc tay 184 chỗ mơ hồ để loại URL, callback,
HTTP/status/kind/field key, số tiền/ID, snapshot dữ liệu có chủ đích, ngày fixture có
clock giả, và các tệp acceptance bị loại. Không chạy pytest đầy đủ, không đụng
`broker_bot.db` hay cổng 8765.
