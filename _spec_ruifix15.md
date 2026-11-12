# RUIFIX15 — bốn mục bot/trang khách thuê (đặc tả, vòng 0 Opus, 11/11/2026)

Nguồn: `.coord/renter-backlog-2026-11-11.md` (cây chính, mục "RUIFIX15", Khanh popup 11/11 tối: gom 1 lượt, Sonnet code,
chốt cổng 1 lần). Chủ dự án vắng: mọi mặc định dưới đây do Opus chọn theo code thật trên main 32860d4.
Test chấp nhận: `tests/acceptance/ruifix15/` (R21: người code không sửa, không skip, không xfail).
Một dòng test cũ được đổi trong lượt này (gate viết, không phải người code): `tests/acceptance/slang/test_slang.py:301`
(xem mục 2.4).

## 1. Luật chung
- R24: luật nằm trong hàm thuần (`translate.py`, `client_request.py`, `renter_debrief.py`); `pages-debrief.js` chỉ vẽ.
- R25: `client_request._budgets` là hàm chung môi giới + khách; đổi ở đó thì hai phía đổi cùng nhau, mọi ca canh
  RUIFIX7/7B/12/14 giữ nguyên.
- `renter_text.py` CHỈ THÊM dòng: 0 dòng '-' so với 32860d4 (test `test_4a_guard_renter_text_only_appends_lines`).

## 2. Mục 1 — /s/ ngoại ngữ: tiện ích môi giới tự gõ chưa dịch thì ẨN (mở rộng S1 của RUIFIX12)
Hiện trạng (translate.py:547-607 `listing_for_public_render`): RUIFIX12 đặt `highlights = []` khi lang ≠ vi rồi chỉ
thay bằng bản dịch khi có hàng dịch dùng được. Tiện ích thì khác: tiện ích chuẩn (mã trong `data/listing_codes.json`
"amenities", hoặc nhãn tiếng Việt cũ của danh mục như "Hồ bơi") được `listing_labels.value` dịch sẵn; tiện ích môi giới
tự gõ chỉ được thay khi hàng dịch có phần tử tương ứng (`zip(source_custom, translated_custom)`), còn lại giữ chữ Việt.
Đo trên 32860d4: không có hàng dịch (AI tắt/lỗi) → "Sân vườn riêng" hiện trên trang en/ko/zh/ru; hàng dịch thiếu phần
tử thứ hai → phần tử thứ hai hiện chữ Việt.

2.1 lang ≠ vi: một tiện ích được hiện khi (a) là mã danh mục hoặc nhãn cũ của danh mục (`listing_labels.value` đổi được
nó), hoặc mã view cũ `seaview`/`cityview`; hoặc (b) có bản dịch **không rỗng** trong hàng dịch dùng được (cùng luật
"dùng được" như highlights: hàng không cũ, không sửa tay… đúng như code hiện có). Còn lại ẩn.
2.2 Mặc định: "dịch lỗi" = không có hàng dịch dùng được, hoặc hàng thiếu/rỗng phần tử đó. Bản dịch trùng nguyên văn
nguồn: chưa ràng buộc (test không kiểm).
2.3 Mọi tiện ích bị ẩn → không vẽ khối Tiện ích (cả tiêu đề) — `_chips` đã làm vậy khi danh sách rỗng.
2.4 Trang vi: như cũ, hiện đủ. Test cũ `test_slang.py:301` (`assert S.CUSTOM_AMENITY in text` trên trang ko khi AI lỗi)
mâu thuẫn trực tiếp với quyết định popup 11/11 → gate đổi thành `not in text`, cùng cách RUIFIX12 đã đổi dòng 300.
2.5 Chỉ trang /s/ (đường duy nhất gọi `listing_for_public_render`, webapp/share.py:1069). Không đổi tin nhắn gửi khách.

## 3. Mục 2 — "giữ chỗ" + số là tiền giữ chỗ, không là ngân sách
Hiện trạng: `_DEPOSIT_OR_FEE_BEFORE` (client_request.py:220) biết `coc` / `dat coc` / `tien coc` / `deposit` / `phi …`
nhưng không biết `giu cho`. Đo trên 32860d4 (3 bộ đọc: `renter_rules.read_request`, `parser.parse_query(read_budget=True)`,
`db.client_rules.read_client_requirements`): "giữ chỗ 5.000.000", "tiền giữ chỗ 5tr", "đặt giữ chỗ 5.000.000đ",
"giu cho 5tr", "tiền giữ chỗ: 5 triệu" → 5tr; "giá 4tr, giữ chỗ 5tr" → 5tr (số lớn thắng). "phí giữ chỗ 5tr" đã đúng
(nhánh `phi`).
3.1 Mặc định: thêm `giu cho` (sau khi bỏ dấu; có thể kèm `tien`/`dat` phía trước, `:`/`là` phía sau) vào cùng nhóm từ
cọc của RUIFIX7 A1, đi qua `_deposit_or_fee_before` (giữ luật phủ định RUIFIX7B: "không cần giữ chỗ" không chặn số
sau nó — ngoài phạm vi test, nhưng không được làm hỏng ca cọc cũ).
3.2 Chỉ chặn số **ngay sau** cụm giữ chỗ (cùng cửa sổ 40 ký tự như cọc). "giữ cho mình căn tầng cao, ngân sách 12tr" vẫn
12tr. Giá thuê trong cùng câu vẫn là ngân sách.
3.3 Không đổi tiếng Anh ("holding fee", "reservation fee") — chưa đo, để sau.

## 4. Mục 3 — mã căn viết như số không là ngân sách
Hiện trạng: RUIFIX12 B6 (c) nhận số dạng nhóm nghìn ≥2 nhóm đứng trơn (`_full_digit_cue`, client_request.py:167), nên
"mã căn 1.234.567", "căn số 1.234.567", "code 1,234,567", "mã số 2.345.678" ra 1,23tr / 2,35tr; "ngân sách 12tr, mã căn
13.456.789" ra 13,46tr.
4.1 Mặc định: trong vòng số đủ chữ số, số đứng ngay sau một từ định danh (`mã`, `mã căn`, `mã số`, `căn số`, `code`, `id`,
có thể kèm `:`) **và không có đơn vị tiền ngay sau** (đ/đồng/VND/₫) thì không phải tiền.
4.2 Giữ nguyên: RUIFIX12 B6 (số trơn x.xxx.xxx, "ngân sách 12.000.000", "12,000,000 VND"), RUIFIX14 (số ở bước ngân sách
đi `renter_rules.answer_typed`, không qua đây), "căn số 5, giá 12.000.000" → 12tr, "mã căn A12, ngân sách 12.000.000" → 12tr.
4.3 Ngoài phạm vi: "số 1.234.567" (chữ "số" đứng một mình, có thể là "số tiền") — không chặn.

## 5. Mục 4 — màn hỏi sau buổi xem (web): câu T0 ngắn + nhãn trạng thái căn
Hiện trạng: `pages-debrief.js:86` vẽ `debrief_ask` của bot ("Buổi xem lúc {at} với {broker} xong chưa bạn? Cho mình biết
cảm nhận từng căn nhé, mỗi căn một chạm.") với lớp `debrief-q--long`, trong khi dòng đầu màn đã có "Đã xem {at} ·
{broker}". API `renter_debrief.page` không trả trạng thái căn; mẫu s11 (`UI/mock-renter-2026-11-08/d/s11-debrief.html:12`)
có nhãn "Còn trống" trên ảnh căn và câu hỏi "Bạn thấy căn này thế nào?".

5.1 Câu T0 mới — khoá MỚI `debrief_ask_short` (thêm vào `DEBRIEF_KINDS` để API gửi kèm), lấy theo mẫu s11, bản en trước:
| lang | câu |
|---|---|
| en | Did you like this home? |
| vi | Bạn thấy căn này thế nào? |
| ru | Как вам этот вариант? |
| zh | 这套房您觉得怎么样？ |
| ko | 이 집 어떠셨나요? |
Không có `{at}`/`{broker}`; ≤ 40 ký tự và ngắn hơn nửa câu cũ. Bot giữ `debrief_ask` (feat_renter.py:224) — không đổi.
Màn web: tiêu đề câu hỏi T0 = `debrief_ask_short`, tối đa 2 dòng ở 390px; bốn nút trả lời vẫn trong khung đầu.
5.2 Nhãn trạng thái — một hàm chung `renter_debrief.home_status(parsed, status) -> "available" | "rented" | None`:
- `status` ∈ {rented, deposited} → `"rented"`;
- `listing_codes.availability(parsed, status)` cho `now` hoặc `dated` → `"available"` (căn trống từ ngày sau cũng là còn
  trống — mặc định, vì khách vẫn thuê được);
- còn lại (expired, deleted, không rõ) → `None` (không vẽ nhãn).
API: mỗi `home` có thêm `"status"` = kết quả hàm trên, đọc từ hàng `tg_listings` thật trong `_home_rows`; quyền như cũ
(người lạ 403/404, không có dữ liệu). Bot hiện không hiện nhãn; nếu sau này hiện thì gọi cùng hàm.
Nhãn chữ: khoá MỚI `debrief_status_available` / `debrief_status_rented` (vi "Còn trống" / "Đã thuê"; en Available /
Rented; ru Свободно / Сдано; zh 可租 / 已出租; ko 입주 가능 / 계약 완료 — người code được đổi chữ ru/zh/ko nếu soát dịch
thấy lệch, test chỉ kiểm có và khác nhau).
Màu: bộ trạng thái trong tokens.css — "available" dùng `--st-open-bg/-bd/-fg`, "rented" dùng `--st-rented-bg/-bd/-fg`
(như `.chip--open` / `.chip--rented` của mẫu). Không hex trong `pages-debrief.js` / `debrief.css`. Nhãn nằm trong thẻ căn
(`[data-debrief-hero]`), thấy trong khung đầu.

## 6. Tệp code dự kiến
`translate.py` (mục 1), `client_request.py` (mục 2, 3), `renter_text.py` (chỉ thêm), `renter_debrief.py`,
`webapp/static/v2/pages-debrief.js`, `webapp/static/v2/debrief.css` (mục 4).
R26: chạy kèm `tests/acceptance/ruifix12`, `ruifix14`, `ruifix7/test_rf7b_deposit.py`, `slang/test_slang.py`,
`s9one/test_s9one_web.py`, `renterui6`, các test nhắc `client_request` / `renter_text` / `translate`.

## 7. Test — `tests/acceptance/ruifix15/`
- `test_rf15_1_amenities_lang.py` (harness SLANG, AI giả, trang /s/ thật): ẩn khi chưa dịch ×4, ẩn cả khối khi chỉ có
  tiện ích tự gõ ×2, ẩn phần tử hàng dịch bỏ sót ×4; canh: tiện ích danh mục giữ bản dịch ×4, nhãn cũ "Hồ bơi" vẫn hiện
  bản dịch ×2, tiện ích tự gõ đã dịch hiện bản dịch ×4, trang vi hiện đủ ×1.
- `test_rf15_2_3_budget_hold_and_code.py` (3 bộ đọc công khai): mục 2 đỏ ×21, canh ×18; mục 3 đỏ ×15, canh ×18.
- `test_rf15_4_debrief_head.py` (API + Playwright 390px, harness S9ONE/CB3, đồng hồ `rw.clock.t`): câu ngắn 5 ngôn ngữ,
  API gửi câu, màn hiện câu ≤2 dòng (vi, en); API trạng thái available/rented, nhãn 5 ngôn ngữ, hàm chung ×7, API = hàm,
  màn vẽ nhãn đúng màu token (so với giá trị token tính ngay trong trang); canh: bốn nút trong khung đầu, câu bot giữ
  `{at}`/`{broker}` ×5, renter_text 0 dòng '-', người lạ không có trang, không hex.
Kiểm ý (G10): chữ hiện trên trang, max_price qua bộ đọc công khai, trường API, màu tính so với token — không kiểm nguyên
câu ngoài hai nhãn vi mà brief đã nêu.

## 8. Đỏ / xanh trên 32860d4 (vòng 0)
Lệnh (TEMP/TMP/BOT_DB_PATH ở C:	mpf15a): `pytest tests/acceptance/ruifix15 tests/acceptance/slang/test_slang.py::test_d2_failed_translation_is_not_stored`
→ **72 đỏ / 56 xanh**. Mọi đỏ đúng lý do, mọi canh xanh:

| Mục | Đỏ | Lý do đỏ đo được | Canh xanh |
|---|---|---|---|
| 1 tiện ích /s/ | 10 + 1 (`test_slang.py:301` đã đổi) | "Sân vườn riêng"/"Có máy lọc nước" hiện chữ Việt trên trang en/ko/zh/ru; tiêu đề khối vẫn hiện | 11 |
| 2 giữ chỗ | 21 | ra 5.000.000 thay vì None; "giá 4tr, giữ chỗ 5tr" ra 5tr | 18 |
| 3 mã căn | 15 | ra 1.234.567 / 2.345.678 / 13.456.789 | 18 |
| 4 màn hỏi sau xem | 25 | không có khoá `debrief_ask_short`, `debrief_status_*`, hàm `home_status`, trường `status`; màn hiện câu dài 3 dòng ở 390px; thẻ căn không có nhãn | 9 |

Bản sửa giả (đã `git checkout --`, không commit): sửa cả 4 mục (translate lọc tiện ích, `giu\s+cho` vào nhóm cọc, bỏ số
sau từ định danh, khoá chữ + `home_status` + nhãn màu token) → ruifix15 xanh hết; chạy kèm `ruifix12`, `ruifix14`,
`ruifix7/test_rf7b_deposit.py`, `slang/test_slang.py`: 473 xanh, chỉ 2 đỏ là lỗi của chính test khối tiêu đề (chữ
"Amenities are inaccurate" của nút báo cáo) — đã sửa test sang so nút chữ riêng, chạy lại 21/21 xanh với bản sửa giả.
Bỏ riêng phần JS của bản sửa giả → 4 test màn đỏ đúng lý do (câu dài 3 dòng; không có nhãn trong thẻ).
