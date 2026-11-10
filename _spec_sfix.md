# SFIX — dọn trang khách công khai /s/ sau SLANG2 (đặc tả vòng 0, 09/11/2026)

Bài kiểm chấp nhận: `tests/acceptance/sfix/` (Codex không sửa, R21). Mẫu đo: `HEAD 9eeda8c` (= main, đã có
SLANG2). Đo bằng Chromium thật khổ 390×844 qua route `webapp/server.py` (`sfix_harness.measure`), chữ đọc
từ HTML máy chủ trả về. Bài đỏ đánh `xfail(strict=True, reason="SFIX Qn ...")`; bài đối chứng xanh ngay.

## 1. Hiện trạng đo được (main 9eeda8c)

| Mục | Số đo trên main | Giữ / bỏ |
|---|---|---|
| Q1 | en/ko/zh: khối giá chi tiết là **một nút** `12.5M ₫` / `1,250만 ₫` / `1250万 ₫` cỡ **34px** (Space Grotesk), `/ month` 13px. vi: `12,5` 34px · `triệu` 18px · `/ tháng` 13px | Giữ |
| Q2 | `_insight_badge` ru: n = 1, 21, 101 → `объявлений` (sai, phải `объявления`); 2, 5, 11, 12, 22, 25, 111 đúng. Trang mẫu (10 tin so sánh) đúng sẵn | Giữ, luật khác đề bài (mục 2) |
| Q3 | Trang ko 3 căn: `/개월` hiện **6 lần** (phí quản lý `500,000 ₫/개월`); tiền thuê dùng `/월`; cọc `2 개월` | Giữ |
| Q4 | Cả 5 nút đổi ngôn ngữ: phông đầu tiên **JetBrains Mono** (`--t-mono-sm`); chữ thân trang Be Vietnam Pro | Giữ |
| Q5 | Số giá nằm trong **2 khung**: `.pstrip` nền xanh 16% bo 14px, bên trong `article.card-b` nền surface bo 20px (sáng và tối như nhau). Lần đo đầu ra 1 khung là **lỗi công cụ** (màu `color-mix` trả dạng `color(srgb … / a)`, bộ đọc chỉ hiểu `rgba`) — đã sửa bộ đọc rồi đo lại | Giữ |
| Q6 | Trang chi tiết vi/en: **1** ô icon rỗng — dòng Nội thất/Furnishing trỏ `#i-a-sofa`, sprite không có symbol này (các dòng khác đủ) | Giữ |
| Q7 | Tên căn 17 chữ "Hilltop Riverside" ở 390px: ru hiện **102/123px** cạnh huy hiệu "Не подтверждено" 132px; **vi cũng bị cắt 117/123px** cạnh "Chưa xác nhận" 117px; en/ko/zh không cắt | Giữ, mở rộng sang vi |

## 2. Luật từng mục và quyết định

**Q1 — giá lớn ở chi tiết en/ko/zh (chủ dự án quyết 09/11).** Số + đơn vị triệu (`12.5M`, `1,250만`,
`1250万`) nằm trong **một nút chữ**, cỡ chữ giá lớn như số vi (34px, Space Grotesk); `₫` và `/ month`
cỡ nhỏ, không lớn hơn chữ đơn vị của vi (`triệu` 18px). Không có `₫` trong nút số. Không đổi: dòng danh
sách, ô so sánh, chuỗi `share._price_text` (vẫn `12.5M ₫ / month` — test SLANG2FIX chỉ đòi số và M liền
nhau, `₫` được ở nút khác: đã đọc `test_slang2_fix.py`, regex `\d{GAP}+M(?={GAP}?₫)` cho phép ranh giới
nút giữa `M` và `₫` → **không mâu thuẫn**). ru giữ `12,5` · `млн ₫` như hiện tại; vi giữ nguyên.
Tệp: `webapp/share.py` (`_detail`, nhánh `GLUED_RENT`), có thể thêm một hàm thuần trong `share_text.py`
trả (số+triệu, phần nhỏ). CSS chỉ dùng lớp có sẵn `.price .u` / `.price__per` nếu đủ.

**Q2 — ru "На основе N объявлений".** Giới từ `на основе` đòi **sinh cách**, nên dạng đúng là
1/21/31/101 → `объявления`, mọi số khác (kể cả 2–4, 22, 11–14) → `объявлений` ("на основе двадцати двух
объявлений"). Đề bài ghi dạng chủ cách (21 → объявление, 22 → объявления) — **sai với câu này**; đặc tả
chốt sinh cách, giữ nguyên câu. Dùng `post_template._ru_count_form(n, ("объявления", "объявлений"))`
(dạng 2 phần tử của chính hàm đó). Hiện tại chỉ sai ở n tận cùng 1 (trừ 11). Tệp: `webapp/share_text.py`
(khoá ru `market_based_on` + chỗ format), `webapp/share.py::_insight_badge`. Nếu chủ dự án muốn dạng
chủ cách thì phải đổi câu (vd `Объявлений поблизости: {n}`) — hỏi, không tự làm.

**Q3 — ko giá theo tháng.** Chuẩn: **giá mỗi tháng viết `/월`** (đã dùng cho tiền thuê `unit_month`),
**số tháng (thời hạn) viết `개월`** (cọc `2 개월`, thuê tối thiểu `6 개월`). Phí quản lý hiện ghép
`"/" + month_word` → `500,000 ₫/개월` (bảng mục 4 của `_spec_slang2.md` ghi dạng này nhưng chính mục 5 của
nó để `/개월` ngoài phạm vi). Sửa: hậu tố phí tháng dùng một khoá riêng "mỗi tháng" (ko `월`, các ngôn
ngữ khác giữ đúng chữ hiện ra: vi `tháng`, en `month`, zh `个月`, ru `месяц`) — không đổi `month_word`.
Tệp: `share.py::_facts` (dòng `mgmt_fee`), `share_text.py`. Chỉ ko đổi chữ; zh `₫/个月` cạnh tiền thuê
`/ 月` là cùng dạng lệch, ghi ngoài phạm vi (mục 4).

**Q4 — nút đổi ngôn ngữ.** Phông chữ thường `--f-body` (Be Vietnam Pro), không phải `--t-mono-sm`
(JetBrains Mono chỉ cho số mono nhỏ). Cỡ giữ 12–13px; dùng token có sẵn (vd `--t-meta` hoặc
`--t-badge`). Tệp: `webapp/static/v2/renter.css` dòng `.langsw .lang` (lớp chỉ có trên /s/).

**Q5 — khối giá không lồng thẻ.** Giữa số giá lớn và `<body>` tối đa **một** phần tử vẽ khung (nền
không trong suốt, viền hoặc bóng): thẻ chi tiết. `.pstrip` bỏ nền tô + bo góc riêng; giá đặt phẳng
trong thẻ, tách bằng khoảng trắng (viền hay bóng cũng tính là khung). Màu chữ giá giữ `--acc-blue`. Kiểm cả sáng và tối. Tệp: `renter.css` (`.pstrip`; lớp chỉ có trên /s/).

**Q6 — ô icon dòng Nội thất.** `_info_blocks` dùng `a:sofa` nhưng sprite không có `i-a-sofa` → ô nền
xám trống. Luật: mỗi dòng chi tiết hoặc không có ô icon, hoặc ô có `<use>` trỏ tới symbol có trên
trang. Cách sửa đề xuất: thêm symbol `i-a-sofa` nét đơn sắc (cùng kiểu 24×24 stroke) vào sprite
`share.py`. Tệp: `webapp/share.py`.

**Q7 — tên căn bị cắt cạnh huy hiệu (ru, và cả vi theo số đo).** Luật: ở 390px, mọi dòng danh sách hiện **trọn** tên căn
(`scrollWidth ≤ clientWidth`), huy hiệu không bị cắt, không chồng lên tên, dòng không tràn ngang.
Cách: cho tên xuống dòng (tối đa 2 dòng) hoặc đưa huy hiệu xuống hàng dưới khi hẹp — Codex chọn, test
không ghim bố cục. Tệp: `renter.css` (`.lrow__l1`, `.lrow__side`; lớp chỉ có trên /s/ — grep
`webapp/static`: không tệp JS nào dùng), có thể `share.py::_compact_card`.

Mọi mục: màu chỉ qua token, không hex; không đụng `tokens.css`, `app2.css`, trang mini app.

## 3. Bài kiểm (tests/acceptance/sfix/test_sfix.py)
| Mục | Bài đỏ (xfail strict) | Đối chứng xanh |
|---|---|---|
| Q1 | `test_q1_detail_price_big_number_small_dong[en,ko,zh]` | `test_q1_vi_price_block_unchanged`, `test_q1_price_number_keeps_number_font[*]` |
| Q2 | `test_q2_ru_market_line_count_form[1,21,101]` | `[2,5,11,12,22,25,111]`, `test_q2_ru_market_line_on_page_agrees` |
| Q3 | `test_q3_ko_per_month_is_wol` | `test_q3_ko_durations_and_rent_unchanged` |
| Q4 | `test_q4_language_switch_uses_text_font` | (Q1 phông số) |
| Q5 | `test_q5_price_not_boxed_inside_card[light,dark]` | — |
| Q6 | `test_q6_every_detail_row_icon_resolves[vi,en]` | `test_q6_furnishing_row_still_shown` |
| Q7 | `test_q7_list_title_readable_next_to_chip[ru,vi]` | `test_q7_other_languages_rows_whole[en,ko,zh]` |
Phép đột biến: `tests/acceptance/sfix/MUTATIONS.md`. Bộ SLANG2 + SLANG phải vẫn xanh.

## 4. Ngoài phạm vi
- zh phí tháng `₫/个月` cạnh tiền thuê `/ 月` (cùng họ Q3, chưa ai quyết).
- en `Based on 1 nearby listings` (n = 1; trang chỉ hiện từ 5 tin).
- Dòng danh sách / ô so sánh en/ko/zh vẫn một nút `12.5M ₫` cỡ vừa (Q1 chỉ khối giá lớn).
- Chưa thử Telegram thật / iPhone (mục C CLAUDE.md).
