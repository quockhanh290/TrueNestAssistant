# KHO-V3 lượt 1: /kho giao diện v3 + câu chuyện nhiều giá (23/11/2026)

Nguồn quyết định: Khanh popup 23/11 tối VN (memory project-kholabel-scope-decision-22-11.md, câu 78, 79).
Mẫu duyệt: `ui/mock-kho-v3-2026-11-23/` (22 ảnh, `index.html`, `app.js`, `kho.css`, `README.md`) + nội dung căn
nhiều giá A1–A6 `ui/mock-kho-gia-2026-11-22/` (câu 77). Test chấp nhận: `tests/acceptance/kho_public/test_kho_v3.py`
(+ `kho_v3_node.js`), 17 đỏ / 3 xanh trước lượt này.

## 1. Phạm vi
Trang công khai `/kho` (trang chủ, danh sách, sheet lọc, chi tiết, so sánh, bốn trạng thái) đổi sang diện mạo v3, bố
cục và luồng giữ nguyên (đã duyệt K3c). Thêm phần hiện các mức giá của căn gộp. KHÔNG đổi luật kho, API ngoài một khoá
mới `broker_count`, không đổi bot.

## 2. Dữ liệu
- `db/kho_review.build_entry` thêm `entry["broker_count"]` = số broker_id khác nhau trong `unit["copies"]` (int ≥ 1).
  Không đưa broker_id, tên hay số điện thoại của môi giới khác ra entry. `/api/kho` và `/api/kho/<id>` mang khoá này
  qua `_card`/`get_entry` như mọi khoá khác.
- Đã có sẵn (đo 23/11 trên 0cb6623c): `other_prices`, `price_counts`, `suspect_prices`, `copies`, `updated_at` mới nhất.

## 3. Lớp dữ liệu JS: `KhoData.priceStory(entry, lang)`
Trả `null` khi `broker_count <= 1` và chỉ một mức giá. Ngược lại trả:
`{kind, text, prices: [{price_vnd, count, best, suspect}], listLine, suspectLine}`.
- Mức giá = `price_counts` (đã tăng dần) hoặc `[{price_vnd: entry.price_vnd, count: entry.copies}]` khi không có.
  `best` = đúng giá chính `entry.price_vnd`; `suspect` = có trong `suspect_prices`.
- `kind` và `text` (vi, nguyên văn câu 78; en/ko/zh/ru dịch, mỗi ngôn ngữ một câu khác nhau, không còn `{`):
  - `brokers_prices` (≥2 MG, ≥2 giá): "Có {n} môi giới đăng tin này ở các mức giá khác nhau. Tin có mức giá tốt nhất được chọn hiển thị."
  - `brokers_same_price` (≥2 MG, 1 giá): "Có {n} môi giới đăng tin này cùng giá."
  - `one_broker_prices` (1 MG, ≥2 giá): "Môi giới đã rao căn này ở {k} mức giá, hiện giá tốt nhất."
- `listLine` = "Còn được rao ở {các giá khác không nghi ngờ, ngăn bằng ', '}" (vi), giá viết bằng `fmtMoney(v, lang)`
  (không cách, vd "13,5tr"); `null` khi không còn giá khác thường. Giá nghi ngờ không vào `listLine`.
- `suspectLine` khi có giá nghi ngờ: "{giá} · Giá có thể sai" (vi), như mẫu A1–A6; không có thì `null`.
- Bỏ hẳn câu "Gộp từ {n} tin đăng" / "1 tin đăng" (khoá `fromPosts`, `onePost`) khỏi mọi ngôn ngữ (câu 78).

## 4. Giao diện (theo ảnh mẫu, theo `ui/mock-kho-v3-2026-11-23/kho.css` + `app.js`)
- `webapp/kho_public.py` `_ASSETS`: `/static/v3/tokens.css` thay `/static/v2/tokens.css`. Bộ màu `cl` là `:root`
  mặc định, không cần `data-palette`. Không có chọn bộ màu trên trang công khai.
- Sáng/tối: lúc khởi động đặt `data-scheme` trên `<html>` theo `prefers-color-scheme` (và nút đổi đã có); nghe
  `change` của media query khi khách chưa tự đổi. `body` có nền từ token.
- Phông: `@font-face` trong `kho.css` trỏ `/static/v2/fonts/*.woff2` có sẵn (Be Vietnam Pro, Space Grotesk;
  JetBrains Mono nếu dùng). Không CDN, không Google Fonts. Màu chỉ qua `var(--…)` có trong `v3/tokens.css` hoặc biến
  `kho.css` tự định nghĩa từ token; không mã hex, không `rgb()/hsl()` trong 4 tệp kho.
- Giữ các móc test cũ: `.hm-t`, `.hm-n`, `.group .row`, `.mk`, `.car img`, `.bar` (nút đáy), `.sheet`,
  `button.chip[data-act=sheet]`, `[data-act=d-district][data-v]`, `[data-act=d-apply]`.
- Dòng danh sách: thêm `listLine` (chữ cam như mẫu) và `suspectLine` (nhãn cảnh báo) dưới hàng 3; nhãn "Giá tốt nhất"
  cạnh giá khi `priceStory` khác null.
- Chi tiết: ảnh 4:3 bo góc trong lề trang, vuốt nhiều ảnh (chấm + "1/8"), giá to + "Giá tốt nhất"; khi có
  `priceStory`: một dòng bấm được `[data-act=prices]` "Rao ở {k} mức giá · Xem tất cả ›" mở `.sheet` liệt kê mọi mức
  giá (giá, số tin, nhãn "Giá tốt nhất" / "Giá có thể sai"), không nêu tên môi giới. Khối môi giới hiện `text` của
  `priceStory` thay câu "Gộp từ…". Câu "Yêu cầu được gửi tới mọi môi giới đang rao căn này" GIỮ NGUYÊN ở lượt này;
  câu "ghi rõ giá thấp nhất trên thị trường" chỉ thêm ở lượt 2 khi tin gửi môi giới đã đổi (câu 79), để trang
  không nói điều bot chưa làm.
- Sửa lỗi thấy trên mẫu: chi tiết không lặp tên quận ở tiêu đề và dòng địa chỉ (dòng địa chỉ = phường, quận).
- Ngang 390px không tràn ngang; bốn trạng thái (đang tải, rỗng, lỗi mạng, 429) theo ảnh 03–05.

## 5. Cổng
- `test_kho_v3.py` 20/20 xanh; `tests/acceptance/kho_public` + `tests/acceptance/kho` không thêm đỏ so với gốc
  (gốc đo trước lượt, ghi trong HANDOFF); tầng nhanh xanh. Không sửa test có sẵn.
- Quét `#[0-9a-fA-F]{3,8}` và `rgba?(` trong `webapp/static/kho/`: 0.
- Ảnh 390px sáng/tối các màn 01, 02, 07, 08 chụp bằng `KHO_SHOTS` của test trình duyệt, đặt cạnh ảnh mẫu.

## 6. Lượt 2 (chưa giao, chờ điều phối): câu 79
Tin "Xin xem" gửi môi giới thêm giá thấp nhất trên thị trường của căn, không nêu tên môi giới kia
(`renter/renter_text.py` 1131–1139 + nơi gọi); sau đó trang /kho thêm câu "Yêu cầu xem căn gửi đến môi giới sẽ ghi
rõ giá thấp nhất trên thị trường hiện có". Đụng bot khách: phải hỏi điều phối phiên nào giữ tệp.

## Ghi chú đo
Căn có ≥3 môi giới cùng bộ ảnh KHÔNG gộp (ảnh do ≥3 MG đăng bị coi là ảnh chung, same_unit COMMON_BROKERS): probe
23/11 A+B gộp 1 thẻ, thêm C cùng ảnh thành 3 thẻ riêng. Đúng luật hiện có, nhưng trên /kho khách có thể thấy một
căn 3 lần. Báo điều phối, không sửa ở lượt này.
