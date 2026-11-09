# TPLEN phần 2 — nút đổi VI | EN ở chi tiết mẫu tin nhắn (mini app môi giới)

Nhánh `tplen2-0911`, gốc main b183050. Phần 1 (355b811, `.coord/tplen/spec.md`) đã làm máy chủ,
bot và `GET /api/templates?lang=`. Mẫu duyệt: **phương án B** (chủ dự án duyệt 09/11), bản chép ở
`.coord/tplen2/mock/` (`b.html`, `tplen.js`, `tplen.css`, ảnh `b-sang|toi-default|manual|none.png`;
`b.html` trỏ tới `tokens.css` và `mock.css` theo đường dẫn của thư mục `UI/` ở cây chính, nên mở
bản chép sẽ thiếu kiểu — xem ảnh).
**Câu tiếng Việt trong mẫu là câu agent tự điền ("Dạ căn 2 phòng ngủ ... 12 triệu"), không phải
câu thật.** Câu thật là kết quả `templates_core.render(..., lang="vi")` (ví dụ "Dạ căn 2PN ở Sơn
Trà giá 12tr/tháng ạ. ..."); giao diện chỉ hiện `item.filled` của máy chủ, không tự viết câu.

Test chấp nhận (Opus viết, Codex không sửa, không skip/xfail):
- `tests/test_tplen2_api.py` — máy chủ: trường ngôn ngữ trong `context`, một luật mặc định cho
  bot + API + `fill()`.
- `tests/acceptance/tplen2/test_tplen2_ui.py` — mini app thật trong Chromium 390x844 với máy chủ
  thật (harness `tests/acceptance/multi/mt_harness.py`).

## 1. Máy chủ (`templates_core.py`, `webapp/api_templates.py`)

1. Hàm chung `templates_core.default_lang(client) -> "en" | "vi"`: en/ko/zh/ru → `"en"`; vi, chưa
   lưu, không có khách → `"vi"` (luật đã duyệt 08/11, tính qua `db.send_rules.send_language`).
   `fill()` gọi hàm này khi không có `lang` hợp lệ (thay cho dòng tự tính hiện nay); API cũng gọi
   đúng hàm này. Không nơi nào khác tự tính ngôn ngữ mặc định.
2. `GET /api/templates` thêm vào `context` (các trường cũ giữ nguyên):
   - `context.client.language`: ngôn ngữ đã lưu của khách (`"vi"|"en"|"ko"|"zh"|"ru"`) hoặc `null`
     (= `send_language(client)`).
   - `context.default_lang`: `default_lang(client)` (`"vi"` khi không có khách).
   - `context.lang_requested`: `"vi"|"en"` khi `?lang=` hợp lệ, ngược lại `null` (lang lạ = không có).
   Mỗi item giữ `lang`, `langs` như phần 1.
3. Bot không đổi (callback `~lang` phần 1). Bot = web: cùng khách, không chọn tay → bot, API và
   `fill()` ra cùng ngôn ngữ và cùng câu.

## 2. Mini app — chi tiết mẫu `/tools/templates/:key` (`pages-tools.js`, `api2.js`)

`API.templates(clientId, listingId, lang)` thêm tham số thứ ba (gửi `lang` chỉ khi có). Không trang
nào tự viết `fetch`.

**Mẫu có sẵn (`item.langs` có cả "vi" và "en")** — theo mẫu B:
- Thẻ câu tin có thanh trên: chữ "Ngôn ngữ tin" + hai nút `button[data-lang="vi"]` (chữ "VI") và
  `button[data-lang="en"]` (chữ "EN"), trong nhóm `role="group"`. Nút đang hiện có
  `aria-pressed="true"`, nút kia `"false"`. Nút đang bật = `item.lang` của máy chủ (không tự đoán).
- Dòng lý do dưới thẻ: phần tử `[data-lang-note]`:
  | tình huống | chữ |
  |---|---|
  | chưa chọn tay, khách lưu en | `Theo ngôn ngữ của khách (English)` |
  | chưa chọn tay, khách lưu vi | `Theo ngôn ngữ của khách (Tiếng Việt)` (theo `tplen.js` của mẫu) |
  | chưa chọn tay, khách lưu ko/zh/ru | **Cần chủ dự án quyết** (mục 5.2); test chỉ kiểm có "English" và không có "chưa có ngôn ngữ" |
  | chưa chọn tay, khách chưa có ngôn ngữ | `Khách chưa có ngôn ngữ, mặc định tiếng Việt` |
  | chưa chọn tay, chưa chọn khách | **Cần chủ dự án quyết** (mục 5.3); test chỉ kiểm có "tiếng Việt" |
  | đã chọn tay khác mặc định, khách có ngôn ngữ | `Đã chọn tay · khách dùng English · Đặt lại theo khách` |
  | đã chọn tay khác mặc định, khách không có ngôn ngữ | `Đã chọn tay · Đặt lại theo khách` |
  | đã chọn tay trùng mặc định | `Đã chọn tay` (không có nút đặt lại) |
  "Đặt lại theo khách" là `button[data-lang-reset]`.
- **1 chạm đổi:** chạm nút không bật → một lần `PF.haptic.select()` (Telegram `selectionChanged`),
  gọi lại `GET /api/templates` với `client_id`, `listing_id` hiện tại và `lang` = nút vừa chạm; khi
  về: ô câu tin = `item.filled` mới, nút bật đổi, dòng lý do đổi, khung "Còn N chỗ cần điền" tính lại.
  Chạm nút đang bật: không gọi máy chủ.
- **Đặt lại theo khách:** chạm → `selectionChanged`, gọi lại không có `lang` → câu theo
  `context.default_lang`, dòng lý do về "Theo ngôn ngữ của khách (...)".
- **Đã sửa tay trong ô rồi mới đổi ngôn ngữ / đặt lại:** hỏi `showConfirm` như khi đổi khách
  (câu: "Đổi ngôn ngữ sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục?"); không đồng ý → giữ nguyên ô
  và nút. (Luật A12: thao tác không hoàn tác được thì hỏi lại.)
- **Đổi khách (bảng "Điền cho")**: bỏ lựa chọn tay, tải lại không `lang` → ngôn ngữ mặc định của
  khách mới. Đổi căn (giữ khách): giữ lựa chọn tay (lựa chọn gắn với khách, không gắn với căn).
- **Sao chép tin / Gửi qua Telegram** (nút đáy, giữ như hiện nay): dùng đúng chữ đang trong ô, tức
  ngôn ngữ đang hiện.
- "Nội dung gốc" hiện `item.content` của ngôn ngữ đang hiện (máy chủ đã trả theo `lang`).

**Mẫu tự viết (`langs = ["vi"]`)**: không có `[data-lang]`, không có `[data-lang-note]`.

**Danh sách mẫu `/tools/templates`**: không đổi (không có nút đổi). Nút "Sao chép" trên dòng chép
câu theo ngôn ngữ mặc định của khách đang chọn (máy chủ đã làm từ phần 1).

**Lưu lựa chọn tay**: không lưu dữ liệu nghiệp vụ (A6). Chỗ lưu là **Cần chủ dự án quyết** (mục 5.1);
trong khi chờ, chỉ giữ trong bộ nhớ của màn đang mở. Không ghi câu tin vào CloudStorage,
DeviceStorage, localStorage, sessionStorage.

## 3. Bốn trạng thái của màn chi tiết

- Đang tải: khung xương hiện có (`UI.load` skeleton). Trong lúc đổi ngôn ngữ: hai nút khoá
  (`disabled` hoặc `aria-busy`), câu cũ vẫn hiện, không chạm đúp ra hai yêu cầu.
- Rỗng: khoá mẫu không tồn tại → `UI.notFoundState('templates')` (đã có).
- Lỗi mạng: lần tải đầu → `UI.errorState` + Thử lại (đã có). Lỗi mạng **khi đổi ngôn ngữ**: giữ câu
  cũ, nút bật cũ, dòng lý do cũ; `notificationOccurred('error')` + toast `UI.errorText(e)`.
- Hết phiên 401 (lần đầu hoặc khi đổi): khối "Phiên đã hết hạn" của `UI.errorState`.

## 4. Giao diện

- Màu chỉ qua biến của `tokens.css` (nút bật dùng màu nút/chip của palette như mẫu B); không mã hex
  trong `pages-tools.js`, `app2.css`. Kiểu mới đặt trong `app2.css` (không dùng `style=` có màu cứng).
- `user-select:none` chỉ trên hai nút, không trên ô câu tin.
- Không thêm thanh đáy hay nút nổi; nút đáy giữ "Sao chép tin" + "Gửi qua Telegram".
- Số chạm: đường vào màn chi tiết mẫu không đổi; đổi ngôn ngữ là thao tác trong màn (không tính chạm).

## 5. Cần chủ dự án quyết

1. **Lựa chọn tay lưu ở đâu.** Spec TPLEN chỉ nói "không lưu dữ liệu nghiệp vụ". Ba cách:
   (a) chỉ trong màn đang mở — rời màn là mất, mở lại theo khách; (b) theo từng khách, lưu tuỳ chọn
   giao diện (CloudStorage, khoá `tpl_lang:<client_id>`) — mở lại mẫu khác cho cùng khách vẫn EN/VI;
   (c) theo phiên mini app (trong bộ nhớ, mọi mẫu của cùng khách tới khi đóng app).
   **Đề xuất (a)**: đơn giản, luật "ngôn ngữ mặc định = của khách" đã đúng phần lớn trường hợp, và mẫu
   B có nút "Đặt lại theo khách" vốn ngầm định lựa chọn tay là tạm. Test hiện chỉ ghim hành vi trong
   một màn; test giữ/mất khi mở lại viết sau khi có quyết định.
2. **Chữ dòng lý do cho khách lưu ko/zh/ru** (mẫu chỉ có en). Đề xuất:
   `Theo ngôn ngữ của khách (tiếng Hàn → English)` (tiếng Trung / tiếng Nga tương tự); khi chọn tay:
   `Đã chọn tay · khách dùng tiếng Hàn · Đặt lại theo khách`.
3. **Chữ dòng lý do khi chưa chọn khách** (mẫu không có). Đề xuất: `Chưa chọn khách, mặc định tiếng Việt`.

## 6. Tệp code sẽ sửa (Codex/Sonnet)

`templates_core.py` (`default_lang`), `webapp/api_templates.py` (trường `context`),
`webapp/static/v2/api2.js` (tham số `lang`), `webapp/static/v2/pages-tools.js` (màn chi tiết),
`webapp/static/v2/app2.css` (kiểu thanh VI|EN), `docs/design/` bản đồ trang nếu ghi màn.
Không đụng: `webapp/share.py`, `/s/`, `pages-me|offers|schedule|debrief|contacts|kept.js`, `renter_*`.

## Cổng kiểm

- `pytest tests/test_tplen2_api.py tests/acceptance/tplen2 tests/test_tplen.py tests/test_tplfix.py`
  xanh; cùng mọi test nhắc tệp đã sửa (R26), có `tests/acceptance/uistates`.
- Tìm `#[0-9a-fA-F]{3,6}` trong `pages-tools.js`, `app2.css`: 0. Tìm `fetch(` trong `pages-tools.js`: 0.
- Chụp 390px sáng/tối ba trạng thái (theo khách / chọn tay / khách chưa có ngôn ngữ), đặt cạnh
  `b-*.png`; thử máy thật (Telegram iOS hoặc Android) trước khi báo xong.

## Đỏ/xanh lúc viết (main b183050, 09/11)

- `tests/test_tplen2_api.py`: 25 đỏ, 1 xanh (giữ mẫu tự viết một ngôn ngữ). Đỏ đúng lý do: thiếu
  `context.client.language` / `lang_requested` / `default_lang`, thiếu `templates_core.default_lang`.
  Ca bot = web chạy tới dòng cuối (bot, API, fill() đã khớp câu) và chỉ đỏ ở `context.default_lang`.
- `tests/acceptance/tplen2/test_tplen2_ui.py`: 16 đỏ, 3 xanh (mẫu tự viết không có nút, danh sách
  không đổi + chép theo mặc định, không mã hex/`fetch(`). Đỏ vì màn chi tiết chưa có `[data-lang]` /
  `[data-lang-note]`. Chạy ~4 phút (Chromium).

## Quyết định chủ dự án 09/11 (mục 5)

1. Lựa chọn tay chỉ nhớ trong màn đang mở; mở lại về ngôn ngữ của khách (cách a).
2. Khách lưu ko/zh/ru: dòng lý do `Theo ngôn ngữ của khách (tiếng Hàn → English)` (tiếng Trung / tiếng Nga tương tự).
3. Chưa chọn khách: `Chưa chọn khách, mặc định tiếng Việt`.
