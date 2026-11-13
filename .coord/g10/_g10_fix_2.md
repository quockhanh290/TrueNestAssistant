# G10-2 — lượt 2

| mục | tệp:dòng | hành động | lý do / bài đỏ khi bỏ |
|---|---|---|---|
| A1 | test_bot_menu.py:59 | nới | Luật tối đa 3 tin; `test_today_items_limit_viewings_to_three` đỏ nếu bỏ |
| C6 | test_client_parity.py:136,260 | sửa | assert phải có khả năng đỏ; các bài mutation duplicate/cancel |
| A2 | test_client_parity.py:174,262,484 | nới | kiểm đúng trường/tác vụ, không ghim nguyên câu; các test paste/cancel/reopen |
| A3 | test_e2efix1_manual_merge.py:108,214,217 | nới | kiểm action mở căn/cảnh báo/mở lại; các test manual merge tương ứng |
| A4 | test_sharebook1_regressions.py:157,268 | nới | kiểm thành phần label và fallback tin; test queued label/legacy label |
| A5 | test_xbroker_parity.py:222 | nới | kiểm hướng dẫn chọn tin; `test_web_hold_has_bot_slot_parity_and_is_idempotent` |

Các dòng giữ: toàn bộ giá trị mock tự cấp trong `test_aitrans1*`; xbroker parity dòng 518 cùng nguồn `refusal["text_vi"]`; các luật số lượng/thứ tự và contract đã duyệt.
Số bài trước/sau: 157 / 157 (collect-only).
Mutation-proof: client parity (duplicate/cancel/reopen), xbroker parity (hold/gate/tier), manual merge/share regressions; detour mới `db/today.py:208`, đổi 3→4 làm `test_today_items_limit_viewings_to_three` đỏ (4≠3), đã hoàn nguyên.

Lệnh từng tệp (BOT_DB_PATH DB mới): `pytest test_aitrans1.py` 49 passed; `aitrans1_clean.py` 6; `xbroker_parity.py` 20; `client_parity.py` 24; `sharebook1_regressions.py` 19; `e2efix1_manual_merge.py` 11; `e2efix1_clean.py` 6; `bot_menu.py` 9; `btn6_gate_round4.py` 13.
Pregate `python scripts/dev/pregate.py --base 4a118ce`: PASS C1, C2, C3, C4, C5, C8, C9; WARN C6 dòng bot_menu.py:117; SKIP C7 vì không có claims; không có FAIL.

## Vòng 2

| mục | tệp:dòng | chỉnh | lý do / bài đỏ khi bỏ |
|---|---|---|---|
| 1 | tests/test_bot_menu.py:59-61 | giữ so danh sách nhãn `Khách 10..12`, thêm dẫn `db/today.py:205-210` | đổi `db/today.py:208` `3 - reserved_slots` thành `4 - reserved_slots`; `test_today_items_limit_viewings_to_three` đỏ vì nhận lịch 10..13 |
| 2 | tests/test_e2efix1_manual_merge.py:109-111 | chữ phải có “mở”, “căn”; web_app phải trỏ cùng `lid` | đổi `feat_match.py:895-898` URL bỏ `/listings/<listing_id>`; `test_listing_report_dispatcher_sends_and_marks_sent` đỏ |
| 3 | tests/test_client_parity.py:136,260 | hoàn nguyên về `assert calls` | đổi `feat_clients.py:659` bỏ gọi `find_duplicate_clients`; `test_red_duplicate_lookup_called_by_typed_bot_and_choices_work` đỏ. Đổi `feat_clients.py:2195` bỏ `cancel_client`; `test_red_delete_bot_uses_cancel_rule_and_keeps_row` đỏ |

Đột biến cụ thể các tệp test vòng 1 còn giữ: `test_client_parity.py` — `db/client_rules.py:509` bỏ chuyển trạng thái huỷ, bài `test_red_delete_bot_uses_cancel_rule_and_keeps_row`; `db/client_rules.py:652` trả rỗng, bài `test_red_duplicate_lookup_called_by_typed_bot_and_choices_work`.
`test_sharebook1_regressions.py` — `webapp/share.py:1085` bỏ `listing_label`, bài `test_negotiating_and_deposited_listings_are_allowed_and_status_is_queued`; `db/viewings.py:92` cho phép label `?`, bài `test_legacy_label_with_unknown_name_never_prints_bare_question_mark`.
`test_xbroker_parity.py` — `feat_match.py:1095` bỏ nhánh “đang chọn tin”, bài `test_web_hold_has_bot_slot_parity_and_is_idempotent`.
`test_e2efix1_manual_merge.py` — `feat_sendclient.py` bỏ nhánh `client_cancelled` quanh dòng 639, bài `test_cancelled_s2c_snippet_applied_to_real_handler`; `feat_match.py:895` bỏ nút web_app, bài `test_listing_report_dispatcher_sends_and_marks_sent`.

Số bài collect-only trước/sau: 157 / 157. Vòng 2 không sửa tệp sản phẩm; không commit.
Pregate vòng 2: PASS C1-C5, C8-C9; C6 báo 2 dòng `assert calls` (checker coi tên biến chỉ gắn literal), và WARN cũ `test_bot_menu.py:118`; đây là false positive do yêu cầu vòng 2 bắt buộc giữ `assert calls`.
