# Kế hoạch chuyển mini app môi giới từ v2 sang v3 (đo 25/11/2026, viết cho 26/11)

Phạm vi: chỉ đo và đề xuất, chưa chuyển gì, chưa sửa code. Số đo lấy trên nhánh `claude/v3-leftovers-51d7c0` tại commit `4771f7f1`. Ba nhãn dùng xuyên suốt: **đã đo** (tôi chạy hoặc đọc code thật), **suy ra** (đọc code nhưng chưa chạy), **chưa kiểm**.

## Tóm tắt một đoạn

Việc chuyển thật ra nhỏ hơn tưởng. Mọi nút mở mini app mà bot gửi cho môi giới đều đi qua một hàm duy nhất, và hàm đó đã có sẵn công tắc `WEBAPP_UI` (mặc định v2). Đặt công tắc sang v3 là toàn bộ 65 nút của bot môi giới, nút Menu và đường dẫn cũ `/?view=...` cùng chuyển. Mọi route môi giới mà bot đang trỏ tới (51 đường dẫn cố định đối chiếu được, 15 chỗ ghép động đã đọc tay) đều có bản v3. Cái cản không phải là thiếu màn, mà là: (a) 4 test đỏ sẵn trong bộ v3, cả 4 là test cũ, (b) 9 test khác sẽ đỏ khi đặt công tắc v3 vì chúng ghim "nút bot phải trỏ /v2", (c) 2 đường dẫn trong bot ops bị viết cứng `/v2/admin`, (d) bot khách thuê cố ý ghim v2 ở 21 chỗ, (e) cài đặt tay trong BotFather mà repo không giữ. v2 không xoá được trong đợt này vì bot khách thuê, trang chia sẻ khách và cả v3 đều đang dùng các tệp lõi của v2.

---

## 1. Route môi giới: v3 đã phủ tới đâu

**Cách đo.** Lấy mọi lời gọi đăng ký route trong các tệp trang v3 (60 mẫu đường dẫn) và v2 (72 mẫu). Hai bên trùng 57 mẫu. Trang v3 nạp các tệp trang v2 *sau* các tệp v3, và bộ định tuyến chọn route khớp đầu tiên, nên khi trùng thì v3 thắng. Thứ tự nạp này đã kiểm từng cặp trùng (đã đo).

| Loại | Số mẫu | Ghi chú |
|---|---|---|
| v3 có bản riêng, môi giới (không tính admin) | 44 | gồm cả 6 màn V3REST, trang dán bài, `/send/review`, `/listings/:id/post`, `/dupupdate/...`, `/xbroker/board/:id` |
| v3 có bản riêng, admin | 14 | `/admin`, nhóm, nhật ký, đánh giá, 8 màn kho, và `/admin/zalo` (v3 có, v2 không có) |
| v3 có bản riêng, khách thuê | 2 | `/schedule/:id` và `/schedule/:id/:home` (màn Lịch rảnh v3) |
| v3 đang dùng bản v2 nạp chung | 15 | 14 route khách thuê (`/me`, `/me/language`, `/me/privacy`, `/me/profile`, `/history/:id`, `/offers/:id`, `/offers/:id/home/:key`, `/request/:id`, `/booked/:id`, `/contacts/:id`, `/kept/:id`, `/debrief/:id`, `/deal/:id/:home`, `/kho/:id`) và `/tools` |
| Chưa có trong v3 và cũng không phải do v2 phục vụ | 0 | |

Điểm cần nhớ:

- **Route môi giới còn ở v2: đúng một, `/tools`.** Khanh đã bỏ trang này ngày 23/11 (dòng 33 của bản đồ trang), nhưng trang v3 vẫn nạp tệp công cụ v2 nên `/v3/tools` vẫn mở ra màn công cụ cũ. Không có nút nào trong v3 trỏ tới nó (suy ra từ tìm chuỗi, chưa mở trình duyệt). Đây là cửa phụ còn hở, không phải màn thiếu.
- **Bản đồ trang đang lỗi thời một chỗ.** Câu "`/listings/:id/post`, `/send/review`, `/xbroker/board/:id`, `/dupupdate`, 12 route `/admin*` còn do v2 phục vụ" không còn đúng: cả 5 nhóm này đã có tệp v3 và được đăng ký (đã đo). Bảng thì còn ghi "chưa đăng ký v3" ở hàng 12 và 16. Nên sửa bản đồ trang trước khi chuyển để khỏi tin nhầm.
- 14 route khách thuê chạy trong khung v3 bằng mã v2. Bot khách thuê cố ý gửi link `/v2/...` nên môi giới và khách bình thường không chạm vào chúng qua v3. Chưa kiểm giao diện của chúng dưới `/v3/` (cũng không cần cho đợt này).
- 7 tệp trang v2 của môi giới (tĩnh, form, trang chính, danh sách căn, danh sách khác, nhiều màn, công cụ) vẫn được nạp trong chế độ môi giới v3 nhưng mọi route của chúng đã bị v3 che, trừ `/tools`. Chúng chỉ là phần nặng thừa. Một phụ thuộc thật: form căn v3 đọc biến chung `TrueNestListingCodes` mà tệp form v2 đặt; tệp v3 có đường tự nạp dự phòng (đã đọc mã), nên bỏ được, nhưng nên có test trước khi bỏ.
- Lõi dùng chung v2 mà v3 phụ thuộc: nền tảng, lớp API, thành phần giao diện, bộ định tuyến, khung form, thanh báo trạng thái, màn dự phòng khách thuê. Không xoá được thư mục v2.

## 2. Test v3 còn đỏ

**Chạy:** `tests/test_v3_*.py` cộng `tests/test_broker_ux_walk_v3a.py` (27 tệp), 4 luồng, không dừng ở lỗi đầu. Kết quả đã đo: **4 đỏ, 1041 xanh, 256 giây.** Đúng 4 test đã biết trên main, không có test đỏ mới.

**Test chậm hơn 30 giây:** không có. Chậm nhất là `test_q1_q28_two_taps_from_hub` (20,1 giây), kế đó `test_plus_button_on_listings_opens_form` (11,5 giây, chỉ ở một biến thể). Các số 10 giây còn lại là thời gian dựng trình duyệt ở bước chuẩn bị, không phải thân test.

| # | Test | Phân loại | Cơ chế |
|---|---|---|---|
| 1, 2 | `test_v3_gap` — khoảng cách ô số liệu và dòng ngay dưới trên `/profile` (sáng và tối) | **Test cũ** | Test đòi khoảng cách 12px giữa lưới 2 ô số liệu và *dòng "Đã chốt tháng này"* ngay dưới. Commit 6a746ab9 (TOOLSREGROUP, Khanh duyệt 23/11) đã bỏ dòng đó khỏi Hồ sơ. Phần tử ngay dưới lưới bây giờ là tiêu đề nhóm "Điểm uy tín", vốn có lề trên 20px. Khoảng cách đo ra là 20, và lỗi test muốn bắt (dính nhau, khoảng 0) không còn. Việc cần làm: sửa test cho đúng đối tượng mới, hoặc đổi kỳ vọng thành "lớn hơn 0 và đúng lề tiêu đề". Quy tắc CSS riêng cho `.v3-tiles + .tn-rows` vẫn còn và có test CSS riêng đang xanh. |
| 3 | `test_v3_qa1::test_c2_viewing_detail_keeps_three_level_buttons[v4]` — chi tiết buổi xem đã xong | **Test cũ** | Test (viết ở 54e5dd95, 23/11, trước PENDVIEW) khẳng định buổi đã xem xong không có nút nào. Commit a6343c69 (PENDVIEW, 23/11, Khanh duyệt, bản đồ trang dòng 30b) thêm cho buổi đã xong hai nút: "Ghi phản hồi" (cấp mềm) và "Ghi deal" (cấp chính). Cả hai nút đo ra đúng như đặc tả. Việc cần làm: đổi tập nút kỳ vọng của buổi xem xong thành hai nút đó, và sửa bản đồ cấp nút (hiện coi mọi nút "done" là cấp chính, trong khi "Ghi phản hồi" là cấp mềm). |
| 4 | `test_v3_qa1::test_q1_clients_nav_group_rows` — nhóm dòng điều hướng ở Quản lý khách | **Test cũ** | Test đòi nhóm gồm Lịch xem, Deal, Chia sẻ, Mẫu tin nhắn, Bài đăng sẵn. TOOLSREGROUP (6a746ab9, 23/11) chia lại: Lịch xem lên trang chính (33562b4c), Chia sẻ và Bài đăng sẵn sang Quản lý căn. Bản V3REST hiện chỉ còn 3 dòng ở Quản lý khách: Deal và hoa hồng, Mẫu tin nhắn, Yêu cầu đang tìm (khớp bản đồ trang dòng 17). Việc cần làm: đổi kỳ vọng thành 3 dòng đó. |

**Kết luận:** 0 lỗi thật trong 4 test đỏ, cả 4 là test ghim hành vi Khanh đã đổi có chủ đích. Trước khi chuyển nên sửa 4 test này để cổng xanh hoàn toàn (nhỏ, khoảng nửa giờ).

**Đo thêm: bộ test khi đặt `WEBAPP_UI=v3`.** Chạy 9 tệp test không thuộc `acceptance` có vừa nhắc `/v2` vừa nhắc nút mini app: **9 đỏ, 165 xanh, 56 giây** (đã đo). Cả 9 là test ghim "nút bot phải trỏ /v2" hoặc "bot khách thuê ghim v2" nên sẽ đỏ đúng như thiết kế khi đổi công tắc:

- hai test về nút mở mini app và nút Menu của bot (`test_bot_menu`)
- một test về nút "xem thêm" của danh sách dài (`test_button_cap`)
- một test về nút editor đầy đủ ở menu sửa căn (`test_listing_manage_parity`)
- hai test về link cũ `/?view=` phải chuyển về v2 và link bot dùng một hàm chung (`test_miniapp_cleanup`)
- hai test về nút bản tin buổi sáng (`test_morning_brief`)
- một test bắt buộc khách thuê ghim v2 (`test_webapp_ui_prefix::test_renter_calls_pin_v2`) — test này **phải giữ nguyên xanh**, vì quyết định hiện tại là bot khách thuê ở lại v2.

**Chưa kiểm:** 28 tệp trong `tests/acceptance` có nhắc `/v2` cùng nút mini app. Tôi chưa chạy chúng với công tắc v3. Số đỏ thật có thể cao hơn 9 (xem phụ lục C).

## 3. Phải đổi gì để nút và link trỏ sang v3

### 3.1 Cái đã có sẵn, chỉ cần bật

- Hàm dựng link mini app (`webapp_url`) lấy tiền tố từ công tắc `WEBAPP_UI` (v2 hoặc v3). Có 86 lời gọi trong code chạy thật; 21 lời gọi của bot khách thuê ghim `ui="v2"` cố ý; **65 lời gọi theo công tắc** (đã đếm). Với 65 lời gọi đó, 51 đường dẫn cố định đối chiếu máy với bảng route v3: 51/51 có bản v3; 14 lời gọi ghép động đọc tay đều trỏ về các route có trong v3 (căn, khách, xbroker, lịch xem, khớp khách); 1 lời gọi là định nghĩa hàm. Hai chỗ chưa kiểm sâu: `/canxem/draft/<id>` (v3 có `/canxem/:kind/:id`, chưa kiểm loại "draft") và đường dẫn tuỳ ý của "Mở trong app" trong tin khớp liên môi giới.
- **Nút Menu** của bot môi giới: đặt lại mỗi lần bot khởi động, đi qua cùng hàm → tự đổi theo công tắc, không cần đụng BotFather cho nút này.
- **Link cũ dạng `/?view=listing&id=...`** (tin nhắn đã gửi từ thời v1): máy chủ chuyển hướng theo công tắc → tự đổi.
- **Mã `startapp`** (`l_<mã>`, `c_<mã>`, `x_<mã>`, `cx`, `kr`, `du_...`...): một bảng giải mã duy nhất nằm trong bộ định tuyến lõi, dùng chung cho v2 và v3; tiền tố lấy từ thẻ `tn-base` của từng trang. Không cần sửa bảng giải mã. Vấn đề thật là mở bằng link nào: xem 3.3.
- Máy chủ phục vụ cả `/v2/...` và `/v3/...` cùng lúc. Giữ nguyên.

### 3.2 Cái phải sửa trong code (nhỏ)

1. Hai đường dẫn bot ops viết cứng `/v2/admin/khoreview` và `/v2/admin/khoage` (tin báo kho cho Khanh, và bảng số liệu ops). Đặt công tắc sang v3 mà không sửa thì Khanh vẫn bị mở màn admin v2 từ tin ops, chỉ không hỏng. Phải làm theo công tắc.
2. Hai ví dụ cấu hình ghi `/v2/admin` (`OPS_ADMIN_URL_STAGING` ở mẫu env của ops) và hướng dẫn ops tên miền có chữ `/v2/`. Đây là giá trị điền tay trên VPS: phải đổi giá trị thật trên VPS khi chuyển (chưa kiểm giá trị đang điền).
3. Kịch bản kiểm URL công khai gọi `.../v2/`. Còn dùng được khi `/v2` vẫn được phục vụ; nên thêm hoặc đổi sang `/v3/`.
4. Bản đồ trang và CLAUDE.md: sửa các câu "v3 chạy song song v2", hàng 12, 16, 54, 55, và luật "hub 5 dòng" (đã lệch).
5. Tuỳ chọn, làm ở bước dọn: đổi mặc định công tắc trong code và mẫu env VPS từ v2 sang v3.

### 3.3 Cái nằm ngoài repo (phải nhờ Khanh, chưa kiểm giá trị hiện tại)

- **BotFather, Main Mini App** của bot môi giới (cả staging và prod): link kiểu `t.me/<bot>?startapp=...` mở theo URL này, không theo nút Menu. Hướng dẫn tên miền ghi `/v2/`. Nếu không đổi, mọi link `startapp` (kể cả link do tin bot gửi như `?startapp=x`) vẫn mở v2. Đây là cài đặt tay của Khanh, cần đổi sau khi staging ổn.
- Nút "Menu button" cấu hình tay trong BotFather (nếu từng đặt): bot ghi đè lúc khởi động nên không cản, nhưng nên đồng bộ.
- Các tin bot đã gửi từ trước còn nút `/v2/...` hoặc link `t.me`: sẽ còn nằm trong lịch sử chat của môi giới. Phải tiếp tục phục vụ `/v2` ít nhất vài tuần sau chuyển; không được tắt route này trong đợt chuyển.

### 3.4 Chuyện bot khách thuê

Bot khách thuê ghim v2 ở 21 chỗ (nút trung tâm, đề xuất, liên hệ, hỏi sau xem, kho, chọn nhà, chốt, lịch rảnh). Test có hẳn một cổng ghim điều này. Đợt chuyển môi giới **không đụng** nó. Có một hệ quả cần nói rõ: v3 đã có màn Lịch rảnh khách thuê (`/v3/schedule/...`) nhưng bot khách thuê vẫn gửi link `/v2/schedule`. Quyết định chuyển khách thuê là việc riêng, không nằm trong kế hoạch này.

### 3.5 Test ghim `/v2/`

Số đo: 226 tệp test có chuỗi `/v2/` hoặc tương tự (422 dòng) — đa số chạy thẳng trang v2 trong trình duyệt, vẫn đúng vì v2 còn được phục vụ. Phần bị ảnh hưởng bởi công tắc là các test kiểm *nút bot gửi ra*: 9 tệp ngoài `acceptance` (đã đo: 9 test đỏ) và 28 tệp trong `acceptance` (chưa chạy). Chi tiết ở phụ lục C.

---

## 4. Thứ tự chuyển đề xuất

Nguyên tắc: một công tắc, một lần lùi. Bot môi giới đổi bằng biến môi trường, nên lùi = đổi lại biến và khởi động lại. Không đổi code sâu để chuyển.

**Bước 0 — Chuẩn bị (không ảnh hưởng người dùng, 1 phiên).**
Làm: sửa 4 test cũ; làm 2 đường dẫn admin của bot ops theo công tắc; viết lại cổng test "nút bot theo công tắc" để chạy được cả hai giá trị (v2 và v3), giữ test khách thuê ghim v2; sửa bản đồ trang cho khớp code; quyết `/v3/tools` (cách gọn: bỏ nạp tệp công cụ v2 trong trang v3, hoặc chuyển về trang Quản lý căn).
Cổng: bộ v3 + tầng nhanh xanh hoàn toàn (4 đỏ → 0); chạy lại 9 tệp ngoài `acceptance` với `WEBAPP_UI=v2` và `v3`, đều xanh; chạy 28 tệp `acceptance` có nhắc `/v2` ở cả hai giá trị công tắc, ghi số đỏ thật.
Lùi: không cần (chỉ sửa test và chuỗi).

**Bước 1 — Quét máy toàn bộ route v3 trước khi bật cho người (trình duyệt, 390px).**
Làm: mở lần lượt 44 route môi giới + 14 admin trên `/v3/` với dữ liệu thử; ghi 4 trạng thái (đang tải, rỗng, lỗi mạng, hết phiên) ở các màn mới nhất (V3REST, Cần xem bridge, dán bài, `/admin/zalo`).
Cổng: không còn màn trắng, không có lỗi console, mọi nút "Quay lại" đúng; không còn route đăng ký từ v2 trong chế độ môi giới (trừ lõi). Ảnh `/admin/zalo` và các màn chưa có mẫu phải được Khanh duyệt (CLAUDE.md đã quy định).
Lùi: không cần.

**Bước 2 — Bản thử VPS (staging) bật công tắc.**
Làm: đặt `WEBAPP_UI=v3` trong tệp cấu hình staging, chạy deploy bản thử theo quy trình hiện có, khởi động lại bot. Khanh đổi giá trị `OPS_ADMIN_URL_STAGING` sang `/v3/admin`. Khanh đổi Main Mini App của **bot staging** trong BotFather sang `/v3/`.
Cổng: lệnh deploy thoát 0, 4 dịch vụ chạy, không dòng lỗi mới sau deploy; trên @truenest_assistant_stagingbot: nút Menu mở `/v3/`, 5 nút đại diện (Quản lý căn, chi tiết căn, khách, lịch xem, Cần xem) mở đúng; link `t.me/...?startapp=l_<mã>` mở đúng màn căn trong v3; tin cũ có nút `/v2/...` vẫn mở được v2; bot khách thuê vẫn ra `/v2/`. Phải mở trên máy thật iOS hoặc Android ít nhất một lần (CLAUDE.md mục "Cổng kiểm").
Lùi: đổi `WEBAPP_UI=v2`, khởi động lại bot, đổi Main Mini App về `/v2/`. Nút Menu tự đặt lại lúc khởi động. Thời gian lùi dự kiến vài phút; chưa đo.

**Bước 3 — Khanh dùng thử vài ngày trên staging.**
Cổng: Khanh duyệt; danh sách lỗi mới vào danh sách việc (đúng luật đóng băng 11/11); không còn lỗi chặn.
Lùi: như bước 2.

**Bước 4 — Bot Windows chạy song song (nếu còn dùng).**
Làm: đặt công tắc ở tệp cấu hình Windows rồi `start-all.ps1`, theo quy trình pull rồi chạy lại.
Cổng: chỉ 1 bot + 1 webapp (kiểm trùng tiến trình), nút Menu đúng.
Lùi: đổi lại biến, chạy lại script.

**Bước 5 — Prod (sau khi Khanh duyệt ở bước 3 và chỉ commit Khanh đã duyệt).**
Làm: cùng lệnh deploy với đích prod; đổi công tắc prod; đổi Main Mini App của bot prod; đổi `OPS_ADMIN_URL` prod.
Cổng: như bước 2 trên prod, thêm theo dõi 24 giờ: số lỗi 4xx/5xx của `/v3/...` và `/api/...` so với trước.
Lùi: như bước 2. `/v2` luôn còn phục vụ nên link cũ không hỏng.

**Bước 6 — Dọn (sau ít nhất 2 đến 4 tuần chạy ổn, việc riêng, chưa gấp).**
Làm: đổi mặc định công tắc trong code và mẫu env sang v3; bỏ nạp 7 tệp trang v2 môi giới khỏi trang v3; xoá route môi giới v2 (có commit riêng, giữ lõi và các route khách thuê).
Cổng: tầng nhanh xanh, v3 mở đủ 58 route, test khách thuê xanh.
**Không làm:** xoá thư mục v2 (lõi dùng chung, bot khách thuê, phông và trang chia sẻ khách còn dùng đường dẫn tĩnh của v2). Việc đó chỉ tính sau khi khách thuê cũng chuyển.

Phụ thuộc thứ tự: bước 2 cần bước 0 và 1; bước 5 cần Khanh duyệt ở bước 3; bước 4 làm cùng đợt với bước 2 hoặc 5 tuỳ máy nào đang chạy bản thật.

## 5. Chỗ chưa chắc

- Giá trị đang đặt trong BotFather (Main Mini App, Menu button) của bot staging và bot prod. Repo không giữ. **Chưa kiểm.**
- 28 tệp test `acceptance` chưa chạy với công tắc v3. Số đỏ thật **chưa kiểm**.
- `/v3/tools` còn mở màn v2 hay không: suy ra từ việc tệp công cụ v2 có trong danh sách nạp; **chưa mở trình duyệt**.
- Dáng 14 route khách thuê dưới `/v3/`: **chưa kiểm** (không ảnh hưởng chuyển môi giới).
- `/canxem/draft/<id>` trong v3 (loại "draft"): **chưa kiểm**.
- Một test ghim "mọi nút bot phải trỏ route có đăng ký" (`test_morning_brief::test_all_web_app_buttons_use_registered_mini_app_routes`) đỏ khi bật v3: tôi chưa đọc sâu lý do (có thể bảng route đăng ký của nó chỉ biết v2). **Chưa kiểm cơ chế.**
- Hiệu năng v3 so với v2 khi nạp (v3 nạp thêm 7 tệp trang v2 thừa trong chế độ môi giới): **chưa đo**.
- Thời gian lùi thật khi công tắc đã bật: **chưa đo**.

---

## Phụ lục A. Vị trí chỗ dựng link và nút (tệp:dòng, đã đo)

**Nơi chọn tiền tố**
- `core/config.py:88-90` đọc `WEBAPP_UI`, chỉ nhận v2 hoặc v3, sai thì v2.
- `core/utils.py:25-27` hàm dựng link; tham số `ui` ép một tiền tố. Dòng 46 dựng nút "Quản lý căn" của bảng chọn chính lúc nạp module.
- `deploy/vps/env.example:61` mẫu `WEBAPP_UI=v2`.
- `webapp/server.py:1291-1292` phục vụ `/v2/...` (hàm `_v2` ở 1441); `webapp/server.py:1294-1295` phục vụ `/v3/...` (hàm `_v3` ở 1469); `webapp/server.py:1404` chuyển hướng link cũ `/?view=` theo công tắc.
- `webapp/static/v2/platform.js:10-16` đọc tiền tố từ thẻ `tn-base`; `webapp/static/v3/index.html:7` đặt `/v3`.

**Nút Menu và startapp**
- `account/feat_menu.py:111-113` đặt nút Menu lúc khởi động bot môi giới (theo công tắc).
- `renter/renter_menu.py:26` đặt nút Menu bot khách thuê, ghim v2.
- `webapp/static/v2/router.js:438` bảng giải mã `start_param` sang route, dùng chung cho cả hai; chỉ chọn màn.
- `broker_clients/feat_match.py:1253` link `t.me/<bot>?startapp=x`; `renter/feat_renter_dispatch.py:31` link `startapp=x_<đuôi>` (hai chỗ này mở theo Main Mini App của BotFather).
- `docs/ops/named-tunnel-2026-10-21.md:53` hướng dẫn BotFather còn ghi `/v2/`.

**Viết cứng `/v2` (cần sửa khi chuyển)**
- `db/kho_age.py:31` (`KHOAGE_PATH`) dùng ở `db/kho_age.py:183`.
- `db/kho_review.py:29` (`REVIEW_PATH`) dùng ở `db/kho_review.py:624` và `account/ops_signals_data.py:42`.
- `deploy/vps/ops.env.example:6` (`OPS_ADMIN_URL_STAGING`).
- `scripts/ops/check_public_url.ps1:24`.

**Bot khách thuê ghim `ui="v2"` (21 chỗ, không sửa trong đợt này)**
- `renter/feat_renter.py`: 267, 271, 275, 279, 282, 289, 293, 295, 304, 306, 406, 413, 951, 963 (14 chỗ)
- `renter/feat_renter_dispatch.py`: 121, 129 (2 chỗ; dòng 103 và 117 không ghim, là nút dành cho môi giới, theo công tắc)
- `renter/feat_renter_outbox.py`: 21, 35, 42, 124 (4 chỗ)
- `renter/renter_menu.py:26` (1 chỗ)

## Phụ lục B. Số đếm lời gọi dựng link (code chạy thật, không tính test, `scripts/`, `.coord/`)

| Thư mục | Số lời gọi `webapp_url(` |
|---|---|
| `broker_clients` | 35 |
| `renter` | 23 (21 ghim v2 + 2 theo công tắc) |
| `intake` | 10 |
| `listings` | 7 |
| `reminders` | 7 |
| `account` | 3 |
| `core` | 1 (nút trong bảng chọn chính) |
| **Tổng** | **86** (21 ghim v2, 65 theo công tắc) |

Phân loại 65 lời gọi theo công tắc: 51 có đường dẫn cố định đã đối chiếu với bảng route v3 (đều khớp); 14 ghép động đã đọc tay (căn, khách, xbroker, lịch xem mới, danh sách theo `ids`, đường dẫn tuỳ ý trong tin khớp). Lời gọi dựng link không qua `webapp_url` (đã tìm theo `WEBAPP_URL`): trang chia sẻ `/s/` và đường dẫn ảnh/media; không có chuỗi `/v2` nào ở đó.

Chuỗi `/v2` còn lại trong code Python chạy thật (không tính chú thích, test, tập lệnh dev): đường dẫn tĩnh phông và CSS của v2 trong trang chia sẻ (`webapp/share.py:1449`, `webapp/share.py:1487`); điều đó là lý do không xoá được thư mục v2.

## Phụ lục C. Test ghim `/v2/`

- Tệp test có chuỗi `/v2/`, `"/v2"` hoặc `'/v2'` (không tính `/static/v2/`): **226 tệp, 422 dòng.** Đa số là test mở thẳng trang v2 trong trình duyệt hoặc test khách thuê; vẫn đúng vì v2 còn được phục vụ.
- Tệp có cả `/v2` lẫn nút mini app (`web_app`, `webapp_url`, `WEBAPP_URL`, `WEBAPP_UI`): **9 tệp ngoài `tests/acceptance`** (`test_bot_menu`, `test_btnfit`, `test_button_cap`, `test_listing_manage_parity`, `test_miniapp_cleanup`, `test_morning_brief`, `test_renter_menu`, `test_required_listing_specs`, `test_webapp_ui_prefix`) và **28 tệp trong `tests/acceptance`**.
- Đã chạy 9 tệp ngoài `acceptance` với `WEBAPP_UI=v3`: **9 đỏ** — `test_button_cap::test_list_overflow_uses_exact_web_pages_and_paste_choices_are_kept`; `test_bot_menu::test_direct_mini_app_buttons_use_the_v2_routes`; `test_bot_menu::test_post_init_sets_short_commands_and_menu_button_despite_an_error`; `test_listing_manage_parity::ListingManageParity::test_owned_edit_menu_has_full_mini_app_editor_button`; `test_miniapp_cleanup::test_old_view_urls_redirect_to_v2_and_keep_parameters`; `test_miniapp_cleanup::test_bot_links_use_the_single_v2_helper`; `test_morning_brief::test_today_matches_shared_items_and_buttons_have_six_three_limits`; `test_morning_brief::test_all_web_app_buttons_use_registered_mini_app_routes`; `test_webapp_ui_prefix::test_renter_calls_pin_v2` (cái cuối phải giữ xanh, xem mục 2).
- Cách chạy lại để tái tạo số: đặt biến `WEBAPP_UI=v3` rồi chạy pytest 9 tệp đó với `-n 4` (56 giây). Phải chạy trong pytest, không chạy code app trực tiếp.
- Còn 28 tệp `acceptance` chưa chạy ở chế độ v3: **chưa kiểm**.
