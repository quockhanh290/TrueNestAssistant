# Thiết kế lại điều hướng Mini App TrueNest: trang chính dẫn vào trang con (17/10/2026)

## CB3 — luồng đặt lịch xem

- Khách: `/offers/<request>` → `/schedule/<request>`; startapp `av_<12hex>`.
- Khách, Đặt lịch khác (BR-06b, 19/11/2026): tin báo huỷ lịch xem có nút mở `/schedule/<request>/<home>` (`/schedule/:id/:home`), startapp `av_<12hex>_<12hex>` (request rồi mã căn). Máy chủ chỉ nhận mã căn thuộc yêu cầu của chính khách và căn còn trống (chưa thuê/cọc/hết hạn/xoá); không thì ra màn Đặt lịch chung, không báo lỗi. Căn được chọn hiện đầu danh sách căn của màn (đánh dấu `data-schedule-focus`). Từ tin nhắn = 1 chạm.
- Khách, lịch đã đặt (RENTERUI4, 08/11/2026): `/booked/<request>` (màn riêng, không thanh đáy); startapp `bk_<12hex>`; từ Đặt lịch có liên kết sang `/booked/` (hub → Đặt lịch → Lịch đã đặt = 2 chạm).
- Môi giới: tin nhắn → `/pick/<request>`; startapp `pk_<12hex>`.

## KHO — trang kho của khách thuê (05/11/2026)

- Khách: tin "chưa có đề xuất" lúc 2 giờ (chỉ khi kho có căn khớp) → nút "Xem căn trong kho" → `/kho/<request>`;
  startapp `k_<12hex>` → `/kho/rr:<12hex>`. Trang mở thẳng từ bot nên không có BackButton (như `/offers`).
- Trong trang: tích căn (1 chạm mỗi căn) → nút đáy "Xin xem N căn" → `/offers/<request>` với các căn vừa xin đã
  tích sẵn → nút đáy "Đặt lịch xem N căn" → `/schedule/<request>` (luồng CB3 có sẵn).
- Đếm chạm: một căn = nút trong tin (1) + tích (2) + Xin xem (3). Ngoại lệ có chủ ý như CB3: bước chọn căn phải
  có trước khi gửi yêu cầu cho môi giới. Đổi danh sách/lưới là 1 chạm, nhớ trong trình duyệt.
- Từ danh sách đề xuất đến gửi lịch rảnh cần ba chạm (chọn căn, mở lịch, gửi). Đây là ngoại lệ có chủ ý vì một bước riêng phải thu giờ rảnh và kênh liên hệ trước khi mở dữ liệu cho môi giới; gộp bước sẽ trái nguyên tắc chỉ mở liên hệ sau khi môi giới chốt giờ.

Người viết: phiên E (thiết kế). Chỉ đọc code và dựng mockup trong `docs/design/`; không sửa code, không commit.
[MULTI] Page map: `docs/design/multi-send-page-map-r1.md`.
Nhãn: **[đã xác minh]** = tôi đã đọc code/chạy/đo; **[nguồn]** = trang core.telegram.org đã fetch hoặc ảnh chủ dự án cung cấp; **[ý kiến]** = phán đoán thiết kế; **[giả định]** = con số tôi đặt tạm, chưa đo; **[chưa đo]** = cần dữ liệu thật.
Tài liệu nền: `docs/research/tma-design-2026-10-17.md` (viết tắt "tài liệu nghiên cứu").

---

## 0. Tóm tắt

### Cập nhật quyết định HUB 18/10/2026

Trang chính `/v2/` là một màn không cuộn: lời chào (avatar chữ cái đầu, tên, ngày Việt Nam, gói), **Hôm nay** tối đa ba dòng (lịch xem trước, rồi tin cũ, rồi khách cần theo dõi) và dòng **"Xem tất cả"** sang Dashboard, sau đó đúng năm dòng **"Dashboard"**, **"Quản lý căn"**, **"Quản lý khách"**, **"Hồ sơ"**, **"Cài đặt"**. Khi không có việc, Hôm nay chỉ có dòng yên lặng. Dòng danh sách dùng icon nét đơn sắc; cùng loại cùng icon; không có ô màu.

| Trang | Đường dẫn | startapp | Nội dung đầu nhóm |
|---|---|---|---|
| Dashboard | `/v2/dashboard` | `dboard` | toàn bộ Hôm nay, ô số liệu, biểu đồ và thống kê |
| Quản lý căn | `/v2/listings` | `l` | một hàng hai lối tắt Trang đã chia sẻ / Bài đăng sẵn, tìm và lọc, nút Thêm căn cạnh số đếm (hoặc trong trạng thái rỗng), rồi bảng căn |
| Quản lý khách | `/v2/clients` | `c` | Lịch xem, Deal và hoa hồng, nút Thêm khách cạnh số đếm (hoặc trong trạng thái rỗng), rồi danh sách khách |
| Hồ sơ | `/v2/profile` | `p` | sửa hồ sơ, liên kết broker, công cụ, hướng dẫn; hồ sơ/gói/giới thiệu giữ ở đây |
| Cài đặt | `/v2/settings` | `settings` | thông báo, nâng cấp gói và một dòng Quản trị (chỉ admin thấy) |
| Quản trị (ADMINCFG 07/11) | `/v2/admin` | `admin` | chỉ admin (máy chủ trả 403 cho người khác): ô "Đổi lần cuối", 4 dòng nhóm, dòng Nhật ký thay đổi |
| Quản trị từ bot ops (OPSBOT 21/11) | bot ops › `/admin` › `/v2/admin` | không | 0 chạm từ nút web app; `/admin` là gốc, Back ẩn; màn con Back về `/admin`, không có lối sang trang môi giới |
| Nhóm cấu hình | `/v2/admin/broker`, `/renter`, `/money`, `/system` | không | danh sách dòng cấu hình; chạm dòng mở khung sửa; Tiền & gói có thêm Chế độ dùng thử và Gói test |
| Nhật ký thay đổi | `/v2/admin/log` | không | 20 thay đổi gần nhất: khoá, cũ → mới, giờ |
| Đánh giá môi giới (admin) | `/v2/admin/reviews` | không | chỉ admin: danh sách môi giới kèm sao trung bình và số đánh giá, lọc theo số ngày; vào từ mục "Đánh giá" của trang Quản trị |
| Đánh giá một môi giới (admin) | `/v2/admin/reviews/:broker` | không | chỉ admin: chi tiết đánh giá của một môi giới (90 ngày); chạm dòng ở danh sách để vào |
| Chấm cặp kho: danh sách nhóm (KHOREVIEW2 21/11) | `/v2/admin/khoreview` | `kr` | chỉ admin; vào từ dòng "Chấm cặp kho" của khối "Việc cần làm" trên `/v2/admin`; chạm ảnh trái mở ảnh cả nhóm, chạm phần còn lại mở màn cặp; không nút đáy |
| Chấm một cặp (admin) | `/v2/admin/khoreview/:a/:b` | không | so sánh hai tin + bảng từng trường; 3 nút đáy Bỏ qua / Khác căn / Cùng căn (ngoại lệ thứ hai, chủ dự án duyệt 21/11, mẫu `ui/mock-admin-dash-2026-11-21/`) |
| Tóm tắt tin gộp (admin) | `/v2/admin/khoreview/:a/:b/merge` | không | bước tiếp của Cùng căn; nút đáy Sửa lựa chọn / Xem trước tin; chưa ghi gì |
| Xem trước + Đăng (admin) | `/v2/admin/khoreview/:a/:b/preview` | không | nút đáy Sửa lựa chọn / Đăng lên kho (hỏi xác nhận); sau khi đăng thay bằng màn Đã đăng, nút Cặp tiếp theo |
| Đã chấm gần đây (admin) | `/v2/admin/khoreview/labeled` | không | lọc Tất cả / Cùng căn / Khác căn; chạm dòng mở lại cặp hoặc Gỡ gộp (có hỏi lại); vào từ "đã chấm n" ở danh sách hoặc từ Tình hình kho |
| Tình hình kho (admin) | `/v2/admin/khostock` | không | số tin, căn thật, nhóm đã gộp, tỷ lệ gộp, hàng chờ chấm, 14 ngày tin mới, trạng thái bot ops |
| Tin cũ đang hỏi lại (admin) | `/v2/admin/khoage` | `ka` | tuổi tin trên kho, báo trái nhau (Hiện lại có hỏi lại), danh sách căn đang hỏi lại |
| Số liệu kho (admin) | `/v2/admin/khometrics` | `km` | phễu 7 bước, lượt khách theo ngày, căn xem nhiều, theo quận / mức giá / nguồn; chọn 7 hoặc 30 ngày |
| Chào mừng | `/v2/welcome` | không | màn cho người dùng Telegram chưa đăng ký môi giới: nút mở bot để đăng ký; đã đăng ký thì tự chuyển về trang chính |
| Bài đăng hiện gì | `/v2/settings/post` | `settings/post` | mức địa chỉ và bốn công tắc hiển thị; lưu ngay qua `/api/post-settings` |

| Hành động thường dùng | Đường đi | Chạm |
|---|---|---:|
| Mở Dashboard | Trang chính → Dashboard | 1 |
| Mở Cài đặt | Trang chính → Cài đặt | 1 |
| Thêm căn | Trang chính → Quản lý căn → Thêm căn | 2 |
| Mở một căn | Trang chính → Quản lý căn → thẻ căn | 2 |
| Thêm khách | Trang chính → Quản lý khách → Thêm khách | 2 |
| Mở một khách | Trang chính → Quản lý khách → dòng khách | 2 |
| Mở lịch xem hôm nay | chạm dòng Hôm nay | 1 |
| Chấm một cặp kho (admin) | `/v2/admin` → Chấm cặp kho → dòng nhóm = màn cặp (từ tin bot ops: 0 chạm tới danh sách nhóm) | 2 (Tóm tắt là chạm 3 và Xem trước là chạm 4: bước tiếp của MỘT hành động bắt đầu ở màn cặp, P1 đếm tới màn bắt đầu hành động) |
| Đã chấm gần đây (admin) | `/v2/admin` → Tình hình kho → Xem tất cả | 2 |
| Tin cũ đang hỏi lại / Số liệu kho (admin) | `/v2/admin` → dòng tương ứng | 1 |
| Sửa một cấu hình (admin) | Trang chính → Cài đặt → Quản trị → nhóm → dòng (khung sửa) | 4 (ngoại lệ chỉ admin, chủ dự án duyệt 07/11: đếm Cài đặt → Admin → nhóm → dòng; thao tác trong khung sửa không tính) |

### Cập nhật điều hướng 19/10/2026

- Mọi trang con có thanh tên trang do router dựng. Trong toàn màn hình Telegram, thanh nằm trong vùng safe-area phía trên và trước content-safe-area, chừa chỗ cho nút Back và các nút nổi của Telegram; tên căn giữa, một dòng, cắt bằng dấu `…`. Trên client cũ/chỉ expand, thanh bắt đầu ngay đầu nội dung. Mỗi route khai báo title; trang chi tiết cập nhật title khi API trả dữ liệu.
- Vuốt từ 24 px mép trái sang phải ít nhất 60 px (ngang là chủ yếu) quay lại trang trước và rung `selectionChanged`. Nội dung theo ngón tay, rồi bật lại nếu chưa đủ ngưỡng. Không hoạt động ở hub, khi sheet/trình xem ảnh mở, hoặc khi điểm bắt đầu thuộc vùng cuộn ngang như gallery/chip.
- Cần kiểm trên máy thật iOS, Android và Desktop: vị trí chính xác cạnh các nút Telegram ở toàn màn hình và hành vi vuốt cạnh vẫn là mục **chưa kiểm** theo `CLAUDE.md` C.

1. Bỏ thanh tab dưới. Một **trang chính** gồm ba phần: "Hôm nay", ba lối tắt, rồi danh sách các mục dạng dòng có mũi tên `›`. Mỗi mục dẫn vào một trang con; trang con dẫn vào trang chi tiết. Quay lại hoàn toàn nhờ nút Quay lại của Telegram.
2. Kiểm kê được **28 điểm đến** gom thành **9 nhóm** (mục 2). Thanh tab chỉ chứa 4–5 mục nên 20 điểm đến không có chỗ; trang chính chứa được cả 28 (qua 9 dòng: 7 mục và 2 dòng phụ).
3. Mọi hành động thường dùng (13 hành động, mục 3.3) cách trang chính **tối đa 2 chạm**, trừ Căn hợp với khách (3 chạm, vi phạm; xem mục 12). Ba hành động sửa căn, sửa khách và thêm ghi chú cho khách là **ngoại lệ 3 chạm do chủ dự án quyết ngày 18/10/2026** (không phải tồn đọng chưa làm); bài đăng cũng 3 chạm.
4. Cái giá phải trả: chuyển giữa hai mục cùng cấp (Căn hộ sang Khách) mất 2 chạm thay vì 1. Tôi bù bằng lối tắt chéo (mục 6). **Tần suất chuyển mục chưa có dữ liệu** (mục 8.3), nên đây là đánh đổi có chủ đích, chưa phải đã chứng minh.
5. Phần "Hôm nay" dựng được một phần bằng API đã có; **hai trong ba khối thiếu API đúng nghĩa** (mục 4).
6. Phải sửa luật A3 trong `CLAUDE.md` (mục 9): luật hiện tại giả định có tab dưới.

---

## 1. Nguồn về mini app của BotFather

- **Ảnh chụp thật do chủ dự án cung cấp (17/10/2026, theme tối).** Tôi không tự tìm được ảnh hay bài mô tả; điều dưới đây là mô tả của điều phối viên về ảnh đó, tôi chưa nhìn ảnh trực tiếp.
  - Thanh đầu do Telegram vẽ: mũi tên Quay lại bên trái, tên "BotFather", nút ba chấm và nút X bên phải. Mini app không tự vẽ header.
  - Đây là trang con cấp 2 (danh sách bot, rồi trang của một bot): tên bot "TrueNest Assistant" cỡ lớn căn giữa, `@truenest_bot` chữ xám nhỏ.
  - Một thẻ bo góc chứa ô token (làm mờ) và hai nút ngang nhau Copy (xanh), Revoke (đỏ), dưới thẻ có đoạn chú thích xám kèm "Read more ›".
  - Mục "Settings": danh sách gom nhóm kiểu iOS, các dòng nối liền, bo góc ở cả cụm, mỗi dòng gồm icon nét mảnh, nhãn, mũi tên `›`. Các dòng: Edit Info, Commands, Mini Apps, Bot Settings, Login Widget, Serverless (có huy hiệu NEW). Mỗi dòng dẫn sang một trang con.
  - Không có thanh tab dưới, không có MainButton, không có nút nổi. Chân trang chỉ có chữ "@BotFather".
- **Suy ra từ ảnh, chưa đo hành vi:** (a) mẫu điều hướng là danh sách dòng `›` dẫn vào trang con; (b) hành động chính của trang (Copy/Revoke) nằm trong nội dung chứ không phải MainButton; (c) quay lại hoàn toàn nhờ BackButton của Telegram.
- **Tìm nguồn chữ:** WebSearch không ra ảnh hay mô tả giao diện BotFather; chỉ có hướng dẫn bên thứ ba về cách bật mini app trong BotFather, mô tả lệch nhau giữa các bài (giao diện đã đổi theo thời gian). Tôi không dùng chúng.
- **core.telegram.org/bots/webapps** (fetch 17/10/2026, đọc hết 113.140 ký tự qua công cụ trích): chỉ nói BotFather ở ba chỗ: đặt Main Mini App, thêm mục "Settings" vào menu ngữ cảnh của Mini App ("You can add a 'Settings' item to the context menu of your Mini App using @BotFather"), và cấu hình mode compact/biểu tượng tải. **Không nói gì** về cách BotFather tự dựng giao diện. Giới hạn độ dài/ký tự của `startapp`: **không có trong trang** (xác nhận lại lần này).
- Giới hạn của BotFather làm gương: nó là công cụ có ~7 mục ngang hàng, dùng thưa (người dùng mở vài lần để cấu hình). TrueNest là công cụ dùng nhiều lần mỗi ngày. Mẫu hub phù hợp về hình dạng, nhưng **không có bằng chứng rằng nó chịu được tần suất dùng của môi giới** [ý kiến].

---

## 2. Kiểm kê điểm đến

Nguồn: **B** = menu bot (`utils.py` `MENU_KB`); **A** = nhóm route API trong `webapp/server.py`; **T** = trang trên nhánh `origin/ui-broker-flow` của Tana (xem bằng `git ls-tree`/`git show`); **S** = màn trong `stitch_ui/screens/`.

Số đo [đã xác minh]: menu bot có **11 nút** (điều phối nói 10; tôi đếm 1 + 2 + 2 + 2 + 2 + 2). API có **17 họ đường dẫn** (GET: listings, listing, post, trial, shares, admin, propose, xbroker, clients, client, viewings, deals, profile, notify, referral; POST thêm: share, premium). Nhánh Tana có **9 trang** (clients, deals, profile, propose, settings, shares, upgrade, viewings, xbroker). `stitch_ui/screens/` có **21 tệp** (20 html, 1 md); 4 ảnh chụp (08, 11, 19, 23) là đồ marketing (thẻ mạng xã hội, email, banner), không phải màn app nên không tính.

| # | Điểm đến | Nguồn | Ghi chú |
|---|---|---|---|
| **Nhóm 1. Căn hộ** | | | |
| 1 | Danh sách căn | B, A `listings`, S15 | Đã có trang `listings.html` |
| 2 | Chi tiết căn | A `listing/<id>`, S04, S12 | |
| 3 | Sửa thông tin căn | A PUT `listing/<id>`, S03 | |
| 4 | Thêm căn mới | B `menu:new`, S13 | **Chưa có API tạo căn**: hiện chỉ bot nhận tin. Trên web cần API mới |
| 5 | Bộ lọc căn (tờ kéo lên) | A (tham số lọc của `listings`), S20 | Không phải trang riêng: là sheet trong trang 1 |
| 6 | Bài đăng của căn (xem/sửa theo ngôn ngữ) | B `menu:write`, A `post/<id>`, S10 | |
| **Nhóm 2. Khách** | | | |
| 7 | Danh sách khách | B, A `clients`, T, S24 | |
| 8 | Chi tiết khách | A `client/<id>`, S25 | |
| 9 | Thêm/sửa khách, ghi chú | A POST `clients`, PUT `client/<id>`, POST `client/<id>/notes` | |
| 10 | Căn hợp với khách | S09 | Chưa thấy API riêng; dựng được từ `listings` kèm tham số lọc theo yêu cầu khách [ý kiến, chưa thử] |
| **Nhóm 3. Lịch xem** | | | |
| 11 | Lịch xem | B, A `viewings`, T | |
| 12 | Đặt lịch xem | A POST `viewings` | |
| **Nhóm 4. Hoa hồng** | | | |
| 13 | Hoa hồng theo tháng | B, A `deals`, T, S17 | |
| 14 | Ghi nhận hoa hồng | A POST `deals` | |
| **Nhóm 5. Chia sẻ** | | | |
| 15 | Tạo trang chia sẻ (chọn nhiều căn) | A POST `share`, S05 | |
| 16 | Các trang đã chia sẻ (lượt xem, lượt đặt lịch) | A `shares`, T | |
| 17 | Trang công khai `/s/<token>` | `server.py` (không đăng nhập) | Khách xem, không thuộc mini app; chỉ là đích |
| **Nhóm 6. Liên kết broker** | | | |
| 18 | Yêu cầu từ broker khác | B `menu:match`, A `xbroker`, T | Mỗi yêu cầu còn mở có nút nội tuyến "Giữ chỗ"; sau khi giữ, hàng cho biết thời gian còn lại và chạm vào để đề xuất căn. |
| 19 | Đề xuất căn cho một yêu cầu | A `propose/<id>` (GET, POST), T | |
| 20 | Xuất tin liên broker | S06 | Chưa thấy API |
| **Nhóm 7. Tài khoản** | | | |
| 21 | Hồ sơ broker, điểm uy tín | B, A `profile`, T, S18 | |
| 22 | Cài đặt thông báo | A `notify/prefs`, T, S02 | |
| 23 | Nâng cấp gói | B `menu:premium`, A POST `premium/request`, T, S21 | |
| 24 | Giới thiệu bạn | A `referral` | Không có màn vẽ |
| **Nhóm 8. Công cụ và trợ giúp** | | | |
| 25 | Mẫu tin nhắn | B `menu:templates` | Chưa có API |
| 26 | Bài đăng sẵn (trước là "Bộ marketing") | S07, S22, A `GET /api/posts` | Đã có API từ 18/10/2026 (commit 660d9cc); màn `/v2/tools/marketing` dựng ở U1b phần 2 |
| 27 | Hướng dẫn | B `menu:help` | Nội dung tĩnh |
| **Nhóm 9. Quản trị** | | | |
| 28 | Báo cáo quản trị | A `admin/reports` | Chỉ tài khoản quản trị thấy; không hiện trên trang chính cho người khác |

**28 điểm đến, 9 nhóm.** Không tính là điểm đến: cổng dùng thử (`trial/<feature>`), đổi trạng thái căn (`PUT listing/<id>/status`) và làm mới căn (`POST listing/<id>/refresh`): đây là hành động, không phải màn.

Ghi chú trung thực: các trang T (nhánh Tana) hiện dùng Tailwind từ CDN và `tabs.js` đưa `init_data` lẫn `tg_user_id` lên URL [đã xác minh bằng `git show origin/ui-broker-flow:webapp/static/v2/tabs.js`]; vì vậy chúng chỉ dùng làm danh mục chức năng, phải viết lại theo `tokens.css` + `api.js` chứ không nhập nguyên.

---

## 3. Bản đồ màn hình

### 3.1 Cây

```
Trang chính (hub)                     /v2/                     startapp=h
│  [Hôm nay] [3 lối tắt] [các dòng mục; cụm 2 có dòng "Bài đăng sẵn" → /v2/tools/marketing, U1c]
│
├─ Căn hộ                             /v2/listings             l
│   ├─ [cùng một hàng] Trang đã chia sẻ /v2/shares             s
│   ├─ [cùng một hàng] Bài đăng sẵn    /v2/tools/marketing
│   ├─ Chi tiết căn                   /v2/listings/<id>        l_<id>
│   │   ├─ Sửa                         /v2/listings/<id>/edit (nút cạnh giá ở khung đầu)
│   │   └─ Bài đăng                   /v2/listings/<id>/post
│   │   └─ Khách hợp với căn này       /v2/listings/<id>/clients
│   │   └─ Sao chép link công khai     (dòng hành động trong chi tiết; không điều hướng)
│   ├─ Gửi căn cho khách (chọn căn để gửi)  /v2/send/clients, /v2/send/review   (không có startapp; vào từ chế độ Chọn để gửi ở Quản lý căn hoặc từ Căn hợp với khách; màn bắt đầu hành động cách trang chính 2 chạm: Quản lý căn → Chọn để gửi; chi tiết đếm chạm ở multi-send-page-map-r1.md)
│   │   (hai màn chọn căn — Chọn để gửi ở Quản lý căn và Căn hợp với khách — có một dòng công tắc "Hiện cả căn cũ" trong nội dung, mặc định TẮT (căn cũ ẩn; chủ dự án quyết 10/11/2026, thay OLDTOGGLE; công tắc theo stale_count của máy chủ); bật/tắt tải lại /api/send/listings?include_stale=1|0, giữ các căn đã tick; số "N căn hợp" đếm theo danh sách mặc định (không tính căn cũ); không thêm màn, không đổi số chạm)
│   ├─ Thêm căn                       /v2/listings/new         new_l   (nút cạnh số đếm; khi rỗng là nút trong trạng thái rỗng)
│   └─ (Bộ lọc = sheet trong trang)
├─ Khách                              /v2/clients              c
│   ├─ Chi tiết khách                 /v2/clients/<id>         c_<id>
│   │   ├─ Căn hợp với khách          /v2/clients/<id>/matches
│   │   ├─ Sửa khách                  /v2/clients/<id>/edit
│   │   ├─ Thêm ghi chú (sheet, đếm ký tự tối đa 4.000), Đặt lịch xem, Ghi nhận hoa hồng (mở form có khách điền sẵn)
│   │   ├─ Mẫu tin nhắn (dòng thường trong cụm "Thao tác", mở /v2/tools/templates với khách điền sẵn)
│   │   └─ Hủy khách (dòng đỏ cuối cụm "Thao tác", hộp xác nhận, khách sang Đã hủy và vẫn xem lại được; không có xoá hẳn)
│   └─ Thêm khách                     /v2/clients/new          new_c   (nút cạnh số đếm; khi rỗng là nút trong trạng thái rỗng; Khu vực: quận (7 quận cũ) rồi phường/xã không bắt buộc, lọc theo quận đã chọn; danh sách phường do máy chủ trả; trùng khách: khối hỏi ngay trên form, mỗi khách trùng là một dòng mở được)
├─ Lịch xem (cần Pro)                 /v2/viewings             v       (U1b phần 2: khối "Chờ anh xác nhận" với Xác nhận / Đổi giờ / Từ chối, khối "Chưa ghi kết quả" với Đã xem / Khách không đến, lịch đã hẹn với Đã xem / Đổi giờ / Hủy lịch; đổi giờ là hộp từ dưới lên, không thêm màn)
│   └─ Đặt lịch xem                   /v2/viewings/new         new_v   (khách chọn hoặc gõ tên; trùng tên thì hỏi chọn hồ sơ trong form)
├─ Hoa hồng                           /v2/deals                d
│   ├─ Chi tiết / sửa deal             /v2/deals/<id>            d_<id>
│   └─ Ghi nhận hoa hồng              /v2/deals/new
├─ Trang đã chia sẻ                   /v2/shares               s       (mở từ một nửa của hàng lối tắt trên Căn hộ; U1b phần 2: nhãn Đã hủy / Hết hạn, nút Hủy trang có hộp xác nhận)
│   └─ (Tạo trang chia sẻ)            /v2/shares/new           (từ chọn nhiều căn)
├─ Yêu cầu đang tìm                   /v2/xbroker              x       (XBROKER2 R2B 17/11: dòng chat, nhóm "Hợp với kho của bạn" / "Đã đề xuất"; vào từ dòng "N yêu cầu đang tìm căn" ở Hôm nay của trang chính, cũng từ Hồ sơ; yêu cầu cũ của nhóm Telegram vẫn có nút "Giữ chỗ")
│   └─ Đề xuất căn                    /v2/xbroker/<id>         x_<id>  (XBROKER2: chọn ≤3 căn, nút đáy "Gửi n căn đề xuất", rồi hộp "Căn còn trống không?" từng căn, nút đáy "Gửi đề xuất")
├─ Công cụ                            /v2/tools
│   ├─ Mẫu tin nhắn                   /v2/tools/templates      t   (điền sẵn một khách: dòng "Mẫu tin nhắn" ở chi tiết khách)
│   │   ├─ Chi tiết mẫu               /v2/tools/templates/<khoá>   (khoá chữ `chao`... hoặc mã `tpl:...`)
│   │   ├─ Thêm mẫu                   /v2/tools/templates/new
│   │   └─ Sửa mẫu riêng              /v2/tools/templates/<mã>/edit
│   └─ Bài đăng sẵn                   /v2/tools/marketing      (cũng là một nửa của hàng lối tắt trên Căn hộ và là dòng riêng trên trang chính từ U1c; U1b phần 2, thay dòng "Bộ marketing / Sắp có"; thẻ căn có ảnh, nhãn ngôn ngữ, Sao chép bài tiếng Việt; chạm thẻ mở /v2/listings/<id>/post)
├─ Hồ sơ và gói dịch vụ               /v2/profile              p
│   ├─ Sửa hồ sơ                      /v2/profile/edit
│   ├─ Cài đặt thông báo              /v2/profile/notifications
│   ├─ Nâng cấp gói                   /v2/profile/upgrade   (thẻ gói từ máy chủ, nút gửi yêu cầu, yêu cầu đang chờ)
│   ├─ Quản trị: Gói test              /v2/profile           (chỉ admin; sheet Free, Pro, Max)
│   └─ Giới thiệu bạn                 /v2/profile/referral
├─ Hướng dẫn                          /v2/help
└─ (quản trị, ẩn với người thường)    /v2/admin
```

Đích ngoài mini app: `/s/<token>` (trang công khai cho khách, đã có). Khanh duyệt 01/12 bỏ thanh đáy /s/ (không còn «Gọi ngay» / «Đặt lịch xem» ghim đáy), icon gọi trong box môi giới cùng 3 chip Telegram / Zalo / WhatsApp; form đặt lịch trong trang là hành động chính. Gọi = 1 chạm từ chi tiết căn (icon trong box môi giới).

Khối "Khách đặt xem qua trang chia sẻ" nằm ở cuối Trang đã chia sẻ và cuối chi tiết căn; không phải màn riêng (2 chạm).

"Khách hợp với căn này" đi từ Trang chính → Quản lý căn → danh sách căn → chi tiết căn → Khách hợp: 4 chạm nếu tính cả nút cuối (3 chạm để tới chi tiết). Điều này vượt quy tắc 2 chạm cho hành động thường dùng; nếu số liệu sử dụng xác nhận đây là thao tác thường xuyên, điểm vào phù hợp là một lối tắt có số đếm tại Dashboard hoặc trong danh sách căn, thay vì đưa thêm một nút ở trang chính.

**Quy tắc chạm:** trang chính, trang con, trang chi tiết = 3 tầng. "Chạm" = số lần bấm để màn của hành động hiện ra (form, bộ chọn chat, hộp xác nhận); chạm chọn trong hộp của Telegram không tính.

### 3.2 Tại sao 9 dòng chứ không 28

Trang chính chỉ liệt kê 7 mục + 2 dòng phụ (Hồ sơ, Hướng dẫn) = 9 dòng. Các màn như Bộ lọc, Sửa, Đặt lịch xem không thành dòng riêng vì chúng là hành động của một mục. Con số này cùng cỡ số dòng của danh sách "Settings" trong ảnh BotFather (6 dòng) [nguồn: ảnh chủ dự án].

### 3.3 Độ sâu tới hành động thường dùng

Danh sách "thường dùng" là **[ý kiến]** của tôi từ cấu trúc menu bot, chưa có số liệu tần suất (DB thật mới có 1 môi giới).

| # | Hành động | Đường đi | Chạm |
|---|---|---|---|
| 1 | Xem lịch hôm nay | Nằm sẵn trên trang chính | 0 |
| 2 | Mở một buổi xem hôm nay | Bấm dòng ở "Hôm nay" | 1 |
| 3 | Mở khách cần theo dõi | Bấm dòng ở "Hôm nay" | 1 |
| 4 | Thêm căn | Lối tắt "Thêm căn" | 1 |
| 5 | Thêm khách | Lối tắt "Thêm khách" | 1 |
| 6 | Đặt lịch xem (không gắn căn) | Lối tắt "Đặt lịch xem" | 1 |
| 7 | Gọi chủ nhà một căn | Căn hộ, rồi nút Gọi trên thẻ | 2 |
| 8 | Chia sẻ một căn cho khách | Căn hộ, rồi nút Chia sẻ trên thẻ | 2 |
| 9 | Đặt lịch xem cho một căn | Căn hộ, rồi nút Đặt lịch trên thẻ | 2 |
| 10 | Đổi trạng thái căn (đã thuê / còn trống) | Căn hộ, rồi chạm nhãn trạng thái trên thẻ để mở hộp chọn | 2 |
| 11 | Xem hoa hồng tháng này | Hoa hồng | 1 |
| 12 | Trả lời yêu cầu liên broker | XBROKER2 R2B: dòng "N yêu cầu đang tìm căn" ở Hôm nay (hub) mở danh sách = 1, bấm yêu cầu = 2 (thay đường cũ Hồ sơ, Liên kết broker, yêu cầu = 3) | 2 |
| 13 | Căn hợp với một khách | Khách, rồi thẻ khách, rồi MainButton "Căn hợp với khách" | 3 |
| 14 | Thêm căn (form web) | Lối tắt "Thêm căn", điền, MainButton "Lưu căn" | 1 chạm tới form |
| 15 | Sửa một căn | Căn hộ, thẻ căn, nút "Sửa" cạnh giá ở khung đầu của chi tiết | 3 |
| 15b | Sửa giá một căn (UIFIX5, chủ dự án quyết 10/11/2026) | Quản lý căn, dòng căn, chạm hàng "Giá thuê" mở bảng nhỏ ngay trên chi tiết (một ô + nút Lưu trong bảng, cùng đường lưu với form Sửa) | 2 |
| 16 | Sửa một khách | Khách, thẻ khách, dòng "Sửa thông tin khách" | 3 |
| 17 | Đặt lịch xem cho một khách | Khách, thẻ khách, nút phụ "Đặt lịch xem" (hoặc lối tắt ở trang chính, chọn khách trong form) | 1 từ lối tắt; 3 từ thẻ khách |
| 18 | Ghi nhận hoa hồng | Hoa hồng, nút "Ghi nhận hoa hồng" | 2 |
| 20 | Sửa hoặc xoá deal | Hoa hồng, chạm deal (màn chi tiết/sửa; MainButton "Lưu thay đổi") | 2 |
| 19 | Thêm ghi chú cho khách | Khách, thẻ khách, dòng "Thêm ghi chú" | 3 |
| 27 | Hủy một khách (U1a 18/10/2026; **chủ dự án đã duyệt ngoại lệ 3 chạm**, cùng nhóm với hàng 16 và 19) | Khách, thẻ khách, dòng "Hủy khách", hộp xác nhận Telegram (không tính chạm) | 3 |
| 28 | Mở khách cũ khi thêm khách bị báo trùng | Lối tắt "Thêm khách", điền, MainButton "Lưu khách", bấm dòng khách trùng | 1 tới form, rồi 1 chạm mỗi bước trong form |
| 29 | Ghi hoa hồng sau khi đổi khách sang Đã kí HĐ / Đã thuê | Từ form Sửa khách đã lưu: hộp hỏi "Ghi hoa hồng cho khách này?", chọn có thì mở form hoa hồng có khách điền sẵn | nối tiếp hàng 16, không thêm chạm điều hướng |
| 30 | Mở lại một khách đã hủy (U1b 18/10/2026; **ngoại lệ 3 chạm, chủ dự án duyệt 18/10/2026**, cùng nhóm hàng 27) | Khách, thẻ khách, MainButton "Mở lại khách" (khách đã hủy ẩn Đặt lịch, Ghi hoa hồng, Gửi căn) | 3 |
| 31 | Sửa hồ sơ (tên, số điện thoại, Zalo, Facebook, cách xưng hô) (U1b) | Hồ sơ, dòng "Sửa hồ sơ", MainButton "Lưu hồ sơ" | 2 tới form |
| 32 | Gửi yêu cầu nâng cấp Pro / Max (U1b; **ngoại lệ 3 chạm, chủ dự án duyệt 18/10/2026**) | Hồ sơ, Nâng cấp gói, nút "Gửi yêu cầu nâng cấp" trong thẻ gói | 3 |
| 21 | Xem các mẫu tin nhắn | Công cụ, Mẫu tin nhắn | 2 |
| 22 | Sao chép một mẫu (chưa gắn khách) | Công cụ, Mẫu tin nhắn, nút "Sao chép" ngay trên dòng mẫu | 2 |
| 23 | Mẫu đã điền cho một khách (chủ dự án chấp nhận ngoại lệ 3 chạm, Q7 18/10/2026) | Khách, thẻ khách, dòng "Mẫu tin nhắn" (hoặc Công cụ, Mẫu tin nhắn, thanh ngữ cảnh, chọn khách trong bảng) | 3 |
| 24 | Mở chi tiết mẫu để điền tay [giờ], [ngày] | Công cụ, Mẫu tin nhắn, dòng mẫu | 3 |
| 25 | Thêm mẫu riêng | Công cụ, Mẫu tin nhắn, nút "Thêm mẫu" | 3 |
| 26 | Xoá mẫu riêng | Công cụ, Mẫu tin nhắn, dòng mẫu, dòng "Xoá mẫu" (kèm hộp xác nhận) | 4 |
| 33 | Xem lịch xem (cần Pro; gói Free thấy lời mời nâng cấp của máy chủ) (U1b phần 2) | Lịch xem | 1 |
| 34 | Xác nhận / Đổi giờ / Từ chối một lịch khách đặt qua trang chia sẻ (U1b phần 2) | Lịch xem, nút trên thẻ lịch ("Từ chối" có hộp xác nhận Telegram, không tính chạm; "Đổi giờ" mở hộp từ dưới lên giống một form: 2 chạm tới hộp, rồi chọn ngày giờ và bấm "Đổi giờ" trong hộp như các bước trong form, cùng cách tính với hàng 16) | 2 (Xác nhận, Từ chối); 2 tới hộp Đổi giờ |
| 35 | Ghi Đã xem / Khách không đến / Hủy lịch cho một buổi xem (U1b phần 2) | Lịch xem, nút trên thẻ lịch (Khách không đến và Hủy lịch có hộp xác nhận Telegram, không tính chạm) | 2 |
| 36 | Hủy một trang chia sẻ (U1b phần 2) | Trang đã chia sẻ, nút "Hủy trang" trên thẻ (hộp xác nhận Telegram) | 2 |
| 37 | Xem số hoa hồng tháng này (U1b phần 2) | Dòng "Hoa hồng" ngay trên trang chính (số lấy từ `month_summary` của `GET /api/today`) | 0 (xem), 1 (mở trang Hoa hồng) |
| 38 | **Sao chép bài đăng sẵn của một căn** (U1b phần 2; từ U1c 18/10/2026 về 2 chạm nhờ dòng "Bài đăng sẵn" trên trang chính, chủ dự án quyết 18/10/2026) | Trang chính, dòng "Bài đăng sẵn", nút "Sao chép bài tiếng Việt" trên thẻ | 2 |
| 39 | **Mở bài đăng của một căn từ danh sách Bài đăng sẵn** (U1b phần 2; từ U1c 18/10/2026 về 2 chạm, cùng quyết định) | Trang chính, dòng "Bài đăng sẵn", thẻ căn | 2 |
| 40 | Mở Trang đã chia sẻ từ Căn hộ | Trang chính, Quản lý căn, nửa "Trang đã chia sẻ" của hàng lối tắt | 2 |
| 41 | Mở Bài đăng sẵn từ Căn hộ | Trang chính, Quản lý căn, nửa "Bài đăng sẵn" của hàng lối tắt | 2 |
| 42 | Sao chép link công khai của một căn | Trang chính, Quản lý căn, dòng căn; dòng "Sao chép link" trong chi tiết | 2 tới màn bắt đầu hành động |

Ít dùng, 3 chạm: sửa căn (hàng 15; nút "Sửa" ở khung đầu chi tiết), sửa khách (hàng 16), thêm ghi chú (hàng 19), hủy khách (hàng 27, đã duyệt), mở lại khách (hàng 30, đã duyệt), gửi yêu cầu nâng cấp (hàng 32, đã duyệt), mở bài đăng của căn từ chi tiết căn. Bốn form ghi (Thêm căn, Thêm khách, Đặt lịch xem, Ghi nhận hoa hồng) vào được trong 1 chạm (ba lối tắt) hoặc 2 chạm (Hoa hồng, rồi nút). Chọn nhiều căn rồi gửi: 1 chạm vào Căn hộ + chạm chọn từng căn + 1 chạm MainButton.

**Độ sâu tối đa tới hành động thường dùng: 2 chạm, trừ hành động 13 (3 chạm, mục 12).** Sửa hoặc xoá deal là 2 chạm từ hub: Hoa hồng → deal; xác nhận xoá trong hộp Telegram không tính là chạm điều hướng. Điều kiện: nút Gọi/Chia sẻ/Đặt lịch/trạng thái có ngay trên thẻ (như `UI/Main.dc.html`); nếu bị chuyển vào trong màn chi tiết thì thành 3.

---

## 4. Nội dung trang chính

Mockup: `nav-mockups/01-hub.html`, ảnh `01-hub.png`.

Thứ tự từ trên xuống: (1) "Hôm nay"; (2) ba lối tắt; (3) ba cụm dòng mục; (4) chân trang `@truenest_bot`. Cụm dòng theo mẫu BotFather: dòng nối liền, bo góc ở cụm, icon nét mảnh + nhãn + `›` [nguồn: ảnh chủ dự án]. Không có thanh dưới, không có nút nổi, không có MainButton.

Cụm 1: Căn hộ, Khách, Lịch xem, Hoa hồng (bốn mục dùng hằng ngày). Cụm 2: Trang đã chia sẻ, Liên kết broker, Bài đăng sẵn (U1c, 18/10/2026), Công cụ. Cụm 3: Hồ sơ và gói dịch vụ, Hướng dẫn. Thứ tự này là [ý kiến], dựa trên thứ tự menu bot hiện tại.

### Phần "Hôm nay": đo được gì từ API có sẵn

| Khối | API có sẵn | Làm được ngay? | Còn thiếu |
|---|---|---|---|
| Lịch xem hôm nay | `GET /api/viewings` | **Một phần.** [đã xác minh `db.list_viewings`] chỉ trả buổi có trạng thái `scheduled` và `scheduled_at >=` bây giờ, tối đa 50. Hệ quả: buổi 10:00 **biến khỏi khối "hôm nay" lúc 10:01**, kể cả khi đang diễn ra. Hàm DB đã có tham số `upcoming_only=False` nhưng route không lộ ra | Tham số ngày (`?date=YYYY-MM-DD`) hoặc `?upcoming=0`. Ngày phải tính theo giờ Việt Nam; máy chủ chạy ở Calgary, `scheduled_at` là epoch nên so ở giờ Asia/Ho_Chi_Minh |
| Khách cần theo dõi | `GET /api/clients` | **Dựng tạm được.** Trả `urgency` (urgent/normal/low), `status`, `updated_at`, đã xếp "khẩn trước" [đã xác minh `db.list_clients`]. Luật tạm: `urgency = urgent`, hoặc trạng thái đang mở mà `updated_at` quá N ngày. **N chưa đo; tôi đặt 5 [giả định]** | Trường "hẹn liên hệ lại" (`follow_up_at`): không có. Không có nó thì "cần theo dõi" chỉ là xấp xỉ. Danh sách giới hạn cứng 100 khách |
| Căn cần làm mới | `GET /api/listings`, `GET /api/profile` | **Không.** `listing_summary` không trả `updated_at`; hàm tính độ cũ `freshness_info` chỉ nằm trong luồng `propose`. `profile` trả `fresh_listings` nhưng **không trả tổng**, và `stats.active_listings` đếm `submitted` còn điểm uy tín đếm 4 trạng thái (`draft`, `pending_info`, `submitted`, `uncertain`) nên không trừ ra được số "quá hạn" [đã xác minh] | Thêm `updated_at`/`age_days` vào `listing_summary`, hoặc số đếm "quá 7 ngày" (`FRESHNESS_WINDOW_DAYS = 7` trong `utils.py`) |

**Đề xuất [ý kiến]:** thêm một route `GET /api/today` gom ba khối trong một lượt gọi (ba lượt gọi riêng làm trang chính chậm hơn; **chưa đo**). Gate ở mục 10. Cho tới khi có route này, trang chính vẫn mở được: khối thiếu API hiện "chưa có dữ liệu" chứ không bịa số.

Số đếm trên dòng mục (12 căn, 7 khách) trong mockup chỉ là mẫu. Muốn có thật cần thêm số đếm vào `/api/today` hoặc gọi thêm 4 API; bản đầu có thể bỏ số, chỉ giữ huy hiệu "Liên kết broker" (yêu cầu đang chờ) khi API có.

---

## 5. Từng trang: nút gốc, MainButton, URL, deep link

Quy ước [ý kiến, theo mẫu BotFather và `tài liệu nghiên cứu` 1.3]: **BackButton hiện ở mọi trang trừ trang chính. Trang danh sách không có MainButton**: hành động thêm nằm trong nội dung (nút "Thêm căn" cạnh số đếm), đúng kiểu Copy/Revoke của BotFather. **MainButton chỉ ở trang chi tiết và form**, đúng một hành động chính. SecondaryButton chỉ khi có hành động phụ thật sự đi đôi. SettingsButton: một nút duy nhất, dẫn tới "Hồ sơ và gói dịch vụ".

Phụ thuộc phiên bản [nguồn: tài liệu nghiên cứu 1.3]: SecondaryButton cần Bot API 7.10, SettingsButton 7.0 (và mục "Settings" phải bật trong BotFather). Mọi nút phải qua `isVersionAtLeast`; nếu thiếu thì chuyển thành nút trong nội dung. Vì vậy trang chính luôn có dòng "Hồ sơ và gói dịch vụ", không chỉ dựa vào SettingsButton.

| Trang | URL web | startapp | Back | MainButton | SecondaryButton |
|---|---|---|---|---|---|
| Trang chính | `/v2/` | `h` | ẩn | ẩn | ẩn |
| Căn hộ (danh sách) | `/v2/listings` | `l` | hiện | ẩn. Khi đang chọn nhiều căn: "Gửi N căn cho khách" | ẩn |
| Chi tiết căn | `/v2/listings/<id>` | `l_<id>` | hiện | "Gửi cho khách" | "Đặt lịch xem" |
| Sửa căn | `.../<id>/edit` | không | hiện | "Lưu thay đổi" (tắt khi chưa đổi gì) | ẩn |
| Sửa căn, đã lưu | cùng trang | không | hiện | "Xong" | ẩn |
| Thêm căn | `/v2/listings/new` | `new_l` | hiện | "Lưu căn" | ẩn |
| Thêm căn, đã lưu (chờ ảnh) | cùng trang | không | hiện | "Gửi ảnh qua bot" (khi máy chủ trả liên kết; thiếu thì "Xem căn") | "Xem căn"; nút trong nội dung "Thêm căn khác" |
| Bài đăng | `/v2/listings/<id>/post` | không | hiện | "Tạo bài đăng" khi chưa có bài; "Sửa bài" khi đã có | "Sao chép" (khi đã có bài) |
| Khách (danh sách) | `/v2/clients` | `c` | hiện | ẩn | ẩn |
| Chi tiết khách | `/v2/clients/<id>` | `c_<id>` | hiện | "Căn hợp với khách" | "Đặt lịch xem" (một nơi duy nhất cho hành động này; từ U1d cụm "Thao tác" không còn dòng "Đặt lịch xem" trùng; khi máy thiếu SecondaryButton thì router vẽ nút thay trong nội dung). Cụm "Thao tác" có dòng "Mẫu tin nhắn" (đầu cụm), "Sửa thông tin khách", "Thêm ghi chú", "Ghi nhận hoa hồng" và dòng đỏ "Hủy khách" (cuối cụm, ẩn khi khách đã Đã hủy); đây là dòng trong nội dung, không phải nút gốc. Khách đã hủy: MainButton đổi thành "Mở lại khách", ẩn "Đặt lịch xem", "Ghi hoa hồng", "Căn hợp với khách" |
| Căn hợp với khách | `.../<id>/matches` | không | hiện | "Gửi N căn đã chọn" | ẩn |
| Thêm khách | `/v2/clients/new` | `new_c` | hiện | "Lưu khách" | Khu vực: quận (7 quận cũ) rồi phường/xã không bắt buộc, lọc theo quận đã chọn; danh sách phường do máy chủ trả. Khi máy chủ báo trùng (409): khối hỏi trong nội dung, mỗi khách trùng là một dòng (ảnh chữ cái đầu, tên, số điện thoại, nhãn trạng thái) mở chi tiết khách đó, kèm nút trong nội dung "Vẫn tạo khách mới" (gửi lại cùng thân và cùng Idempotency-Key, thêm `duplicate_action: new`) |
| Thêm khách, đã lưu | cùng trang | không | hiện | "Xem khách" | "Thêm khách khác" |
| Sửa khách | `.../clients/<id>/edit` | không | hiện | "Lưu thay đổi" (tắt khi chưa đổi gì) | Khu vực: quận (7 quận cũ) rồi phường/xã không bắt buộc, lọc theo quận đã chọn; danh sách phường do máy chủ trả |
| Sửa khách, đã lưu | cùng trang | không | hiện | "Xong" | ẩn. Khi máy chủ trả `ask_commission` (trạng thái thật sự đổi sang Đã kí HĐ / Đã thuê): `showConfirm` "Ghi hoa hồng cho khách này?" trong Telegram; ngoài Telegram là khối trong nội dung với nút "Ghi hoa hồng" và "Để sau". Chọn có thì mở `/v2/deals/new` điền sẵn khách |
| Lịch xem (cần Pro) | `/v2/viewings` | `v` | hiện | ẩn (mọi nút nằm trên từng thẻ lịch: chờ xác nhận = Xác nhận / Đổi giờ / Từ chối, lịch chờ đã quá giờ = Đổi giờ / Từ chối; lịch đã hẹn = Đã xem / Đổi giờ / Hủy lịch; chưa ghi kết quả = Đã xem / Khách không đến) | ẩn. Gói Free: máy chủ trả 403 `tier_required`, màn hiện lời mời nâng cấp với câu `error_vi` nguyên văn. Cảnh báo trùng giờ (`warning_vi`) hiện nguyên văn trong khung "Lưu ý" ở đầu trang. Đổi giờ: hộp từ dưới lên (ngày, giờ Việt Nam) |
| Đặt lịch xem | `/v2/viewings/new` | `new_v` | hiện | "Đặt lịch" | ẩn. Khách: chọn hồ sơ hoặc gõ tên; máy chủ trả 409 `client_match` / `client_profile_required` thì hiện hộp chọn hồ sơ dùng chung với form hoa hồng |
| Đặt lịch xem, đã lưu | cùng trang | không | hiện | "Xem lịch xem" | "Đặt lịch khác" |
| Hoa hồng | `/v2/deals` | `d` | hiện | ẩn (nút "Ghi nhận hoa hồng" nằm trong nội dung, chỉ hiện khi dữ liệu đã tải được; gói bị khoá, lỗi mạng, hết phiên thì không có nút) | ẩn |
| Chi tiết / sửa deal | `/v2/deals/<id>` | `d_<id>` | hiện | "Lưu thay đổi" (ẩn khi deal đã trả phí hoặc bill chờ duyệt) | ẩn |
| Ghi nhận hoa hồng | `/v2/deals/new` | không | hiện | "Lưu hoa hồng" | ẩn |
| Ghi nhận hoa hồng, đã lưu | cùng trang | không | hiện | "Xem hoa hồng" | "Ghi khoản khác" |
| Trang đã chia sẻ | `/v2/shares` | `s` | hiện | ẩn (Mở trang, Sao chép, Hủy trang nằm trên thẻ; trang đã hủy / hết hạn mờ đi, có nhãn, không còn nút) | ẩn |
| Liên kết broker | `/v2/xbroker` | `x` | hiện | ẩn | ẩn |
| Đề xuất căn | `/v2/xbroker/<id>` | `x_<id>` | hiện | "Gửi N căn đề xuất" (ẩn khi chưa chọn căn nào; tắt khi đang gửi hoặc chưa đổi gì so với lần đã gửi; **không còn tự chặn theo hạn, giữ chỗ hay khoá**: máy chủ quyết và trả câu từ chối `error_vi`, hiện nguyên văn trong khung có tiêu đề theo loại: đã đóng, còn nợ phí sàn, tạm khoá, chưa giữ chỗ, hết giờ giữ chỗ, có căn quá cũ, không có căn hợp lệ; số phút giữ chỗ còn lại lấy từ `slot_minutes_left`) | ẩn. **0 chạm** từ nút trong bot (bot mở thẳng `/v2/xbroker/<id>`); từ trang chính 2 chạm (Liên kết broker, rồi yêu cầu), thêm chạm chọn từng căn và 1 chạm MainButton |
| Công cụ | `/v2/tools` | không | hiện | ẩn | ẩn |
| Bài đăng sẵn | `/v2/tools/marketing` | không | hiện | ẩn (danh sách; nút "Sao chép bài tiếng Việt" nằm trên thẻ) | ẩn |
| Mẫu tin nhắn (danh sách) | `/v2/tools/templates` | `t` | hiện | ẩn (nút "Sao chép" và "Thêm mẫu" nằm trong nội dung) | ẩn |
| Chi tiết mẫu | `/v2/tools/templates/<khoá>` | không | hiện | "Sao chép tin" | "Gửi qua Telegram" (SecondaryButton cần 7.10, thiếu thì nút thay trong nội dung; thiếu `openTelegramLink` 6.1 thì ẩn hẳn, chỉ còn Sao chép) |
| Thêm mẫu | `/v2/tools/templates/new` | không | hiện | "Lưu mẫu" (tắt khi chưa gõ gì) | ẩn |
| Sửa mẫu riêng | `/v2/tools/templates/<mã>/edit` | không | hiện | "Lưu mẫu" (tắt khi chưa đổi gì) | ẩn |
| Hồ sơ | `/v2/profile` | `p` | hiện | "Lưu" chỉ khi có thay đổi | ẩn |
| Cài đặt thông báo | `/v2/profile/notifications` | không | hiện | ẩn (công tắc lưu ngay) | ẩn |
| Sửa hồ sơ | `/v2/profile/edit` | không | hiện | "Lưu hồ sơ" (tắt khi chưa đổi) | ẩn |
| Nâng cấp gói | `/v2/profile/upgrade` | không | hiện | ẩn (nút "Gửi yêu cầu nâng cấp" nằm trong thẻ gói, vì có hai gói) | ẩn |
| Hướng dẫn | `/v2/help` | không | hiện | ẩn | ẩn |

Ghi chú:
- **startapp:** chuỗi ngắn, chỉ chữ thường, số, gạch dưới (an toàn nhất) [ý kiến]; giới hạn thật của Telegram **chưa có nguồn** (trang tài liệu không nêu, xác nhận ở mục 1). `<id>` là id căn/khách hiện có trong DB; tôi chưa kiểm định dạng id nên chưa biết nó có ký tự lạ không [chưa kiểm]. Theo `CLAUDE.md` A5, `start_param` chỉ để mở màn; quyền sở hữu căn/khách vẫn kiểm ở máy chủ.
- **URL web:** hôm nay máy chủ chỉ trả trang cho `/v2/` và tệp tĩnh [đã xác minh `server.py` dòng 159]; đường dẫn sâu như `/v2/listings/<id>` cần máy chủ trả lại cùng trang vào (fallback), xem việc W1 ở mục 10. Trong Telegram dùng cùng bộ đường dẫn qua router phía trình duyệt nên cùng mã chạy được trên web sau này.
- **Mockup chi tiết căn:** `nav-mockups/03-listing-detail.html`. Khung sọc xám "Telegram vẽ" là thanh nút đáy do Telegram vẽ (Secondary trái, Main phải). Vì không có thanh tab dưới nên không còn cảnh hai thanh đáy chồng nhau, và không bao giờ có ba thanh (đúng luật A3 cũ ở phần "ba thanh đáy").
- **MainButton cho từng việc** nhất quán một quy tắc: động từ + đối tượng, cùng chữ với kết quả sau đó ("Lưu khách" rồi thông báo "Đã lưu khách").

---

## 6. Lối tắt chéo

Mục đích: bù cái giá 2 chạm khi chuyển giữa các mục.

| Từ | Tới | Cách |
|---|---|---|
| Thẻ khách / chi tiết khách | Căn hợp với khách | Nút trên thẻ; MainButton ở chi tiết khách |
| Thẻ căn / chi tiết căn | Gửi cho khách | Nút Chia sẻ trên thẻ; MainButton ở chi tiết căn |
| Chi tiết căn | Khách hợp với căn này | Dòng `›` dưới các ô nút (có trong mockup) |
| Chi tiết căn | Đặt lịch xem | SecondaryButton; điền sẵn căn |
| Chi tiết khách | Đặt lịch xem | SecondaryButton; điền sẵn khách |
| Buổi xem (trang chính, danh sách lịch) | Chi tiết khách | Bấm dòng |
| Trang Hoa hồng, ghi nhận | Chọn khách và căn | Ô chọn có tìm kiếm, mở từ danh sách đã có |
| Chi tiết khách | Trang đã chia sẻ cho khách này | `shares` có `client_id` [đã xác minh `list_shares`]; lọc theo khách |
| Trang chia sẻ đã tạo | Chi tiết căn | Bấm căn trong trang |

Lối tắt ở trang chính (Thêm căn, Thêm khách, Đặt lịch xem) là ba hành động cho 1 chạm. Chọn ba thứ này là [ý kiến]; **chưa có tần suất để biết có phải ba hành động hay dùng nhất**.

Giữ BackButton đơn giản: bấm Quay lại luôn về đúng trang vừa đứng (ngăn xếp), kể cả khi tới từ lối tắt chéo. Telegram không tự quản ngăn xếp; app tự quản [chưa có nguồn, suy từ API chỉ có `show/hide/onClick`].

---

## 7. Bốn trạng thái mỗi trang danh sách

Mockup: `nav-mockups/04-list-states.html`, ảnh `04-list-states.png` và `04-state-1..4.png`. Áp cho 9 danh sách: Căn hộ, Khách, Lịch xem, Hoa hồng, Trang đã chia sẻ, Liên kết broker, Mẫu tin nhắn, Hôm nay (từng khối), Căn hợp với khách.

| Trạng thái | Hiển thị | Hành động | Lời |
|---|---|---|---|
| Đang tải | 3 thẻ xám nhấp nháy (skeleton) đúng hình thẻ; ô tìm vẫn hiện. Tắt nhấp nháy khi `prefers-reduced-motion` | không | không chữ |
| Rỗng | Icon + tiêu đề + một câu chỉ cách thêm | Nút thêm đúng mục ("Thêm căn", "Thêm khách"...) | "Chưa có căn nào" / "Nhập căn đầu tiên tại đây, rồi gửi ảnh qua bot." |
| Lỗi mạng | Icon cảnh báo + câu nói rõ cái gì xảy ra | "Thử lại" (gọi lại cùng API) | "Không tải được danh sách" / "Kiểm tra kết nối mạng rồi thử lại. Dữ liệu của bạn không bị mất." |
| Hết phiên (401) | Icon khoá + hướng dẫn | **Không có nút Thử lại** (xem dưới) | "Phiên đã hết hạn" / "Đóng ứng dụng bằng nút X ở góc trên, rồi mở lại từ bot." |

Quyết định cho 401: `initData` là chuỗi cố định lúc mở app và máy chủ từ chối khi `auth_date` quá hạn (CLAUDE.md A5), nên gọi lại với cùng chuỗi sẽ vẫn 401; "Thử lại" ở đây vô ích. Cách chắc chắn là mở lại app từ bot. Tôi **không tự vẽ nút Đóng** (CLAUDE.md A3); chỉ chỉ vào nút X của Telegram. Điều **chưa kiểm**: Telegram có cấp `initData` mới khi người dùng chỉ vuốt xuống làm mới hay phải mở lại hẳn; nếu có thì có thể thêm tự phục hồi. Phải thử trên máy thật.

Lỗi mạng và 401 phải phân biệt được ở `api.js` (lớp `ApiError` có `status`) [đã xác minh trong tài liệu nghiên cứu 3.2]. Lỗi riêng từng khối ở "Hôm nay": mỗi khối tự hiện trạng thái của nó, lỗi một khối không làm hỏng cả trang.

---

## 8. So sánh ba phương án

### 8.1 Bảng

| Tiêu chí | Tab dưới (hiện tại) | Trang chính + trang con (hub) | Lai: hub + lối tắt (đề xuất) |
|---|---|---|---|
| Số điểm đến chứa được | 4–5 (tài liệu nghiên cứu 2.1: thêm mục thứ 5 là hết chỗ). 28 điểm đến: 20+ không có chỗ | 28 (qua 9 dòng) | 28 |
| Chuyển giữa hai mục chính | 1 chạm | 2 chạm (Quay lại rồi vào) | 1–2 chạm (lối tắt chéo; mục 6) |
| Vào hành động thường dùng từ lúc mở app | 1–2 chạm cho 4 mục trên tab; các mục còn lại phải đi vòng qua tab "Thêm" (S14 đã vẽ tab "Thêm") | ≤ 2 chạm (mục 3.3) | ≤ 2 chạm, nhiều hành động 1 chạm |
| Cho người mới biết app có gì | Chỉ 4 nhãn tab; phần còn lại giấu | Thấy hết danh sách ngay | Thấy hết, kèm "Hôm nay" |
| Hợp với luật nút gốc (A3) | Dễ vi phạm: tab dưới + MainButton + nút nổi (ba thanh đáy; nay phải ẩn tab mỗi khi MainButton hiện) | Hợp: không có thanh đáy tự vẽ, MainButton một mình | Hợp |
| Hợp mẫu BotFather | Không (BotFather không có tab dưới) [nguồn: ảnh chủ dự án] | Có | Có, thêm "Hôm nay" |
| Chỗ cho nội dung "Hôm nay" | Phải ép vào một tab | Là chính trang chính | Là chính trang chính |
| Rủi ro | Phải tắt/hiện tab theo MainButton; mất chiều cao đáy (64px + safe-area) | Mỗi lần đổi mục tốn thêm 1 chạm; người dùng thành thạo có thể thấy chậm | Như hub, nhẹ hơn nhờ lối tắt; thêm việc dựng lối tắt |
| Chi phí dựng | Đã có `tabs.js` (nhưng vi phạm A5: `init_data` trên URL) | Cần router + bản đồ trang | Hub + router + 6–9 lối tắt |
| Lên web/PWA | Tab dưới quen thuộc | Dựng bằng đường dẫn URL (mục 5), dễ sao ra web | Như hub |

### 8.2 Tại sao đề xuất lai

Hub thuần đẹp về nhất quán nhưng tốn 1 chạm mỗi lần đổi mục; lối tắt chéo là phần rẻ nhất để giảm chi phí đó mà không phải dựng lại thanh tab. Tôi **không** đề xuất "hub + tab dưới" vì nó quay lại đúng vấn đề ba thanh đáy.

### 8.3 Chưa đo được (phải ghi rõ)

- **Tần suất chuyển mục.** Không có số liệu: DB thật mới có 1 môi giới. Nên đo sau 2 tuần có 5+ người dùng: số lần Quay lại về trang chính rồi vào mục khác, trong một phiên mở app. Ngưỡng cần đặt trước khi đo (ví dụ: nếu trung bình > 3 lần chuyển mục cùng cấp mỗi phiên thì thêm tab, hoặc đưa ra lối tắt) **[giả định, chưa có cơ sở]**.
- **Danh sách "hành động thường dùng"** (mục 3.3) là ý kiến của tôi, chưa đối chiếu với thói quen thật.
- **Mức chậm của trang chính** khi gọi 3 API (hoặc `/api/today`): chưa đo.
- **Mẫu BotFather có chịu được dùng nhiều lần mỗi ngày không**: chưa có bằng chứng.
- **Hành vi BackButton** trên iOS/Android/Desktop (kể cả cử chỉ vuốt cạnh để quay lại): chưa thử.
- **Độ cao thẻ và số thẻ thấy được trên màn nhỏ** (360×640): chưa đo.

---

## 9. Đề xuất sửa `CLAUDE.md` (điều phối áp)

**A3 hiện tại** có câu: "MainButton cho đúng một hành động chính của màn chi tiết/form; khi MainButton hiện thì ẩn tab dưới. Không bao giờ để ba thanh đáy (FAB + tab dưới + MainButton) cùng lúc."

**Đề xuất thay A3 bằng:**

> 3. **Điều hướng và nút gốc của Telegram.** Cấu trúc là **trang chính (hub) → trang con → trang chi tiết**, không có thanh tab dưới. Trang chính liệt kê các mục bằng danh sách dòng có mũi tên `›`, kèm phần "Hôm nay" và vài lối tắt. Màn con dùng BackButton; không tự vẽ nút Quay lại/Đóng khi chạy trong Telegram (bỏ khỏi mã, không chỉ ẩn). BackButton luôn ẩn ở trang chính. MainButton cho đúng **một** hành động chính của trang chi tiết/form (động từ + đối tượng); trang danh sách và trang chính không dùng MainButton, hành động thêm đặt trong nội dung. SecondaryButton và SettingsButton phải qua `isVersionAtLeast` và có nút thay trong nội dung khi thiếu. Không có thanh đáy tự vẽ nào (kể cả nút nổi), để không bao giờ chồng với MainButton. Mọi hành động thường dùng phải đạt được trong ≤ 2 chạm từ trang chính; hành động mới thêm vào phải ghi độ sâu vào bản đồ trang trong `docs/design/`.

**Thêm vào B (mặc định):**

> 16. **Mỗi trang có đường dẫn URL** (`/v2/...`) và, nếu mở trực tiếp được, một mã `startapp` ngắn chỉ gồm chữ thường, số, gạch dưới. Router không đọc `window.Telegram`/`location` ngoài lớp bọc nền tảng. `start_param` chỉ để chọn màn mở; quyền kiểm ở máy chủ.

**Thêm vào C (chưa có nguồn):** giới hạn độ dài của `startapp` đã có; thêm "cử chỉ vuốt cạnh quay lại và hành vi BackButton trên ba nền tảng"; "Telegram có cấp initData mới khi mở lại hay không".

**Thêm vào Cổng kiểm:** "Với mỗi màn mới, cập nhật bản đồ trang; đếm số chạm từ trang chính tới mọi hành động thường dùng, không có hành động nào > 2." và "Không còn phần tử `nav`/tab dưới tự vẽ trong tệp giao diện."

**Cần sửa cho khớp trong `docs/research/tma-design-2026-10-17.md`** (tài liệu của phiên C, không thuộc tuyến của tôi): mục 0 ý 4 ("tab dưới tự vẽ chỉ cho 4 mục cấp một"), mục 1.3 (quy ước BackButton ẩn ở "màn gốc của từng tab"), mục 2.1 (toàn bộ), mục 2.5 hàng "FAB + tab dưới" và "Tab dưới 4 mục". Các chỗ này mâu thuẫn với điều hướng mới. Phần FAB ở mục 2.1 ("ở màn danh sách chọn FAB") cũng không còn: tôi thay bằng nút "Thêm căn" trong nội dung, vì không còn tab dưới để FAB nổi trên đó, và để tránh một thanh đáy nữa [ý kiến].

---

## 10. Việc dựng code tiếp theo, kèm cổng kiểm

Thứ tự theo phụ thuộc. Đã có gate chung của `CLAUDE.md` (không hex, không `window.Telegram`/`fetch` ngoài lớp bọc, ảnh 390px, thử máy thật) áp cho mọi việc.

| # | Việc | Cổng kiểm |
|---|---|---|
| W1 | Máy chủ: trả lại trang vào cho `/v2/*` (fallback), thêm MIME `.woff2`/`.webp` | `curl` `/v2/listings/abc` trả 200 HTML; phông trả `font/woff2`; `/api/...` không bị ảnh hưởng |
| W2 | Lớp bọc nền tảng `platform.js`: back/main/secondary/settings, haptic, đều qua `isVersionAtLeast` với đường lùi | `grep` `window.Telegram` chỉ còn trong `platform.js`; mở trong Chrome thường vẫn thấy nút thay thế |
| W3 | Router theo đường dẫn + đồng bộ BackButton (ngăn xếp) | Từ chi tiết bấm Back về đúng danh sách, giữ bộ lọc và vị trí cuộn; ở trang chính BackButton ẩn; mở `/v2/listings/<id>` trực tiếp thì Back về hub |
| W4 | `GET /api/today` (lịch hôm nay gồm cả buổi đã qua giờ; khách cần theo dõi; số căn quá 7 ngày) | Số khớp từng API riêng trên cùng dữ liệu; buổi 10:00 vẫn hiện lúc 10:30; ngày tính theo giờ Việt Nam (test với giờ máy khác múi) |
| W5 | Trang chính theo `01-hub.html` | Ảnh 390px khớp mockup; có đủ 4 trạng thái cho từng khối; không có thanh đáy; tab không còn trong mã |
| W6 | Chuyển `listings.html` hiện có sang vai "Căn hộ": bỏ header Quay lại/Đóng tự vẽ, bỏ tab, bỏ nút nổi, thêm nút "Thêm căn" trong nội dung | Gate hex; không còn `design-nav-btn`; thử máy thật (an toàn vùng) |
| W7 | Viết lại trang khách/lịch xem/hoa hồng/chia sẻ/xbroker/hồ sơ/cài đặt/nâng cấp theo `tokens.css` + `api.js` (lấy chức năng từ nhánh Tana, không chép mã) | Không còn `init_data`/`tg_user_id` trên URL; không Tailwind CDN; từng trang qua gate hex |
| W8 | Bốn trạng thái cho mọi danh sách | Giả lập: tắt mạng, trả 401, trả danh sách rỗng, trì hoãn phản hồi; ảnh 4 trạng thái cạnh `UI/Main.dc.html` |
| W9 | Lối tắt chéo (mục 6) | Mỗi lối tắt điền sẵn đúng đối tượng; đếm chạm khớp bảng 3.3 |
| W10 | Nhận `startapp`, mở màn tương ứng | Mở bằng link `t.me/<bot>?startapp=l_<id>` trên máy thật; id không thuộc môi giới thì máy chủ từ chối (404/403), không lộ dữ liệu |
| W11 | API còn thiếu: tạo căn, tham số ngày cho viewings, `updated_at` trong listing, `follow_up_at` cho khách | Mỗi API có test và kiểm quyền sở hữu |
| W12 | Đo sau 2 tuần (mục 8.3): sự kiện chuyển mục, thời gian mở trang chính | Có số trước khi quyết định thêm tab hay giữ hub |

Ưu tiên thấp (không chặn): bản `Thêm căn` qua form web (cần W11); `Công cụ`, `Hướng dẫn` (chưa có API, nội dung tĩnh).

---

## 11. Tệp kèm theo (`docs/design/nav-mockups/`)

- `01-hub.html`, `02-listings.html`, `03-listing-detail.html`, `04-list-states.html`, `nav.css` (không có mã hex; mọi giá trị qua biến của `webapp/static/v2/tokens.css`).
- Ảnh 390px (nhân đôi mật độ): `01-hub.png`, `02-listings.png`, `03-listing-detail.png`, `04-state-1..4.png`; `04-list-states.png` là ảnh ghép bốn trạng thái.
- Khung sọc xám có nhãn "Telegram vẽ" = phần Telegram vẽ (header, nút Main/Secondary). Mọi thứ còn lại là phần ta vẽ.
- Giới hạn của mockup: chỉ có chủ đề tối (tokens chưa có theme sáng, đã nêu ở tài liệu nghiên cứu 3.2); ảnh căn là khung giả; số liệu và tên là mẫu.

---

## 12. Vi phạm luật ≤ 2 chạm (17/10/2026)

Luật: mọi hành động thường dùng cách trang chính tối đa 2 chạm (mục 3.3). Đếm theo route thật trong `webapp/static/v2/pages-more.js` [đã xác minh]:

| Hành động | Đường đi hiện tại | Chạm |
|---|---|---|
| Căn hợp với khách | Khách → chi tiết khách → MainButton "Căn hợp với khách" → `/v2/clients/<id>/matches` | 3 |
| Bài đăng của căn | Căn hộ → chi tiết căn → ô Bài đăng → `/v2/listings/<id>/post` | 3 |

Đề xuất sửa, **chưa làm, chờ chủ dự án quyết**:
- Căn hợp với khách: thêm dòng "Căn hợp" trên thẻ khách ở danh sách khách (2 chạm).
- Bài đăng: thêm nút Bài đăng trên thẻ căn ở danh sách căn (2 chạm).

Cổng kiểm khi sửa: đếm lại bảng này, rồi cập nhật mục 3.3 và mục 5.

Đã quyết (chủ dự án, 18/10/2026; làm ở U1c): hai hành động của màn Bài đăng sẵn (hàng 38 sao chép bài, hàng 39 mở bài đăng của căn) về 2 chạm nhờ dòng "Bài đăng sẵn" đặt trên trang chính, cụm 2, ngay trên dòng Công cụ. Dòng Công cụ vẫn dẫn tới Mẫu tin nhắn và Bài đăng sẵn.

Ngoại lệ thêm 18/10/2026 (Mẫu tin nhắn, `templates-marketing-2026-10-18.md` mục 9): mẫu đã điền cho một khách (3 chạm, chủ dự án chấp nhận ở Q7), mở chi tiết mẫu (3), thêm mẫu riêng (3), xoá mẫu riêng (4, kèm hộp xác nhận). Hai việc đầu tiên dùng thường xuyên nhất, sao chép mẫu (2 chạm) và xem các mẫu (2 chạm), vẫn trong luật.

### Cập nhật lượt `miniapp` — S11 (26/10/2026)

Nửa **Bài đăng sẵn** trong hàng hai lối tắt trên trang Quản lý căn dẫn thẳng tới `/v2/tools/marketing`; nửa còn lại dẫn tới **Trang đã chia sẻ**. Thẻ bài đăng mở `/v2/listings/<id>/post`. Từ chi tiết căn, hành động **Bài đăng** vẫn là một chạm vào màn bài đăng. Không còn đường vòng `/v2/tools/templates` cho lối tắt này.
# Renter request editor

`/v2/request/<id>` opens directly from the sale bot. The short `startapp` code is
`r_<12hex>` and maps to `/request/rr:<12hex>`. From `/my`, the renter reaches the
editor in two taps; from the just-saved message, in one tap.

## Renter offers

`/v2/offers/<id>` opens proposal comparison from the renter bot. The direct
`startapp` code is `o_<12hex>` and maps to `/offers/rr:<12hex>`. A home opens at
`/v2/offers/<id>/home/<key>` and uses the platform BackButton to return.

## Renter contact log

`/v2/contacts/<id>` is the read-only per-request list of brokers who received the
renter's contact. The direct `startapp` code is `ct_<12hex>` and maps to
`/contacts/rr:<12hex>`. It has no bottom action and uses the platform BackButton.
The renter reaches it in one tap from `/my` after sending hours, or one tap from
the small link on `/v2/schedule/<id>` after sending hours; all other supported
paths take at most two taps.

Recording contact intent takes 3 taps: select a broker, use the bottom action,
then confirm the named brokers in a sheet. This is an intentional exception to
the two-tap rule because the final confirmation prevents an accidental contact
intent and no data is written before it.

## Renter viewing debrief

`/v2/debrief/<id>` opens the per-home feedback flow after a booked viewing is due.
The direct `startapp` code is `db_<12hex>` and maps to `/debrief/rr:<12hex>`.
The renter reaches it in one tap from `/my`, the ask, or the reminder. The ask has
no bottom action; optional details have one; the completed summary has exactly
the primary “more homes” action followed by the secondary close action.

RENTERUI6 (10/11/2026, mock B): the ask step is a card inset 16 px (count chip, photo, price strip, the four
verdicts as icon tiles, answerable on the first screen); optional details group the tags into good and bad points.
After the S9b branch is on main, "could close" leads to up to three one-tap steps on the same route (T1 progress,
T2 move-in, T3 stop looking), drawn from `home.followup.step`; the bottom button stays "next home" / "done".

### Renter deal check (DEAL30, RENTERUI6)

`/v2/deal/<request>/<home>` is the one-tap neutral question after the broker reports a closing. The direct `startapp`
code is `dc_<12hex>_<12hex>` (request tail, home code). Back button, no bottom action; states loading, ready, done,
error, session (401), empty (404). No hub row; the bot deal_check message gets a web button in a later step (that file is being edited on branch s9b).

### Step 4b (RENTERUI6)

The hub "Today" viewing row and the S8 "View schedule" buttons (evening, 30 minutes before, booked notice) open
`/v2/booked/<request>` (1 tap from the hub). `/schedule/<request>` stays reachable from the "Book viewings" row.

## Renter kept list (S12, 05/11/2026)

`/v2/kept/<id>` shows, after a request has closed or expired, the homes the renter
ticked minus those she marked "not liked"; homes no longer for rent are marked
rented. The direct `startapp` code is `kp_<12hex>` and maps to `/kept/rr:<12hex>`.
It uses the platform BackButton. While the renter has not answered, the bottom bar
has the primary "keep" action followed by the secondary "don't keep" action; after
an answer it has none. The
same answer takes one tap on the bot question sent when the request ends; `/my`
shows a kept list read-only for 30 days after the end, with no buttons.

## 10. Renter hub (2C, 06/11/2026)

```text
/v2/me
├─ /offers/<request> ── /offers/<request>/home/<home>
├─ /schedule/<request> ── /schedule/<request>/<home>
├─ /booked/<request>
├─ /request/<request>
├─ /kho/<request>
└─ /me/privacy
   ├─ /contacts/<request>
   ├─ /kept/<request>
   ├─ /history/<request>
   └─ /me/language
```

Mã `startapp`: `me` mở `/v2/me`, `mp` mở `/v2/me/privacy`. Trang khách mở thẳng từ tin bot dùng BackButton về
`/v2/me`; từ hub vào trang con thì Back trở lại lịch sử. Số chạm từ hub: xem đề xuất 1; đặt lịch 2; hủy lịch 1;
ai giữ số 2; căn đã giữ 2; lịch sử 2; sửa yêu cầu 1; kho 1; đổi ngôn ngữ 2 (Riêng tư → dòng Ngôn ngữ, chưa có mã `startapp`). Không hành động thường dùng nào vượt quá hai chạm.

Chọn yêu cầu (ME-MULTI, 07/11/2026): khách có từ 2 yêu cầu thuê đang mở thì đầu `/v2/me` có một dòng chọn yêu cầu (thay dòng tóm tắt), mặc định là yêu cầu mới nhất; chọn yêu cầu khác thì cả trang đổi theo. Đây là thao tác trong màn trang chính, 0 chạm điều hướng, nên số chạm ở trên giữ nguyên (tính theo yêu cầu đang hiện). Lựa chọn nhớ trên máy (tuỳ chọn giao diện); `/v2/me?request=<rid>` cũng được, id không phải của khách thì hiện hub mặc định. Có 1 yêu cầu mở hoặc chỉ yêu cầu đã đóng thì không có dòng chọn.

## 13. Cần xem (CANXEM, 08/11/2026)

```text
/v2 (trang chính, dòng Hôm nay "N tin chờ bạn xem")
└─ /v2/canxem
   └─ /v2/canxem/<loại>/<id>   (loại: hold | photohold | stray | dup | draft)
```

Mã `startapp`: `cx` mở `/v2/canxem`. Số chạm từ trang chính tới màn bắt đầu hành động: danh sách 1 (dòng Hôm nay),
chi tiết một mục 2 (dòng Hôm nay, dòng mục). Hành động (Hủy, Ghép thành căn, Cập nhật căn cũ, Tạo tin mới, Xoá nháp)
nằm ở nút đáy của màn chi tiết, không tính vào số chạm điều hướng. Danh sách không có nút đáy. Dòng Hôm nay "Cần xem"
chiếm một trong ba chỗ khi có mục đang giữ (các dòng nhắc căn cũ và thiếu thông tin vẫn giữ chỗ riêng).
# RENTERUI5 renter privacy/profile

- `/v2/me` → `/v2/me/privacy` → `/v2/me/profile` (startapp `mpf`).
- `/v2/me/privacy` links to `/v2/contacts/<request>` and `/v2/history/<request>`; kept homes are shown in place.
- `/v2/contacts/<request>` links to `/v2/booked/<request>` while the request remains open.

## XBROKER2 lượt 2B (17/11/2026): bản đồ trang và đếm chạm

Màn mới: **Yêu cầu đang tìm** (`/v2/xbroker`, đã có, vẽ lại) và **Đề xuất căn** (`/v2/xbroker/<id>`, thêm bước "Căn còn trống không?").
Lối vào: máy chủ thêm dòng `kind=xbroker` "N yêu cầu đang tìm căn" vào Hôm nay (`db.today.today_items`) khi có yêu cầu của môi giới khác hợp kho mình mà mình chưa gửi. Dòng này đứng cuối, chiếm một trong 3 chỗ của Hôm nay (nhường chỗ cho dòng xem/tin cũ khi đủ 3), nên không thêm dòng thứ sáu vào "Quản lý". Khi không có yêu cầu hợp thì dòng ẩn; vẫn vào được qua Hồ sơ.

Đếm chạm (từ trang chính tới màn bắt đầu hành động; thao tác trong màn không tính, theo CLAUDE.md):

| Hành động XBROKER2 | Đường đi | Chạm |
|---|---|---|
| Xem danh sách Yêu cầu đang tìm | Hôm nay, dòng "N yêu cầu đang tìm căn" | 1 |
| Gửi căn cho một yêu cầu | dòng hub, rồi dòng yêu cầu (màn Đề xuất căn có nút đáy "Gửi n căn đề xuất") | 2 |
| Gửi căn, từ tin bot "Có yêu cầu mới" | nút mở `/xbroker/<id>` | 0 |
| Đăng tìm liên môi giới cho một khách | Khách cần căn (hub), dòng khách mở Căn hợp, nút "Đăng tìm liên môi giới" ở màn rỗng | 1 |
| Xem yêu cầu mình đã đăng ("Đang tìm") | dòng khách ở hub, Căn hợp | 1 |
| Rút/sửa căn đã gửi | hub, dòng yêu cầu (mục "Đã đề xuất") | 2 |
| Xác nhận "Căn còn trống" mỗi lần gửi | trong màn Đề xuất căn (bước của nút đáy, không tính chạm) | 2 (cùng hàng "Gửi căn") |

Không hành động nào > 2. Các hàng 13, 15, 16, 19, 27, 30 của bảng trên giữ nguyên (ngoại lệ 3 chạm đã duyệt, không đổi trong lượt này).
Nút đáy: đúng một hành động chính mỗi bước ("Gửi n căn đề xuất", rồi "Gửi đề xuất" sau khi đã trả lời hết các căn). Bốn trạng thái của hai màn: tải, rỗng, lỗi mạng, hết phiên 401 (ảnh `.coord/xbroker2/shots2/`).

## XBROKER2 lượt 2C (18/11/2026): bản đồ trang và đếm chạm

Màn mới: **Đề xuất nhận được** (`/v2/xbroker/board/<id>`, `x_board_<id>`), của người đăng yêu cầu: chọn (Shortlist / Bỏ qua) nhiều căn, so sánh, xác nhận, rồi thấy liên hệ môi giới + số nhà.
Máy chủ: `GET /api/xbroker/<id>/board`, `POST .../shortlist|skip|confirm|close` (một hàm `db.xbroker_confirm`, bot = web). Chỉ người đăng mở được (người khác 404).
Lối vào: dòng khách ở "Khách cần căn" mở Căn hợp, ở đó thẻ "Đang tìm liên môi giới · Xem đề xuất" (cũng trên chi tiết khách); tin bot "Có môi giới phản hồi" có nút "Xem đề xuất" mở thẳng trang.
Nút đáy theo bước, mỗi bước một hành động chính: danh sách có >= 2 căn đã chọn "So sánh n căn đã chọn" (nút phụ "Xác nhận n căn"); có đúng 1 căn "Xác nhận 1 căn"; màn so sánh "Xác nhận n căn" + "Quay lại". Hỏi lại bằng `showConfirm` trước khi xác nhận. Yêu cầu đã đóng / hết 7 ngày: không có nút đáy (chỉ xem). "Đóng yêu cầu" là nút trong nội dung (hỏi lại).
Bốn trạng thái: tải (khung xương), rỗng ("Chưa ai đề xuất"), lỗi mạng, hết phiên 401; thêm: căn Đã thuê (mờ, nhãn, không chọn được), yêu cầu đóng / hết hạn (chỉ đọc).

| Hành động XBROKER2 (2C) | Đường đi | Chạm |
|---|---|---|
| Xem đề xuất đã nhận | dòng khách ở hub, rồi thẻ "Xem đề xuất" ở Căn hợp | 2 |
| Xem đề xuất, từ tin bot "Có môi giới phản hồi" | nút mở `/xbroker/board/<id>` | 0 |
| Shortlist, so sánh, xác nhận, đóng yêu cầu | thao tác trong màn Đề xuất nhận được (không tính thêm) | 2 (cùng hàng "Xem đề xuất") |
| Gọi môi giới đã xác nhận | màn Đề xuất nhận được, nút Gọi trên dòng liên hệ | 2 |

Không hành động nào > 2. Từ Quản lý khách > khách > chi tiết khách cũng có thẻ này (3 chạm), nhưng đường ngắn hơn ở trên vẫn là đường chính.

## DUPUPDATE2 L4 (19/11/2026): màn "Cập nhật căn cũ" (chọn từng trường)

Mẫu Khanh duyệt 19/11: `handoff-2026-11-17/dupupdate2-L4-mock/` (4 khung 390px). Một màn, hai lối vào, cùng dữ liệu `dup_update_preview` với tin bot.

```text
/v2/dupupdate/<token>[/<mã căn cũ>]   câu hỏi trùng bot đang giữ (startapp du_<token>, token 12 ký tự hex)
/v2/dupupdate/form                    lối của form Thêm căn (không mở trực tiếp, dữ liệu giao qua bộ nhớ)
```

- Nội dung: thẻ căn cũ; nhóm "Khác nhau · k/n được chọn" (ô chọn từng trường, mặc định chọn hết, link Bỏ chọn hết / Chọn hết; trường bỏ chọn hiện giá trị cũ đậm + "giữ giá cũ"); nhóm "Sẽ tự thêm · k/n được chọn" (L4b 19/11: mỗi trường cũ trống một ô chọn, khối ảnh mới một ô chọn, mặc định chọn hết, link Bỏ chọn hết / Chọn hết; ô trống bỏ chọn ghi "để trống" và vẫn trống); dòng "+N ảnh mới · M ảnh trùng đã bỏ".
- Nút đáy: chính "Cập nhật N trường" (N = số trường đang chọn); không có trường khác nhau thì "Thêm N ảnh" (hoặc "Điền N ô trống" khi không có ảnh); bỏ chọn hết mà còn ảnh/ô trống thì "Chỉ thêm ảnh và ô trống"; không chọn gì thì nút chính tắt (L4b: nhãn đếm theo ô đang chọn: chỉ ảnh "Thêm N ảnh", chỉ ô trống "Điền N ô trống", cả hai khi có trường khác nhau "Chỉ thêm ảnh và ô trống", một dòng ở 390px). Nút phụ "Vẫn tạo căn mới". Gửi `accept_fields` = các trường khác nhau đang chọn, `accept_fill` = các ô trống đang chọn, `add_photos` = ô ảnh.
- Lối vào và số chạm (từ trang chính tới màn bắt đầu hành động):

| Lối vào | Đường đi | Chạm |
|---|---|---|
| Cần xem | dòng Hôm nay, dòng mục trùng, link "Chọn trường để cập nhật ›" | 3 (mục trùng đã đếm 2 chạm ở mục 13; link là bước thêm trong màn đó) |
| Tin bot "Tin trùng" (câu hỏi trong chat và tin báo sau lưu) | nút "🧩 Chọn trường…" (L4b 19/11, nút cuối, mở mini app `/v2/dupupdate/<token>`; chỉ khi căn cũ là tin đã lưu) | 0 |
| Form Thêm căn bị 409 trùng | nút "Cập nhật căn cũ" trong thẻ cảnh báo của form | 0 (tính từ form, không từ trang chính) |

Hành động Cập nhật / Vẫn tạo căn mới nằm ở nút đáy của màn, không tính chạm điều hướng. Màn có đủ bốn trạng thái: đang tải (khung xương), rỗng (mở lại form không còn dữ liệu giao), lỗi mạng (nút Thử lại), hết phiên 401 (khi tải: thẻ "Phiên đã hết hạn"; khi lưu: báo nhẹ, giữ nguyên ô đã chọn). Cần xem 3 chạm vì thêm link: đường 2 chạm tới mục trùng vẫn có và nút "Cập nhật căn cũ" (cập nhật tất cả) vẫn ở màn đó.
