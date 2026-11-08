# SWIPEFIX — vuốt cạnh trái để quay lại bị giật (Opus, vòng 0, 08/11/2026)

Lỗi Khanh báo (iPhone, Telegram, 08/11): vuốt từ cạnh trái để quay lại bị giật, cả bốn kiểu:
(1) chớp cả màn, (2) trang trước nhảy vị trí cuộn, (3) ảnh/danh sách nháy như tải lại,
(4) như có hai hiệu ứng trượt chồng nhau.

Test chấp nhận: `tests/acceptance/swipefix/` (8 test; trên main dc25b5d: 3 đỏ, 5 xanh làm hàng rào).
Chạy: `LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/swipefix -q -p no:cacheprovider`.
Cách đo: máy chủ thật (DEV_MODE), JS v2 thật trong Chromium 390x844 có cảm ứng; ngón tay giả
là TouchEvent thật, mỗi khung một touchmove; một vòng requestAnimationFrame ghi lại từng khung
(vị trí trang đang trượt, nền của nó, vị trí một dòng của danh sách, độ mờ lớp phủ, độ tràn ngang,
số hiệu ứng đang chạy, số `<img>` bị tạo lại, số lượt tải ảnh).

## 1. Đường code thật sự chạy (router.js, app2.css, ui2.js, api2.js trên dc25b5d)

1. `touchstart` trong 24 px mép trái (không ở trang chính, không có sheet/ảnh lớn) → ghi điểm bắt đầu.
2. `touchmove` ngang: lần đầu gọi `showPrevious` — trang trước bỏ `hidden`, đặt
   `position:fixed; top:-scrollY; z-index:1` và lớp phủ tối `.view--swipe-preview::after`; trang hiện tại
   thêm `.view--swiping` (nền, z-index 2) và `transform: translateX(min(dx,120))`. Độ tối lớp phủ =
   `0.20 − min(dx,120)/750`. Mọi listener đều `passive: true`.
3. `touchend` với dx ≥ 60: `transition: transform 160ms`, `translateX(100%)`; sau 180 ms bỏ `.view--swiping`
   rồi `App.back()` → `history.back()`.
4. `popstate` (bất đồng bộ) → `applyPop` → `leave`, bỏ trang trên → `show()`: trả trang trước về luồng,
   bỏ lớp phủ, `scrollTo(scrollY đã lưu)`, `TrueNestUI.reloadStale`, `onShow`.
5. `reloadStale`: mọi khối `UI.load` của trang trước tải lại "yên lặng" nếu `writeVersion` đã tăng.
   `api2.js:85` tăng `writeVersion` cho **mọi** lệnh không phải GET thành công — kể cả lệnh không đổi
   gì trên trang đó (`/api/premium/request`, `/api/send/preview` mà màn Gửi gọi lúc mở). Tải lại yên lặng
   ghi đè `el.innerHTML` (ui2.js `load.run`) ⇒ mọi `<img>` bị tạo lại.

## 2. Nguyên nhân từng kiểu giật (ba nhãn)

### 2.1 Chớp màn (kiểu 1)
- **Đã xác minh (Chromium, đo theo khung):** lớp phủ tối trên trang trước đứng yên ở giá trị lúc nhấc
  tay trong suốt 160 ms trượt, rồi biến mất trong **một khung** khi đổi trang: đo bước nhảy 0,107
  (vuốt 70 px; vuốt 60 px là 0,12). Với `--c-scrim` sáng rgba(0,0,0,.35) ≈ 4% tối, tối .6 ≈ 7% tối
  bật sáng một lần = chớp nhẹ. Test `test_dim_fades_out_without_a_step` đỏ.
- **Đã xác minh không phải nguyên nhân trên Chromium:** không khung nào thiếu trang phủ màn
  (3 điểm mẫu, mọi khung), trang đang trượt giữ nền khi còn trên màn (bỏ nền lúc đã ở 390 px),
  khoảng hở giữa lúc trượt xong và lúc đổi trang = 2 khung (~33 ms) nhưng trong đó trang trước
  vẫn vẽ đúng chỗ. Test `test_every_frame_painted_and_one_motion` xanh.
- **Chưa ai kiểm (iPhone):** chớp mạnh hơn do iOS (xem 2.4) hoặc do WebKit vẽ trang vừa hết
  `display:none` chậm một khung. Không tái hiện được trên Chromium.

### 2.2 Trang trước nhảy vị trí cuộn (kiểu 2)
- **Đã xác minh không tái hiện trên Chromium:** dòng thứ 6 của danh sách ở đúng top = −4 px trong mọi
  khung từ lúc vuốt tới sau khi về, `scrollY` về đúng 900. `scrollY` được lưu đúng lúc rời (`leave()` trong
  `App.go`). Đổi `fixed → luồng thường + scrollTo` xảy ra trong cùng một task nên không có khung lệch.
  Test `test_previous_page_never_moves` xanh (hàng rào).
- **Thiếu bằng chứng:** trên iOS, tài liệu tràn ngang ở 2.4 cho phép WKWebView cuộn/nảy ngang; khi
  tràn biến mất lúc đổi trang, vị trí bị kéo về 0 — một cú nhảy. Cũng có thể iOS áp `scrollTo` cho lớp
  cuộn (tiến trình UI) chậm một khung so với nội dung. Chưa đo trên máy thật.

### 2.3 Ảnh/danh sách nháy như tải lại (kiểu 3)
- **Đã xác minh:** sau một lệnh ghi bất kỳ (đo bằng `requestPremium`, không đổi gì trên danh sách),
  quay lại làm danh sách vẽ lại toàn bộ: **24/24 `<img>` bị tạo lại, 24 lượt tải ảnh** (ảnh giả trả
  `no-store`; ảnh thật có cache thì vẫn phải giải mã lại ⇒ nháy). Nguyên nhân: `writeVersion` là một
  bộ đếm toàn cục, không biết lệnh ghi có liên quan tới trang không, và tải lại yên lặng luôn ghi đè
  `innerHTML` kể cả khi HTML mới y hệt. Test `test_unrelated_write_does_not_recreate_images` đỏ.
- **Đã xác minh:** quay lại khi KHÔNG có lệnh ghi: 0 `<img>` tạo lại, 0 lượt tải ảnh (test xanh).
- **Thiếu bằng chứng:** Khanh có làm lệnh ghi trước khi vuốt không (đổi trạng thái, Gửi — màn Gửi tự
  POST `/api/send/preview` lúc mở). Nếu không, nháy trên iPhone có thể do WebKit giải mã lại ảnh
  `loading="lazy"` của trang vừa hết `display:none` — chưa ai kiểm.

### 2.4 Hai hiệu ứng trượt chồng nhau (kiểu 4)
- **Đã xác minh:** trong lúc vuốt và lúc trượt ra, trang đang trượt nằm trong luồng tài liệu với
  `transform`, nên tài liệu rộng hơn màn **19 → 390 px** (đo mọi khung). Không có `overflow-x` chặn ở
  html/body/.app. Listener `passive` không chặn được cử chỉ gốc. Test
  `test_no_horizontal_overflow_while_swiping` đỏ.
- **Thiếu bằng chứng:** trên iOS, tài liệu cuộn ngang được + cùng ngón tay đang kéo ngang ⇒ UIScrollView
  của WKWebView có thể kéo/nảy (rubber-band) cả trang — chuyển động thứ hai chồng lên chuyển động của
  mình, và bật về khi nhấc tay.
- **Chưa ai kiểm:** Telegram iOS có bật cử chỉ back gốc của WKWebView
  (`allowsBackForwardNavigationGestures`) hay cử chỉ vuốt cạnh của chính Telegram không. Tìm web không
  có nguồn xác nhận; tài liệu nghiên cứu của dự án cũng ghi mục này là chưa thử (CLAUDE.md C).
  Nếu có, hai hiệu ứng là cử chỉ gốc + vuốt tự vẽ cùng chạy, và `history.back()` có thể bị gọi hai lần.
- Chromium: chỉ một trang có `transform`, tối đa một hiệu ứng chạy mỗi khung (test xanh).

## 3. Hành vi đúng
1. Trong lúc kéo và lúc trượt, chỉ trang đang đứng di chuyển; tài liệu không bao giờ rộng hơn màn
   (≤ 1 px), không cái gì khác trên màn di chuyển.
2. Trang trước đứng yên đúng vị trí cuộn cũ (±2 px) trong mọi khung, kể cả khung đổi trang.
3. Lớp phủ tối giảm dần theo tiến độ trượt và về 0 đúng lúc trượt xong; không bước nhảy > 0,03/khung.
4. Mọi khung có trang phủ kín màn; trang đang trượt giữ nền tới khi rời màn.
5. Quay lại không tạo lại `<img>` nào khi dữ liệu trang không đổi, dù trước đó có lệnh ghi khác;
   dữ liệu đổi thật (đánh dấu đã thuê) thì danh sách vẫn cập nhật.
6. Vuốt ngắn (< 60 px) bật về chỗ cũ, trang trước trở lại ẩn, không còn tràn ngang.

## 4. Cách sửa đề xuất (Codex/Sonnet chọn cách, test là chuẩn)
- **2.4:** chặn tràn ngang của khung trang: `overflow-x: clip` (hoặc `hidden` khi trình duyệt không có
  `clip`) trên phần tử chứa các `.view`, hoặc trượt trang hiện tại bằng một lớp `position:fixed` thay vì
  trong luồng. Không thêm màu ngoài token.
- **2.1:** đặt `transition` cho độ tối lớp phủ cùng thời lượng `var(--motion)` và đưa về 0 cùng lúc với
  `translateX(100%)`; đổi trang (bỏ trang trên, trả trang trước về luồng) ngay khi `transitionend`
  (dự phòng setTimeout), trong cùng khung; `popstate` sau đó chỉ đồng bộ ngăn xếp (không vẽ lại).
- **2.3:** tải lại yên lặng so dữ liệu (hoặc HTML) mới với lần vẽ trước; giống thì không đụng DOM.
  Tốt hơn nữa: chỉ tăng `writeVersion` cho lệnh thật sự đổi dữ liệu — nhưng test chỉ ghim kết quả
  (0 `<img>` tạo lại), không ghim cách.
- Không đổi luật 24 px / 60 px / tối đa 120 px của `docs/design/navigation-2026-10-17.md`.

## 5. Phụ thuộc
Lượt UIROW đang sửa `router.js` / `app2.css` ở cây khác (bỏ ngoại lệ trang chính, tấm che vùng an
toàn). Test SWIPEFIX không ghim phần đó: chỉ đo trang danh sách → chi tiết, không đo trang chính,
không đọc `.tn-safe-top-cover`. Ai merge sau thì chạy lại cả hai bộ test.

## 6. Thử trên iPhone (Khanh, ~1 phút) — cho các mục "chưa ai kiểm"
1. Mở mini app → Quản lý căn → cuộn xuống vài dòng → chạm một căn.
2. Đặt ngón cái sát cạnh trái, kéo **chậm** sang phải khoảng nửa màn rồi **giữ yên, chưa nhấc**.
   - Trang chỉ đi tới ~1/3 màn (120 px) rồi dừng, phía sau thấy danh sách hơi tối ⇒ chỉ có vuốt tự vẽ.
   - Trang đi theo ngón tay tới nửa màn hoặc cả màn, hoặc phía sau là ảnh chụp màn khác/không tối ⇒
     iOS/Telegram có cử chỉ quay lại riêng (chụp màn hình lúc đang giữ gửi lại).
   - Cả màn (kể cả danh sách phía sau) xê dịch/nảy ngang ⇒ đúng giả thuyết tràn ngang 2.4.
3. Nhấc tay. Danh sách có nhảy vị trí không? Ảnh có nháy không? Ghi lại.
4. Làm lại bước 1–3 nhưng trước khi vuốt **không bấm gì** trên trang chi tiết; rồi một lần bấm
   "Đổi trạng thái" (hoặc mở màn Gửi) trước khi vuốt. Nháy ảnh chỉ ở lần sau ⇒ đúng 2.3.
5. So với nút Back của Telegram (góc trên trái): nếu Back mượt mà vuốt giật ⇒ lỗi ở hiệu ứng vuốt,
   không ở đổi trang.
