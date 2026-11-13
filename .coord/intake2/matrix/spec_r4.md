# Đặc tả sửa cửa nhận tin, vòng 4 (theo 7 luật và 4 mục chốt thêm ngày 1/11)

Nguồn kết quả đúng: `.coord/intake2/tests/test_intake_matrix.py` (bảng) và `.coord/intake2/matrix/matrix.md` (in từ bảng).
Danh sách từng ô đỏ theo nhóm: `.coord/intake2/matrix/do_r4.txt`.
Đo trên bản chép cây NAME 1/11, lần cuối: 1153 ô = 984 xanh + 165 đỏ + 4 bất khả thi. Mục tiêu nộp: 0 đỏ. Điều phối đã chốt mọi mục từng để ngỏ; còn một suy rộng ghi ở nhóm 1.
Không đổi schema, không thêm bảng nếu chưa hỏi. Không sửa hành vi bot mà quên web và ngược lại.

## Thiết kế chung: một hàm định tuyến

Hiện mỗi cửa tự hỏi một phần: `bot.on_text` chạy `confirming` và `awaiting` TRƯỚC bước tìm kiếm, đó là lý do câu tìm bị nuốt;
`_handle_single_photo`, nhánh thêm ảnh và luồng từng bước không hỏi phán định chữ nào. Vá từng nhánh sẽ lặp lại lỗi này.

Mở rộng `intake_route` trong `db/paste_drafts.py` (dòng 256, thuần, không chạm Telegram) thành một hàm trả về đúng một hành động:
`route_intake(text, broker_id, context, forwarded, has_photos)`.
`context` là sự thật về trạng thái: có căn chờ, giỏ mở, bot đang hỏi trường (trường nào), ảnh chờ chữ, luồng từng bước (bước nào),
đang thêm ảnh, có căn dưới 2 giờ. Bộ gọi ở mỗi cửa dựng `context` rồi làm theo kết quả, không tự phán thêm.

Thứ tự trong hàm, dừng ở dòng đầu khớp (khoá tài khoản và hạn mức tạo tin vẫn xét như hiện tại):
1. Tin bán: từ chối, có strike, trừ forward. Tin cầu thuê: gợi ý Thêm khách. Rác rõ (not_rental và `post_is_full_post`, như `intake_route` hiện nay): từ chối, có strike.
2. Lặp nội dung trong 10 phút (luật 3): báo đã nhận, không tạo gì.
3. Câu tìm ngắn trong các ngữ cảnh luật 5: chạy tìm, không đổi gì.
4. Bài đầy đủ: tin mới; căn A giữ nguyên, câu hỏi dở đóng (test_intake2 a13, a14).
5. Từ 40 ký tự, `intake_verdict` là not_rental, có căn chờ hoặc giỏ mở (luật 1): chưa vào căn, hỏi kèm nút câu sửa, không strike.
6. Còn lại: giao cho ngữ cảnh đang mở (câu sửa, câu trả lời, gộp giỏ, ghép ảnh chờ).

Không chuyển thứ tự 4 lên trước 1: tin bán có đủ giá và SĐT vẫn phải bị từ chối.

Bẫy khi dựng hàm, đều do test đang có:
- Bộ gọi ở `feat_intake.py` chỉ gọi hàm định tuyến, không tự đọc phán định và độ dài: `test_intake2_r3.py::TestE7_OneRule` quét AST, không hàm nào ở đó được gọi cả `intake_verdict` lẫn `post_is_full_post`, và không so chuỗi chứa "bán".
- Giữ tên `intake_route(text, *, photo_context=False)` và `next_post_action` trên đường chạy thật; bảng vá hai tên này để chứng minh đột biến. Gọi hai hàm tìm qua module (`feat_listings._handle_query`, `feat_premium.send_gate(..., "natural_query", ...)`), không `from ... import`, vì bảng đếm tìm kiếm qua thuộc tính module.
- Phán định ở dòng 5 gọi KHÔNG `photo_context`. Đã đo: `t_junk`, `t_nof`, `t_40` là not_rental khi không có `photo_context`, là listing khi có. Ghi chú ảnh của FWDFIX đều dưới 40 ký tự nên không ảnh hưởng.
- Hàm tách ba loại giỏ theo S03 (giỏ chữ), S04 (giỏ chữ + ảnh), S05 (giỏ chỉ ảnh). Bảng không đối xứng: câu tìm ngắn ở S03 và S05 là tìm, ở S04 là gộp. Gộp "giỏ mở thì tìm" sẽ làm S04 đỏ.

## Nhóm 1. Luật 1: tin từ 40 ký tự có phán định not_rental (30 ô)
Luật đã đổi theo số đo: 6/9 câu sửa dài và 6/6 câu rác đều not_rental, nên không tự phân biệt được.
Ô: `*__t_nof` 12 (S03–S11, S26, S27, S31), `*__t_junk` 13 (như trên, thêm `S17__t_junk`: căn A đang bị đổi, phải hỏi lại, căn không đổi), `L1_*` 5 (ba ô `t_40`, `t_lc`, `t_lp`). S18 nằm ở nhóm 11.
Kết quả đúng lúc căn chờ hoặc giỏ mở: không vào căn, không tạo bản ghi, không strike; bot hỏi kèm nút "đây là câu sửa cho căn này". Không bấm thì căn nguyên vẹn. Bấm thì đi luồng sửa.
Sửa: dòng 5 của hàm; dùng lại cơ chế `paste:fix` tại `feat_intake.py` 311 và 417–427 (token trong `renter_fixes`). Hiện nút chỉ có ở gợi ý cầu thuê và yêu cầu có `confirming`, nên phải mở rộng: nút mang id căn chờ, hoặc dấu của giỏ khi chưa có căn. `B21` bấm lúc căn chờ phải đổi giá căn đó; `B22` bấm lúc giỏ mở phải đưa câu vào bài trong giỏ.
Chạm thêm `feat_intake.py` 2057 `_handle_confirm_correction`, 2184, 2501, 2561, 2877, 3057.
Không được đỏ: `L1_*__t_39` (dưới 40 vẫn là sửa), `L1_S06__t_ll` (câu đọc ra listing đi đường cũ), mọi ô `t_junk_long` (not_rental và bài đầy đủ, vẫn từ chối có strike), mọi ô tin bán (lý do bán cũng là not_rental, vẫn từ chối).
Đang hỏi trường không phải căn chờ, gồm bước diện tích S12, bước điểm nổi bật S13, S14–S18, S34: tin không phải bài đầy đủ, bán, cầu thuê, tìm kiếm là câu trả lời, kể cả từ 40 ký tự và not_rental. Nhận được thì nhận, không nhận được thì hỏi lại như cũ, không hiện nút câu sửa (mọi ô `flow` đều kiểm). `L1_S13__t_hl`: câu điểm nổi bật 60 ký tự phải vào điểm nổi bật.
Đã biết, giữ nguyên theo quyết định 1/11: vách 39/40 ở ca ảnh rồi chữ rác (39 ký tự từ chối có strike, 40 ký tự hỏi nút ở S05, 5 giây sau ở S31 từ chối có strike), và vách 120 ký tự (`post_is_full_post` đúng từ 120 ký tự nên câu sửa 119 ký tự hỏi nút, 120 ký tự có strike).

Hai chỗ tôi suy, Codex làm theo bảng, ghi lại khi nộp: `t_junk_long` giữ từ chối vì chữ "not_rental" nếu đọc nguyên văn sẽ nuốt cả tin bán; và S31 (nháp ảnh chờ chữ, hết 5 giây) không tính là giỏ mở nên `t_junk`, `t_nof` từ chối có strike như lúc rảnh, trong khi S05 (giỏ chỉ có ảnh) hỏi kèm nút. Ở S05 chưa có căn, bấm nút thì câu ghép với ảnh đang chờ; bảng chưa có ô bấm cho ca này.

## Nhóm 2. Luật 2: ảnh và album kèm chữ lúc có căn dưới 2 giờ (10 ô)
Ô: S02, S15, S22 × `p_full`, `p_sale`, `p_renter`, cùng `B16`.
Hiện tại: `feat_intake.py` 3085–3096 cất ảnh vào `stray_photos` và hỏi, chú thích không qua phán định.
Sửa: gọi hàm định tuyến với chú thích trước nhánh stray. Bài đầy đủ là bài mới, không còn câu hỏi. Không chữ hoặc chữ ngắn hỏi như cũ.

## Nhóm 3. Thêm ảnh và ảnh từ mini app có chú thích (13 ô)
Ô: S19 × `p_full`, `p_sale`, `p_renter`, `a_full`, `a_sale`, `a_renter`, `f_album_full`; S20 × 6 ô đầu.
Hiện tại: ảnh vào căn đang thêm, chú thích bị cộng vào căn (`feat_listings.py` `_commit_addphotos` 803); tin bán lọt vào căn.
Sửa: `feat_intake.py` 2788–2791, 2854–2857 và `feat_listings.py` `_handle_add_photo` 771 gọi hàm định tuyến. Chữ ngắn và không chữ vẫn vào căn.

## Nhóm 4. Album bị tách khi bot đang hỏi ảnh (4 ô)
Ô: S16 × `a_none`, `a_short`, `f_album`, `f_album_full`.
Hiện tại: `feat_intake.py` 2922 xử lý từng ảnh; chỉ ảnh đầu vào căn, ảnh sau rơi xuống đường khác; album đầy đủ tách đôi.
Sửa: gom theo `media_group_id` rồi xử lý một lần, như đường album thường.

## Nhóm 5. Luật 3: cùng nội dung trong 10 phút (30 ô)
Ô: `RE_*` 18, `RM_599_*` 3, `RN_S01__t_full` 1, `RA_*` 4, `RT_*` 2, `RP_*` 2. Không được đỏ: `RM_601_*` (sau 10 phút là bài mới, 2 bản), `RO_S01__t_full` (môi giới khác), `RS_S01__t_full`.
Hiện tại: mọi lần gửi đều tạo bản ghi. `bot.py` 897 chỉ chặn từ lần thứ ba trong 1 giờ, lại tính vào strike.
Sửa: so nội dung đã chuẩn hoá (khoảng trắng, chữ hoa thường) với bản ghi và nháp của cùng môi giới trong 10 phút. Không dùng `content_hash` của `tg_listings` (`db/core.py` 671) để so: nó gồm cả file_id ảnh nên ca "cùng chữ, ảnh khác" không khớp. So chữ đã chuẩn hoá riêng cho cả bản ghi và nháp, không thêm cột.
Web giữ 409 hỏi trùng theo DUPWEB (`dupweb/test_dupweb.py::test_exact_same_content_is_also_asked`); luật 3 chỉ cho bot. Đây là khác có chủ đích giữa bot và web, không sửa web theo luật 3.
Áp cho cả chữ, ảnh có chú thích, album, forward, và lúc giỏ đang mở.
- Cùng chữ, ảnh giống: báo đã nhận, không tạo gì. Lần ba trở đi trong 10 phút cũng vậy (`RT_*`). Câu "đã nhận" không được chứa chữ "trùng": `test_paste_no_photo_bot.py::test_same_text_kept_three_times_is_not_punished_as_duplicate` cấm chữ đó.
- Cùng chữ, ảnh khác: đi màn hỏi trùng có sẵn `_ask_duplicate_confirm` (`feat_intake.py` 1638, nút `dup:view`, `dup:save`, `dup:skip`), không tạo im lặng (`RP_*`).
- Gửi lặp không bao giờ tính strike, kể cả cách nhau hơn 10 phút (`RS_S01__t_full`: ba lần cách 601 giây, ba bản, 0 strike, đang xanh). Nhánh strike ở `bot.py` 897 phải bỏ: ô này chưa chạm được nhánh đó, nên phải đọc code, đừng chỉ dựa vào ô xanh.

## Nhóm 6. Hẹn giờ thức giữa lúc xử lý (4 ô)
Ô: `TW_S03__t_corr`, `t_full`, `t_sale`, `t_renter`.
Hiện tại: `bot.py` 825 `await _keep_and_tell` rồi 826 mới bỏ giỏ; hẹn giờ chen vào giữa, bài được giữ hai lần.
Sửa: tách giỏ khỏi `_buffers` trước khi `await`.

## Nhóm 7. Luật 4: /huy khi không có gì (9 ô)
Ô: S01, S02, S20, S25, S28, S29, S30, S31, S32 × `c_huy`.
Sửa: `feat_listings.py` `cmd_cancel_addphoto` 854, nhánh không huỷ được gì trả lời một câu. S28 là tài khoản khoá, vẫn trả lời.

## Nhóm 8. Luật 5: câu tìm ngắn (18 ô)
Ô: `t_search` ở S05–S18, S26, S27, S31, S34.
Sửa: `bot.on_text` gọi hàm định tuyến trước `confirming` và `awaiting`. Kết quả tìm: gọi đúng `feat_listings._handle_query` hoặc `feat_premium.send_gate`; `awaiting`, `confirming`, ảnh chờ không đổi.
Không đụng S04: giỏ chữ + ảnh gộp câu ngắn như cũ, luật 5 không nêu trạng thái này.
Xem kỹ câu trả lời giá ở S15: "xem tin studio 7tr" đang thành giá 7tr; câu chỉ có số như "7tr" vẫn là câu trả lời. Dùng `listing_rules.search_step_applies`, không viết điều kiện mới.

## Nhóm 9. Luật 6: thoát luồng từng bước (27 ô)
Ô: S23 12, S24 10, `RST_*` 5.
Hiện tại: "Bán nhà 3 tỷ" ở bước giá được nhận làm giá, bài đầy đủ nhận làm câu trả lời.
Sửa: bộ nhập của luồng từng bước trong `feat_intake.py` (khối từ 3410) và ảnh tại 2935 gọi hàm định tuyến. Bài đầy đủ, tin bán, tin cầu thuê, ảnh có chữ đi như tin mới; câu trả lời bình thường vẫn là trả lời.
Ngay lúc dừng, ghi luồng dở thành nháp trong DB: `_guided_to_raw(answers)` (`feat_intake.py` 4240) cùng `answers["photos"]` vào `create_paste_draft` (`db/paste_drafts.py` 75). Sau khi ghi mới bỏ `guided` khỏi `user_data`. Bot báo đã giữ thành nháp. `RST_*` xoá sạch `user_data` sau tin để mô phỏng khởi động lại, rồi tìm nháp có "2PN" trong DB.
`utils.py` `clear_pending_steps` 602 ghi rõ câu trả lời không nằm ở đâu khác; không gọi nó với `keep_guided=False` trước khi ghi nháp.
Tin bị từ chối cũng dừng luồng và phải có nháp. Forward chữ và forward ảnh ở S23, S24 đang xanh, bảng chấp nhận luồng còn mở; nếu đi đường dừng thì cũng ghi nháp.
Ở bước ảnh, ảnh kèm chữ ngắn là câu trả lời (`S24__p_short`, `a_short` đang xanh, giữ nguyên).

## Nhóm 10. /menu làm mất giỏ (2 ô)
Ô: `S04__c_menu`, `S08__c_menu`.
Sửa: `utils.py` `clear_pending_steps` 602 đang bỏ giỏ chữ + ảnh không báo. Giữ bài thành nháp trước khi xoá, như giỏ chỉ có chữ.

## Nhóm 11. Nháp chờ mini app trả lời im lặng (4 ô)
Ô: S18 × `t_corr`, `t_junk`, `t_junk_short`, `t_nof`; ô `S18__t_search` thuộc nhóm 8.
Sửa: `feat_intake.py` 3174 thay `return` im lặng bằng một câu nhắc mở form.

## Nhóm 12. Giá đang có bị xoá (5 ô)
Ô: `G5__t_sale_short`, `G5__t_junk_long`, `G5__t_big`, `S15__t_sale_short`, `S15__t_junk_long`.
Đường thật, đã tái hiện: bot hỏi giá; môi giới điền giá 12tr ở mini app; tiến trình web không chạm được `user_data` của bot nên câu hỏi vẫn mở; môi giới gõ "300tr", "Bán nhà 3 tỷ" hay rác dài; giá vượt trần đi vào `parsed`, `db.update_listing(lenient=True)` tại `feat_intake.py` khoảng 3320 bỏ trường đó và ghi đè, căn còn giá trống. Bot chỉ nói "Giá thuê chưa hợp lệ".
Khi giá đang trống thì không mất gì, nên trước đây đo ở S15 chỉ thấy lúc dựng tay.
Sửa hai chỗ: tin bán và rác dài qua hàm định tuyến trước nhánh giá (3178); và giá trị bị loại phải giữ nguyên giá cũ, không ghi đè bằng trống. Thêm: trước khi hỏi tiếp, câu hỏi về trường đã có giá trị thì tự đóng.

## Nhóm 13. Nút (7 ô)
- `B21`, `B22`: nút câu sửa mới, xem nhóm 1.
- `B04`: `feat_intake.py` 2014 `_handle_hl_stage_text` dùng `update.message`, gọi từ nút (2131) thì vỡ. Dùng `reply` truyền vào.
- `B06`: `feat_intake.py` 323–331 `paste:cur` lấy căn đang chờ lúc bấm. Gắn id căn vào nút hoặc giữ id lúc hỏi.
- `B10`: `feat_intake.py` 373 `take_held_photos` chạy trước kiểm hạn mức, ảnh mất. Kiểm hạn mức trước.
- `B19`, `B20`: `feat_payment.py` 137 chỉ lưu file_id, 171–185 `receipt_no_cb` gọi `_handle_single_photo` với `caption=""` và `update.message` rỗng, vỡ ở `feat_intake.py` 3102, 3118, 3122. Lưu chú thích; `_handle_single_photo` dùng `reply` truyền vào.

## Nhóm 14. Trần tin mỗi giờ kiểm trước nội dung (2 ô)
Ô: `S34__p_sale`, `S34__a_sale` (hết hạn mức, bot hỏi trường, ảnh tin bán). Đây là đỏ mới của NAME so với main.
Kết quả đúng đã chốt: báo đủ tin trong giờ, không tính lỗi nội dung (`spam_content`), vẫn ghi cảnh báo trần giờ (`rate_limit`) qua `listing_rate_limit_attempt`, khớp main và S25. Sửa ở nhánh `awaiting` của `_handle_single_photo` (3140): kiểm trần trước phán định chú thích. Tin bán dạng chữ giữ như S25, chỉ các ô ảnh và album này đổi.

## Test phải xanh
Tệp duy nhất: `test_intake_matrix.py`, 1153 ô. Phải làm xanh 165 ô đỏ liệt kê trong `.coord/intake2/matrix/do_r4.txt` (TrueNestAssistant), giữ nguyên 984 ô đang xanh, 4 ô bỏ qua là bất khả thi. Phải nộp số: 1149 xanh, 0 đỏ, 4 bỏ qua.
Trước khi nộp chạy thêm mọi test nhắc tệp đã sửa (luật R26), ít nhất `tests/acceptance/intake2/test_intake2.py`, `test_intake2_r3.py`, `tests/acceptance/fwdfix/`, `tests/acceptance/pronoun/test_pron_spam.py`, `paste_no_photo/`, `dupweb/`. Nếu một test cũ ghim hành vi trái 7 luật thì báo, không tự sửa.
Ba test cũ đã viết lại 1/11, trong NAME: `test_fwdfix_r4.py::test_guard_cancel_with_nothing_pending_does_not_say_cancelled`, `test_pron_spam.py::test_duplicate_refusal_uses_brokers_word`, `::test_duplicate_strike_ladder_uses_brokers_word`. Hai test pronoun đang đỏ đúng lý do (2 bản; 1 strike) và phải xanh sau khi làm nhóm 5. Chạy từ gốc cây với `PYTHONPATH=<gốc cây> python -m pytest tests/acceptance/pronoun/test_pron_spam.py`; chạy trong thư mục pronoun sẽ lỗi thiếu module `db`.
Không sửa bảng để lấy xanh; ô nào cho rằng sai thì báo.

## Đường chạy từ cây NAME
Đã chạy được trên bản chép của cây này, HEAD 30cbdaa kèm 27 mục chưa commit, hai lần ở lượt trước cho cùng trạng thái mọi ô.
- Các tệp phụ thuộc đã nằm sẵn trong `D:\TrueNest\TrueNestNAME`, đều chưa được git theo dõi, đừng xoá: `tests/acceptance/intake2/test_intake2.py`, `test_intake2_r3.py`, `tests/acceptance/fwdfix/`, `.coord/fwdfix/sim/corpus.json` (giống hệt byte với bản ở `D:\TrueNest\TrueNestAssistant\.coord\fwdfix\sim\corpus.json`). `test_fwdfix.py` đọc corpus ở đường đó khi không có `tests/acceptance/sim/corpus.json`; thiếu thì lỗi ngay lúc nạp, chép từ TrueNestAssistant.
- Chép bảng vào cây: `cp /d/TrueNest/TrueNestAssistant/.coord/intake2/tests/test_intake_matrix.py /d/TrueNest/TrueNestNAME/tests/acceptance/intake2/`
- Chạy tuần tự từng lô, không `-n`, trong `D:\TrueNest\TrueNestNAME\tests\acceptance\intake2`, mỗi lô khoảng 1–3 phút:
```
export LISTING_AI=0 PYTHONIOENCODING=utf-8 PYTHONUTF8=1 BOT_DB_PATH=<tệp tạm ngoài cây> MATRIX_LOG=<log.jsonl>
python -m pytest test_intake_matrix.py -q --no-header -p no:cacheprovider --tb=no -k "Matrix and (test_S0)"
```
Lần lượt thay `test_S0` bằng: `test_S1`; `test_S2`; `test_S3`; `test_T5 or test_TW or test_TP`; `test_RE or test_RM or test_RN or test_RO or test_RA or test_RT or test_RP or test_RS or test_L1 or test_G5 or test_HH or test_B`.
Xoá log trước khi chạy vì `MATRIX_LOG` ghi nối tiếp. Bộ này mất khoảng 12 phút, chạy nền.
