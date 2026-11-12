# TAIL4 — đặc tả vòng 0 (Opus, 12/11/2026)

Nhánh `tail4`, tách từ main 3c8538c. Khanh 12/11: làm luôn 4 lỗi nhỏ còn lại của luồng môi giới.
Test chấp nhận: `tests/acceptance/tail4/` (strict xfail = đỏ hôm nay; `test_guard_*` = xanh, phải giữ).
Đột biến cho cổng: `.coord/tail4/MUTATIONS.md`. Không đụng tệp của phiên bảo mật (descsrc, rawdesc, listing_ai,
broker_offtopic, offtopic, bot.py ~1136–1280) và của phiên khách thuê (webapp/share.py, /s/, pages-me|offers|...,
renter_*). `listing_ai.py` chỉ được GỌI (import hàm), không sửa.

Nhãn: **[XM]** đã xác minh trên code/dữ liệu · **[TBC]** thiếu bằng chứng · **[CAK]** chưa ai kiểm.

## 1. "Tầng 1: phòng khách" đọc thành căn ở tầng 1

### Nguyên nhân gốc [XM]
`parser._floor_number` (`parser.py:1024-1041`) lấy chữ "tầng/lầu/tang/lau N" đầu tiên không phải số tầng của toà
(`_FLOOR_COUNT_BEFORE`, READFIX4 cc80f42). Dòng mô tả từng tầng của nhà nguyên căn ("Tầng 1: sân, phòng khách, bếp /
Tầng 2: 2 phòng ngủ") không có gì để loại, nên "Tầng 1" thành `floor_number = 1`. READFIX4 đã ghi ca này là "ngoài phạm
vi" (`.coord/readfix4/spec.md:83-84`) và **gắn nhãn floor_expected = 1 cho các tin đó** trong
`tests/acceptance/readfix4/data/floor_posts.json`.

### Số đo [XM]
- 8.580 tin thật (Nhà Tốt 8.076 + RID 300 + RID 204; `.coord/readfix4/corpora.py`): 72 tin có dòng "tầng N: <phòng>",
  cả 72 đều đang ra tầng (61 ra tầng 1); 210 tin có ít nhất một "tầng N:".
- Trên 1.257 tin có chữ tầng của bộ READFIX4: luật dưới đây đổi **93 tin, cả 93 thành trống**
  (83 tin đang ra 1, 5 ra 2, 2 ra 6, 2 ra 3, 1 ra 8). 1.164 tin còn lại giữ nguyên. Soát tay 20/93: đều là nhà nguyên
  căn tả từng tầng, toà nhiều căn liệt kê theo tầng ("tầng 3: P6 12tr / tầng 4: P8"), hoặc "từ tầng 2 đến tầng 4".
  Không ca nào là căn hộ có tầng thật.
- Đo lại: `python .coord/tail4/ref_floor.py` (luật tham chiếu, không phải code sản phẩm; `--build` dựng lại dữ liệu test).

### Hành vi đúng
1.1 Tin có **≥ 2 dòng tiêu đề tầng** — chữ tầng/lầu/tang/lau + (số, dãy số "2–4", "2,3", hoặc trệt/lửng/hầm/thượng)
    + dấu ":" hoặc chữ "gồm" — là tin tả nhà theo tầng: `floor_number` trống.
1.2 Một chữ "tầng N:" mà ngay sau dấu ":" (bỏ gạch đầu dòng, bỏ số lượng như "01") là phòng/khu của nhà nguyên căn
    (phòng khách, p.khách, pk, bếp, sân, wc/toilet/vệ sinh, gara, mặt bằng, phòng thờ, kho, để xe, hồ bơi, ban công,
    giặt/phơi) thì bỏ qua chữ đó, đọc tiếp chữ tầng kế.
1.3 Chữ tầng nằm trong dãy "từ tầng 2 đến tầng 4", "tầng 2 tới 5" thì bỏ qua.
Ca biên phải giữ: "căn hộ tầng 6 – 2 phòng ngủ" = 6 (gạch ngang không phải dấu ":"); "Căn hộ tầng 12: 2PN" = 12 (một
tiêu đề, sau ":" không phải phòng của nhà); "P201 tầng 2" = 2; "tầng 3 & 4" = 3; "Tòa 7 tầng, P302 tầng 3" = 3.
**Chỗ sửa dự kiến:** chỉ `parser._floor_number` (thêm hai hằng regex cạnh `_FLOOR_*`). Một người gọi:
`parse_floor_unit` → `parse_listing` (`parser.py:1975`). Lớp: domain.

### ĐỔI TIÊU CHÍ (G2) — điều phối quyết
Test READFIX4 `test_corpus_floor_matches_spec` và `test_guard_corpus_correct_floors_never_move` ghim floor_expected cũ
cho 93 dòng này → sẽ **đỏ** khi TAIL4 sửa đúng. Không thể vừa sửa lỗi 1 vừa giữ xanh nguyên văn hai test đó.
- Nhãn cũ: 93 dòng floor_expected = 1/2/3/6/8 (READFIX4 ghi rõ là hành vi main giữ lại, "ngoài phạm vi").
- Nhãn mới: floor_expected = null cho đúng 93 dòng có `idx` trong `tests/acceptance/tail4/data/floor_breakdown.json`.
- Đề xuất: điều phối sửa 93 nhãn trong `readfix4/data/floor_posts.json` (một commit dữ liệu, ghi "TAIL4 G2") trước khi
  giao code. Test TAIL4 `test_guard_other_corpus_floors_never_move` đã canh 1.164 dòng còn lại.

## 2. demand_ai: AI đọc số phòng ngủ không kiểm bằng chứng

### Nguyên nhân gốc [XM]
`demand_ai._validated` (`demand_ai.py:44-60`) nhận mọi danh sách `bedrooms` 0–10 mà mô hình trả, rồi
`fill_missing_from_rules` chỉ điền chỗ trống. Đường tin đăng có cổng: `listing_ai._bedrooms_grounded`
(`listing_ai.py:567`, dùng ở `:755`) bỏ số phòng không có trong chữ. READFIX4 đã ghi "chưa ai kiểm"
(`.coord/readfix4/spec.md:95`).

### Số đo
- [XM] Tần suất bịa thấy được: 3 lần chạy AI thật trên bộ giữ riêng holdout2 (`.coord/clientbot/gate-h2-run1..3.txt`,
  bản cây chính): 0 giá trị bịa khi đáp án trống, nhưng **2/3 lần mô hình nới "2卧室" thành [2,3,4]** (H2-zh-01) — số
  phòng không có trong chữ. Lỗ hổng là thật; tần suất trên câu thật ngoài bộ này [CAK] (không gọi AI thật ở vòng 0).
- [XM] Không thể chép nguyên luật tin đăng: cho "mô hình hoàn hảo" (đáp án Khanh duyệt) đi qua
  `listing_ai._bedrooms_in` ∪ bộ đọc luật thì **21/112 câu đúng bị cắt** (19%): студия/студию, 单间, 스튜디오 (studio),
  "1-2 спальни", "3br+", "и больше", "двумя спальнями", "однушка", "三个卧室", "single". Vì vậy cần bộ chữ bằng chứng
  riêng cho nhu cầu khách.

### Hành vi đúng
2.1 Sau `_validated`, nếu AI có `bedroom_options`, chỉ giữ các lựa chọn có bằng chứng (2.2). Còn lại rỗng → bỏ cả
    `bedrooms` và `bedroom_options` của AI; bộ đọc luật điền như hiện nay (`fill_missing_from_rules`). Nếu AI không còn
    trường nào và không off_topic → đường "đọc luật" như hiện tại. Giá, quận, ngày vào ở của AI không đổi.
2.2 Bằng chứng = `listing_ai._bedrooms_in(text)` ∪ lựa chọn của `client_request.parse_client_request` ∪ bộ chữ nhu cầu:
    studio ở 5 ngôn ngữ (studio, студи*, 单间, 开间, 스튜디오, 원룸 → 0; "single room" → 0), dạng chữ Nga (однушк → 1,
    двушк → 2, трёшк/трешк → 3, "двумя/тремя спальн*"), "三个卧室"/"两个房间" (số Hán + 个), dãy "A-B", "A hoặc B",
    "A or B", "A или B" (mọi số trong dãy). Lựa chọn lớn hơn số nhỏ nhất có bằng chứng được giữ khi chữ có tín hiệu
    "trở lên / or more / N+ / 以上 / 이상 / и больше / не менее / ít nhất / at least".
2.3 Mô hình nới "2卧室" → [2,3,4] mà chữ không có tín hiệu "trở lên" → còn [2].
2.4 Cổng: 73 câu có đáp án trong `tests/acceptance/tail4/data/demand_rows.json` (gold + holdout) — mô hình hoàn hảo
    không bị cắt câu nào (test guard). 2.5: **holdout2 (50 câu) không chép vào test**; cổng đo riêng trên đó bằng
    `python .coord/tail4/ref_demand.py <cây chính>/.coord/clientbot/demand_holdout2.json`: câu có đáp án bị cắt ≤ 1/39 (bộ chưa thấy; main hôm nay 0/39).
**Chỗ sửa dự kiến:** `demand_ai.py` — hàm mới thuần `bedroom_evidence(text)` + gọi trong `_read_demand` sau
`_validated` (lớp domain; module này không import telegram/webapp). Không sửa `listing_ai.py` (phiên SEC7) — chỉ import
`_bedrooms_in`; nếu cần đổi `_bedrooms_in` thì DỪNG báo. Người gọi: `read_demand`, `read_demand_ex`
(`feat_renter.py:428,463`), test `tests/acceptance/clientbot/test_cb1.py`, `holdai`, `reqedit`, `ruifix10`, `salefix`
(R26 chạy hết).

## 3. Hai cặp căn chung ảnh không bao giờ bị hỏi trùng

### Hai cặp [XM]
Fixture DUPFIX (`tests/acceptance/dupfix/fixture_rid302.json`): L176-L167 (Trần Thị Lý, Ngũ Hành Sơn, cả hai 2PN, 30tr/45tr,
6/6 ảnh chung) và L245-L169 (Khuê Mỹ Đông 3, cả hai 1PN, 16,5tr/13tr, 3 ảnh chung). Mỗi ảnh chung chỉ có ở 1 căn cũ
(không phải ảnh dùng chung >=3 tin), số PN giống nhau, nên L3 và L5 không loại. Theo luật DUPFIX thì phải hỏi bằng ảnh.

### Nguyên nhân gốc [XM trên bản sao DB 11/11 + code]
- Câu hỏi của L176 được ghi **0,16 s sau khi tạo tin** (`listing_duplicate_holds` a376c3a74f42), lúc mã ảnh chưa có;
  luật thông tin cũ nêu 2 căn khác. L245 giống hệt (câu 94ec08344cc9 nêu 3 căn khác). Khi mã ảnh tới,
  `photo_store._notice_duplicate_after_hashes` (`photo_store.py:126-133`) gọi lại `review_queue.notice_duplicate`, nhưng
  mỗi tin chỉ được **một câu hỏi trong đời**: `review_queue.py:795` (`_asked_before` open/expired thì thôi) và
  `listing_dupupdate.create_duplicate_hold_once` (`db/listing_dupupdate.py:113-128`, chỉ chèn khi chưa có dòng nào
  ở bất kỳ trạng thái nào).
- Sau DUPFIX2 (bd92b54), câu hỏi theo thông tin sai bị đóng `stale` khi ảnh tới (`db/listings.py:1457`), nhưng dòng
  `stale` vẫn chặn câu hỏi theo ảnh: **lỗ vẫn còn trên main 3c8538c** (test
  `test_photo_question_after_a_stale_question_names_the_photo_home` đỏ). Đối chiếu: câu đã được môi giới TRẢ LỜI thì
  căn khác vẫn được hỏi (`review_queue.py:797-808`, PHOTOFIX2 aca2d3b), tức "stale" (hệ thống tự đóng) đang chặt hơn
  "đã trả lời". Đây là tàn dư của luật CXDRAFT "hỏi một lần" (08/11) có trước trạng thái stale (DUPFIX2 12/11), không
  thấy quyết định nào chọn hành vi này cho ca stale.
- Phạm vi: chỉ xảy ra khi câu hỏi lúc lưu chạy trước khi mã ảnh tới. Bao nhiêu tin thật bị như vậy sau DUPFIX [CAK]
  (luật thông tin mới chặt hơn nên câu hỏi sai lúc lưu ít hơn; 76 câu cũ tự hết hạn 13/11).
- Đo phụ (không phải lỗi): trong 26 cặp chung >=2 ảnh, vài cặp "không được nêu" vì căn được hỏi là bản sao thứ ba của
  cùng căn (nhóm L034/L046/L070/L077, nhóm L295/L297/L298, đồng hạng số ảnh chung) hoặc do L5; đúng thiết kế (hỏi căn
  nhiều ảnh chung nhất). `test_dupfix_gate` G3 chỉ kiểm "có hỏi bằng ảnh", không kiểm đúng căn: ghi lại, không sửa.

### Hành vi đúng (theo mặc định đề xuất Q2, CHƯA CHỐT)
3.1 Khi MỌI câu hỏi trước của tin đều `stale`, sự kiện ảnh tới được hỏi thêm một lần, chỉ nêu căn cũ chưa câu nào
    của tin này nêu. 3.2 Câu `open`/`expired` vẫn chặn như nay; `answered`/`kept` giữ luật PHOTOFIX2 (căn khác mới hỏi).
3.3 Tối đa một câu `open` mỗi tin.
**Chỗ sửa dự kiến:** `review_queue.notice_duplicate` (thêm nhánh stale, giống nhánh covered) — lớp domain. Không đổi
`find_duplicate_listing`. R26: chạy `tests/acceptance/dupfix` và mọi test nhắc review_queue / listing_dupupdate.

## 4. 5–7 lần gọi DB > 100 ms còn lại sau SQLITEBLOCK

### Số đo gốc [XM]
Cổng SQLITEBLOCK (`tests/acceptance/sqliteblock/test_sqliteblock.py:142`, `SQLB_GATE=1`): 20 tác vụ gọi db.* thật trên
luồng vòng lặp, 2 tiến trình làm nghẽn ổ C, 40 s. Sau 24a5b42: 7/5/6 lần gọi > 100 ms (main trước đó 15), lần gọi có
checkpoint tự động 15 → 0. "Lệnh" ở đây là lần gọi db (create_listing, update_listing_field, record_intake_event,
create_client, add_note), không phải lệnh /bot.

### Đo lại 12/11 với ghi nguyên nhân từng lần chậm [XM]
`.coord/tail4/measure_slow.py` (= measure_ckpt.py + ghi từng lần > 100 ms: loại lệnh, có trùng cửa sổ job checkpoint
không, -wal có lớn lên không). Kết quả `.coord/tail4/measure_slow_run1.json` (61 lần gọi/s, 2.454 lần):
- 4 lần > 100 ms (297, 345, 211, 563 ms): listing 1, note 1, event 2 — **0/4 trùng job checkpoint** (8 lần chạy, tổng
  1,4 s), 0 checkpoint tự động. Lần gọi thường p50 0,6 ms, p95 1,7 ms.
- Phát hiện phụ [XM]: **-wal không làm lại lần nào trong 40 s** (wal_resets = 0) và lên 65 MB — PASSIVE ×5 không đuổi
  kịp khi ghi liên tục 61 lần/s, nên chỉ trần TRUNCATE 64 MiB giữ -wal. Ở tải thật của bot (ghi thưa) [CAK].
- Nguyên nhân 4 lần chậm: [TBC] — loại trừ được checkpoint (cả tự động lẫn job); còn lại là lệnh ghi tệp -wal trên
  luồng vòng lặp gặp ổ nghẽn (Windows hãm ghi khi bộ đệm bẩn đầy). Chưa chứng minh trực tiếp (cần ETW/Procmon).

### Hành vi đúng / test
Không viết được test pytest ổn định cho số mili-giây (phụ thuộc đĩa và tải máy). Hướng sửa cần Khanh
quyết (mục 5, câu Q3). Vòng 0 không có test xfail cho lỗi 4; thay bằng phép đo script:
`python .coord/tail4/measure_slow.py --dir <tạm ổ C> --seconds 40 --writers 20 --stress 2 --pause 0.2,0.45
--product-job 5 --out <json>` — đọc `slow_calls[].in_job` và `slow_by_op`.

## 5. Cần Khanh quyết

- **Q1 (lỗi 1, điều phối, G2):** sửa 93 nhãn READFIX4 thành trống (mục 1). Không có câu hỏi nghiệp vụ: Khanh đã gọi
  "Tầng 1: phòng khách" là lỗi.
- **Q2 (lỗi 3):** tin bị hỏi sai lúc lưu (câu đã tự đóng stale) mà ảnh tới cho thấy trùng căn khác: hỏi thêm một lần?
  Mặc định đề xuất: **CÓ**, chỉ khi mọi câu trước đều stale, chỉ nêu căn chưa nêu, tối đa 1 câu mở. Lý do: câu đã
  trả lời còn được hỏi căn khác, câu hệ thống tự đóng không nên chặt hơn. Cái giá: môi giới có thể nhận 2 tin báo cho
  một tin đăng (tin đầu đã tự rút). Phương án B: giữ "một câu một đời" (khi đó 2 cặp này là đúng thiết kế, bỏ 2 test đỏ).
- **Q3 (lỗi 4):** 4-7 lần gọi DB > 100 ms còn lại không do checkpoint. (A) chuyển ghi DB của các handler nóng (nhận ảnh,
  tạo tin, ghi sự kiện) sang `asyncio.to_thread`: lượt riêng, lớn (recon: 210 hàm async gọi DB thẳng), có test xác định
  được (chèn độ trễ vào commit, đo nhịp vòng lặp). (B) chấp nhận, đo lại trên VPS. Mặc định đề xuất: **B**: trên ổ D
  (ổ bot thật) cổng SQLITEBLOCK đo 0-2 lần > 100 ms; 5-7 chỉ có khi cố tình làm nghẽn ổ C. Không có test xfail cho lỗi 4.
