# Đặc tả UIFORM-24-11: sửa lỗi bố cục form v3 (Sửa căn) — 24/11/2026

Nguồn: ảnh Khanh chụp trên iPhone, màn Sửa căn trên staging (main ee901628). Điều phối duyệt hướng 24/11: mục 4 theo đề xuất, mục 3 không sửa.
Test chấp nhận: `tests/test_v3_uiform.py` (19+ test; trên ee901628 đỏ 16, xanh 4 là GUARD). Rà soát mọi màn: `C:\tmp\uiform\audit\all.txt` (32 màn × sáng/tối, ảnh cùng thư mục).

## 1. Đã đo (không phải phỏng đoán)
| # | Lỗi | Gốc (đã đọc code) | Số đo ở 390px |
|---|---|---|---|
| 1a | Câu gợi ý quận bị ép | `pages-forms-listing.js:452` đặt `<p class="tn-fr__hint">` làm con flex của `.tn-chips` (`app2.css:288` = flex, cuộn ngang, không xuống dòng) | rộng 33px, cao 176px, 11 dòng |
| 1b | Chip quận tràn | cùng hàng, không `flex-wrap` | scrollW 731 / clientW 362; 4 chip có mép phải 454–729 > 390 |
| 1c | Chip quận trông như chữ trơn | dùng `UI.chip` → `.tn-chip` v2: nền = nền cha, viền 0 (chip form v3 là `.v3-pol .tn-fr .seg button.v3-chip`, `v3.css:608`) | nền chip (251,250,246) = nền cha |
| 2 | Hàng thiếu làm ô chọn lệch | `.tn-fr.is-missing` (`app2.css:882`): `border-left:3px` + nền hồng ôm cả ô; viền trái bo nên cụt | ô chọn left 33 / rộng 327 so với hàng thường 30 / 330; 9 hàng bị ảnh hưởng |
| 3 | "Đã gồm" hai lần | KHÔNG lỗi: hai trường khác nhau (Đơn vị điện, Đơn vị nước), tùy chọn từ `data/listing_codes.json`. **Không sửa.** Ghi nhận: JSON ghi "Theo người", `db/listing_rules.py:571` ghi "Theo đầu người" — lệch nhãn, ngoài phạm vi | — |
| 4 | Nút đáy khoá nhạt | khoá có chủ đích (`forms.js:790`: `requireChange`/`mainDisabled`); màu = `--c-primary-disabled` = primary 45% trộn surface, chữ `--c-on-primary-disabled` | tương phản chữ/nền 2,0 (cl sáng), 2,92 (clm), 2,19 (clo), 2,16 (clb); tối 2,54 / 4,5+ (clm đạt) / 3,34 / 3,02. Nút bật 5,06 sáng / 5,95 tối đạt |
| 5 | Nhóm dòng công cụ dính danh sách (Quản lý căn, Khanh chụp iOS tối) | `pages-listings.js:213` bọc hai dòng trong `<div data-lnav>`; luật khoảng hở giữa khối liền kề (`app2.css:367-373`) chỉ áp cho con trực tiếp `.tn-rows`/`.tn-list`…, không áp cho `div` bọc | hở đo được 0px (sáng và tối), chuẩn nhóm `--s-3` = 12px |
Lỗi cùng loại ở màn khác: chip quận và hàng thiếu chỉ ở Sửa căn; nút khoá kém ở 6 màn (Sửa căn, Thêm căn, Sửa khách, Sửa hồ sơ, Thêm mẫu, Sửa mẫu) — cùng một token nên sửa một chỗ. Chưa đo: trạng thái thiếu của khách/deal/lịch xem, bàn phím mở, màn Quản trị, Thêm căn khi đổi loại nhà.

## 2. Hợp đồng sửa
1. **Hàng chip quận**: câu gợi ý ở dòng riêng, chiếm hết chiều rộng khung (≥ 200px, ≤ 60px cao); hàng chip `flex-wrap` xuống dòng, không cuộn ngang, không chip nào vượt mép phải 382px ở 390px. Chip dùng kiểu chip form v3 (nền khác nền cha hoặc có viền, bo tròn, cao ≥ 32px, tối thiểu 44px vùng chạm quanh theo luật hiện có). Thuộc tính `data-district-pick` và luồng chọn quận giữ nguyên (không đổi logic).
2. **Hàng thiếu**: bỏ `padding-left` và `border-left` của `.tn-fr.is-missing`; ô điều khiển trong hàng thiếu có left/width Y HỆT hàng thường. Cách nhận biết "thiếu" giữ lại bằng nhãn "Còn thiếu" + màu nhãn + (tuỳ chọn) thanh dọc đặt NGOÀI luồng bố cục (pseudo-element absolute trong lề khung, đủ cao bằng hàng, không bo cụt). Nền hồng ôm ô chọn bỏ. Màu chỉ qua token (`--st-attn-*`).
3. **Nút đáy khoá** (`actionbar__btn--main:disabled`, token `--c-primary-disabled`/`--c-on-primary-disabled` trong `v3.css:24` và `share3.css:19`): nền trung tính (`--b-surface-2` hoặc tương đương) + chữ muted, đo ≥ 4,5 ở cả 4 bộ `cl`,`clm`,`clo`,`clb` × sáng/tối; vẫn khác rõ nút bật. Không dùng `opacity`. Chạy lại `ui/mock-v3-hybrid-2026-11-16/contrast.py` (hoặc cặp mới đưa vào đó) và ghi số mới vào CLAUDE.md mục "Độ tương phản đã đo" qua điều phối.
4. **Không làm**: không đổi tùy chọn điện/nước, không đổi logic form, không thêm màu ngoài `tokens.css`, không sửa v2 ngoài chỗ v3 chia sẻ CSS buộc phải sửa (nếu sửa `app2.css` dùng chung phải chứng minh v2 không đổi: v2 còn 12 route admin).
5. Tệp được sửa: `webapp/static/v3/pages-forms-listing.js` (hàm `bindDistrictChips`), `webapp/static/v3/v3.css` (lớp mới/ghi đè trong phạm vi form v3), `webapp/static/v3/tokens.css` hoặc nơi định nghĩa token nút khoá (`v3.css:24`, `share3.css:19`). Tránh `webapp/static/v2/*` nếu ghi đè bằng v3.css được.

6. **Khoảng hở nhóm** (lỗi 5): `[data-lnav]` hở tới khối kế >= `--s-3` (12px) bằng token, sáng + tối (test `test_listings_tool_rows_have_standard_gap_above_list`); sửa gốc (margin của wrapper hoặc bỏ wrapper). Cùng kiểu đã xác nhận bằng ảnh: `/tools/templates/new` thẻ `.tn-fg` dính thẻ `.v3-ins` (hở 0px; test `test_template_new_cards_have_standard_gap`). Ứng viên chưa xác nhận (chỉ ghi báo cáo, KHÔNG sửa lượt này): `/listings` `.v3-lhead→.v3-chips` và `.v3-cnt→.v3-foot`; `/tools/templates/<id>/edit` `.v3-prevtxt→.v3-prev__bad`; `/clients/<id>/edit` `.v3-notes→.v3-dup__b`; `/listings/new|edit` `.v3-dtp--date→button.tn-btn--soft`; `/` `header→.tn-page--hub`. Danh sách đủ: C:/tmp/uiform/audit2/g.txt.

## 3. Nghiệm thu
- `python -m pytest tests/test_v3_uiform.py` xanh 18/18.
- Tầng nhanh theo CLAUDE.md + `tests/test_v3_n1.py`, `n2`, `n3`, `n5`, `test_v3_qa1.py`, `test_v3_qa2.py` không đỏ mới; `tests/test_v3_forms*` nếu có.
- Quét hex: `#[0-9a-fA-F]{3,6}` ngoài `tokens.css` không thêm dòng mới; `window.Telegram` / `location.search` / `fetch(` không thêm ngoài lớp bọc.
- Ảnh 390px trước/sau, sáng + tối, mỗi màn một ảnh: Sửa căn thiếu quận, Thêm căn (nút khoá).
- Thử Telegram Web (staging) trước khi báo xong.
