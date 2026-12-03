# Trang kho riêng của môi giới `/m/<tên>`: mẫu vòng 2 + bảng gói đề xuất (03/12/2026)

Chỉ là mẫu HTML tĩnh và tài liệu. Chưa có code sản phẩm, chưa có test.
Nối với đặc tả lượt 4: `docs/spec/s-page-fallback-flow-2026-12-03.md` (nhánh `worktree-agent-af55ed8bd73c5339c`).

Vòng 2 làm theo quyết định của Khanh ngày 03/12:
- Tuỳ biến mức B, cộng thêm: kiểu danh sách, thẻ xem trước khi dán link, nhóm căn, bản đồ, huy hiệu tin cậy.
- Bỏ ô đánh giá sao.
- Có đường dẫn cố định `/m/<tên>`.
- Ẩn căn cho mọi gói.
- Chia gói chưa chốt.

**Toàn bộ câu chữ trên mẫu: CHỜ DUYỆT.** Tên môi giới, số điện thoại và các con số trên mẫu (18 căn, 12 căn đã cho thuê) đều bịa để dựng mẫu.

## 1. Các màn

Khổ 390×844, chụp bằng Chromium headless. Mỗi màn có 2 ảnh: `NN-....png` là khung đầu, `NN-...-full.png` là cả trang.

| Số | Tệp | Nội dung |
|---|---|---|
| 01 | `01-kho-mac-dinh` | Kho mặc định, môi giới chưa tuỳ biến gì (bộ màu `cl`, kiểu dòng). Gồm: đầu trang, thẻ môi giới (chữ cái đầu, số, Telegram/Zalo/WhatsApp, nút gọi), huy hiệu tin cậy, tab Danh sách/Bản đồ, lọc khu/giá/loại, sắp xếp, danh sách căn, nút «Chưa ưng căn nào?». |
| 03 | `03-tuy-bien-B` (+ `-toi`) | Phương án B đủ mục, bộ màu Olive `clo`. Gồm: ảnh bìa, ảnh đại diện (chữ M), giới thiệu, huy hiệu, nút liên hệ theo thứ tự môi giới đặt, 3 nhóm căn «Căn nổi bật», «Gần biển», «Dưới 10 tr», sắp xếp mặc định «Mới đăng trước». |
| 03b | `03b-kieu-day` | Trang 03 ở kiểu «dày» (`dense`). |
| 03c | `03c-kieu-luoi` | Trang 03 ở kiểu «lưới» 2 cột (`luoi`). |
| 03d | `03d-kieu-anh-lon` | Trang 03 ở kiểu «ảnh lớn» (`anh`). |
| 05 | `05-free-chua-ung` | Giữ từ vòng 1: môi giới free, khách bấm «Chưa ưng căn nào?», thấy 3 căn tương tự rồi tới bước nhập nhu cầu. Chụp lại với CSS mới. |
| 06 | `06-caidat-trang-kho` | Mini app v3, Cài đặt › Trang kho của tôi. Có ô xem trước (link `/m/minh-anh`, nút «Xem như khách» và «Chia sẻ link») và 6 nhóm: Hồ sơ · Giao diện (4 bộ màu, 4 kiểu danh sách) · Căn trên trang (nổi bật, nhóm, sắp xếp, ẩn) · Nút liên hệ (kéo đổi thứ tự) · Khi dán link (ảnh, dòng mô tả) · Huy hiệu (chỉ xem). |
| 07 | `07-ban-do` | Tab Bản đồ: mỗi khu là một vòng kèm số căn, không có điểm căn, không ghi số nhà; dưới bản đồ là danh sách khu. |
| 08 | `08-the-link` | Mô phỏng thẻ link khi dán `/m/minh-anh` vào tin nhắn (kiểu Zalo) và bài đăng (kiểu Facebook). Thẻ gồm ảnh, tiêu đề, dòng mô tả, tên miền. |

**Sửa so với vòng 1:**
- Bỏ màn 02 và 04.
- Khách không còn thấy nhãn «Ghim». Căn ghim hiện thành nhóm «Căn nổi bật».
- Ảnh đại diện dùng chữ cái đầu, không dùng ảnh phòng.
- Bỏ bản tối của 01 (vòng này chỉ yêu cầu bản tối cho 03).

**Đếm chạm (từ trang chính mini app):**
- Trang chính → Cài đặt → Trang kho của tôi: 2 chạm.
- Từ màn đó mọi mục sửa ngay tại chỗ (giới thiệu, bộ màu, kiểu danh sách, thứ tự nút) hoặc mở một màn chọn (căn nổi bật, nhóm, căn ẩn, ảnh). Theo luật P1 05/11, chạm trong chính màn không đếm.

**Cách dựng và đã kiểm:**
- Dựng lại: `build.py` rồi `shoot.py`.
- Màu và chữ lấy từ chính các tệp trang /s/ đang nạp (`webapp/share.py:1598-1600`) và chuỗi `PAGE_CSS` (`webapp/share.py:1531`). Phần thêm nằm ở `kho.css` và `app.css`, chỉ dùng `var()`, 0 mã hex.
- Khi chụp: 10/10 ảnh có `scrollWidth` = 390, 0 lỗi 404, nạp đủ 3 phông.

**Chưa ai kiểm:**
- Màn 06 dựa theo `ui/mock-v3-all-2026-11-19/shared.css`, vì mẫu duyệt `ui/mock-v3-broker-2026-11-23/` không có trong repo.
- Ảnh nền bản đồ ở 07 mượn ảnh mẫu cũ `map-light.png`. Vòng xanh lớn và dòng «(mock)» là của ảnh đó, không thuộc thiết kế.
- Kiểu dày/lưới/ảnh lớn ở 03b–03d mô phỏng bằng CSS riêng theo `webapp/static/v3/v3.css:156-171, 250-313`. Đây không phải mã thật của Quản lý căn.
- Trang /s/ hiện khoá cứng bộ màu `cl` (`webapp/share.py:1593`). Độ tương phản 4 bộ màu chưa đo trên các cặp màu riêng của /s/.

## 2. Đo nguồn dữ liệu cho từng mục (đọc code + DB Windows chỉ đọc, 03/12)

| Mục | Có sẵn? | Tệp:dòng / ghi chú |
|---|---|---|
| Giới thiệu | **Có**: `brokers.bio`, tối đa 300 ký tự | `db/brokers.py:442` (`BIO_MAX_CHARS`), `:470-473`. DB Windows: 0/5 MG có nội dung. |
| Khu làm việc | **Có**: `brokers.work_areas`, tối đa 10 khu | `db/brokers.py:441`, `:446-463`. Có thể dùng để tự nhóm căn theo khu. DB Windows: 0/5 MG có. |
| Ảnh đại diện, ảnh bìa, bộ màu trang, kiểu danh sách trang, căn nổi bật, căn ẩn, nhóm căn, sắp xếp, thứ tự nút, ảnh và dòng mô tả khi dán link, tên trang `/m/` | **Chưa có** | Không có cột nào trong `brokers` (đã liệt kê cột DB). Cần một bảng hồ sơ trang kho mới. |
| Kênh liên hệ hiện có | Có: `brokers.contact_channels` | Đây là kênh môi giới bật (CONTACTSET). Thứ tự hiện đang cố định Telegram, Zalo, WhatsApp (`webapp/share.py:727`). |
| Huy hiệu «Số điện thoại đã xác minh» | **Chưa có cho môi giới** | `phone_verified` chỉ có ở yêu cầu của khách (`db/renter.py:331`). Đề xuất: môi giới bấm nút chia sẻ số qua Telegram (`request_contact`). Máy chủ nhận thẻ liên hệ, kiểm `contact.user_id` trùng người gửi, và số trùng `brokers.phone` thì ghi thời điểm xác minh. Hiện chưa có đoạn code nào dùng `request_contact` (chỉ có trong tệp thử `.coord/`). |
| Huy hiệu «X căn đã cho thuê qua TrueNest» | **Có nguồn**: `deals.source = 'truenest'` | Cột `source` có ở `db/core.py:1092-1102`, gán ở `db/deal_source.py:106`. Chỉ deal tính nguồn TrueNest mới gắn với khách đã mở số qua Ember. Deal do môi giới tự ghi thì môi giới tự khai được, nên không đếm. DB Windows: bảng `deals` có 0 dòng. Đề xuất: ẩn huy hiệu khi bằng 0. |
| Đánh giá sao | Có bảng `renter_broker_review` (sao 1–5) | `db/renter.py:211-223`. Khanh đã bỏ ô này; nếu sau này muốn dùng thì đã có nguồn. |
| Bản đồ theo khu | Có hàm ký URL Google Static | `geo/map_google.py:65-106`: một tâm, một vòng, khổ 640×320 scale 2, URL ≤ 8.192 ký tự, đếm lượt ký (`:108`). Bản đồ nhiều khu cần thêm đường vẽ nhiều vòng trong cùng URL (giới hạn độ dài) hoặc vẽ vòng bằng HTML trên ảnh. Tâm khu lấy từ toạ độ cấp phường/khu, không lấy toạ độ căn. Chi phí theo lượt tải chưa đo. |
| Thẻ xem trước khi dán link | Có `_og_meta` cho /s/ | `webapp/share.py:1572`: `og:title`, `og:description`, `og:image`. Ảnh chỉ nhận đường dẫn `/media/…` qua https. Trang `/m/` dùng lại hàm này, thay chữ và ảnh bằng lựa chọn của môi giới. |
| Kiểu danh sách | Có ở Quản lý căn v3 | `webapp/static/v3/v3.css:156-171, 250-313`, `pages-listings.js:143`. Trang khách /s/ chưa có. |
| Số căn mỗi môi giới | DB Windows: môi giới A có 20 căn `submitted`, môi giới B có 300 | Đây là dữ liệu thử, không dùng để chọn ngưỡng N ở phương án P3. |

## 3. Luật tên trang `/m/<tên>` (đề xuất, CHỜ DUYỆT)

- **Ký tự:** chữ thường a–z, số, gạch ngang `-`; dài 3–30; bắt đầu bằng chữ; không có hai gạch liền nhau.
  - Mã `startapp` chỉ nhận chữ thường, số, gạch dưới (CLAUDE.md B.16). Khi cần mở mini app thì đổi `-` thành `_`.
- **Gợi ý tự động:** lấy từ tên môi giới, bỏ dấu tiếng Việt (Minh Anh → `minh-anh`). Tên đã có người dùng thì thêm số (`minh-anh-2`).
- **Trùng:** so không phân biệt hoa thường; ai lấy trước thì được.
  - Danh sách tên cấm: `admin`, `api`, `kho`, `s`, `m`, `v2`, `v3`, `help`, `truenest`, `staging`, `static`, `media`, `pay`…
  - Admin thu hồi được tên mạo danh.
- **Đổi tên:** tối đa một lần mỗi 30 ngày.
  - Tên cũ chuyển hướng 301 sang tên mới trong 90 ngày, để link đã dán lên Zalo/Facebook vẫn mở được.
  - Trong 90 ngày đó không ai khác lấy được tên cũ.
- **Chống dò:**
  - Tên không tồn tại, môi giới tạm ẩn trang, hay môi giới hết hoạt động đều trả cùng một trang 404.
  - Không có trang liệt kê mọi tên.
  - Giới hạn tần suất giống `/api/kho` (`webapp/kho_public.py:168`).
  - Trang chỉ hiện thông tin công khai như thẻ /s/.
- **Câu cần Khanh chọn:** có cho Google tìm thấy trang `/m/` không. Nếu không thì thêm `noindex`.

## 4. Gói hiện tại (đọc code)

- Hai gói: `free` / `premium` (`db/brokers.py:181-182`).
- Premium 149.000 ₫/tháng (`db/brokers.py:187`, `db/settings.py:92-94`).
- Dùng thử cá nhân 14 ngày, một lần (`db/settings.py:95-97`).
- Chế độ dùng thử chung: bật thì mọi môi giới dùng như Premium (`db/settings.py:89-91`).
- Tính năng chưa có trong bảng thì mặc định cần premium (`db/gate.py:346`).
- Đăng tin: free 10 tin/giờ, premium 30 tin/giờ (`db/settings.py:108-113`).
- Premium hiện có 5 tính năng: `natural_query`, `match_notice`, `fb_multilang`, `templates`, `broadcast`.
- Free hiện có 6 tính năng: `auto_match`, `viewings`, `commission`, `refresh`, `send2client`, `followup`.
- Nguồn bảng tính năng: `db/gate.py:40-52`; tên hiển thị: `db/gate.py:54-66`.
- DB Windows: 5/5 môi giới free, 0 người dùng thử, chế độ thử chung tắt.

**Vì sao ở P1 không khách nào thấy kho:** P1 khoá kho sau gói premium, mà DB Windows hiện 0/5 môi giới premium. Cho tới khi có người trả tiền hoặc bật chế độ dùng thử chung, không trang nào hiện kho. Vì vậy cũng không đo được kho có giúp khách chốt căn hay không.

## 5. Ba phương án, cập nhật cho các mục mới

Cả ba phương án đều giống nhau ở 4 điểm:
- Có `/m/<tên>`.
- Ẩn căn cho mọi gói.
- Huy hiệu tin cậy cho mọi gói, vì là dữ liệu thật và làm khách tin cả hệ thống.
- 3 căn tương tự + nút «Chưa ưng căn nào?» cho mọi gói.

| Mục | P1 kho premium | P2 kho cho mọi gói, làm đẹp premium | P3 kho mọi gói có trần N căn |
|---|---|---|---|
| Xem kho (trên /s/ và `/m/`) | premium | mọi gói | free tối đa N căn, premium không giới hạn |
| `/m/<tên>` của môi giới free | chỉ hồ sơ + liên hệ + nhập nhu cầu | đủ kho | kho N căn |
| Ảnh đại diện, giới thiệu, lọc, sắp xếp cho khách | premium | mọi gói | mọi gói |
| Ảnh bìa, 4 bộ màu, kiểu danh sách | premium | premium | premium |
| Căn nổi bật, nhóm căn, sắp xếp mặc định | premium | premium | premium |
| Thứ tự nút liên hệ | premium | premium | premium |
| Ảnh + dòng mô tả khi dán link | free: tự sinh; premium: tự chọn | như P1 | như P1 |
| Tab bản đồ | premium | premium (vì tốn phí Google theo lượt) | premium |
| Lợi | Đúng đặc tả đã duyệt; thêm lý do trả 149k | Có số đo ngay với 5 môi giới hiện tại; môi giới thấy giá trị trước khi trả tiền | Khách vẫn có lựa chọn; trần tạo lý do nâng gói mà khách không thấy chữ «nâng gói» |
| Hại | Lúc đầu không ai thấy kho, không có số đo | Đảo quyết định `s_stock` = premium; nút «Chưa ưng» tới muộn hơn nên có thể ít khách vào hệ thống hơn | Thêm một ngưỡng phải chỉnh; môi giới phải hiểu vì sao trang chỉ có N căn |
| Đo để quyết | Số môi giới lên premium sau khi ra | Tỉ lệ khách bấm «Chưa ưng» khi có kho so với khi chỉ có 3 căn tương tự | Phân bố số căn đang đăng mỗi môi giới trên dữ liệu thật (chưa có) |

### Bảng gói mới đầy đủ (đề xuất để Khanh sửa; mặc định chọn cột P2)

| Mã (dự kiến) | Tính năng | Free | Premium |
|---|---|---|---|
| `auto_match` | Tự động gợi ý tin cho khách | ✓ | ✓ |
| `viewings` | Lịch xem nhà | ✓ | ✓ |
| `commission` | Theo dõi hoa hồng | ✓ | ✓ |
| `refresh` | Gợi ý cập nhật tin cũ | ✓ | ✓ |
| `send2client` | Gửi tin cho khách (/s/) | ✓ | ✓ |
| `followup` | Nhắc theo dõi khách | ✓ | ✓ |
| `s_similar` | 3 căn tương tự trên /s/ | ✓ | ✓ |
| `kho_page` | Trang `/m/<tên>` + kho trên /s/ (ảnh đại diện, giới thiệu, lọc, sắp xếp cho khách) | ✓ | ✓ |
| `kho_hide` | Ẩn căn khỏi trang | ✓ | ✓ |
| `kho_badges` | Huy hiệu tin cậy (tự tính) | ✓ | ✓ |
| `kho_og_auto` | Thẻ link tự sinh khi dán | ✓ | ✓ |
| `kho_brand` | Ảnh bìa, 4 bộ màu, kiểu danh sách | — | ✓ |
| `kho_arrange` | Căn nổi bật, nhóm căn, sắp xếp mặc định, thứ tự nút liên hệ | — | ✓ |
| `kho_og_custom` | Tự chọn ảnh + dòng mô tả khi dán link | — | ✓ |
| `kho_map` | Tab bản đồ theo khu | — | ✓ |
| `natural_query` | Tìm kiếm bằng ngôn ngữ tự nhiên | — | ✓ |
| `match_notice` | Thông báo căn mới khớp khách | — | ✓ |
| `fb_multilang` | Viết bài tiếng Hàn/Trung/Nga | — | ✓ |
| `templates` | Mẫu tin nhắn | — | ✓ |
| `broadcast` | Match liên broker | — | ✓ |
| (giới hạn) | Đăng tin mỗi giờ | 10 | 30 |

Nếu chọn P1 thì `kho_page` chuyển sang premium (đổi tên thành `s_stock` như đặc tả). Nếu chọn P3 thì `kho_page` của free có trần N căn.

## 6. Thiếu số liệu
- Chưa có môi giới premium nào, chưa ai dùng thử, chưa hỏi môi giới thật.
- DB Windows là dữ liệu thử: 0 deal, 0 môi giới có giới thiệu. DB staging chưa đọc.
- Chưa đo chi phí Google Static nếu mỗi lượt mở tab bản đồ ký một URL.

## 7. Câu hỏi còn lại cho Khanh
1. Chọn P1, P2 hay P3. Bảng gói đề xuất đang theo P2.
2. Bản đồ để premium hay mọi gói? Tốn phí theo lượt tải, chưa đo.
3. Có cho Google tìm thấy trang `/m/` không (có thêm `noindex` không)?
4. Xác minh số qua nút chia sẻ số của Telegram, đúng như đề xuất?
5. Huy hiệu «căn đã cho thuê» chỉ đếm deal nguồn TrueNest (hiện 0 deal), hay đếm cả deal môi giới tự ghi (môi giới tự khai được)?
6. Duyệt câu chữ trên 9 màn và luật tên `/m/`.
