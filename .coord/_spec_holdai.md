# HOLDAI — tiền giữ chỗ / cọc / phí trên đường AI đọc nhu cầu khách thuê (Opus vòng 0, 12/11/2026)

Mốc đo: main 4fd471b (nhánh holdai, cây D:\TrueNest\TrueNestHAI, đã có SEC6). Test chấp nhận: `tests/acceptance/holdai/`.
Mọi lựa chọn ghi "Mặc định (Opus)" là chưa có Khanh duyệt.

## 1. Lỗi có thật không — có (đo bằng AI giả qua đường bot thật)

Đường code thật (bot khách thuê, tin chữ):
- feat_renter.py:459-465 — có khoá AI thì `demand_ai.read_demand_ex(raw, now)` thay hẳn đường luật (:466-467 chỉ chạy khi
  không có khoá).
- demand_ai.py:44-50 `_validated` nhận mọi `max_price_vnd` trong 1–200 triệu, không xem số đó đứng sau chữ gì.
- demand_ai.py:157-161 → `fill_missing_from_rules` (demand_ai.py:35-41) chỉ điền trường AI để TRỐNG; ngân sách AI đã có
  thì luật không được nói lại.
- Câu lệnh AI (demand_ai.py:105-127) không nhắc cọc / giữ chỗ / phí.
- Sau đó feat_renter.py:470-480 (RUIFIX14) chỉ bỏ ngân sách khi là nhân dân tệ hoặc số trần; :489-499 (SEC2) chỉ kiểm
  khoảng 1–200 triệu. SEC6 (feat_renter.py:410-420) chỉ cắt câu đòi dữ liệu người khác. Không chỗ nào kiểm cọc.
- Đường luật thì đã đúng: client_request.py:225-227 `_DEPOSIT_OR_FEE_BEFORE` (coc / giu cho / deposit / phi), :234-238
  `_deposit_or_fee_before`, :272-273 `record` bỏ số đứng sau các chữ đó; mã căn: client_request.py:167-178 `_full_digit_cue`.

Đo (AI giả trả `max_price_vnd` = tiền giữ chỗ, qua `feat_renter.on_text`): 12/12 ca đỏ lưu số tiền giữ chỗ / cọc / mã căn
làm ngân sách của nháp (ví dụ "Cần thuê căn 2 phòng ngủ Sơn Trà, giữ chỗ 5.000.000" → nháp `max_price = 5000000`;
"giữ chỗ 5.000.000, ngân sách 10tr" khi AI chọn nhầm → 5000000 thay vì 10000000).

Ca ghi nhận "Khách muốn giữ chỗ: 10.000.000 tháng": đường luật cả ba phía (khách thuê, môi giới hỏi kho, môi giới tạo
khách) ra **không có ngân sách** (đúng ý: giữ chỗ = cọc); thêm "ngân sách 12tr" thì ra 12 triệu — đúng
(test_holdai_rule_record.py, 12/12 xanh). Đường AI với AI giả trả 10 triệu → lưu 10 triệu (sai).

Web: không có đường AI đọc nhu cầu. `demand_ai` chỉ được feat_renter.py:16 dùng; renter_rules.py:11 chỉ dùng
`mask_contacts` (:86). Màn sửa yêu cầu trên web (webapp/api_renter.py:29 → renter_rules.edit_request) nhận trường có cấu
trúc. Phía môi giới (parser.parse_query, db/client_rules.read_client_requirements) chỉ chạy luật. Đường gate "đã có yêu
cầu mở" (feat_renter.py:425-434) dùng AI chỉ để quyết lạc đề, không lưu ngân sách. Vậy bot (AI) là chỗ lệch duy nhất.

## 2. Hành vi đúng

Ngân sách do AI đọc phải qua CÙNG luật cọc / giữ chỗ / phí (và luật mã căn RUIFIX15 mục 3) của đường luật, bằng một hàm
dùng chung trong client_request.py:
- Hàm mới (tên gợi ý) `client_request.not_budget(amount, text) -> bool`: True khi `amount` (VND, số nguyên) bằng một số mà
  `_budgets` đã thấy trong câu rồi BỎ vì đứng sau chữ cọc / giữ chỗ / phí / deposit (`_deposit_or_fee_before`), hoặc vì là
  mã căn (lớp chữ "mã căn / căn số / code / id" của `_full_digit_cue`), **và** `read_budget(text)` không ra chính số đó
  (min hoặc max). Số so bằng giá trị đã quy đổi VND như `_budgets` tính.
- demand_ai._read_demand: ngay sau `parsed = _validated(model_result)` (demand_ai.py:157), nếu
  `not_budget(parsed["max_price"], raw_text)` thì bỏ `max_price` khỏi `parsed`, TRƯỚC các nhánh :158-167, để
  `fill_missing_from_rules` điền ngân sách thật của câu (nếu có). Nếu bỏ xong `parsed` rỗng thì đi đường luật như nhánh
  :162-166 (kết quả = luật).
- Giữ: AI đọc đúng ngân sách thật → giữ nguyên; ngân sách AI không có trong câu dạng chữ số (quy đổi USD, "12 000 тыс.",
  천만, 一千万) → giữ nguyên (không được thay bằng "luật không xác nhận thì bỏ").
- Không đổi đầu ra của `_budgets` / `read_budget` / `parse_client_request` cho mọi người gọi hiện có (R25): cách làm gợi ý
  là thêm tham số tuỳ chọn để `_budgets` trả thêm danh sách số bị bỏ, mặc định giữ y như main.

Mặc định (Opus), cần Khanh xác nhận:
- M1. Số AI trả trùng mã căn viết như số tiền ("mã căn 1.234.567") cũng bỏ — cùng hàm, theo RUIFIX15 mục 3.
- M2. Cùng một số vừa là giữ chỗ vừa là ngân sách ("ngân sách 12tr, giữ chỗ 12tr") → giữ làm ngân sách.
- M3. Không sửa câu lệnh AI ở lượt này (đổi câu lệnh phải đo trên bộ giữ riêng, luật 31/10); chặn bằng hậu kiểm tất định.
- M4. "giữ chỗ: 10.000.000 tháng" có chữ "tháng" vẫn là tiền giữ chỗ, không là giá thuê tháng (như đường luật hôm nay).

Tầng (R24): miền (client_request.py, demand_ai.py). Không thêm luật vào feat_renter.py hay webapp.

## 3. Tệp Sonnet được sửa
- `client_request.py` (hàm mới + tham số tuỳ chọn của `_budgets`; không đổi đầu ra cũ).
- `demand_ai.py` (gọi hàm mới trong `_read_demand`).
Không đụng: feat_renter.py, renter_rules.py, parser.py, db/client_rules.py, translate.py, db/send_rules.py,
db/post_lang.py, db/descsrc.py, renter_offers.py, db/match.py, renter_stock.py, db/core.py, scripts/e2e/**,
tests/acceptance/** (R21).

## 4. Test chấp nhận (tests/acceptance/holdai/)
- test_holdai_ai_budget.py — đường bot thật, AI giả ở tầng HTTP (cb_harness.FakeAI), không gọi AI thật:
  mục 1 (6 ca đỏ: giữ chỗ, "Khách muốn giữ chỗ: 10.000.000 tháng", tiền giữ chỗ, phí giữ chỗ, đặt cọc, deposit) → không
  ngân sách, và bằng đường luật; mục 2 (3 ca đỏ: AI chọn nhầm giữ chỗ, câu có ngân sách thật) → ngân sách thật; mục 3 (9
  ca canh xanh: "ngân sách 12tr, cọc 1 tháng" = 12tr, AI đọc đúng 10tr, M2, mã căn A12...); mục 4 (mã căn, 2 đỏ + 1 canh);
  mục 5 (đỏ: bỏ ngân sách không xoá phòng/khu, bước kế là hỏi ngân sách); mục 6 (3 ca canh: ngân sách chỉ AI đọc được).
- test_holdai_rule_record.py — ghi nhận đường luật 3 phía cho câu "giữ chỗ: 10.000.000 tháng" (12 ca canh xanh).
Đo trên 4fd471b: 12 đỏ (đều AssertionError ở dòng kiểm kết quả, không lỗi import/fixture), 25 xanh (13 canh ở test_holdai_ai_budget + 12 ở rule_record).
Lệnh: TEMP/TMP/BOT_DB_PATH vào thư mục tạm mới; `python -m pytest tests/acceptance/holdai -q -p no:cacheprovider`.
Chạy kèm (R26): tests/acceptance/ruifix15, tests/acceptance/clientbot/test_cb1.py, tests/acceptance/sec3, sec4, sec4b, sec6.

## 5. Đột biến cố định (sản phẩm → test phải đỏ)
- D1 bỏ lời gọi hàm mới trong demand_ai → mục 1, 2, 4, 5 đỏ.
- D2 bỏ mọi ngân sách AI mà luật không đọc ra → mục 6 đỏ.
- D3 bỏ điều kiện "luật cũng đọc ra số đó là ngân sách" → mục 3 ca "ngân sách 12tr, giữ chỗ 12tr" đỏ.
- D4 danh sách số bị bỏ thiếu "giu cho" (chỉ cọc/phí) → mục 1 các ca giữ chỗ đỏ.
- D5 bỏ ngân sách SAU `fill_missing_from_rules` thay vì trước → mục 2 đỏ (ra None thay vì ngân sách thật).
- D6 bỏ lớp mã căn khỏi hàm mới → mục 4 đỏ.

## 6. Không được xảy ra
- Đầu ra `read_budget` / `parse_client_request` đổi với câu bất kỳ (test ruifix15, rule_record phải xanh).
- Gọi AI thêm lần nào, hay đổi câu lệnh AI.
- Luật cọc viết lần thứ hai (regex riêng trong demand_ai.py hay feat_renter.py).
