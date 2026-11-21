# REFWD — môi giới chuyển tiếp lại cùng một bài (đặc tả, Opus 21/11/2026)

Quyết định của chủ dự án (21/11, đã chốt): cùng nội dung một bài chính môi giới đó đã gửi trước →
bot báo "bài này đã đăng thành căn N1" (tên căn), kèm nút **Cập nhật căn đó** / **Bỏ**; KHÔNG tạo căn
mới, KHÔNG hỏi chuỗi "có phải căn … không". Luật bot = web, nằm trong một hàm dùng chung.

Test chấp nhận: `tests/acceptance/refwd/` (người viết code không được sửa, đổi tên, skip, xfail).
Chạy: `LISTING_AI=0 BOT_DB_PATH=C:/tmp/refwd.sqlite python -m pytest tests/acceptance/refwd -q` (~55 s, mỗi test < 4 s).

## 0. Hiện trạng đo trên main 35bac9ec (chạy qua handler thật, tin thật Nhà Tốt)

Dữ liệu: tin 134349695 (căn cũ X, đã đăng) và tin 133620303 (bài P) — cùng một nhà ở Phan Trọng Tuệ,
Hải Châu, chữ khác nhau, cùng 3 ảnh (cùng dHash/pHash). Chuyển tiếp P 3 lần, lần nào cũng bấm "Vẫn tạo mới":

| Lần | Bot hỏi về | Kết quả sau "Vẫn tạo mới" |
|---|---|---|
| 1 | X ("có vẻ giống tin Nhà 3PN · Phan Trọng Tuệ…") | thêm nháp N1 |
| 2 | N1 (không hỏi lại X) | thêm nháp N2 |
| 3 | N2 | thêm nháp N3 — tổng 4 căn cho 1 nhà |

Cơ chế:
- Hỏi ở lúc nhận bài: `db/paste_drafts.route_intake` → `find_duplicate_listing` → `duplicate_ask` →
  `feat_intake.hold_duplicate_intake` → `_ask_duplicate_confirm`. Không có bước nào hỏi "bài này đã
  thành căn nào chưa"; tầng ảnh chọn căn trùng nhiều ảnh nhất, hoà thì lấy căn **mới nhất** — vì vậy X
  không bị hỏi lại (chứ không phải nhờ `drop_answered`; hàm đó chỉ chặn hỏi lại cho chính căn vừa tạo).
- "Vẫn tạo mới" = `review_queue.dup_new` → `_make_listing_from` tạo căn mới, `_carry_answer` ghi đã trả lời.
- Phát hiện phụ (đã đo): khung "Nếu cập nhật" ghi **"+3 ảnh mới"** dù 3 ảnh trùng hết. Lý do:
  `review_queue._dup_inputs` với bài còn giữ dạng `paste_draft` chỉ lấy `photo_hashes` truyền vào, mà
  `dup_preview` được gọi không truyền → mọi ảnh bị coi là mới. Hệ quả: câu hỏi "Căn này vẫn còn trống?"
  (`nothing_new`, Khanh 20/11) **không bao giờ hiện** ở luồng chuyển tiếp trong bot. Bấm Cập nhật thì
  vẫn đúng (N1 giữ 3 ảnh, không nhân đôi) vì lúc bấm bot có băm ảnh.
- Web: tạo căn từ form gửi `fields`, `raw_text=""` (`api.create_listing`), nên web hiện không mang chữ
  bài. Chỗ web có chữ bài: lưu nháp do bot tạo (`api.update_listing` → `write_core.submit_listing`); nháp
  N2 của chuỗi cũ khi lưu nhận 409 `duplicate_listing` "… bấm Vẫn tạo mới nếu đây là căn khác".

## 1. Định nghĩa "cùng nội dung" (đề xuất, dựa trên luật đã có)

Bài mới **cùng nội dung** với căn N1 khi đủ cả bốn:
1. N1 là căn của **chính môi giới đó**, trạng thái khác `deleted` (nháp, thiếu thông tin, đang đăng, đã
   thuê, hết hạn… đều tính).
2. **Chữ bài** sau chuẩn hoá trùng chữ gốc của N1. Chuẩn hoá = đúng hàm đang dùng cho cửa sổ 10 phút và
   tầng chữ của `find_duplicate_listing`: `paste_drafts._normal_intake_text` (chữ thường, gộp mọi khoảng
   trắng/xuống dòng). Không thêm luật mới. Sửa một chữ số (giá 17 → 18 triệu) = khác nội dung.
3. Chữ bài không rỗng (form web không có chữ bài → luật này không áp; xem câu hỏi Q4).
4. **Không có ảnh nào N1 chưa có**, so bằng mã băm ảnh theo đúng luật "ảnh đã có, bỏ qua" của DUPUPDATE2
   (`listing_dupupdate` — không so theo file_id Telegram, vì chuyển tiếp lại cho file_id mới). Bài không
   ảnh hoặc ít ảnh hơn (tập con) vẫn đạt.

Nhiều căn cùng đạt (chuỗi cũ để lại N1, N2, N3): chọn căn **tạo gần nhất** (giống cách hoà hiện nay) — Q2.

Ca biên:

| Ca | Kết quả |
|---|---|
| Chữ giống, có ảnh mới (ảnh N1 chưa có) | Không phải cùng nội dung → luồng trùng như hôm nay (Cập nhật thêm ảnh / Vẫn tạo mới) |
| Ảnh giống, chữ sửa giá | Không phải → luồng trùng/cập nhật bình thường |
| Chỉ khác hoa/thường, khoảng trắng, dòng trống | Cùng nội dung |
| Chuyển tiếp chỉ chữ (không ảnh) | Cùng nội dung nếu chữ trùng |
| Chữ trước, album tới sau trong cửa sổ ghép (TEXTFIRST) | Quyết trên **cả bài sau khi ghép**: một thông báo duy nhất; album có ảnh mới → chuyển sang câu hỏi trùng thường |
| N1 đã xoá | Không tính N1; đi luồng thường (có thể hỏi về X) |
| N1 đã thuê | Vẫn là N1; thông báo ghi trạng thái; Cập nhật đưa N1 về còn trống (đúng DUPUPDATE r1) |
| Bài của môi giới khác | Không áp dụng (luật chỉ nhìn căn của chính người gửi) |
| Gửi lại trong 10 phút, cùng file_id | Không đổi: "đã gửi nội dung này rồi, em đã nhận nhé ✓" (`recent_same_intake`) |

## 2. Hành vi bot

Ở mọi cửa nhận bài chuyển tiếp hiện đang gọi `find_duplicate_listing` (ảnh có chú thích, album, chữ
chuyển tiếp, chữ-trước-ảnh-sau, bài trong hàng chờ `_queued_duplicate`): hỏi `db.find_same_post` **trước**.
Có kết quả → hành động mới `same_post` (thay `duplicate_ask`). Bài vẫn được giữ như hôm nay (paste_draft
`duplicate_hold` + một dòng `listing_duplicate_holds` có token, `old_ids=[N1]`) để mini app/Cần xem thấy
cùng câu hỏi và nhắc một lần sau 10 phút như cũ. Không tạo căn.

Câu chữ (giọng các câu bot hiện có; `pn` = cách xưng của môi giới):

> 💡 Bài này {pn} đã đăng thành căn **{tên căn}, {giá}** ({trạng thái}, gửi {hôm nay / N ngày trước}) rồi,
> em không tạo căn mới nữa.
>
> {Pn} muốn cập nhật căn đó hay bỏ bài này ạ? 👇

- {tên căn} = `listing_rules.listing_display_name` (như câu hỏi trùng hiện nay). {trạng thái}: nháp →
  "nháp, còn thiếu thông tin"; đang đăng → "đang đăng"; đã thuê → "đang ghi là đã thuê"; khác → nhãn trạng
  thái hiện có.
- Hai nút, mỗi nút một hàng: **🔄 Cập nhật căn đó** (`dup:update:<token>:<N1>`, đường `review_queue.dup_update`
  có sẵn) và **🗑 Bỏ bài này** (`dup:drop:<token>`). Không có "Vẫn tạo mới", không có câu "có phải căn … không".
- Bỏ = hàm dùng chung mới `review_queue.dup_drop(broker_id, token, *, source)`: xoá bài đang giữ, đóng câu
  hỏi (rời Cần xem), N1 giữ nguyên dữ liệu, ảnh, trạng thái. Bấm lần hai: "Câu hỏi này đã được trả lời rồi ạ ✓".
  Mini app trả lời câu hỏi này cũng qua hàm đó.
- Cập nhật: như hôm nay (thêm ảnh chưa có theo mã băm, điền trường trống, Đổi/Giữ trường khác, đưa căn
  đã thuê về còn trống, đóng câu hỏi). Không tạo căn.
- Khung "Nếu cập nhật" của thông báo, nếu hiện, không được ghi ảnh trùng là ảnh mới (sửa phát hiện phụ ở mục 0).

## 3. Hàm dùng chung và web

`db.find_same_post(broker_id, *, raw_text, photo_hashes=(), exclude_id=None, path=None)` (đặt cạnh
`find_duplicate_listing` trong `db/listings.py`, xuất ở `db/__init__.py`): trả về dict căn N1 (như một dòng
của `find_duplicate_listing`, thêm `"match_by": "same_post"`) hoặc None. `photo_hashes` cùng dạng
`find_duplicate_listing` nhận (`db.listing_hash_groups(row)`). Mọi nơi gọi qua thuộc tính module
`db.find_same_post` (test đối chiếu thay hàm này để đếm lời gọi).

Người gọi: `paste_drafts.route_intake` (bot) và `write_core.submit_listing` (bot lưu tóm tắt + web lưu nháp),
trước `find_duplicate_listing`. `submit_listing` với `duplicate_action="ask"` gặp cùng nội dung → trả
`{"kind": "same_post", "duplicate": <N1>, ...}`, không đăng. Web (`api.update_listing`, `api.create_listing`)
gặp `same_post` → 409:
`{"error": "same_post", "error_vi": "Bài này {Pn} đã đăng thành căn {tên} rồi. {Pn} cập nhật căn đó hoặc bỏ bản này nhé.", "same_post": {id, name, price_vnd, district, status, photo_count, created_at}}`
(nháp đang lưu giữ nguyên trạng thái nháp). Bot lưu tóm tắt gặp `same_post` → thông báo mục 2.

## 4. Những điều KHÔNG đổi

- Cửa sổ 10 phút (`recent_same_intake`, "đã gửi nội dung này rồi").
- Câu hỏi trùng thường (Xem tin cũ / Vẫn tạo mới / Cập nhật tất cả / Chọn trường…) cho mọi bài không cùng
  nội dung: sửa giá, có ảnh mới, chữ khác.
- Thông báo sau khi lưu (`notice_duplicate` / `send_duplicate_notice`, Cần xem) và câu "Căn này vẫn còn trống
  phải không ạ?" (Khanh 20/11) — test `dupupdate2_keepold` phải xanh.
- `drop_answered`, `find_duplicate_listing`, luật trùng DUPFIX/DUPFIX2, luật khác môi giới / kho.
- Form tạo căn trên web (không có chữ bài) — Q4.

## 5. Test chấp nhận (main 35bac9ec: 12 đỏ, 6 xanh)

| Test | Trên main | Lý do đỏ |
|---|---|---|
| bot r1 chuyển tiếp lần 2 nêu N1, không tạo căn | đỏ | còn nút "Vẫn tạo mới" hỏi về N1 |
| bot r2 lần 3 vẫn là N1 | đỏ | như r1 |
| bot r3 Bỏ giữ nguyên N1, không để bài chờ | đỏ | không có thông báo/nút Bỏ |
| bot r4 Cập nhật: một căn, không nhân đôi ảnh | đỏ | không có thông báo |
| bot r5 khác hoa/thường, dòng trống | đỏ | như r1 |
| bot r6 chuyển tiếp chỉ chữ | đỏ | như r1 |
| bot r7 chữ trước, album sau: một thông báo | đỏ | như r1 |
| bot r8 N1 đã thuê: nêu N1, Cập nhật về còn trống | đỏ | như r1 |
| web w1, w2 luật dùng chung | đỏ | `db.find_same_post` chưa có |
| web w3 lưu nháp chuỗi cũ: 409 `same_post` nêu N1 | đỏ | trả 409 `duplicate_listing` "bấm Vẫn tạo mới" |
| web w4 bot và web cùng gọi `db.find_same_post` | đỏ | hàm chưa có |
| 5 control bot (sửa giá, ảnh mới, N1 đã xoá, môi giới khác, 10 phút) + 1 control web (sửa giá → 409 cũ) | xanh | phải giữ xanh |

Người làm chạy thêm: tầng nhanh + `tests/acceptance/dupupdate`, `dupupdate2_keepold`, `dupfix`, `cxdraft`, `canxem`
(sửa db/listings.py, write_core, feat_intake, api.py là tệp dùng chung → thêm `tests --ignore=tests/acceptance -n 4`).
Giao diện mini app cho 409 `same_post` (hai nút) cần mẫu theo `docs/research/tma-design-2026-10-17.md` — Q5.

## 6. Câu hỏi còn mở (chủ dự án quyết)

- **Q1.** Bài cùng nội dung với căn đang đăng và không có gì mới: dùng thông báo mới (Cập nhật căn đó / Bỏ)
  hay câu 20/11 "Căn này vẫn còn trống?" (Còn trống / Đã thuê)? Hai quyết định chồng nhau; đặc tả này giữ câu
  20/11 cho thông báo sau khi lưu và dùng thông báo mới ở lúc nhận bài. Có nên gộp (ví dụ Cập nhật = xác nhận
  còn trống)?
- **Q2.** Chuỗi cũ đã để lại N1, N2, N3 (có trên bản thử): nêu căn mới nhất (đề xuất) hay cũ nhất? Có cần nhắc
  dọn các bản thừa không?
- **Q3.** Môi giới thật sự có căn thứ hai giống hệt chữ và ảnh (hai căn cùng toà, chung một bài): sau thay đổi
  này bot không cho tạo nữa; đề xuất: tạo trong mini app. Chấp nhận?
- **Q4.** Form tạo căn trên web không mang chữ bài → luật không áp. Có muốn web gửi kèm chữ đã dán để áp
  luật, hay coi "trùng mọi trường + không ảnh mới" là cùng nội dung trên web?
- **Q5.** Màn mini app cho 409 `same_post` cần mẫu duyệt trước khi code UI; lượt này chỉ API. Thêm nút "Xem căn"
  trong tin bot không (quyết định chỉ nêu hai nút)?
- **Q6.** Bài dán tay (không chuyển tiếp) cùng nội dung: hôm nay không qua bước hỏi trùng lúc nhận; có áp luật
  này khi lưu tóm tắt (qua `submit_listing`) không? Đặc tả đề xuất có (cùng hàm).
- **Q7.** Bài thứ hai cùng nội dung tới khi câu hỏi của bài thứ nhất còn mở (chưa trả lời): báo "đang chờ
  {pn} trả lời ở câu hỏi trên" hay một thông báo nữa? Chưa có test.
