# Lượt 3: các phần «chưa ai kiểm» của bộ đo Quản trị → landing / bot (06/12, khoảng 16:28–16:36 UTC = 23:28–23:36 giờ VN)

Phần này nối tiếp `review-06-12/landing4/admin-gate/BAO-CAO.md`. Tệp đó nằm trong bản chính và chưa commit, phiên này không được ghi vào đó.
Cách đo giống lượt 2: bộ canh `admin_watch.py` đọc API staging mỗi giây, gọi `admin_change_timer.py` để đo landing và chụp 390 + 1280, Việt + Anh.
Đổi bằng tay trong Quản trị staging thật: trình duyệt tích hợp, Telegram Web, tài khoản 1 (Khanh), bot @truenest_assistant_stagingbot.
Số thô: `run3/`. API trước khi đo: `api-truoc.json`; sau khi đo: `api-sau.json`.

## Kết quả
| Mục | Nhãn | Kết quả |
|---|---|---|
| Bot nhận giá Premium mới (149.000→159.000→149.000) | **đã xác minh** | Đổi lên: `/premium` gửi sau OK khoảng 33 s, bot trả «Premium — 159.000 ₫/tháng» trong ~1 s (lần đầu hỏi đã đúng; 33 s là do tôi gửi lệnh trễ, không phải bot chậm). Trả về: `/premium` gửi **0,8 s sau khi bấm OK**, bot trả «149.000» ngay. Vậy bot nhận số mới trong khoảng 1 giây, khớp bộ đệm 2 s mỗi tiến trình. |
| Landing khi đổi giá Premium | đã xác minh | Hệ thống 1,4 s, landing Việt/Anh 1,4 s; trả về: hệ thống 1,6 s, landing 1,6 / 1,6 s (bản lấy thẳng, `x-landing-numbers: live`) |
| Tắt thu phí → câu «miễn phí trong giai đoạn thử» | **chưa đo, cố ý không đổi** | Xem mục dưới |
| Chụp 1280 còn thiếu ở lượt 2 | đã xác minh: không thiếu | `run2` có đủ 104 ảnh = 26 lần đổi × 4 (390/1280 × Việt/Anh) |
| API sau khi xong | đã xác minh | Khớp `goc-api.json` 17/17 trường |

## Tắt thu phí: vì sao không đổi
- Quản trị staging hiện: «Thu phí khách TrueNest: Đang bật», «Chế độ dùng thử (PILOT_MODE): Đang bật».
- Theo code (`db/landing_public.py:61`), landing in câu «miễn phí trong giai đoạn thử» khi thu phí tắt **hoặc** PILOT_MODE bật.
- Vì PILOT_MODE đang bật, tắt thu phí không làm câu này đổi. Đây là thiết kế, đọc từ code; chưa đo trên trang.
- Không đổi vì trả về sẽ nhắn cho người khác. `db/settings.py` (hàm `set`, nhánh `TRUENEST_FEE_ENABLED` từ tắt sang bật, gọi `_queue_fee_on_notices`) xếp tin báo «bật thu phí» cho **mọi môi giới đã đồng ý Điều khoản**.
- Tắt rồi bật lại để trả giá trị cũ sẽ gửi tin đó cho môi giới staging, trái luật «không nhắn cho ai». Muốn đo thật cần Khanh chọn một trong hai:
  - (a) chấp nhận tin báo đó gửi đi;
  - (b) có cách bật lại không gửi tin, việc này phải sửa code.

## Phát hiện thêm
- Nút «Open» và nút Menu của bot Daisy staging vẫn mở hầm `wet-gone-opportunities-vocational.trycloudflare.com` đã chết (giống lượt 1). Tôi vào Quản trị qua một nút mini app trong tin bot (nút này đã trỏ đúng staging.truenest.vn), rồi chuyển đường dẫn sang `/v3/admin/money`.
- Nếu đổi máy chủ của khung mini app sang staging.truenest.vn, trang mở được nhưng hộp xác nhận không hiện. Telegram Web chặn tin nhắn qua lại với khung khác máy chủ, nên bấm «Lưu» không có tác dụng (không có gì bị đổi).
- Thử trước bằng tài khoản 2 (Kevin 9119079238): Quản trị báo «chỉ dành cho quản trị». Bot ops staging gửi cảnh báo «Có người không phải Khanh gọi API Quản trị: tài khoản 9119079238, 1 lần». Cảnh báo đó do lượt thử này gây ra, không phải người lạ.
- 16:28:03 UTC: API staging trả 502 trong ~3 s (3 lần đọc lỗi), trùng lúc deploy c28944b7. Sau đó không lỗi.
- Giá Premium được trả bằng cách gõ 149000 rồi Lưu (không bấm «Về mặc định»). Giá trị như cũ, nhưng giờ ô này lưu trong DB nên Quản trị có thể hiện nhãn «đã đổi». Muốn sạch hẳn thì bấm «Về mặc định» ở ô Giá Premium.
- Bot staging vẫn hiện nút «Tắt loại này» (bản staging chưa có thay đổi «Tắt thông báo này»).

## Không đụng
Cổng nhóm, mã nhóm, link mời, PILOT_MODE, ô thu phí, prod. Chỉ đổi một ô: Giá Premium. Chỉ nhắn cho bot Daisy staging (3 lần `/premium`).

## Lượt 3b: thử thu phí sau khi dọn DB (06/12, 16:44–16:47 UTC = 23:44–23:47 giờ VN)
Điều phối báo DB staging đã dọn xong 23:38 VN, chưa môi giới nào đồng ý Điều khoản, nên tin «bật thu phí» không tới ai (số đếm của điều phối; phiên này không tự đếm bảng `broker_terms_acceptance`).
Trước khi đo, Quản trị ghi: thu phí tắt (mặc định của code), PILOT_MODE bật (lưu trong DB), giá Premium 149.000 (lưu trong DB).
Đổi bằng API Quản trị (`PUT /api/admin/settings`, đúng lệnh nút «Lưu»/«Về mặc định» gọi). Trang mở ở tab riêng bằng phiên Telegram của Khanh, vì trong Telegram Web ô sửa của mini app nằm khuất dưới đáy khung và không bấm tới được.

| Bước | Giờ (UTC) | Kết quả | Nhãn |
|---|---|---|---|
| Bật thu phí | 16:44:45 | API trả changed false→true | đã xác minh |
| Landing trong 80 s sau khi bật (11 lần đọc, mỗi 5 s, `run4/thuphi-bat.json`) | 16:44:45–16:46:05 | API `fee_waived` luôn true. Hỏi đáp (Việt + Anh) luôn còn câu «Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.» Đúng theo code: PILOT_MODE bật thì miễn phí, bất kể ô thu phí. | đã xác minh |
| Trang chủ | — | Trang chủ hiện **không in câu miễn phí nào** (0 chỗ `data-when="fee_waived"` cả trước lẫn sau khi bật). Câu này chỉ còn ở Hỏi đáp. | đã xác minh |
| Tắt thu phí lại | 16:47:15 | Dùng «Về mặc định» nên ô trở về giá trị code (false), đúng như trước khi đo | đã xác minh |
| Giá Premium «Về mặc định» | 16:47:24 | Thành công, **không 502**; ô giờ là 149.000 theo mặc định code, hết nhãn «đã đổi» | đã xác minh |
| API sau cùng | 16:47 | Khớp `goc-api.json` 17/17 | đã xác minh |

Chưa ai kiểm: câu miễn phí khi PILOT_MODE **tắt** và thu phí bật. Muốn đo phải tắt PILOT_MODE, ngoài phạm vi được phép.
Sự cố trong lúc thao tác: bấm theo toạ độ bị lệch nên mở nhầm ô «Khoá môi giới nợ phí» (đóng, không lưu) và mở nhầm chat nhóm «TrueNest – Môi giới thử nghiệm» (chỉ hiện lên, không đọc, không gửi gì). Sau đó tôi chỉ bấm theo phần tử trên trang.
