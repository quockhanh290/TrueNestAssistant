# Mẫu trang kho riêng của môi giới + phương án sắp lại gói (03/12/2026)

Chỉ là mẫu HTML tĩnh và tài liệu, chưa có code sản phẩm, chưa có test.
Nối với đặc tả lượt 4: `docs/spec/s-page-fallback-flow-2026-12-03.md` (nhánh `worktree-agent-af55ed8bd73c5339c`), mục (b) «khách xem kho của MG trên /s/».

**Toàn bộ câu chữ trên mẫu: CHỜ DUYỆT.** Tên MG, số điện thoại, số liệu (6 năm, 42 căn, 4,8 sao) là dữ liệu bịa để dựng mẫu.

## 1. Các màn

Khổ 390×844, Chromium headless. Mỗi màn có ảnh khung đầu (`NN-....png`) và ảnh cả trang (`NN-...-full.png`).

| Số | Tệp | Nội dung | Bộ màu |
|---|---|---|---|
| 01 | `01-kho-mac-dinh.png`, `-toi.png` | Kho MG mặc định, không tuỳ biến. Đầu trang có lối về trang /s/ gốc, thẻ MG giống thẻ /s/ hiện tại, lọc khu / giá / loại + chip giá nhanh, danh sách căn kiểu dòng /s/, «Xem thêm», nút F1 «Chưa ưng căn nào?» | `cl` |
| 02 | `02-tuy-bien-A.png` | **A tối thiểu:** ảnh đại diện + 1 dòng giới thiệu + mục «Minh Anh ghim» 3 căn | `cl` |
| 03 | `03-tuy-bien-B.png`, `-toi.png` | **B vừa:** A + ảnh bìa + bộ màu MG chọn (mẫu dùng Olive `clo`) + hàng nút liên hệ theo thứ tự MG đặt (Zalo làm nút chính). Ẩn căn không thấy được trên ảnh (căn ẩn chỉ không xuất hiện) | `clo` |
| 04 | `04-tuy-bien-C.png` | **C nhiều:** B + chip khu chuyên + 3 ô số (năm kinh nghiệm, căn đã cho thuê, đánh giá) + mục «Căn đã cho thuê gần đây» | `clb` |
| 05 | `05-free-chua-ung.png` | MG gói free, khách bấm F1: chỉ 3 căn tương tự của chính MG, rồi hộp F2 + nút F3 sang Telegram + dòng F4, thẻ MG cuối trang. Để so với 01–04 (premium) | `cl` |
| 06 | `06-caidat-trang-kho.png` | Mini app v3, Cài đặt › Trang kho của tôi: ô xem trước, ảnh bìa, ảnh đại diện, 1 dòng giới thiệu (đếm ký tự), 4 bộ màu, căn ghim, căn ẩn, thứ tự nút liên hệ (kéo), nút đáy «Xem trang» / «Lưu trang kho» | `cl` |

Cách dựng (chạy lại được):
- `python UI/mock-broker-kho-2026-12-03/build.py` dựng 6 tệp HTML; `python UI/mock-broker-kho-2026-12-03/shoot.py` chụp lại ảnh (mở máy chủ http tạm ở gốc repo vì `file://` chặn phông).
- Màu, chữ, khoảng cách: dùng thẳng các tệp mà trang /s/ đang nạp (`webapp/share.py:1598-1600`: `v3/tokens.css`, `v3/share3.css`, `v2/renter.css`), cộng chuỗi `PAGE_CSS` đọc từ `webapp/share.py:1531`. Phần thêm của mẫu ở `kho.css` (trang khách) và `app.css` (màn 06), chỉ dùng `var()`. Tìm `#[0-9a-fA-F]{3,6}` trong `kho.css`, `app.css`, `build.py`: 0 kết quả.
- Phông: Be Vietnam Pro, Space Grotesk, JetBrains Mono tự lưu (qua `UI/mock-renter-2026-11-08/_base/fonts.css`); `shoot.py` in danh sách phông đã nạp, cả 3 có mặt. Ảnh căn: `UI/mock-renter-2026-11-08/_base/img/`.
- Đo khi chụp: `scrollWidth` = 390 ở cả 8 ảnh (không tràn ngang), 0 yêu cầu lỗi 404.

Lưu ý thiết kế (chưa ai kiểm, cần Khanh nhìn):
- Màn 06 dùng khung v3. Mẫu duyệt `ui/mock-v3-broker-2026-11-23/` **không có trong repo** ở nhánh này, nên dựa theo `UI/mock-v3-all-2026-11-19/shared.css` (nhóm bo góc, ô nhập, nút đáy). Phải so lại với 45 ảnh mẫu duyệt trước khi code.
- Bộ màu MG chọn cho trang kho (màn 03/04) **khác** bộ màu mini app của chính MG (Cài đặt › Bộ màu). Mẫu 06 vẫn ở `cl` của mini app; ô xem trước ghi «bộ màu Olive».
- Màn 03/04: nút liên hệ thành hàng 3 nút trong nội dung, không phải nút đáy (trang danh sách tra cứu không có nút đáy).
- Trang /s/ hiện bị khoá `data-palette="cl"` (`webapp/share.py:1593`). Phương án B đổi điều này: palette theo MG sở hữu trang. Độ tương phản 4 bộ đã đo cho mini app (CLAUDE.md, thấp nhất 4,50 ở tối `cl`), chưa đo trên các cặp màu riêng của /s/ (`share3.css`, chip trạng thái).

## 2. Gói hiện tại (đọc code 03/12)

| Mục | Giá trị | Tệp:dòng |
|---|---|---|
| Các gói | `free`, `premium` (tên cũ `pro`, `max` quy về `premium`) | `db/brokers.py:181-182` |
| Giá Premium | 149.000 ₫/tháng (mặc định), admin đổi được | `db/brokers.py:187`, `db/settings.py:92-94` |
| Dùng thử cá nhân | 14 ngày, một lần mỗi MG | `db/settings.py:95-97`, `db/gate.py:132-169` |
| Chế độ dùng thử chung | Bật thì mọi MG dùng như Premium, ẩn phí | `db/settings.py:89-91`, `db/gate.py:105` |
| Tính năng không có trong bảng | Mặc định cần `premium` | `db/gate.py:346` |
| Giới hạn đăng tin | Free 10 tin/giờ, Premium 30 tin/giờ | `db/settings.py:108-113` |
| Ngoại lệ liên MG | Free nhận lead liên MG trong lượt thử `xbroker_match`, khi bật chế độ thử thì không giới hạn | `db/gate.py:176-179`, `db/matching.py:865-881` |

`FEATURE_TIER` (`db/gate.py:40-52`), tên hiển thị `FEATURE_NAME_VI` (`db/gate.py:54-66`):

| Mã | Tên hiển thị | Gói |
|---|---|---|
| `natural_query` | Tìm kiếm bằng ngôn ngữ tự nhiên | premium |
| `match_notice` | Thông báo căn mới khớp khách | premium |
| `fb_multilang` | Viết bài tiếng Hàn/Trung/Nga | premium |
| `templates` | Mẫu tin nhắn | premium |
| `broadcast` | Match liên broker | premium |
| `auto_match` | Tự động gợi ý tin cho khách | free |
| `viewings` | Lịch xem nhà | free |
| `commission` | Theo dõi hoa hồng | free |
| `refresh` | Gợi ý cập nhật tin cũ | free |
| `send2client` | Gửi tin cho khách | free |
| `followup` | (không có tên hiển thị) | free |

Trạng thái DB bot Windows (chỉ đọc, 03/12): 5 MG đều `free`, 0 MG đã dùng thử cá nhân, bảng `pilot_mode` không có dòng (chế độ thử chung tắt). Đặc tả lượt 4 thêm `s_stock` = premium (kho MG trên /s/).

## 3. Phương án sắp lại gói có trang kho riêng

Cả ba đều giữ: 3 căn tương tự trên /s/ cho mọi gói (đã duyệt), F1 → nhập nhu cầu cho mọi gói.

### P1. Kho giữ premium, tuỳ biến cũng premium (gần đặc tả nhất)
- Free: màn 05. Premium: màn 01 + tuỳ biến A/B (C nếu làm).
- Lợi: không đổi gì đã duyệt; thêm một lý do để trả 149k.
- Hại: hiện 0/5 MG premium, nên lúc đầu không khách nào thấy kho MG, không có số đo nào về việc kho có giúp khách chốt không. Tuỳ biến làm xong nhưng không ai dùng.
- Đo được để quyết: số MG lên premium sau khi ra (so với trước), tỉ lệ khách bấm K1 trên trang premium.

### P2. Kho + tuỳ biến A cho mọi gói; B và C cho premium
- Free: màn 01/02 (kho + ảnh đại diện + 1 dòng + ghim 3 căn). Premium: thêm ảnh bìa, bộ màu, thứ tự nút, ẩn căn, (C) khu chuyên + bằng chứng.
- Lợi: mọi khách thấy kho, có số liệu ngay từ 5 MG hiện tại; MG thấy giá trị trước khi trả tiền; premium bán phần «làm thương hiệu» thay vì «cho khách xem kho».
- Hại: đảo quyết định đã duyệt (`s_stock` premium). Kho ai cũng có thì F1 (khách thành khách TrueNest) xuất hiện muộn hơn, có thể giảm số khách vào hệ thống. Ẩn căn nằm ở premium thì MG free không giấu được căn họ không muốn khách thấy.
- Đo được để quyết: tỉ lệ khách bấm F1 khi có kho so với khi chỉ có 3 căn tương tự (cần chia nhóm theo MG hoặc theo thời gian); số MG free bấm vào màn «nâng cấp tuỳ biến».

### P3. Kho cho mọi gói nhưng giới hạn số căn; premium mở hết + tuỳ biến
- Free: kho hiện tối đa N căn (ví dụ 10), rồi F1. Premium: không giới hạn + B/C.
- Lợi: khách free vẫn có lựa chọn; giới hạn tạo lý do nâng gói mà khách không thấy chữ «nâng gói» (đúng luật đặc tả §2b).
- Hại: MG phải hiểu vì sao trang chỉ có 10 căn; cần chọn căn nào vào 10 (mới nhất? MG ghim?). Thêm một ngưỡng phải chỉnh.
- Đo được để quyết: phân bố số căn đang đăng mỗi MG (**chưa đo**, bảng căn trên DB Windows chưa đọc). Nếu đa số MG có < N căn thì P3 gần như bằng P2.

Phần tuỳ biến nào thật sự làm được ngay (đọc code, chưa ai kiểm sâu):
- Chưa có cột nào cho ảnh đại diện, giới thiệu, ảnh bìa, ghim, ẩn căn, bộ màu trang (tìm trong `db/*.py`: 0 kết quả). Mọi phương án đều cần thêm bảng hồ sơ trang kho.
- «Căn đã cho thuê» và «số căn đã cho thuê» có thể đếm từ deal / căn đã thuê, chưa đo số thật.
- **Đánh giá sao: không có nguồn dữ liệu.** Muốn có phải làm luồng khách chấm điểm sau khi thuê. Nếu không làm thì C bỏ ô này.
- «Số năm kinh nghiệm» chỉ là MG tự khai, không kiểm được.

## 4. Thiếu số liệu (không dùng để kết luận)
- Chưa có MG premium nào, chưa ai dùng thử cá nhân: không biết MG có trả tiền vì trang kho không.
- Chưa hỏi MG thật nào muốn tuỳ biến gì.
- DB Windows là dữ liệu thử (12 trang /s/, 5 có lượt xem): không biết bao nhiêu khách mở /s/ rồi bỏ đi.
- DB staging chưa đọc.

## 5. Câu hỏi cho Khanh
1. Chọn P1, P2 hay P3 (hay cách khác)? P2 và P3 đảo quyết định `s_stock` = premium đã duyệt.
2. Tuỳ biến dừng ở mức nào: A, B, hay C? C có ô đánh giá chưa có dữ liệu: bỏ ô đó hay làm luồng chấm điểm?
3. Trang kho có đường dẫn riêng cố định để MG dán lên Zalo/Facebook không (ví dụ `/m/<tên>`), hay chỉ mở được từ trang /s/ như đặc tả? Có đường dẫn riêng thì khách vào thẳng, không qua căn MG gửi.
4. «Ẩn căn» thuộc gói nào? Đề xuất để Khanh cân: ẩn căn là quyền riêng tư của MG nên có thể cho mọi gói.
5. Có cần hỏi 2–3 MG thử trên staging (bộ nhớ «Thử MG thật trên staging 27/11») trước khi chọn gói không?
6. Duyệt câu chữ trên 6 màn (đang CHỜ DUYỆT).
