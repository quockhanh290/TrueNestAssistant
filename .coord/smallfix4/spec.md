# SMALLFIX4 — bốn lỗi nhỏ (đặc tả + test chấp nhận)

Mốc: main 00a5ee0 (đã có golden multicity1 vá 30+63), nhánh sf4-0911. Test chấp nhận:
`tests/test_smallfix4.py` (Opus viết, Codex/Sonnet không sửa). Đo trên mốc sau quyết định 09/11:
**31 đỏ / 7 xanh**. Chủ dự án quyết 09/11 cả 4 điểm (mục "Đã quyết" cuối tệp).
Tệp được sửa: `db/send_message.py`, `webapp/static/v2/app2.css`, `webapp/static/v2/pages-listings.js`,
`db/copylink.py` (câu chữ), `db/money.py` (hàm giá en dùng chung), `templates_core.py` (gọi hàm chung), `data/street_spread.json`, `tests/test_copylink.py` (một câu kiểm, mục 3), `data/danang_locations.json`,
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

**Giá bản en (chủ dự án 09/11):** `_fmt_price_lang(v, "en")` (`db/send_message.py:195-196`, hiện
`12M ₫/month`) đổi sang dạng TPLEN `VND 12M/month` / `VND 12.5M/month` / `VND 800k/month`. Một luật:
chuyển `templates_core._english_price` sang `db/money.py` (vd `english_price`), TPLEN và Gửi khách
cùng gọi (db không được import templates_core). ko/zh/ru giữ nguyên.

Test: 7 đỏ (bỏ "Đường"/"đường", bỏ dấu, cả tin en, 3 mức giá) + 1 đỏ bot = web chạy thật (bot Gửi
khách → Sao chép và web POST /api/share cùng căn: dòng căn giống hệt, không "Đường", "VND 12M/month");
2 xanh (vi không đổi, bot = web cùng hàm).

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
width:fit-content`, chỉ token), mọi toast ≤ 2 dòng ở 390 px. Kèm câu ngắn (chủ dự án 09/11),
câu riêng của `db/copylink.py` (không sửa `photo_rules.REASON_MESSAGES`, câu đó đúng cho luồng lưu tin):

| lý do | câu |
|---|---|
| thiếu giá | "Căn chưa có giá, điền giá để chép link." (duyệt nguyên văn) |
| thiếu ảnh | "Căn chưa có ảnh, thêm ảnh để chép link." (duyệt nguyên văn) |
| nháp / chờ đủ thông tin | "Căn còn nháp, điền đủ thông tin để chép link." |
| đặt cọc / đang chốt | "Căn đã cọc hoặc đang chốt, chưa chép link được." |
| đã thuê | "Căn đã cho thuê, chưa chép link được." |
| hết hạn | "Căn đã hết hạn, chưa chép link được." |

Ba câu cuối cùng kiểu, test chỉ đòi ≤ 50 ký tự + có "chép link" (giữ từ khoá test_copylink: nháp,
cọc, thuê, hết hạn). Test: 6 đỏ (≤ 2 dòng + câu), 1 đỏ (toast chữ dài rộng ≥ 300 px), 2 xanh
(đã thuê, hết hạn: câu cũ đã ≤ 2 dòng và có "chép link"; vẫn đổi theo bảng).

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
không mã hex. **Chủ dự án 09/11:** đổi sang `<textarea readonly data-copy-link-url>` nhiều dòng, tự cao
theo nội dung, chọn sẵn cả chuỗi. Lượt này đổi phần tử nên **sửa test_copylink.py:353-357** (Opus, trong
commit đặc tả này): câu kiểm nới từ `<input readonly …>` thành `<input|textarea readonly …>`, giữ đúng ý
cũ (link đủ nằm trong ô chỉ đọc, chọn được; vẫn đòi "Nhấn giữ").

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
| dính chữ + hai dấu cách | `ĐườngNguyễn  Gia Thiều` | way/373366639 | `Đường Nguyễn Gia Thiều`, **giữ mục riêng** (đo bên dưới) |
| chữ đầu thường | `hẻm 36 lê thánh tông`, `hẻm Trần Phú` (hẻm), `cầu Đảo Xanh` | way/830580315, 199241736, 642417282 | `Hẻm 36 Lê Thánh Tông`, `Hẻm Trần Phú`, `Cầu Đảo Xanh` |
| tên rác | `đường bê tông`, `đường đến cà phê bao long`, `Đường minor unclass.`, `Cầu Bản Btct.` | way/559948608, 559948757, 559949652, 1444672168, 596649587, 471879748 | **xoá hẳn** (chủ dự án 09/11), cả khoá `đường bê tông` trong `data/street_spread.json` |

Aliases của mục sửa: thay bằng tên mới (không giữ chính tả lỗi). Không bỏ tiền tố "Đường" của
~2878 tên khác (quy ước nguồn OSM; bản en bỏ lúc in, mục 1) — có test chốt.
**Nguyễn Gia Thiều — đo 09/11** (gần nhất theo tâm 94 phường trong `admin_units` của danh mục):
mục có sẵn (15.8230, 108.3389; way/118575973, 585686709; residential) → Hội An 6.3 km, Hội An Đông
6.7 km, Nam Phước 8.7 km. Mục lỗi (15.9618, 108.2587; way/373366639; tertiary) → Điện Bàn Đông 3.6 km,
Ngũ Hành Sơn 5.5 km, Hòa Xuân 6.3 km. Cả hai trong Đà Nẵng mới nhưng hai nơi khác nhau (khu Hội An và
khu Điện Bàn cũ, cách ~16 km, loại đường khác) → hai đường trùng tên, **chỉ sửa chữ, giữ hai mục**.
Không có gì lạ: `locations._load` dựng chỉ mục theo tên (khoá trùng thì mục đầu thắng, cùng tên hiển
thị), không đọc toạ độ, nên hai mục cùng tên không đổi kết quả tra. Đây là cặp tên trùng duy nhất
(test cho phép đúng cặp này).

**Golden multicity1:** golden lấy mỗi tên đường làm 2 đầu vào (`tên`, `đường tên`); 9 tên đường lỗi
(bảng trên trừ 4 hẻm) = **18 đầu vào trực tiếp** sẽ đổi kết quả; đầu vào gián tiếp (văn bản khớp tên
đã sửa, vd "Nguyễn Gia Thiều") chưa đo. Hẻm không vào golden. Mốc 00a5ee0 đã có golden vá của GOLD.
**Thứ tự:** nhánh đã rebase lên 00a5ee0 (sau GOLD). Sau khi vá dữ liệu: chạy
test_multicity1; văn bản đổi phải nằm trong 18 đầu vào trên + văn bản chứa tên đã sửa; dựng lại golden
trong cùng commit, ghi danh sách đổi vào commit.

Test: 4 đỏ (cách/dính chữ, viết hoa cả, hoa thường lẫn, chữ đầu thường/dấu chấm cuối), 1 đỏ (tên rác
xoá hẳn), 1 đỏ (Nguyễn Gia Thiều hai mục, giữ toạ độ), 9 đỏ (mỗi way giữ được dưới tên sửa),
2 xanh (không tên trùng ngoài cặp đã đo; giữ quy ước "Đường").

## Đã quyết (chủ dự án 09/11)
1. Toast: câu ngắn theo bảng mục 2 + sửa CSS (mọi toast ≤ 2 dòng ở 390 px).
2. Bốn tên rác danh mục: xoá hẳn.
3. "ĐườngNguyễn  Gia Thiều": đo trước — khác nơi → chỉ sửa chữ, giữ riêng (mục 4).
4. Giá tin Gửi khách bản en: "VND 12M/month" như TPLEN, một hàm chung; có test bot = web.
5. Sheet dự phòng: `<textarea readonly>` nhiều dòng, tự cao, chọn sẵn cả chuỗi; test_copylink nới một câu kiểm.

Ngoài phạm vi (không có test): khoá `Đường minor unclassified` trong street_spread.json không trùng tên
danh mục nào, để nguyên.
