# Mẫu v3 mini app khách thuê — 28/11/2026 (lượt 1: chỉ mẫu, chưa code app)

Mẫu để Khanh duyệt trước khi code v3 cho mini app khách. Đổi khung, phông, màu sang v3 (giống mini app môi giới đã duyệt);
giữ nội dung và luồng đã duyệt của mẫu B (`ui/mock-renter-2026-11-08/`, `ui/mock-renter-2026-11-15/`) và hiện trạng code
(ảnh `renter-now-2026-11-28`). Trang công khai `/s/` không nằm trong lượt này.

## Xem ảnh
`png/` — 39 ảnh, mỗi màn một ảnh, khổ 390×844 (ảnh lưu tỉ lệ 2x = 780×1688). Ảnh không vào git (`.gitignore` chặn `ui/**/*.png`);
bản trên đĩa ở `D:\TrueNest\TrueNestAssistant\ui\mock-v3-renter-2026-11-28\png\`.
- `01`…`15` (+ `05a`, `05b`): 16 màn, mỗi màn `-sang` và `-toi`, tiếng Việt.
- `16-de-xuat-tieng-anh` (sáng + tối), `17-trang-chinh-tieng-anh`: màn đại diện bằng tiếng Anh.
- `18`…`21`: bốn trạng thái đang tải / rỗng / lỗi mạng / hết phiên, vẽ trên màn Đề xuất (mọi màn dùng chung khuôn này, chỉ đổi câu chữ).

Chạy lại (từ gốc worktree, ~1 phút, cần Playwright): `python ui/mock-v3-renter-2026-11-28/tools/shoot.py`
(máy chủ tĩnh 127.0.0.1 phục vụ gốc worktree, mẫu đọc thẳng `webapp/static/v3/tokens.css`).

## Khung v3 áp cho khách
- Bộ màu `cl` (kem ấm + cam đất sét), sáng/tối theo Telegram; màu chỉ qua token của `webapp/static/v3/tokens.css`, `r3.css` không có mã hex.
- Ba phông tự lưu: Be Vietnam Pro (chữ), Space Grotesk (giá, số), JetBrains Mono (ngày giờ, số nhỏ).
- Thanh tiêu đề app ở đỉnh, nhóm bo góc 20px, dòng icon nét đơn sắc + `›`, khối "Hôm nay" viền trái màu chính như hub môi giới.
- Danh sách căn kiểu `chat` (ảnh 74px trái, ba hàng chữ, giá Space Grotesk bên phải).
- Nút đáy tự vẽ bo tròn, tối đa 2 nút (phụ màu nền 2, chính màu chính). Không tab dưới, không FAB, không nút Quay lại tự vẽ.
- Màu ngoài palette: chỉ bộ trạng thái (còn trống, sắp, đã thuê, gấp) và bộ 6 màu nhấn (avatar, nhãn "Có thể chốt").

## Bảng màn

Số chạm đếm từ trang chính tới màn bắt đầu hành động. "Khác v2" so với ảnh code hiện tại 28/11.

| Ảnh | Màn | Câu hỏi chính (thấy ở khung đầu) | Hành động chính | Chạm | Khác v2 |
|---|---|---|---|---|---|
| 01 | `/me` Trang chính | Hôm nay có việc gì | Chạm dòng Hôm nay | 0 | Bỏ thẻ ảnh lớn + dải giá xanh; thay bằng khối Hôm nay (≤3 dòng) như hub môi giới, thẻ "Nhu cầu đang mở" và 4 dòng: Đề xuất, Lịch xem, Kho căn khớp, Riêng tư & hồ sơ. Dòng "Yêu cầu của bạn" (đang mở bot) đổi thành thẻ nhu cầu mở `/request`. Thêm dòng Kho (quyết định 2C ngày 06/11 có 5 dòng gồm Kho; code chưa có). |
| 02 | `/me/language` Ngôn ngữ | Đang dùng ngôn ngữ nào | Chạm một ngôn ngữ (lưu ngay) | 2 | Thêm tên tiếng Anh dưới mỗi ngôn ngữ, ô tích tròn, câu giải thích. |
| 03 | `/me/privacy` Riêng tư & hồ sơ | Ai đang có số của tôi | Chạm dòng | 1 | Số "3 môi giới đang có số" lên đầu; dòng mới "Căn bạn đã ưng" (lối vào `/kept`); "Môi giới không thấy" thành nhóm chip. Bỏ ô icon màu trong dòng (luật v3: icon nét đơn sắc). |
| 04 | `/me/profile` Hồ sơ | Hồ sơ đang lưu gì | không có nút đáy; "Xoá hồ sơ" là dòng đỏ trong nhóm "Dữ liệu của bạn", hỏi lại bằng `showConfirm` | 2 | v2 để "Xoá hồ sơ" làm nút đáy (thao tác phá huỷ làm hành động chính, AUDIT 08/11 đã nêu). Lưới thông số có icon, chip trạng thái. |
| 05a | `/request/:id` Sửa nhu cầu | Nhu cầu hiện tại + còn mấy lượt sửa | Lưu thay đổi (nút đáy) | 1 | v2 chưa có form sửa trong app (khoá thì mở bot). Mẫu theo nội dung mẫu B 15/11: ngân sách từ–đến (ô đã đổi viền màu chính), phòng ngủ, khu vực, ngày dọn vào, thú cưng. |
| 05b | `/request/:id` Đã khoá | Vì sao không sửa được | không có nút đáy; dòng lịch xem dẫn tới chỗ huỷ | 1 | v2 chỉ có câu báo + nút "Mở bot". Mẫu hiện nhu cầu chỉ đọc + lối gỡ khoá (huỷ lịch). |
| 06 | `/offers/:id` Đề xuất | Căn nào hợp nhất | Chọn giờ xem N căn đã lưu (nút đáy, chỉ hiện khi đã lưu ≥1) | 1 | Dòng `chat` thay thẻ ảnh lớn; "Khớp x/5" ở cột phải; hàng nút Bỏ qua / Lưu dưới mỗi căn (ngoại lệ 06/11, xem câu hỏi 2); căn đã bỏ qua mờ đi, có hoàn tác. Nút đáy v2 "So sánh 5" → mẫu đổi thành "Chọn giờ xem", So sánh để thành chip lọc/chế độ (chưa vẽ). |
| 07 | `/offers/:id/home/:key` Chi tiết căn | Giá bao nhiêu, có hợp không | Chọn giờ xem (khi đã lưu) · phụ: Bỏ lưu | 2 | Ảnh tràn ngang, giá lớn + câu vị trí giá, lưới 4 ô thông số, môi giới kèm khoá "số hiện khi chốt lịch", điều kiện, tiện ích. v2 chỉ có nút "Đã lưu". |
| 08 | `/schedule/:id` Chọn giờ rảnh | Đã chọn mấy giờ, cho căn nào | Gửi N giờ rảnh | 2 | Dải ngày dạng ô (có đếm giờ mỗi ngày), lưới giờ theo buổi, giờ kín gạch ngang. Bỏ hai lối "Ai có số / Lịch đã đặt" khỏi đầu màn. |
| 09 | `/booked/:id` Lịch đã đặt | Mấy giờ, ở đâu, với ai | Gọi môi giới · phụ: Không đi được (hỏi lại) | 1 | Giờ lớn + "Đã chốt", số môi giới mono, bản đồ (bản thật là Google Static ký ở máy chủ), hai nút lên nút đáy thay vì nằm giữa nội dung. |
| 10 | `/contacts/:id` Ai có số của bạn | Môi giới nào đang có số | không (tra cứu) | 2 | Chia "Đang có số" / "Đã gỡ số", nhãn trạng thái theo luật S5 (lịch còn hiệu lực / giữ tới khi đóng nhu cầu / đã gỡ). Bỏ hai ô icon nhà xám. |
| 11 | `/debrief/:id` Hỏi sau buổi xem | Căn này thế nào | 4 ô một chạm | 1 (dòng Hôm nay) | Thanh tiến độ 2 đoạn, thẻ căn gọn có ảnh thật (v2 ô xám), mục "Đã trả lời". |
| 12 | `/kept/:id` Căn đã ưng | Giữ danh sách không | Giữ danh sách · phụ: Không giữ | 2 | Dòng ảnh thật + nhãn Còn trống / Đã cho thuê (v2 ô xám); câu "không trả lời vẫn giữ 30 ngày" theo quyết định S12. |
| 13 | `/kho/:id` Kho căn khớp | Căn nào khớp để xin xem | Xin xem N căn (chỉ hiện khi đã tích ≥1) | 1 | Dòng `chat` + ô tích tròn; vị trí giá rút gọn ("+18% so với giá giữa"); nút đáy v2 hiện cả khi chưa chọn → mẫu ẩn khi chưa chọn (luật màn chọn). |
| 14 | `/history/:id` Lịch sử căn đã xem | Đã xem căn nào, thấy sao | không (tra cứu) | 2 | Ba ô số liệu, dòng có ảnh + ngày xem mono + ghi chú + nhãn phản hồi. |
| 15 | `/deal/:id/:home` Căn của bạn | Căn giờ thế nào | 3 dòng một chạm | 1 (dòng Hôm nay khi bot hỏi; tin bot mở thẳng) | Màu trạng thái thay ô màu đặc; thẻ căn có ảnh thật. |

## Câu hỏi Khanh quyết (mẫu KHÔNG tự quyết)
1. **Khách có được chọn bộ màu / kiểu danh sách như môi giới không?** Đề xuất: khách dùng bộ `cl` mặc định, sáng/tối theo Telegram,
   không có mục Cài đặt giao diện (khách mở app ít lần, mỗi nhu cầu vài tuần; thêm Cài đặt là thêm một màn phải giữ bốn trạng thái).
   Mẫu này vẽ theo đề xuất đó.
2. **Màn Đề xuất giữ hàng nút Bỏ qua / Lưu dưới mỗi căn** (ngoại lệ đã duyệt 06/11)? Mẫu giữ. Nếu bỏ: Lưu/Bỏ qua chỉ còn trong
   chi tiết căn, chọn 2 căn để xem tốn thêm 4 chạm.

## Điểm khác cần Khanh để ý (mẫu đã vẽ theo một hướng, duyệt ảnh là duyệt luôn)
- Trang chính: thẻ "Nhu cầu đang mở" mở `/request` thay cho dòng mở bot; thêm dòng Kho.
- "Xoá hồ sơ" rời nút đáy xuống dòng đỏ trong nội dung.
- Đề xuất: nút đáy đổi từ "So sánh" sang "Chọn giờ xem N căn"; chế độ So sánh (31/10) chưa vẽ lại ở v3.
- Lịch đã đặt, Căn đã ưng: hai nút đưa xuống nút đáy.
- Kho: nút đáy ẩn khi chưa tích căn nào.

## Dữ liệu
Căn, giá, diện tích, ảnh: 7 tin RID thật trong `../mock-renter-2026-11-08/_base/data.js` (broker_bot.db chỉ đọc, ảnh tải về
`_base/img`). Bỏ L5 (ảnh giữ chỗ "Ảnh mẫu") và L6 (ảnh đồ hoạ phẳng). Phần dựng cho mẫu: tên khách Anna K., tên môi giới Linh Trần,
Minh Phạm, Hà Nguyễn (dữ liệu thật chỉ có Kevin Do), ngày giờ, số điện thoại, ghi chú sau xem, giá giữa 17 triệu 2PN Sơn Trà
(`_built.market` của mẫu 08/11). Số liệu giữa các màn đã đối chiếu: 4 đề xuất, 2 đã lưu, 3 căn đã xem, 3 môi giới đang có số (+1 đã gỡ),
3 căn trong Kho; riêng màn 12 là thời điểm sau khi nhu cầu hết hạn nên có thêm căn xem 29/11. Kho dùng lại ảnh tin RID đã xuất hiện
ở màn khác (dữ liệu thật ít); bản thật không lặp căn đã có trong Đề xuất.

## Kiểm tự động (`tools/shoot.py`, lần chạy cuối: 39 ảnh, 0 lỗi)
Không mã hex trong `mock.html` / `r3.css` / `r3.js`; không URL ngoài trong tệp, không request ra ngoài 127.0.0.1; khối câu hỏi chính
(`data-q=main`) nằm trọn khung đầu 844px trừ nút đáy; ≤ 2 nút đáy; không tab bar/FAB; không tràn ngang (scrollWidth ≤ 390);
ảnh không vỡ; phông đã nạp; không lỗi JS. Chưa làm: chạy lại `contrast.py` (mẫu không thêm màu mới, chỉ dùng cặp token sẵn có);
ảnh có bàn phím mở; thử trên Telegram thật (thuộc lượt code).

## Tệp
`mock.html` + `r3.css` + `r3.js` (vẽ 16 màn theo `?s=&theme=&state=&lang=`), `tools/shoot.py` (chụp + kiểm), `README.md`.
Không sửa code app.
