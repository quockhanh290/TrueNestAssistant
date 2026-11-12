# DUPFIX2: luật cùng toà và kiểm lại câu hỏi trùng khi tin đổi (vòng 0, Opus, 12/11/2026)

Nối tiếp `.coord/dupfix/spec.md` (L1–L4). Khanh quyết 12/11 qua popup: làm cả hai việc ngay. Cách đọc "≥3 tin" giữ
là "≥3 tin **khác**" (điều phối chốt). Test: `tests/acceptance/dupfix/test_dupfix2_rule.py`,
`tests/acceptance/dupfix/test_dupfix2_recheck.py`. Tệp test vòng 0 cũ không đổi.

Số dòng dưới đây đo trên cây dupfix lúc 12/11, **có thay đổi chưa commit của Sonnet** trong `db/listings.py`,
`feat_intake.py`, `review_queue.py`, `write_core.py`, `db/__init__.py`; người code dò lại tên hàm nếu lệch.

## 1. L5 — chung ảnh mà số PN khác = cùng toà, không báo trùng

Ở bước ảnh của `find_duplicate_listing` (`db/listings.py:1269`): một căn cũ có ảnh gần nhưng **cả hai bên đều biết số
phòng ngủ và hai số khác nhau** thì bỏ qua căn đó (không phải cùng căn). Một bên chưa biết số PN thì luật ảnh như cũ.
Không đổi luật chữ giống hệt. Căn bị bỏ ở bước ảnh không được rơi xuống luật thông tin (L1 đã chặn khi hai bên có mã ảnh).

## 2. Kiểm lại câu hỏi trùng đang mở khi tin đổi

**Khi nào:** sau mỗi lần ghi làm đổi giá, số PN, quận, đường, toà hoặc mã ảnh của một tin.
**Câu hỏi nào:** mọi dòng `listing_duplicate_holds` đang `open`, `held_kind='listing'`, mà tin đó là `draft_id` (tin
mới) **hoặc** nằm trong `old_ids` (tin cũ).
**Phán:** với từng căn cũ trong `old_ids`, áp đúng một luật (L1–L5) cho cặp (tin mới, căn cũ đó). Căn cũ không còn khớp
thì bỏ khỏi `old_ids`; không còn căn nào thì câu hỏi đóng. Phải là phán **theo cặp**, không gọi lại
`find_duplicate_listing` rồi so tên trả về: hàm đó chỉ trả căn khớp nhất, nên căn cũ vẫn khớp có thể bị đóng nhầm
khi có căn thứ ba khớp hơn. Muốn vậy, tách phần phán một cặp ra khỏi `find_duplicate_listing` thành hàm dùng chung
(L3 "ảnh có ở ≥3 tin khác" vẫn tính trên toàn bộ tin của tài khoản).
**Trạng thái đóng:** một trạng thái mới khác `answered`/`kept`/`expired` (ví dụ `stale`), để biết là máy đóng vì tin đổi,
không phải môi giới trả lời.

**Đặt móc ở đâu — một chỗ:** trong `db.update_listing` (`db/listings.py:262`), sau khi ghi, khi trong `fields` có
`parsed`, `photo_hashes` hoặc `photo_phashes`, và chỉ khi có câu hỏi `open` dính tới tin này (một SELECT rẻ, không chạy
luật khi không có câu hỏi). Mọi đường ghi mục đều đi qua đó (đã đọc):

| Đường ghi | Tệp:dòng | Đi qua |
|---|---|---|
| Bot sửa một mục | `feat_listings.py:1314` `_finish_edit` | `listing_rules.edit_listing_field` → `db.update_listing_field` (`db/listings.py:435`) → `update_listing` |
| Bot sửa trong luồng nhận tin | `feat_intake.py:1546` `_try_bot_field_update`, `:2791`, `:3720`, `:3731`, `:5464-5473` | `update_listing_field` / `update_listing(parsed=)` |
| Web PUT `/api/listing/<id>` | `webapp/api.py:644`, `:665` | `edit_listing_field`, `update_listing(parsed=)` |
| Nháp (CXDRAFT, tin `draft`/`pending_info`) | cùng hai đường trên | như trên |
| Ảnh muộn / ảnh bổ sung | `feat_intake.py:3289`, `photo_store.py:59`, `:136`, `webapp/api.py:670` (ảnh web chưa có mã lúc ghi) | `db.add_photo_hash` (`db/listings.py:777`) → `update_listing(photo_hashes=)` |
| DUPUPDATE gộp vào căn cũ | `db/listing_dupupdate.py:346-348` (ảnh), `:366` (mục) | `add_photo_hash`, `edit_listing_field` |
| Bổ sung mục / AI mô tả | `db/listing_supplements.py:115`, `:159`, `:178`, `:185`, `feat_clients.py:2082` | `update_listing(parsed=)` |

Lưu ý khi móc: `add_photo_hash` gọi `update_listing` hai lần (dHash rồi pHash) — chấp nhận phán hai lần hoặc gom; không
để móc gọi đệ quy vào chính nó (phán không ghi mục). `listing_dupupdate` đã import từ `.listings`, nên móc phải import muộn.

**Thiếu bằng chứng / ngoài lượt:** xoá ảnh (`write_core.py:425`) chỉ sửa `photos`, không xoá mã trong `photo_hashes`,
nên luật vẫn thấy mã của ảnh đã xoá — lỗi riêng, ghi vào danh sách. Câu hỏi `paste_draft` (bài giữ) không có mục sửa
được, không đổi. Tin mới bị DUPUPDATE đánh `deleted` (`listing_dupupdate.py:390`) mà câu hỏi của nó còn `open`: hàm hết
hạn hiện chỉ đóng khi dòng tin **không tồn tại** (`listing_dupupdate.py:270-273`) — chưa ai kiểm có xảy ra không.

## 3. Tin bot đã gửi (có nút): để nút trả lời "hết hiệu lực", không sửa tin chủ động

Chọn: **không sửa tin bot lúc đóng**; khi môi giới bấm nút cũ, bot trả popup ngắn "câu hỏi không còn đúng vì tin đã
sửa" và gỡ nút của tin được bấm (dùng lại `_close_tapped_expired`, `feat_intake.py:3071`, với câu riêng).

Lý do (rẻ mà đúng):
- Móc chạy trong `db.update_listing`, đồng bộ, và chạy cả trong tiến trình web — ở đó không có bot để sửa tin. Sửa chủ
  động phải thêm loại tin chờ mới qua `queue_notification` + việc bot đọc hàng chờ + gọi `close_duplicate_messages`
  cho từng tin đã ghi (`record_duplicate_message`), tức thêm đường hai tiến trình.
- Nút cũ không gây hại nếu nút kiểm trạng thái trong DB: `claim_duplicate_hold` (`listing_dupupdate.py:225`) chỉ nhận
  câu `open`. **Nhưng** `dup_action_cb` (`feat_intake.py:3088`, đoạn 3097-3125) lấy quyết định trong bộ nhớ
  (`_duplicate_decision_for_callback`) trước, và chỉ chặn khi trạng thái là `expired` (`_duplicate_hold_is_expired`,
  `:3067`). Phải sửa: có token thì đọc trạng thái trong DB; khác `open` thì không làm gì, trả popup, gỡ nút. Câu
  `stale` không được trả "đã được trả lời rồi" (môi giới chưa trả lời).
- Cần xem đọc `list_open_duplicate_holds` (chỉ `open`), nên dòng "Tin trùng" tự biến mất; hành động web trên token đã
  đóng phải bị từ chối.
Giá phải trả: tin cũ trong chat vẫn còn nút tới khi bấm hoặc hết hạn 3 ngày (việc hết hạn đã gỡ nút, `bot.py:138-142`).

## 4. Cổng số (fixture 302 tin, cách dựng như spec.md mục 4)

Đo bằng `.coord/dupfix/ref3.py` (= ref2 + L5, k = "≥3 tin khác"):

| Cổng | Không L5 (ref2) | Có L5 (ref3) | Phải đạt |
|---|---|---|---|
| G1 câu hỏi sai trên 50 cặp khác căn / cùng toà | 3 | **0** | ≤ 1 |
| G2 13 cặp cùng căn, vẫn hỏi bằng ảnh, căn trả về có ảnh gần | 13/13 | 13/13 (L077 trả L034, cùng nhà Yên Bái) | 13/13 |
| G3 cặp chung ≥ 2 ảnh, **cùng hoặc chưa biết số PN**, vẫn hỏi bằng ảnh | — | 22/22 | 22/22 |
| G3b cặp chung ≥ 2 ảnh, **số PN khác** — không được hỏi căn đó | — | 0/4 bị hỏi | 0 |

**Không giữ được "26/26" như đề bài:** 4 trong 26 cặp chung ≥ 2 ảnh có số PN khác (L249↔L229 3PN/1PN; L259↔L191
3PN/1PN; L259↔L220 3PN/1PN; L270↔L214 1PN/2PN). Ba cặp đầu danh sách là đúng ba cặp kiểm tay đã gắn nhãn "cùng toà
khác căn" (G1); cặp thứ tư cùng toà Phạm Vấn với hai cặp kia. Luật Khanh chọn cố ý bỏ chúng, nên cổng tách thành
22/22 + 0/4. Cái giá: một căn đăng lại mà môi giới sửa số PN (hoặc parser đọc sai PN) sẽ không bị hỏi trùng — trên
fixture không có cặp cùng căn nào như vậy (G2 vẫn 13/13); chưa ai đo trên dữ liệu khác.

## 5. Test

`test_dupfix2_rule.py`: L5 từng ca (1 và 3 ảnh chung, PN 1 vs 3), đối chứng (cùng PN; một bên chưa biết PN), chọn đúng
căn trong toà, và cổng số G1/G2/G3/G3b (dùng lại fixture module `answers` của `test_dupfix_gate.py`).
`test_dupfix2_recheck.py`: hai chiều cho từng đường ghi — bot = web (sửa PN → đóng; sửa giá vẫn chung ảnh → giữ), nháp
(đổi đường → đóng; giá trong 10% → giữ), tin cũ đổi (PN → đóng; nội thất → giữ), ảnh muộn (xa → đóng; gần → giữ),
DUPUPDATE gộp ảnh (xa → đóng; gần → giữ), câu đã đóng: web không làm được, nút bot cũ không gộp và không nói "đã trả lời".

## 6. Số đỏ/xanh trên nhánh hiện tại

Chạy 12/11 trên cây dupfix (HEAD 421fc70 + thay đổi chưa commit của Sonnet cho DUPFIX), `LISTING_AI=0`:
**13 đỏ / 13 xanh** trên 26 test, 110 giây. Mọi đỏ là AssertionError ở dòng kiểm hành vi.

- `test_dupfix2_rule.py` 4 đỏ / 7 xanh. Đỏ: L5 (1 và 3 ảnh chung), G1 = 3 (L249↔L229, L259↔L191, L270↔L214, đúng 3
  cặp cùng toà), G3b = 3 cặp PN khác vẫn bị hỏi. Xanh: đối chứng, kiểm fixture (4 + 22), G2 13/13, G3 22/22, và ca
  "chọn đúng căn trong toà" (đang xanh vì căn mới nhất được trả về trước — ca này là đối chứng sau khi có L5).
- `test_dupfix2_recheck.py` 9 đỏ / 6 xanh.
  Đỏ: sửa PN qua web và qua bot không đóng câu hỏi; nháp đổi đường (2); tin cũ đổi PN; ảnh muộn xa; DUPUPDATE gộp
  ảnh xa; web vẫn làm được trên câu "đã đóng" (vì chưa đóng — sau 12/11 đỏ ở dòng điều kiện tiên quyết); nút bot cũ
  (đỏ ở điều kiện tiên quyết: câu chưa đóng). Xanh: các đối chứng "vẫn khớp thì giữ" (sửa giá qua web và bot, nháp
  giá trong 10%, sửa nội thất tin cũ, ảnh muộn gần, DUPUPDATE ảnh gần).
- Trên main 597c8a8 (không có thay đổi của Sonnet) chưa chạy; dự kiến đỏ thêm ở các ca phụ thuộc L1/L2.
