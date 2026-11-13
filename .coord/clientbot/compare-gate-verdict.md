# Vòng chốt COMPARE: phán quyết (1/11/2026, giờ máy Calgary)

**KHÔNG ĐẠT.** Phần máy chủ, quyền, ghi ý muốn và x/5 đúng; phần giao diện chưa cho khách xem ảnh căn, bảng so sánh vỡ khi số căn khác 5, và tên môi giới lọt được link liên hệ.

Cây: D:\TrueNest\TrueNestCB1, main 30cbdaa, chưa commit. Không sửa code sản phẩm. Gác cổng thêm hai thứ, đều trong tests/acceptance/compare/: sửa compare_harness.py và tệp mới test_compare_gate_new.py (16 test: 15 đỏ thật trên code hiện tại, 1 đang xanh để bắt đột biến 13). Bộ 254 test cũ giờ xanh (253 trong lượt cả thư mục, 1 đỏ vì lỗi socket rồi chạy lại đạt, xem mục Máy); 15 test mới phải xanh sau khi sửa.

## Đã chứng minh: lỗi sản phẩm

### Mức cao
1. **Khách không thấy ảnh căn ở đâu cả, và trang chi tiết bỏ phần lớn dữ liệu máy chủ đã gửi.** Máy chủ trả `thumb`, `photos`, `amenities`, `floor_text`, `direction_text`, `fee_text`, `electric_text`, `water_text`, nhưng trang không đọc một trường nào (tìm trong pages-offers.js: 0 chỗ). Thẻ căn (dòng 39-46) là ô chữ có khoảng trống; tờ ngắn (118-125) thiếu ảnh và cọc; trang chi tiết (197-210) chỉ có 7 dòng; bảng so sánh cũng không có ảnh. Trái đặc tả 1.1, 2.4 và luật "nội dung đầy đủ" của CLAUDE.md: khách phải chọn môi giới mà không thấy căn trông thế nào. Ảnh chứng: brokers-light.png, detail-light.png so với D-moi-gioi-light.png.
   Sót vì cảnh thử không có ảnh web, và test chỉ kiểm khoá `photos` trong JSON.
   Sửa: hiện `thumb` ở thẻ + đầu cột + tờ ngắn, thêm cọc vào tờ ngắn; trang chi tiết hiện ảnh, tiện ích, tầng, hướng, phí, điện, nước. Căn không có ảnh web cần ô thay thế (căn do bot lưu có thể chỉ có mã ảnh Telegram; tỉ lệ chưa đo).
   Test: `test_a_home_card_shows_its_photo`, `test_the_detail_page_shows_the_photos_and_the_facts_the_server_sends`.
2. **Bảng So sánh chỉ đúng khi có đúng 5 căn.** offers.css:32 dùng `repeat(var(--offer-count,5),144px)` mà không nơi nào đặt `--offer-count`, nên luôn là 5 cột. Đo ở 390px: 6 căn thì cột thứ 6 rơi xuống dòng dưới (đỉnh cột 165 165 165 165 165 281), lệch hết mọi hàng; 2 căn thì có 432px cột trống. Bốn môi giới gửi 6 căn là chuyện thường, vì mỗi người gửi tối đa 5. Sót vì cảnh thử có đúng 5 căn.
   Sửa: JS đặt `--offer-count` bằng số căn, hoặc dùng cột tự động.
   Test: `test_every_column_stays_on_one_line_and_none_is_empty[2]`, `[6]`.
3. **Tên môi giới lọt link liên hệ.** `redact_phones` chỉ che số. Đo: "Linh fb.com/linh.tran", "Linh t.me/linhbroker", "Linh zalo.me/g/abc123" đi nguyên vào JSON (renter_offers.py:298) và lên màn. Vi phạm mục 5 và Must not happen 4, phá đúng thứ lượt này giữ: không lộ liên hệ trước CB3. Tên hiển thị là chữ tự do của môi giới.
   Sửa: một hàm làm sạch tên riêng cho màn khách, bỏ mọi từ có dấu chấm, gạch chéo hoặc @, rồi mới che số. Không sửa `mask_contacts` dùng chung.
   Test: `test_a_broker_name_cannot_carry_a_contact_link` (3 ca).

### Mức vừa
4. **Lưu thất bại thì im lặng.** pages-offers.js:151: lỗi nào cũng chỉ đóng tờ xác nhận. Mất mạng, 409 `read_only`, 409 `broker_unavailable`, 401 đều không có một chữ nào. Khách tưởng đã chọn. Đo cả hai ca: mất mạng và yêu cầu hết hạn trong lúc đang mở trang (máy chủ trả 409 đúng, trang giấu đi).
   Sửa: mất mạng hiện `offer_error_network` và giữ dấu tích; 409 hiện chữ máy chủ gửi rồi tải lại trang; 401 sang trạng thái session.
   Test: `test_a_failed_save_tells_the_renter_and_keeps_the_choice`, `test_a_request_that_ran_out_while_the_page_was_open_says_so_on_tap`.
5. **Trang chi tiết không có đủ bốn trạng thái (luật B13).** pages-offers.js:213-216: đang tải là trang trắng (không có chữ); mất mạng, hết phiên và không tìm thấy đều là cùng một trang trắng `missing`, không nút thử lại.
   Sửa: dùng lại cách hiển thị trạng thái của màn chính.
   Test: `test_the_detail_page_has_its_failure_states` (2 ca), `test_the_detail_page_says_it_is_loading`.
6. **Tiêu đề "Căn hộ 2 Sơn Trà" đọc như căn số 2.** renter_offers.py:199-202 ghép số phòng trần. Đặc tả 2.3 ví dụ "Căn 2PN Sơn Trà". Ảnh: 3 trong 5 thẻ của màn chính. Ở màn cố tình giấu số căn thì đây là câu hiểu sai đáng ngại.
   Sửa: dùng chữ phòng theo ngôn ngữ (thêm kind cho đủ 5 ngôn ngữ). Test: `test_a_title_without_a_building_names_the_rooms_not_a_bare_number`.

### Mức thấp (sửa cùng lượt được thì sửa, không đáng một vòng riêng)
7. Căn studio ra "Căn studio Studio Sơn Trà" (renter_offers.py:199-202). Test: `test_a_studio_title_does_not_say_studio_twice`.
8. Yêu cầu khách tự đóng, qua ngày hết hạn thì đổi lý do thành "hết hạn" (renter_offers.py:315: kiểm hết hạn trước đóng). Test: `test_a_request_the_renter_closed_stays_closed_after_its_date_passes`.
9. Dòng khối thiếu "khớp 5/5" như đặc tả 1.1 (có `best_fit` nhưng không dùng); `offer_legend_best` gửi về mà không hiện; đầu cột bảng cao 116px mà trống vì chưa có ảnh; nút Xác nhận và Huỷ cùng kiểu, không có nút đặc màu.
10. tests/acceptance/reqedit/test_reqedit_gate.py đã nới từ bằng chính xác sang "mọi khoá `offer_*` đều được", nên khoá offer lạ lọt vào trang công khai không bị bắt. Đặc tả mục 6 nói "không thêm gì khác". Test COMPARE chỉ kiểm 6 khoá có mặt. Sửa: khoá đúng tập 12 khoá.
11. Chữ `offer_cheaper_short` bản ru/zh/ko mất nghĩa "giảm" (xem I). Câu này chưa hiện cho ai vì `cheaper_by_vnd` luôn rỗng.
12. Câu SQL trong renter_offers.py (`_opaque_code`, truy vấn brokers/spam_strikes) là tầng miền gọi DB trực tiếp; không phạm R24 về telegram/webapp, nên chuyển vào db/renter.py khi tiện.

## A. Test hết hạn đỏ lúc có lúc không: lỗi của test, đã tìm ra gốc, đã sửa
Không liên quan ngày 1/11, không liên quan thứ tự tệp theo nghĩa thông thường, sản phẩm không sai.
Cơ chế: `api_renter.py` viết `from db.core import _now`. Khi chạy riêng thư mục compare, chưa ai nạp `webapp.server` trước, nên fixture `app` của test đầu tiên nạp nó trong lúc `db.core._now` đang bị thay bằng đồng hồ giả của test đó. `api_renter._now` giữ luôn đồng hồ giả ấy, cả buổi không trôi. Đồng hồ dừng ở giờ bắt đầu cộng 240 giây (4 lần gửi đề xuất, mỗi lần +60). Còn `expire()` ghi `expires_at = giờ thật − 60`. Vậy test chỉ đạt nếu tới lượt nó trước giây thứ 300.
Số đo: đầu dò in đồng hồ bị giữ từ test đầu tiên (t+1,1 s); chạy cả thư mục, test tới lượt ở t+257,5 s, đồng hồ trễ 17,7 s, đạt, cách ngưỡng 42 s; 254/254 hai lần. Dựng lại xác định: hai test, chờ 130 s, trễ 71,7 s: đỏ đúng thông báo `[data-read-only]`. Sau khi sửa, cùng phép đó: 2 đạt.
Vì sao 3/3 đỏ của máy: chạy dưới tải, tổng thời gian các tệp đo trong lượt đột biến là 327 s, vượt 300 s. Lúc tối 31/10 máy rảnh nên đạt (phần này suy từ cơ chế; thời lượng ba lần đỏ không được ghi lại). Chạy trong xdist đạt vì tệp khác nạp `webapp.server` lúc chưa có đồng hồ giả.
Sản phẩm thật không có đồng hồ giả, `_now` là giờ thật. Đã sửa: fixture `app` đặt `api_renter._now` về giờ thật, đúng lời hứa ở đầu harness. Không bớt assert.
Ghi chú ngoài lượt: harness reqedit có cùng cái bẫy; chưa thấy test nào của nó phụ thuộc giờ thật, chưa kiểm hết.
Đối chứng không đo được: ca "riêng test hết hạn, chờ 130 s" hỏng do đầu dò của tôi (module chưa nạp), không có số. Không ảnh hưởng kết luận vì hai ca trước/sau sửa đã đủ.

## B. Đột biến 13: lỗ hổng test nhỏ, đã bịt
Không tương đương hẳn. Ở mức trang, dòng rỗng bị `if not homes: continue` bỏ nên không hiện. Nhưng đặc tả 2.6 ghi hàm chỉ trả dòng có căn, và dòng rỗng vẫn đặt `created_at` của môi giới nếu họ giữ chỗ ở yêu cầu ghép này mà gửi căn ở yêu cầu ghép khác, làm lệch thứ tự hoà (đọc code, chưa dựng ca thật). Thêm `test_the_reader_itself_leaves_out_a_broker_who_only_holds_a_slot`, xanh trên code hiện tại, đỏ khi tôi bỏ bộ lọc ngay trong tiến trình. Đột biến giờ bị bắt: 42/42.

## C. Hai test test_anthropic_workspace đỏ: không do lượt này
Đây là hai test `listing_ai`, không phải `translate`. Bốn tệp tests/acceptance/fwdfix/test_fwdfix*.py đặt `os.environ["LISTING_AI"] = "0"` ngay lúc nạp (test_fwdfix.py:26, r3:27, r4:30, r5:30) và không trả lại; `_call_model` thấy "0" thì trả None. Chạy đầy đủ thì mọi worker đều nạp bốn tệp này. Đo: chạy `test_fwdfix.py` cùng `test_anthropic_workspace.py`: 2 đỏ, y hệt trên cây CB1 và trên bản xuất main 30cbdaa; riêng tệp workspace: 4 đạt. Tệp fwdfix và listing_ai không nằm trong diff COMPARE. Lỗi có từ commit 30cbdaa.
Việc riêng cho lượt dọn: fwdfix dùng monkeypatch thay vì đặt thẳng biến môi trường.

## D. Riêng tư
Đạt, trừ lỗi 3. Đường dựng JSON là danh sách cho phép, không trả `parsed`. Môi giới bị khoá ẩn ở GET màn chính, `summary`, `best`, trang chi tiết (404) và POST (404 không ghi dòng nào). Mã con ngẫu nhiên theo yêu cầu, `floor_text` và các số đi qua `_number` nên chữ lạ thành "—". Tên toà chỉ qua danh mục.
Ảnh: tên tệp R2 là uuid, mã Telegram bị lọc, không lộ id.
`ward`/`district` được in nguyên: đã thử đường form web, bị từ chối `not_in_catalog`, nên không phải lỗi ở đường đó. Đường bộ đọc bot và AI: thấy có kiểm danh mục ở listing_ai, chưa đọc hết. **Chưa ai kiểm trọn.**
**Nghi, có sẵn ở main:** `prepare_photo_bytes` (photos.py) trả nguyên ảnh nếu cạnh không vượt giới hạn, nên EXIF có thể còn, kể cả GPS, trên ảnh R2 công khai; `/s/` cùng cảnh ngộ. Chưa đo bằng tệp thật. Đáng đo trước khi mở cho khách, vì ảnh và vị trí chính xác là thứ màn này giấu.

## E, F. Ghi ý muốn và quyền: đạt
Chỉ gọi `add_contact_intents`, không đụng `choose_broker`, `set_phone`, trạng thái, hàng gửi tin. `INSERT OR IGNORE` nên gửi lại không đổi `created_at`. Khoá chính theo yêu cầu + môi giới nên hai khách không đụng nhau. Migrate chỉ `CREATE TABLE IF NOT EXISTS`. Thứ tự kiểm khớp 2.5; mã lạ hoặc bị khoá thì không ghi dòng nào.
Ba tuyến role renter, 503 khi thiếu token, 404 cùng thân. `_ownership_ok` không đổi; chỉ thêm `offer` vào UNOWNED_PARAMS. R25: dòng bị xoá trong diff chỉ là các dòng được viết lại để nối thêm (KINDS, SLOTS_EXAMPLE, UNOWNED_PARAMS, dấu phẩy api2.js, dấu ngoặc feat_renter). Không có hành vi cũ nào mất.
Dấu tích không mất khi xem chi tiết rồi quay lại: tôi nghi rồi đo, đạt, nên bỏ test đó.

## G. x/5
Đúng đặc tả mục 3: `fit_score` không gọi điểm môi giới, công thức nguyên, trần 4, so giá số nguyên. Đọc code và 44 test bảng.
Ý kiến, đã thách thức nhận định "phần lớn 5/5": đúng, và còn hẹp hơn. Bộ lọc cứng loại căn sai phòng, sai khu, quá giá trước khi gửi được, nên khi mới gửi điểm gần như chỉ có hai mức: 5 (mọi thứ rõ) hoặc 4 (có điều chưa rõ). Tính với yêu cầu đủ 5 tiêu chí (tổng trọng số 10): thú cưng "phải hỏi" chỉ trừ 0,5 → 4,75 → trần thành 4; giá vượt nhẹ cũng ra 4. Hai chuyện khác hẳn cùng một nhãn. Điểm 3 cần giá và phòng cùng chưa rõ; 0–2 chỉ xuất hiện sau khi khách sửa yêu cầu.
Số không sai, nhưng nó là cờ "có gì chưa rõ", không phải thang điểm. Đề xuất cho chủ dự án, không chặn lượt này: hiện kèm tiêu chí chưa đạt đầu tiên ("Khớp 4/5 · Thú cưng: phải hỏi"), `fit_criteria` đã trả sẵn; cổng kiểm: đo phân bố trên đề xuất thật khi có. Chưa có dữ liệu thật nên phân bố này mới là suy từ luật.

## H. Giao diện
Đạt: khung đầu 390px thấy giá + môi giới ngay (Theo môi giới và So sánh); không cuộn ngang cả trang; bảng cuộn trong khung, cột nhãn ghim; không tự vẽ nút quay lại; tờ xác nhận nêu đúng tên; sáng và tối đúng palette. Màu ảnh đại diện khác nhau giữa các ảnh là do mỗi lần chụp có mã mới, không phải lỗi.
Không đạt: thiếu ảnh (lỗi 1). So với mẫu D thì màn nghèo hơn rõ rệt.
Không kiểm: Telegram thật, bàn phím.

## I. Dịch
So mọi khoá của OFFER_KINDS và `btn_offers` với bản dịch ngược mù, 3 ngôn ngữ (ru, zh, ko; tệp dịch ngược không có en).
- `offer_intent_saved`: cả ru, zh, ko đều nói đã ghi lại, bước tiếp theo là xác nhận số, môi giới chưa được báo. Không câu nào nói môi giới đã nhận hay sẽ gọi. Đạt.
- Sai nghĩa nhẹ một chỗ: `offer_cheaper_short` (lỗi 11).
- `offer_block_meta` ko "{n}개" dùng từ đếm chung, hiểu được, không sai.
- zh `offer_studio` = 开间: đúng từ thường dùng cho studio trong tin nhà, và trùng `edit_property_studio`. "Phòng đơn mở" chỉ là cách dịch ngược, không phải lỗi. ko 원룸 cũng vậy.

## Máy, ngoài các mục trên
Trong lượt chạy cả thư mục sau khi sửa, `test_loading_state` đỏ một lần vì `net::ERR_NO_BUFFER_SPACE` lúc mở trang (Windows hết bộ đệm socket sau hơn 30 trình duyệt liên tiếp); chạy lại đạt. Lỗi môi trường, nhưng là lần chập chờn mới, nên giữ để theo dõi. Bộ đầy đủ, sim, đột biến không chạy lại, theo đề.

## Vòng sau (gọn)
Codex sửa 1–8, kèm 9, 10 nếu tiện. Không sửa test_compare_gate_new.py. Kiểm: 15 test mới + test_compare_ui.py + test_compare_more.py + test_compare_privacy.py; chụp lại ảnh brokers, detail, compare với cảnh có ảnh và 6 căn; thêm bộ đầy đủ ở vòng định cho đạt.

## Tệp để commit khi đạt (đúng tên)
Sửa: db/match.py, db/renter.py, docs/design/navigation-2026-10-17.md, feat_renter.py, renter_text.py, tests/acceptance/reqedit/test_reqedit_bot_web.py, tests/acceptance/reqedit/test_reqedit_extra.py, tests/acceptance/reqedit/test_reqedit_gate.py, tests/test_backend_hardening.py, webapp/api_renter.py, webapp/server.py, webapp/static/v2/api2.js, webapp/static/v2/index.html, webapp/static/v2/router.js
Mới: renter_offers.py, webapp/static/v2/offers.css, webapp/static/v2/pages-offers.js, tests/acceptance/compare/MUTATIONS.md, tests/acceptance/compare/compare_harness.py, tests/acceptance/compare/test_compare_api.py, test_compare_auth.py, test_compare_cheaper.py, test_compare_contact.py, test_compare_fit.py, test_compare_gate_new.py, test_compare_more.py, test_compare_privacy.py, test_compare_text_bot.py, test_compare_ui.py (đều trong tests/acceptance/compare/)
Không kèm: _task_*, _norm/, __pycache__.

Chưa ĐẠT nên chưa viết nội dung commit.
