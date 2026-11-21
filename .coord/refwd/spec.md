# REFWD — môi giới chuyển tiếp lại cùng một bài (đặc tả, Opus 21/11/2026, bản 2 sau quyết định của Khanh)

Quyết định của chủ dự án (21/11, đã chốt, gồm các câu trả lời Q1–Q7):
cùng nội dung một bài chính môi giới đó đã gửi trước → bot hỏi **một câu**: "Bài này đã đăng thành căn N1,
căn còn trống không?" với **Còn trống / Đã thuê / Bỏ** và nút phụ **Căn khác cùng toà**; KHÔNG tạo căn mới,
KHÔNG hỏi chuỗi "có phải căn … không", không hỏi câu thứ hai sau khi lưu. Luật bot = web, một hàm dùng chung.
Luật chung mới: **mọi tin bot nhắc tới một căn cụ thể đều có nút mở chi tiết căn đó trong mini app.**

Test chấp nhận: `tests/acceptance/refwd/` (người viết code không được sửa, đổi tên, skip, xfail).
Chạy: `LISTING_AI=0 BOT_DB_PATH=C:/tmp/refwd.sqlite python -m pytest tests/acceptance/refwd -q` (~75 s, mỗi test < 4 s).

## 0. Hiện trạng đo trên main 35bac9ec (chạy qua handler thật, tin thật Nhà Tốt)

Dữ liệu: tin 134349695 (căn cũ X, đã đăng) và tin 133620303 (bài P) — cùng một nhà ở Phan Trọng Tuệ,
Hải Châu, chữ khác nhau, cùng 3 ảnh (cùng dHash/pHash). Chuyển tiếp P 3 lần, lần nào cũng bấm "Vẫn tạo mới":

| Lần | Bot hỏi về | Kết quả sau "Vẫn tạo mới" |
|---|---|---|
| 1 | X ("có vẻ giống tin Nhà 3PN · Phan Trọng Tuệ…") | thêm nháp N1 |
| 2 | N1 (không hỏi lại X) | thêm nháp N2 |
| 3 | N2 | thêm nháp N3 — tổng 4 căn cho 1 nhà |

Cơ chế:
- Hỏi lúc nhận bài: `db/paste_drafts.route_intake` → `find_duplicate_listing` → `duplicate_ask` →
  `feat_intake.hold_duplicate_intake` → `_ask_duplicate_confirm`. Không bước nào hỏi "bài này đã thành căn
  nào chưa"; tầng ảnh chọn căn trùng nhiều ảnh nhất, hoà thì lấy căn **mới nhất** — vì vậy X không bị hỏi
  lại (không phải nhờ `drop_answered`; hàm đó chỉ chặn hỏi lại cho chính căn vừa tạo).
- "Vẫn tạo mới" = `review_queue.dup_new` → `_make_listing_from` tạo căn mới.
- Phát hiện phụ: khung "Nếu cập nhật" ghi **"+3 ảnh mới"** dù 3 ảnh trùng hết (`review_queue._dup_inputs` với
  bài còn ở dạng paste_draft không có mã băm ảnh khi `dup_preview` chạy) → câu "Căn này vẫn còn trống?"
  (20/11) không bao giờ hiện ở luồng chuyển tiếp. Bấm Cập nhật vẫn đúng (N1 giữ 3 ảnh).
- Bài dán tay cùng nội dung: lưu tóm tắt → không hỏi gì, thêm một nháp thứ hai ("em lưu nháp rồi").
- Nút "👀 Xem tin cũ" của câu hỏi trùng lúc nhận bài là callback `dup:view`, không mở căn trong mini app.
- Web: tạo căn từ form gửi `fields` (`raw_text=""`); khoá `raw_text` bị từ chối `unknown_field`. Lưu nháp
  N2 của chuỗi cũ (`api.update_listing` → `write_core.submit_listing`) nhận 409 `duplicate_listing`
  "… bấm Vẫn tạo mới nếu đây là căn khác".

## 1. Định nghĩa "cùng nội dung"

Bài mới **cùng nội dung** với căn N1 khi đủ cả năm:
1. N1 là căn của **chính môi giới đó**, trạng thái khác `deleted` (nháp, thiếu thông tin, đang đăng, đã
   thuê, hết hạn… đều tính).
2. **Chữ bài** sau chuẩn hoá trùng chữ gốc (`raw_text`) của N1. Chuẩn hoá = hàm đang có
   `paste_drafts._normal_intake_text` (chữ thường, gộp mọi khoảng trắng/xuống dòng). Không thêm luật mới.
   Sửa một chữ số (giá 17 → 18 triệu) = khác nội dung.
3. Chữ bài không rỗng (bài không có chữ → luật không áp).
4. **Không có ảnh nào N1 chưa có**, so bằng mã băm theo luật "ảnh đã có, bỏ qua" của DUPUPDATE2 (không so
   file_id Telegram: chuyển tiếp lại cho file_id mới). Bài không ảnh hoặc ít ảnh hơn (tập con) vẫn đạt.
5. **Cùng danh tính căn trong toà** (Q3). Danh tính = cặp (số căn, tầng):
   - của căn: `parsed.unit_number` và `parsed.floor_number` (chuẩn hoá: bỏ khoảng trắng, chữ hoa; tầng so
     theo số); trường trống thì lấy mã đọc từ chữ gốc bằng `_raw_refs` (UNITREF đang có);
   - của bài mới: mã đọc từ chữ bài bằng `_raw_refs` (thường là rỗng).
   Hai bên phải **bằng nhau từng thành phần, kể cả cùng rỗng**. Bài không ghi số căn/tầng chỉ khớp căn cũng
   không có số căn/tầng; căn "A1502" và căn không số không bao giờ là cùng nội dung của nhau; tầng 12 khác
   tầng trống.

Nhiều căn cùng đạt (chuỗi cũ để lại N1, N2, N3): nêu căn **tạo gần nhất**, không nhắc dọn (Q2).

Ca biên:

| Ca | Kết quả |
|---|---|
| Chữ giống, có ảnh mới | Không phải → câu hỏi trùng như hôm nay (Cập nhật thêm ảnh / Vẫn tạo mới) |
| Ảnh giống, chữ sửa giá | Không phải → luồng trùng/cập nhật bình thường |
| Chỉ khác hoa/thường, khoảng trắng, dòng trống | Cùng nội dung |
| Chuyển tiếp chỉ chữ | Cùng nội dung nếu chữ trùng |
| Chữ trước, album tới sau (TEXTFIRST) | Quyết trên cả bài sau khi ghép: một câu hỏi duy nhất; album có ảnh mới → câu hỏi trùng thường |
| N1 đã xoá | Không tính N1; đi luồng thường |
| N1 đã thuê | Vẫn là N1; "Còn trống" đưa N1 về còn trống |
| Bài của môi giới khác | Không áp dụng |
| Gửi lại trong 10 phút, cùng file_id | Không đổi: "đã gửi nội dung này rồi, em đã nhận nhé ✓" |
| Bài thứ hai cùng nội dung khi câu hỏi của bài thứ nhất còn mở | Một dòng nhắc (mục 2.3), không hỏi thêm, không giữ bài |
| Dán tay (không chuyển tiếp) | Áp luật khi lưu tóm tắt (Q6) |
| Căn có số căn/tầng khác (làm từ "Căn khác cùng toà") | Không phải cùng nội dung với căn kia, cả hai chiều |

## 2. Hành vi bot

Ở mọi cửa nhận bài hiện gọi `find_duplicate_listing` (ảnh có chú thích, album, chữ chuyển tiếp,
chữ-trước-ảnh-sau, bài trong hàng chờ `_queued_duplicate`) và khi lưu tóm tắt (`write_core.submit_listing`,
gồm bài dán tay): hỏi `db.find_same_post` **trước**. Có kết quả → hành động mới `same_post` (thay
`duplicate_ask` / `possible_duplicate`). Bài được giữ như hôm nay (paste_draft `duplicate_hold`, hoặc nháp
tóm tắt với `held_kind="listing"`) cùng một dòng `listing_duplicate_holds` (token, `old_ids=[N1]`, đánh dấu
loại `same_post`) để mini app/Cần xem thấy cùng câu hỏi và nhắc một lần sau 10 phút như cũ. Không tạo căn.

### 2.1 Câu hỏi gộp (Q1)

> 💡 Bài này {pn} đã đăng thành căn **{tên căn}, {giá}** ({trạng thái}, gửi {hôm nay / N ngày trước}) rồi.
> Căn còn trống không {pn}? 👇

- {tên căn} = `listing_rules.listing_display_name`; {trạng thái}: nháp → "nháp, còn thiếu thông tin";
  đang đăng → "đang đăng"; đã thuê → "đang ghi là đã thuê".
- Nút (mỗi nút một hàng):
  1. **✅ Còn trống** — `dup:keepold:<token>:<N1>:a` → `review_queue.dup_keep_old(still_available=True)` (luồng
     20/11): bỏ bài mới, làm mới N1 (`refresh_listing` → `confirmed_at` = bây giờ, đã thuê → còn trống).
  2. **🏠 Đã thuê** — `dup:keepold:<token>:<N1>:r`: bỏ bài mới, N1 → đã thuê.
  3. **🗑 Bỏ** — `dup:drop:<token>` → hàm mới `review_queue.dup_drop(broker_id, token, *, source)`: bỏ bài mới,
     đóng câu hỏi, N1 giữ nguyên mọi thứ (kể cả `confirmed_at`).
  4. **➕ Căn khác cùng toà** — `dup:sibling:<token>` (mục 2.2).
  5. **👀 Xem căn** — nút mini app `WebAppInfo(webapp_url(f"/listings/{N1}"))` (luật chung mục 2.4).
- Không có "Vẫn tạo mới", "Cập nhật", câu "có phải căn … không". Trả lời một lần là xong: không có câu
  "Căn này vẫn còn trống?" thứ hai sau đó, không thông báo trùng sau khi lưu cho ca này. Bấm lần hai:
  "Câu hỏi này đã được trả lời rồi ạ ✓". Mini app trả lời câu hỏi này qua đúng các hàm trên.

### 2.2 Căn khác cùng toà (Q3)

Bấm → bot hỏi (tin nhắc N1 nên có nút mở N1):
> Căn mới này số mấy hoặc tầng mấy {pn}? (VD: A1502, tầng 12) — để em phân biệt với căn **{tên căn N1}**.

- Câu trả lời đọc bằng parser hiện có (`extract_unit` / trường `unit_number`, `floor_number`); một mã trơn
  "A1502" = số căn. Đọc không ra → hỏi lại một lần, lần hai vẫn không ra → giữ bài chờ như hôm nay.
- Có mã → tạo **một** căn mới từ bài đang giữ (như `dup_new`) và ghi mã vào `parsed.unit_number` /
  `parsed.floor_number`; ghi câu trả lời của câu hỏi (`_carry_answer` với `old_ids=[N1]`) để kiểm tra sau
  khi lưu không hỏi trùng về N1 nữa.
- Không sinh chuỗi: lần chuyển tiếp sau của cùng bài (không ghi số căn) khớp N1 (danh tính rỗng), không khớp
  căn A1502 (mục 1 điều 5).

### 2.3 Bài thứ hai khi câu hỏi còn mở (Q7)

Câu hỏi cùng nội dung về N1 còn `open` mà bài cùng nội dung tới nữa → chỉ một dòng, không nút trả lời,
không giữ thêm bài, không tạo gì:
> Em đang chờ {pn} trả lời ở câu hỏi phía trên về căn **{tên căn}** nhé ☝️

kèm nút **👀 Xem căn** (mở N1).

### 2.4 Luật chung: tin nhắc căn có nút mở căn (Khanh 21/11)

Mọi tin bot nhắc tới một căn cụ thể có ít nhất một nút mở chi tiết căn đó trong mini app
(`InlineKeyboardButton(..., web_app=WebAppInfo(url=webapp_url(f"/listings/<id>")))`). Lượt này áp cho: câu
hỏi gộp, dòng nhắc đang chờ, câu hỏi số căn/tầng, và câu hỏi trùng hiện có trong luồng này
(`_ask_duplicate_confirm`: "👀 Xem tin cũ" đổi từ callback `dup:view` sang nút mở căn; nhiều căn thì mỗi căn
một nút). Các tin khác của bot áp ở lượt sau (ngoài phạm vi REFWD).

## 3. Hàm dùng chung và web

`db.find_same_post(broker_id, *, raw_text, photo_hashes=(), exclude_id=None, unit=None, path=None)` (cạnh
`find_duplicate_listing` trong `db/listings.py`, xuất ở `db/__init__.py`): dict căn N1 (thêm
`"match_by": "same_post"`) hoặc None. `photo_hashes` cùng dạng `find_duplicate_listing` nhận
(`db.listing_hash_groups(row)`). `unit` = danh tính (số căn, tầng) của bài mới khi đã biết (ví dụ khi
`exclude_id` là một căn có `unit_number`): không truyền thì lấy từ căn `exclude_id` nếu có, rồi từ chữ bài.
Mọi nơi gọi qua thuộc tính module `db.find_same_post` (test đối chiếu thay hàm để đếm lời gọi).

Người gọi: `paste_drafts.route_intake` (bot) và `write_core.submit_listing` (bot lưu tóm tắt + web), trước
`find_duplicate_listing`. `submit_listing(duplicate_action="ask")` gặp cùng nội dung → `{"kind": "same_post",
"duplicate": <N1>, ...}`, không đăng; `duplicate_action="new"` vẫn đăng như cũ.

Web (Q4, Q5): `POST /api/listings` nhận thêm khoá tuỳ chọn `raw_text` (chữ môi giới đã dán; mini app gửi
khi có). Có chữ → luật áp; không có → không áp (như hôm nay). `api.create_listing` và `api.update_listing`
gặp `same_post` → 409:
`{"error": "same_post", "error_vi": "Bài này {Pn} đã đăng thành căn {tên} rồi. Căn còn trống không {pn}?", "same_post": {id, name, price_vnd, district, status, photo_count, created_at}}`;
không lưu căn mới, nháp đang lưu giữ trạng thái nháp. Màn mini app cho 409 này chờ mẫu duyệt (Q5): lượt này
chỉ API và bot.

## 4. Những điều KHÔNG đổi

- Cửa sổ 10 phút (`recent_same_intake`).
- Câu hỏi trùng thường (Vẫn tạo mới / Cập nhật tất cả / Chọn trường…) cho mọi bài không cùng nội dung; chỉ
  đổi nút Xem tin cũ thành nút mở căn (mục 2.4).
- `drop_answered`, `find_duplicate_listing`, luật trùng DUPFIX/DUPFIX2, luật khác môi giới / kho.
- Form web không có chữ dán.

**Ảnh hưởng tới `tests/acceptance/dupupdate2_keepold` (đã xem lại):** ca của test đó là căn mới ĐÃ LƯU cùng
chữ, cùng ảnh với căn cũ, rồi thông báo sau khi lưu (`send_duplicate_notice`). Đó cũng là "cùng nội dung",
nên theo một luật duy nhất thông báo đó dùng câu hỏi gộp (Còn trống / Đã thuê / Bỏ / Căn khác cùng toà /
Xem căn). `test_1_identical_repost_asks_still_free` đòi **đúng 2 nút** → sẽ đỏ theo thiết kế, vì (a) Q1 thêm
"Bỏ" và (b) luật mở căn bắt buộc thêm nút "Xem căn". Ý của test đó (hỏi còn trống thay vì nút cập nhật,
không có "Cập nhật") vẫn giữ. Chủ của test (phiên dupupdate2) cần đổi điều kiện `len(data) == 2` thành: có
Còn trống + Đã thuê, không có Cập nhật, có nút mở căn cũ. `test_2`, `test_3` và `test_keepold_server` /
`test_keepold_page` không đổi. Điều phối duyệt 21/11: test_1 đã sửa theo điều kiện này (gate REFWD viết);
trên main nó đỏ vì thông báo chưa có nút mở căn cũ; 13 test còn lại của thư mục vẫn xanh.

## 5. Test chấp nhận (main 35bac9ec: 19 đỏ = 13 bot + 6 web, 7 xanh; đo 21/11)

| Test | Lý do đỏ trên main |
|---|---|
| bot r1 lần 2 hỏi một câu về N1, không tạo căn | còn câu "có vẻ giống … Vẫn tạo mới" về N1 |
| bot r2 lần 3 (sau Bỏ) vẫn là N1 | như r1 |
| bot r3 Bỏ giữ nguyên N1, không còn bài chờ | như r1 (không có Bỏ) |
| bot r4 Còn trống: làm mới N1 một lần, không hỏi thêm | như r1 |
| bot r5 Đã thuê: N1 đã thuê, không căn mới | như r1 |
| bot r6 N1 đã thuê + Còn trống → còn trống lại | như r1 |
| bot r7 khác hoa/thường, dòng trống | như r1 |
| bot r8 chuyển tiếp chỉ chữ | như r1 |
| bot r9 chữ trước, album sau: một câu hỏi | như r1 |
| bot r10 bài thứ hai khi câu hỏi còn mở: một dòng nhắc có nút mở N1 | như r1 (bài đầu); bài hai hỏi lại |
| bot r11 Căn khác cùng toà → hỏi số căn, A1502 thành 1 căn mới, lần sau vẫn là N1 | như r1 (không có nút) |
| bot r12 dán tay, lưu tóm tắt → câu hỏi về N1 | không hỏi gì, thêm nháp thứ hai |
| bot r13 câu hỏi trùng thường có nút mở căn cũ | "Xem tin cũ" là callback `dup:view` |
| web w1, w2, w4, w6 luật dùng chung (đúng / không / bot=web / số căn-tầng) | `db.find_same_post` chưa có |
| web w3 lưu nháp chuỗi cũ → 409 `same_post` | trả 409 `duplicate_listing` "bấm Vẫn tạo mới" |
| web w5 tạo căn kèm chữ đã dán → 409 `same_post` | `raw_text: unknown_field` |
| 5 control bot (sửa giá, ảnh mới, N1 đã xoá, môi giới khác, 10 phút) + 2 control web (sửa giá → 409 cũ; không chữ → không áp) | xanh, phải giữ xanh |

Người làm chạy thêm: tầng nhanh + `tests/acceptance/dupupdate`, `dupupdate2_keepold` (trừ test_1, xem mục 4),
`dupfix`, `cxdraft`, `canxem`; tệp dùng chung (db/listings.py, write_core, feat_intake, api.py) → thêm
`tests --ignore=tests/acceptance -n 4`.

## 6. Quyết định đã chốt (21/11)

- Q1 gộp một câu (mục 2.1). Q2 nêu căn mới nhất, không nhắc dọn. Q3 nút phụ Căn khác cùng toà (mục 2.2,
  mục 1 điều 5). Q4 web gửi kèm chữ đã dán nếu có. Q5 màn 409 chờ mẫu, lượt này chỉ API + bot. Q6 áp cả bài
  dán tay khi lưu tóm tắt. Q7 một dòng nhắc (mục 2.3). Luật chung nút mở căn (mục 2.4).

## 7. Còn để ngỏ (không chặn lượt này)

- Áp luật nút mở căn cho các tin bot khác ngoài luồng này: lượt riêng, cần danh sách tin.
- Sửa test_1 của `dupupdate2_keepold` (mục 4): cần điều phối cho phép phiên chủ của test đó sửa.
