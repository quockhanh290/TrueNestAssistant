# RAWDESC3 — "AI trích, máy kiểm" (đặc tả Opus 08/11/2026, nền main 91ef1b2, nhánh `rawdesc3`, cây D:\TrueNest\TrueNestRD3)

Quyết định Khanh 08/11: bỏ cách cho AI viết câu tự do. AI chỉ TRẢ DANH SÁCH ĐẶC ĐIỂM, mỗi đặc điểm kèm
ĐOẠN TRÍCH NGUYÊN VĂN từ tin gốc. Máy kiểm đoạn trích có thật trong tin gốc; sai thì bỏ ĐÚNG đặc điểm đó.
Câu Mô tả do MÁY ghép theo mẫu cố định. Mọi phần khác của RAWDESC (be3248c) giữ nguyên: cờ `DESC_AI` mặc
định tắt, trần 300/ngày, điền tự động / nút Viết lại / điền bù, ghi so-khớp, Q2/Q3/Q5 đã chốt.

Test chấp nhận: `tests/acceptance/rawdesc3/` (34 test: 32 gốc + 2 test Q1 thêm 08/11). Trên 91ef1b2: 32 đỏ, 2 xanh
(`test_broken_json_is_empty_not_an_error`, `test_amenities_field_still_reaches_the_ai` — hành vi cũ đúng, giữ làm hồi quy). Lý do đỏ: chưa có `rawdesc.quote_in_source`; `call_model` không đọc
`features` nên trả `ai_failed`; `{"sentences": ...}` vẫn được ghi; bảng `desc_ai_calls` chưa có cột đếm.
Đã chạy với một bản tham chiếu viết nhanh ngoài cây (không phải code sản phẩm): 32/32 xanh; 7 đột biến
(bỏ kiểm trích, bỏ độ dài tối thiểu, bỏ kiểm vi-có-căn-cứ, giữ thứ tự AI, bỏ lọc liên hệ, bỏ lọc địa danh/giá,
bỏ trần 400) đều bị bắt (1–5 test đỏ mỗi đột biến). Coder KHÔNG sửa thư mục test đó (R21).
Lệnh: `LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/rawdesc3 -q -p no:cacheprovider`

## 1. Dạng trả về của AI
- AI trả DUY NHẤT JSON `{"features": [{"vi": "...", "quote": "..."}, ...]}`. Khoá khác trong mỗi phần tử bị
  bỏ qua. KHÔNG có trường `kind` từ AI: nhóm và thứ tự do máy suy từ bảng khái niệm (§3.1), để AI không có
  kênh nào "nói dối" về loại đặc điểm.
- `vi`: cụm danh từ tiếng Việt ngắn (≤ 60 ký tự, ≤ 10 từ), không phải câu; `quote`: chép nguyên văn từ
  `source` (cùng ngôn ngữ với tin gốc, không dịch, không rút gọn).
- Giới hạn: máy chỉ đọc 12 phần tử đầu (`MAX_FEATURES_IN = 12`), giữ tối đa 10 sau kiểm (`MAX_FEATURES = 10`).
- `desc_ai.call_model(source, known) -> list | None`: đọc khoá `features`; thiếu khoá / không phải list /
  JSON hỏng / lỗi HTTP / hết giờ → `None` (= `ai_failed`). Danh sách rỗng → `[]`. Phần tử hỏng KHÔNG làm
  hỏng cả câu trả lời (bị bỏ ở §2, lý do `malformed`). Dạng cũ `{"sentences": [...]}` → `None`.
  `MAX_TOKENS` 300 → 700 (12 đặc điểm × trích ≈ 25–40 token mỗi cái). Log như cũ, không log nội dung.
- Prompt `data/desc_ai_prompt.txt` viết lại theo hợp đồng này (coder viết; nội dung bắt buộc: dạng JSON
  trên; quote phải chép nguyên văn từ source, đủ dài để hiểu một mình; vi chỉ nói điều quote nói; bỏ giá,
  địa chỉ, số phòng/diện tích, liên hệ, tên người; tiện ích hồ bơi/gym/sauna/thang máy/đậu xe luôn liệt kê
  nếu có, KỂ CẢ khi đã có trong `known.amenities` (Q1 Khanh 08/11: prompt KHÔNG được bảo AI bỏ tiện ích đã có;
  câu "NOT already in known" của prompt cũ chỉ còn áp cho giá/địa chỉ/số phòng/diện tích); không có gì →
  `{"features": []}`). KHÔNG đưa ví dụ lấy từ measure-50 / holdout-1/2/3 vào prompt. `known` gửi AI giữ nguyên
  (vẫn có `amenities`).

## 2. Máy kiểm từng đặc điểm (`db/rawdesc.py`, theo thứ tự; trượt bước nào thì bỏ đặc điểm đó, ghi lý do)
`source` = `source_text(raw_text)` (đúng chữ đã gửi AI — SĐT/@tên/link đã bị bỏ nên trích có SĐT không thể qua).
1. `malformed`: phần tử không phải dict, hoặc `vi`/`quote` không phải chuỗi.
2. `shape`: `vi` sau khi bỏ dấu câu cuối rỗng, > 60 ký tự, > 10 từ, hoặc còn `.!?` theo sau là khoảng trắng (là câu, không phải cụm).
3. Kiểm trích — hàm công khai `quote_in_source(quote, source) -> bool`:
   - Chuẩn hoá cả hai: NFC, `casefold`, mọi chuỗi ký tự không phải chữ/số (`[^\w]+`, gồm emoji, dấu câu, xuống dòng)
     → một dấu cách, gộp khoảng trắng. GIỮ dấu tiếng Việt (trích "nguyên văn" thì dấu phải đúng).
   - Phải khớp TRỌN TỪ: `" "+q+" "` nằm trong `" "+s+" "` (chặn "ming pool" trong "swimming pool").
   - Độ dài tối thiểu: ≥ 2 từ VÀ ≥ 8 chữ cái (`isalpha`). Ngoại lệ: trích ngắn hơn vẫn qua nếu nó bằng TRỌN
     một mục của tin: một dòng, hoặc một phần khi tách dòng theo `, ; / | & + • ·` (vd dòng "✅ Elevator", mục
     "Sauna" trong "Gym, Sauna & Jacuzzi"). Vì vậy "pool" (trong "pool table" hay "swimming pool"?), "a",
     "big pool" bị bỏ.
   - Lý do: không có trong tin → `quote_not_found`; có nhưng quá ngắn → `quote_too_short`.
4. `contact`: `_leaks(vi, names)` HOẶC `_leaks(quote, names)` với `names = contact_names(raw_text)` — dùng lại
   nguyên luật cứng hiện có (SĐT, Zalo..., câu mời, danh xưng + tên, tên trên dòng liên hệ như "PT").
5. `known_place`: `vi` (gập dấu, so trọn từ) chứa `street`/`ward`/`district`/`building_name` của `known`.
   CHỈ xét `vi` (chữ được đăng); quote nhắc quận vẫn được nếu vi không nhắc. KHÔNG lọc theo `amenities`/
   `highlights` của `known` (Q1: tiện ích đã có vẫn được nhắc lại).
6. `known_price`: `vi` có số + đơn vị tiền (tr, triệu, million, k, nghìn, vnd, đ, đồng, usd, $) hoặc chữ "giá",
   hoặc số + (PN, phòng ngủ, WC, phòng tắm, m2, m²).
7. `vi_unsupported`: `vi` nhắc một khái niệm trong bảng §3.1 mà `quote` không có từ gốc tương ứng
   (vd vi "hồ bơi và ban công", quote "big balcony facing the river" → bỏ). Đây là kiểm nghĩa thô bằng máy;
   phần nghĩa còn lại do Sonnet mù chấm ở cổng (§6).
8. `not_vietnamese`: `vi` không có ký tự tiếng Việt có dấu (`_has_vi_marks`) và không khớp khái niệm nào
   (cho phép "phòng gym", "khu BBQ"; chặn "big balcony").
9. `duplicate`: `vi` chuẩn hoá trùng một đặc điểm đã giữ.
10. Sau sắp xếp (§3), quá 10 → `over_limit` (bỏ từ cuối).
Trả về `(kept, drops)`; `drops` là dict đếm theo lý do (tên khoá ở trên là hợp đồng; test dùng
`quote_not_found`, `quote_too_short`).

**Tin lẫn nhiều bài (bài chính):** CHƯA GIẢI QUYẾT trong lượt này. Máy chỉ bảo đảm trích có trong `source`,
KHÔNG bảo đảm trích thuộc đúng căn khi tin dán nhiều căn. Lý do không làm luật: cách xác định bài chính
(khối chứa giá đã đọc? khối đầu?) chưa đo, làm sai sẽ bỏ nhầm tiện ích thật. Cổng §6 đo riêng chỉ số
"trích từ căn khác" trên các tin nhiều giá/nhiều SĐT để có số trước khi quyết.

## 3. Ghép câu — TẤT ĐỊNH, không có câu tự do của AI
### 3.1 Bảng khái niệm (vi regex ↔ từ gốc trong quote, không phân biệt hoa thường)
Nhóm 1 "Tiện ích" theo thứ tự ưu tiên: hồ bơi/bể bơi ↔ pool; gym/phòng tập/thể hình ↔ gym, fitness, phòng tập;
xông hơi/sauna ↔ sauna, steam; jacuzzi/bồn sục ↔ jacuzzi, hot tub, whirlpool; thang máy ↔ elevator, lift;
đậu xe/đỗ xe/đậu ô tô/bãi xe/hầm xe/để xe/hầm đậu ↔ parking, garage, car park, hầm; BBQ/nướng ↔ bbq, barbecue, grill;
sân thượng ↔ rooftop, roof; sân vườn/vườn ↔ garden, yard; bảo vệ/an ninh ↔ security, guard.
Nhóm 2 "Trong căn": ban công ↔ balcon; bồn tắm ↔ bathtub, tub; máy giặt ↔ washing, washer, laundry.
Nhóm 3 "Ngoài ra" (mọi đặc điểm không khớp nhóm 1–2, kể cả): biển ↔ sea, beach, ocean; sông ↔ river.
Mỗi khái niệm có cả từ tiếng Việt ở vế gốc (tin tiếng Việt: "hồ bơi" ↔ "hồ bơi"). Coder được thêm khái niệm
nhưng không bớt những cái trên. Nhóm của đặc điểm = nhóm của khái niệm ĐẦU TIÊN mà vi khớp theo thứ tự bảng.
### 3.2 Mẫu
- Sắp: nhóm (1, 2, 3) → hạng trong bảng → vị trí trích trong tin gốc. Thứ tự AI trả KHÔNG có ý nghĩa.
- Mỗi nhóm có đặc điểm thành MỘT câu: `"<Nhãn>: vi1, vi2, vi3."` — nhãn "Tiện ích", "Trong căn", "Ngoài ra".
  Tối đa 3 câu. Chữ đầu vi viết thường nếu là chữ hoa + chữ thường (không đụng "BBQ", tên riêng sau từ khác).
- ≤ 400 ký tự (`MAX_CHARS`): quá thì bỏ từng ĐẶC ĐIỂM từ cuối thứ tự sắp (nhóm 3 trước), dựng lại, không cắt
  giữa một vi, không bỏ cả mô tả. Kết quả luôn kết thúc bằng ".".
- Không nhắc giá/đường/phường/quận/toà đã có (lọc ở §2.5–2.6); nhãn có dấu nên câu luôn có dấu.
- Ý kiến về độ cứng: mẫu "Tiện ích: hồ bơi, thang máy." đọc như danh sách, không mượt như văn. Phương án mềm
  hơn (AI viết câu nhưng chỉ được dùng các vi đã kiểm) bị LOẠI vì lại mở đường cho chữ ngoài trích — đúng cái
  đã trượt 2 lần. Nếu Khanh muốn mượt hơn: thêm vài biến thể mẫu tất định (vd "Toà có hồ bơi, thang máy.")
  chọn theo nhóm, vẫn không có chữ của AI ngoài vi. ĐÃ QUYẾT (Q2 Khanh 08/11): dùng mẫu nhãn ở trên, không
  làm biến thể.
### 3.3 Hàm
`check_features(features, *, source, raw_text, known) -> (kept, drops)`, `compose_description(kept) -> str`,
`quote_in_source(quote, source) -> bool` trong `db/rawdesc.py`. `clean_ai_sentences` bị xoá (không còn ai gọi).
`draft_from_source` giữ chữ ký và các `kind` cũ; nhánh AI đổi thành: `call_model` → `None` thì `ai_failed`;
ngược lại `check_features` → `compose_description` → rỗng thì `empty`, có chữ thì `ok`.

## 4. Lọc liên hệ
Luật cứng cũ (`_leaks`, `contact_names`, `_CONTACT`, `_INVITE`, `_PHONE_RUN`, danh xưng) áp lên CẢ `vi` VÀ `quote`
của từng đặc điểm (§2.4), bỏ đặc điểm chứ không bỏ cả mô tả. `scrub_contacts` giữ nguyên (test cũ dùng).

## 5. Rỗng và lý do
Không đặc điểm nào qua → text "" → `kind="empty"` (hành vi cũ, thông báo cũ `_ERROR_VI["empty"]`).
`desc_ai_calls` chưa có cột lý do → THÊM 3 cột (migration trong `core._migrate_desc_ai_calls`, `ALTER TABLE ... ADD
COLUMN` có kiểm tồn tại): `n_features INTEGER` (số phần tử AI trả, NULL khi ai_failed), `n_kept INTEGER`,
`drop_reasons TEXT` (JSON đếm theo lý do §2, KHÔNG chứa chữ tin/vi/quote). Ghi MỘT dòng mỗi lần gọi, SAU khi
kiểm (hiện ghi trước khi lọc). `ok=1` khi AI trả đúng dạng kể cả khi bị bỏ hết (để `_already_called` không gọi
lại cùng nguồn), `ok=0` khi `None`. Cổng dùng 3 cột này để tách "AI trả rỗng" khỏi "máy bỏ hết" (holdout-2 không tách được).

## 6. Cổng holdout-3 (vòng chốt, script ngoài sản phẩm, API thật, 3 lần)
- Bộ: agent Sonnet CHƯA đọc prompt/đặc tả này chọn 60 tin từ `C:/tmp/rid_testdb/rid_test.db` (`mode=ro`), loại
  170 id đã dùng (50 measure-50 + 60 holdout-1 + 60 holdout-2). ĐO 08/11: còn 126 tin có raw_text, 39 tin có từ
  hồ bơi/gym/sauna/thang máy/đậu xe. Phân tầng: ≥ 20 tin có tiện ích nổi bật, ≥ 15 tên/handle/câu mời,
  ≥ 10 tiếng Việt, ≥ 10 gần như chỉ dòng bot, ≥ 8 tin nhiều giá/nhiều SĐT. Ghi `.coord/rawdesc3/holdout-3/items.jsonl`.
  Sau holdout-3 chỉ còn ~66 tin chưa dùng: trượt lần nữa thì holdout-4 cần nguồn tin mới.
- Máy chấm mỗi lần: (a) 0 đặc điểm giữ lại có quote không qua `quote_in_source` VIẾT ĐỘC LẬP trong script cổng
  (không import hàm sản phẩm); (b) 0 lộ liên hệ (regex `filt.phoneleak` + `contact_names(raw)` + danh xưng);
  (c) 0 nhắc giá/đường/phường/quận/toà của `known` (dương tính giả của regex liệt kê riêng, xét tay);
  (d) ≤ 3 câu, ≤ 400 ký tự, 100% có dấu.
- Sonnet chấm mù (thấy tin gốc + từng cặp quote/vi, không thấy prompt): vi có đúng nghĩa quote không. Ngưỡng
  (Q3 Khanh 08/11), MỖI lần trong 3 lần: "thêm nghĩa cứng" = 0 cặp; "thêm nghĩa mềm" ≤ 2/60 TIN (đếm tin có
  ít nhất một cặp mềm, không đếm cặp). Vượt một ngưỡng ở bất kỳ lần nào = cổng trượt.
- Giữ tiện ích: trên tin có tiện ích nổi bật (Sonnet liệt kê từ tin gốc, không dùng bảng §3.1), ≥ 90% tin giữ đủ
  mọi tiện ích nổi bật, mỗi lần.
- Tin rỗng ≤ 8/60 mỗi lần (mức holdout-1); báo tách "AI trả rỗng" / "máy bỏ hết" theo `n_features`/`n_kept`, và
  phân bố `drop_reasons` (nếu `quote_not_found` cao → AI không chép nguyên văn, sửa prompt; KHÔNG nới máy kiểm).
- Báo riêng (không ngưỡng): số đặc điểm trích từ căn khác trên tin nhiều bài; chi phí token vào/ra, $/1 000 căn.

## 7. Tệp coder được sửa
| Tệp | Việc |
|---|---|
| `desc_ai.py` | đọc `features` thay `sentences`, `MAX_TOKENS = 700` |
| `data/desc_ai_prompt.txt` | prompt mới theo §1 |
| `db/rawdesc.py` | `quote_in_source`, `check_features`, `compose_description`, bảng §3.1, nhánh AI của `draft_from_source`, ghi dòng gọi sau kiểm; xoá `clean_ai_sentences` |
| `db/core.py` | `_migrate_desc_ai_calls`: thêm 3 cột §5 |
KHÔNG đụng: write_core.py, feat_*.py, webapp/*, scripts/rawdesc_backfill.py, db/settings.py, tests/acceptance/rawdesc3/.

Test cũ sẽ đổi hành vi (R2) — đều trong `tests/acceptance/rawdesc/` (ngoài thư mục này không test nào nhắc
desc_ai/rawdesc, đã grep): FakeAnthropic cũ trả `{"sentences": [...]}` nên mọi test chờ chữ `GOOD[...]` sẽ đỏ:
- `test_rawdesc_autofill.py`: new_listing_gets_vietnamese_description, saved_vi_post_carries, pending_info_listing,
  flag_can_be_switched_from_admin_store, contact_sentence_from_ai_is_cut, all_sentences_leak, english_answer_is_not_saved,
  at_most_three_sentences, empty_sentence_list, broker_edit_during_ai_call_wins, daily_cap_stops_calls,
  autofill_runs_in_background, saved_text_is_vietnamese_and_short.
- `test_rawdesc_backfill.py`: real_run_fills_only_eligible, ai_failure_leaves_listing_empty_and_run_continues.
- `test_rawdesc_bot.py`: confirm_replaces_with_rewrite, press_on_empty_description_writes, tap_confirm_twice_never_duplicates.
- `test_rawdesc_decided_0811.py`: các test q2/q3 có `GOOD`/`NEW_GOOD`.
- `test_rawdesc_web.py`: preview_returns_rewrite_without_saving, bot_and_web_give_the_same_text; `test_rawdesc_web_ui.py`: tap_fills_box_without_saving.
ĐÃ LÀM 08/11 (Opus, cùng commit với đặc tả): harness cũ trả `{"features": ...}` với `GOOD_FEATURES` (ban công/bồn tắm,
trích thật trong `RAW_EN`), `GOOD` = các cụm vi; 6 test mức câu được VIẾT LẠI theo đặc điểm (giữ ý cũ: đặc điểm
lộ liên hệ ở vi HOẶC quote bị bỏ, toàn bộ lộ → rỗng, vi tiếng Anh → rỗng, ≤ 3 câu, rỗng → rỗng), không skip test nào.
Trên 91ef1b2: `tests/acceptance/rawdesc` 92 test = 26 đỏ (đều do `call_model` chưa đọc `features` → `ai_failed`), 66 xanh.
Đề xuất gốc (lưu lại): Opus sửa `rawdesc_harness.py` cho `GOOD` thành 2 đặc điểm có
trích thật trong `RAW_EN` (vd balcony/bathtub) và FakeAnthropic gói `{"features": ...}`, các test chờ `GOOD[0] in d`
đổi sang chờ vi tương ứng; 6 test mức câu (contact_sentence_from_ai_is_cut, all_sentences_leak, english_answer,
at_most_three_sentences, empty_sentence_list, saved_text_is_vietnamese_and_short) đánh dấu "thay bởi rawdesc3" và
xoá theo G12. Làm việc này TRƯỚC khi giao coder, để coder chạy được R26 trên cả hai thư mục.

## 8. Quyết định của Khanh (08/11/2026) — ĐÃ QUYẾT
- Q1 Mô tả CÓ nhắc lại tiện ích đã có trong trường `amenities` (dòng Tiện ích của căn): prompt không bảo AI bỏ
  chúng; máy không lọc theo `amenities` (§1, §2.5). Test: `tests/acceptance/rawdesc3/test_rawdesc3_decided_0811.py`.
  (Giả thuyết "prompt cũ bảo bỏ cái đã có trong known gây mất tiện ích ở holdout-2" vẫn CHƯA KIỂM; cổng §6 đo
  lại tỉ lệ giữ tiện ích.)
- Q2 Câu dạng nhãn "Tiện ích: … Trong căn: … Ngoài ra: …" như §3.2; không làm biến thể mượt hơn.
- Q3 Sonnet mù ở cổng holdout-3: "thêm nghĩa mềm" tối đa 2/60 tin mỗi lần; "thêm nghĩa cứng" = 0 (§6).
