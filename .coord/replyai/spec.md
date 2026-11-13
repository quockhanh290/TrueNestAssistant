# REPLYAI — đặc tả (04/11/2026)

AI hiểu câu trả lời ngắn của môi giới vào thẻ tóm tắt ("giá 8tr", "2wc", "đã cho thuê"...), chỉ khi luật không chắc.
Test chấp nhận: `.coord/replyai/acceptance/test_replyai_accept.py` → chép vào `tests/acceptance/replyai/` của cây code.
Quyết định chủ dự án 04/11 (1–7) là ràng buộc, không đổi. Chỗ ghi **[chờ Khanh duyệt]** là đề xuất.

**Điều kiện bắt đầu:** lượt TRIALFIX phải được commit trước. Cuộc hẹn trích tin, nút Đổi/Giữ, `card_reply_log`,
`explicit_correction` đều là việc của TRIALFIX, hiện chưa commit trong `D:/TrueNest/TrueNestTRF`. Số dòng bên dưới
lấy từ cây đó ngày 04/11.

## 1. Đường code hiện tại (đã đọc)

| Chỗ | tệp:dòng | Hiện làm gì |
|---|---|---|
| Cửa 1: vuốt-trả lời thẻ | `bot.py:713-727` → `feat_intake.py:246` `handle_summary_card_supplement` | tìm thẻ theo `summary_card_listing_links`, gọi `db.apply_listing_supplement`, ghi `reply_log`, gửi kết quả |
| Cửa 2: gõ thường khi thẻ đang mở | `feat_intake.py:2763` `_handle_confirm_correction` (chọn hướng bằng `route_intake` ở 2775: tìm nhà / bài mới / từ chối) → `_continue_confirm_correction` 2806 → `apply_listing_supplement` ở **2865** | không đọc ra trường nào thì trả lời "Em chưa hiểu..." (2867-2871) |
| Gửi kết quả + hỏi lại | `feat_intake.py:219-243` `_send_supplement_result` | khi có xung đột thì hỏi lại bằng nút Đổi/Giữ (`paste:conflict-change/keep:<token>`), trích thẻ của căn qua `_summary_reply_kwargs` 201-206 → `_quote_kwargs` 185-198 (`reply_to_message_id` + `allow_sending_without_reply`) |
| Bấm Đổi/Giữ | `feat_intake.py:447-473` `kept_paste_callback` → `db.resolve_supplement_conflict` | Đổi thì ghi qua `listing_rules.edit_listing_field` |
| Luật bổ sung dùng chung | `db/listing_supplements.py:76-135` `apply_listing_supplement` | đọc câu bằng `listing_ai.read_listing` (**dòng 88**); ô trống thì ghi; ô có giá trị khác thì đưa vào `conflicts` (dòng 101), trừ khi `explicit_correction` ("sửa"/"nhầm", dòng 23) thì ghi đè luôn |
| Lưu xung đột | `db/listing_supplements.py:37` `create_supplement_conflict`, `:51` `resolve_supplement_conflict` | bảng `listing_supplement_conflicts` |
| Sổ trả lời thẻ | `db/reply_log.py:13` `mask_phones`, `:38` `record_reply` | bảng `card_reply_log`, lưu `text_masked` (chữ câu đã che số) |
| Cách gọi API | `listing_ai.py:53-102` `_call_model` | `ANTHROPIC_API_KEY` (57), header `anthropic-workspace-id` từ `ANTHROPIC_WORKSPACE_ID` (71-73), `urllib.request.urlopen(timeout=8)` (77), model `claude-haiku-5-5` (22), lỗi gì cũng trả `None` |
| Ô được sửa | `db/listing_rules.py:438` `EDITABLE_LISTING_FIELDS` | |
| Tiền lệ đếm lượt AI | `renter_rules.py:175` `ai_allowed` (5 lượt/24 giờ), `db/renter.py:650,659` bảng `renter_ai_calls` (chỉ id + thời điểm) | |
| Nút "đã cho thuê" có sẵn | `feat_stale.py:265` `stale:rented:<id>` | |
| Mini app | `webapp/server.py:341` `/api/listings/parse` (bài mới, không có thẻ), `:348` `PUT /api/listing/{id}` (sửa từng ô bằng form) | **web không có đường câu ngắn vào căn có sẵn → luật 5 (bot = mini app): không áp dụng.** Luật đặt trong hàm dùng chung ở `db/`, để sau này web có ô nhập câu ngắn thì gọi đúng hàm đó. |

### Ba điều đo được khi đọc code (cần Khanh biết)
1. **Máy thật hôm nay đã gọi AI cho mọi câu trả lời thẻ.** `apply_listing_supplement` gọi `listing_ai.read_listing`
   (bộ đọc bài đăng: max_tokens 1500, lời dặn 2.411 byte), mà `start-all.ps1:22` có đặt khoá và `LISTING_AI` mặc định bật.
   Con số "luật 78,9%" đo với `LISTING_AI=0` (`baseline_rules.py`, trong `_temporary_bot_db`), tức chỉ bộ đọc luật,
   **không phải đường máy thật đang chạy**. Đường AI của lượt này không gọi `read_listing` nữa (xem 3.3), nên không gọi AI hai lần.
   Đường luật chắc vẫn để nguyên như hôm nay (vẫn gọi `read_listing`), xem Q4.
2. Bộ đọc luật hiểu "nha" là "nhà" (thử: "giá đúng là 9tr5 nha" → `property_type: house`). Vì vậy thẻ căn hộ có thể bị
   hỏi lại sai về loại nhà. Lỗi riêng, ngoài lượt này, nên ghi vào danh sách.
3. Thẻ có nhiều ô khác cùng lúc thì hiện chỉ hỏi ô đầu (`conflicts[0]`, `feat_intake.py:228`), các ô còn lại bị bỏ
   im lặng. Lượt này không đổi chỗ đó, nhưng test có tránh ca nhiều ô khác.

## 2. Module và hợp đồng hàm

### 2.1 `reply_ai.py` (gốc cây, cạnh `listing_ai.py`). Chỉ lo gọi mạng, không đụng DB.
```python
MODEL = "claude-haiku-5-5"; MAX_TOKENS = 400; TIMEOUT = 4.0   # p95 đo 1,9 s
INTENTS = {"supplement","correct","conflict","status_update","new_listing","renter_request","unclear"}
def enabled() -> bool               # True chỉ khi os.environ.get("REPLY_AI") == "1" (đọc mỗi lần gọi)
def call_model(context: dict, text: str, *, timeout: float = TIMEOUT) -> dict | None
```
- `call_model` không có khoá thì trả `None`, không mở mạng. Gửi header `x-api-key`, `anthropic-version`, và
  `anthropic-workspace-id` khi có `ANTHROPIC_WORKSPACE_ID` (giống `listing_ai._call_model`). Thân gửi gồm
  `"thinking": {"type": "disabled"}` và `max_tokens ≤ 400`. Lời dặn lấy từ `data/reply_ai_prompt.txt`, chép nguyên từ
  `TrueNestRAI/scripts/dev/replyai/reply_ai.py::_prompt` (bản đã đo; bộ giữ riêng chưa từng được dùng để chỉnh nó).
- **Tự che số lần nữa** bằng `db.reply_log.mask_phones` lên `text` và lên mọi chuỗi trong `context` trước khi gửi
  (che hai lớp, cùng với 3.2).
- Trả `{"intent": str, "fields": dict}` hoặc `None` khi: hết giờ, lỗi mạng, trả lời không phải JSON, intent ngoài
  `INTENTS`, `fields` không phải dict. Không bao giờ ném lỗi.
- Ghi log chỉ các số đo (giây, token, chi phí, intent). **Không ghi chữ câu trả lời, kể cả bản đã che.**
- Code nơi khác gọi qua `reply_ai.call_model(...)`, tra theo thuộc tính lúc chạy, không `from reply_ai import call_model`:
  test thay hàm này bằng monkeypatch.

### 2.2 `db/reply_ai_budget.py` (xuất qua `db`): sổ đếm lượt gọi, không có chữ.
```python
# bảng reply_ai_calls(id, broker_id, called_at REAL, ok INTEGER, cost_usd REAL) + chỉ mục (broker_id, called_at)
def record_call(broker_id, *, ok: bool, cost_usd: float, now=None) -> None
def calls_today(broker_id, now=None) -> int        # ngày theo giờ Việt Nam (db.vntime), không phải 24 giờ trượt
def calls_today_all(now=None) -> int
```
Mỗi lần **thử** gọi đều đếm, kể cả lần lỗi. Không có cột nào chứa chữ hay tin nhắn.

### 2.3 `db.listing_supplements.understand_reply`: hàm dùng chung duy nhất (xuất `db.understand_reply`)
```python
def understand_reply(broker_id, listing_id, text, *, source="bot", reply_to="card", now=None) -> dict
# trả về mọi khoá của apply_listing_supplement + {"intent": str, "via": "rules"|"ai"|"fallback",
#   "fallback_reason": None|"off"|"cap"|"global_cap"|"no_key"|"ai_failed"}
```
Cả hai cửa bot (`handle_summary_card_supplement`, `_continue_confirm_correction`) gọi hàm này **thay cho** lời gọi
thẳng `apply_listing_supplement` (test A12 kiểm chỗ gọi). `apply_listing_supplement` có thêm tham số
`candidates: dict | None = None`: khi có thì bỏ qua `listing_ai.read_listing` và dùng đúng các trường này.

## 3. Luật quyết định

### 3.1 Luật chắc hay không chắc (`reply_rules_certainty(card_parsed, text) -> (certain: bool, reasons: list)`)
Đọc câu bằng `parser.parse_listing` (chạy tại máy, không AI), bỏ `description` và `photo_count`. Câu **không chắc** khi
có ít nhất một trong ba:
- `no_fields`: không đọc ra trường nào;
- `differs_from_card`: có trường mà thẻ đã có giá trị khác (so số theo float);
- `confusable_phrase`: cụm dễ nhầm, dùng regex của `baseline_rules._CONFUSABLE_RE` (thuê tới/đến, hết hợp đồng,
  đã cho thuê, trống lại).

**Ngoại lệ [chờ Khanh duyệt, Q2]:** câu nói rõ là sửa (`explicit_correction`: "sửa", "nhầm") thì tính là **chắc** và
đi đường luật y như TRIALFIX c2 (ghi luôn). Như vậy AI không bao giờ là bên ghi đè, đúng quyết định 3.

### 3.2 Thứ tự
1. Luật chắc → `apply_listing_supplement` như hôm nay (`via="rules"`), không gọi AI.
2. Không chắc → kiểm theo thứ tự: `enabled()`, có khoá, `calls_today(broker) < REPLY_AI_DAILY_CAP`,
   `calls_today_all() < REPLY_AI_GLOBAL_DAILY_CAP`. Thiếu điều kiện nào thì `via="fallback"` và chạy đúng hành vi
   hôm nay (`apply_listing_supplement` không kèm `candidates`).
3. Dựng context: `reply_to` ("card"/"none"), các ô của thẻ theo **danh sách cho phép** (giá, phòng ngủ, phòng tắm,
   diện tích, loại nhà, nội thất, thú cưng, cọc, thuê tối thiểu, ngày trống, quận/phường/đường, điện, nước, phí quản lý).
   Không gửi `primary_phone`, `raw_text`, `description`, `private_note`, `unit_number`, ảnh. Thêm `missing` (ô còn trống).
   Che số mọi chuỗi bằng `mask_phones`; câu cắt còn tối đa 500 ký tự rồi che số.
4. `record_call(...)` rồi gọi `reply_ai.call_model`; lỗi hay `None` thì `via="fallback"`, `fallback_reason="ai_failed"`,
   chạy hành vi hôm nay. Kết quả phải **giống hệt** khi `REPLY_AI` tắt (test A5).
5. Có kết quả AI thì áp theo bảng 3.3 (`via="ai"`).

### 3.3 intent → hành vi bot
Ký hiệu **CHỐT** (quyết định 3, viết bằng code, không phụ thuộc intent): với mọi trường định ghi, nếu thẻ đã có giá trị
**khác** thì không ghi, đưa vào `conflicts` và hỏi Đổi/Giữ (luồng TRIALFIX); ô đang trống thì ghi ngay; giá trị trùng
thì bỏ qua. Đường AI gọi `apply_listing_supplement(..., candidates=..., allow_explicit_correction=False)`.

| intent AI | Bot làm |
|---|---|
| supplement / correct / conflict | `candidates` = các trường AI trả, nằm trong `EDITABLE_LISTING_FIELDS`, **bỏ `primary_phone`** (AI chỉ thấy số đã che), cộng thêm `primary_phone` do bộ đọc luật đọc ra từ câu gốc (nếu có). Áp CHỐT. Ba intent này chạy cùng một đường: chữ "correct" không cho quyền ghi đè. |
| status_update có `occupied_until` / `available_from` | đổi sang `available_from`, áp CHỐT (thẻ đã có ngày khác → hỏi Đổi/Giữ). |
| status_update `status` rented / unlisted / available | **không đổi trạng thái, không đổi ô nào.** Hỏi lại bằng nút; đề xuất dùng lại `stale:rented:<id>` nếu chạy được ngoài luồng tin cũ, không thì thêm token mới. Tin hỏi lại trích thẻ. |
| renter_request | không sửa thẻ. Cửa 2 gọi `send_renter_suggestion` như khi `route_intake` ra renter_request. Cửa 1 trả `False` để `bot.py` đi tiếp đường nhận tin thường. |
| new_listing | không sửa thẻ. Cửa 2 đi đúng nhánh `new_post` có sẵn (2783-2797). Cửa 1 trả `False`. |
| unclear | như hôm nay: cửa 1 "Em chưa thấy thông tin mới" + thẻ; cửa 2 "Em chưa hiểu...". Không báo "cập nhật rồi". |

Mọi tin hỏi lại hay tin kết quả nói về căn đều trích một thẻ của căn đó (`_summary_reply_kwargs`, có
`allow_sending_without_reply`), đúng luật TRÍCH TIN 12b/12e của TRIALFIX (quyết định 4).
`reply_log.record_reply` vẫn ghi như TRIALFIX, cột `intent` = intent của AI khi `via="ai"`.

## 4. Trần chi phí **[chờ Khanh duyệt, Q1]**
- `REPLY_AI_DAILY_CAP` = **30 lượt / môi giới / ngày giờ Việt Nam** → tối đa 30 × $0,00142 = **$0,043 / môi giới / ngày**
  (khoảng $1,3 / tháng nếu ngày nào cũng chạm trần).
- `REPLY_AI_GLOBAL_DAILY_CAP` = **1.500 lượt / ngày cho cả hệ thống** → tối đa **$2,13 / ngày**.
- Tiền lệ: bot khách thuê cho 5 lượt / 24 giờ (`renter_rules.py:175`). Môi giới trả lời thẻ nhiều hơn khách nên trần cao hơn.
- Vượt trần thì không gọi AI và không báo gì thêm cho môi giới; bot về hành vi hôm nay (hỏi bằng nút / "Em chưa hiểu").
- **Chưa đo:** tỉ lệ câu không chắc trên tin thật. 64,4% là của bộ giữ riêng, không phải lưu lượng thật. Khi TRIALFIX
  chạy thì `card_reply_log` đếm được số câu mỗi môi giới mỗi ngày; nên xem lại trần sau một tuần.

## 5. Đường lùi (mọi đường đều ra đúng hành vi hôm nay)
`REPLY_AI` khác "1" (mặc định) · không có khoá · vượt trần môi giới · vượt trần hệ thống · hết giờ (4 s) · lỗi mạng ·
JSON hỏng · intent lạ · `fields` không phải dict.

## 6. Những gì KHÔNG đổi
- Đường luật chắc (gồm cả lời gọi `listing_ai.read_listing` đang có, xem Q4), luồng Đổi/Giữ, bảng
  `listing_supplement_conflicts`, `card_reply_log`, `route_intake`, mọi câu chữ đang có.
- Đọc bài mới, ghép ảnh, TEXTFIRST, REPLYJOIN, FWDSPLIT, mini app.
- Không bật mặc định: `start-all.ps1` không đặt `REPLY_AI`; chờ Khanh xin bật (quyết định 7).

## 7. Câu hỏi cho Khanh
- **Q1** Trần: 30 lượt/môi giới/ngày và 1.500 lượt/ngày toàn hệ thống (≈ $0,043 và $2,13 mỗi ngày)?
- **Q2** Câu có chữ "sửa"/"nhầm" vẫn ghi luôn theo luật TRIALFIX, không qua AI và không hỏi lại? (Test A1 thứ hai ghim đề xuất này.)
- **Q3** Quyết định 6 "không lưu chữ câu ngắn vào log": `card_reply_log` của TRIALFIX (Khanh duyệt 4/11) đang lưu chữ
  đã che số. Lượt này không thêm chỗ lưu chữ nào mới. Có cần bỏ luôn cột `text_masked` không?
- **Q4** Đường luật chắc hôm nay vẫn gọi bộ đọc bài đăng bằng AI cho từng câu ngắn. Có đổi sang chỉ dùng bộ đọc luật để
  bớt chi phí không? Đổi thì là thay đổi hành vi, phải có lượt và test riêng.

## 8. Test chấp nhận (43 ca, chạy trên TRF 04/11: 34 đỏ, 6 lỗi, 3 xanh)
Đỏ và lỗi đều do chưa có `reply_ai` / `db.reply_ai_budget` / `understand_reply`. Ba ca đối chứng xanh: hành vi hôm nay
khi tắt AI (điền ô trống; giá khác thì hỏi Đổi/Giữ có trích thẻ, cả vuốt-trả lời lẫn gõ thường).
**Chưa test:** trần toàn hệ thống; nút trạng thái "đã cho thuê" (chỉ kiểm là không đổi gì); renter_request/new_listing ở cửa 2.

## Quyết định Khanh (5/11)
- Q1 giữ như đặc tả (30 lượt/môi giới/ngày giờ VN; 1.500 lượt/ngày toàn hệ thống).
- Q2 ĐỔI: câu có "sửa"/"nhầm" đổi giá trị đã có trên thẻ VẪN hỏi Đổi/Giữ (đã là hành vi main từ TRIALFIX e057afb). Test A1 thứ hai đổi kỳ vọng: không gọi AI, hỏi Đổi/Giữ, bấm Đổi mới ghi. Mục 3.1 "Ngoại lệ ... ghi luôn" không còn đúng: explicit_correction vẫn là "chắc" (không gọi AI) nhưng đường luật hỏi lại như TRIALFIX.
- Q3 giữ cột text_masked (đã che SĐT); không cần test mới.
- Q4 BỎ QUA bộ đọc AI khi luật chắc: câu trả lời thẻ mà reply_rules_certainty trả certain=True thì KHÔNG gọi listing_ai.read_listing (cũng không gọi reply_ai), chỉ dùng bộ đọc luật. Test mới: test_q4_certain_reply_skips_listing_ai (3 ca) + test_q4_control_uncertain_reply_calls_reply_ai_exactly_once. Mục 6 "không đổi ... lời gọi listing_ai.read_listing" bị Q4 thay thế.
