# Ảnh vào bài mới nhất — đặc tả ngắn (Khanh quyết 01/12/2026)

## 1. Luật

> Ảnh không kèm chữ tới trong 10 phút sau bài mới nhất của môi giới thì tự ghép ngay vào bài đó,
> kể cả khi đang có thẻ tóm tắt chờ chốt.

- **Ảnh không kèm chữ**: một ảnh hoặc album, không chú thích. Ảnh có chú thích đi đường cũ (chú thích đầy đủ là bài mới).
- **Bài mới nhất**: bài môi giới gửi gần nhất, tính theo lúc tạo (`created_at`, cùng mốc với
  `LATE_PHOTO_AUTO_WINDOW = 600` trong `db/paste_drafts.py`). Có thể là thẻ tóm tắt đang chờ, bài giữ chờ ảnh
  (nháp giữ sau thẻ) hoặc bài trong hàng đợi sau thẻ.
- **Bài mới nhất ĐÃ ĐĂNG** (thẻ đã Lưu, Khanh quyết 01/12 bằng popup): KHÔNG ghép ngay. Hỏi «ảnh này của căn
  [tên] phải không?» với Có/Không (nút `stray:`), đúng như code hiện tại. Chỉ bài còn nháp mới ghép ngay.
- **Trong 10 phút**: tới lúc `<= 600` giây sau bài mới nhất. 600 giây đúng vẫn ghép; 601 giây theo luật cũ.
- **Ghép ngay**: không giữ im 5 phút, không gửi câu «Đã nhận ảnh … trong 5 phút», không hỏi «ghép vào căn/bài nào».
  Bài nhận ảnh cập nhật có ảnh; thẻ đang chờ (nếu là bài khác) vẫn ở trên màn, bài nhận ảnh xếp sau thẻ như cũ.
  Ghép tự động vào bài giữ vẫn kèm nút «Không phải bài này» (LATEPHOTO 5/11, PHOTOFIX6).
- **Quá 10 phút**: luật cũ — FIX5b giữ im 5 phút chờ chữ; hết 5 phút không có chữ thì hỏi ghép (kèm «Căn mới»).

Luật này đảo phần «có thẻ chờ + ảnh không chữ → giữ im 5 phút» của FIX5b (7be3be96; `intake/feat_intake.py`
nhánh 0b của `on_photo` ~7607, `_quiet_photo_first`, `QUIET_PHOTO_WINDOW`) và phần «hỏi A hay B» (Khanh 5/11, 20/11)
khi bài mới nhất còn trong 10 phút.

## 1b. Ảnh trước, chữ sau: chuyển ảnh trong 2 phút (Khanh quyết 01/12 bằng popup)

- Ảnh không chữ vẫn ghép ngay vào bài mới nhất (còn nháp) theo mục 1.
- Nếu trong **2 phút** (`<= 120` giây) sau ảnh đó có **chữ của một căn MỚI** tới, ảnh tự chuyển sang căn mới
  (gỡ khỏi bài cũ) và môi giới được báo **một câu** (không im lặng).
- Chữ tới sau 2 phút (121 giây): ảnh ở lại bài cũ, không báo.
- Chữ là **sửa bài cũ** (cùng căn, ví dụ đổi giá 18tr → 17tr): ảnh ở lại bài cũ, không báo.
- **Câu báo — Khanh duyệt nguyên văn 01/12** (một tin, kèm một nút):
  > Em đã chuyển [N] ảnh vừa gửi sang bài mới «[tên căn mới]», vì chữ của bài này tới ngay sau ảnh.
  > Nếu ảnh thuộc bài cũ «[tên căn cũ]», anh/chị bấm «Trả ảnh về bài cũ».

  Test chỉ kiểm có đúng một tin chứa «chuyển» và «ảnh», không kiểm nguyên văn, để Khanh sửa câu không phải sửa test.
- Luật chuyển áp dụng cho MỌI bài nhận ảnh còn nháp, kể cả thẻ tóm tắt đang chờ (ảnh vào thẻ A rồi chữ căn C
  trong 2 phút thì ảnh sang C) — cổng 01/12 đo được nhánh thẻ chưa chuyển
  (`tests/acceptance/intake2/test_photo_latest_gate2.py::TestMoveFromTheCard`).
- Nút «Trả ảnh về bài cũ» phải chạy cả sau khi bot khởi động lại (không chỉ nhớ trong phiên).
- Nút «Trả ảnh về bài cũ» sống 24 giờ: quá 24 giờ mục nhớ nút bị dọn (không phình KEPT_KEYS), bấm thì bot báo một câu, ảnh ở yên; bấm hai lần (kể cả qua khởi động lại) không nhân đôi ảnh.
- Ca FIX5 cũ (`tests/test_fix5_photo_then_text_29_11.py`: bài giữ đã 1 giờ, ảnh giữ im rồi chữ tới) không mâu
  thuẫn: bài đã quá 10 phút nên ảnh không ghép ngay, chữ tới thì ghép thành một bài như cũ.

## 2. Phần FIX5b giữ nguyên (không mâu thuẫn luật mới)

| Phần FIX5b | Test giữ nó |
|---|---|
| Chữ có giá + đường/toà khác thẻ sau ảnh = bài mới, không phải sửa giá thẻ (`listing_rules.photo_first_text_is_post`) | `tests/test_fix5b_real_state_29_11.py::test_d_group_card_open_text_not_a_price_edit`, `test_d_private_card_open_short_post`, `test_photo_first_text_is_post_rule` |
| Câu hỏi ghép cũ (quá 5 phút) không nuốt ảnh mới | `test_c_old_question_open_new_photo_then_text`, `test_c_old_question_and_card_open`, `test_d_group_old_question_open`, `test_e_expiry_old_question_open_asks_a_new_one` |
| Một bài chờ ảnh duy nhất nhận ảnh (LATEPHOTO) | `tests/acceptance/intake2/test_photo_latest_post.py::TestFix5bPartsThatStay`, `test_l8` |
| Ảnh rồi chữ khi mọi bài đã quá 10 phút: giữ im, chữ tới thì ghép thành một bài | `test_b_two_kept_posts_and_card_open`, `test_b_five_kept_posts_and_card_open`, `test_a_private_no_kept_post` |
| Hết 5 phút không chữ: hỏi kèm «Căn mới» | `test_e_expiry_asks_with_can_moi`, `test_e_expiry_with_card_open_asks_with_can_moi`, `test_l5` |

Các test thẻ chờ của FIX5b (`open_card`) nay làm thẻ cũ 1 giờ, vì phần «ảnh chờ chữ» chỉ còn đúng khi bài mới nhất
đã quá 10 phút.

## 3. Ca biên và test phủ

Tệp `tests/acceptance/intake2/test_photo_latest_post.py` (L = `TestLatestPost`):

| Ca | Kỳ vọng | Test |
|---|---|---|
| Thẻ A chờ, bài B giữ sau A, ảnh 6 giây sau B | ảnh vào B ngay, A không đổi, thẻ A vẫn chờ, có «Không phải bài này» | `test_l1`, `test_intake2.py::TestG_LatePhoto::test_g1`, `test_g2` |
| Như trên, album không chú thích | cả album vào B | `test_l2`, `test_g4` |
| B giữ TRƯỚC thẻ A (A mới nhất) | ảnh vào A ngay, không hỏi A hay B | `test_l3`, ô ma trận `S11__p_none`, `S11__a_none` |
| Đúng 600 giây sau B | vẫn vào B | `test_l4` |
| 601 giây sau B | không tự ghép; giữ im rồi hỏi ghép | `test_l5`; câu hỏi cũ và nút: `test_g3/g5/g6/g8`, ma trận `B05`–`B11`, `test_intake2_r3.py::TestNote_NoRoomOnA` |
| Bài mới nhất là thẻ đang chờ | ảnh vào thẻ | `test_l6`, `test_guard_g7` |
| Bài mới nhất đã đăng (thẻ đã Lưu), ảnh 2 phút sau | không ghép; hỏi «ảnh này của căn [tên] phải không?» Có/Không (`stray:`), không «Không phải bài này» (Khanh quyết 01/12) | `test_l7` |
| Ảnh vào nháp B, 90 giây sau chữ căn mới C | ảnh chuyển sang C, B hết ảnh, đúng một câu báo | `TestPhotoMovesToNewText::test_m1` |
| Như trên, chữ C đúng 120 giây | vẫn chuyển, có câu báo | `test_m2` |
| Như trên, chữ C 121 giây | ảnh ở lại B, không báo | `test_m3` |
| Ảnh vào B, 30 giây sau chữ sửa giá B | ảnh ở lại B, không báo | `test_m4` |
| Môi giới đang nợ (DEBTGATE), bài giữ chờ ảnh | ảnh vào nháp, không nút biên lai | `test_l8` |
| Môi giới đang nợ, thẻ A chờ + B giữ | ảnh vào B, không nút biên lai | `test_l9` |
| Thẻ mới nhất đầy ảnh | không ghép thêm, báo môi giới (có số giới hạn) | `test_l10` |
| Ma trận: hàng đợi B sau A / nháp giữ B sau A / sau hẹn giờ | ảnh vào B ngay | `S09__*_none`, `S10__*_none`, `T5_S07__*_none`, `T5_S08__*_none` (mã kết quả `latest`) |

## 4. Trạng thái trên code 20d51fc8 (trước khi code luật mới)

Đỏ đúng (luật mới chưa code): `test_l1`, `l2`, `l3`, `l4`, `l9`; `TestG_LatePhoto::test_g1`, `g2`, `g4`;
ma trận `S09/S10/S11/T5_S07/T5_S08` × `p_none`/`a_none` (10 ô). Lý do đỏ đo được: ảnh bị giữ im 5 phút
(câu «Đã nhận ảnh … trong 5 phút»).
Đỏ đúng (luật chuyển ảnh 2 phút chưa code): `TestPhotoMovesToNewText::test_m1`, `test_m2`. Đo: ảnh ở lại bài 3PN,
bài studio không có ảnh, không có câu báo.
Xanh (phần không đổi hoặc nhánh quá 10 phút): `test_l5`, `l6`, `l7` (bài đã đăng hỏi Có/Không, đúng code hiện tại),
`l8`, `l10`, guard; `test_m3`, `test_m4` (ca biên không chuyển); `g3/g6/g8/g7`;
`B06`–`B11`; `TestNote_NoRoomOnA`; `tests/test_fix5b_real_state_29_11.py` (thẻ cũ 1 giờ), `test_fix5c_29_11.py`,
`test_photofix6_29_11.py`; `tests/test_fix5_photo_then_text_29_11.py`, `test_photofix6_de_29_11.py`,
`test_photofix6_review_29_11.py`, `test_photofix7_29_11.py` (40 xanh, không tệp nào mâu thuẫn luật mới: bài giữ
trong các tệp này đã 1 giờ, nên đi nhánh quá 10 phút).

Đỏ KHÔNG do luật mới — lỗi thật đo được ở nhánh quá 10 phút: `TestG_LatePhoto::test_g5` và ma trận `B05`.
Câu hỏi A-hay-B hỏi lúc hết giữ im (`_quiet_photos_expired` → `_ask_quiet_photo_choice`): bấm «ảnh này của căn
đang chờ» (`paste:cur`) SAU khi thẻ A đã xong vẫn ghép ảnh vào A (đo: ảnh A thành `['pa', 'late']`). Câu hỏi hỏi
ngay kiểu cũ (trước FIX5b) thì không ghép. **Lỗi code cần sửa; hai test giữ đỏ**, không sửa test.

## 5. Rủi ro cần nói ra

- Môi giới gửi ẢNH TRƯỚC rồi chữ của một bài mới quá 2 phút sau ảnh: ảnh ở lại bài trước. Nút «Không phải bài
  này» là đường sửa. Trong 2 phút thì luật chuyển ảnh (mục 1b) sửa giúp.
- Phân biệt «chữ căn mới» với «chữ sửa bài cũ» dựa vào bộ cùng-căn hiện có (`listing_rules.photo_first_text_is_post`
  / REFWD); chọn sai thì ảnh chuyển nhầm, nên câu báo luôn kèm nút trả ảnh về.
- Câu báo chuyển ảnh ở mục 1b: Khanh duyệt nguyên văn 01/12.

## 6. Nút «ảnh này của căn đang chờ» bấm muộn khi căn đã lưu (Khanh quyết 01/12 bằng popup)

- Môi giới bấm nút ảnh lẻ «của căn đang chờ» (`paste:cur`) SAU khi căn đó đã được lưu, ảnh vẫn còn giữ: bot KHÔNG
  ghép ngay và KHÔNG báo «đã hết hạn». Bot báo căn đã lưu rồi và hỏi Có/Không thêm ảnh vào căn đã lưu, giống luật
  «bài mới nhất đã đăng thì hỏi Có/Không» ở mục 1.
- **Có** → thêm ảnh vào căn đã lưu, báo một câu. **Không** → bỏ ảnh, không ảnh nào vào căn, báo một câu.
- Kết quả KHÔNG phụ thuộc bot có khởi động lại hay không, và không phụ thuộc phiên còn nhớ câu hỏi (`photo_ask`)
  hay không. Thay cách phân «phiên còn nhớ câu hỏi» của 2505661b (cổng 01/12: lệch theo lần khởi động lại) và thay
  kỳ vọng cũ của PHOTOBTN 30/11 (bấm muộn ghép ngay) cùng g5/B05 (bấm muộn báo đã xử lý).
- **Khanh duyệt nguyên văn 01/12** (test chỉ kiểm nút «Có» / «Không», không kiểm nguyên văn):
  > Căn «[tên căn]» đã lưu rồi ạ. {Anh/chị} có muốn thêm ảnh này vào căn đó không?
  >
  > [Có] [Không]

  Sau «Có»: «Em đã thêm [N] ảnh vào căn «[tên căn]» rồi nhé 📸». Sau «Không»: «Dạ, em bỏ ảnh này rồi ạ.»
- Test: `tests/acceptance/intake2/test_photo_latest_gate2.py::TestLateCurOnSavedListing` (có câu hỏi trong phiên /
  sau khởi động lại / ảnh giữ chỉ có trong DB × Có/Không), `test_intake2.py::TestG_LatePhoto::test_g5`, ma trận
  `B05`, `tests/test_photobtn_30_11.py`.
