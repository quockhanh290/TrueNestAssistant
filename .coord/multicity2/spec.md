# MULTICITY2 — gom chữ Đà Nẵng viết cứng về cities.py (lượt 2a + 2b + 2c)

Chủ dự án quyết 11/11/2026 (popup): làm luôn mức 2, ba lượt 2a, 2b, 2c. Nhánh `multicity2`
từ main 91181d6. Kiểm kê gốc: `.coord/multicity2/inventory-2026-11-11.md`.

## 0. Một câu cho người đọc vội

Hôm nay tên 7 quận Đà Nẵng, bảng "quận nào kề quận nào", chữ Hàn/Trung/Nga của tên quận,
mã tắt `st/hc/...`, 5 nút chọn khu, câu ví dụ "2PN Sơn Trà"... được gõ tay rải rác trong 12
tệp. Sau ba lượt này, mọi thứ đó nằm trong **một** chỗ (`cities.py`, mục của Đà Nẵng); các tệp
khác hỏi `cities.py`. Với Đà Nẵng, bot và mini app **trả lời y như cũ** (cùng quận, cùng nút,
cùng mã callback, cùng điểm ghép). Thêm một thành phố mới chỉ cần đăng ký dữ liệu của nó.

## 1. Luật chung (cả ba lượt)

- L1. **Không đổi hành vi với Đà Nẵng.** Mọi giá trị mới của Đà Nẵng bằng đúng chữ đang viết
  cứng trên main 91181d6 (kể cả thứ tự). Golden `tests/acceptance/multicity1/golden_multicity1.json`
  không đổi một byte; cổng golden của multicity1 phải xanh.
- L2. **Tên hằng cũ giữ nguyên** (`parser.DISTRICTS`, `parser.DISTRICT_ALIASES`,
  `market_cells.DISTRICT_KEYS`, `utils.DISTRICT_CODES`, `locations.OLD_DISTRICTS`,
  `feat_match.ADJACENT_DISTRICTS`, `offtopic.LOCAL_DISTRICTS`, `templates_core.BUILTINS`) vì
  tệp ngoài phạm vi còn import chúng (listing_ai, client_request, db/*, feat_*). Chúng được
  **suy từ** `cities.py` cho Đà Nẵng, không gõ lại.
- L3. Tệp lượt sau không còn **chuỗi trong code** chứa tên quận Đà Nẵng, tên "Đà Nẵng"/"Da Nang"/
  "danang", "Hội An", hay nhãn `danang_old` (bốn dạng: có dấu, không dấu, gạch dưới, dính liền).
  Được phép: chú thích `#`, docstring, khối `if __name__ == "__main__":` (mẫu thử tay).
- L4. Hàm đọc theo thành phố nhận `city=cities.DEFAULT_CITY` (từ khoá). Hàm không biết thành phố
  (đọc tin tự do: offtopic, listing_codes, khối chặn tên đường của parser) dùng **hợp của mọi
  thành phố đã đăng ký**, đọc lúc gọi (đăng ký thêm/bỏ thành phố có tác dụng ngay, cache được
  nếu khoá cache là `cities.known_cities()`).
- L5. Gọi qua `cities.<tên hàm>` (import module `cities`), để test call site đọc được.
- L6. Ngoài phạm vi (2d, luồng khác giữ — KHÔNG sửa): listing_ai.py, db/descsrc.py,
  client_request.py, renter_*, demand_ai.py, webapp/share_text.py, share.py, trang /s/,
  feat_sendclient.py, concurrency.py, db/send_rules.py, db/core.py.

## 2. Lượt 2a — `cities.py` (chỉ tệp này)

Thêm hàm công khai; dữ liệu nằm trong `CITIES[code]` dưới khoá trùng tên hàm. Mọi hàm có
`city=DEFAULT_CITY`, thành phố lạ → `ValueError` (như `city_info`). Bảng trả về là **bản sao**
(sửa bản trả về không đổi registry). Thứ tự giữ như bảng dưới.

| Hàm | Kiểu trả | Đà Nẵng (= code main) | Mặc định khi thành phố không khai |
|---|---|---|---|
| `fold(value)` | str | bỏ dấu, đ→d, chữ thường; `None`→"" (đúng `_fold` hiện có; `_fold` giữ làm bí danh) | — |
| `district_slug(name)` | str | `fold`, mỗi chuỗi ký tự không phải chữ/số → `_` : `hai_chau`, `ngu_hanh_son` | — |
| `districts(city)` | tuple | 7 quận đúng thứ tự `districts` hiện có | khoá `districts` bắt buộc |
| `district_by_fold(city)` | dict fold→tên | `{"hai chau": "Hải Châu", ...}` 7 mục, thứ tự registry (= market_cells.DISTRICT_KEYS) | suy từ districts |
| `district_priority(city)` | tuple | thứ tự của parser: Sơn Trà, Hải Châu, Ngũ Hành Sơn, Liên Chiểu, Cẩm Lệ, Thanh Khê, Hòa Vang | = districts |
| `district_adjacency(city)` | dict tên→tuple | đúng bảng feat_match.py:46-54 (6 quận, Hòa Vang không có) | `{}` |
| `district_translit(city)` | dict tên→tuple | đúng bảng offtopic.py:160-167 (ko/zh/ru, 6 quận) | `{}` |
| `district_abbrev(city)` | dict mã→tên | `st, hc, nhs, lc, cl, tk` (utils.py:306-309, không có Hòa Vang) | chữ đầu mỗi từ của `fold(tên)` (`Bắc Thử`→`bt`); trùng thì thêm số 2, 3… |
| `button_districts(city)` | tuple | Hải Châu, Sơn Trà, Ngũ Hành Sơn, Thanh Khê, Cẩm Lệ | = districts |
| `example_districts(city)` | tuple | ("Sơn Trà", "Hải Châu") | (districts[0],) |
| `example_district(city, index=0)` | str | phần tử `index % len` của example_districts | — |
| `example_address(city)` | str | "The Monarchy, Sơn Trà" | districts[0] |
| `city_center_district(city)` | str/None | "Hải Châu" (client_request.py:434, dùng ở 2d) | None |
| `beach_districts(city)` | tuple | ("Sơn Trà", "Ngũ Hành Sơn") (client_request.py:564, dùng ở 2d) | () |
| `ward_origin(city)` | str | "danang_old" (nhãn `origin` trong danang_ward_map.json) | `f"{code}_old"` |
| `ward_history(city)` | dict fold→tên phường mới | {"hoa minh": "Hòa Khánh", "thuan phuoc": "Hải Châu", "tho quang": "Sơn Trà"} | {} |
| `ward_history_no_target(city)` | dict fold→quận | {"hoa lien": "Hòa Vang"} | {} |
| `neighbour_places(city)` | tuple | ("Hội An",) — nơi gần, khách hay nhắc, không phải quận | () |
| `fixed_places(city)` | dict fold→{district, ward} | {"hoang sa": {"district": "Sơn Trà", "ward": "Sơn Trà"}} | {} |
| `city_name_forms(city)` | tuple | aliases + "thanh pho " + alias: ("da nang", "thanh pho da nang") | suy từ aliases |
| `all_folded_districts()` | frozenset | fold mọi quận của mọi thành phố | — |
| `all_folded_place_words()` | frozenset | trên + fold `neighbour_places` mọi thành phố | — |
| `all_district_translit()` | tuple | mọi chuỗi phiên âm của mọi thành phố | — |
| `all_city_aliases()` | tuple | aliases của mọi thành phố | — |

`register_city(code, *, name_vi, name_en, aliases, districts, data_dir, files, **extras)`:
`extras` chỉ nhận đúng các khoá dữ liệu ở bảng trên (`district_priority`, `district_adjacency`,
`district_translit`, `district_abbrev`, `button_districts`, `example_districts`, `example_address`,
`city_center_district`, `beach_districts`, `ward_origin`, `ward_history`,
`ward_history_no_target`, `neighbour_places`, `fixed_places`); khoá lạ → `ValueError`/`TypeError`
và không đăng ký. Giá trị nêu tên quận không thuộc `districts` của chính thành phố (nút,
ví dụ, kề, phiên âm, mã tắt, trung tâm, biển, priority) → `ValueError`, không đăng ký.
Không đổi hành vi: lượt 2a không sửa tệp nào khác.

## 3. Lượt 2b — bảng tra (parser, market_cells, utils, locations, feat_match, offtopic, listing_codes)

| Chỗ (main 91181d6) | Thay bằng |
|---|---|
| parser.py:14-26 `DISTRICTS`, `DISTRICT_ALIASES` | `DISTRICTS = list(cities.district_priority())`; `DISTRICT_ALIASES = {cities.fold(d): d for d in DISTRICTS}` (cùng thứ tự). |
| parser.py `parse_district(text)` | `parse_district(text, city=cities.DEFAULT_CITY)`: gọi `locations.guess_area(text, city=city)`; hai vòng dự phòng duyệt `district_priority(city)` và fold của nó. Thành phố khác không bao giờ trả tên quận Đà Nẵng. |
| parser.py:776, 861, 899 | `"danang_old"` → `cities.ward_origin()`; tập chặn `{"da nang", "duong da nang", ...}` → với mỗi alias trong `cities.all_city_aliases()`: alias và `"duong " + alias`, cộng `"cau", "trung tam"`; tập 899 cộng thêm `cities.all_folded_districts()` (Đà Nẵng: đúng tập cũ). |
| market_cells.py:28-36 `DISTRICT_KEYS`, `_district_key(value)` | `DISTRICT_KEYS = cities.district_by_fold()`; `_district_key(value, city=DEFAULT_CITY)` tra `cities.district_by_fold(city)`. |
| utils.py:306-309 `DISTRICT_CODES` | `DISTRICT_CODES = cities.district_abbrev()` (8 tệp feat_* import tên này — giữ). |
| locations.py:20 `OLD_DISTRICTS` | `= cities.districts()` (tuple). |
| locations.py:279/450/862/881/883 `"danang_old"` | `cities.ward_origin(city)` của thành phố đang đọc (mặc định Đà Nẵng). |
| locations.py:415 `_district_name` bỏ đuôi "da nang"/"thanh pho da nang" | bỏ đuôi theo `cities.city_name_forms(city)`. "Quận Bắc Thử, Thành phố Thử" (city giả) → "Bắc Thử". |
| locations.py:439-444 `main_units`, `hoa lien` → Hòa Vang | `cities.ward_history(city)`, `cities.ward_history_no_target(city)`. |
| locations.py:651-652 luật "Hội An hoặc Đà Nẵng" → không khu | với mỗi nơi trong `cities.neighbour_places()` (fold) và mỗi alias của thành phố: cùng mẫu `X (hoac|or) Y` hai chiều. Chỉ alias, không thêm "thanh pho …" (giữ đúng hành vi cũ). |
| locations.py:653-658 "hoang sa" → Sơn Trà | duyệt `cities.fixed_places()`: tên quận viết trong câu thắng; không có thì trả `{district, ward}` của mục. |
| locations.py `client_area_options()` | `client_area_options(city=DEFAULT_CITY)`: phường lọc theo `ward_origin(city)`, quận theo `districts(city)`. |
| feat_match.py:46-54 `ADJACENT_DISTRICTS`; `score_match` | hằng = `cities.district_adjacency()`; trong `score_match`, thành phố = `cities.clean_city(lst.get("city") or c.get("city"))`, bảng kề = `cities.district_adjacency(thành phố đó)`. Điểm +10 hàng xóm giữ nguyên. |
| offtopic.py:5 `_DISTRICTS` (kể cả "hoi an"), 128 `_DISTRICT_WORD`, 160-168 `LOCAL_DISTRICTS`, `_LOCAL_DISTRICT_RE` | `LOCAL_DISTRICTS = cities.district_translit()` (listing_ai dùng — giữ). Nhận biết "có nhắc khu" trong `_has_demand` dùng `cities.all_folded_place_words()` và `cities.all_district_translit()`, dựng regex lúc gọi (cache theo `known_cities()`). |
| listing_codes.py:369 mountain bỏ `{"son tra", "ngu hanh son"}` | bỏ khi chữ khớp nằm trong `cities.all_folded_districts()` (Đà Nẵng: giao của bí danh núi với tên quận đúng là hai chữ đó). |

Luật giữ hành vi Đà Nẵng (đo trên main, test canh xanh): parse_district 8 câu mẫu; `_district_name`
"Quận Hải Châu, Đà Nẵng"→Hải Châu; area_levels hoa minh/thuan phuoc/tho quang/hoa lien; "hoang sa"
→ Sơn Trà/Sơn Trà; "Hội An or Đà Nẵng" → không khu; client_area_options 7 quận + 15 phường;
điểm ghép cùng quận > quận kề > quận xa (36 > 27 > 18); offtopic "thời tiết Sơn Trà/hai chau/Hội An/선짜"
không phải lạc đề; "view Ngũ Hành Sơn" không thành view núi.

## 4. Lượt 2c — chữ và nút (feat_clients, feat_intake, feat_listings, templates_core, pages-forms.js, + webapp/server.py)

| Chỗ (main 91181d6) | Thay bằng |
|---|---|
| feat_clients.py:467, 634, 823, 1053, 1457 câu "vd: … Sơn Trà …" | ghép `cities.example_district()` **lúc dựng câu** (trong hàm). Đà Nẵng ra đúng câu cũ. |
| feat_clients.py:780-782 năm nút khu; 793-795 bảng mã→tên | hàm mới `req_area_choices(city=DEFAULT_CITY) -> list[(nhãn, mã)]` = `[(d, cities.district_slug(d)) for d in cities.button_districts(city)]`; `req_area_label(code, city=DEFAULT_CITY) -> str|None` (mã lạ, "any" → None). Handler `clients:reqarea:` dùng hai hàm này. Mã callback Đà Nẵng giữ `hai_chau, son_tra, ngu_hanh_son, thanh_khe, cam_le` (nút trong tin cũ vẫn bấm được). |
| feat_intake.py:2752, 3715 "VD: Hải Châu"; 5349 "VD: Sơn Trà" | `cities.example_district(index=1)` cho hai câu đầu, `cities.example_district()` cho câu sau (Đà Nẵng ra đúng chữ cũ). |
| feat_listings.py:1037 `_EDIT_QUESTION["location"]`, 1187 lỗi `_validate_edit` | `cities.example_address()`. Chú ý câu 1037 còn `{pn}` cho `.format` sau: ghép chuỗi, đừng để f-string nuốt `{pn}`. |
| templates_core.py:14, 17 "ở Đà Nẵng" / "in Da Nang" | hàm `builtin_templates(city=DEFAULT_CITY) -> dict` dựng BUILTINS với `city_info(city)["name_vi"/"name_en"]`; `BUILTINS = builtin_templates()`. `find()` không đổi. |
| pages-forms.js:26 mảng `DISTRICTS` dự phòng | đọc `document.querySelector('meta[name="tn-districts"]')`, `JSON.parse` trong try/catch, lỗi → `[]`. Không còn tên quận viết trong JS. |
| webapp/server.py `_v2` (trang /v2) | hàm `v2_city_meta(city=DEFAULT_CITY) -> str` trả `<meta name="tn-districts" content="…">` (JSON danh sách `cities.districts(city)`, `html.escape` với quote); `_v2` chèn trước `</head>`. Đây là tệp thêm ngoài danh sách đề bài (cần để "lấy từ meta máy chủ"); chỉ đụng `_v2` + hàm mới. |

Luật giữ hành vi Đà Nẵng: câu ví dụ vẫn nêu Sơn Trà/Hải Châu như cũ; greeting vi chứa "Đà Nẵng", en
chứa "Da Nang", giữ `{client_name}`, `{broker_name}`; nút khu đúng 5 nút, đúng thứ tự, đúng mã.

## 5. Test chấp nhận — `tests/acceptance/multicity2/`

- `mc2_common.py`: neo giá trị Đà Nẵng chép tay từ main 91181d6 (không đọc lại cities.py), thành
  phố giả `thuthu` (3 quận Bắc Thử / Nam Thử / Tây Thử, dữ liệu catalogue tối thiểu trong tmp),
  bộ quét nguồn (tokenize + AST: bỏ chú thích, docstring, khối `__main__`; JS bỏ `//` và `/* */`).
- `test_mc2_a_cities.py` (2a), `test_mc2_b_lookup.py` (2b), `test_mc2_c_text.py` (2c): chạy song
  song được; b và c chỉ phụ thuộc 2a. Mỗi tệp: phần mới (đỏ trên main) + phần canh (xanh trên main).
- Cổng golden: `test_guard_golden_gate_of_multicity1_still_green` chạy lại đúng các test golden
  của `tests/acceptance/multicity1/test_multicity1.py` trong tiến trình riêng; thêm sha256 tệp golden.
- Không viết lại test để cho xanh. Test sai thì báo điều phối.

## 6. Nhãn

- Đã xác minh (đọc code main 91181d6 + chạy đo trong pytest): mọi giá trị ở bảng mục 2; số đếm quét
  nguồn trên main: parser 51, market_cells 21, utils 12, locations 39, feat_match 48, offtopic 20,
  listing_codes 2, feat_clients 40, feat_intake 6, feat_listings 4, templates_core 4, pages-forms.js 7
  (đơn vị: cặp dòng×chữ khớp); điểm ghép 36/27/18; client_area_options 15 phường.
- Suy luận: `server.py` là chỗ hợp lý nhất cho meta (đã có bước viết lại index.html trong `_v2`).
- Chưa ai kiểm: chữ phường/đường/công trình cứng ngoài danh sách (Mỹ Khê, Hòa Khánh trong regex
  khác); handler Telegram thật của feat_clients/feat_intake với thành phố khác (môi giới chưa có
  cột thành phố — câu ví dụ hiện luôn theo DEFAULT_CITY); tệp 2d.

## 7. Trạng thái test trên main 91181d6 (đo 11/11, `pytest tests/acceptance/multicity2 -n 2`, 168 s)
- test_mc2_a_cities.py: 27 test — 24 đỏ (22 failed + 2 error ở fixture đăng ký thành phố giả) / 3 xanh (registry 7 quận, sha256 golden, cổng golden multicity1 chạy lại: 8 passed).
- test_mc2_b_lookup.py: 38 test — 15 đỏ (9 failed + 6 error) / 23 xanh (hằng cũ + hành vi Đà Nẵng + bộ quét).
- test_mc2_c_text.py: 20 test — 17 đỏ (14 failed + 3 error) / 3 xanh (bộ quét JS, câu ví dụ địa chỉ, câu chào).
- Cổng golden chạy riêng ~160 s; một lần chạy dưới xdist trước khi tách biến môi trường PYTEST_*/BOT_DB_PATH đã đỏ không rõ lý do (không lặp lại sau đó) — thiếu bằng chứng, theo dõi.
