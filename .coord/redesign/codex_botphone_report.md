Đã hoàn tất thay đổi sản phẩm; acceptance mục tiêu xanh. Chưa thể xác nhận toàn bộ gate vì pregate timeout.

- [feat_listings.py](D:/TrueNest/TrueNestBP/feat_listings.py:948): liên hệ một chạm, bỏ submenu và mọi prompt bot cho `landlord_phone`; callback cũ chuyển sang `primary_phone`.
- [bot.py](D:/TrueNest/TrueNestBP/bot.py:1686): gộp `editphone:` vào router `edit_field_cb`, không thêm domain logic.
- Item 1 — DONE: `feat_listings.py:969`; test đỏ nếu hoàn tác: `test_bot_edit_menu_has_no_landlord_phone_and_keeps_one_tap_contact`.
- Item 2 — DONE: `feat_listings.py:1362`, `bot.py:1686`; cùng acceptance test kiểm tra callback cũ không mở prompt chủ nhà.
- Item 3 — DONE: `feat_listings.py:985,1027,1113,1234`; domain/web không đổi.
- Item 4 — DONE: chỉ thay UI/router; menu vẫn 6 nút.
- Layer: mọi function đổi đều thuộc UI (`on_callback`, `_show_edit_picker`, `_edit_current_text`, `_validate_edit`, `_edit_confirm_text`, `edit_field_cb`); không đổi domain function.
- `tests/acceptance/redesign`: 79 passed.
- Toàn phạm vi duy nhất: 2.118 passed, 53 failed pre-existing, 4 xfailed.
- 53 failure tái hiện ở base: `small_bot` 2, `trialfix2` 47, `bot_menu` 1, `high_fixes` 1, `photo_rules_wired_bot` 1, `required_listing_specs` 1.
- Failure hành vi mới do diff: 0.
- Setup blocked mới: `fwdfix_r4.py:32`, `intake_matrix.py:26`, `intake2_r3.py:29`; đều thiếu `.coord/fwdfix/sim/corpus.json` tại `test_fwdfix.py:677`.
- Base: `fwdfix_r4` 30 pass; `intake2_r3` 56 pass/86 subtests; `intake_matrix` chạy tới 31% rồi timeout 300 giây.
- Không có test cũ nào khẳng định submenu phone đã bị gỡ.
- Không commit; không sửa acceptance/.coord có sẵn; artifact `debug.log` do test tạo đã xóa.
- Pregate R20 chưa xác minh, không có output từ script:
- `command timed out after 301373 milliseconds`
- `command timed out after 1204137 milliseconds`