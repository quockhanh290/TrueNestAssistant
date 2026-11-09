# TPLEN — bản tiếng Anh cho 8 mẫu tin nhắn dựng sẵn

Nhánh `tplen`, mốc e7a5240. Chữ duyệt: `.coord/tplen/approved-en.md` (chủ dự án duyệt 08/11).
Test chấp nhận: `tests/test_tplen.py` (Opus viết, Codex không sửa). Luật nằm hết trong
`templates_core.py`; bot (`feat_templates.py`) và web (`webapp/api_templates.py`) chỉ gọi.

## 1. Dữ liệu

- `BUILTINS[key]` giữ nguyên `label`, `title`, `content` (bản Việt, không đổi một chữ).
  Thêm `content_en` (chuỗi). Nhãn/tên mẫu vẫn tiếng Việt (người đọc là môi giới).
- Mẫu tự viết của môi giới: một ngôn ngữ như hiện nay (`lang = "vi"`), không có bản en,
  không có nút đổi. Xin bản en cho mẫu tự viết → trả bản của nó, điền theo luật vi.
- Chỗ điền mới `{property}` CHỈ dùng trong `content_en` của builtin. `_KNOWN`/`validate()`
  không đổi: mẫu tự viết vẫn không được dùng `{property}`.
- `content_en` (chép từ approved-en.md, thay chữ "apartment" chỉ căn cụ thể bằng `{property}`;
  `hen` dùng dòng "EN (chot)"; `chot` dùng "please bring your passport"):
  - chao: `Hi {client_name}! I'm {broker_name}, a rental agent in Da Nang. What kind of place are you looking for? Could you tell me the number of bedrooms, the area and your approximate budget so I can shortlist suitable apartments?`
  - baogia: `The {bedrooms} {property} in {district} is {price}/month. When would you like to view it, {client_name}? I'll arrange it with the landlord.`
  - hen: `Could I show you the {property} in {district} at {time} on {date}, {client_name}? If that time isn't convenient, please let me know another time.`
  - thuongluong: `The landlord's current price is {price}/month. I'll talk to the landlord to try for a better rate for you, {client_name}, and let you know as soon as I hear back.`
  - sauxem: `How did you find the {bedrooms} {property} in {district} you viewed the other day, {client_name}? If anything wasn't quite right, let me know and I'll look for something closer to what you want.`
  - chot: `To hold the {bedrooms} {property} in {district} at {price}/month, please pay a deposit of [deposit amount] and tell me your expected move-in date, {client_name}. On the day we sign the contract, please bring your passport.`
  - dathue: `I'm sorry {client_name}, the {bedrooms} {property} in {district} has just been rented. I have a few similar ones - shall I send them over for you to look at?`
  - imlang: `Hi {client_name}, are you still looking for a place? If your needs have changed (area, budget, move-in date), message me and I'll find you new options.`
  - Chữ chung chung không chỉ căn cụ thể giữ nguyên chữ duyệt: chao "suitable apartments",
    imlang "a place", dathue "similar ones".

## 2. `find(broker_id, key, lang="vi")` và `render(content, broker, client=None, listing=None, lang="vi")`

- `find` builtin: `content` = bản theo `lang` (`"en"` → `content_en`, khác → bản vi); thêm
  `lang` (ngôn ngữ thật của nội dung trả về) và `langs = ["vi", "en"]`. Mẫu tự viết:
  `lang = "vi"`, `langs = ["vi"]`. `lang` lạ (ko/zh/ru/None/"xx") → xử như mặc định (mục 4).
- `render(..., lang="vi")` y hệt hôm nay (chốt hồi quy: 8 chuỗi của test_tplfix không đổi).
- `render(..., lang="en")`, giá trị điền:

| chỗ | có dữ liệu | thiếu |
|---|---|---|
| `{client_name}` | tên khách nguyên văn | bỏ cùng dấu `, ` hoặc khoảng trắng đứng ngay trước: "Hi!" / "view it?" / "for you, and let" / "I'm sorry, the" / "Hi, are you". Không bao giờ ra "anh/chị". |
| `{broker_name}` | display_name, rồi username | "I'm {broker_name}, " → "I'm " ⇒ "I'm a rental agent in Da Nang." |
| `{bedrooms}` | `N-bedroom` (1 → "1-bedroom") | `[bedrooms]` |
| `{property}` | theo `parsed.property_type` (mã trong `data/listing_codes.json`): apartment→apartment, house→house, villa→villa, studio→studio, room→room; mã khác (commercial) hoặc không có → `place` | `place` |
| `{district}` | `db.post_lang.fold_place_name(district)` (luật bài đăng ngoại ngữ 30/10: "Sơn Trà"→"Son Tra") | `[area]` |
| `{price}` | `VND 12M` (chủ dự án 08/11) — lấy số từ `money.format_vnd` (cùng làm tròn 1 chữ số), đổi "tr"→"M", "," → ".", đặt "VND " phía trước: 12.000.000→"VND 12M", 12.500.000→"VND 12.5M", 800.000→"VND 800k"; ra "VND 12M/month" | `[price]` |
| `{time}` / `{date}` | (không có nguồn) | `[time]` / `[date]` |

- Studio: `bedrooms == 0` hoặc `property_type == "studio"` → cụm là "studio" (không "0-bedroom",
  không "studio studio"); `room` → "room" không kèm số phòng ngủ. Khi đó `{bedrooms}` rỗng và
  không để lại hai khoảng trắng.
- Kết quả en không còn ký tự tiếng Việt có dấu khi tên người là chữ không dấu (tên người giữ
  nguyên văn, không bỏ dấu tên người). Không còn `{...}`, không còn "[giá]" "[khu vực]"
  "[số phòng]" "[giờ]" "[ngày]" "[tiền cọc]". Không khoảng trắng trước `, . ? !`, không hai
  khoảng trắng liền.
- `blanks()` không đổi; chỗ trống en: `[bedrooms] [area] [price] [time] [date] [deposit amount]`.
- Không viết hoa đại từ ở bản en (luật "anh/chị" đầu câu chỉ cho vi).

## 3. Bot = web

- Hàm chung: `templates_core.fill(broker_id, key, client_id=None, listing_id=None, lang=None)`
  → `{"template", "lang", "langs", "filled", "blanks"}` (gọi `resolve_context` + `find` + `render`).
  Bot và API chỉ gọi hàm này, không tự chọn ngôn ngữ.
- API: `GET /api/templates?client_id=&listing_id=&lang=` → `list_templates_api(broker_id,
  client_id=None, listing_id=None, lang=None)`; mỗi item thêm `lang`, `langs`; `content`,
  `filled`, `blanks` theo `lang` của item. Mẫu tự viết luôn `lang="vi"`.
- Bot: callback `tpl:use:{key}@{client_id}~{lang}` (dài nhất ~44 byte < 64); không có `~lang` →
  mặc định mục 4. Màn mẫu builtin có nút đổi: đang en → nút callback `...~vi`
  ("🇻🇳 Tiếng Việt"); đang vi → `...~en` ("🇬🇧 English"). Mẫu tự viết không có nút này.
  Danh sách mẫu (`_tpl_list_send`) giữ callback cũ (không `~`).
- Mini app: chi tiết mẫu builtin có nút đổi VI/EN (gọi lại API với `lang`); không lưu dữ liệu
  nghiệp vụ. Cần mẫu duyệt trước khi code giao diện (lượt (ii), mục 6).
- Đường cũ không `lang` giữ nguyên chuỗi (test_tplfix xanh).

## 4. Ngôn ngữ mặc định — ĐÃ DUYỆT (chủ dự án 08/11, phương án A)

- `lang` tường minh (vi/en) luôn thắng.
- Không có `lang`: mở từ một khách → `send_rules.send_language(client)` (luật dùng chung với
  Gửi khách): en/ko/zh/ru → en; vi, chưa lưu, hoặc không có khách → vi. `lang` lạ xử như không có.
- Luôn có nút đổi VI/EN ở mẫu dựng sẵn (bot và mini app); mẫu tự viết luôn vi, không nút.
- Luật này nằm trong `templates_core.fill`; bot (callback không `~lang`) và API (không `?lang=`)
  không tự chọn.
- Test: `test_default_language_follows_saved_client_language` (en/ko/zh/ru/vi/chưa lưu, bot + API
  + fill), `test_explicit_language_beats_saved_language`, `test_no_client_opens_vietnamese_with_switch`.

## 5. Chỗ khác so với approved-en.md và các điểm đã giữ
- **Chỗ đổi duy nhất so với approved-en.md: dạng giá.** Chữ duyệt giữ `{price}/month`; giá trị
  điền là "VND 12M" (chủ dự án gõ "Vnd 12m/month", chuẩn hoá thành "VND 12M/month").
  approved-en.md không sửa.
- Giữ (chủ dự án 08/11): `commercial` → "place"; chữ chung chung ("suitable apartments",
  "a place", "similar ones") giữ nguyên; tên người giữ nguyên văn, có dấu.

## 6. Chia lượt code
- (i) Ngay: máy chủ + bot + API — `templates_core` (dữ liệu, `find`/`render`/`fill`),
  `feat_templates` (callback `~lang`, nút đổi), `webapp/api_templates` + route `?lang=`.
  Cổng: test_tplen + test_tplfix xanh.
- (ii) Sau khi chủ dự án duyệt mẫu: nút đổi VI/EN ở chi tiết mẫu trên mini app
  (`webapp/static/v2/pages-tools.js`, `api2.js` thêm tham số `lang`). Không code giao diện trước
  khi có mẫu duyệt.

## Cổng kiểm
- `pytest tests/test_tplen.py tests/test_tplfix.py` xanh; mọi test nhắc tệp đã sửa (R26).
- Tìm `content_en` chỉ trong `templates_core.py` (bot/web không chép chữ).
