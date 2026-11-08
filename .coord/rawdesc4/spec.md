# RAWDESC4 — "Bỏ dịch, máy nhận tiện ích" (đặc tả Opus 08/11/2026, nền main dc25b5d, nhánh `rawdesc4`, cây D:\TrueNest\TrueNestRD4)

Quyết định Khanh 08/11: tin TIẾNG VIỆT giữ nguyên đường RAWDESC3 (AI trích + máy kiểm + máy ghép nhãn). Tin KHÔNG
phải tiếng Việt KHÔNG đi qua AI: máy dò tiện ích bằng bảng từ cố định đã có, rồi ghép đúng dạng nhãn RAWDESC3
("Tiện ích: … Trong căn: … Ngoài ra: …"). Không dịch, không câu tự do, không gọi API.

Lý do (holdout-3, `.coord/rawdesc/holdout-3/verdict.md`, ngoài cây): cổng máy sạch 3/3, nhưng khâu AI dịch tin
tiếng Anh sai nghĩa cứng 1–3/60 ("3 deep soaking tubs" → "ba phòng", "ward committee" → "tổ dân phố",
"business travelers" → "công tác viên"), mềm 6–7/60, giữ đủ tiện ích nổi bật chỉ 80–85%.

Test chấp nhận: `tests/acceptance/rawdesc4/` (66 test). Coder KHÔNG sửa thư mục đó (R21).
Lệnh: `LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/rawdesc4 tests/acceptance/rawdesc3 tests/acceptance/rawdesc -q -p no:cacheprovider`

## 0. Đo trước (08/11, trên dc25b5d)
- **Bảng từ ĐÃ CÓ, dùng lại, không viết bảng thứ hai (R24):** `data/listing_aliases.json` qua `listing_codes.py`
  (`ALIASES["amenities"]`, `match_field("view"|"furnishing"|"pet_policy", text)`), nhãn trong `data/listing_codes.json`.
  Mục `amenities` có 18 mã (pool, gym, parking, elevator, security, balcony, rooftop_terrace, garden, washing_machine,
  dryer, laundry_service, kitchen, ac, wifi, cleaning, bathtub, bbq, spa_sauna); `pet_policy` đã có luật phủ định
  ("no pets", "not allowed", "không nuôi" thắng "pet friendly"); `furnishing` đã tách "unfurnished"/"semi".
  Các bảng khác KHÔNG dùng: `parser._HIGHLIGHT_PATTERNS` (chỉ tiếng Việt bỏ dấu), `client_request` dòng 783 (khách
  thuê), `webapp/share._AMENITY_WORDS` (icon), `rawdesc._CONCEPTS` (kiểm vi↔quote của RAWDESC3, giữ nguyên).
- **Chỗ bảng có sẵn không dùng nguyên được** (máy phải bọc, không sửa bảng): mẫu `washer` không có ranh giới
  ("dishwasher" → máy giặt); `pools?` khớp "pool table"; `car ?park` ăn mất "parking" trong "car parking"; không có
  phủ định cho tiện ích ("No elevator"); không phân biệt "gần gym" với "có gym"; nhãn hiển thị phóng đại cho mô tả
  ("Wifi mạnh", "Bếp đầy đủ", "An ninh 24/7" từ chữ "camera", "Máy giặt riêng" từ "washer", jacuzzi → "Xông hơi/spa").
- **Phân biệt ngôn ngữ hiện có:** `rawdesc._has_vi_marks` (từng câu, chỉ cho vi của AI); `db/post_lang.detect_language`
  (vi khi ≥ 20% từ có dấu tiếng Việt); `renter_rules.detect_language` (một ký tự có dấu là vi). Đo trên 60 tin holdout-3:
  ngưỡng 20% xếp 11 tin là vi, trong đó 4 tin là THÂN TIẾNG ANH dưới dòng tiêu đề Marketplace tiếng Việt hoặc tên đường
  có dấu (#6 0,23; #46 0,27; #47 0,24; #55 0,31) → sẽ lại đi AI dịch. Tin tiếng Việt thật thấp nhất 0,47 (#43).
  Tin #39 chữ "𝗖𝗛𝗢 𝗧𝗛𝗨𝗘̂" (phông toán học) chỉ đọc được sau NFKC.

## 1. Phạm vi
Chỉ `db/rawdesc.py`. Không đổi prompt, không đổi `check_features`/`compose_description`/`quote_in_source`, không
đổi bảng `data/listing_*.json`, không đổi schema, không đụng `webapp/static`, bot, web API.

## 2. Chọn đường
### 2.1 Một hàm
`is_vietnamese(source) -> bool` trong `db/rawdesc.py`: NFKC văn bản, đếm từ chữ bằng `post_lang._LETTER_WORD`,
đếm từ có dấu bằng `post_lang.vietnamese_word_count`; vi khi có ít nhất một từ và tỉ lệ ≥ `VI_SHARE = 0.4`.
Rỗng / không có chữ → False. Dùng lại hàm đếm của `post_lang`, không viết bảng dấu mới.
Kết quả trên holdout-3 (test `test_holdout3_routes_measured_on_the_spec`): AI = #2, 3, 39, 41, 42, 43 (6 tin);
máy = 54 tin, gồm #6, 46, 47, 55 (Anh dưới tiêu đề Việt), #20 (post_lang gọi "ru"), #49 (song ngữ Việt + Anh, 0,32).
Tin tiếng Việt KHÔNG dấu đi đường máy — bảng từ có cả mẫu tiếng Việt bỏ dấu ("ho boi", "thang may") nên vẫn nhận được.
Tin ko/zh/ru đi đường máy; bảng không có từ các tiếng đó → thường rỗng (đúng ý: không dịch).
### 2.2 Thứ tự trong `draft_from_source` (chữ ký và các `kind` cũ giữ nguyên; thêm khoá `route`)
1. `DESC_AI` tắt → `off` (cả hai đường; công tắc chung giữ nguyên).
2. `has_source` sai → `no_source`.
3. `source = source_text(raw)`; **`is_vietnamese(source)` gọi qua biến toàn cục của module lúc chạy** (test cũ
   thay hàm này bằng `lambda: True` để giữ đường AI — xem §7).
4. Không vi → ĐƯỜNG MÁY: `compose_description(machine_features(source))`; có chữ → `{"ok": True, "kind": "ok",
   "text", "route": "machine"}`; rỗng → `{"ok": False, "kind": "empty", "text": "", "route": "machine"}`.
   Không cần `ANTHROPIC_API_KEY`, không xét trần `DESC_AI_DAILY_CAP`, không gọi `desc_ai`, KHÔNG ghi dòng
   `desc_ai_calls` (bảng đó là nhật ký cuộc gọi AI; ghi vào sẽ ăn trần ngày của tin tiếng Việt).
5. Vi → đường RAWDESC3 y như cũ (`no_key` → `cap` → `call_model` → `check_features` → `compose_description`), thêm
   `"route": "ai"` vào kết quả `ok`/`empty`.
Ghi vào căn: `autofill_if_empty`/`refresh_if_ai`/nút Viết lại/điền bù không đổi; chữ của đường máy vẫn đánh dấu
`description_source='ai'` (máy viết, không phải môi giới) để Q2/Q3 RAWDESC chạy như cũ. Vì không có dòng
`desc_ai_calls`, điền tự động có thể chạy lại đường máy cho cùng nguồn — rẻ, kết quả tất định.

## 3. Bảng nhãn của đường máy (`machine_features(source) -> list[dict]`)
Mỗi phần tử `{"vi", "group", "rank", "pos", "code"}`; `group` 1/2/3 như RAWDESC3, `rank` = thứ tự dòng trong bảng.
Nhãn là cụm cố định, viết thường, KHÔNG lấy nhãn hiển thị của `listing_codes.json` (phóng đại, §0).

| Nhóm | Thứ tự | Mã nguồn (bảng có sẵn) | Điều kiện trên chữ khớp (đã bỏ dấu) | Nhãn |
|---|---|---|---|---|
| 1 Tiện ích | 1 | amenities.pool | | hồ bơi |
| | 2 | amenities.gym | | gym |
| | 3 | amenities.spa_sauna | sauna / xong hoi / steam | xông hơi |
| | 4 | amenities.spa_sauna | jacuzzi | jacuzzi |
| | 5 | amenities.spa_sauna | spa | spa |
| | 6 | amenities.elevator | | thang máy |
| | 7 | amenities.parking | | chỗ đậu xe |
| | 8 | amenities.bbq | | khu BBQ |
| | 9 | amenities.rooftop_terrace | roof / san thuong (KHÔNG "terrace", "san phoi") | sân thượng |
| | 10 | amenities.garden | garden / san vuon | sân vườn |
| | 11 | amenities.garden | yard / san truoc | sân |
| | 12 | amenities.security | camera / cctv | camera an ninh |
| | 13 | amenities.security | guard / bao ve | bảo vệ |
| | 14 | amenities.security | security / an ninh | an ninh |
| 2 Trong căn | 15 | amenities.balcony | | ban công |
| | 16 | amenities.bathtub | | bồn tắm |
| | 17 | amenities.washing_machine | | máy giặt |
| | 18 | amenities.dryer | | máy sấy |
| | 19 | match_field("furnishing") = full | | nội thất đầy đủ |
| | 20 | match_field("furnishing") = basic | | nội thất cơ bản |
| 3 Ngoài ra | 21–30 | match_field("view") = sea, river, city, mountain, bridge, park_garden, pool, lake, street, panorama | | view biển, view sông, view thành phố, view núi, view cầu, view công viên/cây xanh, view hồ bơi, view hồ, view đường phố, view toàn cảnh |
| | 31 | match_field("pet_policy") = allowed | | cho nuôi thú cưng |
| | 32 | amenities.cleaning | | dọn phòng |
| | 33 | amenities.laundry_service | | dịch vụ giặt |

- Cố ý KHÔNG viết: `kitchen`, `ac`, `wifi` (gần như tin nào cũng có; vẫn nằm ở ô Tiện ích), `terrace` đứng một mình
  (không chắc là sân thượng), `pet_policy` = not_allowed / small_only, `furnishing` = empty, mọi câu phủ định.
- Q1 RAWDESC3 vẫn áp dụng: CÓ nêu lại tiện ích đã có ở ô Tiện ích; máy không lọc theo `amenities`.
- Mỗi nhãn tối đa một lần. Sắp theo (nhóm, thứ tự bảng) — thứ tự trong tin KHÔNG có ý nghĩa.
- Furnishing có cả full lẫn basic trong một tin → không ghi dòng nội thất nào.
- Ghép bằng `compose_description` của RAWDESC3 (một câu mỗi nhóm, ≤ 400 ký tự, bớt từ cuối). Không có giới hạn số
  nhãn riêng (bảng tối đa ~33 nhãn ngắn; trần 400 lo phần còn lại).
- Không dò được gì → text "" → `kind="empty"`, không gọi AI bù.

## 4. Luật dò (áp cho các mã `amenities`; view/furnishing/pet dùng nguyên `match_field` vì đã có luật riêng)
Văn bản: NFKC rồi `listing_codes._fold` (bỏ dấu, chữ thường, giữ vị trí).
1. **Nguyên từ:** mỗi mẫu của `ALIASES["amenities"][code]` bọc `(?<![a-z0-9])(?:mẫu)(?![a-z0-9])` (cùng kỹ thuật
   nhánh view của `match_field`). "dishwasher" ≠ máy giặt; "carpool" ≠ hồ bơi; "liftgate" ≠ thang máy; "car parking"
   vẫn ra chỗ đậu xe (mẫu "parking" khớp ở vị trí sau).
2. **Phủ định (cùng mệnh đề):** mệnh đề cắt bởi xuống dòng . ; | , • ! ?. Bỏ lần khớp nếu ≤ 14 ký tự ngay trước nó
   (trong mệnh đề) kết thúc bằng `no | not | without | khong (co) | chua co | ❌ ✖ ✗`, hoặc ngay sau là
   `: no | : none | : khong (co)` rồi hết mệnh đề ("Gym: no" bỏ; "Pool: no smoking" giữ). Mã được ghi nếu CÒN ÍT NHẤT
   MỘT lần khớp không bị phủ định ("Building A: no elevator / Building B: elevator access" → thang máy).
3. **Gần chứ không có:** bỏ lần khớp nếu ≤ 25 ký tự trước nó trong mệnh đề có `near(by) | close to | next to |
   walk(ing) … to | minute(s) | min(s) | gan | cach`, hoặc ngay sau là "nearby" ("car parking nearby" bỏ).
4. **Không phải tiện ích:** bỏ khi ngay sau là `table(s) | fee(s) | charge` ("pool table", "cleaning fee").
   "security deposit" đã bị bảng loại.
5. **Sân thượng là chỗ đặt của thứ khác:** "rooftop (swimming) pool/bar/gym/cafe/restaurant" → chỉ ghi thứ đó.
6. Ca biên đã biết, CHẤP NHẬN: "Garden Villa" (tên) → sân vườn (#25, chưa ai xác nhận); "spacious pool with rooftop"
   → hồ bơi, sân thượng (#26, Sonnet xếp mềm ở holdout-3); "furry friend" không ra thú cưng (bảng `pet_policy` thiếu,
   #59); "hot tub" không có trong bảng.

## 5. An toàn
Đầu ra đường máy chỉ gồm 3 nhãn nhóm + cụm trong §3 → không thể lộ SĐT/tên/giá/địa danh, không thể sai nghĩa ngoài
bảng. Test kiểm bằng TẬP CHO PHÉP viết độc lập trong `rawdesc4_harness.ALLOWED`, không import bảng sản phẩm.

## 6. Kiểm phát triển trên holdout-3 (KHÔNG phải kiểm mù)
Holdout-3 đã được đọc khi viết đặc tả này và khi viết bộ máy tham chiếu → con số trên nó là KIỂM PHÁT TRIỂN.
Bộ: `tests/acceptance/rawdesc4/holdout3_sources.jsonl` = 60 tin holdout-3 sau `source_text` (bỏ SĐT/link/@/email),
bỏ thêm dòng liên hệ (zalo/whatsapp/contact/call/…) và tên liên hệ; kèm danh sách tiện ích nổi bật theo đúng luật
`amen.py` của verdict (đã kiểm: bỏ dòng liên hệ không làm mất tiện ích nào). 41 tin có tiện ích nổi bật (39 đi máy).
Ngưỡng test (`test_holdout3_machine_road`) trên mọi tin đi máy, qua `draft_from_source` thật: 0 cuộc gọi API, 0 dòng
`desc_ai_calls`, `kind` chỉ ok/empty, 0 cụm ngoài tập cho phép / sai nhóm / sai thứ tự nhãn, ≤ 400 ký tự, 0 lộ liên
hệ, ≥ 90% tin có tiện ích giữ đủ (RAWDESC3: 80–85%). Tin rỗng < 1/3.
Bản tham chiếu của cổng (viết nhanh, đã xoá): 37/39 = 95% giữ đủ (mất #35 "car parking nearby" — cố ý theo §4.3,
#59 "furry friend" — §4.6), 3/54 rỗng (#40, #52, #56), 0 cụm lạ, 0 gọi API.
**Kiểm mù đề xuất (CHƯA chạy):** 60 tin MỚI chưa ai đọc — tin RID sau 08/11 hoặc Nhà Tốt — agent chưa thấy đặc tả
chọn tin và liệt kê tiện ích nổi bật từ tin gốc; chấm: ≥ 90% tin giữ đủ, 0 cụm ngoài bảng, và Sonnet mù xem từng
nhãn có đúng với tin gốc không (bắt ca "Garden Villa", "pool with rooftop", "gần" bị lọt).

## 7. Tệp
| Tệp | Việc |
|---|---|
| `db/rawdesc.py` | thêm `VI_SHARE`, `is_vietnamese`, `machine_features` (+ bảng nhãn §3, luật §4); sửa `draft_from_source` theo §2.2 |
| `tests/acceptance/rawdesc4/*` | test chấp nhận (cổng viết; coder không sửa) |
| `tests/acceptance/rawdesc/rawdesc_harness.py`, `tests/acceptance/rawdesc3/rawdesc3_harness.py` | CỔNG đã sửa 4 dòng: ép `rawdesc.is_vietnamese → True` (`raising=False`) vì hai bộ này kiểm đường AI bằng tin thử tiếng Anh. Tiêu chí của chúng không đổi; không ép thì 53/126 test cũ đỏ trên bản đúng. |

## 8. Số đo khi nộp đặc tả (dc25b5d)
- rawdesc4 trên main: 64 đỏ / 2 xanh (`test_allowed_table_matches_spec` — tự kiểm bảng của test;
  `test_switch_off_still_stops_both_roads` — hồi quy công tắc). Đỏ vì chưa có `machine_features` (50), `is_vietnamese`
  (8), còn lại: tin Anh vẫn gọi AI / cần khoá / bị trần, kết quả thiếu `route`.
- rawdesc + rawdesc3 (sau khi sửa harness): 126/126 xanh trên main.
- Bản tham chiếu: rawdesc4 66/66, rawdesc + rawdesc3 126/126.
- Đột biến trên bản tham chiếu, đều bị bắt: bỏ phủ định (7 đỏ), bỏ ranh giới từ (1), gọi AI cho tin Anh (10),
  gộp nhóm Ngoài ra vào Trong căn (8), bỏ luật "gần" (3), ngưỡng vi 0,2 của post_lang (3).
- Chi phí đường máy: 0 cuộc gọi. Trên holdout-3, 54/60 tin đi máy → bớt ~90% cuộc gọi AI so với RAWDESC3
  ($0,000205/cuộc, theo hằng số giá trong `desc_ai.py`, chưa đối chiếu hoá đơn).

## 9. Điểm cần Khanh quyết (đặc tả đã chọn phương án đầu; đổi thì cổng sửa test)
- Q1 Ngưỡng tiếng Việt: (a) 40% từ có dấu [chọn; Khanh 08/11] — 4 tin Anh dưới tiêu đề Việt đi máy, tin song ngữ #49 đi máy;
  (b) 20% như `post_lang` — 4/48 tin Anh holdout-3 lại đi AI dịch.
- Q2 Điều hoà / wifi / bếp: (a) không ghi vào Mô tả [chọn; Khanh 08/11]; (b) ghi vào nhóm Trong căn.
- Q3 Thêm "furry friend", "hot tub" vào `data/listing_aliases.json`: (a) để lượt sau, kèm test hồi quy parser [chọn; Khanh 08/11]
  — bảng dùng chung, đổi là đổi luôn ô Thú cưng/Tiện ích; (b) làm trong lượt này.
