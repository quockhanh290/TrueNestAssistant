# DESCSRC — Mô tả chỉ tới khách khi môi giới đã xác nhận (vòng 0, 08/11/2026)

Nhánh `descsrc`, tách từ main `c763c1a`. Người viết: Opus (đặc tả + test chấp nhận). Không có code sản phẩm trong vòng này.
Test chấp nhận: `tests/acceptance/descsrc/` (người làm KHÔNG sửa/skip/xfail; làm cho xanh bằng code sản phẩm).

## 0. Quyết định Khanh 08/11 (popup)

- **Q1.** Mô tả chỉ hiện cho khách (trang `/s/` và bài đăng) khi môi giới đã xác nhận: tự gõ, hoặc bấm "Dùng" rồi Lưu.
  Chưa xác nhận → khách không thấy.
- **Q2.** Màn chi tiết căn (môi giới), ô Mô tả trống → hiện nội dung BÀI ĐĂNG ở mục Mô tả, ghi rõ đó là bài đăng.
  Bài đăng KHÔNG được chép vào ô `description` (vòng tròn: `post_template.py:277` chèn description vào bài đăng).
- **Q3.** "Lấy từ tin gốc" chỉ là nút tuỳ chọn: xem trước bản nháp, bấm "Dùng" mới điền vào ô, rồi môi giới Lưu.
  Tắt hẳn tự điền lúc tạo căn và lúc cập nhật căn. Cờ `DESC_AI` giữ để bật/tắt nút AI.
  Đường máy cho tin không phải tiếng Việt (RAWDESC4) vẫn dùng cho nút.

## 1. Hiện trạng (đo 08/11, DB thật chỉ đọc `mode=ro`)

| Số đo | Giá trị |
|---|---|
| Căn trong `tg_listings` | 23 (17 submitted, 4 draft, 1 pending_info, 1 deleted) |
| `description_source` NULL | 23/23 |
| Căn có `parsed.description` khác rỗng | 11 |
| Dòng `desc_ai_calls` | 0 (AI viết mô tả chưa từng chạy trên DB thật) |
| Sự kiện `edit:description:*` trong `tg_events` cho 11 căn đó | 0 |
| Bài đăng đã lưu đang chứa mô tả chưa xác nhận | 1 (căn `tg:d6e5e014f6d0`) |
| Dòng `listing_translations` | 1 |

### 1.1 Nguồn của 11 mô tả (đã xác minh)

- **10 căn** `raw_text = "[CĂN THỬ từ RentInDanang - xoá được]"`, sự kiện tạo có `changed_by = 'seed_test'`.
  Mô tả là nguyên văn bài RID (chữ hoa, emoji, cả giá) do một script gieo dữ liệu thử ghi thẳng vào `parsed`.
  Script đó không có trong repo (`git log -S` không thấy; chỉ được nhắc trong `.coord/cxdraft/spec.md:24`).
  Không phải parser, không phải AI, không phải môi giới.
- **1 căn** `tg:d6e5e014f6d0` "[TIN MẪU để xem giao diện, xoá được]": mô tả = `raw_text` bỏ tiền tố `[TIN MẪU] `.
  Sự kiện tạo `changed_by='broker'`, chưa từng sửa mô tả. Đây là tin mẫu gieo để xem giao diện, không phải môi giới gõ.
- Kết luận: **0/11 là môi giới xác nhận; 11/11 là dữ liệu thử.** DB thật chưa có căn của môi giới thật có mô tả.

### 1.2 Bộ đọc bài có tự đặt `parsed.description` không? — KHÔNG (đã xác minh bằng đọc code)

- `parser.py`: chữ `description` chỉ xuất hiện ở một chú thích (dòng 932). `parse_listing` không trả khoá `description`.
- `listing_ai.py`: danh sách trường AI `_AI_FIELDS` (dòng 27–33) không có `description`.
- Luồng bot "Thêm căn" từng bước (`feat_intake.py:6172–6249`): câu trả lời bước mô tả được nối vào **raw_text**, không vào `parsed.description`.
- `listing_supplements.py:48/191`, `feat_intake.py:3405/3614`: loại `description` khỏi dữ liệu gộp.
- Đường duy nhất đưa `parsed.description` vào lúc tạo căn: **form web "Thêm căn"** (`webapp/api.py:create_listing` →
  `write_core.submit_listing(parsed=fields, source="webapp")`). Đó là môi giới tự gõ, nhưng **hiện không gắn cờ**
  (`description_source` vẫn NULL). Nếu chỉ chặn theo cờ mà không sửa đường này, mô tả môi giới gõ ở form tạo căn sẽ bị ẩn nhầm.
- Test chấp nhận ghim điều này (`parse_listing` không ra `description`; `_AI_FIELDS` không có `description`) để một thay đổi sau này phải đi qua cổng.

### 1.3 Ai đang ghi mô tả (code hiện tại)

| Đường | Tệp | Gắn cờ? |
|---|---|---|
| Môi giới sửa ô Mô tả (bot + web) | `db/listing_rules.py:edit_listing_field` (887–893) | `mark_broker` **chỉ khi giá trị đổi** |
| Form web tạo căn | `write_core.submit_listing(parsed=...)` | không |
| AI tự điền khi tạo căn | `write_core.py:29–36` `_schedule_description` → `rawdesc.schedule_autofill` | `'ai'` |
| AI viết lại khi cập nhật căn trùng | `db/listing_dupupdate.py:318–323` → `rawdesc.refresh_if_ai` | `'ai'` |
| Backfill một lần | `rawdesc.backfill`, `scripts/rawdesc_backfill.py` | `'ai'` |
| Nút bot "Viết lại từ tin gốc" | `feat_write.py:522–557` → `rawdesc.rewrite_from_source` | lưu thẳng, không xem trước |
| Nút web "Viết lại từ tin gốc" | `pages-forms.js` `bindPostDescriptionButton` | điền thẳng vào ô, chưa có bước "Dùng" |

### 1.4 Nơi mô tả tới khách (code hiện tại)

- `/s/`: `webapp/share.py:1076–1085` lấy `db.get_listing` → `translate.listing_for_public_render(row, lang)` → `_facts` (dòng 254) → HTML (615).
  Với `vi`, `listing_for_public_render` trả nguyên listing. Với ngôn ngữ khác: bản dịch đã lưu, hoặc **mô tả gốc + nhãn dự phòng** (`translate.py:399–402`).
- Bài đăng: mọi bài đi qua `db/post_build.py:build_post_for_listing` (write_core lúc tạo, `regenerate_posts`, `feat_write.post_text_for_listing`, `translate.retranslate_posts`) → `post_template.build_post` đọc `parsed.description` (277).
- Bản dịch: `db/translations.py:public_source_text` là hàm định nghĩa "mô tả công khai" (nguồn dịch + hash cũ/mới).
- Chi tiết căn (môi giới): `webapp/api.py:listing_detail` (168) → `pages-listings.js` (khối "Mô tả", ~dòng 504).

## 2. Luật

- **L1. Cờ xác nhận** = cột có sẵn `tg_listings.description_source`. Giá trị `'broker'` = đã xác nhận.
  `NULL` hoặc `'ai'` = chưa xác nhận. Không thêm cột mới.
- **L2. Mô tả công khai** = `parsed.description` nếu cờ là `'broker'`, ngược lại là chuỗi rỗng. Một hàm dùng chung quyết định, bot và web cùng đọc.
- **L3. Gắn cờ `'broker'`** ở đúng hai chỗ, cả hai là đường môi giới tự đưa chữ vào:
  - (a) `listing_rules.edit_listing_field(..., "description", value)`: **luôn gắn**, kể cả khi giá trị không đổi.
    Bot sửa ô Mô tả, web PUT `/api/listing/<id>`, và bot bấm "Dùng" đều đi qua đây.
  - (b) `write_core.submit_listing` khi tạo căn mới với `parsed.description` khác rỗng (form web "Thêm căn").
- **L4. Không còn tự điền.** Không đường nào tự ghi `parsed.description` sau khi tạo hay cập nhật căn:
  - bỏ `_schedule_description` (`write_core.py:29–36`, gọi ở dòng 96 và 158);
  - bỏ khối `refresh_if_ai` trong `listing_dupupdate.py:318–323`;
  - bỏ `schedule_autofill`, `autofill_if_empty`, `refresh_if_ai`, `backfill`, `_eligible_ids`, `_commit`, `_rebuild_posts` trong `db/rawdesc.py`
    (hoặc biến thành hàm không làm gì; test chấp nhận chỉ đòi: gọi thì không ghi, không gọi AI);
  - xoá `scripts/rawdesc_backfill.py`.
- **L5. Nút "Lấy từ tin gốc"** (bot + web) chỉ tạo **bản nháp**: không ghi DB. Bấm "Dùng" mới đưa bản nháp vào ô.
  - Web: "Dùng" điền vào ô; môi giới bấm "Lưu thay đổi" thì PUT → L3(a).
  - Bot: không có form. Bấm "Dùng" là lưu (`edit_listing_field`, `source="bot"`) → L3(a). Đây là điểm cần Khanh quyết (mục 5, D3).
  - Bot "Dùng" phải lưu **đúng chữ đã xem trước**, không gọi AI lần hai.
    Cách giữ bản nháp (gợi ý): bảng `desc_drafts(listing_id, broker_id, text, source_hash, created_at)` trong `db/rawdesc.py`, hết hạn 24 giờ.
    Nếu `raw_text` đã đổi hoặc nháp đã hết hạn thì báo "bản nháp đã cũ, bấm lại".
  - Nút hiện khi `DESC_AI` bật và tin gốc đủ chữ (`rawdesc.can_rewrite`, giữ nguyên). Đường máy (tin không phải tiếng Việt) và đường AI giữ nguyên trong `draft_from_source`.
- **L6. Chi tiết căn (môi giới) — Q2.** Một hàm dùng chung trả "cái gì hiện ở mục Mô tả":
  - ô Mô tả có chữ → `kind="description"`, `confirmed` theo L1;
  - ô trống và có bài đăng `vi` đã lưu → `kind="post"`, `text` = bài đăng;
  - ô trống, không bài → `kind="none"`.

  Hàm này **chỉ đọc**, không ghi gì vào `parsed.description`. Web: khối Mô tả ghi rõ "đây là bài đăng" khi `kind="post"`.
  Mô tả có chữ nhưng chưa xác nhận → ghi rõ "khách chưa thấy" (điểm D2).
- **L7. Bản dịch.** `translations.public_source_text` trả mô tả công khai theo L2. Mô tả chưa xác nhận không được gửi đi dịch.
  `translate.listing_for_public_render` bỏ mô tả chưa xác nhận cho **mọi** ngôn ngữ, kể cả `vi`, và không dùng nhãn dự phòng khi không có mô tả công khai.
- **L8. Bot = web.** Luật nằm trong hàm dùng chung (mục 3). Màn bot và API web chỉ gọi hàm đó. Test đối chiếu cả hai.

## 3. Nơi đọc và ghi cờ

Mô-đun mới **`db/descsrc.py`** (tên do đặc tả chọn; test chấp nhận gọi đúng tên này):

| Hàm | Việc |
|---|---|
| `is_confirmed(listing) -> bool` | `description_source == 'broker'` và mô tả khác rỗng |
| `public_description(listing) -> str` | L2 |
| `description_view(listing) -> {"kind", "text", "confirmed"}` | L6, chỉ đọc (bài đăng lấy bằng `db.get_saved_post(id, "vi")`) |

Ghi cờ: chỉ qua `rawdesc.mark_broker` (đã có), gọi ở L3(a) và L3(b). Không chỗ nào khác ghi `'broker'`. Sau DESCSRC không chỗ nào ghi `'ai'`.

Đọc cờ (mọi nơi tới khách đều qua `public_description`):
- `db/post_build.py:build_post_for_listing`: truyền cho `build_post` một bản `parsed` có `description = public_description(listing)`. `post_template.py` không đổi.
- `db/translations.py:public_source_text`: trả `public_description(listing)`.
- `translate.py:listing_for_public_render`: luôn trả bản `parsed` đã thay mô tả theo L2/L7. Đây là điểm chặn của `/s/`.
- `webapp/api.py:listing_detail`: thêm khoá `description_view` (= `descsrc.description_view(row)`). Giữ `description` (ô sửa vẫn cần chữ gốc).
- `feat_listings.py:_edit_current_text` (màn sửa Mô tả trên bot): khi mô tả chưa xác nhận thì nói khách chưa thấy.

**`webapp/share.py` KHÔNG phải sửa.** `/s/` đọc qua `translate.listing_for_public_render` (`share.py:1084`), mà hàm này nằm ở `translate.py`. Phiên RENTERUI giữ nguyên `share.py`.
Nếu RENTERUI thêm một đường đọc mô tả mới trong `share.py` không qua `listing_for_public_render`, test `/s/` của DESCSRC sẽ đỏ. Đó là cổng, không phải lỗi.

## 4. Tệp dự kiến sửa

- `db/descsrc.py` (mới)
- `db/rawdesc.py`: bỏ tự điền/backfill; thêm nháp cho bot "Dùng"
- `db/listing_rules.py`: `edit_listing_field` luôn `mark_broker` cho description
- `write_core.py`: bỏ `_schedule_description`; L3(b)
- `db/listing_dupupdate.py`: bỏ `refresh_if_ai`
- `db/post_build.py`, `db/translations.py`, `translate.py`: đọc `public_description`
- `webapp/api.py`: `listing_detail` thêm `description_view`
- `feat_write.py`: `postdesc` = xem trước + nút Dùng/Huỷ; `postdescok` = lưu nháp
- `feat_listings.py`: câu "khách chưa thấy" ở `_edit_current_text`. Nhãn nút giữ "Viết lại từ tin gốc"; đổi thành "Lấy từ tin gốc" thì phải sửa cả test cũ ghim nhãn (`rawdesc/test_rawdesc_bot.py`, `test_rawdesc_web_ui.py`). Test DESCSRC không ghim nhãn.
- `webapp/static/v2/pages-forms.js` (**LOCFORM đang sửa song song**: chỉ đụng `bindPostDescriptionButton`):
  bấm nút → hiện khối nháp `[data-desc-draft]` + nút `[data-desc-use]` "Dùng"; ô chưa đổi tới khi bấm Dùng
- `webapp/static/v2/pages-listings.js`: khối Mô tả đọc `description_view`; `data-desc-kind="post|description|none"`; `data-desc-unconfirmed` khi chưa xác nhận
- `scripts/rawdesc_backfill.py`: xoá
- Test cũ đã nới (mục 6)

Không sửa: `webapp/share.py`, `post_template.py`, `parser.py`, `listing_ai.py`, `webapp/server.py`.

## 5. Điểm cần Khanh quyết (mặc định in đậm; test chấp nhận viết theo mặc định)

- **D1. 11 căn cũ có mô tả chưa xác nhận.** Mặc định: **không chạy script; để cờ NULL, khách không thấy mô tả của 11 căn này.**
  Lý do: đã đo 11/11 là dữ liệu thử (10 căn gieo `seed_test` + 1 tin mẫu), 0 căn của môi giới thật.
  Cách khác: gắn `'broker'` cho cả 11 (khách thấy lại nguyên văn bài RID, có emoji và giá), hoặc xoá mô tả của chúng.
- **D2. Mô tả có chữ nhưng chưa xác nhận, ở màn chi tiết môi giới.** Mặc định: **vẫn hiện chữ trong mục Mô tả, kèm dòng "khách chưa thấy — mở Sửa rồi Lưu để khách thấy".**
  Cách khác: coi như trống và hiện bài đăng (Q2).
- **D3. Bot không có nút Lưu.** Mặc định: **bấm "Dùng" trên bot = lưu luôn (xác nhận).** Đây là cách mọi ô khác đang sửa trên bot.
  Cách khác: "Dùng" đưa bản nháp về màn sửa, môi giới gõ "ok" hoặc bấm thêm nút "Lưu".
- **D4. Lưu lại đúng chữ cũ có tính là xác nhận không** (bot gõ lại y chữ cũ; web PUT gửi lại `description` không đổi)? Mặc định: **có.**
  Web form hiện chỉ gửi trường đã đổi, nên trên web môi giới phải sửa ít nhất một ký tự. Muốn có nút "Xác nhận mô tả" riêng thì là lượt khác.
- **D5. Bài đăng đã lưu trước DESCSRC còn chứa mô tả chưa xác nhận** (đo: 1 bài, căn tin mẫu). Mặc định: **không tự làm lại bài cũ.**
  Bài mới và bài "Tạo lại" theo luật mới.
- **D6. Bảng nháp bot hết hạn sau 24 giờ.** Mặc định: **24 giờ.**

## 6. Test cũ bị luật mới thay thế (đã nới, ghi chú "DESCSRC Khanh 08/11")

Cách nới: thêm `pytest.mark.skip(reason="DESCSRC Khanh 08/11: ...")` cho từng test (không xoá), để lịch sử còn đọc được.
Danh sách đầy đủ in trong commit vòng 0. Nhóm:
- `rawdesc/test_rawdesc_autofill.py`: cả tệp (tự điền khi tạo căn → L4). Các ý an toàn còn giá trị cho nút (lọc SĐT, ≤3 câu, không gửi khoá API, không gửi SĐT cho AI) vẫn được `rawdesc3` + `test_rawdesc_web.py::test_preview_*` + `test_rawdesc_bot` giữ trên đường xem trước.
- `rawdesc/test_rawdesc_backfill.py`: cả tệp (backfill → L4).
- `rawdesc/test_rawdesc_decided_0811.py`: Q2 viết lại khi cập nhật, Q3 backfill/autofill dựng lại bài, Q5 các ca dùng autofill, cờ tắt qua `schedule_autofill`. Q5 trần chung với nút: giữ ca chỉ dùng nút.
- `rawdesc/test_rawdesc_bot.py`: `test_confirm_replaces_with_rewrite`, `test_press_on_empty_description_writes_without_asking`, `test_tap_confirm_twice_never_duplicates_text`, `test_ai_failure_on_rewrite_keeps_old_text_and_says_so`, `test_press_with_existing_text_asks_first_and_changes_nothing` (L5: bấm = xem trước, Dùng = lưu).
- `rawdesc/test_rawdesc_web.py::test_bot_and_web_give_the_same_text` (bot `postdescok` không còn lưu khi chưa xem nháp; thay bằng `descsrc::test_bot_and_web_drafts_are_the_same_text`).
- `rawdesc/test_rawdesc_web_ui.py`: `test_tap_fills_box_without_saving`, `test_existing_text_asks_and_cancel_keeps_it` (L5: bấm = nháp, Dùng = điền).
- `rawdesc4/test_rawdesc4_route.py::test_english_autofill_writes_the_machine_text` (L4; đường máy vẫn được test qua `draft_from_source`).

### 6.1 Test cũ về bài đăng / bản dịch / `/s/`: không bỏ, chỉ sửa dữ liệu mẫu

Đo bằng bản thử tạm (chặn 3 chỗ đọc ở mục 3; đã hoàn lại, không commit):
**57 test cũ trong 15 tệp đỏ.** Lý do: dữ liệu mẫu của chúng tạo căn bằng `db.create_listing(parsed={"description": ...})`, tức đúng dạng "chưa xác nhận".
Các test này kiểm dịch, bài đăng, trang khách, không kiểm ai xác nhận. Nên chữ mẫu được coi là môi giới đã gõ:
thêm `rawdesc.mark_broker(lid)` ngay sau khi tạo, ghi chú "DESCSRC Khanh 08/11".
Đã sửa ở 8 chỗ tạo căn:
- `tests/acceptance/regen/regen_harness.py` (dùng chung cho `regen/` và `postlang/`)
- `postlang2/test_claude_only.py`, `postlang2/test_postlang2.py`
- `tests/test_aitrans1.py`
- `tests/test_aitrans1_clean.py` (3 chỗ)
- `tests/test_regen_post_languages.py`
- `tests/test_share_page_full_info.py`
- `tests/test_w5_web.py`

Ngoài ra có 2 test truyền thẳng dict listing (`postlang2/test_postlang2.py::test_listing_path_used_by_bot_and_web_applies_rules`, `tests/test_regen_post_languages.py::test_generate_post_uses_highlight_translation_not_description_translation`). Hai test này được thêm `"description_source": "broker"`.
Sau khi sửa: các tệp đó + rawdesc/rawdesc3/rawdesc4 cho 453 đạt, 52 bỏ qua trên main; với bản thử chặn thì 0 đỏ.
**Chưa đo được toàn bộ bộ test** với bản thử chặn: lần chạy `-n 8` chết worker xdist ở 68%, và 15 tệp lỗi thu thập có sẵn trên main. Lúc chốt, người làm phải chạy toàn bộ bộ test. Test nào còn đỏ vì dữ liệu mẫu dạng "chưa xác nhận" thì sửa theo cùng cách, kèm ghi chú.

`mark_broker` đã có trên main, nên các test này vẫn xanh trên code hiện tại. Người làm DESCSRC phải giữ `rawdesc.mark_broker(listing_id, path=None)`.
