# Ngoại lệ trích xuất

Snapshot `20261215-18cb10ce-r2`. Ngoại lệ không bị bỏ qua: mỗi loại có cách xử lý.

| Loại | Số |
|---|---|
| nested_fragment | 84 |
| syntax_error | 1 |

Giải thích:
- `nested_fragment`: chữ tiếng Việt nằm trong biểu thức của một câu khác (ví dụ `f"{'Có' if x else 'Không'}"`). Ghi thành bản ghi riêng loại `fragment`, nhóm C2; bộ vá không tự sửa.
- `template_nested_strings`: template JS có chuỗi lồng trong `${}`; chuỗi lồng ghi riêng.
- `dynamic_format_args`: `.format(**x)` / `%` với đối số không tĩnh; biến động không kiểm hết bằng máy.
- `html_entity_text`: đoạn chữ HTML có ký tự thực thể; bộ vá không tự sửa.
- `syntax_error` / `lex_error` / `decode_error`: tệp không phân tích được; KHÔNG có câu nào của tệp đó trong inventory.
- `identity_collision`: hai bản ghi cùng khoá định danh (phải bằng 0).

## Chi tiết

- `nested_fragment` `account/feat_premium.py:86` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 86); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `account/feat_premium.py:86` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 86); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `account/ops_act.py:387` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 387); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `account/ops_signals_bridge.py:380` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 380); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `bot.py:639` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 639); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `bot.py:639` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 639); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `bot.py:1073` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1073); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:401` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 401); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:403` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 403); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:1051` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1051); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:1052` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1051); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:1385` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1385); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:1386` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1386); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:1658` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1658); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:1660` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1660); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_clients.py:2527` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 2527); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_deals.py:438` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 438); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_deals.py:661` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 660); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_deals.py:702` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 701); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_match.py:418` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 416); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_match.py:918` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 918); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_match.py:928` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 928); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_secretary.py:89` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 89); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_secretary.py:90` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 90); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:138` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 138); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:576` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 576); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:754` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 754); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:754` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 754); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:784` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 783); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:1278` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1277); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `broker_clients/feat_viewings.py:1291` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1290); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `core/utils.py:873` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 873); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `core/utils.py:959` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 959); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/broker_terms.py:434` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 433); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/broker_terms.py:440` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 433); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/broker_terms.py:441` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 441); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/client_match_notice.py:66` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 66); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/client_rules.py:348` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 348); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/gate.py:420` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 420); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/listing_match_notice.py:48` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 48); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/listing_match_notice.py:64` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 64); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/listing_rules.py:971` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 971); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/listing_rules.py:971` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 971); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/pair_events.py:496` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 495); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/pair_events.py:503` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 502); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/pair_events.py:592` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 591); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/terms_sync.py:110` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 109); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/terms_sync.py:110` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 109); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/viewing_bands.py:159` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 159); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/xbroker_rent.py:176` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 176); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `db/xbroker_rent.py:176` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 176); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:1548` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1548); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:2688` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 2688); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:2705` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 2705); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:2720` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 2720); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:5317` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 5317); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:6116` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 6115); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:8913` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 8913); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `intake/feat_intake.py:8915` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 8915); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `listings/feat_rented_msg.py:57` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 57); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `listings/feat_rented_msg.py:57` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 57); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `listings/feat_templates.py:146` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 146); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `listings/post_template.py:325` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 325); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `listings/post_template.py:327` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 327); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `listings/post_template.py:329` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 329); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_notify.py:353` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 352); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_notify.py:353` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 352); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_notify.py:369` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 369); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_notify.py:408` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 408); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_remind_digests.py:35` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 33); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_remind_digests.py:111` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 110); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `reminders/feat_remind_digests.py:282` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 282); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `renter/renter_rules.py:1063` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1063); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `renter/renter_rules.py:1063` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 1063); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `scripts/pilot_exit_report.py:186` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 183); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `scripts/pilot_exit_report.py:289` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 289); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `scripts/pilot_exit_report.py:289` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 289); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:191` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 191); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:209` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 209); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:330` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 330); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:330` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 330); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:342` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 341); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:392` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 392); ghi riêng, bộ vá không tự sửa
- `nested_fragment` `tgkit/ops_report.py:392` — chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng 392); ghi riêng, bộ vá không tự sửa
- `syntax_error` `scripts/ops/backfill_fee_shadow.py:1` — invalid non-printable character U+FEFF (<unknown>, line 1)

## Giới hạn đã biết của bộ trích xuất

- Chỉ lấy chuỗi có chữ tiếng Việt có dấu, cộng nút/tin/thông báo nổi không dấu. Chuỗi tiếng Việt KHÔNG dấu ở vị trí khác (hiếm) không được lấy.
- Câu ghép lúc chạy từ nhiều hàm (ví dụ `'\n'.join(lines)` với `lines` dựng ở nơi khác) được ghi theo từng mảnh, không ghép lại thành câu hoàn chỉnh.
- Câu do AI sinh lúc chạy không có trong code; chỉ prompt và câu dự phòng được quét.
- Ngữ cảnh nghiệp vụ (điều kiện, bước) lấy từ cấu trúc code: điều kiện `if` bao quanh, tên hàm, docstring, route. Không chạy code.
- Gán thành phần/người nhận theo đường dẫn; vài tệp dùng chung (ví dụ `db/`) có thể gửi cho cả môi giới lẫn khách.
