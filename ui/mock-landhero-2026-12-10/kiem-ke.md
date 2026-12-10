# Kiểm kê ảnh màn app trên landing (10/12/2026) — BẢN ĐẦU, chưa đủ

Nhãn: **[đã xác minh]** / **[thiếu bằng chứng]** / **[chưa kiểm]**.

## 1. Đã làm xong (hero)
| Vị trí | Tệp (sáng / tối) | Màn app | Trạng thái |
|---|---|---|---|
| Hero, khung trái f1 | 37abc2afc034 / 659ced455414 | Trang chính v3 (phương án A, Khanh chọn) | [đã xác minh] chụp từ code nhánh HUBSLIM fbed3788 (chưa ở main 01ca13f8), dữ liệu demo |
| Hero, khung giữa f2 | 8da51d05fe1a / 73a2d971fb7f | Trang khách /s/ chi tiết căn Sea Breeze Tower, nút «Thêm vào danh sách» | [đã xác minh] chụp lại từ main 01ca13f8; /s/ nay có thanh «Danh sách xem» + nút Thêm vào danh sách, ảnh nhỏ, «Khớp: …» |
| Hero, khung phải f3 | c1c855913e78 / 01f5a774c89e | Căn phù hợp với khách, đã chọn 3, nút «Gửi 3 căn cho Emma Wilson» | [đã xác minh] chụp từ main 01ca13f8 |
Đáy: dải 18px + thanh home indicator, nút không chạm bo góc khung ở 390 và 1440 (xem ảnh 31-48).

## 2. Còn lại trên landing — [chưa kiểm]
- `index.html` còn 1 cặp ảnh khác: `c7466ed7d1f3` / `ee606bdeb941` (Dashboard, lớp `.shot2` trong khối demo). Chưa chụp lại từ main để so; ảnh cũ 480x1009, chưa có dải an toàn đáy.
- 27 khối demo `.dm-phone` (`data-demo`): b4, e12, e12e, inl, k1–k6 (+ bản en), m1a, m1b, m1c, m3, m5, mk, mkho, mkho-en, mq, v1, v2. Dựng bằng HTML + 154 ảnh tham chiếu trong `landing/src/js/home-1.js`, KHÔNG phải ảnh chụp app. Chưa đối chiếu từng khối với app hiện tại. Cần một lượt riêng: dựng từng khối, chụp màn app tương ứng từ main bằng seed_demo, đặt cạnh nhau.
- «Trang Môi giới cá nhân»: chưa tìm thấy trên landing; [chưa kiểm].

## 3. Màn khách trong code (renter) chưa chắc có trên landing — [thiếu bằng chứng, chỉ liệt kê tên tệp]
`webapp/static/v3/`: pages-r3-request (yêu cầu), pages-r3-offers (đề xuất), pages-r3-booked (đã đặt lịch), pages-r3-debrief (sau buổi xem), pages-r3-me, renter3.js, share3.css (trang /s/). Đã chụp 1 màn mới: ảnh 51 (/s/ dạng danh sách, nút «Đặt lịch xem», chuyển Danh sách/Lưới). Chưa chụp: đặt lịch xem, ghim bản đồ, form yêu cầu, ô «Yêu cầu khác», so sánh.

## 4. Đề xuất thêm vào landing (chưa sửa landing; cần Khanh duyệt câu chữ)
1. Trang khách /s/ dạng danh sách + «Danh sách xem»: thêm vào khối khách (k1–k6), cần 1 câu mô tả mới.
2. Trang chính v3 (Hôm nay): khối demo mới ở mục Môi giới, cần câu mô tả mới.

# LANDAUDIT (10/12/2026) — đối chiếu khối demo landing với app main 01ca13f8

Cách đo: chạy lại bộ chụp THẬT của landing (`ui/mock-landing-2026-11-29/v8/real_*.py`, dữ liệu demo, 390x820) trên mã main 01ca13f8, so từng ảnh với ảnh đang ở landing (độ lệch điểm ảnh) rồi nhìn bằng mắt. Ảnh đặt cạnh nhau: tệp 52–61 (trên: landing, dưới: app hiện tại, chỉ bản sáng; bản tối chụp cùng lượt). Gốc: `real_m4s.py` bị hỏng trên main (cổng nhóm thử nghiệm chặn link /s/ + đặt lịch cần `consent`); đã sửa 2 dòng (`GROUPGATE_ENABLED=false`, `consent:True`), các script khác dùng chung.

## 1. Bảng đối chiếu
| Khối landing (data-demo) | Màn app | Còn khớp? | Khác chỗ nào | Việc đã làm |
|---|---|---|---|---|
| k1/k1e Sửa nhu cầu thuê | /request/:id | KHÔNG | Chữ đầu «≤ 15M VND/tháng» → «≤ 15 triệu/tháng» + dòng «Môi giới đang tìm…»; «Chỉnh sửa · Ngân sách» → «Chỉnh sửa»; ô Tối thiểu/Tối đa → «Từ/Đến»; Khu vực từ nút chọn quận → **ô tìm địa điểm + ghim bản đồ + bán kính**; thêm nút «4+» | ảnh thay (vi/en, sáng/tối) |
| k2/k2e Đề xuất, So sánh, Chi tiết căn, Đã lưu | /offers/:id, /offers/:id/home/:key | Bố cục khớp; chi tiết căn LỆCH | Chi tiết căn có thêm khối «Hỏi thêm về căn» (câu hỏi gợi ý); ảnh khác do ảnh demo chọn lại | ảnh thay cả bộ (để ảnh nhỏ ở danh sách và ảnh to ở chi tiết cùng một căn) |
| k3/k3e Lịch xem (chọn giờ, gửi, đã đặt) | /schedule/:id, /booked/:id | Khớp (lệch 0,5%) | ảnh căn | ảnh thay cho đồng bộ |
| k5, k6 Sau buổi xem, Căn đã ưng, Tôi | /debrief, /kept, /me | Khớp (≤1,7%) | chỉ ảnh/ngày | ảnh thay |
| mq Quản lý căn | /listings | LỆCH nhẹ | tiêu đề «Căn hộ» → «Quản lý căn»; ô «Sắp trống 4» → 14 (dữ liệu demo); thứ tự căn | ảnh thay |
| mk Quản lý khách | /clients, /clients/:id | LỆCH nhẹ | nút «Ghi hoa hồng» → «Ghi nhận giao dịch»; thẻ khách có dòng «Có nhu cầu riêng»; «8 có lịch xem» → 9 | ảnh thay |
| mkho/mkho-en Trang môi giới cá nhân | /m/…, /kho/:id | KHÔNG (chi tiết căn) | Logo TrueNest mới; chi tiết căn có nhãn «Còn trống» trên ảnh + dải ảnh nhỏ; giá «VND 28 triệu/tháng» góc phải; **không còn khối liên hệ Telegram/Zalo/«Đặt lịch xem»** trong trang này; địa chỉ chỉ ghi khu vực «An Hải» | ảnh thay cả 5 màn, toạ độ chạm cập nhật theo `real.json` |
| b4 Tin cũ | /listings/:id + «Trạng thái tin» | Khớp (0,2%) | — | giữ |
| m5 Liên mô giới | /xbroker… | Khớp (≤0,1%) | — | giữ |
| inl (@bot trong chat) | khung Telegram | Khớp (0,0%) | chữ/ảnh nhỏ do Telegram | giữ |
| Dashboard `c7466ed7d1f3`/`ee606bdeb941` | /dashboard | LỆCH | thêm nhóm «Khách xem căn của anh» (Lượt mở link, Bấm liên hệ, Đặt lịch xem) giữa các ô số và «Trạng thái căn»; ô «Hoa hồng đã chốt» ra «0 đ» thay vì 28tr trong lần chụp lại | **chưa thay**: «0 đ» là dữ liệu demo/đồng hồ của script, chưa rõ lỗi script hay hành vi app; cần Khanh quyết có thay ảnh khi sửa được số |
| m1a, m1b, m1c, m3, v1, v2, e12, kh-nhu-cau | Gửi căn, /s/ cũ, Lịch xem, Đặt lịch, kh-de-xuat | [chưa kiểm] | script chụp của các khối này (shoot_m3/m4s/m5s…) nằm ở thư mục v4/v5, chưa chạy lại; trang /s/ đã đổi (Danh sách xem, ảnh nhỏ, nút Thêm/Đặt lịch xem) nên nhiều khả năng lệch | báo, chưa sửa |

Khối chat (bong bóng tin nhắn, 154 ảnh tham chiếu) là HTML dựng từ câu trong `home-3.js`: **chưa đối chiếu từng câu bot** với `feat_*` hiện tại → [chưa kiểm]. Câu landing giữ nguyên, không sửa.

## 2. Màn MỚI chưa có trên landing — đề xuất (CHƯA thêm vào landing, cần Khanh duyệt câu)
| Ảnh | Màn | Đặt ở đâu |
|---|---|---|
| 62 | /s/ danh sách + thanh «Danh sách xem N căn» + nút «Đặt lịch xem» | mục Khách, mở đầu bước 3 (trước k3), cần 1 câu mô tả |
| 63 | /s/ «Xác nhận đặt lịch xem» (một ngày + buổi cho cả các căn đã tích) | đầu k3 thay ảnh chọn giờ cũ nếu Khanh muốn |
| 66 | Yêu cầu của khách có ghim bản đồ + bán kính | k1 (đã thay ảnh, chưa có câu về bản đồ) |
| 67 | Chi tiết căn có «Hỏi thêm về căn» | k2 (đã thay ảnh, chưa có câu) |
| 64 | Mini app môi giới «Lịch xem» (Sắp tới / Chờ chốt / Đã xem, nút Đặt lịch) | khối v1 (ảnh landing cũ `m4s-list` gần giống: chưa kiểm sâu) |
| 65 | Căn phù hợp với khách (chọn 3 căn hợp nhất, «Hiện cả căn cũ») | đã có ở hero khung phải |
| hero f1 | Trang chính «Hôm nay» (v3, nhánh 26290994 chưa gộp) | đã ở hero; chưa có khối riêng ở mục Môi giới |
Chưa chụp: Yêu cầu khác (ô tự do), so sánh theo bản đồ, form «Báo lỗi/Hỗ trợ», Dashboard nhóm «Khách xem căn» (có trong ảnh Dashboard), màn Kho môi giới /settings/kho.

## 3. Hero f2 chụp lại (Khanh duyệt thêm 10/12)
Danh sách xem có 2 căn: thanh đáy «Danh sách xem · 2 căn», nút «Thêm vào danh sách» (căn đang xem chưa thêm). Hai ảnh sáng/tối 660x1455 (`1435450243ec`/`d5c8532b5429`), dải đáy + thanh home indicator như cũ. Ảnh 68–71: landing sau sửa ở 390/1440, vi/en.

# LANDAUDIT lượt 2 (10/12/2026)
- **Dashboard**: «Hoa hồng 0 đ» là lỗi dữ liệu demo/đồng hồ giả, KHÔNG phải lỗi app [đã xác minh]. `seed_demo.py` gieo deal bằng `datetime.now()` (đồng hồ thật, 10/12) còn máy chủ chụp chạy `time.time()` đã giả về 02/12 10:00, nên deal «ở tương lai», ngoài cửa sổ 7 ngày. Sửa phía script (`real_dash.py` lùi `closed_at` của deal đúng khoảng lệch). Số mới: Hoa hồng 21tr (+14tr), Lịch xem 5, Căn đang đăng 22. Nhóm «Khách xem căn của anh» giữ đúng như app (đang 0 vì dữ liệu demo chưa có lượt mở link). Ảnh Dashboard sáng/tối đã thay (ảnh 80).
- **Script v8 cũ** shoot_m2/m3/m4s_list/m5s: sửa cổng nhóm (`GROUPGATE_ENABLED=false`) + `consent`. Kết quả: m2-review, m4s (lịch xem, chỉ lệch ngày do seed), m5s (đặt lịch xem): khớp, giữ ảnh. m2-clients (thêm dòng «Ngôn ngữ» ở màn Chọn khách) và m2-sent (chú thích dưới Lời nhắn đổi câu: app nay ghi «Khách của chị thấy ngay tên, số điện thoại và Zalo của chị…», landing cũ ghi «Khách chỉ thấy số điện thoại của bạn sau khi chốt lịch xem»): ảnh thay, câu landing giữ. m3-share (trang /s/ của căn gửi khách): LỆCH nhiều (logo mới, ảnh + dải ảnh nhỏ, giá góc phải, không còn khối Telegram/Zalo/Đặt lịch xem; dài 4468 thay vì 3002) -> ảnh thay, độ tự cuộn của khối đổi 1544 -> 2735.
- **kh-de-xuat, kh-nhu-cau** (khối e12 và bước chat): thuộc script `v4/shoot_r3_demo.py` cũ, [chưa kiểm]; không chạy lại được trong lượt này.
- **k1 ảnh Yêu cầu** chụp lại với bản đồ hiện (ghim + vòng 2 km), không có trạng thái lỗi. Bản đồ là ô minh hoạ vẽ sẵn (`map-stub/`) vì môi trường chụp không có khoá Google [đã xác minh: ảnh minh hoạ, không phải Google thật].
- **Lỗi app cần báo (không sửa)** [thiếu bằng chứng trên máy thật]: ghim + vòng bán kính của bản đồ Google đọc màu từ biến `--b-btn` / `--b-btn-ink` (`gmap-near.js`), nhưng trong màn Yêu cầu biến này không có giá trị nên ra màu đen (ô giả đo được `rgb(0,0,0)`). Ô minh hoạ trong ảnh dùng màu nút của app (`--b-primary`).
- Hero f3 chụp lại sau FITNOTE (dòng «Khớp» xanh lá + dấu tích), sáng + tối, dải đáy + pill như f2 (ảnh 84, 85). Ba căn chọn và các căn trong khung đầu không có cảnh báo.
- Ảnh: 72–75 khối mới trong landing (390/1440), 76–78 đối chiếu m1b/m1c/v1, 79 hero tối 1440, 80 Dashboard mới, 81–83 k1.
