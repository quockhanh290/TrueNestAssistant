# Ảnh vào bài mới nhất — đặc tả ngắn (Khanh quyết 01/12/2026)

## 1. Luật

> Ảnh không kèm chữ tới trong 10 phút sau bài mới nhất của môi giới thì tự ghép ngay vào bài đó,
> kể cả khi đang có thẻ tóm tắt chờ chốt.

- **Ảnh không kèm chữ**: một ảnh hoặc album, không chú thích. Ảnh có chú thích đi đường cũ (chú thích đầy đủ là bài mới).
- **Bài mới nhất**: bài môi giới gửi gần nhất, tính theo lúc tạo (`created_at`, cùng mốc với
  `LATE_PHOTO_AUTO_WINDOW = 600` trong `db/paste_drafts.py`). Có thể là thẻ tóm tắt đang chờ, bài giữ chờ ảnh
  (nháp giữ sau thẻ) hoặc bài trong hàng đợi sau thẻ.
- **Trong 10 phút**: tới lúc `<= 600` giây sau bài mới nhất. 600 giây đúng vẫn ghép; 601 giây theo luật cũ.
- **Ghép ngay**: không giữ im 5 phút, không gửi câu «Đã nhận ảnh … trong 5 phút», không hỏi «ghép vào căn/bài nào».
  Bài nhận ảnh cập nhật có ảnh; thẻ đang chờ (nếu là bài khác) vẫn ở trên màn, bài nhận ảnh xếp sau thẻ như cũ.
  Ghép tự động vào bài giữ vẫn kèm nút «Không phải bài này» (LATEPHOTO 5/11, PHOTOFIX6).
- **Quá 10 phút**: luật cũ — FIX5b giữ im 5 phút chờ chữ; hết 5 phút không có chữ thì hỏi ghép (kèm «Căn mới»).

Luật này đảo phần «có thẻ chờ + ảnh không chữ → giữ im 5 phút» của FIX5b (7be3be96; `intake/feat_intake.py`
nhánh 0b của `on_photo` ~7607, `_quiet_photo_first`, `QUIET_PHOTO_WINDOW`) và phần «hỏi A hay B» (Khanh 5/11, 20/11)
khi bài mới nhất còn trong 10 phút.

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
| Bài mới nhất đã đăng (thẻ đã Lưu), ảnh 2 phút sau | **CẦN KHANH XÁC NHẬN.** Test viết theo đúng chữ luật: ghép ngay vào căn đó + «Không phải bài này», không hỏi «có phải ảnh căn gần nhất» | `test_l7` |
| Môi giới đang nợ (DEBTGATE), bài giữ chờ ảnh | ảnh vào nháp, không nút biên lai | `test_l8` |
| Môi giới đang nợ, thẻ A chờ + B giữ | ảnh vào B, không nút biên lai | `test_l9` |
| Thẻ mới nhất đầy ảnh | không ghép thêm, báo môi giới (có số giới hạn) | `test_l10` |
| Ma trận: hàng đợi B sau A / nháp giữ B sau A / sau hẹn giờ | ảnh vào B ngay | `S09__*_none`, `S10__*_none`, `T5_S07__*_none`, `T5_S08__*_none` (mã kết quả `latest`) |

## 4. Trạng thái trên code 20d51fc8 (trước khi code luật mới)

Đỏ đúng (luật mới chưa code): `test_l1`, `l2`, `l3`, `l4`, `l7`, `l9`; `TestG_LatePhoto::test_g1`, `g2`, `g4`;
ma trận `S09/S10/S11/T5_S07/T5_S08` × `p_none`/`a_none` (10 ô). Lý do đỏ đo được: ảnh bị giữ im 5 phút
(câu «Đã nhận ảnh … trong 5 phút»).
Xanh (phần không đổi hoặc nhánh quá 10 phút): `test_l5`, `l6`, `l8`, `l10`, guard; `g3/g6/g8/g7`;
`B06`–`B11`; `TestNote_NoRoomOnA`; `tests/test_fix5b_real_state_29_11.py` (thẻ cũ 1 giờ), `test_fix5c_29_11.py`,
`test_photofix6_29_11.py`.

Đỏ KHÔNG do luật mới — lỗi thật đo được ở nhánh quá 10 phút: `TestG_LatePhoto::test_g5` và ma trận `B05`.
Câu hỏi A-hay-B hỏi lúc hết giữ im (`_quiet_photos_expired` → `_ask_quiet_photo_choice`): bấm «ảnh này của căn
đang chờ» (`paste:cur`) SAU khi thẻ A đã xong vẫn ghép ảnh vào A (đo: ảnh A thành `['pa', 'late']`). Câu hỏi hỏi
ngay kiểu cũ (trước FIX5b) thì không ghép. Cần sửa code, không sửa test.

## 5. Rủi ro cần nói ra

- Môi giới gửi ẢNH TRƯỚC rồi chữ của một bài mới, trong 10 phút sau bài trước: ảnh sẽ dính vào bài trước
  (đúng luật mới). Nút «Không phải bài này» là đường sửa duy nhất. Đây là ca FIX5 (29/11, "cho 5' thôi") từng sửa.
- Ca `test_l7` (bài mới nhất đã đăng) đổi một căn đang hiển thị công khai mà không hỏi; hiện code hỏi
  «có phải ảnh của căn gần nhất» (stray). Cần Khanh chọn trước khi code.
