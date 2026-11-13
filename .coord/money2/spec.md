# MONEY2 - đặc tả vòng 0 (nút tr/k, phí quản lý số nhỏ, siết câu trả lời giá)

Đo trên main cc51e76 (bản sạch C:\tmp\mny2-base, ngày 1/11 giờ Calgary), không đụng các cây đang sửa, không ghi DB thật. MONEY2 làm SAU khi MONEY vào cây (cần `moneyRead`, `moneyCommit`). Quyết định gốc: .coord/money/spec.md mục 9.

## 1. Quyết định của chủ dự án (2/11 VN)
1. Giữ bàn phím số, thêm hai nút nhỏ "tr" và "k" cạnh mọi ô tiền đi qua forms.js. Gõ 10 bấm tr thành 10tr rồi đi đường rời ô của MONEY, ra 10.000.000.
2. Phí quản lý số nhỏ hỏi lại như giá thuê, một luật chung bot và web.
3. Giá thuê có phần không đọc được thì từ chối và hỏi lại. Không làm hỏng đường đọc tin đăng (0 bài đổi) và giữ câu trả lời hợp lệ thật.

## 2. Hiện trạng đã đọc
Nơi gọi hai bộ đọc giá:
| Nơi gọi | Bộ đọc | Là đường nào | Việc phải làm |
|---|---|---|---|
| parser.py:1379 `parse_listing` | `parse_price` | ĐỌC TIN ĐĂNG | Giữ nguyên |
| db/listing_rules.py:601 `highlight_repeats_field` | `parse_price` | Điểm nổi bật lặp trường | Giữ nguyên |
| db/money.py:83 (cuối `parse_price_answer`) | `parse_price` | Dự phòng câu trả lời | Chỉ chạy khi qua cổng mới |
| feat_intake.py:3763 bước giá của luồng hỏi từng bước | `parse_price` | TRẢ LỜI | Đổi sang `parse_price_answer` |
| feat_refresh.py:79 giảm giá lúc làm mới | `parse_price` | TRẢ LỜI | Đổi sang `parse_price_answer` |
| feat_intake.py:2768 hỏi giá còn thiếu | `parse_price_answer` | TRẢ LỜI | Tự theo |
| feat_listings.py:1108 sửa giá | `parse_price_answer` | TRẢ LỜI | Tự theo |
| db/validate.py:249 `listing_value` (web, `_check_parsed_value`) | `parse_price_answer` | TRẢ LỜI (chữ) | Tự theo |
| webapp/api.py:509 `_expected_value_matches` | `parse_price_answer` | So bản chụp form | Tự theo, chỉ nhận số đã lưu, không đi dự phòng |

Lỗi tìm thấy: hai đường bot gọi thẳng `parse_price` nên chưa có luật của `parse_price_answer`: "-5tr" lưu 5tr, "14,5" và "12m" không đọc được. Không đổi hai dòng này thì "12tr abc" vẫn lọt.

Tin AI (`listing_ai.py:334`) chỉ nhận giá là số, `parse_listing` trả số: không có đường đọc tin nào đưa chữ vào `listing_value`.

Phí quản lý: bot `feat_listings.py:1210` dùng `float(t.replace(",", "."))`, web đi `to_number(money=True)`. Bot từ chối "500k", "2tr"; web đọc được. `to_number` thử `float` trước `parse_money` nên "500.000" ra 500 và "1.500" ra 1,5 ở cả hai đường. Cùng lỗi đó còn ở `client_money` và `commission_money` (validate.py:52, :63) nhưng ngoài lượt này.

Lượt INTAKE2 (cây TrueNestNAME, gốc 30cbdaa, chưa commit): diff parser.py +90 -7 chỉ ở vùng nhận diện bài bán và nhu cầu thuê (quanh dòng 1664-1820), KHÔNG đụng `parse_price` (dòng 85) hay `parse_listing`. Dòng thêm mới không gọi `parse_price`/`parse_money`; chỉ một chỗ gọi lại `price_answer_is_new_post`. Hunk feat_intake.py không chạm dòng 2868-2881 hay 3763; hunk feat_listings.py chỉ ở dòng 872. db/money.py, db/validate.py, feat_refresh.py không đổi. Từ 30cbdaa tới cc51e76 các tệp này cũng không đổi. Cây MONEY (TrueNestMNY) đã ở cc51e76, sửa forms.js và pages-forms.js, chưa commit.

## 3. Nút tr và k (hợp đồng của test)
### 3.1 Dựng
Trong nhánh `default` của hàm vẽ ô ở forms.js, khi `f.type === 'money'`: ô và hai nút xếp một hàng. Chữ nút đúng "tr" và "k". `type="button"`. Mọi form qua `create()` tự có: giá thuê, phí quản lý, ngân sách, hoa hồng lúc tạo deal, min/max ở form yêu cầu của khách. Ô sửa hoa hồng pages-lists.js:502 tự viết, không qua forms.js, KHÔNG làm (câu 3 của MONEY đã để nguyên).

### 3.2 Thiết kế
Màu qua token (`--c-icon-btn-bg`, `--c-accent` là hai token đã có), không mã hex: `forms.js` và `app2.css` hiện 0 mã hex. Phông kế thừa như ô. Nút đã `user-select:none` nhờ luật chung app2.css:16; ô vẫn chọn được chữ. Không có `position:fixed/sticky`, không thêm thanh đáy. Ở 390px ô rộng tối thiểu 150px, không cuộn ngang. Bấm nút rung `impactOccurred` qua lớp gom rung (CLAUDE.md mục 10), `onValue` sẵn có đã rung `select`; một lần rung là đủ.

### 3.3 Bấm nút thì sao (đề xuất của vòng 0, chủ dự án giao định nghĩa)
| Ô đang chứa | Bấm tr/k | Lý do |
|---|---|---|
| Số dưới 1.000, kể cả thập phân ("10", "9,5", "14.5", "0,5") | Gắn đơn vị rồi đổi thành số đầy đủ: 10 + tr = 10.000.000, 500 + k = 500.000 | Quyết định 1 |
| Số từ 1.000 trở lên ("14.500.000", "500.000", "1.500") | Không đổi | Bấm hai lần không được nhân: 500 + k rồi k nữa không thành 500 triệu. Giữ số thuần, không lưu trạng thái |
| Chữ có đơn vị đọc được ("10tr", "12tr5", "7.500.000đ") | Chỉ đổi thành số của chính nó (như rời ô), không nhân thêm, không thay đơn vị: "10tr" + k = 10.000.000 | Nút không phải phép đổi đơn vị. Cùng kết quả dù trình duyệt rời ô trước khi nhận cú bấm |
| Chữ không đọc được ("12tr abc", "1.500tr", "abc") | Giữ nguyên | Không bịa số. Máy chủ từ chối (mục 4.3) |
| Trống, hoặc "0" | Giữ nguyên | Không có gì để gắn |

Gắn đơn vị rồi mà `moneyRead` không đọc được thì giữ nguyên ô. Cú bấm đi cùng đường với gõ (`onValue`): cập nhật `values`, form tính là đã đổi, gợi ý "dưới 1.000 đ" tắt, lỗi dưới ô xoá. Hệ quả cần biết: lỡ bấm tr khi muốn k thì phải xoá ô gõ lại (xem 7.4).

## 4. Luật phía máy chủ
### 4.1 Một nơi
Không thêm bộ đọc thứ hai. Giá: `db/money.py:parse_price_answer`. Phí: nhánh `management_fee` của `listing_value` dùng `parse_money`. Bot đưa chữ nguyên vào cùng nhánh đó.

### 4.2 Phí quản lý
Trong `listing_value`, với giá trị là CHỮ: đọc bằng `parse_money` trước, không đọc được mới tới `to_number`. Nếu 0 < số < 1.000: `FieldError("management_fee", "price_maybe_millions", int(số * 1_000_000))`. Số 0 vẫn hợp lệ (không có phí), chữ rỗng vẫn là None, trần 20 triệu giữ nguyên. Khác giá thuê có chủ ý: "2,5" của phí bị hỏi lại, không đọc thẳng thành 2,5 triệu, vì phí 2,5 chưa chắc là triệu.

Giá trị SỐ không bị hỏi: `update_listing` kiểm lại cả `parsed` ở chế độ nghiêm (db/listings.py:226), hàng cũ đang giữ số nhỏ (lỗi `num()` MONEY đã sửa) mà bị chặn thì mọi lần sửa khác của căn đó sẽ hỏng. Web gửi chữ vì `moneyParse().value` luôn là chuỗi (đã đọc trong bản MONEY) và MONEY đã đưa phí qua `money()`.

Bot: `_validate_edit` nhánh phí, nếu `money.looks_like_amount(t)` thì trả chữ nguyên để lần ghi (đi `listing_value`) quyết; chữ khác giữ câu cũ (tests/acceptance/pronoun/test_pron_gate_r3.py:39 ghim câu của "xyz"). Lý do không trả lỗi ngay trong `_validate_edit`: ở bước hỏi thêm sau khi lưu (feat_intake.py:2871-2879, `optional_followup`), lỗi từ đó đẩy chữ sang `_process_buffer` như bài mới, "2" sẽ thành bài đăng. Trả chữ về thì `_try_bot_field_update` (:2882) báo lỗi và vẫn ở câu hỏi cũ.

Trên bot, phí chỉ nhập được ở câu hỏi thêm sau khi lưu (feat_intake.py:1307). Màn sửa căn của bot không có mục phí: `_EDIT_QUESTION` (feat_listings.py:1020) thiếu khoá này, ai gọi `editfield:...:management_fee` sẽ gặp KeyError (đo được khi chạy test; danh sách nút không đưa ra mục đó). Lượt này không thêm.

### 4.3 Câu trả lời giá
Giữ nguyên các nhánh trên của `parse_price_answer`. Trước dự phòng `parse_price`, thêm cổng: chỉ xét DÒNG ĐẦU có chữ, và trong dòng đó chỉ phần trước dấu `,` `;` `.` `!` `?` có khoảng trắng theo sau (mệnh đề sau dấu đó tự do như dòng sau; "1,500tr" không có khoảng trắng nên không bị cắt); bỏ một cụm dẫn đầu (giá, giá mới, giá thuê, giá cho thuê, thuê, cho thuê, rent, price, tầm, khoảng, có và không dấu, kèm `:` `=` `.` `-`); bỏ phần đuôi (/tháng, /th, một tháng, mỗi tháng, 1 tháng, tháng, month, nhé, nha, ạ, thôi, có thương lượng, tl, (tl), dấu câu); phần còn lại phải là một trong ba: `parse_money` đọc được, khoảng "A - B" (B đọc được, A đọc được hoặc là số; nối bằng - – — ~ đến tới), hoặc số tiền đô ($500, 500$, 500 usd). Không qua cổng thì trả None. Dòng sau dòng đầu vẫn tự do như hôm nay (bị test SMALLFIX ghim). Mệnh đề sau dấu phẩy tự do vì hai test đối chứng cũ (tests/acceptance/e2efix3/test_e3_q3_intake_price_paste.py:78, test_e3_z10_paste_while_editing.py:69) ghim "Giá mới 13tr nhé, chủ nhà vừa giảm cho khách thuê lâu" lưu 13tr: bản cổng đầu từ chối câu này và làm đỏ hai test đó, nên đã sửa cổng, không sửa test.

Bất biến: lượt này chỉ biến kết quả hôm nay thành None, không bao giờ thành số khác. Con số vẫn do `parse_price` trả.

Bot trả lời bằng câu hỏi lại sẵn có của từng đường, web trả 400 `not_a_number`. Ô web giữ nguyên chữ (MONEY).

### 4.4 Chưa quyết, KHÔNG có trong test (xem 7.2)
"12tr cọc 1 tháng", "12tr chưa phí", "12tr bao phí", "12tr 2pn", "12tr+" (bản thử từ chối); "12tr, cọc 2 tháng", "12tr\nabc", "12tr, abc", "15tr, 1500 nghìn", "12tr; 1500k" (bản thử giữ số đầu vì phần sau dấu tự do).

## 5. Số đo trên main (bảng ghi trước khi siết)
122 câu mẫu, chạy `parse_price_answer`, `parse_money`, `parse_price`, `listing_value`. Tệp: C:\tmp\mny2-probe\main.txt (bản đầy đủ), test_money2.py giữ `KEEP`, `REFUSE`, `STILL_NOTHING`.

| Nhóm | Hôm nay | Sau bản thử |
|---|---|---|
| "12 triệu/tháng", "12tr/th", "12tr/tháng", "12tr một tháng" | 12tr | 12tr |
| "10-12tr", "10~12tr", "10 đến 12tr" | 12tr (số CAO) | như cũ |
| "10tr-12tr", "từ 10tr đến 12tr", "10-12 triệu/tháng" | 10tr (số THẤP) | như cũ |
| "giá 12tr", "tầm 12tr", "12tr nhé", "12tr thương lượng" | 12tr | 12tr |
| "$500", "500 usd/tháng" | 13tr | 13tr |
| "12tr abc", "abc 12tr", "12tr5abc" | 12tr | từ chối |
| "15 triệu 1500 nghìn", "15tr 1500k" | 15tr | từ chối |
| "1.500tr", "1,500tr", "1.500 triệu" | 1,5 tỷ (bot; web out_of_range) | từ chối |
| "7.500.000k" | 7,5tr | từ chối |
| "12tr rưỡi" | 12tr (mất nửa triệu) | từ chối |
| "12tr/ngày", "12tr/tuần", "12tr/năm", "12tr/người" | 12tr | từ chối |
| "12000000/tháng", "500k/tháng", "500k/đêm", "$500/week" | không đọc | như cũ |

Bản thử đổi 22/122 câu, cả 22 từ một số sang None, 0 câu sang số khác; `parse_price` 0 câu đổi.

Phí quản lý trên main: "2" lưu 2 đ, "2,5" lưu 2,5 đ, "500" lưu 500 đ, "500.000" lưu 500 đ, "1.500" lưu 1,5 đ.

Đường đọc tin đăng:
| Bộ | Số bài | Bài có giá | `parse_price`/`parse_listing` đổi | `price_answer_is_new_post` đổi |
|---|---|---|---|---|
| .coord/fwdfix/sim/corpus.json | 30 | 25 | 0 | 0 |
| TrueNestPARSEGOLD/gold_posts.json | 300 | 258 | 0 | 0 |

0 ở đây đúng do cấu tạo vì bản thử không sửa parser.py và parser.py không gọi db/money.py; phép đo có thấy thay đổi (cột dưới), `test_no_post_changes_on_the_post_reading_path` ghim bằng `post_path_baseline.json`.

Đường TRẢ LỜI khi cả bài bị dán vào ô giá (không phải đường đọc tin): 25/30 và 258/300 bài đổi `parse_price_answer` sang None. Trong đó phần lớn đã bị `price_answer_is_new_post` chặn trước; còn 2/30 và 13/300 bài lọt: hôm nay bot lấy giá của bài đó gán cho căn đang chờ, sau bản sửa bot hỏi lại. 0 bài đổi sang số khác. Trên web không có bước chặn bài mới, bài dán vào ô giá giờ trả 400.

Bộ `.coord/intake2/measure/blind*.json` không dùng (khác dạng, bài tự viết).

## 6. Bot = web (trong test)
Giá: bốn đường bot (sửa, hỏi thiếu, làm mới, từng bước) và PUT web với 6 câu đọc được, 4 câu từ chối. Phí: câu hỏi thêm trên bot và PUT web cùng số, cùng cách hỏi lại. Nút: bấm nút trên web bằng gõ chữ đơn vị trên bot.

## 7. Câu hỏi chưa có quyết định (không tự chốt)
1. **Gợi ý khi phí từ 21 tới 999.** Luật "nhân một triệu" cho ra "ý anh là 500 triệu/tháng?", vượt trần 20 triệu, trong khi người gõ phí 500 gần như chắc là 500 nghìn (chưa có dữ liệu thật). Giữ câu triệu, đổi sang gợi ý nghìn với số lớn, hay hỏi không kèm gợi ý? Test chỉ đòi hỏi lại, không đòi gợi ý.
2. **Mười câu ở 4.4.** Hôm nay đều ra một số. Phân ranh hiện tại là dấu câu: "12tr cọc 1 tháng" bị hỏi lại, "12tr, cọc 2 tháng" được nhận; "15tr, 1500 nghìn" và "12tr, abc" vẫn lấy số đầu, tức quyết định 3 của chủ dự án chưa phủ khi phần lạ đứng sau dấu phẩy. Hai test cũ ghim câu giải thích sau dấu phẩy và SMALLFIX ghim ghi chú dòng sau. Chấp nhận phân ranh này, hay muốn siết thêm (ví dụ từ chối khi phần sau dấu có số) hoặc nhận thêm "cọc...", "bao phí", "chưa phí"?
3. **Khoảng giá lấy số nào.** "10-12tr" lưu 12tr, "10tr-12tr" lưu 10tr, tin đăng "giá 10-12tr" lưu 10tr. Giữ nguyên theo yêu cầu, test SMALLFIX ghim cả hai. Có muốn thống nhất ở lượt khác không?
4. **Lỡ bấm nhầm tr/k.** Hiện phải xoá ô gõ lại, vì sau khi đổi thành số thì không còn biết đơn vị. Chấp nhận không?
5. **Trang khách ngoại ngữ.** Form yêu cầu dùng `cfg.texts` nhiều ngôn ngữ; "tr" và "k" là chữ Việt. Giữ nguyên trên mọi ngôn ngữ (test đang đòi có nút) hay ẩn trên trang không phải tiếng Việt?
6. **"1500" + k không làm gì** (bảng 3.3). Muốn 1,5 triệu thì gõ 1,5 + tr. Chấp nhận không? Muốn khác thì phải lưu trạng thái trong ô để chống bấm hai lần.
7. **Tin bị dán vào ô giá trên bot** không được nhận là bài mới (15/330 bài ở mục 5) giờ bị hỏi lại thay vì nhận giá. Chấp nhận, hay lượt khác nới `price_answer_is_new_post`?

## 8. Tệp được sửa
`webapp/static/v2/forms.js`, `webapp/static/v2/app2.css`, `db/money.py`, `db/validate.py`, `feat_refresh.py`, `feat_listings.py` (chỉ nhánh phí), `feat_intake.py` (chỉ một dòng bước giá). Mọi tệp khác báo trước. Không sửa parser.py. feat_intake.py và feat_listings.py đang mở ở lượt INTAKE2; diff không chạm các dòng này, ghép thứ tự do điều phối.

## 9. Test cũ sẽ đổi ý
Không tệp nào đổi ý, số đo trên bản thử (bản thử gồm MONEY + MONEY2, không phải sản phẩm):
- 63 tệp gần (smallfix, e2efix3, pronoun, uipolish6, wardform, reqedit, clientbr_web, dataloss, err1_clean, test_high_fixes, test_money_input, test_rent_price_parser, test_money_premium, test_small_intake, test_listing_edit_*): 811 xanh, 8 xfail, 2 đỏ. Cả 2 đỏ giống hệt trên main sạch trong thư mục tạm: `git show ce44d60:...` lỗi vì bản git archive không có .git.
- 26 tệp có nhắc management_fee/parse_money/parse_price_answer/price_maybe_millions, gồm tests/acceptance/money/test_money.py của lượt MONEY: 740 xanh, 3 đỏ: 2 đỏ trên và test_compare_more (git show df45526), cũng đỏ trên main sạch vì thiếu .git; trong cây có .git chưa chạy lại.
- CHƯA kiểm: bộ test đầy đủ của repo; các tệp không nhắc các hàm trên.
- Nếu Codex thấy cần sửa test_e3_q3 hoặc test_e3_z10 thì là cổng sai, dừng và báo, không sửa test.

## 10. Số đo của test_money2.py
298 test (Python và Playwright thật trên forms.js).
| Cây | Đỏ | Xanh | Thời gian |
|---|---|---|---|
| main cc51e76 | 129 | 169 | 29 phút 40 giây |
| main + MONEY (đo khi còn 294 test) | 129 | 165 | 30 phút 9 giây |
| main + MONEY + bản thử MONEY2 | 0 | 298 | 2 phút 11 giây |

Cả 129 test đỏ đều thuộc hành vi mới; bốn câu thêm vào KEEP xanh sẵn trên main, đúng ý "giữ câu hôm nay đọc được". Bản thử chỉ để chứng minh test đạt được, không nộp.

## 11. Quyết định (chủ dự án popup 2/11 VN; điều phối cho 3, 4, 6)
1. Phí 21–999: gợi ý nghìn ("Ý anh là 500 nghìn/tháng?"). Test phải thêm ca kiểm câu gợi ý nghìn.
2. Ranh giới theo dấu câu ở 4.4: chấp nhận như đặc tả.
3. Khoảng giá: giữ nguyên lượt này (điều phối).
4. Bấm nhầm tr/k phải xoá gõ lại: chấp nhận (điều phối).
5. Nút tr/k chỉ hiện trên trang tiếng Việt. Test đang đòi có nút ở mọi ngôn ngữ phải sửa: ngôn ngữ khác không có nút.
6. "1500" + k không làm gì: chấp nhận (điều phối).
7. Bài dán vào ô giá trên bot bị hỏi lại: chấp nhận.
Trước khi giao: sửa test theo 1 và 5, chạy lại trên bản thử; dựng cây từ main sau INTAKE2 (MONEY đã ở main a76d672).
Giao diện cho 11.1: lý do mới `price_maybe_thousands`, suggested_value = số gõ × 1000, câu chữ trong `_listing_error_text_base` nói "<n> nghìn"; bot (feat_intake), web (forms.js gợi ý theo suggested_value) xử lý như price_maybe_millions.
Giao diện cho 11.5: nút tr/k hiện khi không có cfg.texts (form môi giới) hoặc cfg.texts có money_unit_tr và money_unit_k; chỉ bảng chữ "vi" trong renter_text có hai khoá đó ("tr", "k").
Test đã sửa 2/11: test_a_fee_from_21_to_999_is_asked_in_thousands, test_the_thousands_question_says_nghin, test_the_buttons_are_on_a_vietnamese_text_map, test_a_foreign_text_map_has_no_unit_buttons, test_only_the_vietnamese_renter_texts_carry_the_unit_labels. Chưa chạy trên bản thử.
