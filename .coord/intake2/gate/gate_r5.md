# Cổng ngắn INTAKE2 vòng 5, 1/11/2026

Cây `D:\TrueNest\TrueNestNAME`, detached 30cbdaa, chưa commit. Không sửa code sản phẩm, không ghi DB thật (sim dùng `_e2e_run`, test dùng DB tạm).

## Kết luận: KHÔNG ĐẠT

Ba test cũ đã viết lại và xanh. Q2 và Q7 không chỉ là kịch bản cũ: dưới lớp kịch bản cũ có lỗi sản phẩm làm mất tin.

## Lỗi thật (3)

### L1. Màn hỏi trùng "cùng chữ, ảnh khác" có nút chết, bài và ảnh mới bị mất. Chặn nộp.
- Cơ chế: lúc hỏi, bot không cất gì. `feat_intake.py:510` ghi `dup_check = {"draft_id": None, ...}`; bộ xử lý nút `feat_intake.py:1936` thấy `draft_id` rỗng thì trả "Hết hạn rồi, gửi lại giúp em nhé".
- Hệ quả đo được: bấm "Vẫn tạo tin mới" hoặc "Gộp vào tin cũ" đều ra "Hết hạn". Sau đó DB chỉ còn căn cũ, 0 nháp, ảnh mới không nằm ở đâu. Môi giới gửi lại đúng như bot bảo thì lại vào đúng câu hỏi đó, không có lối ra trong 10 phút. Album 4 ảnh mất cả 4 ảnh (Q2).
- Nút "Xem tin cũ" rồi "Quay lại quyết định" cũng rơi vào "Hết hạn" (`feat_intake.py:1927` đòi `draft_id`). Đọc code, chưa bấm thử.
- Khi tin cũ là nháp chứ không phải căn, `recent_same_intake` trả id nháp nên `dup:view` sẽ không tìm thấy (`feat_intake.py:1913`). Đọc code, chưa chạy.
- Cả ba cửa dính: ảnh/album (`feat_intake.py:572`), forward chữ (`feat_intake.py:1180`), chữ gõ tay (`bot.py:776`).
- Trái đặc tả: `spec_r4.md` dòng 68 yêu cầu đi `_ask_duplicate_confirm` có sẵn. Codex viết hàm mới `send_duplicate_content_question` không có draft và không có hẹn giờ 60 giây.
- Giao Codex: lúc hỏi phải giữ được đơn vị tin (chữ, toàn bộ ảnh gồm ảnh album sau `initial_count`, nguồn forward) rồi dùng `_ask_duplicate_confirm`. "Vẫn tạo" tạo tin mới, "Gộp" giữ bản có `duplicate_of` trỏ tin gốc, không xoá tin gốc. Xử lý cả ca tin cũ là nháp (`_ask_duplicate_confirm` cần `parsed`, `created_at` của căn).
- Điều phối cần chốt một điểm: màn cũ tự tạo tin mới sau 60 giây không chọn. Đặc tả dòng 68 chỉ tên màn này nên tôi hiểu là giữ, nhưng đó là suy luận.

### L2. Căn đã xoá vẫn tính là "đã nhận".
- Cơ chế: `db/paste_drafts.py:315-318` đọc `tg_listings` không lọc `status`.
- Đo: gửi, lưu, xoá căn, gửi lại nguyên văn trong 10 phút: bot báo "đã nhận", DB 0 căn sống. Khác ảnh thì rơi vào L1.
- Giao Codex: bỏ `status='deleted'` khỏi phép so.

### L3. Ảnh trễ của album bị từ chối chui vào căn đang chờ.
- Cơ chế: `feat_intake.py:2761` bỏ entry album thủ công khi hàm định tuyến đã xử lý, không gọi `_mark_album_rejected` như mọi nhánh từ chối khác. Ảnh trễ cùng mã nhóm thành album mới không chữ, rồi ghép vào căn đang chờ.
- Đo: căn A chờ, album tin bán bị từ chối, ảnh `s3` tới sau lần xử lý: căn A có `['A1', 's3']`, bot báo "Đã thêm ảnh". Ảnh của tin bán nằm trong căn cho thuê.
- Mức: chỉ xảy ra khi ảnh tới muộn hơn cửa sổ gom album; tần suất thật chưa đo.
- Giao Codex: nhánh từ chối, cầu thuê, đã nhận, hỏi trùng, trần giờ giữ dấu bỏ qua trong `MEDIA_GROUP_LINK_TTL`.

## Việc 1. Ba test cũ: đã viết lại, spec phủ cả ba
| Test | Dòng spec áp dụng | Đã đổi | Đột biến |
|---|---|---|---|
| `test_flows.py::TestForwardHandling::test_duplicate_forward_suggests_not_blocks` | 64, 66, 67, 68 | Lặp hệt 10 phút: 1 căn, "đã nhận", 0 strike. Khác ảnh: có 3 nút dup, không tạo im lặng. Quá 601 giây: đường gợi ý trùng cũ giữ nguyên toàn bộ phép kiểm gốc | bỏ `recent_same_intake`: đỏ |
| `test_high_fixes.py::TestGuidedPhotoStepText::test_text_at_the_photo_step_is_not_swallowed` | 89, 90 | Giữ ca câu ngắn ở lại bước ảnh (ý gốc). Thêm: bài đầy đủ thoát luồng, ảnh còn đúng 1 chỗ, có tóm tắt giá 8tr. Thêm test có câu trả lời dở: nháp chứa "3PN" | bỏ ghi nháp: đỏ cả hai |
| `test_listing_create_parity.py::...test_bot_photo_still_missing_after_two_asks_stays_pending` | 64, 66, 67 | Forward cùng chữ: "đã nhận", không thêm nháp. Forward bài khác: báo giữ bài. Giữ khối đột biến `can_save` với bài thứ ba | bỏ `recent_same_intake`: đỏ |

"Không chặn" của ca khác ảnh nói ở test 1 chưa đúng thật: màn hiện nhưng nút chết (L1), nên phần đó nằm ở hai test riêng dưới đây.

Đột biến "bỏ `recent_same_intake`" không làm đỏ test high_fixes là đúng, test đó không dùng luật 3.

## Test mới gate viết trong `tests/test_flows.py`, cho Codex làm xanh
Đang đỏ đúng lý do (trên code hiện tại):
- `test_same_text_new_photo_create_new_keeps_the_new_post` (L1)
- `test_same_text_new_photo_merge_links_the_old_listing` (L1)
- `test_resend_after_delete_is_a_new_post_not_a_repeat` (L2)
- `test_late_photo_of_a_refused_album_stays_out_of_the_waiting_listing` (L3)

Xanh, vá lỗ đột biến: `test_album_at_the_hourly_limit_is_warned_once`.
Ba lớp liên quan chạy lại: 24 xanh, 4 đỏ đúng bốn test trên.

## Việc 2. Q2
Trace sim: `onboarding2` không chặn ảnh (`on_photo` dòng 3028 chỉ xét `onboarding`, không xét `onboarding2`), nên album đầu được giữ thành 1 căn 4 ảnh, chưa bị chặn. Q2 chấp nhận cả hai đường. Lần gửi hai cùng chữ, 4 ảnh khác, đi `duplicate_ask`: đúng luật dòng 68. Sau đó kịch bản bấm nút Lưu cũ của căn đầu, không bấm nút màn trùng.
Phân loại: kịch bản lỗi thời ở chỗ không bấm "Vẫn tạo tin mới"; sản phẩm lỗi ở L1, vì bấm đúng thì 4 ảnh vẫn mất.

## Việc 3. Q7
"Tin này đã lưu rồi ạ ✓" là do `fwd_one(save=True)` bấm nút Lưu cũ của căn đầu, không phải lỗi. Chữ "có vẻ giống" đổi thành câu mới: kịch bản cũ, cũng lệch dòng 68 vì câu đó là của `_ask_duplicate_confirm`.
"Hết hạn rồi" và `duplicate_of` rỗng: lỗi sản phẩm L1. Sau khi bấm gộp còn 1 căn, ảnh `b4-second` mất. 0 strike đúng.
Lưu ý: docstring Q7 giả định forward lại cho `file_id` khác. Nếu máy thật đúng vậy thì mọi forward lại đều rơi vào màn trùng, không phải "đã nhận", và L1 thành đường chính. Phép so dùng `file_id`, không dùng `file_unique_id`. Chưa ai kiểm trên máy thật.

## Việc 4. `q.py`: chưa sửa
Vì có lỗi sản phẩm nên không đụng. Sửa kèm lượt Codex, sau khi L1 xong:
- Q2, sau album thứ hai, thay `r.save()`: `r.ck.hard(r.tap_like("Vẫn tạo tin mới"), "không có màn hỏi trùng")` rồi `r.save()`, chỉ khi `kept`.
- Q7: `r.fwd_one(r.C[25] + FULL, "b4-second", "Kênh A", 2, save=False)`.
- Q7: nếu Codex dùng đúng `_ask_duplicate_confirm` thì câu "có vẻ giống" giữ nguyên, không cần sửa. Nếu giữ câu mới thì đổi thành "cùng nội dung".

## Việc 5. Nhánh trần giờ và biên lai
Đọc `feat_intake.py` 3186–3233, 3328; chạy ba đột biến trong tiến trình (vá mã nguồn trong bộ nhớ lúc nạp, không ghi đĩa).
| Đột biến | Kết quả |
|---|---|
| Nền | E5 6 xanh; S25+S30+S34 87 xanh, 1 bỏ |
| m1 bỏ kiểm trần nhánh mới | Đỏ `S25__p_sale`, `S34__p_sale`, `S34__a_sale` |
| m2 đưa biên lai ra sau định tuyến chú thích | Đỏ `S30__p_full`, `S30__p_renter`, `S30__p_sale` |
| m3 bỏ `already_recorded` | Bảng và E5 đều KHÔNG đỏ: lỗ phép thử. Đo: 3 ảnh ra 3 cảnh báo. Test mới `..._warned_once` đỏ với m3 (3 != 1), xanh ở nền |

- Cảnh báo hai lần: không thấy trên đường đọc; test mới đo album 3 ảnh ra đúng 1 cảnh báo, 1 vi phạm ở trạng thái rảnh. Hai loại khoá khác nhau (`mg_id` ở nhánh mới, `uid:mg_id` ở `_allow_new_listing`) nhưng `summary_owns_route` tách hai đường. Ca có căn chờ + hỏi trường chỉ đọc code, không đo số cảnh báo.
- Ảnh bị bỏ không báo: nhánh `already_recorded` chỉ bỏ ảnh sau của album đã cảnh báo, đúng. Ngoại lệ có từ main (dòng 2577 HEAD): ảnh đơn cùng `file_id` gửi lại lúc đang trần bị bỏ im lặng vì khoá `photo:<file_id>`, không có hạn. Không phải lỗi vòng này, không chặn.
- Bước ảnh luồng từng bước lúc trần giờ: `owns_captionless` cho qua nhưng dòng 3328 vẫn cảnh báo và tính vi phạm, ảnh không giữ (đo). Giống main, có báo, nhưng comment dòng 3200 nói ngược. Chưa có quyết định, ghi lại cho điều phối.
- Lúc trần giờ có nợ, bấm "Không phải bill" với ảnh không chữ: `_handle_single_photo` không kiểm trần; giống thứ tự main. Có kiểm ở bước sau hay không chưa đo.

## Đối chiếu số
- `run5/summary.txt` và `run5/full_red.txt` ghi 19 đỏ, 7715 xanh; số giao là 16 đỏ, 7718 xanh. Tổng khớp 7734, lệch 3 chưa rõ nguồn.
- Trong 19: 3 đã xử lý ở việc 1; 5 xanh khi chạy riêng (`test_anthropic_workspace` 2, `postlang`, `uipolish6`, `sales_flow`), tức phụ thuộc thứ tự chạy, nguyên nhân chưa xác định cho 3 tệp cuối; 11 tệp lịch (small29, simgap, send_parity, small_intake, gd_r9) tôi chưa chạy lại.
- Bảng: 261+290+290+145+88+75 = 1149 xanh, 4 bỏ: khớp.

## Phần bảng không phủ
- Ô `RP_*` chỉ kiểm có nút `dup:` (dòng 1164), không bấm. Đó là lý do L1 lọt với 1149 xanh.
- Không có ô nào với căn đã xoá trong 10 phút (L2).
- Không có ô ảnh trễ sau album bị từ chối (L3).
- Không đếm số cảnh báo mỗi album ở bảng (m3 sống), nay có một test riêng cho trạng thái rảnh.
- Không kiểm `file_id` đổi giữa hai lần forward thật; không kiểm hành vi 60 giây của màn trùng ở đường mới.

## Chưa làm
- Chưa chạy lại toàn bộ test, bảng, sim sau khi sửa test: test chỉ chạy ba lớp liên quan.
- Tệp đã sửa: `tests/test_flows.py`, `tests/test_high_fixes.py`, `tests/test_listing_create_parity.py`. Không đụng `q.py`, code sản phẩm.
- Máy lúc chạy có phiên khác (ridcheck, pytest khác, một lượt `test_intake_matrix.py` không phải của tôi). Không đụng chúng.
