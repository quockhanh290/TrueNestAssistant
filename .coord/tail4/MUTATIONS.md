# TAIL4 — đột biến cố định cho cổng (vòng 0, Opus, 12/11/2026)

Mỗi đột biến làm hỏng một hàm SẢN PHẨM sau khi đã sửa (sửa mã hoặc monkeypatch + importlib.reload), chạy chỉ tệp test
ghi bên cạnh, phải có ít nhất một test đỏ như ghi. Không tính: `and False`, assert False, thay hàm đang kiểm bằng hàm giả.

## Lỗi 1 — `parser._floor_number` (tests/acceptance/tail4/test_tail4_floor.py)
| # | Đột biến | Phải đỏ |
|---|---|---|
| M1.1 | Bỏ luật 1.1 (≥2 tiêu đề tầng → trống) | `test_house_floor_breakdown_is_not_the_floor[two_lines_pn]` hoặc `[tret_and_2]`; `test_corpus_breakdown_posts_have_no_floor` |
| M1.2 | Bỏ luật 1.2 (sau "tầng N:" là phòng của nhà → bỏ qua) | `[one_line_pk]`, `[lau_1_bep]`, `[tang_1_san]` |
| M1.3 | Bỏ luật 1.3 (dãy "từ tầng 2 đến tầng 4") | `[range_floors]` |
| M1.4 | Coi gạch ngang như dấu ":" (bỏ qua "tầng 6 – 2 phòng ngủ") | `test_guard_real_floor_kept[dash_bedrooms]` |
| M1.5 | Bỏ qua mọi "tầng N:" kể cả khi chỉ một tiêu đề và sau ":" không phải phòng nhà | `test_guard_real_floor_kept[colon_2pn_one_line]` |
| M1.6 | Trả None cho mọi tin có chữ "tầng" + ":" ở bất kỳ đâu | `test_guard_other_corpus_floors_never_move` |

## Lỗi 2 — `demand_ai` (tests/acceptance/tail4/test_tail4_demand.py)
| # | Đột biến | Phải đỏ |
|---|---|---|
| M2.1 | Bỏ lời gọi lọc bằng chứng trong `_read_demand` | cả 4 `test_ai_bedrooms_without_support_in_text_are_dropped` |
| M2.2 | `bedroom_evidence` chỉ dùng `listing_ai._bedrooms_in` (bỏ bộ chữ nhu cầu) | `test_guard_correct_ai_answer_is_kept` (≥ 15 ca: ru02, zh02, ko02, ru03, H-en-03...) |
| M2.3 | Giữ mọi lựa chọn khi số nhỏ nhất có bằng chứng (không cắt phần nới) | `[zh_widened]` |
| M2.4 | Bỏ hết số phòng của AI (luôn trống) | `test_guard_supported_ai_bedrooms_kept`, `test_guard_correct_ai_answer_is_kept` |
| M2.5 | Bỏ tín hiệu "trở lên / и больше / +" ở 2.2 | `test_guard_correct_ai_answer_is_kept[H-en-03]`, `[H-ru-04]` |
| M2.6 | Lọc xong để trống mà KHÔNG gọi bộ đọc luật điền lại | `test_guard_supported_ai_bedrooms_kept` không đỏ; dùng thêm đo `ref_demand.py` — chấp nhận: không có test riêng (bộ luật trả trống ở cả 4 câu đỏ, đã đo) |

Ngoài pytest: `python .coord/tail4/ref_demand.py <demand_holdout2.json>` trên bản sửa: số câu đúng bị cắt ≤ 1/39.

## Lỗi 3 — `review_queue.notice_duplicate` (tests/acceptance/tail4/test_tail4_dup.py; mặc định Q2)
| # | Đột biến | Phải đỏ |
|---|---|---|
| M3.1 | Bỏ nhánh "mọi câu trước stale thì hỏi thêm" | `test_photo_question_after_a_stale_question_names_the_photo_home`, `test_after_stale_a_home_already_named_is_not_named_again` |
| M3.2 | Coi `expired` như `stale` | `test_guard_expired_question_is_never_asked_again` |
| M3.3 | Nhánh stale nêu cả căn đã nêu | `test_stale_question_that_named_the_photo_home_is_not_asked_again` (cổng vòng 1) |
| M3.4 | Câu đang mở không chặn / coi như stale | `test_open_question_about_another_home_blocks_the_photo_question` (cổng vòng 1) |
| M3.5 | Bỏ lọc căn đã trả lời (PHOTOFIX2) | `test_answered_question_about_the_photo_home_is_not_asked_again` (cổng vòng 1) |

## Lỗi 4 — không có test pytest (spec mục 4). Phép đo script `measure_slow.py`.
