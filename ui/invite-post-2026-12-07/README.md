# Bộ ảnh bài mời môi giới dùng thử TrueNest — đợt 1 (07/12/2026)

Khanh tự đăng trong nhóm môi giới Facebook/Zalo. **Trạng thái: KHANH ĐÃ DUYỆT 06/12/2026** (popup): cả bộ 7 ảnh, câu M1–M3 và U1–U3 nguyên văn; M4 bỏ.

## Danh sách ảnh (`png/`)

| # | Tệp | Khổ | Nội dung | Màn app dùng |
|---|-----|-----|----------|--------------|
| 1 | `01-bia-1080x1350.png` | 1080×1350 | Bìa: thông điệp chính + lời mời nhóm thử nghiệm | 3 ảnh điện thoại ở đầu landing |
| 1b | `01b-bia-1080x1080.png` | 1080×1080 | Bìa vuông (bỏ đoạn giới thiệu cho vừa khổ) | như trên |
| 2 | `02-dang-can.png` | 1080×1350 | Đăng căn bằng chuyển tiếp tin / dán bài / qua nhóm Telegram, Zalo, WhatsApp | bot tóm tắt tin + mini app chi tiết căn |
| 3 | `03-khop-khach.png` | 1080×1350 | Khớp yêu cầu khách tự động | mini app «Chọn khách» + bot soạn tin gửi khách |
| 4 | `04-trang-gui-khach.png` | 1080×1350 | Trang giới thiệu căn gửi khách | trang khách nhận: đầu trang + phần đặt lịch |
| 5 | `05-lich-xem.png` | 1080×1350 | Quản lý, xác nhận lịch xem | bot báo khách đặt lịch + mini app Lịch xem |
| 6 | `06-tham-gia.png` | 1080×1350 | Ưu đãi đợt đầu + kêu gọi tham gia nhóm thử nghiệm | — |

Ảnh màn app: chụp từ các mock trên landing truenest.vn (đang chạy thật, dữ liệu minh hoạ: Coral Bay Suites, Emma Wilson, số 0900000101/0900000201…), ở trạng thái cuối của hoạt ảnh. Không dùng dữ liệu môi giới hay khách thật. Màu: bộ `cl` sáng chép từ `landing/src/site.css`. Phông: Be Vietnam Pro + Space Grotesk tự lưu trong `fonts/` (OFL, chép từ `webapp/static/v2/fonts/`), không CDN.

Dựng lại:
```
python landing/build.py --target staging --out <THƯ_MỤC_NHÁP>
python ui/invite-post-2026-12-07/tools/capture_screens.py <THƯ_MỤC_NHÁP>/index.html
python ui/invite-post-2026-12-07/tools/render.py
```

## Bộ vuông 1080×1080 cho Facebook (`png/vuong/`, Khanh yêu cầu 06/12: ưu tiên màn mini app TrueNest) — KHANH ĐÃ DUYỆT CẢ 8 ẢNH 06/12

| # | Tệp | Câu (nguồn) | Màn app |
|---|-----|-------------|---------|
| v1 | `v1-bia.png` | idx.001 + N3 + gg.lead | 3 màn mini app: Căn hộ, chi tiết căn, Khách |
| v2 | `v2-dang-can.png` | idx.016 + idx.075 | `mg-listings` + `mg-listings-detail` |
| v3 | `v3-khop-khach.png` | idx.009 + idx.010 | `v5-match-sel` (Căn hợp với khách) + `v5-review` (Xem lại trước khi gửi) |
| v4 | `v4-ho-so-khach.png` | idx.037 + idx.038 | `mg-clients` + `mg-clients-detail` |
| v5 | `v5-lich-xem.png` | idx.022 + idx.014 | `vw-list` (Lịch xem) + `vw-outcome` (Kết quả buổi xem) |
| v6 | `v6-da-ngon-ngu.png` | idx.045 + idx.012 | `post-vi` (Bài đăng) + trang khách nhận (EN) |
| v7 | `v7-lien-moi-gioi.png` | idx.041 + idx.042 | `xb-board` + `xb-open` (Đề xuất nhận được) |
| v8 | `v8-trang-khach-nhan.png` (thêm 07/12) | idx.020 + idx.021 | `v5-s-list` + `v5-s-book` (trang /s/ khách nhận, tiếng Anh) |
| v9 | `v9-gui-trong-chat.png` (thêm 07/12) | idx.039 + idx.040 | `inl-type` + `inl-sent` (gõ @Daisy trong chat với khách), điện thoại nguyên chiều cao, thu nhỏ cho vừa khung (07/12 Khanh chê bản cắt dải trống «cụt lủn»; `tools/compact_chat.py` không dùng nữa) |
| v10 | `v10-daisy-trong-nhom.png` (thêm 07/12) | idx.047 + idx.048 | landing KHÔNG có màn mẫu → dựng bằng `tools/capture_group.py`: nhóm «Môi giới cho thuê Đà Nẵng» (tên, thành viên, tin của «Trần Minh Quân» là minh hoạ) + tin riêng Daisy. Dòng «Từ nhóm “…”» đúng code (`core/group_intake.listing_origin_line`, `intake/feat_intake._confirm_summary`); thân thẻ chép từ màn mẫu b1 của landing, số đổi 0900000101 |
| v11 | `v11-trang-moi-gioi.png` (thêm 07/12) | idx.034 + idx.035 | `mk-list` + `mk-detail` (trang môi giới cá nhân) |
| v12 | `v12-tham-gia.png` (trước 07/12 là v8) | idx.117, U1–U3, idx.071, N2, gg.join, M1 | — |

07/12 Khanh hỏi «còn thiếu tính năng nào chưa có ảnh», chọn thêm 4 (trang khách nhận, gửi trong chat, Daisy trong nhóm, trang môi giới cá nhân). Số trang đổi «/ 06» → «/ 10». Câu đều là câu landing, không có câu mới. **Khanh duyệt 4 ảnh mới 07/12** («Cũng ổn rồi đó»). Chưa làm: Dashboard (Premium), tin trùng, nhắc tin cũ, chất lượng tin, chia sẻ có kiểm soát.

Màn mini app lấy từ `window.LSCR` của landing (mock dựng theo lớp v3 thật; các màn `mg-*` là ảnh chụp app thật, dữ liệu minh hoạ), chụp bằng `tools/capture_gallery.py`. Bỏ màn `b1-detail` vì có số 0901234567 trông như số thật. Mọi chân ảnh 2–7: idx.057 + truenest.vn.

## Câu dùng trong ảnh và nguồn duyệt

| Ảnh | Câu | Nguồn |
|-----|-----|-------|
| 1, 1b | Bạn tập trung chốt khách. / Vận hành để Daisy lo. | `strings.json` idx.001 |
| 1 | Daisy là trợ lý AI trên Telegram dành riêng cho môi giới… theo dõi giao dịch. | idx.002 |
| 1, 1b, 6 | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. | gg.lead |
| 2 | Tiếp nhận và chuẩn hóa tin cho thuê | idx.016 |
| 2 | Thêm căn bằng cách chuyển tiếp tin, dán bài hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá thuê, vị trí, ảnh và chi tiết căn. | idx.075 |
| 3 | Khớp yêu cầu tự động | idx.009 |
| 3 | Khớp tiêu chí của khách thuê với danh sách nhà bạn đang quản lý theo thời gian thực. | idx.010 (thay idx.019 06/12 vì màn là mini app) |
| 4 | Tạo trang chia sẻ thông tin cho thuê chuyên nghiệp | idx.020 |
| 4 | Trang giới thiệu căn chuyên nghiệp gửi cho khách: … nút gọi và đặt lịch xem | idx.082 |
| 5 | Quản lý và xác nhận lịch xem | idx.022 |
| 5 | Quản lý và xác nhận lịch hẹn trực tiếp… nhắc lịch cho các bên. | idx.023 |
| 2–5 | Giao diện thực tế của ứng dụng sử dụng dữ liệu minh họa. | idx.057 (có trong strings.json main; kiểm truenest.vn 06/12 KHÔNG thấy câu này trên trang, chưa rõ vì sao) |
| 6 | Tinh gọn vận hành. Tập trung chốt giao dịch. | idx.117 |
| 6 | Miễn phí trọn đời. Premium khi cần nhiều hơn. | idx.071 |
| 6 | (đã thay bằng N2) | hd.017 |
| 6 | Tham gia nhóm thử nghiệm | gg.join |
| 6 | Hiện dành cho môi giới được mời tham gia thử nghiệm. | idx.120 |
| 2–5 | Nhãn «Bot Telegram», «Mini app», «Trang khách nhận» | nhãn tab mock landing (`landing/src/js/home-1/3/4.js`) |

## Câu mới (đã duyệt nguyên văn 06/12)

| Mã | Câu (vi) | Chỗ dùng |
|----|----------|----------|
| N1 | Nhãn «Mini app TrueNest» (thay «Mini app» trên mọi điện thoại) | ảnh 2, 3, 5 và bộ vuông |
| N3 | TrueNest là hệ thống quản lý dành cho môi giới cho thuê nhà tại Đà Nẵng, gồm mini app TrueNest và bot Daisy trên Telegram. | 3 bìa (thay idx.002), caption — Khanh 06/12: «Mini app là của TrueNest, Daisy chỉ là bot của TrueNest» |
| N4 | Nhãn «Bot Daisy» (thay «Bot Telegram») | ảnh 2, 3, 5 bộ dọc |
| N2 | Bạn chỉ cần Telegram. Mini app TrueNest mở ngay trong Telegram, không cần cài thêm ứng dụng nào. | ảnh 6, v8 (thay hd.017 «Mini app của Daisy…» theo ý Khanh 06/12) |
| M1 | Mở truenest.vn và bấm «Tham gia nhóm thử nghiệm». | Ảnh 6, dưới nút |
| M2 | Mời anh chị môi giới cho thuê nhà ở Đà Nẵng dùng thử TrueNest, đợt đầu tiên. | Caption, dòng đầu |
| M3 | Cách tham gia: mở truenest.vn và bấm «Tham gia nhóm thử nghiệm», hoặc vào thẳng nhóm: https://t.me/+P6x_t1ObSwxhYTg5 | Caption, cuối |
| U1 | Ưu đãi cho môi giới thử nghiệm đợt đầu | Ảnh 6 (tiêu đề khối ưu đãi), caption |
| U2 | Miễn phí Premium 3 tháng khi TrueNest chính thức hoạt động. | Ảnh 6, caption |
| U3 | Danh hiệu «Môi giới sáng lập»: được ưu tiên nhận yêu cầu của khách từ TrueNest trước cả gói Premium, trong 3 tháng. | Ảnh 6, caption |

N1, N2: **Khanh duyệt nguyên văn 06/12** (, theo ý Khanh «Mini app của TrueNest, không phải của Daisy»). Caption đổi hd.017 thành N2. M1–M3: **Khanh duyệt nguyên văn 06/12** (popup). M4 Khanh bỏ. U1–U3: **Khanh duyệt nguyên văn 06/12**, viết theo ý Khanh («miễn phí premium 3 tháng khi bắt đầu hoạt động; danh hiệu môi giới sáng lập ưu tiên nhận yêu cầu khách từ TrueNest so với gói premium trong 3 tháng»).

**Chưa có code cho U2, U3** (kiểm 06/12): không có khái niệm «môi giới sáng lập» trong code; `db/lead_priority.py` chỉ có Premium đi trước Miễn phí (LEAD_PRIORITY_DELAY_SECONDS); không có lệnh cấp Premium 3 tháng. Đây là lời hứa cần một việc code riêng trước khi TrueNest chính thức hoạt động.

## Caption (đã duyệt)

Câu nào không có mã M là câu đã duyệt trên landing (nguồn trong ngoặc, khi đăng thì bỏ ngoặc).

> **[M2]** Mời anh chị môi giới cho thuê nhà ở Đà Nẵng dùng thử TrueNest, đợt đầu tiên.
>
> Bạn tập trung chốt khách. Vận hành để Daisy lo. *(idx.001)*
>
> **[N3]** TrueNest là hệ thống quản lý dành cho môi giới cho thuê nhà tại Đà Nẵng, gồm mini app TrueNest và bot Daisy trên Telegram.
>
> • Thêm căn bằng cách chuyển tiếp tin, dán bài hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá thuê, vị trí, ảnh và chi tiết căn. *(idx.075)*
> • Lưu thông tin khách thuê, tiêu chí tìm nhà và gợi ý căn hợp với từng khách *(idx.081)*
> • Trang giới thiệu căn chuyên nghiệp gửi cho khách: hiện theo ngôn ngữ của khách (Việt, Anh, Hàn, Trung, Nga), có bảng so sánh, bản đồ, nút gọi và đặt lịch xem *(idx.082)*
> • Lịch xem, nhắc trước giờ xem, ghi giao dịch và hoa hồng *(câu đang hiện trên truenest.vn 06/12 ở bảng gói Miễn phí; strings.json của nhánh này còn câu cũ idx.086)*
>
> Miễn phí trọn đời. Premium khi cần nhiều hơn. *(idx.071)*
> **[N2]** Bạn chỉ cần Telegram. Mini app TrueNest mở ngay trong Telegram, không cần cài thêm ứng dụng nào.
>
> **[U1]** Ưu đãi cho môi giới thử nghiệm đợt đầu:
> 1. **[U2]** Miễn phí Premium 3 tháng khi TrueNest chính thức hoạt động.
> 2. **[U3]** Danh hiệu «Môi giới sáng lập»: được ưu tiên nhận yêu cầu của khách từ TrueNest trước cả gói Premium, trong 3 tháng.
>
> TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. *(gg.lead)*
> **[M3]** Cách tham gia: mở truenest.vn và bấm «Tham gia nhóm thử nghiệm», hoặc vào thẳng nhóm: https://t.me/+P6x_t1ObSwxhYTg5

## Cố ý KHÔNG đưa vào (thiếu bằng chứng — Khanh tự quyết, nếu thêm thì viết câu và duyệt)

- ~~**Premium 3 tháng cho môi giới thử:**~~ (06/12 Khanh quyết THÊM, xem U1–U3) memory 06/12 ghi Khanh chốt «đền đáp Premium 3 tháng», nhưng chưa thấy câu duyệt nào và chưa thấy code cấp 3 tháng. Code có PILOT_MODE: khi bật thì mọi môi giới dùng như Premium (db/gate.py) — đó là «trong lúc thử», không phải «3 tháng».
- **Miễn phí giới thiệu 30% trong giai đoạn thử:** câu duyệt «Trong giai đoạn thử nghiệm, TrueNest miễn khoản phí này.» chỉ hiện khi tắt thu phí hoặc PILOT_MODE bật. Kiểm truenest.vn 06/12: câu này KHÔNG hiện, trang đang ghi «Phí 30% áp dụng…». Nên ảnh và caption không nhắc phí.
- **Dashboard:** đã chuyển sang Premium (06/12), nên không đưa màn Dashboard vào bộ ảnh.
- **Liên môi giới:** quyền lợi Free vừa đổi (landing thật: «nhận yêu cầu không giới hạn, đăng yêu cầu 3 lần»), không đưa vào ảnh để khỏi lệch khi đổi tiếp.

## Lưu ý: PNG không nằm trong git
`.gitignore` dòng 35 (`ui/**/*.png`) bỏ mọi PNG trong `ui/`, nên `png/` và `screens/*.png` không được commit (không ép `-f`). Dựng lại bằng 3 lệnh ở trên. Bản đã gửi Khanh được chép ra thư mục ghi chú chung của phiên điều phối: `side-session-notes/local_0ac9c9bf-…/invite-post-2026-12-07/`.

## Sửa 06/12 theo góp ý Khanh
- Mọi chữ Daisy trong ảnh có icon robot đứng trước, giống landing (`.bot-i`, mask chép từ `landing/src/site.css`).
- Bìa vuông (1b, v1) thêm câu giới thiệu idx.002 để người xem biết Daisy là ai.
- Ảnh màn: `tools/clear_corners.py` làm trong suốt nền kem ở 4 góc ngoài khung điện thoại (trên nền cam của bìa bị lộ).

- 06/12 (2): Khanh «Mini app là của TrueNest, Daisy chỉ là bot của TrueNest» → câu bìa đổi sang N3, nhãn «Bot Daisy» (N4), ảnh 3 dọc đổi sang idx.010. Khanh duyệt N3, N4 nguyên văn 06/12; giữ tiêu đề bìa idx.001.
