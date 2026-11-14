# B3 — nút "Xóa ghi chú" sau buổi xem (đặc tả vòng 0, Opus, 12/11/2026)

Gốc: main `acb26e46`. Nhánh `b3`. Test chấp nhận: `tests/acceptance/b3/`.
Luật R21: người code KHÔNG sửa, đổi tên, skip hay xfail gì trong `tests/acceptance/b3/`. Thấy test sai thì dừng và báo.

## 0. Hiện trạng (đã đọc code, không đoán)

- Ghi chú lưu ở cột `renter_debrief.note`, mỗi dòng = một căn của một buổi xem (`viewing_id, listing_id`).
- Mọi lần lưu đi qua `renter_debrief.record(...)` (bot = web). Câu UPSERT dùng
  `note=COALESCE(excluded.note, renter_debrief.note)`; `_clean_note("")`/`"   "` trả `None`, nên ô trống,
  thiếu trường `note`, hay bấm lại đánh giá đều GIỮ ghi chú cũ (RUIFIX9 mục 3, test `ruifix9/test_rf9_3_*`).
  Hệ quả: khách không có cách nào xoá ghi chú đã lưu.
- Bot: nút `rb:dm:<đuôi yêu cầu>:<mã căn>` (`feat_renter._debrief_optional`, `_followup_action`) hỏi
  `debrief_note_ask`; tin nhắn kế tiếp trong 10 phút lưu bằng `_save_debrief_note` → `record`. Trạng thái chờ ghi chú
  ở `context.user_data["debrief_note"]` + bảng `renter_note_wait` (K22FIX, sống qua restart). Mọi nút `rb:` khác
  `dm`/`dt` cùng căn/`nq` gọi `_end_note_wait` → xoá trạng thái chờ (cả trong DB).
- Bot hiện KHÔNG cho khách thấy ghi chú đã lưu ở đâu cả.
- Web: `GET/POST /api/renter/debrief/{request}` (`webapp/api_renter.get_debrief/post_debrief`). Trang
  `pages-debrief.js`: ô `[data-note]` chỉ có ở bước chi tiết của căn ĐANG trả lời; căn đã trả lời không mở lại được;
  màn tóm tắt (`paintSummary`, khi `data.done`) không hiện ghi chú. Tức là trên web hiện nay ghi chú đã lưu
  cũng không xem được ở đâu.
- Môi giới không bao giờ thấy ghi chú (`summary_lines` "note-free", `_broker_summary` không đọc `note`). Xoá ghi chú
  không cần báo môi giới.
- Không có bảng nhật ký nào cho debrief; chỉ có `created_at`/`updated_at`.

## 1. Quyết định (Khanh 12/11)

Nút "Xóa ghi chú" RIÊNG, là NÚT PHỤ. Ô để trống vẫn giữ ghi chú cũ như hiện tại (không đổi COALESCE).

## 2. Hàm dùng chung (một luật, bot = web)

`renter_debrief.clear_note(tg_id, request_id, home_key, now=None, path=None) -> (body, status)`

1. `renter.migrate(path)`; `now` như `record`.
2. Không phải chủ yêu cầu (`_owned`) → `({"error": "not_found"}, 404)`. Không giải được `home_key`
   (`_resolve_home`) → 404. Quyền chỉ kiểm ở máy chủ.
3. Có dòng `renter_debrief` của căn và `note IS NOT NULL` → `UPDATE ... SET note=NULL, updated_at=now`
   (chỉ cột `note` và `updated_at`; verdict/tags/reason/created_at giữ nguyên; không đóng/mở buổi xem; không gửi gì
   cho môi giới). `cleared=True`.
4. Không có dòng, hoặc ghi chú đã NULL → không đổi gì, `cleared=False`, vẫn 200 (bấm lại không lỗi).
5. Trả `({"ok": True, "cleared": cleared, **page(...)}, 200)` — cùng dạng thân `record`.
6. Nhật ký: tối thiểu là `updated_at`. Không thêm bảng (Khanh muốn hơn thì hỏi, xem mục 8).

Bot và web PHẢI gọi qua thuộc tính mô-đun `renter_debrief.clear_note(...)` (không `from renter_debrief import
clear_note`), để test đếm được cả hai đường cùng đi qua một hàm.

`record` KHÔNG đổi: `None`, `""`, khoảng trắng vẫn giữ ghi chú cũ; sau khi đã xoá thì vẫn NULL (không "sống lại").

## 3. Bot (feat_renter)

Điểm vào (2 chạm từ thẻ hỏi sau xem): `[Gõ thêm ghi chú]` (rb:dm) → `[Xóa ghi chú]`.

- `rb:dm` (giữ nguyên hành vi chờ ghi chú): nếu căn ĐÃ có ghi chú, tin hỏi thêm một dòng
  `debrief_note_current` (hiện ghi chú đang lưu) và một nút `debrief_note_clear` với
  `callback_data = rb:dd:<đuôi>:<mã căn>`. Chưa có ghi chú → không có nút đó (tin như hôm nay).
- `rb:dd` = hỏi lại (không xoá gì). Trả lời một tin `debrief_note_clear_ask` với hai nút:
  `debrief_note_clear_yes` → `rb:dy:<đuôi>:<mã căn>`, `debrief_note_clear_no` → `rb:dk:<đuôi>:<mã căn>`.
  Vì `dd` không phải `dm`/`dt`, `_end_note_wait` xoá trạng thái chờ ghi chú (cả DB) — giữ vậy: khách đã chọn xoá
  thì tin gõ sau đó KHÔNG được lưu làm ghi chú.
- `rb:dy` → `renter_debrief.clear_note(...)`; 200 → `query.answer()` rồi sửa tin xác nhận thành
  `debrief_note_cleared` (bỏ nút). 404 → `_stale`. Bấm lại khi đã xoá (cleared=False) → vẫn trả lời bình thường
  (cùng câu `debrief_note_cleared`), không ngoại lệ.
- `rb:dk` → không gọi gì ghi DB; sửa tin thành `debrief_note_kept` (bỏ nút).
- Cả ba nhánh `dd/dy/dk` đi qua cùng cửa kiểm chủ như `dm` (`_owned(request, uid)`), sai chủ → `_stale`.
- Không lưu trạng thái gì cho bước xác nhận: mọi thứ nằm trong `callback_data`, nên restart giữa `dd` và `dy`
  vẫn xoá đúng.
- Độ dài callback như `rb:dm` (cùng đuôi, cùng mã căn) — dưới 64 byte.

## 4. Web (mini app)

API: `POST /api/renter/debrief/{request}/clear-note`, thân `{"home": "<mã căn>"}`, role renter.
`webapp/api_renter.post_debrief_clear_note(tg_id, request_id, body, now=None)`: thân không phải dict → 400
`bad_field`; còn lại trả nguyên `renter_debrief.clear_note(...)`. `api2.js`: `clearRenterDebriefNote(id, body)`
(trang không tự `fetch`).

Giao diện (`pages-debrief.js`), mặc định cần Khanh xác nhận (mục 8, câu 1):
- Màn tóm tắt (`paintSummary`): dòng của căn có `home.note` hiện thêm ghi chú đó (chữ thường, khối riêng trong dòng,
  `debrief_note_current`) và một nút phụ dạng chữ/chip `[data-note-clear="<mã căn>"]` nhãn `debrief_note_clear`.
  Căn không có ghi chú: không có nút. Nút KHÔNG nằm trong thanh nút đáy; nút đáy giữ nguyên (Xem thêm / Kết thúc).
- Bước chi tiết (`paintDetail`) của căn đang có `active.home.note` cũng có cùng nút phụ dưới ô `[data-note]`.
- Chạm nút → `PF.confirm(t('debrief_note_clear_ask'), cb)` (Telegram `showConfirm`). Huỷ → không gọi API.
  Đồng ý → `API.clearRenterDebriefNote` → `data = result`, vẽ lại; nút biến mất; `UI.toast(t('debrief_note_cleared'))`;
  rung `notificationOccurred` qua lớp rung chung. Lỗi 401 → màn hết phiên như `failSave`; lỗi khác → màn lỗi lưu.
- Không mã hex ngoài `tokens.css`; style trong `debrief.css` bằng token (nút phụ dùng màu destructive của palette
  cho chữ, không nền đặc).

## 5. Câu chữ — khoá mới (Sonnet viết đủ 5 ngôn ngữ vi/en/ko/zh/ru)

Thêm vào `renter_text` theo kiểu RUIFIX8 (khối `_B3_KINDS`, cộng vào `DEBRIEF_KINDS` và `KINDS`, bản vi qua
`_renter_vi`, append-only):

| khoá | nghĩa vi | nghĩa en |
|---|---|---|
| `debrief_note_current` | Ghi chú hiện tại: {note} | Your current note: {note} |
| `debrief_note_clear` | Xóa ghi chú | Delete note |
| `debrief_note_clear_ask` | Xóa ghi chú của căn này? Không khôi phục được. | Delete your note for this home? This cannot be undone. |
| `debrief_note_clear_yes` | Xóa | Delete |
| `debrief_note_clear_no` | Giữ lại | Keep |
| `debrief_note_cleared` | Đã xóa ghi chú. | Note deleted. |
| `debrief_note_kept` | Đã giữ ghi chú. | Note kept. |

`{note}` là slot (đã được `renter_text.get` escape HTML).

## 6. Ca biên

| ca | hành vi |
|---|---|
| đang chờ ghi chú (đã bấm dm) rồi bấm Xóa | trạng thái chờ hết (bộ nhớ + DB); tin gõ sau đó không thành ghi chú |
| xoá xong rồi bấm dm, gõ ghi chú mới | lưu như thường |
| ô trống / thiếu note / bấm lại đánh giá | giữ ghi chú (không đổi) |
| sau khi xoá, `record(note=None/""/" ")` | vẫn NULL |
| bấm Xóa lần hai (đã NULL) | 200 / không lỗi, DB không đổi |
| căn chưa có dòng trả lời | 200, `cleared=False` |
| khách khác bấm nút / gọi API với yêu cầu này | bot `_stale`, web 404, ghi chú còn nguyên |
| restart giữa hỏi lại và đồng ý | đồng ý vẫn xoá (không có trạng thái ngoài callback) |
| hết hạn (tin cũ, buổi xem đã đóng) | vẫn xoá được: ghi chú là của khách; `clear_note` không kiểm `renter_debrief_closed` (giống `record`) |
| hai căn cùng buổi | chỉ căn được chọn bị xoá |

## 7. Cổng kiểm khi nộp

- `pytest tests/acceptance/b3` xanh; `tests/acceptance/ruifix9 ruifix8 ruifix10 ruifix11 ruifix12 k22fix s9 s9one s9b
  renterui6` không đỏ thêm.
- Grep `#[0-9a-fA-F]{3,6}` trong `pages-debrief.js`/`debrief.css`: không có; `fetch(` không có trong trang.
- Ảnh 390px màn tóm tắt có ghi chú, sáng + tối; thử trên Telegram thật (showConfirm).

## 8. Còn phải hỏi Khanh

1. Chỗ đặt nút trên web: mặc định ở màn tóm tắt + bước chi tiết (mục 4), vì hiện web không có màn nào hiện ghi chú
   đã lưu. Cách khác: chỉ làm ở bot (lệch luật bot = web).
2. Bot hiện ghi chú đang lưu trong tin hỏi ghi chú (`debrief_note_current`) — đây là lần đầu bot cho khách thấy lại
   ghi chú; mặc định: có.
3. Nhật ký xoá: mặc định chỉ `updated_at`, không thêm bảng.
