# UIROW — tiêu đề thanh đầu, dòng menu 52, tiêu đề nhóm một kiểu: đặc tả (Opus, vòng 0, 08/11/2026)

Gốc: main `b34f516`, cây `D:\TrueNest\TrueNestUIR` nhánh `uirow`. Quyết định: Khanh 08/11 (5 ý, mục 2).
Số đo gốc: `D:\TrueNest\TrueNestAssistant\.coord\rowheight\measure.md` (bản chép DB, 430/390, inset 59+48).
Test chấp nhận: `tests/acceptance/uirow/` (R21: không sửa/bỏ/skip/xfail; test sai thì dừng, báo tệp:dòng + lý do).

    PYTHONUTF8=1 python -m pytest tests/acceptance/uirow -q -p no:cacheprovider -p no:logging

Chạy ~5-6 phút (8 lượt quét × 29 màn + 4 ca chữ dài). `UIROW_DUMP=<thư mục>` ghi số đo từng lượt ra JSON để soi
(không đổi kết quả). Kết quả trên `b34f516`: xem mục 5.

---

## 0. Giao / không giao

Giao: chỉ CSS + router của mini app môi giới v2 (`webapp/static/v2/app2.css`, `admin.css`, `router.js`,
`pages-forms.js`, `pages-hub.js` nếu cần). Không đổi API, DB, bot, trang khách `/me`, `/s/`.
Không giao: đổi chiều cao dòng căn, dòng Cần xem, dòng lịch, thẻ; đổi chữ trên màn.

## 1. Nguyên nhân đã đo (measure.md, đọc lại code `b34f516`)

- `pages-forms.js:18-23` gắn vào `body` một `div.tn-safe-top-cover`; `app2.css:11-14` cho nó `position: fixed`,
  `z-index: calc(var(--z-sticky) - 1)` = 49, cao `var(--safe-top)` = inset Telegram + inset nội dung (59+48 = 107),
  nền `--c-bg`.
- Thanh đầu `.tn-page-header` (`app2.css:42-46`) cao `max(44px, 107px)`, đệm trên 59 → tiêu đề nằm ở y≈71-95,
  **trong** vùng cover. Header là phần tử tĩnh không z-index → cover vẽ đè. Không inset thì cover cao 0, tiêu đề hiện.
- Trang chính: `router.js:55` gắn `view--no-header`, `router.js:62` bỏ chèn header khi `path === '/'`;
  route `/` có tiêu đề rỗng (`pages-hub.js:70`).
- Dòng menu: `.tn-row` `min-height: var(--tap)` = 44 (`app2.css:292`), đệm 7/7 → 1 hàng chữ = 44, có dòng phụ = 50.
  Hub ép `height:52px;min-height:52px` + đệm 6/6 (`app2.css:736-737`).
- Tiêu đề nhóm: `.tn-sec` 16px/600 `--c-section-title` (`app2.css:265`); hub đè 13px/500 `--c-muted` (`app2.css:734`).

## 2. Hành vi phải có (mỗi ý ↔ test)

### 2.1 Tiêu đề thanh đầu luôn nhìn thấy (ý 1)
Trên mọi màn có `[data-page-header]` (29 màn ở mục 4, kể cả `/` sau ý 2), ở 430 và 390, tối và sáng, có inset
59+48 và không inset: `document.elementFromPoint(tâm của .tn-page-header__title)` trả về chính tiêu đề hoặc con
của nó. Cover vẫn phải che nội dung cuộn dưới nút Telegram (lý do nó tồn tại) — cách sửa tự chọn (ví dụ header
nằm trên cover theo z-index, hoặc cover chỉ cao phần `--tg-safe-area-inset-top`), miễn không đổi vị trí tiêu đề.
Test: `test_header_title_is_the_topmost_element_on_every_screen[*]`, `test_header_title_colour_differs_from_background[*]`.

### 2.2 Trang chính có tiêu đề "TrueNest" (ý 2)
`/` có đúng một `[data-page-header]` là con đầu của view, chữ `TrueNest`, dùng `.tn-page-header__title`; bỏ ngoại
lệ `router.js:55,62` (view `/` không còn `view--no-header`). Cùng kiểu với màn khác: chiều cao header, cỡ/đậm/họ
phông/màu tiêu đề bằng đúng `/settings` trong cùng cấu hình. Trang chính vẫn vừa một màn hình (CLAUDE.md): đáy dòng
điều hướng cuối ≤ 844 ở 390×844 có inset (dữ liệu thử: 2 dòng Hôm nay, 1 khách, 5 dòng điều hướng).
Test: `test_hub_has_truenest_header_like_every_other_screen[*]`, `test_hub_still_fits_one_screen_with_its_header`.

### 2.3 Dòng menu cao tối thiểu 52 (ý 3)
TRONG phạm vi (selector test: `.tn-row, .adm-row--single, .tn-page--hub .tn-cr` trừ các loại NGOÀI):
| Loại | Ở đâu (dữ liệu thử) | Hôm nay |
|---|---|---|
| `.tn-row` mọi biến thể: `--icon`, `--nav`, `--plain`, `--av`, `--tip`, `.tn-row` trong `.tn-rowx` (trừ lưới thông số chi tiết căn) | hub, Cài đặt, Hồ sơ, Thông báo, Công cụ, Mẫu tin, Hướng dẫn, Khách, chi tiết khách, Bài đăng, Dashboard, Khách hợp với căn | 44 / 50 / 66 / 99 (hub 52 ép cứng) |
| `.tn-row.adm-row--single` | 4 màn cấu hình admin | 44 (54 khi giá trị xuống 2 hàng) |
| `.tn-cr` ở hub (dòng khách cần căn) | `/` | 52 ép cứng |

NGOÀI phạm vi (giữ nguyên, test bắt hồi quy): `.tn-lr` dòng căn (min 120, đệm 14/14), `.cx-row` Cần xem (min 64,
đệm 10/10, đo 84), `.tn-cr.tn-who` đầu màn Căn hợp với khách (min 64, đo 72), `.tn-row--time` dòng lịch (min 56),
`.tn-r` dòng liên hệ trong chi tiết căn (min 52, đệm 8/8, đo 52/56/52/52/52). **Khanh 08/11: lưới thông số trong chi tiết căn GIỮ 44** (bảng dữ liệu, không phải dòng menu): các `.tn-row` nằm trong cụm `.tn-rows` đứng ngay sau `.tn-subhead` (Vị trí / Điều kiện thuê / Chi phí hằng tháng, `pages-listings.js:503`) — min 44, đệm 7/7, đo 11 dòng × 44. Giữ cấu trúc `.tn-subhead + .tn-rows` (test nhận diện lưới bằng nó). Cũng ngoài: thẻ `.tn-card*`, ô `.tn-tile`,
nút, `.tn-rowx` (khung bọc — dòng `.tn-row` bên trong thì TRONG).

Luật: mọi dòng TRONG cao ≥ 52 (dung sai 0,5). Dòng chỉ có **một hàng chữ** và không có phần tử không-chữ nào
cao hơn 40 px thì cao **đúng 52**. Hàng chữ = các khung chữ nhìn thấy trong dòng gom theo tâm dọc cách nhau > 8 px
(nhãn + giá trị + huy hiệu cùng hàng tính là một). Chữ dài thì dòng tự cao thêm: không `height` cố định trên
`.tn-row`/`.tn-cr`/`.adm-row--single` (bỏ `app2.css:736-737`), không cắt chữ (scrollHeight ≤ clientHeight + 1,
mọi khung chữ nằm trong dòng). Ô xem trước cố ý cắt bằng `line-clamp`/`overflow:hidden` (ví dụ đoạn trích mẫu tin,
giá trị admin 2 hàng `admin.css:8`) không tính là dòng cắt chữ. Ca chữ dài: test thay nhãn của dòng đầu tiên trên
`/` (`.tn-row--nav`), `/settings`, `/admin/broker`, `/profile` bằng câu ~100 ký tự ở 390 → dòng phải > 62 và chứa
trọn chữ (hub hôm nay bị ép 52 → đỏ). Lưới thông số chi tiết căn không đổi (Khanh 08/11).
Test: `test_menu_rows_are_at_least_52_and_one_line_rows_exactly_52[*]`, `test_menu_rows_never_clip_their_text[*]`,
`test_long_label_makes_the_row_taller_not_cut[*]`, `test_no_fixed_52_height_left_on_menu_rows`,
`test_rows_outside_scope_keep_their_height[*]`.

### 2.4 Tiêu đề nhóm một kiểu (ý 4)
Mọi `.tn-sec` nhìn thấy trên mọi màn, kể cả hub: 16px, 600, màu = `var(--c-section-title)` của theme đang chạy (test
đọc màu này bằng một phần tử dò), cùng một họ phông. Bỏ `app2.css:734` (13px/500 `--c-muted`); khoảng cách lề của
hub tự chỉnh để vẫn vừa một màn hình (2.2). `.tn-sec__n` (số đếm nhỏ bên trong) không phải tiêu đề, giữ nguyên.
Test: `test_every_section_title_is_16_600_main_text_colour[*]`.

### 2.5 Luật CLAUDE.md giữ nguyên (ý 5)
Không mã hex `#[0-9a-fA-F]{3,6}` trong tệp giao diện v2 ngoài `tokens.css` (hôm nay 0); không lớp tabbar/bottom-nav/
fab; không `.crumb` khi chạy trong Telegram; BackButton Telegram ẩn ở hub, hiện ở màn con.
Test: `test_no_hex_colour_outside_tokens`, `test_no_tab_bar_fab_or_drawn_back_button`,
`test_telegram_back_button_not_a_drawn_crumb[*]`.

## 3. Cách test dựng (để người code chạy lại đúng)

- Máy chủ thật `webapp/server.py` (`Server` + `Handler`) chạy trong luồng, cổng 0, trên SQLite tạm (Harness của
  `tests/acceptance/multi/mt_harness.py`), không bao giờ `broker_bot.db`. initData ký thật bằng token thử (như
  `measure.py`), vì màn admin từ chối `?demo=1`; `config.ADMIN_TELEGRAM_ID` = môi giới thử.
- Dữ liệu: 1 môi giới Premium, 3 căn đăng + 1 căn nháp thiếu 2 trường (Cần xem), 1 khách 2PN Sơn Trà ≤15tr,
  1 lịch xem ngày mai. Không gắn ảnh (ảnh khiến máy chủ gọi api.telegram.org); vì vậy màn Căn hợp với khách không có
  dòng `.tn-lr` — `.tn-lr` được giữ bằng `/listings`.
- Stub Telegram cùng dạng `.coord/rowheight/stub.js`: `safeAreaInset.top` 59 + `contentSafeAreaInset.top` 48 ("inset")
  hoặc 0 + 0 ("none"), `colorScheme` theo cấu hình. Chromium 430×844 và 390×844, `is_mobile`.
- Mỗi cấu hình (430/390 × tối/sáng × inset/none = 8) quét 29 màn một lần, chờ hết khung "Đang tải".

## 4. Màn quét
`/`, `/admin`, `/admin/broker|renter|money|system|log`, `/canxem`, `/listings`, `/listings/<căn>`,
`/listings/<căn>/clients|post`, `/clients`, `/clients/<khách>`, `/clients/<khách>/matches`, `/profile`,
`/profile/notifications`, `/settings`, `/settings/post`, `/dashboard`, `/viewings`, `/deals`, `/shares`, `/tools`,
`/tools/templates|marketing`, `/help`, `/xbroker`, `/send/clients`. Ngoài: `/me` (trang khách thuê, khung riêng).

## 5. Kết quả trên `b34f516` (đo khi viết test)

67 test: **34 đỏ, 33 xanh**, 5 phút 20 giây (lượt chạy cuối, sau quyết định Khanh 08/11 giữ 44 cho lưới thông số). Đỏ đúng lý do:
| Test | Số đỏ | Lý do đo được |
|---|---|---|
| `test_header_title_is_the_topmost_element_on_every_screen` | 8/8 | có inset: 28/28 màn "title covered by DIV.tn-safe-top-cover" + `/` không có header; không inset: chỉ `/` thiếu header |
| `test_hub_has_truenest_header_like_every_other_screen` | 8/8 | `/` không có `[data-page-header]` |
| `test_menu_rows_are_at_least_52_and_one_line_rows_exactly_52` | 8/8 | 66/92 dòng: 44 (1 hàng) và 50 (2 hàng) |
| `test_long_label_makes_the_row_taller_not_cut[/ .tn-row--nav]` | 1/4 | hub ép `height:52px`, chữ dài tràn khỏi dòng |
| `test_no_fixed_52_height_left_on_menu_rows` | 1 | `app2.css:736` |
| `test_every_section_title_is_16_600_main_text_colour` | 8/8 | 3/35 tiêu đề hub 13px/500 màu `--c-muted` |
Xanh (mốc phải giữ): màu tiêu đề ≠ trong suốt (8), hub vừa 1 màn (đáy dòng cuối 633 ≤ 844), chữ dài ở `/settings`,
`/admin/broker`, `/profile` (3), không cắt chữ (8), dòng ngoài phạm vi giữ chiều cao, kể cả lưới thông số 11 × 44 (8), không hex, không tab/FAB,
không crumb + BackButton ẩn ở hub (2), danh sách màn (1).

## 6. Chưa kiểm / cần máy thật
- Telegram thật iOS/Android: inset thật có đúng 59+48 không, tiêu đề hiện giữa hai nút Telegram (CLAUDE.md mục C).
- Test không chụp ảnh; người code chụp 390 tối/sáng hub + Cài đặt + chi tiết căn trước khi nộp.
