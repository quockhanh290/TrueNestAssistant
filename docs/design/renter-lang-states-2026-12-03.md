# Chữ tiếng Việt lộ ra ở màn khách thuê nói tiếng khác — đo và sửa (03/12/2026)

Khanh yêu cầu 03/12: đo rồi sửa chữ tiếng Việt mà khách nói en/ru/zh/ko có thể thấy ở bốn trạng thái
(đang tải, lỗi mạng, hết phiên, rỗng).

## Cách đo

Dựng thật trong node 14 màn khách (mọi route khớp `RENTER_PATHS`: Trang của tôi, Riêng tư, Hồ sơ, So sánh căn,
Chi tiết căn, Chọn giờ xem, Lịch đã đặt, Ai có số của tôi, Sửa yêu cầu, Kho căn hợp, Hỏi sau xem, Căn đã thích,
Lịch sử căn đã xem, Căn của bạn), nạp đúng các tệp mà khách tải thật theo `webapp/static/v3/index.html`
(bỏ nhóm chỉ-môi-giới). Ngôn ngữ khách đi qua lớp bọc nền tảng như app thật; chữ lấy từ bảng 5 thứ tiếng thật.
Dữ liệu giả không dấu, nên chữ Việt nào còn hiện là chữ của app. Đếm cả chữ hiện ra lẫn nhãn đọc màn hình.

Sáu chế độ, vì "lỗi mạng" có hai dạng khác nhau:

| Chế độ | Nghĩa |
|---|---|
| đang tải (mọi lệnh treo) | mạng rất chậm: cả lệnh lấy chữ giao diện lẫn dữ liệu chưa về |
| đang tải (dữ liệu) | chữ đã về, dữ liệu chưa về |
| lỗi mạng (mọi lệnh) | mất mạng thật: lệnh lấy chữ cũng hỏng, app dùng chữ dự phòng |
| lỗi mạng (dữ liệu) | chữ về được, dữ liệu hỏng |
| hết phiên (401) | máy chủ trả 401 |
| rỗng | máy chủ trả dữ liệu rỗng (màn không có dạng rỗng thì 404) |

Bộ đếm được kiểm ngược: cùng màn, khách nói tiếng Việt thì đếm ra 1–4 câu Việt mỗi ca.

## Kết quả (14 màn × 4 thứ tiếng mỗi ô)

| Chế độ | Trước sửa | Sau sửa | Câu lộ |
|---|---|---|---|
| đang tải (mọi lệnh treo) | 14/14 màn, cả 4 thứ tiếng | 0 | thanh tiêu đề ghi "Trang" |
| đang tải (dữ liệu) | 1/14 (Lịch sử căn đã xem), cả 4 thứ tiếng | 0 | thanh tiêu đề ghi "Trang" |
| lỗi mạng (mọi lệnh) | 0 | 0 | — |
| lỗi mạng (dữ liệu) | 0 | 0 | — |
| hết phiên (401) | 0 | 0 | — |
| rỗng | 0 | 0 | — |

Số đo 03/12: mỗi ô là số màn có câu lộ trên 14, đo riêng từng thứ tiếng; cả 4 thứ tiếng ra cùng một số.
Bản "trước" dựng bằng router.js cũ (thay trong tiến trình), bản "sau" bằng router.js đã sửa, cùng một lần chạy.

## Cơ chế

Khi mở một màn, bộ định tuyến dùng chung vẽ ngay một thanh tiêu đề, rồi trang tự vẽ lại khi có chữ.
Các màn khách đăng ký không có tiêu đề, nên bộ định tuyến điền chữ dự phòng viết cứng "Trang". Trong lúc
lệnh lấy chữ giao diện còn chờ, khách nào cũng thấy "Trang" (tiếng Việt, không dấu nên các phép quét có dấu
trước đây không bắt được). Màn Lịch sử vẽ khung tải ngay bằng chữ dự phòng nhưng chữ dự phòng không có tiêu đề
màn này, nên "Trang" ở lại suốt lúc dữ liệu đang tải.

Khung lỗi dùng chung của mini app môi giới (câu "Không tải được…", "Phiên đã hết hạn…", nút "Thử lại",
nhãn "Đang tải") **không** tới tay khách ở bốn trạng thái này: các màn khách bản v3 tự vẽ trạng thái bằng
chữ của khách và thắng route của bản v2. Hai chỗ gọi câu lỗi dùng chung còn lại (thông báo khi lưu lựa chọn
riêng tư / lựa chọn căn đã thích thất bại) chỉ dùng khi bảng chữ thiếu câu riêng, mà cả 5 thứ tiếng đều có.
Màn `/pick` (nơi gọi `errorState(error, 'lịch xem')`) là màn của môi giới, không phải của khách.

## Sửa

Một dòng ở `webapp/static/v2/router.js`: tiêu đề dự phòng "Trang" → "TrueNest" (tên thương hiệu, không phụ
thuộc ngôn ngữ, đã hiện sẵn ở thanh tiêu đề màn So sánh căn và Kho căn hợp). Không đổi `ui2.js`.
Không có câu mới nào cần dịch. Khanh duyệt "TrueNest" 03/12/2026.

## Test

`tests/test_renter_lang_states_03_12.py`: 14 màn × 4 thứ tiếng × 6 chế độ không còn chữ Việt; bộ đếm thấy chữ
Việt khi khách nói tiếng Việt; phá thử (router.js với "Trang", thay trong tiến trình) phải đỏ.

## Việc để sau (thấy khi đo, ngoài phạm vi)

1. Mạng chậm khi mở màn: lệnh lấy chữ giao diện không có hạn chờ, nên tới khi nó về, mọi màn khách chỉ có
   thanh tiêu đề và thân trống (không có khung đang tải) — trái luật bốn trạng thái.
2. Màn Hỏi sau xem và Căn của bạn khi mất mạng hẳn (chữ dự phòng): không có nút thử lại; khi chỉ dữ liệu
   hỏng, nút thử lại ghi "Reply now" thay vì "Try again".
