# SMALLFIX4 — bốn lỗi nhỏ (đặc tả + test chấp nhận)

Mốc: main b183050, nhánh sf4-0911. Test chấp nhận: `tests/test_smallfix4.py` (Opus viết,
Codex/Sonnet không sửa). Đo trên mốc: **24 đỏ / 8 xanh** (8 xanh là chốt hồi quy).
Tệp được sửa: `db/send_message.py`, `webapp/static/v2/app2.css`, `webapp/static/v2/pages-listings.js`,
`db/copylink.py` (chỉ câu chữ, sau khi chủ dự án chọn), `data/danang_locations.json`,
`tests/acceptance/multicity1/golden_multicity1.json` (mục 4). Không đụng tệp FIXPACK
(db/today.py, pages-canxem.js, feat_intake.py, parser.py, bot.py, feat_match.py,
db/listing_dupupdate.py, review_queue.py) và tệp phiên khách thuê. Không mục nào cần các tệp đó.

## 1. Tin tiếng Anh vẫn in "Đường X" và địa danh có dấu

**Chỗ lỗi:** không phải mẫu TPLEN (8 mẫu dựng sẵn không có chỗ điền tên đường; `{district}`
đã qua `fold_place_name`). Lỗi ở tin **Gửi khách**: `db/send_message.py:218-245` `_listing_brief`
ghép `building_name, street, district` nguyên văn cho mọi ngôn ngữ. Hàm dùng chung cho bot
(`feat_sendclient.py:29-30, 343-344`) và web (`db/send_rules.py:293`), nên bot = web sửa một chỗ.

**Tái hiện (đo thật):** `_listing_brief(..., "en")` →
`🏠 2BR apartment — Tòa Mường Thanh, Đường An Dương Vương, Ngũ Hành Sơn: 12M ₫/month`.
DB thật: 5/10 căn có `street` lưu kèm "Đường" (2878/3682 tên đường trong danh mục có tiền tố
"Đường", parser lưu tên danh mục).

**Luật (đã có, không đặt mới):** luật bài đăng ngoại ngữ 30/10 đang chạy ở
`post_template.py:192-197`: ngôn ngữ ≠ vi thì `fold_place_name(district)`,
`fold_place_name(street, street=True)` (bỏ tiền tố "Duong"), `fold_place_name(building)`.
TPLEN mục 2: "kết quả en không còn ký tự tiếng Việt có dấu". Áp đúng ba lời gọi đó trong
`_listing_brief` cho nhánh ≠ vi. Bản vi giữ nguyên.

Test: 4 đỏ (bỏ "Đường"/"đường", bỏ dấu, cả tin en), 2 xanh (vi không đổi, bot = web cùng hàm).

Ngoài phạm vi, ghi lại: giá trong tin Gửi khách bản en là `12M ₫/month`, mẫu TPLEN là
`VND 12M/month` (chủ dự án quyết 08/11 cho mẫu) — xem Cần quyết 4.

## 2. Toast báo lý do không chép được link dài 3 dòng

**Chỗ lỗi:** gốc ở CSS, không phải câu chữ. `webapp/static/v2/app2.css:225-230` `.toast`:
`position:fixed; left:50%; transform:translateX(-50%)`, không có `width`. Phần tử fixed với
`left:50%` co theo nội dung nhưng bề rộng tối đa = phần còn lại bên phải = 50% khung, nên ở 390 px
toast chỉ rộng **195 px** (đo: left 97.5, right 292.5, cao 74 px = 3 dòng 18 px). `max-width:
calc(100% - 32px)` không có tác dụng. Ảnh hưởng **mọi** toast dài của mini app, không riêng
Sao chép link. Câu từ `db/copylink.py:15-26, 43`, hiện qua `pages-listings.js:615`
(`UI.toast(UI.errorText(err))`).

**Tái hiện:** 4/7 lý do ra 3 dòng ở 390 px: thiếu giá, nháp (draft + pending_info), đặt cọc/đang chốt.
Căn thiếu giá mà đang nháp nhận câu "nháp" (70 ký tự). Đã thuê / hết hạn / thiếu ảnh ≤ 2 dòng.

**Luật:** toast dùng gần hết bề rộng khung (vd `left:16px; right:16px; margin:0 auto;
width:fit-content`, chỉ token), mọi lý do của Sao chép link ≤ 2 dòng ở 390 px. Sửa CSS là đủ cho
test; câu ngắn hơn là tuỳ chọn (Cần quyết 1).

Test: 4 đỏ (lý do ≤ 2 dòng) + 1 đỏ (toast chữ dài rộng ≥ 300 px), 3 xanh.

## 3. Sheet dự phòng cắt link

**Chỗ lỗi:** `webapp/static/v2/pages-listings.js:609-613`: khi `PF.copyText` trả false, sheet hiện
`<input class="tn-input" readonly data-copy-link-url>`. Lớp `tn-input` **không có quy tắc CSS nào**
(grep toàn `webapp/static`), ô không nằm trong `.field` nên `.field input[type=text]` cũng không áp:
ô mặc định của trình duyệt, một dòng.

**Tái hiện (Chromium 390 px, chặn clipboard + execCommand):** ô rộng 173 px, `scrollWidth >
clientWidth` (link bị cắt), phông `Arial`, màu `rgb(0,0,0)` thay vì token `--c-text` (`rgb(18,28,38)`).

**Luật:** link hiện đủ — xuống dòng (vd `<textarea readonly>` tự cao theo nội dung, hoặc khối chữ
`word-break:break-all; user-select:all`), không phần nào bị ẩn, nằm trong khung; vẫn chọn sẵn cả
chuỗi; phông app (Be Vietnam Pro hoặc JetBrains Mono qua token), màu chữ `--c-text`, nền `--c-field`;
không mã hex. Giữ thuộc tính `data-copy-link-url` (Cần quyết 3 nếu đổi thẻ).

Test: 2 đỏ (link đủ; phông/màu token), 1 xanh (chọn cả chuỗi — hiện đã chọn sẵn).

## 4. Tên lỗi trong danh mục đường

Quét `data/danang_locations.json` (3682 đường + 2237 hẻm, cả tên và aliases): **13 tên lỗi**.
Không có bộ sinh danh mục trong repo; sửa bằng script vá dữ liệu một lần (Codex viết, in danh sách).

| loại | tên hiện tại | osm | sửa thành |
|---|---|---|---|
| viết hoa cả + `l` thay `I` | `ĐƯỜNG AN HẢl 9` | way/829050571 | `Đường An Hải 9` |
| viết hoa cả | `HẺM 141 HÙNG VƯƠNG` (hẻm) | way/594131265 | `Hẻm 141 Hùng Vương` |
| hoa thường lẫn | `KIệt 93 Nguyễn Duy Hiệu` (hẻm) | way/206842155 | `Kiệt 93 Nguyễn Duy Hiệu` |
| hai dấu cách | `Đường  B1`, `Đường  B2` | way/658014831, 658014832 | `Đường B1`, `Đường B2` |
| dính chữ + hai dấu cách | `ĐườngNguyễn  Gia Thiều` | way/373366639 | gộp vào `Đường Nguyễn Gia Thiều` (thêm way vào osm_ids) |
| chữ đầu thường | `hẻm 36 lê thánh tông`, `hẻm Trần Phú` (hẻm), `cầu Đảo Xanh` | way/830580315, 199241736, 642417282 | `Hẻm 36 Lê Thánh Tông`, `Hẻm Trần Phú`, `Cầu Đảo Xanh` |
| tên rác | `đường bê tông`, `đường đến cà phê bao long`, `Đường minor unclass.`, `Cầu Bản Btct.` | — | Cần quyết 2 |

Aliases của mục sửa: thay bằng tên mới (không giữ chính tả lỗi). Không bỏ tiền tố "Đường" của
~2878 tên khác (quy ước nguồn OSM; bản en bỏ lúc in, mục 1) — có test chốt.
Gộp Nguyễn Gia Thiều: danh mục hiện 0 tên đường trùng (một tên một mục, nhiều way), nên gộp giữ tọa độ
mục cũ (15.823, 108.339); way lỗi ở (15.962, 108.259), cách ~16 km, mất tọa độ riêng — ghi trong commit.

**Golden multicity1:** golden lấy mỗi tên đường làm 2 đầu vào (`tên`, `đường tên`); 9 tên đường lỗi
(bảng trên trừ 4 hẻm) = **18 đầu vào trực tiếp** sẽ đổi kết quả; đầu vào gián tiếp (văn bản khớp tên
đã sửa, vd "Nguyễn Gia Thiều") chưa đo. Hẻm không vào golden. `data/street_spread.json` có khoá
`đường bê tông` (bỏ cùng nếu xoá).
**Thứ tự:** merge **sau GOLD** (cây TrueNestGOLD đang vá golden). Sau khi vá dữ liệu: chạy
test_multicity1; văn bản đổi phải nằm trong 18 đầu vào trên + văn bản chứa tên đã sửa; dựng lại golden
trong cùng commit, ghi danh sách đổi vào commit.

Test: 4 đỏ (cách/dính chữ, viết hoa cả, hoa thường lẫn, chữ đầu thường/dấu chấm cuối),
9 đỏ (mỗi way giữ được dưới tên sửa), 2 xanh (tên đường không trùng; giữ quy ước "Đường").

## Cần chủ dự án quyết
1. Câu toast (tuỳ chọn, CSS đã đủ ≤ 2 dòng): (A) giữ nguyên; (B) câu ngắn:
   "Căn còn nháp, điền đủ thông tin để chép link." / "Căn chưa có giá, điền giá để chép link." /
   "Căn đã cọc hoặc đang chốt, chưa chép link được." Thiếu ảnh hiện báo "Cần có ít nhất 1 ảnh để
   lưu tin." (sai ngữ cảnh): (A) giữ; (B) "Căn chưa có ảnh, thêm ảnh để chép link."
2. Tên rác trong danh mục: (A) xoá khỏi danh mục (cả khoá street_spread);
   (B) giữ, chỉ sửa hình thức ("Đường bê tông", "Cầu bản BTCT", bỏ dấu chấm).
3. Sheet dự phòng: đổi `<input>` sang `<textarea readonly>` thì câu kiểm test_copylink.py:349-354
   (đòi `<input readonly data-copy-link-url>`) phải nới: (A) cho Opus nới câu kiểm đó;
   (B) giữ `<input>` và hiện thêm link trong khối chữ chọn được bên dưới.
4. Giá tin Gửi khách bản en `12M ₫/month` khác mẫu TPLEN `VND 12M/month`: (A) theo TPLEN ở lượt
   sau; (B) giữ. Không thuộc lượt này, không có test.
