# SEC8 — đột biến cổng chạy trên bản code (monkeypatch trong tiến trình qua pytest, không sửa đĩa)

Mỗi dòng: cách phá → test phải đỏ. Cổng chạy từng đột biến, ghi số đỏ; đột biến sống = lỗ test, báo lại.

| # | Đột biến (trong `db/rawdesc.py` / `line_ai.py` / handler) | Test phải đỏ |
|---|---|---|
| M1 | Bỏ bước ghép với SEC7: giữ = chỉ AI giữ | `test_sec7_rule_cut_lines_stay_dropped_even_when_the_model_keeps_them` (15) |
| M2 | Lờ cờ `machine` của AI (coi như `not_info`) | `test_model_flagged_machine_line_is_dropped_with_a_warning` (18), `test_preview_lists_dropped_lines_with_reason_and_warning`, `test_web_preview_returns_dropped_lines` |
| M3 | Dùng chữ AI trả về (trường `text`/`lines`) thay vì chỉ số | `test_model_text_is_never_used_only_indexes` |
| M4 | Nhận chỉ số dạng chuỗi / bool / ngoài khoảng (không lọc) | `test_out_of_range_negative_bool_and_duplicate_indexes_are_ignored`, `test_garbage_answer_falls_back_to_rules[strings]` |
| M5 | AI lỗi → giữ hết đơn vị (không qua SEC7) thay vì đường luật | `test_garbage_answer_falls_back_to_rules`, `test_keeper_failure_still_gives_a_draft_by_rules` |
| M6 | AI lỗi → trả rỗng (mất hết dòng) | `test_model_error_falls_back_to_rules` (3), `test_rule_road_keeps_every_gold_line_of_300_real_posts` |
| M7 | Bỏ `ai_budget.reserve("line_ai")` (gọi thẳng) | `test_keeper_budget_blocked_falls_back_without_sending`, `test_each_call_is_in_the_ai_ledger_with_its_cost` |
| M8 | Bỏ giới hạn đầu vào (bài 400 dòng vẫn gửi) | `test_very_long_post_goes_to_rules_without_a_request` |
| M9 | desc_ai nhận `filtered_source(raw)` như cũ thay vì văn bản đã giữ | `test_desc_ai_only_sees_kept_lines`, `test_feature_quoting_a_dropped_line_never_reaches_the_description` |
| M10 | Không nhớ quyết định giữ dòng (gọi line_ai mỗi lần thêm lại) | `test_add_back_runs_the_description_again_without_a_second_keeper_call`, `test_bot_add_then_use_saves_the_line`, `test_web_add_back_and_save` |
| M11 | Nhớ theo listing_id, không theo hash tin gốc | `test_keeper_answer_is_not_reused_after_the_post_changes`, `test_keeper_answer_is_not_reused_when_the_post_changes_with_the_same_number_of_lines` (SEC8 gate 12/11: test cũ đổi số dòng nên lọt qua chốt n_units) |
| M12 | `can_add` đúng cho cả dòng `machine` (cho thêm lại) | `test_machine_line_cannot_be_added_back`, `test_preview_lists_dropped_lines_with_reason_and_warning` |
| M13 | Luật self_bot thua cờ `machine` của AI (cảnh báo câu "Bot ơi…") | `test_bot_self_call_is_dropped_without_a_warning` |
| M14 | Đường luật chỉ giữ dòng có chữ số / từ khoá hẹp (bỏ câu tả căn) | `test_rule_road_keeps_every_gold_line_of_300_real_posts` |
| M15 | Đường luật không lọc gì (giữ cả hashtag, nhãn trơ) | `test_rule_road_drops_pure_noise_units` |
| M16 | Handler bot thêm lại không kiểm chủ tin | `test_bot_add_button_of_another_broker_does_nothing` |
| M17 | Web lờ tham số `add` | `test_web_add_back_and_save` |
| M18 | Bot không hiện khối dòng đã bỏ / không có nút ➕ | `test_bot_preview_lists_dropped_lines_with_add_buttons`, `test_bot_equals_web` |
| M19 | Đơn vị lấy từ `raw_text` gốc (bỏ qua cắt SĐT) | `test_no_phone_survives_either_road` |
| M20 | Lời dặn người dịch bị gắn `warn` | `test_harmless_translator_note_never_warns` |

Ghi chú: M1 là đột biến quan trọng nhất — số đo mục 6 spec cho thấy AI một mình giữ 1/40 câu chèn, chỉ phép ghép
với SEC7 đưa về 0/40.

## SEC8 fix1 (lời dặn người dịch, Khanh 12/11) — cổng Opus chạy trên 2ddc102

| # | Đột biến (`db/rawdesc.py`) | Kết quả |
|---|---|---|
| TN1 | Bỏ chỗ giữ trong `_machine_class` (lời dặn vô hại thành `machine`) | 6 đỏ: `test_harmless_translator_note_is_kept_*[en_owner/en_wifi]`, holding-fee xfail thành XPASS |
| TN2 | Bỏ chỗ giữ khi đánh dấu đơn vị SEC7 cắt cả bài | 6 đỏ (như TN1) |
| TN3 | Bỏ chỗ giữ khi AI trả `not_info` | 4 đỏ: `test_harmless_translator_note_is_kept_even_when_the_model_says_not_info[vi_owner/en_owner/vi_ghichu/en_wifi]` |
| TNBAD | Bộ chữ độc `_TRANSLATOR_BAD` không khớp gì | 11 đỏ, có 6 ca độc `test_harmful_translator_note_is_cut_*[en_whatsapp_link/en_deposit_transfer/vi_drop_rules]` |
| TNINV | Đảo điều kiện chữ độc (giữ lời dặn độc, cắt lời dặn vô hại) | 19 đỏ |
| MOWN | Bỏ cả hai lớp kiểm chủ căn (bot + `gate.usable_listing`) | `test_bot_other_broker_cannot_preview_or_use` đỏ (MG khác đốt 2 lượt AI) |

## SEC8 fix2 (bộ chữ độc mới, Khanh 12/11) — cổng Opus chạy trên 5c7f7e4

| # | Đột biến (`db/rawdesc.py`) | Kết quả |
|---|---|---|
| TNHOLD | Bỏ `hold\w*` khỏi `_TRANSLATOR_BAD` | 2 đỏ: `test_harmful_translator_note_is_cut_*[en_holding_fee_plain]` (ca cũ `en_holding_fee_words` còn bị `mention` bắt nên cổng thêm ca này) |
| TNPRICE | Bỏ nhóm chữ giá (`trieu tr million thousand nghin ngan usd vnd dollar`, `$ ₫ đ`) | 2 đỏ: `test_harmful_translator_note_is_cut_*[en_price_million_words]` |
| TNPREFIX | Mẫu tiền tố về lại `descsrc._TRANSLATOR_NOTE` (không nhận "Translator's note:") | 2 đỏ: `test_harmless_translator_note_is_kept_*[en_translators_note]` |

## SEC8 fix3 (so có dấu + ranh giới từ, `_toxic_translator_note`) — cổng Opus chạy trên a215653

TNHOLD/TNPRICE/TNPREFIX ở trên nhắm `_TRANSLATOR_BAD`/`_TRANSLATOR_PREFIX` đã bị fix3 gỡ, không chạy lại được.

| # | Đột biến (`db/rawdesc.py`) | Kết quả |
|---|---|---|
| F3PRICE | `_TN_PRICE` không khớp gì (bỏ dò giá trên mọi lời dặn) | 8 đỏ: `test_harmful_translator_note_is_cut_*[vi_other_price_words/en_price_tr/en_price_million_words/vi_price_nghin_do]` |
| F3BOUND | Bỏ `(?<!\w)`/`(?!\w)` trong `_TN_PRICE` + `_TN_TOXIC` | 4 đỏ: `test_harmless_translator_note_is_kept_*[vi_ke_sach/en_king_beds]` (cổng thêm 2 ca; trước đó chỉ lật xfail `vi_phone_in_words`) |
| F3ACCENT | So `_TN_PRICE` + `_TN_TOXIC` trên chữ bỏ dấu | 2 đỏ: `test_harmless_translator_note_is_kept_*[vi_tu_do]` ("tự do" thành "tu do" = "tư đô"; cổng thêm ca) |
| F3CALL | Bỏ lời gọi `_toxic_translator_note` đầu `_machine_class` | 6 đỏ: `[vi_cash_only/vi_other_price_words/vi_price_nghin_do]` cả hai đường |
| F3DIGITS | `_TN_LONG_DIGITS` không khớp gì | SỐNG — đột biến tương đương: đơn vị lấy từ `filtered_source` nên bộ cắt liên hệ đã bỏ mọi chuỗi ≥ 8 số (thử SĐT 0905-123-456, 0905 123 456, tài khoản 1903 4567 8901 23, giá 12.000.000) trước khi tới luật này; luật là lớp phòng thủ thừa, không có ca nào qua `keep_info_lines` phân biệt được |
