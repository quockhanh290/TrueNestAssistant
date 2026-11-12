# READFIX4 — đặc tả (Opus, vòng 0, 12/11/2026)

Khanh quyết 12/11: làm luôn 4 lỗi đọc nhỏ. Cây `D:\TrueNest\TrueNestRF4`, nhánh `readfix4`, gốc main `4fd471b`.
Test chấp nhận (người code không sửa, R21):

    LISTING_AI=0 python -m pytest tests/acceptance/readfix4 -q -n 4

Số đo lấy bằng `.coord/readfix4/measure.py` và `floor_scan.py` trên 8.610 tin thật: Nhà Tốt 8.076
(`C:/tmp/geo/audit/posts.json`) + RID 30 (`.coord/fwdfix/sim/corpus.json`) + RID 300
(`tests/acceptance/secfix/data/parsegold_posts.json`) + RID holdout 204 (`.coord/parsefix/holdout/to_label.jsonl`).
Không import app/bot ngoài pytest; CSDL tạm qua `BOT_DB_PATH`.

Tệp người code được sửa: `parser.py` (lỗi 1, 2), `db/rented_notice.py` (lỗi 4). Phiên bảo mật vừa sửa
`parser.py`: chỉ sửa đúng hai hàm nêu dưới, không đụng phần lọc chữ/giá. Không sửa `listing_ai.py` (lỗi 3 đã xong).

---

## 1. "Dt 45...m2" làm bộ đọc văng lỗi — bài bị mất

**Đã xác minh (đo):** 1/8.610 tin làm `parse_listing` văng, đúng tin Nhà Tốt này ("Dt 45...m2 ...").
Cơ chế: `parser.py:506-508` (`sq_m`, nhãn `dt` + số + `m2`) bắt `(\d[\d.,]*)` = `"45..."`, rồi
`_parse_number` (`parser.py:59-63`) gọi `float("45...")` → `ValueError`. Các nhánh khác trong `parse_area`
cũng dùng `\d[\d.,]*` không bọc `try` (chỉ nhánh `usable` ở :523-528 có).

**Đường bot (đo qua harness INTAKE2):** `bot.on_text` → `listing_ai.read_listing` (`listing_ai.py:717`
gọi `parser.parse_listing`, không `try`) → lỗi bay ra khỏi handler. Ở máy thật PTB chuyển cho `bot.on_error`
(`bot.py:1928`): ghi log và gửi câu chung `ERROR_REPLY` ("Em gặp trục trặc…"). **Không lưu gì**: không căn,
không nháp, không tóm tắt. Tức là **bài mất + bot báo lỗi chung**; môi giới dán lại vẫn mất.

**Hành vi đúng:** đọc ra diện tích 45 (dấu chấm/phẩy thừa sau số là dấu câu, không phải phần thập phân);
không bao giờ văng vì một số có dấu chấm thừa; bài được nhận như mọi bài khác (giá 10tr vẫn đọc).
Gợi ý: sửa một chỗ (`_parse_number` bỏ dấu `.`/`,` thừa ở cuối, hoặc các regex số dùng `\d+(?:[.,]\d+)*`),
không vá riêng nhãn `dt`.

**Ca biên:** "Dt 45...m2", "DT 45.. m2", "Diện tích 60... m2", "dt 45,..m2" → 45/60; giữ "Diện tích: 70 m²",
"dt 45,5 m2" = 45,5, "Diện tích 1.200 m2" = 1200.

## 2. "lầu 12", "tang 12" không ra tầng

**Đã xác minh:** `parser.py:1010-1015` `parse_floor_unit` chỉ có `re.search(r"tầng\s*(\d+)", t)` trên chữ có dấu.
"lầu N", "tang N"/"lau N" không dấu không bao giờ ra `floor_number`.

**Đo trên 8.610 tin thật:** "lầu N" xuất hiện ở 6 tin (đều Nhà Tốt, đều trống trên main); "tang N"/"lau N"
không dấu: **0 tin**. Trong 6 tin "lầu N": 4 là tầng của căn ("Vị trí: Lầu 1", "45m² – Lầu 1", "Phòng Studio
lầu 1", "(Lầu 3)"); 2 không phải ("3 lầu 2 phòng ngủ" = nhà 3 lầu; "-Lầu 1+2: Phòng ngủ…" = mô tả các lầu của
nhà nguyên căn). "lầu 12"/"tang 12" là câu của Khanh trong TAILFIX (`tests/acceptance/tailfix/test_tailfix.py:219-225`),
không phải tin thật.

**Hành vi đúng:** ngoài "tầng N" (giữ nguyên), đọc tầng từ "lầu N" (có dấu) và "tang N" / "lau N" (không dấu, chữ
gốc viết đúng như vậy — "tăng", "lâu" có dấu không bao giờ là tầng), với điều kiện:
- chữ lầu/tang/lau **không đứng ngay sau một số** ("3 lầu", "1 trệt 2 lầu", "nha 1 tret 2 lau") — đó là số tầng của nhà;
- số sau chữ không nối tiếp bằng `+` hay một số tầng khác ("Lầu 1+2") — đó là liệt kê các lầu;
- "tang N" không theo sau bởi đơn vị tiền / % / "lần" ("tang 2 trieu", "tang 10%");
- "lau N" không theo sau bởi đơn vị thời gian ("lau 2 nam", "lau 6 thang").
- "lầu 2 view biển" trong câu tả căn ("Cho thuê căn hộ lầu 2 view biển") là **tầng 2**; dạng dễ đọc nhầm là
  "Nhà 1 trệt 2 lầu view biển" → trống (cách hiểu của Opus cho ví dụ trong đề bài; nếu Khanh định nghĩa khác thì sửa test).

### 2.5 Số tầng của toà nhà không phải tầng của căn (Khanh 12/11, vòng 0b: sửa luôn)
**Đã xác minh (đo):** luật cũ lấy số **sau** "tầng" đầu tiên, nên trong "nhà 2 tầng 3 phòng ngủ" đọc ra tầng 3 (số phòng),
"khách sạn 5 tầng 17 phòng" → 17, "nhà 3,5 tầng 4 phòng ngủ" → 4. Trên 1.251 tin thật có tầng trên main, **575** tin lấy
tầng từ dạng này. Tầng sai hiện ở bài đăng, tin nhắn cho khách (`post_template.py:212`, `utils.py:829`) và trang /s/.

**Luật:** "N tầng" / "N lầu" (cả không dấu) với N là **số trơn 1–2 chữ số (hoặc N,5) đứng ngay trước chữ** là số tầng
của toà nhà, không bao giờ thành `floor_number`: sau nhà / khách sạn / toà / biệt thự / villa, dạng "1 trệt N lầu", hay
đầu dòng ("- 3 tầng 3 PN"). Bộ đọc bỏ qua chữ đó và đọc tiếp chữ tầng/lầu kế tiếp trong bài.
**Không phải số tầng của toà** (giữ như main): số dính chữ/đơn vị hoặc mã căn đứng trước — "căn số 302 tầng 3" = 3,
"P201 tầng 2" = 2, "50m2 tầng 8,12" = 8, "80m2⏎Tầng 1 trống" = 1; "tầng 3 & 4" = 3 (luật liệt kê `+`/`&` chỉ áp cho lầu/tang/lau).
Tầng của căn đã lưu trong DB **không tự đổi**, không viết script ghi lại (Khanh 12/11).

### 2.6 Đóng băng lại và số tin đổi tầng
`tests/acceptance/readfix4/data/floor_posts.json` = 1.257 tin thật có chữ tầng/lầu (đã bỏ trùng), mỗi tin có `floor_main`
(main đọc) và `floor_expected` (luật 2 + 2.5, tính bằng `.coord/readfix4/ref_floor.py`; dựng bằng `build_floor_data.py`).
Người code viết luật riêng trong `parse_floor_unit`, phải ra đúng `floor_expected` cho cả 1.257 tin.

| Nhóm | Số tin |
|---|---|
| 575 tin đọc sai từ số tầng của toà → **trống** | 530 |
| → tầng khác đọc ở chữ kế tiếp (vd "mã P302 tầng 3"; hoặc dòng mô tả nhà "tầng 1: phòng khách") | 27 |
| → giá trị không đổi (chữ kế tiếp tình cờ cùng số, vd "tầng 2 2 phòng ngủ") | 18 |
| Tin "lầu N" trống trên main → có tầng | 4 |
| **Tin đang đúng mà đổi tầng** | **0** (678 tin giữ nguyên) |

Tổng tin đổi tầng: 557 + 4 = **561**. Còn lại chưa sửa (ghi lại, ngoài phạm vi): dòng mô tả từng tầng của nhà nguyên căn
("Tầng 1: sân, phòng khách") vẫn đọc ra tầng 1, như main làm với các bài không có số tầng của toà.

## 3. 二房东 / 二房東 đọc thành 2 phòng

**Đã xác minh: đã sửa trên main**, không phải ở READFIX3 (12ecd0a chỉ sửa hằng đơn vị triệu) mà ở **SEC5 8aba418**:
`listing_ai.py:533` `_BED_ZH_ROOM = r"([0-9一两二三四五])房(?![东東])"`. Đo trên main: `_bedrooms_in` không cho 2 với
"我是二房东…", "二房東直租…", "不要二房东…"; vẫn cho 2 với "二房一厅", "两房一厅", "想租两房/二房".
Các bộ đọc khác không đếm phòng tiếng Trung nên không có lỗi này: `parser.parse_bedrooms` (cả `listing=True`),
`parse_listing`, `client_request.parse_client_request`, `demand_ai.read_demand` (nhánh luật) đều trả trống cho cả 7 câu
(`.coord/readfix4/probe_zh.py`). `offtopic.py:223` có `二房` trong `_SIGNALS` nhưng chỉ là cờ "có tín hiệu yêu cầu",
không ra số phòng.
**Chưa ai kiểm:** nhánh AI của `demand_ai` (cần khoá API) không kiểm bằng chứng số phòng (`demand_ai.py:51-60`), nên
nếu mô hình trả 2 cho "不要二房东" thì vẫn nhận. Ngoài phạm vi; ghi lại.
**Thiếu (không phải lỗi được giao):** bộ đọc yêu cầu khách bằng luật không đọc "两房" thành 2 phòng (trả trống).
Lượt này chỉ có test canh (xanh trên main).

## 4. RENTFIX: chữ "cách" làm bỏ sót tin báo đã thuê

**Đã xác minh (đọc code + đo):** RENTFIX `9f9fa0b` thêm `_HOWTO` (`db/rented_notice.py:20-21`) có từ trơn `cach`,
dùng ở `db/rented_notice.py:49` (`if "?" in raw or _HOWTO.search(t): return None`). `t` đã bỏ dấu (`_fold`), nên mọi
"cách" — "cách đây 2 hôm", "cách cầu Rồng", "Cách đây 3 ngày…" — làm `read_notice` trả `None`. Qua bot (đo bằng harness
RENTEDMSG): câu "Căn Monarchy tầng 12 cho thuê rồi nhé, cách đây 2 hôm" bị giữ thành **bài mới (nháp)**, không có nút đánh dấu căn.

**Hành vi đúng:** "cách" chỉ là dấu hỏi cách làm khi là "cách + nào/để/gì/làm/đánh dấu/báo" hoặc "làm cách…", "chỉ … cách
báo". "cách đây", "cách + nơi chốn" không làm câu thành câu hỏi. Câu hỏi cách làm không có "?" (RENTFIX) vẫn không phải tin báo.

**Ca biên:** đọc được: "…cho thuê rồi nhé, cách đây 2 hôm", "…da cho thue roi, cach day 2 hom", "Căn Monarchy tầng 12 cách
cầu Rồng đã có khách thuê rồi", "Cách đây 3 ngày căn Monarchy tầng 12 đã chốt khách rồi". Vẫn là câu hỏi: "Cách đánh dấu
căn … đã cho thuê", "Làm cách nào báo căn … đã cho thuê", "cach de bao can … da cho thue", "Chỉ em cách báo căn … cho thuê rồi".
Ghi chú: "cách biển 200m" trong tin báo vẫn bị `_PRICE` (`\d\s*m`, :23-25) chặn — ngoài phạm vi, không có test.

## Test

| Phần | Test | Trên main |
|---|---|---|
| 1 | `test_area_with_trailing_dots_reads_45`, `test_area_dots_shapes_never_raise[4]`, `test_parse_listing_on_dt45…`, `TestDt45ThroughTheBot` | đỏ |
| 1 | `test_guard_area_shapes_that_read_today[4]` | xanh |
| 2 | `test_floor_word_lau_and_unaccented_tang_read[8]` | đỏ |
| 2 | `test_guard_floor_lookalikes_stay_empty[11]`, `test_guard_tang_floor_unchanged[3]` | xanh |
| 2.5 | `test_floor_count_of_building_is_not_the_floor[7]`, `test_corpus_floor_matches_spec[8]` | đỏ |
| 2.5 | `test_guard_unit_code_or_area_before_tang_is_not_a_count[6]`, `test_guard_corpus_correct_floors_never_move[8]` | xanh |
| 3 | `test_guard_sublandlord…[3]`, `test_guard_two_rooms_alone…[3]`, `test_guard_sublandlord_post_keeps…` | xanh |
| 4 | `test_cach_notice_is_read[4]`, `TestCachThroughTheBot.test_cach_notice_offers_the_home` | đỏ |
| 4 | `test_guard_howto_with_cach_stays_a_question[4]`, `test_guard_howto_question_offers_no_home` | xanh |

R26: người code chạy thêm `tests/acceptance/tailfix`, `rentedmsg`, `readfix3`, `sec5`, `parsefix`, `parser5`, `multicity1`
và mọi test nhắc `parse_area` / `parse_floor_unit` / `read_notice`.
