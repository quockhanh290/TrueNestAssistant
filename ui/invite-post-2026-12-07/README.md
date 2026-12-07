# Bộ ảnh bài mời môi giới dùng thử TrueNest — đợt 1 (07/12/2026)

Khanh tự đăng trong nhóm môi giới Facebook/Zalo. **Trạng thái: CHỜ KHANH DUYỆT** (ảnh + câu mới + caption).

## Danh sách ảnh (`png/`)

| # | Tệp | Khổ | Nội dung | Màn app dùng |
|---|-----|-----|----------|--------------|
| 1 | `01-bia-1080x1350.png` | 1080×1350 | Bìa: thông điệp chính + lời mời nhóm thử nghiệm | 3 ảnh điện thoại ở đầu landing |
| 1b | `01b-bia-1080x1080.png` | 1080×1080 | Bìa vuông (bỏ đoạn giới thiệu cho vừa khổ) | như trên |
| 2 | `02-dang-can.png` | 1080×1350 | Đăng căn bằng chuyển tiếp tin / dán bài / qua nhóm Telegram, Zalo, WhatsApp | bot tóm tắt tin + mini app chi tiết căn |
| 3 | `03-khop-khach.png` | 1080×1350 | Khớp yêu cầu khách tự động | mini app «Chọn khách» + bot soạn tin gửi khách |
| 4 | `04-trang-gui-khach.png` | 1080×1350 | Trang giới thiệu căn gửi khách | trang khách nhận: đầu trang + phần đặt lịch |
| 5 | `05-lich-xem.png` | 1080×1350 | Quản lý, xác nhận lịch xem | bot báo khách đặt lịch + mini app Lịch xem |
| 6 | `06-tham-gia.png` | 1080×1350 | Kêu gọi tham gia nhóm thử nghiệm | — |

Ảnh màn app: chụp từ các mock trên landing truenest.vn (đang chạy thật, dữ liệu minh hoạ: Coral Bay Suites, Emma Wilson, số 0900000101/0900000201…), ở trạng thái cuối của hoạt ảnh. Không dùng dữ liệu môi giới hay khách thật. Màu: bộ `cl` sáng chép từ `landing/src/site.css`. Phông: Be Vietnam Pro + Space Grotesk tự lưu trong `fonts/` (OFL, chép từ `webapp/static/v2/fonts/`), không CDN.

Dựng lại:
```
python landing/build.py --target staging --out <THƯ_MỤC_NHÁP>
python ui/invite-post-2026-12-07/tools/capture_screens.py <THƯ_MỤC_NHÁP>/index.html
python ui/invite-post-2026-12-07/tools/render.py
```

## Câu dùng trong ảnh và nguồn duyệt

| Ảnh | Câu | Nguồn |
|-----|-----|-------|
| 1, 1b | Bạn tập trung chốt khách. / Vận hành để Daisy lo. | `strings.json` idx.001 |
| 1 | Daisy là trợ lý AI trên Telegram dành riêng cho môi giới… theo dõi giao dịch. | idx.002 |
| 1, 1b, 6 | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. | gg.lead |
| 2 | Tiếp nhận và chuẩn hóa tin cho thuê | idx.016 |
| 2 | Thêm căn bằng cách chuyển tiếp tin, dán bài hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá thuê, vị trí, ảnh và chi tiết căn. | idx.075 |
| 3 | Khớp yêu cầu tự động | idx.009 |
| 3 | Daisy ghi nhận yêu cầu của từng khách… danh sách khách đang tìm. | idx.019 |
| 4 | Tạo trang chia sẻ thông tin cho thuê chuyên nghiệp | idx.020 |
| 4 | Trang giới thiệu căn chuyên nghiệp gửi cho khách: … nút gọi và đặt lịch xem | idx.082 |
| 5 | Quản lý và xác nhận lịch xem | idx.022 |
| 5 | Quản lý và xác nhận lịch hẹn trực tiếp… nhắc lịch cho các bên. | idx.023 |
| 2–5 | Giao diện thực tế của ứng dụng sử dụng dữ liệu minh họa. | idx.057 (có trong strings.json main; kiểm truenest.vn 06/12 KHÔNG thấy câu này trên trang, chưa rõ vì sao) |
| 6 | Tinh gọn vận hành. Tập trung chốt giao dịch. | idx.117 |
| 6 | Miễn phí trọn đời. Premium khi cần nhiều hơn. | idx.071 |
| 6 | Bạn chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm ứng dụng nào. | hd.017 |
| 6 | Tham gia nhóm thử nghiệm | gg.join |
| 6 | Hiện dành cho môi giới được mời tham gia thử nghiệm. | idx.120 |
| 2–5 | Nhãn «Bot Telegram», «Mini app», «Trang khách nhận» | nhãn tab mock landing (`landing/src/js/home-1/3/4.js`) |

## Câu mới chờ Khanh duyệt nguyên văn

| Mã | Câu (vi) | Chỗ dùng |
|----|----------|----------|
| M1 | Mở truenest.vn và bấm «Tham gia nhóm thử nghiệm». | Ảnh 6, dưới nút |
| M2 | Mời anh chị môi giới cho thuê nhà ở Đà Nẵng dùng thử TrueNest, đợt đầu tiên. | Caption, dòng đầu |
| M3 | Cách tham gia: mở truenest.vn và bấm «Tham gia nhóm thử nghiệm», hoặc vào thẳng nhóm: https://t.me/+P6x_t1ObSwxhYTg5 | Caption, cuối |
| M4 | Mỗi yêu cầu vào nhóm được duyệt tay, anh chị chờ một chút nhé. | Caption, cuối (tuỳ chọn) |

## Bản nháp caption (chờ duyệt)

Câu nào không có mã M là câu đã duyệt trên landing (nguồn trong ngoặc, khi đăng thì bỏ ngoặc).

> **[M2]** Mời anh chị môi giới cho thuê nhà ở Đà Nẵng dùng thử TrueNest, đợt đầu tiên.
>
> Bạn tập trung chốt khách. Vận hành để Daisy lo. *(idx.001)*
>
> Daisy là trợ lý AI trên Telegram dành riêng cho môi giới cho thuê nhà tại Đà Nẵng. Sắp xếp tin đăng, khớp nhu cầu khách thuê, quản lý lịch xem và theo dõi giao dịch. *(idx.002)*
>
> • Thêm căn bằng cách chuyển tiếp tin, dán bài hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá thuê, vị trí, ảnh và chi tiết căn. *(idx.075)*
> • Lưu thông tin khách thuê, tiêu chí tìm nhà và gợi ý căn hợp với từng khách *(idx.081)*
> • Trang giới thiệu căn chuyên nghiệp gửi cho khách: hiện theo ngôn ngữ của khách (Việt, Anh, Hàn, Trung, Nga), có bảng so sánh, bản đồ, nút gọi và đặt lịch xem *(idx.082)*
> • Lịch xem, nhắc trước giờ xem, ghi giao dịch và hoa hồng *(câu đang hiện trên truenest.vn 06/12 ở bảng gói Miễn phí; strings.json của nhánh này còn câu cũ idx.086)*
>
> Miễn phí trọn đời. Premium khi cần nhiều hơn. *(idx.071)*
> Bạn chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm ứng dụng nào. *(hd.017)*
>
> TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. *(gg.lead)*
> **[M3]** Cách tham gia: mở truenest.vn và bấm «Tham gia nhóm thử nghiệm», hoặc vào thẳng nhóm: https://t.me/+P6x_t1ObSwxhYTg5
> **[M4 — tuỳ chọn]** Mỗi yêu cầu vào nhóm được duyệt tay, anh chị chờ một chút nhé.

## Cố ý KHÔNG đưa vào (thiếu bằng chứng — Khanh tự quyết, nếu thêm thì viết câu và duyệt)

- **Premium 3 tháng cho môi giới thử:** memory 06/12 ghi Khanh chốt «đền đáp Premium 3 tháng», nhưng chưa thấy câu duyệt nào và chưa thấy code cấp 3 tháng. Code có PILOT_MODE: khi bật thì mọi môi giới dùng như Premium (db/gate.py) — đó là «trong lúc thử», không phải «3 tháng».
- **Miễn phí giới thiệu 30% trong giai đoạn thử:** câu duyệt «Trong giai đoạn thử nghiệm, TrueNest miễn khoản phí này.» chỉ hiện khi tắt thu phí hoặc PILOT_MODE bật. Kiểm truenest.vn 06/12: câu này KHÔNG hiện, trang đang ghi «Phí 30% áp dụng…». Nên ảnh và caption không nhắc phí.
- **Dashboard:** đã chuyển sang Premium (06/12), nên không đưa màn Dashboard vào bộ ảnh.
- **Liên môi giới:** quyền lợi Free vừa đổi (landing thật: «nhận yêu cầu không giới hạn, đăng yêu cầu 3 lần»), không đưa vào ảnh để khỏi lệch khi đổi tiếp.
