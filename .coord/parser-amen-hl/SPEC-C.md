# Đặc tả PARSEC — việc C: tin nhiều giá (kế hoạch parser, mục 5)

Opus viết 15/11/2026. Nhánh `parsec`, worktree `D:\TrueNest\TrueNestPARSEC`. Người code KHÔNG sửa
`tests/test_parsec_acceptance.py` và `tests/fixtures/parsec_real_posts.json` (bài kiểm chấm).
Chạy kiểm: `python -m pytest tests/test_parsec_acceptance.py -q` (CHỈ qua pytest; conftest đặt DB tạm).
Cũng phải còn xanh: `tests/acceptance/intake2/test_intake2.py -k "SeveralPrices"`, `tests/test_rent_price_parser.py`,
`tests/test_editfix_price.py`, `tests/acceptance/fwdfix/test_fwdfix_r3.py`.

## 0. Luật gốc không đổi
- **Một tin là một căn** (31/10). Tin nhiều giá KHÔNG tách thành nhiều căn, chỉ cảnh báo/hỏi lại.
- **Bot = mini app**: mọi luật nằm trong hàm dùng chung ở `db/listing_rules.py`; bot (`intake/feat_intake.py`)
  và web (`webapp/api_clients_deals.py: parse_text_api`) gọi cùng hàm, không viết lại câu.
- Câu cảnh báo vẫn chứa cụm **"nhiều giá"** (bài kiểm INTAKE2 cũ dò cụm này).

## 1. Số đo gốc (15/11, đọc code + chạy hàm hiện tại, script ở scratchpad `parsec_*.py`)
- Kho RID 300 tin (`scripts/e2e/fixtures/rid_texts.json`): `has_several_prices` bắn 11 tin. Chia tay từng tin:
  nhiều căn thật 5 (tầng 4/gác lửng; P202–P602; P302/P303...; Căn P301/P501; tầng 4/5), kỳ hạn 2,
  quốc tịch 3 (expat; khách Trung Quốc; "nhận nước ngoài"), giá đêm 1. Vậy 6/11 là một căn — khớp kế hoạch.
- RID 300: `parse_price` khớp nhãn giá RID ở 280 tin (đóng băng danh sách id trong fixture để chặn hồi quy).
- Kho rộng (10.482 tin ngoài bộ giữ riêng): 337 tin nhiều giá sau bỏ trùng; "milions/millions" làm sót 3 tin
  (8 Million + 9 Milion; 15 million + "2 bedroom : 18milions" ×2). Mẫu có "deposit 6 milions" không được tính.
- Bảng giá theo loại làm giá trống: RID 4 tin + nhiều bản đăng lại cùng khuôn ("List of available apartments
  (not limited to this building): Studio < 10M | 1 Bedroom 8–15M | 2 Bedroom 10–20M"). Bảng là danh mục
  của người đăng, KHÔNG phải giá căn này → giá để trống là đúng, nhưng bot chỉ hỏi chung "Giá thuê bao nhiêu".
- Giá thuê xe máy thắng giá căn: 1/300 RID + 5 bản cùng khuôn ở kho rộng ("Rent: 6 million VND" ...
  "🏍️ Motorbikes available for rent" xuống dòng "Price: Only 1,000,000 – 1,500,000 VND/month" → lưu 1tr).
  Nguyên nhân (đọc code): `_range_is_noise`/`_vehicle_before_on_line` chỉ xét cùng dòng; chữ xe nằm ở dòng trên.

## 2. Việc THUỘC C (4 mục)
**C1. `rent_amounts` đọc thêm cách viết triệu:** `million/millions/milion/milions/mil/mln`, viết liền hoặc cách
("18milions", "9 Milion"). Giữ nguyên các luật bỏ qua (cọc, phí, điện nước, /người...). Không đổi `parse_price`.

**C2. Cảnh báo nhiều giá nói rõ loại.** Thêm `listing_rules.several_prices_kind(text) -> str`:
- `""` khi `has_several_prices(text)` sai.
- `"gia_dem"`: có giá theo đêm/ngày (`/night`, `/day`, `per night`, `daily`, `theo ngày`, `/đêm`...).
- `"quoc_tich"`: giá gắn với loại khách (nước ngoài, `khách nn`, expat/expatriates, foreigners, Chinese/Korean
  tenants, khách Việt/Vietnamese tenants).
- `"ky_han"`: giá gắn với kỳ hạn (ngắn hạn/dài hạn, hợp đồng N tháng/1 năm, short-term, 1-year lease,
  "1–6 months", "over 6 months", "6 months or longer").
- `"nhieu_can"`: các giá gắn với các căn/phòng khác nhau (mã phòng P202, tầng/floor/gác lửng, Unit 01/02,
  "căn mặt tiền / căn phía sau", danh sách studio/1PN/2PN mỗi loại một giá).
- `"khong_ro"`: nhiều giá mà không có dấu hiệu nào ở trên.
Dấu hiệu phải nằm **cùng dòng hoặc cùng đoạn với một trong các giá** (không lấy chữ rải rác cả bài, ví dụ
"phù hợp khách nước ngoài" ở phần mô tả không biến tin nhiều căn thành quốc tịch). Thứ tự ưu tiên khi nhiều
dấu hiệu: gia_dem > quoc_tich > ky_han > nhieu_can > khong_ro.

`several_prices_notice(text)` giữ chữ ký, trả câu theo loại (đều có "nhiều giá"):
- nhieu_can: bài có vẻ gồm nhiều căn; em lưu thành MỘT tin; kiểm giá của căn này, căn khác đăng riêng từng căn.
- ky_han: giá khác nhau theo kỳ hạn thuê; kiểm giá đã lưu là kỳ hạn nào. Không nhắc quốc tịch.
- quoc_tich: giá khác nhau theo khách Việt/khách nước ngoài (quốc tịch); kiểm giá đã lưu. Không nhắc kỳ hạn.
- gia_dem: bài có giá theo đêm/ngày; giá lưu phải là giá tháng.
- khong_ro: hỏi đúng ý kế hoạch: nhiều giá này theo kỳ hạn, theo loại căn hay theo quốc tịch khách?
Câu cụ thể do người code viết; bài kiểm chỉ dò ý (từ khoá), và năm câu phải khác nhau.

**C3. Bảng giá theo loại làm giá trống → hỏi rõ.** Thêm `listing_rules.price_table_question(text) -> str`:
- `""` khi `parse_price(text)` đọc được giá, hoặc bài không có bảng giá theo loại.
- Bảng giá theo loại = ít nhất 2 loại căn khác nhau (studio, 1BR/1 Bedroom/1PN, 2BR...), mỗi loại kèm một số
  tiền hoặc khoảng giá (`< 10M`, `8–15M`, `10–20M`).
- Trả một câu hỏi (kết thúc bằng "?") nói bài có bảng giá theo loại căn, nêu các loại đọc được (ví dụ Studio,
  1 Bedroom), em không lấy bảng đó làm giá căn này, hỏi giá thuê tháng của căn này.
- KHÔNG đoán giá từ bảng: `parse_price` vẫn trả None cho các tin này.
- Bot: khi bot hỏi giá còn thiếu cho tin này, câu hỏi kèm câu trên. Web: thêm vào `notices` của `parse_text_api`.

**C4. Giá thuê xe máy không thắng giá căn.** Trong `parse_price`, một số tiền thuộc dòng/khối giới thiệu xe
(dòng có motorbike/scooter/xe máy ngay phía trên, không có số tiền, rồi dòng "Price: ...") không phải giá căn.
Kết quả: ba tin thật trong bài kiểm trả đúng giá căn (6tr, 6,5tr, 10tr). Không đổi thứ tự chọn giá khác.

## 3. KHÔNG làm trong C
- Tách một tin thành nhiều căn, hay hỏi "tách không" (luật 31/10).
- Chọn giá nào trong tin nhiều giá (giữ cách chọn hiện có; chỉ đổi câu cảnh báo).
- Đoán giá từ bảng theo loại, từ nhãn huy hiệu `₫x - 55` của RID.
- Tin bán (ví dụ "HƠN 6ty có VILLA" làm giá 6 tỷ ở RID grp:28761940736792794) — đã có bộ lọc bán, ngoài C.
- **Phát hiện mới, chưa có trong kế hoạch (để điều phối/Khanh quyết, không code):** giá ngày thắng giá tháng
  khi tin có cả hai, ví dụ grp:28515733538080183 "Daily: 4 million VND/day • Monthly: 25 million" → lưu 4tr;
  `rent_amounts` cũng đếm cả giá /day vì `_RENT_SKIP_AFTER` không khớp " vnd/day". Mới thấy 2 tin, chưa đo đủ.
- Ngôn ngữ khác en/vi; tiện ích (việc A), điểm nổi bật (việc B).

## 4. Bài kiểm chấp nhận (`tests/test_parsec_acceptance.py`)
Tin thật: RID đọc thẳng từ `scripts/e2e/fixtures/rid_texts.json`; tin kho rộng chép vào
`tests/fixtures/parsec_real_posts.json` (SĐT đã che, 0 dãy ≥9 chữ số liền, đều NGOÀI bộ giữ riêng
holdout_en/vi). Fixture cũng đóng băng 280 id RID giá đúng và 11 id RID có cảnh báo (15/11).
- C1: 3 tin "milions/millions" → bắn cảnh báo; tin "deposit 6 milions" không tính cọc.
- C2: 6 nhiều căn, 5 kỳ hạn, 4 quốc tịch, 2 giá đêm, 1 không rõ (en + vi) → đúng loại, câu đúng ý.
- C3: 4 tin RID + 2 tin kho rộng → câu hỏi đúng ý, giá vẫn None; tin có giá → "".
- C4: 3 tin xe máy → giá căn.
- Bot = web: bot (tay dán + forward) và `parse_text_api` đều đưa đúng câu của hàm chung; vẫn MỘT tin.
- Chặn hồi quy: 280 tin RID giá đúng vẫn đúng; tập cảnh báo RID vẫn đúng 11 id; tin 1 giá RID có loại "".
Hoàn thành khi cả tệp xanh và các bài kiểm cũ ở đầu tệp này còn xanh.

## 5. Trạng thái bài kiểm lúc giao (15/11, cây main 03781835)
21 test. Xanh sẵn (chặn hồi quy, phải còn xanh): cọc "deposit 6 milions" không tính; giá không đoán từ bảng;
280 tin RID giá đúng; tập 11 cảnh báo RID. Còn lại đỏ đúng lý do: thiếu `several_prices_kind` /
`price_table_question`, `rent_amounts` sót 9.0 và 18.0, giá xe máy 1tr thay vì giá căn, câu cảnh báo chung cũ
không mang ý loại. Không có lỗi import.
