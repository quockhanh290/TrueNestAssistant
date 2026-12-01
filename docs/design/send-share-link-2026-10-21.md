# Tin gửi khách phải kèm link trang /s/ — đặc tả 21/10/2026

Trạng thái: đặc tả, chưa có dòng code nào được sửa. Mọi số dòng dưới đây là dòng trong cây
`D:\TrueNest\TrueNestAssistant` (không phải các bản sao `TrueNestCodex*` hay thư mục lồng
`TrueNestAssistant\TrueNestAssistant`, các bản đó lệch dòng). Tài liệu này chỉ đọc code, chưa
chạy bot, chưa chạy test, chưa mở cơ sở dữ liệu thật.

Nhãn dùng trong tài liệu: **[đã đọc code]** = đã đọc đường chạy thật; **[chưa chạy]** = suy ra
từ code nhưng chưa chạy thử; **[chưa ai kiểm]** = chưa có bằng chứng.

---

## 1. Hiện trạng đo được

### 1.1 Trả lời thẳng: tin gửi khách hiện nay có link /s/ chưa?

**Chưa. Không đường nào đưa link /s/ vào chữ mà khách nhận.** [đã đọc code]

| Đường | Tin khách nhận | Link /s/ trong tin | Trang /s/ có được tạo |
|---|---|---|---|
| Bot, nhiều căn (1 đến 4), `send2client` | Tin soạn sẵn 5 ngôn ngữ (`feat_sendclient.py:362-407`), môi giới bấm Copy (`:498-514`) rồi tự gửi | Không | Có, nhưng chỉ khi môi giới bấm "Đã gửi cho khách" (`:517-548`, tạo ở `:536`), tức là sau khi tin đã soạn và có thể đã sao chép. Link chỉ hiện cho môi giới trong tin xác nhận (`:541`) |
| Bot, một căn, `client:send:<khách>:<căn>` | Tin tiếng Việt cố định (`feat_clients.py:1968-1976`), kèm số điện thoại môi giới nếu có | Không | Không. Đường này không gọi `create_share_page`. Vẫn ghi "đã gửi" ngay lúc soạn (`:1958`) |
| Web, gửi từ "Căn hợp với khách" (`pages-more.js:98-116`) | Mini app gọi `POST /api/share`, rồi mở Telegram chia sẻ với `url` = link /s/ và `text` = tiêu đề "Căn cho <tên khách>" (`platform.js:197-205`) | Có, nhưng là bản thân URL của lệnh chia sẻ, không có tin soạn, không có mô tả từng căn, không có ngôn ngữ | Có, tạo trước khi gửi (`api.py:699`) |
| Web, chia sẻ một căn từ trang chi tiết (`pages-listings.js:31-40`) | Như trên, không có `client_id` | Có (cùng cách) | Có, không ghi "đã gửi" cho khách nào (`api.py:697` chỉ ghi khi có `client_id`) |
| Bot, gửi cho môi giới khác (`mpick:send`, `feat_match.py`) | Không thuộc phạm vi này (là liên môi giới, không phải gửi khách) | — | — |

Hệ quả đo được: ở bot, thứ tự "soạn tin, môi giới sao chép, rồi mới tạo trang" làm cho tin
sao chép **không thể** chứa link (token chưa tồn tại lúc soạn). Môi giới muốn gửi link phải tự
chép link từ tin xác nhận và dán thêm. [đã đọc code]

### 1.2 Trường hợp: một căn, nhiều căn, ngôn ngữ, gói

- **Gói.** Cả hai phía đi qua `send_rules.send_refusal` (`db/send_rules.py:7-32`), chức năng
  `send2client` yêu cầu gói Pro (`db/gate.py:19`). Free bị từ chối trước khi tạo trang và trước
  khi ghi "đã gửi": bot ở `feat_sendclient.py:198` (lúc bắt đầu), `:530` (lúc bấm gửi),
  `feat_clients.py:1955`; web ở `api.py:690-695` (mã 402). Test hiện có:
  `tests/test_send_parity.py:61-70`. [đã đọc code]
- **Nhiều căn.** Tối đa 4 căn (`SEND_MAX_LISTINGS = 4`, `db/send_rules.py:5`; bot lặp lại hằng
  `MAX_PICK = 4`, `feat_sendclient.py:38`). Trang /s/ có từ 2 căn trở lên thì có danh sách, nút
  "So sánh N căn" và màn so sánh (`webapp/share.py:902-923`). Màn so sánh **không có URL riêng**:
  là một view trong cùng trang, mở bằng đoạn `#so-sanh` (`webapp/share.py:803`). [đã đọc code;
  đoạn `#so-sanh` chưa chạy thử]
- **Một căn.** Trang chỉ có view chi tiết, không có so sánh (`webapp/share.py:902-903`).
- **Ngôn ngữ.** Tin bot có 5 ngôn ngữ vi/en/ko/zh/ru (`feat_sendclient.py:41-47`, `:453-495`).
  Trang /s/ luôn tiếng Việt: `lang="vi"` cứng ở `webapp/share.py:934`; bảng `share_pages` không
  có cột ngôn ngữ (`db/core.py:711-721`); `create_share_page` không nhận ngôn ngữ
  (`db/share.py:33-34`). Web không có khái niệm ngôn ngữ cho tin gửi khách. Quyết định 19/10
  ("/s/ theo ngôn ngữ lúc gửi + nút đổi") **chưa được làm**. [đã đọc code]

### 1.3 Token /s/

- Tạo ở một chỗ: `db/share.py:33-52` (`create_share_page`), token do `secrets.token_urlsafe(9)`
  sinh ra, 12 ký tự, thử lại tối đa 10 lần nếu trùng (`:12`, `:21-30`).
- **Tạo mới mỗi lần gọi, không bao giờ dùng lại.** Không có hàm tìm trang cũ cùng bộ căn. Mỗi
  lần bot bấm "Đã gửi" hoặc web gọi `POST /api/share` là một trang mới. Web có
  `Idempotency-Key` chống gửi lặp do bấm đúp hoặc mạng (`api2.js:232-234`); bot không cần vì
  phiên `send2client` bị `pop` ngay lúc gửi (`feat_sendclient.py:522`). [đã đọc code]
- Hết hạn: 30 ngày (`SHARE_TTL_DAYS = 30`, `db/share.py:15`; test ghim ở
  `tests/test_send_parity.py:80`). Trang hết hạn hoặc bị huỷ thì `get_share_page` trả `None`
  (`db/share.py:68-69`) và khách thấy trang lỗi 410. Không có gia hạn, không báo trước. Môi giới
  huỷ được (`db/share.py:114-124`, `api.py:730`).
- Chủ sở hữu: trang gắn `broker_id` và `client_id`; danh sách `list_share_pages`/`/api/shares`.

### 1.4 Biến môi trường

- Link /s/ chỉ cần **`WEBAPP_URL`** (`config.py:65`, mặc định `http://localhost:8080`). Bot và web
  đều ghép `config.WEBAPP_URL.rstrip('/') + '/s/' + token` bằng hai đoạn code riêng
  (`feat_sendclient.py:537`, `webapp/api.py:700-701`; thêm `api.py:760` cho lịch đặt xem).
- **`BOT_USERNAME` không cần** cho link /s/ (nó chỉ dùng cho deep link `t.me`, ví dụ
  `api.py:211`, `feat_referral.py:22`).
- Thiếu thì sao hiện nay: `WEBAPP_URL` không đặt thì mặc định `http://localhost:8080`, và bot/web
  vẫn tạo trang rồi đưa ra link localhost — link chết với khách. `start-all.ps1` đã dừng khi
  thiếu `webapp_url.txt` (commit 0448e6b), nhưng mã Python không tự kiểm. [đã đọc code; hành vi
  cuối cùng chưa chạy]

---

## 2. Chỗ bot và web khác nhau (8 chỗ)

| # | Chỗ khác | Bot | Web |
|---|---|---|---|
| D1 | Có soạn tin cho khách không | Có, 5 ngôn ngữ (`feat_sendclient.py:362`) | Không. Chỉ có tiêu đề + link (`pages-more.js:104-109`) |
| D2 | Lúc tạo token | Sau khi tin đã soạn, lúc bấm "Đã gửi" (`:536`) | Trước khi mở chia sẻ (`api.py:699`) |
| D3 | Tiêu đề trang | Không truyền, thành mặc định "Gợi ý nhà cho thuê" (`db/share.py:36`) | "Căn cho <tên>" (`pages-more.js:104`) |
| D4 | Ngôn ngữ | Chọn 5 ngôn ngữ cho tin; trang luôn vi | Không có ngôn ngữ |
| D5 | Đường một căn | `client:send` không tạo trang, tin không link (`feat_clients.py:1940-1983`) | Một căn có `client_id` vẫn tạo trang như nhiều căn |
| D6 | Lúc ghi "đã gửi" khách | Một căn: ngay lúc soạn (`feat_clients.py:1958`); nhiều căn: lúc bấm "Đã gửi" (`feat_sendclient.py:533`) | Ngay lúc tạo trang, trước khi Telegram thực sự gửi (`api.py:698`) |
| D7 | Số liên hệ trong tin | Một căn chèn số điện thoại môi giới nếu có (`feat_clients.py:1973`); nhiều căn không | Không có tin; số hiện ở thanh liên hệ của trang /s/ (từ 01/12: Khanh duyệt bỏ thanh đáy /s/, số và icon gọi nằm trong box môi giới) |
| D8 | Gửi không gắn khách | Không có đường | Có (`pages-listings.js:32`), không ghi gì cho khách |

Hai phía đã chung: cổng gói và luật từ chối (`send_refusal`), việc ghi "đã gửi"
(`record_sent_to_client`), và `create_share_page`. Chưa chung: **nội dung tin, việc ghép URL,
thứ tự thao tác, tiêu đề, ngôn ngữ**.

---

## 3. Hành vi đúng đề xuất

Nguyên tắc: một hàm duy nhất quyết định (a) có link không, (b) link đặt đâu, (c) token nào. Bot và
web chỉ gọi hàm đó, không tự ghép chuỗi.

### 3.1 Luật

1. **Mọi tin gửi khách có đúng một link /s/**, mọi ngôn ngữ, mọi số căn, mọi đường (bot nhiều căn,
   bot một căn, web). Không có tin gửi khách nào không kèm link (trừ khi bị từ chối, xem 3.5).
2. **Vị trí trong tin:** một dòng riêng, đặt **sau danh sách căn và trước câu hỏi kết**, mở đầu
   bằng nhãn theo ngôn ngữ. Lý do: câu hỏi kết ("anh/chị ưng căn nào...") phải là câu cuối khách
   đọc; link ở giữa tin sẽ không bị cắt khi xem trước. Ví dụ tiếng Việt: dòng trống, rồi
   `🔗 Xem ảnh và chi tiết: <link>`.
3. **Một căn:** link = `<WEBAPP_URL>/s/<token>`. **Nhiều căn (2 đến 4):** link chính cũng là
   `/s/<token>` (mở danh sách), và thêm một dòng thứ hai `📊 So sánh N căn: <link>#so-sanh`.
   Chỉ có dòng so sánh khi từ 2 căn. (Câu hỏi 3 bên dưới: có cần dòng thứ hai không.)
4. **Một token cho một phiên gửi:** token tạo **lúc soạn tin** (không đợi bấm "Đã gửi") và giữ
   trong phiên; đổi ngôn ngữ hoặc soạn lại **dùng lại token đó** nếu bộ căn không đổi; đổi bộ
   căn thì tạo token mới (trang cũ chưa gửi là trang mồ côi, hết hạn sau 30 ngày; xem câu hỏi 4).
5. **Không dùng lại token của lần gửi trước** (kể cả cùng khách cùng căn): mỗi lần gửi là một
   trang mới có số lượt xem và lịch đặt xem riêng, và trang cũ có thể đã bị huỷ hoặc hết hạn.
   Chống lặp chỉ ở trong cùng một thao tác gửi (bấm đúp, thử lại mạng).
6. **Ngôn ngữ trang theo ngôn ngữ lúc gửi:** lưu ngôn ngữ vào trang (cột mới `lang` ở
   `share_pages`) và để trang đọc cột đó. Phần dịch giao diện trang /s/ là việc của lượt "Đa ngôn
   ngữ" (quyết định 19/10); lượt này chỉ lưu ngôn ngữ và để tin kèm nhãn link đúng ngôn ngữ
   (câu hỏi 5).
7. **Thứ tự thao tác trong một hàm:** kiểm cổng gói và luật (`send_refusal`) → kiểm `WEBAPP_URL`
   → tạo trang → ghi "đã gửi" khách → trả `{token, url, compare_url, message}`. Nếu bước nào hỏng
   thì các bước sau không chạy: không có trang mà chưa kiểm cổng, không có "đã gửi" mà không có
   trang.
8. **Tiêu đề trang** do hàm chung đặt, cùng một quy tắc cho bot và web (đề xuất giữ "Căn cho
   <tên khách>" khi có khách, mặc định khi không có).

### 3.2 Biến môi trường và khi thiếu

- Cần đúng một biến: `WEBAPP_URL`. Không cần `BOT_USERNAME` cho tính năng này.
- Hàm chung `public_base_url()` trả `None` khi `WEBAPP_URL` rỗng, không bắt đầu bằng `https://`,
  hoặc là `localhost`/`127.0.0.1`, **trừ khi** `WEBAPP_DEV=1` (cùng cờ dev đã có ở CLAUDE.md mục A5)
  hoặc test đã đặt giá trị `https://` giả.
- Khi `None`: **từ chối gửi**, không tạo trang, không ghi "đã gửi", báo tiếng Việt cho môi giới
  ("Chưa cấu hình địa chỉ trang chia sẻ, em chưa gửi được, báo Khanh nhé"); web trả `503` với
  `error_vi`. Ghi log cảnh báo một dòng. Đây là đề xuất, cần chủ dự án quyết (câu hỏi 6).

### 3.3 Hàm dùng chung đề xuất

Đặt trong `db/send_rules.py` (đã là nơi chứa chính sách gửi khách chung) và một tệp thuần mới
`db/send_message.py` cho phần chữ (không phụ thuộc `telegram`):

- `public_base_url()` → `str | None` (3.2).
- `share_links(token, n)` → `{"url": ..., "compare_url": ... | None}` (một chỗ duy nhất ghép
  `/s/`; thay `feat_sendclient.py:537`, `api.py:701`; `api.py:760` dùng chung nếu muốn).
- `build_client_message(client, listings, lang, links, pronoun)` → chuỗi. Chuyển từ
  `feat_sendclient._build_client_message` (`:362`) và `_listing_brief`, `_fmt_price_lang`,
  `_br_label` (`:279-359`); thêm dòng link theo 3.1. Bản chữ vi giữ y nguyên mẫu hiện có (chú
  thích "Original template — keep exactly as-is", `:365`, `:317`) và chỉ thêm dòng link.
- `prepare_send(broker_id, listing_ids, client_id, lang, *, existing_token=None, title=None)` →
  `{"token", "url", "compare_url", "message"}` hoặc `{"refusal": ...}`. Làm đủ thứ tự ở 3.1 mục 7.
  `existing_token` chỉ được dùng khi trang đó còn hiệu lực, cùng `broker_id`, cùng `client_id`, cùng
  bộ căn.
- Bot gọi `prepare_send` ở `s2c_lang` (soạn tin), `s2c_sent` chỉ ghi nhận trạng thái; đường một
  căn của `client_send_listing` cũng gọi `prepare_send`. Web: `POST /api/share` nhận thêm `lang`
  (mặc định `vi`) và trả thêm `message`, `compare_url`; mini app đưa `message` làm `text` cho
  `openTelegramShare` thay cho tiêu đề trần.

### 3.4 Trình tự "đã gửi"

Hiện cả hai phía ghi "đã gửi" trước khi biết khách có nhận thật không (không có cách biết). Giữ
nguyên ngữ nghĩa "môi giới đã chuyển đi" nhưng thống nhất lúc ghi: **web ghi lúc `POST /api/share`
(như nay); bot ghi lúc bấm "Đã gửi cho khách"; đường một căn của bot chuyển sang cùng cách với
đường nhiều căn** (soạn tin xong chưa ghi, bấm "Đã gửi" mới ghi). Chuyển đường một căn là đổi
hành vi: cần chủ dự án quyết (câu hỏi 8).

### 3.5 Từ chối

Thứ tự từ chối giữ như nay (gói, khách đã huỷ, quá 4 căn, căn không gửi được, thiếu ảnh) và thêm
"thiếu địa chỉ trang chia sẻ" sau cùng. Mọi từ chối: không có tin soạn, không có trang, không đổi
trạng thái khách.

---

## 4. Danh sách tệp phải sửa

| Tệp | Việc |
|---|---|
| `db/send_message.py` (mới) | `build_client_message` và các hàm chữ chuyển từ `feat_sendclient.py:279-416`; `share_links`; nhãn link 5 ngôn ngữ |
| `db/send_rules.py` | thêm `public_base_url`, `prepare_send`; `SEND_MAX_LISTINGS` là nguồn duy nhất |
| `db/share.py` | `create_share_page` nhận `lang`; hàm kiểm token còn dùng được cho phiên |
| `db/core.py` (khoảng `:705-729`) | thêm cột `share_pages.lang` bằng `ALTER` như cột `cancelled_at` |
| `db/__init__.py` | xuất hàm mới (cạnh `:219`, `:504`) |
| `feat_sendclient.py` | `s2c_lang` (`:453`) gọi `prepare_send` và lưu `token` vào phiên; `s2c_sent` (`:517`) bỏ đoạn tạo trang `:534-537`; bỏ `MAX_PICK` trùng; giữ Copy gửi đúng tin có link |
| `feat_clients.py` | `client_send_listing` (`:1940`) dùng `prepare_send`; bỏ số điện thoại cứng trong mẫu hoặc chuyển vào hàm chung (câu hỏi 9) |
| `webapp/api.py` | `create_share` (`:687`) gọi `prepare_send`, nhận `lang`, trả `message` và `compare_url`; `:760` dùng `share_links` |
| `webapp/server.py` | route `POST /api/share` (`:325`) chuyển thêm trường `lang` |
| `webapp/static/v2/api2.js` | chú thích `createShare` (`:232`): thêm `lang`, `message`, `compare_url` |
| `webapp/static/v2/pages-more.js` | `send()` (`:98-116`): truyền `lang`, dùng `r.message` làm `text` |
| `webapp/static/v2/pages-listings.js` | `shareListing` (`:31`): dùng `r.message` nếu có |
| `webapp/share.py` | đọc `lang` của trang (hiển thị theo ngôn ngữ để lượt Đa ngôn ngữ làm; lượt này chỉ cần đọc cột, không đổi giao diện) |
| Test cũ phải cập nhật | `tests/test_flows.py:785-806` và `tests/test_sales_flow_fixes.py:51` (hàm dựng tin đổi chỗ và thêm tham số `links`); `tests/test_send_parity.py:73-94` (token/URL nay xuất hiện ở bước soạn) |
| Test mới | `tests/test_send_share_link.py` (mục 5) |
| Tài liệu | cập nhật `docs/design/` và bản đồ trang nếu mini app đổi chữ nút/luồng gửi |

---

## 5. Ca test

Mỗi ca ghi **điều kiện không được xảy ra**. Mọi ca dùng cơ sở dữ liệu tạm theo mẫu của
`tests/test_send_parity.py` (xoá và `init_db`, gói Pro khi cần), và phải được chạy bằng hỏng thử
(mutation) trong tiến trình: gỡ bản sửa tương ứng thì đúng ca đó đỏ.

| # | Ca | Điều kiện KHÔNG được xảy ra |
|---|---|---|
| T1 | Bot nhiều căn (1, 2, 4 căn) x 5 ngôn ngữ: tin soạn ra có đúng một chuỗi `<WEBAPP_URL>/s/<token>` | Tin không có link; có hai link /s/ khác nhau; link nằm sau câu hỏi kết |
| T2 | Token trong tin có trong DB, `broker_id` = môi giới, `client_id` = khách, `listing_ids` = đúng bộ đã chọn, hạn = 30 ngày | Token không tồn tại; trang thuộc môi giới khác; bộ căn lệch bộ đã chọn |
| T3 | Bot đường một căn (`client:send`): tin có link, trang được tạo | Tin không link; "đã gửi" được ghi mà không có trang; số điện thoại chủ nhà trong tin (giữ ca `test_sales_flow_fixes.py:46`) |
| T4 | 1 căn: không có dòng so sánh; từ 2 đến 4 căn: có dòng so sánh kết thúc `#so-sanh` | Tin 1 căn có dòng so sánh; tin nhiều căn thiếu dòng so sánh; `#so-sanh` mà trang hiển thị `v-list` thay vì `v-so-sanh` (mở trang bằng `render_share_page` và kiểm có id `v-so-sanh`) |
| T5 | **Bot = web.** Cùng môi giới, cùng khách, cùng bộ căn, cùng ngôn ngữ: gọi đường bot (`send2client:lang:<ngôn ngữ>`) và `POST /api/share` (với `lang`). Chuẩn hoá bỏ token và `WEBAPP_URL`, so chuỗi tin; so các trường khách (`sent_listings`, `status`, `last_contact_at` như `test_send_parity.py:88-93`), tiêu đề trang, `expires_at - created_at`, `lang` của trang | Tin web khác tin bot; tiêu đề trang khác; web không trả `message`; một phía ghi "đã gửi" mà phía kia không |
| T6 | `WEBAPP_URL` rỗng, `http://localhost:8080`, `http://…` (không https), `WEBAPP_DEV` không đặt: cả bot và web đều từ chối | Có trang được tạo; có "đã gửi" được ghi; tin soạn ra chứa `localhost`; web trả 200 |
| T7 | Free: bot (`send2client:start`, `:lang`, `:sent`, `client:send`) và web đều bị từ chối | Có hàng nào trong `share_pages`; có tin soạn có link; trạng thái khách đổi (mở rộng `test_send_parity.py:61`) |
| T8 | Đổi ngôn ngữ vi → en → ko trong một phiên, bộ căn không đổi | Số trang > 1; token đổi giữa các ngôn ngữ; `lang` của trang không bằng ngôn ngữ cuối cùng |
| T9 | Đổi bộ căn giữa chừng ("Chọn lại"), rồi soạn lại | Tin dùng token của bộ cũ; bấm "Đã gửi" ghi bộ căn khác bộ có trong trang |
| T10 | Bấm "Đã gửi" hai lần (bot: callback lặp; web: cùng `Idempotency-Key`) | Hai trang cho cùng một lần gửi; `sent_listings` có căn lặp; hai lần ghi `last_contact_at` mà không có lần gửi thứ hai thật |
| T11 | Gửi lần hai cùng khách cùng bộ căn sau khi lần một xong | Dùng lại token lần một; lần hai nhận trang đã huỷ hoặc hết hạn |
| T12 | Trang đã bị huỷ hoặc quá hạn khi môi giới bấm Copy trong cùng phiên | Tin vẫn chứa link của trang đã chết mà không báo; im lặng tạo trang mới mà không soạn lại tin |
| T13 | Tên khách có ký tự HTML (`<`, `&`) và gửi bằng chế độ HTML của bot | Link bị vỡ hoặc bị thoát sai; tin copy dạng chữ thuần (`:514`) chứa thực thể HTML |
| T14 | Ngôn ngữ ngoài 5 ngôn ngữ (mã lạ) trên web và bot | Lỗi 500; trang lưu `lang` rỗng hoặc mã lạ (phải về `vi` ở cả hai phía) |
| T15 | Hỏng thử: xoá dòng link khỏi `build_client_message`; đổi `prepare_send` thành tạo trang sau khi ghi "đã gửi"; bỏ kiểm `public_base_url` | Tương ứng T1, T2/T5, T6 phải đỏ (không ca nào xanh) |
| T16 | Danh sách không rỗng: mỗi ca duyệt qua phải khẳng định số ngôn ngữ = 5 và số cấu hình căn >= 3 trước khi vòng lặp | Ca "xanh" vì vòng lặp rỗng |

Ca T5 là ca đối chiếu bot = web bắt buộc theo quyết định 18/10; nó gọi thẳng hai đường thật
(không gọi hàm chung hai lần), nếu không nó tự đồng ý với chính nó.

---

## 6. Câu hỏi cần chủ dự án quyết (10 câu)

Không câu nào được tự quyết trong tài liệu này; mỗi câu có đề xuất kèm theo.

1. **Có đặt link vào tin gửi khách ở cả bot và web không, và đúng một link hay nhiều link?**
   Đề xuất: có, một link chính cho mọi tin (mục 3.1 luật 1).
2. **Vị trí link:** sau danh sách căn, trước câu hỏi kết (đề xuất) hay ngay đầu tin, hay cuối tin?
3. **Tin nhiều căn có dòng link so sánh thứ hai (`#so-sanh`) không**, hay chỉ một link mở danh
   sách (khách tự bấm nút "So sánh")? Đề xuất: có dòng thứ hai vì quyết định 19/10 coi trang so
   sánh là điểm bán, nhưng đoạn `#so-sanh` chưa chạy thử trên Telegram thật (khung xem trước và
   trình duyệt trong Telegram có thể bỏ đoạn `#`).
4. **Tạo token lúc soạn tin hay lúc bấm "Đã gửi"?** Lúc soạn mới đưa được link vào tin sao chép,
   nhưng sinh trang mồ côi khi môi giới bỏ ngang (hết hạn sau 30 ngày, nằm trong danh sách trang
   với 0 lượt xem). Đề xuất: lúc soạn, dùng lại trong phiên. Phương án khác: trang có trạng thái
   "nháp" ẩn khỏi danh sách đến khi bấm "Đã gửi".
5. **Ngôn ngữ trang /s/:** lượt này chỉ lưu cột `lang` và đổi nhãn link trong tin, còn giao diện
   trang vẫn tiếng Việt đến lượt "Đa ngôn ngữ"? Hay phải làm trang đa ngôn ngữ trước khi bật link
   cho tin en/ko/zh/ru (khách nước ngoài mở link ra trang tiếng Việt)? Đề xuất: lưu cột trước,
   bật link cho cả 5 ngôn ngữ ngay, ghi rõ giới hạn.
6. **Thiếu hoặc sai `WEBAPP_URL`: từ chối gửi (đề xuất) hay vẫn gửi tin không link?** Từ chối
   an toàn hơn nhưng chặn môi giới khi cấu hình lỗi; gửi không link thì vi phạm luật "mọi tin có
   link".
7. **Dùng lại token cũ:** giữ "mỗi lần gửi một trang mới" (đề xuất) hay dùng lại trang còn hiệu lực
   cho cùng khách cùng bộ căn (giữ nguyên số lượt xem và đặt xem, nhưng trộn thống kê giữa hai lần
   gửi)?
8. **Đường bot một căn (`client:send`):** đổi sang cùng luồng với nhiều căn (soạn rồi bấm "Đã gửi"
   mới ghi, tin có link) — đồng nhất nhưng thêm một chạm; hay giữ ghi ngay lúc soạn và chỉ thêm
   link?
9. **Số điện thoại môi giới trong tin một căn** (`feat_clients.py:1973`) có chuyển vào tin nhiều
   căn và tin web không, hay bỏ khỏi tin vì trang /s/ đã có thanh liên hệ? (Cần quyết để bot và web
   đồng nhất; phạm vi này không đụng số điện thoại chủ nhà, luôn cấm.)
10. **Hạn 30 ngày:** giữ nguyên, hay nhắc môi giới/gia hạn khi trang sắp hết hạn? (Hiện khách mở
    link ngày thứ 31 chỉ thấy trang lỗi, môi giới không biết.)

---

## 7. Giới hạn của đặc tả này

- Chưa chạy bot, chưa chạy test, chưa mở DB: mọi hành vi trong mục 1 là từ đọc code (nhãn
  [đã đọc code]); riêng việc `#so-sanh` mở đúng màn so sánh và việc Telegram giữ nguyên đoạn `#`
  trong tin là [chưa chạy] và [chưa ai kiểm].
- Chưa đo bao nhiêu môi giới hiện đang tự dán link vào tin; chưa đo tỉ lệ bấm "Đã gửi" sau khi đã
  Copy (quyết định số trang mồ côi ở câu 4 cần số này, đo từ `share_pages` có `view_count = 0`).
- Gửi liên môi giới (`mpick:send`) không thuộc phạm vi.

## Quyết định chủ dự án 21/10 (popup)
- Một link /s/ sau danh sách căn, trước câu hỏi kết; từ 2 căn thêm dòng mở phần so sánh.
- Trang /s/ tạo lúc soạn tin; dùng lại trong cùng lượt soạn, lần gửi sau tạo trang mới.
- Thiếu WEBAPP_URL hoặc không phải https: vẫn gửi nhưng không link, báo admin; không bao giờ ra link localhost.
- Bot gửi một căn từ trang khách đổi về luồng gửi chung.
- Câu còn lại chưa hỏi, dùng mặc định đề xuất của tài liệu, ghi rõ trong commit (ngôn ngữ trang /s/ để lượt đa ngôn ngữ; số điện thoại môi giới giữ như hiện nay; hạn 30 ngày giữ nguyên).