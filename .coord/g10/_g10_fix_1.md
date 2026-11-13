# G10-1 — lượt 1

| tệp | dòng | nhãn scan | hành động | lý do |
|---|---:|---|---|---|
| test_remind_digests.py | 86–87, 210, 250–253 | B/A | nới | ngày lấy từ clock giả; kiểm tên tin/slot nghĩa |
| test_remind_viewings.py | 70, 107, 117, 210, 229 | A | nới | kiểm giờ, đơn vị, loại lỗi và feedback; không snapshot câu |
| test_viewing_parity.py | 148, 164, 188, 367, 388, 407 | A | nới | kiểm sự kiện/loại trạng thái, giữ số 3 căn theo luật |
| test_client_request_movein.py | 21–23, 29–31 | B | nới | truyền `reference_time` VN giả, không dùng ngày máy |
| test_required_listing_specs.py | 223, 261, 433–440 | C | nới | bỏ tổng số không có spec; thêm guard assert có thể fail |
| test_deal_edit_bot.py | 109–113 | B | giữ/nới | tháng lấy từ clock VN giả; callback contract giữ |
| test_deal_edit_web.py | 120–124 | A | nới | tách recipient/text/parse_mode; text lấy shared map |

Số bài collect trước/sau: **114 / 114**. Không sửa code sản phẩm; không skip/xfail.

| tệp | đột biến tạm thời vào sản phẩm | bài đỏ |
|---|---|---|
| remind_digests | `_morning` trả `None` | `test_listing_age_uses_confirmed_at_not_updated_at` |
| remind_viewings | `_pre_text` trả `mutated` | `test_viewing_reminder_shows_vietnam_time_not_host_time` |
| viewing_parity | `close_viewing` trả kind giả | `test_cancel_by_bot_button_and_web_route_keeps_the_rows_as_cancelled` |
| client_request_movein | `_move_in_iso` trả `None` | `test_move_in_phrases_are_iso_and_use_vietnam_date` |
| required_listing_specs | `normalize_available_from` trả `None` | `test_post_parser_reads_date_after_trong_and_dau_thang_forms` |
| deal_edit_bot | mutation guard hiện hữu | `test_mutation_code_mismatch_turns_edit_card_route_red` (guard đỏ) |
| deal_edit_web | `_notify_admin_from_audit` gửi text/parse_mode giả | `test_bot_admin_path_keeps_the_shared_builder_text` |

Lệnh từng tệp: `python -m pytest <file> -q`; theo danh sách tệp: **19, 15, 16, 5, 39, 11, 9 passed**.
Lệnh nhóm: `python -m pytest tests/test_remind_digests.py tests/test_remind_viewings.py tests/test_viewing_parity.py tests/test_client_request_movein.py tests/test_required_listing_specs.py tests/test_deal_edit_bot.py tests/test_deal_edit_web.py -q` — **114 passed**.

Pregate `python scripts/dev/pregate.py --base 4a118ce`:
PASS C1; PASS C2 (5/11/9/19/15/39/16); PASS C3; PASS C4; PASS C5; PASS C6; SKIP C7 (no claims); PASS C8; PASS C9.

## Vòng 2

| tệp | dòng | nhãn scan | hành động | lý do |
|---|---:|---|---|---|
| test_remind_digests.py | 210 | A | giữ `quá 14 ngày` + tên tin | đây là hai mảnh nghĩa, không phải câu trang trí |
| test_remind_viewings.py | 107, 117, 210 | A | giữ `40 phút`, `và 2 căn nữa`, `Lịch xem` + `không còn` | giữ số/nhãn và ý phủ định |
| test_required_listing_specs.py | 223, 261 | C | kiểm recipient, nội dung/loại tin và tin sai loại | không chỉ kiểm số lượng |
| test_client_request_movein.py | 7–31 | B | khôi phục monkeypatch `vntime.now`, assert từng câu | kiểm đường mặc định theo giờ VN |
| test_required_listing_specs.py | 439–445 | C | khôi phục assert từng field + thông điệp | lỗi chỉ đúng field hỏng |

Collect mục tiêu trước/sau: 78 / 78; collect đủ 7 tệp: 114 / 114.

| tệp | đột biến tạm trong sản phẩm | bài đỏ |
|---|---|---|
| remind_digests | `REFRESH_AFTER_DAYS = 15` | `test_listing_age_uses_confirmed_at_not_updated_at` |
| remind_viewings | `len(values) - 2` | `test_pre_reminder_lists_three_and_more_and_uses_broker_pronoun` |
| required_listing_specs | nhóm 2 câu bị thay bằng `pet_policy` | `test_first_two_question_group_stays_active_until_both_answers_in_any_tap_order` |
| client_request_movein | mặc định cộng 1 ngày trong `_vn_date` | `test_move_in_phrases_are_iso_and_use_vietnam_date` |

Sau hoàn nguyên: 4 tệp mục tiêu **78 passed**; từng tệp: **19, 15, 39, 5 passed**. Không commit; diff stat không có tệp sản phẩm.

Pregate cuối `python scripts/dev/pregate.py --base 4a118ce`: PASS C1; PASS C2; PASS C3; PASS C4; PASS C5; PASS C6; SKIP C7; PASS C8; PASS C9.
