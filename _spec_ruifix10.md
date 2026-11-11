# RUIFIX10 — bốn chỗ còn lại sau cổng RUIFIX9 (Opus vòng 0, 11/11/2026)

Chủ dự án vắng ở mục 1–3: mặc định do Opus chọn theo code thật, ghi "Mặc định (Opus)". Mục 4 và "chưa có cách xoá
ghi chú" do Khanh duyệt qua popup 11/11.
Test chấp nhận: `tests/acceptance/ruifix10/` (R21: người code không sửa/bỏ/xfail test). Luật chung: G10 (kiểm ý,
không kiểm nguyên câu), bot = web (luật nằm trong hàm dùng chung), codex_rules R1–R26. Gốc: `_spec_ruifix9.md`.
Lệnh chạy: `$env:TEMP=$env:TMP="C:\tmp\rf10r0"; $env:BOT_DB_PATH="C:\tmp\rf10r0\b.db"; python -m pytest
tests/acceptance/ruifix10 tests/acceptance/ruifix9 -q -p no:cacheprovider` — ruifix9 phải còn 28/28.

## 1. Giá trị sai kiểu trong `parsed_fields` không được làm hỏng `renter.migrate()`

**Hiện trạng (đã đọc):**
- `db/renter.py:892-915` `_fill_soft_wants` ghi thẳng `fields.get("want_lease_type")`, `fields.get("lease_months")`
  và `move_in` (= `move_in` hoặc `move_in_date`) vào `UPDATE clients`. Nếu một giá trị là list/dict, sqlite từ chối:
  `sqlite3.ProgrammingError: Error binding parameter N: type 'list' is not supported` (đã chạy, Python 3.11.4).
- `db/renter.py:330-333` chỉ bắt `(ValueError, TypeError)` → lỗi này thoát khỏi `migrate()`, không commit, mọi màn
  khách gọi `migrate()` đều hỏng và lần sau thử lại y như cũ. (Dấu `renter_wants_backfilled` ghi ở dòng 327 cũng mất
  vì không commit.)

**Số đo dữ liệu thật** (bản sao `D:\TrueNest\TrueNestAssistant\broker_bot.db` → `C:\tmp\rf10db\b.db`, mở chỉ đọc,
11/11): 12 yêu cầu (11 closed, 1 proposed); 1 yêu cầu thuộc tập backfill quét (open/proposed/chosen); **0** yêu cầu
có `lease_months` / `want_lease_type` / `move_in` / `move_in_date` dạng list/dict; thực ra 0 yêu cầu có các khoá đó
trong `parsed_fields`; 0 JSON hỏng, 0 JSON không phải object; bảng dấu có 1 dòng. Đây là DB thử, không phải
production (không đụng `D:\TrueNest\TrueNestProd`). Lỗi là ca biên phòng thủ, chưa gặp trên dữ liệu đo được.

**Mặc định (Opus):**
- Trước khi ghi, kiểm kiểu các trường được ghi thẳng: `lease_months` phải là số nguyên (bool không tính) hoặc rỗng;
  `want_lease_type`, `move_in`, `move_in_date` phải là chuỗi hoặc rỗng. Sai kiểu (list, dict, hay kiểu khác sqlite
  không lưu được) → **bỏ qua cả yêu cầu đó** như ca đọc lỗi của RUIFIX9: không ghi gì vào dòng `clients` của nó, vẫn
  giữ dấu đã xử lý, một `logger.warning` có mã yêu cầu. Các yêu cầu khác trong cùng lượt vẫn được điền.
- Lý do chọn bỏ cả yêu cầu thay vì bỏ riêng trường sai: cùng một đường với RUIFIX9 (một nhánh, một kiểu log); số đo
  thật = 0 dòng nên không mất dữ liệu nào; bỏ từng trường cần một bảng kiểu phải theo kịp schema, thêm chỗ sai.
- Cách sửa là **kiểm giá trị trước khi ghi**, không bắt lỗi sqlite: cấm `except Exception`, `except sqlite3.Error /
  DatabaseError / ProgrammingError / InterfaceError` trong `_backfill_soft_wants` / `_fill_soft_wants`. Một
  `ProgrammingError` không do giá trị (ví dụ kết nối đã đóng) vẫn phải nổi lên.
- Số thực / chuỗi số trong `lease_months` (sqlite lưu được): ngoài phạm vi, không đổi hành vi hôm nay.

**Test:** `test_rf10_1_backfill_bad_types.py` — 1a (6 dạng list/dict trên 4 trường: migrate không hỏng, yêu cầu tốt
vẫn điền, có dấu, có log, dòng `clients` của yêu cầu lỗi giữ nguyên rỗng), 1b (lần migrate sau không đọc/không log
lại), canh: giá trị thường vẫn ghi, ProgrammingError không do giá trị vẫn nổi, không có bắt lỗi rộng.

## 2. Ghi chú của khách giữ xuống dòng

**Hiện trạng:** `renter_debrief.py:351` `" ".join(offtopic.strip_phones(note)[0].split()) or None` gộp mọi khoảng
trắng kể cả xuống dòng. Bot (`feat_renter.py:518-520`, `raw.strip()[:500]`) và web (`webapp/api_renter.py:191`) đều
qua hàm này, nên cả hai mất xuống dòng.

**Mặc định (Opus), trong `renter_debrief.record` (bot = web):**
- Sau khi bỏ SĐT: `\r\n` / `\r` coi là xuống dòng; mỗi dòng gộp khoảng trắng thành một dấu cách và cắt hai đầu; bỏ
  dòng trống ở đầu và cuối; một chuỗi nhiều dòng trống ở giữa còn đúng một dòng trống.
- Ghi chú chỉ có khoảng trắng / xuống dòng vẫn = None → giữ ghi chú cũ (RUIFIX9 mục 3). Giới hạn 500 ký tự kiểm như
  hôm nay (trước khi chuẩn hoá). SĐT trên dòng riêng bị bỏ, các dòng chữ còn lại vẫn là dòng riêng.

**Nơi hiển thị (đọc code, không bắt buộc sửa):**
- Môi giới **không** thấy ghi chú: câu `debrief_hint_autoclose` (`renter_text.py:1974`, "Your note is not sent to the
  broker"); bản tóm tắt dùng chung bot/web không có ghi chú (`renter_debrief.py:89`).
- Web khách, màn Lịch sử: `renter_hub.py:133` trả `note` → `webapp/static/v2/pages-me.js:213-214` vẽ trong `<small>`,
  `webapp/static/v2/me.css:22` đặt `text-wrap:nowrap; text-overflow:ellipsis` → **hiện một dòng, xuống dòng bị gộp
  thành dấu cách** khi trình duyệt vẽ. Là dòng xem nhanh nên chấp nhận được; ghi ra để biết.
- Web khách, màn hỏi sau xem: `pages-debrief.js:97-98` là `<textarea>` (giữ xuống dòng), nhưng nháp bắt đầu với
  `note: ''` (dòng 78), không nạp ghi chú đã lưu — ngoài phạm vi.
- Bot không hiện lại ghi chú (chỉ báo "Đã ghi chú").

**Test:** `test_rf10_2_note_lines.py` — 2a (hàm chung, mọi luật chuẩn hoá), 2b bot, 2c web, 2d SĐT trên dòng riêng;
canh: ghi chú một dòng không đổi, chỉ khoảng trắng giữ ghi chú cũ, quá 500 vẫn bị từ chối.
**Test RUIFIX9 không phải đổi** (ghi chú trong đó đều một dòng); chạy chung thấy 28/28 xanh.

## 3. JSON hỏng trong `parsed_fields` không còn im lặng

**Hiện trạng:** `db/renter.py:893-898` — `json.loads` lỗi hoặc kết quả không phải object → `return`, không log.
**Mặc định (Opus):** cả hai ca (JSON hỏng; JSON hợp lệ nhưng không phải object như list/chuỗi) → một
`logger.warning` có mã yêu cầu, vẫn đánh dấu, không điền gì (không đọc lại văn bản gốc), các yêu cầu khác vẫn điền.
Không log với yêu cầu tốt.
**Test:** `test_rf10_1_backfill_bad_types.py` — 3a (4 dạng), canh 3 (yêu cầu tốt không có cảnh báo).

## 4. Đang chờ ghi chú mà khách gõ một yêu cầu thuê mới (Khanh duyệt popup 11/11)

**Hiện trạng:** `feat_renter.py:527-541` `on_text`: nếu `renter_debrief.note_is_meant(...)` thì tin được lưu thẳng làm
ghi chú (`_save_debrief_note`, dòng 510-523), kể cả khi tin là một yêu cầu thuê mới.

**Luật (một hàm chung, không AI, không bộ đọc mới):**
- `renter_debrief.looks_like_new_request(text, now) -> bool`: đọc bằng đúng bộ đọc của luồng yêu cầu,
  `renter_rules.read_request(text, now)["parsed"]` (cũng là bộ `_consume_text` dùng ở `feat_renter.py:382` và 415 khi
  không có AI); True khi có **giá** (`max_price` hoặc `min_price` khác None) **VÀ** (**khu**: `district` / `areas`
  **hoặc** **số phòng**: `bedrooms` khác None — studio = 0 vẫn tính — / `accepted_bedrooms`). Văn bản rỗng → False.
- Ví dụ đã đo bằng bộ đọc: "giá hơi cao so với 12tr" → chỉ giá → False (lưu thẳng); "Cần căn 2 phòng ngủ Sơn Trà
  dưới 15tr" → True; "studio Hải Châu 8tr" → True; "khu Sơn Trà yên tĩnh" / "căn này 2 phòng ngủ rộng" → False.
- Không gọi `demand_ai` để quyết định. Không sửa `_consume_text` / `demand_ai` (phiên SEC4 đang sửa), chỉ gọi.

**Hành vi bot (`feat_renter`):**
- Trong lúc chờ ghi chú, tin là ghi chú (`note_is_meant`) mà `looks_like_new_request` → **không lưu**, trả lời câu
  `debrief_note_or_request_ask` với 2 nút `debrief_note_or_request_save` ("Lưu làm ghi chú") và
  `debrief_note_or_request_new` ("Tạo yêu cầu mới"). Văn bản chờ giữ trong `context.user_data` (không lưu DB), kèm
  yêu cầu/căn của lần chờ.
- "Lưu làm ghi chú" → lưu đúng văn bản đó qua `_save_debrief_note` / `renter_debrief.record` như cũ (bỏ SĐT, giữ
  xuống dòng theo mục 2), báo "Đã ghi chú".
- "Tạo yêu cầu mới" → gọi `_consume_text(update, văn bản đó, draft)` y như khi khách gõ tin ấy ngoài lúc chờ; không
  lưu ghi chú. Kết quả phải giống hệt gõ thường (khách đang có yêu cầu mở thì nhận câu `open_need_first` như hôm nay).
- Sau khi bấm một trong hai nút, văn bản chờ bị xoá. Dữ liệu callback do người code chọn (tiền tố `rb:`).
- Câu chữ: 3 kind mới trong `renter_text.py` (chỉ thêm dòng, thêm vào KINDS), đủ en / vi / ru / zh / ko; en làm chuẩn.
  Gợi ý vi: hỏi "Tin này giống một yêu cầu thuê mới. [[you]] muốn lưu làm ghi chú hay tạo yêu cầu mới?";
  nút "Lưu làm ghi chú" / "Tạo yêu cầu mới".

**Test:** `test_rf10_4_note_or_request.py` — 4a bảng luật của hàm chung + hàm theo đúng `renter_rules.read_request`,
4b hỏi trước khi lưu, 4c nút lưu, 4d nút tạo yêu cầu = gõ thường, 4e không gọi AI, 4f câu chữ 5 ngôn ngữ; canh: ghi
chú có số tiền nhưng không khu/phòng và ghi chú thường vẫn lưu thẳng.

## Ngoài phạm vi
- **Cách xoá ghi chú: CHƯA làm** (Khanh quyết 11/11).
- Màn Lịch sử vẽ ghi chú một dòng (mục 2); màn hỏi sau xem không nạp ghi chú đã lưu.
- `lease_months` số thực / chuỗi số; `want_amenities` là chuỗi (bị `list()` tách thành ký tự) — không hỏng migrate,
  để lượt khác nếu đo thấy trên dữ liệu thật.
- Hết hạn của câu hỏi "lưu / tạo yêu cầu" (hiện theo `user_data`, mất khi bot khởi động lại).

## Đỏ / xanh trên main e212bff (vòng 0)
32 đỏ / 37 xanh (gồm ruifix9 28/28). Đỏ đúng lý do: 1a×6 + 1b ProgrammingError thoát `migrate()`; 3a×4 không có
cảnh báo; 2a–2d ghi chú bị gộp một dòng; 4a×12 chưa có `looks_like_new_request`; 4b tin yêu cầu bị lưu thẳng làm ghi
chú; 4c/4d/4e/4f chưa có câu chữ 3 kind mới (KeyError từ `renter_text.get`) — 4e đỏ vì thiếu câu hỏi, phần "không gọi
AI" hôm nay đúng sẵn.
