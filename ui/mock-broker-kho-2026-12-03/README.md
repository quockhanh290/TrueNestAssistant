# Trang kho riêng của môi giới `/m/<tên>`: mẫu vòng 3 + bảng gói P1 (03/12/2026)

Chỉ là mẫu HTML tĩnh và tài liệu. Chưa có code sản phẩm, chưa có test.
Nối với đặc tả lượt 4: `docs/spec/s-page-fallback-flow-2026-12-03.md` (nhánh `worktree-agent-af55ed8bd73c5339c`).

**Toàn bộ câu chữ trên mẫu: CHỜ DUYỆT.** Tên môi giới, số điện thoại và các con số (18 căn, 12 căn đã cho thuê) đều bịa để dựng mẫu.

## 0. Quyết định của Khanh (03/12, vòng 3)

- **Trang kho chỉ có ở gói premium.** Áp dụng cho cả `/m/<tên>` và phần xem kho trên /s/. Môi giới free không có trang kho.
- Mọi gói vẫn có 3 căn tương tự trên /s/ (màn 05).
- **Dòng tin cậy «Đã cho thuê»** chỉ đếm deal có nguồn TrueNest (`deals.source = 'truenest'`). Nếu là 0 thì ẩn phần số.
- **Xác minh số** bằng nút chia sẻ số của Telegram.
- **Bản đồ** nằm trong kho, tức là cũng chỉ có ở premium.
- **Google:** mặc định cho Google tìm thấy `/m/`. Cài đặt có công tắc để tắt; khi tắt thì trang có `noindex`.

## 1. Các màn

Mỗi màn ở khổ 390×844, chụp bằng Chromium headless, có 2 ảnh: `NN-....png` là khung đầu, `NN-...-full.png` là cả trang.

| Số | Tệp | Nội dung |
|---|---|---|
| 01 | `01-kho-H1-toi-gian` | **Đầu trang H1, không có ảnh bìa.** Bộ màu `cl`, kiểu Dòng. |
| 02 | `02-kho-H2-anh-bia` (+ `-toi`) | **Đầu trang H2, có ảnh bìa** cao 96px, tràn mép; ảnh đại diện đè lên mép bìa. Bộ màu Olive `clo`, có bản tối. |
| 03b | `03b-kieu-day` | Trang 01 ở kiểu Dày. |
| 03c | `03c-kieu-luoi` | Trang 01 ở kiểu Lưới 2 cột. |
| 03d | `03d-kieu-anh-lon` | Trang 01 ở kiểu Ảnh lớn. |
| 05 | `05-free-chua-ung` | **Mới.** Trang /s/ của môi giới free sau khi khách bấm «Chưa ưng căn nào?»: 3 căn tương tự, khung «Vẫn chưa ưng?» dẫn sang nhập nhu cầu trong Telegram, rồi thẻ môi giới. Không có lối vào kho. Bỏ link «Về 3 căn…» của vòng 1. |
| 06 | `06-caidat-trang-kho` | Mini app v3, Cài đặt › Trang kho của tôi (chỉ premium). Có ô xem trước và 3 nhóm. **Hồ sơ:** ảnh đại diện, ảnh bìa (bỏ trống thì không có bìa), giới thiệu, tên trang, xác minh số qua Telegram. **Hiển thị:** bộ màu, kiểu danh sách, nhóm căn, căn ẩn, công tắc «Cho Google tìm thấy trang». **Khi dán link.** |
| 07 | `07-ban-do` | Tab «Bản đồ theo khu»: mỗi khu là một vòng kèm số căn, không chấm từng căn, không ghi số nhà. Dưới bản đồ là danh sách khu. |
| 08 | `08-the-link` | Thẻ xem trước khi dán `/m/minh-anh` vào tin nhắn (kiểu Zalo) và bài đăng (kiểu Facebook). |
| ref | `ref-quan-ly-can-{chat,dense,luoi,anh}.png` | Ảnh đối chiếu: màn «2 · Danh sách căn» của mẫu duyệt `ui/mock-v3-hybrid-2026-11-16/index.html`, đủ 4 kiểu. |

Bỏ so với vòng 2: `01-kho-mac-dinh` (kiểu kho cho free) và `03-tuy-bien-B` (đổi tên thành 02, đầu trang làm lại). Bỏ cả `app.css`; màn 06 giờ dùng markup thật.

### Sửa theo nhận xét vòng 3

**1. Dòng căn đồng nhất với Quản lý căn.** Trang kho nạp thẳng CSS thật của mini app v3: `webapp/static/v3/tokens.css`, `webapp/static/v2/app2.css`, `webapp/static/v3/v3.css`. `kho.css` không có luật nào cho dòng căn, ô tìm, chip, tab hay dòng cài đặt.

| Phần | Nguồn markup (tệp:dòng) | Nguồn CSS |
|---|---|---|
| Dòng căn (`a.v3-lr`: ảnh + chấm tình trạng, 3 hàng, hàng tiện ích, giá) | `webapp/static/v3/pages-listings.js:156-161` (`rowState`), `:162-168` (`photoCell`), `:181-204` (spec, tiện ích), `:205-220` (`rowInner`), `:221-225` (`listRow`) | `v3.css:248-296` (dòng), 4 kiểu ở `:298-325` |
| Khung danh sách `div.v3-lst` | như trên | `v3.css:247` |
| Icon (giường, WC, m², máy ảnh, tiện ích…) | `webapp/static/v2/ui2.js:95-97` (`svg()`), bảng đường vẽ `:99-185`, tiện ích → icon `:717-723` | — |
| Giá «15tr», «7,5tr» | `ui2.js:44-49` (`fmtPrice`) | `.v3-lr__pr` |
| Ô tìm + nút lọc (`.v3-sb`, `.v3-search`, `.v3-sq`), chip khu (`.v3-chips`, `.v3-chip`) | màn `/listings` trong `pages-listings.js` | `v3.css:225-243` |
| Tab Danh sách / Bản đồ (`.v3-tabs`) | — | `v3.css:229-231` |
| Tiêu đề nhóm (`.tn-sec`) | `ui2.js:554` | `app2.css:270`, `v3.css:69` |
| Ảnh đại diện chữ cái đầu (`.tn-avatar`) | `ui2.js:538-543` | `app2.css:275`, `v3.css:70` |
| Khối tên (`.v3-id`) | đầu màn Hồ sơ, `pages-settings.js:810` | `v3.css:174-176` |
| Dòng cài đặt (`.tn-rows`, `.tn-row`), công tắc (`.switch`), nút chọn (`.v3-seg`) | `ui2.js:558-576`; công tắc `pages-settings.js:214`; nhóm nút chọn `v3.css:211-213` | `app2.css:251-254`, `:295-305` |
| Nút (`.tn-btn`, `.tn-btn--soft`) | — | `app2.css:280-281` |

Một chỗ khác với Quản lý căn: bỏ cột «N ngày» (tuổi tin). Cột này chỉ có ích cho môi giới, khách không cần.

So với ảnh đối chiếu `ref-…`: mẫu duyệt 16/11 vẽ dòng 3 hàng chữ, không icon. Code v3 hiện tại (sau Khanh duyệt 23/11) có thêm icon giường/WC/m² và hàng tiện ích. Mẫu kho theo **code hiện tại**, nên giống hệt Quản lý căn đang chạy.

**2. Dòng tin cậy gọn.** Bỏ 2 chip to. Thay bằng một dòng chữ nhỏ dưới tên: «✓ Đã xác minh · 12 căn đã cho thuê», cắt «…» nếu dài.
- Chưa xác minh thì bỏ vế đầu.
- 0 deal TrueNest thì bỏ vế sau.
- Không có vế nào thì ẩn cả dòng.

**3. Đầu trang.** Bố cục tham khảo đầu trang hồ sơ Telegram và trang chủ nhà Airbnb, dùng token v3:
- Ảnh đại diện, tên, dòng phụ «Môi giới · Đà Nẵng · 18 căn» và dòng tin cậy nằm trong một khối `.v3-id` thẳng hàng. Mỗi dòng một hàng, quá dài thì cắt «…», không xuống dòng.
- Giới thiệu tối đa 2 dòng.
- 3 nút liên hệ một hàng, rộng bằng nhau. Nút đầu là kênh chính, đặc màu; 2 nút sau màu nhạt.
- Ô chọn ngôn ngữ thu gọn thành nút «VI ›» ở góc.
- **H1:** không có bìa.
- **H2:** có bìa 96px. Môi giới không đặt ảnh bìa thì tự về H1.

**4. Màn 05:** xem bảng các màn ở trên.

### Đếm chạm, đã kiểm, chưa kiểm

**Đếm chạm:** Trang chính → Cài đặt → Trang kho của tôi là 2 chạm. Mọi mục còn lại sửa ngay trong màn đó.

**Đã kiểm khi chụp:**
- 10 ảnh trang + 4 ảnh đối chiếu.
- `scrollWidth` = 390 trên mọi màn; 0 lỗi 404.
- 0 mã hex trong `kho.css` và `kho-s.css`.
- `app2.css:368-372` tự thêm `margin-top` cho nút `.tn-btn` đứng ngay sau nút khác. `kho.css` phải đặt `margin:0 !important` cho hàng nút liên hệ để 3 nút thẳng hàng.

**Chưa ai kiểm:**
- Mẫu duyệt `ui/mock-v3-broker-2026-11-23/` không có trong repo, nên ảnh đối chiếu dùng mẫu 16/11.
- Ảnh bản đồ ở 07 mượn `map-light.png` cũ. Vòng xanh lớn và chữ «(mock)» là của ảnh đó, không thuộc thiết kế.
- Trang kho dùng 4 bộ màu v3. Bộ đo tương phản `ui/mock-v3-hybrid-2026-11-16/contrast.py` chưa chạy cho dòng tin cậy (màu `--b-open` trên nền `--b-bg`, chữ 12px).
- Màn 05 là trang /s/ thật nên giữ dòng căn `lrow` của /s/ (khoá bộ màu `cl`, `webapp/share.py:1593`). Muốn /s/ cũng dùng dòng v3 thì cần một việc riêng.

## 2. Nguồn dữ liệu cho từng mục (đọc code + DB Windows chỉ đọc, 03/12)

| Mục | Có sẵn? | Tệp:dòng / ghi chú |
|---|---|---|
| Giới thiệu | **Có**: `brokers.bio`, tối đa 300 ký tự | `db/brokers.py:442`, `:470-473`. DB Windows: 0/5 môi giới có nội dung. |
| Khu làm việc | **Có**: `brokers.work_areas`, tối đa 10 | `db/brokers.py:441`, `:446-463`. Dùng được để nhóm căn theo khu. |
| Ảnh đại diện, ảnh bìa, bộ màu trang, kiểu danh sách trang, nhóm căn, căn ẩn, tên `/m/`, công tắc Google, ảnh và dòng mô tả khi dán link | **Chưa có** | `brokers` không có cột nào cho các mục này. Cần một bảng hồ sơ trang kho mới. |
| Kênh liên hệ | Có: `brokers.contact_channels` | Thứ tự hiện cố định (`webapp/share.py:727`). |
| «Đã xác minh» | **Chưa có cho môi giới** | `phone_verified` hiện chỉ có ở yêu cầu của khách (`db/renter.py:331`). Theo quyết định: môi giới bấm nút chia sẻ số của Telegram (`request_contact`); máy chủ kiểm `contact.user_id` trùng người gửi và số trùng `brokers.phone`. Code sản phẩm chưa dùng `request_contact` chỗ nào. |
| «N căn đã cho thuê» | **Có nguồn**: `deals.source = 'truenest'` | Cột ở `db/core.py:1092-1102`, gán giá trị ở `db/deal_source.py:106`. DB Windows: 0 deal, nên lúc đầu phần số sẽ ẩn. |
| Bản đồ theo khu | Có hàm ký URL Google Static | `geo/map_google.py:65-106` (một vòng, 640×320 scale 2, URL ≤ 8.192 ký tự), đếm lượt ký ở `:108`. Bản đồ nhiều khu cần nhiều vòng trong một URL, hoặc vẽ vòng bằng HTML. Chi phí theo lượt chưa đo. |
| Thẻ link | Có `_og_meta` | `webapp/share.py:1572`. Ảnh chỉ nhận `/media/…` qua https. |
| Không cho Google tìm thấy | Chưa có | Cần thêm `<meta name="robots" content="noindex">` và loại khỏi sitemap khi môi giới tắt công tắc. |

## 3. Luật tên trang `/m/<tên>` (đề xuất, CHỜ DUYỆT)

- **Ký tự:**
  - Chỉ chữ thường a–z, số và `-`; dài 3–30 ký tự; bắt đầu bằng chữ; không có hai `-` liền nhau.
  - Mã `startapp` không nhận `-`, nên khi cần thì đổi thành `_` (CLAUDE.md B.16).
- **Gợi ý tên:** bỏ dấu tên môi giới (Minh Anh → `minh-anh`). Tên đã có người dùng thì thêm số (`minh-anh-2`).
- **Trùng tên:**
  - So không phân biệt hoa thường; ai lấy trước thì được.
  - Có danh sách tên cấm (`admin`, `api`, `kho`, `s`, `m`, `v2`, `v3`, `help`, `truenest`, `staging`, `static`, `media`, `pay`…).
  - Admin thu hồi được tên mạo danh.
- **Đổi tên:**
  - Tối đa một lần mỗi 30 ngày.
  - Tên cũ chuyển hướng 301 sang tên mới trong 90 ngày, và không ai khác lấy được trong thời gian đó.
- **Chống dò:** mọi trường hợp không mở được trang đều trả cùng một trang 404:
  - tên không tồn tại;
  - môi giới free;
  - premium đã hết hạn;
  - trang đang tạm ẩn.

  Không có trang liệt kê mọi tên. Giới hạn tần suất như `/api/kho` (`webapp/kho_public.py:168`).

## 4. Gói hiện tại (đọc code)

- Hai gói `free` / `premium` (`db/brokers.py:181-182`).
- Premium giá 149.000 ₫/tháng (`db/brokers.py:187`, `db/settings.py:92-94`).
- Dùng thử 14 ngày, một lần (`db/settings.py:95-97`).
- Chế độ thử chung: bật thì mọi môi giới dùng như premium (`db/settings.py:89-91`).
- Tính năng chưa có trong bảng thì mặc định cần premium (`db/gate.py:346`).
- Đăng tin: free 10 tin/giờ, premium 30 tin/giờ (`db/settings.py:108-113`).
- Bảng tính năng ở `db/gate.py:40-52`, tên hiển thị ở `:54-66`.
- DB Windows: 5/5 môi giới free, 0 người đang dùng thử, chế độ thử chung tắt.

**Hệ quả của P1 cần biết trước:** trong 5 môi giới hiện có, 0 người premium. Cho tới khi có người trả tiền hoặc bật chế độ thử chung, khách không thấy trang kho nào, nên cũng chưa đo được kho có giúp chốt căn hay không.

## 5. Bảng gói theo P1 (Khanh chọn 03/12)

| Mã (dự kiến) | Tính năng | Free | Premium |
|---|---|---|---|
| `auto_match` | Tự động gợi ý tin cho khách | ✓ | ✓ |
| `viewings` | Lịch xem nhà | ✓ | ✓ |
| `commission` | Theo dõi hoa hồng | ✓ | ✓ |
| `refresh` | Gợi ý cập nhật tin cũ | ✓ | ✓ |
| `send2client` | Gửi tin cho khách (/s/) | ✓ | ✓ |
| `followup` | Nhắc theo dõi khách | ✓ | ✓ |
| `s_similar` | 3 căn tương tự + «Chưa ưng căn nào?» trên /s/ | ✓ | ✓ |
| `phone_verify` | Xác minh số qua Telegram (hiện «Đã xác minh» trên /s/ và kho) | ✓ | ✓ |
| `s_stock` | Trang kho: `/m/<tên>` + xem kho trên /s/, gồm hồ sơ, dòng tin cậy, tìm, chip khu, ẩn căn, thẻ link tự sinh | — | ✓ |
| `kho_brand` | Ảnh bìa (H2), bộ màu, kiểu danh sách | — | ✓ |
| `kho_arrange` | Nhóm căn, thứ tự nút liên hệ | — | ✓ |
| `kho_og_custom` | Tự chọn ảnh + dòng mô tả khi dán link | — | ✓ |
| `kho_map` | Bản đồ theo khu | — | ✓ |
| `kho_seo` | Công tắc cho Google tìm thấy (mặc định bật) | — | ✓ |
| `natural_query` | Tìm kiếm bằng ngôn ngữ tự nhiên | — | ✓ |
| `match_notice` | Thông báo căn mới khớp khách | — | ✓ |
| `fb_multilang` | Viết bài tiếng Hàn/Trung/Nga | — | ✓ |
| `templates` | Mẫu tin nhắn | — | ✓ |
| `broadcast` | Match liên broker | — | ✓ |
| (giới hạn) | Đăng tin mỗi giờ | 10 | 30 |

Các mã `kho_*` có thể gộp hết vào `s_stock`: vì cả trang kho đã là premium, tách nhỏ chỉ có ích nếu sau này hạ một phần xuống free.

## 6. Câu hỏi còn lại cho Khanh

**Đã chốt (Khanh, 03/12, sau vòng 3):**
- **Đầu trang:** dùng H2 có ảnh bìa. Môi giới bỏ trống ảnh bìa thì trang tự về H1.
- **Hết premium:**
  - `/m/` ẩn ngay và trả trang 404 chung (mục 3, «Chống dò»).
  - Tên trang vẫn giữ cho môi giới đó; người khác không lấy được.
  - Môi giới lên premium lại thì link cũ mở lại được.

**Còn mở:**
1. Gộp các mã `kho_*` vào một `s_stock`, hay giữ tách nhỏ?
2. Duyệt câu chữ (xem `COPY.md`) và luật tên `/m/`.
