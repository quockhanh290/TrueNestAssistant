# Đặc tả hai màn "Mẫu tin nhắn" và "Bộ marketing" cho mini app v2 (18/10/2026)

Người viết: phiên đặc tả (chỉ đọc code, không sửa code, không commit). Đọc code trên đĩa lúc 22:06 tối 17/10 giờ Calgary (MDT), tức 11:06 sáng 18/10 giờ Việt Nam. Mốc commit `0dd6137`. Thư mục làm việc đang có thay đổi chưa commit của một phiên Codex ở `webapp/*`, `utils.py`, `feat_*.py` và test, nên **số dòng dẫn bên dưới có thể trôi**, nhất là trong `webapp/server.py`.

Nhãn:
- **[đã xác minh]**: tôi đã đọc đúng dòng code đó, hoặc đã chạy thật trên một cơ sở dữ liệu tạm (thư mục tạm, không phải `broker_bot.db`) và thấy kết quả.
- **[suy luận]**: rút ra từ code đã đọc nhưng chưa chạy thử đúng trường hợp đó.
- **[chưa kiểm]**: chưa ai xác minh. Không được coi là đúng.
- **[đề xuất]**: ý kiến của tôi, chủ dự án chưa duyệt. Không phải mô tả hiện trạng.

---

## 0. Tóm tắt

1. **Mẫu tin nhắn có thật trong bot và đã có một nửa đường đọc trên máy chủ.** Bot có 4 mẫu có sẵn và mẫu riêng của từng môi giới (thêm, dùng, xoá; không sửa) [đã xác minh `feat_templates.py:32–46`, `157–196`]. Máy chủ đã có `GET /api/templates` [đã xác minh `webapp/server.py:356–357`, `webapp/api_clients_deals.py:60–77`], nhưng giao diện v2 chưa gọi nó [đã xác minh: không có chữ `templates` trong `webapp/static/v2/api2.js`], và chưa có đường thêm/xoá.
2. **Cùng một mẫu, cùng một khách, bot và web hôm nay ra hai câu khác nhau.** Đo trên cơ sở dữ liệu tạm: mẫu "Báo giá" cho một khách đã xem một căn 2 phòng ngủ ở Sơn Trà giá 12 triệu. Bot ra *"Dạ căn này 2PN ở Sơn Trà, giá 12tr/tháng ạ…"*; web ra *"Dạ căn này [số phòng] ở [khu vực], giá [giá]/tháng ạ…"* [đã xác minh, mục 1.4]. Lý do: bot tự lấy căn khách xem gần nhất, web chỉ dùng căn được truyền vào.
3. **"Bộ marketing" không có máy chủ, không có bot, không có một dòng Python nào.** Tìm chữ `marketing` (không phân biệt hoa thường) trong mọi tệp `.py` của repo: **0 kết quả** [đã xác minh]. Nó chỉ có trong tài liệu, trong hai màn mẫu Stitch, và trong dòng "Sắp có" của trang Công cụ. Hai màn Stitch đó là **tài liệu quảng cáo cho chính TrueNest** (mời môi giới khác dùng app), không phải công cụ để môi giới quảng cáo căn (mục 5). Đặc tả này đề xuất một phạm vi tối thiểu và một câu hỏi phải hỏi chủ dự án trước khi dựng.
4. Đề xuất **một hàm dùng chung** cho bot và web để giữ "cùng mẫu, cùng câu" (mục 4), **bốn đường máy chủ** (mục 3), **ba màn** cho Mẫu tin nhắn (mục 2), chia **năm lượt** theo tệp cho Codex (mục 7).

---

## 1. Hiện trạng Mẫu tin nhắn trong bot

### 1.1 Lối vào và các nút

| Lối vào | Nơi đăng ký | Hàm chạy | Nhãn |
|---|---|---|---|
| Nút "💬 Mẫu tin nhắn" ở menu chính (1 trong 11 nút) | `utils.py:42` (`menu:templates`); `bot.py:1010–1013` | `feat_templates.tpl_list_cb`, qua `_maybe_show_hint` (lần đầu hiện lời giới thiệu `hints.py:45–49`) | [đã xác minh] |
| Lệnh `/templates` | `bot.py:1406` | `feat_templates.cmd_templates` (`feat_templates.py:70–72`), không gắn khách | [đã xác minh] |
| Nút "💬 Mẫu tin nhắn" trên thẻ khách | `feat_clients.py:1007–1008` (`tpl:list:<mã khách>`) | `tpl_list_cb` có mã khách | [đã xác minh] |
| Mọi nút `tpl:*` | `bot.py:1094–1103`: `list`, `use`, `new`, `del` | `tpl_list_cb`, `tpl_use`, `tpl_new`, `tpl_delete` | [đã xác minh] |
| Chữ gõ khi đang thêm mẫu | `bot.py:712–716` (bước `adding_template`) | `_handle_add_template` | [đã xác minh] |
| Bấm `tpl:list:` để rời bước đang dở | `bot.py:913` (`_LEAVE_STEP_PREFIXES`) | huỷ bước thêm mẫu đang dở | [đã xác minh] |

### 1.2 Từng việc bot làm

- **Danh sách** (`_tpl_list_send`, `feat_templates.py:75–97`): 4 nút mẫu có sẵn, rồi một nút cho mỗi mẫu riêng (xếp theo ngày tạo cũ trước, `db/clients.py:525–532`), nút "➕ Thêm mẫu mới", nút quay lại (về thẻ khách nếu có mã khách, không thì về menu) [đã xác minh]. Danh sách **không bao giờ rỗng**, vì luôn có 4 mẫu có sẵn [đã xác minh: đo môi giới chưa có mẫu riêng nhận 4 mục].
- **Dùng một mẫu** (`tpl_use`, `feat_templates.py:114–154`):
  - Lấy hồ sơ môi giới (`db.get_broker`).
  - Nếu có mã khách: lấy khách, **bỏ nếu không phải của mình** (dòng 125–128).
  - Nếu có khách: lấy **căn cuối cùng trong danh sách "đã xem" của khách** (`viewed_listings[-1]`, dòng 129–132). Không kiểm căn đó còn hay đã xoá [đã xác minh: không có dòng kiểm trạng thái], không kiểm chủ căn (khách đã là của mình nên căn trong danh sách xem của khách gần như chắc là của mình) [suy luận].
  - Mẫu có sẵn tra theo khoá chữ (`chao`, `baogia`, `hen`, `thuongluong`); mẫu riêng tra theo mã `tpl:` + 12 ký tự hex (`db/clients.py:511`), **không phải của mình thì báo "Mẫu này không còn nữa."** (dòng 137–141) [đã xác minh].
  - Điền chỗ trống bằng `_fill_tpl`, rồi gửi tên mẫu + câu đã điền + dòng "👆 Copy đoạn trên gửi cho khách nhé". Tên và câu được **thoát ký tự HTML ngay lúc gửi** (dòng 153) [đã xác minh].
  - Bot **không gửi tin cho khách**: môi giới tự nhấn giữ để sao chép rồi dán vào Zalo hay chat khác [đã xác minh: hàm chỉ sửa tin trong chat với bot].
- **Thêm mẫu** (`tpl_new` dòng 157–164, `_handle_add_template` dòng 167–185): hỏi tên, rồi hỏi nội dung (kèm danh sách 7 chỗ trống), rồi `db.create_template`. Gõ "hủy"/"huy"/"cancel" thì huỷ. **Không có giới hạn độ dài tên hay nội dung, không kiểm chỗ trống lạ, không chặn tên rỗng sau khi bỏ khoảng trắng** [đã xác minh: không có dòng kiểm nào]. Ở bước nội dung không có nút Huỷ [đã xác minh dòng 177–180].
- **Xoá mẫu** (`tpl_delete`, dòng 188–196): kiểm chủ trong bot rồi gọi `db.delete_template`. **Không hỏi lại** trước khi xoá [đã xác minh]. Hàm DB `delete_template` **không lọc theo chủ** (`db/clients.py:544–548`), và `get_template` trả mẫu của bất kỳ ai (`db/clients.py:535–541`) [đã xác minh: đo môi giới B đọc được dòng mẫu của A qua `get_template`]. An toàn hôm nay chỉ vì bot tự kiểm trước.
- **Sửa mẫu**: không có [đã xác minh: không có nhánh `tpl:edit`].

### 1.3 Chỗ trống và cách điền (`_fill_tpl`, `feat_templates.py:49–67`)

| Chỗ trống | Điền bằng | Khi thiếu | Nhãn |
|---|---|---|---|
| `{broker_name}` | tên hiển thị, không có thì tên Telegram | `em` | [đã xác minh, đo] |
| `{client_name}` | tên khách | `anh/chị` | [đã xác minh, đo] |
| `{bedrooms}` | `studio` nếu 0, không thì `2PN`… | `[số phòng]` | [đã xác minh, đo] |
| `{district}` | khu vực của căn | `[khu vực]` | [đã xác minh, đo] |
| `{price}` | `fmt_price` (12000000 → `12tr`, `utils.py:657–662`) | `[giá]` | [đã xác minh, đo] |
| `{time}`, `{date}` | **không bao giờ điền**, luôn ra `[giờ]`, `[ngày]` | | [đã xác minh] |
| Chỗ trống lạ như `{client_phone}` | để nguyên cả dấu ngoặc | | [đã xác minh, đo] |

Hàm trả **chữ thô**, không thoát HTML. Đây là luật của commit `a482822`: hàm dựng chữ dùng chung trả chữ thô; chỉ thoát ở chỗ gửi tin dạng HTML. Có test ghim cả hai chiều (`tests/test_html_escape.py:115–129`) [đã xác minh].

**Lỗi nhỏ đo được: điền dây chuyền.** Hàm thay lần lượt từng chỗ trống trên cùng một chuỗi (dòng 65–66), nên nếu một giá trị vừa điền lại chứa chữ giống chỗ trống thì nó bị điền tiếp. Đo: môi giới đặt tên hiển thị "Moi gioi {price}" → mẫu "Chào khách mới" ra "Em là Moi gioi 12tr" [đã xác minh, đo]. Tên khách chứa `{price}` cũng vậy [suy luận, cùng đường code]. Ảnh hưởng thật thấp (người gõ là chính môi giới), nhưng sửa rẻ: thay một lượt bằng một biểu thức chính quy.

### 1.4 Đường đọc đã có trên máy chủ, và chỗ nó lệch bot

`GET /api/templates?client_id=&listing_id=` gọi `templates_api` [đã xác minh `webapp/api_clients_deals.py:60–77`]. Trả `{items:[{id, name, content, filled, builtin}]}`. Đo trên cơ sở dữ liệu tạm (`scratchpad/m/probe.py`, chạy 22:0x giờ Calgary 17/10):

| # | Ca | Bot | Web | Nhãn |
|---|---|---|---|---|
| 1 | Khách đã xem một căn, web không truyền `listing_id` | điền căn đó | để `[số phòng]`, `[khu vực]`, `[giá]` | **khác**, [đã xác minh, đo] |
| 2 | Web truyền đúng mã căn đó | | giống bot | [đã xác minh, đo] |
| 3 | Căn đã xoá (trạng thái `deleted`) | dùng nếu là căn xem cuối [suy luận] | **vẫn điền căn đã xoá** | [đã xác minh, đo phía web] |
| 4 | Môi giới B gửi mã khách và mã căn của A | | bỏ qua cả hai, điền chỗ trống; không lộ tên khách của A | [đã xác minh, đo] |
| 5 | Mẫu có sẵn | có khoá `chao`… | `id: null`, giao diện **không có cách gọi tên** một mẫu có sẵn | [đã xác minh dòng 71–72] |
| 6 | Tải mô-đun | | `templates_api` nhập `feat_templates`, mà `feat_templates` nhập thư viện Telegram (`feat_templates.py:8`) vào tiến trình web | [đã xác minh] |

Quy tắc của dự án nói căn đã xoá "là bản ghi lưu vết, không bao giờ là đích dùng được" (`db/ownership.py:23–27`, chủ dự án quyết 18/10) [đã xác minh]. Ca 3 lệch quy tắc đó.

Cơ sở dữ liệu thật hôm nay: **0 mẫu riêng, 2 môi giới, 0 khách** [đã xác minh: đọc `broker_bot.db` ở chế độ chỉ đọc]. Nghĩa là: đổi luật mẫu riêng không phải chuyển dữ liệu cũ, nhưng cũng **không có số liệu tần suất dùng nào** để biết mẫu tin nhắn có phải việc thường dùng không.

---

## 2. Các màn Mẫu tin nhắn

Theo khung BotFather trong `CLAUDE.md`: màu từ theme Telegram, phông hệ thống, thanh đầu và nút gốc do Telegram vẽ, danh sách gom nhóm bo góc. Màu ngoài theme chỉ thuộc bộ trạng thái hoặc bộ 6 màu nhấn. Không thanh đáy tự vẽ, không nút nổi.

### 2.1 Công cụ `/v2/tools` (đã có, sửa)

Hiện trang này có hai dòng không bấm được: "Mẫu tin nhắn" ghi "Trong bot", "Bộ marketing" ghi "Sắp có" [đã xác minh `webapp/static/v2/pages-static.js:16–22`]. Trang chính có dòng "Công cụ" dẫn vào đây [đã xác minh `pages-hub.js:152`].

Sửa [đề xuất]:
- Dòng "Mẫu tin nhắn" thành dòng có `›`, icon nền xanh dương, dòng phụ "4 mẫu có sẵn · N mẫu riêng" (lấy từ `GET /api/templates`), dẫn tới `/v2/tools/templates`.
- Dòng "Bộ marketing": tuỳ câu trả lời câu hỏi Q1 (mục 9). Cho tới khi chủ dự án trả lời, giữ nhãn "Sắp có", không bấm được.
- Trang này phải có đủ trạng thái tải/lỗi/401 vì nó gọi API để lấy con số; nếu lỗi thì vẫn hiện hai dòng, chỉ bỏ con số.

**Câu hỏi chính trên khung nhìn đầu tiên:** "Có những công cụ nào?" Hai dòng, không cần cuộn.

### 2.2 Danh sách mẫu `/v2/tools/templates`

Ngày 23/10/2026: trạng thái lỗi mạng dùng khối lỗi dùng chung của mini app thay cho câu riêng của màn này.

**Câu hỏi chính:** *"Mẫu nào gửi được ngay cho khách này, và nó nói gì?"* Khung đầu tiên (390 px) phải thấy: thanh ngữ cảnh, và ít nhất 3 mẫu kèm hai dòng xem trước đã điền và nút "Sao chép".

Bố cục từ trên xuống [đề xuất]:
1. Tiêu đề lớn "Mẫu tin nhắn".
2. **Thanh ngữ cảnh** (một dòng bo góc): ảnh đại diện chữ cái đầu của khách + "Điền cho: Khách X · 2PN Sơn Trà 12tr", có `›` mở bảng chọn từ dưới lên (chọn khách, chọn căn). Chưa chọn thì ghi "Chưa chọn khách. Chỗ trống sẽ để [ ]". Căn lấy tự động từ "căn khách xem gần nhất" thì ghi nhỏ "căn khách xem gần nhất" (theo `context.listing_source` ở mục 3).
3. Nhóm "Mẫu có sẵn" (4 dòng): icon nền màu nhấn, tên mẫu đậm (bỏ emoji đầu, dùng `title`), hai dòng xem trước **đã điền**, chữ nhãn trạng thái nhỏ "Còn 2 chỗ trống" nếu câu còn `[giờ]`, `[ngày]`…, nút chữ "Sao chép" bên phải. Bấm vào dòng (ngoài nút) mở trang chi tiết.
4. Nhóm "Mẫu của bạn": cùng dạng; đầu nhóm có nút trong nội dung "Thêm mẫu" (không dùng MainButton, theo luật trang danh sách). Rỗng thì một dòng gợi ý "Bạn chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu bạn hay dùng." và nút "Thêm mẫu".
5. Nút gốc: BackButton hiện; MainButton ẩn; SecondaryButton ẩn.

Bốn trạng thái:

| Trạng thái | Hiện gì |
|---|---|
| Đang tải | thanh ngữ cảnh dạng khung xám + 4 dòng khung xám |
| Rỗng | **không có rỗng toàn trang** (luôn có 4 mẫu có sẵn, [đã xác minh]); chỉ nhóm "Mẫu của bạn" có thể rỗng, hiện như mục 4 ở trên |
| Lỗi mạng | "Không tải được danh sách mẫu. Kiểm tra mạng rồi thử lại." + nút "Thử lại"; giữ ngữ cảnh đã chọn |
| Hết phiên (401) | "Phiên đã hết hạn. Đóng ứng dụng rồi mở lại từ bot." (cùng chữ với các màn khác) |
| Thêm: khách/căn không tìm thấy | máy chủ bỏ qua mã lạ (mục 3); thanh ngữ cảnh ghi "Không tìm thấy khách này" và để chỗ trống |

### 2.3 Chi tiết mẫu `/v2/tools/templates/<khoá>`

`<khoá>` là khoá chữ của mẫu có sẵn (`chao`) hoặc mã mẫu riêng (`tpl:…`). Hai loại không trùng nhau được vì mã riêng luôn bắt đầu bằng `tpl:` [đã xác minh `db/clients.py:511`]. Dấu `:` trong đường dẫn đã dùng được cho mã căn (`server.py:572`, `quote(..., safe=":")`) [đã xác minh].

**Câu hỏi chính:** *"Câu sẵn sàng gửi là gì, còn chỗ nào phải tự điền?"* Khung đầu tiên phải thấy toàn bộ câu đã điền (mẫu có sẵn dài nhất khoảng 170 ký tự, vừa 4–5 dòng [suy luận từ `feat_templates.py:33–45`]) và MainButton.

Bố cục [đề xuất]:
1. Tiêu đề = tên mẫu; nhãn nhỏ "Có sẵn" hoặc "Mẫu của bạn".
2. Thanh ngữ cảnh như 2.2 (đổi khách/căn ở đây thì câu điền lại ngay).
3. **Ô chữ lớn chứa câu đã điền**, sửa tay được trước khi sao chép. Sửa ở đây **không lưu** vào mẫu (chỉ để điền `[giờ]`, `[ngày]`). Các chỗ còn `[ … ]` tô nền màu trạng thái "gấp" và có dòng "Còn 2 chỗ trống: [giờ], [ngày]".
4. Dòng nhỏ "Nội dung gốc" (thu gọn được) cho thấy mẫu với `{client_name}`… để môi giới hiểu chỗ nào tự điền.
5. Với mẫu của bạn: nhóm dòng "Sửa mẫu" (nếu Q2 = có) và "Xoá mẫu" (chữ màu destructive của theme). Xoá hỏi lại bằng `showConfirm`.
6. Nút gốc: BackButton hiện; **MainButton "Sao chép tin"**; SecondaryButton "Gửi qua Telegram" (mục 6, có điều kiện).

Bốn trạng thái: đang tải (khung xám ô chữ); rỗng không áp dụng (một mẫu luôn có nội dung, máy chủ cấm nội dung rỗng); mẫu không còn (bị xoá ở bot hoặc máy khác) → "Mẫu này không còn nữa." (cùng chữ bot, `feat_templates.py:139`) + nút "Về danh sách mẫu"; lỗi mạng; 401.

### 2.4 Thêm mẫu `/v2/tools/templates/new` (và Sửa mẫu `/v2/tools/templates/<mã>/edit` nếu Q2 = có)

**Câu hỏi chính:** *"Mẫu của tôi sẽ ra câu thế nào khi gửi?"*

Bố cục [đề xuất]:
1. Ô "Tên mẫu" (tối đa 60 ký tự, có bộ đếm).
2. Ô "Nội dung" (tối đa 2.000 ký tự, có bộ đếm).
3. Hàng nhãn bấm được để chèn chỗ trống vào vị trí con trỏ: "Tên khách", "Tên bạn", "Số phòng", "Khu vực", "Giá", "Giờ", "Ngày". Nhãn ghi chữ Việt; chèn mã `{client_name}`…
4. Khung "Xem trước" **chỉ tô màu các chỗ trống**, không điền thật. Câu điền thật xem ở trang chi tiết sau khi lưu [đề xuất]. Lý do: điền ngay trên giao diện thì phải chép luật điền vào JavaScript, trái luật "một hàm dùng chung" (mục 4); còn gọi máy chủ để điền thử thì phải thêm một đường mới.
5. Nút gốc: BackButton; **MainButton "Lưu mẫu"** (tắt khi tên hoặc nội dung rỗng). Có thay đổi chưa lưu thì bật xác nhận khi đóng app (`enableClosingConfirmation`, 6.2).
6. Lưu xong: thông báo "Đã lưu mẫu" + rung báo thành công, chuyển sang trang chi tiết của mẫu mới.

Trạng thái: đang lưu (MainButton quay, tắt); lỗi trường (tô đỏ đúng ô, chữ lý do dưới ô, đọc từ mảng `fields`); lỗi mạng (giữ chữ đã gõ, "Thử lại" gửi lại **cùng khoá chống gửi hai lần**); 401. Sửa mẫu có thêm "đang tải" và "mẫu không còn".

### 2.5 Lối vào từ thẻ khách

Bot có nút Mẫu tin nhắn trên thẻ khách [đã xác minh `feat_clients.py:1007–1008`]. Trang chi tiết khách v2 thêm một dòng `›` "Mẫu tin nhắn" trong nội dung, dẫn tới `/v2/tools/templates?client=<mã>` (ngữ cảnh điền sẵn khách đó) [đề xuất]. Không thêm nút gốc (MainButton/SecondaryButton của trang khách đã dùng cho "Căn hợp với khách" và "Đặt lịch xem", `navigation-2026-10-17.md` mục 5).

---

## 3. Đường máy chủ

Quy ước chung dùng nguyên `api-writes-2026-10-17.md` mục 1: thứ tự đọc thân → xác thực `initData` → kiểm sở hữu mọi mã trong đường dẫn và thân → khoá chống gửi hai lần → chạy lệnh; dạng lỗi `400 bad_field` có mảng `fields`; thân tối đa 64 KB (`413 too_large`, đã có ở `server.py` hàm `_body`) [đã xác minh]. Hai việc nền:

- **Thêm loại sở hữu `template`** vào `db/ownership.py` (`OWNER_TABLES`, hiện có listing/client/viewing/deal/share, dòng 7–13) [đã xác minh]. Khi đó mọi đường có tham số `{template}` tự được kiểm chủ ở `_ownership_ok` (`server.py:164–186`), và ma trận A/B tự phủ [suy luận từ `server.py:136–140`].
- **Không thêm động từ DELETE.** Máy chủ hôm nay chỉ có `do_OPTIONS`, `do_GET`, `do_PUT`, `do_POST` và chỉ cho phép `GET, PUT, POST, OPTIONS` [đã xác minh `server.py:388`, `445–455`]. Xoá đi bằng `POST …/delete`, cùng cách `deal-edit-2026-10-17.md` mục 8 đã chọn [đã xác minh dòng 164]. Khác với R17 của `api-coverage` (`DELETE /api/template/<id>`).

### T1. Danh sách và điền: `GET /api/templates?client_id=&listing_id=` (đã có, sửa)

Phản hồi `200`:
```
{
  "items": [
    {"key": "chao", "id": null, "builtin": true,
     "name": "👋 Chào khách mới", "title": "Chào khách mới",
     "content": "Chào {client_name}! …", "filled": "Chào Khách X! …",
     "blanks": ["[giờ]"], "unknown": []},
    {"key": "tpl:…", "id": "tpl:…", "builtin": false, "name": "…", "title": "…",
     "content": "…", "filled": "…", "blanks": [], "unknown": ["{client_phone}"],
     "updated_at": 1760000000}
  ],
  "context": {"client": {"id": "cli:…", "name": "Khách X"} | null,
              "listing": {"id": "tg:…", "label": "2PN Sơn Trà 12tr"} | null,
              "listing_source": "explicit" | "last_viewed" | null},
  "limits": {"name_max": 60, "content_max": 2000, "custom_max": 50, "custom_count": 0}
}
```
- `key` mới: khoá chữ của mẫu có sẵn, hoặc mã của mẫu riêng. Giữ `id` để không gãy (hiện không giao diện nào đọc, [đã xác minh]).
- `name` giữ đúng nhãn bot (có emoji, để so khớp với bot); `title` là tên bỏ emoji cho giao diện.
- `filled`, `blanks`, `unknown`, `context` đều do **hàm dùng chung** (mục 4) tính, không tính trong `webapp/`.
- `client_id`, `listing_id` của người khác, không tồn tại, hoặc căn đã xoá: **bỏ qua, không trả 404** (giữ cách của R15; một đường đọc không cần báo lỗi để vẫn hữu ích) và `context` ghi `null`. Không lộ tên của người khác [đã xác minh hành vi hiện tại, ca 4 mục 1.4].
- Đường đọc thuần: đếm mọi bảng trước và sau = không đổi.

### T2. Thêm mẫu riêng: `POST /api/templates`

Thân `{name, content}`. Bắt buộc header `Idempotency-Key` (đăng ký `idempotent=True` như `POST /api/clients`, `server.py:329–330`) [đã xác minh cơ chế có, `server.py:510–551`].

| Kiểm | Lỗi |
|---|---|
| Khoá lạ trong thân | `400 unknown_field` |
| `name` sau khi bỏ khoảng trắng rỗng / dài quá 60 | `400 bad_field` `name` `required` / `too_long` |
| `content` rỗng / dài quá 2.000 | `400 bad_field` `content` `required` / `too_long` |
| `content` có chỗ trống lạ | `400 bad_field` `content` `unknown_placeholder`, kèm `values: ["{client_phone}"]` (theo Q4) |
| Đã có 50 mẫu riêng | `409 limit_reached` (theo Q5) |
| Thiếu header khoá | `400 idempotency_key_required` |

Thành công `201 {item}` (cùng dạng một phần tử của T1, điền không ngữ cảnh). Gửi hai lần cùng khoá → **phát lại** phản hồi cũ, một dòng duy nhất trong bảng [theo `api-writes` mục 5].

### T3. Sửa mẫu riêng: `PUT /api/template/{template}` (chỉ khi Q2 = có)

Thân `{name?, content?}`, ít nhất một. Cùng luật kiểm như T2; thân rỗng → `400 nothing_to_change`; giá trị không đổi thì không ghi. Mẫu có sẵn hoặc của người khác → `404 not_found` (lớp sở hữu chặn trước khi chạy hàm). Cần hàm DB mới `update_template(tpl_id, broker_id, **fields)` có `WHERE broker_id = ?` và cập nhật `updated_at`. `PUT` tự an toàn khi bấm hai lần (ghi cùng giá trị), không cần khoá.

### T4. Xoá mẫu riêng: `POST /api/template/{template}/delete`

- Thành công `200 {"ok": true, "deleted": "tpl:…"}`.
- Của người khác / không tồn tại / mẫu có sẵn → `404 not_found`, cơ sở dữ liệu không đổi. (R17 ghi "xoá mẫu có sẵn thì 400"; tôi đề xuất 404 vì khoá mẫu có sẵn không phải một dòng trong bảng và lớp sở hữu trả 404 trước khi tới hàm. Ghi ở Q8.)
- `db.delete_template` thêm tham số `broker_id` và lọc theo chủ, như `delete_client` (`db/clients.py:497–507`) [đã xác minh mẫu có sẵn].
- Bấm hai lần: lần hai ra `404` vì dòng đã mất. Giao diện coi `404` sau lệnh xoá là "đã xoá" [đề xuất]. Không dùng khoá chống gửi hai lần cho đường này, vì kiểm sở hữu chạy trước khoá (`api-writes` mục 5) nên lần hai không bao giờ tới bước phát lại [suy luận].

### Không có đường "điền thử"

Không thêm đường xem trước cho form Thêm mẫu (mục 2.4). Lý do: mỗi đường mới là một bề mặt phải kiểm sở hữu; câu điền thật đã có ở T1 sau khi lưu.

---

## 4. Luật "cùng mẫu, cùng câu" giữa bot và web

### 4.1 Hàm dùng chung

Tạo mô-đun mới **`templates_core.py` ở gốc repo, không nhập thư viện Telegram** [đề xuất]. Chứa:

| Hàm | Việc | Ai gọi |
|---|---|---|
| `BUILTINS` | 4 mẫu có sẵn (chuyển nguyên từ `TPL_BUILTINS`), mỗi mẫu có `label` (đúng nhãn bot hôm nay) và `title` | bot, web |
| `find(broker_id, key)` → `{key, name, title, content, builtin, updated_at}` hoặc `None` | tra mẫu có sẵn theo khoá, mẫu riêng theo mã **có lọc chủ** | bot `tpl_use`, web T1/T3/T4 |
| `resolve_context(broker_id, client_id=None, listing_id=None)` → `(client, listing, source)` | khách phải của mình; căn: `listing_id` nếu của mình và chưa xoá, không thì **căn cuối cùng trong danh sách xem của khách mà vẫn của mình và chưa xoá**, không thì không có | bot `tpl_use`, web T1 |
| `render(content, broker, client=None, listing=None)` → chữ thô | điền **một lượt** bằng biểu thức chính quy (sửa lỗi điền dây chuyền); cùng bảng giá trị mặc định như `_fill_tpl` hôm nay | bot, web |
| `blanks(text)`, `unknown_placeholders(content)` | liệt kê `[giờ]`… còn lại và `{…}` lạ | web T1/T2, bot bước thêm mẫu (theo Q4) |
| `validate(name, content, existing_count)` → danh sách `(trường, lý do)` | luật độ dài, rỗng, chỗ trống lạ, giới hạn số mẫu | bot `_handle_add_template`, web T2/T3 |

`feat_templates._fill_tpl` giữ lại làm tên gọi khác của `templates_core.render`, để test `tests/test_html_escape.py:115–129` và đột biến của commit `a482822` vẫn chạy [đề xuất].

### 4.2 Luật

- **Cùng đầu vào (môi giới, khoá mẫu, mã khách, mã căn) → cùng chữ thô**, dù đi đường bot hay web. Phép so: lấy chữ bot gửi trong `tpl_use`, bỏ dòng tên mẫu và dòng hướng dẫn cuối, bỏ thoát HTML; so với `filled` của T1.
- **Thoát HTML chỉ ở chỗ gửi**: bot thoát ở `edit_message_text` (`feat_templates.py:153`, giữ nguyên); web trả chữ thô trong JSON, giao diện đặt bằng `textContent` hoặc `UI.esc` [đã xác minh `UI.esc` có trong `pages-static.js:7`]. Có test: T1 trả `&` chứ không phải `&amp;`.
- **Đổi hành vi bot có chủ đích** (ghi rõ trong test, không lẫn vào phép so): (a) bot thôi dùng căn đã xoá làm căn điền; (b) điền một lượt thay vì dây chuyền; (c) bot từ chối tên/nội dung quá dài và (theo Q4) chỗ trống lạ khi thêm mẫu, nhắc lại và giữ bước.
- **Không chép luật vào giao diện.** Giao diện không tự điền chỗ trống; mọi câu đã điền đến từ máy chủ.

---

## 5. Bộ marketing: nó thật ra là gì

### 5.1 Bằng chứng

| Chỗ | Nói gì | Nhãn |
|---|---|---|
| Mọi tệp `.py` (bot, `webapp/`, `db/`, test) | 0 lần có chữ "marketing" | [đã xác minh, tìm không phân biệt hoa thường, bỏ bản sao cũ `TrueNestAssistant/TrueNestAssistant/`] |
| `webapp/static/v2/pages-static.js:19` | dòng "Bộ marketing — Đang được dựng cho ứng dụng này", nhãn "Sắp có", không bấm được | [đã xác minh] |
| `pages-hub.js:152` | dòng phụ của Công cụ: "Mẫu tin nhắn, bộ marketing" | [đã xác minh] |
| `docs/design/api-coverage-2026-10-17.md:287` | "Bộ marketing — không có — nhãn Sắp có"; dòng 40: bỏ màn Stitch 07 và 22 "vì là đồ marketing" | [đã xác minh] |
| `docs/design/navigation-2026-10-17.md:76` | hàng 26 "Bộ marketing — S07, S22 — Chưa có API"; dòng 117 đặt đường `/v2/tools/marketing` | [đã xác minh] |
| `stitch_ui/screens/07_marketing_kit_copywriting_truenes.html` | trang quảng cáo **TrueNest cho môi giới khác**: tiêu đề "Đột phá doanh thu cho môi giới…", ba giá trị cốt lõi, hai bài đăng mẫu (một cho nhóm Facebook môi giới, một cho kênh Telegram) có liên kết bot, câu "Hơn 1.420 môi giới… đã tham gia" | [đã xác minh: đọc chữ của tệp] |
| `stitch_ui/screens/22_marketing_kitmd.md` | danh sách ấn phẩm: ảnh vuông mạng xã hội, băng rôn quảng cáo, đầu thư email, trang bài viết quảng cáo; tất cả quảng cáo chính TrueNest | [đã xác minh] |
| `docs/design/claude-design-prompts-2026-10-17.md:643, 649` | đổi nghĩa thành "ảnh/bài quảng cáo" và dòng phụ "Ảnh và bài đăng sẵn" cho môi giới dùng | [đã xác minh] |
| `ui/botfather/21-cong-cu.html` | mẫu duyệt: Bộ marketing "Sắp có", không có màn con | [đã xác minh] |

Con số "1.420 môi giới" là bịa: cơ sở dữ liệu thật có 2 môi giới [đã xác minh], và `api-coverage` mục 1.23 đã liệt nó vào nhóm "không được nối vào số giả" [đã xác minh dòng 201].

**Kết luận:** "Bộ marketing" không có máy chủ, không có bot, không có định nghĩa thống nhất. Có ba nghĩa đang trôi nổi:
- **Nghĩa Stitch**: tài liệu quảng bá TrueNest để môi giới mời đồng nghiệp. Phần chạy được của nghĩa này **đã có** ở trang Giới thiệu bạn (`GET /api/referral`, `server.py:365`; liên kết mời + tiến độ, `api_clients_deals.py:84–97`) [đã xác minh].
- **Nghĩa của bản yêu cầu thiết kế**: "ảnh và bài đăng sẵn" để môi giới quảng cáo căn của mình. Phần chữ của nghĩa này **đã có** ở Bài đăng của từng căn: `GET/PUT /api/post/{listing}` (`server.py:295–300`, `api.py:468–487`), 5 ngôn ngữ (`feat_write.py:368`), bài theo mẫu không dùng AI (`feat_write.generate_post`, `feat_write.py:62`) [đã xác minh]. Phần **ảnh quảng cáo** (poster, băng rôn) không có gì [đã xác minh: không có mã dựng ảnh].
- **Nghĩa rộng**: thư viện ảnh/băng rôn tự dựng. Không có gì, là một dự án riêng.

### 5.2 Phạm vi tối thiểu đề xuất (chờ Q1)

**"Bài đăng sẵn"**, `/v2/tools/marketing` [đề xuất]:
- **Câu hỏi chính:** *"Căn nào đã có bài đăng sẵn để dán lên nhóm, bằng những thứ tiếng nào?"*
- Danh sách căn đang đăng (thẻ căn nhỏ có ảnh, giá, khu vực theo bố cục `UI/Main.dc.html`), mỗi thẻ có nhãn ngôn ngữ đã có bài ("VI", "EN"…), nút "Sao chép bài" (bài tiếng Việt) ngay trên thẻ. Bấm thẻ mở trang Bài đăng đã có `/v2/listings/<id>/post`.
- Không có đường ghi mới. Cần **một trường đọc mới**: `post_langs` trong từng phần tử của `GET /api/listings` (gọi `db.get_saved_post_langs` cho từng căn, hàm đã có, `api.py:475`), hoặc một đường gộp `GET /api/posts` trả `[{listing_id, langs}]`. Đề xuất đường gộp để không làm chậm danh sách căn [đề xuất; số căn mỗi môi giới hôm nay chưa đo trên dữ liệu thật vì cơ sở thật gần rỗng].
- Bốn trạng thái: tải; rỗng ("Chưa có căn nào có bài đăng. Mở một căn rồi bấm Bài đăng để tạo."); lỗi mạng; 401.
- Không làm: ảnh quảng cáo, chấm "điểm SEO", tự đăng vào nhóm Facebook/kênh Telegram (mục 1.23 của `api-coverage` đã liệt là không có máy chủ).

---

## 6. Dùng một mẫu từ mini app: sao chép, điền, gửi

### 6.1 Ba cách đưa câu tới khách

| Cách | Cần gì | Phiên bản Telegram | Đường lùi | Nhãn |
|---|---|---|---|---|
| **Sao chép** (hành động chính) | `navigator.clipboard.writeText` (của trình duyệt, không phải của Telegram) | không phụ thuộc | không được thì chọn sẵn toàn bộ chữ trong ô và báo "Nhấn giữ để sao chép" | WebView của Telegram có cho ghi bộ nhớ tạm không: [chưa kiểm], nhóm C |
| **Gửi qua Telegram, đợt 1** | `openTelegramLink('https://t.me/share/url?…')` mở hộp chọn chat | 6.1 | ẩn SecondaryButton và nút thay; chỉ còn Sao chép | `t.me/share/url` có nhận chỉ chữ mà không có liên kết không: [chưa kiểm] |
| **Gửi qua Telegram, đợt sau** | máy chủ gọi `savePreparedInlineMessage` với một kết quả dạng bài chữ, app gọi `shareMessage` | 8.0 | như trên | `webapp/` hôm nay chưa gọi Bot API nào ngoài việc dùng mã bot để kiểm `initData` [đã xác minh `server.py:15–16, 69–70`; không có `api.telegram.org` trong `webapp/*.py`]. Thời hạn tin chuẩn bị sẵn: [chưa kiểm] |

Khách của môi giới thường chat qua Zalo chứ không phải Telegram [chưa kiểm; suy ra từ việc bot chỉ bảo "copy đoạn trên gửi cho khách", `feat_templates.py:153`]. Vì vậy **Sao chép là MainButton**, Gửi qua Telegram là phụ.

Phát hiện phụ: hàm `openTelegramShare` hiện có **không kiểm phiên bản** trước khi gọi `openTelegramLink` (`platform.js:166–172`), trong khi `openBotLink` ngay dưới có kiểm `since('6.1')` (`platform.js:177`) [đã xác minh]. Lượt giao diện phải thêm kiểm này.

### 6.2 Các tính năng Telegram dùng trên ba màn, kèm kiểm phiên bản

| Tính năng | Ở đâu | `isVersionAtLeast` | Thiếu thì |
|---|---|---|---|
| BackButton | mọi màn con | 6.1 | nút trong nội dung (đã có cơ chế ở `platform.js`) |
| MainButton "Sao chép tin" / "Lưu mẫu" | chi tiết, form | có từ đầu | nút trong nội dung |
| SecondaryButton "Gửi qua Telegram" | chi tiết | 7.10 | nút chữ trong nội dung, cũng chỉ hiện khi có `openTelegramLink` (6.1) |
| `showConfirm` "Xoá mẫu này?" | chi tiết mẫu riêng | 6.2 | `confirm` của trình duyệt (đã có, `platform.js:158–162`) |
| `enableClosingConfirmation` | form khi có thay đổi chưa lưu | 6.2 | không làm gì |
| `disableVerticalSwipes` | chỉ khi bảng chọn khách/căn đang mở | 7.7 | không làm gì |
| Rung | `selectionChanged` khi đổi khách/căn; `impactOccurred` khi bấm Sao chép; `notificationOccurred` báo sao chép/lưu/xoá thành công hay lỗi | 6.1 | không làm gì |
| `shareMessage` | đợt sau | 8.0 | Sao chép |

Không dùng CloudStorage/DeviceStorage cho mẫu (mẫu là dữ liệu nghiệp vụ, luật A6). Được lưu khách/căn chọn gần nhất làm tuỳ chọn giao diện.

### 6.3 Mã mở trực tiếp

Đề xuất `startapp` = `t` cho danh sách mẫu (chữ `t` chưa dùng; bảng hiện có `h l c v d s x p new_l new_c new_v`, `router.js:192–193`) [đã xác minh bảng]. Chi tiết mẫu và form không có mã. Không cần mã cho Bộ marketing.

---

## 7. Lượt dựng cho Codex (chia theo tệp)

**Điều kiện trước:** lượt Codex đang sửa `webapp/`, `utils.py`, `feat_*.py` đã commit xong. Mỗi lượt sở hữu đúng danh sách tệp của nó; hai lượt không chạy song song nếu chung tệp.

Mọi lượt: test đỏ trước, xanh sau; tên test theo hành vi; mọi vòng duyệt khẳng định danh sách không rỗng trước; **bằng chứng đột biến**: gỡ từng luật bằng monkeypatch trong tiến trình (không sửa tệp) → đúng test của luật đó đỏ, rồi khôi phục; ghi kết quả vào thông điệp commit.

### Lượt 0. Ghim hành vi bot hiện tại (chỉ test)
- Tệp: `tests/test_templates_parity.py` (mới).
- Việc: với 4 mẫu có sẵn + 1 mẫu riêng × các ngữ cảnh {không khách; khách không có căn đã xem; khách có căn đã xem; khách của người khác; mẫu riêng của người khác}, chạy `tpl_use` **trên mã hiện tại**, lưu chữ thô (bỏ dòng tên, dòng hướng dẫn, bỏ thoát HTML) thành giá trị kỳ vọng cố định trong tệp test.
- Đột biến: đổi một giá trị mặc định trong `_fill_tpl` (ví dụ `anh/chị`) → test ghim đỏ.

### Lượt 1. Hàm dùng chung + bot + DB
- Tệp: `templates_core.py` (mới), `feat_templates.py`, `db/clients.py` (`get_template`/`delete_template` có lọc chủ, `update_template`, `count_templates`), `db/ownership.py` (thêm `template`), `db/__init__.py` (xuất hàm mới), `tests/test_templates_core.py` (mới), `tests/test_templates_parity.py` (đánh dấu ba thay đổi có chủ đích ở mục 4.2).
- Test: điền một lượt (ca "Moi gioi {price}"); căn đã xoá không được dùng; căn của người khác trong danh sách xem không được dùng; `find` không trả mẫu của người khác; `validate` từng lý do; bot từ chối nội dung 2.001 ký tự và giữ bước; `delete_template` với chủ khác không xoá gì; test ghim lượt 0 vẫn xanh ở mọi ca không thuộc thay đổi có chủ đích; `test_html_escape` vẫn xanh.
- Đột biến: bỏ lọc căn đã xoá → đúng test căn đã xoá đỏ; quay về điền dây chuyền → test điền một lượt đỏ; bỏ `broker_id` trong `delete_template` → test xoá chéo đỏ.

### Lượt 2. Đường máy chủ
- Tệp: `webapp/server.py` (đăng ký T2, T3 nếu Q2 = có, T4; T1 trỏ sang mô-đun mới), `webapp/api_templates.py` (mới; chuyển `templates_api` ra khỏi `webapp/api_clients_deals.py`), `webapp/api_clients_deals.py` (xoá hàm cũ), `tests/test_api_templates.py` (mới).
- Test: T1 trả `key`, `title`, `blanks`, `context.listing_source = last_viewed` khi chỉ có khách; T1 không ghi gì (ảnh chụp toàn cơ sở dữ liệu trước/sau bằng nhau); T1 với căn đã xoá → `context.listing = null`; T1 trả `&` thô; T2 từng lỗi trong bảng; T2 gửi hai lần cùng khoá → một dòng và phản hồi phát lại; T2 thiếu khoá → 400; T4 B xoá mẫu của A → 404 và cơ sở dữ liệu không đổi; T4 khoá `chao` → 404; T4 hai lần → 200 rồi 404; **bot và web cùng câu**: với mọi ca của lượt 0, `filled` của T1 bằng chữ bot. Ma trận A/B có sẵn (`tests/test_backend_hardening.py`) tự phủ đường mới; nâng con số "số đường ghi tối thiểu" cho đúng.
- Đột biến: bỏ `template` khỏi `OWNER_TABLES` → test xoá chéo đỏ; bỏ `idempotent=True` → test gửi hai lần đỏ; cho T1 gọi một bản sao cũ của `_fill_tpl` không có bước tìm căn đã xem → test cùng câu đỏ.

### Lượt 3. Giao diện Mẫu tin nhắn
- Tệp: `webapp/static/v2/pages-tools.js` (mới: `/tools`, `/tools/templates`, `/tools/templates/new`, `/tools/templates/:key`, `/tools/templates/:id/edit`; đăng ký `new` **trước** `:key`), `webapp/static/v2/pages-static.js` (bỏ `/tools`), `webapp/static/v2/api2.js` (bốn lời gọi), `webapp/static/v2/platform.js` (hàm sao chép dùng chung, kiểm 6.1 trong `openTelegramShare`), `webapp/static/v2/router.js` (mã `t`), `webapp/static/v2/index.html` (thẻ script), `webapp/static/v2/pages-more.js` (dòng "Mẫu tin nhắn" trên chi tiết khách), `docs/design/navigation-2026-10-17.md` (bản đồ trang, bảng chạm mục 3.3, bảng nút mục 5).
- Test: `tests/test_miniapp_cleanup.py` (cổng lớp: không mã màu hex, không `fetch(` ngoài `api2.js`, không `window.Telegram`/`location` ngoài `platform.js`) tự phủ tệp mới khi có trong `index.html` [đã xác minh `tests/test_miniapp_cleanup.py:92–107`]; thêm test: tệp mới có trong `index.html`, và trang chi tiết không tự vẽ nút Quay lại.
- Đột biến: thêm một `fetch('/api/templates')` vào `pages-tools.js` trong bộ nhớ → cổng lớp đỏ (mẫu đột biến đã có ở dòng 104–107).

### Lượt 4. Bộ marketing (chỉ sau khi chủ dự án trả lời Q1)
- Nếu Q1 = "Bài đăng sẵn": tệp `webapp/api.py` hoặc `webapp/api_posts.py` (mới, `GET /api/posts`), `webapp/server.py` (một đường), `tests/test_api_posts.py`, `webapp/static/v2/pages-tools.js` (`/tools/marketing`), `webapp/static/v2/api2.js`.
- Test: chỉ trả căn của mình, không trả căn đã xoá; đường đọc không ghi gì; B không thấy ngôn ngữ bài của A. Đột biến: bỏ lọc chủ → test đỏ.
- Nếu Q1 = "bỏ": chỉ sửa `pages-tools.js` và `pages-hub.js` (bỏ dòng và chữ "bộ marketing").

### Lượt 5 (sau, chung với chia sẻ căn P5). Gửi bằng `shareMessage`
- Ghi lại để không quên; không thuộc đợt này. Cần một đường máy chủ gọi Bot API `savePreparedInlineMessage` (chưa có ở đâu trong `webapp/`), dùng chung với chia sẻ căn.

---

## 8. Cổng nghiệm thu

Máy chủ và bot:
1. Bảng "bot và web cùng câu" xanh trên mọi ca, và đỏ khi gỡ bước tìm căn đã xem (đột biến).
2. Ma trận A/B: B dùng mã của A ở mọi đường mẫu → 404, cơ sở dữ liệu không đổi; A dùng mã của mình → 2xx (đối chứng dương).
3. T1 không ghi gì; T2 gửi hai lần → một dòng.
4. Toàn bộ test hiện có vẫn xanh, kể cả `tests/test_html_escape.py` và `tests/test_high_fixes.py` (hai test về nút mẫu và bước thêm mẫu, dòng 335 và 517).
5. Bot: chạy tay một lượt trong Telegram thật: menu → Mẫu tin nhắn → Báo giá (từ thẻ khách có căn đã xem) → câu giống hệt câu web cho cùng khách.

Giao diện (theo danh sách cổng trong `CLAUDE.md`):
6. Theme sáng, tối, và một theme có màu nút không phải xanh: không chữ nhạt trên nền sáng, thanh đầu/đáy đổi theo.
7. Không mã màu hex ngoài `tokens.css`; `window.Telegram`, `location.search`, `fetch(` chỉ trong lớp bọc nền tảng và `api2.js`.
8. Ảnh 390 px của cả ba màn ở cả bốn trạng thái, đặt cạnh `UI/Main.dc.html`. Khung đầu tiên: danh sách thấy ≥ 3 mẫu có xem trước và nút Sao chép; chi tiết thấy trọn câu đã điền và MainButton; không cần cuộn.
9. Màu ngoài theme chỉ thuộc bộ trạng thái hoặc bộ 6 màu nhấn.
10. Mở trong Telegram thật, ít nhất một máy iOS hoặc Android: Sao chép rồi dán vào một app chat khác ra đúng câu; Gửi qua Telegram mở hộp chọn chat (hoặc nút bị ẩn đúng cách nếu thiếu tính năng); xoá có hộp hỏi lại; BackButton ẩn ở trang chính.
11. Bảng chạm mục 9 của tài liệu này được chép vào `navigation-2026-10-17.md` mục 3.3 và mục 12.

---

## 9. Bản đồ trang và số chạm

Thêm vào cây ở `navigation-2026-10-17.md` mục 3.1 [đề xuất]:
```
├─ Công cụ                            /v2/tools
│   ├─ Mẫu tin nhắn                   /v2/tools/templates          t
│   │   ├─ Chi tiết mẫu               /v2/tools/templates/<khoá>
│   │   ├─ Thêm mẫu                   /v2/tools/templates/new
│   │   └─ Sửa mẫu (nếu Q2 = có)      /v2/tools/templates/<mã>/edit
│   └─ Bộ marketing (theo Q1)         /v2/tools/marketing
```

Đếm theo quy tắc của `navigation` mục 3.1: "chạm" = số lần bấm để màn của hành động hiện ra; bấm trong hộp của Telegram không tính.

| Hành động | Đường đi | Chạm |
|---|---|---|
| Xem các mẫu | Công cụ → Mẫu tin nhắn | 2 |
| Sao chép một mẫu (chưa gắn khách) | Công cụ → Mẫu tin nhắn → nút Sao chép trên dòng | 2 (nút Sao chép nằm ngay trên màn thứ 2) |
| Mở chi tiết để sửa tay chỗ `[giờ]` | Công cụ → Mẫu tin nhắn → dòng mẫu | 3 |
| Mẫu đã điền cho một khách | Khách → thẻ khách → dòng Mẫu tin nhắn | 3 |
| hoặc | Công cụ → Mẫu tin nhắn → thanh ngữ cảnh (bảng chọn khách) | 3 |
| Thêm mẫu riêng | Công cụ → Mẫu tin nhắn → Thêm mẫu | 3 |
| Xoá mẫu riêng | Công cụ → Mẫu tin nhắn → dòng mẫu → Xoá mẫu | 4 (kèm hộp hỏi lại) |
| Bộ marketing | Công cụ → Bộ marketing | 2 |

**Ngoại lệ vượt 2 chạm:** mẫu đã điền cho một khách (3), mở chi tiết (3), thêm mẫu (3), xoá mẫu (4). Bot cũng cần 3 lần bấm cho việc đầu: menu → (Khách → khách) hoặc Mẫu tin nhắn → mẫu [suy luận từ `utils.py:42` và `feat_clients.py:1007`]. Thêm và xoá mẫu là việc ít làm [suy luận; không có số liệu tần suất, cơ sở thật có 0 mẫu riêng]. Việc "mẫu đã điền cho một khách" có thể là việc thường dùng: bot đặt Mẫu tin nhắn ngay ở menu chính [đã xác minh `utils.py:42`]. Xem Q7.

---

## 10. Câu hỏi cho chủ dự án

Mỗi câu kèm khuyến nghị. Không câu nào được tự quyết trong lượt code.

| # | Câu hỏi | Lựa chọn | Khuyến nghị |
|---|---|---|---|
| Q1 | "Bộ marketing" là gì? | **A.** Bài đăng sẵn của các căn (dùng bài đăng đã có, chỉ thêm một đường đọc). **B.** Tài liệu quảng bá TrueNest để mời môi giới khác (như màn Stitch). **C.** Ảnh, băng rôn quảng cáo căn tự dựng. **D.** Bỏ dòng này cho tới khi có định nghĩa. | **A** nếu muốn có ngay: không có đường ghi mới, dùng lại thứ đã chạy. **Không B**: phần chạy được đã có ở Giới thiệu bạn, phần còn lại là chữ quảng cáo có số bịa. **Không C** trong mini app này: không có máy chủ dựng ảnh, là dự án riêng. Nếu chưa chắc thì **D**, vì nhãn "Sắp có" lâu ngày là lời hứa suông. |
| Q2 | Cho sửa mẫu riêng trên web không? Bot không có sửa. | **A.** Có (T3), bot thêm sau. **B.** Không, chỉ thêm và xoá như bot. | **A.** Sửa một chữ mà phải xoá rồi thêm lại là khoảng 7 chạm và phải gõ lại cả nội dung [suy luận, đếm theo bảng mục 9]. Đây là thêm khả năng, không phải luật khác bot, nên không vi phạm "web không có luật khác bot". |
| Q3 | Khi chỉ chọn khách, có tự lấy căn khách xem gần nhất để điền không? | **A.** Có, cho cả bot và web (giống bot hôm nay, bỏ căn đã xoá). **B.** Không, web bắt chọn căn tay; bot đổi theo. | **A.** Giữ được hành vi bot đang chạy, và chỉ cách này mới cho "cùng mẫu, cùng câu" mà không phải đổi bot nhiều. Giao diện ghi rõ "căn khách xem gần nhất" để môi giới biết. |
| Q4 | Mẫu có chỗ trống lạ (ví dụ `{client_phone}`) thì sao? Hôm nay bot nhận và gửi nguyên dấu ngoặc cho khách. | **A.** Cả bot và web từ chối khi lưu, chỉ ra chỗ sai. **B.** Web từ chối, bot vẫn nhận (kiểu "bot dễ, web chặt" của listing-quality). **C.** Cả hai nhận, chỉ cảnh báo. | **A.** Mẫu là chữ môi giới tự gõ để gửi khách; ngoặc lạ lọt tới khách là lỗi thấy ngay. Cơ sở thật có 0 mẫu riêng nên không mẫu cũ nào bị ảnh hưởng [đã xác minh]. |
| Q5 | Giới hạn: tên 60 ký tự, nội dung 2.000 ký tự, 50 mẫu riêng mỗi người? | **A.** Dùng các số này. **B.** Số khác. | **A.** Tin Telegram tối đa 4.096 ký tự [chưa kiểm trong phiên này], bot gửi kèm tên và dòng hướng dẫn; 2.000 để dư. 50 mẫu đủ cuộn một màn. |
| Q6 | Gửi qua Telegram làm theo cách nào? | **A.** Đợt này chỉ Sao chép + thử `t.me/share/url` trên máy thật; `shareMessage` làm chung với chia sẻ căn sau. **B.** Làm `shareMessage` luôn đợt này. | **A.** `shareMessage` cần đường máy chủ gọi Bot API mà `webapp/` chưa có, nên làm một lần cho cả căn và mẫu. |
| Q7 | "Mẫu tin nhắn" có lên trang chính không? | **A.** Giữ trong Công cụ, thêm lối vào từ thẻ khách (3 chạm cho mẫu đã điền). **B.** Thêm một dòng ở trang chính (2 chạm), trang chính thành 10 dòng. | **A** cho đợt này, rồi đếm số lần mở màn mẫu sau 2 tuần dùng thật. Đổi trang chính là sửa tài liệu điều hướng đã duyệt, chỉ nên làm khi có số. |
| Q8 | Xoá mẫu có sẵn, hoặc gọi lệnh xoá với khoá mẫu có sẵn, trả gì? | **A.** Không xoá được, trả 404 như mẫu không tồn tại. **B.** Trả 400 như R17 ghi. **C.** Cho ẩn mẫu có sẵn theo từng người. | **A.** Không cần nhánh riêng; lớp sở hữu đã trả 404. Bot cũng không cho xoá mẫu có sẵn [đã xác minh `feat_templates.py:135`]. |
| Q9 | Có điền `{time}`, `{date}` từ buổi xem sắp tới của khách không? Hôm nay bot luôn để `[giờ]`, `[ngày]`. | **A.** Không trong đợt này; màn chi tiết cho sửa tay trước khi sao chép. **B.** Có, cho cả bot và web. | **A.** Chọn buổi nào khi khách có nhiều buổi là một quyết định riêng; sửa tay đủ dùng. |

---

## 11. Những gì tôi chưa đọc hoặc chưa kiểm

- Chưa chạy `tpl_use` của bot với căn đã xoá; hành vi bot ở ca 3 mục 1.4 là [suy luận] từ việc không có dòng kiểm trạng thái.
- Chưa đọc các màn v2 khác để đo chiều cao khung nhìn thật của 390 px trong Telegram; "≥ 3 mẫu thấy được" là [chưa kiểm].
- Chưa thử ghi bộ nhớ tạm, `t.me/share/url` chỉ có chữ, `shareMessage` trên máy thật (nhóm C).
- Chưa đọc `feat_write.py` ngoài các dòng dẫn ở mục 5; chưa kiểm bài đăng lưu ở bảng nào.
- Số dòng trong `webapp/server.py`, `utils.py`, `feat_*.py` có thể trôi vì lượt Codex đang chạy.
- Phép đo ở mục 1.4 chạy bằng `C:\Users\quock\AppData\Local\Temp\claude\d--TrueNest-TrueNestAssistant\1b5767dc-7e70-451f-a1d5-106e1c723d1a\scratchpad\m\probe.py` trên cơ sở dữ liệu tạm; đếm trên cơ sở thật bằng `…\scratchpad\m\count.py`, mở chế độ chỉ đọc.
