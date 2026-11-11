# RUIFIX9 — hai chỗ hở còn lại của RUIFIX8 (Opus vòng 0, 11/11/2026)

Chủ dự án vắng: các mặc định dưới đây do Opus chọn theo code thật, ghi "Mặc định (Opus)", có thể đổi sau.
Test chấp nhận: `tests/acceptance/ruifix9/` (R21: người code không sửa test). Luật chung: G10 (kiểm ý, không kiểm
nguyên câu), bot = web (luật nằm trong hàm dùng chung), codex_rules R1–R26. Gốc: `_spec_ruifix8.md` mục 5 và 6.

## 1. Một yêu cầu cũ đọc lỗi không được làm hỏng `renter.migrate()`

**Hiện trạng (đã đọc):**
- `db/renter.py:297` — `migrate()` gọi `_backfill_soft_wants(conn)` rồi mới `conn.commit()` (dòng 298).
- `db/renter.py:308-347` — vòng lặp mỗi yêu cầu: dòng 323 ghi dấu `renter_wants_backfilled` trước, rồi đọc
  `parsed_fields` (chỉ bắt `ValueError` của `json.loads`, dòng 328-329), có thể gọi
  `client_request.parse_client_request(original_text)` (dòng 334-335), rồi `list(fields.get("want_amenities"))`
  (dòng 337-338). Một lỗi ở bất kỳ bước nào thoát ra khỏi `migrate()`: không commit, mọi màn khách gọi
  `migrate()` (ví dụ `renter_debrief.record/answer`, `renter.save_draft` qua `_ensure`) đều hỏng, và lần sau thử lại
  y như cũ.
- Lỗi thật đo được trên dữ liệu: `parsed_fields = {"want_amenities": 5}` → `TypeError: 'int' object is not iterable`
  (test 1c). Bộ đọc văn bản ném `ValueError` → `migrate()` ném ra (test 1a, 1b).

**Mặc định (Opus):**
- Với **một** yêu cầu mà việc đọc/điền ném `ValueError` hoặc `TypeError`: bỏ qua yêu cầu đó, **vẫn giữ dấu đã xử lý**
  (không đọc lại ở lần `migrate()` sau), ghi `logger.warning` có mã yêu cầu (logger của module, ví dụ
  `logging.getLogger(__name__)`). Các yêu cầu khác trong cùng lượt vẫn được điền, `migrate()` commit bình thường.
- Chỉ hai loại đó. Không bắt `Exception` chung: `sqlite3.OperationalError` (khoá DB, thiếu bảng), `KeyError`... vẫn
  nổi lên như hôm nay — đó là lỗi hệ thống/lỗi code, giấu đi là sai.
- Lý do giữ dấu: yêu cầu cũ đọc lỗi thì đọc lại vẫn lỗi; thử lại mỗi màn chỉ tốn thời gian và rải log.

**Test:** `test_rf9_1_backfill_bad_row.py` — 1a (ValueError, yêu cầu khác vẫn điền, có dấu, có log),
1b (đọc đúng một lần qua ba lần migrate), 1c (TypeError từ dữ liệu thật), canh 1d (OperationalError vẫn nổi),
canh 1e (KeyError vẫn nổi), canh 1f (yêu cầu tốt vẫn điền).

## 2. Chờ ghi chú 10 phút trong bot khách chỉ nhận tin thật sự là ghi chú

**Cơ chế đang có (đã đọc):**
- Bot khách là ứng dụng riêng (`feat_renter.build_application`, `feat_renter.py:848-858`): một
  `MessageHandler(TEXT & ~COMMAND) → on_text`; lệnh `/start`, `/my`, `/cancel` là `CommandHandler` riêng; nút là
  `CallbackQueryHandler(on_callback, ^rb:)`.
- Trạng thái chờ duy nhất trong bộ nhớ là `context.user_data["debrief_note"] = {rid, home, until}`, đặt khi bấm
  nút `rb:dm:<rid>:<home>` (`feat_renter.py:663-669`, hạn `now + 600` giây).
- `on_text` (`feat_renter.py:523-535`): **lấy ra (pop)** trạng thái chờ ở mọi tin chữ; còn hạn thì lưu cả tin làm
  ghi chú qua `_save_debrief_note` (`feat_renter.py:508-520` → `renter_debrief.record`); lưu không được hoặc hết
  hạn thì đi đường cũ `_consume_text` (bản nháp yêu cầu, chặn lạc đề, bỏ SĐT).
- Trạng thái chờ khác của bot khách là **bản nháp yêu cầu** trong DB (`renter_drafts`, cột `step`), đọc trong
  `_consume_text` (`feat_renter.py:363-443`). Bản nháp chỉ đổi bước qua tin chữ (đã dùng hết chờ ghi chú), qua nút
  `rb:` hoặc `/start` — nên luật "nút khác / lệnh khác kết thúc chờ" dưới đây cũng phủ va chạm với bản nháp.
- Bot khách **không đọc `reply_to_message`** ở đâu cả (grep `feat_renter.py`: 0 chỗ). `/cancel` đã xoá chờ
  (`feat_renter.py:504`); `/start` (`:446`), `/my` (`:466`) và các nút khác không xoá.
- Ghi chú lưu nguyên văn, **không bỏ SĐT** — cả đường bot (`feat_renter.py:516`) lẫn web (`webapp/api_renter.py:191`
  → `renter_debrief.record`, `renter_debrief.py:331-356` chỉ kiểm độ dài). Trái SEC2 R3 (SĐT gõ tay không vào kho).
- Câu hỏi "chọn bản nháp / chọn khách khác" thuộc **bot môi giới**, không có trong bot khách; nên đề bài nói "đang trả
  lời câu hỏi khác" ở bot khách nghĩa là: trả lời (reply) một tin khác, bấm nút khác, hoặc gõ lệnh khác.

**Mặc định (Opus) — nguyên tắc: câu hỏi mới nhất của bot thắng; chờ ghi chú dùng cho đúng một tin:**
1. Tin chữ đầu tiên sau khi bấm nút, trong 10 phút, **không trả lời tin nào** hoặc **trả lời chính tin bot hỏi ghi
   chú** → là ghi chú (như nay). Cần nhớ mã tin bot hỏi ghi chú trong trạng thái chờ.
2. Tin chữ **trả lời (reply) một tin khác** → **không** là ghi chú, đi đường cũ `_consume_text`, và chờ ghi chú
   **bị xoá** (không giữ). Lý do: khách đã chuyển sang việc khác; giữ chờ thì một tin sau đó vài phút lại bị bắt
   nhầm — đúng lỗi đang sửa. Muốn ghi chú thì bấm nút lại (1 chạm).
3. Sau khi bấm nút ghi chú, khách bấm **nút khác của bot** (Căn kế tiếp `dn`, Xong `dx`, chấm lại, nút yêu cầu...) hoặc
   gõ **`/start`, `/my`, `/cancel`** → chờ ghi chú **bị xoá**. Hai ngoại lệ **giữ** chờ: bấm **nhãn (`dt`) của
   chính căn đó** (chỉ bổ sung câu trả lời, bot không hỏi gì mới) và **bấm lại nút ghi chú** (`dm`, thay bằng chờ mới).
4. Hết 10 phút → không là ghi chú, đi đường cũ (như nay). Tin thứ hai không bao giờ là ghi chú (như nay).
5. **SĐT gõ tay bị bỏ khỏi ghi chú** bằng `offtopic.strip_phones` (cùng bộ lọc bot đang dùng), đặt **trong hàm dùng
   chung `renter_debrief.record`** để web cũng theo (bot = web, R24). Ghi chú chỉ có SĐT (rỗng sau khi bỏ) → không là
   ghi chú, đi đường cũ (đường cũ đã báo "đừng gõ số điện thoại" một lần mỗi ngày).
- Luật chọn "tin này có phải ghi chú không" đặt trong hàm thuần (không import telegram), `on_text` chỉ gọi (R24).

**Test:** `test_rf9_2_note_wait.py` — canh: tin thường là ghi chú, reply đúng tin hỏi là ghi chú, 11 phút không là,
9 phút vẫn là, chỉ một tin, `/cancel` xoá, bấm lại nút ghi chú giữ (2f), bấm nhãn cùng căn giữ (2j); đỏ: 2a reply tin
khác không là ghi chú + có trả lời đường cũ, 2b reply tin khác xoá chờ, 2c nút Căn kế tiếp/Xong xoá chờ, 2d `/my`
xoá, 2e `/start` xoá, 2g SĐT bị bỏ khỏi ghi chú, 2h ghi chú chỉ có SĐT không lưu, 2i `renter_debrief.record` bỏ SĐT
(đường web).

## 3. Chấm lại một căn không được xoá ghi chú đã có (Khanh duyệt bằng popup 11/11)

**Hiện trạng (đã đọc, đo bằng test):**
- `renter_debrief.py:351-356` (main d14baa5): upsert ghi `note=excluded.note`, nên mọi lần ghi không kèm ghi chú
  đều xoá ghi chú cũ.
- Bot: bấm lại nút chấm `rb:dv` gọi `record(uid, rid, home, verdict, now=...)` không có note (`feat_renter.py:693`),
  nên ghi chú về NULL (test 3a).
- Web: `pages-debrief.js:78` tạo bản nháp mới với `note: ''` mỗi lần chấm; `webapp/api_renter.py:191` chuyển nguyên
  `body.get("note")`. Ô ghi chú để trống thì ghi chú về `''`, thiếu trường thì về NULL (test 3b, 3c).

**Mặc định (Opus, theo hướng Khanh duyệt):** sửa trong hàm chung `renter_debrief.record` để bot và web cùng theo:
- `note` là `None`, rỗng hoặc chỉ có khoảng trắng → **giữ ghi chú đã lưu**; chấm, nhãn, lý do vẫn ghi mới.
- `note` có chữ → thay ghi chú cũ (như nay). Luật bỏ SĐT ở mục 2 vẫn áp cho ghi chú mới.
- Hệ quả: chưa có cách xoá hẳn ghi chú. Hiện không màn nào cần việc này; nếu cần sau thì thêm hành động riêng.

**Test:** `test_rf9_3_rerate_keeps_note.py`
- Đỏ: 3a chấm lại trong bot, 3b web gửi ô ghi chú rỗng, 3c web thiếu trường note, 3d hàm chung với None/""/"   ".
- Canh: ghi chú mới từ web vẫn thay, ghi chú mới từ bot vẫn thay.

## Ngoài phạm vi (ghi lại, chưa sửa)
- Khách gõ một yêu cầu thuê mới trong lúc chờ ghi chú vẫn thành ghi chú (không phân biệt được bằng cơ chế; cần AI).
