# DUPUPDATE — đặc tả (vòng 0, Opus, 5/11/2026)

Quyết định gốc: memory `project-dupupdate-decision-04-11.md` (Khanh 4/11), luật hỏi lại của
`project-replyai-decision-04-11.md`, luật bot = mini app (`feedback-bot-web-parity`).
Làm SAU: TRIALFIX (nút Đổi/Giữ `paste:conflict-change/keep:<token>`, `db.create_supplement_conflict`,
`db.resolve_supplement_conflict`) và PHOTOINV (băm ảnh lúc nhận). Cây thử: `D:\TrueNest\TrueNestDUP`
(tách từ main 0750939). Test chấp nhận: `tests/acceptance/dupupdate/test_dupupdate.py`.

## 0. Hiện trạng (đã đọc code main 0750939)
- `feat_intake._ask_duplicate_confirm` (~2068): ba nút Xem tin cũ `dup:view` / Vẫn tạo tin mới
  `dup:save` / Gộp vào tin cũ `dup:skip`.
- `dup_action_cb` (~2232) `skip`: chỉ ghi `duplicate_of` lên tin MỚI; căn cũ không đổi gì.
- `_dup_check_timeout` (~2134): 60 giây không bấm → tạo căn mới ("không chọn nên em tạo tin mới").
- `db/listings.find_potential_duplicates` (~1036): chỉ status `submitted/uncertain`, cần PN +
  giá ±10% + quận/toà. `find_exact_duplicate_by_hash` (~1101): mã băm NỘI DUNG gồm cả file_id ảnh
  (`utils.content_hash_for_listing`) → ảnh khác là trượt.
- Ảnh: mã băm ảnh chỉ tính SAU khi lưu (`_upload_photos_and_check_dups`), gợi ý `imgdup:*` đến muộn,
  khi căn mới đã lưu.
- Web: `webapp/api.create_listing` → `write_core.submit_listing(duplicate_action ask|new|link)`;
  409 `duplicate_listing` + `candidates`; màn `/listings/new` chỉ có "Vẫn tạo mới".
- Đo trên main (test DUPUPDATE): forward lại sau 2 ngày, căn đã cho thuê/hết hạn → KHÔNG hỏi trùng,
  tạo căn thứ hai; giá +25% → không hỏi; chỉ chữ → giữ chờ ảnh, không hỏi.

## 1. Bộ tìm trùng (một hàm, bot + web)
`db.find_duplicate_listing(broker_id, *, parsed, raw_text="", photo_hashes=(), exclude_id=None)`
→ căn cũ (dict, có `match_by`: `photo` | `text` | `fields`) hoặc None. Thứ tự:
1. **Ảnh**: bất kỳ ảnh mới nào có dHash/pHash cách ảnh của căn cũ ≤ 5 bit (`find_photos_by_hash`),
   cùng môi giới.
2. **Nguyên văn**: chữ chuẩn hoá giống hệt (`paste_drafts._normal_intake_text`), không tính ảnh.
3. **Trường**: PN + giá ±10% + quận/toà (luật cũ).
Cả ba so mọi trạng thái trừ `deleted` và trừ tin đã là `duplicate_of` của tin khác: gồm
`submitted, uncertain, rented, negotiating, deposited, expired, draft?` (draft/pending_info: xem câu hỏi Q4).
Không giới hạn 30 ngày cho bước 1–2 (môi giới forward lại sau nhiều tuần).
Gọi ở: `_finalize_after_confirm` (thay cặp exact/potential ~1825), `route_intake` cho bài chỉ chữ
và bài có ảnh sau cửa sổ 10 phút, và `write_core.submit_listing` (web). Hàm cũ giữ lại làm lõi bước 3.

## 2. Nút "Cập nhật căn cũ"
Bàn phím câu hỏi trùng: `dup:view` "👀 Xem tin cũ", `dup:save` "✅ Vẫn tạo tin mới",
`dup:update` "🔄 Cập nhật căn cũ". Bỏ `dup:skip` khỏi bàn phím (callback cũ `dup:skip` còn trong tin
nhắn cũ thì xử lý như `dup:update`). `dup:back` hiện lại đúng ba nút này.

Bấm `dup:update` → gọi **một hàm dùng chung**
`db.update_listing_from_duplicate(broker_id, old_id, *, parsed, raw_text="", photos=(), photo_hashes=None, source)`
(gọi qua thuộc tính `db.update_listing_from_duplicate(...)` với `source="bot"`/`"webapp"`, test spy
bám vào đó). Hàm làm, trong một lần:
- **Ảnh**: thêm ảnh mới vào căn cũ trừ ảnh cách ảnh cũ ≤ 5 bit; không vượt `MAX_PHOTOS`; ảnh chưa
  có mã băm thì thêm (không đoán). Web: ảnh URL có mã băm thì so, không có thì thêm.
- **Trạng thái**: căn đang `rented/negotiating/deposited/expired/uncertain` → `submitted` (còn trống)
  qua `listing_rules.change_listing_status` / refresh (ghi nhật ký như bấm "còn trống").
- **Trường**: với mỗi trường sửa được (`EDITABLE_LISTING_FIELDS`): trống ở căn cũ → điền thẳng;
  bằng nhau → bỏ qua; khác → KHÔNG ghi, tạo xung đột bằng `db.create_supplement_conflict` (luật
  TRIALFIX, kể cả chốt "ô đã có giá trị khác thì luôn hỏi"). Không áp ngoại lệ "sửa/nhầm".
- `raw_text` căn cũ nối thêm bài mới (như `apply_listing_supplement`).
- Tin nháp mới (listing draft hoặc paste draft giữ chờ) → không thành căn: listing đặt `deleted` +
  `duplicate_of=old_id`; paste draft xoá. Không tạo căn nào.
- Trả `{"ok", "kind": "updated"|"conflict"|"unchanged", "listing_id": old_id, "updated": [...],
  "conflicts": [{"field","current","value","token"}], "photos_added": n, "photos_skipped": n,
  "reactivated": bool}`. Bấm hai lần: lần hai không đổi gì (câu hỏi đã trả lời).
Bot sau khi gọi: mỗi xung đột một câu hỏi Đổi/Giữ (`paste:conflict-change/keep:<token>`), hỏi lần lượt
(câu sau gửi khi câu trước đã bấm, hoặc gửi cùng lúc — miễn mỗi trường một cặp nút); rồi gửi thẻ
tóm tắt căn cũ. Bài chỉ chữ: cập nhật luôn, không chờ ảnh.

## 3. Không bấm: giữ chờ + nhắc một lần
- Xoá hành vi tự tạo căn mới sau 60 giây (cả `held_kind="listing"` lẫn `paste_draft`).
- Bài mới giữ chờ (nháp listing `draft` hoặc paste draft `duplicate_hold`), không gửi khách, không
  tính lượt.
- Nhắc đúng **một** lần sau `DUP_REMIND_SECONDS` (mặc định đề xuất 600 giây — Q1): một tin trả lời
  vào câu hỏi, mang lại đúng ba nút. Hẹn giờ bằng `loop.call_later` hoặc task `asyncio.sleep` (test
  bắn cả hai). Sau nhắc không nhắc nữa; nút vẫn chạy sau nhắc (kể cả sau 2 ngày).
- Giữ chờ phải sống qua khởi động lại: quyết định trùng ghi ở DB (bảng nhỏ hoặc cột trên paste draft),
  không chỉ `ctx.user_data` (Q5 nếu muốn để vòng sau).

## 4. Mini app (cùng luật)
- `POST /api/listings`: `duplicate_action` nhận thêm `"update"` + `duplicate_of` (bắt buộc) → gọi
  `db.update_listing_from_duplicate(..., source="webapp")`, trả 200 `{listing, updated, conflicts[{field,current,value,token}], photos_added, reactivated}`.
  409 `duplicate_listing` dùng `db.find_duplicate_listing` (thấy căn đã cho thuê).
- `POST /api/listings/conflicts/<token>` `{change: bool}` → `api.resolve_listing_conflict(broker_id, token, data)`
  gọi `db.resolve_supplement_conflict`; 200 `{listing}`; token lạ/đã trả lời/không phải chủ → 404/409.
- Màn `/listings/new`: trong băng "Có thể trùng căn", mỗi căn gợi ý thêm nút "Cập nhật căn này"
  (nút trong nội dung, không phải nút đáy); có xung đột thì hiện từng trường "Đổi/Giữ" rồi mở chi tiết
  căn cũ. Đủ bốn trạng thái; `api2.js` thêm `resolveListingConflict`. (Q2: làm luôn hay để vòng UI.)
- `duplicate_action:"link"` giữ cho tương thích, giao diện không dùng nữa.

## 5. Tệp sản phẩm sẽ sửa
`feat_intake.py` (bàn phím, `dup_action_cb`, `_dup_check_timeout` → nhắc, `_finalize_after_confirm`,
`hold_duplicate_intake`), `db/listings.py` (bộ tìm), `db/listing_supplements.py` hoặc tệp mới
`db/listing_dupupdate.py` (hàm cập nhật), `db/__init__.py` (xuất hai hàm), `db/paste_drafts.py`
(`route_intake` gọi bộ tìm cho bài cũ hơn 10 phút), `write_core.py`, `webapp/api.py` + route,
`webapp/static/v2/pages-forms.js`, `api2.js`, `docs/design/` (bản đồ trang nếu thêm màn).

## 6. Test cũ phải đổi cùng lượt (vì quyết định 4/11, không phải lỗi)
`tests/acceptance/intake2/test_intake_matrix_taps.py` (DUP_BUTTONS, `test_merge_keeps_a_linked_copy`,
`test_no_answer_for_60_seconds_creates_the_new_post`), `test_intake_r7_extra.py`, `test_intake_matrix.py`
(RP_* bàn phím), `tests/acceptance/intake3/test_intake3_gaps.py` (8 chỗ `dup:skip`),
`tests/test_flows.py` (474, 528), `tests/test_listing_create_parity.py` (link). Codex ghi rõ từng chỗ đổi
ý nào; không xoá ca, chỉ đổi kỳ vọng `skip → update`, `60 giây → giữ chờ`.

## 7. Cổng
`LISTING_AI=0 BOT_DB_PATH=C:/tmp/dupupdate.sqlite python -m pytest tests/acceptance/dupupdate -q`
xanh hết (13 hàm đỏ trên main + 3 đối chứng xanh); bộ intake2/intake3/fwdfix/test_flows/
test_listing_create_parity không đỏ mới so với main ngoài các chỗ mục 6; thử máy thật: forward lại
một bài RID trùng (bộ 50 bài có cặp trùng) → hỏi, Cập nhật, căn cũ đổi giá, không có căn mới.

## 8. Câu hỏi chủ dự án
Q1 nhắc sau bao lâu (đề xuất 10 phút; 60 giây cũ quá sớm)? Q2 mini app làm màn cập nhật ngay lượt này
hay vòng UI riêng? Q3 gợi ý ảnh trùng sau lưu (`imgdup:merge` "Gộp vào tin cũ") cũng đổi thành
Cập nhật, hay bỏ hẳn vì bộ tìm đã so ảnh trước khi lưu? Q4 căn cũ còn là nháp/thiếu thông tin có tính
là "căn cũ" để cập nhật không? Q5 giữ chờ có cần sống qua khởi động lại ngay lượt này?
Q6 nhiều căn cũ khớp (ví dụ 2 căn cùng toà) → hỏi chọn căn nào hay lấy căn khớp ảnh/mới nhất?

## Quyết định Khanh 5/11 (popup)
- Q1 nhắc một lần sau 10 phút nếu không bấm; vẫn giữ chờ.
- Q2 mini app là lượt riêng sau bot (DUPUPDATE-WEB). Lượt bot viết sẵn hàm dùng chung; tạm thời web báo trùng (409) thay vì tạo căn thứ hai — ghi rõ nếu test w1/w2/w3 cần tách sang lượt web.
- Q4 nháp/căn thiếu thông tin cũng là "căn cũ" để cập nhật (điền vào nháp).
- Q6 khớp ảnh hoặc nguyên văn → lấy luôn căn đó; chỉ khớp PN+giá+quận → hiện tối đa 3 căn để chọn.
- Mặc định điều phối (Khanh chưa phản đối): Q3 imgdup:merge đổi thành "Cập nhật"; Q5 trạng thái giữ chờ phải sống qua khởi động lại (lưu DB).

## 9. Áp quyết định 5/11 vào đặc tả + test (Opus, vòng 0 lần 2)
- Q1: nhắc đúng 1 lần bằng `loop.call_later(DUP_REMIND_SECONDS=600, ...)` (không dùng `asyncio.sleep`
  trong task: test bắn hẹn giờ 61 giây và đòi CHƯA nhắc). Giữ chờ mãi tới khi bấm.
- Q2: lượt bot làm `db.update_listing_from_duplicate` (bot gọi với `source="bot"`) và web 409 thấy
  căn đã cho thuê (`find_duplicate_listing`). Màn web cập nhật + `duplicate_action:"update"` +
  `api.resolve_listing_conflict` sang lượt DUPUPDATE-WEB: `tests/acceptance/dupupdate/test_dupupdate_web.py`
  (bỏ qua trừ khi `DUPUPDATE_WEB=1`).
- Q3: `_ask_image_dup_confirm` bỏ nút "Gộp vào tin cũ" (`imgdup:merge`), thay `imgdup:update`
  "🔄 Cập nhật căn cũ" → cùng hàm chung (ảnh + trường của tin mới vào căn cũ, tin mới thành `deleted`
  + `duplicate_of`). `imgdup:merge` cũ còn trong tin nhắn cũ xử lý như update.
- Q4: căn cũ `draft/pending_info` cũng là căn cũ. Cập nhật điền vào nháp; nếu nháp đủ trường bắt buộc
  thì đi đường lưu chung `write_core.submit_listing(duplicate_action="new")` → `submitted`.
- Q5: quyết định trùng lưu DB (bảng `listing_duplicate_holds` hoặc tương đương: token, broker, tin mới,
  căn cũ/các ứng viên, trạng thái, đã nhắc). Dữ liệu nút được phép mang token: test bấm nút có dữ liệu
  bắt đầu bằng `dup:update` mới nhất, không gõ cứng chuỗi. Sau khởi động lại (user_data rỗng) nút vẫn chạy.
- Q6: khớp ảnh hoặc nguyên văn → một nút `dup:update…` cho đúng căn đó. Chỉ khớp PN+giá±10%+quận →
  tối đa 3 căn, mỗi căn một nút có `listing_id` trong dữ liệu (ví dụ `dup:update:<listing_id>`, ≤ 64 byte),
  nhãn theo `listing_rules.picker_labels`.
