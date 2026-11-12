# TRANSFIX2 — bản dịch mô tả bị bỏ vì một dòng trống (vòng 0, Opus, 12/11/2026)

Gốc: main 3c8538c, nhánh transfix2. Khanh 12/11: làm hết. Số đo: TrueNestAssistant/.coord/slang/d21c-remeasure-2026-11-12.md
(AI thật, 8/72 bản không lưu, 6/8 là căn tg:e6d28179b59c). Test chấp nhận: tests/acceptance/transfix2/.
Tệp Sonnet được sửa: **translate.py** (db/post_lang.py chỉ khi thật cần, ghi lý do). **Không đụng db/descsrc.py,
db/rawdesc.py** (phiên SEC8 đang sửa). Không sửa test chấp nhận (R21), không đổi khung câu lệnh gửi AI (SEC4).

## Nguyên nhân — đã xác minh
- Văn bản gửi AI = các dòng mô tả (kể cả dòng trống) nối tiếp các dòng highlights và tiện ích riêng
  (translate.py `translate_listing`, dòng 559-568). Căn e6d2 có 4 highlights dính ngay sau dòng hashtag.
- `_anthropic` kiểm hình bằng `post_lang.shape_ok` (post_lang.py:68-76): chỉ đếm **dòng có chữ**.
- `translate_listing` dòng 606 lại so **tổng số dòng, kể cả dòng trống** (`len(result.splitlines()) == len(pieces)`).
  AI thêm/bớt một dòng trống → qua bước kiểm đầu, bị bỏ ở bước này: **không log, không gọi lại**, rồi dòng 628
  khoá cặp (căn, ngôn ngữ) 1 giờ.
- Bằng chứng: 5/6 lượt hỏng của e6d2 chỉ có 1 lời gọi AI, cả buổi đo không có log từ chối nào cho chúng.
  Dựng lại không AI: chèn một dòng trống → không lưu ở 5/5 căn đo. Lô 1 căn không hỏng vì nó chỉ dịch căn đầu
  (ba13, không có highlights), không phải vì lô 5 căn gộp lời gọi.
- Thêm một lỗ cùng gốc: dòng trống **dời chỗ** (bớt một chỗ, thêm một chỗ, tổng không đổi) thì main LƯU, nhưng mọi
  dòng sau chỗ dời bị cắt lệch: highlight lọt vào mô tả hoặc mất highlight.

## Hành vi đúng
**L. Dòng trống không bao giờ làm mất bản dịch.** (cách a, mặc định của điều phối)
- Ghép bản dịch vào bố cục nguồn theo **dòng có chữ**: dòng có chữ thứ k của kết quả ↔ dòng có chữ thứ k của nguồn
  (`pieces`); mọi dòng trống/chỉ khoảng trắng của nguồn đặt lại đúng chỗ cũ; mọi dòng trống của kết quả bỏ qua.
- Kết quả: mô tả lưu có **đúng bố cục dòng trống của mô tả nguồn**; highlights đủ, đúng thứ tự; không dòng highlight
  nào nằm trong mô tả. Một lời gọi AI là đủ.
- Không chọn cách (b) (đổi dòng 606 thành đếm dòng có chữ rồi cắt theo tổng dòng): (b) vẫn cắt lệch khi dòng trống
  dời chỗ.

**G. Lệch số dòng có chữ: ghi log và gọi lại đúng một lần.**
- Khi `shape_ok` không đạt (số dòng có chữ khác nguồn, hoặc có mũi tên mới), `_anthropic` ghi
  `log.warning("Anthropic translation rejected: line layout mismatch")` rồi gọi lại (vòng 2 lần hiện có).
- Bước ghép trong `translate_listing`, nếu vẫn lệch số dòng có chữ (phòng hờ), ghi cùng câu log; không lưu.
- Không khoá 1 giờ sau lần lệch đầu: lần đầu lệch luôn được gọi lại. Sau **2 lần** đều hỏng thì giữ khoá 1 giờ hiện có
  (trần chi phí; test canh `test_g_guard_failed_pair_is_not_asked_again_within_the_hour`).

**K. Ranh giới khối highlights.**
- Khi gửi AI, có **một dòng trống** giữa dòng cuối mô tả và khối highlights, và giữa khối highlights và khối tiện ích
  riêng (khi khối đó có). Dòng trống ngăn cách này không thuộc `pieces`, bước ghép L bỏ nó đi.
- Lý do: AI tự chèn dòng trống trước khối (đo 12/11); đưa sẵn thì bản trả về giống nguồn hơn.

## Không được xảy ra
- Mô tả lưu có dòng của highlight; highlights lưu thiếu, thừa, sai thứ tự hoặc có mục rỗng.
- Bản trả về đổi số dòng có chữ mà vẫn được lưu.
- Thêm lời gọi AI cho bản trả về chỉ khác dòng trống (vẫn 1 lời gọi).
- SĐT tới AI (canh hiện có); thay đổi luật kiểm số/giá/liên hệ của TRANSFIX.

## Test (tests/acceptance/transfix2/, dữ liệu 2 căn RID thật trong rid_listings.json, chép nguyên)
- L (đỏ): thêm dòng trống trước khối highlights [ko, zh]; thêm dòng trống trong mô tả / bớt một / bớt hết [ru];
  dòng trống dời chỗ [en]; căn không highlights bớt một dòng trống [en]. Khẳng định: lưu, highlights đúng 4 mục
  đúng thứ tự, bố cục dòng trống của mô tả = nguồn, không highlight trong mô tả, 1 lời gọi.
- G (đỏ): AI gộp hai dòng highlight cả 2 lần → không lưu, đúng 2 lời gọi, có log "line layout mismatch".
- K (đỏ): văn bản gửi AI có dòng trống ngay trước highlight đầu; vẫn lưu đúng.
- Canh (xanh trên main, phải giữ): gộp dòng chỉ ở lần 1 → lần 2 lưu; cặp hỏng không gọi lại trong 1 giờ;
  bản trả về đúng nguyên → lưu sau 1 lời gọi [en, ru]; không SĐT tới AI.
- Chạy kèm tests/acceptance/transfix (không được đỏ thêm).

## Đột biến (áp lên code SAU bản sửa; test nêu phải đỏ)
| id | phá thế nào | phải đỏ |
|---|---|---|
| M1 | đổi bước ghép về so tổng số dòng (`len(result.splitlines()) == len(pieces)`) | test_l_* (cả 5 hàm) |
| M2 | ghép theo dòng có chữ nhưng không đặt lại dòng trống của nguồn (bỏ dòng trống) | test_l_blank_line_change_in_description_is_saved, test_l_moved_blank..., test_guard_exact_answer_saved_in_one_call |
| M3 | ghép theo tổng dòng sau khi bỏ dòng trống cuối (cách b) | test_l_moved_blank_keeps_highlights_out_of_the_description |
| M4 | bỏ câu log "line layout mismatch" | test_g_merged_lines_logged_asked_again_nothing_stored |
| M5 | lệch dòng có chữ → trả None ngay, không gọi lại | test_g_merged_lines_logged..., test_g_guard_merged_lines_on_first_call_only_is_saved_after_retry |
| M6 | bỏ dòng trống ngăn cách khi gửi AI | test_k_highlights_block_is_separated_from_the_description |
| M7 | bỏ khoá 1 giờ sau 2 lần hỏng | test_g_guard_failed_pair_is_not_asked_again_within_the_hour |

## Cổng đo (không phải test)
Đo lại như d21c-remeasure nhưng **lô 1 căn phải gồm e6d2**, và ghi văn bản AI trả về + lý do từ chối vào out.json.
Mốc: 0 bản hỏng vì dòng trống; mọi bản hỏng còn lại có log lý do.
